from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from starchart.app import main as chart_main


def write_mini_catalog(path: Path) -> None:
    row = [
        "0001-0001",
        "123",
        "456",
        "Alp Ori",
        "",
        "",
        "3",
        "48",
        "0",
        "+",
        "24",
        "0",
        "0",
        "2.5",
        "999",
    ]
    path.write_text("|".join(row) + "\n", encoding="utf-8")


def run_chart_smoke(tmp_path: Path, name: str, args: list[str]) -> Path:
    catalogue_path = tmp_path / "mini_catalog.dat"
    output_path = tmp_path / name
    write_mini_catalog(catalogue_path)

    chart_main(
        [
            "--catalogue",
            str(catalogue_path),
            "--catalog_format",
            "text",
            "--out",
            str(output_path),
            *args,
        ]
    )

    return output_path


@pytest.mark.parametrize(
    ("name", "args"),
    [
        (
            "gnomonic_smoke.png",
            [
                "--type",
                "gnomonic",
                "--width",
                "1",
                "--height",
                "1",
                "--dpi",
                "72",
                "--ra",
                "3.8",
                "--dec",
                "24",
                "--fov",
                "10",
                "--mag",
                "6",
                "--factor",
                "1",
                "--scaleR",
                "1",
                "--ngc_max",
                "0",
            ],
        ),
        (
            "stereo_r0_smoke.png",
            [
                "--type",
                "stereo",
                "--width",
                "1",
                "--height",
                "1",
                "--dpi",
                "72",
                "--ra",
                "0",
                "--dec",
                "0",
                "--mag",
                "6",
                "--factor",
                "1",
                "--scaleR",
                "1",
                "--ngc_max",
                "0",
            ],
        ),
        (
            "stereo_r12_smoke.png",
            [
                "--type",
                "stereo",
                "--width",
                "1",
                "--height",
                "1",
                "--dpi",
                "72",
                "--ra",
                "12",
                "--dec",
                "0",
                "--mag",
                "6",
                "--factor",
                "1",
                "--scaleR",
                "1",
                "--ngc_max",
                "0",
            ],
        ),
        (
            "polar_north_smoke.png",
            [
                "--type",
                "polar",
                "--width",
                "1",
                "--height",
                "1",
                "--dpi",
                "72",
                "--dec",
                "90",
                "--mag",
                "6",
                "--factor",
                "1",
                "--scaleR",
                "1",
                "--ngc_max",
                "0",
            ],
        ),
    ],
)
def test_chart_main_writes_smoke_image(tmp_path: Path, name: str, args: list[str]) -> None:
    output_path = run_chart_smoke(tmp_path, name, args)

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_chart_main_scales_output_canvas_by_factor(tmp_path: Path) -> None:
    output_path = run_chart_smoke(
        tmp_path,
        "factor_smoke.png",
        [
            "--type",
            "gnomonic",
            "--width",
            "1",
            "--height",
            "1",
            "--dpi",
            "72",
            "--ra",
            "3.8",
            "--dec",
            "24",
            "--fov",
            "10",
            "--mag",
            "6",
            "--factor",
            "2",
            "--scaleR",
            "1",
            "--ngc_max",
            "0",
        ],
    )

    with Image.open(output_path) as image:
        assert image.size == (144, 144)
