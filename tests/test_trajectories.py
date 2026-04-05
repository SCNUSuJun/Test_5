from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from marinecadastre_ais_pipeline.trajectories import _split_by_nan_runs, _split_by_time_gap, build_trajectories


def test_time_gap_split_precedes_nan_split() -> None:
    base = pd.Timestamp("2023-01-01T00:00:00Z")
    frame = pd.DataFrame(
        {
            "BaseDateTime": [base, base + timedelta(seconds=60), base + timedelta(seconds=600)],
            "COG": [0.0, np.nan, np.nan],
        }
    )
    segments = _split_by_time_gap(frame, gap_seconds=120)
    assert len(segments) == 2
    nan_segments = _split_by_nan_runs(segments[0], column="COG", max_run=10)
    assert len(nan_segments) == 1


def test_build_trajectories_interpolates_and_downsamples(make_config, tmp_path: Path) -> None:
    config = make_config()
    config.paths.filtered_points_dir.mkdir(parents=True, exist_ok=True)
    base = pd.Timestamp("2023-01-01T00:00:00Z")
    offsets = list(range(0, 1801, 120))
    frame = pd.DataFrame(
        {
            "MMSI": [123456789] * len(offsets),
            "BaseDateTime": [base + timedelta(seconds=offset) for offset in offsets],
            "LAT": np.linspace(33.7000, 33.7030, len(offsets)),
            "LON": np.linspace(-118.2000, -118.1970, len(offsets)),
            "SOG": np.linspace(5.0, 5.6, len(offsets)),
            "COG": np.linspace(5.0, 20.0, len(offsets)),
            "VesselType": [70] * len(offsets),
            "TransceiverClass": ["A"] * len(offsets),
            "source_date": [pd.Timestamp("2023-01-01")] * len(offsets),
        }
    )
    frame.to_parquet(config.paths.filtered_points_dir / "AIS_2023_01_01.parquet", index=False)

    build_trajectories(config)
    trajectories = pd.read_parquet(config.paths.trajectories_path)
    assert len(trajectories) == 1
    row = trajectories.iloc[0]
    assert row["n_raw_points"] == len(offsets)
    assert row["n_steps"] >= 15
    assert len(row["lat_seq"]) == row["n_steps"]
    assert len(row["x_seq"]) == row["n_steps"]
