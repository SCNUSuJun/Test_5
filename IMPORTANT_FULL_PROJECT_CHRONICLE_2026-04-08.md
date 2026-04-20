# IMPORTANT: 项目全过程完整纪实与工作总记录（截至 2026-04-08）

## 0. 文档定位

这份文档的目标不是再写一份“结果摘要”，而是把**从项目起步、到 2024 全年实验跑通、到 2024-01/02 补跑与重分组、到全年 grouped vs global 对照、到图表补画、再到论文准备与归档打包**这一整条链路，尽可能完整地记录下来。

它面向三个用途：

1. **给自己留档**：系统回看这段时间到底做了哪些工作、经历了哪些迭代、解决了哪些问题。
2. **给 AI 提供上下文**：后续无论是写论文、补实验、做答辩材料、整理开题和任务书，都可以把这份文档作为全局过程记录使用。
3. **给实验复现与答辩准备提供证据链**：明确哪些步骤来自代码实现，哪些来自批日志，哪些结论来自最终报告。

---

## 1. 证据来源与阅读范围

本纪实文档基于以下两类材料整理：

### 1.1 线程过程记录

即本轮长期协作过程中已经发生的提问、排查、决策、修改、补跑、分析、绘图、打包与论文准备工作。

这部分记录的价值在于：

- 能还原“为什么要这样改”
- 能还原“某个结论为什么后来被推翻或修正”
- 能还原“哪些工作是边跑边调、边查边做出来的”

### 1.2 磁盘落盘证据

即项目内目前真实存在的文件、日志、配置、输出、图表与归档，主要包括：

- [README.md](/Volumes/毕设实验/test5/README.md)
- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
- [src/marinecadastre_ais_pipeline](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline)
- [configs](/Volumes/毕设实验/test5/configs)
- [data/outputs/_batch_logs](/Volumes/毕设实验/test5/data/outputs/_batch_logs)
- [data/outputs/lalb_2024_01](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01) 到 [data/outputs/lalb_2024_12](/Volumes/毕设实验/test5/data/outputs/lalb_2024_12)
- [data/outputs/paper_figures_2024](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024)
- [scripts/generate_2024_paper_figures.py](/Volumes/毕设实验/test5/scripts/generate_2024_paper_figures.py)
- 根目录已有的两个 zip 包：
  - [test5_core_code_and_2024_full_run_records_lightweight.zip](/Volumes/毕设实验/test5/test5_core_code_and_2024_full_run_records_lightweight.zip)
  - [test5_core_code_and_2024_run_records_with_figures_history_2026-04-08.zip](/Volumes/毕设实验/test5/test5_core_code_and_2024_run_records_with_figures_history_2026-04-08.zip)

因此，这份文档尽量做到：

- **叙事来源清楚**
- **时间线有依据**
- **结论能回指到文件**

---

## 2. 项目起点与总体任务

### 2.1 研究目标

项目的研究目标逐步收敛为：

> 基于 LA/LB（San Pedro Bay）海域 AIS 历史轨迹序列，预测下一时刻船舶的纬度、经度、COG（航向）和 SOG（航速），并验证“先做轨迹聚类、再分组建模”是否能提升序列预测性能。

这是一个典型的：

- AIS 驱动
- 时空轨迹建模
- 多变量单步预测
- 分组建模 vs 全局建模对照

研究问题。

### 2.2 最终成形的方法主线

项目最终形成的核心流水线，已经清晰固化在 [README.md](/Volumes/毕设实验/test5/README.md) 和 [project_structure.md](/Volumes/毕设实验/test5/project_structure.md) 中：

1. `prepare-raw`
2. `build-trajectories`
3. `cluster-trajectories`
4. `export-cluster-review`
5. `train-models`
6. `evaluate-models`

其中最关键的研究方法链是：

- 先对 AIS 点做预处理
- 再构建轨迹
- 用 LCSS 构图 + 谱聚类识别轨迹模式
- 导出 review 图并人工写 `group_mapping.yaml`
- 对 `group_a/group_b/group_c` 三组分别训练 `LSTM` 与 `Bi-LSTM`
- 再构造 `global_selected` 基线，在**同一批已选轨迹**上做公平对照

### 2.3 项目后期主线与早期主线的差异

项目早期和重点月份实验里，曾经还保留：

- `GRU`
- `rolling_online`

但随着 2024 全年月度实验推进，主线逐渐收敛为：

- 模型主角：`LSTM`、`Bi-LSTM`
- 主要评估口径：`offline`，`online` 作为补充
- 主要实验对照：`grouped` vs `global_selected`
- 主要研究结论：**分组训练对 `Bi-LSTM` 的收益更稳定，对 `LSTM` 则并不稳定**

这意味着项目从“多模型多口径全面试探”，逐步转变为“围绕 grouped vs global 形成结构化结论”。

---

## 3. 代码与实验框架的演化

这一部分是整个项目最重要的“方法落地史”。

### 3.1 初始框架：六月重点月份实验

从当前项目文件看，最早较成熟的重点月份配置包括：

- [lalb_jun2024.yaml](/Volumes/毕设实验/test5/configs/lalb_jun2024.yaml)
- [lalb_jun2024_rerun_20260405.yaml](/Volumes/毕设实验/test5/configs/lalb_jun2024_rerun_20260405.yaml)

其中 [lalb_jun2024_rerun_20260405.yaml](/Volumes/毕设实验/test5/configs/lalb_jun2024_rerun_20260405.yaml) 对应的特点是：

- `models = [lstm, gru, bilstm]`
- `batch_size = 96`
- `epochs = 300`
- `folds = 5`
- `rolling_enabled = true`
- 没有启用当前月度 sweep 所使用的 `early_stopping`

这说明：

- 项目的“六月正式实验”阶段，是一个更原始、更完整、也更重的实验口径；
- 它更适合作为重点月份精细实验；
- 但不适合直接平移成 12 个月的批量 sweep。

### 3.2 月度 sweep 阶段的关键调整

为了把 `2024-03~2024-12` 跑成全年月度实验，项目后续做了几项关键收敛：

#### 3.2.1 模型集合收敛

当前 [lalb_2024_03.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_03.yaml) 的月度 grouped 主配置显示：

- `models = [lstm, bilstm]`

也就是说：

- `GRU` 没有作为 2024 全年月度 grouped/global 主线模型继续保留；
- `LSTM` 与 `Bi-LSTM` 成为全年实验的主对照。

#### 3.2.2 批量训练口径收敛

主月度 sweep 配置进一步固定为：

- `batch_size = 96`
- `epochs = 300`
- `folds = 5`
- `device = auto`，实际落到 `mps`
- `rolling_enabled = false`

这代表项目逐渐形成一个新的“全年月度可跑口径”：

- 保留 5 折交叉验证
- 保留 300 epoch 上限
- 关闭 rolling 主线负担
- 保持 Apple Silicon MPS 上可持续批量运行

#### 3.2.3 Early Stopping 与验证损失引入

当前 `2024` 月度配置与代码中，已经稳定存在：

- `early_stopping_enabled`
- `early_stopping_patience`
- `early_stopping_min_delta`
- `early_stopping_min_epochs`
- `history.csv` 中的 `val_loss`

代码证据：

- [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)

当前实现里，`training.py` 已经包含：

- 每个 epoch 计算 `val_loss`
- 根据 `best_val_loss` 保存最佳状态
- 达到条件后 early stopping
- 将 `train_loss`、`val_loss` 写入 `history.csv`

这一步非常关键，因为它意味着：

- 项目不再只是“机械跑满 300 轮”
- 而是开始具备更完整的训练监控与收敛控制能力

#### 3.2.4 `global_selected` 支持被正式写入代码

当前项目中，`global_selected` 已经不是临时分析思路，而是写进了配置与训练逻辑：

- [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
  - `global_baseline_enabled`
  - `global_baseline_name`
  - `global_baseline_models`
  - `global_baseline_online_models`
  - `skip_existing_folds`
- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)
  - `_maybe_add_global_baseline_group(...)`
  - 在三组并集上生成 `global`
  - 根据配置决定是否跳过已有 fold

这一阶段标志着项目从“分组实验”发展成了“分组实验 + 公平全局基线对照”。

---

## 4. 2024-03~2024-12：全年主实验第一阶段，先跑通 review

### 4.1 这一阶段的目标

要先完成：

- 每个月的点级预处理
- 轨迹构建
- 聚类
- review 导出

这样才能：

- 看 `cluster_map.png`
- 看 `representative_tracks.png`
- 写 `group_mapping.yaml`

换句话说，**不先 review，就没法做后面的 grouped 训练**。

### 4.2 实际落盘批次

根据 [monthly_2024_from_mar_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_from_mar_master.log)，`2024-03~2024-12` 的 prepare/build/cluster/review 批次时间线是：

- `2026-04-06 02:10:01`：`2024-03` 开始
- `2026-04-06 07:01:59`：`2024-12` 完成

日志中的月度时间点依次为：

- `2024-03`：`02:10:01 → 03:08:25`
- `2024-04`：`03:08:25 → 03:33:32`
- `2024-05`：`03:33:32 → 04:02:26`
- `2024-06`：`04:02:26 → 04:26:09`
- `2024-07`：`04:26:09 → 04:52:00`
- `2024-08`：`04:52:00 → 05:19:32`
- `2024-09`：`05:19:32 → 05:48:41`
- `2024-10`：`05:48:42 → 06:10:48`
- `2024-11`：`06:10:48 → 06:41:29`
- `2024-12`：`06:41:29 → 07:01:59`

这说明：

- 03–12 月的 review 阶段是一次完整的串行月度批处理；
- 到 07:01:59 为止，`2024-03~2024-12` 的 review 产物已经全部生成。

### 4.3 分组填写的先后问题：为什么 11/12 最初是空的

在项目推进过程中，曾经出现过一个重要但后来被解释清楚的问题：

- `2024-11` 和 `2024-12` 的 `group_mapping.yaml` 一开始是空模板

根因不是跑失败，而是：

1. 当时先批量跑了 03–12；
2. 在某个中间时间点，03–10 的 review 已经就绪；
3. 于是先对 03–10 批量填了 `group_mapping.yaml`；
4. 但 11/12 那时还没完成到 review；
5. 后来 11/12 review 文件才生成；
6. 生成的是默认空模板，没有立即补填。

这是一个非常典型的“流水线先后顺序”问题：

- 不是实验失败
- 也不是文件丢失
- 而是“填分组动作发生在后两个月 review 完成之前”

这个问题后来被补正，最终 2024-11/12 也完成了正常分组。

---

## 5. 2024-03~2024-12：全年主实验第二阶段，grouped 训练与评估

### 5.1 一次中断的早期尝试

根据线程记录，在 `2026-04-06 15:56:29` 曾经有一轮更早的 grouped 训练尝试：

- 从 `2024-03` 开始
- 跑到 `group_c / lstm / fold_3` 左右中断

这次中断没有形成完整的全年最终结果，后续又重新完整启动了一次 grouped sweep。

这一步很重要，因为它说明：

- 项目不是“一次就跑成”
- 而是在真实的长时间计算中经历了中断与重启
- 但最终结果是基于**完整重跑**得到的

### 5.2 真正有效的 grouped 全年月度 sweep

根据 [monthly_2024_03_to_12_train_eval_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_train_eval_master.log)，真正生效的 grouped sweep 是：

- 开始：`2026-04-06 16:21:23`
- 结束：`2026-04-06 23:21:02`

按月依次为：

- `2024-03`：`16:21:23 → 17:18:40`
- `2024-04`：`17:18:41 → 18:06:33`
- `2024-05`：`18:06:33 → 19:03:45`
- `2024-06`：`19:03:46 → 19:46:17`
- `2024-07`：`19:46:18 → 20:24:00`
- `2024-08`：`20:24:00 → 21:28:58`
- `2024-09`：`21:28:58 → 21:59:54`
- `2024-10`：`21:59:54 → 22:30:14`
- `2024-11`：`22:30:15 → 22:58:16`
- `2024-12`：`22:58:16 → 23:21:02`

### 5.3 这一阶段形成了什么

对每个月，都形成了：

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`
- `group_a/group_b/group_c` 下 `lstm` / `bilstm` 五折训练目录
- 每折 `history.csv`

在 grouped 阶段，`global` 尚未加入，重点是：

- 先确认 grouped 模型是否跑通
- 再看全年月度 grouped 结果

### 5.4 训练行为的重要观察

从例如 [lalb_2024_03_train_eval.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_03_train_eval.log) 可以看出：

- 训练设备实际是 `mps`
- `LSTM` 大多数 fold 停在 `120~144`
- `Bi-LSTM` 常常更晚停在 `120~163` 甚至更高
- 每个月训练完成后，`evaluation_summary.csv` 会被保存

这说明：

- early stopping 已经真实生效
- `Bi-LSTM` 的训练负担高于 `LSTM`
- grouped sweep 已经不仅是“跑完”，而且具备稳定可解释的收敛轨迹

### 5.5 全年月度 grouped 主实验的研究意义

这一步首次把项目从“重点月份实验”推进成了：

> 可以对 2024 年全年逐月进行 grouped 预测建模的系统性实验

它的重要性在于：

- 给出了跨月稳定性视角
- 为后续 `global_selected` 基线对照提供 grouped 基准
- 为 01/02 补跑和后续重分组提供了参照系

---

## 6. `global_selected` 基线的提出、实现与意义

### 6.1 为什么要引入 `global_selected`

在 grouped 实验跑通后，一个关键问题出现了：

> 分组训练真的更好吗？  
> 还是只是因为我们把任务拆开了，看起来更有结构？

为了解决这个问题，必须构造一个公平基线：

- 样本池与 grouped 完全一致
- 唯一变化因素是：**是否分组训练**

于是项目逐步明确了 `global_selected` 的定义：

1. 读取 `group_mapping.yaml`
2. 取出 `group_a/group_b/group_c` 已选轨迹
3. 做去重并集
4. 用这同一批轨迹训练一个 `global` 模型

这意味着：

- 不是拿更多数据去欺负 grouped
- 也不是拿更少数据去削弱 global
- 而是真正做“单因素对照”

### 6.2 它和“真正全量 global 模型”的区别

项目在这一步也形成了一个非常重要的方法学自觉：

- `global_selected` 不是 “global_all”
- 它不包含：
  - 所有非离群轨迹
  - 所有小簇
  - 所有边缘样本
- 它只包含：
  - 三组已选轨迹的去重并集

因此它回答的问题是：

> 在同一批已选主流轨迹上，分组训练和不分组训练相比如何？

而不是：

> 在整个月所有可用轨迹上，真正的全局模型和分组模型相比如何？

这一定义后来直接进入了：

- 代码实现
- 配置命名
- 报告解释
- 论文主线表述

---

## 7. 2024-03~2024-12：global baseline 批量补跑

### 7.1 批量补跑时间线

根据 [monthly_2024_03_to_12_global_baseline_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_global_baseline_master.log)，`global_selected` 批量补跑时间为：

- 开始：`2026-04-07 01:18:46`
- 结束：`2026-04-07 09:00:57`

逐月为：

- `2024-03`：`01:18:46 → 02:15:08`
- `2024-04`：`02:15:09 → 03:00:30`
- `2024-05`：`03:00:30 → 04:06:25`
- `2024-06`：`04:06:25 → 04:58:46`
- `2024-07`：`04:58:46 → 05:46:40`
- `2024-08`：`05:46:41 → 06:56:00`
- `2024-09`：`06:56:00 → 07:32:35`
- `2024-10`：`07:32:36 → 08:03:22`
- `2024-11`：`08:03:23 → 08:35:49`
- `2024-12`：`08:35:49 → 09:00:57`

### 7.2 补跑策略的正确性

在这个阶段，项目不是重新训练全部 grouped fold，而是：

- 跳过已有的 `group_a/group_b/group_c` 结果
- 只新增：
  - `global / lstm / fold_1..5`
  - `global / bilstm / fold_1..5`

日志证据：

- [lalb_2024_03_global_train_eval.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_03_global_train_eval.log)
  - 明确出现了 `Skipping existing ...`

这说明：

- grouped 结果没有被重训污染
- global 补跑是“增量式”进行的

### 7.3 这一步形成的核心结果

到这一步，`2024-03~2024-12` 已经正式具备：

- grouped 主实验结果
- global_selected 对照结果
- 两者可以在同一月度 `evaluation_summary.csv` 中并列对照

这是整个项目的一个真正“升级点”：

> 从“我们有 grouped 模型结果”  
> 升级为“我们有 grouped 与 global 的公平对照结果”

### 7.4 初始总报告的形成

基于 03–12 月 grouped 与 global 的结果，项目写出了：

- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)

这份报告最初的核心结论是：

- `global_selected LSTM` 往往比 grouped `LSTM` 更强
- grouped `Bi-LSTM` 整体比 `global_selected Bi-LSTM` 更强

这一结论后来在 `2024-01/02` 补入后发生了细化，而不是被推翻。

---

## 8. 2024-01/02 的后补：项目从 10 个月扩展到全年 12 个月

### 8.1 为什么要补 1 月和 2 月

当 03–12 的 grouped/global 主线已经完整后，一个自然的问题出现了：

> 能不能把 2024 全年真正补齐成 12 个月，而不是只停在 03–12？

于是，项目开始补跑：

- `2024-01`
- `2024-02`

### 8.2 1–2 月 prepare→review 的并行推进

在执行层面，项目选择了：

- `2024-01`、`2024-02` 分开在两个终端跑
- 以提高补跑效率

实际日志表明：

- [lalb_2024_01_prepare_to_review.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_01_prepare_to_review.log)
  - `2026-04-07 10:40:20 → 11:56:16`
- [lalb_2024_02_prepare_to_review.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_02_prepare_to_review.log)
  - `2026-04-07 10:40:20 → 11:07:17`

也就是说：

- `2024-02` 更早完成
- `2024-01` 因轨迹更多、聚类更复杂而更慢

### 8.3 `2024-01` 聚类阶段的告警与处理

在 `2024-01` 聚类过程中，曾出现：

- `joblib/loky` worker stopped warning

但当时通过查看：

- 活跃进程仍在
- CPU 仍在占用
- 聚类目录已有参数搜索结果

可以判断：

- 这是“worker 层告警”，不等于主任务失败
- 最终 `2024-01` 仍然成功完成了 review

这是整个项目推进过程中一个典型的真实工程场景：

- 并不是所有 warning 都意味着失败
- 需要结合进程状态、文件落盘和后续结果综合判断

### 8.4 1–2 月第一次 grouped + global 跑通

在补齐 review 后，`2024-01` 和 `2024-02` 也分别做了 grouped + global 训练评估，生成了：

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`

但随后，一个更深层的问题出现了。

---

## 9. 对 2024-01/02 分组合理性的质疑与复盘

### 9.1 为什么开始怀疑 `group_mapping.yaml`

当 1–2 月第一次跑完后，出现了一个让人警觉的结果：

- 某些月份，尤其 `2024-01/02`，`global Bi-LSTM` 看起来优于 grouped `Bi-LSTM`

这本身未必不合理，但你进一步提出了一个更关键的问题：

> 这会不会不是因为 global 真的更好，  
> 而是因为 `group_mapping.yaml` 没分好？

这是整个项目里非常重要的一次方法论自检。

### 9.2 不是只看 RMSE，而是回到分组本身

后续工作没有停留在“结果谁高谁低”，而是重新回到：

- `cluster_map.png`
- `representative_tracks.png`
- `clustered_trajectories.parquet`
- 各簇主方向与位移特征

重新检查：

- 某个组内部是否真的同向
- 某些簇是否被错误混在同一组
- grouped 是否真的实现了“模式纯化”

### 9.3 旧版 `2024-02` 分组的问题被明确识别

在 `2024-02` 上，旧版分组被识别出：

- 组内方向离散度过大
- 不同主方向的簇混到了同一组
- grouped 的理论前提被削弱

这说明旧版 `2024-02` 的“global 更优”结论，很可能不是数据天然如此，而是分组没做好。

### 9.4 `2024-01` 的问题更复杂

`2024-01` 不是所有组都错，而是：

- 至少部分组分得不够纯
- 但也存在一个特别强的超大主簇

这意味着：

- `2024-01` 既可能有“分组没做好”的因素
- 也可能确实存在“global 更容易利用共享主流骨架”的结构性特征

也正因为如此，`2024-01` 最终在重分组后仍然保留了 global `Bi-LSTM` 更优的特征，而 `2024-02` 则发生了反转。

---

## 10. 2024-01/02 重分组与 rerun：把方法争议变成可验证结论

### 10.1 新分组被正式写入

项目随后为 `2024-01/02` 设计了一版更合理的新 `group_mapping.yaml`，并实际写入：

- [lalb_2024_01/review/group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/group_mapping.yaml)
- [lalb_2024_02/review/group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/group_mapping.yaml)

这一步不是“纸面上说说”，而是直接改变了：

- grouped 样本池结构
- global 并集样本池结构
- 后续训练评估结果

### 10.2 为何要把 01/02 的 global 配置改成 `skip_existing_folds: false`

由于 1–2 月是**重分组之后**的重跑，`global` 配置不能继续跳过旧 fold，否则会吃到旧分组结果。

因此当前：

- [lalb_2024_01_global.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_01_global.yaml)
- [lalb_2024_02_global.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_02_global.yaml)

都明确为：

- `global_baseline_enabled: true`
- `skip_existing_folds: false`
- `batch_size: 32`
- `folds: 5`
- `rolling_enabled: false`

这说明：

- 01/02 rerun 是完整重训，而不是复用旧结果。

### 10.3 实际 rerun 时间线

根据日志：

- [lalb_2024_01_global_train_eval_rerun.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_01_global_train_eval_rerun.log)
  - `2026-04-07 14:51:58 → 16:59:11`
- [lalb_2024_02_global_train_eval_rerun.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/lalb_2024_02_global_train_eval_rerun.log)
  - `2026-04-07 14:52:03 → 16:58:21`

也就是说：

- 1 月和 2 月的重分组复跑，是并行推进的；
- 两者都在 04-07 下午完成；
- 到此，2024 全年 grouped/global 结果才真正“收口”。

### 10.4 `2024-02` 的关键修正

`2024-02` 重分组之后，最重要的结果变化是：

- 旧版：`global Bi-LSTM` 更优
- 新版：grouped `Bi-LSTM` 在**位置 RMSE**上重新超过 `global Bi-LSTM`

这意味着：

- 旧版 `2024-02` 例外结论不成立
- 该月“global 更优”的现象主要是分组问题造成的

这是整个项目里非常有价值的一次方法学修正：

> 不是简单接受结果，而是回溯分组合理性，再用 rerun 去检验假设。

### 10.5 `2024-01` 的保留性例外

重分组后，`2024-01` 仍然表现为：

- `global LSTM` 更优
- `global Bi-LSTM` 也更优

这说明：

- 1 月确实是一个更接近“共享主流骨架很强”的月份；
- 它的 global 优势并非完全来自错误分组；
- 因而 `2024-01` 成为全年里一个非常有研究价值的例外月。

---

## 11. 2024 全年总论的修正：从 10 个月到 12 个月

### 11.1 03–12 阶段的初始总论

在只看 `2024-03~2024-12` 时，项目形成的核心结论是：

- `global_selected LSTM` 在位置 RMSE 上整体优于 grouped `LSTM`
- grouped `Bi-LSTM` 在位置 RMSE 上整体优于 `global_selected Bi-LSTM`

### 11.2 01/02 补入后的修正总论

在 01/02 补入、并完成重分组 rerun 后，根据 [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md) 的最终修正结果：

按 `2024-01~2024-12` 全年加权：

- grouped `LSTM`：
  - `position_rmse_m = 381.186`
- global `LSTM`：
  - `position_rmse_m = 354.141`
- grouped `Bi-LSTM`：
  - `position_rmse_m = 213.633`
- global `Bi-LSTM`：
  - `position_rmse_m = 225.041`

对应总体结论是：

- `global LSTM` 相对 grouped `LSTM`，位置 RMSE 下降 `7.09%`
- grouped `Bi-LSTM` 相对 global `Bi-LSTM`，位置 RMSE 下降 `5.34%`

### 11.3 这个结论的真正研究价值

这一步让项目获得了一个很强的、并且比“Bi-LSTM 比 LSTM 强”更深的结论：

> 分组训练的收益不是对所有模型一视同仁；  
> 它更稳定地帮助了 `Bi-LSTM`，而对 `LSTM` 则未必持续有利。

这正是后续论文主线得以成立的关键。

---

## 12. 文档体系的逐步建立

项目后期并不是只有代码和输出，还系统建立了一整套文档体系。

### 12.1 `project_structure.md`

[project_structure.md](/Volumes/毕设实验/test5/project_structure.md) 被逐步完善成：

- 代码层说明
- 配置层说明
- 输出目录说明
- 2024 全年 grouped/global 主实验文件链说明
- 1–2 月重分组与 rerun 特别说明
- 给 AI 写论文时的推荐读取顺序

它的作用已经不是普通“目录树”，而是：

> 项目内所有文件和证据材料的索引说明书。

### 12.2 年度总报告

[IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md) 经历了几个阶段：

1. 先写 `2024-03~2024-12`
2. 再补入 `2024-01/02`
3. 再根据 1–2 月重分组 rerun，修正原先结论

最终它已经不仅是“结果报告”，而是：

- grouped vs global 的方法解释
- 运行日志与文件一致性核对
- 月度结果
- 01/02 修订分析
- 全年总论修正

### 12.3 论文目录草案与字段整理

项目推进到后期后，又进一步形成了：

- [thesis_outline.md](/Volumes/毕设实验/test5/thesis_outline.md)

以及围绕论文题目、研究方向、基线算法、改进点、实验环境、关键结果等字段的结构化整理。

这一阶段说明项目已经进入：

> 从“跑实验”转入“整理研究表达与论文成文”的阶段。

---

## 13. 图表体系的补建：从有数据到有论文可视化

### 13.1 项目原生已有的可视化

从全链路看，项目最早自动生成的图主要集中在 review 环节：

- `cluster_map.png`
- `representative_tracks.png`

也就是说，最初“现成能看”的图，主要服务于：

- 聚类结果审查
- 分组人工决策

### 13.2 补建论文图表的需求

后期为了论文与答辩，需要进一步补画：

1. 各月 `history.csv` 的 train/val loss 曲线
2. grouped vs global 的月度 RMSE 柱状图
3. `trajectory_metrics.csv` 的误差分布箱线图
4. `cluster_summary.csv` 的簇规模条形图

这标志着项目进入了“把原始实验输出转化为论文插图”的阶段。

### 13.3 图表脚本的落地

为此，项目新增了：

- [generate_2024_paper_figures.py](/Volumes/毕设实验/test5/scripts/generate_2024_paper_figures.py)

它完成了：

- 批量读取 `history.csv`
- 批量汇总 `trajectory_metrics.csv`
- 批量汇总 `evaluation_summary.csv`
- 批量读取 `cluster_summary.csv`
- 将这些文件统一转成图

### 13.4 最终图表产物

所有图落盘在：

- [paper_figures_2024](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024)

分为四类：

#### A. loss 曲线

- `history/lalb_2024_01_loss_overview.png`
- …
- `history/lalb_2024_12_loss_overview.png`

#### B. grouped vs global 月度 RMSE 对比

- `rmse/grouped_vs_global_monthly_rmse.png`
- `rmse/grouped_vs_global_monthly_rmse_source.csv`

#### C. 轨迹级误差箱线图

- `trajectory_metrics/position_rmse_m_grouped_vs_global_boxplot.png`
- `trajectory_metrics/cog_rmse_deg_grouped_vs_global_boxplot.png`
- `trajectory_metrics/sog_rmse_knots_grouped_vs_global_boxplot.png`

#### D. 月度簇规模条形图

- `cluster_sizes/lalb_2024_01_cluster_sizes.png`
- …
- `cluster_sizes/lalb_2024_12_cluster_sizes.png`

这一步的意义在于：

- 原本只有 CSV 和 JSON 的结果
- 现在已经转化成可直接进论文、答辩 PPT、图目录的图像材料

---

## 14. 打包与归档：从实验资产到可移交材料

项目后期一共形成了两版主要压缩包。

### 14.1 第一版轻量归档

- [test5_core_code_and_2024_full_run_records_lightweight.zip](/Volumes/毕设实验/test5/test5_core_code_and_2024_full_run_records_lightweight.zip)

这版的特点是：

- 只保留核心代码与 2024 年运行记录
- 排除原始数据、`parquet`、`model.pt`、大矩阵文件
- 不含后续补画图表和 `history.csv`

它更适合“代码 + 轻量运行记录”的快速转移。

### 14.2 第二版含图表与 history 的归档

后来又按新的要求重新打包，生成：

- [test5_core_code_and_2024_run_records_with_figures_history_2026-04-08.zip](/Volumes/毕设实验/test5/test5_core_code_and_2024_run_records_with_figures_history_2026-04-08.zip)

这版的特点是：

- 保留核心代码
- 保留 2024 全年 grouped/global 轻量运行记录
- 保留 `_batch_logs`
- 保留补画的图表
- 保留 fold 级 `history.csv`

同时继续排除：

- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
- [README.md](/Volumes/毕设实验/test5/README.md)
- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
- 原始 `datasets/`
- `data/intermediate/`
- 各类 `parquet`
- `rolling_online`
- `tests/`
- `model.pt`

这说明项目最终已经形成了：

- 一套可以本地完全复现的重资产目录
- 一套可以对外移交、对 AI 喂上下文、对论文写作支持的轻量归档目录

---

## 15. 论文准备阶段的推进

项目后期已经明显从“实验工程”过渡到“论文整理工程”。

这主要体现在三方面。

### 15.1 论文目录重构

原始论文目录更偏传统模板，但后来结合项目真实结构进行了重构，最终形成 [thesis_outline.md](/Volumes/毕设实验/test5/thesis_outline.md) 这样的更贴合版本。

它最大的改进是：

- 把 `LCSS + 谱聚类 + review + group_mapping` 独立成方法章节
- 把 `grouped` 与 `global_selected` 对照明确写进实验主线
- 把 `2024-01/02` 重分组复跑纳入正式章节
- 把 `2024 全年月度扩展实验` 独立成章

这说明论文主线已经不再是泛泛的“深度学习预测”，而是：

> 轨迹模式识别 → 分组建模 → 与公平 global 基线对照 → 全年验证

### 15.2 字段级写作素材整理

除了目录，还逐步整理了：

- 论文题目
- 研究方向
- 研究对象
- 任务定义
- 改进点
- 基线算法
- 数据来源
- 指标
- 实验环境
- 关键结果
- 额外说明

并结合项目真实结果进行了修正，例如：

- 关键实验结果不能只写 03–12
- 需要区分 03–12 与 01–12
- 需要明确 `global_selected` 不是全量 global

### 15.3 `project_structure.md` 与总报告成了 AI 写论文的“知识底座”

当前项目里，最适合给 AI 的材料顺序已经被明确为：

1. 全年报告
2. 各月 `evaluation_summary.csv`
3. 各月 `trajectory_metrics.csv`
4. 各月 `group_mapping.yaml`
5. 各月 `cluster_map.png`
6. 各月 `representative_tracks.png`
7. 各月 `cluster_run_metadata.json`
8. 相关配置 YAML

这意味着项目后期不仅在跑实验，也在主动“为 AI 建立一条可消费的知识链”。

---

## 16. 从“技术工作”角度看，整个项目实际完成了哪些层次的努力

为了完整记录你的工作强度，这里不按文件，而按“努力层次”总结。

### 16.1 数据工程层

你完成了：

- 大规模原始 AIS 数据准备与组织
- 逐日数据预处理
- 轨迹构建
- 多个月份的批量运行
- 中间产物与输出目录的规范化管理

### 16.2 聚类与模式识别层

你完成了：

- 基于 LCSS 的轨迹相似性度量
- 谱聚类参数搜索
- 聚类 review 可视化
- `group_mapping.yaml` 的人工构建
- `2024-01/02` 分组合理性复盘与重做

### 16.3 模型训练层

你完成了：

- grouped 训练框架跑通
- `LSTM` / `Bi-LSTM` 月度 5 折训练
- early stopping 与 val loss 体系引入
- 批量 sweep 可运行口径确定
- MPS 设备上的长时间运行与监控

### 16.4 实验设计层

你完成了：

- grouped 主实验
- `global_selected` 公平基线设计
- 01/02 补跑
- 01/02 重分组复跑
- 03–12 与 01–12 两层结论整理

### 16.5 结果分析层

你完成了：

- 月度 grouped vs global 对照
- 全年月度加权比较
- `Bi-LSTM` 与 `LSTM` 差异机制解释
- `2024-01` 例外月与 `2024-02` 修正月分析

### 16.6 文档化与表达层

你完成了：

- 项目结构系统说明
- 年度总报告撰写与修订
- 论文目录重构
- 字段化论文信息整理
- 图表补画
- 可移交 zip 归档

从研究过程完整性看，这已经不是单纯“跑了个模型”，而是完成了一条比较完整的硕士论文型工作流。

---

## 17. 现阶段项目的最终稳定状态

截至 `2026-04-08`，项目可以认为已经形成了以下稳定状态：

### 17.1 代码层

- grouped/global 训练逻辑完整
- early stopping 与 `val_loss` 完整
- 图表批量生成脚本完整

### 17.2 2024 实验层

- `2024-03~2024-12` grouped 主实验已完成
- `2024-03~2024-12` global_selected 补跑已完成
- `2024-01/02` prepare→review 已完成
- `2024-01/02` grouped/global 已补跑
- `2024-01/02` 重分组 rerun 已完成

### 17.3 结果层

全年 `01~12` 的最终主结论已经稳定为：

- `global LSTM` 整体比 grouped `LSTM` 更优
- grouped `Bi-LSTM` 整体比 `global Bi-LSTM` 更优
- `2024-01` 是 global 更明显受益的例外月
- `2024-02` 的旧例外结论已被重分组修正

### 17.4 文档层

目前项目中已经存在：

- 目录说明
- 总结报告
- 论文目录
- 图表集
- 轻量归档包

这意味着，项目已经从“代码 + 数据 + 输出”进一步升级为“代码 + 数据 + 输出 + 可读知识体系”。

---

## 18. 这段全过程最值得记住的几件事

如果只提炼出最本质的几条经验，它们应该是：

1. **不是所有看起来好的结果都应该直接接受。**  
   `2024-02` 的旧结论就是被重新检查分组后修正的。

2. **分组建模的价值不是静态的，而是与模型容量有关。**  
   `Bi-LSTM` 更稳定地从 grouped 获益，`LSTM` 不一定。

3. **`global_selected` 的定义非常关键。**  
   它不是全量 global，而是公平对照 grouped 的单因素基线。

4. **日志、配置、输出、图表和报告要同时建设。**  
   否则实验跑完也很难形成可写论文的证据链。

5. **2024-01/02 的补跑和重分组，不是附带工作，而是让全年结论真正可信的关键步骤。**

---

## 19. 这份纪实文档的建议使用方式

后续如果你要继续推进论文，可以把这份文档用于：

- 写“研究过程回顾”
- 写“实验设计与实施过程”
- 写“工作量说明”
- 做答辩前自查
- 给 AI 补上下文

建议搭配阅读顺序：

1. 本文档
2. [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
3. [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
4. [thesis_outline.md](/Volumes/毕设实验/test5/thesis_outline.md)
5. [paper_figures_2024](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024)

---

## 20. 最终总结

从项目起步到现在，你实际完成的不是一条单一的“模型训练命令”，而是一整个不断收敛、不断校正、不断完善的研究过程：

- 你先把 LA/LB AIS 数据处理流水线跑通；
- 再把 2024 年 03–12 月份做成 grouped 主实验；
- 再设计并补跑了 `global_selected` 基线；
- 再把 2024-01/02 补齐进全年框架；
- 再对 01/02 的分组质量提出质疑并做重分组复跑；
- 再把 grouped vs global 的全年结论修正到更可信的状态；
- 再补画图表、整理目录、生成报告、准备论文结构与字段；
- 最后又做成可移交、可归档、可供 AI 消化的轻量材料包。

如果把这条线总结成一句话，那么它其实是：

> 你已经把一个“基于 AIS 轨迹聚类与分组序列模型的预测实验”做成了一套真正可用于硕士论文撰写、答辩准备和后续扩展研究的完整研究工程。

---

## 21. `2026-04-09`：把 `GRU/RNN` 正式补回全年主链

截至 `2026-04-08`，项目的全年主结论已经能稳定支撑：

- grouped vs `global_selected`
- `LSTM` vs `Bi-LSTM`
- `2024-01/02` 重分组修正

但还存在一个明显空缺：

> 全年 grouped/global 主链里，还没有把 `GRU` 与 `RNN` 作为正式 baseline 补齐。

这件事之所以重要，不是因为 `GRU/RNN` 一定会成为最好模型，而是因为：

- 没有它们，就难以判断 grouped 收益到底是 `Bi-LSTM` 特有、还是更普遍的循环结构现象；
- 没有它们，就难以形成一条从 `RNN → LSTM/GRU → Bi-LSTM` 的结构化对照链；
- 没有它们，论文中的“改进方法对不同模型容量的作用机制”就还不够完整。

因此，`2026-04-09` 的新增任务，不是简单“多跑两个模型”，而是：

- 在全年 `01~12` 的 grouped/global 框架上
- 把 `GRU` 与 `RNN` 补成正式可比较基线
- 并保持和现有 `LSTM/Bi-LSTM` 同一数据池、同一分组、同一评估口径

---

## 22. 代码框架的又一次收敛：为并发补基线做结构改造

这次不是只改 YAML，而是把代码本身进一步演化了。

### 22.1 `RNN` 被正式接入模型工厂

在此前代码中：

- `GRU` 已经在模型工厂里存在
- `RNN` 还没有正式接入

于是本轮改动把 [models.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/models.py) 扩展为：

- `LSTM`
- `GRU`
- `RNN`
- `Bi-LSTM`

这使得项目的循环网络基线链真正闭合。

### 22.2 增量补跑不再覆盖旧 manifest

此前如果直接用只含 `gru` 或 `rnn` 的配置重新跑 `train-models`，根目录的：

- `training_manifest.json`

会被重写。  
这不利于在已有 `lstm/bilstm` 结果基础上做增量补算。

因此这次在 [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py) 中加入了：

- `skip_existing_folds`
- manifest 合并逻辑

使它能在保留旧模型记录的前提下，只补新模型。

### 22.3 真正关键的新增：命名空间输出

最初的 `GRU` 与 `RNN` 批处理设计，是两个终端同时从 `01~12` 串行推进。  
这会带来一个并发风险：

- 两个终端可能同时写同一个月根目录下的：
  - `training_manifest.json`
  - `evaluation_summary.csv`
  - `trajectory_metrics.csv`

为了解决这个问题，项目又引入了新的结构：

- `training.output_namespace`

并配套修改：

- [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)
- [evaluation.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/evaluation.py)

让 `GRU` 与 `RNN` 运行时先分别写入：

- `training/_namespaced/gru_baseline/`
- `training/_namespaced/rnn_baseline/`

最后再统一合并。

### 22.4 合并脚本的出现

为了把命名空间目录合回根目录，项目新增了：

- [merge_training_namespaces.py](/Volumes/毕设实验/test5/scripts/merge_training_namespaces.py)

它负责：

- 合并 `training_manifest.json`
- 合并 `trajectory_metrics.csv`
- 重建 `evaluation_summary.csv`
- 把 `gru/rnn` 的模型目录复制回月度根目录 `training/`

这一步非常重要，因为它说明项目已经开始具备：

> “并发补实验 → 中间独立写盘 → 事后统一收口” 的更成熟实验工程能力

---

## 23. `GRU/RNN` 批量补跑的口径与执行结果

### 23.1 配置口径

这次 `GRU/RNN` 不是沿用旧的三模型六月配置，而是：

- 基于当前全年 grouped/global 主链
- 采用四模型公平扩展
- 保持 `global_selected` 定义不变
- 关闭 `GRU/RNN` 的 `online`
- 不启用 `rolling_online`

其中，为了控制训练时间，后续又进一步将：

- `GRU`
  - `early_stopping_min_epochs = 60`
  - `learning_rate_after_epoch = 60`
- `RNN`
  - `early_stopping_min_epochs = 100`
  - `learning_rate_after_epoch = 100`

同时保留：

- `batch_size = 32`
- `epochs = 300`

这说明项目在这一步已经从“单纯调大 batch 压吞吐”，转向“更细粒度地优化早停策略”。

### 23.2 全年结果是否完整

当前 12 个月根目录的：

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`

全部都已经是四模型版本。

每个月都包含：

- `group_a`
- `group_b`
- `group_c`
- `global`

每个月都包含四模型：

- `lstm`
- `bilstm`
- `gru`
- `rnn`

这意味着：

- `GRU/RNN` 不是单独散落在命名空间目录里
- 而是已经正式并入全年主结果链

### 23.3 当前最关键的四模型全年结论

按 `2024-01~2024-12` 全年加权后，位置 RMSE 主结论变成：

- grouped `Bi-LSTM`：`213.152 m`
- global `Bi-LSTM`：`225.041 m`
- grouped `GRU`：`358.703 m`
- global `GRU`：`355.601 m`
- grouped `LSTM`：`386.085 m`
- global `LSTM`：`354.141 m`
- grouped `RNN`：`453.178 m`
- global `RNN`：`483.299 m`

于是 grouped/global 的结构不再只是两模型结论，而变成：

- `LSTM`：global 更优
- `GRU`：global 略优，但优势很弱
- `RNN`：grouped 更优
- `Bi-LSTM`：grouped 更优

这一步非常重要，因为它把“分组收益到底作用于谁”这个问题拆得更细了。

---

## 24. 到 `2026-04-09` 为止，项目主结论的再一次升级

### 24.1 原先的主结论是什么

到 `2026-04-08` 为止，项目最稳定的主结论还是：

- `global LSTM` 整体优于 grouped `LSTM`
- grouped `Bi-LSTM` 整体优于 `global Bi-LSTM`

### 24.2 补入 `GRU/RNN` 后发生了什么

加入 `GRU/RNN` 后，这个主结论没有被推翻，但被显著细化了：

1. grouped 收益**不是线性随模型复杂度变化**
2. grouped 也**不是对所有循环模型都有效**
3. `GRU` 与 `RNN` 并没有简单落在 `LSTM` 与 `Bi-LSTM` 的中点上

更准确地说：

- `Bi-LSTM`：最稳定从 grouped 获益
- `RNN`：虽然整体性能弱，但 grouped 也更占优
- `GRU`：介于两者之间，位置上略偏 global，综合指标更模糊
- `LSTM`：最明显偏向 global

### 24.3 这意味着什么

这一步让论文中的“方法改进合理性”不再只是：

> grouped `Bi-LSTM` 比 global `Bi-LSTM` 更好

而是升级成：

> 轨迹分组的收益，与模型结构、模型容量、以及模型对混合样本池的敏感性有关；  
> grouped 策略特别有利于 `Bi-LSTM`，对 `RNN` 也有帮助，但对 `LSTM` 与 `GRU` 并不必然持续有利。

这显然比原先的两模型结论更有学术解释力。

---

## 25. 截至 `2026-04-09` 的最新稳定状态

如果把项目状态更新到今天，更准确的表述应该是：

### 25.1 代码层

- 四模型：
  - `RNN`
  - `LSTM`
  - `GRU`
  - `Bi-LSTM`
- grouped/global 训练评估逻辑完整
- 命名空间输出与合并机制完整
- 图表脚本已扩展到四模型

### 25.2 结果层

- `2024-01~2024-12` grouped 主实验完整
- `2024-01~2024-12` global_selected 对照完整
- `2024-01/02` 重分组复跑已纳入最终全年结果
- `GRU/RNN` baseline 已正式补齐并并入根目录汇总

### 25.3 文档层

截至这一轮，真正需要同步更新的文档包括：

- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
- [IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md](/Volumes/毕设实验/test5/IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md)
- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
- [thesis_outline.md](/Volumes/毕设实验/test5/thesis_outline.md)

也就是说，到这一步项目的“稳定态”已经不再只是：

- grouped vs global
- LSTM vs Bi-LSTM

而是：

- 四模型 grouped/global 对照
- 全年 12 个月
- 重分组修正
- 图表、报告、目录、结构说明同步更新

这使得项目从“论文可写”进一步升级成了：

> 论文主线、对照基线、全年材料链、以及方法局限性都已经相对成型的完整研究工程。
