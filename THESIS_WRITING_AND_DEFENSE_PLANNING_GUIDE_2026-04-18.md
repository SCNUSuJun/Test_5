# Thesis Writing and Defense Planning Guide

## 1. Purpose of This Document

This document is a writing-planning and defense-preparation guide built from the materials that already exist in the project. Its purpose is not to replace the thesis itself, but to help you answer three practical questions before formal writing:

1. What is this project really about, in one coherent academic story?
2. How should the thesis content be distributed across chapters and sections?
3. Which code, outputs, figures, logs, and conclusions should appear in the main text, which should be moved to appendices, and how should each part be written?

This guide is based on the following evidence that I have already read and cross-checked:

- Your current thesis draft: `/Users/macos/Downloads/thesis_en_academic_minimal_revised_citation_fixed (3).tex`
- The defense requirement notice: `/Users/macos/Downloads/（update)华南师范大学阿伯丁数据科学与人工智能学院2026届本科生毕业论文答辩工作管理办法_副本.pdf`
- Core project documents:
  - `README.md`
  - `project_structure.md`
  - `thesis_outline.md`
  - `IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`
  - `IMPORTANT_FULL_PROJECT_CHRONICLE_2026-04-08.md`
  - `PROJECT_IMAGE_INVENTORY_2026-04-10.md`
  - `PROJECT_IMAGE_THESIS_PLACEMENT_GUIDE_2026-04-10.md`
- Core code and configuration:
  - `src/marinecadastre_ais_pipeline/cli.py`
  - `src/marinecadastre_ais_pipeline/common.py`
  - `src/marinecadastre_ais_pipeline/prepare.py`
  - `src/marinecadastre_ais_pipeline/trajectories.py`
  - `src/marinecadastre_ais_pipeline/clustering.py`
  - `src/marinecadastre_ais_pipeline/review.py`
  - `src/marinecadastre_ais_pipeline/training.py`
  - `src/marinecadastre_ais_pipeline/evaluation.py`
  - `configs/lalb_jun2024.yaml`
- Output evidence:
  - `data/outputs/lalb_2024_01` to `data/outputs/lalb_2024_12`
  - `data/outputs/_batch_logs`
  - `data/outputs/paper_figures_2024`
  - `data/outputs/prediction_showcases_2024`

The goal is therefore to give you a thesis-writing blueprint that is tightly aligned with the actual project, not a generic template.

---

## 2. The Official Constraints You Must Obey

From the defense requirement notice, the constraints that matter most for your thesis and later PPT are:

1. The thesis must be a full English thesis.
2. The defense PPT must also be in English.
3. The defense slot is short, around 15 minutes in total including presentation, demonstration, and Q&A.
4. Evaluation is not only about “having code”, but also about:
   - practical or theoretical significance,
   - a complete and reasonable technical route,
   - substantial implementation work,
   - familiarity with software engineering norms,
   - clarity and structure of the report,
   - quality and completeness of the system/results,
   - ability to answer questions clearly.

This means your thesis cannot be written like a long engineering diary. It must look like a focused academic argument supported by engineering evidence.

The most important implication is:

> Your thesis should tell one clear research story, while your code, logs, and outputs act as evidence for that story.

Not every script, not every backup run, and not every historical detour should enter the main text.

---

## 3. What This Project Is Actually About

After reading the thesis draft, code, configs, outputs, and result reports, the project can be summarized as follows.

### 3.1 One-sentence version

This thesis investigates whether AIS ship trajectory prediction in the LA/LB maritime area can be improved by first identifying route patterns through LCSS-based trajectory clustering and then training grouped sequence models instead of a single mixed global model.

### 3.2 One-paragraph thesis version

The project uses 2024 MarineCadastre AIS data in the San Pedro Bay / Los Angeles-Long Beach port area, performs point-level cleaning and filtering, reconstructs vessel trajectories from time-ordered AIS records, measures trajectory similarity with LCSS under spatial and temporal tolerances, applies spectral clustering to identify recurring route patterns, merges selected clusters into several higher-level route groups, and then trains sequence models to predict the next-step latitude, longitude, course over ground, and speed over ground. The core experimental question is whether grouped modelling on structurally similar trajectories outperforms a fair `global_selected` baseline trained on the same selected trajectories without group separation.

### 3.3 Defense version

I did not only build a prediction model. I built a full pipeline from AIS raw data to cleaned trajectories, clustering, manual group construction, grouped neural prediction, and annual comparison against a fair global baseline, in order to test when route-aware modelling helps and when it does not.

### 3.4 What the thesis is not about

You should not let the thesis drift into the following directions:

1. It is not a paper about real-time vessel tracking system deployment.
2. It is not a paper about a generic full-port digital twin platform.
3. It is not a paper proving that clustering always improves every neural model.
4. It is not a paper about “global model vs grouped model” on all possible usable trajectories.

The fourth point is especially important. In your project, `global_selected` is not “all available trajectories in the month”. It is the de-duplicated union of the trajectories already selected into `group_a`, `group_b`, and `group_c`. This is a fair-control baseline, not a universal global-all-data baseline. That distinction must stay consistent everywhere.

---

## 4. The Actual Technical Skeleton of the Project

Your codebase now has a stable and defensible pipeline. This is the backbone of the thesis.

### 4.1 End-to-end pipeline

The active workflow exposed by `src/marinecadastre_ais_pipeline/cli.py` is:

1. `prepare-raw`
2. `build-trajectories`
3. `cluster-trajectories`
4. `export-cluster-review`
5. `train-models`
6. `evaluate-models`

This is already thesis-friendly, because it naturally maps to the methodology chapters.

### 4.2 What each stage really does

#### Stage 1. Point-level preprocessing

Implemented mainly in `prepare.py`.

Main actions:

1. Read daily MarineCadastre AIS ZIP/CSV files.
2. Standardize fields such as `MMSI`, `BaseDateTime`, `LAT`, `LON`, `SOG`, `COG`, `Heading`, `VesselType`, `TransceiverClass`.
3. Remove rows with missing critical fields.
4. Filter by study-area bounding box.
5. Keep the configured transceiver class.
6. Repair or fill missing vessel type when lookup is available.
7. Drop rows with still-invalid vessel type.
8. Keep only configured vessel-type ranges.
9. Remove impossible or invalid speed values under the threshold rule.
10. Convert COG sentinel values to missing values.

Output form:

- filtered daily parquet files
- point-level summary JSON

#### Stage 2. Trajectory construction

Implemented mainly in `trajectories.py`.

Main actions:

1. Sort AIS points by vessel and time.
2. Split trajectories when time gaps exceed the configured threshold.
3. Split again when long missing-COG segments violate the quality rule.
4. Interpolate latitude, longitude, and speed.
5. Interpolate direction using sine/cosine form to avoid angular wrap-around artifacts.
6. Downsample to a uniform step interval.
7. Enforce minimum raw-point and minimum sequence-length constraints.
8. Project coordinates to UTM for metric-space distance computation.

Output form:

- monthly trajectory parquet
- trajectory summary JSON

#### Stage 3. Clustering

Implemented mainly in `clustering.py`.

Main actions:

1. Represent each trajectory in projected coordinates.
2. Generate candidate pairs using spatial-grid and directional screening.
3. Compute LCSS similarity under `epsilon` and `delta`.
4. Convert pairwise relations into a similarity matrix.
5. Estimate a cluster number using graph structure and minimum-size logic.
6. Run spectral clustering and label outliers / smaller structures.

Output form:

- clustered trajectory parquet
- cluster assignments and cluster statistics

#### Stage 4. Review export and group definition

Implemented mainly in `review.py`.

Main actions:

1. Export `cluster_summary.csv`.
2. Draw `cluster_map.png`.
3. Draw `representative_tracks.png`.
4. Create or refresh a `group_mapping.yaml` template.
5. Allow manual grouping of multiple clusters into broader route groups.

This is a key thesis feature. The thesis should explicitly show that clustering output is not blindly fed into the models; it is reviewed and organized into interpretable groups.

#### Stage 5. Model training

Implemented mainly in `training.py`.

Main actions:

1. Read grouped trajectories according to `group_mapping.yaml`.
2. Build the fair `global_selected` baseline when enabled.
3. Standardize features fold-wise.
4. Train recurrent sequence models with 5-fold cross-validation.
5. Save fold-level weights, scalers, histories, and manifests.
6. Support namespaced outputs so grouped and baseline runs can coexist.

Current model space evidenced in outputs:

- `lstm`
- `gru`
- `rnn`
- `bilstm`

#### Stage 6. Evaluation

Implemented mainly in `evaluation.py`.

Main actions:

1. Evaluate offline one-step prediction.
2. Evaluate online or rolling variants where applicable.
3. Compute:
   - position RMSE in meters,
   - COG RMSE in degrees,
   - SOG RMSE in knots,
   - normalized summary error.
4. Export trajectory-level metrics and group/month summaries.

Output form:

- `trajectory_metrics.csv`
- `evaluation_summary.csv`
- optional rolling summaries

---

## 5. What Evidence Already Exists in the Project

Your thesis is not short on evidence. The issue is not “lack of material”, but “how to select and distribute material”.

### 5.1 Formal monthly experimental coverage

The project currently has formal monthly outputs for:

- `lalb_2024_01` to `lalb_2024_12`

For all twelve months, the following items are present:

1. review output
2. `group_mapping.yaml`
3. `training_manifest.json`
4. `evaluation_summary.csv`

Also, the formal monthly `evaluation_summary.csv` files contain:

- four models: `lstm`, `gru`, `rnn`, `bilstm`
- four groups/scopes: `group_a`, `group_b`, `group_c`, `global`

This means the thesis has enough evidence to support:

1. month-level analysis,
2. model-level comparison,
3. grouped vs `global_selected` comparison,
4. annual aggregation.

### 5.2 Logs already available

The `_batch_logs` directory contains month-level and batch-level logs, including:

1. prepare-to-review master logs,
2. grouped training/evaluation logs,
3. `global_selected` baseline logs,
4. `gru` baseline logs,
5. `rnn` baseline logs.

These logs are useful as process evidence and reproducibility evidence, but they should not dominate the thesis main text. They belong mostly in appendices or in brief references when explaining experimental integrity.

### 5.3 Figure assets already available

The project already has a strong figure base:

1. Architecture figures in `data/outputs/paper_figures_2024/architecture`
2. Cluster-size figures for all 12 months
3. Loss-overview figures for all 12 months
4. A grouped-vs-global monthly RMSE summary figure
5. Three trajectory-level error boxplots
6. Review images for all 12 months
7. Prediction showcases for selected May/June trajectories

This is already enough to build:

1. the thesis main figures,
2. appendix figure atlases,
3. the later defense PPT.

### 5.4 Prediction showcase assets

`data/outputs/prediction_showcases_2024` contains six selected cases:

1. three cases from June 2024,
2. three cases from May 2024,
3. each including overlay, per-model comparison grid, and position-error curve.

These are especially useful for:

1. Chapter 6 focused-month explanation,
2. answering “what does better prediction look like visually?”,
3. building strong defense slides later.

---

## 6. The Cleanest Core Narrative for the Thesis

Before talking about chapter distribution, you should lock one stable narrative logic.

### 6.1 Recommended central research question

The best central question for the thesis is:

> Does trajectory-pattern-aware grouped sequence modelling improve AIS next-step ship trajectory prediction compared with a fair mixed-training baseline on the same selected trajectories?

This question is strong because it is:

1. narrow enough to be testable,
2. broad enough to justify the whole pipeline,
3. directly supported by your code and outputs,
4. consistent with the thesis title and current chapter structure.

### 6.2 Recommended thesis logic chain

The thesis should unfold in this order:

1. AIS prediction matters in congested port waters.
2. Raw AIS data are noisy and irregular, so careful preprocessing is required.
3. Vessel trajectories in a port are not homogeneous; they follow several route patterns.
4. LCSS plus spectral clustering can identify route structures better than treating all trajectories as one pool.
5. These clustered patterns can be consolidated into interpretable route groups.
6. Sequence models can then be trained either per group or on a pooled selected set.
7. The grouped-vs-global outcome is model-dependent rather than universally one-sided.
8. Therefore, the contribution is not only “a model”, but a route-aware prediction framework plus a nuanced annual evaluation.

### 6.3 The conclusion you should aim to prove

The most defensible final conclusion is not:

> Grouped training always beats global training.

The more accurate and stronger conclusion is:

> Route-aware grouped modelling is beneficial, but its benefit depends on model architecture; in this project it helps Bi-LSTM most stably, while LSTM can still benefit from pooled training on the same selected trajectories.

This conclusion is mature, honest, and more academically credible than an oversimplified “my method wins everywhere”.

---

## 7. Recommended Chapter Distribution Based on Your Current TeX Structure

Your current `.tex` file already has a very usable structure. Do not rebuild the thesis from scratch. Preserve the current chapter skeleton and strengthen each chapter with clearer content boundaries.

### 7.1 Recommended proportion by chapter

Assuming the main thesis body is the core focus, a good distribution is:

| Chapter | Suggested share | Main role |
| --- | ---: | --- |
| Chapter 1 Introduction | 10% to 12% | define problem, motivation, gap, contribution |
| Chapter 2 Theory and Method Framework | 12% to 15% | provide method rationale and system logic |
| Chapter 3 Data Preprocessing and Sample Construction | 10% to 12% | show data rigor and sample validity |
| Chapter 4 Clustering and Group Identification | 12% to 15% | prove route-pattern discovery is meaningful |
| Chapter 5 Grouped Prediction Models | 10% to 12% | explain model design and fair comparison setup |
| Chapter 6 Focused-Month Results | 10% to 12% | give detailed, interpretable evidence |
| Chapter 7 Annual Experiments and Comparison | 18% to 22% | deliver the main quantitative conclusion |
| Chapter 8 Conclusion and Future Work | 6% to 8% | summarize findings, limitations, and outlook |

The core chapters carrying the most weight should be:

1. Chapter 4
2. Chapter 6
3. Chapter 7

Chapter 7 should be the heaviest chapter, because the annual comparison is the strongest evidence that the method was tested systematically rather than selectively.

---

## 8. Chapter-by-Chapter Writing Blueprint

This is the most important part of the guide.

## 8.1 Chapter 1: Introduction

Current heading in your draft:

- `Introduction`

### Role of this chapter

This chapter should answer:

1. Why does AIS trajectory prediction matter?
2. Why is the LA/LB area a meaningful study area?
3. Why is “grouped modelling vs mixed modelling” a nontrivial research problem?
4. What exactly does this thesis contribute?

### What to keep

Keep the current overall structure:

1. background and significance,
2. research object and study area,
3. related work,
4. gaps,
5. objectives,
6. novelty,
7. pipeline and thesis structure.

This structure is already academically correct.

### What this chapter should emphasize

1. Port-area traffic is heterogeneous, not uniform.
2. AIS sequences are noisy and unevenly sampled.
3. Many studies focus on prediction models directly, but fewer build a full evidence chain from cleaned data to route-aware grouping to fair annual comparison.
4. Your work contributes both an engineering pipeline and an empirical comparison framework.

### What not to overdo

1. Do not place too many implementation details here.
2. Do not list too many parameter values here.
3. Do not write a mini literature review in every subsection.
4. Do not claim novelty too aggressively.

### Best writing strategy

Write Chapter 1 as a funnel:

1. large context: maritime traffic and prediction importance,
2. narrower context: AIS trajectory sequence modelling,
3. narrower context: route heterogeneity in port waters,
4. problem gap: mixed modelling may ignore route structure,
5. your response: clustering + grouping + fair global control,
6. thesis contribution and roadmap.

### Suggested paragraph logic

1. Paragraph 1: operational significance of maritime trajectory prediction.
2. Paragraph 2: AIS as the practical data source and its difficulties.
3. Paragraph 3: why LA/LB is a strong study area.
4. Paragraph 4: why route heterogeneity matters for prediction.
5. Paragraph 5: research gap in fair grouped-vs-global comparison.
6. Paragraph 6: thesis objective and contributions.

### Useful English sentence patterns

You can reuse patterns like:

1. “AIS-based vessel trajectory prediction has become increasingly important for traffic awareness, route management, and port-side operational planning.”
2. “However, raw AIS observations are irregular, noisy, and structurally heterogeneous across navigation contexts.”
3. “In dense port waters, trajectories do not form a single homogeneous process but rather several recurring route patterns.”
4. “This thesis therefore investigates whether route-aware grouped modelling can improve next-step prediction compared with a fair mixed-training baseline.”
5. “The contribution of this work lies not only in model comparison, but also in a complete pipeline from raw AIS preprocessing to annual evaluation.”

### Best figure or table for this chapter

Use one framework figure only, preferably:

- `data/outputs/paper_figures_2024/architecture/figure_2_1_overall_framework.png`

If a study-area map is available later, it can also appear here, but do not overload the chapter with visuals.

---

## 8.2 Chapter 2: Theoretical Foundations and Method Framework

Current heading in your draft:

- `Theoretical Foundations and Method Framework`

### Role of this chapter

This chapter should explain why your method is methodologically reasonable before you show the implementation.

### What this chapter must do

1. Explain AIS fields and why they matter.
2. Explain trajectory representation and irregular sampling challenges.
3. Explain why LCSS is preferred over alternatives such as DTW in this task.
4. Explain why spectral clustering is suitable after similarity-graph construction.
5. Explain why recurrent sequence models are appropriate.
6. Explain why grouped modelling and `global_selected` form a fair comparison pair.
7. Define the evaluation metrics.

### Best structure

Your current subsection structure is already good:

1. AIS data mechanism and key fields
2. spatio-temporal trajectory properties
3. trajectory construction and representation
4. similarity measures
5. spectral clustering and k estimation
6. recurrent neural models
7. grouped modelling and fair baseline
8. evaluation metrics

### Writing principle

This chapter should answer “why this method makes sense”, not “every line of code in detail”.

### Where to be concrete

Be concrete when you discuss:

1. what LCSS tolerates that Euclidean sequence matching may not,
2. why projected spatial coordinates are used,
3. why direction needs circular treatment,
4. how grouped and global settings isolate the effect of grouping.

### Where to stay abstract

Stay more abstract when describing:

1. the exact implementation of multiprocessing,
2. file naming and directory mechanics,
3. secondary utility functions,
4. backup scripts or historical reruns.

### Suggested key message by subsection

#### AIS fields

Key message:

AIS provides vessel identity, position, speed, and course, but these signals are incomplete and operationally noisy.

#### Trajectory representation

Key message:

Prediction depends on transforming irregular point observations into comparable, quality-controlled sequences.

#### LCSS

Key message:

LCSS is robust to small local misalignment and unequal sequence length, which fits noisy maritime trajectories better than strict pointwise alignment.

#### Spectral clustering

Key message:

Once trajectory similarity is represented as a graph, spectral clustering is a natural way to reveal route structure beyond simple centroid-based grouping.

#### Sequence models

Key message:

RNN-family models capture temporal dependencies in multivariate motion sequences, but their response to route heterogeneity may differ by architecture.

#### Fair baseline

Key message:

The `global_selected` baseline keeps the sample pool fixed, so the comparison isolates the effect of group separation instead of confounding it with sample coverage differences.

### Best figures for this chapter

Strong candidates:

1. `data/outputs/paper_figures_2024/architecture/figure_2_1_overall_framework.png`
2. `data/outputs/paper_figures_2024/architecture/figure_4_1_cluster_to_group_mapping.png`
3. `data/outputs/paper_figures_2024/architecture/figure_6_1_grouped_vs_global_selected.png`
4. `data/outputs/paper_figures_2024/architecture/figure_6_2_training_evaluation_flow.png`

You do not need all four in Chapter 2. Use one or two in the body and move the rest to Chapters 4 to 7.

---

## 8.3 Chapter 3: AIS Data Preprocessing and Trajectory Sample Construction

Current heading in your draft:

- `AIS Data Preprocessing and Trajectory Sample Construction`

### Role of this chapter

This chapter is where you prove that your experimental samples are not arbitrary. It should show that the data pipeline is rigorous and that the later modelling results are based on controlled inputs.

### What this chapter should include

1. study area and data source,
2. raw data structure,
3. quality issues,
4. cleaning and filtering logic,
5. segmentation and reconstruction,
6. interpolation and resampling,
7. feature construction,
8. monthly dataset formation.

### What to write in practical terms

You should explain:

1. where the AIS data come from,
2. why only a specific study-area bounding box is used,
3. why certain vessel types are retained,
4. why gap-based trajectory splitting is necessary,
5. why resampling to a fixed step is needed for model input,
6. why low-quality or too-short segments are removed.

### Important concrete evidence from the code

From `configs/lalb_jun2024.yaml` and the pipeline code, the following implementation details are valid evidence:

1. trajectory gap threshold: 120 seconds,
2. interpolation step: 1 second,
3. downsampling step: 120 seconds,
4. COG missing-ratio control,
5. minimum raw-point constraint,
6. minimum downsampled sequence length,
7. UTM projection for metric-space analysis.

You should not dump all config values in one table, but selected core parameters can be placed in:

1. a parameter table,
2. a short paragraph of methodological justification.

### Best writing logic

Write this chapter as a transformation chain:

1. noisy daily AIS points,
2. cleaned and filtered point set,
3. segmented vessel-specific trajectories,
4. interpolated and resampled sequences,
5. standardized samples ready for clustering and prediction.

### What figures or tables fit here

Best candidates:

1. one table of raw AIS fields and meanings,
2. one table of major cleaning rules,
3. one table of trajectory-construction parameters,
4. optionally one small pipeline figure if not already used earlier.

Do not overload this chapter with result figures. It is a data-preparation chapter, not an experiment-results chapter.

### Common mistake to avoid

Do not write Chapter 3 like a software manual. The reader needs methodological justification, not an operations guide.

---

## 8.4 Chapter 4: Trajectory Pattern Identification with LCSS and Spectral Clustering

Current heading in your draft:

- `Trajectory Pattern Identification with LCSS and Spectral Clustering`

### Role of this chapter

This chapter must prove that route patterns exist, that your clustering method identifies them meaningfully, and that the later route groups are grounded in evidence rather than arbitrary manual labeling.

### Why this chapter matters so much

If Chapter 4 is weak, then the entire grouped-modelling argument becomes weak. This chapter is the bridge between data preparation and predictive modelling.

### What this chapter should show

1. how similarity is computed,
2. why the chosen parameterization is reasonable,
3. how spectral clustering is applied,
4. what the cluster maps look like,
5. how representative tracks justify route pattern interpretation,
6. how cluster-level results are merged into higher-level groups,
7. how route structures vary across months.

### Best evidence to use

The strongest existing evidence is:

1. `cluster_map.png` for representative months,
2. `representative_tracks.png` for representative months,
3. `cluster_summary.csv`,
4. `group_mapping.yaml`,
5. annual cluster-size figures in `paper_figures_2024/cluster_sizes`.

### Which months should be shown in the main text

Based on the existing image guide and the current project state, the best months to emphasize in the body are:

1. January 2024
2. February 2024
3. June 2024

Why:

1. January and February are useful for explaining regrouping and structural complexity.
2. June is one of the most mature and interpretable focal months in the project.

Additional months such as March, October, and December can be mentioned selectively when discussing annual diversity or difficult/easier months.

### Strongest figure placement for Chapter 4

Recommended main-text figures:

1. `data/outputs/lalb_2024_01/review/cluster_map.png`
2. `data/outputs/lalb_2024_01/review/representative_tracks.png`
3. `data/outputs/lalb_2024_02/review/cluster_map.png`
4. `data/outputs/lalb_2024_02/review/representative_tracks.png`
5. `data/outputs/lalb_2024_06/review/cluster_map.png`
6. `data/outputs/lalb_2024_06/review/representative_tracks.png`
7. one or two cluster-size figures

The full 12-month review atlas should go to the appendix, not the main text.

### Writing strategy for the chapter

The key is not to merely say “the clustering looks good”. Instead, make three kinds of claims:

1. structural claim:
   the trajectories are not homogeneous and show repeated directional/spatial patterns;
2. methodological claim:
   LCSS plus spectral clustering is a reasonable tool to recover those structures;
3. modelling claim:
   the discovered structures justify grouped prediction later.

### How to describe the group-mapping step

Do not present group mapping as arbitrary manual relabeling.

Describe it as:

1. a review-based consolidation step,
2. based on cluster geometry, directionality, and operational similarity,
3. designed to create interpretable and sufficiently sized modelling groups.

### Best English sentence patterns

1. “The clustering stage reveals that monthly vessel trajectories in the study area do not form a single undifferentiated distribution.”
2. “Instead, several recurring route structures emerge, corresponding to distinct directional or operational patterns.”
3. “Representative-track panels further show that within-cluster geometric consistency is materially stronger than cross-cluster similarity.”
4. “These observations motivate the subsequent consolidation of multiple clusters into interpretable route groups for model training.”

### Common mistake to avoid

Do not turn Chapter 4 into a giant image album. Every figure shown in the body must support an explicit argument.

---

## 8.5 Chapter 5: Grouped Sequence Prediction Models

Current heading in your draft:

- `Grouped Sequence Prediction Models`

### Role of this chapter

This chapter explains the predictive setup and shows that the comparison is experimentally fair.

### What this chapter should make crystal clear

1. What are the inputs?
2. What are the outputs?
3. What does one-step prediction mean here?
4. How are `lstm`, `gru`, `rnn`, and `bilstm` used?
5. How is grouped training implemented?
6. How is `global_selected` implemented?
7. Why is the comparison fair?
8. How are training stability and fold outputs managed?

### Best logic

This chapter should move from task definition to experimental fairness:

1. define sequence input and target,
2. introduce models,
3. define grouped training,
4. define `global_selected`,
5. define cross-validation and optimization,
6. define stored outputs and reproducibility.

### What to emphasize

The most important methodological point in this chapter is fairness of comparison. You should explicitly say:

1. grouped models train on separated route groups,
2. `global_selected` trains on the union of the same selected trajectories,
3. therefore the comparison isolates the grouping effect rather than changing the sample pool.

### What to minimize

Do not spend too much space on:

1. every implementation utility,
2. filesystem details,
3. all optional training modes,
4. historical training namespaces unless needed for reproducibility notes.

### Best figure or table candidates

1. `data/outputs/paper_figures_2024/architecture/figure_5_1_model_comparison_framework.png`
2. `data/outputs/paper_figures_2024/architecture/figure_6_1_grouped_vs_global_selected.png`
3. one model-setting table
4. one training/evaluation-flow figure

### Good wording for fairness

Use language like:

1. “The baseline in this thesis is not a fully unrestricted global model.”
2. “Instead, it is a fair-control `global_selected` setting built from the de-duplicated union of the trajectories already selected into the grouped experiment.”
3. “This design keeps the sample pool fixed and isolates the influence of grouped versus mixed training.”

### Common mistake to avoid

Do not describe `global_selected` loosely as “the global model” without qualification. That wording can trigger questions in defense.

---

## 8.6 Chapter 6: Focused-Month Experimental Results

Current heading in your draft:

- `Focused-Month Experimental Results`

### Role of this chapter

This chapter gives the reader a detailed, interpretable, close-range view before the larger annual summary. It should answer:

1. What happens in a representative month?
2. How do the groups look?
3. How do different models behave within a controlled monthly setting?
4. What do good and bad predictions look like visually?

### Best choice of focal month

June 2024 is the strongest focal month because:

1. it is one of the most mature experimental months in the project,
2. there are strong review figures,
3. there are dedicated prediction-showcase assets,
4. it has historical depth in the project narrative.

If you want a second focal month for contrast, use January or February, but keep June as the central case.

### What this chapter should contain

1. month setup,
2. clustering and grouping outcome,
3. grouped results per model,
4. grouped-vs-global monthly comparison,
5. trajectory-level error distribution,
6. convergence and loss curves,
7. prediction-case visualization.

### Best existing evidence

1. June review figures:
   - `data/outputs/lalb_2024_06/review/cluster_map.png`
   - `data/outputs/lalb_2024_06/review/representative_tracks.png`
2. June loss overview:
   - `data/outputs/paper_figures_2024/history/lalb_2024_06_loss_overview.png`
3. trajectory-metrics boxplots:
   - `position_rmse_m_grouped_vs_global_boxplot.png`
   - `cog_rmse_deg_grouped_vs_global_boxplot.png`
   - `sog_rmse_knots_grouped_vs_global_boxplot.png`
4. prediction showcases from May/June:
   - overlay,
   - comparison grid,
   - position-error curves.

### What Chapter 6 should achieve rhetorically

Chapter 6 should make the method feel concrete and believable. It should let the reader see:

1. what kinds of routes are being modelled,
2. how prediction errors distribute,
3. which model tracks the real path better,
4. why grouped modelling can help in some structures.

### Best way to use prediction-showcase figures

Do not show too many cases. Use:

1. one low-error case,
2. one median case,
3. one high-error case.

That is enough to show:

1. stable-following behavior,
2. normal-case behavior,
3. failure-mode behavior.

### Best English sentence patterns

1. “The focused-month analysis provides a more interpretable view of how route grouping affects prediction quality at the trajectory level.”
2. “Visual inspection confirms that the better-performing models not only reduce average error but also track the route geometry more faithfully.”
3. “The selected cases further show that performance differences are not purely numerical; they are visible in path adherence and drift behavior.”

### Common mistake to avoid

Do not repeat Chapter 7 in miniature. Chapter 6 is for detailed interpretation, not for the final annual verdict.

---

## 8.7 Chapter 7: Annual Experiments and the `global_selected` Comparison

Current heading in your draft:

- `Annual Experiments and the global_selected Comparison`

### Role of this chapter

This is the main quantitative chapter and should carry the core conclusion of the thesis.

### What this chapter must prove

1. the method was tested across the year rather than on one convenient month,
2. grouped-vs-global effects are systematic enough to analyze,
3. the outcome depends on model architecture,
4. the thesis conclusion is based on annual evidence rather than isolated examples.

### Best structure

Your current structure is already appropriate:

1. experimental setup,
2. grouped results on formal months,
3. `global_selected` results on formal months,
4. model-wise comparison,
5. sample-weighted comparison,
6. mechanism analysis,
7. engineering value and limitations.

### The strongest single figure in the whole thesis

Use this figure prominently:

- `data/outputs/paper_figures_2024/rmse/grouped_vs_global_monthly_rmse.png`

This is probably the most important results figure in the project because it directly visualizes the grouped-versus-global comparison over time and across models.

### What the argument in Chapter 7 should be

The argument should proceed in this order:

1. monthly results vary,
2. but meaningful structure still appears,
3. LSTM often benefits from pooled selected training,
4. Bi-LSTM benefits more stably from grouped training,
5. GRU and RNN are intermediate or mixed,
6. therefore grouped modelling is useful but architecture-dependent.

### How to handle exact numbers

You currently have multiple places where annual numbers are referenced:

1. the thesis draft abstract and introduction,
2. `IMPORTANT_GLOBAL_SELECTED_BASELINE_VS_GROUPED_FULL_REPORT_2026-04-07.md`,
3. the current monthly `evaluation_summary.csv` files,
4. generated figure source CSVs.

Before final thesis freeze, you must unify these into one authoritative number source. This is important because different documents appear to use slightly different aggregation scopes or calculation snapshots.

Use one final calculation rule and then update:

1. abstract,
2. introduction,
3. Chapter 7 tables,
4. conclusion.

### The right style of interpretation

Avoid simplistic interpretation like:

1. “grouped is better, therefore clustering works”
2. “global is better, therefore grouping is unnecessary”

Prefer:

1. “The annual evidence suggests that grouping changes the learning problem in a model-dependent way.”
2. “Architectures with stronger contextual representation may benefit more from route-specific specialization.”
3. “Simpler or lower-capacity settings may instead gain from sample pooling.”

### Mechanism-analysis subsection guidance

#### Why LSTM leans global

Possible line of explanation:

1. pooled selected data may help compensate for limited representation power,
2. mixing similar-but-not-identical trajectories may still supply useful variation,
3. the model may benefit more from sample quantity than from route separation.

#### Why Bi-LSTM benefits more from grouped training

Possible line of explanation:

1. stronger sequence representation can exploit the reduced structural heterogeneity inside groups,
2. grouped data may reduce conflicting motion patterns,
3. this may allow Bi-LSTM to learn more stable route-specific dynamics.

#### Why GRU and RNN are intermediate

Possible line of explanation:

1. they partially benefit from reduced heterogeneity,
2. but their expressive characteristics do not translate that benefit as strongly or consistently as Bi-LSTM.

### Best supporting figures

1. `grouped_vs_global_monthly_rmse.png`
2. three trajectory-metrics boxplots
3. one or two representative loss-overview figures
4. optional selected monthly cluster-size figures to explain difficult months

### Common mistake to avoid

Do not let Chapter 7 become only a table dump. Every table or chart should be tied to a clear interpretive statement.

---

## 8.8 Chapter 8: Conclusion and Future Work

Current heading in your draft:

- `Conclusion and Future Work`

### Role of this chapter

This chapter should close the argument, not reopen it.

### What to include

1. main findings,
2. contributions,
3. limitations,
4. future work.

### How to summarize correctly

Summarize at three levels:

1. pipeline level:
   you built a complete AIS-to-prediction framework;
2. methodological level:
   route-aware grouping is meaningful and experimentally testable;
3. empirical level:
   the benefit of grouped modelling depends on model architecture.

### Good limitations to state

1. the fair baseline is `global_selected`, not a universal all-trajectory global model;
2. grouping still contains a human review/consolidation step;
3. the study area is geographically specific;
4. the evaluation is one-step prediction oriented;
5. model space, although nontrivial, is still limited to several recurrent architectures.

These limitations are not weaknesses to hide. They are signs of academic honesty.

### Good future-work directions

1. automate the group-consolidation step,
2. test true all-data global baselines,
3. expand to transformer-like or attention-based models,
4. extend to multi-step forecasting with stricter deployment scenarios,
5. compare across other ports or time spans.

### Common mistake to avoid

Do not introduce new major results in the conclusion.

---

## 9. What to Do with the Appendices

Your current draft includes:

1. `User Manual`
2. `Maintenance Manual`

These are acceptable if your program-oriented thesis format expects software documentation, but they should not overshadow the research body.

### Recommendation

Keep them, but treat them as appendices rather than part of the intellectual core.

### What the appendices should contain

Good appendix content:

1. environment and dependencies,
2. input/output directory explanation,
3. run commands,
4. key config fields,
5. main output file descriptions,
6. maintenance and troubleshooting notes,
7. extended figure atlas,
8. selected logs or batch-run evidence.

### What should stay out of the appendices unless explicitly required

1. full code listings,
2. huge raw log dumps,
3. repetitive tables with no interpretive value.

Remember:

The main thesis proves the research argument. The appendices prove the project is engineered and reproducible.

---

## 10. Recommended Figure Distribution

You already have enough figures for a strong thesis. The key is selection discipline.

### 10.1 Recommended main-text figures

The body should probably contain around 10 to 16 figures, not dozens.

Strong main-text set:

1. overall framework figure
2. one grouped-vs-global methodological figure
3. January cluster map
4. January representative tracks
5. February cluster map
6. February representative tracks
7. June cluster map
8. June representative tracks
9. one or two cluster-size figures
10. June loss overview
11. grouped-vs-global monthly RMSE summary
12. position RMSE boxplot
13. COG RMSE boxplot
14. SOG RMSE boxplot
15. one prediction showcase overlay/grid case
16. optional second prediction showcase or result-logic figure

### 10.2 Recommended appendix figures

Move to appendix:

1. all remaining monthly `cluster_map.png` figures,
2. all remaining monthly `representative_tracks.png` figures,
3. all 12 cluster-size figures if not all used in the body,
4. all 12 loss-overview figures if not all used in the body,
5. historical backup review figures,
6. extra prediction showcases.

### 10.3 Figure-selection principle

Every main-text figure should do one of only three jobs:

1. explain the method,
2. prove route structure,
3. prove the final empirical conclusion.

If a figure does none of these, it belongs in the appendix.

---

## 11. Recommended Table Distribution

You also need a controlled table strategy.

### Best tables for the main text

1. AIS field definition table
2. main preprocessing and trajectory-construction parameter table
3. key clustering parameter table
4. model and training setting table
5. focal-month grouped results table
6. annual model-wise comparison table
7. final sample-weighted summary table

### Tables that should not become too large

Avoid putting the following as giant main-text tables:

1. all monthly raw outputs for every metric and every group,
2. every fold result,
3. every trajectory-level metric row,
4. every log summary.

Those should be summarized in the body and preserved in appendices or referenced from project files if needed.

---

## 12. How to Write Each Section So It Reads Like a Thesis, Not a Project Note

This section is about style and distribution of content inside paragraphs.

### 12.1 The four-step paragraph pattern

For most methodology and result paragraphs, use:

1. claim,
2. evidence,
3. interpretation,
4. transition.

Example pattern:

1. “Monthly trajectories show clear route heterogeneity in the LA/LB study area.”
2. “This is visible in the cluster maps and representative-track panels for January, February, and June.”
3. “The observed separation suggests that mixed training may force one model to absorb multiple motion regimes.”
4. “This motivates the grouped prediction design in the next chapter.”

### 12.2 A good subsection should answer one question only

Examples:

1. “Why LCSS?”
2. “How are trajectories reconstructed?”
3. “What do the clusters look like?”
4. “How is `global_selected` defined?”
5. “Which model benefits most from grouping?”

If one subsection is trying to answer three different questions, it will become scattered.

### 12.3 Prefer interpretation over raw description

Bad style:

1. “Figure X shows results for month Y.”

Better style:

1. “Figure X shows that month Y contains several spatially separated route structures, which supports the need for group-specific modelling.”

### 12.4 Write transitions intentionally

At the end of each section, write one or two sentences that explicitly bridge to the next chapter or subsection.

Examples:

1. “Having established how monthly samples are constructed, the thesis next turns to route-pattern discovery.”
2. “Once cluster structures are identified and consolidated, the next step is to define the grouped prediction task.”
3. “The focused-month results provide local intuition; the next chapter tests whether these observations persist across the full year.”

---

## 13. What You Should Explicitly Avoid Saying

These are high-risk phrasing mistakes.

### 13.1 Do not say grouped always wins

The evidence does not support that.

### 13.2 Do not call `global_selected` a universal full global baseline

That is inaccurate.

### 13.3 Do not pretend all four models behave the same way

They do not. The architecture-dependent outcome is one of the thesis’s strongest findings.

### 13.4 Do not let June-only observations stand in for the whole year

June is useful for detailed interpretation, but the thesis conclusion must come from the annual chapter.

### 13.5 Do not mix historical and formal runs without warning

You have:

1. historical June and July runs,
2. reruns,
3. monthly formal 2024 outputs,
4. later baseline supplements.

When citing evidence, make clear whether it is:

1. focal-month history,
2. formal annual output,
3. process record,
4. appendix evidence.

---

## 14. Consistency Checks You Must Complete Before the Final Thesis Is Frozen

This section is critical.

### 14.1 Unify the authoritative result numbers

You currently have slightly different annual numeric snapshots across:

1. the thesis draft,
2. result-summary markdown reports,
3. monthly summary CSVs,
4. generated figure source CSVs.

Before final submission, choose one calculation source and update everything else.

### 14.2 Unify the experimental scope description

Check that every chapter consistently answers:

1. Are you discussing all 12 months or only March to December in that specific paragraph?
2. Are January and February presented as regrouped rerun evidence or as part of the final full-year experiment?

### 14.3 Unify model-set wording

Some project phases emphasized:

1. `lstm`,
2. `bilstm`,
3. later supplementary `gru`,
4. later supplementary `rnn`.

If the final thesis presents four models, then Introduction, Method, Results, and Conclusion must all reflect that consistently.

### 14.4 Unify terminology

Make these terms stable everywhere:

1. `grouped training`
2. `global_selected baseline`
3. `focused-month analysis`
4. `annual sample-weighted comparison`
5. `next-step prediction`

### 14.5 Unify figure references

Once figure numbering is fixed, recheck:

1. chapter references,
2. appendix references,
3. captions,
4. in-text discussion.

---

## 15. Recommended Writing Order from Now On

Do not write linearly from Chapter 1 to Chapter 8. That is inefficient.

### Best writing order

1. Lock Chapter 7 first.
   Reason: it contains the final result logic and forces metric consistency.
2. Then strengthen Chapter 4.
   Reason: it justifies grouping.
3. Then write or refine Chapter 6.
   Reason: it gives interpretable examples and visuals.
4. Then polish Chapter 5.
   Reason: it clarifies fair comparison design.
5. Then polish Chapter 3.
   Reason: it secures data rigor.
6. Then rewrite Chapter 1 to match the now-final story.
7. Then write Chapter 8 last.
   Reason: conclusions should follow the final locked narrative.

This order is much safer than starting with the Introduction.

---

## 16. A Practical Chapter-by-Chapter Evidence Map

This section maps claims to project evidence.

| Claim you want to make | Best evidence source |
| --- | --- |
| AIS data are noisy and need structured cleaning | `prepare.py`, config rules, monthly summary JSONs |
| Irregular AIS points can be transformed into usable trajectories | `trajectories.py`, trajectory summary outputs |
| Route patterns exist and are not homogeneous | monthly `cluster_map.png`, `representative_tracks.png` |
| Cluster-level route structure is interpretable | `cluster_summary.csv`, representative tracks, `group_mapping.yaml` |
| Grouped modelling is a justified experimental design | Chapter 4 outputs plus `training.py` grouped/global logic |
| The baseline is fair because the sample pool is fixed | `training.py`, monthly `training_manifest.json`, result report |
| The model behavior differs by architecture | monthly `evaluation_summary.csv`, RMSE summary figure, annual report |
| The results are not based on a single month | `lalb_2024_01` to `lalb_2024_12` outputs |
| Training behavior is stable enough to interpret | monthly `loss_overview.png` figures |
| Better prediction is visible, not only numeric | prediction-showcase overlays and error curves |

Use this table as a discipline tool: every major claim in the thesis should have an explicit evidence source behind it.

---

## 17. How This Thesis Should Connect to the Later Defense PPT

You said you will later build the defense PPT from the thesis and PPT template. This planning document should already prepare that step.

### The defense should inherit the thesis logic

The later PPT should follow this exact flow:

1. problem and significance,
2. study area and data,
3. pipeline overview,
4. clustering and grouping,
5. grouped vs `global_selected` design,
6. focused-month examples,
7. annual results,
8. conclusion and contribution.

### The thesis should therefore be written with slide extraction in mind

That means:

1. keep one clear figure per major idea,
2. keep one clear conclusion sentence per major section,
3. avoid over-fragmented subsection logic,
4. avoid inconsistent terminology.

### What later defense questions are likely

Prepare for these:

1. Why LA/LB?
2. Why LCSS rather than another similarity measure?
3. Why spectral clustering?
4. Why is `global_selected` fair?
5. Why does LSTM sometimes prefer global mixed training?
6. Why does Bi-LSTM benefit more from grouping?
7. How much of the grouping is manual?
8. What are the limitations of the current system?

If Chapter 2, Chapter 4, and Chapter 7 are written clearly, these questions become much easier to answer.

---

## 18. The Most Important Strategic Advice

If you remember only one thing from this document, remember this:

> The thesis should not try to prove that every part of the project is equally important. It should prove one central argument using only the parts of the project that best support that argument.

In your case, the central argument is:

1. AIS trajectory prediction in port waters is structurally heterogeneous.
2. Clustering and group construction give a route-aware way to organize that heterogeneity.
3. Grouped modelling is therefore a meaningful alternative to pooled training.
4. Annual evidence shows that the benefit is real but architecture-dependent.

Everything that does not strengthen this chain should be compressed, moved to the appendix, or removed from the main body.

---

## 19. Immediate Next Actions Recommended

The best next writing actions are:

1. Freeze one authoritative annual-results table and update all conflicting numbers.
2. Decide the exact main-text figure list.
3. Lock the wording of `global_selected`.
4. Rewrite Chapter 7 around the annual comparison figure and one final weighted summary table.
5. Rewrite Chapter 4 around January, February, and June.
6. Use June as the focal case in Chapter 6 with one to three showcase trajectories.
7. Rewrite the abstract and introduction only after the result narrative is frozen.

If you follow this sequence, the thesis will become much more coherent, and the later PPT will also be easier to build from it.

