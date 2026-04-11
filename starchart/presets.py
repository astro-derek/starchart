from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderTheme:
    background: tuple[int, int, int, int]
    frame: tuple[int, int, int, int]
    coordinates: tuple[int, int, int, int]
    outline: tuple[int, int, int, int]
    ink: tuple[int, int, int, int]
    ecliptic: tuple[int, int, int, int]
    con_borders: tuple[int, int, int, int]
    constellations: tuple[int, int, int, int]
    con_label: tuple[int, int, int, int]
    label: tuple[int, int, int, int]


@dataclass(frozen=True)
class PageDimensions:
    width_inches: float
    height_inches: float


PAPER_THEME = RenderTheme(
    background=(245, 241, 229, 255),
    frame=(137, 127, 108, 255),
    coordinates=(102, 137, 163, 255),
    outline=(255, 251, 242, 104),
    ink=(34, 41, 49, 255),
    ecliptic=(196, 122, 72, 255),
    con_borders=(120, 132, 128, 88),
    constellations=(145, 123, 101, 128),
    con_label=(102, 96, 90, 255),
    label=(114, 102, 88, 255),
)

DARK_THEME = RenderTheme(
    background=(14, 18, 24, 255),
    frame=(77, 91, 109, 255),
    coordinates=(103, 150, 198, 255),
    outline=(255, 255, 255, 72),
    ink=(241, 244, 247, 255),
    ecliptic=(211, 137, 88, 255),
    con_borders=(132, 147, 151, 96),
    constellations=(161, 138, 112, 136),
    con_label=(187, 178, 164, 255),
    label=(201, 208, 214, 255),
)

ATLAS_THEME = RenderTheme(
    background=(239, 231, 208, 255),
    frame=(123, 99, 72, 255),
    coordinates=(82, 111, 139, 255),
    outline=(255, 247, 227, 92),
    ink=(43, 37, 34, 255),
    ecliptic=(165, 91, 60, 255),
    con_borders=(126, 118, 96, 96),
    constellations=(112, 89, 69, 132),
    con_label=(88, 72, 58, 255),
    label=(97, 86, 72, 255),
)

THEMES = {
    "paper": PAPER_THEME,
    "dark": DARK_THEME,
    "atlas": ATLAS_THEME,
}

PAGE_SIZES = {
    "A0": PageDimensions(width_inches=33.11, height_inches=46.81),
    "A1": PageDimensions(width_inches=23.39, height_inches=33.11),
    "A2": PageDimensions(width_inches=16.54, height_inches=23.39),
    "A3": PageDimensions(width_inches=11.69, height_inches=16.54),
    "A4": PageDimensions(width_inches=8.27, height_inches=11.69),
}

PAGE_RENDER_DEFAULTS = {
    "A0": {
        "factor": 1.0,
        "scaleR": 2.0,
        "labelLimit": 6.0,
        "con_font": 112,
        "bayer_font": 32,
        "hip_font": 24,
        "ngc_font": 24,
        "figure_line_width": 3,
        "con_line_width": 3,
        "ecliptic_line_width": 4,
        "tick_width": 2,
    },
    "A1": {
        "factor": 1.0,
        "scaleR": 1.75,
        "labelLimit": 6.0,
        "con_font": 96,
        "bayer_font": 24,
        "hip_font": 18,
        "ngc_font": 18,
        "figure_line_width": 2,
        "con_line_width": 2,
        "ecliptic_line_width": 3,
        "tick_width": 2,
    },
    "A2": {
        "factor": 1.5,
        "scaleR": 1.5,
        "labelLimit": 6.0,
        "con_font": 80,
        "bayer_font": 20,
        "hip_font": 16,
        "ngc_font": 16,
        "figure_line_width": 2,
        "con_line_width": 2,
        "ecliptic_line_width": 2,
        "tick_width": 1,
    },
    "A3": {
        "factor": 2.0,
        "scaleR": 1.25,
        "labelLimit": 6.0,
        "con_font": 72,
        "bayer_font": 18,
        "hip_font": 14,
        "ngc_font": 14,
        "figure_line_width": 1,
        "con_line_width": 1,
        "ecliptic_line_width": 2,
        "tick_width": 1,
    },
    "A4": {
        "factor": 3.0,
        "scaleR": 1.0,
        "labelLimit": 6.0,
        "con_font": 64,
        "bayer_font": 14,
        "hip_font": 12,
        "ngc_font": 12,
        "figure_line_width": 1,
        "con_line_width": 1,
        "ecliptic_line_width": 1,
        "tick_width": 1,
    },
}


def resolve_theme(theme_name: str) -> RenderTheme:
    return THEMES[theme_name]


def resolve_page_dimensions(page_size: str, orientation: str) -> PageDimensions:
    dimensions = PAGE_SIZES[page_size]
    if orientation == "landscape":
        return PageDimensions(
            width_inches=dimensions.height_inches,
            height_inches=dimensions.width_inches,
        )
    return dimensions


def render_defaults_for_page_size(page_size: str) -> dict[str, float | int]:
    return dict(PAGE_RENDER_DEFAULTS[page_size])