from __future__ import annotations

import struct
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_DIR / "data"
GENERATED_DIR = REPO_DIR / "generated"
CATALOG_CACHE_DIR = GENERATED_DIR / "catalogs"

RUNTIME_CATALOG_RECORD = struct.Struct("<12s8s10sddff")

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


def resolve_repo_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return REPO_DIR / path


def runtime_catalog_path(catalogue_path: str | Path) -> Path:
    catalogue = resolve_repo_path(catalogue_path)
    return CATALOG_CACHE_DIR / f"{catalogue.stem}.bin"


def parse_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except ValueError:
        return default


def parse_int(value: str, default: int = 0) -> int:
    try:
        return int(value)
    except ValueError:
        return default


def decode_binary_text(value: bytes) -> str:
    return value.rstrip(b"\0").decode("utf-8").strip()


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


def encode_runtime_record(row: list[str]) -> bytes:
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


def iter_text_catalog_rows(catalogue_path: str | Path, limit: int | None = None):
    with resolve_repo_path(catalogue_path).open(encoding="utf-8") as handle:
        for index, line in enumerate(handle, start=1):
            if limit is not None and index > limit:
                break
            yield line.rstrip("\n").split("|")


def iter_runtime_records(binary_path: str | Path):
    binary_catalog = resolve_repo_path(binary_path)
    with binary_catalog.open("rb") as handle:
        while True:
            block = handle.read(RUNTIME_CATALOG_RECORD.size)
            if not block:
                break
            yield RUNTIME_CATALOG_RECORD.unpack(block)
