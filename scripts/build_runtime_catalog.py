from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

from starchart.catalog import (
    TYCHO2_MAIN_FILENAME,
    encode_runtime_record,
    iter_text_catalog_rows,
    load_hip_name_lookup,
    load_tyc_name_lookup,
    resolve_repo_path,
    runtime_catalog_path,
)
from starchart.terminal import configure_logging, console


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a fixed-width runtime binary cache for chart rendering."
    )
    parser.add_argument(
        "--catalogue", default="data/tycho2_abbr_new2.dat", help="Source text catalogue to convert."
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output filename. Defaults to generated/catalogs/<catalogue>.bin",
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="Optional row limit for experiments."
    )
    return parser.parse_args()


def resolve_output_path(catalogue_path: Path, output: str | None) -> Path:
    if output:
        path = Path(output)
        if path.is_absolute():
            return path
        return REPO_DIR / path
    return runtime_catalog_path(catalogue_path)


def main() -> None:
    configure_logging()
    args = parse_args()
    source_catalogue = resolve_repo_path(args.catalogue)
    output_path = resolve_output_path(source_catalogue, args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    tycho_name_lookup: dict[str, str] | None = None
    tycho_name_lookup_by_tyc: dict[str, str] | None = None
    if source_catalogue.name == TYCHO2_MAIN_FILENAME:
        names_catalogue = source_catalogue.parent / "tycho2_abbr_new2.dat"
        if names_catalogue.exists():
            tycho_name_lookup = load_hip_name_lookup(names_catalogue)
            tycho_name_lookup_by_tyc = load_tyc_name_lookup(names_catalogue)
            console(
                f"Loaded {len(tycho_name_lookup)} HIP name entries from {names_catalogue.name}"
            )
            console(
                f"Loaded {len(tycho_name_lookup_by_tyc)} TYC name entries from {names_catalogue.name}"
            )
        else:
            console(
                f"Name source {names_catalogue} not found; Tycho labels will remain unnamed"
            )

    rows_written = 0
    with output_path.open("wb") as output_handle:
        for row in iter_text_catalog_rows(source_catalogue, limit=args.limit):
            output_handle.write(
                encode_runtime_record(
                    row,
                    tycho_name_lookup=tycho_name_lookup,
                    tycho_name_lookup_by_tyc=tycho_name_lookup_by_tyc,
                )
            )
            rows_written += 1

    console(f"Built runtime catalog with {rows_written} rows")
    console(f"Output: {output_path}")


if __name__ == "__main__":
    main()
