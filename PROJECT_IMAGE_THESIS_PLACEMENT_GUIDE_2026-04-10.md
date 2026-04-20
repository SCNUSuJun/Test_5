# 项目图片完整解释与论文插入建议

## 1. 文档用途

这份文档基于：

- [PROJECT_IMAGE_INVENTORY_2026-04-10.md](/Volumes/毕设实验/test5/PROJECT_IMAGE_INVENTORY_2026-04-10.md)
- [thesis_en_fixed.tex](/Users/macos/Documents/初稿/初稿撰写/fixed_thesis_pkg/thesis_en_fixed.tex)
- [review.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/review.py)
- [generate_2024_paper_figures.py](/Volumes/毕设实验/test5/scripts/generate_2024_paper_figures.py)

用于回答两个问题：

1. 项目中的每一张图片到底展示了什么。
2. 每张图更适合插入论文的哪个章节、哪个小节，还是更适合放在附录。

本文档覆盖项目中的 **全部 64 张图片**。

---

## 2. 总体插图策略

不建议把 64 张图全部塞进正文。更合理的安排是：

- 正文主图：放最能支撑论证链的 10--16 张。
- 附录图册：放其余月度重复型图、历史版本图和完整图册。

正文优先图像类型：

- `cluster_map.png`
- `representative_tracks.png`
- `grouped_vs_global_monthly_rmse.png`
- 三张 `trajectory_metrics` 箱线图
- 少量 `loss_overview.png`
- 少量 `cluster_sizes.png`

附录优先图像类型：

- 全年 12 个月的完整 `cluster_map.png`
- 全年 12 个月的完整 `representative_tracks.png`
- 全年 12 个月的 `cluster_sizes.png`
- 全年 12 个月的 `loss_overview.png`
- 历史 run 的重复 review 图

---

## 3. 两类 review 原始大图的统一解释

### 3.1 `cluster_map.png`

这是聚类 review 的“空间分布总览图”。

- 横轴是经度，纵轴是纬度。
- 图中叠加了该月全部轨迹。
- 每个非离群簇用一种颜色表示。
- 离群轨迹 `cluster_id < 0` 用浅灰色表示。
- 每个簇会抽一条更粗的轨迹作为图例代表。

它最适合回答：

- 该月在空间上形成了哪些主航迹通道。
- 不同簇在港区和近岸海域分别分布在哪些位置。
- outlier 是否很多、是否空间上离散。

最适合插入：

- `Chapter Trajectory Pattern Identification with LCSS and Spectral Clustering`
- `Section Visual Analysis of Clustering Results`
- `Subsection Cluster Map`

### 3.2 `representative_tracks.png`

这是聚类 review 的“簇内代表轨迹面板图”。

- 只展示非离群簇。
- 每个子图对应一个簇。
- 每个子图最多展示 5 条代表轨迹。
- 标题中会标明 `cluster_x (n=...)`。

它最适合回答：

- 每个簇内部的几何形态是否一致。
- 不同簇是否对应不同方向模式。
- 哪些簇适合并入 `group_a / group_b / group_c`。

最适合插入：

- `Chapter Trajectory Pattern Identification with LCSS and Spectral Clustering`
- `Section Visual Analysis of Clustering Results`
- `Subsection Representative Tracks`
- 以及 `Section Group Mapping` 和 `Section Regrouping of January and February 2024`

---

## 4. 2024 全年月度 review 原始图（24 张）

这 24 张图是正文与附录中最重要的原始聚类证据。推荐正文只选若干代表月，全年完整图册放附录。

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [lalb_2024_01/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/cluster_map.png) | 展示 2024-01 全部轨迹在 LA/LB 海域的聚类空间分布。该月有 28 个非离群簇、298 条离群轨迹，是全年簇数较多的月份之一。 | `Chapter 4` `Subsection Cluster Map`；也可放 `Section Regrouping of January and February 2024` | 正文推荐 |
| [lalb_2024_01/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/representative_tracks.png) | 展示 2024-01 各簇代表轨迹，用于解释 1 月为什么需要重分组以及重分组后如何理解港内短程、出港主流、入港主流。 | `Chapter 4` `Subsection Representative Tracks`；`Section Regrouping of January and February 2024` | 正文推荐 |
| [lalb_2024_02/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/cluster_map.png) | 展示 2024-02 的聚类空间结构。该月有 19 个非离群簇、307 条离群轨迹。 | `Chapter 4` `Subsection Cluster Map`；`Section Regrouping of January and February 2024` | 正文推荐 |
| [lalb_2024_02/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/representative_tracks.png) | 展示 2024-02 各非离群簇的代表轨迹，是说明旧分组不够合理、重分组后 grouped 恢复竞争力的关键图之一。 | `Chapter 4` `Subsection Representative Tracks`；`Section Regrouping of January and February 2024` | 正文推荐 |
| [lalb_2024_03/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/review/cluster_map.png) | 展示 2024-03 空间聚类结果。该月是全年 grouped/global 主实验的起点月之一。 | `Chapter 4` `Subsection Cluster Map`；`Section Annual Summary` | 正文可选 |
| [lalb_2024_03/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_03/review/representative_tracks.png) | 展示 2024-03 22 个非离群簇的代表轨迹形态，用于说明从聚类结果中筛选 12 个主簇入组的依据。 | `Chapter 4` `Subsection Representative Tracks`；`Section Group Mapping` | 正文可选 |
| [lalb_2024_04/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_04/review/cluster_map.png) | 展示 2024-04 的空间聚类图，适合说明 4 月流向较分散、簇数较多的情况。 | `Chapter 4` `Subsection Cluster Map`；或附录 | 附录优先 |
| [lalb_2024_04/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_04/review/representative_tracks.png) | 展示 2024-04 各簇轨迹模式；适合在附录中支持“全年各月模式并不完全相同”的论点。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_05/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_05/review/cluster_map.png) | 展示 2024-05 的空间聚类图；5 月簇数较少但主流向相对清晰。 | `Chapter 4` `Subsection Cluster Map`；或附录 | 附录优先 |
| [lalb_2024_05/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_05/review/representative_tracks.png) | 展示 2024-05 的代表轨迹面板；适合说明簇间几何差异对 grouped 建模的意义。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_06/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_06/review/cluster_map.png) | 展示 2024-06 的空间聚类图。6 月是项目中历史最成熟的重点月份之一。 | `Chapter 5` `Section Month Selection and Setup`；`Chapter 4` `Subsection Cluster Map` | 正文推荐 |
| [lalb_2024_06/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_06/review/representative_tracks.png) | 展示 2024-06 代表轨迹图，是说明重点月份分组结构与模型表现的优质材料。 | `Chapter 5` `Section Clustering and Grouping Outcome` | 正文推荐 |
| [lalb_2024_07/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_07/review/cluster_map.png) | 展示 2024-07 的空间聚类图；该月非离群簇较多，说明模式丰富。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_07/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_07/review/representative_tracks.png) | 展示 2024-07 的代表轨迹面板，子图较多，适合附录展示全年模式多样性。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_08/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_08/review/cluster_map.png) | 展示 2024-08 的空间聚类结构；8 月也是样本覆盖较保守的月份之一。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_08/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_08/review/representative_tracks.png) | 展示 2024-08 的代表轨迹面板。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_09/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_09/review/cluster_map.png) | 展示 2024-09 的空间聚类图。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_09/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_09/review/representative_tracks.png) | 展示 2024-09 的各簇代表轨迹。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_10/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_10/review/cluster_map.png) | 展示 2024-10 的空间聚类图。10 月在全年结果中是较难学的月份之一，这张图适合辅助解释其结构复杂性。 | `Chapter 6` `Section Monthly Grouped Results`；或 `Chapter 4` 附录 | 正文可选 |
| [lalb_2024_10/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_10/review/representative_tracks.png) | 展示 2024-10 的代表轨迹图，可用于解释为什么某些模型在 10 月误差更高。 | `Chapter 6` `Section Mechanism Analysis`；或附录 | 正文可选 |
| [lalb_2024_11/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_11/review/cluster_map.png) | 展示 2024-11 的空间聚类图。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_11/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_11/review/representative_tracks.png) | 展示 2024-11 的代表轨迹面板。 | `Chapter 4` 附录图册 | 附录优先 |
| [lalb_2024_12/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_12/review/cluster_map.png) | 展示 2024-12 的空间聚类图。12 月总体误差较低，可作为“更规则月份”的反例。 | `Chapter 6` `Section Annual Summary`；或附录 | 正文可选 |
| [lalb_2024_12/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_12/review/representative_tracks.png) | 展示 2024-12 的各簇代表轨迹图，用于说明该月轨迹模式较规整。 | `Chapter 6` `Section Mechanism Analysis`；或附录 | 正文可选 |

---

## 5. 历史与备份 review 图（12 张）

这批图主要是历史 run、重点月份 rerun、冒烟测试和备份，不建议作为正文主证据。它们更适合：

- 方法实现说明
- 实验过程附录
- 答辩时说明“项目演化过程”

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [lalb_jun2024/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/cluster_map.png) | 早期 2024-06 重点月份实验的聚类空间图。 | 附录 `重点月份历史版本` | 附录优先 |
| [lalb_jun2024/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/representative_tracks.png) | 早期 2024-06 重点月份实验的代表轨迹图。 | 附录 `重点月份历史版本` | 附录优先 |
| [lalb_jun2024/review/cluster_map_1.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/cluster_map_1.png) | 与上图同类，是 6 月旧版导出的重复空间图。 | 不建议正文使用 | 附录或不使用 |
| [lalb_jun2024/review/representative_tracks_1.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/representative_tracks_1.png) | 与上图同类，是 6 月旧版导出的重复代表轨迹图。 | 不建议正文使用 | 附录或不使用 |
| [lalb_jun2024/review/first_run_backup/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/first_run_backup/cluster_map.png) | 6 月第一次运行的备份版 cluster map。 | 附录 `实验过程记录` | 仅过程材料 |
| [lalb_jun2024/review/first_run_backup/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024/review/first_run_backup/representative_tracks.png) | 6 月第一次运行的备份版代表轨迹图。 | 附录 `实验过程记录` | 仅过程材料 |
| [lalb_jun2024_rerun_20260405/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024_rerun_20260405/review/cluster_map.png) | 2026-04-05 重新正式跑 6 月后的聚类空间图，是 6 月正式 rerun 证据。 | 如果正文要突出 6 月重点月，可替代 2024_06 版使用 | 正文可选 |
| [lalb_jun2024_rerun_20260405/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_jun2024_rerun_20260405/review/representative_tracks.png) | 6 月正式 rerun 版代表轨迹图。 | `Focused-Month Experimental Results` | 正文可选 |
| [lalb_jul2024/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_jul2024/review/cluster_map.png) | 历史 `jul2024` 独立 run 的 cluster map，本质上与 `lalb_2024_07` 同类。 | 不建议与 `lalb_2024_07` 重复使用 | 附录优先 |
| [lalb_jul2024/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_jul2024/review/representative_tracks.png) | 历史 `jul2024` 独立 run 的代表轨迹图。 | 不建议与 `lalb_2024_07` 重复使用 | 附录优先 |
| [smoke/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/smoke/review/cluster_map.png) | 冒烟测试的小样本 cluster map，只证明流程能跑通，不代表正式实验。 | 不建议论文正文使用 | 仅开发记录 |
| [smoke/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/smoke/review/representative_tracks.png) | 冒烟测试的小样本代表轨迹图。 | 不建议论文正文使用 | 仅开发记录 |

---

## 6. 年度簇规模条形图（12 张）

这些图来自 `paper_figures_2024/cluster_sizes/`。绘图逻辑是：

- 横轴：`cluster_id`
- 纵轴：该簇轨迹数
- 红色：`cluster_id = -1` 的 outlier
- 蓝色：正常簇

它们适合用来说明：

- 每个月簇规模是否均衡
- 是否存在超大主簇
- outlier 占比是否异常

最适合插入：

- `Chapter Trajectory Pattern Identification with LCSS and Spectral Clustering`
- `Section Annual Summary`
- 或作为附录“全年簇规模图册”

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [lalb_2024_01_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_01_cluster_sizes.png) | 展示 1 月各 cluster 规模，适合说明 1 月簇结构复杂且存在大主簇。 | `Chapter 4` `Section Regrouping of January and February 2024` | 正文可选 |
| [lalb_2024_02_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_02_cluster_sizes.png) | 展示 2 月各 cluster 规模。 | `Chapter 4` `Section Regrouping of January and February 2024` | 正文可选 |
| [lalb_2024_03_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_03_cluster_sizes.png) | 展示 3 月各簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_04_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_04_cluster_sizes.png) | 展示 4 月各簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_05_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_05_cluster_sizes.png) | 展示 5 月各簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_06_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_06_cluster_sizes.png) | 展示 6 月各簇规模，是重点月份分析的良好辅助图。 | `Focused-Month Experimental Results` | 正文可选 |
| [lalb_2024_07_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_07_cluster_sizes.png) | 展示 7 月簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_08_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_08_cluster_sizes.png) | 展示 8 月簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_09_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_09_cluster_sizes.png) | 展示 9 月簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_10_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_10_cluster_sizes.png) | 展示 10 月簇规模分布；适合解释难月是否与簇结构失衡有关。 | `Annual Experiments` `Section Mechanism Analysis` | 正文可选 |
| [lalb_2024_11_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_11_cluster_sizes.png) | 展示 11 月簇规模分布。 | `Chapter 4` 附录 | 附录优先 |
| [lalb_2024_12_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_12_cluster_sizes.png) | 展示 12 月簇规模分布。 | `Chapter 4` 附录 | 附录优先 |

---

## 7. 年度训练收敛总览图（12 张）

这些图来自 `paper_figures_2024/history/`。绘图逻辑是：

- 每个月一张图
- 行：模型 `LSTM / GRU / RNN / Bi-LSTM`
- 列：`group_a / group_b / group_c / global`
- 淡色线：每个 fold 的 `train_loss` 与 `val_loss`
- 粗线：所有 fold 的平均 `train_loss` 与平均 `val_loss`

它们适合回答：

- 模型是否稳定收敛
- 早停大概发生在哪个阶段
- 哪些组/哪些模型训练波动更大

最适合插入：

- `Focused-Month Experimental Results`
- `Section Convergence and Loss Curves`

不建议正文放 12 张全放，建议正文选 2--4 张代表月，全部图放附录。

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [lalb_2024_01_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_01_loss_overview.png) | 展示 1 月四模型在三组与 global 上的 train/val loss 收敛情况；适合观察 1 月重分组后模型是否稳定。 | `Focused-Month Experimental Results` `Section Convergence and Loss Curves` | 正文推荐 |
| [lalb_2024_02_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_02_loss_overview.png) | 展示 2 月四模型收敛情况；适合与 1 月并列，说明重分组与四模型训练稳定性。 | `Focused-Month Experimental Results` `Section Convergence and Loss Curves` | 正文推荐 |
| [lalb_2024_03_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_03_loss_overview.png) | 展示 3 月四模型 loss 走势。 | `Focused-Month Experimental Results` 或附录 | 附录优先 |
| [lalb_2024_04_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_04_loss_overview.png) | 展示 4 月四模型 loss 走势。 | 附录 `年度 loss 图册` | 附录优先 |
| [lalb_2024_05_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_05_loss_overview.png) | 展示 5 月四模型 loss 走势。 | 附录 | 附录优先 |
| [lalb_2024_06_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_06_loss_overview.png) | 展示 6 月四模型 loss 走势，适合重点月份展示。 | `Focused-Month Experimental Results` `Section Convergence and Loss Curves` | 正文推荐 |
| [lalb_2024_07_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_07_loss_overview.png) | 展示 7 月四模型 loss 走势。 | 附录 | 附录优先 |
| [lalb_2024_08_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_08_loss_overview.png) | 展示 8 月四模型 loss 走势。 | 附录 | 附录优先 |
| [lalb_2024_09_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_09_loss_overview.png) | 展示 9 月四模型 loss 走势。 | 附录 | 附录优先 |
| [lalb_2024_10_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_10_loss_overview.png) | 展示 10 月四模型 loss 走势；适合用于解释难月训练曲线是否更波动。 | `Annual Experiments` `Section Mechanism Analysis` | 正文可选 |
| [lalb_2024_11_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_11_loss_overview.png) | 展示 11 月四模型 loss 走势。 | 附录 | 附录优先 |
| [lalb_2024_12_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_12_loss_overview.png) | 展示 12 月四模型 loss 走势；可作为“较规则月份”的收敛图示例。 | `Annual Experiments` `Section Mechanism Analysis` 或附录 | 正文可选 |

---

## 8. grouped vs global 年度 RMSE 汇总图（1 张）

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [grouped_vs_global_monthly_rmse.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/rmse/grouped_vs_global_monthly_rmse.png) | 全年最关键的综合图之一。按月展示四个模型在 `grouped` 与 `global` 下的 `Position RMSE / COG RMSE / SOG RMSE` 柱状对比。它直接回答“哪个模型更受益于 grouped，哪个模型更偏向 global”。 | `Annual Experiments and the global_selected Comparison` `Section Monthly Model-Wise grouped vs. global`；也适合 `Section Annual Sample-Weighted Comparison` | 正文强烈推荐 |

---

## 9. 轨迹级误差分布箱线图（3 张）

这些图来自 `paper_figures_2024/trajectory_metrics/`。绘图逻辑是：

- 每张图只对应一个误差指标
- 每个模型一个子图
- 每个月都把 grouped 与 global 并列画成箱线图
- 去掉异常点散点，仅保留箱线结构

它们适合回答：

- grouped/global 的差异只是均值差异，还是分布整体移动
- 某模型是否存在更重的长尾误差
- 位置、航向、航速三个维度的差异是否一致

最适合插入：

- `Focused-Month Experimental Results`
- `Section Trajectory-Level Error Distribution`
- 或 `Annual Experiments` `Section Monthly Model-Wise grouped vs. global`

| 图片 | 图像说明 | 推荐插入位置 | 使用建议 |
| --- | --- | --- | --- |
| [position_rmse_m_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/position_rmse_m_grouped_vs_global_boxplot.png) | 展示按月、按模型、按 grouped/global 划分的轨迹级位置误差分布，是解释“Bi-LSTM grouped 优势”和“LSTM global 优势”的核心图之一。 | `Focused-Month Experimental Results` `Section Trajectory-Level Error Distribution`；`Annual Experiments` `Section Monthly Model-Wise grouped vs. global` | 正文强烈推荐 |
| [cog_rmse_deg_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/cog_rmse_deg_grouped_vs_global_boxplot.png) | 展示航向 RMSE 的分布差异，适合补充说明某些模型在位置和航向上并不完全同步。 | `Focused-Month Experimental Results` `Section Trajectory-Level Error Distribution` | 正文推荐 |
| [sog_rmse_knots_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/sog_rmse_knots_grouped_vs_global_boxplot.png) | 展示航速 RMSE 的分布差异，适合说明速度维度上的 grouped/global 效应较弱或不一致。 | `Focused-Month Experimental Results` `Section Trajectory-Level Error Distribution` | 正文推荐 |

---

## 10. 最推荐放进正文的图片组合

如果你想让正文既完整又不过载，我建议优先使用下面这 14 张：

1. [lalb_2024_01/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/cluster_map.png)
2. [lalb_2024_01/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_01/review/representative_tracks.png)
3. [lalb_2024_02/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/cluster_map.png)
4. [lalb_2024_02/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_02/review/representative_tracks.png)
5. [lalb_2024_06/review/cluster_map.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_06/review/cluster_map.png)
6. [lalb_2024_06/review/representative_tracks.png](/Volumes/毕设实验/test5/data/outputs/lalb_2024_06/review/representative_tracks.png)
7. [grouped_vs_global_monthly_rmse.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/rmse/grouped_vs_global_monthly_rmse.png)
8. [position_rmse_m_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/position_rmse_m_grouped_vs_global_boxplot.png)
9. [cog_rmse_deg_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/cog_rmse_deg_grouped_vs_global_boxplot.png)
10. [sog_rmse_knots_grouped_vs_global_boxplot.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/trajectory_metrics/sog_rmse_knots_grouped_vs_global_boxplot.png)
11. [lalb_2024_01_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_01_loss_overview.png)
12. [lalb_2024_02_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_02_loss_overview.png)
13. [lalb_2024_06_loss_overview.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/history/lalb_2024_06_loss_overview.png)
14. [lalb_2024_01_cluster_sizes.png](/Volumes/毕设实验/test5/data/outputs/paper_figures_2024/cluster_sizes/lalb_2024_01_cluster_sizes.png)

其中最核心的 6 张是：

- `2024-01 cluster_map`
- `2024-01 representative_tracks`
- `2024-02 representative_tracks`
- `grouped_vs_global_monthly_rmse`
- `position_rmse_m_grouped_vs_global_boxplot`
- `2024-06 loss_overview`

---

## 11. 最适合放附录的图片

下面这些最适合集中放到附录图册：

- 全年其余月度 `cluster_map.png`
- 全年其余月度 `representative_tracks.png`
- 全年 12 张 `cluster_sizes.png`
- 全年 12 张 `loss_overview.png`
- `lalb_jun2024`、`lalb_jul2024`、`lalb_jun2024_rerun_20260405`、`smoke` 的历史/备份图

这样正文保留分析链，附录保留完整证据链。

