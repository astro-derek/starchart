from __future__ import annotations

from starchart.catalog import DATA_DIR, DED, DEM, DES, HD, HIP, NAME, RAH, RAM, RAS, TYC, VMAG
from starchart.catalog import DE_SIGN as DE_
from starchart.models import ChartRuntime
from starchart.render_catalog import ngc_dec, ngc_ra
from starchart.terminal import console, emit, progress

TYCHO_ROWS = 2558647
NGC_ROWS = 14002


def run_query(args) -> bool:
    results = query(args)
    found_target = False
    console(f"query found {len(results)} result(s):")
    for line in results:
        if not args.queryonly and not found_target:
            if line[0] in {"N", "I"}:
                args.ra = ngc_ra(line[8], line[9], line[10])
                args.dec = ngc_dec(line[11], line[12], line[13], line[14])
            else:
                args.ra = ngc_ra(line[RAH], line[RAM], line[RAS])
                args.dec = ngc_dec(line[DE_], line[DED], line[DEM], line[DES])
            found_target = True
        if line[0] in {"N", "I"}:
            emit(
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
        else:
            emit(f"{line}")
    return len(results) > 0


def query(args) -> list[list[str]]:
    results: list[list[str]] = []
    progress_runtime = ChartRuntime(fonts=None)

    if not args.ngc:
        console(f"searching tycho for {args.query}")
        with open(args.catalogue, encoding="utf-8") as tycho:
            count = 0
            for row in tycho:
                line = row.split("|")
                count += 1

                if (
                    line[TYC] == args.query
                    or line[HIP] == args.query
                    or line[HD] == args.query
                    or args.query.upper() in line[NAME].upper()
                ):
                    if line[VMAG] and float(line[VMAG]) <= args.mag:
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
