#!/usr/bin/env python3
"""Generate a representative full set of charts covering all projection types.

Produces:
  - 4 stereographic charts covering the full 24-hour RA sweep (RA 0/6/12/18)
  - North and south polar charts
  - One chart for each remaining projection: gnomonic, orthographic, aitoff,
    mollweide, azeq, mercator
"""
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
    resolve_orientation_default,
    resolve_star_label_mode_default,
)
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
DEFAULT_OUTPUT_SUBDIR = Path("review")
PAGE_SIZE_ORDER = ["A4", "A3", "A2", "A1", "A0"]

# Each entry: (chart_type, ra, dec, name_suffix, extra_args)
CHART_SPECS: list[tuple[str, float, float, str, list[str]]] = [
    ("stereo", 6,  0,   "stereo_ra06",        []),
    ("stereo", 12, 0,   "stereo_ra12",        []),
    ("stereo", 18, 0,   "stereo_ra18",        []),
    ("stereo", 0,  0,   "stereo_ra00",        []),
    ("polar",  0,  90,  "polar_north",        []),
    ("polar",  0, -90,  "polar_south",        []),
    ("gnomonic",     5.5, -5,  "gnomonic",          ["--fov", "10"]),
    ("orthographic", 0,    0,  "orthographic_ra00",  []),
    ("orthographic", 6,    0,  "orthographic_ra06",  []),
    ("orthographic", 12,   0,  "orthographic_ra12",  []),
    ("orthographic", 18,   0,  "orthographic_ra18",  []),
    ("aitoff",    12,   0,  "aitoff",    []),
    ("mollweide", 12,   0,  "mollweide", []),
    ("mercator",  12,   0,  "mercator",  []),
    ("azeq",         0,   90,  "azeq_north",         []),
    ("azeq",         0,  -90,  "azeq_south",         []),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a full representative set of charts for all projection types "
            "across page sizes and themes."
        )
    )
    parser.add_argument(
        "--page-sizes",
        nargs="+",
        choices=sorted(PAGE_SIZES),
        default=[size for size in PAGE_SIZE_ORDER if size in PAGE_SIZES],
        help="Paper size presets to use (default: A4 A3 A2 A1 A0).",
    )
    parser.add_argument(
        "--themes",
        nargs="+",
        choices=sorted(THEMES),
        default=sorted(THEMES),
        help="Theme presets to use (default: all themes).",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default=None,
        help="Page orientation override for all charts (default: projection preset).",
    )
    parser.add_argument(
        "--targets",
        nargs="+",
        choices=["print", "screen"],
        default=["print"],
        help="Render target profiles to use (default: print).",
    )
    parser.add_argument(
        "--output-subdir",
        default=str(DEFAULT_OUTPUT_SUBDIR),
        help="Relative generated output subdirectory (default: review).",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Output resolution in dots per inch (default: 150).",
    )
    parser.add_argument(
        "--factor",
        type=float,
        default=None,
        help="Canvas scale factor override (uses preset default when omitted).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them.",
    )
    return parser.parse_args()


def prepare_output_dir(output_subdir: str, dry_run: bool) -> Path:
    out_dir = REPO_DIR / "generated" / output_subdir
    if dry_run:
        return out_dir
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def build_command(
    chart_type: str,
    ra: float,
    dec: float,
    name_suffix: str,
    extra_args: list[str],
    page_size: str,
    theme: str,
    orientation: str | None,
    target: str,
    output_subdir: str,
    dpi: int,
    factor: float | None,
) -> list[str]:
    effective_orientation = orientation or resolve_orientation_default(chart_type)
    target_suffix = "" if target == "print" else f"__target-{target}"
    out_name = f"{page_size}__{effective_orientation}__{name_suffix}__theme-{theme}{target_suffix}.png"
    out_path = Path(output_subdir) / out_name
    star_label_mode = resolve_star_label_mode_default(chart_type)

    cmd = [
        str(PYTHON),
        "-m", "starchart",
        "--type", chart_type,
        "--ra", str(ra),
        "--dec", str(dec),
        "--page-size", page_size,
        "--orientation", effective_orientation,
        "--theme", theme,
        "--target", target,
        "--common-names",
        "--galactic-equator",
        "--show-variables",
        "--star-colors",
        "--star-label-mode", star_label_mode,
        "--dpi", str(dpi),
    ]
    if factor is not None:
        cmd.extend(["--factor", str(factor)])
    cmd.extend(extra_args)
    cmd.extend(["--out", str(out_path)])
    return cmd


def main() -> None:
    configure_logging()
    args = parse_args()
    out_dir = prepare_output_dir(args.output_subdir, args.dry_run)

    if args.dry_run:
        console(f"Dry run: would write charts to {out_dir}")
    else:
        console(f"Cleared output folder: {out_dir}")

    command_count = 0
    for target in args.targets:
        for page_size in args.page_sizes:
            for theme in args.themes:
                for chart_type, ra, dec, name_suffix, extra_args in CHART_SPECS:
                    command = build_command(
                        chart_type=chart_type,
                        ra=ra,
                        dec=dec,
                        name_suffix=name_suffix,
                        extra_args=extra_args,
                        page_size=page_size,
                        theme=theme,
                        orientation=args.orientation,
                        target=target,
                        output_subdir=args.output_subdir,
                        dpi=args.dpi,
                        factor=args.factor,
                    )
                    console(f"Running: {' '.join(command)}")
                    command_count += 1
                    if not args.dry_run:
                        subprocess.run(command, cwd=REPO_DIR, check=True)

    console(
        f"Generated {command_count} chart(s) for page sizes "
        f"{', '.join(args.page_sizes)}, themes {', '.join(args.themes)}, "
        f"targets {', '.join(args.targets)} in {out_dir}"
    )


if __name__ == "__main__":
    main()
