from __future__ import annotations

import csv
import re
from pathlib import Path

GREEK_ABBREVIATIONS = {
    "Alp": "\u03b1",
    "Bet": "\u03b2",
    "Gam": "\u03b3",
    "Del": "\u03b4",
    "Eps": "\u03b5",
    "Zet": "\u03b6",
    "Eta": "\u03b7",
    "Iot": "\u03b9",
    "The": "\u03b8",
    "Kap": "\u03ba",
    "Lam": "\u03bb",
    "Mu": "\u03bc",
    "Nu": "\u03bd",
    "Xi": "\u03be",
    "Omi": "\u03bf",
    "Pi": "\u03c0",
    "Rho": "\u03c1",
    "Sig": "\u03c3",
    "Tau": "\u03c4",
    "Ups": "\u03c5",
    "Phi": "\u03c6",
    "Chi": "\u03c7",
    "Psi": "\u03c8",
    "Ome": "\u03c9",
}

_DESIGNATION_RE = re.compile(
    r"^(?:(\d{1,3})\s*)?([A-Za-z]{2,3})(\d?)\s*(?:(\d)\s*)?([A-Za-z]{3})$"
)
_FLAMSTEED_ONLY_RE = re.compile(r"^(\d{1,3})\s*([A-Za-z]{3})$")
_DECIMAL_RE = re.compile(r"[+-]?(?:\d+\.\d*|\.\d+)")
_GREEK_TOKEN_RE = re.compile(
    r"(" + "|".join(GREEK_ABBREVIATIONS.keys()) + r")",
    re.IGNORECASE,
)


def fix_star_name(name: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        token = match.group(1)
        key = token[0].upper() + token[1:].lower()
        return GREEK_ABBREVIATIONS.get(key, token)

    return _GREEK_TOKEN_RE.sub(_replace, name, count=1)


def parse_designation_fields(raw_name: str) -> tuple[str, str]:
    """Split a Tycho abbreviated designation into Bayer and Flamsteed fields.

    Returns a tuple `(bayer, flamsteed)` with empty strings for unavailable
    fields. For patterns like `25Del CMa`, both fields are returned.
    """
    name = " ".join(raw_name.strip().split())
    # Full Tycho-2 text rows have declination in the abbreviated name column.
    # Reject coordinate values before falling back to a free-form designation.
    if not name or _DECIMAL_RE.fullmatch(name):
        return ("", "")

    match = _DESIGNATION_RE.match(name)
    if match:
        flam_no, greek, greek_suffix, constellation_suffix, constellation = match.groups()
        greek_token = greek[0].upper() + greek[1:].lower()
        bayer = ""
        flamsteed = ""
        if greek_token in GREEK_ABBREVIATIONS:
            greek_char = GREEK_ABBREVIATIONS[greek_token]
            suffix = f"{greek_suffix or ''}{constellation_suffix or ''}"
            bayer = f"{greek_char}{suffix}"
        if flam_no:
            flamsteed = flam_no
        return (bayer, flamsteed)

    match = _FLAMSTEED_ONLY_RE.match(name)
    if match:
        flam_no, _constellation = match.groups()
        return ("", flam_no)

    normalized = fix_star_name(name)
    if normalized and normalized[0].isdigit():
        return ("", normalized)
    return (normalized, "")


_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_IAU_NAMES_PATH = _DATA_DIR / "star_names_iau.csv"
_TYC_PROPER_NAMES_PATH = _DATA_DIR / "tyc_proper_names.csv"


def load_proper_name_lookup() -> dict[str, str]:
    """Return a dict mapping HIP number string → IAU proper name.

    Reads ``data/star_names_iau.csv`` (generated from the IAU Working Group
    on Star Names catalog).  Returns an empty dict if the file is absent.
    """
    if not _IAU_NAMES_PATH.exists():
        return {}
    lookup: dict[str, str] = {}
    with _IAU_NAMES_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hip = row.get("hip", "").strip()
            name = row.get("name", "").strip()
            if hip and name:
                lookup[hip] = name
    return lookup


def load_tyc_proper_name_lookup() -> dict[str, str]:
    """Return a dict mapping TYC id string → IAU proper name.

    Covers bright stars absent from the Tycho-2 HIP cross-reference (e.g.
    Sirius, Canopus, Vega) that were position-matched to IAU names at catalog
    build time.  Reads ``data/tyc_proper_names.csv``.  Returns an empty dict
    if the file is absent.
    """
    if not _TYC_PROPER_NAMES_PATH.exists():
        return {}
    lookup: dict[str, str] = {}
    with _TYC_PROPER_NAMES_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tyc = row.get("tyc", "").strip()
            name = row.get("name", "").strip()
            if tyc and name:
                lookup[tyc] = name
    return lookup
