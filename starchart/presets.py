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
    star_label: tuple[int, int, int, int]
    ngc_label: tuple[int, int, int, int]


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
    star_label=(88, 82, 74, 255),
    ngc_label=(128, 88, 62, 255),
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
    star_label=(208, 220, 233, 255),
    ngc_label=(255, 191, 150, 255),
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
    star_label=(90, 82, 70, 255),
    ngc_label=(132, 82, 56, 255),
)

EMBER_THEME = RenderTheme(
    background=(8, 12, 20, 255),
    frame=(255, 193, 94, 255),
    coordinates=(92, 224, 230, 255),
    outline=(255, 255, 255, 104),
    ink=(255, 250, 230, 255),
    ecliptic=(255, 112, 67, 255),
    con_borders=(122, 170, 255, 144),
    constellations=(255, 164, 109, 184),
    con_label=(255, 213, 142, 255),
    label=(224, 246, 255, 255),
    star_label=(212, 248, 255, 255),
    ngc_label=(255, 186, 126, 255),
)

CYBER_THEME = RenderTheme(
    background=(5, 7, 12, 255),
    frame=(139, 255, 200, 255),
    coordinates=(94, 160, 255, 255),
    outline=(245, 255, 255, 112),
    ink=(235, 255, 245, 255),
    ecliptic=(255, 76, 142, 255),
    con_borders=(137, 191, 255, 152),
    constellations=(155, 255, 232, 176),
    con_label=(255, 191, 226, 255),
    label=(202, 224, 255, 255),
    star_label=(200, 246, 230, 255),
    ngc_label=(255, 153, 204, 255),
)

SOLARIZED_BRIGHT_THEME = RenderTheme(
    background=(255, 246, 214, 255),
    frame=(24, 73, 97, 255),
    coordinates=(38, 139, 210, 255),
    outline=(255, 255, 255, 112),
    ink=(0, 43, 54, 255),
    ecliptic=(220, 50, 47, 255),
    con_borders=(42, 161, 152, 160),
    constellations=(203, 75, 22, 168),
    con_label=(108, 113, 196, 255),
    label=(7, 54, 66, 255),
    star_label=(0, 80, 96, 255),
    ngc_label=(180, 64, 28, 255),
)

LAGOON_THEME = RenderTheme(
    background=(6, 20, 26, 255),
    frame=(119, 245, 233, 255),
    coordinates=(98, 178, 255, 255),
    outline=(236, 255, 255, 112),
    ink=(232, 255, 251, 255),
    ecliptic=(255, 146, 82, 255),
    con_borders=(133, 214, 255, 156),
    constellations=(98, 248, 215, 172),
    con_label=(188, 255, 238, 255),
    label=(212, 246, 255, 255),
    star_label=(190, 245, 255, 255),
    ngc_label=(255, 180, 125, 255),
)

SUNSET_POP_THEME = RenderTheme(
    background=(28, 12, 28, 255),
    frame=(255, 196, 67, 255),
    coordinates=(116, 193, 255, 255),
    outline=(255, 240, 232, 112),
    ink=(255, 247, 238, 255),
    ecliptic=(255, 89, 74, 255),
    con_borders=(148, 176, 255, 148),
    constellations=(255, 154, 118, 178),
    con_label=(255, 218, 168, 255),
    label=(236, 227, 255, 255),
    star_label=(230, 219, 255, 255),
    ngc_label=(255, 173, 124, 255),
)

NOIR_NEON_THEME = RenderTheme(
    background=(2, 4, 8, 255),
    frame=(89, 250, 173, 255),
    coordinates=(82, 138, 255, 255),
    outline=(235, 251, 255, 112),
    ink=(228, 253, 245, 255),
    ecliptic=(255, 61, 168, 255),
    con_borders=(116, 169, 255, 150),
    constellations=(121, 245, 204, 168),
    con_label=(255, 172, 227, 255),
    label=(194, 219, 255, 255),
    star_label=(191, 244, 226, 255),
    ngc_label=(255, 145, 203, 255),
)

VOLCANO_THEME = RenderTheme(
    background=(22, 12, 10, 255),
    frame=(255, 164, 112, 255),
    coordinates=(131, 196, 255, 255),
    outline=(255, 246, 238, 112),
    ink=(255, 244, 234, 255),
    ecliptic=(255, 104, 52, 255),
    con_borders=(162, 185, 255, 148),
    constellations=(239, 132, 84, 180),
    con_label=(255, 206, 174, 255),
    label=(255, 226, 206, 255),
    star_label=(255, 222, 202, 255),
    ngc_label=(255, 166, 108, 255),
)

DAYLIGHT_BLUEPRINT_THEME = RenderTheme(
    background=(238, 247, 255, 255),
    frame=(29, 82, 122, 255),
    coordinates=(32, 128, 196, 255),
    outline=(255, 255, 255, 112),
    ink=(12, 44, 68, 255),
    ecliptic=(214, 90, 52, 255),
    con_borders=(51, 150, 179, 156),
    constellations=(33, 106, 171, 168),
    con_label=(17, 88, 149, 255),
    label=(18, 58, 88, 255),
    star_label=(24, 78, 115, 255),
    ngc_label=(166, 74, 44, 255),
)

PAPER_TRANSPARENT_THEME = RenderTheme(
    background=(255, 255, 255, 0),
    frame=(137, 127, 108, 255),
    coordinates=(102, 137, 163, 255),
    outline=(255, 251, 242, 104),
    ink=(34, 41, 49, 255),
    ecliptic=(196, 122, 72, 255),
    con_borders=(120, 132, 128, 88),
    constellations=(145, 123, 101, 128),
    con_label=(102, 96, 90, 255),
    label=(114, 102, 88, 255),
    star_label=(88, 82, 74, 255),
    ngc_label=(128, 88, 62, 255),
)

ATLAS_TRANSPARENT_THEME = RenderTheme(
    background=(255, 255, 255, 0),
    frame=(123, 99, 72, 255),
    coordinates=(82, 111, 139, 255),
    outline=(255, 247, 227, 92),
    ink=(43, 37, 34, 255),
    ecliptic=(165, 91, 60, 255),
    con_borders=(126, 118, 96, 96),
    constellations=(112, 89, 69, 132),
    con_label=(88, 72, 58, 255),
    label=(97, 86, 72, 255),
    star_label=(90, 82, 70, 255),
    ngc_label=(132, 82, 56, 255),
)

DAYLIGHT_BLUEPRINT_TRANSPARENT_THEME = RenderTheme(
    background=(255, 255, 255, 0),
    frame=(29, 82, 122, 255),
    coordinates=(32, 128, 196, 255),
    outline=(255, 255, 255, 112),
    ink=(12, 44, 68, 255),
    ecliptic=(214, 90, 52, 255),
    con_borders=(51, 150, 179, 156),
    constellations=(33, 106, 171, 168),
    con_label=(17, 88, 149, 255),
    label=(18, 58, 88, 255),
    star_label=(24, 78, 115, 255),
    ngc_label=(166, 74, 44, 255),
)

THEMES = {
    "paper": PAPER_THEME,
    "dark": DARK_THEME,
    "atlas": ATLAS_THEME,
    "ember": EMBER_THEME,
    "cyber": CYBER_THEME,
    "solarized_bright": SOLARIZED_BRIGHT_THEME,
    "lagoon": LAGOON_THEME,
    "sunset_pop": SUNSET_POP_THEME,
    "noir_neon": NOIR_NEON_THEME,
    "volcano": VOLCANO_THEME,
    "daylight_blueprint": DAYLIGHT_BLUEPRINT_THEME,
    "paper_transparent": PAPER_TRANSPARENT_THEME,
    "atlas_transparent": ATLAS_TRANSPARENT_THEME,
    "daylight_blueprint_transparent": DAYLIGHT_BLUEPRINT_TRANSPARENT_THEME,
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
        "scaleR": 1.0,
        "con_font_pt": 32.0,
        "bayer_font_pt": 9,
        "hip_font_pt": 7.5,
        "ngc_font_pt": 7.0,
        "figure_line_width": 3,
        "con_line_width": 3,
        "ecliptic_line_width": 4,
        "tick_width": 1,
    },
    "A1": {
        "factor": 1.0,
        "scaleR": 1.0,
        "con_font_pt": 27.0,
        "bayer_font_pt": 9,
        "hip_font_pt": 7.5,
        "ngc_font_pt": 7.0,
        "figure_line_width": 2,
        "con_line_width": 2,
        "ecliptic_line_width": 3,
        "tick_width": 1,
    },
    "A2": {
        "factor": 2.0,
        "scaleR": 1.5,
        "con_font_pt": 22.0,
        "bayer_font_pt": 7.5,
        "hip_font_pt": 7.5,
        "ngc_font_pt": 7.0,
        "figure_line_width": 2,
        "con_line_width": 2,
        "ecliptic_line_width": 2,
        "tick_width": 1,
    },
    "A3": {
        "factor": 2.0,
        "scaleR": 1.5,
        "con_font_pt": 20.0,
        "bayer_font_pt": 7.5,
        "hip_font_pt": 7.5,
        "ngc_font_pt": 7.0,
        "figure_line_width": 1,
        "con_line_width": 1,
        "ecliptic_line_width": 2,
        "tick_width": 1,
    },
    "A4": {
        "factor": 2.0,
        "scaleR": 1.5,
        "con_font_pt": 18.0,
        "bayer_font_pt": 10.0,
        "hip_font_pt": 10.0,
        "ngc_font_pt": 9.0,
        "figure_line_width": 1,
        "con_line_width": 1,
        "ecliptic_line_width": 1,
        "tick_width": 1,
    },
}

PROJECTION_MAG_DEFAULTS = {
    "A0": {
        "stereo": 8.0, "polar": 8.0, "gnomonic": 15.0,
        "orthographic": 8.0, "aitoff": 7.0, "mollweide": 7.0,
        "azeq": 8.0, "mercator": 7.0,
    },
    "A1": {
        "stereo": 7.0, "polar": 7.0, "gnomonic": 9.0,
        "orthographic": 7.0, "aitoff": 6.0, "mollweide": 6.0,
        "azeq": 6.0, "mercator": 6.0,
    },
    "A2": {
        "stereo": 7.0, "polar": 7.0, "gnomonic": 15.0,
        "orthographic": 6.0, "aitoff": 6.0, "mollweide": 6.0,
        "azeq": 6.0, "mercator": 6.0,
    },
    "A3": {
        "stereo": 6.0, "polar": 6.0, "gnomonic": 15.0,
        "orthographic": 5.0, "aitoff": 5.0, "mollweide": 5.0,
        "azeq": 5.0, "mercator": 5.0,
    },
    "A4": {
        "stereo": 5.0, "polar": 6.0, "gnomonic": 15.0,
        "orthographic": 5.0, "aitoff": 5.0, "mollweide": 5.0,
        "azeq": 5.0, "mercator": 5.0,
    },
}

PROJECTION_LABEL_LIMIT_DEFAULTS = {
    "A0": {
        "stereo": 7.0, "polar": 6.0, "gnomonic": 15.0,
        "orthographic": 6.0, "aitoff": 6.0, "mollweide": 6.0,
        "azeq": 6.0, "mercator": 6.0,
    },
    "A1": {
        "stereo": 6.0, "polar": 6.0, "gnomonic": 7.0,
        "orthographic": 3.0, "aitoff": 3.0, "mollweide": 3.0,
        "azeq": 3.0, "mercator": 3.0,
    },
    "A2": {
        "stereo": 6.0, "polar": 5.0, "gnomonic": 8.0,
        "orthographic": 3.0, "aitoff": 3.0, "mollweide": 3.0,
        "azeq": 3.0, "mercator": 3.0,
    },
    "A3": {
        "stereo": 5.0, "polar": 4.0, "gnomonic": 7.0,
        "orthographic": 3.5, "aitoff": 2.0, "mollweide": 2.0,
        "azeq": 2.0, "mercator": 2.0,
    },
    "A4": {
        "stereo": 4.0, "polar": 4.0, "gnomonic": 6.0,
        "orthographic": 2.0, "aitoff": 1.5, "mollweide": 1.5,
        "azeq":1.5, "mercator": 1.5,
    },
}

PROJECTION_NGC_LABEL_LIMIT_DEFAULTS = {
    "A0": {
        "stereo": 6.0, "polar": 6.0, "gnomonic": 15.0,
        "orthographic": 6.0, "aitoff": 6.0, "mollweide": 6.0,
        "azeq": 6.0, "mercator": 6.0,
    },
    "A1": {
        "stereo": 5.5, "polar": 5.5, "gnomonic": 10.0,
        "orthographic": 5.5, "aitoff": 5.5, "mollweide": 5.5,
        "azeq": 5.5, "mercator": 5.5,
    },
    "A2": {
        "stereo": 5.0, "polar": 5.0, "gnomonic": 9.0,
        "orthographic": 5.0, "aitoff": 5.0, "mollweide": 5.0,
        "azeq": 5.0, "mercator": 5.0,
    },
    "A3": {
        "stereo": 4.5, "polar": 4.5, "gnomonic": 8.0,
        "orthographic": 4.5, "aitoff": 4.5, "mollweide": 4.5,
        "azeq": 4.5, "mercator": 4.5,
    },
    "A4": {
        "stereo": 4.0, "polar": 4.0, "gnomonic": 7.0,
        "orthographic": 4.0, "aitoff": 4.0, "mollweide": 4.0,
        "azeq": 4.0, "mercator": 4.0,
    },
}

PROJECTION_NGC_MAG_DEFAULTS = {
    "A0": {
        "stereo": 8.0, "polar": 10.0, "gnomonic": 15.0,
        "orthographic": 10.0, "aitoff": 9.0, "mollweide": 9.0,
        "azeq": 9.0, "mercator": 9.0,
    },
    "A1": {
        "stereo": 7.0, "polar": 9.0, "gnomonic": 11.0,
        "orthographic": 9.0, "aitoff": 8.0, "mollweide": 8.0,
        "azeq": 8.0, "mercator": 8.0,
    },
    "A2": {
        "stereo": 7.0, "polar": 8.0, "gnomonic": 10.0,
        "orthographic": 8.0, "aitoff": 7.0, "mollweide": 7.0,
        "azeq": 7.0, "mercator": 7.0,
    },
    "A3": {
        "stereo": 6.0, "polar": 7.0, "gnomonic": 9.0,
        "orthographic": 7.0, "aitoff": 6.5, "mollweide": 6.5,
        "azeq": 6.5, "mercator": 6.5,
    },
    "A4": {
        "stereo": 6.0, "polar": 6.0, "gnomonic": 8.0,
        "orthographic": 6.0, "aitoff": 6.0, "mollweide": 6.0,
        "azeq": 6.0, "mercator": 6.0,
    },
}

PROJECTION_STAR_LABEL_MODE_DEFAULTS = {
    "stereo": "bayer",
    "polar": "bayer",
    "gnomonic": "priority",
    "orthographic": "proper",
    "aitoff": "proper",
    "mollweide": "proper",
    "azeq": "proper",
    "mercator": "proper",
}

PROJECTION_ORIENTATION_DEFAULTS = {
    "stereo": "portrait",
    "polar": "portrait",
    "gnomonic": "portrait",
    "orthographic": "portrait",
    "aitoff": "landscape",
    "mollweide": "landscape",
    "azeq": "portrait",
    "mercator": "landscape",
}

PROJECTION_CON_NAMES_DEFAULTS = {
    "A0": {
        "stereo": True, "polar": True, "gnomonic": True,
        "orthographic": False, "aitoff": False, "mollweide": False,
        "azeq": False, "mercator": False,
    },
    "A1": {
        "stereo": True, "polar": True, "gnomonic": True,
        "orthographic": False, "aitoff": False, "mollweide": False,
        "azeq": False, "mercator": False,
    },
    "A2": {
        "stereo": True, "polar": True, "gnomonic": True,
        "orthographic": False, "aitoff": False, "mollweide": False,
        "azeq": False, "mercator": False,
    },
    "A3": {
        "stereo": True, "polar": True, "gnomonic": True,
        "orthographic": False, "aitoff": False, "mollweide": False,
        "azeq": False, "mercator": False,
    },
    "A4": {
        "stereo": True, "polar": True, "gnomonic": True,
        "orthographic": False, "aitoff": False, "mollweide": False,
        "azeq": False, "mercator": False,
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


def resolve_mag_default(page_size: str, projection_type: str) -> float:
    return float(PROJECTION_MAG_DEFAULTS[page_size][projection_type])


def resolve_label_limit_default(page_size: str, projection_type: str) -> float:
    return float(PROJECTION_LABEL_LIMIT_DEFAULTS[page_size][projection_type])


def resolve_ngc_label_limit_default(page_size: str, projection_type: str) -> float:
    return float(PROJECTION_NGC_LABEL_LIMIT_DEFAULTS[page_size][projection_type])


def resolve_ngc_mag_default(page_size: str, projection_type: str) -> float:
    return float(PROJECTION_NGC_MAG_DEFAULTS[page_size][projection_type])


def resolve_star_label_mode_default(projection_type: str) -> str:
    return str(PROJECTION_STAR_LABEL_MODE_DEFAULTS[projection_type])


def resolve_orientation_default(projection_type: str) -> str:
    return str(PROJECTION_ORIENTATION_DEFAULTS[projection_type])


def resolve_con_names_default(page_size: str, projection_type: str) -> bool:
    return bool(PROJECTION_CON_NAMES_DEFAULTS[page_size][projection_type])