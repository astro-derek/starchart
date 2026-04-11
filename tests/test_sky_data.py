from __future__ import annotations

from pathlib import Path

from starchart.sky_data import load_boundaries, load_figures, load_names


def test_load_boundaries_parses_fixed_columns(tmp_path: Path) -> None:
    data_dir = tmp_path
    (data_dir / "boundaries.dat").write_text("1.5 2.5 ORI I\n", encoding="utf-8")
    rows = load_boundaries(data_dir)
    assert rows == [{"ra": 1.5, "dec": 2.5, "con": "ORI", "flag": "I"}]


def test_load_figures_scales_encoded_values(tmp_path: Path) -> None:
    data_dir = tmp_path
    (data_dir / "conlines.csv").write_text("ORI,1500,250,2750,-125\n", encoding="utf-8")
    rows = load_figures(data_dir)
    assert rows == [
        {
            "con": "ORI",
            "startRa": 1.5,
            "startDec": 2.5,
            "endRa": 2.75,
            "endDec": -1.25,
        }
    ]


def test_load_names_parses_constellation_labels(tmp_path: Path) -> None:
    data_dir = tmp_path
    (data_dir / "names.csv").write_text("Orion,ORI,5.5,-1.0\n", encoding="utf-8")
    rows = load_names(data_dir)
    assert rows == [{"name": "Orion", "abbr": "ORI", "ra": 5.5, "dec": -1.0}]
