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
    projection_context: Any = None
