# IMPORTANT: 项目全过程总册、答辩总提纲与技术解释手册（截至 2026-04-10）

## 0. 这份文档是什么

这不是普通的实验报告，而是一份面向 **毕业答辩、导师汇报、后续自我回顾** 的“总册”。

它同时承担 6 个作用：

1. 从头到尾记录本项目做了什么。
2. 说明每一阶段为什么这么做。
3. 解释代码结构、算法原理、关键公式和训练逻辑。
4. 记录关键命令、关键输出和关键结论。
5. 说明哪些月份是主证据，哪些月份只是诊断材料。
6. 帮助答辩时快速回答“你到底做了什么、为什么这么设计、结果说明了什么”。

这份文档是基于以下材料综合整理而成：

- [IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md](/Volumes/毕设实验/test5/IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md)
- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
- [thesis_cn_fixed.tex](/Users/macos/Documents/初稿/初稿撰写/thesis_fixed_bilingual_package_unpacked_2026-04-10/fixed_thesis_pkg/thesis_cn_fixed.tex)
- [thesis_en_fixed.tex](/Users/macos/Documents/初稿/初稿撰写/thesis_fixed_bilingual_package_unpacked_2026-04-10/fixed_thesis_pkg/thesis_en_fixed.tex)
- 项目源码、配置、日志、图表和最终论文套件

需要强调：

- 这份文档是**重建后的完整过程记录**，不是聊天原始逐字稿。
- 它已经把“做事过程”和“答辩需要知道的技术细节”融合在一起。
- 如果你后面只保留一份文档来准备答辩，优先保留这份。

---

## 1. 一句话先说清楚：这个项目到底在做什么

这个项目研究的是：

> **基于公开 AIS 轨迹数据，对洛杉矶港/长滩港近岸海域的船舶轨迹先做相似性聚类，再按方向模式分组训练序列模型，并与不分组的公平全局基线进行对比，从而验证“先聚类后分组建模”是否能稳定提升轨迹预测性能。**

更具体地说，项目要预测的是：

- 下一时刻纬度 `lat`
- 下一时刻经度 `lon`
- 下一时刻航向 `COG`
- 下一时刻航速 `SOG`

属于：

- 历史时序输入
- 单步预测
- 四变量联合回归

---

## 2. 项目最终成形后的主线

项目最终主线不是“单纯比较几个神经网络”，而是：

1. 用 AIS 数据重建船舶轨迹。
2. 用 LCSS 衡量轨迹相似性。
3. 在相似图上做谱聚类，识别轨迹模式。
4. 把聚类结果人工映射为 3 个方向组。
5. 在每个方向组内部训练 4 个序列模型：
   - `RNN`
   - `LSTM`
   - `GRU`
   - `Bi-LSTM`
6. 再构造一个公平的对照基线 `global_selected`：
   - 样本池和 grouped 一样
   - 唯一变化是“是否分组训练”
7. 做 2024 年跨月实验，检验 grouped 与 global 的关系。

这条主线最终对应论文中的结构是：

- 第 3 章：AIS 数据预处理与样本构建
- 第 4 章：LCSS + 谱聚类 + review + group mapping
- 第 5 章：四模型 grouped/global 训练框架
- 第 6 章：6 月重点个案
- 第 7 章：3–12 月稳定月份跨月比较

---

## 3. 你最终要向导师和答辩老师传达的核心思想

### 3.1 不是“哪个模型最好”这么简单

真正的问题不是只问：

- `Bi-LSTM` 比 `LSTM` 好多少？

而是：

- **在港口这种多方向、多模式混杂的交通流里，先聚类再分组训练，是否比直接混在一起训练更合理？**

### 3.2 你的主创新不是一个新神经网络，而是一套方法链

本文最重要的创新不是“发明了一个全新的深度学习结构”，而是：

1. 把 LCSS + 谱聚类引入 AIS 轨迹模式识别；
2. 用 review + `group_mapping.yaml` 把聚类结果变成有训练意义的方向组；
3. 用 `global_selected` 公平基线严格控制变量；
4. 用跨月长期实验验证 grouped 策略对不同模型的影响机制。

### 3.3 你最后真正回答的问题

你最后回答的是：

> grouped 训练的收益并不是对所有循环模型都一样。

最终稳定月份主结论是：

- `Bi-LSTM` 最稳定地受益于 grouped
- `LSTM` 更偏向 global
- `GRU` 处于中间态
- `RNN` 整体最弱，但 grouped 通常也有帮助

---

## 4. 数据、研究区与任务定义

### 4.1 数据来源

数据源是：

- `MarineCadastre / NOAA / BOEM` 公开 AIS 广播点数据

原始文件组织在：

- [datasets](/Volumes/毕设实验/test5/datasets)

### 4.2 研究区域

研究区是：

- 美国加州洛杉矶港—长滩港近岸海域
- `San Pedro Bay, LA/LB`

边界框在论文中写为：

- 纬度：`33.60°N ~ 33.95°N`
- 经度：`118.4°W ~ 118.0°W`

### 4.3 时间范围

项目完整数据处理覆盖：

- `2024-01 ~ 2024-12`

但论文正式主结论使用：

- **`2024-03 ~ 2024-12` 的 10 个稳定月份**

原因后文会专门解释。

### 4.4 预测任务

定义为：

- 给定历史时序 `x_1, x_2, ..., x_t`
- 预测下一时刻 `y_{t+1}`

其中：

\[
x_t = [lat_t, lon_t, cog_t, sog_t]
\]

\[
\hat{y}_{t+1} = [\hat{lat}_{t+1}, \hat{lon}_{t+1}, \hat{cog}_{t+1}, \hat{sog}_{t+1}]
\]

因此这是一个：

- 四维输入
- 四维输出
- 单步时序预测

---

## 5. 全链路六步流水线

项目命令行入口在：

- [cli.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/cli.py)

六步主流程是：

1. `prepare-raw`
2. `build-trajectories`
3. `cluster-trajectories`
4. `export-cluster-review`
5. `train-models`
6. `evaluate-models`

### 5.1 第一步：`prepare-raw`

作用：

- 读取原始 AIS 点
- 做地理裁剪
- 过滤发射器类型
- 过滤船型
- 处理异常速度、异常 COG、缺失字段

代码：

- [prepare.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/prepare.py)

输出：

- `data/intermediate/lalb_2024_xx/filtered_points/*.parquet`

### 5.2 第二步：`build-trajectories`

作用：

- 按 MMSI 和时间排序
- 根据时间间隔切分轨迹
- 对轨迹做插值
- 固定步长重采样
- 生成训练可用的轨迹样本

代码：

- [trajectories.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/trajectories.py)

输出：

- `trajectories.parquet`

### 5.3 第三步：`cluster-trajectories`

作用：

- 根据轨迹相似性构建图
- 在图上做谱聚类
- 识别不同交通流模式

代码：

- [clustering.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/clustering.py)

输出：

- `best_clustering_params.json`
- `parameter_search_results.json`
- `cluster_run_metadata.json`
- `cluster_summary.csv`

### 5.4 第四步：`export-cluster-review`

作用：

- 把聚类结果转成“人能看懂、能分组”的材料

代码：

- [review.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/review.py)

输出：

- `cluster_map.png`
- `representative_tracks.png`
- `review/cluster_summary.csv`
- `group_mapping.yaml`

这个步骤非常关键，因为它把“算法簇”变成了“训练组”。

### 5.5 第五步：`train-models`

作用：

- 读取 `group_mapping.yaml`
- 形成 `group_a/group_b/group_c`
- 训练 grouped 模型
- 如启用 `global_selected`，再训练全局公平基线

代码：

- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)

### 5.6 第六步：`evaluate-models`

作用：

- 读取模型与 scaler
- 逐轨迹计算误差
- 写出月度汇总表和轨迹级误差表

代码：

- [evaluation.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/evaluation.py)

输出：

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`

---

## 6. 关键算法到底是什么

### 6.1 轨迹相似性：LCSS

本文轨迹相似性不是用简单欧式距离，也不是直接用 DTW，而是用：

- `LCSS`，Longest Common Subsequence

它适合轨迹的原因是：

- 对局部噪声更鲁棒
- 对局部时间错位更宽容
- 不要求两条轨迹完全同步

基本思想：

- 如果两条轨迹在空间上接近、在时间顺序上也能大体对齐
- 那么它们的公共子序列越长，相似性越高

在论文中的距离定义可以写成：

\[
d_{\mathrm{LCSS}}(A,B) = 1 - \frac{\mathrm{LCSS}_{\epsilon,\delta}(A,B)}{\min(n,m)}
\]

其中：

- \(\epsilon\) 控制空间容忍范围
- \(\delta\) 控制时间步偏移容忍范围
- \(n,m\) 是两条轨迹长度

含义：

- 如果两条轨迹非常像，公共子序列很长，那么距离接近 0
- 如果很不像，距离接近 1

### 6.2 从距离到相似度

LCSS 得到的是距离，聚类要用相似图，所以还要把距离转成相似度。

项目中采用高斯核：

\[
S_{ij} = \exp\left(-\frac{d_{ij}^2}{2\sigma^2}\right)
\]

然后在阈值 `0.7` 处做二值化，形成相似图。

### 6.3 候选轨迹对预筛

直接对所有轨迹做两两 LCSS 非常慢，因此项目加入了预筛：

- 起点网格相近
- 终点网格相近
- 航向扇区接近
- 长度比例合理

只有通过预筛的轨迹对才进入 LCSS 计算。

这一步显著降低了计算量。

### 6.4 谱聚类

谱聚类不是在原始经纬度空间里直接“画圈”，而是在相似图上寻找结构。

核心步骤是：

1. 构建相似矩阵 \(S\)
2. 在阈值后得到图结构
3. 找核心连通分量
4. 用核心分量数估计 \(k\)
5. 计算拉普拉斯矩阵
6. 取最小特征值对应的特征向量
7. 在嵌入空间中做 K-means

它适合本文的原因：

- 轨迹模式是非凸的
- 方向流是“通道结构”，不一定是球状簇
- 谱聚类更容易识别这种图结构模式

### 6.5 为什么还需要 `group_mapping.yaml`

谱聚类输出的是：

- `cluster_0`
- `cluster_1`
- `cluster_2`

但训练真正需要的是：

- `group_a`
- `group_b`
- `group_c`

所以中间需要人工 review：

- 看 `cluster_map.png`
- 看 `representative_tracks.png`
- 再决定哪些簇归到哪个方向组

这就是 `group_mapping.yaml` 的作用。

它不是“多余的手工步骤”，而是：

> 把聚类结构转化成有训练意义的方向分组。

---

## 7. 四个模型到底是什么

模型统一由：

- [models.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/models.py)

中的 `SequenceRegressor` 管理。

四类模型是：

- `RNN`
- `LSTM`
- `GRU`
- `Bi-LSTM`

它们都：

- 输入 4 维
- 隐层维度 200
- 单层
- 最后线性回归输出 4 维

### 7.1 RNN

标准递归形式：

\[
h_t = \tanh(W_x x_t + W_h h_{t-1} + b)
\]

\[
\hat{y}_{t+1} = W_o h_t + b_o
\]

特点：

- 最简单
- 参数少
- 但长期依赖能力最弱

### 7.2 LSTM

LSTM 用门控解决长期依赖问题。

核心门：

\[
f_t = \sigma(W_f [h_{t-1}, x_t] + b_f)
\]

\[
i_t = \sigma(W_i [h_{t-1}, x_t] + b_i)
\]

\[
\tilde{c}_t = \tanh(W_c [h_{t-1}, x_t] + b_c)
\]

\[
c_t = f_t \odot c_{t-1} + i_t \odot \tilde{c}_t
\]

\[
o_t = \sigma(W_o [h_{t-1}, x_t] + b_o)
\]

\[
h_t = o_t \odot \tanh(c_t)
\]

特点：

- 比 RNN 更稳定
- 适合较长依赖

### 7.3 GRU

GRU 比 LSTM 简化了一些门结构：

\[
z_t = \sigma(W_z [h_{t-1}, x_t] + b_z)
\]

\[
r_t = \sigma(W_r [h_{t-1}, x_t] + b_r)
\]

\[
\tilde{h}_t = \tanh(W_h [r_t \odot h_{t-1}, x_t] + b_h)
\]

\[
h_t = (1-z_t)\odot h_{t-1} + z_t \odot \tilde{h}_t
\]

特点：

- 比 LSTM 简化
- 计算略轻
- 在本项目中表现处于 LSTM 和 Bi-LSTM 之间

### 7.4 Bi-LSTM

Bi-LSTM 同时做：

- 正向 LSTM
- 反向 LSTM

然后拼接两个方向的隐状态：

\[
h_t = [\overrightarrow{h_t}; \overleftarrow{h_t}]
\]

特点：

- 容量最大
- 最能利用双向上下文
- 在本项目中总体最好

---

## 8. grouped 与 `global_selected` 到底怎么比较

这是全项目最重要的实验设计点。

### 8.1 grouped

grouped 的意思是：

- 先把轨迹按 `group_mapping.yaml` 分成三个方向组
- 每个组单独训练模型

例如某个月会有：

- `group_a/lstm`
- `group_b/lstm`
- `group_c/lstm`

### 8.2 `global_selected`

`global_selected` 不是“全月所有轨迹一起训练”。

它的定义是：

- 把 `group_a/group_b/group_c` 已选轨迹做去重并集
- 再训练一个 global 模型

因此它和 grouped 的区别只有一个：

- **是否分组训练**

而不是：

- 样本池不同
- outlier 不同
- 是否纳入边缘簇不同

这就是它“公平”的原因。

### 8.3 为什么不能直接拿“所有非离群轨迹”做 global

因为那样就会同时改变两个因素：

1. 是否分组训练
2. 样本池本身

这样你就无法判断性能差异到底是：

- 分组带来的
- 还是样本池变化带来的

---

## 9. 评价指标

四个核心指标：

1. 位置 RMSE（米）
2. COG RMSE（度）
3. SOG RMSE（节）
4. `normalized_rmse_mean`

### 9.1 位置 RMSE

\[
RMSE = \sqrt{\frac{1}{N}\sum_{i=1}^N (\hat{y}_i - y_i)^2}
\]

位置 RMSE 是本文主指标。

### 9.2 COG / SOG RMSE

分别衡量：

- 航向预测误差
- 航速预测误差

### 9.3 `normalized_rmse_mean`

这个指标把多维误差做归一化后再综合平均。

它的作用是：

- 让位置、航向、航速能放在一个综合标度上比较

---

## 10. 训练协议与超参数

最终四模型训练口径是：

- 5 折交叉验证
- Adam
- 最大轮次 `300`
- 设备：Apple Silicon `MPS`

### 10.1 Batch Size

- `LSTM/Bi-LSTM`: `96`
- `GRU/RNN`: `32`

### 10.2 Early Stopping

共同设置：

- `patience = 20`
- `min_delta = 1e-4`

模型特定最小轮次：

- `LSTM/Bi-LSTM`: `120`
- `GRU`: `60`
- `RNN`: `100`

### 10.3 学习率衰减

初始学习率：

- `0.005`

在指定轮次后乘以 `0.2`：

- `LSTM/Bi-LSTM`: `120`
- `GRU`: `60`
- `RNN`: `100`

### 10.4 为什么 GRU/RNN 要单独调整

因为补跑日志显示：

- `GRU` 最佳 epoch 普遍很低
- `RNN` 也比 `LSTM/Bi-LSTM` 更早进入平台期

如果强行维持 `min_epochs=120`，会浪费很多时间。

因此后期把：

- `GRU` 改成 `60`
- `RNN` 改成 `100`

这是一个基于实际日志观察的工程优化，不是随意改参数。

---

## 11. 整个项目的代码结构怎么理解

如果导师问“你代码都写在哪”，你可以这样回答。

### 11.1 配置层

- [configs](/Volumes/毕设实验/test5/configs)

负责：

- 每个月的时间范围
- 路径
- 模型集合
- batch size
- 早停
- 是否启用 `global_selected`
- 是否命名空间输出

### 11.2 代码层

- [src/marinecadastre_ais_pipeline](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline)

关键文件：

- [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
- [common.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/common.py)
- [cli.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/cli.py)
- [prepare.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/prepare.py)
- [trajectories.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/trajectories.py)
- [clustering.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/clustering.py)
- [review.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/review.py)
- [models.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/models.py)
- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)
- [evaluation.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/evaluation.py)

### 11.3 脚本层

- [generate_2024_paper_figures.py](/Volumes/毕设实验/test5/scripts/generate_2024_paper_figures.py)
- [merge_training_namespaces.py](/Volumes/毕设实验/test5/scripts/merge_training_namespaces.py)

一个负责：

- 论文图生成

另一个负责：

- GRU/RNN 命名空间结果合并

### 11.4 输出层

- [data/outputs](/Volumes/毕设实验/test5/data/outputs)

这是实验证据的主目录。

---

## 12. 过程总时间线：你到底一步一步做了什么

这一节最重要。它把整个项目过程按阶段梳理出来。

### 12.1 阶段 A：先跑通 `2024-03 ~ 2024-12` grouped 主实验

一开始的批量命令是围绕 3–12 月展开的。

核心命令形式是：

```bash
cd /Volumes/毕设实验/test5 && export PYTHONPATH=src && bash -lc '
set -euo pipefail
ROOT="/Volumes/毕设实验/test5"
LOGDIR="$ROOT/data/outputs/_batch_logs"
MASTER="$LOGDIR/monthly_2024_03_to_12_train_eval_master.log"
mkdir -p "$LOGDIR"

for MONTH in 03 04 05 06 07 08 09 10 11 12; do
  TAG="lalb_2024_${MONTH}"
  CONFIG="$ROOT/configs/${TAG}.yaml"
  MONTH_LOG="$LOGDIR/${TAG}_train_eval.log"

  echo "===== [$TAG train+eval] START $(date "+%F %T") =====" | tee -a "$MONTH_LOG" "$MASTER"
  python -m marinecadastre_ais_pipeline.cli --config "$CONFIG" --verbose train-models   2>&1 | tee -a "$MONTH_LOG" "$MASTER"
  python -m marinecadastre_ais_pipeline.cli --config "$CONFIG" --verbose evaluate-models 2>&1 | tee -a "$MONTH_LOG" "$MASTER"
  echo "===== [$TAG train+eval] DONE  $(date "+%F %T") =====" | tee -a "$MONTH_LOG" "$MASTER"
done
'
```

这一步发生过两件事：

1. 第一次 3 月训练中途被终止；
2. 第二次重跑完整成功，形成了真正有效的 grouped 主实验结果。

### 12.2 阶段 B：明确 grouped 的含义

之后做了概念核查：

- `LSTM` 和 `Bi-LSTM` 都不是全局直接训练
- 它们都是在聚类后、按三组分别训练

这一步澄清了论文里必须使用的概念：

- 不是“每个 cluster 单独一套模型”
- 而是“多个 cluster 合并成 3 个方向组，再按组训练”

### 12.3 阶段 C：发现没有 global 基线，补 `global_selected`

接着意识到现有流程只有 grouped，没有 global baseline。

于是增加了：

- `global_baseline_enabled`
- `global_baseline_models`
- `global_selected` 逻辑

代码关键位置：

- [config.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/config.py)
- [training.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/training.py)
- [evaluation.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/evaluation.py)

核心思想：

- `global_selected = group_a ∪ group_b ∪ group_c`
- 去重
- 只改“是否分组训练”

### 12.4 阶段 D：跑 `2024-03 ~ 2024-12` 的 global baseline

然后生成了 `*_global.yaml`，并批量补跑 3–12 月 global。

这一步保留原 grouped 结果，只新增：

- `global/lstm`
- `global/bilstm`

然后重写：

- `evaluation_summary.csv`
- `trajectory_metrics.csv`

第一次总报告就是在这一阶段形成的。

### 12.5 阶段 E：补做 `2024-01 / 2024-02`

原本 2024 年主实验只覆盖 3–12 月。

后来为了扩展到全年，才补：

- 1 月
- 2 月

步骤是：

1. 先生成 `lalb_2024_01.yaml`、`lalb_2024_02.yaml`
2. 先跑到 review
3. 再写 `group_mapping.yaml`
4. 再训练 grouped + global

### 12.6 阶段 F：怀疑 1/2 月分组不合理，重新检查

后面发现：

- `2024-01`
- `2024-02`

的 `group_mapping.yaml` 可能存在问题。

于是重新检查：

- `cluster_map.png`
- `representative_tracks.png`
- 轨迹主方向
- 组内离散度

结论是：

- 原始 1/2 月分组不够合理
- 尤其 2 月混合了互相冲突的簇方向

### 12.7 阶段 G：重做 1/2 月分组并 rerun

于是重新设计：

- `2024-01 group_mapping.yaml`
- `2024-02 group_mapping.yaml`

并重新跑：

- grouped
- global

这一步的意义是：

- 把“是不是分组错了”变成可验证的问题
- 而不是仅靠猜测解释结果

### 12.8 阶段 H：建立文档体系

到这时，项目开始从“能跑”转向“能写论文”。

先后形成：

- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)
- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)
- [IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md](/Volumes/毕设实验/test5/IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md)
- [thesis_outline.md](/Volumes/毕设实验/test5/thesis_outline.md)

### 12.9 阶段 I：补建论文图表

原项目自动生成的图主要只有：

- `cluster_map.png`
- `representative_tracks.png`

后来为了论文，又额外生成了：

- 月度 loss 曲线总览
- grouped vs global 月度 RMSE 柱状图
- trajectory metrics 箱线图
- 月度簇规模条形图

脚本：

- [generate_2024_paper_figures.py](/Volumes/毕设实验/test5/scripts/generate_2024_paper_figures.py)

### 12.10 阶段 J：补齐 `GRU` 与 `RNN`

起初全年主线只有：

- `LSTM`
- `Bi-LSTM`

后来决定加入两个 baseline：

- `GRU`
- `RNN`

于是做了：

1. 在 [models.py](/Volumes/毕设实验/test5/src/marinecadastre_ais_pipeline/models.py) 中补 `RNN`
2. 生成全年 `GRU/RNN` baseline YAML
3. 关闭 online，只保留 offline
4. 调整 batch size 为 `32`
5. 后期再把 GRU 最小轮次调到 `60`、RNN 调到 `100`

### 12.11 阶段 K：发现并发写根目录文件有风险，加入命名空间

在并行跑 GRU 和 RNN 时，意识到会同时写：

- `training_manifest.json`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`

因此加入：

- `output_namespace`

让：

- `GRU -> training/_namespaced/gru_baseline/`
- `RNN -> training/_namespaced/rnn_baseline/`

最后再用：

- [merge_training_namespaces.py](/Volumes/毕设实验/test5/scripts/merge_training_namespaces.py)

统一合并回根目录。

### 12.12 阶段 L：四模型全年结果形成

GRU/RNN 跑完并合并后，每个月都形成：

- `RNN`
- `LSTM`
- `GRU`
- `Bi-LSTM`

四模型的 grouped / global 结果。

这是项目正式升级成“四模型主线”的标志。

### 12.13 阶段 M：整理图像、打包、论文插图指南

随后完成：

- 全项目图片清单
- review 图解释
- 论文插图放置建议
- 多个版本的轻量包、富包、图片包

### 12.14 阶段 N：修复阿伯丁双语论文套件

最后阶段是论文模板修复。

做了这些事情：

- 改用官方 `abdnshield.pdf`
- 修 class 对 XeLaTeX/Overleaf 的兼容
- 清理引用和交叉引用
- 大幅削弱 1/2 月叙事
- 用 6 月作为流程案例
- 用 4/5 月补强 grouped Bi-LSTM 成功证据
- 只在正文主结论中使用 3–12 月稳定月份
- 扩充用户手册和维护手册

最终生成：

- [thesis_fixed_bilingual_package_abdn_repaired_2026-04-10.zip](/Users/macos/Documents/初稿/初稿撰写/thesis_fixed_bilingual_package_abdn_repaired_2026-04-10.zip)

---

## 13. 哪些命令最关键

这一节不是列出所有重复命令，而是列出“真正推动项目前进的关键命令类型”。

### 13.1 月度 prepare / trajectory / cluster / review

```bash
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose export-cluster-review
```

### 13.2 月度 grouped 训练与评估

```bash
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose train-models
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_06.yaml --verbose evaluate-models
```

### 13.3 global baseline 批量补跑

```bash
for MONTH in 03 04 05 06 07 08 09 10 11 12; do
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_global.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_global.yaml" --verbose evaluate-models
done
```

### 13.4 1/2 月 prepare -> review

```bash
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_01.yaml --verbose prepare-raw
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_01.yaml --verbose build-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_01.yaml --verbose cluster-trajectories
python -m marinecadastre_ais_pipeline.cli --config configs/lalb_2024_01.yaml --verbose export-cluster-review
```

2 月同理。

### 13.5 GRU baseline 批量补跑

```bash
for MONTH in 01 02 03 04 05 06 07 08 09 10 11 12; do
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_gru_baseline.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_gru_baseline.yaml" --verbose evaluate-models
done
```

### 13.6 RNN baseline 批量补跑

```bash
for MONTH in 01 02 03 04 05 06 07 08 09 10 11 12; do
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_rnn_baseline.yaml" --verbose train-models
  python -m marinecadastre_ais_pipeline.cli --config "configs/lalb_2024_${MONTH}_rnn_baseline.yaml" --verbose evaluate-models
done
```

### 13.7 合并命名空间结果

```bash
python scripts/merge_training_namespaces.py \
  --root /Volumes/毕设实验/test5 \
  --months 01 02 03 04 05 06 07 08 09 10 11 12 \
  --namespaces gru_baseline rnn_baseline
```

### 13.8 生成论文图

```bash
python scripts/generate_2024_paper_figures.py
```

### 13.9 编译论文

```bash
xelatex thesis_cn_fixed.tex
bibtex thesis_cn_fixed
xelatex thesis_cn_fixed.tex
xelatex thesis_cn_fixed.tex
```

英文同理。

---

## 14. 为什么 1 月和 2 月最后不作为正文主结论

这点答辩时一定要说清楚。

### 14.1 不是因为没有数据

1/2 月是有数据、有聚类、有训练结果的。

### 14.2 也不是因为跑失败了就完全不要

它们不是“无效数据”，而是：

- **映射质量诊断月份**

### 14.3 真正原因

在项目推进中发现：

- 1/2 月 `group_mapping.yaml` 的合理性被明确质疑过
- 而且后来还经历了重分组与 rerun

这意味着：

- 它们更适合说明“映射质量会影响结果”
- 不适合当作正文主结论的核心证据

### 14.4 所以论文里怎么处理

最终处理原则是：

- 数据处理仍覆盖 `2024-01 ~ 2024-12`
- 但主结论只用 `2024-03 ~ 2024-12`
- 1/2 月只保留一段方法学说明

这是一个**更稳、更严谨**的写法，不是回避问题。

---

## 15. 为什么 6 月作为重点月份，而 4/5 月又被特别强调

这是答辩里很容易被问到的问题。

### 15.1 为什么不是“最优月份”做重点个案

因为重点个案的作用不只是“证明分组最强”，还要：

- 把整条方法链讲清楚
- 让图、表、日志、loss 曲线都能配合

### 15.2 为什么选 6 月

6 月具有：

- 数据规模适中
- 聚类规模适中
- 图好看
- review 图可读性高
- 簇规模图可读
- loss 曲线可读

所以它最适合作为：

- **完整流程展示月**

### 15.3 为什么还要强调 4 月和 5 月

因为 grouped Bi-LSTM 的显著成功证据在 4/5 月更强。

所以论文里形成了分工：

- `6 月`：流程案例月
- `4/5 月`：成功证据补强月

---

## 16. 最终结果怎么规范地讲

这里给出 **论文主线口径**，即稳定月份 `2024-03 ~ 2024-12`。

### 16.1 grouped 加权结果

| 模型 | 位置 RMSE (m) | COG RMSE (°) | SOG RMSE (kn) | 归一化均值 |
| --- | ---: | ---: | ---: | ---: |
| Bi-LSTM | 232.668 | 10.521 | 0.340 | 0.396 |
| GRU | 348.968 | 41.419 | 1.113 | 0.981 |
| LSTM | 381.365 | 41.352 | 1.089 | 1.000 |
| RNN | 445.694 | 42.609 | 1.202 | 1.103 |

### 16.2 global_selected 加权结果

| 模型 | 位置 RMSE (m) | COG RMSE (°) | SOG RMSE (kn) | 归一化均值 |
| --- | ---: | ---: | ---: | ---: |
| Bi-LSTM | 248.595 | 10.438 | 0.345 | 0.423 |
| GRU | 354.786 | 41.077 | 1.149 | 1.017 |
| LSTM | 352.369 | 40.966 | 1.106 | 1.000 |
| RNN | 474.397 | 42.455 | 1.215 | 1.165 |

### 16.3 grouped vs global 的主指标比较

| 模型 | 哪个更好 | 主结论 |
| --- | --- | --- |
| Bi-LSTM | grouped | 分组收益最稳定 |
| GRU | grouped 略优 | 中间态 |
| LSTM | global | 最明显偏向 global |
| RNN | grouped | 整体弱，但 grouped 仍常见更优 |

### 16.4 你答辩时最标准的一句话

可以直接说：

> 在 2024 年 3 月至 12 月稳定月份上，Bi-LSTM 是总体最优模型，且 grouped 训练相对 global_selected 具有最稳定的收益；LSTM 则整体更受益于 global 训练；GRU 介于两者之间；RNN 性能最弱，但 grouped 通常也优于 global。

---

## 17. 为什么这套结果是可信的

### 17.1 跨月而不是单月

不是只拿 1 个月讲故事，而是跨 `10` 个稳定月份。

### 17.2 grouped/global 是公平对照

不是比较两个不同样本池，而是同一样本池下：

- 分组训练
- 不分组训练

### 17.3 四模型而不是单模型

不是某个单模型偶然有效，而是建立了：

- RNN
- LSTM
- GRU
- Bi-LSTM

的完整层次比较。

### 17.4 有 review 图、有训练日志、有轨迹级误差

证据链完整：

- `cluster_map.png`
- `representative_tracks.png`
- `history.csv`
- `evaluation_summary.csv`
- `trajectory_metrics.csv`

---

## 18. 答辩最可能被问的问题，以及怎么答

### Q1：你的创新点是什么？

答：

> 创新点不在于提出了一个全新的神经网络，而在于构建了一条“轨迹相似性聚类—人工方向分组—分组序列建模—公平 global 基线对照”的完整方法链，并通过 2024 年跨月实验验证了 grouped 训练收益具有模型依赖性。

### Q2：为什么选 LCSS，不选 DTW？

答：

> LCSS 对局部噪声和局部时间偏移更鲁棒，更适合 AIS 这类存在采样不齐、局部扰动和部分轨迹缺失的场景。DTW 更强调全局配准，而 LCSS 更适合抓住“是否属于同一航迹模式”。

### Q3：为什么还要人工做 `group_mapping.yaml`？

答：

> 聚类给出的是算法簇，但训练需要的是可解释的方向组。港口交通流的主方向、港内短程机动和锚地等待等模式，必须结合 review 图进行人工判断，才能把聚类结果变成真正有训练意义的分组。

### Q4：为什么 `global_selected` 不是所有轨迹全拿来训练？

答：

> 因为我想做的是单因素对照。`global_selected` 与 grouped 使用完全相同的已选样本池，只改变“是否分组训练”这一因素。这样 grouped 与 global 的差异才能归因于训练组织方式，而不是归因于样本池不同。

### Q5：为什么 1 月和 2 月不放在正文主结论里？

答：

> 它们在项目中主要承担映射质量诊断角色，后期还经历了重分组与 rerun。为了保证主结论建立在最稳定、最一致的证据链上，正文正式比较聚焦于 3 月至 12 月稳定月份，而 1/2 月只作为方法边界说明。

### Q6：为什么 6 月作为重点月份？

答：

> 6 月不是 grouped 优势最大的月份，但它是全链路最适合展示的月份：review 图可读、簇规模适中、loss 曲线清晰，因此更适合作为“方法流程案例月”。而 4/5 月则用于补强 grouped Bi-LSTM 的成功证据。

### Q7：四个模型的总体关系是什么？

答：

> 在稳定月份上，Bi-LSTM 总体最好且最稳定受益于 grouped；LSTM 最明显偏向 global；GRU 处于中间态；RNN 最弱但 grouped 仍较常优于 global。

### Q8：你这项工作最有工程价值的地方是什么？

答：

> 它证明了在港口这种多模式交通流中，仅仅增加模型复杂度并不够，训练组织方式也会显著影响效果。对 Bi-LSTM 这类容量较强的模型，先聚类后分组训练能更稳定地提高精度。

---

## 19. 如果老师问你“代码怎么跑”，你可以这样答

先说路径：

- 项目根目录：[test5](/Volumes/毕设实验/test5)

再说主命令：

```bash
python -m marinecadastre_ais_pipeline.cli --config <yaml> --verbose <command>
```

其中 `<command>` 是：

- `prepare-raw`
- `build-trajectories`
- `cluster-trajectories`
- `export-cluster-review`
- `train-models`
- `evaluate-models`

如果老师继续追问“全年的 grouped/global/四模型都怎么出来的”，你可以补：

- grouped：先用月配置跑 `train-models + evaluate-models`
- global：用 `*_global.yaml` 补 global
- GRU/RNN：用 `*_gru_baseline.yaml` 和 `*_rnn_baseline.yaml`
- 最后用 `merge_training_namespaces.py` 合并 GRU/RNN

---

## 20. 如果你现在要快速熟悉整个项目，推荐的阅读顺序

### 第一层：先看结论

- [IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md](/Volumes/毕设实验/test5/IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md)

### 第二层：再看结构

- [project_structure.md](/Volumes/毕设实验/test5/project_structure.md)

### 第三层：看过程

- [IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md](/Volumes/毕设实验/test5/IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md)

### 第四层：看论文表达

- [thesis_cn_fixed.tex](/Users/macos/Documents/初稿/初稿撰写/thesis_fixed_bilingual_package_unpacked_2026-04-10/fixed_thesis_pkg/thesis_cn_fixed.tex)
- [thesis_en_fixed.tex](/Users/macos/Documents/初稿/初稿撰写/thesis_fixed_bilingual_package_unpacked_2026-04-10/fixed_thesis_pkg/thesis_en_fixed.tex)

### 第五层：看图

- [PROJECT_IMAGE_THESIS_PLACEMENT_GUIDE_2026-04-10.md](/Volumes/毕设实验/test5/PROJECT_IMAGE_THESIS_PLACEMENT_GUIDE_2026-04-10.md)

---

## 21. 你现在最应该记住的 10 个点

1. 研究对象是 LA/LB 近岸海域 2024 年 AIS 轨迹。
2. 任务是下一时刻四变量预测。
3. 方法链是：预处理 -> 轨迹重构 -> LCSS -> 谱聚类 -> review -> 分组训练 -> global 公平对照。
4. `group_mapping.yaml` 是把算法簇变成训练组的关键桥梁。
5. `global_selected` 不是全量 global，而是公平单因素基线。
6. 四模型分别是 `RNN/LSTM/GRU/Bi-LSTM`。
7. 论文主结论基于 `2024-03 ~ 2024-12` 稳定月份。
8. `6 月`是流程案例月，`4/5 月`是 grouped Bi-LSTM 成功证据月。
9. 总体最好的是 grouped `Bi-LSTM`。
10. 分组收益具有模型依赖性，不是所有模型都一样受益。

---

## 22. 最后一句话：你可以怎么概括整个项目

如果答辩最后只能说一段高度凝练的话，推荐用这段：

> 本文以 2024 年洛杉矶港—长滩港近岸海域 AIS 数据为对象，构建了“LCSS 相似图 + 谱聚类 + 人工方向分组 + grouped 序列建模 + global_selected 公平基线对照”的完整框架。实验表明，在 2024 年 3 月至 12 月稳定月份上，Bi-LSTM 是总体最优模型，并且最稳定地受益于 grouped 训练；LSTM 则更偏向 global；GRU 介于两者之间；RNN 整体最弱但 grouped 通常也优于 global。该研究说明，在港口这种多方向交通流场景中，训练组织方式本身就是影响预测性能的重要因素。

---

## 23. 这份总册的建议用途

你可以把这份文档用于：

- 导师汇报前快速通读
- 论文定稿前自我核查
- 答辩 PPT 撰写
- 答辩问答准备
- 毕业后回顾项目全过程

如果后续你只想基于这份材料继续做两件事，优先建议：

1. 让我再从这份总册里提炼出一份 **答辩问答清单**
2. 或者让我直接把这份总册进一步压缩成一份 **10 页左右的答辩口袋版提纲**
