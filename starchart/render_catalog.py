from __future__ import annotations

from dataclasses import dataclass

from starchart.catalog import (
    DATA_DIR,
    DE_SIGN,
    DED,
    DEM,
    DES,
    HIP,
    NAME,
    PROX,
    RAH,
    RAM,
    RAS,
    RUNTIME_CATALOG_RECORD,
    TYC,
    VMAG,
    decode_binary_text,
    iter_runtime_records,
    iter_text_catalog_rows,
    runtime_catalog_path,
)
from starchart.models import RenderObject, ScreenPoint


@dataclass(frozen=True)
class CatalogFonts:
    star_label: object
    hip_label: object
    ngc_label: object


def load_stars(args, fonts: CatalogFonts, fix_name, get_coords, console, progress, tycho_rows: int):
    binary_catalog = runtime_catalog_path(args.catalogue)
    if args.catalog_format == "binary":
        return load_stars_binary(
            args, binary_catalog, fonts, fix_name, get_coords, console, progress
        )
    if args.catalog_format == "auto" and binary_catalog.exists():
        return load_stars_binary(
            args, binary_catalog, fonts, fix_name, get_coords, console, progress
        )

    stars = []
    line_no = 1
    for raw in iter_text_catalog_rows(args.catalogue):
        star = parse_star(raw, args, fonts, fix_name, get_coords)
        if star:
            stars.append(star)

        line_no += 1
        progress(line_no, tycho_rows)
    progress(tycho_rows, tycho_rows)
    return stars


def load_stars_binary(
    args, binary_catalog, fonts: CatalogFonts, fix_name, get_coords, console, progress
):
    if not binary_catalog.exists():
        raise FileNotFoundError(f"Binary catalog not found: {binary_catalog}")

    console(f"loading stars from binary cache {binary_catalog.name}...")
    stars = []
    total_records = binary_catalog.stat().st_size // RUNTIME_CATALOG_RECORD.size

    count = 0
    for record in iter_runtime_records(binary_catalog):
        star = parse_binary_star(record, args, fonts, fix_name, get_coords)
        if star:
            stars.append(star)

        count += 1
        progress(count, total_records)
    progress(total_records, total_records)
    return stars


def parse_binary_star(record, args, fonts: CatalogFonts, fix_name, get_coords):
    tyc, hip, name, ra, dec, mag, prox = record
    if mag > args.mag:
        return None

    point = get_coords(ra, dec, args.projection_context)
    canvas_width = args.width * args.factor
    canvas_height = args.height * args.factor
    if point is None or is_out_of_bounds(point, canvas_width, canvas_height):
        return None
    screen_point = ScreenPoint(x=point["x"], y=point["y"])

    label_name = ""
    constellation = ""
    font = fonts.star_label
    raw_name = decode_binary_text(name)
    if args.labels and raw_name:
        constellation = raw_name[-3:]
        label_name = fix_name(raw_name[:-3]).strip()

    hip_value = decode_binary_text(hip)
    tyc_value = decode_binary_text(tyc)
    if (
        args.show_hip
        and label_name == ""
        and args.labelLimit is not None
        and mag <= args.labelLimit
    ):
        label_name = hip_value or tyc_value
        font = fonts.hip_label

    return RenderObject(
        name=label_name,
        con=constellation,
        point=screen_point,
        mag=mag,
        font=font,
        prox=prox,
        hip=hip_value,
    )


def parse_star(row, args, fonts: CatalogFonts, fix_name, get_coords):
    mag = float(row[VMAG])
    if mag > args.mag:
        return None

    point = get_point(row, args, get_coords, filter_bounds=True)
    if point is None:
        return None

    identifier = row[NAME]
    label_name = ""
    font = fonts.star_label
    constellation = ""
    if args.labels:
        if identifier is not None:
            identifier = identifier.strip()
            constellation = identifier[-3:]
            label_name = fix_name(identifier[:-3]).strip()
        if (
            args.show_hip
            and label_name == ""
            and args.labelLimit is not None
            and mag <= args.labelLimit
        ):
            label_name = row[HIP].strip() or row[TYC].strip()
            font = fonts.hip_label

    return RenderObject(
        name=label_name,
        con=constellation,
        point=point,
        mag=mag,
        font=font,
        prox=row[PROX].strip(),
        hip=row[HIP],
    )


def get_point(row, args, get_coords, filter_bounds: bool = False):
    ra = float(row[RAH]) + float(row[RAM]) / 60 + float(row[RAS]) / 3600
    sign = -1 if row[DE_SIGN] == "-" else 1
    dec = sign * float(row[DED]) + (sign * float(row[DEM]) / 60) + (sign * float(row[DES]) / 3600)

    point = get_coords(ra, dec, args.projection_context)
    canvas_width = args.width * args.factor
    canvas_height = args.height * args.factor
    if point and filter_bounds and is_out_of_bounds(point, canvas_width, canvas_height):
        return None
    if point is None:
        return None
    return ScreenPoint(x=point["x"], y=point["y"])


def load_ngc(args, fonts: CatalogFonts, get_coords, console):
    rows = []
    ngc_count = 0
    with (DATA_DIR / "ngc.csv").open(encoding="utf-8") as ngc:
        for line in ngc:
            cols = line.split(",")

            name = ""
            if cols[24].find('"M ') != -1:
                name = cols[24].replace('"', "")
            else:
                name = cols[0] + cols[1]

            ra = ngc_ra(cols[8], cols[9], cols[10])
            dec = ngc_dec(cols[11], cols[12], cols[13], cols[14])
            if cols[16] == "":
                cols[16] = 99

            mag = float(cols[16])
            coords = get_coords(ra, dec, args.projection_context)
            if coords:
                rows.append(
                    RenderObject(
                        name=name,
                        con="",
                        point=ScreenPoint(x=coords["x"], y=coords["y"]),
                        mag=mag,
                        font=fonts.ngc_label,
                        prox="999",
                        hip="",
                    )
                )
                ngc_count += 1

    console(f"returning {ngc_count} ngc objects")
    return rows


def ngc_ra(hours, minutes, seconds):
    return float(hours) + (float(minutes) / 60) + (float(seconds) / 3600)


def ngc_dec(hemisphere, degrees, minutes, seconds):
    degree_value = float(hemisphere + degrees)
    minute_value = float(minutes) / 60
    second_value = float(seconds) / 3600
    if degree_value < 0:
        return degree_value - minute_value - second_value
    return degree_value + minute_value + second_value


def is_out_of_bounds(point, width: float, height: float) -> bool:
    x = point["x"] if isinstance(point, dict) else point.x
    y = point["y"] if isinstance(point, dict) else point.y
    return x > width or x < 0 or y > height or y < 0


def is_multiple_star(prox_value) -> bool:
    try:
        return float(prox_value) != 999.0
    except (TypeError, ValueError):
        return False
