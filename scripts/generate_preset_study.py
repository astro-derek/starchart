from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

from starchart.presets import (
    PAGE_SIZES,
    THEMES,
    render_defaults_for_page_size,
    resolve_label_limit_default,
    resolve_mag_default,
    resolve_star_label_mode_default,
)
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
DEFAULT_OUTPUT_SUBDIR = Path("review")

CHART_TYPES = {
    "stereo_wide": "stereo",
    "polar_north": "polar",
    "gnomonic_detail": "gnomonic",
    "ortho_north": "orthographic",
    "ortho_equator": "orthographic",
    "aitoff_full": "aitoff",
    "mollweide_full": "mollweide",
    "azeq_north": "azeq",
    "mercator_equatorial": "mercator",
}

CHART_PRESETS = {
    "stereo_wide": [
        "--type",
        "stereo",
        "--ra",
        "6",
        "--dec",
        "0",
    ],
    "polar_north": [
        "--type",
        "polar",
        "--ra",
        "0",
        "--dec",
        "90",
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
        "--ngc-max",
        "9",
        "--show-hip",
    ],
    "ortho_north": [
        "--type",
        "orthographic",
        "--ra",
        "0",
        "--dec",
        "90",
        "--no-labels",
    ],
    "ortho_equator": [
        "--type",
        "orthographic",
        "--ra",
        "6",
        "--dec",
        "0",
        "--no-labels",
    ],
    "aitoff_full": [
        "--type",
        "aitoff",
        "--ra",
        "12",
        "--dec",
        "0",
        "--no-labels",
        "--no-names",
    ],
    "mollweide_full": [
        "--type",
        "mollweide",
        "--ra",
        "12",
        "--dec",
        "0",
        "--no-labels",
        "--no-names",
    ],
    "azeq_north": [
        "--type",
        "azeq",
        "--ra",
        "0",
        "--dec",
        "90",
        "--no-labels",
    ],
    "mercator_equatorial": [
        "--type",
        "mercator",
        "--ra",
        "12",
        "--dec",
        "0",
        "--no-labels",
        "--no-names",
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
        default=sorted(THEMES),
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
    parser.add_argument(
        "--epochs",
        nargs="+",
        type=float,
        default=None,
        help="Optional epoch years to render (e.g. 1991.25 2000 2026).",
    )
    parser.add_argument(
        "--catalogue",
        default=None,
        help="Optional catalogue path override passed to starchart.",
    )
    parser.add_argument(
        "--catalog-format",
        choices=["auto", "text", "binary"],
        default="auto",
        help="Catalog format override when --catalogue is provided.",
    )
    return parser.parse_args()


def format_decimal(value: float) -> str:
    return str(round(value, 2)).replace("-", "m").replace(".", "p")


def output_name(
    page_size: str,
    chart_name: str,
    theme: str,
    label_limit: float,
    scale_r: float,
    orientation: str,
    mag_limit: float,
    epoch: float | None,
) -> str:
    epoch_suffix = ""
    if epoch is not None:
        epoch_suffix = f"__epoch-{format_decimal(epoch)}"
    return (
        f"{page_size}__{orientation}__{chart_name}__theme-{theme}"
        f"__mag-{format_decimal(mag_limit)}__labels-{format_decimal(label_limit)}"
        f"__scale-{format_decimal(scale_r)}{epoch_suffix}.png"
    )


def build_command(
    page_size: str,
    theme: str,
    chart_name: str,
    label_limit: float,
    scale_r: float,
    orientation: str,
    output_subdir: Path,
    epoch: float | None,
    catalogue: str | None,
    catalog_format: str,
) -> list[str]:
    defaults = render_defaults_for_page_size(page_size)
    chart_type = CHART_TYPES[chart_name]
    mag_limit = resolve_mag_default(page_size, chart_type)
    output_path = output_subdir / output_name(
        page_size, chart_name, theme, label_limit, scale_r, orientation, mag_limit, epoch
    )
    command = [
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
        "--con-font-pt",
        str(defaults["con_font_pt"]),
        "--bayer-font-pt",
        str(defaults["bayer_font_pt"]),
        "--hip-font-pt",
        str(defaults["hip_font_pt"]),
        "--ngc-font-pt",
        str(defaults["ngc_font_pt"]),
        "--figure-line-width",
        str(defaults["figure_line_width"]),
        "--con-line-width",
        str(defaults["con_line_width"]),
        "--ecliptic-line-width",
        str(defaults["ecliptic_line_width"]),
        "--tick-width",
        str(defaults["tick_width"]),
        "--star-label-mode",
        resolve_star_label_mode_default(chart_type),
        "--common-names",
        "--galactic-equator",
        "--show-variables",
        "--star-colors",
        "--out",
        str(output_path),
        *CHART_PRESETS[chart_name],
    ]
    if epoch is not None:
        command.extend(["--epoch", str(epoch)])
    if catalogue:
        command.extend(["--catalogue", catalogue, "--catalog-format", catalog_format])
    return command


def clear_output_dir(output_subdir: Path) -> None:
    absolute_output_dir = REPO_DIR / "generated" / output_subdir
    if absolute_output_dir.exists():
        shutil.rmtree(absolute_output_dir)
    absolute_output_dir.mkdir(parents=True, exist_ok=True)


def normalize_review_output_subdir(raw_output_subdir: str) -> Path:
    # Keep all review artifacts under generated/review for consistency.
    output_subdir = Path(raw_output_subdir)
    parts = output_subdir.parts

    if parts and parts[0] == "generated":
        output_subdir = Path(*parts[1:]) if len(parts) > 1 else Path("review")
        parts = output_subdir.parts

    if parts and parts[0] == "preset_studies":
        remainder = parts[1:]
        if not remainder:
            return Path("review")
        if remainder[0] == "review":
            remainder = remainder[1:]
            if not remainder:
                return Path("review")
        return Path("review") / Path(*remainder)

    if parts and parts[0] == "review":
        return output_subdir

    if str(output_subdir) in {"", "."}:
        return Path("review")

    return Path("review") / output_subdir


def main() -> None:
    configure_logging()
    args = parse_args()
    output_subdir = normalize_review_output_subdir(args.output_subdir)

    if not args.dry_run:
        clear_output_dir(output_subdir)

    commands: list[list[str]] = []
    epochs = args.epochs if args.epochs else [None]
    for page_size in args.page_sizes:
        defaults = render_defaults_for_page_size(page_size)
        base_scale_r = float(defaults["scaleR"])
        for chart_name in args.charts:
            chart_type = CHART_TYPES[chart_name]
            base_label_limit = resolve_label_limit_default(page_size, chart_type)
            for theme in args.themes:
                for label_offset in args.label_offsets:
                    label_limit = max(0.0, base_label_limit + label_offset)
                    for scale_offset in args.scale_offsets:
                        scale_r = max(0.25, base_scale_r + scale_offset)
                        for epoch in epochs:
                            commands.append(
                                build_command(
                                    page_size,
                                    theme,
                                    chart_name,
                                    label_limit,
                                    scale_r,
                                    args.orientation,
                                    output_subdir,
                                    epoch,
                                    args.catalogue,
                                    args.catalog_format,
                                )
                            )

    for command in commands:
        console(f"Running: {' '.join(command)}")
        if not args.dry_run:
            subprocess.run(command, cwd=REPO_DIR, check=True)

    console(f"Prepared {len(commands)} study command(s)")


if __name__ == "__main__":
    main()