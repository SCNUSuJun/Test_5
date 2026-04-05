from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from pyproj import Transformer

EARTH_RADIUS_M = 6_371_000.0


@lru_cache(maxsize=8)
def _get_transformer(target_epsg: int) -> Transformer:
    return Transformer.from_crs("EPSG:4326", f"EPSG:{target_epsg}", always_xy=True)


def lonlat_to_projected(lon: np.ndarray, lat: np.ndarray, target_epsg: int) -> tuple[np.ndarray, np.ndarray]:
    transformer = _get_transformer(target_epsg)
    x, y = transformer.transform(lon, lat)
    return np.asarray(x, dtype=float), np.asarray(y, dtype=float)


def haversine_distance_m(
    lat1: np.ndarray,
    lon1: np.ndarray,
    lat2: np.ndarray,
    lon2: np.ndarray,
) -> np.ndarray:
    lat1_rad = np.radians(lat1)
    lon1_rad = np.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def circular_angle_diff_deg(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    diff = np.abs(a - b)
    return np.minimum(diff, 360.0 - diff)


def heading_sector(start_x: float, start_y: float, end_x: float, end_y: float, n_sectors: int) -> int:
    angle = math.degrees(math.atan2(end_y - start_y, end_x - start_x)) % 360.0
    sector_size = 360.0 / n_sectors
    return int(angle // sector_size)


def circular_sector_distance(a: int, b: int, n_sectors: int) -> int:
    diff = abs(a - b)
    return min(diff, n_sectors - diff)
