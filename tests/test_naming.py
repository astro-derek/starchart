from __future__ import annotations

from starchart.naming import fix_star_name, load_proper_name_lookup, parse_designation_fields


def test_fix_star_name_replaces_greek_abbreviation() -> None:
    assert fix_star_name("Alp") == "\u03b1"
    assert fix_star_name("Bet") == "\u03b2"
    assert fix_star_name("25Del CMa") == "25\u03b4 CMa"


def test_fix_star_name_leaves_plain_text_unchanged() -> None:
    assert fix_star_name("Sirius") == "Sirius"


def test_load_proper_name_lookup_returns_dict() -> None:
    lookup = load_proper_name_lookup()
    assert isinstance(lookup, dict)


def test_load_proper_name_lookup_contains_sirius() -> None:
    """Sirius = HIP 32349 must be in the IAU proper-name data."""
    lookup = load_proper_name_lookup()
    assert lookup.get("32349") == "Sirius"


def test_load_proper_name_lookup_contains_betelgeuse() -> None:
    """Betelgeuse = HIP 27989."""
    lookup = load_proper_name_lookup()
    assert lookup.get("27989") == "Betelgeuse"


def test_parse_designation_fields_extracts_bayer_and_flamsteed() -> None:
    bayer, flamsteed = parse_designation_fields("25Del CMa")
    assert bayer == "\u03b4"
    assert flamsteed == "25"


def test_parse_designation_fields_handles_bayer_only() -> None:
    bayer, flamsteed = parse_designation_fields("Gam2Vel")
    assert bayer == "\u03b32"
    assert flamsteed == ""


def test_parse_designation_fields_handles_two_letter_greek_abbreviation() -> None:
    bayer, flamsteed = parse_designation_fields("Mu For")
    assert bayer == "\u03bc"
    assert flamsteed == ""


def test_parse_designation_fields_handles_flamsteed_plus_two_letter_bayer() -> None:
    bayer, flamsteed = parse_designation_fields("111Xi Psc")
    assert bayer == "\u03be"
    assert flamsteed == "111"


def test_parse_designation_fields_handles_constellation_component_suffix() -> None:
    bayer, flamsteed = parse_designation_fields("65Xi 1Cet")
    assert bayer == "\u03be1"
    assert flamsteed == "65"
