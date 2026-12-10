import sys
from pathlib import Path

from starchart.cli import parse_chart_args, prepare_render_args
from starchart.models import ChartRuntime
from starchart.naming import fix_star_name, load_proper_name_lookup, load_tyc_proper_name_lookup
from starchart.projections import build_projection_context, calc_cmax, get_coords
from starchart.query import run_query
from starchart.render import draw_chart
from starchart.render_catalog import CatalogFonts, load_ngc, load_stars
from starchart.resources import load_runtime_fonts
from starchart.sky_data import load_doubles_index, load_variables_index
from starchart.terminal import configure_logging, console, progress

TYCHO_ROWS = 2558647


def main(params=None):
    args = parse_chart_args(params)
    configure_logging(args.log_level)
    console(f"{args}")

    if args.query is not None:
        result = run_query(args)
        if args.queryonly or not result:
            return

    image = render_chart(args)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        image.save(args.out, "PNG")
        return None
    return image


def render_chart(args):
    args = prepare_render_args(args)
    runtime = ChartRuntime(fonts=load_runtime_fonts(args))

    if args.type == "gnomonic":
        console(f"cmax: {calc_cmax(args.ra, args.dec, args.fov / 2)}")

    image = create_chart(args, runtime)
    console("image done")
    return image


def create_chart(args, runtime):
    args.projection_context = build_projection_context(args)
    args.doubles_set = load_doubles_index()
    args.variables_set = load_variables_index()
    if getattr(args, "star_label_mode", "priority") in {"priority", "proper"}:
        args.proper_name_lookup = load_proper_name_lookup()
        args.tyc_proper_name_lookup = load_tyc_proper_name_lookup()
    else:
        args.proper_name_lookup = {}
        args.tyc_proper_name_lookup = {}
    fonts = CatalogFonts(
        star_label=runtime.fonts.times,
        hip_label=runtime.fonts.arial,
        ngc_label=runtime.fonts.arial_small,
    )

    console("getting ngc...")
    ngc = load_ngc(args, fonts, get_coords, console)

    console("executing query...")
    stars = load_stars(
        args,
        fonts,
        fix_star_name,
        get_coords,
        console,
        lambda value, maximum: progress(runtime, value, maximum),
        TYCHO_ROWS,
    )

    console("drawing chart...")
    return draw_chart(stars, ngc, args, runtime)


if __name__ == "__main__":
    if sys.platform == "win32":
        import msvcrt
        import os

        msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
    main(sys.argv[1:])
