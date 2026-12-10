from __future__ import annotations

from starchart.catalog import (
    DATA_DIR,
    DED,
    DEM,
    DES,
    HD,
    HIP,
    NAME,
    RAH,
    RAM,
    RAS,
    TYC,
    VMAG,
    get_row_value,
    is_tycho2_row,
    iter_text_catalog_rows,
    parse_plausible_magnitude,
    row_to_equatorial_tycho2,
    tycho2_hip,
    tycho2_vmag,
)
from starchart.catalog import DE_SIGN as DE_
from starchart.models import ChartRuntime
from starchart.naming import load_proper_name_lookup, load_tyc_proper_name_lookup
from starchart.render_catalog import ngc_dec, ngc_ra
from starchart.terminal import console, emit, progress

TYCHO_ROWS = 2558647
NGC_ROWS = 14002


def run_query(args, write_result=emit) -> bool:
    results = query(args)
    found_target = False
    console(f"query found {len(results)} result(s):")
    for line in results:
        if not args.queryonly and not found_target:
            if line[0] in {"N", "I"}:
                args.ra = ngc_ra(line[8], line[9], line[10])
                args.dec = ngc_dec(line[11], line[12], line[13], line[14])
            elif is_tycho2_row(line):
                args.ra, args.dec = row_to_equatorial_tycho2(line)
            else:
                args.ra = ngc_ra(line[RAH], line[RAM], line[RAS])
                args.dec = ngc_dec(line[DE_], line[DED], line[DEM], line[DES])
            found_target = True
        if line[0] in {"N", "I"}:
            write_result(
                "%s %scon:  %s\nra:   %sh %sm %ss\ndec:  %s%sd %sm %ss\nmag:  %s\ntype: %s\n"
                % (
                    line[0] + line[1],
                    " ".join(line[24:]),
                    line[7],
                    line[8],
                    line[9],
                    line[10],
                    line[11],
                    line[12],
                    line[13],
                    line[14],
                    line[16],
                    line[22],
                )
            )
        elif is_tycho2_row(line):
            ra, dec = row_to_equatorial_tycho2(line)
            hip = tycho2_hip(line)
            identifier = f"TYC {line[TYC].strip()}"
            if hip:
                identifier += f" · HIP {hip}"
            write_result(f"{identifier}\nRA {ra:.6f} h · Dec {dec:+.6f}° · Mag {tycho2_vmag(line)}")
        else:
            write_result(f"{line}")
    return len(results) > 0


def query(args) -> list[list[str]]:
    results: list[list[str]] = []
    progress_runtime = ChartRuntime(fonts=None)

    if not args.ngc:
        console(f"searching tycho for {args.query}")
        hip_names = load_proper_name_lookup()
        tyc_names = load_tyc_proper_name_lookup()
        search = args.query.casefold()
        for count, line in enumerate(iter_text_catalog_rows(args.catalogue), start=1):
            tyc = line[TYC].strip()
            if is_tycho2_row(line):
                hip = tycho2_hip(line)
                name = hip_names.get(hip) or tyc_names.get(tyc, "")
                matches = search in (tyc.casefold(), hip) or search in name.casefold()
                magnitude = tycho2_vmag(line) if matches else None
            else:
                hip = get_row_value(line, HIP)
                hd = get_row_value(line, HD)
                name = get_row_value(line, NAME)
                matches = search in (tyc.casefold(), hip, hd) or search in name.casefold()
                magnitude = (
                    parse_plausible_magnitude(get_row_value(line, VMAG)) if matches else None
                )

            if magnitude is not None and magnitude <= args.mag:
                results.append(line)
                if args.process:
                    return results
            progress(progress_runtime, count, TYCHO_ROWS)
        progress(progress_runtime, TYCHO_ROWS, TYCHO_ROWS)

    console(f"searching ngc for {args.query}")
    with open_data_file("ngc.csv") as ngc:
        count = 0
        for row in ngc:
            line = row.split(",")
            count += 1

            if str(line[0] + line[1]).upper() == args.query.upper():
                if line[16] and float(line[16]) <= args.ngc_max:
                    results.append(line)
                    if args.process:
                        return results
            progress(progress_runtime, count, NGC_ROWS)

    return results


def open_data_file(filename: str):
    return open(DATA_DIR / filename, encoding="utf-8")
