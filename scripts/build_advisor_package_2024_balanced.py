from __future__ import annotations

import argparse
import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


PACKAGE_STEM = "test5_advisor_project_body_2024_balanced_2026-04-19"
ARCHIVE_NAME = f"{PACKAGE_STEM}.zip"
STAGING_ROOT_NAME = "_package_staging"
MONTHS = [f"{month:02d}" for month in range(1, 13)]
SAMPLE_MONTHS = ["01", "06", "12"]

ROOT_FILES = [
    "README.md",
    "project_structure.md",
    "pyproject.toml",
    "requirements.txt",
]
ROOT_DIRS = ["src", "configs", "scripts"]
OUTPUT_EXTRAS = ["_batch_logs", "paper_figures_2024", "prediction_showcases_2024"]
EXCLUDED_ROOT_PREFIXES = {
    ".git",
    ".pytest_cache",
    "_tmp",
    "backup_",
    "BACKUP_REFRESHED_MONTHLY_SUMMARIES_BEFORE_GRU_RNN_2026-04-09",
    "thesis_",
    "thesis_code_listing",
    "datasets",
    "tests",
}
EXCLUDED_OUTPUT_DIRS = {
    "lalb_jan2023",
    "lalb_full_2023_2024",
    "lalb_jun2024",
    "lalb_jul2024",
    "lalb_jun2024_rerun_20260405",
    "smoke",
}
EXCLUDED_TREE_DIR_NAMES = {"__pycache__", ".git", ".pytest_cache"}
EXCLUDED_FILE_NAMES = {".DS_Store"}
MONTHLY_ALLOWED_SUFFIXES = {".json", ".csv", ".yaml", ".png", ".html", ".log"}
HEAVY_OUTPUT_SUFFIXES = {".pt", ".parquet", ".npy", ".npz", ".lock"}
SAMPLE_MONTH_REQUIRED_FILES = [
    "clustering/best_clustering_params.json",
    "clustering/cluster_summary.csv",
    "review/cluster_map.png",
    "review/group_mapping.yaml",
    "review/representative_tracks.png",
    "training/training_manifest.json",
    "training/evaluation_summary.csv",
    "training/trajectory_metrics.csv",
]


@dataclass(slots=True)
class PackageStats:
    file_count: int
    total_bytes: int


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="build-advisor-package-2024-balanced",
        description="Create the balanced advisor-facing 2024 project-body package.",
    )
    parser.add_argument("--root", default=".", help="Repository root. Defaults to the current directory.")
    parser.add_argument(
        "--keep-staging",
        action="store_true",
        help="Keep the staging directory after the archive is created.",
    )
    return parser


def ensure_clean_dir(path: Path) -> Path:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def format_bytes(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


def iter_files(root: Path) -> list[Path]:
    paths: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name not in EXCLUDED_TREE_DIR_NAMES and not name.startswith(".")
        )
        for filename in sorted(filenames):
            if filename in EXCLUDED_FILE_NAMES or filename.startswith("."):
                continue
            paths.append(Path(dirpath) / filename)
    return paths


def copy_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def copy_tree_filtered(source_root: Path, destination_root: Path, *, predicate) -> int:
    copied = 0
    for source_file in iter_files(source_root):
        relative_path = source_file.relative_to(source_root)
        if not predicate(relative_path):
            continue
        copy_file(source_file, destination_root / relative_path)
        copied += 1
    return copied


def should_copy_general_file(relative_path: Path) -> bool:
    if any(part in EXCLUDED_TREE_DIR_NAMES for part in relative_path.parts):
        return False
    if relative_path.suffix in {".pyc"}:
        return False
    return True


def should_copy_monthly_output(relative_path: Path) -> bool:
    if any(part in EXCLUDED_TREE_DIR_NAMES for part in relative_path.parts):
        return False
    if relative_path.name in EXCLUDED_FILE_NAMES:
        return False
    if relative_path.suffix in HEAVY_OUTPUT_SUFFIXES:
        return False
    return relative_path.suffix in MONTHLY_ALLOWED_SUFFIXES


def should_copy_light_output(relative_path: Path) -> bool:
    if any(part in EXCLUDED_TREE_DIR_NAMES for part in relative_path.parts):
        return False
    if relative_path.name in EXCLUDED_FILE_NAMES:
        return False
    if relative_path.suffix in HEAVY_OUTPUT_SUFFIXES:
        return False
    return True


def latest_file_date(root: Path, *, predicate=None) -> str:
    latest_timestamp = None
    for path in iter_files(root):
        relative_path = path.relative_to(root)
        if predicate is not None and not predicate(relative_path):
            continue
        timestamp = path.stat().st_mtime
        if latest_timestamp is None or timestamp > latest_timestamp:
            latest_timestamp = timestamp
    if latest_timestamp is None:
        raise FileNotFoundError(f"No matching files found under {root}")
    return datetime.fromtimestamp(latest_timestamp).strftime("%Y-%m-%d")


def collect_stats(root: Path) -> PackageStats:
    total_bytes = 0
    file_count = 0
    for path in iter_files(root):
        total_bytes += path.stat().st_size
        file_count += 1
    return PackageStats(file_count=file_count, total_bytes=total_bytes)


def collect_top_level_summary(staging_root: Path) -> list[tuple[str, PackageStats]]:
    summary_paths = [
        "src",
        "configs",
        "scripts",
        "data/outputs/_batch_logs",
        "data/outputs/paper_figures_2024",
        "data/outputs/prediction_showcases_2024",
        "data/reference",
    ]
    summary_paths.extend(f"data/outputs/lalb_2024_{month}" for month in MONTHS)

    summary: list[tuple[str, PackageStats]] = []
    for relative in summary_paths:
        path = staging_root / relative
        if path.exists():
            summary.append((relative, collect_stats(path)))
    return summary


def build_start_here(anchor_dates: dict[str, str]) -> str:
    return f"""
# START HERE

这是一个面向导师/陌生审阅者的 `2024` 全月项目本体平衡上传包。

它保留了：

- 核心代码、配置、脚本
- `2024-01` 到 `2024-12` 的最终月度结果目录
- 批量运行日志
- 论文级结果图和 prediction showcase

它明确排除了：

- 原始 AIS ZIP 数据
- `data/intermediate/` 中间产物
- 模型权重、聚类大矩阵和其他重二进制结果
- 论文/答辩辅助包、历史 zip、临时目录

## 建议阅读顺序

1. `README.md`
2. `project_structure.md`
3. `PACKAGE_MANIFEST.md`
4. `REPRODUCE_2024_LAST_RUN.md`
5. `data/outputs/_batch_logs/`
6. `data/outputs/lalb_2024_06/`
7. `data/outputs/lalb_2024_01/` 与 `data/outputs/lalb_2024_12/`
8. `data/outputs/paper_figures_2024/`
9. `data/outputs/prediction_showcases_2024/`

## 这包对应的最终时间锚点

- `2026-04-09`: 2024 全月训练汇总与批量日志
- `2026-04-11`: `prediction_showcases_2024`
- `2026-04-12`: `paper_figures_2024`

本次打包按实际文件时间确认得到：

- 月度主结果最新日期：`{anchor_dates["monthly_outputs"]}`
- showcase 最新日期：`{anchor_dates["prediction_showcases"]}`
- 论文图表最新日期：`{anchor_dates["paper_figures"]}`

## 包的用途

- 帮助一个不了解该项目的人快速理解仓库结构与实验链路
- 审阅 `2024` 全年 grouped / global / baseline 结果证据
- 按文档重建完整流程

它不是一个包含原始数据与全部大体积运行二进制的自包含镜像。
"""


def build_reproduce_doc() -> str:
    months = " ".join(MONTHS)
    return f"""
# REPRODUCE 2024 LAST RUN

## 环境要求

- Python `>=3.12`
- 建议在仓库根目录执行以下命令

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
export PYTHONPATH=src
```

## 原始数据与可选 lookup

- 原始数据预期位置：`datasets/AIS_YYYY_MM_DD.zip`
- 本上传包 **不包含** `datasets/`
- `data/reference/mmsi_vessel_type.parquet` 当前未随包提供
- 该 lookup 为 optional file；如果缺失，流水线会直接丢弃 `VesselType` 为空的记录
- 详见：`data/reference/README_LOOKUP_OPTIONAL.md`

## 主流程命令顺序

每个主配置都遵循同一条 CLI 流水线：

1. `prepare-raw`
2. `build-trajectories`
3. `cluster-trajectories`
4. `export-cluster-review`
5. `train-models`
6. `evaluate-models`

示例：`2024-06` grouped 主配置

```bash
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose export-cluster-review
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose evaluate-models
```

## 2024 全月组织方式

### 1. grouped 主配置

- 配置文件：`configs/lalb_2024_01.yaml` 到 `configs/lalb_2024_12.yaml`
- 这一步负责从 raw data 一路生成每个月的 `clustering/`, `review/`, `training/`

```bash
for month in {months}; do
  for step in prepare-raw build-trajectories cluster-trajectories export-cluster-review train-models evaluate-models; do
    python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}.yaml" --verbose "${{step}}"
  done
done
```

### 2. global baseline 配置

- 配置文件：`configs/lalb_2024_01_global.yaml` 到 `configs/lalb_2024_12_global.yaml`
- 在 grouped 产出的 review/group mapping 基础上，补跑 global baseline
- 通常只需要 `train-models` 与 `evaluate-models`

```bash
for month in {months}; do
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_global.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_global.yaml" --verbose evaluate-models
done
```

### 3. GRU / RNN baseline 配置

- 配置文件：
  - `configs/lalb_2024_01_gru_baseline.yaml` 到 `configs/lalb_2024_12_gru_baseline.yaml`
  - `configs/lalb_2024_01_rnn_baseline.yaml` 到 `configs/lalb_2024_12_rnn_baseline.yaml`
- 同样只需要 `train-models` 与 `evaluate-models`

```bash
for month in {months}; do
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_gru_baseline.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_gru_baseline.yaml" --verbose evaluate-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_rnn_baseline.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${{month}}_rnn_baseline.yaml" --verbose evaluate-models
done
```

### 4. merge training namespaces

GRU / RNN 补跑完成后，用下面的脚本把 namespaced 结果合并回每个月最终的：

- `training_manifest.json`
- `trajectory_metrics.csv`
- `evaluation_summary.csv`

```bash
python scripts/merge_training_namespaces.py --root . --months {months} --project-prefix lalb_2024 --namespaces gru_baseline rnn_baseline
```

## 图表脚本

### 论文级 2024 图表

```bash
python scripts/generate_2024_paper_figures.py
```

### prediction showcase

```bash
python scripts/generate_prediction_showcases.py --months 06 05
```

注意：

- `generate_prediction_showcases.py` 依赖 `model.pt`
- 本上传包为了控制体积，**没有包含** `model.pt`
- 因此该脚本只能在完整重资产工作区中复跑，或者在你重新完成训练之后复跑

## 包内能做什么，不能做什么

可以：

- 查看完整代码与配置
- 审阅 `2024` 全月最终结果
- 核对 grouped / global / GRU / RNN 补跑后的汇总文件
- 重新生成 `paper_figures_2024` 这类依赖 CSV / JSON 的图表

不能：

- 仅靠此包直接重做原始数据处理
- 仅靠此包直接重建 `prediction_showcases_2024`
- 仅靠此包直接恢复全部二进制重资产结果
"""


def build_lookup_readme() -> str:
    return """
# README LOOKUP OPTIONAL

预期路径：`data/reference/mmsi_vessel_type.parquet`

该文件用于 MMSI 到船型信息的 lookup。

当前平衡上传包没有包含这个 parquet，原因是：

- 它不是理解项目结构与审阅 2024 结果链路所必需
- README 已将其定义为 optional lookup

如果该文件缺失，流水线仍可运行，但会直接丢弃 `VesselType` 为空的记录。

如果需要完全按历史方式重跑 raw preprocessing，请在完整工作区中补回该 parquet。
"""


def build_package_manifest(anchor_dates: dict[str, str], summary: list[tuple[str, PackageStats]], stats: PackageStats) -> str:
    included_lines = "\n".join(
        f"- `{relative}`: {item.file_count} files, {format_bytes(item.total_bytes)}"
        for relative, item in summary
    )
    return f"""
# PACKAGE MANIFEST

## 包定位

这是 `2024` 最后一次全月运行的项目本体平衡上传包。

用途：

- 让审阅者理解代码、配置、运行记录与图表产物
- 审阅 `2024` 全年月度结果链路
- 根据文档回到完整工作区后重建流程

不是用途：

- 不提供 raw AIS ZIP 数据
- 不提供 `data/intermediate/`
- 不提供模型权重与聚类大矩阵等重二进制结果
- 不保证脱离原始数据后可直接离线复跑全部链路

## 最后一次运行的实际时间锚点

- `2026-04-09`: 2024 全月训练汇总与批量日志
- `2026-04-11`: `prediction_showcases_2024`
- `2026-04-12`: `paper_figures_2024`

按源目录实际文件时间确认：

- 月度主结果最新日期：`{anchor_dates["monthly_outputs"]}`
- showcase 最新日期：`{anchor_dates["prediction_showcases"]}`
- 论文图表最新日期：`{anchor_dates["paper_figures"]}`

## Included

- 根文件：`README.md`, `project_structure.md`, `pyproject.toml`, `requirements.txt`
- 代码目录：`src/`, `configs/`, `scripts/`
- 月度结果：`data/outputs/lalb_2024_01` 到 `data/outputs/lalb_2024_12`
- 批量日志：`data/outputs/_batch_logs/`
- 论文图表：`data/outputs/paper_figures_2024/`
- showcase：`data/outputs/prediction_showcases_2024/`
- reference 说明：`data/reference/README_LOOKUP_OPTIONAL.md`
- 包内说明：`START_HERE.md`, `REPRODUCE_2024_LAST_RUN.md`, `PACKAGE_MANIFEST.md`

### Included file summary

{included_lines}

## Excluded

- 原始数据：`datasets/`
- 中间产物：`data/intermediate/`
- 测试目录：`tests/`
- Git 与缓存：`.git/`, `.pytest_cache/`, `__pycache__/`
- 临时目录：`_tmp*`
- 历史备份：`backup_*`, `BACKUP_REFRESHED_MONTHLY_SUMMARIES_BEFORE_GRU_RNN_2026-04-09/`
- 论文/答辩相关：`thesis_*`, `thesis_code_listing/`
- 历史压缩包：仓库内已有的所有 `*.zip`
- 非本次范围输出：`lalb_jan2023`, `lalb_full_2023_2024`, `lalb_jun2024`, `lalb_jul2024`, `lalb_jun2024_rerun_20260405`, `smoke`
- 重二进制结果：`*.pt`, `*.parquet`, `*.npy`, `*.npz`, `*.lock`

## 月度目录过滤规则

对于 `data/outputs/lalb_2024_01..12/`，本包只保留：

- `*.json`
- `*.csv`
- `*.yaml`
- `*.png`
- `*.html`
- `*.log`

因此会保留：

- clustering 参数记录与摘要
- review 图与 `group_mapping.yaml`
- training 的 manifest / metrics / history / split / scaler
- `_namespaced` 中 GRU / RNN 补跑后的轻量记录

同时会排除：

- `model.pt`
- 各类 `parquet`
- `spectral_embedding.npy`
- `similarity_matrix.npz`
- 其他 `.lock` 文件

## 体积与边界

- staging file count: `{stats.file_count}`
- staging size: `{format_bytes(stats.total_bytes)}`

结论：

- 该包足够支持“理解项目 + 审阅完整结果链 + 按文档重建流程”
- 它不是离线即开即跑的自包含数据镜像
"""


def build_docs(staging_root: Path, anchor_dates: dict[str, str], summary: list[tuple[str, PackageStats]], stats: PackageStats) -> None:
    write_text(staging_root / "START_HERE.md", build_start_here(anchor_dates))
    write_text(staging_root / "REPRODUCE_2024_LAST_RUN.md", build_reproduce_doc())
    write_text(
        staging_root / "PACKAGE_MANIFEST.md",
        build_package_manifest(anchor_dates, summary, stats),
    )
    write_text(
        staging_root / "data" / "reference" / "README_LOOKUP_OPTIONAL.md",
        build_lookup_readme(),
    )


def create_zip(staging_root: Path, archive_path: Path) -> None:
    if archive_path.exists():
        archive_path.unlink()
    with ZipFile(archive_path, mode="w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(iter_files(staging_root)):
            archive.write(path, arcname=path.relative_to(staging_root).as_posix())


def validate_sample_month(staging_root: Path, month: str) -> None:
    base = staging_root / "data" / "outputs" / f"lalb_2024_{month}"
    if not base.exists():
        raise FileNotFoundError(f"Missing sample month directory: {base}")
    for relative in SAMPLE_MONTH_REQUIRED_FILES:
        path = base / relative
        if not path.exists():
            raise FileNotFoundError(f"Missing required sample artifact: {path}")

    training_dir = base / "training"
    if not list(training_dir.rglob("history.csv")):
        raise FileNotFoundError(f"Missing fold history.csv under {training_dir}")
    if not list(training_dir.rglob("split.json")):
        raise FileNotFoundError(f"Missing fold split.json under {training_dir}")
    if not list(training_dir.rglob("scaler.json")):
        raise FileNotFoundError(f"Missing fold scaler.json under {training_dir}")


def validate_staging(staging_root: Path) -> None:
    required_paths = [
        staging_root / "START_HERE.md",
        staging_root / "REPRODUCE_2024_LAST_RUN.md",
        staging_root / "PACKAGE_MANIFEST.md",
        staging_root / "README.md",
        staging_root / "project_structure.md",
        staging_root / "pyproject.toml",
        staging_root / "requirements.txt",
        staging_root / "src",
        staging_root / "configs",
        staging_root / "scripts",
        staging_root / "data" / "outputs" / "_batch_logs",
        staging_root / "data" / "outputs" / "paper_figures_2024",
        staging_root / "data" / "outputs" / "prediction_showcases_2024",
        staging_root / "data" / "reference" / "README_LOOKUP_OPTIONAL.md",
    ]
    required_paths.extend(
        staging_root / "data" / "outputs" / f"lalb_2024_{month}"
        for month in MONTHS
    )

    for required in required_paths:
        if not required.exists():
            raise FileNotFoundError(f"Missing required staging path: {required}")

    for month in SAMPLE_MONTHS:
        validate_sample_month(staging_root, month)

    for path in iter_files(staging_root):
        relative = path.relative_to(staging_root)
        text = relative.as_posix()
        if text.startswith("datasets/"):
            raise RuntimeError(f"Forbidden path copied into staging: {text}")
        if text.startswith("data/intermediate/"):
            raise RuntimeError(f"Forbidden path copied into staging: {text}")
        if text.startswith("tests/"):
            raise RuntimeError(f"Forbidden path copied into staging: {text}")
        if text.startswith("thesis_") or text.startswith("thesis_code_listing/"):
            raise RuntimeError(f"Forbidden path copied into staging: {text}")
        if text.endswith(".zip"):
            raise RuntimeError(f"Unexpected zip file inside staging: {text}")
        if path.suffix in HEAVY_OUTPUT_SUFFIXES:
            raise RuntimeError(f"Heavy output unexpectedly copied into staging: {text}")


def validate_zip(archive_path: Path) -> None:
    with ZipFile(archive_path, mode="r") as archive:
        names = archive.namelist()

    required_names = [
        "START_HERE.md",
        "REPRODUCE_2024_LAST_RUN.md",
        "PACKAGE_MANIFEST.md",
        "README.md",
        "project_structure.md",
        "pyproject.toml",
        "requirements.txt",
        "data/reference/README_LOOKUP_OPTIONAL.md",
    ]
    for month in MONTHS:
        prefix = f"data/outputs/lalb_2024_{month}/"
        if not any(name.startswith(prefix) for name in names):
            raise FileNotFoundError(f"Missing required archive prefix: {prefix}")

    for prefix in [
        "src/",
        "configs/",
        "scripts/",
        "data/outputs/_batch_logs/",
        "data/outputs/paper_figures_2024/",
        "data/outputs/prediction_showcases_2024/",
    ]:
        if not any(name.startswith(prefix) for name in names):
            raise FileNotFoundError(f"Missing required archive prefix: {prefix}")

    for name in required_names:
        if name not in names:
            raise FileNotFoundError(f"Missing required archive file: {name}")

    forbidden_prefixes = [
        "datasets/",
        "data/intermediate/",
        "tests/",
        "thesis_",
        "thesis_code_listing/",
        "_tmp",
        "backup_",
        "BACKUP_REFRESHED_MONTHLY_SUMMARIES_BEFORE_GRU_RNN_2026-04-09/",
    ]
    forbidden_suffixes = [".pt", ".parquet", ".npy", ".npz", ".zip", ".lock"]

    for name in names:
        for prefix in forbidden_prefixes:
            if name.startswith(prefix):
                raise RuntimeError(f"Forbidden archive entry: {name}")
        for suffix in forbidden_suffixes:
            if name.endswith(suffix):
                raise RuntimeError(f"Forbidden archive entry: {name}")

    for month in SAMPLE_MONTHS:
        base = f"data/outputs/lalb_2024_{month}/training/"
        if not any(name.startswith(base) and name.endswith("history.csv") for name in names):
            raise FileNotFoundError(f"Missing sample history.csv for month {month}")
        if not any(name.startswith(base) and name.endswith("split.json") for name in names):
            raise FileNotFoundError(f"Missing sample split.json for month {month}")
        if not any(name.startswith(base) and name.endswith("scaler.json") for name in names):
            raise FileNotFoundError(f"Missing sample scaler.json for month {month}")


def copy_root_files(root: Path, staging_root: Path) -> None:
    for filename in ROOT_FILES:
        source = root / filename
        if not source.exists():
            raise FileNotFoundError(f"Missing required root file: {source}")
        copy_file(source, staging_root / filename)


def copy_root_dirs(root: Path, staging_root: Path) -> None:
    for dirname in ROOT_DIRS:
        source = root / dirname
        if not source.exists():
            raise FileNotFoundError(f"Missing required root directory: {source}")
        copy_tree_filtered(
            source,
            staging_root / dirname,
            predicate=should_copy_general_file,
        )


def copy_outputs(root: Path, staging_root: Path) -> None:
    outputs_root = root / "data" / "outputs"
    if not outputs_root.exists():
        raise FileNotFoundError(f"Missing outputs directory: {outputs_root}")

    for month in MONTHS:
        source = outputs_root / f"lalb_2024_{month}"
        if not source.exists():
            raise FileNotFoundError(f"Missing monthly output directory: {source}")
        copy_tree_filtered(
            source,
            staging_root / "data" / "outputs" / source.name,
            predicate=should_copy_monthly_output,
        )

    for dirname in OUTPUT_EXTRAS:
        source = outputs_root / dirname
        if not source.exists():
            raise FileNotFoundError(f"Missing output directory: {source}")
        copy_tree_filtered(
            source,
            staging_root / "data" / "outputs" / dirname,
            predicate=should_copy_light_output,
        )


def detect_anchor_dates(root: Path) -> dict[str, str]:
    outputs_root = root / "data" / "outputs"
    monthly_root = outputs_root / "lalb_2024_01"
    if not monthly_root.exists():
        raise FileNotFoundError(f"Missing monthly output directory: {monthly_root}")

    monthly_latest = max(
        latest_file_date(outputs_root / f"lalb_2024_{month}", predicate=should_copy_monthly_output)
        for month in MONTHS
    )
    return {
        "monthly_outputs": monthly_latest,
        "prediction_showcases": latest_file_date(
            outputs_root / "prediction_showcases_2024",
            predicate=should_copy_light_output,
        ),
        "paper_figures": latest_file_date(
            outputs_root / "paper_figures_2024",
            predicate=should_copy_light_output,
        ),
    }


def main() -> None:
    args = build_parser().parse_args()
    root = Path(args.root).resolve()
    staging_root = root / STAGING_ROOT_NAME / PACKAGE_STEM
    archive_path = root / ARCHIVE_NAME

    anchor_dates = detect_anchor_dates(root)
    ensure_clean_dir(staging_root)
    copy_root_files(root, staging_root)
    copy_root_dirs(root, staging_root)
    copy_outputs(root, staging_root)

    stats_before_docs = collect_stats(staging_root)
    summary_before_docs = collect_top_level_summary(staging_root)
    build_docs(staging_root, anchor_dates, summary_before_docs, stats_before_docs)

    stats_after_docs = collect_stats(staging_root)
    summary_after_docs = collect_top_level_summary(staging_root)
    write_text(
        staging_root / "PACKAGE_MANIFEST.md",
        build_package_manifest(anchor_dates, summary_after_docs, stats_after_docs),
    )

    validate_staging(staging_root)
    create_zip(staging_root, archive_path)
    validate_zip(archive_path)

    print(f"Created archive: {archive_path}")
    print(f"Staging root: {staging_root}")
    print(f"File count: {stats_after_docs.file_count}")
    print(f"Staging size: {format_bytes(stats_after_docs.total_bytes)}")
    if not args.keep_staging:
        shutil.rmtree(staging_root)
        staging_parent = staging_root.parent
        try:
            staging_parent.rmdir()
        except OSError:
            pass
        print("Removed staging directory after validation.")


if __name__ == "__main__":
    main()
