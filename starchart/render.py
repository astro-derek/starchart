from __future__ import annotations

import math

from PIL import Image, ImageDraw

from starchart.catalog import CATALOG_EPOCH_J1991_25
from starchart.presets import resolve_theme
from starchart.projections import get_coords, pixels_per_arcmin
from starchart.render_catalog import is_multiple_star, precess_equatorial
from starchart.resources import get_text_size
from starchart.sky_data import load_boundaries, load_figures, load_names
from starchart.terminal import console, progress

ONE_TWELFTH = 1 / 12
RADIANS = math.pi / 180

NGC_HALF_WIDTH = 10
NGC_HALF_HEIGHT = 5
NGC_MIN_RADIUS_PX = 4        # minimum half-size in pixels for any NGC symbol
NGC_DOUBLE_RING_OFFSET = 3   # extra pixels for the doubles outer ring
ECLIPTIC_MARKER_RADIUS = 3
POLAR_GUIDE_DEC_OFFSET = 1
POLAR_GUIDE_HALF_TURN_HOURS = 12
POLAR_GUIDE_QUARTER_TURN_HOURS = 6
NGC_LABEL_Y_OFFSET = 9
DECLINATION_GRID_LABEL_STEP = 12
DECLINATION_GRID_STEP = 10
DECLINATION_TICK_HALF_WIDTH_HOURS = 0.025
RA_GRID_LABEL_STEP = 10
RA_GRID_TICK_STEP = 10
RA_TICK_HALF_HEIGHT_DEGREES = 0.2
LABEL_SEARCH_ANGLE_STEP = 5
LABEL_HALO_WIDTH = 2
GRID_ALPHA_BY_PROJECTION = {
    "stereo": 0.7,
    "polar": 0.62,
    "gnomonic": 0.5,
}
CONSTELLATION_ALPHA_BY_PROJECTION = {
    "stereo": 0.75,
    "polar": 0.62,
    "gnomonic": 0.55,
}
CONSTELLATION_BORDER_ALPHA_BY_PROJECTION = {
    "stereo": 0.72,
    "polar": 0.6,
    "gnomonic": 0.52,
}


# ---------------------------------------------------------------------------
# NGC type classification helpers
# ---------------------------------------------------------------------------

def _classify_ngc_type(raw_type: str) -> str:
    """Map a raw NGC type string to a broad rendering category."""
    t = raw_type.strip()
    tu = t.upper()
    if not t or tu == "NF":
        return "UNKNOWN"
    if tu == "OCL":
        return "OPEN_CLUSTER"
    if tu in ("GCL", "GC"):
        return "GLOBULAR"
    if tu == "PN":
        return "PLANETARY_NEBULA"
    if "EN" in tu or "RN" in tu:
        return "NEBULA"
    if t.startswith("*"):
        return "STAR_GROUP"
    first = tu[0] if tu else ""
    if first in ("S", "E", "I") or tu.startswith("SB") or tu.startswith("BCD"):
        return "GALAXY"
    return "UNKNOWN"


def _ngc_half_sizes(row, ppm: float, scale_r: float) -> tuple[float, float]:
    """Return (half_major_px, half_minor_px) for an NGC object.

    Uses the catalog major/minor axes when available; falls back to the
    legacy hard-coded default otherwise.
    """
    if row.ngc_major > 0:
        half_major = max(row.ngc_major * ppm / 2.0, NGC_MIN_RADIUS_PX) * scale_r
        minor = row.ngc_minor if row.ngc_minor > 0 else row.ngc_major * 0.5
        half_minor = max(minor * ppm / 2.0, NGC_MIN_RADIUS_PX * 0.5) * scale_r
    else:
        half_major = NGC_HALF_WIDTH * scale_r
        half_minor = NGC_HALF_HEIGHT * scale_r
    return half_major, half_minor


def _rotated_ellipse_points(cx, cy, rx, ry, pa_deg: float, n: int = 32):
    """Return a list of (x, y) polygon vertices for a rotated ellipse.

    pa_deg is the position angle in degrees (N through E).  Screen Y is
    inverted relative to celestial N, so we negate the angle.
    """
    angle = math.radians(-pa_deg)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    pts = []
    for i in range(n):
        theta = 2 * math.pi * i / n
        x = rx * math.cos(theta)
        y = ry * math.sin(theta)
        pts.append((cx + x * cos_a - y * sin_a, cy + x * sin_a + y * cos_a))
    return pts


def _draw_dashed_circle(chart, cx, cy, r, color, n_dashes: int = 10):
    """Draw a dashed circle as alternating arc segments."""
    for i in range(n_dashes):
        theta0 = 2 * math.pi * (2 * i) / (2 * n_dashes)
        theta1 = 2 * math.pi * (2 * i + 1) / (2 * n_dashes)
        steps = max(3, int(r * (theta1 - theta0)))
        pts = []
        for s in range(steps + 1):
            a = theta0 + (theta1 - theta0) * s / steps
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if len(pts) >= 2:
            chart.line(pts, fill=color)


def _draw_ngc_symbol(chart, row, cx, cy, half_major, half_minor, color, ngc_class):
    """Draw the appropriate NGC symbol for the given object class."""
    pa = row.ngc_pa

    if ngc_class == "GALAXY":
        # Filled ellipse outline, rotated to PA
        pts = _rotated_ellipse_points(cx, cy, half_major, half_minor, pa)
        chart.polygon(pts, outline=color)

    elif ngc_class == "OPEN_CLUSTER":
        # Dashed circle
        _draw_dashed_circle(chart, cx, cy, half_major, color)

    elif ngc_class == "GLOBULAR":
        # Solid circle with horizontal + vertical cross
        r = half_major
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color)
        chart.line([(cx - r, cy), (cx + r, cy)], fill=color)
        chart.line([(cx, cy - r), (cx, cy + r)], fill=color)

    elif ngc_class == "PLANETARY_NEBULA":
        # Small circle with four outward ticks
        r = half_major
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color)
        tick = max(3, r * 0.6)
        for angle_deg in (0, 90, 180, 270):
            a = math.radians(angle_deg)
            x0 = cx + (r + 1) * math.cos(a)
            y0 = cy + (r + 1) * math.sin(a)
            x1 = cx + (r + tick) * math.cos(a)
            y1 = cy + (r + tick) * math.sin(a)
            chart.line([(x0, y0), (x1, y1)], fill=color)

    elif ngc_class == "NEBULA":
        # Dashed rectangle aligned to PA
        pts = _rotated_ellipse_points(cx, cy, half_major, half_minor, pa, n=4)
        # draw as 4 dashed sides
        for i in range(4):
            p0 = pts[i]
            p1 = pts[(i + 1) % 4]
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            chart.line([p0, mid], fill=color)
            # leave a gap (skip second half)

    elif ngc_class == "STAR_GROUP":
        # Circle with an inner dotted ring suggestion
        r = half_major
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color)
        ri = max(2, r * 0.6)
        _draw_dashed_circle(chart, cx, cy, ri, color, n_dashes=6)

    else:
        # Default: simple ellipse (legacy behaviour)
        chart.ellipse(
            (cx - half_major, cy - half_minor, cx + half_major, cy + half_minor),
            outline=color,
        )


def get_epoch_coords(ra, dec, args):
    if args.epoch != CATALOG_EPOCH_J1991_25:
        ra, dec = precess_equatorial(ra, dec, CATALOG_EPOCH_J1991_25, args.epoch)
    return get_coords(ra, dec, args.projection_context)


# ---------------------------------------------------------------------------
# Label placement grid
# ---------------------------------------------------------------------------

class LabelGrid:
    """Tracks occupied bounding boxes for collision-free label placement.

    All coordinates are in canvas pixels.  Pre-register star circles and NGC
    symbols so that labels automatically avoid drawn objects.
    """

    def __init__(self):
        self._boxes: list[tuple[float, float, float, float]] = []

    def reserve(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """Reserve a rectangular region (e.g. a star circle or NGC symbol)."""
        self._boxes.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))

    def is_free(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        """Return True if the box does NOT overlap any reserved/placed region."""
        bx0, by0 = min(x0, x1), min(y0, y1)
        bx1, by1 = max(x0, x1), max(y0, y1)
        for rx0, ry0, rx1, ry1 in self._boxes:
            if bx1 > rx0 and bx0 < rx1 and by1 > ry0 and by0 < ry1:
                return False
        return True

    def place(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """Register a placed label so future searches avoid it."""
        self.reserve(x0, y0, x1, y1)


def draw_chart(data, ngc, args, runtime):
    theme = resolve_theme(args.theme)
    canvas_width = math.trunc(args.width * args.factor)
    canvas_height = math.trunc(args.height * args.factor)
    image = Image.new("RGBA", (canvas_width, canvas_height), theme.background)

    chart = ImageDraw.Draw(image)
    width, height = image.size
    chart.rectangle((0, 0, width - 1, height - 1), outline=theme.frame)
    chart.text(
        (20, 20),
        "Copyright 2020, Derek Potter",
        font=runtime.fonts.copyright_font,
        fill=theme.label,
    )

    if args.grid:
        console("plotting dec lines...")
        draw_declination_lines(chart, args, runtime, theme)

        console("plotting ra lines...")
        draw_ra_lines(chart, args, runtime, theme)

    if args.borders:
        console("plotting constellation borders...")
        draw_borders(chart, args, runtime, theme)

    if args.figures:
        console("plotting constellation figures...")
        if args.type == "polar":
            draw_polar_figures(chart, args, runtime, theme)
        elif args.type == "stereo":
            draw_ra_figures(chart, args, runtime, theme)

    draw_ecliptic(chart, args, theme)

    if args.names:
        console("plotting constellation names...")
        draw_names(chart, args, runtime, theme)

    console("plotting ngc objects...")
    draw_ngc(chart, ngc, args, runtime, theme)

    console("plotting star positions...")
    draw_stars(chart, data, args, runtime, theme)

    if args.type == "polar":
        point = get_coords(
            args.ra - POLAR_GUIDE_HALF_TURN_HOURS,
            args.dec - POLAR_GUIDE_DEC_OFFSET,
            args.projection_context,
        )
        point2 = get_coords(args.ra, args.dec - POLAR_GUIDE_DEC_OFFSET, args.projection_context)
        chart.line(
            [(point["x"], point["y"]), (point["x"], point2["y"])],
            fill=theme.coordinates,
            width=args.tick_width,
        )
        point = get_coords(
            args.ra - POLAR_GUIDE_QUARTER_TURN_HOURS,
            args.dec - POLAR_GUIDE_DEC_OFFSET,
            args.projection_context,
        )
        point2 = get_coords(
            args.ra + POLAR_GUIDE_QUARTER_TURN_HOURS,
            args.dec - POLAR_GUIDE_DEC_OFFSET,
            args.projection_context,
        )
        chart.line(
            [(point["x"], point["y"]), (point2["x"], point["y"])],
            fill=theme.coordinates,
            width=args.tick_width,
        )

    if args.labels:
        draw_labels(chart, image, ngc, data, args, runtime, theme)

    console("finished drawing.")
    return image


def draw_ngc(chart, ngc, args, runtime, theme):
    ppm = pixels_per_arcmin(args.projection_context)
    count = 0
    drawn = 0
    for row in ngc:
        if row.mag <= args.ngc_max or row.name.startswith("M"):
            drawn += 1
            cx = row.point.x
            cy = row.point.y
            half_major, half_minor = _ngc_half_sizes(row, ppm, args.scaleR)
            ngc_class = _classify_ngc_type(row.ngc_type)
            _draw_ngc_symbol(chart, row, cx, cy, half_major, half_minor, theme.ink, ngc_class)
        count += 1
        progress(runtime, count, len(ngc))
    console(f"drew {drawn} ngc objects")


def draw_stars(chart, data, args, runtime, theme):
    count = 0
    for row in data:
        point = row.point
        radius = calc_rad(row.mag)

        x0 = point.x - radius * args.scaleR
        y0 = point.y - radius * args.scaleR
        x1 = point.x + radius * args.scaleR
        y1 = point.y + radius * args.scaleR
        chart.ellipse((x0, y0, x1, y1), fill=theme.ink, outline=theme.outline)

        if is_multiple_star(row.prox) and radius >= 2:
            center_y = y0 + ((y1 - y0) / 2)
            chart.line((x0 - 1, center_y, x1 + 1, center_y), fill=theme.ink)

        # Catalog double-star indicator: outer open ring
        if row.is_catalog_double:
            ring_r = radius * args.scaleR + NGC_DOUBLE_RING_OFFSET
            chart.ellipse(
                (
                    point.x - ring_r,
                    point.y - ring_r,
                    point.x + ring_r,
                    point.y + ring_r,
                ),
                outline=theme.ink,
            )

        count += 1
        progress(runtime, count, len(data))
    console(f"drew {len(data)} stars")


def draw_labels(chart, image, ngc, data, args, runtime, theme):
    # --- Build shared label grid -------------------------------------------
    # Pre-register every drawn star circle and NGC symbol so labels never
    # overlap them.  The grid is then shared across both label passes so
    # star labels and NGC labels also avoid each other.
    grid = LabelGrid()
    ppm = pixels_per_arcmin(args.projection_context)

    # Star circles
    for row in data:
        r = float(calc_rad(row.mag)) * args.scaleR
        grid.reserve(row.point.x - r, row.point.y - r, row.point.x + r, row.point.y + r)

    # NGC symbols
    for row in ngc:
        if row.mag <= args.ngc_max or row.name.startswith("M"):
            hm, hn = _ngc_half_sizes(row, ppm, args.scaleR)
            grid.reserve(
                row.point.x - hm, row.point.y - hn,
                row.point.x + hm, row.point.y + hn,
            )

    # --- Star labels (placed first — higher priority) ----------------------
    count = 0
    console("writing star labels...")
    for row in data:
        if row.name and args.labels and row.mag <= args.labelLimit:
            radius = float(calc_rad(row.mag)) * args.scaleR
            point = find_free(
                row.point,
                row.name,
                row.font,
                image,
                radius,
                row.hip,
                args.rmax,
                theme.label,
                grid=grid,
            )
            if point:
                metrics = get_text_size(row.font, row.name)
                grid.place(point["x"], point["y"], point["x"] + metrics[0], point["y"] + metrics[1])
                draw_text_with_halo(
                    chart,
                    (point["x"], point["y"]),
                    row.name,
                    row.font,
                    theme.star_label,
                )
        count += 1
        progress(runtime, count, len(data))

    # --- NGC labels --------------------------------------------------------
    console("writing ngc labels...")
    count = 0
    for row in ngc:
        if row.mag <= args.ngc_max or row.name.startswith("M"):
            if row.name:
                hm, _ = _ngc_half_sizes(row, ppm, args.scaleR)
                point = find_free(
                    row.point,
                    row.name,
                    row.font,
                    image,
                    hm,
                    "",
                    args.rmax,
                    theme.label,
                    grid=grid,
                )
                if point:
                    metrics = get_text_size(row.font, row.name)
                    lx, ly = point["x"], point["y"] + NGC_LABEL_Y_OFFSET
                    grid.place(lx, ly, lx + metrics[0], ly + metrics[1])
                    draw_text_with_halo(
                        chart,
                        (lx, ly),
                        row.name,
                        row.font,
                        theme.ngc_label,
                    )
        count += 1
        progress(runtime, count, len(ngc))


def draw_ecliptic(chart, args, theme):
    angle_ecliptic = 23.43929
    sineps = math.sin(RADIANS * angle_ecliptic)
    previous = None

    for degree in range(1, 360):
        ra = float(degree) / 12
        dec = math.asin(sineps * math.sin(ra * RADIANS * 15)) * (180 / math.pi)
        point = get_epoch_coords(ra, dec, args)
        if not point:
            continue

        x0 = point["x"] - ECLIPTIC_MARKER_RADIUS * args.scaleR
        y0 = point["y"] - ECLIPTIC_MARKER_RADIUS * args.scaleR
        x1 = point["x"] + ECLIPTIC_MARKER_RADIUS * args.scaleR
        y1 = point["y"] + ECLIPTIC_MARKER_RADIUS * args.scaleR
        chart.ellipse((x0, y0, x1, y1), fill=theme.ecliptic)

        if previous:
            chart.line(
                [(point["x"], point["y"]), (previous["x"], previous["y"])],
                fill=theme.ecliptic,
                width=args.ecliptic_line_width,
            )

        previous = point


def draw_borders(chart, args, runtime, theme):
    border_color = with_alpha(
        theme.con_borders,
        CONSTELLATION_BORDER_ALPHA_BY_PROJECTION.get(args.type, 1.0),
    )
    boundaries = load_boundaries()
    current = ""
    previous = None
    count = len(boundaries)
    for index, row in enumerate(boundaries, start=1):
        coords = get_epoch_coords(row["ra"], row["dec"], args)
        if coords and previous and row["con"] == current:
            chart.line(
                [(previous["x"], previous["y"]), (coords["x"], coords["y"])],
                fill=border_color,
                width=args.con_line_width,
            )
        current = row["con"]
        previous = coords
        progress(runtime, index, count)


def draw_polar_figures(chart, args, runtime, theme):
    figure_color = with_alpha(
        theme.constellations,
        CONSTELLATION_ALPHA_BY_PROJECTION.get(args.type, 1.0),
    )
    lines = load_figures()
    count = 0
    for row in lines:
        start_ra, start_dec = precess_equatorial(
            row["startRa"], row["startDec"], CATALOG_EPOCH_J1991_25, args.epoch
        )
        end_ra, end_dec = precess_equatorial(
            row["endRa"], row["endDec"], CATALOG_EPOCH_J1991_25, args.epoch
        )
        start = get_coords(start_ra, start_dec, args.projection_context)
        if start_dec > -60 and end_dec > -60 and start is not None:
            end = get_coords(end_ra, end_dec, args.projection_context)
            if end is not None:
                chart.line(
                    [(start["x"], start["y"]), (end["x"], end["y"])],
                    fill=figure_color,
                    width=args.figure_line_width,
                )
        count += 1
        progress(runtime, count, len(lines))


def draw_ra_figures(chart, args, runtime, theme):
    figure_color = with_alpha(
        theme.constellations,
        CONSTELLATION_ALPHA_BY_PROJECTION.get(args.type, 1.0),
    )
    lines = load_figures()
    count = 0
    for row in lines:
        start_ra, start_dec = precess_equatorial(
            row["startRa"], row["startDec"], CATALOG_EPOCH_J1991_25, args.epoch
        )
        end_ra, end_dec = precess_equatorial(
            row["endRa"], row["endDec"], CATALOG_EPOCH_J1991_25, args.epoch
        )
        start = get_coords(start_ra, start_dec, args.projection_context)
        if start_ra > args.ra - 3 and end_ra < args.ra + 3 and start is not None:
            end = get_coords(end_ra, end_dec, args.projection_context)
            if end is not None:
                chart.line(
                    [(start["x"], start["y"]), (end["x"], end["y"])],
                    fill=figure_color,
                    width=args.figure_line_width,
                )
        count += 1
        progress(runtime, count, len(lines))


def draw_names(chart, args, runtime, theme):
    names = load_names()
    count = 0
    for name in names:
        coords = get_epoch_coords(name["ra"], name["dec"], args)
        if coords:
            chart.text(
                (coords["x"], coords["y"]),
                name["name"],
                font=runtime.fonts.con_font,
                fill=theme.con_label,
            )
        count += 1
        progress(runtime, count, len(names))


def draw_declination_lines(chart, args, runtime, theme):
    grid_color = with_alpha(theme.coordinates, GRID_ALPHA_BY_PROJECTION.get(args.type, 1.0))
    label_step = DECLINATION_GRID_LABEL_STEP
    start_dec = -90
    end_dec = 90
    step = DECLINATION_GRID_STEP
    if args.type == "stereo":
        start_dec = -60
        end_dec = 61
        start_ra = args.ra - 3
        end_ra = args.ra + 3.05
    elif args.type == "gnomonic":
        start_dec = math.trunc(args.dec - 20)
        end_dec = math.trunc(args.dec + 20)
        start_ra = args.ra - 1
        end_ra = args.ra + 1
    else:
        if args.dec == 90:
            start_dec = 50
            end_dec = 89
        elif args.dec == -90:
            start_dec = -80
            end_dec = -49
        start_ra = 0
        end_ra = 24

    count = end_dec - start_dec

    for dec in range(start_dec, end_dec, step):
        ra = start_ra
        previous = None
        tick = 0
        while ra <= end_ra:
            point = get_coords(ra, dec, args.projection_context)
            if point and previous:
                chart.line(
                    [(previous["x"], previous["y"]), (point["x"], point["y"])],
                    fill=grid_color,
                    width=args.tick_width,
                )
            if tick % label_step == 0:
                hour = round(ra, 0)
                if hour < 0:
                    hour = 24 + hour
            ra += float(ONE_TWELFTH)
            tick += 1
            previous = point

    completed = 0
    for dec in range(start_dec, end_dec):
        ra = start_ra
        previous = None
        while ra <= end_ra:
            ctx = args.projection_context
            point = get_coords(ra - DECLINATION_TICK_HALF_WIDTH_HOURS, dec, ctx)
            point2 = get_coords(ra + DECLINATION_TICK_HALF_WIDTH_HOURS, dec, ctx)
            if point and point2 and previous:
                chart.line(
                    [(point["x"], point["y"]), (point2["x"], point2["y"])],
                    fill=grid_color,
                    width=args.tick_width,
                )
            previous = point2
            ra += 1
        completed += 1
        progress(runtime, completed, count)


def draw_ra_lines(chart, args, runtime, theme):
    grid_color = with_alpha(theme.coordinates, GRID_ALPHA_BY_PROJECTION.get(args.type, 1.0))
    start_ra = 0
    end_ra = 24
    label_step = RA_GRID_LABEL_STEP
    start_dec = 0
    end_dec = 0
    step = RA_TICK_HALF_HEIGHT_DEGREES

    if args.type == "stereo":
        start_ra = args.ra - 3
        end_ra = args.ra + 3
        start_dec = -60
        end_dec = 61
    elif args.type == "gnomonic":
        start_ra = args.ra - 1
        end_ra = args.ra + 1
        start_dec = math.floor(args.dec - 20)
        end_dec = math.ceil(args.dec + 20)
        label_step = 1
    elif args.type == "polar":
        if args.dec == 90:
            start_dec = 50
            end_dec = 81
        elif args.dec == -90:
            start_dec = -80
            end_dec = -49

    tick_total = max(1, int(round((end_ra - start_ra) / ONE_TWELFTH)) + 1)
    ra = start_ra
    while ra <= end_ra:
        previous = None
        for dec in range(start_dec, end_dec):
            point = get_coords(float(ra), float(dec), args.projection_context)
            if point and previous:
                chart.line(
                    [(previous["x"], previous["y"]), (point["x"], point["y"])],
                    fill=grid_color,
                    width=args.tick_width,
                )
                if dec % label_step == 0:
                    chart.text(
                        (point["x"] + 10, point["y"] + 10),
                        f"{dec}\u00b0",
                        font=runtime.fonts.arial,
                        fill=grid_color,
                    )
            previous = point
        ra += 1

    count = 0
    ra = start_ra
    while ra <= end_ra:
        for dec in range(start_dec, end_dec, RA_GRID_TICK_STEP):
            point = get_coords(float(ra), float(dec - step), args.projection_context)
            point2 = get_coords(float(ra), float(dec + step), args.projection_context)
            if point and point2:
                chart.line(
                    [(point["x"], point["y"]), (point2["x"], point2["y"])],
                    fill=grid_color,
                    width=args.tick_width,
                )
        count += 1
        ra += ONE_TWELFTH
        progress(runtime, count, tick_total)
    progress(runtime, tick_total, tick_total)


def find_free(point, text, font, image, radius, hip, rmax, label_color, grid=None):
    del hip
    x_pos = point.x
    y_pos = point.y
    metrics = get_text_size(font, text)
    width, height = image.size

    while True:
        radius += 1
        if radius > rmax:
            return None
        for angle in range(0, 360, LABEL_SEARCH_ANGLE_STEP):
            x_pos = math.trunc(point.x + radius * float(math.cos(angle * RADIANS)))
            y_pos = math.trunc(point.y + radius * float(math.sin(angle * RADIANS)))
            if x_pos < point.x:
                x_pos -= metrics[0]

            # Bounds check — label must fit within the chart canvas
            if (
                x_pos < 0 or y_pos < 0
                or x_pos + metrics[0] >= width
                or y_pos + metrics[1] >= height
            ):
                continue

            if grid is not None:
                # Fast bounding-box collision check against the shared grid
                if grid.is_free(x_pos, y_pos, x_pos + metrics[0], y_pos + metrics[1]):
                    return {"x": x_pos, "y": y_pos}
                continue

            # Legacy pixel-scan fallback (used when no grid is provided)
            free = False
            for test_x in range(x_pos, x_pos + metrics[0]):
                for test_y in range(y_pos, y_pos + metrics[1]):
                    if test_x >= width or test_y >= height or test_x <= 0 or test_y <= 0:
                        break

                    pixel = image.getpixel((test_x, test_y))
                    if pixel[:4] == label_color:
                        free = False
                        break
                    if (pixel[0] != 0 or pixel[1] != 0 or pixel[2] != 0) and pixel[3] != 0:
                        free = True
                    else:
                        free = False
                        break

                if not free:
                    break
            if free:
                return {"x": x_pos, "y": y_pos}


def draw_text_with_halo(chart, position, text, font, fill_color):
    halo_color = choose_halo_color(fill_color)
    chart.text(
        position,
        text,
        font=font,
        fill=fill_color,
        stroke_width=LABEL_HALO_WIDTH,
        stroke_fill=halo_color,
    )


def choose_halo_color(fill_color):
    red, green, blue, _alpha = fill_color
    luminance = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
    if luminance > 0.6:
        return (12, 16, 20, 220)
    return (248, 248, 248, 220)


def with_alpha(color, alpha_scale):
    red, green, blue, alpha = color
    scaled_alpha = max(0, min(255, round(alpha * alpha_scale)))
    return (red, green, blue, scaled_alpha)


def calc_rad(mag):
    if mag >= 12:
        return 0.5
    if mag >= 11:
        return 0.75
    if mag >= 10:
        return 1
    if mag >= 9:
        return 1.25
    if mag >= 8:
        return 1.5
    if mag >= 7:
        return 1.75
    if mag >= 6:
        return 2
    if mag >= 5:
        return 2.5
    if mag >= 4:
        return 3
    if mag >= 3:
        return 4
    if mag >= 2:
        return 5
    if mag >= 1:
        return 6
    if mag >= 0:
        return 7
    if mag >= -1:
        return 8
    return 10
