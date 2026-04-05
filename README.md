# MarineCadastre AIS Pipeline

LA/LB (`San Pedro Bay`) MarineCadastre AIS 轨迹聚类与预测流水线。

当前工程包含：

- 点级预处理：`prepare-raw`
- 轨迹构建：`build-trajectories`
- LCSS + 谱聚类：`cluster-trajectories`
- review 导出：`export-cluster-review`
- 模型训练：`train-models`
- 模型评估：`evaluate-models`
- 额外的 `rolling_online` 多步滚动在线评估

## 目录

- `src/marinecadastre_ais_pipeline/`: 主源码
- `configs/`: 运行配置
- `tests/`: 单元测试
- `datasets/`: 原始 AIS 日 ZIP 文件
- `data/intermediate/`: 中间产物
- `data/outputs/`: 聚类、review、训练、评估结果

## 运行

```bash
cd /Volumes/毕设实验/test5
export PYTHONPATH=src
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose export-cluster-review
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose evaluate-models
```

## 配置

主要配置文件：

- `configs/lalb_jan2023.yaml`
- `configs/lalb_jun2024.yaml`
- `configs/lalb_full_2023_2024.yaml`

其中 `lalb_jun2024.yaml` 已包含：

- 第二次正式聚类参数：`epsilon=500m`, `delta=60`, `sigma=0.93`
- `rolling_online` 评估配置

## 测试

```bash
cd /Volumes/毕设实验/test5
export PYTHONPATH=src
pytest -q tests/test_lookup_and_prepare.py tests/test_trajectories.py tests/test_clustering.py tests/test_training_evaluation.py
```

## 说明

`data/reference/mmsi_vessel_type.parquet` 是可选 lookup 文件。若不存在，空 `VesselType` 记录会被直接丢弃。
