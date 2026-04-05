from __future__ import annotations

import numpy as np

from marinecadastre_ais_pipeline.clustering import TrajectoryRecord, _candidate_pair, _lcss_distance, _relabel_and_mark_outliers


def _record(name: str, x: list[float], y: list[float], sector: int = 0) -> TrajectoryRecord:
    arr_x = np.asarray(x, dtype=float)
    arr_y = np.asarray(y, dtype=float)
    return TrajectoryRecord(
        trajectory_id=name,
        x=arr_x,
        y=arr_y,
        lat=arr_y,
        lon=arr_x,
        n_steps=len(arr_x),
        start_grid=(0, 0),
        end_grid=(0, 0),
        sector=sector,
    )


def test_lcss_distance_identical_and_far(make_config) -> None:
    a = _record("a", [0, 10, 20], [0, 0, 0])
    b = _record("b", [0, 10, 20], [0, 0, 0])
    c = _record("c", [1000, 1010, 1020], [1000, 1000, 1000])
    assert _lcss_distance(a, b, epsilon_m=5.0, delta_steps=5) == 0.0
    assert _lcss_distance(a, c, epsilon_m=5.0, delta_steps=5) == 1.0


def test_candidate_pair_and_outlier_relabel(make_config) -> None:
    config = make_config()
    a = _record("a", [0, 10, 20], [0, 0, 0], sector=0)
    b = _record("b", [5, 15, 25], [0, 0, 0], sector=1)
    c = _record("c", [5, 15, 25], [0, 0, 0], sector=4)
    assert _candidate_pair(a, b, config) is True
    assert _candidate_pair(a, c, config) is False
    relabeled = _relabel_and_mark_outliers(np.asarray([0, 0, 1]), min_cluster_size=2)
    assert relabeled.tolist() == [0, 0, -1]
