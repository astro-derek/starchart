from __future__ import annotations

from starchart.naming import fix_star_name


def test_fix_star_name_replaces_greek_abbreviation() -> None:
    assert fix_star_name("Alp") == "\u03b1"
    assert fix_star_name("Bet") == "\u03b2"


def test_fix_star_name_leaves_plain_text_unchanged() -> None:
    assert fix_star_name("Sirius") == "Sirius"
