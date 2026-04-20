# 2024-06 Second-Run Code Snapshot

这个目录是基于当前工程、按 `2024-06` 第二次正式运行口径恢复出来的代码快照。

恢复原则：

- 保留主流水线源码
- 保留 `lalb_jun2024.yaml`，并固定为第二次正式聚类参数
- 去掉后续新增的 `rolling_online` 评估代码和配置
- 不包含 `tests/`
- 不包含原始数据、预处理数据和实验输出

本快照对应的核心口径：

- 时间范围：`2024-06-01` 到 `2024-06-30`
- 边界框：`LAT 33.60~33.95, LON -118.40~-118.00`
- `TransceiverClass='A'`
- `VesselType` 白名单：`60-89`
- 聚类参数：`epsilon=500m`, `delta=60`, `sigma=0.93`
- 训练分组：
  - `group_a: [1, 6, 8, 9]`
  - `group_b: [2, 3, 7, 10]`
  - `group_c: [0, 4, 5, 11]`

建议运行前设置：

```bash
cd /Volumes/毕设实验/test5/backup_jun2024_second_run_code
export PYTHONPATH=src
```
