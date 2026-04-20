# Algorithm Visualization Mermaid Drafts

These diagrams are designed for thesis figures, defense slides, and project explanations.

## 1. Full Pipeline

```mermaid
flowchart LR
    A[Raw AIS point data] --> B[Point cleaning and filtering]
    B --> C[Trajectory reconstruction]
    C --> D[LCSS similarity matrix]
    D --> E[Spectral clustering]
    E --> F[Review figures and group_mapping]
    F --> G1[Grouped training]
    F --> G2[global_selected training]
    G1 --> H[Model evaluation]
    G2 --> H
    H --> I[Monthly summaries and annual comparison]
```

## 2. Cluster To Group Mapping

```mermaid
flowchart LR
    T[Trajectory set] --> C0[cluster_0]
    T --> C1[cluster_1]
    T --> C2[cluster_2]
    T --> C3[cluster_3]
    T --> Cn[...]

    C0 --> GA[group_a]
    C1 --> GB[group_b]
    C2 --> GC[group_c]
    C3 --> GA
    Cn --> GB
```

## 3. Grouped vs global_selected

```mermaid
flowchart TD
    A[Same selected trajectory pool] --> B1[Grouped setting]
    A --> B2[global_selected setting]

    B1 --> C1[group_a]
    B1 --> C2[group_b]
    B1 --> C3[group_c]

    C1 --> D1[Train model]
    C2 --> D2[Train model]
    C3 --> D3[Train model]

    B2 --> E[Merge selected trajectories]
    E --> F[Train one global model]

    D1 --> G[Compare prediction performance]
    D2 --> G
    D3 --> G
    F --> G
```

## 4. Four-Model Comparison

```mermaid
flowchart LR
    A[Historical AIS sequence] --> B1[RNN]
    A --> B2[LSTM]
    A --> B3[GRU]
    A --> B4[Bi-LSTM]

    B1 --> C1[Next-step lat lon COG SOG]
    B2 --> C2[Next-step lat lon COG SOG]
    B3 --> C3[Next-step lat lon COG SOG]
    B4 --> C4[Next-step lat lon COG SOG]
```

## 5. Prediction Showcase Logic

```mermaid
flowchart LR
    A[Saved monthly model weights] --> B[Select representative trajectories]
    B --> C[Reconstruct one-step-ahead predictions]
    C --> D1[Overlay figure]
    C --> D2[Four-panel model grid]
    C --> D3[Stepwise position error curve]
```

## 6. Recommended Use

- Figure 1: use `Full Pipeline` in Chapter 1 or the defense introduction.
- Figure 2: use `Cluster To Group Mapping` in the clustering/method chapter.
- Figure 3: use `Grouped vs global_selected` in the experiment design chapter.
- Figure 4: use `Four-Model Comparison` before presenting results.
- Figure 5: use `Prediction Showcase Logic` when explaining how the qualitative plots were generated.
