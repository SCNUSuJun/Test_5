from __future__ import annotations

from datetime import date
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from marinecadastre_ais_pipeline.config import (
    BBoxConfig,
    ClusteringConfig,
    DataConfig,
    DateRangeConfig,
    EvaluationConfig,
    PathsConfig,
    PipelineConfig,
    ReviewConfig,
    RuntimeConfig,
    TrainingConfig,
    TrajectoryConfig,
)


@pytest.fixture()
def make_config(tmp_path: Path):
    def _make() -> PipelineConfig:
        dataset_dir = tmp_path / "datasets"
        output_root = tmp_path / "outputs"
        intermediate_root = tmp_path / "intermediate"
        return PipelineConfig(
            project_name="test_project",
            random_seed=42,
            runtime=RuntimeConfig(
                prepare_workers=1,
                trajectory_workers=1,
                multiprocessing_start_method="spawn",
            ),
            paths=PathsConfig(
                dataset_dir=dataset_dir,
                output_root=output_root,
                intermediate_root=intermediate_root,
                filtered_points_dir=intermediate_root / "filtered_points",
                trajectories_path=intermediate_root / "trajectories" / "trajectories.parquet",
                lookup_path=tmp_path / "reference" / "mmsi_vessel_type.parquet",
                clustering_dir=output_root / "clustering",
                review_dir=output_root / "review",
                training_dir=output_root / "training",
            ),
            date_range=DateRangeConfig(start=date(2023, 1, 1), end=date(2023, 1, 1)),
            data=DataConfig(
                bbox=BBoxConfig(lat_min=33.60, lat_max=33.95, lon_min=-118.40, lon_max=-118.00),
                transceiver_class="A",
                vessel_type_whitelist=list(range(60, 90)),
                invalid_sog_threshold=0.0,
                cog_sentinel=360.0,
                timezone="UTC",
            ),
            trajectory=TrajectoryConfig(
                gap_seconds=120,
                interpolation_seconds=1,
                downsample_seconds=120,
                cog_nan_ratio_threshold=0.30,
                max_consecutive_cog_nan=10,
                min_raw_points=4,
                min_downsampled_steps=15,
                utm_epsg=32611,
            ),
            clustering=ClusteringConfig(
                sample_size_for_search=50,
                silhouette_sample_size=50,
                epsilon_grid_meters=[100.0],
                delta_grid_steps=[20],
                sigma_grid=[0.5],
                similarity_threshold=0.7,
                min_cluster_size=2,
                grid_size_meters=2000.0,
                direction_sectors=8,
                length_ratio_min=0.5,
                length_ratio_max=2.0,
                n_jobs=1,
                kmeans_n_init=5,
            ),
            training=TrainingConfig(
                models=["lstm", "gru", "bilstm"],
                online_models=["lstm", "gru"],
                global_baseline_enabled=False,
                global_baseline_name="global",
                global_baseline_models=["lstm", "gru", "bilstm"],
                global_baseline_online_models=["lstm", "gru"],
                skip_existing_folds=False,
                hidden_size=8,
                num_layers=1,
                batch_size=2,
                epochs=1,
                learning_rate=0.001,
                learning_rate_after_epoch=1,
                learning_rate_decay=0.2,
                gradient_clip=1.0,
                folds=2,
                weight_decay=0.0,
                adam_beta1=0.9,
                adam_beta2=0.999,
                adam_eps=1e-8,
                device="cpu",
                early_stopping_enabled=False,
                early_stopping_patience=5,
                early_stopping_min_delta=1e-4,
                early_stopping_min_epochs=1,
            ),
            evaluation=EvaluationConfig(
                rolling_enabled=True,
                rolling_models=["lstm", "gru", "bilstm"],
                rolling_history_steps=4,
                rolling_warmup_steps=2,
                rolling_horizons=[2],
                rolling_stride_steps=1,
            ),
            review=ReviewConfig(max_representatives_per_cluster=2),
        )

    return _make
