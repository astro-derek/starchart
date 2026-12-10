from __future__ import annotations

from starchart.cli import parse_chart_args, prepare_render_args


def test_parse_chart_args_resolves_workspace_relative_paths() -> None:
    args = parse_chart_args(["--catalogue", "data/tycho2_abbr_new2.dat", "--out", "smoke/test.png"])
    assert args.catalogue.endswith("/data/tycho2_abbr_new2.dat")
    assert args.out.endswith("/generated/smoke/test.png")


def test_prepare_render_args_scales_dimensions_and_preserves_gnomonic_page_aspect() -> None:
    args = parse_chart_args(["--type", "gnomonic", "--width", "2", "--height", "3", "--dpi", "100"])
    prepare_render_args(args)
    assert args.width == 200.0
    assert args.height == 300.0


def test_prepare_render_args_preserves_page_aspect_for_full_sky() -> None:
    args = parse_chart_args(["--type", "aitoff", "--page-size", "A4", "--orientation", "landscape"])
    prepare_render_args(args)
    assert args.width == 3507.0
    assert args.height == 2481.0


def test_prepare_render_args_preserves_page_aspect_for_polar_ortho_and_azeq() -> None:
    for projection_type in ("polar", "orthographic", "azeq"):
        args = parse_chart_args(["--type", projection_type, "--page-size", "A4", "--orientation", "landscape"])
        prepare_render_args(args)
        assert args.width == 3507.0
        assert args.height == 2481.0


def test_parse_chart_args_applies_page_size_defaults() -> None:
    args = parse_chart_args(["--page-size", "A3"])
    assert args.width == 11.69
    assert args.height == 16.54
    assert args.factor == 2.0
    assert args.scaleR == 1.5
    assert args.labelLimit == 5.0
    assert args.ngc_label_limit == 4.5
    assert args.con_font == 20
    assert args.bayer_font == 8
    assert args.mag == 6.0
    assert args.ngc_max == 6.0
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
    assert args.scaleR == 1.5


def test_parse_chart_args_uses_point_size_fonts_without_dpi_scaling() -> None:
    args = parse_chart_args(["--dpi", "300", "--bayer_font_pt", "6"])
    assert args.bayer_font == 6


def test_parse_chart_args_prefers_explicit_pixel_font_over_point_size() -> None:
    args = parse_chart_args(["--dpi", "300", "--bayer_font", "19", "--bayer_font_pt", "8"])
    assert args.bayer_font == 19


def test_parse_chart_args_applies_screen_target_defaults() -> None:
    args = parse_chart_args(["--target", "screen"])
    assert args.dpi == 144.0
    assert args.factor == 1.0


def test_parse_chart_args_keeps_explicit_overrides_over_screen_target_defaults() -> None:
    args = parse_chart_args(["--target", "screen", "--dpi", "200", "--factor", "2.5"])
    assert args.dpi == 200.0
    assert args.factor == 2.5


def test_parse_chart_args_uses_direct_font_sizes_with_screen_target() -> None:
    args = parse_chart_args(["--target", "screen", "--bayer_font_pt", "9"])
    assert args.bayer_font == 9


def test_parse_chart_args_applies_projection_aware_mag_defaults_for_page_size() -> None:
    stereo = parse_chart_args(["--page-size", "A3", "--type", "stereo"])
    polar = parse_chart_args(["--page-size", "A3", "--type", "polar"])
    gnomonic = parse_chart_args(["--page-size", "A3", "--type", "gnomonic"])
    assert stereo.mag == 6.0
    assert polar.mag == 6.0
    assert gnomonic.mag == 15.0


def test_parse_chart_args_applies_projection_aware_label_limits_for_page_size() -> None:
    stereo = parse_chart_args(["--page-size", "A2", "--type", "stereo"])
    polar = parse_chart_args(["--page-size", "A2", "--type", "polar"])
    gnomonic = parse_chart_args(["--page-size", "A2", "--type", "gnomonic"])
    assert stereo.labelLimit == 6.0
    assert polar.labelLimit == 5.0
    assert gnomonic.labelLimit == 8.0
    assert stereo.mag == 7.0
    assert polar.mag == 7.0


def test_parse_chart_args_applies_reviewed_large_format_stereo_defaults() -> None:
    a1 = parse_chart_args(["--page-size", "A1", "--type", "stereo"])
    a0 = parse_chart_args(["--page-size", "A0", "--type", "stereo"])

    assert a1.factor == 1.0
    assert a1.scaleR == 1.0
    assert a1.labelLimit == 6.0
    assert a1.mag == 7.0
    assert a1.con_font == 27
    assert a1.bayer_font == 9

    assert a0.factor == 1.0
    assert a0.scaleR == 1.0
    assert a0.labelLimit == 7.0
    assert a0.mag == 8.0
    assert a0.con_font == 32
    assert a0.bayer_font == 9


def test_parse_chart_args_keeps_explicit_label_limit_over_projection_page_default() -> None:
    args = parse_chart_args(["--page-size", "A2", "--type", "stereo", "--labelLimit", "3.5"])
    assert args.labelLimit == 3.5


def test_parse_chart_args_applies_projection_aware_ngc_label_limit_defaults() -> None:
    a4 = parse_chart_args(["--page-size", "A4", "--type", "stereo"])
    a3 = parse_chart_args(["--page-size", "A3", "--type", "stereo"])
    a2 = parse_chart_args(["--page-size", "A2", "--type", "stereo"])
    a1 = parse_chart_args(["--page-size", "A1", "--type", "stereo"])
    a0 = parse_chart_args(["--page-size", "A0", "--type", "stereo"])

    assert a4.ngc_label_limit == 4.0
    assert a3.ngc_label_limit == 4.5
    assert a2.ngc_label_limit == 5.0
    assert a1.ngc_label_limit == 5.5
    assert a0.ngc_label_limit == 6.0


def test_parse_chart_args_applies_projection_aware_ngc_mag_defaults() -> None:
    a4 = parse_chart_args(["--page-size", "A4", "--type", "stereo"])
    a3 = parse_chart_args(["--page-size", "A3", "--type", "stereo"])
    a2 = parse_chart_args(["--page-size", "A2", "--type", "stereo"])
    a1 = parse_chart_args(["--page-size", "A1", "--type", "stereo"])
    a0 = parse_chart_args(["--page-size", "A0", "--type", "stereo"])

    assert a4.ngc_max == 6.0
    assert a3.ngc_max == 6.0
    assert a2.ngc_max == 7.0
    assert a1.ngc_max == 7.0
    assert a0.ngc_max == 8.0


def test_parse_chart_args_keeps_explicit_ngc_mag_over_page_default() -> None:
    args = parse_chart_args(["--page-size", "A4", "--ngc-max", "8.5"])
    assert args.ngc_max == 8.5


def test_parse_chart_args_keeps_explicit_ngc_label_limit_over_page_default() -> None:
    args = parse_chart_args(["--page-size", "A4", "--ngc-label-limit", "6.5"])
    assert args.ngc_label_limit == 6.5


def test_parse_chart_args_applies_con_names_default_from_preset() -> None:
    args = parse_chart_args(["--page-size", "A3", "--type", "stereo"])
    from starchart.presets import resolve_con_names_default
    assert args.names == resolve_con_names_default("A3", "stereo")


def test_parse_chart_args_con_names_defaults_false_for_full_sky_projections() -> None:
    for proj in ("orthographic", "aitoff", "mollweide", "azeq", "mercator"):
        args = parse_chart_args(["--page-size", "A3", "--type", proj])
        assert args.names is False, f"expected names=False for {proj}"


def test_parse_chart_args_con_names_defaults_true_for_stereo_polar_gnomonic() -> None:
    for proj in ("stereo", "polar", "gnomonic"):
        args = parse_chart_args(["--page-size", "A3", "--type", proj])
        assert args.names is True, f"expected names=True for {proj}"


def test_parse_chart_args_explicit_no_names_overrides_preset() -> None:
    args = parse_chart_args(["--page-size", "A3", "--type", "stereo", "--no-names"])
    assert args.names is False


def test_parse_chart_args_explicit_names_overrides_preset() -> None:
    args = parse_chart_args(["--page-size", "A4", "--type", "aitoff", "--names"])
    assert args.names is True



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


def test_parse_chart_args_star_label_mode_defaults_to_priority() -> None:
    args = parse_chart_args([])
    assert args.star_label_mode == "priority"


def test_parse_chart_args_star_label_mode_accepts_proper() -> None:
    args = parse_chart_args(["--star-label-mode", "proper"])
    assert args.star_label_mode == "proper"


def test_parse_chart_args_star_label_mode_accepts_specific_systems() -> None:
    assert parse_chart_args(["--star-label-mode", "bayer"]).star_label_mode == "bayer"
    assert parse_chart_args(["--star-label-mode", "flamsteed"]).star_label_mode == "flamsteed"
    assert parse_chart_args(["--star-label-mode", "hipparchos"]).star_label_mode == "hipparchos"
    assert parse_chart_args(["--star-label-mode", "tycho"]).star_label_mode == "tycho"
    assert parse_chart_args(["--star-label-mode", "none"]).star_label_mode == "none"

