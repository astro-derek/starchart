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
    label_margin_px: float = 0.0


def calc_cmax(base_ra: float, base_dec: float, base_fov: float) -> float:
    lam = (base_ra + (base_fov / FIFTEEN_DEGREES)) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi = (base_dec + base_fov) * RADIANS_PER_DEGREE
    lam0 = base_ra * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    chi1 = base_dec * RADIANS_PER_DEGREE
    return math.sin(chi) * math.sin(chi1) + math.cos(chi) * math.cos(chi1) * math.cos(lam - lam0)


SUPPORTED_PROJECTIONS = (
    "stereo",
    "polar",
    "gnomonic",
    "orthographic",
    "aitoff",
    "mollweide",
    "azeq",
    "mercator",
)

# Full-sky projections render the whole celestial sphere; the chart typically
# uses a 2:1 aspect ratio and the centre RA is the projection's reference
# meridian.
FULL_SKY_PROJECTIONS = frozenset({"aitoff", "mollweide", "mercator"})
SQUARE_PROJECTIONS = frozenset({"polar", "gnomonic", "orthographic", "azeq"})


def build_projection_context(args) -> ProjectionContext:
    cmax = None
    label_margin_px = 0.0
    if args.type == "gnomonic":
        cmax = calc_cmax(args.ra, args.dec, args.fov / 2)
    if args.type in FULL_SKY_PROJECTIONS:
        # Reserve an outer band for coordinate labels so they sit outside
        # the projection grid/outline rather than overlapping it.
        label_margin_px = max(18.0, float(getattr(args, "ngc_font", 16)) * 1.8)
    return ProjectionContext(
        projection_type=args.type,
        ra=args.ra,
        dec=args.dec,
        width=args.width,
        height=args.height,
        factor=args.factor,
        fov=args.fov,
        cmax=cmax,
        label_margin_px=label_margin_px,
    )


def get_coords(ra: float, dec: float, context: ProjectionContext):
    point = None
    ptype = context.projection_type
    if ptype == "stereo":
        point = stereo(ra, dec, context.ra, context.dec)
    elif ptype == "gnomonic":
        point = gnomonic(ra, dec, context.ra, context.dec, cmax=context.cmax)
    elif ptype == "polar":
        point = polar(ra, dec, context.ra, context.dec)
    elif ptype == "orthographic":
        point = orthographic(ra, dec, context.ra, context.dec)
    elif ptype == "aitoff":
        point = aitoff(ra, dec, context.ra)
    elif ptype == "mollweide":
        point = mollweide(ra, dec, context.ra)
    elif ptype == "azeq":
        point = azimuthal_equidistant(ra, dec, context.ra, context.dec)
    elif ptype == "mercator":
        point = mercator(ra, dec, context.ra)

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


def orthographic(ra: float, dec: float, base_ra: float, base_dec: float):
    """Orthographic projection — sphere viewed from infinity. One hemisphere."""
    delta_ra = (ra - base_ra) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    dec_r = dec * RADIANS_PER_DEGREE
    base_dec_r = base_dec * RADIANS_PER_DEGREE
    # cos(c): cosine of angular distance from centre
    cos_c = (
        math.sin(base_dec_r) * math.sin(dec_r)
        + math.cos(base_dec_r) * math.cos(dec_r) * math.cos(delta_ra)
    )
    if cos_c < 0:
        return None  # back hemisphere
    x = math.cos(dec_r) * math.sin(delta_ra)
    y = (
        math.cos(base_dec_r) * math.sin(dec_r)
        - math.sin(base_dec_r) * math.cos(dec_r) * math.cos(delta_ra)
    )
    return {"x": -x, "y": -y}


def azimuthal_equidistant(ra: float, dec: float, base_ra: float, base_dec: float):
    """Azimuthal-equidistant — preserves distances from the chart centre."""
    delta_ra = (ra - base_ra) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE
    dec_r = dec * RADIANS_PER_DEGREE
    base_dec_r = base_dec * RADIANS_PER_DEGREE
    cos_c = (
        math.sin(base_dec_r) * math.sin(dec_r)
        + math.cos(base_dec_r) * math.cos(dec_r) * math.cos(delta_ra)
    )
    # Clamp to valid range for acos
    if cos_c > 1.0:
        cos_c = 1.0
    elif cos_c < -1.0:
        cos_c = -1.0
    c = math.acos(cos_c)
    if c <= 0:
        return {"x": 0.0, "y": 0.0}
    k = c / math.sin(c) if math.sin(c) != 0 else 1.0
    x = k * math.cos(dec_r) * math.sin(delta_ra)
    y = k * (
        math.cos(base_dec_r) * math.sin(dec_r)
        - math.sin(base_dec_r) * math.cos(dec_r) * math.cos(delta_ra)
    )
    return {"x": -x, "y": -y}


def _wrap_longitude(delta_radians: float) -> float:
    """Wrap a longitude difference into [-pi, pi]."""
    while delta_radians > math.pi:
        delta_radians -= 2.0 * math.pi
    while delta_radians < -math.pi:
        delta_radians += 2.0 * math.pi
    return delta_radians


def aitoff(ra: float, dec: float, base_ra: float):
    """Hammer–Aitoff equal-area full-sky projection."""
    delta_ra = _wrap_longitude((ra - base_ra) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE)
    dec_r = dec * RADIANS_PER_DEGREE
    alpha = delta_ra / 2.0
    denom = math.sqrt(1.0 + math.cos(dec_r) * math.cos(alpha))
    if denom == 0:
        return None
    x = 2.0 * math.cos(dec_r) * math.sin(alpha) / denom
    y = math.sin(dec_r) / denom
    # Normalized so x ∈ [-√2, √2] (via dividing by √2) and y ∈ [-1/√2, 1/√2].
    # We'll just keep the raw ranges and let the transform normalise.
    return {"x": -x, "y": -y}


def mollweide(ra: float, dec: float, base_ra: float):
    """Mollweide equal-area full-sky projection (meridians are ellipses)."""
    delta_ra = _wrap_longitude((ra - base_ra) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE)
    dec_r = dec * RADIANS_PER_DEGREE
    # Solve 2θ + sin(2θ) = π sin(dec) via Newton iteration.
    if abs(abs(dec_r) - math.pi / 2) < 1e-9:
        theta = dec_r
    else:
        theta = dec_r
        target = math.pi * math.sin(dec_r)
        for _ in range(12):
            f = 2.0 * theta + math.sin(2.0 * theta) - target
            fp = 2.0 + 2.0 * math.cos(2.0 * theta)
            if abs(fp) < 1e-12:
                break
            theta -= f / fp
    # Raw Mollweide: x ∈ [-2, 2], y ∈ [-1, 1] when scaled by sqrt(2)/pi etc.
    x = (2.0 / math.pi) * delta_ra * math.cos(theta)
    y = math.sin(theta)
    return {"x": -x, "y": -y}


def mercator(ra: float, dec: float, base_ra: float, dec_clip_deg: float = 75.0):
    """Equatorial Mercator — conformal cylindrical. Clipped near the poles."""
    if abs(dec) > dec_clip_deg:
        return None
    delta_ra = _wrap_longitude((ra - base_ra) * FIFTEEN_DEGREES * RADIANS_PER_DEGREE)
    dec_r = dec * RADIANS_PER_DEGREE
    x = delta_ra
    y = -math.log(math.tan(math.pi / 4.0 + dec_r / 2.0))
    return {"x": -x, "y": y}


def transform(point: dict[str, float], context: ProjectionContext) -> dict[str, float]:
    transformed = dict(point)
    ptype = context.projection_type
    if ptype == "stereo":
        transform_stereo(transformed, context)
    elif ptype == "polar":
        transform_polar(transformed, context)
    elif ptype == "gnomonic":
        transform_gnomonic(transformed, context)
    elif ptype == "orthographic":
        transform_orthographic(transformed, context)
    elif ptype == "azeq":
        transform_azeq(transformed, context)
    elif ptype == "aitoff":
        transform_aitoff(transformed, context)
    elif ptype == "mollweide":
        transform_mollweide(transformed, context)
    elif ptype == "mercator":
        transform_mercator(transformed, context)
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


def transform_orthographic(point: dict[str, float], context: ProjectionContext) -> None:
    """Orthographic: unit disk with radius 1 fills min(width, height)/2 * factor."""
    half = min(context.width, context.height) * context.factor / 2
    point["x"] = point["x"] * half + (context.width * context.factor / 2)
    point["y"] = point["y"] * half + (context.height * context.factor / 2)


def transform_azeq(point: dict[str, float], context: ProjectionContext) -> None:
    """Azimuthal-equidistant: full sky radius is π; scale so π fits half canvas."""
    half = min(context.width, context.height) * context.factor / 2
    scale = half / math.pi
    point["x"] = point["x"] * scale + (context.width * context.factor / 2)
    point["y"] = point["y"] * scale + (context.height * context.factor / 2)


def transform_aitoff(point: dict[str, float], context: ProjectionContext) -> None:
    """Aitoff: raw x ∈ [-2√2, 2√2], y ∈ [-√2, √2]. Fit to 2:1 canvas."""
    canvas_w = context.width * context.factor
    canvas_h = context.height * context.factor
    margin = context.label_margin_px
    drawable_w = max(1.0, canvas_w - 2.0 * margin)
    drawable_h = max(1.0, canvas_h - 2.0 * margin)
    # Scale to fit both axes inside the drawable area.
    scale = min(drawable_w / (4.0 * math.sqrt(2.0)), drawable_h / (2.0 * math.sqrt(2.0)))
    point["x"] = point["x"] * scale + (canvas_w / 2.0)
    point["y"] = point["y"] * scale + (canvas_h / 2.0)


def transform_mollweide(point: dict[str, float], context: ProjectionContext) -> None:
    """Mollweide: raw x ∈ [-2, 2], y ∈ [-1, 1]. Fit to 2:1 canvas."""
    canvas_w = context.width * context.factor
    canvas_h = context.height * context.factor
    margin = context.label_margin_px
    drawable_w = max(1.0, canvas_w - 2.0 * margin)
    drawable_h = max(1.0, canvas_h - 2.0 * margin)
    scale = min(drawable_w / 4.0, drawable_h / 2.0)
    point["x"] = point["x"] * scale + (canvas_w / 2.0)
    point["y"] = point["y"] * scale + (canvas_h / 2.0)


def transform_mercator(point: dict[str, float], context: ProjectionContext) -> None:
    """Mercator: raw x ∈ [-π, π], y depends on dec clip. Fit x to canvas width."""
    canvas_w = context.width * context.factor
    canvas_h = context.height * context.factor
    margin = context.label_margin_px
    drawable_w = max(1.0, canvas_w - 2.0 * margin)
    drawable_h = max(1.0, canvas_h - 2.0 * margin)
    # Keep Mercator inside drawable area in both directions.
    y_max = abs(-math.log(math.tan(math.pi / 4.0 + math.radians(75.0) / 2.0)))
    scale = min(drawable_w / (2.0 * math.pi), drawable_h / (2.0 * y_max))
    point["x"] = point["x"] * scale + (canvas_w / 2.0)
    point["y"] = point["y"] * scale + (canvas_h / 2.0)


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
