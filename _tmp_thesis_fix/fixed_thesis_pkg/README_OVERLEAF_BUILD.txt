Aberdeen bilingual thesis package: build notes

Recommended Overleaf compiler
- XeLaTeX

Recommended compile sequence
1. XeLaTeX
2. BibTeX
3. XeLaTeX
4. XeLaTeX

Main source files
- thesis_cn_fixed.tex
- thesis_en_fixed.tex

Template compatibility notes
- The package uses the official Aberdeen shield file: abdnshield.pdf
- The class file abdnthesis.cls has been minimally patched so XeLaTeX/Overleaf loads graphicx correctly and does not fall back to the old png-based path.

Current content scope
- Data preparation covers January to December 2024.
- The formal comparative argument in the main body uses the stable months from March to December 2024.
- January and February are retained only as brief mapping-quality diagnostics and are not used as the main evidential basis.

Figures kept in the main package
- June review figures for the clustering chapter
- June cluster-size and loss figures for the focused-month chapter
- Stable-month (March to December) grouped-vs-global RMSE figure
- Stable-month trajectory-metric boxplots

If Overleaf shows stale warnings
- Clear auxiliary files and recompile from scratch.
- Make sure BibTeX is actually run after the first XeLaTeX pass.

