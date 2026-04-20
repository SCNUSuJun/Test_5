# IMPORTANT：毕业答辩总讲义完整版（扩展版，基于当前仓库与现有论文）

## 文档定位

这份文档不是论文替代品，也不是项目 README 的放大版。它的目标只有一个：

> 把你现在这个项目从研究问题、数据、算法、代码、实验、图表、工程演化到最终论文表达，完整串成一册，让你在答辩前能够自己讲清楚、讲完整、讲到老师听得懂。

文档严格以当前仓库和已生成材料为事实来源，核心依据包括：

- `src/marinecadastre_ais_pipeline/` 核心代码
- `configs/` 月度配置
- `data/outputs/` 的真实产物
- `IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md`
- `IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`
- `IMPORTANT_DEFENSE_MASTER_RECORD_FULL_PROJECT_GUIDE_2026-04-10.md`
- 当前论文正文与图表资产

这份总讲义默认采用当前论文主线口径：

- 重点月份以 `2024-06` 主讲；
- `2024-04`、`2024-05` 用来补强 grouped `Bi-LSTM` 的成功月份证据；
- `2024-01/02` 作为方法边界和分组复盘材料，不作为正文主结论中心；
- 主结果以稳定月份 `2024-03 ~ 2024-12` 的 grouped vs `global_selected` 四模型比较为主。

---

# 第一章：项目背景与问题定义

## 1.1 本项目到底在解决什么问题

本项目要解决的是**船舶轨迹预测**问题。更具体地说，是基于船舶的历史 AIS 序列，预测下一时刻的：

- 纬度 `lat`
- 经度 `lon`
- 航向 `COG`
- 航速 `SOG`

这是一个典型的**多变量单步时序预测问题**。输入是过去一段时间的轨迹序列，输出是紧接着下一时刻的四维状态。

这个问题的现实背景并不抽象。在港区、锚地、近岸通航水域，船舶会持续广播 AIS 信息。只要能够在几分钟级别上更准确地预测船舶下一步会往哪里走、速度和朝向如何变化，就能服务于：

- 港区交通组织
- 航道拥堵监测
- 风险预警
- 锚地调度
- 行为模式识别的前端预处理

如果把问题再讲得口语一点，就是：

> 给你一条船最近这一段 AIS 轨迹，你能不能比“凭直觉延长一条线”更可靠地判断它下一步的位置和运动状态。

## 1.2 这个问题为什么难

船舶轨迹预测之所以难，不是因为模型公式复杂，而是因为数据和场景本身不干净。

### 1.2.1 轨迹本身具有强异质性

同一个月、同一片海域里的轨迹，并不是一种统一模式。港口场景里至少会混着几类完全不同的运动：

- 沿主航道稳定进港
- 沿主航道稳定出港
- 港内短程调头或靠泊机动
- 锚地附近低速调整
- 边缘小簇或异常轨迹

如果直接把这些轨迹全部混在一起训练一个模型，模型会面临一个问题：  
**同样的输入形式背后，对应的是不同的动力学模式。**

这就是本项目为什么不满足于“直接喂给 LSTM”。

### 1.2.2 AIS 点级数据天然带噪声

AIS 不是为机器学习设计的数据。它首先是航运通信广播数据，因此会带来很多工程上的脏问题：

- 某些字段为空，尤其 `COG`
- `SOG`、`COG` 可能有异常值或哨兵值
- 点与点的时间间隔不均匀
- 有重复广播
- 有短时中断
- 船型字段并不总是完整

如果不先做清洗和重构，后面的轨迹序列根本不适合输入模型。

### 1.2.3 港区场景不是“平滑直线运动”

很多公开轨迹预测工作更适合远海或较规则航路。  
但是洛杉矶港—长滩港附近的 AIS 数据包含更强的局部机动性：

- 近港区转向多
- 航迹交叉多
- 停走变化明显
- 不同方向流交织

这意味着单纯依赖“过去趋势延长”的模型容易漂移，特别是在转弯和局部复杂路段。

### 1.2.4 评价不能只看一个数字

如果只看位置误差，会漏掉两个问题：

- 模型可能位置还行，但航向已经偏了
- 模型可能位置接近，但速度预测很差

因此本项目同时看：

- Position RMSE
- COG RMSE
- SOG RMSE
- `normalized_rmse_mean`

这是为了避免只凭一个指标下结论。

## 1.3 学术界与工程界的主流路线

### 1.3.1 传统统计与动力学路线

较早的轨迹预测往往依赖：

- 卡尔曼滤波
- 多项式回归
- 马尔可夫模型
- 物理/运动学近似

这类方法优点是：

- 可解释性强
- 计算便宜
- 在短期平稳段上效果不差

但缺点也明显：

- 对复杂机动不敏感
- 难处理多模态运动
- 对港区高异质性轨迹不够灵活

### 1.3.2 直接序列模型路线

随着深度学习成为主流，越来越多工作直接把历史 AIS 序列送进：

- RNN
- LSTM
- GRU
- Bi-LSTM

这类方法的基本假设是：

> 过去一段时序状态中包含了预测下一步的足够信息。

这条路线的优点是：

- 可以直接处理序列
- 不需要手工写运动方程
- 容易统一输出多变量

缺点则是：

- 如果训练数据内部模式差异过大，模型容易学成“平均行为”
- 训练效果强依赖数据组织方式

### 1.3.3 聚类后建模路线

另一条思路是：  
先把轨迹按运动模式分开，再让模型在更纯的子集上训练。

这条路线背后的直觉是：

> 如果一类轨迹本来就属于不同方向、不同形态、不同机动习惯，那让同一个小模型直接一起学，效果未必最好。

本项目正是站在这条路线上，但它进一步把问题规范成：

- 如何构建轨迹间相似度？
- 如何做聚类？
- 如何把聚类结果变成后续可训练的分组？
- grouped 到底有没有比 global 更好？

## 1.4 本项目借鉴论文的核心思路是什么

本项目不是从空白开始设计，而是借鉴了一条已经被证明有潜力的研究路径：

1. 先基于轨迹相似性进行聚类  
2. 再在聚类/分组后的子集上训练序列模型  
3. 再比较不同序列模型在该框架下的表现

这条思路的关键不是“用了 Bi-LSTM”，而是：

> **把轨迹模式识别和轨迹预测连接起来。**

传统做法里，聚类和预测经常是两个分开的研究主题；而这条思路认为，聚类不只是为了“看图”，而是为了改善预测任务本身。

## 1.5 本项目相对“原论文启发”的扩展与改造

本项目不是原论文的逐字复刻，而是做了几层很实际的扩展。

### 1.5.1 从单月重点实验扩展到全年月度实验

项目早期更像“六月重点月份实验”。  
后来逐渐扩展成：

- `2024-03 ~ 2024-12` 的稳定月份主实验
- 再补到 `2024-01/02`
- 最终形成全年数据链

这一步的意义在于：  
你不再只是在一个月上证明方法“可能有用”，而是在多个月份上看它是否稳定。

### 1.5.2 从双模型扩展到四模型

项目当前完整比较的是：

- `RNN`
- `LSTM`
- `GRU`
- `Bi-LSTM`

这样做的好处是，结论不再局限于“Bi-LSTM 比 LSTM 好不好”，而是能讨论：

- grouped 的收益是否随模型容量变化
- 哪些模型更适合 mixed pool
- 哪些模型更能从 grouped 中受益

### 1.5.3 引入 `global_selected` 公平基线

这一步是项目后期最重要的设计之一。

`global_selected` 不是把整个月所有轨迹都拿来训一个全局模型，而是：

- 先用 `group_mapping.yaml` 选出三组已纳入训练的轨迹
- 对这三组轨迹做去重并集
- 在同一批已选样本上训练一个 global 模型

这样 grouped 与 global 的区别就被压缩成一个单因素：

> 只改变“是否分组训练”，不改变样本池。

这让 grouped/global 比较从“模糊印象”变成了一个更公平的实验设计。

### 1.5.4 从实验脚本演化成工程化流水线

当前项目并不是一堆散脚本，而是形成了完整 CLI：

- `prepare-raw`
- `build-trajectories`
- `cluster-trajectories`
- `export-cluster-review`
- `train-models`
- `evaluate-models`

这让整个方法可以被重复执行、分阶段检查、分月批量运行，也让后面答辩时“代码怎么跑”这个问题能讲得很清楚。

## 1.6 研究意义与应用价值

本项目的研究价值可以分三层看。

### 第一层：方法层

它不是单纯比较几个 RNN 变体，而是比较：

- 不同模型
- 不同数据组织方式
- 聚类后分组是否真的改善预测

因此核心问题不是“哪个模型参数更多”，而是：

> 交通流模式纯化这件事，到底能不能稳定提高预测。

### 第二层：实验层

项目用全年月度数据而不是单月个例，说明结论不是孤立观察。  
虽然正文最终聚焦稳定月份 `2024-03 ~ 2024-12`，但整个工程链路已经走到全年，并且 `2024-01/02` 还经历了分组复盘和 rerun。

### 第三层：工程层

你现在手上已经不是一个只会出表格的研究样例，而是一套能：

- 清洗数据
- 构造轨迹
- 聚类 review
- grouped/global 训练
- 评估汇总
- 自动出图
- 自动打包论文材料

的完整工程框架。

这在答辩中是很有分量的，因为它说明你不仅“跑了模型”，而是把问题做成了一套可以复现、可以解释、可以扩展的系统。

## 本章核心记忆点

1. 本项目解决的是**基于历史 AIS 序列预测下一时刻 `lat/lon/COG/SOG`** 的问题。
2. 难点不只在模型，而在于：**港区轨迹异质性强、AIS 数据噪声多、不同流向混在一起会削弱模型学习。**
3. 本项目的核心路线不是“随便试几个模型”，而是：**LCSS + spectral clustering + `group_mapping` + grouped / `global_selected` 对照 + 四模型比较。**
4. `global_selected` 的关键意义在于：**让 grouped 与 global 的比较更公平，只改变是否分组训练这一因素。**
5. 研究价值来自三层：方法设计、跨月实验、工程闭环。

---

# 第二章：完整 Pipeline 架构深度解析

## 2.1 总体流程图

```mermaid
flowchart LR
    A[原始 AIS 点数据] --> B[prepare-raw 点级清洗]
    B --> C[build-trajectories 轨迹重构]
    C --> D[cluster-trajectories LCSS + spectral clustering]
    D --> E[export-cluster-review 导出 review 图与 group_mapping]
    E --> F1[grouped 训练]
    E --> F2[global_selected 训练]
    F1 --> G[evaluate-models 评估]
    F2 --> G
    G --> H[月度汇总、全年比较、论文图表]
```

这张图是全项目最重要的一张图。答辩时如果你只能用一张图把方法讲出来，就用它。

## 2.2 cluster 到 group 的桥梁

```mermaid
flowchart LR
    T[轨迹集合] --> C0[cluster_0]
    T --> C1[cluster_1]
    T --> C2[cluster_2]
    T --> C3[cluster_3]
    T --> Cn[cluster_n]

    C0 --> GA[group_a]
    C1 --> GB[group_b]
    C2 --> GC[group_c]
    C3 --> GA
    Cn --> GB
```

这张图说明一个非常关键的事实：

- 聚类结果不是训练的终点；
- 聚类只是把轨迹先分成细粒度簇；
- 之后还要通过 `group_mapping.yaml` 把若干簇并成 `group_a / group_b / group_c`。

因此本项目不是“每个 cluster 单独训练一个模型”，而是“先聚类，再合并成三大方向组，再训练”。

## 2.3 grouped 与 `global_selected` 的公平对照

```mermaid
flowchart TD
    A[同一批已选轨迹] --> B1[grouped]
    A --> B2[global_selected]

    B1 --> C1[group_a]
    B1 --> C2[group_b]
    B1 --> C3[group_c]

    C1 --> D1[训练模型]
    C2 --> D2[训练模型]
    C3 --> D3[训练模型]

    B2 --> E[三组合并去重]
    E --> F[训练一个 global 模型]

    D1 --> G[对比 grouped 与 global]
    D2 --> G
    D3 --> G
    F --> G
```

这里最需要你记住的是：

> `global_selected` 不是“所有轨迹全拿来训”，而是“与 grouped 使用同一批已选轨迹，只是不分组”。  

没有这层控制变量，这个对照就不够干净。

## 2.4 六个阶段分别做什么

### 2.4.1 `prepare-raw`

作用：

- 读取 `datasets/` 中的日级 AIS 压缩文件
- 做点级清洗和过滤
- 输出日级 `parquet`

输入：

- `datasets/AIS_YYYY_MM_DD.zip`

输出：

- `data/intermediate/lalb_2024_xx/filtered_points/AIS_YYYY_MM_DD.parquet`
- `prepare_raw_summary.json`

### 2.4.2 `build-trajectories`

作用：

- 把过滤后的 AIS 点拼成轨迹
- 做时序切分、插值、下采样
- 构造成模型能接受的固定时间步序列

输入：

- 过滤点 parquet

输出：

- `trajectories.parquet`
- `trajectory_summary.json`

### 2.4.3 `cluster-trajectories`

作用：

- 计算轨迹间相似度
- 做参数搜索
- 运行 spectral clustering
- 输出聚类标签与元数据

输入：

- `trajectories.parquet`

输出：

- `clustered_trajectories.parquet`
- `best_clustering_params.json`
- `parameter_search_results.json`
- `cluster_run_metadata.json`
- `cluster_summary.csv`

### 2.4.4 `export-cluster-review`

作用：

- 把聚类结果变成人能看、能判断、能填写分组的 review 材料

输入：

- `clustered_trajectories.parquet`

输出：

- `cluster_map.png`
- `representative_tracks.png`
- `review/cluster_summary.csv`
- `group_mapping.yaml`

### 2.4.5 `train-models`

作用：

- 读取 `group_mapping.yaml`
- 构造 `group_a / group_b / group_c`
- 视配置决定是否额外加入 `global_selected`
- 执行 K 折训练

输入：

- `clustered_trajectories.parquet`
- `group_mapping.yaml`
- 月度 YAML 配置

输出：

- `group_a/`, `group_b/`, `group_c/`, `global/`
- 每折的 `model.pt`, `scaler.json`, `split.json`, `history.csv`
- `training_manifest.json`

### 2.4.6 `evaluate-models`

作用：

- 读取训练结果
- 在验证折轨迹上做 offline / online / rolling（当前主实验主要用 offline）
- 汇总成月度结果表

输出：

- `trajectory_metrics.csv`
- `evaluation_summary.csv`
- 如启用 rolling，则还有 rolling summary

## 2.5 为什么要拆成六步

### 2.5.1 数据问题与模型问题分离

如果把清洗、轨迹构造、聚类、训练全部写在一个脚本里，会产生两个问题：

- 一旦中间某一步出问题，不知道是数据还是模型错；
- 很难复跑局部步骤。

拆成六步后：

- 数据清洗错了，只重跑 `prepare-raw`；
- 分组改了，只重跑 `train-models`；
- 评估方式改了，只重跑 `evaluate-models`。

### 2.5.2 review 必须独立存在

聚类不是完全自动结束的。  
本项目非常关键的一点就是：

- 先自动聚类；
- 再人工看图；
- 再写 `group_mapping.yaml`。

如果把 review 省掉，就会把“聚类结果是否真的适合训练”这个问题跳过去。  
`2024-01/02` 后来的复盘已经证明，这一步不能省。

### 2.5.3 grouped 与 global 训练需要共享上游结果

如果 grouped 和 global 用不同的上游数据、不同的聚类结果、不同的入样本池，那么对比就不公平。  
把它们放在同一条 pipeline 里，只在 `train-models` 环节通过配置分叉，是更稳的设计。

## 2.6 这一设计的优点与代价

### 优点

- 结构清楚
- 易于复跑
- 易于定位问题
- grouped/global 的对照更干净
- 可以按月批处理

### 代价

- 中间产物会很多
- 配置文件会增多
- review 需要人工介入
- 多模型补跑时要处理汇总文件覆盖问题

后面引入 `training/_namespaced/` 和 `merge_training_namespaces.py`，就是为了解决这个工程代价。

## 2.7 哪些环节最关键，哪些最容易出错

### 最关键的环节

1. `build-trajectories`  
   因为点级数据只有被重构成有效轨迹，后面所有方法才成立。

2. `cluster-trajectories` + `export-cluster-review`  
   因为 grouped 的前提就是分组要合理。

3. `train-models` 中的 grouped/global 对照设计  
   因为它决定了后面的结论是否公平。

### 最容易出错的环节

1. `group_mapping.yaml` 写得不合理  
   这会直接影响 grouped 的收益判断。

2. 多模型批量补跑时 summary 被覆盖  
   这也是后来引入 namespaced 输出的原因。

3. 把 `global_selected` 误解成 full global  
   这会导致论文表述错误。

4. 把 `2024-01/02` 的现象写成全年主结论  
   这会让结论边界失真。

## 本章核心记忆点

1. 项目主链是六步：`prepare-raw -> build-trajectories -> cluster-trajectories -> export-cluster-review -> train-models -> evaluate-models`。
2. 聚类的目标不是结束在“图”，而是为 `group_mapping.yaml` 和 grouped 训练服务。
3. `grouped` 与 `global_selected` 的差别只在是否分组训练，样本池应尽量一致。
4. `_batch_logs`、month-level config、namespaced 输出、merge 脚本，都是为了让这条链路能稳定批量运行。
5. pipeline 之所以拆得细，不是形式主义，而是为了让每一步可复查、可复跑、可定位。

---

# 第三章：数据处理全流程精讲

## 3.1 原始数据来源、格式与组织方式

本项目的数据源是公开 AIS 广播点数据。  
从当前项目实际结构看，原始数据放在：

- `datasets/`

按天组织为：

- `AIS_YYYY_MM_DD.zip`

`prepare.py` 中明确读取的原始字段是：

```python
RAW_COLUMNS = [
    "MMSI",
    "BaseDateTime",
    "LAT",
    "LON",
    "SOG",
    "COG",
    "Heading",
    "VesselType",
    "TransceiverClass",
]
```

这些字段中最关键的是：

- `MMSI`：船舶标识
- `BaseDateTime`：时间戳
- `LAT` / `LON`：位置
- `SOG`：速度 over ground
- `COG`：航向 over ground
- `VesselType`：船型编码
- `TransceiverClass`：AIS 发射器类别

## 3.2 点级数据为什么不能直接拿来训练

单个 AIS 点本身不构成序列样本。  
如果直接把原始点丢给模型，会遇到至少四个问题：

1. 时间间隔不规则  
2. 同一艘船的点不连续  
3. 有重复和异常广播  
4. 航向、速度字段可能缺失或异常

因此必须先把**原始点数据**变成**规整的轨迹样本**。

## 3.3 `prepare-raw`：点级清洗

### 3.3.1 代码入口

CLI 中的入口很直接：

```python
if args.command == "prepare-raw":
    prepare_raw_points(config)
```

`prepare_raw_points(config)` 会做三件事：

1. 遍历配置中的日期范围；
2. 逐天读取压缩 AIS 文件；
3. 对每个 chunk 做过滤，最后写成按天 parquet。

### 3.3.2 逐步过滤逻辑

下面这段代码是核心：

```python
frame["MMSI"] = pd.to_numeric(frame["MMSI"], errors="coerce").astype("Int64")
frame["LAT"] = pd.to_numeric(frame["LAT"], errors="coerce")
frame["LON"] = pd.to_numeric(frame["LON"], errors="coerce")
frame["SOG"] = pd.to_numeric(frame["SOG"], errors="coerce")
frame["COG"] = pd.to_numeric(frame["COG"], errors="coerce")
frame["Heading"] = pd.to_numeric(frame["Heading"], errors="coerce")
frame["VesselType"] = pd.to_numeric(frame["VesselType"], errors="coerce").astype("Int64")
frame["BaseDateTime"] = pd.to_datetime(frame["BaseDateTime"], errors="coerce", utc=True)
frame = frame.dropna(subset=["MMSI", "BaseDateTime", "LAT", "LON", "SOG"])
```

逐行解释：

- 前几行先把字符串字段尽量转成数值；
- 转不动的记为 `NaN`；
- `BaseDateTime` 统一转成 UTC 时间；
- 然后把 `MMSI`、时间、位置、速度这些关键字段缺失的记录直接去掉。

这一步的目的很朴素：

> 后面的轨迹重构至少要知道“是谁、什么时候、在哪里、速度多少”。

### 3.3.3 空间裁剪

```python
bbox = config.data.bbox
frame = frame[
    (frame["LAT"] >= bbox.lat_min)
    & (frame["LAT"] <= bbox.lat_max)
    & (frame["LON"] >= bbox.lon_min)
    & (frame["LON"] <= bbox.lon_max)
]
```

这是研究区域裁剪。  
在 `lalb_2024_06.yaml` 中，当前使用的是：

```yaml
bbox:
  lat_min: 33.6
  lat_max: 33.95
  lon_min: -118.4
  lon_max: -118.0
```

这一步的作用：

- 明确研究区域；
- 去掉远离 LA/LB 港区研究边界的点；
- 减少无关噪声和计算量。

如果不做，聚类和模型都会被区域外点污染。

### 3.3.4 收发器类别过滤

```python
frame = frame[frame["TransceiverClass"] == config.data.transceiver_class]
```

当前配置里是：

```yaml
transceiver_class: A
```

这意味着只保留 AIS Class A 设备。  
原因是：

- Class A 通常对应更稳定、更规范的船舶广播；
- 混入不同类别可能增加字段质量差异。

### 3.3.5 船型修复与白名单过滤

这一步逻辑分成三层：

1. 如果 `VesselType` 缺失，尝试用 `MMSI -> VesselType` lookup 补；
2. 仍缺失的删掉；
3. 不在白名单里的删掉。

核心代码：

```python
missing_vessel = frame["VesselType"].isna()
if missing_vessel.any() and lookup.mapping:
    frame.loc[missing_vessel, "VesselType"] = frame.loc[missing_vessel, "MMSI"].map(lookup.mapping).astype("Int64")

still_missing = frame["VesselType"].isna()
frame = frame[~still_missing]

invalid_vessel = (frame["VesselType"] < 1) | (frame["VesselType"] > 1024)
frame = frame[~invalid_vessel]

whitelist = set(config.data.vessel_type_whitelist)
frame = frame[frame["VesselType"].isin(whitelist)]
```

当前白名单主要是 `60~89`。  
它的含义不是“所有船都研究”，而是把研究对象限制到一批更稳定的目标船型范围。

### 3.3.6 速度过滤与 COG 哨兵处理

```python
frame = frame[frame["SOG"] >= config.data.invalid_sog_threshold]
frame.loc[frame["COG"] == config.data.cog_sentinel, "COG"] = np.nan
```

当前配置：

```yaml
invalid_sog_threshold: 0.0
cog_sentinel: 360.0
```

这里的逻辑是：

- `SOG < 0` 这种明显非法值排掉；
- `COG == 360` 视作哨兵，不当成真实方向，而是转成缺失值。

这一点很关键，因为后面轨迹构造时会专门处理 `COG` 缺失。

## 3.4 `build-trajectories`：从点到轨迹样本

如果说 `prepare-raw` 是“把脏点洗干净”，  
那 `build-trajectories` 就是在做：

> 把离散广播点变成可训练的、时间步规整的轨迹序列。

### 3.4.1 按 MMSI 和时间排序

`_load_filtered_points(config)` 把所有按天 parquet 读进来后，会统一做：

```python
frame["BaseDateTime"] = pd.to_datetime(frame["BaseDateTime"], utc=True)
frame = frame.sort_values(["MMSI", "BaseDateTime"], kind="mergesort").reset_index(drop=True)
```

这是轨迹重构的前提。  
如果不先按 MMSI 和时间排好，后面的分段全部会错。

### 3.4.2 时间间隔切分

```python
def _split_by_time_gap(frame: pd.DataFrame, gap_seconds: int) -> list[pd.DataFrame]:
    diffs = frame["BaseDateTime"].diff().dt.total_seconds().fillna(0)
    split_indices = np.flatnonzero(diffs.to_numpy() > gap_seconds)
```

当前配置：

```yaml
gap_seconds: 120
```

意思是：

- 如果同一船相邻两条记录的时间差超过 120 秒
- 就把它们视作不同时间段

这一步的作用是把明显断裂的序列切开，避免强行拼成一条长轨迹。

### 3.4.3 先看 `COG` 缺失比例，再切 `COG` 长缺失段

第一层：

```python
nan_ratio = float(time_segment["COG"].isna().mean())
if nan_ratio > config.trajectory.cog_nan_ratio_threshold:
    dropped_high_cog_nan_ratio += 1
    continue
```

当前配置：

```yaml
cog_nan_ratio_threshold: 0.3
```

即：

- 某个时间段如果 `COG` 缺失比例超过 30%
- 直接丢掉

第二层：

```python
cog_segments = _split_by_nan_runs(
    time_segment,
    column="COG",
    max_run=config.trajectory.max_consecutive_cog_nan,
)
```

当前配置：

```yaml
max_consecutive_cog_nan: 10
```

如果 `COG` 连续缺失太长，就在这里再切断。  
这一步比“简单插值”更稳，因为不是所有缺失都值得补。

### 3.4.4 插值与重采样

核心函数是 `_interpolate_segment(segment, config)`。  
它做了两件事：

1. 对 `LAT/LON/SOG` 做三次样条插值；
2. 对 `COG` 先转成单位圆上的 `sin/cos` 再插值，最后还原角度。

代码片段：

```python
lat_spline = CubicSpline(rel_seconds, segment["LAT"].to_numpy(dtype=float))
lon_spline = CubicSpline(rel_seconds, segment["LON"].to_numpy(dtype=float))
sog_spline = CubicSpline(rel_seconds, segment["SOG"].to_numpy(dtype=float))

radians = np.deg2rad(cog_values)
sin_values = _fill_short_gaps(np.sin(radians), config.trajectory.max_consecutive_cog_nan)
cos_values = _fill_short_gaps(np.cos(radians), config.trajectory.max_consecutive_cog_nan)
sin_spline = CubicSpline(rel_seconds, sin_values)
cos_spline = CubicSpline(rel_seconds, cos_values)
interpolated["COG"] = (np.degrees(np.arctan2(sin_interp, cos_interp)) + 360.0) % 360.0
```

为什么 `COG` 不直接线性插值？

因为角度有周期性。  
例如从 `359°` 到 `1°`，直接插值会误以为中间经过 `180°`，这显然是错的。  
把角度映射到 `sin/cos` 平面后再插值，能避免这个问题。

### 3.4.5 下采样

当前配置：

```yaml
interpolation_seconds: 1
downsample_seconds: 120
```

意思是：

- 先在 1 秒尺度上做细插值；
- 再按 120 秒下采样。

这样做不是多此一举。  
它的逻辑是：

- 先用高分辨率插值把不规则广播拉平；
- 再用统一时间步得到可比较的轨迹序列。

### 3.4.6 轨迹长度约束

当前配置里：

```yaml
min_raw_points: 4
min_downsampled_steps: 15
```

这意味着：

- 原始段太短，不留；
- 下采样后还不到 15 步，也不留。

理由很简单：  
太短的序列既不利于聚类，也不利于预测。

### 3.4.7 投影坐标

在输出轨迹时，项目不仅保存 `lat/lon`，还保存：

- `x_seq`
- `y_seq`

它们来自：

```python
x_seq, y_seq = lonlat_to_projected(
    downsampled["LON"].to_numpy(dtype=float),
    downsampled["LAT"].to_numpy(dtype=float),
    config.trajectory.utm_epsg,
)
```

当前配置：

```yaml
utm_epsg: 32611
```

投影坐标在聚类阶段非常重要，因为 LCSS 匹配和空间距离阈值都需要米级尺度，而不是经纬度角度。

## 3.5 从轨迹样本到训练样本

最终每条轨迹会存成一行，包含：

- `trajectory_id`
- `mmsi`
- `vessel_type`
- `start_time`
- `end_time`
- `time_step_seconds`
- `n_raw_points`
- `n_steps`
- `lat_seq`
- `lon_seq`
- `cog_seq`
- `sog_seq`
- `x_seq`
- `y_seq`

后续训练真正使用的是：

```text
[lat, lon, cog, sog]
```

按时间步排列的二维序列。

## 3.6 标准化为什么要做，怎么做

训练时使用的标准化定义为：

\[
\mathbf{z}_t = \frac{\mathbf{x}_t - \boldsymbol{\mu}}{\boldsymbol{\sigma}}
\]

其中：

- \(\mathbf{x}_t \in \mathbb{R}^4\) 表示某个时间步的 `[lat, lon, cog, sog]`
- \(\boldsymbol{\mu}\) 是训练序列所有时间步在四个特征上的均值
- \(\boldsymbol{\sigma}\) 是训练序列所有时间步在四个特征上的标准差

代码对应：

```python
def _compute_standardization(sequences: list[np.ndarray]) -> StandardizationStats:
    stacked = np.concatenate(sequences, axis=0)
    mean = stacked.mean(axis=0)
    std = stacked.std(axis=0)
    std[std == 0.0] = 1.0
    return StandardizationStats(mean=mean, std=std)

def _apply_standardization(sequence: np.ndarray, stats: StandardizationStats) -> np.ndarray:
    return (sequence - stats.mean) / stats.std
```

这里有一个很重要的点：

> 标准化不是在整个月上先 fit 一次再通用，而是在每个 fold 的训练集上单独计算。

原因是避免数据泄漏。  
如果提前看到了验证折的均值和方差，验证误差就不再干净。

## 3.7 训练/验证划分的真实口径

本项目不是“固定 train/val/test 三块永久写死”的口径。  
它当前采用的是：

- **5 折交叉验证**

在 `train_models(config)` 里：

```python
kfold = KFold(n_splits=config.training.folds, shuffle=True, random_state=config.random_seed)
```

当前主实验：

```yaml
folds: 5
```

也就是说：

- 一个月内、某个组内的轨迹被分成 5 折；
- 每次用其中 4 折训练，1 折验证；
- 每折都保存自己的模型、scaler 和 split；
- 最终评估是聚合这些折上的结果。

所以如果老师问“测试集在哪”，更准确的回答是：

> 当前主实验采用的是 5 折交叉验证框架，验证折承担了折内泛化评估角色，而不是另外持久化一个独立 test split。

## 3.8 `trajectory_metrics.csv` 与轨迹样本的关系

这是你之前没单独点名、但项目里非常关键的部分。

一条轨迹从原始点走到最终误差表，路径是：

```text
原始 AIS 点
→ prepare 后按天过滤点
→ build-trajectories 生成 trajectory_id
→ cluster + review + group_mapping
→ train_models 确定它落在哪个 group、哪个 fold 的 val_ids
→ evaluate_models 用该折模型去预测它
→ 该轨迹写入 trajectory_metrics.csv 的一行
```

也就是说：

- `trajectory_metrics.csv` 不是“聚合后的平均结果”
- 它是**轨迹级评估明细表**

后续箱线图、样本选择、真实 vs 预测图，全都要靠它。

## 本章核心记忆点

1. 原始 AIS 点不能直接训练，必须经历：点级清洗、轨迹分段、插值、下采样、长度约束。
2. `prepare-raw` 解决的是点级脏数据问题；`build-trajectories` 解决的是“把点变成序列样本”的问题。
3. 当前模型输入特征就是四维：`lat/lon/COG/SOG`。
4. 标准化是在每个 fold 的训练集上单独拟合的，目的是避免数据泄漏。
5. `trajectory_metrics.csv` 是轨迹级误差明细表，是所有细粒度分析和可视化的基础。

---

# 第四章：聚类模块深度精讲

## 4.1 为什么预测之前先做聚类

先聚类不是为了好看，也不是为了额外做一个数据分析步骤。  
它的目的，是让后面的预测模型面对一个**更纯的运动模式集合**。

如果不聚类，模型面对的是：

- 进港主流
- 出港主流
- 港内短程机动
- 边缘异常流

全部混在一起的训练集。

在这种情况下，模型更容易学到“平均化行为”。  
而聚类后的直觉是：

> 先把轨迹按形态和方向分开，再让序列模型在更一致的数据上训练，可能更容易学到稳定规律。

## 4.2 轨迹记录在聚类里是怎样表示的

`clustering.py` 里每条轨迹会先变成一个 `TrajectoryRecord`：

```python
@dataclass(slots=True)
class TrajectoryRecord:
    trajectory_id: str
    x: np.ndarray
    y: np.ndarray
    lat: np.ndarray
    lon: np.ndarray
    n_steps: int
    start_grid: tuple[int, int]
    end_grid: tuple[int, int]
    sector: int
```

这说明聚类阶段不仅保留了原始轨迹序列，还额外计算了三类辅助信息：

1. `start_grid`：起点落在哪个网格  
2. `end_grid`：终点落在哪个网格  
3. `sector`：整体航向属于哪个扇区

这三类信息首先不是最终相似度本身，而是为了做**候选对筛选**。

## 4.3 为什么先做候选对筛选

如果一共有 \(N\) 条轨迹，直接计算所有两两相似度，需要：

\[
\frac{N(N-1)}{2}
\]

次比较。  
对于月度数据来说，这个代价很快会变大。

所以项目先用一些粗条件把明显不可能相似的轨迹排掉。

代码：

```python
start_ok = max(abs(a.start_grid[0] - b.start_grid[0]), abs(a.start_grid[1] - b.start_grid[1])) <= 1
end_ok = max(abs(a.end_grid[0] - b.end_grid[0]), abs(a.end_grid[1] - b.end_grid[1])) <= 1
sector_ok = circular_sector_distance(a.sector, b.sector, config.clustering.direction_sectors) <= 1
smaller = min(a.n_steps, b.n_steps)
larger = max(a.n_steps, b.n_steps)
length_ratio = smaller / larger if larger else 0.0
length_ok = config.clustering.length_ratio_min <= length_ratio <= config.clustering.length_ratio_max
```

这段代码表达的是：

- 起点离得太远，不像；
- 终点离得太远，不像；
- 整体方向差太大，不像；
- 长度比例差太大，不像。

只有粗筛通过，才进入后面的 LCSS 真比较。

## 4.4 LCSS 相似度的完整原理

### 4.4.1 直觉

LCSS 是“Longest Common Subsequence”的轨迹版本。  
它不是要求两个轨迹点点严格对齐，而是问：

> 在允许一定时间偏移和一定空间容忍误差的前提下，这两条轨迹能匹配出多长的公共子序列？

如果两条轨迹有大量局部对应点能互相匹配，那么它们应该更相似。

### 4.4.2 数学定义

给定两条轨迹：

\[
A = (a_1, a_2, \dots, a_l), \quad B = (b_1, b_2, \dots, b_m)
\]

如果满足：

- 时间索引差不超过 \(\delta\)
- 空间距离不超过 \(\epsilon\)

则认为 \(a_i\) 与 \(b_j\) 可匹配。

LCSS 长度的动态规划递推可写成：

\[
LCSS(i,j) =
\begin{cases}
0, & i=0 \text{ or } j=0 \\
LCSS(i-1, j-1)+1, & \text{if } |i-j|\le \delta \text{ and } d(a_i,b_j)\le \epsilon \\
\max(LCSS(i-1,j), LCSS(i,j-1)), & \text{otherwise}
\end{cases}
\]

项目最终把距离定义为：

\[
\text{dist}_{LCSS}(A,B)=1-\frac{LCSS(A,B)}{\min(l,m)}
\]

这样：

- 完全匹配时距离接近 0
- 匹配越少，距离越接近 1

### 4.4.3 代码实现

项目里的实现是：

```python
def _lcss_distance(a: TrajectoryRecord, b: TrajectoryRecord, epsilon_m: float, delta_steps: int) -> float:
    l = len(a.x)
    m = len(b.x)
    epsilon2 = epsilon_m * epsilon_m
    prev = np.zeros(m + 1, dtype=np.int32)
    curr = np.zeros(m + 1, dtype=np.int32)
    for i in range(1, l + 1):
        ax = a.x[i - 1]
        ay = a.y[i - 1]
        for j in range(1, m + 1):
            if abs(i - j) <= delta_steps:
                dx = ax - b.x[j - 1]
                dy = ay - b.y[j - 1]
                if dx * dx + dy * dy <= epsilon2:
                    curr[j] = prev[j - 1] + 1
                    continue
            curr[j] = prev[j] if prev[j] >= curr[j - 1] else curr[j - 1]
        prev, curr = curr, prev
        curr.fill(0)
    lcss_length = prev[m]
    return 1.0 - (lcss_length / min(l, m))
```

逐段解释：

- `epsilon2 = epsilon_m * epsilon_m`
  - 把空间阈值平方，是为了直接比较平方距离，少开根号。
- `prev` / `curr`
  - 动态规划的滚动数组写法，只保留前一行和当前行，省内存。
- `abs(i - j) <= delta_steps`
  - 这是时间容忍窗口。
- `dx * dx + dy * dy <= epsilon2`
  - 这是空间匹配阈值。
- `curr[j] = prev[j - 1] + 1`
  - 如果能匹配，就在左上角基础上 +1。
- 否则取上方和左方的较大值。
- 最后用 `1 - LCSS/min(l,m)` 变成距离。

### 4.4.4 为什么 LCSS 比欧氏距离更合适

如果用欧氏距离直接比较整个序列，会默认：

- 序列长度一致
- 点位严格对齐
- 局部错位代价很高

但真实 AIS 轨迹常常：

- 长度不同
- 局部有时间偏移
- 部分点受噪声干扰

LCSS 对这些情况更鲁棒，因为它允许“跳过”不匹配的局部点，只看能稳定对应上的那部分。

### 4.4.5 为什么最终没有用 DTW

DTW 的核心优点是对时间形变有容忍度。  
但它更倾向于把所有点都对齐出一条路径。  
在港区复杂轨迹里，如果两条轨迹只有局部相似，DTW 有时会被迫给出一个“勉强对齐”的结果。

LCSS 的取舍是：

- 不强迫所有点匹配；
- 更强调“真正共享的子路径”。

对于本项目这种轨迹模式识别任务，这个取舍更符合需求。

## 4.5 从 LCSS 距离到相似度矩阵

项目不是直接把距离送进聚类，而是先转成相似度：

\[
S_{ij} = \exp\left(-\frac{d_{ij}^2}{2\sigma^2}\right)
\]

代码：

```python
distance = _lcss_distance(records[i], records[j], epsilon_m=epsilon_m, delta_steps=delta_steps)
similarity = float(np.exp(-(distance * distance) / (2.0 * sigma * sigma)))
```

这个高斯核变换的作用是：

- 小距离对应高相似度；
- 大距离对应低相似度；
- 用一个平滑函数把距离映射进图权重。

## 4.6 spectral clustering 的完整逻辑

### 4.6.1 直觉

一旦有了相似度矩阵，就可以把轨迹集合看成一张图：

- 每条轨迹是一个节点；
- 轨迹之间的相似度是边权。

如果图中某些轨迹内部连接很强、对外连接较弱，它们就像一个“社区”，也就对应一个簇。

### 4.6.2 代码中的图拉普拉斯

```python
degrees = np.asarray(similarity.sum(axis=1)).ravel()
degrees = np.maximum(degrees, 1e-12)
d_inv = sparse.diags(1.0 / degrees)
identity = sparse.identity(n, format="csr")
laplacian_rw = identity - d_inv @ similarity
laplacian_sym = ((laplacian_rw + laplacian_rw.T) * 0.5).tocsr()
```

这段代码先构造：

\[
D_{ii} = \sum_j W_{ij}
\]

再构造随机游走拉普拉斯：

\[
L_{rw}=I-D^{-1}W
\]

然后再做一次对称化：

\[
L=\frac{L_{rw}+L_{rw}^{T}}{2}
\]

这一步的目的，是为了让后面的特征分解更稳定。

### 4.6.3 特征嵌入与 KMeans

```python
_, eigvecs_all = eigh(dense)
eigvecs = eigvecs_all[:, :nev]
...
kmeans = KMeans(n_clusters=k, n_init=kmeans_n_init, random_state=random_seed)
labels = kmeans.fit_predict(eigvecs)
```

直觉上可以理解为：

1. 先把原来的高维图结构映射到一个低维特征空间；
2. 在那个空间里，再用 KMeans 把样本分开。

所以 spectral clustering 不是“纯图算法到此为止”，它实际上是：

- 图结构建模
- 特征空间嵌入
- 再做传统聚类

## 4.7 参数搜索与簇数确定

项目里并没有完全开放一个大网格搜索，而是用当前配置指定的参数网格。  
以 `lalb_2024_06.yaml` 为例：

```yaml
epsilon_grid_meters:
  - 500.0
delta_grid_steps:
  - 60
sigma_grid:
  - 0.93
similarity_threshold: 0.7
min_cluster_size: 5
grid_size_meters: 2000.0
direction_sectors: 8
length_ratio_min: 0.5
length_ratio_max: 2.0
n_jobs: 8
kmeans_n_init: 20
```

这些参数里：

- `epsilon_meters`
  - LCSS 的空间容忍阈值
- `delta_grid_steps`
  - LCSS 的时间容忍窗口
- `sigma`
  - 距离转相似度时的高斯核宽度
- `similarity_threshold`
  - 用于估计连通结构、筛 core component 的阈值
- `min_cluster_size`
  - 太小的簇会被视作 outlier
- `grid_size_meters`
  - 起终点粗筛网格大小
- `direction_sectors`
  - 方向扇区数
- `length_ratio_min/max`
  - 长度比例筛选条件

### 如何估 `k`

项目不是简单手填一个固定簇数，而是先通过阈值化后的图连通结构获得一个 `k` 估计，再在 spectral clustering 里使用该值。

因此这里的思想是：

- 先用图结构看大致有多少个稳定连通块；
- 再在该基础上聚类。

## 4.8 `cluster_map.png` 与 `representative_tracks.png` 怎么读

### `cluster_map.png`

它展示的是：

- 每个 cluster 在经纬度平面上的空间分布；
- 灰色一般是 outlier；
- 彩色线是不同簇。

你读这张图时要关注：

- 有没有几条明显主航道；
- 哪些簇在空间上分离得很清楚；
- 哪些簇只是边缘小流。

### `representative_tracks.png`

它展示的是：

- 每个非离群簇的代表轨迹子图；
- 每个子图最多画若干条代表轨迹。

这张图的作用不是“再确认簇存在”，而是帮助判断：

- 这个簇内部形态是否一致；
- 这个簇应该归到哪个方向组；
- 这个簇是否太边缘，不值得入组训练。

## 4.9 `group_mapping.yaml` 为什么必须存在

项目当前的设计不是自动把 cluster 直接当 group。  
原因是：

- cluster 往往更细；
- grouped 训练希望得到的是若干更稳定的主方向大组；
- 人工 review 能把“统计上分开但训练上应合并”的簇归并掉。

因此 `group_mapping.yaml` 是聚类模块与训练模块之间最关键的接口文件。

## 4.10 为什么 1/2 月的复盘反而证明 review 不能省

项目后期对 `2024-01/02` 的分组合理性产生过怀疑，后来重新看 `representative_tracks.png`、重写 `group_mapping.yaml`、再 rerun。

这件事的意义不是“1/2 月很麻烦”，而是：

> 它证明了聚类之后不能直接跳到训练，review 环节是必要的质量控制。

如果没有这一层人工判断，grouped 的优劣可能被错误分组掩盖。

## 本章核心记忆点

1. 聚类的目的不是做独立任务，而是为 grouped 训练减少轨迹异质性。
2. 项目用 LCSS，是因为它对不等长、局部错位、噪声更鲁棒。
3. spectral clustering 的核心是：相似图 → 图拉普拉斯 → 特征嵌入 → KMeans。
4. `cluster_map.png` 看空间分布，`representative_tracks.png` 看簇内形态，`group_mapping.yaml` 才是训练接口。
5. 1/2 月复盘说明：review 不能省，grouped 的前提是分组本身合理。

---

# 第五章：序列预测模型逐一精讲

## 5.1 统一问题形式

四个模型虽然结构不同，但在本项目中承担的任务是完全一致的：

- 输入：历史序列 \((\mathbf{x}_1,\mathbf{x}_2,\dots,\mathbf{x}_{T-1})\)
- 其中 \(\mathbf{x}_t = [lat_t, lon_t, cog_t, sog_t]\)
- 输出：逐时间步的一步预测 \((\hat{\mathbf{x}}_2,\hat{\mathbf{x}}_3,\dots,\hat{\mathbf{x}}_T)\)

也就是说，训练时模型并不是只在最后一步输出一个点，而是对整个输入序列逐步做 next-step 预测。

## 5.2 项目中的统一模型壳

先看代码：

```python
class SequenceRegressor(nn.Module):
    def __init__(self, model_name: str, input_size: int, hidden_size: int, num_layers: int) -> None:
        super().__init__()
        model_name = model_name.lower()
        self.model_name = model_name
        bidirectional = model_name == "bilstm"
        if model_name in {"lstm", "bilstm"}:
            self.rnn = nn.LSTM(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
                bidirectional=bidirectional,
            )
        elif model_name == "gru":
            self.rnn = nn.GRU(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
            )
        elif model_name == "rnn":
            self.rnn = nn.RNN(
                input_size=input_size,
                hidden_size=hidden_size,
                num_layers=num_layers,
                batch_first=True,
                nonlinearity="tanh",
            )
        else:
            raise ValueError(f"Unsupported model: {model_name}")
        output_size = hidden_size * (2 if bidirectional else 1)
        self.head = nn.Linear(output_size, input_size)

    def forward(self, inputs: torch.Tensor, hidden=None):
        outputs, hidden = self.rnn(inputs, hidden)
        predictions = self.head(outputs)
        return predictions, hidden
```

这段代码说明当前工程实现的统一思想：

1. 不管底层是 RNN、LSTM、GRU 还是 Bi-LSTM，外部接口统一；
2. 底层循环层输出 hidden representation；
3. 再用一个线性层 `head` 把 hidden 映射回 4 维输入空间；
4. 于是四个模型都能用同一套训练和评估逻辑。

这点非常适合答辩时讲，因为它体现出项目设计不是“给每个模型单独写一套代码”，而是统一抽象后做公平比较。

## 5.3 RNN

### 5.3.1 直觉理解

最基础的 RNN 可以理解成：

> 它一边看当前输入，一边把“之前记住的状态”往后传，然后根据这个状态做预测。

如果把序列想象成一句话或一条轨迹，RNN 的思想就是：

- 我现在看到第 \(t\) 个点；
- 我脑子里还带着前面 \(1 \sim t-1\) 的记忆；
- 我把两者合起来，更新当前状态。

### 5.3.2 前向传播公式

最基本的 RNN 写作：

\[
\mathbf{h}_t = \tanh(\mathbf{W}_{xh}\mathbf{x}_t + \mathbf{W}_{hh}\mathbf{h}_{t-1} + \mathbf{b}_h)
\]

\[
\hat{\mathbf{y}}_t = \mathbf{W}_{hy}\mathbf{h}_t + \mathbf{b}_y
\]

其中：

- \(\mathbf{x}_t\)：当前时间步输入，维度 4
- \(\mathbf{h}_t\)：当前隐藏状态
- \(\mathbf{h}_{t-1}\)：上一时刻隐藏状态
- \(\hat{\mathbf{y}}_t\)：当前时间步预测输出

在本项目里，\(\hat{\mathbf{y}}_t\) 对应的是对下一时刻 `[lat, lon, cog, sog]` 的预测。

### 5.3.3 梯度与训练问题

RNN 最大的问题是梯度消失/爆炸。  
因为反向传播要沿时间展开很多步，梯度会不断乘以隐藏状态转移矩阵相关项：

\[
\frac{\partial \mathcal{L}}{\partial \mathbf{h}_{t-k}}
=
\frac{\partial \mathcal{L}}{\partial \mathbf{h}_{t}}
\prod_{i=t-k+1}^{t}
\frac{\partial \mathbf{h}_i}{\partial \mathbf{h}_{i-1}}
\]

如果这个乘积的谱半径长期小于 1，梯度会快速衰减；  
如果长期大于 1，梯度会爆炸。

本项目中的缓解措施不是从结构上解决，而是两层工程手段：

1. 用更强的门控模型作对照（LSTM、GRU）
2. 训练时做梯度裁剪：

```python
clip_grad_norm_(model.parameters(), config.training.gradient_clip)
```

### 5.3.4 与前一个模型的对比

RNN 是链条起点，没有“前一个模型”。  
它存在的意义主要是：

- 作为最基础的序列 baseline；
- 让后续 LSTM、GRU、Bi-LSTM 的改进更容易解释。

### 5.3.5 工程实现

在项目里，RNN 对应：

```python
elif model_name == "rnn":
    self.rnn = nn.RNN(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        batch_first=True,
        nonlinearity="tanh",
    )
```

逐行解释：

- `input_size=input_size`
  - 这里是 4，对应 `[lat, lon, cog, sog]`
- `hidden_size=hidden_size`
  - 隐状态维度，当前主实验是 200
- `num_layers=num_layers`
  - 当前是一层
- `batch_first=True`
  - 输入张量组织为 `(batch, seq, feature)`
- `nonlinearity="tanh"`
  - 采用标准 tanh RNN 单元

### 5.3.6 超参数解释

当前配置里，RNN baseline 使用：

```yaml
hidden_size: 200
num_layers: 1
batch_size: 32
epochs: 300
learning_rate: 0.005
early_stopping_min_epochs: 100
```

其中：

- `hidden_size=200`
  - 决定隐藏状态容量
- `num_layers=1`
  - 不叠太深，避免训练更不稳定
- `batch_size=32`
  - 后期为了稳定补跑 RNN，专门压小
- `min_epochs=100`
  - 因为 RNN 有些 fold 仍会在较晚轮次才稳定

### 5.3.7 为什么选它

答辩时可以这样说：

> RNN 不是为了追求最佳效果，而是作为最基础的序列模型基线。只有把它放进去，后面 LSTM、GRU、Bi-LSTM 的收益才有清楚参照。

## 5.4 LSTM

### 5.4.1 直觉理解

LSTM 可以理解成“带门控的 RNN”。  
它不是把所有历史都硬塞进一个隐藏状态，而是给自己增加了几个开关：

- 哪些旧信息该保留
- 哪些新信息该写入
- 当前该输出多少

因此它比普通 RNN 更擅长保留长期依赖。

### 5.4.2 前向传播公式

LSTM 的标准形式为：

\[
\mathbf{f}_t = \sigma(\mathbf{W}_f[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_f)
\]

\[
\mathbf{i}_t = \sigma(\mathbf{W}_i[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_i)
\]

\[
\tilde{\mathbf{c}}_t = \tanh(\mathbf{W}_c[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_c)
\]

\[
\mathbf{c}_t = \mathbf{f}_t \odot \mathbf{c}_{t-1} + \mathbf{i}_t \odot \tilde{\mathbf{c}}_t
\]

\[
\mathbf{o}_t = \sigma(\mathbf{W}_o[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_o)
\]

\[
\mathbf{h}_t = \mathbf{o}_t \odot \tanh(\mathbf{c}_t)
\]

其中：

- \(\mathbf{f}_t\)：遗忘门
- \(\mathbf{i}_t\)：输入门
- \(\mathbf{o}_t\)：输出门
- \(\mathbf{c}_t\)：细胞状态

### 5.4.3 梯度与训练

LSTM 相比 RNN 的核心优势在于：

- 它引入了更稳定的 cell state 路径；
- 梯度不再只能通过单一 `tanh` 递推传播。

因此它在长序列上比普通 RNN 更稳。

### 5.4.4 相比 RNN 改进了什么

改进：

- 对长期依赖更稳定
- 梯度消失问题显著缓解

代价：

- 参数更多
- 计算更重

### 5.4.5 工程实现

```python
if model_name in {"lstm", "bilstm"}:
    self.rnn = nn.LSTM(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        batch_first=True,
        bidirectional=bidirectional,
    )
```

对于 `lstm`：

- `bidirectional=False`
- 输出维度就是 `hidden_size`

然后统一接：

```python
self.head = nn.Linear(output_size, input_size)
```

也就是把 LSTM 的 hidden representation 直接映射回 4 维预测输出。

### 5.4.6 超参数

当前 grouped/global 主实验里，LSTM 使用：

```yaml
hidden_size: 200
num_layers: 1
batch_size: 96
epochs: 300
learning_rate: 0.005
learning_rate_after_epoch: 120
learning_rate_decay: 0.2
folds: 5
early_stopping_enabled: true
early_stopping_patience: 20
early_stopping_min_epochs: 120
```

这套参数的逻辑是：

- 不叠太深，避免把容量增加解释成纯粹堆参数；
- 用 200 维隐藏层保证表达能力；
- 用 early stopping 把不同月份的最佳停止点交给验证集决定。

### 5.4.7 为什么选它

答辩表述可以是：

> LSTM 是 AIS 轨迹预测里最常见、最稳妥的门控循环模型之一，因此它在本项目里承担了基础强基线的角色，也是 grouped 与 global 对照里最重要的参考模型。

## 5.5 GRU

### 5.5.1 直觉理解

GRU 可以理解成 LSTM 的更紧凑版本。  
它保留了“门控”思想，但把结构简化了。

### 5.5.2 前向传播公式

\[
\mathbf{z}_t = \sigma(\mathbf{W}_z[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_z)
\]

\[
\mathbf{r}_t = \sigma(\mathbf{W}_r[\mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_r)
\]

\[
\tilde{\mathbf{h}}_t = \tanh(\mathbf{W}_h[\mathbf{r}_t \odot \mathbf{h}_{t-1},\mathbf{x}_t]+\mathbf{b}_h)
\]

\[
\mathbf{h}_t = (1-\mathbf{z}_t)\odot \mathbf{h}_{t-1} + \mathbf{z}_t \odot \tilde{\mathbf{h}}_t
\]

其中：

- \(\mathbf{z}_t\)：更新门
- \(\mathbf{r}_t\)：重置门

### 5.5.3 梯度与训练

GRU 通过门控机制缓解了 RNN 的梯度问题，但结构比 LSTM 更紧凑。  
因此它经常被视作：

- 比 RNN 强
- 比 LSTM 稍轻

的一种折中方案。

### 5.5.4 相比 LSTM 改进了什么

改进：

- 参数更少
- 结构更紧凑

代价：

- 表达机制不如 LSTM 丰富

在本项目里，它最终表现也确实处于中间态。

### 5.5.5 工程实现

```python
elif model_name == "gru":
    self.rnn = nn.GRU(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        batch_first=True,
    )
```

这里没有 cell state，只返回 GRU hidden state。

### 5.5.6 超参数

GRU baseline 配置里：

```yaml
batch_size: 32
early_stopping_min_epochs: 60
output_namespace: gru_baseline
online_models: []
global_baseline_enabled: true
global_baseline_models:
  - gru
```

这里值得注意的不是“GRU 用了什么网络结构”，而是它在工程上被当作单独补跑 baseline：

- 单独 YAML；
- 关闭 online；
- 用 namespaced 输出；
- 后期再合并。

### 5.5.7 为什么选它

答辩表述：

> GRU 代表一种比 LSTM 更紧凑的门控循环模型。把它纳入比较，可以观察 grouped 的收益是否随着模型复杂度变化而变化，而不是只看 LSTM 和 Bi-LSTM 两端。

## 5.6 Bi-LSTM

### 5.6.1 直觉理解

Bi-LSTM 就是双向 LSTM。  
对于一个输入序列，它同时从：

- 前往后
- 后往前

两边编码，再把信息拼起来。

在本项目的 one-step offline 设置下，它的优势在于：

> 对整个序列的上下文表达更充分。

### 5.6.2 前向传播

双向 LSTM 可以写成：

\[
\overrightarrow{\mathbf{h}}_t = \mathrm{LSTM}_f(\mathbf{x}_t, \overrightarrow{\mathbf{h}}_{t-1})
\]

\[
\overleftarrow{\mathbf{h}}_t = \mathrm{LSTM}_b(\mathbf{x}_t, \overleftarrow{\mathbf{h}}_{t+1})
\]

\[
\mathbf{h}_t = [\overrightarrow{\mathbf{h}}_t ; \overleftarrow{\mathbf{h}}_t]
\]

然后再映射到输出：

\[
\hat{\mathbf{y}}_t = \mathbf{W}\mathbf{h}_t + \mathbf{b}
\]

### 5.6.3 梯度与训练

Bi-LSTM 并不是从根本上“比 LSTM 更抗梯度问题”，而是：

- 两个方向都能表达上下文；
- 输出层拿到的信息更完整。

这在 grouped 的更纯场景里尤其容易发挥优势。

### 5.6.4 相比 GRU / LSTM 改进了什么

改进：

- 上下文更充分
- 对序列形态的表达更强

代价：

- 参数更多
- 训练更重
- 不适合作为严格因果在线模型主角

### 5.6.5 工程实现

```python
bidirectional = model_name == "bilstm"
...
self.rnn = nn.LSTM(
    input_size=input_size,
    hidden_size=hidden_size,
    num_layers=num_layers,
    batch_first=True,
    bidirectional=bidirectional,
)
output_size = hidden_size * (2 if bidirectional else 1)
self.head = nn.Linear(output_size, input_size)
```

关键点是：

- `bidirectional=True`
- 输出维度翻倍，所以线性头也要改成 `2 * hidden_size -> 4`

### 5.6.6 超参数

Bi-LSTM 沿用 grouped 主配置：

- `hidden_size=200`
- `num_layers=1`
- `batch_size=96`
- `early_stopping_min_epochs=120`

这保证了 Bi-LSTM 和 LSTM 在比较时主要差在“双向性”，而不是大量额外改动。

### 5.6.7 为什么选它

答辩时最标准的说法是：

> Bi-LSTM 是本项目的主模型，因为它在当前 one-step offline 设定下能够更充分利用序列上下文，而且全年稳定月份结果表明 grouped 对 Bi-LSTM 的收益最稳定，它也是整体误差最低的模型。

## 5.7 统一训练目标

所有模型的训练目标都是 masked MSE：

\[
\mathcal{L}
=
\frac{\sum_{b,t} m_{b,t}\cdot \frac{1}{4}\lVert \hat{\mathbf{y}}_{b,t}-\mathbf{y}_{b,t}\rVert_2^2}
{\sum_{b,t} m_{b,t}}
\]

代码：

```python
def _masked_mse(predictions, targets, mask):
    per_step = ((predictions - targets) ** 2).mean(dim=-1)
    return (per_step * mask).sum() / mask.sum().clamp_min(1.0)
```

这里 `mask` 的作用是处理不同序列长度 padding 造成的无效时间步。

## 本章核心记忆点

1. 四个模型共享统一工程壳：循环层提特征，线性头回归四维输出。
2. RNN 是最基础 baseline；LSTM 通过门控缓解梯度问题；GRU 是紧凑折中；Bi-LSTM 上下文最强。
3. 本项目训练的不是“单个终点预测”，而是逐时间步的一步 ahead 预测。
4. masked MSE 是统一损失，因为序列长度不一致。
5. Bi-LSTM 之所以是主模型，不是因为它名字高级，而是因为它在 grouped 下的全年稳定收益最清楚。

---

# 第六章：训练策略与实验设计精讲

## 6.1 grouped 与 `global_selected` 到底在比什么

本项目最重要的实验设计不是“四模型谁好”，而是：

> 在同一批已选轨迹上，分组训练与不分组训练相比，是否能稳定改善预测。

这里 grouped 与 `global_selected` 的区别不是数据量差异，而是训练组织方式差异。

### grouped

- `group_a`
- `group_b`
- `group_c`

分别训练。

### `global_selected`

- 把三组合并去重后
- 训练一个 `global` 模型

这就是为什么它叫 fair baseline。

## 6.2 训练数据是怎样组织成 batch 的

看 `_collate_sequences`：

```python
lengths = torch.tensor([len(item) - 1 for item in batch], dtype=torch.long)
max_len = int(lengths.max().item())
inputs = torch.zeros((len(batch), max_len, 4), dtype=torch.float32)
targets = torch.zeros((len(batch), max_len, 4), dtype=torch.float32)
mask = torch.zeros((len(batch), max_len), dtype=torch.float32)
for row, sequence in enumerate(batch):
    input_seq = sequence[:-1]
    target_seq = sequence[1:]
    seq_len = len(input_seq)
    inputs[row, :seq_len] = torch.from_numpy(input_seq.astype(np.float32))
    targets[row, :seq_len] = torch.from_numpy(target_seq.astype(np.float32))
    mask[row, :seq_len] = 1.0
```

它做的事是：

- 每条轨迹序列去掉最后一步作为输入；
- 向后平移一位作为目标；
- 不同长度的序列用 0 padding；
- 用 `mask` 标记真实有效步长。

所以模型学到的是：

\[
[\mathbf{x}_1,\dots,\mathbf{x}_{T-1}] \rightarrow [\mathbf{x}_2,\dots,\mathbf{x}_T]
\]

## 6.3 损失函数为什么选 masked MSE

本任务是四维连续量回归，所以最自然的损失是均方误差。  
但由于序列长度不一，必须用 mask 去掉 padding 区域。

因此选择 masked MSE 是合乎任务结构的。

它的好处：

- 直接对应连续值回归；
- 实现简单；
- 训练稳定。

它的局限：

- 并不直接对地理距离优化；
- 对 `lat/lon/COG/SOG` 四个维度默认等权。

后续评估用多指标就是为了弥补这一点。

## 6.4 优化器：为什么用 Adam

训练代码：

```python
optimizer = torch.optim.Adam(
    model.parameters(),
    lr=config.training.learning_rate,
    betas=(config.training.adam_beta1, config.training.adam_beta2),
    eps=config.training.adam_eps,
    weight_decay=config.training.weight_decay,
)
```

当前主配置：

- `learning_rate: 0.005`
- `adam_beta1: 0.9`
- `adam_beta2: 0.999`
- `adam_eps: 1e-8`
- `weight_decay: 0.0`

为什么选 Adam，而不是 SGD？

- SGD 对学习率更敏感；
- 序列模型训练更容易不稳定；
- Adam 在这种中等规模回归问题里通常更容易收敛。

项目没有刻意做 optimizer ablation，因为它的研究重点不在优化器选择，而在 grouped/global 与模型关系。

## 6.5 学习率策略

代码：

```python
if epoch == config.training.learning_rate_after_epoch:
    for group in optimizer.param_groups:
        group["lr"] *= config.training.learning_rate_decay
```

主配置：

- `learning_rate_after_epoch: 120`
- `learning_rate_decay: 0.2`

含义是：

- 在训练到第 120 轮时，把学习率乘以 0.2

它不是复杂 scheduler，而是一个一次性衰减点。

这种设计的好处是：

- 简单；
- 可解释；
- 配合 early stopping 就足够。

后面 GRU/RNN baseline 做了针对性调整：

- `GRU`: `min_epochs=60`, `learning_rate_after_epoch=60`
- `RNN`: `min_epochs=100`, `learning_rate_after_epoch=100`

这是根据日志观察到的最佳 epoch 大致分布后做的工程性优化。

## 6.6 早停机制

关键代码：

```python
if val_loss < best_val_loss - config.training.early_stopping_min_delta:
    best_val_loss = val_loss
    best_epoch = epoch
    best_state = {name: tensor.detach().cpu().clone() for name, tensor in model.state_dict().items()}
    epochs_without_improvement = 0
else:
    epochs_without_improvement += 1

if (
    config.training.early_stopping_enabled
    and epoch >= config.training.early_stopping_min_epochs
    and epochs_without_improvement >= config.training.early_stopping_patience
):
    LOGGER.info(...)
    break
```

解释：

- 只有验证损失比当前最优还低至少 `min_delta`，才算真正进步；
- 否则记一次“无提升”；
- 达到最小训练轮数后，如果连续 `patience` 次无提升，就提前停止；
- 最终恢复到 best epoch 的参数，而不是最后一轮参数。

主配置：

- `early_stopping_enabled: true`
- `early_stopping_patience: 20`
- `early_stopping_min_delta: 1e-4`
- `early_stopping_min_epochs: 120`

这意味着：

- 不让模型太早停；
- 但也不强行跑满 300 轮。

## 6.7 K 折交叉验证为什么适合本项目

当前配置：

```yaml
folds: 5
```

5 折交叉验证适合这里，原因有三点：

1. 单个月、单个 group 的轨迹数量有限  
2. 不想浪费过多样本在固定验证集上  
3. 希望结果对样本划分更稳健

它的代价是训练成本更高，但这正是当前项目后期用批处理和命名空间输出去解决的问题。

## 6.8 `training_manifest.json` 的作用

这是项目里很容易被忽视、但非常关键的文件。

它记录：

- 哪个 group 有哪些 trajectory_id
- 哪个 model 训练了哪些 fold
- 每个 fold 的 `train_ids` / `val_ids`

评估阶段不是自己重新随机划 fold，而是读取这个 manifest，确保：

- 评估使用的折划分
- 与训练保存时完全一致。

没有它，后面多模型补跑和结果合并会非常混乱。

## 6.9 为什么后来必须引入 `output_namespace`

当项目只跑 `lstm/bilstm` 时，直接往 `training/` 根目录写还勉强可控。  
但后来要并行补 `GRU` 与 `RNN`，就会碰到一个问题：

- 两个终端可能同时写某个月的
  - `training_manifest.json`
  - `evaluation_summary.csv`
  - `trajectory_metrics.csv`

这会产生并发覆盖风险。

所以后期加入了：

```yaml
output_namespace: gru_baseline
```

和：

```yaml
output_namespace: rnn_baseline
```

让不同 baseline 先写到：

- `training/_namespaced/gru_baseline/`
- `training/_namespaced/rnn_baseline/`

最后再统一合并。

## 6.10 `merge_training_namespaces.py` 为什么存在

它的作用是把：

- 命名空间目录里的模型目录
- manifest
- trajectory metrics
- evaluation summary

重新合并回根目录 `training/`。

这一步不是“锦上添花”，而是为了保证：

- 并行补跑不污染原结果；
- 最终根目录汇总恢复成完整四模型版本。

## 6.11 Batch size 和轮次为什么这么设

主 grouped/global 配置：

- `batch_size: 96`
- `epochs: 300`

后补 `GRU/RNN` baseline：

- `batch_size: 32`

理由不是理论要求，而是工程现实：

- 机器资源上限；
- MPS 环境下稳定性；
- GRU/RNN 补跑时不希望因为 batch 太大中途出问题。

这类解释在答辩中完全成立，因为你是在讲**工程上可复现的配置选择**，不是做资源无约束的极限调参。

## 本章核心记忆点

1. grouped vs `global_selected` 的核心是控制变量，而不是简单比较两个训练名字。
2. 当前训练任务是逐时间步 next-step 预测，损失函数是 masked MSE。
3. 优化器用 Adam，学习率在指定 epoch 做一次衰减，并配合 early stopping。
4. 5 折交叉验证是当前主实验评估的真实口径。
5. `training_manifest.json`、`output_namespace`、`merge_training_namespaces.py` 是项目后期工程可信度的重要组成部分。

---

# 第七章：评估体系与结果解释精讲

## 7.1 评估阶段到底在做什么

`evaluate_models(config)` 的逻辑不是“再训练一次”，而是：

1. 读取 `training_manifest.json`
2. 按 manifest 确定每个 group / model / fold
3. 加载该 fold 的：
   - `model.pt`
   - `scaler.json`
   - `split.json`
4. 对 `val_ids` 中的每条轨迹做预测
5. 写出轨迹级结果 `trajectory_metrics.csv`
6. 再按 group / model / protocol 聚合成 `evaluation_summary.csv`

因此评估的可信性依赖训练阶段的持久化信息，而不是临时重现。

## 7.2 offline、online、rolling_online 的关系

当前项目代码支持三种评估协议：

- `offline`
- `online`
- `rolling_online`

但当前论文主线和全年稳定月份主实验主要使用：

- `offline`

原因很明确：

- grouped/global 四模型完整证据链，当前最稳定的是 offline 口径；
- `GRU/RNN` baseline 补跑时还专门关掉了 online；
- rolling 不是本轮论文主结论中心。

因此答辩中要清楚区分：

> 当前主结论是基于 one-step offline 评估得出的，不应把它说成多步部署效果。

## 7.3 每个指标的数学定义

### 7.3.1 Position RMSE

项目先用 haversine 计算每一步的球面距离误差，再做 RMSE。

若第 \(t\) 步的位置误差为 \(e_t^{pos}\)，则：

\[
RMSE_{pos} = \sqrt{\frac{1}{T}\sum_{t=1}^{T}(e_t^{pos})^2}
\]

它最直观，表示预测位置离真实位置平均相差多少米。

### 7.3.2 COG RMSE

航向误差不是简单减法，而要考虑角度周期性。  
项目用 `circular_angle_diff_deg` 处理后，再做：

\[
RMSE_{cog} = \sqrt{\frac{1}{T}\sum_{t=1}^{T}(e_t^{cog})^2}
\]

### 7.3.3 SOG RMSE

\[
RMSE_{sog} = \sqrt{\frac{1}{T}\sum_{t=1}^{T}(e_t^{sog})^2}
\]

它反映模型在速度预测上的偏差。

### 7.3.4 `normalized_rmse_mean`

项目里用 grouped 内 `lstm + offline` 作为各 group 的 baseline，然后定义：

\[
\text{normalized\_rmse\_mean}
=
\frac{1}{3}
\left(
\frac{RMSE_{pos}}{RMSE_{pos}^{baseline}}
+
\frac{RMSE_{cog}}{RMSE_{cog}^{baseline}}
+
\frac{RMSE_{sog}}{RMSE_{sog}^{baseline}}
\right)
\]

它的作用是把三种不同量纲的误差压成一个相对指标，方便综合比较。

## 7.4 为什么不用别的指标

项目没有把 MAE、MAPE、R² 等一股脑全上，是因为这里最关心的是：

- 位置偏差多大
- 航向偏差多大
- 航速偏差多大

RMSE 的优点是：

- 对大误差更敏感
- 与轨迹预测任务的风险关注点一致

缺点是：

- 会被极端样本拉高

这也是为什么项目后面还会用：

- `trajectory_metrics.csv`
- 箱线图
- 真实 vs 预测图

去看误差分布，而不是只盯均值。

## 7.5 grouped vs `global_selected` 的结论该怎么讲

当前论文主线口径采用稳定月份 `2024-03 ~ 2024-12`。  
在这一口径下，加权结果为：

### grouped 加权结果

| 模型 | 位置 RMSE (m) | COG RMSE (°) | SOG RMSE (kn) | 归一化均值 |
| --- | ---: | ---: | ---: | ---: |
| Bi-LSTM | 232.668 | 10.521 | 0.340 | 0.396 |
| GRU | 348.968 | 41.419 | 1.113 | 0.981 |
| LSTM | 381.365 | 41.352 | 1.089 | 1.000 |
| RNN | 445.694 | 42.609 | 1.202 | 1.103 |

### `global_selected` 加权结果

| 模型 | 位置 RMSE (m) | COG RMSE (°) | SOG RMSE (kn) | 归一化均值 |
| --- | ---: | ---: | ---: | ---: |
| Bi-LSTM | 248.595 | 10.438 | 0.345 | 0.423 |
| GRU | 354.786 | 41.077 | 1.149 | 1.017 |
| LSTM | 352.369 | 40.966 | 1.106 | 1.000 |
| RNN | 474.397 | 42.455 | 1.215 | 1.165 |

## 7.6 四模型横向比较的规范化结论

基于这些数字，最稳的讲法是：

1. **Bi-LSTM 是整体最优模型。**
2. **grouped 对 Bi-LSTM 的收益最稳定。**
3. **LSTM 更偏向 `global_selected`。**
4. **GRU 处于中间态。**
5. **RNN 最弱，但 grouped 更常优于 global。**

这五句话就是你后面“标准化结论页”的口头模板。

注意边界：

- 这不是说 grouped 对所有模型都更好；
- 也不是说 `global_selected` 没意义；
- 更不是说单个样本图能替代全年统计结果。

## 7.7 为什么这些结果有说服力

### 第一，跨月而不是只看单月

当前主结论不是来自一个月的偶然观察，而是来自稳定月份的跨月加权比较。

### 第二，grouped/global 对照是公平的

因为 `global_selected` 不是随便拿全月所有轨迹，而是和 grouped 使用同一批已选轨迹。

### 第三，四模型一起比较

如果只有 `LSTM` 和 `Bi-LSTM`，结论会偏窄。  
加上 `GRU` 和 `RNN` 后，才真正能看出 grouped 的收益是否与模型容量有关。

## 7.8 “真实 vs 预测”图怎么讲

项目后期额外生成了一批四模型定性图，目录在：

- `data/outputs/prediction_showcases_2024/`

它们分三类：

### 7.8.1 `overlay`

- 同一张图叠加真实轨迹和四模型预测轨迹
- 适合看整体偏离程度

### 7.8.2 `grid`

- 四宫格
- 每个模型单独与真实轨迹对比
- 适合看单模型细节

### 7.8.3 `position_error`

- 逐步位置误差曲线
- 适合看误差是前段就大，还是后段累计发散

## 7.9 为什么选 `2024-06` 与 `2024-05`

- `2024-06`
  - 是当前论文主个案月份
  - 方法链完整，适合做示范
- `2024-05`
  - grouped `Bi-LSTM` 优势明显
  - 适合补强“成功月份”证据

因此：

- `2024-06` 中位样本适合讲“典型”
- `2024-05` 高误差样本适合讲“困难轨迹下模型差异”

## 7.10 定性图与定量表如何互证

真实 vs 预测图不能替代年度总表，但它们能回答另一个问题：

> 数字差异在轨迹形状上到底长什么样？

例如：

- `2024-06` 中位样本中，`Bi-LSTM` 对弯折段贴合更好；
- `2024-05` 高误差样本中，`RNN` 容易明显发散。

这与年度结果“Bi-LSTM 最强、RNN 最弱”是方向一致的。  
但你必须注意：

- 图只能说明代表性样本现象；
- 统计总论仍然以月度汇总表为准。

## 7.11 图表体系本身在证明什么

### loss 总览图

证明：

- 模型有没有收敛
- 不同模型收敛节奏是否不同

### grouped vs global 年度图

证明：

- grouped/global 关系是否稳定

### boxplot

证明：

- 误差不是只看均值，还要看分布与离群程度

### cluster size 图

证明：

- 不同月份簇结构是否复杂
- grouped 样本池是否可能不均衡

### review 原始图

证明：

- 聚类不是黑箱；
- 分组不是拍脑袋。

## 本章核心记忆点

1. 当前主结论基于 one-step offline，而不是多步滚动部署评估。
2. 项目使用四类指标：Position RMSE、COG RMSE、SOG RMSE、`normalized_rmse_mean`。
3. 最终标准化结论是：`Bi-LSTM` 最优，grouped 对 `Bi-LSTM` 收益最稳定，`LSTM` 更偏向 `global_selected`，`GRU` 中间态，`RNN` 最弱。
4. `trajectory_metrics.csv` 给你统计分布，真实 vs 预测图给你直观证据，两者要一起讲。
5. 图表不能越级解释：代表样本图说明现象，年度汇总表负责给主结论。

---

# 第八章：代码结构、配置体系与工程实现全景讲解

## 8.1 顶层目录怎么理解

整个项目根目录可以按八层理解：

```text
test5/
├─ src/                         核心代码
├─ configs/                     配置层
├─ datasets/                    原始数据
├─ data/intermediate/           中间产物
├─ data/outputs/                最终输出、日志、图表、月度结果
├─ scripts/                     结果合并与图生成脚本
├─ tests/                       测试
├─ *.md / *.zip                 总报告、索引、论文辅助材料、归档包
```

如果老师问“你项目的代码主要在哪里”，最简洁的回答是：

> 核心实现集中在 `src/marinecadastre_ais_pipeline/`，配置在 `configs/`，结果和图表在 `data/outputs/`，后处理脚本在 `scripts/`。

## 8.2 主程序入口：`cli.py`

关键代码：

```python
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="marinecadastre-ais")
    parser.add_argument("--config", default="configs/lalb_jan2023.yaml")
    parser.add_argument("--verbose", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("prepare-raw")
    subparsers.add_parser("build-trajectories")
    subparsers.add_parser("cluster-trajectories")
    subparsers.add_parser("export-cluster-review")
    subparsers.add_parser("train-models")
    subparsers.add_parser("evaluate-models")
    return parser
```

这段代码定义了当前整个项目的六步命令接口。

再看调度：

```python
if args.command == "prepare-raw":
    prepare_raw_points(config)
elif args.command == "build-trajectories":
    build_trajectories(config)
elif args.command == "cluster-trajectories":
    cluster_trajectories(config)
elif args.command == "export-cluster-review":
    export_cluster_review(config)
elif args.command == "train-models":
    train_models(config)
elif args.command == "evaluate-models":
    evaluate_models(config)
```

这说明 CLI 并不复杂，它只是：

- 先读配置；
- 再根据子命令把任务分发给对应模块。

## 8.3 配置体系：`config.py`

`config.py` 不是简单读 YAML，而是把配置结构正式化成 dataclass。

主要包括：

- `BBoxConfig`
- `PathsConfig`
- `RuntimeConfig`
- `DateRangeConfig`
- `DataConfig`
- `TrajectoryConfig`
- `ClusteringConfig`
- `TrainingConfig`
- `EvaluationConfig`
- `ReviewConfig`
- `PipelineConfig`

这意味着项目配置不是随便读成字典，而是有明确字段结构的。

### 8.3.1 训练配置里最关键的字段

`TrainingConfig` 里最值得记住的是：

- `models`
- `online_models`
- `global_baseline_enabled`
- `global_baseline_name`
- `global_baseline_models`
- `skip_existing_folds`
- `output_namespace`
- `hidden_size`
- `batch_size`
- `epochs`
- `learning_rate`
- `learning_rate_after_epoch`
- `learning_rate_decay`
- `gradient_clip`
- `folds`
- `early_stopping_*`

这些字段基本把训练与补跑策略都控制住了。

## 8.4 核心源码文件各自负责什么

### `prepare.py`

负责点级清洗、过滤、按天落盘。

### `trajectories.py`

负责从过滤点构造轨迹样本，是数据工程中最关键的一层。

### `clustering.py`

负责：

- 候选对筛选
- LCSS 距离
- 相似度矩阵
- spectral clustering
- 参数搜索

### `review.py`

负责：

- `cluster_map.png`
- `representative_tracks.png`
- `cluster_summary.csv`
- `group_mapping.yaml`

### `models.py`

负责四模型统一定义。

### `training.py`

负责：

- 按组读取轨迹
- 自动加入 `global_selected`
- K 折训练
- scaler 保存
- history 保存
- manifest 合并

### `evaluation.py`

负责：

- 按 manifest 读取 fold 结果
- 生成 `trajectory_metrics.csv`
- 生成 `evaluation_summary.csv`
- 如需要，生成 rolling summary

### `common.py`

负责公共功能：

- logging
- 日期遍历
- 创建目录
- advisory lock
- JSON 原子写盘

## 8.5 `common.py` 为什么重要

它虽然不是“算法模块”，但对工程质量影响很大。

例如：

```python
@contextmanager
def advisory_lock(path: Path) -> Iterator[None]:
    ensure_dir(path.parent)
    with path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
```

以及：

```python
def write_json(path: Path, payload: object) -> None:
    ...
    with tempfile.NamedTemporaryFile(...) as handle:
        json.dump(serializable, handle, indent=2, ensure_ascii=False)
    os.replace(temp_path, path)
```

这类代码的作用不是学术，而是防止：

- 多进程写坏文件
- 中途覆盖造成半截 JSON

在你后面批量补跑 GRU/RNN 时，这种工程细节非常重要。

## 8.6 配置文件分层讲解

### 8.6.1 grouped 主实验配置

例如：

- `configs/lalb_2024_06.yaml`

它定义：

- 数据时间范围
- 数据清洗规则
- 聚类参数
- grouped 的模型集合
- 主训练参数

### 8.6.2 `global_selected` 配置

例如：

- `configs/lalb_2024_06_global.yaml`

相对 grouped 主配置的关键新增是：

```yaml
global_baseline_enabled: true
global_baseline_name: global
global_baseline_models:
  - lstm
  - bilstm
skip_existing_folds: true
```

### 8.6.3 `GRU` baseline 配置

例如：

- `configs/lalb_2024_06_gru_baseline.yaml`

关键点：

- 只训练 `gru`
- 关闭 online
- `batch_size=32`
- `min_epochs=60`
- `output_namespace=gru_baseline`

### 8.6.4 `RNN` baseline 配置

例如：

- `configs/lalb_2024_06_rnn_baseline.yaml`

关键点：

- 只训练 `rnn`
- 关闭 online
- `batch_size=32`
- `min_epochs=100`
- `output_namespace=rnn_baseline`

## 8.7 `scripts/` 目录不是边角料

当前项目里后期非常关键的脚本至少有两个：

### `merge_training_namespaces.py`

负责把并行补跑的 namespaced 结果合回根目录。

### `generate_prediction_showcases.py`

负责从已保存模型反推代表轨迹的四模型“真实 vs 预测”图。

这说明项目并不是只到 CSV 为止，而是有一整套后处理和论文可视化脚本。

## 8.8 `data/outputs/` 是项目结果的真正主仓库

单个月目录结构大致是：

```text
data/outputs/lalb_2024_xx/
├─ clustering/
├─ review/
└─ training/
```

其中：

- `clustering/`
  - 参数与聚类元数据
- `review/`
  - 图和分组模板
- `training/`
  - 模型权重、history、summary、metrics

如果你要快速讲“项目真正产出了什么”，最该讲的就是这层。

## 8.9 `*.md` 总报告在项目里承担什么角色

这个项目很特别的一点是，不只有代码和数据，还有一套元文档体系。

### `project_structure.md`

负责把目录和产物地图讲清楚。

### `IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md`

负责把整个过程演化讲清楚。

### `IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`

负责 grouped vs `global_selected` 的最终对照结果。

### `IMPORTANT_DEFENSE_MASTER_RECORD_FULL_PROJECT_GUIDE_2026-04-10.md`

负责答辩主线、常见问答和标准口径。

### `PROJECT_IMAGE_INVENTORY_2026-04-10.md`

负责项目图片清单。

### `PROJECT_IMAGE_THESIS_PLACEMENT_GUIDE_2026-04-10.md`

负责图片在论文中的放置建议。

这些文档并不是“额外材料”，而是项目完整性的证据。

## 8.10 打包归档为什么也应该记住

后期项目生成过多种 zip：

- 轻量代码+结果包
- rich 包
- review 图片补充包
- 全图打包
- Aberdeen 论文套件
- SCNU 兼容论文套件

这说明你最后不只完成了实验，还完成了：

- 归档
- 对外移交
- 论文套件化

这在工程答辩里是加分项。

## 8.11 第三方库的作用

### PyTorch

负责：

- 四模型定义
- 训练
- 推理

### scikit-learn

负责：

- `KFold`
- `KMeans`
- `silhouette_score`

### numpy / pandas / scipy

负责：

- 数值运算
- DataFrame 处理
- 插值
- 线性代数
- 稀疏矩阵与特征分解

### pyproj / 自定义 geo 模块

负责：

- 经纬度到投影坐标转换
- haversine 距离
- 航向角差

### joblib

负责：

- 聚类相似度对的并行计算

### matplotlib

负责：

- review 图
- 论文图
- 真实 vs 预测图

## 本章核心记忆点

1. `src/` 是核心实现，`configs/` 控制实验，`data/outputs/` 保存真正结果，`scripts/` 负责后处理和图表。
2. `cli.py` 只是入口分发器，真正逻辑在 prepare、trajectories、clustering、review、training、evaluation。
3. `config.py` 把 YAML 正式结构化；`common.py` 则保证工程写盘和并发安全。
4. `training_manifest.json`、`trajectory_metrics.csv`、`evaluation_summary.csv` 是训练与评估链的关键接口文件。
5. 项目里的总报告、图像清单、论文套件和归档包也是项目的一部分，不只是附属文件。

---

# 附录 A：完整命令链与运行阶段纪要

## A.1 主实验阶段的命令模式

### grouped 主实验

模式是：

```bash
python -m marinecadastre_ais_pipeline.cli --config <month_yaml> --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config <month_yaml> --verbose evaluate-models
```

### `global_selected` 补跑

模式是：

```bash
python -m marinecadastre_ais_pipeline.cli --config <month_global_yaml> --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config <month_global_yaml> --verbose evaluate-models
```

### 1/2 月 prepare → review

模式是：

```bash
prepare-raw
build-trajectories
cluster-trajectories
export-cluster-review
```

### GRU / RNN baseline 补跑

模式是：

```bash
python -m marinecadastre_ais_pipeline.cli --config <month_gru_yaml> --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config <month_gru_yaml> --verbose evaluate-models
```

和：

```bash
python -m marinecadastre_ais_pipeline.cli --config <month_rnn_yaml> --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config <month_rnn_yaml> --verbose evaluate-models
```

### namespaced 合并

```bash
python scripts/merge_training_namespaces.py --root /Volumes/毕设实验/test5 --months 01 02 ... 12 --namespaces gru_baseline rnn_baseline
```

### 论文图生成

```bash
python scripts/generate_2024_paper_figures.py
python scripts/generate_prediction_showcases.py
```

## A.2 为什么这些命令要按阶段分开

- prepare 和 trajectory 是数据工程层；
- clustering 和 review 是模式识别层；
- training 和 evaluation 是预测层；
- merge 和 generate figures 是产物整理层；
- thesis compile 是论文表达层。

答辩时如果老师问“代码怎么跑”，你最好按这个分层讲，而不是一口气背很长命令。

---

# 附录 B：输出文件全景索引

## B.1 review 层

- `cluster_map.png`
- `representative_tracks.png`
- `cluster_summary.csv`
- `group_mapping.yaml`

## B.2 training 层

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`
- `group_a/.../history.csv`
- `group_b/.../history.csv`
- `group_c/.../history.csv`
- `global/.../history.csv`

## B.3 paper figure 层

- `data/outputs/paper_figures_2024/history/`
- `data/outputs/paper_figures_2024/rmse/`
- `data/outputs/paper_figures_2024/trajectory_metrics/`
- `data/outputs/paper_figures_2024/cluster_sizes/`

## B.4 prediction showcase 层

- `overlay`
- `grid`
- `position_error`
- `selected_cases.csv`
- `README_prediction_showcases.md`

---

# 附录 C：项目图像与答辩图册说明

## C.1 原生图

- `cluster_map.png`
- `representative_tracks.png`

## C.2 论文图

- loss 总览图
- grouped/global RMSE 图
- 箱线图
- cluster size 图

## C.3 真实 vs 预测图

- `2024-06` 低/中/高难度样本
- `2024-05` 低/中/高难度样本

## C.4 图像清单与放置指南

项目内已有：

- `PROJECT_IMAGE_INVENTORY_2026-04-10.md`
- `PROJECT_IMAGE_THESIS_PLACEMENT_GUIDE_2026-04-10.md`

如果你答辩前需要快速挑图，这两份文档就是目录。

---

# 附录 D：论文套件演化与格式迁移

## D.1 Aberdeen 套件阶段

项目先形成了 Aberdeen 风格的中英双语论文套件，并逐步插入：

- grouped/global 图
- 四模型结果
- 真实 vs 预测图

## D.2 SCNU 兼容套件阶段

后来为了适配华南师范大学风格，又做了 SCNU 兼容套件，并对封面版式做了重写。

这件事本身不改变研究结论，但说明项目已经从“做实验”推进到“整理成可提交论文”的阶段。

---

# 附录 E：术语、符号与配置字段速查表

## E.1 术语

- AIS：Automatic Identification System
- LCSS：Longest Common Subsequence
- spectral clustering：谱聚类
- grouped：按 `group_a/group_b/group_c` 分组训练
- `global_selected`：三组已选轨迹并集上的公平 global 基线
- RMSE：均方根误差
- COG：Course Over Ground
- SOG：Speed Over Ground

## E.2 关键配置字段

- `batch_size`
- `epochs`
- `learning_rate`
- `learning_rate_after_epoch`
- `learning_rate_decay`
- `gradient_clip`
- `folds`
- `early_stopping_patience`
- `early_stopping_min_epochs`
- `output_namespace`
- `skip_existing_folds`

## E.3 关键结果文件

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`
- `history.csv`
- `cluster_map.png`
- `representative_tracks.png`

---

# 最后一句话：你现在应该怎样概括整个项目

如果导师或评委只给你一分钟，你可以这样说：

> 本项目围绕 LA/LB 港区 AIS 轨迹预测问题，先对原始点数据做清洗和轨迹重构，再基于 LCSS 构建相似图并用 spectral clustering 识别轨迹模式，通过 `group_mapping.yaml` 形成 grouped 训练任务，并以 `global_selected` 作为公平基线，对 `RNN`、`LSTM`、`GRU`、`Bi-LSTM` 四类模型进行了跨月比较。结果表明，在稳定月份上 `Bi-LSTM` 是整体最优模型，且 grouped 对 `Bi-LSTM` 的收益最稳定；`LSTM` 更偏向 `global_selected`；`GRU` 处于中间态；`RNN` 最弱但 grouped 更常占优。整个项目不仅完成了模型比较，还形成了从数据处理、聚类 review、训练评估到图表和论文套件的完整工程链路。 
