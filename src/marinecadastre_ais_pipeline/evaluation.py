from __future__ import annotations

import logging
import os
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
import torch

from .common import ensure_dir, read_json
from .config import PipelineConfig
from .geo import circular_angle_diff_deg, haversine_distance_m
from .models import SequenceRegressor
from .training import (
    FEATURE_NAMES,
    StandardizationStats,
    _detect_device,
    _load_grouped_trajectories,
    _online_models_for_group,
    resolve_training_output_dir,
)

LOGGER = logging.getLogger(__name__)


def _write_dataframe_csv(frame: pd.DataFrame, path: Path) -> None:
    ensure_dir(path.parent)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f"{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        frame.to_csv(handle, index=False)
        temp_path = Path(handle.name)
    os.replace(temp_path, path)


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


def _clone_hidden(
    hidden: torch.Tensor | tuple[torch.Tensor, torch.Tensor] | None,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor] | None:
    if hidden is None:
        return None
    if isinstance(hidden, tuple):
        return tuple(item.clone() for item in hidden)
    return hidden.clone()


def _to_model_input(vector: np.ndarray, device: torch.device) -> torch.Tensor:
    return torch.from_numpy(vector.astype(np.float32)).reshape(1, 1, -1).to(device)


def _rolling_online_predict_causal(
    model: SequenceRegressor,
    sequence: np.ndarray,
    device: torch.device,
    horizons: list[int],
    warmup_steps: int,
    stride_steps: int,
) -> dict[int, tuple[np.ndarray, np.ndarray, int]]:
    max_horizon = max(horizons)
    predictions_by_horizon: dict[int, list[np.ndarray]] = {h: [] for h in horizons}
    targets_by_horizon: dict[int, list[np.ndarray]] = {h: [] for h in horizons}
    hidden = None

    model.eval()
    with torch.no_grad():
        for step in range(len(sequence) - 1):
            observed_input = _to_model_input(sequence[step], device)
            outputs, hidden = model(observed_input, hidden)
            observed_count = step + 1
            if observed_count < warmup_steps:
                continue
            if (observed_count - warmup_steps) % stride_steps != 0:
                continue

            max_available = len(sequence) - observed_count
            valid_horizons = [h for h in horizons if h <= max_available]
            if not valid_horizons:
                continue

            rollout_hidden = _clone_hidden(hidden)
            rollout_predictions = [outputs.squeeze(0).squeeze(0).cpu().numpy()]
            current_pred = rollout_predictions[0]
            for _ in range(2, max_horizon + 1):
                pred_input = _to_model_input(current_pred, device)
                next_outputs, rollout_hidden = model(pred_input, rollout_hidden)
                current_pred = next_outputs.squeeze(0).squeeze(0).cpu().numpy()
                rollout_predictions.append(current_pred)

            for horizon in valid_horizons:
                predictions_by_horizon[horizon].append(rollout_predictions[horizon - 1])
                targets_by_horizon[horizon].append(sequence[step + horizon])

    result: dict[int, tuple[np.ndarray, np.ndarray, int]] = {}
    for horizon in horizons:
        if predictions_by_horizon[horizon]:
            preds = np.stack(predictions_by_horizon[horizon], axis=0)
            targets = np.stack(targets_by_horizon[horizon], axis=0)
            result[horizon] = (preds, targets, len(predictions_by_horizon[horizon]))
    return result


def _rolling_online_predict_bilstm(
    model: SequenceRegressor,
    sequence: np.ndarray,
    device: torch.device,
    horizons: list[int],
    warmup_steps: int,
    history_steps: int,
    stride_steps: int,
) -> dict[int, tuple[np.ndarray, np.ndarray, int]]:
    max_horizon = max(horizons)
    predictions_by_horizon: dict[int, list[np.ndarray]] = {h: [] for h in horizons}
    targets_by_horizon: dict[int, list[np.ndarray]] = {h: [] for h in horizons}

    model.eval()
    with torch.no_grad():
        for step in range(len(sequence) - 1):
            observed_count = step + 1
            if observed_count < warmup_steps:
                continue
            if (observed_count - warmup_steps) % stride_steps != 0:
                continue

            max_available = len(sequence) - observed_count
            valid_horizons = [h for h in horizons if h <= max_available]
            if not valid_horizons:
                continue

            window_start = max(0, observed_count - history_steps)
            history_window = sequence[window_start:observed_count].copy()
            rollout_predictions: list[np.ndarray] = []
            for _ in range(max_horizon):
                inputs = torch.from_numpy(history_window.astype(np.float32)).unsqueeze(0).to(device)
                outputs, _ = model(inputs)
                next_pred = outputs.squeeze(0)[-1].cpu().numpy()
                rollout_predictions.append(next_pred)
                history_window = np.vstack([history_window, next_pred])
                if len(history_window) > history_steps:
                    history_window = history_window[-history_steps:]

            for horizon in valid_horizons:
                predictions_by_horizon[horizon].append(rollout_predictions[horizon - 1])
                targets_by_horizon[horizon].append(sequence[step + horizon])

    result: dict[int, tuple[np.ndarray, np.ndarray, int]] = {}
    for horizon in horizons:
        if predictions_by_horizon[horizon]:
            preds = np.stack(predictions_by_horizon[horizon], axis=0)
            targets = np.stack(targets_by_horizon[horizon], axis=0)
            result[horizon] = (preds, targets, len(predictions_by_horizon[horizon]))
    return result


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
    horizon_steps: int | None = None,
    forecast_count: int | None = None,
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
    if horizon_steps is not None:
        row["horizon_steps"] = int(horizon_steps)
    if forecast_count is not None:
        row["forecast_count"] = int(forecast_count)
    return row


def _build_rolling_predictions(
    model: SequenceRegressor,
    model_name: str,
    sequence_std: np.ndarray,
    config: PipelineConfig,
    device: torch.device,
) -> dict[int, tuple[np.ndarray, np.ndarray, int]]:
    horizons = config.evaluation.rolling_horizons
    if model_name == "bilstm":
        return _rolling_online_predict_bilstm(
            model=model,
            sequence=sequence_std,
            device=device,
            horizons=horizons,
            warmup_steps=config.evaluation.rolling_warmup_steps,
            history_steps=config.evaluation.rolling_history_steps,
            stride_steps=config.evaluation.rolling_stride_steps,
        )
    return _rolling_online_predict_causal(
        model=model,
        sequence=sequence_std,
        device=device,
        horizons=horizons,
        warmup_steps=config.evaluation.rolling_warmup_steps,
        stride_steps=config.evaluation.rolling_stride_steps,
    )


def evaluate_models(config: PipelineConfig) -> None:
    grouped = _load_grouped_trajectories(config)
    output_dir = resolve_training_output_dir(config)
    manifest_path = output_dir / "training_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Training manifest not found at {manifest_path}. Run train-models first.")
    manifest = read_json(manifest_path)
    device = _detect_device(config)
    rows: list[dict[str, float | int | str]] = []
    rolling_rows: list[dict[str, float | int | str]] = []

    for group_name, group_manifest in manifest.get("groups", {}).items():
        items = {item["trajectory_id"]: item["sequence"] for item in grouped[group_name]}
        models = group_manifest.get("models", {})
        for model_name, folds in models.items():
            for fold in folds:
                fold_index = int(fold["fold"])
                fold_dir = output_dir / group_name / model_name / f"fold_{fold_index}"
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
                    if model_name in _online_models_for_group(config, group_name):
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
                    if config.evaluation.rolling_enabled and model_name in config.evaluation.rolling_models:
                        rolling_predictions = _build_rolling_predictions(
                            model=model,
                            model_name=model_name,
                            sequence_std=sequence_std,
                            config=config,
                            device=device,
                        )
                        for horizon_steps, (rolling_preds, rolling_targets, forecast_count) in rolling_predictions.items():
                            rolling_rows.append(
                                _metric_rows_for_predictions(
                                    group_name,
                                    model_name,
                                    "rolling_online",
                                    fold_index,
                                    trajectory_id,
                                    rolling_preds,
                                    rolling_targets,
                                    stats,
                                    horizon_steps=horizon_steps,
                                    forecast_count=forecast_count,
                                )
                            )

    metrics = pd.DataFrame(rows)
    if metrics.empty:
        raise RuntimeError("No evaluation rows produced. Check group mapping and training outputs.")
    _write_dataframe_csv(metrics, output_dir / "trajectory_metrics.csv")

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
    _write_dataframe_csv(summary, output_dir / "evaluation_summary.csv")
    LOGGER.info("Saved evaluation summary to %s", output_dir / "evaluation_summary.csv")

    if rolling_rows:
        rolling_metrics = pd.DataFrame(rolling_rows)
        rolling_metrics["horizon_minutes"] = (
            rolling_metrics["horizon_steps"].astype(float) * config.trajectory.downsample_seconds / 60.0
        )
        _write_dataframe_csv(rolling_metrics, output_dir / "rolling_online_metrics.csv")

        rolling_summary = (
            rolling_metrics.groupby(["group", "model", "protocol", "horizon_steps", "horizon_minutes"])
            .agg(
                position_rmse_m=("position_rmse_m", "mean"),
                cog_rmse_deg=("cog_rmse_deg", "mean"),
                sog_rmse_knots=("sog_rmse_knots", "mean"),
                forecast_count=("forecast_count", "sum"),
                n_trajectories=("trajectory_id", "count"),
            )
            .reset_index()
        )
        rolling_baseline = rolling_summary[
            (rolling_summary["model"] == "lstm") & (rolling_summary["protocol"] == "rolling_online")
        ][
            ["group", "horizon_steps", "position_rmse_m", "cog_rmse_deg", "sog_rmse_knots"]
        ].rename(
            columns={
                "position_rmse_m": "baseline_position_rmse_m",
                "cog_rmse_deg": "baseline_cog_rmse_deg",
                "sog_rmse_knots": "baseline_sog_rmse_knots",
            }
        )
        rolling_summary = rolling_summary.merge(rolling_baseline, on=["group", "horizon_steps"], how="left")
        rolling_summary["normalized_rmse_mean"] = (
            rolling_summary["position_rmse_m"] / rolling_summary["baseline_position_rmse_m"]
            + rolling_summary["cog_rmse_deg"] / rolling_summary["baseline_cog_rmse_deg"]
            + rolling_summary["sog_rmse_knots"] / rolling_summary["baseline_sog_rmse_knots"]
        ) / 3.0
        _write_dataframe_csv(rolling_summary, output_dir / "rolling_online_summary.csv")
        LOGGER.info(
            "Saved rolling online evaluation summary to %s",
            output_dir / "rolling_online_summary.csv",
        )
