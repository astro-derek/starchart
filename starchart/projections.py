from __future__ import annotations

import math
from dataclasses import dataclass

FIFTEEN_DEGREES = 15.0
RADIANS_PER_DEGREE = math.pi / 180.0


@dataclass(frozen=True)
class ProjectionContext:
    projection_type: str
    ra: float
    dec: float
    width: float
    height: float
    factor: float
    fov: float = 5.0
    cmax: float | None = None


def calc_cmax(base_ra: float, base_dec: float, base_fov: float) -> float:
    lam = (base_ra + (base_fov / FIFTEEN_DEGREES)) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi = (base_dec + base_fov) * RADIANS_PER_DEGREE
    lam0 = base_ra * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi1 = base_dec * RADIANS_PER_DEGREE
    return math.sin(chi) * math.sin(chi1) + math.cos(chi) * math.cos(chi1) * math.cos(lam - lam0)


def build_projection_context(args) -> ProjectionContext:
    cmax = None
    if args.type == "gnomonic":
        cmax = calc_cmax(args.ra, args.dec, args.fov / 2)
    return ProjectionContext(
        projection_type=args.type,
        ra=args.ra,
        dec=args.dec,
        width=args.width,
        height=args.height,
        factor=args.factor,
        fov=args.fov,
        cmax=cmax,
    )


def get_coords(ra: float, dec: float, context: ProjectionContext):
    point = None
    if context.projection_type == "stereo":
        point = stereo(ra, dec, context.ra, context.dec)
    elif context.projection_type == "gnomonic":
        point = gnomonic(ra, dec, context.ra, context.dec, cmax=context.cmax)
    elif context.projection_type == "polar":
        point = polar(ra, dec, context.ra, context.dec)

    if point is None:
        return None

    return transform(point, context)


def stereo(ra: float, dec: float, base_ra: float, base_dec: float):
    delta_ra = ra - base_ra

    ra_radians = delta_ra * RADIANS_PER_DEGREE * FIFTEEN_DEGREES
    dec_radians = dec * RADIANS_PER_DEGREE
    base_dec_radians = base_dec * RADIANS_PER_DEGREE

    z = (
        math.sin(base_dec_radians) * math.sin(dec_radians)
        + math.cos(base_dec_radians) * math.cos(dec_radians) * math.cos(ra_radians)
    )
    if z <= -1:
        return None
    return {
        "x": -(math.cos(dec_radians) * math.sin(ra_radians)) / (1 + z),
        "y": -(
            (math.cos(base_dec_radians) * math.sin(dec_radians))
            - (math.sin(base_dec_radians) * math.cos(dec_radians) * math.cos(ra_radians))
        )
        / (1 + z),
    }


def polar(ra: float, dec: float, base_ra: float, base_dec: float):
    delta_ra = ra - base_ra
    ra_radians = delta_ra * RADIANS_PER_DEGREE * FIFTEEN_DEGREES
    delta_dec = (base_dec - dec) * RADIANS_PER_DEGREE
    return {
        "x": delta_dec * math.cos(ra_radians),
        "y": delta_dec * math.sin(ra_radians),
    }


def gnomonic(ra: float, dec: float, base_ra: float, base_dec: float, cmax: float | None = None):
    lam = ra * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi = dec * RADIANS_PER_DEGREE
    lam0 = base_ra * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi1 = base_dec * RADIANS_PER_DEGREE

    cos_c = math.sin(chi) * math.sin(chi1) + math.cos(chi) * math.cos(chi1) * math.cos(lam - lam0)
    if cos_c <= 0:
        return None
    if cmax is not None and cos_c < cmax:
        return None

    x = math.cos(chi) * math.sin(lam - lam0) / cos_c
    y = (
        (math.cos(chi1) * math.sin(chi)) - (math.sin(chi1) * math.cos(chi) * math.cos(lam - lam0))
    ) / cos_c
    return {
        "x": -x,
        "y": -y,
    }


def transform(point: dict[str, float], context: ProjectionContext) -> dict[str, float]:
    transformed = dict(point)
    if context.projection_type == "stereo":
        transform_stereo(transformed, context)
    elif context.projection_type == "polar":
        transform_polar(transformed, context)
    elif context.projection_type == "gnomonic":
        transform_gnomonic(transformed, context)
    return transformed


def transform_stereo(point: dict[str, float], context: ProjectionContext) -> None:
    point["x"] = (point["x"] * context.width * context.factor) + (
        context.width * context.factor / 2
    )
    point["y"] = (point["y"] * context.width * context.factor) + (
        context.height * context.factor / 2
    )


def transform_polar(point: dict[str, float], context: ProjectionContext) -> None:
    point["x"] = (point["x"] * context.width * context.factor) + (
        context.width * context.factor / 2
    )
    point["y"] = (point["y"] * context.width * context.factor) + (
        context.height * context.factor / 2
    )


def transform_gnomonic(point: dict[str, float], context: ProjectionContext) -> None:
    scale = (context.width * context.factor / 2) / math.tan((context.fov * RADIANS_PER_DEGREE) / 2)
    point["x"] = (point["x"] * scale) + (context.width * context.factor / 2)
    point["y"] = (point["y"] * scale) + (context.height * context.factor / 2)


def pixels_per_arcmin(context: ProjectionContext) -> float:
    """Return an approximate pixels-per-arcminute scale at the chart centre.

    Uses a 1-arcminute finite difference in declination so the result is
    valid for all three projections without any projection-specific math.
    """
    delta_deg = 1.0 / 60.0  # 1 arcminute
    c0 = get_coords(context.ra, context.dec, context)
    c1 = get_coords(context.ra, context.dec + delta_deg, context)
    if c0 is None or c1 is None:
        return 1.0
    dx = c1["x"] - c0["x"]
    dy = c1["y"] - c0["y"]
    return math.sqrt(dx * dx + dy * dy)
