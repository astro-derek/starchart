from __future__ import annotations

from types import SimpleNamespace

from starchart.render_catalog import (
    CatalogFonts,
    get_point,
    ngc_dec,
    ngc_ra,
    parse_binary_star,
    parse_star,
)


def make_args(**overrides):
    values = {
        "mag": 6.0,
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
    assert star.name == "Alp"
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
