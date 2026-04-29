from __future__ import annotations

from dataclasses import dataclass
from math import asin, atan2, cos, degrees, radians, sin

from starchart.catalog import (
    CATALOG_EPOCH_J1991_25,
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
    RUNTIME_CATALOG_RECORD_PM,
    RUNTIME_CATALOG_RECORD_PM_BV,
    TYC,
    TYC2_DEC_DEG,
    TYC2_PM_DEC,
    TYC2_PM_RA,
    TYC2_RA_DEG,
    TYC2_TYC,
    VMAG,
    decode_binary_text,
    get_row_value,
    is_tycho2_row,
    iter_runtime_records,
    iter_text_catalog_rows,
    parse_tyc_main_id,
    row_to_equatorial_tycho2,
    runtime_catalog_path,
    tycho2_bv,
    tycho2_hip,
    tycho2_vmag,
)
from starchart.models import RenderObject, ScreenPoint
from starchart.naming import parse_designation_fields


@dataclass(frozen=True)
class CatalogFonts:
    star_label: object
    hip_label: object
    ngc_label: object


def load_stars(args, fonts: CatalogFonts, fix_name, get_coords, console, progress, tycho_rows: int):
    binary_catalog = runtime_catalog_path(args.catalogue)
    doubles_set = args.doubles_set or frozenset()
    if args.catalog_format == "binary":
        return load_stars_binary(
            args, binary_catalog, fonts, fix_name, get_coords, console, progress, doubles_set
        )
    if args.catalog_format == "auto" and binary_catalog.exists():
        return load_stars_binary(
            args, binary_catalog, fonts, fix_name, get_coords, console, progress, doubles_set
        )

    stars = []
    line_no = 1
    for raw in iter_text_catalog_rows(args.catalogue):
        star = parse_star(raw, args, fonts, fix_name, get_coords, doubles_set)
        if star:
            stars.append(star)

        line_no += 1
        progress(line_no, tycho_rows)
    progress(tycho_rows, tycho_rows)
    return stars


def load_stars_binary(
    args, binary_catalog, fonts: CatalogFonts, fix_name, get_coords, console, progress,
    doubles_set=None,
):
    if not binary_catalog.exists():
        raise FileNotFoundError(f"Binary catalog not found: {binary_catalog}")

    console(f"loading stars from binary cache {binary_catalog.name}...")
    if doubles_set is None:
        doubles_set = frozenset()
    stars = []
    file_size = binary_catalog.stat().st_size
    if file_size % RUNTIME_CATALOG_RECORD_PM_BV.size == 0:
        total_records = file_size // RUNTIME_CATALOG_RECORD_PM_BV.size
    elif file_size % RUNTIME_CATALOG_RECORD_PM.size == 0:
        total_records = file_size // RUNTIME_CATALOG_RECORD_PM.size
    else:
        total_records = file_size // RUNTIME_CATALOG_RECORD.size

    count = 0
    for record in iter_runtime_records(binary_catalog):
        star = parse_binary_star(record, args, fonts, fix_name, get_coords, doubles_set)
        if star:
            stars.append(star)

        count += 1
        progress(count, total_records)
    progress(total_records, total_records)
    return stars


def parse_binary_star(record, args, fonts: CatalogFonts, fix_name, get_coords, doubles_set=None):
    pm_ra = 0.0
    pm_dec = 0.0
    bv = float("nan")
    if len(record) == 10:
        tyc, hip, name, ra, dec, mag, prox, pm_ra, pm_dec, bv = record
    elif len(record) == 9:
        tyc, hip, name, ra, dec, mag, prox, pm_ra, pm_dec = record
    else:
        tyc, hip, name, ra, dec, mag, prox = record
    if mag > args.mag:
        return None

    ra, dec = apply_epoch_offset(ra, dec, pm_ra, pm_dec, args.epoch)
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
    hip_value = decode_binary_text(hip)
    tyc_value = decode_binary_text(tyc)

    if args.labels:
        proper_name_lookup = getattr(args, "proper_name_lookup", {})
        tyc_proper_name_lookup = getattr(args, "tyc_proper_name_lookup", {})
        star_label_mode = getattr(args, "star_label_mode", "priority")
        proper_name = proper_name_lookup.get(hip_value, "") if hip_value else ""
        if not proper_name and tyc_value:
            proper_name = tyc_proper_name_lookup.get(tyc_value, "")

        if raw_name:
            constellation = raw_name[-3:]
            bayer_label, flamsteed_label = parse_designation_fields(raw_name)
        else:
            bayer_label = ""
            flamsteed_label = ""

        label_name = select_star_label(
            star_label_mode,
            proper_name,
            bayer_label,
            flamsteed_label,
            hip_value,
            tyc_value,
        )
        if is_identifier_label(label_name, hip_value, tyc_value):
            font = fonts.hip_label

    is_double = _is_known_double(hip_value, doubles_set)
    is_variable = _is_known_variable(hip_value, getattr(args, "variables_set", None))

    return RenderObject(
        name=label_name,
        con=constellation,
        point=screen_point,
        mag=mag,
        font=font,
        prox=prox,
        hip=hip_value,
        is_catalog_double=is_double,
        is_catalog_variable=is_variable,
        bv=bv,
        pm_ra=pm_ra,
        pm_dec=pm_dec,
    )


def parse_star(row, args, fonts: CatalogFonts, fix_name, get_coords, doubles_set=None):
    if is_tycho2_row(row):
        return parse_star_tycho2(row, args, fonts, fix_name, get_coords, doubles_set)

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

    hip_value = row[HIP]
    if args.labels:
        proper_name_lookup = getattr(args, "proper_name_lookup", {})
        star_label_mode = getattr(args, "star_label_mode", "priority")
        hip_str = hip_value.strip() if hip_value else ""
        proper_name = proper_name_lookup.get(hip_str, "") if hip_str else ""

        if identifier is not None:
            identifier = identifier.strip()
            constellation = identifier[-3:]
            bayer_label, flamsteed_label = parse_designation_fields(identifier)
        else:
            bayer_label = ""
            flamsteed_label = ""

        label_name = select_star_label(
            star_label_mode,
            proper_name,
            bayer_label,
            flamsteed_label,
            row[HIP].strip(),
            row[TYC].strip(),
        )
        if is_identifier_label(label_name, row[HIP].strip(), row[TYC].strip()):
            font = fonts.hip_label

    hip_value = row[HIP]
    is_double = _is_known_double(hip_value, doubles_set)
    is_variable = _is_known_variable(hip_value, getattr(args, "variables_set", None))

    return RenderObject(
        name=label_name,
        con=constellation,
        point=point,
        mag=mag,
        font=font,
        prox=row[PROX].strip(),
        hip=hip_value,
        is_catalog_double=is_double,
        is_catalog_variable=is_variable,
    )


def parse_star_tycho2(row, args, fonts: CatalogFonts, fix_name, get_coords, doubles_set=None):
    mag = tycho2_vmag(row)
    if mag > args.mag:
        return None

    ra, dec = row_to_equatorial_tycho2(row)
    pm_ra = parse_float(get_row_value(row, TYC2_PM_RA), default=0.0)
    pm_dec = parse_float(get_row_value(row, TYC2_PM_DEC), default=0.0)
    ra, dec = apply_epoch_offset(ra, dec, pm_ra, pm_dec, args.epoch)

    point = get_coords(ra, dec, args.projection_context)
    canvas_width = args.width * args.factor
    canvas_height = args.height * args.factor
    if point is None or is_out_of_bounds(point, canvas_width, canvas_height):
        return None

    label_name = ""
    constellation = ""
    font = fonts.star_label
    if args.labels:
        star_label_mode = getattr(args, "star_label_mode", "priority")
        proper_name_lookup = getattr(args, "proper_name_lookup", {})
        tyc_proper_name_lookup = getattr(args, "tyc_proper_name_lookup", {})
        hip_value = tycho2_hip(row)
        tyc_value = parse_tyc_main_id(get_row_value(row, TYC2_TYC))
        raw_name = get_row_value(row, NAME).strip()
        bayer_label, flamsteed_label = parse_designation_fields(raw_name)
        proper_name = proper_name_lookup.get(hip_value, "") if hip_value else ""
        if not proper_name and tyc_value:
            proper_name = tyc_proper_name_lookup.get(tyc_value, "")
        label_name = select_star_label(
            star_label_mode,
            proper_name,
            bayer_label,
            flamsteed_label,
            hip_value,
            tyc_value,
        )
        if is_identifier_label(label_name, hip_value, tyc_value):
            font = fonts.hip_label

    return RenderObject(
        name=label_name,
        con=constellation,
        point=ScreenPoint(x=point["x"], y=point["y"]),
        mag=mag,
        font=font,
        prox="999",
        hip="",
        bv=tycho2_bv(row),
        pm_ra=pm_ra,
        pm_dec=pm_dec,
    )


def get_point(row, args, get_coords, filter_bounds: bool = False):
    ra = float(row[RAH]) + float(row[RAM]) / 60 + float(row[RAS]) / 3600
    sign = -1 if row[DE_SIGN] == "-" else 1
    dec = sign * float(row[DED]) + (sign * float(row[DEM]) / 60) + (sign * float(row[DES]) / 3600)
    ra, dec = apply_epoch_offset(ra, dec, 0.0, 0.0, args.epoch)

    point = get_coords(ra, dec, args.projection_context)
    canvas_width = args.width * args.factor
    canvas_height = args.height * args.factor
    if point and filter_bounds and is_out_of_bounds(point, canvas_width, canvas_height):
        return None
    if point is None:
        return None
    return ScreenPoint(x=point["x"], y=point["y"])


def parse_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def select_star_label(
    mode: str,
    proper_name: str,
    bayer_label: str,
    flamsteed_label: str,
    hip_value: str,
    tyc_value: str,
) -> str:
    hip_label = format_hipparchos_label(hip_value)
    tyc_label = format_tycho_label(tyc_value)
    if mode == "none":
        return ""
    if mode == "proper":
        return proper_name
    if mode == "bayer":
        return bayer_label
    if mode == "flamsteed":
        return flamsteed_label
    if mode == "hipparchos":
        return hip_label
    if mode == "tycho":
        return tyc_label
    # default: proper -> bayer -> flamsteed -> hipparchos -> tycho
    return proper_name or bayer_label or flamsteed_label or hip_label or tyc_label


def format_hipparchos_label(hip_value: str) -> str:
    return hip_value


def format_tycho_label(tyc_value: str) -> str:
    return tyc_value


def is_identifier_label(label: str, hip_value: str, tyc_value: str) -> bool:
    if not label:
        return False
    return label in {
        hip_value,
        tyc_value,
        format_hipparchos_label(hip_value),
        format_tycho_label(tyc_value),
    }


def apply_epoch_offset(
    ra_hours, dec_degrees, pm_ra_mas_per_year, pm_dec_mas_per_year, target_epoch
):
    delta_years = target_epoch - CATALOG_EPOCH_J1991_25
    if delta_years == 0:
        return (ra_hours, dec_degrees)

    dec_rad = radians(dec_degrees)
    cos_dec = max(1.0e-6, cos(dec_rad))

    delta_dec_degrees = (pm_dec_mas_per_year * delta_years) / 3600000.0
    delta_ra_degrees = ((pm_ra_mas_per_year * delta_years) / cos_dec) / 3600000.0
    delta_ra_hours = delta_ra_degrees / 15.0

    corrected_ra = (ra_hours + delta_ra_hours) % 24.0
    corrected_dec = dec_degrees + delta_dec_degrees
    return precess_equatorial(corrected_ra, corrected_dec, CATALOG_EPOCH_J1991_25, target_epoch)


def precess_equatorial(ra_hours, dec_degrees, from_epoch, to_epoch):
    if from_epoch == to_epoch:
        return (ra_hours, dec_degrees)

    # IAU 1976 precession model (Meeus) in arcseconds.
    T = (from_epoch - 2000.0) / 100.0
    t = (to_epoch - from_epoch) / 100.0

    zeta_arcsec = (
        (2306.2181 + 1.39656 * T - 0.000139 * T * T) * t
        + (0.30188 - 0.000344 * T) * t * t
        + 0.017998 * t * t * t
    )
    z_arcsec = (
        (2306.2181 + 1.39656 * T - 0.000139 * T * T) * t
        + (1.09468 + 0.000066 * T) * t * t
        + 0.018203 * t * t * t
    )
    theta_arcsec = (
        (2004.3109 - 0.85330 * T - 0.000217 * T * T) * t
        - (0.42665 + 0.000217 * T) * t * t
        - 0.041833 * t * t * t
    )

    zeta = radians(zeta_arcsec / 3600.0)
    z = radians(z_arcsec / 3600.0)
    theta = radians(theta_arcsec / 3600.0)

    ra = radians(ra_hours * 15.0)
    dec = radians(dec_degrees)

    a = cos(dec) * sin(ra + zeta)
    b = cos(theta) * cos(dec) * cos(ra + zeta) - sin(theta) * sin(dec)
    c = sin(theta) * cos(dec) * cos(ra + zeta) + cos(theta) * sin(dec)

    precessed_ra = (atan2(a, b) + z) % (2.0 * 3.141592653589793)
    precessed_dec = asin(max(-1.0, min(1.0, c)))
    return (degrees(precessed_ra) / 15.0, degrees(precessed_dec))


def load_ngc(args, fonts: CatalogFonts, get_coords, console):
    rows = []
    ngc_count = 0
    with (DATA_DIR / "ngc.csv").open(encoding="utf-8") as ngc:
        for line in ngc:
            cols = line.split(",")

            name = ""
            if cols[24].find('"M ') != -1:
                # Strip quotes and remove the space so "M 42" → "M42"
                name = cols[24].replace('"', "").replace("M ", "M")
            else:
                name = cols[0] + cols[1]

            ra = ngc_ra(cols[8], cols[9], cols[10])
            dec = ngc_dec(cols[11], cols[12], cols[13], cols[14])
            if cols[16] == "":
                cols[16] = 99

            mag = float(cols[16])

            raw_type = cols[22].strip().strip('"') if len(cols) > 22 else ""
            major_arcmin = _parse_ngc_float(cols[19]) if len(cols) > 19 else 0.0
            minor_arcmin = _parse_ngc_float(cols[20]) if len(cols) > 20 else 0.0
            pa_deg = _parse_ngc_float(cols[21]) if len(cols) > 21 else 0.0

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
                        ngc_type=raw_type,
                        ngc_major=major_arcmin,
                        ngc_minor=minor_arcmin,
                        ngc_pa=pa_deg,
                    )
                )
                ngc_count += 1

    console(f"returning {ngc_count} ngc objects")
    return rows


def _parse_ngc_float(s: str) -> float:
    try:
        return float(s.strip())
    except (ValueError, AttributeError):
        return 0.0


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


def _is_known_double(hip_str: str, doubles_set) -> bool:
    """Return True if the HIP ID appears in the doubles catalog."""
    if not doubles_set or not hip_str:
        return False
    try:
        return int(hip_str.strip()) in doubles_set
    except (ValueError, AttributeError):
        return False


def _is_known_variable(hip_str: str, variables_set) -> bool:
    """Return True if the HIP ID appears in the variables catalog."""
    if not variables_set or not hip_str:
        return False
    try:
        return int(hip_str.strip()) in variables_set
    except (ValueError, AttributeError):
        return False
