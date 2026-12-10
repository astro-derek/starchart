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
    PAGE_SIZES,
    THEMES,
    resolve_orientation_default,
    resolve_star_label_mode_default,
)
from starchart.terminal import configure_logging, console

PYTHON = Path(sys.executable)
OUTPUT_SUBDIR = Path("review")

# One representative preset for each supported projection family.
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
        "--ngc-max",
        "9",
        "--show-hip",
    ],
    "orthographic": ["--type", "orthographic", "--ra", "6", "--dec", "0", "--no-labels"],
    "aitoff": ["--type", "aitoff", "--ra", "12", "--dec", "0", "--no-labels", "--no-names"],
    "mollweide": [
        "--type",
        "mollweide",
        "--ra",
        "12",
        "--dec",
        "0",
        "--no-labels",
        "--no-names",
    ],
    "azeq": ["--type", "azeq", "--ra", "0", "--dec", "90", "--no-labels"],
    "mercator": [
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
        description="Generate one chart per projection family for a given page size and theme."
    )
    parser.add_argument(
        "--page-size",
        choices=sorted(PAGE_SIZES),
        default="A4",
        help="Paper size to render (default: A4).",
    )
    parser.add_argument(
        "--targets",
        nargs="+",
        choices=["print", "screen"],
        default=["print"],
        help="Render target profiles to generate (default: print).",
    )
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        default="dark",
        help="Theme to use (default: dark).",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default=None,
        help="Page orientation override (default: projection preset).",
    )
    return parser.parse_args()


def clear_review_dir() -> Path:
    review_dir = REPO_DIR / "generated" / OUTPUT_SUBDIR
    if review_dir.exists():
        shutil.rmtree(review_dir)
    review_dir.mkdir(parents=True, exist_ok=True)
    return review_dir


def build_command(
    projection_name: str,
    projection_args: list[str],
    star_label_mode: str,
    page_size: str,
    theme: str,
    orientation: str | None,
    target: str,
) -> list[str]:
    effective_orientation = orientation or resolve_orientation_default(projection_name)
    target_suffix = "" if target == "print" else f"__target-{target}"
    out_name = (
        f"{page_size}__{effective_orientation}__{projection_name}__theme-{theme}"
        f"{target_suffix}__preset.png"
    )
    out_path = OUTPUT_SUBDIR / out_name
    return [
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
        "--common-names",
        "--galactic-equator",
        "--show-variables",
        "--star-colors",
        "--star-label-mode",
        star_label_mode,
        "--out",
        str(out_path),
        *projection_args,
    ]


def main() -> None:
    configure_logging()
    args = parse_args()
    review_dir = clear_review_dir()
    console(f"Cleared output folder: {review_dir}")

    for target in args.targets:
        for projection_name, projection_args in PROJECTION_PRESETS.items():
            star_label_mode = resolve_star_label_mode_default(projection_name)
            command = build_command(
                projection_name,
                projection_args,
                star_label_mode,
                args.page_size,
                args.theme,
                args.orientation,
                target,
            )
            console(f"Running: {' '.join(command)}")
            subprocess.run(command, cwd=REPO_DIR, check=True)

    console(
        f"Generated {len(PROJECTION_PRESETS) * len(args.targets)} {args.theme} {args.page_size} projection preset "
        f"chart(s) in {review_dir}"
    )


if __name__ == "__main__":
    main()
