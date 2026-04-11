from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import ImageFont

from starchart.catalog import resolve_repo_path

REPO_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_DIR / "generated"
ROBOTO_MONO = REPO_DIR / "starchart" / "assets" / "fonts" / "RobotoMono-Regular.ttf"

SERIF_FONT_CANDIDATES = [
    ROBOTO_MONO,
    Path("/System/Library/Fonts/Supplemental/Times New Roman.ttf"),
    Path("/Library/Fonts/Times New Roman.ttf"),
    Path("C:/Windows/Fonts/times.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
]

SANS_FONT_CANDIDATES = [
    ROBOTO_MONO,
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]


@dataclass(frozen=True)
class RuntimeFonts:
    times: object
    arial: object
    arial_small: object
    con_font: object
    copyright_font: object


def resolve_output_path(path_value):
    path = Path(path_value)
    if path.is_absolute():
        return path
    return OUTPUT_DIR / path


def load_font(candidates, size):
    for candidate in candidates:
        font_path = resolve_repo_path(candidate)
        if font_path.exists():
            try:
                return ImageFont.truetype(str(font_path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def load_runtime_fonts(args) -> RuntimeFonts:
    return RuntimeFonts(
        times=load_font(SERIF_FONT_CANDIDATES, args.bayer_font),
        arial=load_font(SANS_FONT_CANDIDATES, args.hip_font),
        arial_small=load_font(SANS_FONT_CANDIDATES, args.ngc_font),
        con_font=load_font([ROBOTO_MONO] + SANS_FONT_CANDIDATES, args.con_font),
        copyright_font=load_font([ROBOTO_MONO] + SANS_FONT_CANDIDATES, args.hip_font),
    )


def get_text_size(font, text):
    if hasattr(font, "getbbox"):
        left, top, right, bottom = font.getbbox(text)
        return (right - left, bottom - top)
    return font.getsize(text)
