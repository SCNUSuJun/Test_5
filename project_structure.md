# Project Structure

## 1. Overview

```mermaid
flowchart TB
  subgraph root ["Repository Root: test5"]
    meta["Metadata and project notes"]
    cfg["Configuration layer"]
    code["Core package"]
    tst["Tests"]
    raw["Raw AIS ZIP archives"]
    mid["Intermediate artifacts"]
    out["Outputs and run records"]
    bak["Historical backups"]
  end
  CLI["CLI: prepare-raw / build-trajectories / cluster-trajectories / export-cluster-review / train-models / evaluate-models"] --> code
  cfg --> CLI
  raw --> mid
  mid --> out
```

## 2. Root-Level Files and Directories

| Path | Purpose |
| --- | --- |
| [`.gitignore`](.gitignore) | Excludes caches, virtual environments, large datasets, intermediate artifacts, and local ZIP archives. |
| [`README.md`](README.md) | High-level project description and example commands. |
| [`project_structure.md`](project_structure.md) | This document: structure, configuration roles, and evidence-chain notes for the thesis. |
| [`thesis_outline.md`](thesis_outline.md) | Suggested thesis chapter outline aligned with the implementation. |
| [`pyproject.toml`](pyproject.toml) | Package metadata, dependencies, and CLI entry point. |
| [`requirements.txt`](requirements.txt) | Pip-style dependency list aligned with `pyproject.toml`. |
| [`IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`](IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md) | Consolidated report for grouped versus `global_selected` results across 2024. |
| [`IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md`](IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md) | Historical project log covering the main experiments and later baseline additions. |
| [`BACKUP_REFRESHED_MONTHLY_SUMMARIES_BEFORE_GRU_RNN_2026-04-09/`](BACKUP_REFRESHED_MONTHLY_SUMMARIES_BEFORE_GRU_RNN_2026-04-09) | Backup of monthly summaries before the GRU/RNN reruns. |

## 3. Active Source Package

Active package directory: [`src/marinecadastre_ais_pipeline/`](src/marinecadastre_ais_pipeline/)

| File | Purpose |
| --- | --- |
| `__init__.py` | Package exports. |
| `__main__.py` | Enables `python -m marinecadastre_ais_pipeline`. |
| `cli.py` | Command dispatcher for the six pipeline stages. |
| `config.py` | YAML loading and strongly typed configuration objects. |
| `common.py` | Shared helpers for logging, directories, JSON IO, and worker resolution. |
| `prepare.py` | Raw AIS point preprocessing and daily parquet generation. |
| `lookup.py` | MMSI vessel-type lookup loading and conflict handling. |
| `geo.py` | Projection and geographic metric utilities. |
| `trajectories.py` | Point-to-trajectory reconstruction, interpolation, and downsampling. |
| `clustering.py` | Candidate filtering, LCSS similarity, and spectral clustering. |
| `review.py` | Review exports such as `cluster_map.png`, `representative_tracks.png`, and `group_mapping.yaml`. |
| `models.py` | RNN, LSTM, GRU, and Bi-LSTM sequence regressors. |
| `training.py` | Grouped/global training, k-fold cross-validation, and model/history export. |
| `evaluation.py` | Offline, online, and rolling-online evaluation plus summary generation. |

Recommended reading order for thesis writing:

1. [config.py](src/marinecadastre_ais_pipeline/config.py)
2. [clustering.py](src/marinecadastre_ais_pipeline/clustering.py)
3. [review.py](src/marinecadastre_ais_pipeline/review.py)
4. [training.py](src/marinecadastre_ais_pipeline/training.py)
5. [evaluation.py](src/marinecadastre_ais_pipeline/evaluation.py)

## 4. Tests

Test directory: [`tests/`](tests/)

| File | Purpose |
| --- | --- |
| `conftest.py` | Shared fixtures and test path setup. |
| `test_lookup_and_prepare.py` | Lookup loading and raw preprocessing coverage. |
| `test_trajectories.py` | Trajectory segmentation, interpolation, and downsampling checks. |
| `test_clustering.py` | LCSS distance and outlier relabeling coverage. |
| `test_training_evaluation.py` | Minimal end-to-end checks for training and evaluation. |

## 5. Configurations

Configuration directory: [`configs/`](configs/)

The active repository currently contains **53 YAML files**, mainly grouped into:

- Historical or reference runs: `lalb_jan2023.yaml`, `lalb_jun2024.yaml`, `lalb_jul2024.yaml`, `lalb_full_2023_2024.yaml`, `lalb_jun2024_rerun_20260405.yaml`
- Monthly grouped runs for `2024-01` to `2024-12`
- Monthly `global_selected` baselines for `2024-01` to `2024-12`
- Monthly GRU baselines for `2024-01` to `2024-12`
- Monthly RNN baselines for `2024-01` to `2024-12`

The fields that matter most for thesis interpretation are:

- `project_name`
- `date_range`
- `paths.*`
- `clustering.*`
- `training.models`
- `training.folds`
- `training.batch_size`
- `training.epochs`
- `training.early_stopping_*`
- `evaluation.online_models`
- `evaluation.rolling_enabled`

## 6. Data and Artifacts

### 6.1 Raw Input Data

- `datasets/` contains approximately 731 daily `AIS_YYYY_MM_DD.zip` archives.
- These are the raw MarineCadastre AIS inputs for 2023 and 2024.
- They are large and are best kept as local evidence rather than embedded verbatim into the main report.

### 6.2 Intermediate Data

Typical structure:

```text
data/intermediate/<run_name>/
  filtered_points/
    AIS_YYYY_MM_DD.parquet
  trajectories/
    trajectories.parquet
    trajectory_summary.json
```

These files support execution and reproducibility, but they are not the highest-priority thesis evidence.

### 6.3 Output Data

The main thesis evidence is under [`data/outputs/`](data/outputs/), especially:

- `_batch_logs/` for month-by-month execution traces
- `<run>/clustering/` for clustering outputs and parameter records
- `<run>/review/` for human review artifacts and group mapping templates
- `<run>/training/` for model histories, manifests, and evaluation summaries
- `paper_figures_2024/` and `prediction_showcases_2024/` for publication-ready figures and case studies

## 7. Files Most Relevant to the Separate Code Listing

The separate code-listing PDF should focus on the active implementation and representative supporting records:

- Active source code in `src/`
- Supporting scripts in `scripts/`
- Validation coverage in `tests/`
- Experiment definitions in `configs/`
- One representative raw-data sample from `datasets/`
- Key review and training outputs such as `group_mapping.yaml`, `training_manifest.json`, `evaluation_summary.csv`, and `trajectory_metrics.csv`

Historical backups and ZIP archives remain useful evidence, but they should not replace the active implementation in the formal code-listing submission.
