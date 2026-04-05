from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import pandas as pd

from marinecadastre_ais_pipeline.lookup import load_vessel_type_lookup
from marinecadastre_ais_pipeline.prepare import prepare_raw_points


def _write_zip_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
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
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(path.stem + ".csv", buffer.getvalue())


def test_lookup_conflict_resolution(tmp_path: Path) -> None:
    lookup_path = tmp_path / "lookup.csv"
    pd.DataFrame(
        {
            "MMSI": [111, 111, 111, 222, 222, 333, 333],
            "VesselType": [70, 70, 80, 70, 80, 60, 80],
        }
    ).to_csv(lookup_path, index=False)
    lookup = load_vessel_type_lookup(lookup_path)
    assert lookup.mapping[111] == 70
    assert 222 in lookup.conflicting_mmsi
    assert 222 not in lookup.mapping
    assert 333 in lookup.conflicting_mmsi


def test_prepare_raw_points_filters_and_lookup_fill(make_config, tmp_path: Path) -> None:
    config = make_config()
    config.paths.lookup_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"MMSI": [123456789], "VesselType": [70]}).to_parquet(config.paths.lookup_path, index=False)
    zip_path = config.paths.dataset_dir / "AIS_2023_01_01.zip"
    _write_zip_csv(
        zip_path,
        [
            {
                "MMSI": "123456789",
                "BaseDateTime": "2023-01-01T00:00:00",
                "LAT": "33.70",
                "LON": "-118.20",
                "SOG": "5.0",
                "COG": "360.0",
                "Heading": "511.0",
                "VesselType": "",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "987654321",
                "BaseDateTime": "2023-01-01T00:00:10",
                "LAT": "33.72",
                "LON": "-118.22",
                "SOG": "6.0",
                "COG": "10.0",
                "Heading": "10.0",
                "VesselType": "70",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "111111111",
                "BaseDateTime": "2023-01-01T00:00:20",
                "LAT": "33.75",
                "LON": "-118.21",
                "SOG": "-1.0",
                "COG": "20.0",
                "Heading": "20.0",
                "VesselType": "70",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "222222222",
                "BaseDateTime": "2023-01-01T00:00:30",
                "LAT": "34.50",
                "LON": "-118.21",
                "SOG": "5.0",
                "COG": "20.0",
                "Heading": "20.0",
                "VesselType": "70",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "333333333",
                "BaseDateTime": "2023-01-01T00:00:40",
                "LAT": "33.71",
                "LON": "-118.23",
                "SOG": "5.0",
                "COG": "20.0",
                "Heading": "20.0",
                "VesselType": "",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "444444444",
                "BaseDateTime": "2023-01-01T00:00:50",
                "LAT": "33.71",
                "LON": "-118.23",
                "SOG": "5.0",
                "COG": "20.0",
                "Heading": "20.0",
                "VesselType": "2000",
                "TransceiverClass": "A",
            },
            {
                "MMSI": "555555555",
                "BaseDateTime": "2023-01-01T00:01:00",
                "LAT": "33.71",
                "LON": "-118.23",
                "SOG": "5.0",
                "COG": "20.0",
                "Heading": "20.0",
                "VesselType": "70",
                "TransceiverClass": "B",
            },
        ],
    )

    prepare_raw_points(config)
    output_path = config.paths.filtered_points_dir / "AIS_2023_01_01.parquet"
    prepared = pd.read_parquet(output_path)
    assert len(prepared) == 2
    assert prepared["MMSI"].tolist() == [123456789, 987654321]
    assert prepared["VesselType"].tolist() == [70, 70]
    assert prepared["COG"].isna().sum() == 1
