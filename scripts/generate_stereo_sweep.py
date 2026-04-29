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

from starchart.presets import PAGE_SIZES, THEMES, resolve_star_label_mode_default
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
DEFAULT_OUTPUT_SUBDIR = Path("review")
RA_CENTERS = (6, 12, 18, 0)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a four-panel stereographic sweep at RA 6/12/18/0 using preset defaults."
    )
    parser.add_argument(
        "--page-size",
        choices=sorted(PAGE_SIZES),
        default="A4",
        help="Paper size preset to use.",
    )
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        default="dark",
        help="Theme preset to use.",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default="portrait",
        help="Page orientation.",
    )
    parser.add_argument(
        "--output-subdir",
        default=str(DEFAULT_OUTPUT_SUBDIR),
        help="Relative generated output subdirectory.",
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
        help="Canvas scale factor (overrides preset; use 1.0 for smaller review renders).",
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
    page_size: str,
    theme: str,
    orientation: str,
    output_subdir: str,
    ra_center: int,
    dpi: int,
    factor: float | None,
) -> list[str]:
    out_name = (
        f"{page_size}__{orientation}__stereo__ra-{ra_center:02d}__theme-{theme}__sweep.png"
    )
    out_path = Path(output_subdir) / out_name
    star_label_mode = resolve_star_label_mode_default("stereo")
    cmd = [
        str(PYTHON),
        "-m",
        "starchart",
        "--type",
        "stereo",
        "--ra",
        str(ra_center),
        "--dec",
        "0",
        "--page-size",
        page_size,
        "--orientation",
        orientation,
        "--theme",
        theme,
        "--common-names",
        "--galactic-equator",
        "--show-variables",
        "--star-colors",
        "--star-label-mode",
        star_label_mode,
        "--dpi",
        str(dpi),
    ]
    if factor is not None:
        cmd.extend(["--factor", str(factor)])
    cmd.extend(["--out", str(out_path)])
    return cmd


def main() -> None:
    configure_logging()
    args = parse_args()
    out_dir = prepare_output_dir(args.output_subdir, args.dry_run)
    if args.dry_run:
        console(f"Dry run: would write sweep charts to {out_dir}")
    else:
        console(f"Cleared output folder: {out_dir}")

    for ra_center in RA_CENTERS:
        command = build_command(
            args.page_size,
            args.theme,
            args.orientation,
            args.output_subdir,
            ra_center,
            args.dpi,
            args.factor,
        )
        console(f"Running: {' '.join(command)}")
        if not args.dry_run:
            subprocess.run(command, cwd=REPO_DIR, check=True)

    console(
        f"Prepared {len(RA_CENTERS)} stereo sweep chart command(s) for "
        f"{args.theme} {args.page_size} in {out_dir}"
    )


if __name__ == "__main__":
    main()