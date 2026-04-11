from __future__ import annotations

from starchart.cli import parse_chart_args, prepare_render_args


def test_parse_chart_args_resolves_workspace_relative_paths() -> None:
    args = parse_chart_args(["--catalogue", "data/tycho2_abbr_new2.dat", "--out", "smoke/test.png"])
    assert args.catalogue.endswith("/data/tycho2_abbr_new2.dat")
    assert args.out.endswith("/generated/smoke/test.png")


def test_prepare_render_args_scales_dimensions_and_squares_gnomonic() -> None:
    args = parse_chart_args(["--type", "gnomonic", "--width", "2", "--height", "3", "--dpi", "100"])
    prepare_render_args(args)
    assert args.width == 200.0
    assert args.height == 200.0


def test_parse_chart_args_applies_page_size_defaults() -> None:
    args = parse_chart_args(["--page-size", "A3"])
    assert args.width == 11.69
    assert args.height == 16.54
    assert args.factor == 2.0
    assert args.scaleR == 1.25
    assert args.bayer_font == 18
    assert args.theme == "paper"


def test_parse_chart_args_supports_landscape_page_orientation() -> None:
    args = parse_chart_args(["--page-size", "A4", "--orientation", "landscape"])
    assert args.width == 11.69
    assert args.height == 8.27


def test_parse_chart_args_keeps_explicit_overrides_over_page_defaults() -> None:
    args = parse_chart_args(["--page-size", "A2", "--width", "10", "--bayer_font", "99"])
    assert args.width == 10.0
    assert args.height == 23.39
    assert args.bayer_font == 99
    assert args.scaleR == 1.5


def test_parse_chart_args_accepts_theme_selection() -> None:
    args = parse_chart_args(["--theme", "dark"])
    assert args.theme == "dark"


def test_parse_chart_args_accepts_log_level_selection() -> None:
    args = parse_chart_args(["--log-level", "debug"])
    assert args.log_level == "DEBUG"
