from __future__ import annotations

import logging
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .common import date_range, ensure_dir, resolve_worker_count, write_json
from .config import PipelineConfig
from .lookup import VesselTypeLookup, load_vessel_type_lookup

LOGGER = logging.getLogger(__name__)

RAW_COLUMNS = [
    "MMSI",
    "BaseDateTime",
    "LAT",
    "LON",
    "SOG",
    "COG",
    "Heading",
    "VesselType",
    "TransceiverClass",
]


@dataclass(slots=True)
class DayPreparationSummary:
    date: str
    zip_found: bool
    rows_read: int
    rows_after_bbox: int
    rows_after_transceiver: int
    rows_after_lookup_and_vessel_type: int
    rows_after_sog: int
    rows_written: int
    dropped_empty_vessel_type: int
    dropped_invalid_vessel_type: int


def _zip_path_for_day(dataset_dir: Path, day: date) -> Path:
    return dataset_dir / f"AIS_{day:%Y_%m_%d}.zip"


def _prepare_chunk(frame: pd.DataFrame, config: PipelineConfig, lookup: VesselTypeLookup) -> tuple[pd.DataFrame, dict[str, int]]:
    counts = {
        "rows_after_bbox": 0,
        "rows_after_transceiver": 0,
        "rows_after_lookup_and_vessel_type": 0,
        "rows_after_sog": 0,
        "dropped_empty_vessel_type": 0,
        "dropped_invalid_vessel_type": 0,
    }

    frame = frame.copy()
    frame["MMSI"] = pd.to_numeric(frame["MMSI"], errors="coerce").astype("Int64")
    frame["LAT"] = pd.to_numeric(frame["LAT"], errors="coerce")
    frame["LON"] = pd.to_numeric(frame["LON"], errors="coerce")
    frame["SOG"] = pd.to_numeric(frame["SOG"], errors="coerce")
    frame["COG"] = pd.to_numeric(frame["COG"], errors="coerce")
    frame["Heading"] = pd.to_numeric(frame["Heading"], errors="coerce")
    frame["VesselType"] = pd.to_numeric(frame["VesselType"], errors="coerce").astype("Int64")
    frame["BaseDateTime"] = pd.to_datetime(frame["BaseDateTime"], errors="coerce", utc=True)
    frame = frame.dropna(subset=["MMSI", "BaseDateTime", "LAT", "LON", "SOG"])

    bbox = config.data.bbox
    frame = frame[
        (frame["LAT"] >= bbox.lat_min)
        & (frame["LAT"] <= bbox.lat_max)
        & (frame["LON"] >= bbox.lon_min)
        & (frame["LON"] <= bbox.lon_max)
    ]
    counts["rows_after_bbox"] = len(frame)
    if frame.empty:
        return frame, counts

    frame = frame[frame["TransceiverClass"] == config.data.transceiver_class]
    counts["rows_after_transceiver"] = len(frame)
    if frame.empty:
        return frame, counts

    missing_vessel = frame["VesselType"].isna()
    if missing_vessel.any() and lookup.mapping:
        frame.loc[missing_vessel, "VesselType"] = frame.loc[missing_vessel, "MMSI"].map(lookup.mapping).astype("Int64")

    still_missing = frame["VesselType"].isna()
    counts["dropped_empty_vessel_type"] = int(still_missing.sum())
    frame = frame[~still_missing]
    if frame.empty:
        return frame, counts

    invalid_vessel = (frame["VesselType"] < 1) | (frame["VesselType"] > 1024)
    counts["dropped_invalid_vessel_type"] = int(invalid_vessel.sum())
    frame = frame[~invalid_vessel]
    if frame.empty:
        return frame, counts

    whitelist = set(config.data.vessel_type_whitelist)
    frame = frame[frame["VesselType"].isin(whitelist)]
    counts["rows_after_lookup_and_vessel_type"] = len(frame)
    if frame.empty:
        return frame, counts

    frame = frame[frame["SOG"] >= config.data.invalid_sog_threshold]
    counts["rows_after_sog"] = len(frame)
    if frame.empty:
        return frame, counts

    frame.loc[frame["COG"] == config.data.cog_sentinel, "COG"] = np.nan
    frame = frame[["MMSI", "BaseDateTime", "LAT", "LON", "SOG", "COG", "VesselType", "TransceiverClass"]]
    frame["MMSI"] = frame["MMSI"].astype("int64")
    frame["VesselType"] = frame["VesselType"].astype("int64")
    return frame, counts


def _read_day_chunks(zip_path: Path) -> pd.io.parsers.TextFileReader:
    return pd.read_csv(
        zip_path,
        compression="zip",
        usecols=RAW_COLUMNS,
        chunksize=250_000,
        dtype={
            "MMSI": "string",
            "BaseDateTime": "string",
            "LAT": "string",
            "LON": "string",
            "SOG": "string",
            "COG": "string",
            "Heading": "string",
            "VesselType": "string",
            "TransceiverClass": "string",
        },
    )


def _prepare_single_day(day: date, config: PipelineConfig, lookup: VesselTypeLookup) -> dict[str, int | str | bool]:
    zip_path = _zip_path_for_day(config.paths.dataset_dir, day)
    day_summary = DayPreparationSummary(
        date=day.isoformat(),
        zip_found=zip_path.exists(),
        rows_read=0,
        rows_after_bbox=0,
        rows_after_transceiver=0,
        rows_after_lookup_and_vessel_type=0,
        rows_after_sog=0,
        rows_written=0,
        dropped_empty_vessel_type=0,
        dropped_invalid_vessel_type=0,
    )

    if not zip_path.exists():
        return asdict(day_summary)

    filtered_chunks: list[pd.DataFrame] = []
    for chunk in _read_day_chunks(zip_path):
        day_summary.rows_read += len(chunk)
        prepared, counts = _prepare_chunk(chunk, config, lookup)
        day_summary.rows_after_bbox += counts["rows_after_bbox"]
        day_summary.rows_after_transceiver += counts["rows_after_transceiver"]
        day_summary.rows_after_lookup_and_vessel_type += counts["rows_after_lookup_and_vessel_type"]
        day_summary.rows_after_sog += counts["rows_after_sog"]
        day_summary.dropped_empty_vessel_type += counts["dropped_empty_vessel_type"]
        day_summary.dropped_invalid_vessel_type += counts["dropped_invalid_vessel_type"]
        if not prepared.empty:
            prepared["source_date"] = pd.Timestamp(day)
            filtered_chunks.append(prepared)

    if filtered_chunks:
        filtered = pd.concat(filtered_chunks, ignore_index=True)
        output_path = config.paths.filtered_points_dir / f"AIS_{day:%Y_%m_%d}.parquet"
        ensure_dir(output_path.parent)
        temp_path = output_path.with_name(f"{output_path.stem}.tmp.{mp.current_process().pid}.parquet")
        filtered.to_parquet(temp_path, index=False)
        temp_path.replace(output_path)
        day_summary.rows_written = len(filtered)
    return asdict(day_summary)


def prepare_raw_points(config: PipelineConfig) -> None:
    ensure_dir(config.paths.filtered_points_dir)
    ensure_dir(config.paths.intermediate_root)
    lookup = load_vessel_type_lookup(config.paths.lookup_path)
    days = list(date_range(config.date_range.start, config.date_range.end))
    worker_count = resolve_worker_count(config.runtime.prepare_workers, len(days))
    summaries: list[dict[str, int | str | bool]] = []

    if worker_count == 1:
        for day in days:
            summary = _prepare_single_day(day, config, lookup)
            if not summary["zip_found"]:
                LOGGER.warning("Missing ZIP for %s at %s; skipping.", day, _zip_path_for_day(config.paths.dataset_dir, day))
            elif summary["rows_written"]:
                LOGGER.info(
                    "Prepared %s -> %s rows to %s",
                    day,
                    summary["rows_written"],
                    config.paths.filtered_points_dir / f"AIS_{day:%Y_%m_%d}.parquet",
                )
            else:
                LOGGER.info("Prepared %s -> no rows retained after filtering.", day)
            summaries.append(summary)
    else:
        LOGGER.info("Running prepare-raw with %d worker processes.", worker_count)
        ctx = mp.get_context(config.runtime.multiprocessing_start_method)
        future_to_day = {}
        with ProcessPoolExecutor(max_workers=worker_count, mp_context=ctx) as executor:
            for day in days:
                future = executor.submit(_prepare_single_day, day, config, lookup)
                future_to_day[future] = day
            for future in as_completed(future_to_day):
                day = future_to_day[future]
                summary = future.result()
                if not summary["zip_found"]:
                    LOGGER.warning("Missing ZIP for %s at %s; skipping.", day, _zip_path_for_day(config.paths.dataset_dir, day))
                elif summary["rows_written"]:
                    LOGGER.info(
                        "Prepared %s -> %s rows to %s",
                        day,
                        summary["rows_written"],
                        config.paths.filtered_points_dir / f"AIS_{day:%Y_%m_%d}.parquet",
                    )
                else:
                    LOGGER.info("Prepared %s -> no rows retained after filtering.", day)
                summaries.append(summary)

        summaries.sort(key=lambda item: item["date"])

    write_json(
        config.paths.intermediate_root / "prepare_raw_summary.json",
        summaries,
    )
