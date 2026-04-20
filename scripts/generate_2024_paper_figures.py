from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "data" / "outputs"
FIG_ROOT = OUTPUTS / "paper_figures_2024"
MONTHS = [f"{month:02d}" for month in range(1, 13)]
GROUP_ORDER = ["group_a", "group_b", "group_c", "global"]
MODEL_ORDER = ["lstm", "gru", "rnn", "bilstm"]
MODEL_LABELS = {
    "lstm": "LSTM",
    "gru": "GRU",
    "rnn": "RNN",
    "bilstm": "Bi-LSTM",
}
MONTH_LABELS = [f"2024-{month}" for month in MONTHS]


def ensure_dirs() -> None:
    for subdir in [
        FIG_ROOT / "history",
        FIG_ROOT / "rmse",
        FIG_ROOT / "trajectory_metrics",
        FIG_ROOT / "cluster_sizes",
    ]:
        subdir.mkdir(parents=True, exist_ok=True)


def month_dir(month: str) -> Path:
    return OUTPUTS / f"lalb_2024_{month}"


def read_manifest_sizes(month: str) -> dict[str, int]:
    manifest_path = month_dir(month) / "training" / "training_manifest.json"
    payload = json.loads(manifest_path.read_text())
    result: dict[str, int] = {}
    for group_name, group_payload in payload.get("groups", {}).items():
        result[group_name] = len(group_payload.get("trajectory_ids", []))
    return result


def plot_history_overview(month: str) -> None:
    base = month_dir(month) / "training"
    fig, axes = plt.subplots(
        nrows=len(MODEL_ORDER),
        ncols=len(GROUP_ORDER),
        figsize=(5.2 * len(GROUP_ORDER), 3.1 * len(MODEL_ORDER)),
        constrained_layout=True,
        sharex=False,
        sharey=False,
    )
    axes = np.asarray(axes).reshape(len(MODEL_ORDER), len(GROUP_ORDER))

    for row, model in enumerate(MODEL_ORDER):
        for col, group in enumerate(GROUP_ORDER):
            ax = axes[row, col]
            model_dir = base / group / model
            if not model_dir.exists():
                ax.axis("off")
                continue

            train_frames = []
            val_frames = []
            for fold_dir in sorted(model_dir.glob("fold_*")):
                history_path = fold_dir / "history.csv"
                if not history_path.exists():
                    continue
                df = pd.read_csv(history_path)
                if df.empty:
                    continue
                df = df.sort_values("epoch")
                ax.plot(df["epoch"], df["train_loss"], color="#1f77b4", alpha=0.18, linewidth=1)
                ax.plot(df["epoch"], df["val_loss"], color="#d62728", alpha=0.18, linewidth=1)
                train_frames.append(df[["epoch", "train_loss"]].rename(columns={"train_loss": fold_dir.name}))
                val_frames.append(df[["epoch", "val_loss"]].rename(columns={"val_loss": fold_dir.name}))

            if train_frames and val_frames:
                train_merged = train_frames[0]
                for frame in train_frames[1:]:
                    train_merged = train_merged.merge(frame, on="epoch", how="outer")
                val_merged = val_frames[0]
                for frame in val_frames[1:]:
                    val_merged = val_merged.merge(frame, on="epoch", how="outer")

                train_merged = train_merged.sort_values("epoch")
                val_merged = val_merged.sort_values("epoch")
                train_mean = train_merged.drop(columns=["epoch"]).mean(axis=1, skipna=True)
                val_mean = val_merged.drop(columns=["epoch"]).mean(axis=1, skipna=True)
                ax.plot(train_merged["epoch"], train_mean, color="#1f77b4", linewidth=2.2, label="train mean")
                ax.plot(val_merged["epoch"], val_mean, color="#d62728", linewidth=2.2, label="val mean")

            ax.set_title(f"{group} / {MODEL_LABELS.get(model, model.upper())}", fontsize=11)
            ax.set_xlabel("Epoch")
            ax.set_ylabel("Loss")
            ax.grid(alpha=0.25)
            if row == 0 and col == 0:
                ax.legend(frameon=False, fontsize=9)

    fig.suptitle(f"2024-{month} Train/Val Loss Overview by Group and Model", fontsize=16)
    fig.savefig(FIG_ROOT / "history" / f"lalb_2024_{month}_loss_overview.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def compute_grouped_global_monthly_summary() -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for month in MONTHS:
        df = pd.read_csv(month_dir(month) / "training" / "trajectory_metrics.csv")
        df = df[df["protocol"] == "offline"].copy()
        sizes = read_manifest_sizes(month)

        for model in MODEL_ORDER:
            global_df = df[(df["group"] == "global") & (df["model"] == model)]
            if not global_df.empty:
                records.append(
                    {
                        "month": month,
                        "scope": "global",
                        "model": model,
                        "position_rmse_m": global_df["position_rmse_m"].mean(),
                        "cog_rmse_deg": global_df["cog_rmse_deg"].mean(),
                        "sog_rmse_knots": global_df["sog_rmse_knots"].mean(),
                    }
                )

            grouped_parts = []
            total_weight = 0
            for group in ["group_a", "group_b", "group_c"]:
                part = df[(df["group"] == group) & (df["model"] == model)]
                if part.empty:
                    continue
                weight = sizes.get(group, len(part))
                grouped_parts.append(
                    {
                        "weight": weight,
                        "position_rmse_m": part["position_rmse_m"].mean(),
                        "cog_rmse_deg": part["cog_rmse_deg"].mean(),
                        "sog_rmse_knots": part["sog_rmse_knots"].mean(),
                    }
                )
                total_weight += weight

            if grouped_parts and total_weight > 0:
                records.append(
                    {
                        "month": month,
                        "scope": "grouped",
                        "model": model,
                        "position_rmse_m": sum(item["position_rmse_m"] * item["weight"] for item in grouped_parts) / total_weight,
                        "cog_rmse_deg": sum(item["cog_rmse_deg"] * item["weight"] for item in grouped_parts) / total_weight,
                        "sog_rmse_knots": sum(item["sog_rmse_knots"] * item["weight"] for item in grouped_parts) / total_weight,
                    }
                )
    return pd.DataFrame.from_records(records)


def plot_grouped_vs_global_rmse(summary_df: pd.DataFrame) -> None:
    metrics = [
        ("position_rmse_m", "Position RMSE (m)"),
        ("cog_rmse_deg", "COG RMSE (deg)"),
        ("sog_rmse_knots", "SOG RMSE (knots)"),
    ]
    colors = {"grouped": "#1f77b4", "global": "#ff7f0e"}

    fig, axes = plt.subplots(
        nrows=len(metrics),
        ncols=len(MODEL_ORDER),
        figsize=(5.5 * len(MODEL_ORDER), 4.2 * len(metrics)),
        constrained_layout=True,
    )
    axes = np.asarray(axes).reshape(len(metrics), len(MODEL_ORDER))
    x = np.arange(len(MONTHS))
    width = 0.36

    for row, (metric, ylabel) in enumerate(metrics):
        for col, model in enumerate(MODEL_ORDER):
            ax = axes[row, col]
            data = summary_df[summary_df["model"] == model]
            if data.empty:
                ax.axis("off")
                continue
            grouped = data[data["scope"] == "grouped"].set_index("month").reindex(MONTHS)
            global_df = data[data["scope"] == "global"].set_index("month").reindex(MONTHS)

            ax.bar(x - width / 2, grouped[metric], width=width, label="grouped", color=colors["grouped"])
            ax.bar(x + width / 2, global_df[metric], width=width, label="global", color=colors["global"])
            ax.set_title(f"{MODEL_LABELS.get(model, model.upper())} / {ylabel}")
            ax.set_xticks(x)
            ax.set_xticklabels(MONTH_LABELS, rotation=45, ha="right")
            ax.set_ylabel(ylabel)
            ax.grid(axis="y", alpha=0.25)
            if row == 0 and col == 0:
                ax.legend(frameon=False)

    fig.suptitle("2024 Monthly Grouped vs Global RMSE Comparison (Offline)", fontsize=17)
    fig.savefig(FIG_ROOT / "rmse" / "grouped_vs_global_monthly_rmse.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_trajectory_metric_boxplots() -> None:
    metric_specs = [
        ("position_rmse_m", "Position RMSE (m)"),
        ("cog_rmse_deg", "COG RMSE (deg)"),
        ("sog_rmse_knots", "SOG RMSE (knots)"),
    ]

    for metric, ylabel in metric_specs:
        ncols = 2
        nrows = math.ceil(len(MODEL_ORDER) / ncols)
        fig, axes = plt.subplots(
            nrows=nrows,
            ncols=ncols,
            figsize=(12 * ncols, 5 * nrows),
            constrained_layout=True,
        )
        axes = np.asarray(axes).reshape(nrows, ncols)
        flat_axes = list(axes.flat)
        for col, model in enumerate(MODEL_ORDER):
            ax = flat_axes[col]
            positions = []
            data = []
            labels = []
            colors = []
            current = 1

            for month in MONTHS:
                df = pd.read_csv(month_dir(month) / "training" / "trajectory_metrics.csv")
                df = df[(df["protocol"] == "offline") & (df["model"] == model)]
                grouped_vals = df[df["group"].isin(["group_a", "group_b", "group_c"])][metric].values
                global_vals = df[df["group"] == "global"][metric].values
                if len(grouped_vals) == 0 or len(global_vals) == 0:
                    continue
                data.extend([grouped_vals, global_vals])
                positions.extend([current, current + 0.8])
                labels.extend([f"{month}\nG", f"{month}\nGL"])
                colors.extend(["#1f77b4", "#ff7f0e"])
                current += 2.2

            if not data:
                ax.axis("off")
                continue

            box = ax.boxplot(
                data,
                positions=positions,
                widths=0.6,
                patch_artist=True,
                showfliers=False,
                medianprops={"color": "black", "linewidth": 1.2},
            )
            for patch, color in zip(box["boxes"], colors):
                patch.set_facecolor(color)
                patch.set_alpha(0.7)

            ax.set_title(f"{MODEL_LABELS.get(model, model.upper())} / {ylabel}")
            ax.set_ylabel(ylabel)
            ax.set_xticks(positions)
            ax.set_xticklabels(labels, fontsize=8)
            ax.grid(axis="y", alpha=0.25)

        for extra_ax in flat_axes[len(MODEL_ORDER) :]:
            extra_ax.axis("off")

        fig.suptitle(f"2024 Trajectory-Level {ylabel}: Grouped vs Global Boxplots", fontsize=17)
        fig.savefig(
            FIG_ROOT / "trajectory_metrics" / f"{metric}_grouped_vs_global_boxplot.png",
            dpi=220,
            bbox_inches="tight",
        )
        plt.close(fig)


def plot_cluster_size_bars(month: str) -> None:
    df = pd.read_csv(month_dir(month) / "review" / "cluster_summary.csv")
    df = df.sort_values("n_trajectories", ascending=False).reset_index(drop=True)
    colors = ["#d62728" if cluster_id == -1 else "#1f77b4" for cluster_id in df["cluster_id"]]

    fig, ax = plt.subplots(figsize=(16, 7), constrained_layout=True)
    ax.bar(df["cluster_id"].astype(str), df["n_trajectories"], color=colors)
    ax.set_title(f"2024-{month} Cluster Size Distribution")
    ax.set_xlabel("Cluster ID")
    ax.set_ylabel("Number of trajectories")
    ax.grid(axis="y", alpha=0.25)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.savefig(FIG_ROOT / "cluster_sizes" / f"lalb_2024_{month}_cluster_sizes.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    ensure_dirs()
    for month in MONTHS:
        plot_history_overview(month)
        plot_cluster_size_bars(month)
    summary_df = compute_grouped_global_monthly_summary()
    plot_grouped_vs_global_rmse(summary_df)
    plot_trajectory_metric_boxplots()
    summary_df.to_csv(FIG_ROOT / "rmse" / "grouped_vs_global_monthly_rmse_source.csv", index=False)


if __name__ == "__main__":
    main()
