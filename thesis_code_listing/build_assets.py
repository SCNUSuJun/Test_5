from __future__ import annotations

import os
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import yaml
import json


ROOT = Path(__file__).resolve().parents[1]
BUNDLE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BUNDLE_DIR / "generated"

CONFIG_FILE = "configs/lalb_jun2024.yaml"
RAW_SAMPLE_ZIP = "datasets/AIS_2024_06_01.zip"
GROUP_MAPPING_FILE = "data/outputs/lalb_jun2024/review/group_mapping.yaml"
TRAINING_MANIFEST_FILE = "data/outputs/lalb_jun2024/training/training_manifest.json"
EVALUATION_SUMMARY_FILE = "data/outputs/lalb_jun2024/training/evaluation_summary.csv"


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def escape_tex(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in str(text))


def bundle_relative(path: Path) -> str:
    return os.path.relpath(path, BUNDLE_DIR).replace(os.sep, "/")


def repo_path(relative_name: str) -> Path:
    return ROOT / relative_name


def line_count(relative_name: str) -> int:
    with repo_path(relative_name).open("r", encoding="utf-8", errors="ignore") as handle:
        return sum(1 for _ in handle)


def write_text(path: Path, content: str) -> None:
    ensure_dir(path.parent)
    path.write_text(content, encoding="utf-8")


def latex_table(
    headers: list[str],
    rows: list[list[str]],
    column_spec: str,
) -> list[str]:
    lines = [
        rf"\begin{{longtable}}{{{column_spec}}}",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
        r"\endhead",
    ]
    for row in rows:
        lines.append(" & ".join(row) + r" \\")
    lines.extend([r"\bottomrule", r"\end{longtable}"])
    return lines


def write_inventory_fragment() -> None:
    checklist_rows = [
        ["Representative configuration", "Included", rf"\texttt{{{escape_tex(CONFIG_FILE)}}}"],
        ["Representative raw input sample", "Included", rf"\texttt{{AIS\_2024\_06\_01.zip}} first 5 rows"],
        ["Representative output results", "Included", "group mapping, training counts, evaluation summary"],
        ["All source code files", "Excluded", "Removed as requested"],
        ["Tests, helper scripts, and all monthly configs", "Excluded", "Removed to keep the submission concise"],
    ]

    lines = [
        r"\chapter{Submission Checklist}",
        r"\section{Included Scope}",
    ]
    lines.extend(
        latex_table(
            headers=["Item", "Status", "Notes"],
            rows=checklist_rows,
            column_spec=r"L{0.40\textwidth}L{0.14\textwidth}L{0.34\textwidth}",
        )
    )
    write_text(GENERATED_DIR / "inventory.tex", "\n".join(lines) + "\n")


def write_data_fragment() -> None:
    raw_zip = repo_path(RAW_SAMPLE_ZIP)
    with ZipFile(raw_zip) as archive:
        member = archive.namelist()[0]
        raw_df = pd.read_csv(archive.open(member), nrows=5)
    raw_df = raw_df[["MMSI", "BaseDateTime", "LAT", "LON", "SOG", "COG", "VesselType", "TransceiverClass"]].copy()
    raw_df["BaseDateTime"] = raw_df["BaseDateTime"].astype(str).str.replace("T", " ", regex=False)
    raw_rows = [
        [
            escape_tex(str(row.MMSI)),
            escape_tex(str(row.BaseDateTime)),
            escape_tex(f"{row.LAT:.4f}"),
            escape_tex(f"{row.LON:.4f}"),
            escape_tex(f"{row.SOG:.1f}"),
            escape_tex(f"{row.COG:.1f}"),
            escape_tex(f"{int(row.VesselType)}/{row.TransceiverClass}"),
        ]
        for row in raw_df.itertuples(index=False)
    ]

    mapping = yaml.safe_load(repo_path(GROUP_MAPPING_FILE).read_text(encoding="utf-8")) or {}
    mapping_rows = []
    for group_name, cluster_ids in (mapping.get("groups") or {}).items():
        mapping_rows.append(
            [
                escape_tex(group_name),
                escape_tex(", ".join(str(cluster_id) for cluster_id in cluster_ids)),
            ]
        )

    manifest = json.loads(repo_path(TRAINING_MANIFEST_FILE).read_text(encoding="utf-8"))
    manifest_rows = []
    for group_name, payload in manifest.get("groups", {}).items():
        model_names = ", ".join(sorted(payload.get("models", {}).keys()))
        manifest_rows.append(
            [
                escape_tex(group_name),
                escape_tex(str(len(payload.get("trajectory_ids", [])))),
                escape_tex(model_names),
            ]
        )

    eval_df = pd.read_csv(repo_path(EVALUATION_SUMMARY_FILE))
    eval_rows = [
        [
            escape_tex(str(row.group)),
            escape_tex(str(row.model)),
            escape_tex(str(row.protocol)),
            escape_tex(f"{row.position_rmse_m:.3f}"),
            escape_tex(f"{row.cog_rmse_deg:.3f}"),
            escape_tex(f"{row.sog_rmse_knots:.3f}"),
        ]
        for row in eval_df.itertuples(index=False)
    ]

    lines = [
        r"\chapter{Necessary Input and Output Samples}",
        r"\section{Representative Raw Input Rows}",
        rf"Source file: \texttt{{{escape_tex(RAW_SAMPLE_ZIP)}}}",
        r"{\scriptsize\setlength{\tabcolsep}{2pt}",
    ]
    lines.extend(
        latex_table(
            headers=["MMSI", "BaseDateTime", "LAT", "LON", "SOG", "COG", "Type/Class"],
            rows=raw_rows,
            column_spec=r"L{0.14\textwidth}L{0.25\textwidth}L{0.09\textwidth}L{0.10\textwidth}L{0.07\textwidth}L{0.07\textwidth}L{0.12\textwidth}",
        )
    )
    lines.extend(
        [
            r"}",
            "",
            r"\section{Representative Configuration File}",
            rf"\lstinputlisting[style=filelisting,language=PlainText]{{{bundle_relative(repo_path(CONFIG_FILE))}}}",
            "",
            r"\section{Representative Output Summaries}",
            r"\subsection{Cluster-to-Group Mapping}",
            r"{\small\setlength{\tabcolsep}{3pt}",
        ]
    )
    lines.extend(
        latex_table(
            headers=["Group", "Cluster IDs"],
            rows=mapping_rows,
            column_spec=r"L{0.20\textwidth}L{0.60\textwidth}",
        )
    )
    lines.extend(
        [
            r"}",
            "",
            r"\subsection{Training Group Counts}",
            r"{\small",
        ]
    )
    lines.extend(
        latex_table(
            headers=["Group", "Trajectories", "Models"],
            rows=manifest_rows,
            column_spec=r"L{0.20\textwidth}rL{0.42\textwidth}",
        )
    )
    lines.extend(
        [
            r"}",
            "",
            r"\subsection{Evaluation Summary}",
            r"{\scriptsize\setlength{\tabcolsep}{2pt}",
        ]
    )
    lines.extend(
        latex_table(
            headers=["Group", "Model", "Protocol", "Pos RMSE m", "COG RMSE", "SOG RMSE"],
            rows=eval_rows,
            column_spec=r"L{0.14\textwidth}L{0.09\textwidth}L{0.11\textwidth}r r r",
        )
    )
    lines.append(r"}")
    write_text(GENERATED_DIR / "data_records.tex", "\n".join(lines) + "\n")


def main() -> None:
    ensure_dir(GENERATED_DIR)
    write_inventory_fragment()
    write_data_fragment()


if __name__ == "__main__":
    main()
