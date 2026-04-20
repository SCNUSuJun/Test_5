from __future__ import annotations

import itertools
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import ArpackError
from scipy.sparse.linalg import eigsh
from scipy.linalg import eigh
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from .common import ensure_dir, write_json
from .config import PipelineConfig
from .geo import circular_sector_distance, heading_sector

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class TrajectoryRecord:
    trajectory_id: str
    x: np.ndarray
    y: np.ndarray
    lat: np.ndarray
    lon: np.ndarray
    n_steps: int
    start_grid: tuple[int, int]
    end_grid: tuple[int, int]
    sector: int


def _load_trajectories(config: PipelineConfig) -> pd.DataFrame:
    if not config.paths.trajectories_path.exists():
        raise FileNotFoundError(
            f"Trajectory file {config.paths.trajectories_path} not found. Run build-trajectories first."
        )
    return pd.read_parquet(config.paths.trajectories_path)


def _to_array(values: object) -> np.ndarray:
    return np.asarray(values, dtype=float)


def _build_records(frame: pd.DataFrame, config: PipelineConfig) -> list[TrajectoryRecord]:
    grid_size = config.clustering.grid_size_meters
    n_sectors = config.clustering.direction_sectors
    records: list[TrajectoryRecord] = []
    for row in frame.itertuples(index=False):
        x = _to_array(row.x_seq)
        y = _to_array(row.y_seq)
        records.append(
            TrajectoryRecord(
                trajectory_id=str(row.trajectory_id),
                x=x,
                y=y,
                lat=_to_array(row.lat_seq),
                lon=_to_array(row.lon_seq),
                n_steps=int(row.n_steps),
                start_grid=(int(np.floor(x[0] / grid_size)), int(np.floor(y[0] / grid_size))),
                end_grid=(int(np.floor(x[-1] / grid_size)), int(np.floor(y[-1] / grid_size))),
                sector=heading_sector(float(x[0]), float(y[0]), float(x[-1]), float(y[-1]), n_sectors),
            )
        )
    return records


def _candidate_pair(a: TrajectoryRecord, b: TrajectoryRecord, config: PipelineConfig) -> bool:
    start_ok = max(abs(a.start_grid[0] - b.start_grid[0]), abs(a.start_grid[1] - b.start_grid[1])) <= 1
    end_ok = max(abs(a.end_grid[0] - b.end_grid[0]), abs(a.end_grid[1] - b.end_grid[1])) <= 1
    sector_ok = circular_sector_distance(a.sector, b.sector, config.clustering.direction_sectors) <= 1
    smaller = min(a.n_steps, b.n_steps)
    larger = max(a.n_steps, b.n_steps)
    length_ratio = smaller / larger if larger else 0.0
    length_ok = config.clustering.length_ratio_min <= length_ratio <= config.clustering.length_ratio_max
    return start_ok and end_ok and sector_ok and length_ok


def _candidate_pairs(records: list[TrajectoryRecord], config: PipelineConfig) -> list[tuple[int, int]]:
    bucket_map: dict[tuple[int, int, int, int, int], list[int]] = {}
    for idx, record in enumerate(records):
        key = (
            record.start_grid[0],
            record.start_grid[1],
            record.end_grid[0],
            record.end_grid[1],
            record.sector,
        )
        bucket_map.setdefault(key, []).append(idx)

    seen: set[tuple[int, int]] = set()
    candidates: list[tuple[int, int]] = []
    n_sectors = config.clustering.direction_sectors
    for i, record in enumerate(records):
        for start_dx in (-1, 0, 1):
            for start_dy in (-1, 0, 1):
                start_key = (record.start_grid[0] + start_dx, record.start_grid[1] + start_dy)
                for end_dx in (-1, 0, 1):
                    for end_dy in (-1, 0, 1):
                        end_key = (record.end_grid[0] + end_dx, record.end_grid[1] + end_dy)
                        for sector_delta in (-1, 0, 1):
                            sector = (record.sector + sector_delta) % n_sectors
                            key = (start_key[0], start_key[1], end_key[0], end_key[1], sector)
                            for j in bucket_map.get(key, []):
                                if j <= i:
                                    continue
                                pair = (i, j)
                                if pair in seen:
                                    continue
                                if _candidate_pair(record, records[j], config):
                                    seen.add(pair)
                                    candidates.append(pair)
    return candidates


def _lcss_distance(a: TrajectoryRecord, b: TrajectoryRecord, epsilon_m: float, delta_steps: int) -> float:
    l = len(a.x)
    m = len(b.x)
    if l == 0 or m == 0:
        return 1.0
    epsilon2 = epsilon_m * epsilon_m
    prev = np.zeros(m + 1, dtype=np.int32)
    curr = np.zeros(m + 1, dtype=np.int32)
    for i in range(1, l + 1):
        ax = a.x[i - 1]
        ay = a.y[i - 1]
        for j in range(1, m + 1):
            if abs(i - j) <= delta_steps:
                dx = ax - b.x[j - 1]
                dy = ay - b.y[j - 1]
                if dx * dx + dy * dy <= epsilon2:
                    curr[j] = prev[j - 1] + 1
                    continue
            curr[j] = prev[j] if prev[j] >= curr[j - 1] else curr[j - 1]
        prev, curr = curr, prev
        curr.fill(0)
    lcss_length = prev[m]
    return 1.0 - (lcss_length / min(l, m))


def _pair_similarity(
    i: int,
    j: int,
    records: list[TrajectoryRecord],
    epsilon_m: float,
    delta_steps: int,
    sigma: float,
) -> tuple[int, int, float]:
    distance = _lcss_distance(records[i], records[j], epsilon_m=epsilon_m, delta_steps=delta_steps)
    similarity = float(np.exp(-(distance * distance) / (2.0 * sigma * sigma)))
    return i, j, similarity


def _build_similarity_matrix(
    records: list[TrajectoryRecord],
    candidates: list[tuple[int, int]],
    epsilon_m: float,
    delta_steps: int,
    sigma: float,
    n_jobs: int,
) -> sparse.csr_matrix:
    n = len(records)
    rows = list(range(n))
    cols = list(range(n))
    data = [1.0] * n

    if candidates:
        results = Parallel(n_jobs=n_jobs, prefer="processes")(
            delayed(_pair_similarity)(i, j, records, epsilon_m, delta_steps, sigma) for i, j in candidates
        )
        for i, j, similarity in results:
            rows.extend([i, j])
            cols.extend([j, i])
            data.extend([similarity, similarity])

    matrix = sparse.coo_matrix((data, (rows, cols)), shape=(n, n))
    return matrix.tocsr()


def _estimate_k(similarity: sparse.csr_matrix, threshold: float) -> tuple[int, np.ndarray]:
    thresholded = similarity.copy().tocsr()
    thresholded.data = np.where(thresholded.data >= threshold, 1.0, 0.0)
    thresholded.eliminate_zeros()
    n_components, labels = connected_components(thresholded, directed=False, return_labels=True)
    return n_components, labels


def _core_component_view(
    similarity: sparse.csr_matrix,
    threshold: float,
    min_cluster_size: int,
) -> tuple[np.ndarray, pd.Series, np.ndarray, np.ndarray]:
    thresholded = similarity.copy().tocsr()
    thresholded.data = np.where(thresholded.data >= threshold, 1.0, 0.0)
    thresholded.eliminate_zeros()
    _, component_labels = connected_components(thresholded, directed=False, return_labels=True)
    component_sizes = pd.Series(component_labels).value_counts().sort_index()
    core_components = component_sizes[component_sizes >= min_cluster_size].index.to_numpy(dtype=int)
    core_mask = np.isin(component_labels, core_components)
    core_indices = np.flatnonzero(core_mask)
    return component_labels, component_sizes, core_mask, core_indices


def _spectral_cluster(
    similarity: sparse.csr_matrix,
    k: int,
    random_seed: int,
    kmeans_n_init: int,
) -> tuple[np.ndarray, np.ndarray]:
    n = similarity.shape[0]
    if n == 0:
        return np.empty((0, 1), dtype=int), np.empty((0, 0))
    if k <= 1:
        return np.zeros(n, dtype=int), np.ones((n, 1), dtype=float)
    if k >= n:
        labels = np.arange(n, dtype=int)
        return labels, np.eye(n, dtype=float)

    degrees = np.asarray(similarity.sum(axis=1)).ravel()
    degrees = np.maximum(degrees, 1e-12)
    d_inv = sparse.diags(1.0 / degrees)
    identity = sparse.identity(n, format="csr")
    laplacian_rw = identity - d_inv @ similarity
    laplacian_sym = ((laplacian_rw + laplacian_rw.T) * 0.5).tocsr()
    nev = min(k, n - 1)
    dense_threshold = 3_000
    if nev <= 0:
        return np.zeros(n, dtype=int), np.ones((n, 1), dtype=float)

    try:
        if n <= dense_threshold or nev >= n - 2:
            dense = laplacian_sym.toarray()
            _, eigvecs_all = eigh(dense)
            eigvecs = eigvecs_all[:, :nev]
        else:
            ncv = min(n, max(2 * nev + 1, 20))
            _, eigvecs = eigsh(laplacian_sym, k=nev, which="SM", ncv=ncv)
    except (ArpackError, RuntimeError, ValueError) as exc:
        LOGGER.warning(
            "Sparse eigensolver failed for n=%d, k=%d; falling back to dense eigh. Error: %s",
            n,
            k,
            exc,
        )
        dense = laplacian_sym.toarray()
        _, eigvecs_all = eigh(dense)
        eigvecs = eigvecs_all[:, :nev]

    norms = np.linalg.norm(eigvecs, axis=1, keepdims=True)
    norms[norms == 0.0] = 1.0
    embedding = eigvecs / norms
    labels = KMeans(n_clusters=k, n_init=kmeans_n_init, random_state=random_seed).fit_predict(embedding)
    return labels, embedding


def _score_parameter_set(
    records: list[TrajectoryRecord],
    candidates: list[tuple[int, int]],
    epsilon_m: float,
    delta_steps: int,
    sigma: float,
    config: PipelineConfig,
) -> dict[str, float | int]:
    similarity = _build_similarity_matrix(
        records=records,
        candidates=candidates,
        epsilon_m=epsilon_m,
        delta_steps=delta_steps,
        sigma=sigma,
        n_jobs=config.clustering.n_jobs,
    )
    component_labels, component_sizes, core_mask, core_indices = _core_component_view(
        similarity,
        config.clustering.similarity_threshold,
        config.clustering.min_cluster_size,
    )
    del component_labels
    k = int((component_sizes >= config.clustering.min_cluster_size).sum())
    labels = np.full(len(records), -1, dtype=int)
    if k > 0 and len(core_indices) > 0:
        core_similarity = similarity[core_indices][:, core_indices].tocsr()
        core_labels, embedding = _spectral_cluster(
            similarity=core_similarity,
            k=k,
            random_seed=config.random_seed,
            kmeans_n_init=config.clustering.kmeans_n_init,
        )
        labels[core_indices] = core_labels
    else:
        embedding = np.ones((0, 1), dtype=float)

    valid_mask = labels >= 0
    valid_labels = labels[valid_mask]
    n_labels = len(set(valid_labels.tolist()))
    if n_labels <= 1 or n_labels >= len(valid_labels) or not len(valid_labels):
        silhouette = -1.0
    else:
        valid_embedding = embedding
        if len(valid_labels) > config.clustering.silhouette_sample_size:
            rng = np.random.default_rng(config.random_seed)
            sample_idx = np.sort(
                rng.choice(len(valid_labels), size=config.clustering.silhouette_sample_size, replace=False)
            )
            sampled_labels = valid_labels[sample_idx]
            if len(set(sampled_labels.tolist())) <= 1 or len(set(sampled_labels.tolist())) >= len(sampled_labels):
                silhouette = -1.0
            else:
                silhouette = float(silhouette_score(valid_embedding[sample_idx], sampled_labels))
        else:
            silhouette = float(silhouette_score(valid_embedding, valid_labels))

    cluster_sizes = pd.Series(valid_labels).value_counts() if len(valid_labels) else pd.Series(dtype=int)
    singleton_ratio = float((cluster_sizes <= 1).sum() / max(len(cluster_sizes), 1)) if len(cluster_sizes) else 1.0
    outlier_ratio = float((~valid_mask).sum() / max(len(labels), 1))
    return {
        "epsilon_m": float(epsilon_m),
        "delta_steps": int(delta_steps),
        "sigma": float(sigma),
        "k": int(k),
        "silhouette": silhouette,
        "singleton_ratio": singleton_ratio,
        "outlier_ratio": outlier_ratio,
        "candidate_pairs": int(len(candidates)),
    }


def _choose_search_subset(frame: pd.DataFrame, config: PipelineConfig) -> pd.DataFrame:
    if len(frame) <= config.clustering.sample_size_for_search:
        return frame.copy()
    rng = np.random.default_rng(config.random_seed)
    sample_idx = np.sort(rng.choice(len(frame), size=config.clustering.sample_size_for_search, replace=False))
    return frame.iloc[sample_idx].reset_index(drop=True)


def _relabel_and_mark_outliers(labels: np.ndarray, min_cluster_size: int) -> np.ndarray:
    counts = pd.Series(labels).value_counts()
    relabeled = np.full_like(labels, fill_value=-1)
    next_label = 0
    for label in sorted(counts.index.tolist()):
        if label < 0:
            continue
        if counts[label] < min_cluster_size:
            continue
        relabeled[labels == label] = next_label
        next_label += 1
    return relabeled


def cluster_trajectories(config: PipelineConfig) -> None:
    ensure_dir(config.paths.clustering_dir)
    frame = _load_trajectories(config)
    search_frame = _choose_search_subset(frame, config)
    search_records = _build_records(search_frame, config)
    search_candidates = _candidate_pairs(search_records, config)

    search_results = []
    for epsilon_m, delta_steps, sigma in itertools.product(
        config.clustering.epsilon_grid_meters,
        config.clustering.delta_grid_steps,
        config.clustering.sigma_grid,
    ):
        result = _score_parameter_set(
            records=search_records,
            candidates=search_candidates,
            epsilon_m=epsilon_m,
            delta_steps=delta_steps,
            sigma=sigma,
            config=config,
        )
        search_results.append(result)

    search_results = sorted(
        search_results,
        key=lambda item: (item["silhouette"], -item["outlier_ratio"], -item["singleton_ratio"]),
        reverse=True,
    )
    best = search_results[0]
    write_json(config.paths.clustering_dir / "parameter_search_results.json", search_results)
    write_json(config.paths.clustering_dir / "best_clustering_params.json", best)
    LOGGER.info("Selected clustering parameters: %s", best)

    records = _build_records(frame, config)
    candidates = _candidate_pairs(records, config)
    similarity = _build_similarity_matrix(
        records=records,
        candidates=candidates,
        epsilon_m=float(best["epsilon_m"]),
        delta_steps=int(best["delta_steps"]),
        sigma=float(best["sigma"]),
        n_jobs=config.clustering.n_jobs,
    )
    sparse.save_npz(config.paths.clustering_dir / "similarity_matrix.npz", similarity)

    component_labels, component_sizes, core_mask, core_indices = _core_component_view(
        similarity,
        config.clustering.similarity_threshold,
        config.clustering.min_cluster_size,
    )
    estimated_k = int((component_sizes >= config.clustering.min_cluster_size).sum())
    labels = np.full(len(frame), -1, dtype=int)
    embedding = np.zeros((len(frame), max(estimated_k, 1)), dtype=float)
    if estimated_k > 0 and len(core_indices) > 0:
        core_similarity = similarity[core_indices][:, core_indices].tocsr()
        core_labels, core_embedding = _spectral_cluster(
            similarity=core_similarity,
            k=estimated_k,
            random_seed=config.random_seed,
            kmeans_n_init=config.clustering.kmeans_n_init,
        )
        labels[core_indices] = core_labels
        embedding = np.zeros((len(frame), core_embedding.shape[1]), dtype=float)
        embedding[core_indices] = core_embedding
    del component_labels
    labels = _relabel_and_mark_outliers(labels, config.clustering.min_cluster_size)

    clustered = frame.copy()
    clustered["cluster_id"] = labels
    clustered["is_outlier"] = clustered["cluster_id"] < 0
    clustered.to_parquet(config.paths.clustering_dir / "clustered_trajectories.parquet", index=False)
    np.save(config.paths.clustering_dir / "spectral_embedding.npy", embedding)

    summary = (
        clustered.groupby("cluster_id", dropna=False)
        .agg(
            n_trajectories=("trajectory_id", "count"),
            mean_steps=("n_steps", "mean"),
            mean_raw_points=("n_raw_points", "mean"),
        )
        .reset_index()
        .sort_values("cluster_id")
    )
    summary.to_csv(config.paths.clustering_dir / "cluster_summary.csv", index=False)
    write_json(
        config.paths.clustering_dir / "cluster_run_metadata.json",
        {
            "estimated_k": int(estimated_k),
            "candidate_pairs": int(len(candidates)),
            "n_trajectories": int(len(clustered)),
            "n_outliers": int((clustered["cluster_id"] < 0).sum()),
        },
    )
    LOGGER.info("Clustered %d trajectories into %d non-outlier clusters.", len(clustered), summary["cluster_id"].ge(0).sum())
