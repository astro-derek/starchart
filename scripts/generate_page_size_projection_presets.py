#!/usr/bin/env python3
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
    THEMES,
    render_defaults_for_page_size,
    resolve_con_names_default,
    resolve_label_limit_default,
    resolve_mag_default,
    resolve_ngc_label_limit_default,
    resolve_ngc_mag_default,
    resolve_orientation_default,
    resolve_star_label_mode_default,
)
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
PAGE_SIZE_ORDER = ["A4", "A3", "A2", "A1", "A0"]
DEFAULT_OUTPUT_SUBDIR = Path("review")

PROJECTION_PRESETS: dict[str, list[str]] = {
    "stereo": ["--type", "stereo", "--ra", "6", "--dec", "0"],
    "polar": ["--type", "polar", "--ra", "0", "--dec", "90"],
    "gnomonic": [
        "--type",
        "gnomonic",
        "--ra",
        "3.8",
        "--dec",
        "24",
        "--fov",
        "10",
    ],
    "orthographic": ["--type", "orthographic", "--ra", "6", "--dec", "0"],
    "aitoff": ["--type", "aitoff", "--ra", "12", "--dec", "0"],
    "mollweide": ["--type", "mollweide", "--ra", "12", "--dec", "0"],
    "azeq": ["--type", "azeq", "--ra", "0", "--dec", "90"],
    "mercator": ["--type", "mercator", "--ra", "12", "--dec", "0"],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate one chart per page size (A4->A0) for a selected projection "
            "using predefined presets."
        )
    )
    parser.add_argument(
        "--projection",
        choices=sorted(PROJECTION_PRESETS),
        required=True,
        help="Projection type to render across page sizes.",
    )
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        default="dark",
        help="Theme to use for all rendered charts (default: dark).",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default=None,
        help="Page orientation override (default: projection preset).",
    )
    parser.add_argument(
        "--targets",
        nargs="+",
        choices=["print", "screen"],
        default=["print"],
        help="Render target profiles to generate (default: print).",
    )
    parser.add_argument(
        "--output-subdir",
        default=str(DEFAULT_OUTPUT_SUBDIR),
        help="Relative generated output subdirectory (default: review).",
    )
    parser.add_argument(
        "--clear-output",
        action="store_true",
        help="Clear the projection output directory before rendering.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them.",
    )
    return parser.parse_args()


def projection_output_dir(base_output_subdir: str, projection: str) -> Path:
    output_subdir = Path(base_output_subdir) / projection
    return REPO_DIR / "generated" / output_subdir


def prepare_output_dir(out_dir: Path, clear_output: bool, dry_run: bool) -> None:
    if dry_run:
        return
    if clear_output and out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)


def build_command(
    projection: str,
    page_size: str,
    theme: str,
    orientation: str | None,
    target: str,
    output_subdir: str,
) -> list[str]:
    defaults = render_defaults_for_page_size(page_size)
    mag_limit = resolve_mag_default(page_size, projection)
    label_limit = resolve_label_limit_default(page_size, projection)
    ngc_label_limit = resolve_ngc_label_limit_default(page_size, projection)
    ngc_mag_limit = resolve_ngc_mag_default(page_size, projection)
    star_label_mode = resolve_star_label_mode_default(projection)
    con_names_enabled = resolve_con_names_default(page_size, projection)
    effective_orientation = orientation or resolve_orientation_default(projection)

    target_suffix = "" if target == "print" else f"__target-{target}"
    out_name = (
        f"{page_size}__{effective_orientation}__{projection}__theme-{theme}"
        f"{target_suffix}__preset.png"
    )
    out_path = Path(output_subdir) / projection / out_name

    command = [
        str(PYTHON),
        "-m",
        "starchart",
        "--page-size",
        page_size,
        "--orientation",
        effective_orientation,
        "--theme",
        theme,
        "--target",
        target,
        "--factor",
        str(defaults["factor"]),
        "--scaleR",
        str(defaults["scaleR"]),
        "--mag",
        str(mag_limit),
        "--labelLimit",
        str(label_limit),
        "--ngc-max",
        str(ngc_mag_limit),
        "--ngc-label-limit",
        str(ngc_label_limit),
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
        star_label_mode,
        "--galactic-equator",
        "--show-variables",
        "--star-colors",
        "--out",
        str(out_path),
        *PROJECTION_PRESETS[projection],
    ]

    command.append("--names" if con_names_enabled else "--no-names")
    return command


def main() -> None:
    configure_logging()
    args = parse_args()

    out_dir = projection_output_dir(args.output_subdir, args.projection)
    prepare_output_dir(out_dir, clear_output=args.clear_output, dry_run=args.dry_run)

    if args.dry_run:
        console(f"Dry run: would write charts to {out_dir}")
    else:
        console(f"Writing charts to {out_dir}")

    for target in args.targets:
        for page_size in PAGE_SIZE_ORDER:
            command = build_command(
                projection=args.projection,
                page_size=page_size,
                theme=args.theme,
                orientation=args.orientation,
                target=target,
                output_subdir=args.output_subdir,
            )
            console(f"Running: {' '.join(command)}")
            if not args.dry_run:
                subprocess.run(command, cwd=REPO_DIR, check=True)

    console(
        f"Generated {len(PAGE_SIZE_ORDER) * len(args.targets)} chart(s) for projection "
        f"{args.projection} for targets {', '.join(args.targets)} in {out_dir}"
    )


if __name__ == "__main__":
    main()