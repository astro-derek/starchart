from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ScreenPoint:
    x: float
    y: float


@dataclass(frozen=True)
class RenderObject:
    name: str
    con: str
    point: ScreenPoint
    mag: float
    font: object
    prox: str | float
    hip: str
    ngc_type: str = ""
    ngc_major: float = 0.0  # major axis in arcminutes (from NGC catalog)
    ngc_minor: float = 0.0  # minor axis in arcminutes
    ngc_pa: float = 0.0     # position angle in degrees (N through E)
    is_catalog_double: bool = False
    is_catalog_variable: bool = False
    bv: float = float("nan")  # Johnson B-V color index; NaN when unknown
    pm_ra: float = 0.0        # proper motion in RA (mas/yr, already × cos δ)
    pm_dec: float = 0.0       # proper motion in Dec (mas/yr)


@dataclass
class ChartRuntime:
    fonts: object
    progress_value: int = field(default=-1)


@dataclass
class ChartSettings:
    type: str
    ra: float
    dec: float
    fov: float
    mag: float
    epoch: float
    labelLimit: float
    catalogue: str
    catalog_format: str
    labels: bool
    grid: bool
    borders: bool
    figures: bool
    names: bool
    width: float
    height: float
    scaleR: float
    factor: float
    query: str | None
    process: bool
    filter: bool
    ngc: bool
    queryonly: bool
    ngc_max: float
    ngc_label_limit: float | None
    rmax: float
    dpi: float
    con_font: int
    bayer_font: int
    hip_font: int
    ngc_font: int
    out: str | None
    figure_line_width: int
    con_line_width: int
    ecliptic_line_width: int
    tick_width: int
    show_hip: bool
    page_size: str | None
    orientation: str
    theme: str
    log_level: str
    star_label_mode: str = "priority"
    projection_context: Any = None
    doubles_set: Any = None  # frozenset of HIP IDs known to be doubles
    legend: bool = True
    scale_bar: bool = True
    fov_circle: float = 0.0          # diameter in degrees; 0 disables
    ngc_types: str = ""              # comma-separated filter (e.g. "galaxy,open_cluster"); "" = all
    highlight_messier: bool = False
    common_names: bool = False       # show common DSO names alongside catalog ids
    galactic_equator: bool = False   # draw the galactic equator great circle
    variables_set: Any = None        # frozenset of HIP IDs known to be variable
    show_variables: bool = False     # overlay variable-star indicator
    star_colors: bool = False        # tint stars by B-V color index
    show_pm_trails: bool = False     # draw proper-motion trail from catalog epoch
    ecliptic_date_interval: int = 0  # show Sun date labels every N degrees (0 = disabled)
