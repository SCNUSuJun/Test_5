from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class BBoxConfig:
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float


@dataclass(slots=True)
class PathsConfig:
    dataset_dir: Path
    output_root: Path
    intermediate_root: Path
    filtered_points_dir: Path
    trajectories_path: Path
    lookup_path: Path
    clustering_dir: Path
    review_dir: Path
    training_dir: Path


@dataclass(slots=True)
class RuntimeConfig:
    prepare_workers: int
    trajectory_workers: int
    multiprocessing_start_method: str


@dataclass(slots=True)
class DateRangeConfig:
    start: date
    end: date


@dataclass(slots=True)
class DataConfig:
    bbox: BBoxConfig
    transceiver_class: str
    vessel_type_whitelist: list[int]
    invalid_sog_threshold: float
    cog_sentinel: float
    timezone: str


@dataclass(slots=True)
class TrajectoryConfig:
    gap_seconds: int
    interpolation_seconds: int
    downsample_seconds: int
    cog_nan_ratio_threshold: float
    max_consecutive_cog_nan: int
    min_raw_points: int
    min_downsampled_steps: int
    utm_epsg: int


@dataclass(slots=True)
class ClusteringConfig:
    sample_size_for_search: int
    silhouette_sample_size: int
    epsilon_grid_meters: list[float]
    delta_grid_steps: list[int]
    sigma_grid: list[float]
    similarity_threshold: float
    min_cluster_size: int
    grid_size_meters: float
    direction_sectors: int
    length_ratio_min: float
    length_ratio_max: float
    n_jobs: int
    kmeans_n_init: int


@dataclass(slots=True)
class TrainingConfig:
    models: list[str]
    online_models: list[str]
    global_baseline_enabled: bool
    global_baseline_name: str
    global_baseline_models: list[str]
    global_baseline_online_models: list[str]
    skip_existing_folds: bool
    output_namespace: str
    hidden_size: int
    num_layers: int
    batch_size: int
    epochs: int
    learning_rate: float
    learning_rate_after_epoch: int
    learning_rate_decay: float
    gradient_clip: float
    folds: int
    weight_decay: float
    adam_beta1: float
    adam_beta2: float
    adam_eps: float
    device: str
    early_stopping_enabled: bool
    early_stopping_patience: int
    early_stopping_min_delta: float
    early_stopping_min_epochs: int


@dataclass(slots=True)
class EvaluationConfig:
    rolling_enabled: bool
    rolling_models: list[str]
    rolling_history_steps: int
    rolling_warmup_steps: int
    rolling_horizons: list[int]
    rolling_stride_steps: int


@dataclass(slots=True)
class ReviewConfig:
    max_representatives_per_cluster: int


@dataclass(slots=True)
class PipelineConfig:
    project_name: str
    random_seed: int
    runtime: RuntimeConfig
    paths: PathsConfig
    date_range: DateRangeConfig
    data: DataConfig
    trajectory: TrajectoryConfig
    clustering: ClusteringConfig
    training: TrainingConfig
    evaluation: EvaluationConfig
    review: ReviewConfig


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def _resolve_path(base_dir: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return (base_dir / path).resolve()


def load_config(path: str | Path) -> PipelineConfig:
    config_path = Path(path).resolve()
    with config_path.open("r", encoding="utf-8") as handle:
        payload: dict[str, Any] = yaml.safe_load(handle)

    base_dir = config_path.parent.parent
    paths_section = payload["paths"]
    paths = PathsConfig(
        dataset_dir=_resolve_path(base_dir, paths_section["dataset_dir"]),
        output_root=_resolve_path(base_dir, paths_section["output_root"]),
        intermediate_root=_resolve_path(base_dir, paths_section["intermediate_root"]),
        filtered_points_dir=_resolve_path(base_dir, paths_section["filtered_points_dir"]),
        trajectories_path=_resolve_path(base_dir, paths_section["trajectories_path"]),
        lookup_path=_resolve_path(base_dir, paths_section["lookup_path"]),
        clustering_dir=_resolve_path(base_dir, paths_section["clustering_dir"]),
        review_dir=_resolve_path(base_dir, paths_section["review_dir"]),
        training_dir=_resolve_path(base_dir, paths_section["training_dir"]),
    )

    bbox_section = payload["data"]["bbox"]
    bbox = BBoxConfig(
        lat_min=float(bbox_section["lat_min"]),
        lat_max=float(bbox_section["lat_max"]),
        lon_min=float(bbox_section["lon_min"]),
        lon_max=float(bbox_section["lon_max"]),
    )
    training_section = payload["training"]
    evaluation_section = payload.get("evaluation", {})
    training_models = [str(item) for item in training_section["models"]]
    default_rolling_models = evaluation_section.get("rolling_models", training_models)
    rolling_horizons = sorted({int(item) for item in evaluation_section.get("rolling_horizons", [3, 5, 10]) if int(item) > 0})
    if not rolling_horizons:
        rolling_horizons = [3, 5, 10]

    return PipelineConfig(
        project_name=str(payload["project_name"]),
        random_seed=int(payload["random_seed"]),
        runtime=RuntimeConfig(
            prepare_workers=int(payload.get("runtime", {}).get("prepare_workers", 1)),
            trajectory_workers=int(payload.get("runtime", {}).get("trajectory_workers", 1)),
            multiprocessing_start_method=str(
                payload.get("runtime", {}).get("multiprocessing_start_method", "spawn")
            ),
        ),
        paths=paths,
        date_range=DateRangeConfig(
            start=_parse_date(payload["date_range"]["start"]),
            end=_parse_date(payload["date_range"]["end"]),
        ),
        data=DataConfig(
            bbox=bbox,
            transceiver_class=str(payload["data"]["transceiver_class"]),
            vessel_type_whitelist=[int(item) for item in payload["data"]["vessel_type_whitelist"]],
            invalid_sog_threshold=float(payload["data"]["invalid_sog_threshold"]),
            cog_sentinel=float(payload["data"]["cog_sentinel"]),
            timezone=str(payload["data"]["timezone"]),
        ),
        trajectory=TrajectoryConfig(**payload["trajectory"]),
        clustering=ClusteringConfig(**payload["clustering"]),
        training=TrainingConfig(
            models=[str(item) for item in training_section["models"]],
            online_models=[str(item) for item in training_section["online_models"]],
            global_baseline_enabled=bool(training_section.get("global_baseline_enabled", False)),
            global_baseline_name=str(training_section.get("global_baseline_name", "global")),
            global_baseline_models=[
                str(item)
                for item in training_section.get(
                    "global_baseline_models",
                    training_section["models"],
                )
            ],
            global_baseline_online_models=[
                str(item)
                for item in training_section.get(
                    "global_baseline_online_models",
                    training_section["online_models"],
                )
            ],
            skip_existing_folds=bool(training_section.get("skip_existing_folds", False)),
            output_namespace=str(training_section.get("output_namespace", "")).strip(),
            hidden_size=int(training_section["hidden_size"]),
            num_layers=int(training_section["num_layers"]),
            batch_size=int(training_section["batch_size"]),
            epochs=int(training_section["epochs"]),
            learning_rate=float(training_section["learning_rate"]),
            learning_rate_after_epoch=int(training_section["learning_rate_after_epoch"]),
            learning_rate_decay=float(training_section["learning_rate_decay"]),
            gradient_clip=float(training_section["gradient_clip"]),
            folds=int(training_section["folds"]),
            weight_decay=float(training_section["weight_decay"]),
            adam_beta1=float(training_section["adam_beta1"]),
            adam_beta2=float(training_section["adam_beta2"]),
            adam_eps=float(training_section["adam_eps"]),
            device=str(training_section["device"]),
            early_stopping_enabled=bool(training_section.get("early_stopping_enabled", False)),
            early_stopping_patience=max(1, int(training_section.get("early_stopping_patience", 20))),
            early_stopping_min_delta=float(training_section.get("early_stopping_min_delta", 1e-4)),
            early_stopping_min_epochs=max(
                0,
                int(
                    training_section.get(
                        "early_stopping_min_epochs",
                        training_section.get("learning_rate_after_epoch", 0),
                    )
                ),
            ),
        ),
        evaluation=EvaluationConfig(
            rolling_enabled=bool(evaluation_section.get("rolling_enabled", False)),
            rolling_models=[str(item) for item in default_rolling_models],
            rolling_history_steps=max(1, int(evaluation_section.get("rolling_history_steps", 15))),
            rolling_warmup_steps=max(1, int(evaluation_section.get("rolling_warmup_steps", 15))),
            rolling_horizons=rolling_horizons,
            rolling_stride_steps=max(1, int(evaluation_section.get("rolling_stride_steps", 1))),
        ),
        review=ReviewConfig(**payload["review"]),
    )
