# MarineCadastre AIS Pipeline

Trajectory clustering and sequence-based prediction pipeline for LA/LB (`San Pedro Bay`) MarineCadastre AIS data.

The active workflow contains:

- Point-level preprocessing: `prepare-raw`
- Trajectory construction: `build-trajectories`
- LCSS plus spectral clustering: `cluster-trajectories`
- Cluster review export: `export-cluster-review`
- Model training: `train-models`
- Model evaluation: `evaluate-models`
- Additional multi-step `rolling_online` evaluation

## Layout

- `src/marinecadastre_ais_pipeline/`: main source package
- `configs/`: experiment configurations
- `tests/`: unit tests
- `datasets/`: raw daily AIS ZIP archives
- `data/intermediate/`: intermediate artifacts
- `data/outputs/`: clustering, review, training, and evaluation outputs

## Run

```bash
export PYTHONPATH=src
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose export-cluster-review
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose evaluate-models
```

## Configurations

Primary configuration files:

- `configs/lalb_jan2023.yaml`
- `configs/lalb_jun2024.yaml`
- `configs/lalb_full_2023_2024.yaml`

`lalb_jun2024.yaml` already includes:

- The second formal clustering setup: `epsilon=500m`, `delta=60`, `sigma=0.93`
- `rolling_online` evaluation settings

## Tests

```bash
export PYTHONPATH=src
pytest -q tests/test_lookup_and_prepare.py tests/test_trajectories.py tests/test_clustering.py tests/test_training_evaluation.py
```

## Note

`data/reference/mmsi_vessel_type.parquet` is an optional lookup file. If it is missing, rows with empty `VesselType` values are dropped directly.
