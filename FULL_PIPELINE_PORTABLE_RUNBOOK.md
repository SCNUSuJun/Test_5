# Full Pipeline Portable Runbook

This document is a portable run guide for the `marinecadastre-ais-pipeline` project after it has been extracted from a zip archive. All commands assume that the user first changes into the extracted project root. No absolute machine-specific path is required.

The guide covers:

1. environment preparation,
2. a full monthly end-to-end run,
3. stage-by-stage execution,
4. grouped, global-selected, GRU, and RNN runs,
5. namespace merge,
6. isolated “terminal screenshot” runs that do not pollute the canonical project outputs.

## 1. Preconditions

The extracted project should contain at least these folders:

- `src/`
- `configs/`
- `datasets/`
- `scripts/`

The daily AIS zip files must be placed in `datasets/`, for example:

- `datasets/AIS_2024_06_01.zip`
- `datasets/AIS_2024_06_02.zip`
- `...`

## 2. Enter Project Root

Run:

```bash
cd /path/to/extracted/project
```

All later commands assume the current directory is the project root.

## 3. Create or Activate Python Environment

### Option A: plain venv

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

### Option B: requirements file

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Base Environment Variables

Run these once per terminal session:

```bash
export PYTHONPATH=src
export PYTHONUNBUFFERED=1
export REPO_ROOT="$PWD"
export MONTH="lalb_2024_06"
```

Replace `lalb_2024_06` with another monthly config stem when needed, for example:

- `lalb_2024_01`
- `lalb_2024_02`
- `lalb_2024_12`

## 5. Sanity Checks Before Running

Check that the config file exists:

```bash
ls "configs/${MONTH}.yaml"
```

Check that the daily raw data exist:

```bash
find datasets -maxdepth 1 -name 'AIS_2024_06_*.zip' | sort | sed -n '1,10p'
```

For a different month, adjust `2024_06` in the glob.

Check CLI help:

```bash
python -m marinecadastre_ais_pipeline.cli --help
```

## 6. Canonical Full Monthly Run

This is the standard grouped monthly run that writes into the normal project folders configured by the YAML file.

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose export-cluster-review
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose evaluate-models
```

Important note:

- after `export-cluster-review`, inspect `review/group_mapping.yaml`;
- if necessary, edit the cluster-to-group assignment before `train-models`.

## 7. Stage-by-Stage Canonical Commands

Each stage can be executed independently, as long as its required inputs already exist.

### Stage 1: prepare raw points

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose prepare-raw
```

Main outputs:

- `data/intermediate/${MONTH}/filtered_points/`
- `data/intermediate/${MONTH}/prepare_raw_summary.json`

### Stage 2: build trajectories

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose build-trajectories
```

Requires:

- `data/intermediate/${MONTH}/filtered_points/`

Main outputs:

- `data/intermediate/${MONTH}/trajectories/trajectories.parquet`
- `data/intermediate/${MONTH}/trajectories/trajectory_summary.json`

### Stage 3: cluster trajectories

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose cluster-trajectories
```

Requires:

- `data/intermediate/${MONTH}/trajectories/trajectories.parquet`

Main outputs:

- `data/outputs/${MONTH}/clustering/best_clustering_params.json`
- `data/outputs/${MONTH}/clustering/parameter_search_results.json`
- `data/outputs/${MONTH}/clustering/cluster_run_metadata.json`
- `data/outputs/${MONTH}/clustering/cluster_summary.csv`
- `data/outputs/${MONTH}/clustering/clustered_trajectories.parquet`

### Stage 4: export cluster review

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose export-cluster-review
```

Requires:

- `data/outputs/${MONTH}/clustering/clustered_trajectories.parquet`

Main outputs:

- `data/outputs/${MONTH}/review/cluster_map.png`
- `data/outputs/${MONTH}/review/representative_tracks.png`
- `data/outputs/${MONTH}/review/cluster_summary.csv`
- `data/outputs/${MONTH}/review/group_mapping.yaml`

### Stage 5: grouped training

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose train-models
```

Requires:

- `data/outputs/${MONTH}/clustering/clustered_trajectories.parquet`
- `data/outputs/${MONTH}/review/group_mapping.yaml`

Main outputs:

- `data/outputs/${MONTH}/training/training_manifest.json`
- fold directories containing:
  - `model.pt`
  - `scaler.json`
  - `split.json`
  - `history.csv`

### Stage 6: grouped evaluation

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}.yaml" --verbose evaluate-models
```

Requires:

- grouped training outputs already written

Main outputs:

- `data/outputs/${MONTH}/training/evaluation_summary.csv`
- `data/outputs/${MONTH}/training/trajectory_metrics.csv`
- possibly rolling files if enabled in the config

## 8. Running the Fair Global-Selected Baseline

Use the `_global.yaml` config for the same month.

Example:

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_global.yaml" --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_global.yaml" --verbose evaluate-models
```

Important note:

- `global-selected` is not “all trajectories in the month”;
- it is the deduplicated union of the trajectories selected by the grouped pipeline.

## 9. Running the GRU Baseline

Example:

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_gru_baseline.yaml" --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_gru_baseline.yaml" --verbose evaluate-models
```

The GRU baseline typically writes into:

- `data/outputs/${MONTH}/training/_namespaced/gru_baseline/`

## 10. Running the RNN Baseline

Example:

```bash
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_rnn_baseline.yaml" --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config "configs/${MONTH}_rnn_baseline.yaml" --verbose evaluate-models
```

The RNN baseline typically writes into:

- `data/outputs/${MONTH}/training/_namespaced/rnn_baseline/`

## 11. Namespace Merge

If GRU and RNN were run via namespaced outputs, merge them back into the monthly root after both are finished.

Example for June:

```bash
python scripts/merge_training_namespaces.py --root "$REPO_ROOT" --months 06 --namespaces gru_baseline rnn_baseline
```

Adjust `06` for other months.

## 12. Quick Output Inspection Commands

### Check review outputs

```bash
find "data/outputs/${MONTH}/review" -maxdepth 1 -type f | sort
```

### Preview grouping file

```bash
sed -n '1,80p' "data/outputs/${MONTH}/review/group_mapping.yaml"
```

### Preview training manifest

```bash
sed -n '1,80p' "data/outputs/${MONTH}/training/training_manifest.json"
```

### Preview evaluation summary

```bash
sed -n '1,40p' "data/outputs/${MONTH}/training/evaluation_summary.csv"
```

## 13. Portable Isolated Capture Runs

These commands are for screenshot collection or reproducibility demonstrations. They do not overwrite the canonical outputs under `data/intermediate/` and `data/outputs/`.

### 13.1 Helper Function

Run this once in the shell:

```bash
make_capture_cfg() {
  export BASE_CONFIG="$1"
  export TARGET_CONFIG="$2"
  python - <<'PY'
from pathlib import Path
import os
import yaml

base_config = Path(os.environ["BASE_CONFIG"]).resolve()
target_config = Path(os.environ["TARGET_CONFIG"]).resolve()
repo_root = Path(os.environ["REPO_ROOT"]).resolve()

cfg = yaml.safe_load(base_config.read_text(encoding="utf-8"))

cfg["project_name"] = os.environ["PROJECT_NAME"]
cfg["paths"]["dataset_dir"] = str(repo_root / "datasets")
cfg["paths"]["lookup_path"] = str(repo_root / "data/reference/mmsi_vessel_type.parquet")
cfg["paths"]["output_root"] = os.environ["OUTPUT_ROOT"]
cfg["paths"]["intermediate_root"] = os.environ["INTERMEDIATE_ROOT"]
cfg["paths"]["filtered_points_dir"] = os.environ["FILTERED_POINTS_DIR"]
cfg["paths"]["trajectories_path"] = os.environ["TRAJECTORIES_PATH"]
cfg["paths"]["clustering_dir"] = os.environ["CLUSTERING_DIR"]
cfg["paths"]["review_dir"] = os.environ["REVIEW_DIR"]
cfg["paths"]["training_dir"] = os.environ["TRAINING_DIR"]

if "SKIP_EXISTING_FOLDS" in os.environ:
    cfg["training"]["skip_existing_folds"] = os.environ["SKIP_EXISTING_FOLDS"].lower() == "true"

if "OUTPUT_NAMESPACE_OVERRIDE" in os.environ:
    cfg["training"]["output_namespace"] = os.environ["OUTPUT_NAMESPACE_OVERRIDE"]

target_config.parent.mkdir(parents=True, exist_ok=True)
target_config.write_text(
    yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True),
    encoding="utf-8",
)
print(target_config)
PY
}
```

### 13.2 Isolated full run from raw data

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/full_run_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

unset SKIP_EXISTING_FOLDS OUTPUT_NAMESPACE_OVERRIDE

export PROJECT_NAME="${MONTH}_capture_full"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$ROOT/run/intermediate/filtered_points"
export TRAJECTORIES_PATH="$ROOT/run/intermediate/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$ROOT/run/outputs/clustering"
export REVIEW_DIR="$ROOT/run/outputs/review"
export TRAINING_DIR="$ROOT/run/outputs/training"

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose prepare-raw |& tee "$ROOT/logs/01_prepare_raw.log"
python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose build-trajectories |& tee "$ROOT/logs/02_build_trajectories.log"
python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose cluster-trajectories |& tee "$ROOT/logs/03_cluster_trajectories.log"
python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose export-cluster-review |& tee "$ROOT/logs/04_export_cluster_review.log"
python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose train-models |& tee "$ROOT/logs/05_train_models.log"
python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose evaluate-models |& tee "$ROOT/logs/06_evaluate_models.log"
```

## 14. Stage-Specific Isolated Capture Runs

These are useful when you want to begin from a later stage and reuse existing project outputs.

### 14.1 Capture only `prepare-raw`

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/01_prepare_raw_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

unset SKIP_EXISTING_FOLDS OUTPUT_NAMESPACE_OVERRIDE

export PROJECT_NAME="${MONTH}_capture_prepare_raw"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$ROOT/run/intermediate/filtered_points"
export TRAJECTORIES_PATH="$ROOT/run/intermediate/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$ROOT/run/outputs/clustering"
export REVIEW_DIR="$ROOT/run/outputs/review"
export TRAINING_DIR="$ROOT/run/outputs/training"

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose prepare-raw |& tee "$ROOT/logs/01_prepare_raw.log"
```

### 14.2 Capture only `build-trajectories`, reusing existing filtered points

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/02_build_trajectories_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

unset SKIP_EXISTING_FOLDS OUTPUT_NAMESPACE_OVERRIDE

export PROJECT_NAME="${MONTH}_capture_build_trajectories"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$ROOT/run/intermediate/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$ROOT/run/outputs/clustering"
export REVIEW_DIR="$ROOT/run/outputs/review"
export TRAINING_DIR="$ROOT/run/outputs/training"

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose build-trajectories |& tee "$ROOT/logs/02_build_trajectories.log"
```

### 14.3 Capture only `cluster-trajectories`, reusing existing trajectories

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/03_cluster_trajectories_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

unset SKIP_EXISTING_FOLDS OUTPUT_NAMESPACE_OVERRIDE

export PROJECT_NAME="${MONTH}_capture_cluster_trajectories"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$REPO_ROOT/data/intermediate/${MONTH}/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$ROOT/run/outputs/clustering"
export REVIEW_DIR="$ROOT/run/outputs/review"
export TRAINING_DIR="$ROOT/run/outputs/training"

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose cluster-trajectories |& tee "$ROOT/logs/03_cluster_trajectories.log"
```

### 14.4 Capture only `export-cluster-review`, reusing existing clustering outputs

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/04_export_cluster_review_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

unset SKIP_EXISTING_FOLDS OUTPUT_NAMESPACE_OVERRIDE

export PROJECT_NAME="${MONTH}_capture_export_cluster_review"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$REPO_ROOT/data/intermediate/${MONTH}/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$REPO_ROOT/data/outputs/${MONTH}/clustering"
export REVIEW_DIR="$ROOT/run/outputs/review"
export TRAINING_DIR="$ROOT/run/outputs/training"

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose export-cluster-review |& tee "$ROOT/logs/04_export_cluster_review.log"
```

### 14.5 Capture training only, fully fresh in an isolated directory

This version really retrains because no old training outputs are copied in.

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/05_train_models_fresh_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs"

export PROJECT_NAME="${MONTH}_capture_train_models_fresh"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$REPO_ROOT/data/intermediate/${MONTH}/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$REPO_ROOT/data/outputs/${MONTH}/clustering"
export REVIEW_DIR="$REPO_ROOT/data/outputs/${MONTH}/review"
export TRAINING_DIR="$ROOT/run/outputs/training"
export SKIP_EXISTING_FOLDS=false
export OUTPUT_NAMESPACE_OVERRIDE=""

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose train-models |& tee "$ROOT/logs/05_train_models.log"
```

### 14.6 Capture training only, partially reusing old outputs

This version copies old outputs, removes one fold, and then reruns only that missing fold while skipping the others. It is useful for screenshots because the log is short and still shows real training activity.

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/05_train_models_partial_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs" "$ROOT/run/outputs/training"

rsync -a "$REPO_ROOT/data/outputs/${MONTH}/training/" "$ROOT/run/outputs/training/"
rm -rf "$ROOT/run/outputs/training/group_a/lstm/fold_1"

export PROJECT_NAME="${MONTH}_capture_train_models_partial"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$REPO_ROOT/data/intermediate/${MONTH}/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$REPO_ROOT/data/outputs/${MONTH}/clustering"
export REVIEW_DIR="$REPO_ROOT/data/outputs/${MONTH}/review"
export TRAINING_DIR="$ROOT/run/outputs/training"
export SKIP_EXISTING_FOLDS=true
export OUTPUT_NAMESPACE_OVERRIDE=""

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose train-models |& tee "$ROOT/logs/05_train_models_partial.log"
```

### 14.7 Capture evaluation only, reusing old training outputs

```bash
ROOT="$REPO_ROOT/_terminal_capture/${MONTH}/06_evaluate_models_$(date +%Y%m%d_%H%M%S)"
CFG="$ROOT/configs/run.yaml"
mkdir -p "$ROOT/logs" "$ROOT/run/outputs/training"

rsync -a "$REPO_ROOT/data/outputs/${MONTH}/training/" "$ROOT/run/outputs/training/"

export PROJECT_NAME="${MONTH}_capture_evaluate_models"
export OUTPUT_ROOT="$ROOT/run/outputs"
export INTERMEDIATE_ROOT="$ROOT/run/intermediate"
export FILTERED_POINTS_DIR="$REPO_ROOT/data/intermediate/${MONTH}/filtered_points"
export TRAJECTORIES_PATH="$REPO_ROOT/data/intermediate/${MONTH}/trajectories/trajectories.parquet"
export CLUSTERING_DIR="$REPO_ROOT/data/outputs/${MONTH}/clustering"
export REVIEW_DIR="$REPO_ROOT/data/outputs/${MONTH}/review"
export TRAINING_DIR="$ROOT/run/outputs/training"
export SKIP_EXISTING_FOLDS=true
export OUTPUT_NAMESPACE_OVERRIDE=""

make_capture_cfg "configs/${MONTH}.yaml" "$CFG"

python -m marinecadastre_ais_pipeline.cli --config "$CFG" --verbose evaluate-models |& tee "$ROOT/logs/06_evaluate_models.log"
```

## 15. Common Problems

### Problem: raw data not found

Check:

```bash
find datasets -maxdepth 1 -type f | sed -n '1,20p'
```

If the capture config was generated into another folder and the run complains about missing `datasets`, make sure `make_capture_cfg` writes:

- `paths.dataset_dir = "$REPO_ROOT/datasets"`
- `paths.lookup_path = "$REPO_ROOT/data/reference/mmsi_vessel_type.parquet"`

### Problem: training keeps skipping everything

That is expected when:

- you copied old training outputs into the isolated training directory, and
- `SKIP_EXISTING_FOLDS=true`

To force retraining:

- do not copy the old training directory, or
- remove one specific fold before running, or
- set `SKIP_EXISTING_FOLDS=false`

### Problem: evaluation says manifest not found

Check:

```bash
find "data/outputs/${MONTH}/training" -name training_manifest.json
```

### Problem: training fails after clustering

Check:

```bash
sed -n '1,80p' "data/outputs/${MONTH}/review/group_mapping.yaml"
```

Some groups may be empty or too small.

## 16. First Practical Reproduction Path

For a first-time reproducer, the safest order is:

1. run one month only, preferably June 2024;
2. complete the six grouped stages;
3. inspect review outputs and grouped evaluation summary;
4. run the `_global` config;
5. if needed, run GRU and RNN baselines;
6. merge namespaced outputs;
7. only after one month works, expand to the full 2024 chain.
