# Thesis Terminal Screenshot Placement Notes

This note maps terminal-stage screenshots to suitable positions in the thesis file:

- Thesis file: `/Users/macos/Downloads/最终/thesis_en_academic_minimal_revised_citation_fixed__3_12month_fixed.tex`
- Relevant screenshots:
  - `/Users/macos/Downloads/论文图片/iCopy_2026_04_19_15_56_40.png` (`prepare-raw`)
  - `/Users/macos/Downloads/论文图片/iShot_2026-04-19_16.04.38.png` (`build-trajectories`)
  - `/Users/macos/Downloads/论文图片/iCopy_2026_04_19_16_06_26.png` (`cluster-trajectories`)

## Recommendation Summary

Do not scatter all terminal screenshots into the main analytical chapters. They are useful for reproducibility, but they are weaker than algorithm diagrams, cluster maps, representative tracks, loss curves, and result plots as core evidence. The strongest arrangement is:

1. Put one clustering-stage terminal screenshot in the main text.
2. Put preprocessing and trajectory-building terminal screenshots in the appendix user manual.
3. If you want all three kept together, make them one appendix figure with three subpanels rather than three separate main-text figures.

## Best Placement by Screenshot

### 1. `prepare-raw` screenshot

File:

- `/Users/macos/Downloads/论文图片/iCopy_2026_04_19_15_56_40.png`

Best location:

- Appendix `User Manual`, section `A Simple Monthly Run`
- In the current thesis, this is around the chapter:
  - `\chapter{User Manual\label{app:user}}`
  - `\section{A Simple Monthly Run}`

Reason:

- The screenshot demonstrates practical execution and log output.
- It supports reproducibility, but it does not add methodological evidence beyond what Chapter 3 already explains in prose.
- It fits naturally after the paragraph describing Step 1 (`prepare-raw`).

Fallback main-text location:

- Chapter `AIS Data Preprocessing and Trajectory Sample Construction`
- After `\section{Monthly Dataset Construction}`

Use only if you want one visible “engineering implementation” figure in the core body.

### 2. `build-trajectories` screenshot

File:

- `/Users/macos/Downloads/论文图片/iShot_2026-04-19_16.04.38.png`

Best location:

- Appendix `User Manual`, section `A Simple Monthly Run`
- Place it immediately after the Step 2 paragraph (`build-trajectories`)

Reason:

- This screenshot is operational rather than analytical.
- The main body already explains segmentation, interpolation, and downsampling in Chapter 3.
- It works well as evidence that the stage was executed successfully and wrote `trajectories.parquet`.

Fallback main-text location:

- Chapter `AIS Data Preprocessing and Trajectory Sample Construction`
- After `\section{Monthly Dataset Construction}`

If used in the main body, combine it with the `prepare-raw` screenshot as one compact figure called something like “Example terminal execution of the June 2024 preprocessing pipeline”.

### 3. `cluster-trajectories` screenshot

File:

- `/Users/macos/Downloads/论文图片/iCopy_2026_04_19_16_06_26.png`

Best location:

- Main text, Chapter `Trajectory Pattern Identification with LCSS and Spectral Clustering`
- Most suitable insertion point:
  - after `\section{Similarity Matrix Construction and Parameter Choice}`, or
  - after `\section[Spectral Clustering Pipeline and k Estimation]{Spectral Clustering Pipeline and $k$ Estimation}`

Reason:

- This screenshot contains technically meaningful information:
  - selected clustering parameters,
  - estimated `k`,
  - concrete execution evidence for the June case-study month.
- It reinforces the parameter-setting discussion more directly than the other two screenshots.

Secondary location:

- Chapter `Case Study: June 2024 and Annual Error Distributions`
- `\section{Month Selection and Setup}`

This also works if you want to present June as the workflow-demonstration month.

## Final Layout I Recommend

If you want the thesis to stay academically clean while still looking richer:

- Main text:
  - keep only the `cluster-trajectories` terminal screenshot
- Appendix user manual:
  - include `prepare-raw`
  - include `build-trajectories`

That gives you:

- one implementation screenshot in the methodological core,
- two execution screenshots in the reproducibility appendix,
- no overload of terminal images in the central argument chapters.

## Suggested Figure Titles

For the appendix:

- `Example terminal log for June 2024 point-level preprocessing`
- `Example terminal log for June 2024 trajectory construction`

For the main text:

- `Example terminal log showing June 2024 clustering parameter selection`

## Suggested Short Captions

### Appendix caption for `prepare-raw`

`Example terminal output for the June 2024 prepare-raw stage. The log shows point-level AIS filtering running successfully and writing filtered daily parquet files to the isolated capture directory.`

### Appendix caption for `build-trajectories`

`Example terminal output for the June 2024 build-trajectories stage. The log shows the trajectory-construction process completing and writing the monthly trajectories.parquet file.`

### Main-text caption for `cluster-trajectories`

`Example terminal output for the June 2024 cluster-trajectories stage. The log records the selected LCSS-spectral-clustering parameter set and shows the clustering run completing under the formal monthly configuration.`

## Ready-to-Paste LaTeX Snippet

### Appendix version for `prepare-raw`

```tex
\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{/Users/macos/Downloads/论文图片/iCopy_2026_04_19_15_56_40.png}
\caption{Example terminal output for the June 2024 \texttt{prepare-raw} stage. The log shows point-level AIS filtering running successfully and writing filtered daily parquet files to the isolated capture directory.}
\label{fig:jun-prepare-terminal}
\end{figure}
```

### Appendix version for `build-trajectories`

```tex
\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{/Users/macos/Downloads/论文图片/iShot_2026-04-19_16.04.38.png}
\caption{Example terminal output for the June 2024 \texttt{build-trajectories} stage. The log shows the trajectory-construction process completing and writing the monthly \texttt{trajectories.parquet} file.}
\label{fig:jun-build-terminal}
\end{figure}
```

### Main-text version for `cluster-trajectories`

```tex
\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{/Users/macos/Downloads/论文图片/iCopy_2026_04_19_16_06_26.png}
\caption{Example terminal output for the June 2024 \texttt{cluster-trajectories} stage. The log records the selected LCSS-spectral-clustering parameter set and shows the clustering run completing under the formal monthly configuration.}
\label{fig:jun-cluster-terminal}
\end{figure}
```
