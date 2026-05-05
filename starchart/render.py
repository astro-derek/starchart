from __future__ import annotations

import datetime
import math

from PIL import Image, ImageDraw

from starchart.catalog import CATALOG_EPOCH_J1991_25
from starchart.dso_names import lookup_common_name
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
NGC_DOUBLE_RING_OFFSET = 3   # extra pixels for the doubles outer ring (legacy / legend only)
DOUBLE_TWIN_OFFSET = 2       # x-offset for the secondary disk of a WDS double
DOUBLE_TWIN_RADIUS_DELTA = 1 # secondary disk is slightly smaller than the primary
VARIABLE_RING_OFFSET = 2     # gap between star disk and outer variable ring
VARIABLE_RING_WIDTH = 1
PM_TRAIL_MIN_MAS_PER_YR = 200.0   # only draw trails for stars above this total pm

# Anchor table mapping Johnson B-V color index to an approximate sRGB tint.
# Values follow the conventional "stellar color" lookup used by many sky atlases:
# blue O/B stars at the cool end of the index, ramping through white A/F to
# yellow G, orange K, and red M. Linear interpolation between anchors is fine
# for visual rendering. Outside the table the endpoints are clamped.
_BV_COLOR_ANCHORS: tuple[tuple[float, tuple[int, int, int]], ...] = (
    (-0.40, (155, 176, 255)),
    (-0.20, (190, 209, 255)),
    ( 0.00, (242, 247, 255)),
    ( 0.30, (255, 230, 195)),
    ( 0.60, (255, 215, 160)),
    ( 1.00, (255, 190, 130)),
    ( 1.50, (255, 160,  90)),
    ( 2.00, (255, 130,  65)),
)


def bv_to_rgb(bv: float) -> tuple[int, int, int]:
    """Map a Johnson B-V color index to an sRGB triple via piecewise linear
    interpolation over the canonical stellar color anchors."""
    if bv <= _BV_COLOR_ANCHORS[0][0]:
        return _BV_COLOR_ANCHORS[0][1]
    if bv >= _BV_COLOR_ANCHORS[-1][0]:
        return _BV_COLOR_ANCHORS[-1][1]
    for i in range(len(_BV_COLOR_ANCHORS) - 1):
        bv0, c0 = _BV_COLOR_ANCHORS[i]
        bv1, c1 = _BV_COLOR_ANCHORS[i + 1]
        if bv0 <= bv <= bv1:
            t = (bv - bv0) / (bv1 - bv0)
            return (
                int(round(c0[0] + t * (c1[0] - c0[0]))),
                int(round(c0[1] + t * (c1[1] - c0[1]))),
                int(round(c0[2] + t * (c1[2] - c0[2]))),
            )
    return _BV_COLOR_ANCHORS[-1][1]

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
FULL_SKY_RA_END = 24.0 - float(ONE_TWELFTH)
LABEL_SEARCH_ANGLE_STEP = 5
LABEL_HALO_WIDTH = 2
GRID_ALPHA_BY_PROJECTION = {
    "stereo": 0.7,
    "polar": 0.62,
    "gnomonic": 0.5,
}
FULL_SKY_PROJECTION_TYPES = {"aitoff", "mollweide", "mercator"}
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
# Legend layout constants
# ---------------------------------------------------------------------------
LEGEND_MARGIN = 20           # px gap from canvas edge
LEGEND_PADDING = 10          # inner padding inside legend box
LEGEND_SYMBOL_AREA = 24      # px width reserved for the symbol column
LEGEND_TEXT_GAP = 6          # gap between symbol column and text
LEGEND_ROW_HEIGHT = 20       # px height per legend row
LEGEND_SECTION_GAP = 8       # extra vertical space before each section header
LEGEND_STAR_BRIGHT_R = 6     # star symbol radii (px)
LEGEND_STAR_MEDIUM_R = 4
LEGEND_STAR_FAINT_R = 2
LEGEND_DSO_R = 7             # half-size for DSO symbols (px)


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

    Uses the catalog major/minor axes when available; falls back to a
    magnitude-scaled default so brighter objects appear larger even when
    angular-size data is absent.
    """
    if row.ngc_major > 0:
        half_major = max(row.ngc_major * ppm / 2.0, NGC_MIN_RADIUS_PX) * scale_r
        minor = row.ngc_minor if row.ngc_minor > 0 else row.ngc_major * 0.5
        half_minor = max(minor * ppm / 2.0, NGC_MIN_RADIUS_PX * 0.5) * scale_r
    else:
        # Scale symbol by magnitude: brighter (lower mag) → larger icon.
        # mag 6 → radius ~12 px, mag 14 → radius ~5 px, clamp to [5, 14].
        mag = row.mag if row.mag < 90 else 12.0
        base_r = max(5.0, min(14.0, 5.0 + (14.0 - mag) * (9.0 / 8.0)))
        half_major = base_r * scale_r
        half_minor = max(3.0, half_major * 0.5)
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


def _crosses_full_sky_seam(args, point_a: dict[str, float], point_b: dict[str, float]) -> bool:
    """Return True if a segment likely crosses the full-sky wrap seam."""
    if args.type not in FULL_SKY_PROJECTION_TYPES:
        return False
    canvas_w = args.width * args.factor
    canvas_h = args.height * args.factor
    dx = abs(point_b["x"] - point_a["x"])
    dy = abs(point_b["y"] - point_a["y"])
    # Adjacent samples along grid/ecliptic/borders should be short segments.
    # Large jumps indicate wrap-around across the projection seam.
    return dx > (0.2 * canvas_w) or dy > (0.2 * canvas_h)


def _draw_projected_segment(chart, args, point_a, point_b, *, fill, width: int | None = None):
    """Draw a projected line segment unless it spans the full-sky seam."""
    if _crosses_full_sky_seam(args, point_a, point_b):
        return
    if width is None:
        chart.line([(point_a["x"], point_a["y"]), (point_b["x"], point_b["y"])], fill=fill)
    else:
        chart.line(
            [(point_a["x"], point_a["y"]), (point_b["x"], point_b["y"])],
            fill=fill,
            width=width,
        )


def _is_large_stereo_jump(args, point_a: dict[str, float], point_b: dict[str, float]) -> bool:
    """Return True for large projected jumps that indicate stereo discontinuity."""
    if args.type != "stereo":
        return False
    canvas_w = args.width * args.factor
    canvas_h = args.height * args.factor
    dx = point_b["x"] - point_a["x"]
    dy = point_b["y"] - point_a["y"]
    return math.hypot(dx, dy) > (0.22 * math.hypot(canvas_w, canvas_h))


# ---------------------------------------------------------------------------
# Label placement grid
# ---------------------------------------------------------------------------

class LabelGrid:
    """Tracks occupied bounding boxes for collision-free label placement.

    All coordinates are in canvas pixels.  Pre-register star circles and NGC
    symbols so that labels automatically avoid drawn objects.

    Uses a spatial cell hash so is_free() queries only the cells the test box
    overlaps rather than scanning the entire box list.  For a dense A1 stereo
    chart (~113k star circles) this reduces the per-check cost from O(113k) to
    O(~7–30), giving a ~4,000–15,000× speedup on the collision test.
    """

    _CELL_SIZE = 64  # pixels per grid cell

    def __init__(self) -> None:
        self._cells: dict[tuple[int, int], list[tuple[float, float, float, float]]] = {}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _cell_range(
        self, x0: float, y0: float, x1: float, y1: float
    ):
        """Yield all (col, row) cell keys that overlap the given AABB."""
        cs = self._CELL_SIZE
        col0 = int(x0 // cs)
        col1 = int(x1 // cs)
        row0 = int(y0 // cs)
        row1 = int(y1 // cs)
        for col in range(col0, col1 + 1):
            for row in range(row0, row1 + 1):
                yield col, row

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def reserve(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """Reserve a rectangular region (e.g. a star circle or NGC symbol)."""
        bx0, by0 = min(x0, x1), min(y0, y1)
        bx1, by1 = max(x0, x1), max(y0, y1)
        box = (bx0, by0, bx1, by1)
        for cell in self._cell_range(bx0, by0, bx1, by1):
            self._cells.setdefault(cell, []).append(box)

    def is_free(self, x0: float, y0: float, x1: float, y1: float) -> bool:
        """Return True if the box does NOT overlap any reserved/placed region."""
        bx0, by0 = min(x0, x1), min(y0, y1)
        bx1, by1 = max(x0, x1), max(y0, y1)
        for cell in self._cell_range(bx0, by0, bx1, by1):
            for rx0, ry0, rx1, ry1 in self._cells.get(cell, ()):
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

    draw_ecliptic(chart, args, theme, runtime)

    if getattr(args, "galactic_equator", False):
        console("plotting galactic equator...")
        draw_galactic_equator(chart, args, theme)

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

    if getattr(args, "fov_circle", 0.0) and args.fov_circle > 0:
        draw_fov_circle(chart, args, theme)
    elif args.type == "gnomonic":
        # Auto-draw a subtle boundary ring showing the full gnomonic FOV.
        _draw_gnomonic_fov_ring(chart, args, theme)

    if getattr(args, "scale_bar", True):
        draw_scale_bar(chart, image, args, runtime, theme)

    if getattr(args, "legend", True):
        console("drawing legend...")
        draw_legend(chart, image, args, runtime, theme)

    console("finished drawing.")
    return image


def _parse_ngc_type_filter(raw: str) -> set[str]:
    """Parse a comma-separated --ngc-types string into a set of class tokens.

    Returns an empty set when no filter is specified (meaning: allow all).
    Aliases are normalised to the tokens produced by _classify_ngc_type.
    """
    if not raw:
        return set()
    aliases = {
        "galaxy": "GALAXY", "galaxies": "GALAXY", "gx": "GALAXY",
        "open_cluster": "OPEN_CLUSTER", "oc": "OPEN_CLUSTER", "ocl": "OPEN_CLUSTER",
        "globular": "GLOBULAR", "gc": "GLOBULAR", "gcl": "GLOBULAR",
        "planetary_nebula": "PLANETARY_NEBULA", "pn": "PLANETARY_NEBULA",
        "nebula": "NEBULA", "bn": "NEBULA", "en": "NEBULA", "rn": "NEBULA",
        "star_group": "STAR_GROUP", "asterism": "STAR_GROUP",
    }
    allowed: set[str] = set()
    for tok in raw.split(","):
        key = tok.strip().lower().replace("-", "_").replace(" ", "_")
        if not key:
            continue
        allowed.add(aliases.get(key, key.upper()))
    return allowed


def _messier_highlight_color(ink_color):
    """Derive a faint tint from the theme ink color for Messier highlight fill."""
    r, g, b = ink_color[:3]
    # Pull the tint toward warm yellow and keep alpha low.
    tint_r = min(255, int(r * 0.25 + 255 * 0.35))
    tint_g = min(255, int(g * 0.25 + 210 * 0.35))
    tint_b = min(255, int(b * 0.25 + 100 * 0.35))
    return (tint_r, tint_g, tint_b, 55)


def draw_ngc(chart, ngc, args, runtime, theme):
    ppm = pixels_per_arcmin(args.projection_context)
    type_filter = _parse_ngc_type_filter(getattr(args, "ngc_types", "") or "")
    highlight = getattr(args, "highlight_messier", False)
    highlight_color = _messier_highlight_color(theme.ink) if highlight else None
    count = 0
    drawn = 0
    for row in ngc:
        if row.mag <= args.ngc_max or row.name.startswith("M"):
            ngc_class = _classify_ngc_type(row.ngc_type)
            if type_filter and ngc_class not in type_filter:
                count += 1
                progress(runtime, count, len(ngc))
                continue
            drawn += 1
            cx = row.point.x
            cy = row.point.y
            half_major, half_minor = _ngc_half_sizes(row, ppm, args.scaleR)
            if highlight and row.name.startswith("M"):
                # Soft tinted fill behind the symbol
                fill_r = max(half_major, half_minor) + 2
                chart.ellipse(
                    (cx - fill_r, cy - fill_r, cx + fill_r, cy + fill_r),
                    fill=highlight_color,
                )
            _draw_ngc_symbol(chart, row, cx, cy, half_major, half_minor, theme.ink, ngc_class)
        count += 1
        progress(runtime, count, len(ngc))
    console(f"drew {drawn} ngc objects")


def draw_stars(chart, data, args, runtime, theme):
    show_variables = getattr(args, "show_variables", False)
    star_colors = getattr(args, "star_colors", False)
    show_pm_trails = getattr(args, "show_pm_trails", False)
    transparent_theme = bool(len(theme.background) >= 4 and theme.background[3] == 0)

    def darker_outline(fill_color):
        if len(fill_color) >= 4:
            red, green, blue, alpha = fill_color[:4]
        else:
            red, green, blue = fill_color[:3]
            alpha = 255
        return (
            max(0, min(255, int(round(red * 0.5)))),
            max(0, min(255, int(round(green * 0.5)))),
            max(0, min(255, int(round(blue * 0.5)))),
            int(alpha),
        )

    count = 0
    for row in data:
        point = row.point
        radius = calc_rad(row.mag)
        scaled_r = radius * args.scaleR

        x0 = point.x - scaled_r
        y0 = point.y - scaled_r
        x1 = point.x + scaled_r
        y1 = point.y + scaled_r
        fill = theme.ink
        if star_colors and not math.isnan(row.bv):
            fill = bv_to_rgb(row.bv)
        star_outline = darker_outline(fill) if transparent_theme else theme.outline
        chart.ellipse((x0, y0, x1, y1), fill=fill, outline=star_outline)

        if is_multiple_star(row.prox) and radius >= 2:
            center_y = y0 + ((y1 - y0) / 2)
            chart.line((x0 - 1, center_y, x1 + 1, center_y), fill=theme.ink)

        # Catalog double-star indicator: twin disk drawn alongside the primary
        # so the symbol clearly reads as a pair.
        if row.is_catalog_double:
            sec_r = max(1.0, scaled_r - DOUBLE_TWIN_RADIUS_DELTA)
            sx = point.x + scaled_r + DOUBLE_TWIN_OFFSET + sec_r
            chart.ellipse(
                (sx - sec_r, point.y - sec_r, sx + sec_r, point.y + sec_r),
                fill=fill,
                outline=star_outline,
            )

        # Variable-star indicator: open ring around the star disk.
        if show_variables and row.is_catalog_variable:
            ring_r = scaled_r + VARIABLE_RING_OFFSET
            chart.ellipse(
                (
                    point.x - ring_r,
                    point.y - ring_r,
                    point.x + ring_r,
                    point.y + ring_r,
                ),
                outline=theme.ink,
                width=VARIABLE_RING_WIDTH,
            )

        # Proper-motion trail: line from catalog-epoch position to current epoch.
        if show_pm_trails and (abs(row.pm_ra) + abs(row.pm_dec)) >= PM_TRAIL_MIN_MAS_PER_YR:
            delta_years = args.epoch - CATALOG_EPOCH_J1991_25
            if delta_years != 0:
                # Approximate trail vector from pm in mas/yr converted to pixels.
                # pm_ra is the full motion (not cos-corrected) so 1 mas in RA ≈ screen dx.
                ppm_val = pixels_per_arcmin(args.projection_context)
                if ppm_val > 0:
                    px_per_mas = ppm_val / 60000.0
                    dx = row.pm_ra * delta_years * px_per_mas
                    dy = -row.pm_dec * delta_years * px_per_mas  # screen y inverts dec
                    trail_x = point.x - dx
                    trail_y = point.y - dy
                    chart.line(
                        [(trail_x, trail_y), (point.x, point.y)],
                        fill=theme.ink,
                        width=1,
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
        x_right = row.point.x + r
        if row.is_catalog_double:
            sec_r = max(1.0, r - DOUBLE_TWIN_RADIUS_DELTA)
            x_right = row.point.x + r + DOUBLE_TWIN_OFFSET + 2 * sec_r
        grid.reserve(row.point.x - r, row.point.y - r, x_right, row.point.y + r)

    # NGC symbols
    for row in ngc:
        if row.mag <= args.ngc_max or row.name.startswith("M"):
            hm, hn = _ngc_half_sizes(row, ppm, args.scaleR)
            grid.reserve(
                row.point.x - hm, row.point.y - hn,
                row.point.x + hm, row.point.y + hn,
            )

    # --- Star labels (placed first — higher priority) ----------------------
    # Suppress duplicate labels for nearby stars sharing the same Bayer/Flamsteed
    # name (multi-component systems like the Trapezium where every component is
    # catalogued as "θ¹ Ori"). Iterate brightest-first so the brightest member
    # keeps the label and dimmer siblings within DUPLICATE_LABEL_RADIUS_PX are
    # silently skipped.
    DUPLICATE_LABEL_RADIUS_PX = 40.0
    placed_label_positions: dict[str, list[tuple[float, float]]] = {}

    labelable = [
        row for row in data
        if row.name and args.labels and row.mag <= args.labelLimit
    ]
    labelable.sort(key=lambda r: r.mag)

    count = 0
    console("writing star labels...")
    for row in labelable:
        previous = placed_label_positions.get(row.name)
        if previous:
            duplicate = False
            for px, py in previous:
                dx = row.point.x - px
                dy = row.point.y - py
                if dx * dx + dy * dy < DUPLICATE_LABEL_RADIUS_PX * DUPLICATE_LABEL_RADIUS_PX:
                    duplicate = True
                    break
            if duplicate:
                count += 1
                progress(runtime, count, len(labelable))
                continue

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
            placed_label_positions.setdefault(row.name, []).append(
                (row.point.x, row.point.y)
            )
        count += 1
        progress(runtime, count, len(labelable))

    # --- NGC labels --------------------------------------------------------
    console("writing ngc labels...")
    ngc_label_limit = args.ngc_max
    if getattr(args, "ngc_label_limit", None) is not None:
        ngc_label_limit = float(args.ngc_label_limit)
    show_common = getattr(args, "common_names", False)
    # Place brightest objects first so important labels win on dense charts.
    ngc_sorted = sorted(ngc, key=lambda r: r.mag)
    ngc_rmax = min(args.rmax, 30)  # NGC labels don't need to search as far as star names
    count = 0
    for row in ngc_sorted:
        if row.mag <= ngc_label_limit or row.name.startswith("M"):
            if row.name:
                label_text = row.name
                if show_common:
                    common = lookup_common_name(row.name)
                    if common:
                        label_text = f"{row.name} {common}"
                hm, _ = _ngc_half_sizes(row, ppm, args.scaleR)
                point = find_free(
                    row.point,
                    label_text,
                    row.font,
                    image,
                    hm,
                    "",
                    ngc_rmax,
                    theme.label,
                    grid=grid,
                )
                if point:
                    metrics = get_text_size(row.font, label_text)
                    lx, ly = point["x"], point["y"]
                    grid.place(lx, ly, lx + metrics[0], ly + metrics[1])
                    draw_text_with_halo(
                        chart,
                        (lx, ly),
                        label_text,
                        row.font,
                        theme.ngc_label,
                    )
        count += 1
        progress(runtime, count, len(ngc_sorted))


def _ecliptic_lon_to_date_label(lon_deg: float) -> str:
    """Return a 'Mon D' string for the approximate date the Sun is at *lon_deg* ecliptic longitude."""
    ref = datetime.date(2000, 3, 20)  # vernal equinox ≈ λ = 0°
    days = round(lon_deg * 365.25 / 360.0)
    d = ref + datetime.timedelta(days=days)
    return d.strftime("%b") + " " + str(d.day)


def _ecliptic_lon_to_equatorial(lon_deg: float) -> tuple[float, float]:
    """Convert ecliptic longitude (lat=0) to (ra_hours, dec_deg)."""
    eps = math.radians(23.43929)
    lon = math.radians(lon_deg)
    sin_lon = math.sin(lon)
    cos_lon = math.cos(lon)
    dec = math.asin(math.sin(eps) * sin_lon)
    ra = math.atan2(math.cos(eps) * sin_lon, cos_lon)
    if ra < 0:
        ra += 2 * math.pi
    return (math.degrees(ra) / 15.0, math.degrees(dec))


def draw_ecliptic(chart, args, theme, runtime=None):
    previous = None

    # Include 0° and 360° so the 359°->0° segment is drawn cleanly.
    for step in range(0, 721):
        degree = step / 2.0
        ra, dec = _ecliptic_lon_to_equatorial(degree)
        point = get_epoch_coords(ra, dec, args)
        if not point:
            previous = None
            continue

        # Draw marker dots only at full-degree intervals.
        if step % 2 == 0:
            x0 = point["x"] - ECLIPTIC_MARKER_RADIUS * args.scaleR
            y0 = point["y"] - ECLIPTIC_MARKER_RADIUS * args.scaleR
            x1 = point["x"] + ECLIPTIC_MARKER_RADIUS * args.scaleR
            y1 = point["y"] + ECLIPTIC_MARKER_RADIUS * args.scaleR
            chart.ellipse((x0, y0, x1, y1), fill=theme.ecliptic)
            
            # Draw line to previous dot.
            if previous and args.type not in FULL_SKY_PROJECTION_TYPES:
                if _is_large_stereo_jump(args, previous, point):
                    previous = None
                else:
                    _draw_projected_segment(
                        chart,
                        args,
                        previous,
                        point,
                        fill=theme.ecliptic,
                        width=args.ecliptic_line_width,
                    )
            
            previous = point

    date_interval = getattr(args, "ecliptic_date_interval", 0)
    if date_interval > 0 and runtime is not None:
        font = runtime.fonts.arial_small
        label_offset = max(10, int(14 * args.scaleR))
        marker_r = ECLIPTIC_MARKER_RADIUS * args.scaleR * 2.5
        for lon in range(0, 360, date_interval):
            ra, dec = _ecliptic_lon_to_equatorial(float(lon))
            point = get_epoch_coords(ra, dec, args)
            if not point:
                continue
            # Larger marker dot at the date position.
            chart.ellipse(
                (
                    point["x"] - marker_r,
                    point["y"] - marker_r,
                    point["x"] + marker_r,
                    point["y"] + marker_r,
                ),
                fill=theme.ecliptic,
            )
            # Estimate tangent direction from the next degree along the ecliptic.
            next_ra, next_dec = _ecliptic_lon_to_equatorial(float(lon) + 1.0)
            next_point = get_epoch_coords(next_ra, next_dec, args)
            if next_point:
                dx = next_point["x"] - point["x"]
                dy = next_point["y"] - point["y"]
                length = math.hypot(dx, dy)
                # Perpendicular (CCW rotation): (-dy, dx)
                perp_x = (-dy / length) if length > 0 else 0.0
                perp_y = (dx / length) if length > 0 else -1.0
            else:
                perp_x, perp_y = 0.0, -1.0
            label = _ecliptic_lon_to_date_label(float(lon))
            lw, lh = get_text_size(font, label)
            lx = point["x"] + perp_x * label_offset - lw / 2
            ly = point["y"] + perp_y * label_offset - lh / 2
            draw_text_with_halo(chart, (lx, ly), label, font, theme.ecliptic)


# Galactic north pole in J2000 equatorial coordinates (IAU 1958 / ICRS).
_GAL_POLE_RA_DEG = 192.85948
_GAL_POLE_DEC_DEG = 27.12825


def _galactic_equator_point(longitude_deg: float) -> tuple[float, float]:
    """Convert a galactic longitude (b=0) to equatorial (ra_hours, dec_deg)."""
    # Equatorial unit vector of the galactic pole.
    pra = math.radians(_GAL_POLE_RA_DEG)
    pdec = math.radians(_GAL_POLE_DEC_DEG)
    pole = (
        math.cos(pdec) * math.cos(pra),
        math.cos(pdec) * math.sin(pra),
        math.sin(pdec),
    )
    # Direction along the galactic equator at l=0 (towards galactic centre,
    # ICRS RA=266.4051 deg, Dec=-28.9362 deg).
    gc_ra = math.radians(266.4051)
    gc_dec = math.radians(-28.9362)
    gc = (
        math.cos(gc_dec) * math.cos(gc_ra),
        math.cos(gc_dec) * math.sin(gc_ra),
        math.sin(gc_dec),
    )
    # Third basis vector = pole x gc (towards l = +90 in galactic).
    cross = (
        pole[1] * gc[2] - pole[2] * gc[1],
        pole[2] * gc[0] - pole[0] * gc[2],
        pole[0] * gc[1] - pole[1] * gc[0],
    )
    long_rad = math.radians(longitude_deg)
    cos_l = math.cos(long_rad)
    sin_l = math.sin(long_rad)
    v = (
        cos_l * gc[0] + sin_l * cross[0],
        cos_l * gc[1] + sin_l * cross[1],
        cos_l * gc[2] + sin_l * cross[2],
    )
    dec = math.asin(v[2])
    ra = math.atan2(v[1], v[0])
    if ra < 0:
        ra += 2 * math.pi
    return math.degrees(ra) / 15.0, math.degrees(dec)


def draw_galactic_equator(chart, args, theme):
    """Draw the galactic equator as a great-circle dashed line."""
    previous = None
    color = with_alpha(theme.coordinates, 0.7)
    width = max(args.ecliptic_line_width, 2)
    for step in range(0, 720):
        # 0.5-degree steps so the line stays smooth at high zoom.
        longitude = step / 2.0
        ra_hours, dec_deg = _galactic_equator_point(longitude)
        point = get_epoch_coords(ra_hours, dec_deg, args)
        if not point:
            previous = None
            continue
        # Dash pattern: draw segment on every other 2-degree block.
        on = (step % 4) >= 2
        if previous and on:
            _draw_projected_segment(
                chart,
                args,
                previous,
                point,
                fill=color,
                width=width,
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
    previous_row = None
    count = len(boundaries)
    # Dashed borders: accumulate distance along each constellation boundary and
    # alternate between drawing and skipping every BORDER_DASH_PX pixels.
    BORDER_DASH_PX = 14
    dist_acc = 0.0
    for index, row in enumerate(boundaries, start=1):
        coords = get_epoch_coords(row["ra"], row["dec"], args)
        should_connect = False
        if coords and previous and previous_row and row["con"] == current:
            # Boundary tables can contain disjoint fragments with the same
            # constellation id; avoid bridging large coordinate jumps.
            ra_delta = abs(float(row["ra"]) - float(previous_row["ra"]))
            ra_delta = min(ra_delta, 24.0 - ra_delta)
            dec_delta = abs(float(row["dec"]) - float(previous_row["dec"]))
            should_connect = ra_delta <= 0.8 and dec_delta <= 6.0
        if should_connect:
            dx = coords["x"] - previous["x"]
            dy = coords["y"] - previous["y"]
            seg_len = math.hypot(dx, dy)
            if seg_len > 0:
                # Determine which part of the dash cycle this segment falls in.
                on = (int(dist_acc / BORDER_DASH_PX) % 2) == 0
                if on:
                    _draw_projected_segment(
                        chart,
                        args,
                        previous,
                        coords,
                        fill=border_color,
                        width=args.con_line_width,
                    )
                dist_acc += seg_len
        else:
            dist_acc = 0.0
        if row["con"] != current:
            dist_acc = 0.0
        current = row["con"]
        previous = coords
        previous_row = row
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
            if end is not None and not _is_large_stereo_jump(args, start, end):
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
            text = name["name"]
            w, h = get_text_size(runtime.fonts.con_font, text)
            # Centre the label on the coordinate rather than anchoring top-left.
            x = coords["x"] - w // 2
            y = coords["y"] - h // 2
            draw_text_with_halo(chart, (x, y), text, runtime.fonts.con_font, theme.con_label)
        count += 1
        progress(runtime, count, len(names))


def _farthest_point_from_center(center: dict[str, float], *points):
    """Return the point with greatest distance from center, ignoring None."""
    best = None
    best_d2 = -1.0
    cx = center["x"]
    cy = center["y"]
    for p in points:
        if not p:
            continue
        dx = p["x"] - cx
        dy = p["y"] - cy
        d2 = dx * dx + dy * dy
        if d2 > best_d2:
            best = p
            best_d2 = d2
    return best


def _place_label_centered_outside_tick(
    center: dict[str, float],
    tick_outer: dict[str, float],
    text_w: float,
    text_h: float,
    gap_px: float,
) -> tuple[float, float]:
    """Place text so its center is outside tick_outer by gap_px.

    The center offset includes projected half-extents of the text box along the
    radial direction, so the nearest glyph edge clears the tick endpoint.
    """
    cx = center["x"]
    cy = center["y"]
    tx = tick_outer["x"]
    ty = tick_outer["y"]
    dx = tx - cx
    dy = ty - cy
    dist = max(1.0, math.hypot(dx, dy))
    ux = dx / dist
    uy = dy / dist
    radial_half = (abs(ux) * (text_w / 2.0)) + (abs(uy) * (text_h / 2.0))
    center_offset = radial_half + gap_px
    label_cx = tx + ux * center_offset
    label_cy = ty + uy * center_offset
    return (label_cx - (text_w / 2.0), label_cy - (text_h / 2.0))


def _place_label_centered_inside_tick(
    center: dict[str, float],
    tick_outer: dict[str, float],
    text_w: float,
    text_h: float,
    gap_px: float,
) -> tuple[float, float]:
    """Place text so its center is inside tick_outer by gap_px."""
    cx = center["x"]
    cy = center["y"]
    tx = tick_outer["x"]
    ty = tick_outer["y"]
    dx = tx - cx
    dy = ty - cy
    dist = max(1.0, math.hypot(dx, dy))
    ux = dx / dist
    uy = dy / dist
    radial_half = (abs(ux) * (text_w / 2.0)) + (abs(uy) * (text_h / 2.0))
    center_offset = radial_half + gap_px
    label_cx = tx - ux * center_offset
    label_cy = ty - uy * center_offset
    return (label_cx - (text_w / 2.0), label_cy - (text_h / 2.0))


def _place_label_left_of_point(point: dict[str, float], text_w: float, text_h: float, gap_px: float):
    return (point["x"] - text_w - gap_px, point["y"] - (text_h / 2.0))


def _place_label_right_of_point(point: dict[str, float], text_w: float, text_h: float, gap_px: float):
    return (point["x"] + gap_px, point["y"] - (text_h / 2.0))


def _place_label_above_point(point: dict[str, float], text_w: float, text_h: float, gap_px: float):
    return (point["x"] - (text_w / 2.0), point["y"] - text_h - gap_px)


def _place_label_below_point(point: dict[str, float], text_w: float, text_h: float, gap_px: float):
    return (point["x"] - (text_w / 2.0), point["y"] + gap_px)


def _place_label_along_direction(
    point: dict[str, float],
    direction: tuple[float, float],
    text_w: float,
    text_h: float,
    gap_px: float,
) -> tuple[float, float]:
    ux, uy = direction
    norm = math.hypot(ux, uy)
    if norm <= 1e-9:
        ux, uy = (1.0, 0.0)
    else:
        ux, uy = (ux / norm, uy / norm)
    projected_half = (abs(ux) * (text_w / 2.0)) + (abs(uy) * (text_h / 2.0))
    center_offset = projected_half + gap_px
    label_cx = point["x"] + ux * center_offset
    label_cy = point["y"] + uy * center_offset
    return (label_cx - (text_w / 2.0), label_cy - (text_h / 2.0))


def _measure_tick_half_length(args, tick_a, tick_b) -> float:
    if tick_a is None or tick_b is None:
        return 0.0
    if _crosses_full_sky_seam(args, tick_a, tick_b):
        return 0.0
    return 0.5 * math.hypot(tick_b["x"] - tick_a["x"], tick_b["y"] - tick_a["y"])


def _safe_neighbor_point(args, endpoint: dict[str, float], candidate):
    if candidate is None:
        return None
    if _crosses_full_sky_seam(args, endpoint, candidate):
        return None
    return candidate


def _local_outward_tangent_direction(
    args,
    endpoint: dict[str, float],
    prev_point,
    next_point,
) -> tuple[float, float]:
    """Like _outward_tangent_direction, but drops seam-wrapped neighbors first."""
    prev_safe = _safe_neighbor_point(args, endpoint, prev_point)
    next_safe = _safe_neighbor_point(args, endpoint, next_point)
    return _outward_tangent_direction(args, endpoint, prev_safe, next_safe)


def _find_local_neighbor(
    args,
    endpoint: dict[str, float],
    ra: float,
    dec: float,
    *,
    delta_ra: float,
    delta_dec: float,
    max_steps: int,
    max_dist_px: float | None = None,
):
    """Find the nearest projected neighbor that stays on the local branch.

    This is used near full-sky seams/cusps where immediate +/- samples can
    wrap and be rejected by seam checks.
    """
    for step in range(1, max_steps + 1):
        candidate = get_coords(
            ra + delta_ra * step,
            dec + delta_dec * step,
            args.projection_context,
        )
        safe = _safe_neighbor_point(args, endpoint, candidate)
        if safe is not None:
            if max_dist_px is not None:
                dist = math.hypot(safe["x"] - endpoint["x"], safe["y"] - endpoint["y"])
                if dist > max_dist_px:
                    continue
            return safe
    return None


def _local_tangent_neighbors_for_decl_line(
    args,
    endpoint: dict[str, float],
    ra: float,
    dec: float,
) -> tuple[dict[str, float] | None, dict[str, float] | None]:
    step_ra = float(ONE_TWELFTH)
    prev_point = _find_local_neighbor(
        args,
        endpoint,
        ra,
        dec,
        delta_ra=-step_ra,
        delta_dec=0.0,
        max_steps=24,
        max_dist_px=120.0,
    )
    next_point = _find_local_neighbor(
        args,
        endpoint,
        ra,
        dec,
        delta_ra=step_ra,
        delta_dec=0.0,
        max_steps=24,
        max_dist_px=120.0,
    )
    return prev_point, next_point


def _local_tangent_neighbors_for_ra_line(
    args,
    endpoint: dict[str, float],
    ra: float,
    dec: float,
) -> tuple[dict[str, float] | None, dict[str, float] | None]:
    prev_point = _find_local_neighbor(
        args,
        endpoint,
        ra,
        dec,
        delta_ra=0.0,
        delta_dec=-1.0,
        max_steps=15,
        max_dist_px=120.0,
    )
    next_point = _find_local_neighbor(
        args,
        endpoint,
        ra,
        dec,
        delta_ra=0.0,
        delta_dec=1.0,
        max_steps=15,
        max_dist_px=120.0,
    )
    return prev_point, next_point


def _local_tick_half_length(args, center: dict[str, float], tick_a, tick_b) -> float:
    """Measure half tick length from local (non-seam) endpoints around center."""
    a_safe = _safe_neighbor_point(args, center, tick_a)
    b_safe = _safe_neighbor_point(args, center, tick_b)
    if a_safe is not None and b_safe is not None:
        tick_half = _measure_tick_half_length(args, a_safe, b_safe)
    elif a_safe is not None:
        tick_half = math.hypot(a_safe["x"] - center["x"], a_safe["y"] - center["y"])
    elif b_safe is not None:
        tick_half = math.hypot(b_safe["x"] - center["x"], b_safe["y"] - center["y"])
    else:
        tick_half = 0.0
    # Near the Aitoff side cusps, tiny RA deltas can project to very large
    # distances due to wrap/curvature. Cap label tick offset to keep anchors
    # local to the border and prevent ±80° outliers on the right edge.
    return min(tick_half, 24.0)


def _outward_tangent_direction(
    args,
    endpoint: dict[str, float],
    prev_point: dict[str, float] | None,
    next_point: dict[str, float] | None,
) -> tuple[float, float]:
    if prev_point is not None and next_point is not None:
        # If one neighbor is much farther than the other (common near
        # full-sky cusps), prefer the closer one-sided tangent to avoid
        # cross-lobe secants flattening the direction.
        prev_dx = endpoint["x"] - prev_point["x"]
        prev_dy = endpoint["y"] - prev_point["y"]
        next_dx = next_point["x"] - endpoint["x"]
        next_dy = next_point["y"] - endpoint["y"]
        prev_len = math.hypot(prev_dx, prev_dy)
        next_len = math.hypot(next_dx, next_dy)
        if prev_len > 0 and next_len > 0 and max(prev_len, next_len) > (4.0 * min(prev_len, next_len)):
            if prev_len < next_len:
                tx = prev_dx
                ty = prev_dy
            else:
                tx = next_dx
                ty = next_dy
        else:
            tx = next_point["x"] - prev_point["x"]
            ty = next_point["y"] - prev_point["y"]
    elif prev_point is not None:
        tx = endpoint["x"] - prev_point["x"]
        ty = endpoint["y"] - prev_point["y"]
    elif next_point is not None:
        tx = next_point["x"] - endpoint["x"]
        ty = next_point["y"] - endpoint["y"]
    else:
        tx = 0.0
        ty = 0.0

    canvas_cx = (args.width * args.factor) / 2.0
    canvas_cy = (args.height * args.factor) / 2.0
    ox = endpoint["x"] - canvas_cx
    oy = endpoint["y"] - canvas_cy

    tangent_norm = math.hypot(tx, ty)
    outward_norm = math.hypot(ox, oy)
    if tangent_norm <= 1e-9:
        if outward_norm <= 1e-9:
            return (1.0, 0.0)
        return (ox / outward_norm, oy / outward_norm)

    if outward_norm > 1e-9 and ((tx * ox) + (ty * oy)) < 0.0:
        tx = -tx
        ty = -ty

    return (tx / tangent_norm, ty / tangent_norm)


def _clamp_label_to_canvas(
    args,
    x: float,
    y: float,
    text_w: float,
    text_h: float,
    padding: float = 2.0,
) -> tuple[float, float]:
    canvas_w = math.trunc(args.width * args.factor)
    canvas_h = math.trunc(args.height * args.factor)
    min_x = padding
    min_y = padding
    max_x = max(min_x, canvas_w - text_w - padding)
    max_y = max(min_y, canvas_h - text_h - padding)
    return (min(max(x, min_x), max_x), min(max(y, min_y), max_y))


def draw_declination_lines(chart, args, runtime, theme):
    grid_color = with_alpha(theme.coordinates, GRID_ALPHA_BY_PROJECTION.get(args.type, 1.0))
    full_sky_border_labels = args.type in {"aitoff", "mollweide", "mercator"}
    circular_border_labels = args.type == "orthographic"
    aitoff_border_label_gap_px = 12
    orthographic_dec_label_gap_px = 12
    orthographic_ra_label_gap_px = 12
    orthographic_ra_label_top_padding_px = 6
    dec_label_step = DECLINATION_GRID_LABEL_STEP
    ra_label_tick_step = DECLINATION_GRID_LABEL_STEP
    start_dec = -90
    end_dec = 90
    step = DECLINATION_GRID_STEP
    tick_dec_step = 1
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
    elif args.type in {"aitoff", "mollweide", "mercator"}:
        # Full-sky projections: entire celestial sphere.
        start_dec = -80 if args.type != "mercator" else -70
        end_dec = 81 if args.type != "mercator" else 71
        start_ra = 0
        end_ra = 24.0 if args.type == "mercator" else FULL_SKY_RA_END
        dec_label_step = DECLINATION_GRID_STEP
        tick_dec_step = DECLINATION_GRID_STEP
    elif args.type in {"orthographic", "azeq"}:
        start_dec = -90
        end_dec = 91
        start_ra = 0
        end_ra = 24
        if args.type == "orthographic":
            dec_label_step = DECLINATION_GRID_STEP
    else:
        if args.dec == 90:
            start_dec = 50
            end_dec = 89
        elif args.dec == -90:
            start_dec = -80
            end_dec = -49
        start_ra = 0
        end_ra = 24

    count = max(1, math.ceil((end_dec - start_dec) / tick_dec_step))

    # Choose declination line(s) used for RA hour labels.
    if args.type == "stereo":
        # Stereo: show RA labels on both outer rings only.
        ra_label_decs = {start_dec, end_dec - 1}
    elif args.type == "gnomonic":
        ra_label_decs = {max(start_dec, min(end_dec - step, math.trunc(args.dec - 10)))}
    elif args.type == "polar":
        ra_label_decs = {57 if args.dec >= 0 else -57}
    elif args.type in {"aitoff", "mollweide", "mercator"}:
        ra_label_decs = set()
    elif args.type == "orthographic":
        ra_label_decs = {0}
    elif args.type == "azeq":
        ra_label_decs = {-60}
    else:
        ra_label_decs = {start_dec}

    stereo_label_center = None
    if args.type == "stereo":
        stereo_label_center = get_coords(args.ra, args.dec, args.projection_context)
    radial_label_center = None
    if args.type == "orthographic":
        radial_label_center = get_coords(args.ra, args.dec, args.projection_context)
    stereo_tick_clearance_px = 8

    for dec in range(start_dec, end_dec, step):
        first_point = None
        previous = None
        previous_ra = None
        leftmost = None
        leftmost_ra = None
        rightmost = None
        rightmost_ra = None
        tick_total = max(0, int(round((end_ra - start_ra) / float(ONE_TWELFTH))))
        for tick in range(tick_total + 1):
            ra = round(start_ra + tick * float(ONE_TWELFTH), 10)
            point = get_coords(ra, dec, args.projection_context)
            if first_point is None and point:
                first_point = point
            if point and (full_sky_border_labels or circular_border_labels):
                if leftmost is None or point["x"] < leftmost["x"]:
                    leftmost = point
                    leftmost_ra = float(ra)
                if rightmost is None or point["x"] > rightmost["x"]:
                    rightmost = point
                    rightmost_ra = float(ra)
            if point and previous:
                if args.type == "mercator" and previous_ra is not None:
                    # Mercator has one real wrap discontinuity at RA=12h.
                    # Skip only that segment and draw all other 5-minute joins.
                    crosses_wrap = previous_ra < 12.0 <= ra
                    if not crosses_wrap:
                        y_row = round((previous["y"] + point["y"]) / 2.0)
                        chart.line(
                            [(previous["x"], y_row), (point["x"], y_row)],
                            fill=grid_color,
                            width=args.tick_width,
                        )
                else:
                    _draw_projected_segment(
                        chart,
                        args,
                        previous,
                        point,
                        fill=grid_color,
                        width=args.tick_width,
                    )
            if tick % ra_label_tick_step == 0:
                hour = round(ra, 0)
                if hour < 0:
                    hour = 24 + hour
                if dec in ra_label_decs and point:
                    # Keep RA labels outside the ring they annotate.
                    if args.type == "stereo":
                        label_text = f"{int(hour)}h"
                        lw, lh = get_text_size(runtime.fonts.arial_small, label_text)
                        if stereo_label_center is not None:
                            # RA tick endpoints are along constant RA around this dec.
                            ctx = args.projection_context
                            tick_a = get_coords(
                                float(ra),
                                float(dec - RA_TICK_HALF_HEIGHT_DEGREES),
                                ctx,
                            )
                            tick_b = get_coords(
                                float(ra),
                                float(dec + RA_TICK_HALF_HEIGHT_DEGREES),
                                ctx,
                            )
                            tick_outer = _farthest_point_from_center(
                                stereo_label_center,
                                tick_a,
                                tick_b,
                                point,
                            )
                            # Center on tick's x; offset straight up or down.
                            # Use ink bounds (getbbox) so the visual gap equals
                            # stereo_tick_clearance_px on both top and bottom rings.
                            _bb = runtime.fonts.arial_small.getbbox(label_text)
                            lx = tick_outer["x"] - lw / 2
                            if tick_outer["y"] > stereo_label_center["y"]:
                                # Bottom ring: ink top should be clearance below tick.
                                lbl_y = tick_outer["y"] + stereo_tick_clearance_px - _bb[1]
                            else:
                                # Top ring: ink bottom should be clearance above tick.
                                lbl_y = tick_outer["y"] - stereo_tick_clearance_px - _bb[3]
                        else:
                            lx = point["x"] - (lw / 2)
                            lbl_y = point["y"] + 8 if dec == start_dec else point["y"] - 14
                    elif args.type == "orthographic":
                        label_text = f"{int(hour)}h"
                        lw, lh = get_text_size(runtime.fonts.arial_small, label_text)
                        if radial_label_center is not None:
                            lx, lbl_y = _place_label_centered_inside_tick(
                                radial_label_center,
                                point,
                                lw,
                                lh,
                                orthographic_ra_label_gap_px,
                            )
                            lbl_y += orthographic_ra_label_top_padding_px
                        else:
                            lx = point["x"] - (lw / 2)
                            lbl_y = point["y"] + orthographic_ra_label_top_padding_px
                    else:
                        label_text = f"{int(hour)}h"
                        lx = point["x"] + 4
                        lbl_y = point["y"] + 2
                    chart.text(
                        (lx, lbl_y),
                        label_text,
                        font=runtime.fonts.arial_small,
                        fill=grid_color,
                    )
            previous = point
            if point:
                previous_ra = ra

        # Explicitly close 24h -> 0h for Mercator declination polylines.
        if args.type == "mercator" and first_point and previous:
            y_row = round((previous["y"] + first_point["y"]) / 2.0)
            chart.line(
                [(previous["x"], y_row), (first_point["x"], y_row)],
                fill=grid_color,
                width=args.tick_width,
            )

        if (full_sky_border_labels or circular_border_labels) and dec % dec_label_step == 0:
            label_text = f"{dec}\u00b0"
            lw, lh = get_text_size(runtime.fonts.arial, label_text)
            if leftmost:
                if args.type == "aitoff" and leftmost_ra is not None:
                    prev_point, next_point = _local_tangent_neighbors_for_decl_line(
                        args,
                        leftmost,
                        leftmost_ra,
                        float(dec),
                    )
                    direction = _local_outward_tangent_direction(args, leftmost, prev_point, next_point)
                    tick_a = get_coords(
                        leftmost_ra - DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_b = get_coords(
                        leftmost_ra + DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_half = _local_tick_half_length(args, leftmost, tick_a, tick_b)
                    ax = leftmost["x"] + direction[0] * tick_half
                    ay = leftmost["y"] + direction[1] * tick_half
                    anchor = {"x": ax, "y": ay}
                    lx, ly = _place_label_along_direction(anchor, direction, lw, lh, aitoff_border_label_gap_px)
                elif args.type == "orthographic" and radial_label_center is not None and leftmost_ra is not None:
                    tick_a = get_coords(
                        leftmost_ra - DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_b = get_coords(
                        leftmost_ra + DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_outer = _farthest_point_from_center(
                        radial_label_center,
                        tick_a,
                        tick_b,
                        leftmost,
                    )
                    lx, ly = _place_label_centered_outside_tick(
                        radial_label_center,
                        tick_outer,
                        lw,
                        lh,
                        orthographic_dec_label_gap_px,
                    )
                elif args.type == "mercator":
                    # Keep left-side declination labels further from the chart edge.
                    mercator_left_gap_px = max(8.0, lw * 0.5)
                    lx, ly = _place_label_left_of_point(leftmost, lw, lh, mercator_left_gap_px)
                else:
                    lx, ly = _place_label_left_of_point(leftmost, lw, lh, 8)
                lx, ly = _clamp_label_to_canvas(args, lx, ly, lw, lh)
                draw_text_with_halo(chart, (lx, ly), label_text, runtime.fonts.arial, grid_color)
            if rightmost:
                if args.type == "aitoff" and rightmost_ra is not None:
                    prev_point, next_point = _local_tangent_neighbors_for_decl_line(
                        args,
                        rightmost,
                        rightmost_ra,
                        float(dec),
                    )
                    direction = _local_outward_tangent_direction(args, rightmost, prev_point, next_point)
                    tick_a = get_coords(
                        rightmost_ra - DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_b = get_coords(
                        rightmost_ra + DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_half = _local_tick_half_length(args, rightmost, tick_a, tick_b)
                    ax = rightmost["x"] + direction[0] * tick_half
                    ay = rightmost["y"] + direction[1] * tick_half
                    anchor = {"x": ax, "y": ay}
                    gap_px = aitoff_border_label_gap_px
                    # Top-right declination labels sit close to RA meridians;
                    # add extra clearance there.
                    if dec > 20:
                        gap_px += 8
                    lx, ly = _place_label_along_direction(anchor, direction, lw, lh, gap_px)
                elif args.type == "orthographic" and radial_label_center is not None and rightmost_ra is not None:
                    tick_a = get_coords(
                        rightmost_ra - DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_b = get_coords(
                        rightmost_ra + DECLINATION_TICK_HALF_WIDTH_HOURS,
                        float(dec),
                        args.projection_context,
                    )
                    tick_outer = _farthest_point_from_center(
                        radial_label_center,
                        tick_a,
                        tick_b,
                        rightmost,
                    )
                    lx, ly = _place_label_centered_outside_tick(
                        radial_label_center,
                        tick_outer,
                        lw,
                        lh,
                        orthographic_dec_label_gap_px,
                    )
                else:
                    lx, ly = _place_label_right_of_point(rightmost, lw, lh, 8)
                lx, ly = _clamp_label_to_canvas(args, lx, ly, lw, lh)
                draw_text_with_halo(chart, (lx, ly), label_text, runtime.fonts.arial, grid_color)

    completed = 0
    for dec in range(start_dec, end_dec, tick_dec_step):
        ra = start_ra
        while ra <= end_ra:
            ctx = args.projection_context
            point = get_coords(ra - DECLINATION_TICK_HALF_WIDTH_HOURS, dec, ctx)
            point2 = get_coords(ra + DECLINATION_TICK_HALF_WIDTH_HOURS, dec, ctx)
            if point and point2:
                _draw_projected_segment(
                    chart,
                    args,
                    point,
                    point2,
                    fill=grid_color,
                    width=args.tick_width,
                )
            ra += 1
        completed += 1
        progress(runtime, completed, count)


def draw_ra_lines(chart, args, runtime, theme):
    grid_color = with_alpha(theme.coordinates, GRID_ALPHA_BY_PROJECTION.get(args.type, 1.0))
    full_sky_border_labels = args.type in {"aitoff", "mollweide", "mercator"}
    aitoff_border_label_gap_px = 12
    full_sky_ra_label_step = 1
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
    elif args.type in {"aitoff", "mollweide", "mercator"}:
        start_ra = 0
        end_ra = 24
        start_dec = -80 if args.type != "mercator" else -70
        end_dec = 81 if args.type != "mercator" else 71
        if args.type == "aitoff":
            # Use a centre-relative 24h span so both anti-meridian edges
            # are sampled (delta_ra = +/-12h), preserving both outer RA lines.
            start_ra = args.ra - 12
            end_ra = args.ra + 12
        if args.type in {"aitoff", "mollweide"}:
            full_sky_ra_label_step = 3
    elif args.type in {"orthographic", "azeq"}:
        start_ra = 0
        end_ra = 24
        start_dec = -90
        end_dec = 91
    elif args.type == "polar":
        if args.dec == 90:
            start_dec = 50
            end_dec = 81
        elif args.dec == -90:
            start_dec = -80
            end_dec = -49

    tick_total = max(1, int(round((end_ra - start_ra) / ONE_TWELFTH)) + 1)
    # For stereo, only label dec values at the left and right boundary RA lines
    # so labels appear outside the grid, not scattered across the interior.
    stereo_left_ra = round(start_ra) if args.type == "stereo" else None
    stereo_right_ra = round(end_ra) if args.type == "stereo" else None
    stereo_label_center = None
    if args.type == "stereo":
        stereo_label_center = get_coords(args.ra, args.dec, args.projection_context)
    stereo_tick_clearance_px = 8
    ra = start_ra
    while ra <= end_ra:
        previous = None
        ra_int = round(ra)
        topmost = None
        topmost_dec = None
        bottommost = None
        bottommost_dec = None
        draw_dec_labels = (not full_sky_border_labels) and (
            args.type != "stereo" or ra_int in (stereo_left_ra, stereo_right_ra)
        )
        if args.type == "orthographic":
            # For circular hemispheric charts, declination labels live on the
            # left/right border only; keep interior meridian labels off.
            draw_dec_labels = False
        for dec in range(start_dec, end_dec):
            point = get_coords(float(ra), float(dec), args.projection_context)
            if point and full_sky_border_labels:
                if topmost is None or point["y"] < topmost["y"]:
                    topmost = point
                    topmost_dec = int(dec)
                if bottommost is None or point["y"] > bottommost["y"]:
                    bottommost = point
                    bottommost_dec = int(dec)
            if point and previous:
                _draw_projected_segment(
                    chart,
                    args,
                    previous,
                    point,
                    fill=grid_color,
                    width=args.tick_width,
                )
                if dec % label_step == 0 and draw_dec_labels:
                    label_text = f"{dec}\u00b0"
                    lw, lh = get_text_size(runtime.fonts.arial, label_text)
                    if args.type == "stereo":
                        if stereo_label_center is not None:
                            # DEC tick endpoints are along constant dec around this RA.
                            ctx = args.projection_context
                            tick_a = get_coords(
                                float(ra - DECLINATION_TICK_HALF_WIDTH_HOURS),
                                float(dec),
                                ctx,
                            )
                            tick_b = get_coords(
                                float(ra + DECLINATION_TICK_HALF_WIDTH_HOURS),
                                float(dec),
                                ctx,
                            )
                            tick_outer = _farthest_point_from_center(
                                stereo_label_center,
                                tick_a,
                                tick_b,
                                point,
                            )
                            # Center on tick's y using ink bounds so the label
                            # is visually centred on the tick endpoint.
                            _bb = runtime.fonts.arial.getbbox(label_text)
                            ly = tick_outer["y"] - (_bb[1] + _bb[3]) / 2
                            if tick_outer["x"] > stereo_label_center["x"]:
                                lx = tick_outer["x"] + stereo_tick_clearance_px
                            else:
                                lx = tick_outer["x"] - stereo_tick_clearance_px - lw
                        else:
                            # Fallback outside placement: left of left boundary, right of right.
                            if ra_int <= stereo_left_ra:
                                lx = point["x"] - lw - 6
                            else:
                                lx = point["x"] + 6
                            ly = point["y"] + 2
                    else:
                        canvas_mid = math.trunc(args.width * args.factor) // 2
                        lx = (point["x"] - lw - 6) if point["x"] > canvas_mid else (point["x"] + 6)
                        ly = point["y"] + 2
                    chart.text(
                        (lx, ly),
                        label_text,
                        font=runtime.fonts.arial,
                        fill=grid_color,
                    )
            previous = point

        if full_sky_border_labels and topmost and bottommost and (ra_int % full_sky_ra_label_step == 0):
            hour = int(round(ra)) % 24
            label_text = f"{hour}h"
            lw, lh = get_text_size(runtime.fonts.arial_small, label_text)
            if args.type == "aitoff" and topmost_dec is not None:
                prev_point, next_point = _local_tangent_neighbors_for_ra_line(
                    args,
                    topmost,
                    float(ra),
                    float(topmost_dec),
                )
                direction = _local_outward_tangent_direction(args, topmost, prev_point, next_point)
                tick_a = get_coords(float(ra), float(topmost_dec - RA_TICK_HALF_HEIGHT_DEGREES), args.projection_context)
                tick_b = get_coords(float(ra), float(topmost_dec + RA_TICK_HALF_HEIGHT_DEGREES), args.projection_context)
                tick_half = _local_tick_half_length(args, topmost, tick_a, tick_b)
                ax = topmost["x"] + direction[0] * tick_half
                ay = topmost["y"] + direction[1] * tick_half
                anchor = {"x": ax, "y": ay}
                top_lx, top_ly = _place_label_along_direction(anchor, direction, lw, lh, aitoff_border_label_gap_px)
            elif args.type == "mercator":
                # Keep top-side RA labels further from the chart edge.
                mercator_top_gap_px = max(8.0, lh * 0.8)
                top_lx, top_ly = _place_label_above_point(topmost, lw, lh, mercator_top_gap_px)
            else:
                top_lx, top_ly = _place_label_above_point(topmost, lw, lh, 8)
            top_lx, top_ly = _clamp_label_to_canvas(args, top_lx, top_ly, lw, lh)
            draw_text_with_halo(
                chart,
                (top_lx, top_ly),
                label_text,
                runtime.fonts.arial_small,
                grid_color,
            )
            if args.type == "aitoff" and bottommost_dec is not None:
                prev_point, next_point = _local_tangent_neighbors_for_ra_line(
                    args,
                    bottommost,
                    float(ra),
                    float(bottommost_dec),
                )
                direction = _local_outward_tangent_direction(args, bottommost, prev_point, next_point)
                tick_a = get_coords(float(ra), float(bottommost_dec - RA_TICK_HALF_HEIGHT_DEGREES), args.projection_context)
                tick_b = get_coords(float(ra), float(bottommost_dec + RA_TICK_HALF_HEIGHT_DEGREES), args.projection_context)
                tick_half = _local_tick_half_length(args, bottommost, tick_a, tick_b)
                ax = bottommost["x"] + direction[0] * tick_half
                ay = bottommost["y"] + direction[1] * tick_half
                anchor = {"x": ax, "y": ay}
                bottom_lx, bottom_ly = _place_label_along_direction(anchor, direction, lw, lh, aitoff_border_label_gap_px)
            else:
                bottom_lx, bottom_ly = _place_label_below_point(bottommost, lw, lh, 8)
            bottom_lx, bottom_ly = _clamp_label_to_canvas(args, bottom_lx, bottom_ly, lw, lh)
            draw_text_with_halo(
                chart,
                (bottom_lx, bottom_ly),
                label_text,
                runtime.fonts.arial_small,
                grid_color,
            )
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


# ---------------------------------------------------------------------------
# Legend helpers
# ---------------------------------------------------------------------------

_LEGEND_STAR_ITEMS = [
    ("Bright star (mag 1)", "star_bright"),
    ("Medium star (mag 3)", "star_medium"),
    ("Faint star (mag 6)", "star_faint"),
    ("Multiple star", "multiple"),
    ("Double star (WDS)", "double"),
    ("Variable star", "variable"),
]

_LEGEND_DSO_ITEMS = [
    ("Galaxy", "GALAXY"),
    ("Open cluster", "OPEN_CLUSTER"),
    ("Globular cluster", "GLOBULAR"),
    ("Planetary nebula", "PLANETARY_NEBULA"),
    ("Nebula / HII region", "NEBULA"),
    ("Star group", "STAR_GROUP"),
]

# (label, B-V) pairs sampled from each major spectral-type range. Used only
# when --star-colors is enabled so the legend explains what the tint means.
_LEGEND_COLOR_ITEMS = [
    ("O / B  (hot, blue)", -0.30),
    ("A  (white)",          0.00),
    ("F / G  (yellow)",     0.60),
    ("K  (orange)",         1.15),
    ("M  (red)",            1.60),
]


def _draw_legend_symbol(chart, cx, cy, kind, theme):
    """Draw a fixed-size legend symbol centred at (cx, cy)."""
    c = theme.ink
    if isinstance(kind, tuple) and kind and kind[0] == "color":
        # ("color", bv) — coloured swatch for the star-colors legend.
        _, bv = kind
        r = LEGEND_STAR_MEDIUM_R + 1
        chart.ellipse(
            (cx - r, cy - r, cx + r, cy + r),
            fill=bv_to_rgb(float(bv)),
            outline=theme.outline,
        )
        return
    if kind == "star_bright":
        r = LEGEND_STAR_BRIGHT_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
    elif kind == "star_medium":
        r = LEGEND_STAR_MEDIUM_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
    elif kind == "star_faint":
        r = LEGEND_STAR_FAINT_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
    elif kind == "multiple":
        r = LEGEND_STAR_MEDIUM_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
        chart.line((cx - r - 1, cy, cx + r + 1, cy), fill=c)
    elif kind == "double":
        r = LEGEND_STAR_FAINT_R + 1
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
        sec_r = max(1, r - DOUBLE_TWIN_RADIUS_DELTA)
        sx = cx + r + DOUBLE_TWIN_OFFSET + sec_r
        chart.ellipse(
            (sx - sec_r, cy - sec_r, sx + sec_r, cy + sec_r),
            fill=c,
            outline=theme.outline,
        )
    elif kind == "variable":
        r = LEGEND_STAR_FAINT_R + 1
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c, outline=theme.outline)
        ring_r = r + VARIABLE_RING_OFFSET
        chart.ellipse(
            (cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r),
            outline=c,
            width=VARIABLE_RING_WIDTH,
        )
    elif kind == "GALAXY":
        rx, ry = LEGEND_DSO_R, max(3, LEGEND_DSO_R // 2)
        pts = _rotated_ellipse_points(cx, cy, rx, ry, 0.0)
        chart.polygon(pts, outline=c)
    elif kind == "OPEN_CLUSTER":
        _draw_dashed_circle(chart, cx, cy, LEGEND_DSO_R, c)
    elif kind == "GLOBULAR":
        r = LEGEND_DSO_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c)
        chart.line([(cx - r, cy), (cx + r, cy)], fill=c)
        chart.line([(cx, cy - r), (cx, cy + r)], fill=c)
    elif kind == "PLANETARY_NEBULA":
        r = max(3, LEGEND_DSO_R - 2)
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c)
        tick = 3
        for angle_deg in (0, 90, 180, 270):
            a = math.radians(angle_deg)
            x0 = cx + (r + 1) * math.cos(a)
            y0 = cy + (r + 1) * math.sin(a)
            x1 = cx + (r + tick) * math.cos(a)
            y1 = cy + (r + tick) * math.sin(a)
            chart.line([(x0, y0), (x1, y1)], fill=c)
    elif kind == "NEBULA":
        rx, ry = LEGEND_DSO_R, max(3, LEGEND_DSO_R // 2)
        pts = _rotated_ellipse_points(cx, cy, rx, ry, 0.0, n=4)
        for i in range(4):
            p0 = pts[i]
            p1 = pts[(i + 1) % 4]
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            chart.line([p0, mid], fill=c)
    elif kind == "STAR_GROUP":
        r = LEGEND_DSO_R
        chart.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c)
        ri = max(2, r * 0.6)
        _draw_dashed_circle(chart, cx, cy, ri, c, n_dashes=6)


def draw_legend(chart, image, args, runtime, theme):
    """Draw a symbol legend in the bottom-left corner of the chart."""
    font = runtime.fonts.arial_small

    show_colors = getattr(args, "star_colors", False)
    color_items = _LEGEND_COLOR_ITEMS if show_colors else []

    # Measure text to compute box width
    all_labels = (
        ["STARS"] + [lbl for lbl, _ in _LEGEND_STAR_ITEMS]
        + ["DEEP-SKY OBJECTS"] + [lbl for lbl, _ in _LEGEND_DSO_ITEMS]
    )
    if show_colors:
        all_labels += ["STAR COLORS"] + [lbl for lbl, _ in color_items]
    text_widths = [get_text_size(font, lbl)[0] for lbl in all_labels]
    max_text_w = max(text_widths)
    _, char_h = get_text_size(font, "Ay")
    row_h = max(char_h + 4, LEGEND_ROW_HEIGHT)

    n_items = len(_LEGEND_STAR_ITEMS) + len(_LEGEND_DSO_ITEMS) + len(color_items)
    n_sections = 3 if show_colors else 2
    box_w = (
        LEGEND_PADDING * 2 + LEGEND_SYMBOL_AREA + LEGEND_TEXT_GAP + max_text_w
    )
    box_h = (
        LEGEND_PADDING * 2
        + n_sections * (row_h + LEGEND_SECTION_GAP)
        + n_items * row_h
    )

    canvas_w, canvas_h = image.size
    bx = LEGEND_MARGIN
    by = canvas_h - LEGEND_MARGIN - box_h

    # Background box
    chart.rectangle(
        (bx, by, bx + box_w, by + box_h),
        fill=theme.background,
        outline=theme.frame,
    )

    # Column positions
    sx = bx + LEGEND_PADDING + LEGEND_SYMBOL_AREA // 2  # symbol centre x
    tx = bx + LEGEND_PADDING + LEGEND_SYMBOL_AREA + LEGEND_TEXT_GAP  # text left x
    cy = by + LEGEND_PADDING

    def draw_section(header, items):
        nonlocal cy
        chart.text((bx + LEGEND_PADDING, cy), header, font=font, fill=theme.label)
        cy += row_h + LEGEND_SECTION_GAP
        for lbl, kind in items:
            item_cy = cy + row_h // 2
            _draw_legend_symbol(chart, sx, item_cy, kind, theme)
            chart.text((tx, cy + (row_h - char_h) // 2), lbl, font=font, fill=theme.label)
            cy += row_h

    draw_section("STARS", _LEGEND_STAR_ITEMS)
    draw_section("DEEP-SKY OBJECTS", _LEGEND_DSO_ITEMS)
    if show_colors:
        draw_section(
            "STAR COLORS",
            [(lbl, ("color", bv)) for lbl, bv in color_items],
        )


# ---------------------------------------------------------------------------
# Angular scale bar
# ---------------------------------------------------------------------------

SCALE_BAR_MARGIN = 20
SCALE_BAR_PADDING = 8
SCALE_BAR_HEIGHT = 6
SCALE_BAR_MIN_PX = 60     # aim for a bar at least this many pixels wide
SCALE_BAR_MAX_PX = 260    # but no wider than this


def _choose_scale_bar_degrees(px_per_deg: float) -> tuple[float, str]:
    """Pick a nice round angular length for the scale bar.

    Returns (degrees, label). Candidate lengths span a wide dynamic range so
    the bar stays between SCALE_BAR_MIN_PX and SCALE_BAR_MAX_PX across all
    projections and page sizes.
    """
    if px_per_deg <= 0:
        return 1.0, "1°"
    candidates_deg = [
        (1 / 120, "30\""), (1 / 60, "1'"), (2 / 60, "2'"), (5 / 60, "5'"),
        (10 / 60, "10'"), (15 / 60, "15'"), (30 / 60, "30'"),
        (1.0, "1°"), (2.0, "2°"), (5.0, "5°"), (10.0, "10°"),
        (15.0, "15°"), (30.0, "30°"), (45.0, "45°"), (60.0, "60°"),
    ]
    # Pick the largest candidate whose pixel length fits inside SCALE_BAR_MAX_PX,
    # preferring ones that are also >= SCALE_BAR_MIN_PX.
    best = candidates_deg[0]
    for deg, label in candidates_deg:
        px = deg * px_per_deg
        if px > SCALE_BAR_MAX_PX:
            break
        if px >= SCALE_BAR_MIN_PX:
            best = (deg, label)
    return best


def draw_scale_bar(chart, image, args, runtime, theme):
    """Draw an angular-scale bar in the bottom-right corner."""
    ppm = pixels_per_arcmin(args.projection_context)
    px_per_deg = ppm * 60.0
    if px_per_deg <= 0:
        return

    deg, label = _choose_scale_bar_degrees(px_per_deg)
    bar_px = deg * px_per_deg
    font = runtime.fonts.arial_small
    text_w, text_h = get_text_size(font, label)

    box_w = max(bar_px, text_w) + SCALE_BAR_PADDING * 2
    box_h = SCALE_BAR_HEIGHT + text_h + SCALE_BAR_PADDING * 2 + 4
    canvas_w, canvas_h = image.size
    bx = canvas_w - SCALE_BAR_MARGIN - box_w
    by = canvas_h - SCALE_BAR_MARGIN - box_h

    chart.rectangle(
        (bx, by, bx + box_w, by + box_h),
        fill=theme.background,
        outline=theme.frame,
    )

    # Bar baseline centred horizontally inside the box
    bar_left = bx + (box_w - bar_px) / 2
    bar_right = bar_left + bar_px
    bar_y = by + SCALE_BAR_PADDING + text_h + 4 + SCALE_BAR_HEIGHT // 2

    # Tick marks at each end
    tick_half = SCALE_BAR_HEIGHT // 2 + 2
    chart.line([(bar_left, bar_y), (bar_right, bar_y)], fill=theme.ink, width=2)
    chart.line([(bar_left, bar_y - tick_half), (bar_left, bar_y + tick_half)],
               fill=theme.ink, width=2)
    chart.line([(bar_right, bar_y - tick_half), (bar_right, bar_y + tick_half)],
               fill=theme.ink, width=2)

    chart.text(
        (bx + (box_w - text_w) / 2, by + SCALE_BAR_PADDING),
        label, font=font, fill=theme.label,
    )


# ---------------------------------------------------------------------------
# Field-of-view overlay
# ---------------------------------------------------------------------------

def draw_fov_circle(chart, args, theme):
    """Draw a FOV circle of --fov-circle degrees diameter at chart centre."""
    diameter_deg = float(getattr(args, "fov_circle", 0.0) or 0.0)
    if diameter_deg <= 0:
        return
    ppm = pixels_per_arcmin(args.projection_context)
    radius_px = diameter_deg * 60.0 * ppm / 2.0
    if radius_px <= 0:
        return

    centre = get_coords(args.ra, args.dec, args.projection_context)
    if centre is None:
        return
    cx, cy = centre["x"], centre["y"]
    chart.ellipse(
        (cx - radius_px, cy - radius_px, cx + radius_px, cy + radius_px),
        outline=theme.coordinates,
        width=2,
    )
    # Small crosshair at centre
    ch = 5
    chart.line([(cx - ch, cy), (cx + ch, cy)], fill=theme.coordinates)
    chart.line([(cx, cy - ch), (cx, cy + ch)], fill=theme.coordinates)


def _draw_gnomonic_fov_ring(chart, args, theme):
    """Draw a subtle circular boundary ring showing the gnomonic FOV extent."""
    ppm = pixels_per_arcmin(args.projection_context)
    # args.fov is the full field width in degrees; use half as the ring radius.
    radius_px = args.fov * 60.0 * ppm / 2.0
    if radius_px <= 0:
        return
    centre = get_coords(args.ra, args.dec, args.projection_context)
    if centre is None:
        return
    cx, cy = centre["x"], centre["y"]
    ring_color = with_alpha(theme.coordinates, 0.5)
    chart.ellipse(
        (cx - radius_px, cy - radius_px, cx + radius_px, cy + radius_px),
        outline=ring_color,
        width=1,
    )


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
