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
    assert args.scaleR == 1.5
    assert args.labelLimit == 4.0
    assert args.con_font == 83
    assert args.bayer_font == 38
    assert args.mag == 7.0
    assert args.catalogue.endswith("/data/tyc_catalog.dat")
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
    assert args.scaleR == 1.0


def test_parse_chart_args_converts_point_size_fonts_using_dpi() -> None:
    args = parse_chart_args(["--dpi", "300", "--bayer_font_pt", "6"])
    assert args.bayer_font == 25


def test_parse_chart_args_prefers_explicit_pixel_font_over_point_size() -> None:
    args = parse_chart_args(["--dpi", "300", "--bayer_font", "19", "--bayer_font_pt", "8"])
    assert args.bayer_font == 19


def test_parse_chart_args_applies_projection_aware_mag_defaults_for_page_size() -> None:
    stereo = parse_chart_args(["--page-size", "A3", "--type", "stereo"])
    polar = parse_chart_args(["--page-size", "A3", "--type", "polar"])
    gnomonic = parse_chart_args(["--page-size", "A3", "--type", "gnomonic"])
    assert stereo.mag == 7.0
    assert polar.mag == 7.0
    assert gnomonic.mag == 15.0


def test_parse_chart_args_applies_projection_aware_label_limits_for_page_size() -> None:
    stereo = parse_chart_args(["--page-size", "A2", "--type", "stereo"])
    polar = parse_chart_args(["--page-size", "A2", "--type", "polar"])
    gnomonic = parse_chart_args(["--page-size", "A2", "--type", "gnomonic"])
    assert stereo.labelLimit == 4.0
    assert polar.labelLimit == 4.0
    assert gnomonic.labelLimit == 6.0
    assert stereo.mag == 8.0
    assert polar.mag == 8.0


def test_parse_chart_args_applies_reviewed_large_format_stereo_defaults() -> None:
    a1 = parse_chart_args(["--page-size", "A1", "--type", "stereo"])
    a0 = parse_chart_args(["--page-size", "A0", "--type", "stereo"])

    assert a1.factor == 1.0
    assert a1.scaleR == 1.0
    assert a1.labelLimit == 7.0
    assert a1.mag == 10.0
    assert a1.con_font == 112
    assert a1.bayer_font == 38

    assert a0.factor == 1.0
    assert a0.scaleR == 1.0
    assert a0.labelLimit == 6.0
    assert a0.mag == 14.0
    assert a0.con_font == 133
    assert a0.bayer_font == 50


def test_parse_chart_args_keeps_explicit_label_limit_over_projection_page_default() -> None:
    args = parse_chart_args(["--page-size", "A2", "--type", "stereo", "--labelLimit", "3.5"])
    assert args.labelLimit == 3.5


def test_parse_chart_args_keeps_explicit_mag_over_projection_page_default() -> None:
    args = parse_chart_args(["--page-size", "A3", "--type", "stereo", "--mag", "10"])
    assert args.mag == 10.0


def test_parse_chart_args_accepts_theme_selection() -> None:
    args = parse_chart_args(["--theme", "dark"])
    assert args.theme == "dark"


def test_parse_chart_args_accepts_log_level_selection() -> None:
    args = parse_chart_args(["--log-level", "debug"])
    assert args.log_level == "DEBUG"


def test_parse_chart_args_accepts_epoch_override() -> None:
    args = parse_chart_args(["--epoch", "2026.0"])
    assert args.epoch == 2026.0


def test_parse_chart_args_uses_2026_epoch_by_default() -> None:
    args = parse_chart_args([])
    assert args.epoch == 2026.0


def test_parse_chart_args_keeps_explicit_catalogue_over_page_size_default() -> None:
    args = parse_chart_args(["--page-size", "A0", "--catalogue", "data/tycho2_abbr_new2.dat"])
    assert args.catalogue.endswith("/data/tycho2_abbr_new2.dat")
