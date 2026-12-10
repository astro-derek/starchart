from __future__ import annotations

from types import SimpleNamespace

from starchart.render_catalog import (
    CATALOG_EPOCH_J1991_25,
    CatalogFonts,
    apply_epoch_offset,
    get_point,
    ngc_dec,
    ngc_ra,
    parse_binary_star,
    parse_star,
)


def make_args(**overrides):
    values = {
        "mag": 6.0,
        "epoch": CATALOG_EPOCH_J1991_25,
        "labels": True,
        "show_hip": False,
        "labelLimit": 6.0,
        "width": 1000.0,
        "height": 1000.0,
        "factor": 1.0,
        "projection_context": object(),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def make_fonts():
    return CatalogFonts(star_label="star-font", hip_label="hip-font", ngc_label="ngc-font")


def test_parse_star_uses_catalog_name_when_labels_enabled() -> None:
    row = [""] * 15
    row[3] = "Alp Ori"
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"
    row[13] = "2.5"
    row[14] = "999"

    star = parse_star(
        row, make_args(), make_fonts(), lambda value: value, lambda *_: {"x": 10, "y": 20}
    )
    assert star is not None
    assert star.name == "\u03b1"
    assert star.con == "Ori"
    assert star.font == "star-font"


def test_parse_star_falls_back_to_hip_label_when_enabled() -> None:
    row = [""] * 15
    row[0] = "1234-567"
    row[1] = "42"
    row[3] = ""
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"
    row[13] = "2.5"
    row[14] = "999"

    star = parse_star(
        row,
        make_args(show_hip=True),
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )
    assert star is not None
    assert star.name == "42"
    assert star.font == "hip-font"


def test_parse_binary_star_uses_tyc_when_hip_missing() -> None:
    record = (
        b"1234-567\0\0\0\0",
        b"\0\0\0\0\0\0\0\0",
        b"\0\0\0\0\0\0\0\0\0\0",
        5.0,
        10.0,
        2.5,
        999.0,
    )
    star = parse_binary_star(
        record,
        make_args(show_hip=True),
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )
    assert star is not None
    assert star.name == "1234-567"
    assert star.font == "hip-font"


def test_parse_star_bayer_mode_overrides_proper_name() -> None:
    row = [""] * 15
    row[0] = "1234-567"
    row[1] = "27989"
    row[3] = "Alp Ori"
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"
    row[13] = "2.5"
    row[14] = "999"

    args = make_args(star_label_mode="bayer", proper_name_lookup={"27989": "Betelgeuse"})
    star = parse_star(
        row,
        args,
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )

    assert star is not None
    assert star.name == "\u03b1"


def test_parse_star_flamsteed_mode_returns_number_only() -> None:
    row = [""] * 15
    row[0] = "1234-567"
    row[1] = "27989"
    row[3] = "58Alp Ori"
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"
    row[13] = "2.5"
    row[14] = "999"

    args = make_args(star_label_mode="flamsteed", proper_name_lookup={"27989": "Betelgeuse"})
    star = parse_star(
        row,
        args,
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )

    assert star is not None
    assert star.name == "58"


def test_get_point_returns_none_when_transformed_point_is_off_canvas() -> None:
    row = [""] * 15
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"

    point = get_point(
        row,
        make_args(width=100.0, height=100.0),
        lambda *_: {"x": 101, "y": 10},
        filter_bounds=True,
    )
    assert point is None


def test_get_point_uses_factor_scaled_bounds() -> None:
    row = [""] * 15
    row[6] = "5"
    row[7] = "0"
    row[8] = "0"
    row[9] = "+"
    row[10] = "10"
    row[11] = "0"
    row[12] = "0"

    point = get_point(
        row,
        make_args(width=100.0, height=100.0, factor=2.0),
        lambda *_: {"x": 150, "y": 50},
        filter_bounds=True,
    )
    assert point is not None


def test_parse_binary_star_uses_factor_scaled_bounds() -> None:
    record = (
        b"1234-567\0\0\0\0",
        b"42\0\0\0\0\0\0",
        b"Alp Ori\0\0\0",
        5.0,
        10.0,
        2.5,
        999.0,
    )
    star = parse_binary_star(
        record,
        make_args(width=100.0, height=100.0, factor=2.0),
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 150, "y": 50},
    )
    assert star is not None


def test_ngc_coordinate_helpers_handle_signs() -> None:
    assert ngc_ra("3", "30", "0") == 3.5
    assert ngc_dec("-", "12", "30", "0") == -12.5
    assert ngc_dec("+", "12", "30", "0") == 12.5


def test_apply_epoch_offset_is_noop_at_catalog_epoch() -> None:
    ra, dec = apply_epoch_offset(5.0, 20.0, 100.0, -50.0, CATALOG_EPOCH_J1991_25)
    assert ra == 5.0
    assert dec == 20.0


def test_apply_epoch_offset_applies_precession_without_proper_motion() -> None:
    ra, dec = apply_epoch_offset(10.0, 20.0, 0.0, 0.0, 2026.0)
    assert abs(ra - 10.0) > 1.0e-6
    assert abs(dec - 20.0) > 1.0e-6


def test_parse_star_tycho2_uses_visual_magnitude_column() -> None:
    row = [""] * 23
    row[0] = "0001 00008 1"
    row[2] = "150.0"
    row[3] = "10.0"
    row[4] = "0.0"
    row[5] = "0.0"
    row[19] = "10.0"
    row[20] = "0.1"

    star = parse_star(
        row,
        make_args(mag=6.0),
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )

    assert star is None


def test_tycho2_text_label_falls_back_to_identifier_instead_of_declination() -> None:
    row = [""] * 32
    row[0] = "4669 00996 1"
    row[2] = "100.0"
    row[3] = "-5.70761634"
    row[19] = "4.727"

    star = parse_star(
        row, make_args(), make_fonts(), lambda value: value, lambda *_: {"x": 10, "y": 20}
    )

    assert star is not None
    assert star.name == "4669-00996-1"
    assert star.font == "hip-font"


def test_parse_star_tycho2_supplement_uses_vt_column() -> None:
    row = [""] * 18
    row[0] = "0015 01286 1"
    row[2] = "14.75945681"
    row[3] = "+02.66526179"
    row[11] = "12.417"
    row[13] = "11.063"
    row[15] = "236"

    star = parse_star(
        row,
        make_args(mag=6.0),
        make_fonts(),
        lambda value: value,
        lambda *_: {"x": 10, "y": 20},
    )

    assert star is None
