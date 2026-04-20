from __future__ import annotations

import logging
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline

from .common import date_range, ensure_dir, resolve_worker_count, write_json
from .config import PipelineConfig
from .geo import lonlat_to_projected

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class TrajectoryBuildSummary:
    loaded_rows: int
    mmsi_count: int
    time_segments: int
    dropped_high_cog_nan_ratio: int
    dropped_short_raw: int
    dropped_short_downsampled: int
    written_trajectories: int


@dataclass(slots=True)
class MmsiProcessingResult:
    rows: list[dict[str, object]]
    time_segments: int
    dropped_high_cog_nan_ratio: int
    dropped_short_raw: int
    dropped_short_downsampled: int


def _filtered_day_paths(config: PipelineConfig) -> list[Path]:
    paths: list[Path] = []
    for day in date_range(config.date_range.start, config.date_range.end):
        day_path = config.paths.filtered_points_dir / f"AIS_{day:%Y_%m_%d}.parquet"
        if day_path.exists():
            paths.append(day_path)
    return paths


def _load_filtered_points(config: PipelineConfig) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in _filtered_day_paths(config):
        frames.append(pd.read_parquet(path))
    if not frames:
        raise FileNotFoundError(
            f"No filtered parquet files found in {config.paths.filtered_points_dir}. Run prepare-raw first."
        )
    frame = pd.concat(frames, ignore_index=True)
    frame["BaseDateTime"] = pd.to_datetime(frame["BaseDateTime"], utc=True)
    frame = frame.sort_values(["MMSI", "BaseDateTime"], kind="mergesort").reset_index(drop=True)
    return frame


def _split_by_time_gap(frame: pd.DataFrame, gap_seconds: int) -> list[pd.DataFrame]:
    if frame.empty:
        return []
    diffs = frame["BaseDateTime"].diff().dt.total_seconds().fillna(0)
    split_indices = np.flatnonzero(diffs.to_numpy() > gap_seconds)
    segments: list[pd.DataFrame] = []
    start = 0
    for split_index in split_indices:
        segments.append(frame.iloc[start:split_index].reset_index(drop=True))
        start = split_index
    segments.append(frame.iloc[start:].reset_index(drop=True))
    return [segment for segment in segments if not segment.empty]


def _split_by_nan_runs(frame: pd.DataFrame, column: str, max_run: int) -> list[pd.DataFrame]:
    if frame.empty:
        return []
    mask = frame[column].isna().to_numpy()
    if not mask.any():
        return [frame.reset_index(drop=True)]

    segments: list[pd.DataFrame] = []
    start = 0
    run_start: int | None = None
    for index, is_nan in enumerate(mask):
        if is_nan and run_start is None:
            run_start = index
        elif not is_nan and run_start is not None:
            run_length = index - run_start
            if run_length > max_run:
                if run_start > start:
                    segments.append(frame.iloc[start:run_start].reset_index(drop=True))
                start = index
            run_start = None

    if run_start is not None:
        run_length = len(mask) - run_start
        if run_length > max_run:
            if run_start > start:
                segments.append(frame.iloc[start:run_start].reset_index(drop=True))
            start = len(mask)

    if start < len(frame):
        segments.append(frame.iloc[start:].reset_index(drop=True))
    return [segment for segment in segments if not segment.empty]


def _fill_short_gaps(values: np.ndarray, limit: int) -> np.ndarray:
    series = pd.Series(values, dtype="float64")
    filled = series.interpolate(method="linear", limit=limit, limit_direction="both")
    return filled.to_numpy(dtype=float)


def _interpolate_segment(segment: pd.DataFrame, config: PipelineConfig) -> pd.DataFrame | None:
    segment = segment.sort_values("BaseDateTime", kind="mergesort").drop_duplicates(
        subset=["BaseDateTime"], keep="last"
    )
    if len(segment) < config.trajectory.min_raw_points:
        return None

    start_time = segment["BaseDateTime"].iloc[0]
    rel_seconds = (segment["BaseDateTime"] - start_time).dt.total_seconds().to_numpy(dtype=float)
    if np.any(np.diff(rel_seconds) <= 0):
        return None

    target_seconds = np.arange(
        0.0,
        rel_seconds[-1] + config.trajectory.interpolation_seconds,
        config.trajectory.interpolation_seconds,
        dtype=float,
    )

    lat_spline = CubicSpline(rel_seconds, segment["LAT"].to_numpy(dtype=float))
    lon_spline = CubicSpline(rel_seconds, segment["LON"].to_numpy(dtype=float))
    sog_spline = CubicSpline(rel_seconds, segment["SOG"].to_numpy(dtype=float))

    cog_values = segment["COG"].to_numpy(dtype=float)
    if np.isnan(cog_values).all():
        return None
    radians = np.deg2rad(cog_values)
    sin_values = _fill_short_gaps(np.sin(radians), config.trajectory.max_consecutive_cog_nan)
    cos_values = _fill_short_gaps(np.cos(radians), config.trajectory.max_consecutive_cog_nan)
    if np.isnan(sin_values).any() or np.isnan(cos_values).any():
        return None

    sin_spline = CubicSpline(rel_seconds, sin_values)
    cos_spline = CubicSpline(rel_seconds, cos_values)

    interpolated = pd.DataFrame(
        {
            "BaseDateTime": start_time + pd.to_timedelta(target_seconds, unit="s"),
            "LAT": lat_spline(target_seconds),
            "LON": lon_spline(target_seconds),
            "SOG": sog_spline(target_seconds),
        }
    )
    sin_interp = sin_spline(target_seconds)
    cos_interp = cos_spline(target_seconds)
    interpolated["COG"] = (np.degrees(np.arctan2(sin_interp, cos_interp)) + 360.0) % 360.0
    return interpolated


def _downsample_segment(segment: pd.DataFrame, config: PipelineConfig) -> list[pd.DataFrame]:
    if segment.empty:
        return []
    step = config.trajectory.downsample_seconds // config.trajectory.interpolation_seconds
    sampled = segment.iloc[::step].reset_index(drop=True)
    if sampled.empty:
        return []

    diffs = sampled["BaseDateTime"].diff().dt.total_seconds().fillna(config.trajectory.downsample_seconds)
    split_indices = np.flatnonzero(diffs.to_numpy() > config.trajectory.downsample_seconds)
    subsegments: list[pd.DataFrame] = []
    start = 0
    for split_index in split_indices:
        subsegments.append(sampled.iloc[start:split_index].reset_index(drop=True))
        start = split_index
    subsegments.append(sampled.iloc[start:].reset_index(drop=True))
    return [sub for sub in subsegments if len(sub) >= config.trajectory.min_downsampled_steps]


def _process_mmsi_batch(batch_index: int, batch: pd.DataFrame, config: PipelineConfig) -> MmsiProcessingResult:
    del batch_index
    rows: list[dict[str, object]] = []
    time_segments_count = 0
    dropped_high_cog_nan_ratio = 0
    dropped_short_raw = 0
    dropped_short_downsampled = 0

    for mmsi, mmsi_frame in batch.groupby("MMSI", sort=False):
        time_segments = _split_by_time_gap(mmsi_frame.reset_index(drop=True), config.trajectory.gap_seconds)
        time_segments_count += len(time_segments)

        for time_segment in time_segments:
            nan_ratio = float(time_segment["COG"].isna().mean())
            if nan_ratio > config.trajectory.cog_nan_ratio_threshold:
                dropped_high_cog_nan_ratio += 1
                continue

            cog_segments = _split_by_nan_runs(
                time_segment,
                column="COG",
                max_run=config.trajectory.max_consecutive_cog_nan,
            )
            for cog_segment in cog_segments:
                if len(cog_segment) < config.trajectory.min_raw_points:
                    dropped_short_raw += 1
                    continue

                interpolated = _interpolate_segment(cog_segment, config)
                if interpolated is None:
                    dropped_short_raw += 1
                    continue

                downsampled_segments = _downsample_segment(interpolated, config)
                if not downsampled_segments:
                    dropped_short_downsampled += 1
                    continue

                for downsampled in downsampled_segments:
                    if len(downsampled) < config.trajectory.min_downsampled_steps:
                        dropped_short_downsampled += 1
                        continue

                    x_seq, y_seq = lonlat_to_projected(
                        downsampled["LON"].to_numpy(dtype=float),
                        downsampled["LAT"].to_numpy(dtype=float),
                        config.trajectory.utm_epsg,
                    )
                    rows.append(
                        {
                            "trajectory_id": "",
                            "mmsi": int(mmsi),
                            "vessel_type": int(cog_segment["VesselType"].mode().iloc[0]),
                            "start_time": downsampled["BaseDateTime"].iloc[0],
                            "end_time": downsampled["BaseDateTime"].iloc[-1],
                            "time_step_seconds": config.trajectory.downsample_seconds,
                            "n_raw_points": int(len(cog_segment)),
                            "n_steps": int(len(downsampled)),
                            "lat_seq": downsampled["LAT"].round(6).tolist(),
                            "lon_seq": downsampled["LON"].round(6).tolist(),
                            "cog_seq": downsampled["COG"].round(6).tolist(),
                            "sog_seq": downsampled["SOG"].round(6).tolist(),
                            "x_seq": np.round(x_seq, 3).tolist(),
                            "y_seq": np.round(y_seq, 3).tolist(),
                        }
                    )

    return MmsiProcessingResult(
        rows=rows,
        time_segments=time_segments_count,
        dropped_high_cog_nan_ratio=dropped_high_cog_nan_ratio,
        dropped_short_raw=dropped_short_raw,
        dropped_short_downsampled=dropped_short_downsampled,
    )


def _build_mmsi_batches(frame: pd.DataFrame, worker_count: int) -> list[tuple[int, pd.DataFrame]]:
    unique_mmsi = frame["MMSI"].drop_duplicates().to_list()
    if not unique_mmsi:
        return []
    batch_size = max(1, int(np.ceil(len(unique_mmsi) / worker_count)))
    batches: list[tuple[int, pd.DataFrame]] = []
    for batch_index, start in enumerate(range(0, len(unique_mmsi), batch_size)):
        batch_mmsi = unique_mmsi[start : start + batch_size]
        batch_frame = frame[frame["MMSI"].isin(batch_mmsi)].copy()
        batches.append((batch_index, batch_frame))
    return batches


def build_trajectories(config: PipelineConfig) -> None:
    ensure_dir(config.paths.trajectories_path.parent)
    frame = _load_filtered_points(config)
    summary = TrajectoryBuildSummary(
        loaded_rows=len(frame),
        mmsi_count=int(frame["MMSI"].nunique()),
        time_segments=0,
        dropped_high_cog_nan_ratio=0,
        dropped_short_raw=0,
        dropped_short_downsampled=0,
        written_trajectories=0,
    )

    worker_count = resolve_worker_count(config.runtime.trajectory_workers, int(frame["MMSI"].nunique()))
    batches = _build_mmsi_batches(frame, worker_count)
    results: list[MmsiProcessingResult] = []

    if worker_count == 1:
        for batch_index, batch_frame in batches:
            results.append(_process_mmsi_batch(batch_index, batch_frame, config))
    else:
        LOGGER.info("Running build-trajectories with %d worker processes.", worker_count)
        ctx = mp.get_context(config.runtime.multiprocessing_start_method)
        with ProcessPoolExecutor(max_workers=worker_count, mp_context=ctx) as executor:
            future_to_batch = {
                executor.submit(_process_mmsi_batch, batch_index, batch_frame, config): batch_index
                for batch_index, batch_frame in batches
            }
            for future in as_completed(future_to_batch):
                results.append(future.result())

    trajectory_rows: list[dict[str, object]] = []
    for result in results:
        summary.time_segments += result.time_segments
        summary.dropped_high_cog_nan_ratio += result.dropped_high_cog_nan_ratio
        summary.dropped_short_raw += result.dropped_short_raw
        summary.dropped_short_downsampled += result.dropped_short_downsampled
        trajectory_rows.extend(result.rows)

    trajectories = pd.DataFrame(trajectory_rows)
    if trajectories.empty:
        raise RuntimeError("No trajectories were produced. Check filters or run prepare-raw first.")
    trajectories = trajectories.sort_values(["start_time", "mmsi", "end_time"], kind="mergesort").reset_index(drop=True)
    trajectories["trajectory_id"] = [f"traj_{index:08d}" for index in range(1, len(trajectories) + 1)]
    trajectories.to_parquet(config.paths.trajectories_path, index=False)
    summary.written_trajectories = len(trajectories)
    write_json(config.paths.trajectories_path.parent / "trajectory_summary.json", asdict(summary))
    LOGGER.info("Wrote %d trajectories to %s", len(trajectories), config.paths.trajectories_path)
