from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from marinecadastre_ais_pipeline.evaluation import evaluate_models
from marinecadastre_ais_pipeline.training import train_models


def _sequence(lat_start: float, lon_start: float) -> dict[str, list[float]]:
    lat = np.linspace(lat_start, lat_start + 0.01, 6)
    lon = np.linspace(lon_start, lon_start + 0.01, 6)
    cog = np.linspace(5.0, 15.0, 6)
    sog = np.linspace(4.0, 6.0, 6)
    return {
        "lat_seq": lat.tolist(),
        "lon_seq": lon.tolist(),
        "cog_seq": cog.tolist(),
        "sog_seq": sog.tolist(),
    }


def test_train_and_evaluate_minimal_pipeline(make_config, tmp_path: Path) -> None:
    config = make_config()
    config.training.models = ["lstm"]
    config.training.online_models = ["lstm"]
    config.training.global_baseline_enabled = True
    config.training.global_baseline_models = ["lstm"]
    config.training.global_baseline_online_models = ["lstm"]
    config.evaluation.rolling_enabled = True
    config.evaluation.rolling_models = ["lstm"]
    config.evaluation.rolling_horizons = [2]
    config.evaluation.rolling_warmup_steps = 2
    config.evaluation.rolling_history_steps = 4
    config.training.epochs = 1
    config.training.folds = 2

    config.paths.clustering_dir.mkdir(parents=True, exist_ok=True)
    config.paths.review_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for index, cluster_id in enumerate([0, 0, 1, 1], start=1):
        seq = _sequence(33.7 + 0.01 * index, -118.2 + 0.01 * index)
        rows.append(
            {
                "trajectory_id": f"traj_{index}",
                "mmsi": 1000 + index,
                "vessel_type": 70,
                "start_time": pd.Timestamp("2023-01-01T00:00:00Z"),
                "end_time": pd.Timestamp("2023-01-01T00:10:00Z"),
                "time_step_seconds": 120,
                "n_raw_points": 10,
                "n_steps": 6,
                "cluster_id": cluster_id,
                "is_outlier": False,
                "x_seq": list(np.linspace(0, 10, 6)),
                "y_seq": list(np.linspace(0, 10, 6)),
                **seq,
            }
        )
    pd.DataFrame(rows).to_parquet(config.paths.clustering_dir / "clustered_trajectories.parquet", index=False)
    (config.paths.review_dir / "group_mapping.yaml").write_text(
        "groups:\n  group_a: [0]\n  group_b: [1]\n",
        encoding="utf-8",
    )

    train_models(config)
    evaluate_models(config)

    history = pd.read_csv(config.paths.training_dir / "group_a" / "lstm" / "fold_1" / "history.csv")
    assert "val_loss" in history.columns
    global_history = pd.read_csv(config.paths.training_dir / "global" / "lstm" / "fold_1" / "history.csv")
    assert "val_loss" in global_history.columns

    summary_path = config.paths.training_dir / "evaluation_summary.csv"
    summary = pd.read_csv(summary_path)
    assert not summary.empty
    assert set(summary["protocol"]) == {"offline", "online"}
    assert "global" in set(summary["group"])
    rolling_summary_path = config.paths.training_dir / "rolling_online_summary.csv"
    rolling_summary = pd.read_csv(rolling_summary_path)
    assert not rolling_summary.empty
    assert set(rolling_summary["protocol"]) == {"rolling_online"}
    assert set(rolling_summary["horizon_steps"]) == {2}


def test_train_global_baseline_can_reuse_existing_group_folds(make_config, tmp_path: Path) -> None:
    config = make_config()
    config.training.models = ["lstm"]
    config.training.online_models = ["lstm"]
    config.training.epochs = 1
    config.training.folds = 2
    config.evaluation.rolling_enabled = False

    config.paths.clustering_dir.mkdir(parents=True, exist_ok=True)
    config.paths.review_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for index, cluster_id in enumerate([0, 0, 1, 1], start=1):
        seq = _sequence(33.7 + 0.01 * index, -118.2 + 0.01 * index)
        rows.append(
            {
                "trajectory_id": f"traj_{index}",
                "mmsi": 1000 + index,
                "vessel_type": 70,
                "start_time": pd.Timestamp("2023-01-01T00:00:00Z"),
                "end_time": pd.Timestamp("2023-01-01T00:10:00Z"),
                "time_step_seconds": 120,
                "n_raw_points": 10,
                "n_steps": 6,
                "cluster_id": cluster_id,
                "is_outlier": False,
                "x_seq": list(np.linspace(0, 10, 6)),
                "y_seq": list(np.linspace(0, 10, 6)),
                **seq,
            }
        )
    pd.DataFrame(rows).to_parquet(config.paths.clustering_dir / "clustered_trajectories.parquet", index=False)
    (config.paths.review_dir / "group_mapping.yaml").write_text(
        "groups:\n  group_a: [0]\n  group_b: [1]\n",
        encoding="utf-8",
    )

    train_models(config)

    config.training.global_baseline_enabled = True
    config.training.global_baseline_models = ["lstm"]
    config.training.global_baseline_online_models = ["lstm"]
    config.training.skip_existing_folds = True

    train_models(config)
    evaluate_models(config)

    manifest = json.loads((config.paths.training_dir / "training_manifest.json").read_text())
    assert "global" in manifest["groups"]
    assert (config.paths.training_dir / "global" / "lstm" / "fold_1" / "model.pt").exists()
