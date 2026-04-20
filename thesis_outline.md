# Thesis Outline

Abstract  
Abstract (English)  
Table of Contents  
List of Figures  
List of Tables  
Notation (optional)

Chapter 1 Introduction

1.1 Research background and motivation  
1.2 Study object, study area, and problem definition  
1.3 Literature review  
1.3.1 AIS-driven ship trajectory prediction  
1.3.2 Trajectory similarity measurement and clustering  
1.3.3 Deep learning methods such as RNN, LSTM, GRU, and Bi-LSTM  
1.3.4 Grouped modelling versus global modelling  
1.4 Research gaps  
1.5 Research content and objectives  
1.6 Main contributions  
1.7 Technical roadmap and thesis structure

Chapter 2 Theoretical Foundation and Overall Framework

2.1 AIS mechanism and key fields  
2.2 Spatiotemporal characteristics of trajectory data  
2.3 Trajectory construction and representation  
2.4 Trajectory similarity measures  
2.4.1 DTW  
2.4.2 LCSS  
2.4.3 Why LCSS is used in this work  
2.5 Spectral clustering and cluster-count determination  
2.6 Sequence prediction models  
2.6.1 RNN  
2.6.2 LSTM  
2.6.3 GRU  
2.6.4 Bi-LSTM  
2.7 Grouped modelling and the `global_selected` fair baseline  
2.8 Evaluation metrics and experimental principles

Chapter 3 AIS Preprocessing and Trajectory Sample Construction

3.1 Study area and data source  
3.2 Raw AIS structure and quality assessment  
3.3 Point-level cleaning and filtering rules  
3.3.1 Outlier removal  
3.3.2 Missing-value handling  
3.3.3 Duplicate-point handling  
3.3.4 Optional vessel-type field treatment  
3.4 Trajectory segmentation and reconstruction  
3.5 Interpolation, resampling, and fixed-length sequence construction  
3.6 Input feature design and standardisation  
3.7 Monthly experimental dataset construction  
3.8 Chapter summary

Chapter 4 Ship Trajectory Pattern Identification with LCSS and Spectral Clustering

4.1 Overall clustering strategy  
4.2 Similarity matrix construction and parameter search  
4.3 Spectral clustering workflow and cluster-count selection  
4.4 Cluster export and review mechanism  
4.5 Visual pattern analysis  
4.5.1 `cluster_map` analysis  
4.5.2 `representative_tracks` analysis  
4.6 Principles for constructing `group_mapping`  
4.7 January and February 2024 group revision analysis  
4.8 Summary of 2024 trajectory pattern identification results  
4.9 Chapter summary

Chapter 5 Group-Based Ship Trajectory Prediction Models

5.1 Problem definition and forecasting target  
5.2 Input and output variable design  
5.3 Overall framework of four sequence models and control experiments  
5.4 RNN model  
5.5 LSTM model  
5.6 GRU model  
5.7 Bi-LSTM model  
5.8 `global_selected` baseline and fair grouped comparison  
5.9 Training strategy  
5.9.1 Five-fold cross-validation  
5.9.2 Early stopping  
5.9.3 Batch size and epoch settings  
5.9.4 Namespaced outputs and result-merging logic  
5.10 Experimental environment and output organisation  
5.11 Chapter summary

Chapter 6 Key-Month Experiments and Model Performance Analysis

6.1 Rationale for selecting key months and experiment setup  
6.2 Clustering and grouping analysis  
6.3 Overall grouped-model performance  
6.4 Comparison among RNN, LSTM, GRU, and Bi-LSTM  
6.5 Trajectory-level error distribution and representative cases  
6.6 Training convergence and loss curves  
6.7 Chapter summary

Chapter 7 Full-Year 2024 Experiments and Global Baseline Comparison

7.1 Full-year monthly experiment design  
7.2 Grouped monthly results  
7.3 `global_selected` monthly results  
7.4 Monthly grouped-versus-global comparison across four models  
7.5 Sample-size-weighted annual comparison  
7.6 January and February 2024 regrouping reruns  
7.7 Mechanism analysis of grouping effects by model  
7.7.1 Why LSTM and GRU may benefit from the global setting  
7.7.2 Why RNN and Bi-LSTM may benefit from grouped training  
7.8 Engineering value and method limitations  
7.9 Chapter summary

Chapter 8 Conclusions and Future Work

8.1 Main conclusions  
8.2 Summary of contributions  
8.3 Limitations  
8.4 Future work

References

Suggested appendices:

- Appendix A Key configuration files
- Appendix B Monthly `group_mapping` summary for 2024
- Appendix C Additional four-model results and monthly comparison tables
- Appendix D Output-file and figure index
