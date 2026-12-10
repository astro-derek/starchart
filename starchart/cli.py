from __future__ import annotations

import argparse
import sys

from starchart.catalog import resolve_repo_path
from starchart.models import ChartSettings
from starchart.presets import (
    PAGE_SIZES,
    THEMES,
    render_defaults_for_page_size,
    resolve_con_names_default,
    resolve_label_limit_default,
    resolve_mag_default,
    resolve_ngc_mag_default,
    resolve_ngc_label_limit_default,
    resolve_orientation_default,
    resolve_page_dimensions,
)
from starchart.resources import resolve_output_path

DEFAULT_A4_WIDTH = 8.27
DEFAULT_A4_HEIGHT = 11.69

PAGE_SIZE_OPTION_NAMES = ("--page-size",)
TARGET_OPTION_NAMES = ("--target",)
ORIENTATION_OPTION_NAMES = ("--orientation",)
WIDTH_OPTION_NAMES = ("-W", "--width")
HEIGHT_OPTION_NAMES = ("-H", "--height")
DPI_OPTION_NAMES = ("--dpi",)
SCALE_OPTION_NAMES = ("-S", "--scaleR")
FACTOR_OPTION_NAMES = ("-F", "--factor")
LABEL_LIMIT_OPTION_NAMES = ("-l", "--labelLimit")
MAG_OPTION_NAMES = ("-m", "--mag")
NGC_MAX_OPTION_NAMES = ("--ngc_max", "--ngc-max")
CON_FONT_OPTION_NAMES = ("--con_font", "--con-font")
BAYER_FONT_OPTION_NAMES = ("--bayer_font", "--bayer-font")
HIP_FONT_OPTION_NAMES = ("--hip_font", "--hip-font")
NGC_FONT_OPTION_NAMES = ("--ngc_font", "--ngc-font")
CON_FONT_PT_OPTION_NAMES = ("--con_font_pt", "--con-font-pt")
BAYER_FONT_PT_OPTION_NAMES = ("--bayer_font_pt", "--bayer-font-pt")
HIP_FONT_PT_OPTION_NAMES = ("--hip_font_pt", "--hip-font-pt")
NGC_FONT_PT_OPTION_NAMES = ("--ngc_font_pt", "--ngc-font-pt")
NGC_LABEL_LIMIT_OPTION_NAMES = ("--ngc_label_limit", "--ngc-label-limit")
FIGURE_LINE_WIDTH_OPTION_NAMES = ("--figure_line_width", "--figure-line-width")
CON_LINE_WIDTH_OPTION_NAMES = ("--con_line_width", "--con-line-width")
ECLIPTIC_LINE_WIDTH_OPTION_NAMES = ("--ecliptic_line_width", "--ecliptic-line-width")
ECLIPTIC_DATE_INTERVAL_OPTION_NAMES = ("--ecliptic_date_interval", "--ecliptic-date-interval")
TICK_WIDTH_OPTION_NAMES = ("--tick_width", "--tick-width")
CON_NAMES_OPTION_NAMES = ("--names", "--no-names")
LOG_LEVELS = ("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG")
CATALOGUE_OPTION_NAMES = ("-c", "--catalogue")

TARGET_DEFAULTS: dict[str, dict[str, float]] = {
    # Print-quality defaults keep existing behavior.
    "print": {
        "dpi": 300.0,
    },
    # Screen defaults prioritize practical pixel dimensions and responsiveness.
    "screen": {
        "dpi": 144.0,
        "factor": 1.0,
    },
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-t",
        "--type",
        choices=[
            "stereo",
            "polar",
            "gnomonic",
            "orthographic",
            "aitoff",
            "mollweide",
            "azeq",
            "mercator",
        ],
        default="stereo",
        help="type of projection to use for the chart",
    )
    parser.add_argument(
        "-r", "--ra", type=float, default=6, help="center of the chart in right ascension"
    )
    parser.add_argument(
        "-d", "--dec", type=float, default=0, help="center of the chart in declination"
    )
    parser.add_argument("-f", "--fov", type=float, default=5, help="fov for gnomonic projection")

    parser.add_argument(
        "-m", "--mag", type=float, default=9, help="lowest magnitude stars to chart"
    )
    parser.add_argument(
        "--epoch",
        type=float,
        default=2026.0,
        help="target epoch year for stellar proper-motion propagation",
    )
    parser.add_argument(
        "-l",
        "--labelLimit",
        type=float,
        default=6,
        help="only display labels on stars brighter than this",
    )

    parser.add_argument(
        "-c",
        "--catalogue",
        default="data/tycho2_abbr_new2.dat",
        help="catalogue to use for the query",
    )
    parser.add_argument(
        "--catalog_format", "--catalog-format",
        choices=["auto", "text", "binary"],
        default="auto",
        dest="catalog_format",
        help="catalog format for render-time star loading",
    )
    parser.add_argument(
        "--labels",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw labels on objects (use --no-labels to disable)",
    )
    parser.add_argument(
        "--grid",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw coordinate grid (use --no-grid to disable)",
    )
    parser.add_argument(
        "--borders",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw constellation border lines (use --no-borders to disable)",
    )
    parser.add_argument(
        "--figures",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw constellation figures (use --no-figures to disable)",
    )
    parser.add_argument(
        "--names",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw constellation names (use --no-names to disable)",
    )

    parser.add_argument(
        "-W", "--width", type=float, default=DEFAULT_A4_WIDTH, help="width of the chart"
    )
    parser.add_argument(
        "-H", "--height", type=float, default=DEFAULT_A4_HEIGHT, help="height of the chart"
    )
    parser.add_argument(
        "--page-size",
        dest="page_size",
        choices=sorted(PAGE_SIZES),
        default=None,
        help="named paper size preset such as A0, A1, A2, A3, or A4",
    )
    parser.add_argument(
        "--orientation",
        choices=["portrait", "landscape"],
        default="portrait",
        help="page orientation when using --page-size",
    )
    parser.add_argument(
        "--target",
        choices=["print", "screen"],
        default="print",
        help="render target profile: print (high resolution) or screen (lighter output)",
    )
    parser.add_argument("-S", "--scaleR", type=float, default=1, help="scale factor for objects")
    parser.add_argument(
        "-F", "--factor", type=float, default=3, help="size multiplier for drawing chart"
    )

    parser.add_argument("-q", "--query", default=None, help="query the data files")
    parser.add_argument(
        "-p", "--process", default=False, action="store_true", help="quit query on first result"
    )
    parser.add_argument(
        "--filter",
        default=False,
        action="store_true",
        help="filter stars outside the bounds",
    )
    parser.add_argument(
        "-n", "--ngc", default=False, action="store_true", help="only query ngc catalogue"
    )
    parser.add_argument(
        "--queryonly",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="stop after query without rendering a chart (use --no-queryonly to also render)",
    )

    parser.add_argument(
        "--ngc_max", "--ngc-max", dest="ngc_max", type=float, default=9, help="limiting magnitude for ngc objects"
    )
    parser.add_argument(
        "--ngc_label_limit",
        "--ngc-label-limit",
        dest="ngc_label_limit",
        type=float,
        default=None,
        help="limiting magnitude for ngc labels (defaults from --page-size preset)",
    )
    parser.add_argument("--rmax", type=float, default=50, help="max distance of label from object")
    parser.add_argument("--dpi", type=float, default=300, help="dots per inch for image")

    parser.add_argument(
        "--con_font", "--con-font", dest="con_font", type=int, default=64, help="size of font used for constellation labels"
    )
    parser.add_argument(
        "--bayer_font", "--bayer-font",
        dest="bayer_font",
        type=int,
        default=14,
        help="size of font used for stars identified by bayer / flamsteed",
    )
    parser.add_argument(
        "--hip_font", "--hip-font", dest="hip_font", type=int, default=12, help="size of font used for hipparchos ids"
    )
    parser.add_argument(
        "--ngc_font", "--ngc-font", dest="ngc_font", type=int, default=12, help="size of font used for ngc object labels"
    )
    parser.add_argument(
        "--con_font_pt", "--con-font-pt",
        dest="con_font_pt",
        type=float,
        default=None,
        help="constellation label font size used directly for rendering (no dpi conversion)",
    )
    parser.add_argument(
        "--bayer_font_pt", "--bayer-font-pt",
        dest="bayer_font_pt",
        type=float,
        default=None,
        help="bayer/flamsteed label font size used directly for rendering (no dpi conversion)",
    )
    parser.add_argument(
        "--hip_font_pt", "--hip-font-pt",
        dest="hip_font_pt",
        type=float,
        default=None,
        help="hipparchos label font size used directly for rendering (no dpi conversion)",
    )
    parser.add_argument(
        "--ngc_font_pt", "--ngc-font-pt",
        dest="ngc_font_pt",
        type=float,
        default=None,
        help="ngc label font size used directly for rendering (no dpi conversion)",
    )

    parser.add_argument("--out", default=None, help="filename for output")

    parser.add_argument("--figure_line_width", "--figure-line-width", dest="figure_line_width", type=int, default=1, help="width for figure lines")
    parser.add_argument("--con_line_width", "--con-line-width", dest="con_line_width", type=int, default=1, help="width for border lines")
    parser.add_argument("--ecliptic_line_width", "--ecliptic-line-width", dest="ecliptic_line_width", type=int, default=1, help="width for ecliptic")
    parser.add_argument("--ecliptic_date_interval", "--ecliptic-date-interval", dest="ecliptic_date_interval", type=int, default=0, help="show Sun date labels on ecliptic every N degrees (0 = disabled)")
    parser.add_argument("--tick_width", "--tick-width", dest="tick_width", type=int, default=1, help="width for tick lines")

    parser.add_argument(
        "--show_hip", "--show-hip",
        dest="show_hip",
        action="store_true",
        default=False,
        help="show hip number if no flamsteed or bayer name",
    )
    parser.add_argument(
        "--star-label-mode",
        dest="star_label_mode",
        choices=["priority", "proper", "bayer", "flamsteed", "hipparchos", "tycho", "none"],
        default="priority",
        help=(
            "how to label stars: "
            "'priority' uses proper->bayer->flamsteed->hipparchos->tycho; "
            "'proper', 'bayer', 'flamsteed', 'hipparchos', and 'tycho' force a specific system; "
            "'none' suppresses star name labels."
        ),
    )
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        default="paper",
        help="color palette to use for rendering",
    )
    parser.add_argument(
        "--log-level",
        choices=LOG_LEVELS,
        type=str.upper,
        default="INFO",
        help="logging verbosity for status output",
    )
    parser.add_argument(
        "--legend",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw symbol legend in the corner of the chart (use --no-legend to disable)",
    )
    parser.add_argument(
        "--scale-bar",
        dest="scale_bar",
        default=True,
        action=argparse.BooleanOptionalAction,
        help="draw an angular-scale bar in the bottom-right corner",
    )
    parser.add_argument(
        "--fov-circle",
        dest="fov_circle",
        type=float,
        default=0.0,
        help="draw a field-of-view circle of the given diameter in degrees at chart centre "
             "(0 disables)",
    )
    parser.add_argument(
        "--ngc-types",
        dest="ngc_types",
        default="",
        help="comma-separated NGC type filter: galaxy, open_cluster, globular, "
             "planetary_nebula, nebula, star_group (default: all types)",
    )
    parser.add_argument(
        "--highlight-messier",
        dest="highlight_messier",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="highlight Messier objects with a faint tinted fill",
    )
    parser.add_argument(
        "--common-names",
        dest="common_names",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="include common names (e.g. 'Orion Nebula') with DSO labels",
    )
    parser.add_argument(
        "--galactic-equator",
        dest="galactic_equator",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="draw the galactic equator as a second great-circle line",
    )
    parser.add_argument(
        "--show-variables",
        dest="show_variables",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="overlay an indicator on stars known to be variable (HIP V-flag)",
    )
    parser.add_argument(
        "--star-colors",
        dest="star_colors",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="tint stars by B-V color index (off by default; renders plain ink)",
    )
    parser.add_argument(
        "--show-pm-trails",
        dest="show_pm_trails",
        default=False,
        action=argparse.BooleanOptionalAction,
        help="draw a proper-motion trail for high-pm stars (catalog epoch to target epoch)",
    )
    return parser


def parse_chart_args(params=None):
    if params is None:
        params = sys.argv[1:]

    namespace = build_parser().parse_args(params)
    values = vars(namespace)
    apply_page_size_preset(values, params)
    apply_target_defaults(values, params)
    apply_font_point_sizes(values, params)
    values["catalogue"] = str(resolve_repo_path(values["catalogue"]))
    if values["out"]:
        values["out"] = str(resolve_output_path(values["out"]))
    values.pop("con_font_pt", None)
    values.pop("bayer_font_pt", None)
    values.pop("hip_font_pt", None)
    values.pop("ngc_font_pt", None)
    values.pop("target", None)
    return ChartSettings(**values)


def option_was_supplied(params, option_names: tuple[str, ...]) -> bool:
    for token in params:
        for option_name in option_names:
            if token == option_name or token.startswith(f"{option_name}="):
                return True
    return False


def apply_page_size_preset(values: dict[str, object], params: list[str]) -> None:
    page_size = values.get("page_size")
    if page_size is None:
        return

    if not option_was_supplied(params, ORIENTATION_OPTION_NAMES):
        values["orientation"] = resolve_orientation_default(str(values["type"]))

    dimensions = resolve_page_dimensions(str(page_size), str(values["orientation"]))
    if not option_was_supplied(params, WIDTH_OPTION_NAMES):
        values["width"] = dimensions.width_inches
    if not option_was_supplied(params, HEIGHT_OPTION_NAMES):
        values["height"] = dimensions.height_inches
    if not option_was_supplied(params, MAG_OPTION_NAMES):
        values["mag"] = resolve_mag_default(str(page_size), str(values["type"]))
    if not option_was_supplied(params, NGC_MAX_OPTION_NAMES):
        values["ngc_max"] = resolve_ngc_mag_default(str(page_size), str(values["type"]))
    if not option_was_supplied(params, LABEL_LIMIT_OPTION_NAMES):
        values["labelLimit"] = resolve_label_limit_default(str(page_size), str(values["type"]))
    if not option_was_supplied(params, NGC_LABEL_LIMIT_OPTION_NAMES):
        values["ngc_label_limit"] = resolve_ngc_label_limit_default(
            str(page_size), str(values["type"])
        )
    if not option_was_supplied(params, CON_NAMES_OPTION_NAMES):
        values["names"] = resolve_con_names_default(str(page_size), str(values["type"]))
    if not option_was_supplied(params, CATALOGUE_OPTION_NAMES):
        values["catalogue"] = "data/tyc_catalog.dat"

    default_overrides = {
        "factor": FACTOR_OPTION_NAMES,
        "scaleR": SCALE_OPTION_NAMES,
        "con_font_pt": CON_FONT_PT_OPTION_NAMES,
        "bayer_font_pt": BAYER_FONT_PT_OPTION_NAMES,
        "hip_font_pt": HIP_FONT_PT_OPTION_NAMES,
        "ngc_font_pt": NGC_FONT_PT_OPTION_NAMES,
        "figure_line_width": FIGURE_LINE_WIDTH_OPTION_NAMES,
        "con_line_width": CON_LINE_WIDTH_OPTION_NAMES,
        "ecliptic_line_width": ECLIPTIC_LINE_WIDTH_OPTION_NAMES,
        "tick_width": TICK_WIDTH_OPTION_NAMES,
    }
    for key, default_value in render_defaults_for_page_size(str(page_size)).items():
        if not option_was_supplied(params, default_overrides[key]):
            values[key] = default_value


def apply_target_defaults(values: dict[str, object], params: list[str]) -> None:
    target = str(values.get("target", "print"))
    defaults = TARGET_DEFAULTS.get(target)
    if not defaults:
        return

    if "dpi" in defaults and not option_was_supplied(params, DPI_OPTION_NAMES):
        values["dpi"] = float(defaults["dpi"])
    if "factor" in defaults and not option_was_supplied(params, FACTOR_OPTION_NAMES):
        values["factor"] = float(defaults["factor"])


def points_to_pixels(points: float, dpi: float) -> int:
    del dpi
    return max(1, round(points))


def apply_font_point_sizes(values: dict[str, object], params: list[str]) -> None:
    dpi = float(values["dpi"])
    font_keys = [
        ("con_font", "con_font_pt", CON_FONT_OPTION_NAMES),
        ("bayer_font", "bayer_font_pt", BAYER_FONT_OPTION_NAMES),
        ("hip_font", "hip_font_pt", HIP_FONT_OPTION_NAMES),
        ("ngc_font", "ngc_font_pt", NGC_FONT_OPTION_NAMES),
    ]
    for pixel_key, point_key, pixel_option_names in font_keys:
        point_size = values.get(point_key)
        if point_size is None:
            continue
        if option_was_supplied(params, pixel_option_names):
            continue
        values[pixel_key] = points_to_pixels(float(point_size), dpi)


def prepare_render_args(args):
    args.width = args.width * args.dpi
    args.height = args.height * args.dpi
    return args
