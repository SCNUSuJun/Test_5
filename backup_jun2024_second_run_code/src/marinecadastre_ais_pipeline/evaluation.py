from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from .common import read_json
from .config import PipelineConfig
from .geo import circular_angle_diff_deg, haversine_distance_m
from .models import SequenceRegressor
from .training import FEATURE_NAMES, StandardizationStats, _detect_device, _load_grouped_trajectories

LOGGER = logging.getLogger(__name__)


def _load_stats(path: Path) -> StandardizationStats:
    payload = read_json(path)
    return StandardizationStats(mean=np.asarray(payload["mean"], dtype=float), std=np.asarray(payload["std"], dtype=float))


def _inverse_transform(array: np.ndarray, stats: StandardizationStats) -> np.ndarray:
    return array * stats.std + stats.mean


def _build_model(model_name: str, config: PipelineConfig, device: torch.device) -> SequenceRegressor:
    model = SequenceRegressor(
        model_name=model_name,
        input_size=4,
        hidden_size=config.training.hidden_size,
        num_layers=config.training.num_layers,
    ).to(device)
    return model


def _offline_predict(model: SequenceRegressor, sequence: np.ndarray, device: torch.device) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        inputs = torch.from_numpy(sequence[:-1].astype(np.float32)).unsqueeze(0).to(device)
        predictions, _ = model(inputs)
    return predictions.squeeze(0).cpu().numpy()


def _online_predict(model: SequenceRegressor, sequence: np.ndarray, device: torch.device) -> np.ndarray:
    model.eval()
    hidden = None
    preds: list[np.ndarray] = []
    with torch.no_grad():
        for step in range(len(sequence) - 1):
            inputs = torch.from_numpy(sequence[step : step + 1].astype(np.float32)).unsqueeze(0).to(device)
            outputs, hidden = model(inputs, hidden)
            preds.append(outputs.squeeze(0).squeeze(0).cpu().numpy())
    return np.stack(preds, axis=0)


def _rmse(values: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(values)))) if len(values) else float("nan")


def _metric_rows_for_predictions(
    group_name: str,
    model_name: str,
    protocol: str,
    fold_index: int,
    trajectory_id: str,
    predictions_std: np.ndarray,
    targets_std: np.ndarray,
    stats: StandardizationStats,
) -> dict[str, float | int | str]:
    predictions = _inverse_transform(predictions_std, stats)
    targets = _inverse_transform(targets_std, stats)
    position_error = haversine_distance_m(
        targets[:, 0],
        targets[:, 1],
        predictions[:, 0],
        predictions[:, 1],
    )
    cog_error = circular_angle_diff_deg(predictions[:, 2], targets[:, 2])
    sog_error = predictions[:, 3] - targets[:, 3]
    row: dict[str, float | int | str] = {
        "group": group_name,
        "model": model_name,
        "protocol": protocol,
        "fold": fold_index,
        "trajectory_id": trajectory_id,
        "position_rmse_m": _rmse(position_error),
        "cog_rmse_deg": _rmse(cog_error),
        "sog_rmse_knots": _rmse(sog_error),
        "n_steps": int(len(targets)),
    }
    return row


def evaluate_models(config: PipelineConfig) -> None:
    grouped = _load_grouped_trajectories(config)
    manifest_path = config.paths.training_dir / "training_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Training manifest not found at {manifest_path}. Run train-models first.")
    manifest = read_json(manifest_path)
    device = _detect_device(config)
    rows: list[dict[str, float | int | str]] = []

    for group_name, group_manifest in manifest.get("groups", {}).items():
        items = {item["trajectory_id"]: item["sequence"] for item in grouped[group_name]}
        models = group_manifest.get("models", {})
        for model_name, folds in models.items():
            for fold in folds:
                fold_index = int(fold["fold"])
                fold_dir = config.paths.training_dir / group_name / model_name / f"fold_{fold_index}"
                stats = _load_stats(fold_dir / "scaler.json")
                model = _build_model(model_name, config, device)
                model.load_state_dict(torch.load(fold_dir / "model.pt", map_location=device))
                model.eval()

                for trajectory_id in fold["val_ids"]:
                    sequence = items[trajectory_id]
                    sequence_std = (sequence - stats.mean) / stats.std
                    targets_std = sequence_std[1:]
                    offline_preds = _offline_predict(model, sequence_std, device)
                    rows.append(
                        _metric_rows_for_predictions(
                            group_name,
                            model_name,
                            "offline",
                            fold_index,
                            trajectory_id,
                            offline_preds,
                            targets_std,
                            stats,
                        )
                    )
                    if model_name in config.training.online_models:
                        online_preds = _online_predict(model, sequence_std, device)
                        rows.append(
                            _metric_rows_for_predictions(
                                group_name,
                                model_name,
                                "online",
                                fold_index,
                                trajectory_id,
                                online_preds,
                                targets_std,
                                stats,
                            )
                        )

    metrics = pd.DataFrame(rows)
    if metrics.empty:
        raise RuntimeError("No evaluation rows produced. Check group mapping and training outputs.")
    metrics.to_csv(config.paths.training_dir / "trajectory_metrics.csv", index=False)

    summary = (
        metrics.groupby(["group", "model", "protocol"])
        .agg(
            position_rmse_m=("position_rmse_m", "mean"),
            cog_rmse_deg=("cog_rmse_deg", "mean"),
            sog_rmse_knots=("sog_rmse_knots", "mean"),
        )
        .reset_index()
    )

    offline_baseline = summary[(summary["model"] == "lstm") & (summary["protocol"] == "offline")][
        ["group", "position_rmse_m", "cog_rmse_deg", "sog_rmse_knots"]
    ].rename(
        columns={
            "position_rmse_m": "baseline_position_rmse_m",
            "cog_rmse_deg": "baseline_cog_rmse_deg",
            "sog_rmse_knots": "baseline_sog_rmse_knots",
        }
    )
    summary = summary.merge(offline_baseline, on="group", how="left")
    summary["normalized_rmse_mean"] = (
        summary["position_rmse_m"] / summary["baseline_position_rmse_m"]
        + summary["cog_rmse_deg"] / summary["baseline_cog_rmse_deg"]
        + summary["sog_rmse_knots"] / summary["baseline_sog_rmse_knots"]
    ) / 3.0
    summary.to_csv(config.paths.training_dir / "evaluation_summary.csv", index=False)
    LOGGER.info("Saved evaluation summary to %s", config.paths.training_dir / "evaluation_summary.csv")
