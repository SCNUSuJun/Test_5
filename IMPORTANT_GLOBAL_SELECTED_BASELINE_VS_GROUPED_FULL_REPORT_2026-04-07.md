# IMPORTANT: 2024-01~2024-12 四模型 `global_selected` vs Grouped Training Full Report

## 0. 报告定位

这份报告最初针对的是 **`2024-03` 到 `2024-12` 的月度分组训练结果** 与 **后续补跑的 `global_selected` baseline**。  
在后续迭代中，它已经扩展为：

- `2024-01~2024-12` 全年 12 个月
- `LSTM / GRU / RNN / Bi-LSTM` 四模型
- `grouped` 与 `global_selected` 双口径
- `2024-01/02` 重分组复跑后的最新结果

其中，**截至 `2026-04-09` 的最新权威结论** 以：

- `## 21. 扩展到 2024-01~2024-12 后的修正总论`
- `## 22. 2026-04-09：GRU/RNN baseline 补齐后的更新说明`
- `## 23. 四模型全年加权结果`
- `## 24. 四模型 grouped vs global 的结构性比较`
- `## 25. 修订后的最终结论`

为准。

这里的 `global_selected` 不是“整个月所有非离群轨迹上的全局模型”，而是：

- 先按既有 [group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/review/group_mapping.yaml) 选出进入 `group_a/group_b/group_c` 的轨迹
- 对这三组轨迹做**去重并集**
- 用这同一批已选轨迹训练一个 `global` 版模型
- 在当前最新版结果中，这个 `global` 版模型已经扩展到：
  - `LSTM`
  - `GRU`
  - `RNN`
  - `Bi-LSTM`

因此，这份报告回答的问题是：

> 在**同一批已选主簇轨迹**上，`分组训练(group-specific)` 与 `不分组混合训练(global_selected)` 的效果谁更好？

它**不**回答：

> 在整个月所有可用轨迹上训练一个真正“全局全量模型”会怎样？

---

## 1. 证据来源与核查范围

本报告基于以下文件完成：

- 配置：
  - [lalb_2024_03.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_03.yaml)
  - [lalb_2024_03_global.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_03_global.yaml)
  - 同结构的 [lalb_2024_04_global.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_04_global.yaml) 至 [lalb_2024_12_global.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_12_global.yaml)
  - 同结构的 [lalb_2024_01_gru_baseline.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_01_gru_baseline.yaml) 至 [lalb_2024_12_gru_baseline.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_12_gru_baseline.yaml)
  - 同结构的 [lalb_2024_01_rnn_baseline.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_01_rnn_baseline.yaml) 至 [lalb_2024_12_rnn_baseline.yaml](/Volumes/毕设实验/test5/configs/lalb_2024_12_rnn_baseline.yaml)
- 核心代码：
  - [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)
  - [evaluation.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/evaluation.py)
  - [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
  - [models.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/models.py)
  - [merge_training_namespaces.py](/Volumes/毕设实验/test5/scripts/merge_training_namespaces.py)
- 分组基线训练结果：
  - 每月 [training_manifest_before_global.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/training_manifest_before_global.json)
  - 每月 [evaluation_summary_before_global.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/evaluation_summary_before_global.csv)
  - 每月 [trajectory_metrics_before_global.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/trajectory_metrics_before_global.csv)
- 补跑后的 global baseline 结果：
  - 每月 [training_manifest.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/training_manifest.json)
  - 每月 [evaluation_summary.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/evaluation_summary.csv)
  - 每月 [trajectory_metrics.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/trajectory_metrics.csv)
- 日志：
  - 原始 grouped 训练批日志 [monthly_2024_03_to_12_train_eval_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_train_eval_master.log)
  - `GRU` baseline 批日志 [monthly_2024_01_to_12_gru_baseline_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_01_to_12_gru_baseline_master.log)
  - `RNN` baseline 批日志 [monthly_2024_01_to_12_rnn_baseline_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_01_to_12_rnn_baseline_master.log)
  - global baseline 批日志 [monthly_2024_03_to_12_global_baseline_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_global_baseline_master.log)
  - 每月 `*_global_train_eval.log`

---

## 2. 先给结论

### 2.1 最重要结论

1. **这次 `global_selected` baseline 已经完整跑完，并且 10 个月全部落盘。**
2. **原有 `group_a/group_b/group_c` 结果没有被篡改。** 当前每个月的 `evaluation_summary.csv` 只是额外增加了 `group=global` 的 3 行；原先 9 行分组结果与 `evaluation_summary_before_global.csv` 逐项一致。
3. **`global_selected` 与 grouped 的比较结果并不统一：**
   - 对 `LSTM`：`global_selected` 往往更强或接近更强
   - 对 `Bi-LSTM`：`grouped` 整体更强，尤其在位置 RMSE 上更稳
4. 因而这次实验支持一个很明确的判断：
   - **分组训练的主要收益，更多体现在 `Bi-LSTM` 这类表达能力更强的模型上**
   - **而 `LSTM` 这类容量较弱的模型，有时反而从“把更多主簇轨迹混合训练”中受益**

### 2.2 全 10 个月加权总体对比

对 `2024-03~2024-12` 的 10 个月结果，用每月入训轨迹数加权后：

| scope | model | position_rmse_m | cog_rmse_deg | sog_rmse_knots | normalized_rmse_mean |
|---|---|---:|---:|---:|---:|
| grouped_weighted | lstm | 381.365 | 41.352 | 1.089 | 1.000 |
| global_selected | lstm | 352.369 | 40.966 | 1.106 | 1.000 |
| grouped_weighted | bilstm | 232.668 | 10.521 | 0.340 | 0.396 |
| global_selected | bilstm | 248.595 | 10.438 | 0.345 | 0.423 |

对应变化：

- `global_selected LSTM` 相对 `grouped LSTM`
  - 位置 RMSE **降低 `7.60%`**
  - 航向 RMSE **降低 `0.93%`**
  - 航速 RMSE **上升 `1.56%`**
- `global_selected Bi-LSTM` 相对 `grouped Bi-LSTM`
  - 位置 RMSE **上升 `6.85%`**
  - 航向 RMSE **降低 `0.79%`**
  - 航速 RMSE **上升 `1.47%`**
  - 综合归一化误差 **上升 `6.82%`**

这说明：

- `LSTM`：混合训练有帮助，特别是位置 RMSE
- `Bi-LSTM`：分组训练更占优，尤其是位置与综合指标

---

## 3. 运行过程核查

## 3.1 分组基线训练的实际状态

`2024-03~2024-12` 的 grouped 训练批次，最终对应的是 **`2026-04-06 16:21:23` 到 `2026-04-06 23:21:02`** 这一轮完整运行。

注意：

- 在此之前，`2026-04-06 15:56:29` 还有一次较早尝试
- 那一轮在 `2024-03 / group_c / lstm / fold_3` 左右终止
- 当前磁盘中的正式 grouped 结果并不是来自那次中断尝试，而是来自后续完整重跑

Grouped 批运行日志：

- [monthly_2024_03_to_12_train_eval_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_train_eval_master.log)

## 3.2 global baseline 补跑的实际状态

`global_selected` 补跑批次对应的是：

- 开始：`2026-04-07 01:18:46`
- 结束：`2026-04-07 09:00:57`
- 总耗时：约 `462.12` 分钟，即约 `7 小时 42 分钟`

对应日志：

- [monthly_2024_03_to_12_global_baseline_master.log](/Volumes/毕设实验/test5/data/outputs/_batch_logs/monthly_2024_03_to_12_global_baseline_master.log)

日志首尾明确显示：

- `2024-03 global train+eval START`
- `2024-12 global train+eval DONE`

说明这次 global 补跑是**完整结束**的，不存在缺月或中断。

---

## 4. 这次 global baseline 的真实定义

## 4.1 它到底训了什么

当前 `global_selected` 的实现逻辑是：

1. 读取 [group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/review/group_mapping.yaml)
2. 从 `group_a/group_b/group_c` 中取出已选轨迹
3. 对三组合并后的轨迹做**去重并集**
4. 生成一个新组名：`global`
5. 对 `global` 组训练：
   - `global / lstm`
   - `global / bilstm`

对应训练结果目录现在都已经存在，例如：

- [lalb_2024_03/training/global](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/training/global)
- [lalb_2024_12/training/global](/Volumes/毕设实验/test5/data/outputs/lalb_2024_12/training/global)

## 4.2 它没有训什么

它**没有**纳入：

- 未被选入三组的剩余非离群簇
- 所有 outlier
- 所有被人工排除的边缘簇

所以这不是 “global_all_non_outlier” 或 “global_all_usable”。

更准确的名称应该是：

- `global_selected`
- 或 `global_union_of_selected_groups`

## 4.3 这个定义对比较意味着什么

这一定义的优点：

- **公平**：输入样本池与 grouped 完全一致
- 只比较“是否分组训练”这个因素

这一定义的局限：

- 不能代表真正“全局全量模型”
- 只代表“已选主簇轨迹集合上的 global 模型”

因此这次结论应解释为：

> 在同一批已选主流轨迹上，不分组训练与分组训练相比如何

而不是：

> 在整个月所有有效轨迹上，全局模型与分组模型相比如何

---

## 5. 产物完整性与不变性核查

## 5.1 每个月都新增了 global 目录

`2024-03~2024-12` 现在都同时拥有：

- `group_a`
- `group_b`
- `group_c`
- `global`

并且都保留了补跑前备份：

- `training_manifest_before_global.json`
- `evaluation_summary_before_global.csv`
- `trajectory_metrics_before_global.csv`

这说明：

- 当前结构是“原有 grouped 结果 + global 补跑结果并存”
- 不是覆盖式重做

## 5.2 原有分组结果是否被改动

逐月核对结果是：

- `group_metrics_unchanged_after_global = True`
- 对 `2024-03~2024-12` 全部成立

也就是说：

- 当前 `evaluation_summary.csv` 中的 `group_a/group_b/group_c` 数值
- 与 `evaluation_summary_before_global.csv` 中的原始 grouped 数值
- 完全一致

这是这次补跑最关键的正确性检查之一。  
它证明：

- `global baseline` 的引入**没有污染原有分组实验结论**

## 5.3 global 样本量是否等于三组合并后的并集

逐月核查结果如下：

| month | global_n | selected_group_union_n | global_matches_union |
|---|---:|---:|---|
| 2024-03 | 2180 | 2180 | True |
| 2024-04 | 1868 | 1868 | True |
| 2024-05 | 2128 | 2128 | True |
| 2024-06 | 2010 | 2010 | True |
| 2024-07 | 2098 | 2098 | True |
| 2024-08 | 1843 | 1843 | True |
| 2024-09 | 2143 | 2143 | True |
| 2024-10 | 1940 | 1940 | True |
| 2024-11 | 2046 | 2046 | True |
| 2024-12 | 1798 | 1798 | True |

这说明：

- 你的 `global` 组确实就是三组已选轨迹的**去重并集**
- 没有漏轨迹，也没有多轨迹

---

## 6. grouped 基线结果回顾

这次 grouped 批量结果采用的是“快版正式 sweep”口径：

- `models = [lstm, bilstm]`
- `batch_size = 96`
- `folds = 5`
- `early stopping = on`
- `rolling_enabled = false`

注意：

- 它和你最早 `2024-06` 第二次正式运行并非完全同口径
- 它更适合做跨月 sweep，不适合作为唯一的最终正式主结果

Grouped 10 个月总体（按入训样本数加权）：

| model | position_rmse_m | cog_rmse_deg | sog_rmse_knots | normalized_rmse_mean |
|---|---:|---:|---:|---:|
| lstm | 381.365 | 41.352 | 1.089 | 1.000 |
| bilstm | 232.668 | 10.521 | 0.340 | 0.396 |

这已经说明：

- 仅在 grouped 体系下，`Bi-LSTM` 就已明显优于 `LSTM`

---

## 7. global baseline 的月度运行情况

## 7.1 是否真的复用了已有 grouped fold

每个月的 `*_global_train_eval.log` 里都出现了：

- `Skipping existing ...`

而且每个月计数都为：

- `30`

这正好等于：

- `3 groups × 2 models × 5 folds = 30`

这证明：

- 你已有的 `group_a/group_b/group_c` 训练 fold **确实被完整跳过**
- global 补跑只新训了：
  - `global / lstm / 5 folds`
  - `global / bilstm / 5 folds`

## 7.2 global 补跑耗时

| month | global_run_duration_min | global_train_phase_min | global_eval_phase_min |
|---|---:|---:|---:|
| 2024-03 | 56.37 | 53.35 | 3.02 |
| 2024-04 | 45.35 | 42.65 | 2.70 |
| 2024-05 | 65.92 | 62.57 | 3.34 |
| 2024-06 | 52.35 | 49.45 | 2.90 |
| 2024-07 | 47.90 | 45.20 | 2.71 |
| 2024-08 | 69.32 | 66.66 | 2.65 |
| 2024-09 | 36.58 | 34.61 | 1.98 |
| 2024-10 | 30.77 | 28.91 | 1.86 |
| 2024-11 | 32.43 | 30.47 | 1.96 |
| 2024-12 | 25.13 | 23.59 | 1.54 |

观察：

- 最慢的是 `2024-08`
- 最快的是 `2024-12`
- 训练仍然占绝大多数时间
- 评估阶段每月仍然只有约 `1.5~3.3` 分钟

一个重要现象是：

- `global` 补跑虽然只新增 `10` 个 fold（每月 `2 模型 × 5 折`）
- 但其耗时却和 grouped 原始整月运行相近，平均约是 grouped 月度耗时的 `1.11x`

这说明：

- `global` 每个 fold 吃到的样本量更大
- 单个 global fold 比普通 group fold 更重

---

## 8. global vs grouped 的核心比较逻辑

这里的 grouped 不是取某一个组单独比，而是取：

- `group_a/group_b/group_c`
- 按各组入训轨迹数做加权平均

这才是与 `global_selected` **最公平** 的对比口径，因为：

- `global_selected` 的样本池就是这三组的并集

因此本报告的关键比较口径是：

- `weighted_grouped_lstm` vs `global_lstm`
- `weighted_grouped_bilstm` vs `global_bilstm`

---

## 9. 月度对比结果

### 9.1 LSTM：global_selected 往往更强

| month | weighted_grouped_lstm_pos | global_lstm_pos | delta |
|---|---:|---:|---:|
| 2024-03 | 323.317 | 279.408 | -13.58% |
| 2024-04 | 412.227 | 368.581 | -10.59% |
| 2024-05 | 412.456 | 406.732 | -1.39% |
| 2024-06 | 398.395 | 424.650 | +6.59% |
| 2024-07 | 429.248 | 378.877 | -11.73% |
| 2024-08 | 336.888 | 298.588 | -11.37% |
| 2024-09 | 348.335 | 310.122 | -10.97% |
| 2024-10 | 470.167 | 435.168 | -7.44% |
| 2024-11 | 356.624 | 324.902 | -8.90% |
| 2024-12 | 325.274 | 295.311 | -9.21% |

结论：

- 10 个月中有 `9` 个月，`global_selected LSTM` 的位置 RMSE 优于 grouped `LSTM`
- 只有 `2024-06` 一个月，grouped `LSTM` 更强

这说明：

- 对 `LSTM` 这种容量较弱的模型，**把已选主簇轨迹合并训练**往往更有利
- 可能原因是：
  - 训练样本量更大
  - 共享了跨组共性运动模式
  - 单组样本过少时，global 训练更稳定

### 9.2 Bi-LSTM：grouped 整体更强

| month | weighted_grouped_bilstm_pos | global_bilstm_pos | delta |
|---|---:|---:|---:|
| 2024-03 | 166.385 | 168.380 | +1.20% |
| 2024-04 | 269.374 | 373.127 | +38.52% |
| 2024-05 | 284.719 | 338.250 | +18.80% |
| 2024-06 | 214.847 | 208.141 | -3.12% |
| 2024-07 | 243.282 | 248.833 | +2.28% |
| 2024-08 | 229.149 | 230.824 | +0.73% |
| 2024-09 | 207.876 | 235.268 | +13.18% |
| 2024-10 | 360.081 | 403.626 | +12.09% |
| 2024-11 | 190.875 | 156.905 | -17.80% |
| 2024-12 | 164.074 | 126.467 | -22.92% |

结论：

- 10 个月中有 `7` 个月，grouped `Bi-LSTM` 的位置 RMSE 更优
- 只有 `2024-06`、`2024-11`、`2024-12`，`global_selected Bi-LSTM` 更优

这说明：

- `Bi-LSTM` 这种更强的模型，在很多月份能更充分地利用“单组交通流更纯净”的优势
- 所以 grouped 对 `Bi-LSTM` 的帮助，比对 `LSTM` 的帮助更明显

### 9.3 航向和航速层面

整体上：

- `global_selected LSTM`
  - 航向 RMSE 略优于 grouped `LSTM`
  - 航速 RMSE 略差于 grouped `LSTM`
- `global_selected Bi-LSTM`
  - 航向 RMSE 与 grouped `Bi-LSTM` 非常接近
  - 航速 RMSE略差

因此最主要差异仍然体现在：

- **位置 RMSE**
- 也就是轨迹空间预测精度

---

## 10. 跨月总体结论：global vs grouped

### 10.1 对 LSTM

全 10 个月加权后：

- `grouped LSTM position RMSE = 381.365 m`
- `global_selected LSTM position RMSE = 352.369 m`

变化：

- 位置 RMSE 改善 `7.60%`
- 航向 RMSE 改善 `0.93%`
- 航速 RMSE 变差 `1.56%`

解释：

- `LSTM` 对轨迹模式的表达能力有限
- 过度按组拆分后，容易样本不足
- 合并训练能让它更充分利用共性模式

### 10.2 对 Bi-LSTM

全 10 个月加权后：

- `grouped Bi-LSTM position RMSE = 232.668 m`
- `global_selected Bi-LSTM position RMSE = 248.595 m`

变化：

- 位置 RMSE 变差 `6.85%`
- 航向 RMSE 改善 `0.79%`
- 航速 RMSE 变差 `1.47%`
- 综合归一化误差变差 `6.82%`

解释：

- `Bi-LSTM` 已经足够强，能更好地利用“组内模式纯化”
- 把多个主簇混合后，反而削弱了它在位置上的模式辨识优势

### 10.3 这一结果的论文价值

这次实验非常有价值，因为它不是在问“Bi-LSTM 是否优于 LSTM”，而是在问：

> 分组训练这件事，究竟帮助了谁？

答案是：

- **它更帮助 `Bi-LSTM`**
- **它不一定帮助 `LSTM`**

这比单纯报告“Bi-LSTM 更好”更有解释力。

---

## 11. `global_selected` 的早停与训练行为

`global` 自身的平均早停情况如下：

| month | model | mean_stop_epoch | mean_best_epoch |
|---|---|---:|---:|
| 2024-03 | lstm | 120.0 | 55.2 |
| 2024-03 | bilstm | 126.0 | 117.0 |
| 2024-04 | lstm | 120.0 | 50.6 |
| 2024-04 | bilstm | 125.4 | 112.0 |
| 2024-05 | lstm | 120.0 | 50.2 |
| 2024-05 | bilstm | 140.0 | 127.2 |
| 2024-06 | lstm | 120.0 | 33.0 |
| 2024-06 | bilstm | 127.6 | 113.8 |
| 2024-07 | lstm | 120.0 | 48.6 |
| 2024-07 | bilstm | 129.6 | 100.2 |
| 2024-08 | lstm | 120.0 | 64.4 |
| 2024-08 | bilstm | 133.4 | 125.8 |
| 2024-09 | lstm | 120.0 | 26.0 |
| 2024-09 | bilstm | 142.6 | 126.4 |
| 2024-10 | lstm | 120.0 | 32.0 |
| 2024-10 | bilstm | 136.6 | 110.6 |
| 2024-11 | lstm | 120.0 | 67.2 |
| 2024-11 | bilstm | 124.2 | 105.8 |
| 2024-12 | lstm | 120.0 | 54.8 |
| 2024-12 | bilstm | 123.6 | 98.6 |

观察：

- `global LSTM` 几乎月月都卡在 `120` 这个最小早停阈值
- 说明它在 `120` 轮之前就已经基本平台化
- `global Bi-LSTM` 则更常跑到 `125~143`
- 说明 `Bi-LSTM` 仍然比 `LSTM` 更依赖更长训练

这与原 grouped 训练中的现象一致：

- `lstm` 早停更早、更稳定
- `bilstm` 更吃训练轮次

---

## 12. 哪些月份 global 更值得关注

## 12.1 对 `LSTM` 来说最成功的月份

按位置 RMSE 改善看，global `LSTM` 最值得关注的月份是：

- `2024-03`: `-13.58%`
- `2024-07`: `-11.73%`
- `2024-08`: `-11.37%`
- `2024-09`: `-10.97%`
- `2024-04`: `-10.59%`

这些月份说明：

- 某些月份的分组拆开，反而让 `LSTM` 损失了跨簇共性学习能力

## 12.2 对 `Bi-LSTM` 来说 grouped 优势最强的月份

按位置 RMSE 看 grouped `Bi-LSTM` 明显优于 global 的月份：

- `2024-04`: global 变差 `38.52%`
- `2024-05`: global 变差 `18.80%`
- `2024-09`: global 变差 `13.18%`
- `2024-10`: global 变差 `12.09%`

这些月份说明：

- 一旦交通流模式差异更明显，`Bi-LSTM` 更依赖纯净分组

## 12.3 global `Bi-LSTM` 反而更好的月份

- `2024-06`: `-3.12%`
- `2024-11`: `-17.80%`
- `2024-12`: `-22.92%`

这说明：

- 并不是所有月份都必须分组
- 在某些月份，几个主簇之间存在更强的共享结构，global `Bi-LSTM` 可以从更大样本池中获益

---

## 13. 这次实验没有引入的新问题

这次补跑后，以下问题**没有发生**：

- 没有缺月
- 没有缺 `global` 组
- 没有覆盖旧 grouped 文件
- 没有让原 grouped 结果漂移
- 没有出现 `evaluation_summary` 空表
- 没有滚动评估混入主结果

这是一次**结构上干净**的扩展实验。

---

## 14. 这次实验仍然存在的局限

1. `global_selected` 不是全局全量模型  
   它只覆盖 `group_mapping.yaml` 选中的主簇轨迹。

2. 比较对象仍带人工分组依赖  
   如果某个月 `group_mapping` 保守或激进，`global_selected` 也会受影响。

3. 当前虽已扩展到 `LSTM / GRU / RNN / Bi-LSTM` 四模型  
   但其中 `GRU` 与 `RNN` 是 **offline-only baseline**，没有继续纳入 `online` 与 `rolling_online` 主线。

4. 当前 online 仍是 one-step teacher-forcing 口径  
   这次 global baseline 也没有引入更严格的 rolling online。

---

## 15. 可以直接写进论文的结论表述

可以写成：

> 在 `2024-03~2024-12` 的 10 个月 LA/LB 月度实验中，本文进一步构造了 `global_selected` baseline，即在与分组模型完全相同的已选主簇轨迹集合上训练单一全局模型。结果表明，`global_selected` 对 `LSTM` 的位置 RMSE 具有一定改善作用，但对 `Bi-LSTM` 整体不如分组训练稳定；按 10 个月样本量加权后，`global_selected Bi-LSTM` 的位置 RMSE 为 `248.595 m`，高于 grouped `Bi-LSTM` 的 `232.668 m`。这说明，轨迹分组策略的收益主要体现在高表达能力模型上，而较弱模型未必从分组中持续受益。

---

## 16. 最终结论

这次 `global_selected` baseline 补跑，给出的不是“global 一定更差”或“grouped 一定更好”这样简单的结论，而是一个更细的结构性结论：

- **对 `LSTM`：global 混合训练往往更有利**
- **对 `Bi-LSTM`：分组训练整体更优**

因此，如果你的论文主线是“先聚类再预测”的方法价值，那么这次实验实际上加强了论证力度：

> 分组训练不是对所有模型都一视同仁地提供收益；它尤其提升了 `Bi-LSTM` 这类更强模型在空间轨迹模式上的建模能力。

这比简单报告“Bi-LSTM 优于 LSTM”更有研究价值，也更适合作为“算法改进合理性”的补充证据。

---

## 17. 建议的下一步

如果继续做下一轮更强的 baseline，优先级建议是：

1. 增加 `global_all_non_outlier`
   - 用所有非离群轨迹做真正全局模型
   - 区分“选中主簇上的 global”与“全局全量 global”

2. 给 `GRU` 也补一个 `global_selected`
   - 看 global/grouped 差异是模型容量效应还是单纯结构效应

3. 对 `2024-04`、`2024-05`、`2024-10` 做重点复盘
   - 这些月份最能体现 grouped `Bi-LSTM` 的优势

---

## 18. `2024-01/02` 补充说明

在这份原始报告写成时，主分析范围是 `2024-03~2024-12`。之后你又补跑了：

- [lalb_2024_01](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01)
- [lalb_2024_02](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02)

但更重要的是，`2024-01/02` 在第一次补跑后，你又进一步质疑了原始 `group_mapping.yaml` 的合理性。后续我重新检查了：

- [2024-01 cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/cluster_map.png)
- [2024-02 cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/cluster_map.png)
- [2024-01 representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/representative_tracks.png)
- [2024-02 representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/representative_tracks.png)
- [2024-01 clustered_trajectories.parquet](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/clustering/clustered_trajectories.parquet)
- [2024-02 clustered_trajectories.parquet](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/clustering/clustered_trajectories.parquet)

并在此基础上**重做了 `2024-01/02` 的 group mapping，再重新训练与评估**。因此，本节以下内容对应的是：

> `2024-01/02` 在**重新分组之后**的 grouped + `global_selected` 最新结果。

但这两个月和前面 `03~12` 有一个重要差异：

1. `2024-01/02` 是在**已经启用 global baseline 逻辑**后直接完成训练评估的。
2. 且这两个月在第一次跑完后，又做过一次**分组修订 + 重新训练**。
3. 因而这两个月**没有**像 `03~12` 那样额外保留：
   - `training_manifest_before_global.json`
   - `evaluation_summary_before_global.csv`
   - `trajectory_metrics_before_global.csv`
4. 所以，对 `01/02` 我无法做“补 global 前后文件逐项一致”的那种严格回放式核对。
5. 但仍然可以完成以下两类核查：
   - 核查 `global` 样本量是否等于三组轨迹的去重并集
   - 核查 grouped 行与 global 行是否在同一份 [evaluation_summary.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/training/evaluation_summary.csv) 中共存，且结构完整

结论是：

- `2024-01`：`global` 轨迹数 `2626`，恰好等于 `group_a/group_b/group_c` 去重并集
- `2024-02`：`global` 轨迹数 `2159`，恰好等于 `group_a/group_b/group_c` 去重并集

所以这两个月仍然满足 `global_selected` 的定义，没有出现“global 偷看额外轨迹”或“global 少吃轨迹”的问题。

---

## 19. `2024-01` 补充结果

### 19.1 聚类与分组概况

`2024-01` 的聚类元数据来自 [cluster_run_metadata.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/clustering/cluster_run_metadata.json)：

- 总轨迹数：`2924`
- outlier：`298`
- 非离群轨迹：`2626`
- `estimated_k = 28`
- `candidate_pairs = 52472`

review 摘要见 [cluster_summary.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/cluster_summary.csv)。其中最显著的结构是：

- `cluster 26 = 897`
- `cluster 2 = 213`
- `cluster 3 = 156`
- `cluster 1 = 138`
- `cluster 6 = 134`
- `cluster 11 = 133`
- `cluster 0 = 128`
- `cluster 8 = 120`

也就是说，`2024-01` 与后面多数月份不同，它存在一个**特别强的超大主簇 `cluster 26`**。这意味着：

- 本月 global 模型更有可能从“更大混合样本池”受益
- 但也更可能被该超大主簇主导

当前分组文件是 [group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/group_mapping.yaml)：

- `group_a: [26, 3, 1, 0, 10]`
- `group_b: [2, 6, 5, 14, 27, 18, 17, 20, 22, 24, 23]`
- `group_c: [11, 8, 21, 7, 9, 13, 15, 4, 12, 25, 16, 19]`

这版映射不是按簇大小直接拼接，而是按“局部港内短程流 / 长程南下或外出流 / 长程北上或入港流”重新归组。与旧版相比，关键改进是：

- 旧版把多个方向互相冲突的长程簇塞进同一组
- 新版把 `group_b`、`group_c` 明确拆成两类长程主流
- `group_a` 则用于承接局部港内短程机动类簇

训练清单 [training_manifest.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/training/training_manifest.json) 对应样本量为：

- `group_a = 1371`
- `group_b = 563`
- `group_c = 692`
- `global = 2626`

因此：

- grouped 入训轨迹总数：`2626`
- `global` 样本量：`2626`
- `global == grouped 三组并集`：`True`

### 19.2 grouped vs global 的月度结果

`2024-01` 的 grouped 加权均值与 global 结果如下：

| 模型 | grouped Position RMSE (m) | global Position RMSE (m) | 相对变化 |
|---|---:|---:|---:|
| LSTM | 386.828 | 375.296 | `-2.98%` |
| Bi-LSTM | 135.247 | 115.930 | `-14.28%` |

对应其他指标：

- `LSTM`
  - grouped `COG RMSE = 42.694°`
  - global `COG RMSE = 42.308°`
  - 变化：`-0.90%`
  - grouped `SOG RMSE = 1.138 kn`
  - global `SOG RMSE = 1.159 kn`
  - 变化：`+1.85%`

- `Bi-LSTM`
  - grouped `COG RMSE = 8.542°`
  - global `COG RMSE = 8.417°`
  - 变化：`-1.46%`
  - grouped `SOG RMSE = 0.263 kn`
  - global `SOG RMSE = 0.280 kn`
  - 变化：`+6.46%`
  - grouped `normalized_rmse_mean = 0.263`
  - global `normalized_rmse_mean = 0.250`
  - 变化：`-4.94%`

### 19.3 对 `2024-01` 的解释

`2024-01` 在重分组后，仍然是一个很有代表性的“**global `Bi-LSTM` 优于 grouped `Bi-LSTM`**”月份，而且这种优势比旧版结论更强了。

这说明至少在这个月份里：

1. `cluster 26` 这个超大主簇确实提供了很强的共享结构；
2. 即便重分组后，`2024-01` 的“局部港内短程流”与两类长程主流之间，仍然没有形成足够强的分离收益；
3. 因而把这些轨迹合并后，`Bi-LSTM` 仍然能从更大的样本池中学到更稳的上下文结构。

但值得注意的是：

- `LSTM` 在 `2024-01` 上这次也变成了 global 更优，位置 RMSE 降低 `2.98%`

这说明：

- 对 `2024-01` 来说，当前最合理的结论已经不再是“只有 `Bi-LSTM` 从 global 获益”
- 更准确的表述是：
  - **该月整体更偏向于共享主流骨架很强的 global 型月份**
  - **其中 `Bi-LSTM` 的 global 受益更强，`LSTM` 也有一定受益**

---

## 20. `2024-02` 补充结果

### 20.1 聚类与分组概况

`2024-02` 的聚类元数据来自 [cluster_run_metadata.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/clustering/cluster_run_metadata.json)：

- 总轨迹数：`2466`
- outlier：`307`
- 非离群轨迹：`2159`
- `estimated_k = 19`
- `candidate_pairs = 36967`

review 摘要见 [cluster_summary.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/cluster_summary.csv)。主要簇为：

- `cluster 1 = 492`
- `cluster 0 = 313`
- `cluster 2 = 196`
- `cluster 12 = 174`
- `cluster 4 = 112`
- `cluster 7 = 110`
- `cluster 17 = 109`
- `cluster 16 = 101`

当前分组文件是 [group_mapping.yaml](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/group_mapping.yaml)：

- `group_a: [1, 0, 17, 5, 11, 14, 3]`
- `group_b: [2, 7, 8, 10, 13, 15]`
- `group_c: [12, 4, 16, 6, 9, 18]`

这版映射和旧版相比变化更关键，因为旧版 `2024-02` 的三个组方向混杂得非常严重。重分组之后：

- `group_a` 承接局部港内短程与近场流
- `group_b` 承接长程南下或外出流
- `group_c` 承接长程北上或入港流

从组内方向离散度看，这版比旧版明显更合理，尤其是旧版最混乱的第三组被拆干净了。

训练清单 [training_manifest.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/training/training_manifest.json) 对应样本量为：

- `group_a = 1132`
- `group_b = 482`
- `group_c = 545`
- `global = 2159`

因此：

- grouped 入训轨迹总数：`2159`
- `global` 样本量：`2159`
- `global == grouped 三组并集`：`True`

### 20.2 grouped vs global 的月度结果

`2024-02` 的 grouped 加权均值与 global 结果如下：

| 模型 | grouped Position RMSE (m) | global Position RMSE (m) | 相对变化 |
|---|---:|---:|---:|
| LSTM | 372.657 | 344.867 | `-7.46%` |
| Bi-LSTM | 132.166 | 138.977 | `+5.15%` |

对应其他指标：

- `LSTM`
  - grouped `COG RMSE = 40.447°`
  - global `COG RMSE = 40.456°`
  - 变化：`+0.02%`
  - grouped `SOG RMSE = 1.212 kn`
  - global `SOG RMSE = 1.229 kn`
  - 变化：`+1.40%`

- `Bi-LSTM`
  - grouped `COG RMSE = 9.100°`
  - global `COG RMSE = 8.305°`
  - 变化：`-8.74%`
  - grouped `SOG RMSE = 0.314 kn`
  - global `SOG RMSE = 0.293 kn`
  - 变化：`-6.69%`
  - grouped `normalized_rmse_mean = 0.283`
  - global `normalized_rmse_mean = 0.282`
  - 变化：`-0.35%`

### 20.3 对 `2024-02` 的解释

`2024-02` 是这次修订中最关键的反转月份。

旧版报告里，`2024-02` 被解读成“global `Bi-LSTM` 明显优于 grouped `Bi-LSTM`”。  
但在重分组后，结论变成：

> `2024-02` 的 grouped `Bi-LSTM` 在位置 RMSE 上重新超过了 global `Bi-LSTM`。

这说明旧版 `2024-02` 的例外现象，很大概率确实来自**分组没做好**，而不是数据本身天然更适合 global。

更细地看：

- grouped `Bi-LSTM` 的位置 RMSE 更好：`132.166 m` vs `138.977 m`
- 但 global `Bi-LSTM` 在航向和航速上仍略有优势
- 两者综合归一化指标已经非常接近：`0.283` vs `0.282`

因此，`2024-02` 最准确的判断应是：

- 重分组后，grouped 与 global 已经进入“接近对抗”状态
- 若主看位置预测，grouped 更优
- 若综合看方向与航速，global 仍保留部分优势

它不再支持旧版那种“`2024-02` 明确是 global `Bi-LSTM` 更强月份”的结论。

---

## 21. 扩展到 `2024-01~2024-12` 后的修正总论

把 `2024-01` 和 `2024-02` 补进去之后，并进一步纳入 `GRU/RNN` 补跑后重新合并的最终汇总，跨 12 个月、按样本量加权的两模型主线结果变为：

| 模型 | grouped Position RMSE (m) | global Position RMSE (m) | grouped COG RMSE (deg) | global COG RMSE (deg) | grouped SOG RMSE (kn) | global SOG RMSE (kn) | grouped normalized | global normalized |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LSTM | 386.085 | 354.141 | 39.797 | 41.064 | 1.120 | 1.122 | 1.000 | 1.000 |
| Bi-LSTM | 213.152 | 225.041 | 9.500 | 10.039 | 0.329 | 0.334 | 0.367 | 0.392 |

扩展到全年 12 个月后，可以更稳地得出：

### 21.1 对 `LSTM`

- global 位置 RMSE 相对 grouped **降低** `8.27%`
- global 航向 RMSE 相对 grouped **上升** `3.18%`
- global 航速 RMSE 相对 grouped **上升** `0.25%`

也就是说：

- **全年来看，`LSTM` 仍然整体更偏向于从 global 混合训练中获益**
- 但这种获益更集中在**位置 RMSE**，并没有同步扩展到航向和航速指标

### 21.2 对 `Bi-LSTM`

- global 位置 RMSE 相对 grouped **上升** `5.58%`
- global 航向 RMSE 相对 grouped **上升** `5.67%`
- global 航速 RMSE 相对 grouped **上升** `1.38%`
- global 综合归一化误差相对 grouped **上升** `7.00%`

这意味着：

- **扩展到 `01~12` 后，grouped `Bi-LSTM` 仍然是全年总体更优的策略**
- 并且在当前最终汇总里，它已经不只是位置占优，而是对四个核心指标都保持更优
- 当前更准确的结构性结论是：
  - `2024-01` 仍然是 global `Bi-LSTM` 更优的明确例外月
  - `2024-02` 在重分组后已经从“global 更优”改判为“grouped 在位置上更优、整体接近”

## 22. `2026-04-09`：`GRU/RNN` baseline 补齐后的更新说明

在这次更新中，项目进一步补齐了：

- `grouped + GRU`
- `global_selected + GRU`
- `grouped + RNN`
- `global_selected + RNN`

并保持原有：

- `grouped + LSTM`
- `global_selected + LSTM`
- `grouped + Bi-LSTM`
- `global_selected + Bi-LSTM`

一起构成全年 `01~12` 的四模型对照链条。

### 22.1 输出是否完整

我已核查 `2024-01~2024-12` 每个月的：

- [training_manifest.json](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/training/training_manifest.json)
- [evaluation_summary.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/training/evaluation_summary.csv)
- [trajectory_metrics.csv](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/training/trajectory_metrics.csv)

结果是：

- 12 个月全部存在
- 每个月 `evaluation_summary.csv` 都是 `20` 行
- 每个月 `training_manifest.json` 都同时包含：
  - `lstm`
  - `bilstm`
  - `gru`
  - `rnn`
- 每个月 `group` 都是：
  - `group_a`
  - `group_b`
  - `group_c`
  - `global`

这说明：

- 四模型结果已经完整并入月度根目录
- 没有缺月
- 没有缺模型
- 没有缺 `global`

### 22.2 为什么现在还能看到 `_namespaced`

当前每个月的 `training/` 目录下仍然保留：

- `_namespaced/gru_baseline`
- `_namespaced/rnn_baseline`

这是本次并发补跑时为了避免 `GRU` 与 `RNN` 同时覆盖根目录汇总文件而引入的安全机制。

具体做法是：

1. `GRU` 先写到自己的命名空间目录
2. `RNN` 先写到自己的命名空间目录
3. 两边都跑完后，再统一合并回根目录 `training/`

因此：

- `_namespaced` 是**运行痕迹与并发安全证据**
- 根目录 `training_manifest.json` / `evaluation_summary.csv` / `trajectory_metrics.csv` 才是**最终对外使用版本**

### 22.3 当前四模型结果的协议边界

这次 `GRU/RNN` 补跑采用的是：

- `offline` 主协议
- 不开启 `online`
- 不开启 `rolling_online`

因此，当前 12 个月的 `evaluation_summary.csv` 结构是：

- `Bi-LSTM`：`offline`
- `GRU`：`offline`
- `RNN`：`offline`
- `LSTM`：保留原有 `offline + online`

所以每个月总行数是 `20`，不是 `16`：

- `4 groups × 5 model/protocol combinations = 20`

这里的 5 个组合分别是：

- `bilstm / offline`
- `gru / offline`
- `lstm / offline`
- `lstm / online`
- `rnn / offline`

## 23. 四模型全年加权结果

按 `2024-01~2024-12` 全年 12 个月、并以 `global_selected` 所使用的样本池规模加权后，当前四模型结果为：

| scope | model | position_rmse_m | cog_rmse_deg | sog_rmse_knots | normalized_rmse_mean |
|---|---|---:|---:|---:|---:|
| grouped_weighted | bilstm | 213.152 | 9.500 | 0.329 | 0.367 |
| grouped_weighted | gru | 358.703 | 39.930 | 1.139 | 0.985 |
| grouped_weighted | lstm | 386.085 | 39.797 | 1.120 | 1.000 |
| grouped_weighted | rnn | 453.178 | 41.108 | 1.234 | 1.106 |
| global_selected | bilstm | 225.041 | 10.039 | 0.334 | 0.392 |
| global_selected | gru | 355.601 | 41.357 | 1.166 | 1.017 |
| global_selected | lstm | 354.141 | 41.064 | 1.122 | 1.000 |
| global_selected | rnn | 483.299 | 42.543 | 1.229 | 1.169 |

### 23.1 grouped 口径内部的模型排序

按位置 RMSE 从优到劣：

1. `Bi-LSTM`：`213.152 m`
2. `GRU`：`358.703 m`
3. `LSTM`：`386.085 m`
4. `RNN`：`453.178 m`

相对 grouped `LSTM`：

- grouped `GRU` 位置 RMSE **降低 `7.09%`**
- grouped `Bi-LSTM` 位置 RMSE **降低 `44.79%`**
- grouped `RNN` 位置 RMSE **上升 `17.38%`**

这说明：

- `GRU` 在 grouped 条件下是一个合理的中间基线
- `RNN` 虽然能跑通，但整体性能明显弱于 `LSTM/GRU/Bi-LSTM`

### 23.2 global 口径内部的模型排序

按位置 RMSE 从优到劣：

1. `Bi-LSTM`：`225.041 m`
2. `LSTM`：`354.141 m`
3. `GRU`：`355.601 m`
4. `RNN`：`483.299 m`

相对 global `LSTM`：

- global `GRU` 位置 RMSE **上升 `0.41%`**
- global `Bi-LSTM` 位置 RMSE **降低 `36.45%`**
- global `RNN` 位置 RMSE **上升 `36.47%`**

这说明：

- 一旦进入 global 混合训练，`GRU` 与 `LSTM` 的位置表现已经非常接近
- `RNN` 依然是四模型里最弱的基线

## 24. 四模型 `grouped vs global` 的结构性比较

这一部分只比较**同一种模型**在 `grouped` 与 `global_selected` 间的差异。

### 24.1 `LSTM`

加权结果：

- grouped `LSTM`：`386.085 m`
- global `LSTM`：`354.141 m`

也就是说：

- global 相对 grouped，位置 RMSE **降低 `8.27%`**
- 12 个月里有 `10` 个月，global `LSTM` 位置 RMSE 更优
- grouped 只在：
  - `2024-05`
  - `2024-06`
  两个月占优

结论：

- `LSTM` 仍然是**最明显受益于 global 混合训练**的模型

### 24.2 `GRU`

加权结果：

- grouped `GRU`：`358.703 m`
- global `GRU`：`355.601 m`

也就是说：

- global 相对 grouped，位置 RMSE **降低 `0.86%`**
- 12 个月里有 `8` 个月，global `GRU` 位置 RMSE 更优
- grouped 更优的月份是：
  - `2024-05`
  - `2024-06`
  - `2024-11`
  - `2024-12`

但同时要注意：

- grouped `GRU` 的 `COG RMSE` 更低：`39.930` vs `41.357`
- grouped `GRU` 的 `SOG RMSE` 更低：`1.139` vs `1.166`
- grouped `GRU` 的 `normalized_rmse_mean` 更低：`0.985` vs `1.017`

结论：

- `GRU` 在位置 RMSE 上**略偏向 global**
- 但在综合误差上又**更偏向 grouped**
- 因而它是四模型里**最“摇摆”的中间基线**

### 24.3 `RNN`

加权结果：

- grouped `RNN`：`453.178 m`
- global `RNN`：`483.299 m`

也就是说：

- grouped 相对 global，位置 RMSE **降低 `6.23%`**
- 如果按 global 为参照，则 global 相对 grouped **上升 `6.65%`**
- 12 个月里有 `8` 个月，grouped `RNN` 位置 RMSE 更优
- global 更优的月份只有：
  - `2024-01`
  - `2024-04`
  - `2024-08`
  - `2024-10`

同时：

- grouped `RNN` 的 `COG RMSE` 更低：`41.108` vs `42.543`
- grouped `RNN` 的 `normalized_rmse_mean` 更低：`1.106` vs `1.169`
- 只有 `SOG RMSE` 上，global 略优：`1.229` vs `1.234`

结论：

- `RNN` 虽然整体性能较弱，但**它并不像 `LSTM` 那样明显从 global 受益**
- 相反，它在全年尺度上更接近 `Bi-LSTM` 的 grouped 受益方向

### 24.4 `Bi-LSTM`

加权结果：

- grouped `Bi-LSTM`：`213.152 m`
- global `Bi-LSTM`：`225.041 m`

也就是说：

- global 相对 grouped，位置 RMSE **上升 `5.58%`**
- 如果按 global 为参照，则 grouped 相对 global **降低 `5.28%`**
- 12 个月里有 `7` 个月，grouped `Bi-LSTM` 位置 RMSE 更优
- global 更优的月份是：
  - `2024-01`
  - `2024-03`
  - `2024-08`
  - `2024-11`
  - `2024-12`

结论：

- `Bi-LSTM` 仍然是**最稳定体现 grouped 收益**的强模型
- 但这种 grouped 收益不是“所有月份绝对成立”，它仍有明确例外月

### 24.5 四模型 grouped/global 关系的总体判断

如果按“分组收益强弱”排序，当前更接近：

1. `Bi-LSTM`：grouped 明显受益
2. `RNN`：grouped 也有明显受益，但整体模型能力弱
3. `GRU`：位置上略偏 global，综合指标更接近 grouped
4. `LSTM`：最明显偏向 global

因此，这次四模型补齐后，原来的两模型结论被进一步细化为：

> 分组训练并不是对所有循环模型一视同仁地提供收益。  
> 它最稳定地帮助了 `Bi-LSTM`，对 `RNN` 也有一定帮助；  
> 对 `GRU` 的作用较为模糊；  
> 对 `LSTM` 则整体更不如 global 混合训练。

## 25. 修订后的最终结论

截至 `2026-04-09`，这份报告的最终可用结论应写成：

1. `global_selected` 的定义仍保持不变  
   它是三组已选轨迹的去重并集，不是全量全局模型。

2. `2024-01~2024-12` 全年 12 个月的 grouped 与 global 对照，已经扩展为四模型：
   - `LSTM`
   - `GRU`
   - `RNN`
   - `Bi-LSTM`

3. 以位置 RMSE 为主指标看：
   - `LSTM`：global 更优
   - `GRU`：global 略优，但优势很弱
   - `RNN`：grouped 更优
   - `Bi-LSTM`：grouped 更优

4. 若同时考虑综合误差与模型能力：
   - `Bi-LSTM` 仍然是最强模型，也是 grouped 策略的最稳定受益者
   - `GRU` 是中间性能基线，但 grouped/global 的结论不够单向
   - `RNN` 能补齐低阶循环基线，但整体误差显著高于另外三类模型

5. 因而，这次四模型补跑并没有推翻此前的主研究命题，反而把它细化成了更有解释力的版本：

> 轨迹聚类后的分组建模收益，取决于模型容量与模式混合敏感性。  
> 对高表达能力模型，尤其 `Bi-LSTM`，grouped 训练更稳定有效；  
> 对较弱模型，尤其 `LSTM`，global 混合训练反而常常更优；  
> `GRU` 和 `RNN` 进一步证明，这种收益并不是单调随模型复杂度变化，而是受模型结构与样本组织方式共同影响。
