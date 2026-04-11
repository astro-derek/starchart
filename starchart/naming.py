from __future__ import annotations

import re

GREEK_REPLACEMENTS = (
    (re.compile(r".*Alp"), "\u03b1"),
    (re.compile(r".*Bet"), "\u03b2"),
    (re.compile(r".*Gam"), "\u03b3"),
    (re.compile(r".*Del"), "\u03b4"),
    (re.compile(r".*Eps"), "\u03b5"),
    (re.compile(r".*Zet"), "\u03b6"),
    (re.compile(r".*Eta"), "\u03b7"),
    (re.compile(r".*Iot"), "\u03b9"),
    (re.compile(r".*The"), "\u03b8"),
    (re.compile(r".*Kap"), "\u03ba"),
    (re.compile(r".*Lam"), "\u03bb"),
    (re.compile(r".*Mu"), "\u03bc"),
    (re.compile(r".*Nu"), "\u03bd"),
    (re.compile(r".*Xi"), "\u03be"),
    (re.compile(r".*Omi"), "\u03bf"),
    (re.compile(r".*Pi"), "\u03c0"),
    (re.compile(r".*Rho"), "\u03c1"),
    (re.compile(r".*Sig"), "\u03c3"),
    (re.compile(r".*Tau"), "\u03c4"),
    (re.compile(r".*Ups"), "\u03c5"),
    (re.compile(r".*Phi"), "\u03c6"),
    (re.compile(r".*Chi"), "\u03c7"),
    (re.compile(r".*Psi"), "\u03c8"),
    (re.compile(r".*Ome"), "\u03c9"),
)


def fix_star_name(name: str) -> str:
    normalized = name
    for pattern, replacement in GREEK_REPLACEMENTS:
        normalized = pattern.sub(replacement, normalized, 1)
    return normalized
