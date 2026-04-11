from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

from starchart.presets import PAGE_SIZES, THEMES, render_defaults_for_page_size
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
DEFAULT_OUTPUT_SUBDIR = Path("preset_studies")

CHART_PRESETS = {
    "stereo_wide": [
        "--type",
        "stereo",
        "--ra",
        "6",
        "--dec",
        "0",
        "--mag",
        "12",
    ],
    "polar_north": [
        "--type",
        "polar",
        "--ra",
        "0",
        "--dec",
        "90",
        "--mag",
        "12",
    ],
    "gnomonic_detail": [
        "--type",
        "gnomonic",
        "--ra",
        "3.8",
        "--dec",
        "24",
        "--fov",
        "10",
        "--mag",
        "15",
        "--ngc_max",
        "9",
        "--show_hip",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate page-size and theme comparison charts for preset tuning."
    )
    parser.add_argument(
        "--page-sizes",
        nargs="+",
        choices=sorted(PAGE_SIZES),
        default=["A4", "A3", "A2", "A1", "A0"],
        help="Paper sizes to study.",
    )
    parser.add_argument(
        "--themes",
        nargs="+",
        choices=sorted(THEMES),
        default=["paper", "atlas", "dark"],
        help="Themes to include in the study set.",
    )
    parser.add_argument(
        "--charts",
        nargs="+",
        choices=sorted(CHART_PRESETS),
        default=["stereo_wide", "polar_north", "gnomonic_detail"],
        help="Chart families to render.",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default="portrait",
        help="Orientation for the generated study set.",
    )
    parser.add_argument(
        "--label-offsets",
        nargs="+",
        type=float,
        default=[-0.5, 0.0, 0.5],
        help="Offsets applied to the page-size default labelLimit values.",
    )
    parser.add_argument(
        "--scale-offsets",
        nargs="+",
        type=float,
        default=[-0.25, 0.0, 0.25],
        help="Offsets applied to the page-size default scaleR values.",
    )
    parser.add_argument(
        "--output-subdir",
        default=str(DEFAULT_OUTPUT_SUBDIR),
        help="Relative generated output subdirectory for study artifacts.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them.",
    )
    return parser.parse_args()


def format_decimal(value: float) -> str:
    return str(round(value, 2)).replace("-", "m").replace(".", "p")


def output_name(chart_name: str, theme: str, label_limit: float, scale_r: float) -> str:
    return (
        f"{chart_name}__theme-{theme}__labels-{format_decimal(label_limit)}"
        f"__scale-{format_decimal(scale_r)}.png"
    )


def build_command(
    page_size: str,
    theme: str,
    chart_name: str,
    label_limit: float,
    scale_r: float,
    orientation: str,
    output_subdir: Path,
) -> list[str]:
    defaults = render_defaults_for_page_size(page_size)
    output_path = output_subdir / page_size / chart_name / output_name(
        chart_name, theme, label_limit, scale_r
    )
    return [
        str(PYTHON),
        "-m",
        "starchart",
        "--page-size",
        page_size,
        "--orientation",
        orientation,
        "--theme",
        theme,
        "--factor",
        str(defaults["factor"]),
        "--scaleR",
        str(scale_r),
        "--labelLimit",
        str(label_limit),
        "--con_font",
        str(defaults["con_font"]),
        "--bayer_font",
        str(defaults["bayer_font"]),
        "--hip_font",
        str(defaults["hip_font"]),
        "--ngc_font",
        str(defaults["ngc_font"]),
        "--figure_line_width",
        str(defaults["figure_line_width"]),
        "--con_line_width",
        str(defaults["con_line_width"]),
        "--ecliptic_line_width",
        str(defaults["ecliptic_line_width"]),
        "--tick_width",
        str(defaults["tick_width"]),
        "--out",
        str(output_path),
        *CHART_PRESETS[chart_name],
    ]


def main() -> None:
    configure_logging()
    args = parse_args()
    output_subdir = Path(args.output_subdir)

    commands: list[list[str]] = []
    for page_size in args.page_sizes:
        defaults = render_defaults_for_page_size(page_size)
        base_label_limit = float(defaults["labelLimit"])
        base_scale_r = float(defaults["scaleR"])
        for chart_name in args.charts:
            for theme in args.themes:
                for label_offset in args.label_offsets:
                    label_limit = max(0.0, base_label_limit + label_offset)
                    for scale_offset in args.scale_offsets:
                        scale_r = max(0.25, base_scale_r + scale_offset)
                        commands.append(
                            build_command(
                                page_size,
                                theme,
                                chart_name,
                                label_limit,
                                scale_r,
                                args.orientation,
                                output_subdir,
                            )
                        )

    for command in commands:
        console(f"Running: {' '.join(command)}")
        if not args.dry_run:
            subprocess.run(command, cwd=REPO_DIR, check=True)

    console(f"Prepared {len(commands)} study command(s)")


if __name__ == "__main__":
    main()