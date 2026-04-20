from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd

from marinecadastre_ais_pipeline.common import ensure_dir, read_json, write_json


RESERVED_TOP_LEVEL = {
    "_namespaced",
    "training_manifest.json",
    "trajectory_metrics.csv",
    "evaluation_summary.csv",
    "rolling_online_metrics.csv",
    "rolling_online_summary.csv",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="merge-training-namespaces")
    parser.add_argument("--root", default=".")
    parser.add_argument("--months", nargs="*", default=[f"{month:02d}" for month in range(1, 13)])
    parser.add_argument("--project-prefix", default="lalb_2024")
    parser.add_argument("--namespaces", nargs="*", default=["gru_baseline", "rnn_baseline"])
    return parser


def merge_manifest_with_existing(existing: dict[str, object], current: dict[str, object]) -> dict[str, object]:
    merged: dict[str, object] = {
        "device": current.get("device", existing.get("device")),
        "groups": {},
    }
    existing_groups = existing.get("groups", {})
    current_groups = current.get("groups", {})

    ordered_group_names: list[str] = []
    for source in (existing_groups, current_groups):
        for group_name in source:
            if group_name not in ordered_group_names:
                ordered_group_names.append(group_name)

    merged_groups: dict[str, object] = {}
    for group_name in ordered_group_names:
        existing_group = existing_groups.get(group_name, {})
        current_group = current_groups.get(group_name, {})
        merged_models = dict(existing_group.get("models", {}))
        merged_models.update(current_group.get("models", {}))
        merged_groups[group_name] = {
            "trajectory_ids": current_group.get(
                "trajectory_ids",
                existing_group.get("trajectory_ids", []),
            ),
            "models": merged_models,
        }

    merged["groups"] = merged_groups
    return merged


def merge_metrics_files(paths: list[Path]) -> pd.DataFrame:
    frames = [pd.read_csv(path) for path in paths if path.exists()]
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True)
    return combined.drop_duplicates().reset_index(drop=True)


def rebuild_summary(metrics: pd.DataFrame) -> pd.DataFrame:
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
    return summary


def copy_namespace_model_dirs(namespace_dir: Path, training_dir: Path) -> None:
    for child in namespace_dir.iterdir():
        if child.name in RESERVED_TOP_LEVEL:
            continue
        if not child.is_dir():
            continue
        destination = training_dir / child.name
        shutil.copytree(child, destination, dirs_exist_ok=True)


def merge_month(root: Path, tag: str, namespaces: list[str]) -> None:
    training_dir = ensure_dir(root / "data" / "outputs" / tag / "training")
    namespaced_root = training_dir / "_namespaced"

    manifests: list[dict[str, object]] = []
    metrics_paths: list[Path] = []

    base_manifest = training_dir / "training_manifest.json"
    base_metrics = training_dir / "trajectory_metrics.csv"
    if base_manifest.exists():
        manifests.append(read_json(base_manifest))
    if base_metrics.exists():
        metrics_paths.append(base_metrics)

    for namespace in namespaces:
        namespace_dir = namespaced_root / namespace
        if not namespace_dir.exists():
            continue
        namespace_manifest = namespace_dir / "training_manifest.json"
        namespace_metrics = namespace_dir / "trajectory_metrics.csv"
        if namespace_manifest.exists():
            manifests.append(read_json(namespace_manifest))
        if namespace_metrics.exists():
            metrics_paths.append(namespace_metrics)
        copy_namespace_model_dirs(namespace_dir, training_dir)

    if manifests:
        merged_manifest = manifests[0]
        for manifest in manifests[1:]:
            merged_manifest = merge_manifest_with_existing(merged_manifest, manifest)
        write_json(training_dir / "training_manifest.json", merged_manifest)

    merged_metrics = merge_metrics_files(metrics_paths)
    if not merged_metrics.empty:
        merged_metrics.to_csv(training_dir / "trajectory_metrics.csv", index=False)
        rebuild_summary(merged_metrics).to_csv(training_dir / "evaluation_summary.csv", index=False)


def main() -> None:
    args = build_parser().parse_args()
    root = Path(args.root).resolve()
    for month in args.months:
        tag = f"{args.project_prefix}_{month}"
        merge_month(root, tag, list(args.namespaces))


if __name__ == "__main__":
    main()
