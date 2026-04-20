# 论文与项目答辩知识点总清单

适用对象：`Improving Ship Trajectory Prediction for Marine Traffic Optimization via AIS Trajectory Clustering and Grouped Sequence Modelling`

适用时间口径：
- 论文正文与提交 PDF：`/Users/macos/Downloads/最终/终稿 (23).pdf`
- 项目源码与实验产物：`/Volumes/毕设实验/test5`
- 项目内补充结果报告：`IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`

这份材料的目标不是“复述论文”，而是帮助你在答辩时做到三件事：
- 能讲清楚论文主线
- 能讲清楚项目实现
- 能应对老师追问

## 1. 先背熟的核心口径

### 1.1 一句话版本

这篇论文研究的是：在 LA/LB 港口近海 AIS 数据上，先用 `LCSS + 谱聚类` 识别航迹模式，再按航行方向分组训练序列模型，是否比在同一批样本上直接训练一个不分组的全局模型更好。

### 1.2 一分钟版本

我基于 `2024` 年 `MarineCadastre/NOAA` 的 `San Pedro Bay (LA/LB)` AIS 数据，完成了从原始日级 AIS 压缩包读取、点级清洗、轨迹重建、轨迹相似度计算、谱聚类、人工审核分组、再到 `RNN/LSTM/GRU/Bi-LSTM` 四类模型训练与评估的完整流水线。论文最核心的问题不是“哪个模型最好”，而是“在完全相同的已选主簇轨迹样本池上，按方向分组训练是否优于不分组混合训练”。结论不是统一的：`Bi-LSTM` 最稳定地受益于 grouped training，`RNN` 也偏向 grouped，`GRU` 介于中间，而 `LSTM` 往往更适合 global_selected。

### 1.3 三分钟版本

本研究的关键创新有三个。第一，我不是直接把港区所有轨迹混在一起训练，而是先用 `LCSS` 构建轨迹相似图，再用谱聚类识别重复出现的交通流模式，并把主流模式合并成 `group_a/group_b/group_c` 三个方向组。第二，我设计了一个公平对照 `global_selected`：它不是“所有轨迹上的全局模型”，而是把三个组中被选中的轨迹做去重并集，然后训练一个单一全局模型。这样 grouped 和 global 的唯一区别就是“是否按组拆分训练”，样本池完全一致。第三，我不是只比一个模型或一个月份，而是跨 `2024` 全年、跨 `RNN/LSTM/GRU/Bi-LSTM` 四个模型系统比较 grouped/global 的效果，因此最终得到的不是简单的“分组一定更好”，而是“分组收益具有明显模型依赖性”。

## 2. 论文到底在回答什么问题

### 2.1 研究问题

核心研究问题是：

在繁忙港区的 AIS 航迹预测任务中，如果先识别轨迹模式并按方向分组，再在每个组内分别训练序列模型，是否会比在同一批已选轨迹上直接训练一个不分组模型更有效？

### 2.2 论文不是在回答什么

答辩时一定要避免把研究问题说偏。

它不是：
- 实时船舶跟踪系统部署论文
- 数字孪生港口平台论文
- “聚类一定让所有模型都变强”的论文
- “全量所有有效轨迹上的全局模型 vs 分组模型”论文

尤其要强调：

`global_selected` 不是 `global_all_data`，也不是 `global_all_non_outlier`。它只是在 `group_a/group_b/group_c` 已选轨迹的去重并集上训练的公平基线。

## 3. 背景、意义、研究空白

### 3.1 为什么做 AIS 轨迹预测

船舶短时轨迹预测直接关系到：
- 航运交通安全
- 港口调度与 VTS 决策
- 碰撞风险预警
- 拥堵分析与资源优化

AIS 的优势在于：
- 公开可得
- 规模大
- 时空连续
- 包含位置、航向、航速等运动学信息

### 3.2 为什么选 San Pedro Bay / LA-LB

LA/LB 港区是典型高密度复杂港区：
- 有明显的进港、出港、锚地等待、近岸机动等多种模式
- 轨迹异质性强
- 很适合验证“混合训练是否会引入模式冲突”

### 3.3 文献空白

根据论文第 1 章，空白主要有四类：
- 很多 AIS 预测工作默认把所有轨迹混在一起做 global training，忽视港区交通流的空间异质性
- 少数 cluster-then-predict 工作对照不够公平，global baseline 往往和 grouped 使用的样本池不同
- 现有工作经常只比较一个模型、一个数据集、一个时间段，缺少跨模型和跨月份比较
- 聚类方法上，很多工作偏向 DBSCAN 系列，而基于 `LCSS similarity graph + spectral clustering` 的全年月度实验并不多

### 3.4 论文想填补什么空白

论文试图填补的是：
- 用公平样本池做 grouped vs global 单因素比较
- 在全年 12 个月上系统比较 grouped 效果是否稳定
- 比较 grouped 对不同序列模型是否有不同影响

## 4. 研究对象、数据源、实验范围

### 4.1 数据源

数据源是：
- `MarineCadastre/NOAA 2024 AIS`

### 4.2 研究范围

研究范围是：
- 时间范围：`2024-01-01` 到 `2024-12-31`
- 空间范围：`San Pedro Bay (LA/LB), California`
- 空间边界框：`lat 33.60~33.95`, `lon -118.40~-118.00`

### 4.3 数据筛选对象

保留的是：
- `Class A` transceivers
- 船型白名单 `60~89`
- 重点对应 `cargo/tanker` 范围

### 4.4 为什么这样筛选

答辩时可以这样解释：
- `Class A` 信息更完整、上报更规范，适合做严肃建模
- 货船和油轮是港区主要规则性交通流，更符合研究“重复交通模式”的目标
- 缩小对象有助于减少异质性，提升研究问题的可解释性

## 5. 整个项目的技术路线

项目流水线固定为六步，对应 `src/marinecadastre_ais_pipeline/cli.py` 中的六个命令：

1. `prepare-raw`
2. `build-trajectories`
3. `cluster-trajectories`
4. `export-cluster-review`
5. `train-models`
6. `evaluate-models`

这条路线非常适合答辩表述，因为它天然对应方法章节。

## 6. 第 1 章需要掌握的知识点

### 6.1 研究目标

目标不是单纯追求最低误差，而是构建一个：
- 从原始 AIS 到预测结果的完整框架
- 能公平比较 grouped 与 global 的实验协议
- 能解释 grouped 效果为何随模型变化的研究体系

### 6.2 研究内容

论文第 1 章给出的五项内容要能说出来：
- 点级清洗与轨迹重建
- LCSS + 谱聚类识别模式
- 四个序列模型的 grouped 训练
- global_selected 公平基线设计
- 2024 全年跨月比较与解释

### 6.3 创新点

创新点建议按“三层创新”说：
- 方法层：`LCSS similarity graph + spectral clustering + directional grouping`
- 实验设计层：`global_selected` 公平基线
- 结论层：grouped 收益不是统一存在，而是明显依赖模型结构

## 7. 第 2 章理论基础要掌握的知识点

### 7.1 AIS 基础

至少要会解释：
- AIS 是什么：船舶自动识别系统
- 论文里用到的关键字段：`MMSI`, `BaseDateTime`, `LAT`, `LON`, `SOG`, `COG`, `VesselType`, `TransceiverClass`
- `LAT/LON` 对应位置
- `SOG` 是对地航速
- `COG` 是对地航向

### 7.2 航迹数据的时空特性

要能说出：
- 轨迹是时序数据，不是独立点
- 轨迹长度不等
- 采样不均匀
- 港区轨迹模式高度异质
- 存在缺失、重复、异常值、时间间隔不均等问题

### 7.3 轨迹表示

本项目最终的轨迹表示是四维序列：
- `latitude`
- `longitude`
- `COG`
- `SOG`

即每一步状态为：

`x_t = [lat_t, lon_t, cog_t, sog_t]`

### 7.4 为什么用 LCSS 而不是 DTW

这类问题很可能被问到。

可以这样回答：
- `DTW` 更强调整体对齐，但对局部异常和长度差异较敏感
- `LCSS` 允许在一定空间容忍 `epsilon` 和时间容忍 `delta` 下寻找“公共子序列”
- 对缺失点、局部噪声、长度不等的真实船舶轨迹更鲁棒
- 港区真实轨迹常常不完全同步，`LCSS` 更适合这类“相似但不严格对齐”的运动模式

### 7.5 本文的 LCSS 形式

论文和代码中的关键点：
- 在投影坐标系中计算空间距离，而不是直接用经纬度差
- `epsilon = 500 m`
- `delta = 60 steps`
- 距离定义：`distance = 1 - LCSS_length / min(len(a), len(b))`

### 7.6 为什么要先投影到 UTM

项目使用：
- `EPSG:32611`

理由：
- 经纬度不是米制空间，不能直接用于米级阈值比较
- `LCSS epsilon = 500m`、网格大小 `2000m` 等参数都需要米制坐标
- UTM 更适合局部区域距离计算

### 7.7 谱聚类原理

你至少要会说出：
- 先构造相似矩阵 `S`
- 在阈值 `0.7` 上做二值化，得到图结构
- 求连通分量，保留大小不少于 `5` 的核心连通分量
- 核心连通分量数量决定 `k`
- 对核心子图做标准化拉普拉斯矩阵分解
- 取最小的 `k` 个特征向量
- 行归一化后再用 `KMeans` 做最终标签划分

### 7.8 为什么选择谱聚类

理由可以说成：
- 能处理非凸形状簇
- 基于图结构，更适合轨迹相似图
- 比直接在原始特征空间做 KMeans 更适合曲线型轨迹模式

### 7.9 RNN / LSTM / GRU / Bi-LSTM 的区别

必须能讲清楚：

`RNN`
- 结构最简单
- 无门控
- 容易受模式冲突和长期依赖问题影响

`LSTM`
- 有输入门、遗忘门、输出门和细胞状态
- 能更好保留长期依赖
- 表达能力比 RNN 更强

`GRU`
- 结构比 LSTM 简化
- 用更新门和重置门代替更复杂的门控
- 参数更少、训练更快

`Bi-LSTM`
- 双向读取序列
- 同时利用前向和后向上下文
- 论文里总体效果最好

### 7.10 grouped modelling 的理论意义

grouped training 的核心假设是：
- 不同航行方向、不同交通流的轨迹规律并不相同
- 如果把它们混在一起，模型会遇到 mode conflict
- 先把模式相近的轨迹分开，模型能学到更纯净的运动规律

### 7.11 global_selected 的理论意义

它的作用是隔离变量。

因为：
- grouped 和 global 使用完全相同的已选轨迹样本池
- 唯一区别只是“是否分组训练”
- 这样 grouped/global 比较才有因果解释力

### 7.12 评价指标

要会解释以下指标：

`position_rmse_m`
- 用 `haversine_distance_m` 计算预测点和真实点之间的大圆距离
- 再对每条轨迹上的误差序列做 RMSE

`cog_rmse_deg`
- 不是简单角度差
- 使用环状角度差：`min(|a-b|, 360-|a-b|)`

`sog_rmse_knots`
- 预测航速与真实航速的 RMSE

`normalized_rmse_mean`
- 在同一个 group 内，以 `offline LSTM` 为基准做归一化
- 用于把位置、航向、航速三个量纲不同的误差合成一个相对指标

## 8. 第 3 章数据预处理要掌握的知识点

### 8.1 原始数据清洗规则

`prepare.py` 中的核心清洗规则：
- 强制数值化 `MMSI/LAT/LON/SOG/COG/Heading/VesselType`
- `BaseDateTime` 转 UTC 时间
- 删除关键字段缺失行
- 按 bounding box 过滤
- 只保留 `TransceiverClass == A`
- 尝试用 `lookup` 填补空船型
- 删除仍为空船型的数据
- 删除无效船型，要求 `1 <= VesselType <= 1024`
- 船型必须在白名单中
- 删除 `SOG < 0`
- 将 `COG == 360.0` 视为哨兵值并转成缺失

### 8.2 vessel type lookup 的作用

`lookup.py` 的作用是：
- 从外部 lookup 文件补全缺失的 `VesselType`
- 如果同一 `MMSI` 对应多个 `VesselType` 且频次并列，视为冲突，不自动填补

这说明你不是盲目填补，而是保留了保守策略。

### 8.3 时间分段规则

`trajectories.py` 里先按 `MMSI + 时间` 排序，然后：
- 如果相邻点时间差超过 `120` 秒，就切成不同片段

这个规则的意义是：
- 避免把中断很久的 AIS 点错误拼成一条连续轨迹

### 8.4 COG 缺失的特殊处理

这是很值得主动强调的实现亮点。

项目做了两层处理：
- 如果一个时间片段里 `COG` 缺失比例超过 `0.30`，整个片段丢弃
- 如果连续缺失超过 `10` 个点，会再次切段

### 8.5 为什么 COG 不能直接线性插值

因为角度有环绕问题。

例如：
- `359°` 和 `1°` 实际很接近
- 如果直接线性插值，可能错误经过 `180°`

所以项目做法是：
- 先转 `sin(COG)` 和 `cos(COG)`
- 对 `sin/cos` 做短缺口填补和三次样条插值
- 再用 `atan2` 还原角度

这是项目中非常值得拿出来说的一个“工程严谨性”细节。

### 8.6 插值与重采样

具体做法：
- 先按 `1` 秒间隔做三次样条插值
- 再按 `120` 秒做下采样

为什么这么做：
- 原始 AIS 时间并不均匀
- 统一步长后更适合序列建模
- 先高分辨率插值，再统一重采样，能得到更平滑、更规整的时序

### 8.7 最短长度约束

项目中有两个最短约束：
- `min_raw_points = 4`
- `min_downsampled_steps = 15`

含义是：
- 太短的原始轨迹不能可靠插值
- 太短的重采样序列没有足够上下文给模型学习

### 8.8 2024-06 的真实预处理数字

如果老师问“你到底处理了多少数据”，你可以回答：
- 2024 年 6 月原始读取总行数：`289,651,733`
- 经过边界框过滤后：`4,738,302`
- 经过 Class A 过滤后：`2,823,126`
- 经过船型和 lookup 处理后：`1,005,901`
- 最终写出的清洗点数：`1,005,901`
- 最终构成轨迹：`2,437` 条
- 涉及 `402` 个 MMSI

### 8.9 2024-06 轨迹构建阶段的真实数字

`trajectory_summary.json` 给出的关键数字：
- `time_segments = 578,405`
- 因 `COG` 缺失比例过高被丢弃：`6,552`
- 因原始片段过短被丢弃：`568,828`
- 因下采样后过短被丢弃：`624`
- 最终保留轨迹：`2,437`

这说明从点到轨迹的质量控制是严格的，而不是“尽量多保留”。

## 9. 第 4 章聚类与分组要掌握的知识点

### 9.1 为什么所有轨迹不能两两直接算 LCSS

因为复杂度太高。

论文明确指出：
- 全对全 LCSS 代价约为 `O(n^2 L^2)`

因此项目设计了候选对预筛选。

### 9.2 候选对预筛选规则

进入 LCSS 计算前，四个条件必须同时满足：
- 起点落在同一 `2000m` 网格或相邻网格
- 终点落在同一 `2000m` 网格或相邻网格
- 航向扇区一致或相邻，扇区数 `8`
- 长度比在 `[0.5, 2.0]` 之间

### 9.3 这样做的意义

好处是：
- 显著减少需要做 LCSS 的轨迹对数量
- 保留最可能相似的轨迹对
- 让全年月度聚类在工程上可运行

### 9.4 相似度如何从距离转换而来

代码里先计算 `LCSS distance`，再通过高斯核转为相似度：

`similarity = exp(-(distance^2)/(2*sigma^2))`

其中：
- `sigma = 0.93`

### 9.5 聚类参数

当前正式配置中的关键参数是：
- `epsilon = 500 m`
- `delta = 60 steps`
- `sigma = 0.93`
- `similarity_threshold = 0.7`
- `min_cluster_size = 5`

### 9.6 k 是怎么定的

不是手工拍脑袋定 `k`，而是：
- 对相似图在 `0.7` 上做二值化
- 求无向连通分量
- 大小不小于 `5` 的连通分量视为 core components
- `k = core components 的数量`

论文把它解释为：
- 图连通性意义下的离散 eigen-gap 估计

### 9.7 outlier 的定义

outlier 包括：
- 不属于任何核心连通分量的轨迹
- 聚类后大小仍然小于最小簇规模的轨迹

### 9.8 2024 全年聚类特征

可以直接背：
- 月度 `k` 范围：`16 ~ 28`
- outlier 比例范围：`9.84% ~ 14.63%`

这说明：
- 港区内长期存在多模式交通结构
- 不是偶然某一个月才有分群现象

### 9.9 2024-06 的真实聚类数字

六月案例非常适合答辩展示：
- 总轨迹数：`2,437`
- 候选对数量：`36,418`
- 非离群簇数量：`23`
- outlier：`321`

### 9.10 review export 的作用

`review.py` 会导出：
- `cluster_summary.csv`
- `cluster_map.png`
- `representative_tracks.png`
- `group_mapping.yaml`

答辩时要强调：
- 聚类结果不是“盲目直接喂给模型”
- 中间有 review 和 grouping 这一步
- 这是保证可解释性的关键

### 9.11 三个方向组的含义

论文给出的解释是：
- `group_a`：近岸/局部机动
- `group_b`：长距离 outbound / southbound
- `group_c`：长距离 inbound / northbound

### 9.12 为什么 group_mapping 可以不覆盖所有非离群簇

因为研究重点是：
- 稳定、清晰、可解释的主流交通模式

所以：
- 小簇
- 含混方向簇
- 不规则边缘簇

可以不纳入 `group_a/group_b/group_c`

这样做的意义是：
- 维持分组的物理可解释性
- 避免把噪声或边界模式强行塞进训练

### 9.13 2024-06 的分组结果

六月分组映射为：
- `group_a = {1, 6, 8, 9}`，`527` 条轨迹
- `group_b = {2, 3, 7, 10}`，`508` 条轨迹
- `group_c = {0, 4, 5, 11}`，`975` 条轨迹
- 三组合并去重后的 `global_selected` 样本池：`2010`

也就是说：
- 23 个非离群簇里并不是全都进入训练
- 实际选入训练的是 12 个主簇

## 10. 第 5 章模型与训练部分要掌握的知识点

### 10.1 预测任务定义

任务是单步预测：

给定当前序列 `X = (x1, ..., xT)`，预测下一个四维状态 `x_hat_(t+1)`。

### 10.2 输入输出设计

输入与输出都是 4 维：
- 输入：`[lat, lon, cog, sog]`
- 输出：下一步 `[lat, lon, cog, sog]`

### 10.3 为什么不引入更多特征

论文给出的理由是：
- 研究重点是 grouped vs global 的公平比较
- 特征集必须保持完全一致，才能隔离“训练策略”因素
- 四个动态运动学特征已经足够支撑短时单步预测

### 10.4 模型统一框架

四个模型都封装在 `SequenceRegressor` 中：
- 输入维度 `4`
- 隐藏维度 `200`
- 层数 `1`
- 输出头部是线性层，映射回 `4`

### 10.5 loss 设计

使用的是 masked MSE：
- 序列长度不等，先在 batch 内做零填充
- 用 mask 排除 padding 位置
- 只在有效时间步上计算损失

### 10.6 为什么要做标准化

`training.py` 中是按 fold 计算标准化统计量：
- 只用训练折计算 `mean/std`
- 再把训练集和验证集都按该统计量标准化

这样做的意义是：
- 避免数据泄露
- 保证每个 fold 的评估公平

### 10.7 交叉验证

项目使用：
- `5-fold cross-validation`
- `KFold(n_splits=5, shuffle=True, random_state=20260404)`

意义：
- 降低单次划分的偶然性
- 让全年月度结果更稳定

### 10.8 early stopping

核心参数：
- `early_stopping_enabled = true`
- `patience = 20`
- `min_delta = 0.0001`

不同模型的最小训练轮数不同：
- `LSTM/Bi-LSTM`: `120`
- `GRU`: `60`
- `RNN`: `100`

### 10.9 为什么不同模型 batch size 不同

正式月度配置里：
- `LSTM/Bi-LSTM` 使用 `batch_size = 96`
- `GRU/RNN` 使用 `batch_size = 32`

可解释为：
- 四个模型是分阶段补跑完成的
- 轻量模型和重型模型使用了不同但各自稳定的训练设定
- 同一模型内部 grouped/global 对照保持一致，因此比较仍然公平

### 10.10 学习率与优化器

统一使用：
- `Adam`
- `lr = 0.005`
- `weight_decay = 0`
- `gradient_clip = 1.0`

分模型衰减时刻：
- `LSTM/Bi-LSTM`: `120` 轮后乘 `0.2`
- `GRU`: `60` 轮后乘 `0.2`
- `RNN`: `100` 轮后乘 `0.2`

### 10.11 global_selected 是如何在代码里构建的

`_maybe_add_global_baseline_group()` 的逻辑是：
- 读取三个组的轨迹
- 按 `trajectory_id` 去重
- 拼成名为 `global` 的新组
- 让它与 `group_a/group_b/group_c` 一起进入训练流程

### 10.12 为什么说它是“公平对照”

因为：
- grouped 用的是选中的三组样本
- global 也是这同一批样本的去重并集
- 唯一改变的是训练时是否拆组

### 10.13 namespace 输出机制

这是项目实现中的一个工程亮点。

因为：
- `GRU` 和 `RNN` 是后续补跑的
- 如果直接写到根目录，会覆盖已有结果

所以加入了：
- `output_namespace = gru_baseline`
- `output_namespace = rnn_baseline`

输出目录变成：
- `training/_namespaced/gru_baseline/`
- `training/_namespaced/rnn_baseline/`

最后再由 `scripts/merge_training_namespaces.py` 合并回月度根目录。

### 10.14 为什么这个机制重要

你可以把它当作软件工程规范来讲：
- 避免实验结果互相覆盖
- 保留可追溯性
- 允许补跑和增量更新
- 便于把 grouped 和后续 baseline 合并成 canonical results

## 11. 第 6 章六月案例研究要掌握的知识点

### 11.1 为什么选 2024-06 做案例月

因为六月适合做 workflow demonstration：
- 数据规模足够
- 聚类结构清晰
- 分组后样本量也比较平衡
- 能很好展示从聚类到训练再到比较的全流程

### 11.2 2024-06 grouped 各组离线位置 RMSE

六月 grouped 下的离线位置 RMSE：

`group_a`
- `LSTM 332.872 m`
- `Bi-LSTM 186.229 m`
- `GRU 307.558 m`
- `RNN 379.271 m`

`group_b`
- `LSTM 492.627 m`
- `Bi-LSTM 157.200 m`
- `GRU 442.007 m`
- `RNN 450.395 m`

`group_c`
- `LSTM 384.714 m`
- `Bi-LSTM 260.350 m`
- `GRU 360.922 m`
- `RNN 450.365 m`

### 11.3 六月 grouped vs global 的加权比较

论文正文口径下，六月 sample-weighted 结果为：
- `LSTM`: grouped `398.395 m` vs global `424.650 m`
- `Bi-LSTM`: grouped `214.847 m` vs global `208.141 m`
- `GRU`: grouped `367.424 m` vs global `396.186 m`
- `RNN`: grouped `431.732 m` vs global `542.615 m`

解读：
- 六月不是“所有模型都同向”
- `Bi-LSTM` 在六月略偏向 global
- 但 `LSTM/GRU/RNN` 在六月都偏向 grouped

### 11.4 六月最值得讲的现象

可以主动讲三点：
- `group_c` 占样本池比例最高，说明 inbound/main-channel 是当月主流模式
- `Bi-LSTM` 在所有组里都是最强模型，说明它对方向一致性模式的表达能力最好
- grouped/global 效果在同一个月内已经表现出模型依赖性，这为全年结论埋下伏笔

## 12. 第 7 章全年实验要掌握的知识点

### 12.1 论文 PDF 中的主结论口径

如果老师是按照你提交的论文 PDF 来问，优先使用论文正文中的数值。

论文正文给出的样本量加权结果是：
- grouped `Bi-LSTM 232.668 m` vs global-selected `Bi-LSTM 248.595 m`
- global-selected `LSTM 352.369 m` vs grouped `LSTM 381.365 m`
- grouped `GRU 348.968 m` vs global `GRU 354.786 m`
- grouped `RNN 445.694 m` vs global `RNN 474.397 m`

对应含义：
- `Bi-LSTM` 最稳定地受益于 grouped
- `RNN` 也偏向 grouped
- `GRU` 差距不大，处于中间状态
- `LSTM` 更偏向 global_selected

### 12.2 项目仓库中的后续内部报告口径

仓库里还存在一份更新更晚的内部汇总报告：
- `IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`
- 其中明确写明“截至 `2026-04-09` 的最新权威结论”

该报告给出的全年 12 个月四模型加权结果为：
- grouped_weighted `Bi-LSTM 213.152 m`
- grouped_weighted `GRU 358.703 m`
- grouped_weighted `LSTM 386.085 m`
- grouped_weighted `RNN 453.178 m`
- global_selected `Bi-LSTM 225.041 m`
- global_selected `GRU 355.601 m`
- global_selected `LSTM 354.141 m`
- global_selected `RNN 483.299 m`

### 12.3 如何处理这两套数值

答辩建议口径：
- 如果老师问“论文里写的结果是什么”，优先回答论文 PDF 中的数值
- 如果老师问“你项目后续补跑后的最新工程结果是什么”，再说明仓库里 `2026-04-09` 有一版补充汇总
- 两套数字虽然略有差异，但高层结论一致，没有颠覆论文主结论

### 12.4 稳定不变的高层结论

无论按论文正文还是按仓库内后续汇总，稳定结论都是：
- `Bi-LSTM` 是整体最优模型
- grouped 的收益明显依赖模型结构
- `LSTM` 不是最适合 grouped 的模型
- 公平基线设计比“随便拿一个 global 比”更重要

## 13. 机制解释一定要会说

### 13.1 为什么 Bi-LSTM 更受益于 grouped

推荐解释：
- `Bi-LSTM` 同时利用前向和后向上下文
- 当组内轨迹方向一致、模式更纯时，双向上下文会形成强化
- 一旦把多种方向模式混在一起，这种强化反而会被模式冲突稀释
- 所以 grouped 对 `Bi-LSTM` 更友好

### 13.2 为什么 LSTM 可能更偏向 global

推荐解释：
- `LSTM` 有较强门控能力，能在一定程度上消化混合样本池中的模式冲突
- 与 grouped 相比，global 给它更大的训练样本量
- 对 `LSTM` 来说，额外样本有时比更纯的分组更有价值

### 13.3 为什么 RNN 往往更受益于 grouped

因为：
- `RNN` 没有门控
- 更难处理混合模式带来的冲突
- grouped 等于把模式过滤工作放到模型外部完成

### 13.4 为什么 GRU 在中间

因为：
- `GRU` 比 `RNN` 强，但又比 `LSTM` 简化
- 它对模式冲突的耐受性处于中间地带
- 所以 grouped/global 的优势不会像 `Bi-LSTM` 或 `LSTM` 那样极端

### 13.5 mode-conflict-tolerance 是什么

这是论文一个很重要的解释框架：
- 不同模型对混合样本池中模式冲突的耐受程度不同
- grouped/global 的差异，本质上可以看成“模型对 mode conflict 的承受能力不同”

## 14. 项目工程实现要掌握的知识点

### 14.1 代码结构

主包目录：
- `src/marinecadastre_ais_pipeline/`

重要文件职责：
- `cli.py`：命令入口
- `config.py`：配置加载与强类型 dataclass
- `prepare.py`：点级清洗
- `lookup.py`：船型 lookup
- `geo.py`：投影、haversine、角度差
- `trajectories.py`：轨迹重建与插值
- `clustering.py`：候选对、LCSS、谱聚类
- `review.py`：聚类审核图和 group mapping 模板
- `models.py`：四个序列模型统一封装
- `training.py`：训练、CV、early stopping、输出管理
- `evaluation.py`：离线/在线/滚动评估

### 14.2 配置管理

配置文件在：
- `configs/`

关键配置层面包括：
- 数据路径
- 时间范围
- 边界框
- 轨迹构建规则
- 聚类参数
- 训练参数
- 评估参数

### 14.3 可复现性设计

项目里体现复现性的点有：
- 固定 `random_seed = 20260404`
- 明确 YAML 配置
- 各阶段都有稳定输出文件
- 训练保存 `model.pt`, `scaler.json`, `split.json`, `history.csv`
- 评估保存 `trajectory_metrics.csv`, `evaluation_summary.csv`

### 14.4 软件依赖

项目主要依赖：
- `Python >= 3.12`
- `PyTorch`
- `numpy`
- `pandas`
- `scipy`
- `scikit-learn`
- `pyproj`
- `matplotlib`
- `pyarrow`
- `PyYAML`

### 14.5 测试覆盖

测试目录：
- `tests/test_lookup_and_prepare.py`
- `tests/test_trajectories.py`
- `tests/test_clustering.py`
- `tests/test_training_evaluation.py`

答辩时可以说：
- 项目不仅有代码，也有基础单元测试
- 测试覆盖了 lookup、清洗、轨迹构建、聚类、训练与评估的最小链路

## 15. appendix / 用户手册 / 维护手册相关知识点

如果老师问“你项目怎么跑、怎么维护”，可以按附录来答。

### 15.1 运行顺序

典型运行顺序是：

```bash
export PYTHONPATH=src
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose export-cluster-review
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_jun2024.yaml --verbose evaluate-models
```

### 15.2 最重要的输出文件

你必须知道这些文件各自表示什么：
- `prepare_raw_summary.json`：点级清洗统计
- `trajectory_summary.json`：轨迹重建统计
- `clustered_trajectories.parquet`：聚类后的轨迹与标签
- `cluster_run_metadata.json`：`k`、轨迹数、outlier 数、candidate pairs
- `cluster_summary.csv`：聚类摘要
- `group_mapping.yaml`：最终进入训练的方向分组
- `training_manifest.json`：每个 group/model/fold 的训练记录
- `trajectory_metrics.csv`：按轨迹记录的误差
- `evaluation_summary.csv`：汇总误差

## 16. 贡献、局限性、未来工作要会背

### 16.1 论文贡献

论文第 8 章归纳为三点：
- 构建了全年月度运行的 `LCSS similarity graph + spectral clustering` 聚类框架
- 设计了 `global_selected` 公平基线，消除了 grouped/global 样本池不一致的问题
- 提出并验证了 grouped 收益的模型依赖性解释，即 `mode-conflict-tolerance`

### 16.2 局限性

一定要诚实承认，不要回避。

主要局限性包括：
- `global_selected` 不是 `global_all_non_outlier`
- 三组合并规则仍有启发式成分
- 只比较了 `RNN/LSTM/GRU/Bi-LSTM`
- 全年主结论仍以单步预测为主
- 超参数没有做大规模敏感性分析
- 地理范围只在 San Pedro Bay，跨港口泛化尚未验证

### 16.3 未来工作

论文明确提出了几个方向：
- 做 `global_all_non_outlier` 三路比较
- 改进更稳健的自动分组合并策略
- 引入 `Transformer` 和 `GNN`
- 做 multi-step rolling prediction 的 grouped/global 比较
- 在其他港口复现，例如 Singapore Strait、Rotterdam、Yangshan

## 17. 高概率答辩问题与回答思路

### 17.1 你这篇论文最核心的创新是什么

标准回答思路：
- 不是单个模型创新
- 而是“轨迹聚类 + 分组建模 + 公平全局基线”的实验设计创新
- 真正的新意在于控制样本池一致，只改变 grouped/global 这一因素，并在四模型、全年尺度上验证 grouped 收益具有模型依赖性

### 17.2 为什么不用 DBSCAN

回答思路：
- DBSCAN 更偏密度邻域，面对长度不等、局部变形、弯曲轨迹时不一定稳定
- 本文希望先定义“轨迹之间的形状相似性”，再在相似图上聚类
- `LCSS + spectral clustering` 更贴合“曲线模式”而不是点云密度

### 17.3 为什么只分成三个组

回答思路：
- 不是聚类只能得到三个簇，而是先得到多个细粒度簇，再把主要模式归并成三个可解释方向组
- 三组对应港区的主要交通流语义
- 这样既保留聚类发现能力，也保证后续模型训练的样本量和可解释性

### 17.4 为什么不把所有非离群簇都拿去训练

回答思路：
- 因为研究问题关注“主流可解释交通模式”
- 小簇、边界簇、含混方向簇会引入额外噪声
- 如果强行纳入，会破坏 grouped/global 比较的清晰性

### 17.5 为什么 global_selected 不是真正的 global

回答思路：
- 因为论文的重点是做单因素公平比较
- 如果 global 使用更多额外轨迹，比较就掺入了样本规模因素
- 所以本文刻意把 global 限制为 selected groups 的去重并集

### 17.6 为什么 Bi-LSTM 最好

回答思路：
- 双向上下文能力最强
- 对规则性、方向性更强的轨迹模式捕捉更充分
- grouped 后组内模式更纯，Bi-LSTM 能从中获得最稳定收益

### 17.7 为什么 LSTM 不一定适合 grouped

回答思路：
- LSTM 有足够门控能力处理部分模式混合
- global 的大样本量可能对它更有利
- 所以 grouped 不一定总是改善 LSTM

### 17.8 你的结果有没有实际工程价值

回答思路：
- 有
- 如果场景允许先做聚类和审核，`grouped Bi-LSTM` 可以比全局模型更稳定
- 说明在港区交通流预测中，先做交通模式分解是有工程意义的

### 17.9 你的方法能否实时部署

回答思路：
- 当前论文重点不是实时系统部署
- 聚类和分组是离线分析主线
- 若要部署，需要进一步设计增量聚类、在线更新与延迟约束

### 17.10 你的论文最大的不足是什么

推荐回答：
- 公平基线做到了，但还不是全量 global
- 自动 grouping 还有人工审核成分
- 架构还停留在 recurrent family，没有扩展到 Transformer/GNN
- 跨港口泛化尚未完成

## 18. 老师可能质疑的点与应对

### 18.1 质疑：为什么 grouped 结果有时不如 global

应对：
- 这恰恰是论文的重要发现
- grouped 的收益不是普适常数，而是依赖模型对 mode conflict 的耐受能力
- 如果所有模型都单向受益，反而说明研究结论不够细

### 18.2 质疑：分组是不是带来了样本量减少，从而不公平

应对：
- 是的，分组训练本身就意味着每个组样本更少
- 但这正是 grouped/global 真实 trade-off 的一部分
- 论文通过 `global_selected` 保证总体样本池一致，已经把“不公平地多吃数据”这个问题排除了

### 18.3 质疑：group_mapping 有人工成分，是否主观

应对：
- 是，group merging 不是完全自动的
- 但这一步是建立可解释方向组的必要过程
- 同时项目保留了 `cluster_map` 和 `representative_tracks` 作为审核证据
- 未来工作也明确提出要把 merging 做得更自动、更稳健

### 18.4 质疑：为什么不用更先进模型

应对：
- 本文重点是 grouped/global 的机制比较，而不是刷最强 SOTA
- 选择 `RNN/LSTM/GRU/Bi-LSTM` 能形成清晰的容量梯度
- 这样更适合解释 grouped 收益的模型依赖性

## 19. 建议你在答辩中主动强调的细节

这些点如果你主动说出来，老师通常会觉得你做得比较扎实：
- `COG` 用 `sin/cos` 插值，避免角度环绕问题
- `global_selected` 是 selected trajectories 的 deduplicated union，不是全量 global
- grouped/global 共享相同样本池，只改变训练组织方式
- 聚类前有 candidate-pair prescreening，显著降低 LCSS 计算量
- 训练时按 fold 做标准化，避免数据泄露
- 结果不是只看 overall mean，也保留了 per-trajectory metrics
- 工程上做了 namespaced outputs，防止补跑覆盖原结果

## 20. 英文答辩可直接套用的表述

### 20.1 研究问题

My core research question is whether route-aware grouped training can outperform a fair global baseline when both settings are trained on exactly the same selected trajectory pool.

### 20.2 为什么用 LCSS

I used LCSS because real AIS trajectories are noisy, unevenly sampled, and not perfectly aligned in time. LCSS is more tolerant to local mismatches and variable-length sequences than stricter alignment methods.

### 20.3 为什么用公平基线

The purpose of the global_selected baseline is to isolate a single factor: whether training is grouped or not. The grouped and global settings share the same deduplicated selected trajectory pool, so the comparison is fair.

### 20.4 主结论

My main conclusion is that the benefit of grouped training is model-dependent. Bi-LSTM benefits from grouped training most consistently, RNN also tends to benefit, GRU is intermediate, while LSTM often performs better under the global_selected setting.

### 20.5 创新点

The contribution is not only a prediction model, but a full pipeline from raw AIS data to trajectory reconstruction, clustering, interpretable directional grouping, grouped neural prediction, and a fair grouped-versus-global comparison.

## 21. 最后给你的答辩策略

### 21.1 汇报顺序建议

建议你答辩时按这个顺序讲：
- 研究问题
- 为什么港区轨迹不能简单混训
- 数据和总体流水线
- 聚类与分组方法
- 公平基线设计
- 四模型实验
- 六月案例
- 全年结论
- 贡献、局限性、未来工作

### 21.2 老师一旦追问实现细节，你优先说什么

优先说这些最有说服力的点：
- `COG` 的 `sin/cos` 插值
- `LCSS` 的空间与时间容忍设置
- 候选对预筛选
- `global_selected` 的定义
- fold-wise 标准化和 early stopping
- namespaced outputs 与结果合并

### 21.3 老师一旦追问结果矛盾，你怎么说

如果老师问到“为什么 grouped 不是一直更好”，你不要慌。

直接说：
- 这不是矛盾，而是论文的核心发现
- grouped 收益依赖模型结构
- 这也是为什么我没有把结论写成“聚类分组一定提升预测”

### 21.4 最后一句建议

你答辩时最重要的不是把所有数字都背成表格，而是始终抓住一条主线：

这篇论文的贡献，在于把“轨迹模式识别”和“预测模型训练”真正连成了一个公平、可解释、可复现的实验框架，并由此发现 grouped training 的收益具有明确的模型依赖性。
