from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .common import ensure_dir
from .config import PipelineConfig

LOGGER = logging.getLogger(__name__)


def _load_clustered(config: PipelineConfig) -> pd.DataFrame:
    path = config.paths.clustering_dir / "clustered_trajectories.parquet"
    if not path.exists():
        raise FileNotFoundError(f"Clustered trajectories not found at {path}. Run cluster-trajectories first.")
    return pd.read_parquet(path)


def _plot_cluster_map(frame: pd.DataFrame, output_path: Path) -> None:
    plt.figure(figsize=(12, 10))
    unique_clusters = sorted(frame["cluster_id"].unique().tolist())
    cmap = plt.get_cmap("tab20", max(len(unique_clusters), 1))
    for idx, cluster_id in enumerate(unique_clusters):
        subset = frame[frame["cluster_id"] == cluster_id]
        color = "lightgray" if cluster_id < 0 else cmap(idx)
        label = "outlier" if cluster_id < 0 else f"cluster_{cluster_id}"
        for row in subset.itertuples(index=False):
            plt.plot(row.lon_seq, row.lat_seq, color=color, alpha=0.25, linewidth=1.0)
        if not subset.empty:
            sample = subset.iloc[0]
            plt.plot(sample.lon_seq, sample.lat_seq, color=color, label=label, linewidth=2.0)
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title("Cluster Spatial Distribution")
    plt.legend(loc="best", fontsize=8)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


def _plot_representatives(frame: pd.DataFrame, output_path: Path, max_per_cluster: int) -> None:
    positive_clusters = [cluster_id for cluster_id in sorted(frame["cluster_id"].unique()) if cluster_id >= 0]
    n_clusters = len(positive_clusters)
    if n_clusters == 0:
        plt.figure(figsize=(6, 4))
        plt.text(0.5, 0.5, "No non-outlier clusters available", ha="center", va="center")
        plt.tight_layout()
        plt.savefig(output_path, dpi=200)
        plt.close()
        return

    ncols = min(3, n_clusters)
    nrows = int(np.ceil(n_clusters / ncols))
    fig, axes = plt.subplots(nrows=nrows, ncols=ncols, figsize=(5 * ncols, 4 * nrows), squeeze=False)
    for axis in axes.ravel():
        axis.set_axis_off()

    for axis, cluster_id in zip(axes.ravel(), positive_clusters):
        subset = frame[frame["cluster_id"] == cluster_id].head(max_per_cluster)
        axis.set_axis_on()
        for row in subset.itertuples(index=False):
            axis.plot(row.lon_seq, row.lat_seq, linewidth=1.2, alpha=0.8)
        axis.set_title(f"cluster_{cluster_id} (n={len(frame[frame['cluster_id'] == cluster_id])})")
        axis.set_xlabel("Lon")
        axis.set_ylabel("Lat")
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close(fig)


def _write_group_mapping_template(config: PipelineConfig, frame: pd.DataFrame) -> None:
    path = config.paths.review_dir / "group_mapping.yaml"
    if path.exists():
        return
    cluster_ids = [int(cluster_id) for cluster_id in sorted(frame["cluster_id"].unique().tolist()) if cluster_id >= 0]
    lines = [
        "# Fill cluster IDs into direction groups before running train-models.",
        "groups:",
        "  group_a: []",
        "  group_b: []",
        "  group_c: []",
        "",
        f"# Available non-outlier clusters: {cluster_ids}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_cluster_review(config: PipelineConfig) -> None:
    ensure_dir(config.paths.review_dir)
    frame = _load_clustered(config)

    summary = (
        frame.groupby("cluster_id")
        .agg(
            n_trajectories=("trajectory_id", "count"),
            mean_steps=("n_steps", "mean"),
            dominant_vessel_type=("vessel_type", lambda values: int(pd.Series(values).mode().iloc[0])),
        )
        .reset_index()
        .sort_values("cluster_id")
    )
    summary.to_csv(config.paths.review_dir / "cluster_summary.csv", index=False)
    _plot_cluster_map(frame, config.paths.review_dir / "cluster_map.png")
    _plot_representatives(
        frame,
        config.paths.review_dir / "representative_tracks.png",
        config.review.max_representatives_per_cluster,
    )
    _write_group_mapping_template(config, frame)
    LOGGER.info("Exported cluster review artifacts to %s", config.paths.review_dir)
