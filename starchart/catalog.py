from __future__ import annotations

import struct
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_DIR / "data"
GENERATED_DIR = REPO_DIR / "generated"
CATALOG_CACHE_DIR = GENERATED_DIR / "catalogs"

TYCHO2_MAIN_FILENAME = "tyc_catalog.dat"
TYCHO2_SUPPLEMENT_FILENAMES = ("suppl_1.dat", "suppl_2.dat")

RUNTIME_CATALOG_RECORD = struct.Struct("<12s8s10sddff")
RUNTIME_CATALOG_RECORD_PM = struct.Struct("<12s8s10sddffff")
# PM record extended with a trailing B-V color index (NaN when unknown).
RUNTIME_CATALOG_RECORD_PM_BV = struct.Struct("<12s8s10sddfffff")

CATALOG_EPOCH_J1991_25 = 1991.25

TYC = 0
HIP = 1
HD = 2
NAME = 3
RAH = 6
RAM = 7
RAS = 8
DE_SIGN = 9
DED = 10
DEM = 11
DES = 12
VMAG = 13
PROX = 14

TYC2_TYC = 0
TYC2_RA_DEG = 2
TYC2_DEC_DEG = 3
TYC2_PM_RA = 4
TYC2_PM_DEC = 5
TYC2_BTMAG = 17
TYC2_VMAG = 19
TYC2_PROX = 21
TYC2_HIP = 23
TYC2_RA_DEG_ALT = 24
TYC2_DEC_DEG_ALT = 25

TYC2_SUPPL_VMAG = 13
TYC2_SUPPL_PROX = 15
TYC2_HIP_ABBR = 1


def resolve_repo_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return REPO_DIR / path


def runtime_catalog_path(catalogue_path: str | Path) -> Path:
    catalogue = resolve_repo_path(catalogue_path)
    if catalogue.name == TYCHO2_MAIN_FILENAME:
        # Keep Tycho-2 main+supplements cache separate from legacy main-only cache names.
        return CATALOG_CACHE_DIR / "tyc_catalog_with_suppl.bin"
    return CATALOG_CACHE_DIR / f"{catalogue.stem}.bin"


def iter_source_catalog_paths(catalogue_path: str | Path):
    catalogue = resolve_repo_path(catalogue_path)
    yield catalogue
    if catalogue.name == TYCHO2_MAIN_FILENAME:
        for filename in TYCHO2_SUPPLEMENT_FILENAMES:
            supplement_path = catalogue.parent / filename
            if supplement_path.exists():
                yield supplement_path


def parse_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except ValueError:
        return default


def parse_plausible_magnitude(value: str) -> float | None:
    """Parse a magnitude field and reject clearly invalid values.

    Tycho source variants can occasionally contain non-magnitude identifiers
    in photometry slots. Keep only physically plausible stellar magnitudes.
    """
    text = value.strip()
    if not text:
        return None
    try:
        mag = float(text)
    except ValueError:
        return None
    if -5.0 <= mag <= 30.0:
        return mag
    return None


def parse_tyc_id_parts(value: str) -> tuple[str, str, str]:
    parts = value.strip().split()
    if len(parts) != 3:
        return ("", "", "")
    return (parts[0], parts[1], parts[2])


def parse_tyc_main_id(value: str) -> str:
    p1, p2, p3 = parse_tyc_id_parts(value)
    if not p1:
        return ""
    try:
        return f"{int(p1):04d}-{int(p2):05d}-{int(p3):01d}"
    except ValueError:
        return ""


def parse_int(value: str, default: int = 0) -> int:
    try:
        return int(value)
    except ValueError:
        return default


def decode_binary_text(value: bytes) -> str:
    return value.rstrip(b"\0").decode("utf-8").strip()


def get_row_value(row: list[str], index: int, default: str = "") -> str:
    if index < 0 or index >= len(row):
        return default
    return row[index]


def is_tycho2_row(row: list[str]) -> bool:
    if not row:
        return False
    return parse_tyc_main_id(row[TYC2_TYC]) != ""


def tycho2_vmag(row: list[str]) -> float:
    # Prefer VT, then BT fallback (seen in some tyc_catalog rows), then
    # supplement VT. Reject implausible values (e.g., embedded HIP ids).
    for index in (TYC2_VMAG, TYC2_BTMAG, TYC2_SUPPL_VMAG):
        mag = parse_plausible_magnitude(get_row_value(row, index))
        if mag is not None:
            return mag
    return 99.0


def tycho2_prox(row: list[str]) -> float:
    value = get_row_value(row, TYC2_PROX)
    if value.strip():
        return parse_float(value, default=999.0)
    return parse_float(get_row_value(row, TYC2_SUPPL_PROX), default=999.0)


def tycho2_bv(row: list[str]) -> float:
    """Approximate Johnson B-V from Tycho-2 BT and VT magnitudes.

    Uses the standard linearisation B-V ≈ 0.85 × (BT − VT). Returns NaN when
    either photometric band is missing (e.g. supplement rows).
    """
    bt = parse_float(get_row_value(row, TYC2_BTMAG), default=99.9)
    vt = parse_float(get_row_value(row, TYC2_VMAG), default=99.9)
    if bt >= 99.0 or vt >= 99.0:
        return float("nan")
    return 0.850 * (bt - vt)


def tycho2_hip(row: list[str]) -> str:
    """Return HIP identifier across known Tycho-2 layouts.

    - `tyc_catalog.dat` stores HIP at column 23.
    - `tycho2_abbr_new2.dat` stores HIP at column 1.
    """
    hip = _normalize_hip_identifier(get_row_value(row, TYC2_HIP))
    if hip:
        return hip
    hip = _normalize_hip_identifier(get_row_value(row, TYC2_HIP_ABBR))
    if hip:
        return hip
    return ""


def _normalize_hip_identifier(value: str) -> str:
    text = value.strip()
    if not text:
        return ""
    if not text.isdigit():
        return ""
    return "" if text == "0" else str(int(text))


def to_padded_bytes(value: str, length: int) -> bytes:
    encoded = value.strip().encode("utf-8")
    if len(encoded) > length:
        raise ValueError(f"Value {value!r} exceeds fixed width {length}")
    return encoded.ljust(length, b"\0")


def row_to_equatorial(row: list[str]) -> tuple[float, float]:
    sign = -1.0 if row[DE_SIGN] == "-" else 1.0
    ra = parse_float(row[RAH]) + (parse_float(row[RAM]) / 60.0) + (parse_float(row[RAS]) / 3600.0)
    dec = sign * (
        parse_float(row[DED]) + (parse_float(row[DEM]) / 60.0) + (parse_float(row[DES]) / 3600.0)
    )
    return (ra, dec)


def row_to_equatorial_tycho2(row: list[str]) -> tuple[float, float]:
    # Tycho-2 source files in this repo use different column layouts:
    # - `tycho2_abbr_new2.dat`: RA/Dec at indices 2/3
    # - `tyc_catalog.dat`:      RA/Dec at indices 24/25
    # Prefer the primary columns and fall back when they are blank.
    ra_text = get_row_value(row, TYC2_RA_DEG).strip()
    dec_text = get_row_value(row, TYC2_DEC_DEG).strip()
    if not ra_text or not dec_text:
        ra_text = get_row_value(row, TYC2_RA_DEG_ALT).strip()
        dec_text = get_row_value(row, TYC2_DEC_DEG_ALT).strip()

    ra_degrees = parse_float(ra_text)
    dec_degrees = parse_float(dec_text)
    return (ra_degrees / 15.0, dec_degrees)


def encode_runtime_record(
    row: list[str],
    tycho_name_lookup: dict[str, str] | None = None,
    tycho_name_lookup_by_tyc: dict[str, str] | None = None,
) -> bytes:
    if is_tycho2_row(row):
        return encode_runtime_record_tycho2(row, tycho_name_lookup, tycho_name_lookup_by_tyc)

    ra, dec = row_to_equatorial(row)
    mag = parse_float(row[VMAG], default=99.0)
    prox = parse_float(row[PROX], default=999.0)
    return RUNTIME_CATALOG_RECORD.pack(
        to_padded_bytes(row[TYC], 12),
        to_padded_bytes(row[HIP], 8),
        to_padded_bytes(row[NAME], 10),
        ra,
        dec,
        mag,
        prox,
    )


def encode_runtime_record_tycho2(
    row: list[str],
    tycho_name_lookup: dict[str, str] | None = None,
    tycho_name_lookup_by_tyc: dict[str, str] | None = None,
) -> bytes:
    ra, dec = row_to_equatorial_tycho2(row)
    mag = tycho2_vmag(row)
    prox = tycho2_prox(row)
    pm_ra = parse_float(get_row_value(row, TYC2_PM_RA), default=0.0)
    pm_dec = parse_float(get_row_value(row, TYC2_PM_DEC), default=0.0)
    bv = tycho2_bv(row)
    tyc_main_id = parse_tyc_main_id(get_row_value(row, TYC2_TYC))
    hip_value = tycho2_hip(row)
    name = ""
    if tycho_name_lookup and hip_value:
        name = tycho_name_lookup.get(hip_value, "")
    if not name and tycho_name_lookup_by_tyc and tyc_main_id:
        name = tycho_name_lookup_by_tyc.get(tyc_main_id, "")
    return RUNTIME_CATALOG_RECORD_PM_BV.pack(
        to_padded_bytes(tyc_main_id, 12),
        to_padded_bytes(hip_value, 8),
        to_padded_bytes(name, 10) if name else b"\0" * 10,
        ra,
        dec,
        mag,
        prox,
        pm_ra,
        pm_dec,
        bv,
    )


def load_hip_name_lookup(catalogue_path: str | Path) -> dict[str, str]:
    """Load Bayer/Flamsteed-style name designations keyed by HIP id."""
    lookup: dict[str, str] = {}
    for row in iter_text_catalog_rows(catalogue_path):
        # In tycho2_abbr_new2.dat, col 1 is HIP and col 3 is abbreviated name.
        hip_value = get_row_value(row, 1).strip()
        name_value = get_row_value(row, NAME).strip()
        if not hip_value or not name_value:
            continue
        lookup.setdefault(hip_value, name_value)
    return lookup


def load_tyc_name_lookup(catalogue_path: str | Path) -> dict[str, str]:
    """Load Bayer/Flamsteed-style designations keyed by TYC id."""
    lookup: dict[str, str] = {}
    for row in iter_text_catalog_rows(catalogue_path):
        tyc_value = parse_tyc_main_id(get_row_value(row, TYC2_TYC))
        name_value = get_row_value(row, NAME).strip()
        if not tyc_value or not name_value:
            continue
        lookup.setdefault(tyc_value, name_value)
    return lookup


def iter_text_catalog_rows(catalogue_path: str | Path, limit: int | None = None):
    count = 0
    for source_path in iter_source_catalog_paths(catalogue_path):
        with source_path.open(encoding="utf-8") as handle:
            for line in handle:
                count += 1
                if limit is not None and count > limit:
                    return
                yield line.rstrip("\n").split("|")


def iter_runtime_records(binary_path: str | Path):
    binary_catalog = resolve_repo_path(binary_path)
    with binary_catalog.open("rb") as handle:
        pm_bv_size = RUNTIME_CATALOG_RECORD_PM_BV.size
        pm_record_size = RUNTIME_CATALOG_RECORD_PM.size
        legacy_record_size = RUNTIME_CATALOG_RECORD.size
        sample = handle.read(pm_bv_size)
        if not sample:
            return

        handle.seek(0)
        file_size = binary_catalog.stat().st_size
        if file_size % pm_bv_size == 0:
            record_struct = RUNTIME_CATALOG_RECORD_PM_BV
        elif file_size % pm_record_size == 0:
            record_struct = RUNTIME_CATALOG_RECORD_PM
        elif file_size % legacy_record_size == 0:
            record_struct = RUNTIME_CATALOG_RECORD
        else:
            raise ValueError(f"Unsupported runtime catalog record size for {binary_catalog}")

        while True:
            block = handle.read(record_struct.size)
            if not block:
                break
            yield record_struct.unpack(block)
