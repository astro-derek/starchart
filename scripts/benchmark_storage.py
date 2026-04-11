from __future__ import annotations

import argparse
import dbm
import json
import random
import struct
import sys
import time
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

from starchart.catalog import (
    HIP,
    PROX,
    RAH,
    RAM,
    RAS,
    TYC,
    VMAG,
    iter_text_catalog_rows,
    parse_float,
    parse_int,
)
from starchart.terminal import configure_logging, console

GENERATED_DIR = REPO_DIR / "generated"
BENCHMARK_DIR = GENERATED_DIR / "benchmarks"

BINARY_CACHE_FILE = BENCHMARK_DIR / "tycho_render_cache.bin"
DBM_CACHE_FILE = BENCHMARK_DIR / "tycho_lookup.db"

# Fixed-width binary record optimized for render-style scans.
# Fields: ra_h, ra_m, ra_s, dec_sign, dec_d, dec_m, dec_s, mag, prox, hip
RECORD_STRUCT = struct.Struct("<dddBdddffi")

DE_SIGN = 9
DED = 10
DEM = 11
DES = 12


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark catalog storage strategies.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare_parser = subparsers.add_parser(
        "prepare", help="Build binary and key-value benchmark caches."
    )
    prepare_parser.add_argument(
        "--limit", type=int, default=None, help="Optional row limit for faster experiments."
    )

    scan_parser = subparsers.add_parser("scan", help="Benchmark render-style full-catalog scans.")
    scan_parser.add_argument(
        "--limit", type=int, default=None, help="Optional row limit for faster experiments."
    )
    scan_parser.add_argument(
        "--mag-limit", type=float, default=8.0, help="Magnitude filter for scan benchmark."
    )
    scan_parser.add_argument(
        "--repeats", type=int, default=3, help="Number of timed runs per storage mode."
    )
    scan_parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON results."
    )

    lookup_parser = subparsers.add_parser("lookup", help="Benchmark targeted identifier lookups.")
    lookup_parser.add_argument(
        "--sample-size", type=int, default=100, help="Number of random identifiers to probe."
    )
    lookup_parser.add_argument(
        "--source-limit",
        type=int,
        default=10000,
        help="How many source rows to inspect while collecting lookup keys.",
    )
    lookup_parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON results."
    )

    return parser.parse_args()


def ensure_dirs() -> None:
    BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)


def iter_catalog_rows(limit: int | None = None):
    yield from iter_text_catalog_rows("data/tycho2_abbr_new2.dat", limit=limit)


def encode_record(row: list[str]) -> bytes:
    dec_sign = 0 if row[DE_SIGN] == "-" else 1
    hip = parse_int(row[HIP].strip(), default=0)
    prox = parse_float(row[PROX].strip(), default=999.0)
    return RECORD_STRUCT.pack(
        parse_float(row[RAH]),
        parse_float(row[RAM]),
        parse_float(row[RAS]),
        dec_sign,
        parse_float(row[DED]),
        parse_float(row[DEM]),
        parse_float(row[DES]),
        parse_float(row[VMAG]),
        prox,
        hip,
    )


def prepare(limit: int | None) -> None:
    ensure_dirs()
    rows_written = 0

    try:
        with (
            BINARY_CACHE_FILE.open("wb") as binary_handle,
            dbm.open(str(DBM_CACHE_FILE), "n") as lookup_db,
        ):
            for row in iter_catalog_rows(limit=limit):
                binary_handle.write(encode_record(row))
                tyc_key = row[TYC].strip()
                if tyc_key:
                    lookup_db[f"tyc:{tyc_key}"] = "|".join(row).encode("utf-8")
                hip_key = row[HIP].strip()
                if hip_key:
                    lookup_db[f"hip:{hip_key}"] = "|".join(row).encode("utf-8")
                rows_written += 1
    except Exception:
        BINARY_CACHE_FILE.unlink(missing_ok=True)
        for path in BENCHMARK_DIR.glob(f"{DBM_CACHE_FILE.name}*"):
            path.unlink(missing_ok=True)
        raise

    console(f"Prepared benchmark caches for {rows_written} rows")
    console(f"Binary cache: {BINARY_CACHE_FILE}")
    console(f"Lookup cache: {DBM_CACHE_FILE}")


def benchmark_csv_scan(limit: int | None, mag_limit: float) -> dict[str, float | int]:
    matched = 0
    started = time.perf_counter()
    for row in iter_catalog_rows(limit=limit):
        if float(row[VMAG]) <= mag_limit:
            matched += 1
    elapsed = time.perf_counter() - started
    return {"elapsed_seconds": elapsed, "matched_rows": matched}


def benchmark_binary_scan(mag_limit: float, limit: int | None = None) -> dict[str, float | int]:
    matched = 0
    scanned = 0
    started = time.perf_counter()
    with BINARY_CACHE_FILE.open("rb") as handle:
        while True:
            if limit is not None and scanned >= limit:
                break
            block = handle.read(RECORD_STRUCT.size)
            if not block:
                break
            _, _, _, _, _, _, _, mag, _, _ = RECORD_STRUCT.unpack(block)
            if mag <= mag_limit:
                matched += 1
            scanned += 1
    elapsed = time.perf_counter() - started
    return {"elapsed_seconds": elapsed, "matched_rows": matched}


def gather_lookup_keys(sample_size: int, source_limit: int) -> list[str]:
    keys: list[str] = []
    for row in iter_catalog_rows(limit=source_limit):
        hip_key = row[HIP].strip()
        if hip_key:
            keys.append(f"hip:{hip_key}")
        else:
            tyc_key = row[TYC].strip()
            if tyc_key:
                keys.append(f"tyc:{tyc_key}")
    if not keys:
        raise RuntimeError("No lookup keys were gathered from the catalog.")
    return random.sample(keys, k=min(sample_size, len(keys)))


def benchmark_csv_lookup(keys: list[str]) -> dict[str, float | int]:
    found = 0
    started = time.perf_counter()
    for lookup_key in keys:
        key_type, key_value = lookup_key.split(":", 1)
        for row in iter_catalog_rows():
            row_key = row[HIP].strip() if key_type == "hip" else row[TYC].strip()
            if row_key == key_value:
                found += 1
                break
    elapsed = time.perf_counter() - started
    return {"elapsed_seconds": elapsed, "found_rows": found}


def benchmark_dbm_lookup(keys: list[str]) -> dict[str, float | int]:
    found = 0
    started = time.perf_counter()
    with dbm.open(str(DBM_CACHE_FILE), "r") as lookup_db:
        for lookup_key in keys:
            if lookup_key in lookup_db:
                found += 1
    elapsed = time.perf_counter() - started
    return {"elapsed_seconds": elapsed, "found_rows": found}


def summarize_runs(label: str, runs: list[dict[str, float | int]]) -> dict[str, float | int | str]:
    average_seconds = sum(run["elapsed_seconds"] for run in runs) / len(runs)
    summary: dict[str, float | int | str] = {
        "mode": label,
        "average_seconds": average_seconds,
    }
    sample = runs[0]
    for key, value in sample.items():
        if key != "elapsed_seconds":
            summary[key] = value
    return summary


def run_scan_benchmark(limit: int | None, mag_limit: float, repeats: int, emit_json: bool) -> None:
    ensure_dirs()
    if not BINARY_CACHE_FILE.exists():
        raise RuntimeError("Binary cache missing. Run `benchmark_storage.py prepare` first.")

    csv_runs = [benchmark_csv_scan(limit=limit, mag_limit=mag_limit) for _ in range(repeats)]
    binary_runs = [benchmark_binary_scan(mag_limit=mag_limit, limit=limit) for _ in range(repeats)]
    results = {
        "csv_scan": summarize_runs("csv_scan", csv_runs),
        "binary_scan": summarize_runs("binary_scan", binary_runs),
        "workload": "render_style_scan",
        "mag_limit": mag_limit,
        "row_limit": limit,
    }
    print_results(results, emit_json)


def run_lookup_benchmark(sample_size: int, source_limit: int, emit_json: bool) -> None:
    ensure_dirs()
    if not DBM_CACHE_FILE.exists():
        raise RuntimeError("Lookup cache missing. Run `benchmark_storage.py prepare` first.")

    keys = gather_lookup_keys(sample_size=sample_size, source_limit=source_limit)
    results = {
        "csv_lookup": benchmark_csv_lookup(keys),
        "dbm_lookup": benchmark_dbm_lookup(keys),
        "workload": "targeted_identifier_lookup",
        "sample_size": len(keys),
        "source_limit": source_limit,
    }
    print_results(results, emit_json)


def print_results(results: dict[str, object], emit_json: bool) -> None:
    if emit_json:
        sys.stdout.write(json.dumps(results, indent=2, sort_keys=True) + "\n")
        return
    console(json.dumps(results, indent=2, sort_keys=True))


def main() -> None:
    configure_logging()
    args = parse_args()
    if args.command == "prepare":
        prepare(limit=args.limit)
    elif args.command == "scan":
        run_scan_benchmark(
            limit=args.limit, mag_limit=args.mag_limit, repeats=args.repeats, emit_json=args.json
        )
    elif args.command == "lookup":
        run_lookup_benchmark(
            sample_size=args.sample_size, source_limit=args.source_limit, emit_json=args.json
        )


if __name__ == "__main__":
    main()
