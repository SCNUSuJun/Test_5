from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class VesselTypeLookup:
    mapping: dict[int, int]
    conflicting_mmsi: set[int]
    available: bool


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for column in frame.columns:
        normalized = column.strip().lower()
        if normalized == "mmsi":
            rename_map[column] = "MMSI"
        elif normalized in {"vesseltype", "vessel_type"}:
            rename_map[column] = "VesselType"
    return frame.rename(columns=rename_map)


def load_vessel_type_lookup(path: Path) -> VesselTypeLookup:
    if not path.exists():
        LOGGER.info("VesselType lookup not found at %s; empty vessel types will be dropped.", path)
        return VesselTypeLookup(mapping={}, conflicting_mmsi=set(), available=False)

    if path.suffix.lower() == ".parquet":
        frame = pd.read_parquet(path)
    elif path.suffix.lower() in {".csv", ".txt"}:
        frame = pd.read_csv(path)
    else:
        raise ValueError(f"Unsupported lookup format: {path}")

    frame = _normalize_columns(frame)
    required = {"MMSI", "VesselType"}
    if not required.issubset(frame.columns):
        raise ValueError(f"Lookup file {path} must contain columns {required}")

    frame = frame[list(required)].copy()
    frame["MMSI"] = pd.to_numeric(frame["MMSI"], errors="coerce").astype("Int64")
    frame["VesselType"] = pd.to_numeric(frame["VesselType"], errors="coerce").astype("Int64")
    frame = frame.dropna(subset=["MMSI", "VesselType"])
    frame = frame[(frame["VesselType"] >= 1) & (frame["VesselType"] <= 1024)]
    if frame.empty:
        return VesselTypeLookup(mapping={}, conflicting_mmsi=set(), available=True)

    grouped = frame.groupby(["MMSI", "VesselType"]).size().rename("count").reset_index()
    mapping: dict[int, int] = {}
    conflicting: set[int] = set()
    for mmsi, subframe in grouped.groupby("MMSI"):
        ordered = subframe.sort_values(["count", "VesselType"], ascending=[False, True])
        if len(ordered) > 1 and int(ordered.iloc[0]["count"]) == int(ordered.iloc[1]["count"]):
            conflicting.add(int(mmsi))
            continue
        mapping[int(mmsi)] = int(ordered.iloc[0]["VesselType"])

    LOGGER.info(
        "Loaded VesselType lookup from %s with %d MMSI mappings and %d conflicts.",
        path,
        len(mapping),
        len(conflicting),
    )
    return VesselTypeLookup(mapping=mapping, conflicting_mmsi=conflicting, available=True)
