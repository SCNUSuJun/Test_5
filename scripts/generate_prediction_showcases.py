from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

from marinecadastre_ais_pipeline.config import load_config
from marinecadastre_ais_pipeline.evaluation import (
    _build_model,
    _inverse_transform,
    _load_stats,
    _offline_predict,
)
from marinecadastre_ais_pipeline.geo import haversine_distance_m
from marinecadastre_ais_pipeline.training import (
    _apply_standardization,
    _detect_device,
    _load_grouped_trajectories,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "data" / "outputs" / "prediction_showcases_2024"
MODEL_ORDER = ["rnn", "lstm", "gru", "bilstm"]
MODEL_LABELS = {
    "rnn": "RNN",
    "lstm": "LSTM",
    "gru": "GRU",
    "bilstm": "Bi-LSTM",
}
MODEL_COLORS = {
    "rnn": "#9467bd",
    "lstm": "#1f77b4",
    "gru": "#2ca02c",
    "bilstm": "#d62728",
}
TRUE_COLOR = "#111111"


@dataclass(slots=True)
class CaseSelection:
    month: str
    case_rank: int
    percentile_label: str
    group: str
    trajectory_id: str
    reference_model: str
    reference_fold: int
    reference_position_rmse_m: float
    n_steps: int


@dataclass(slots=True)
class ModelPrediction:
    model: str
    fold: int
    metrics_row: pd.Series
    truth: np.ndarray
    predictions: np.ndarray
    per_step_position_error_m: np.ndarray


def month_tag(month: str) -> str:
    return f"lalb_2024_{month}"


def training_dir(month: str) -> Path:
    return ROOT / "data" / "outputs" / month_tag(month) / "training"


def review_dir(month: str) -> Path:
    return ROOT / "data" / "outputs" / month_tag(month) / "review"


def load_metrics(month: str) -> pd.DataFrame:
    path = training_dir(month) / "trajectory_metrics.csv"
    return pd.read_csv(path)


def load_sequences(month: str) -> dict[str, dict[str, np.ndarray]]:
    config = load_config(ROOT / "configs" / f"{month_tag(month)}.yaml")
    grouped = _load_grouped_trajectories(config)
    indexed: dict[str, dict[str, np.ndarray]] = {}
    for group_name, items in grouped.items():
        if group_name == config.training.global_baseline_name:
            continue
        indexed[group_name] = {
            str(item["trajectory_id"]): np.asarray(item["sequence"], dtype=float)
            for item in items
        }
    return indexed


def select_cases_for_month(
    month: str,
    percentiles: list[tuple[str, float]],
    min_steps: int = 20,
) -> list[CaseSelection]:
    df = load_metrics(month)
    df = df[
        (df["protocol"] == "offline")
        & (df["group"].isin(["group_a", "group_b", "group_c"]))
        & (df["model"] == "bilstm")
        & (df["n_steps"] >= min_steps)
    ].copy()
    if df.empty:
        raise RuntimeError(f"No eligible grouped Bi-LSTM rows found for 2024-{month}.")

    selected: list[CaseSelection] = []
    used_ids: set[str] = set()
    values = df["position_rmse_m"].to_numpy()
    for rank, (label, percentile) in enumerate(percentiles, start=1):
        target = float(np.quantile(values, percentile))
        candidates = df.assign(distance=(df["position_rmse_m"] - target).abs())
        candidates = candidates.sort_values(["distance", "position_rmse_m", "trajectory_id"])
        picked_row = None
        for _, row in candidates.iterrows():
            if str(row["trajectory_id"]) not in used_ids:
                picked_row = row
                break
        if picked_row is None:
            continue
        used_ids.add(str(picked_row["trajectory_id"]))
        selected.append(
            CaseSelection(
                month=month,
                case_rank=rank,
                percentile_label=label,
                group=str(picked_row["group"]),
                trajectory_id=str(picked_row["trajectory_id"]),
                reference_model="bilstm",
                reference_fold=int(picked_row["fold"]),
                reference_position_rmse_m=float(picked_row["position_rmse_m"]),
                n_steps=int(picked_row["n_steps"]),
            )
        )
    return selected


def reconstruct_case_predictions(case: CaseSelection, sequences_by_group: dict[str, dict[str, np.ndarray]]) -> dict[str, ModelPrediction]:
    config = load_config(ROOT / "configs" / f"{month_tag(case.month)}.yaml")
    device = _detect_device(config)
    metrics = load_metrics(case.month)
    month_training = training_dir(case.month)
    sequence = sequences_by_group[case.group][case.trajectory_id]

    results: dict[str, ModelPrediction] = {}
    for model in MODEL_ORDER:
        row_df = metrics[
            (metrics["group"] == case.group)
            & (metrics["model"] == model)
            & (metrics["protocol"] == "offline")
            & (metrics["trajectory_id"] == case.trajectory_id)
        ]
        if row_df.empty:
            raise RuntimeError(
                f"Missing offline metrics row for {month_tag(case.month)} / {case.group} / {model} / {case.trajectory_id}."
            )
        row = row_df.iloc[0]
        fold = int(row["fold"])
        fold_dir = month_training / case.group / model / f"fold_{fold}"
        stats = _load_stats(fold_dir / "scaler.json")
        sequence_std = _apply_standardization(sequence, stats)

        model_instance = _build_model(model, config, device)
        state = torch.load(fold_dir / "model.pt", map_location=device)
        model_instance.load_state_dict(state)

        predictions_std = _offline_predict(model_instance, sequence_std, device)
        targets_std = sequence_std[1:]
        truth = _inverse_transform(targets_std, stats)
        predictions = _inverse_transform(predictions_std, stats)
        per_step_position_error_m = haversine_distance_m(
            truth[:, 0],
            truth[:, 1],
            predictions[:, 0],
            predictions[:, 1],
        )
        results[model] = ModelPrediction(
            model=model,
            fold=fold,
            metrics_row=row,
            truth=truth,
            predictions=predictions,
            per_step_position_error_m=per_step_position_error_m,
        )
    return results


def _set_common_map_style(ax: plt.Axes) -> None:
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.25)
    ax.set_aspect("equal", adjustable="box")


def plot_overlay(case: CaseSelection, predictions: dict[str, ModelPrediction], output_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9.5, 8.0), constrained_layout=True)
    truth = predictions["bilstm"].truth
    ax.plot(truth[:, 1], truth[:, 0], color=TRUE_COLOR, linewidth=2.8, label="Ground truth")
    ax.scatter(truth[0, 1], truth[0, 0], color=TRUE_COLOR, s=40, marker="o", zorder=5)
    ax.scatter(truth[-1, 1], truth[-1, 0], color=TRUE_COLOR, s=42, marker="s", zorder=5)

    for model in MODEL_ORDER:
        item = predictions[model]
        ax.plot(
            item.predictions[:, 1],
            item.predictions[:, 0],
            linewidth=1.9,
            color=MODEL_COLORS[model],
            alpha=0.95,
            label=f"{MODEL_LABELS[model]} ({item.metrics_row['position_rmse_m']:.1f} m)",
        )

    _set_common_map_style(ax)
    ax.set_title(
        f"2024-{case.month} {case.group} {case.trajectory_id} | {case.percentile_label} case\n"
        "Ground truth vs one-step-ahead trajectory predictions",
        fontsize=13,
    )
    ax.legend(frameon=False, fontsize=10, loc="best")
    path = output_dir / f"{month_tag(case.month)}_{case.group}_{case.trajectory_id}_overlay.png"
    fig.savefig(path, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_model_grid(case: CaseSelection, predictions: dict[str, ModelPrediction], output_dir: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 10.5), constrained_layout=True)
    truth = predictions["bilstm"].truth

    for ax, model in zip(axes.flat, MODEL_ORDER):
        item = predictions[model]
        ax.plot(truth[:, 1], truth[:, 0], color=TRUE_COLOR, linewidth=2.6, label="Ground truth")
        ax.plot(
            item.predictions[:, 1],
            item.predictions[:, 0],
            color=MODEL_COLORS[model],
            linewidth=2.1,
            label="Prediction",
        )
        ax.scatter(truth[0, 1], truth[0, 0], color=TRUE_COLOR, s=28, marker="o", zorder=5)
        ax.scatter(truth[-1, 1], truth[-1, 0], color=TRUE_COLOR, s=30, marker="s", zorder=5)
        _set_common_map_style(ax)
        ax.set_title(
            f"{MODEL_LABELS[model]} | Pos RMSE {item.metrics_row['position_rmse_m']:.1f} m\n"
            f"COG {item.metrics_row['cog_rmse_deg']:.1f} deg | SOG {item.metrics_row['sog_rmse_knots']:.3f} kn",
            fontsize=11,
        )
        ax.legend(frameon=False, fontsize=9, loc="best")

    fig.suptitle(
        f"2024-{case.month} {case.group} {case.trajectory_id} | Model-by-model trajectory comparison",
        fontsize=15,
    )
    path = output_dir / f"{month_tag(case.month)}_{case.group}_{case.trajectory_id}_grid.png"
    fig.savefig(path, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_position_error_curve(case: CaseSelection, predictions: dict[str, ModelPrediction], output_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10.5, 5.6), constrained_layout=True)
    for model in MODEL_ORDER:
        item = predictions[model]
        steps = np.arange(1, len(item.per_step_position_error_m) + 1)
        ax.plot(
            steps,
            item.per_step_position_error_m,
            linewidth=1.9,
            color=MODEL_COLORS[model],
            label=f"{MODEL_LABELS[model]}",
        )
    ax.set_title(
        f"2024-{case.month} {case.group} {case.trajectory_id} | Stepwise position error",
        fontsize=13,
    )
    ax.set_xlabel("Prediction step")
    ax.set_ylabel("Position error (m)")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, ncol=4)
    path = output_dir / f"{month_tag(case.month)}_{case.group}_{case.trajectory_id}_position_error.png"
    fig.savefig(path, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return path


def build_summary_markdown(case_rows: list[dict[str, object]], output_root: Path) -> Path:
    lines = [
        "# 2024 Four-Model Trajectory Prediction Showcase",
        "",
        "These plots reconstruct one-step-ahead offline predictions from saved model weights.",
        "Each case is selected from grouped Bi-LSTM offline results to represent low / medium / high difficulty trajectories.",
        "",
        "## Selected Cases",
        "",
        "| Month | Case | Group | Trajectory ID | Reference difficulty | Steps | Overlay | Grid | Error curve |",
        "| --- | --- | --- | --- | --- | ---: | --- | --- | --- |",
    ]
    for row in case_rows:
        lines.append(
            f"| 2024-{row['month']} | {row['percentile_label']} | {row['group']} | {row['trajectory_id']} | "
            f"{row['reference_position_rmse_m']:.1f} m | {row['n_steps']} | "
            f"[overlay]({row['overlay_relpath']}) | [grid]({row['grid_relpath']}) | [error]({row['error_relpath']}) |"
        )
    lines.extend(
        [
            "",
            "## Interpretation Guide",
            "",
            "- `overlay`: one chart with ground truth and all four model prediction paths.",
            "- `grid`: four-panel comparison, one model per panel, with metrics shown in the title.",
            "- `position_error`: per-step position error curve, useful for seeing whether a model drifts or stays stable over time.",
            "",
            "## Reading Notes",
            "",
            "- Ground truth is the black line.",
            "- Predicted paths are one-step-ahead offline predictions aligned to the true next-step targets.",
            "- These figures are designed for thesis figures and defense slides where the audience needs a direct visual answer to `which model follows the trajectory better?`",
        ]
    )
    path = output_root / "README_prediction_showcases.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def generate_showcases(months: list[str], percentiles: list[tuple[str, float]]) -> None:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    case_rows: list[dict[str, object]] = []

    for month in months:
        month_output = OUTPUT_ROOT / month_tag(month)
        month_output.mkdir(parents=True, exist_ok=True)
        sequences_by_group = load_sequences(month)
        cases = select_cases_for_month(month, percentiles=percentiles)

        for case in cases:
            predictions = reconstruct_case_predictions(case, sequences_by_group)
            overlay = plot_overlay(case, predictions, month_output)
            grid = plot_model_grid(case, predictions, month_output)
            error_curve = plot_position_error_curve(case, predictions, month_output)
            case_rows.append(
                {
                    "month": case.month,
                    "case_rank": case.case_rank,
                    "percentile_label": case.percentile_label,
                    "group": case.group,
                    "trajectory_id": case.trajectory_id,
                    "reference_model": case.reference_model,
                    "reference_fold": case.reference_fold,
                    "reference_position_rmse_m": case.reference_position_rmse_m,
                    "n_steps": case.n_steps,
                    "overlay_relpath": overlay.relative_to(OUTPUT_ROOT).as_posix(),
                    "grid_relpath": grid.relative_to(OUTPUT_ROOT).as_posix(),
                    "error_relpath": error_curve.relative_to(OUTPUT_ROOT).as_posix(),
                }
            )

    selected_cases = pd.DataFrame.from_records(case_rows)
    selected_cases.to_csv(OUTPUT_ROOT / "selected_cases.csv", index=False)
    build_summary_markdown(case_rows, OUTPUT_ROOT)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate four-model trajectory prediction showcase plots.")
    parser.add_argument(
        "--months",
        nargs="+",
        default=["06", "05"],
        help="Months to visualize, e.g. 06 05.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    percentiles = [("Low error", 0.20), ("Median", 0.50), ("High error", 0.85)]
    generate_showcases(months=args.months, percentiles=percentiles)


if __name__ == "__main__":
    main()
