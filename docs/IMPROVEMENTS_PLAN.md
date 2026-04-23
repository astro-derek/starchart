# Starchart — Further Improvements Plan

This document captures ideas for future improvements across projections, object rendering,
data integration, output formats, and user experience. Items are grouped thematically and
roughly ordered from easiest/highest-impact to most ambitious within each section.

---

## 1. Known Bugs / Quick Wins

| # | Issue | Notes |
|---|-------|-------|
| 1.1 | Messier labels show "M 76" instead of "M76" | Strip the interior space in `render_catalog.py` when the Messier column is parsed |
| 1.2 | Label collisions between NGC objects and nearby stars | Shared placement grid needed (see §6.1) |
| 1.3 | `theta-1` / `theta-2` label overlap for closely-paired Bayer stars | Extend radial-search to consider already-placed labels |

---

## 2. Additional Projections

The current three projections (stereographic, polar, gnomonic) cover most use-cases, but
several others would fill notable gaps.

### 2.1 Orthographic
- **What**: Projects the sphere onto a flat plane as if viewed from infinitely far away —
  produces a "globe" appearance for a hemisphere.
- **Use-case**: Beautiful all-sky overviews, planetarium-style poster art.
- **Math**: `x = cos(dec)·sin(ΔRA)`, `y = sin(dec)·cos(dec₀) − cos(dec)·sin(dec₀)·cos(ΔRA)`
- **Caveat**: Objects near the limb are heavily foreshortened; good for display, less useful
  for measurement.

### 2.2 Aitoff / Hammer–Aitoff
- **What**: Equal-area full-sky elliptical projection (familiar from galaxy distribution maps).
- **Use-case**: Full-sky charts — Milky Way, constellation atlas pages, survey coverage plots.
- **Math**: Standard Hammer formulae; the full 24h × 180° sky maps into a 2:1 ellipse.
- **Implementation note**: Clip out-of-ellipse pixels (or just render no stars outside the
  boundary ellipse).

### 2.3 Mollweide
- **What**: Another equal-area full-sky elliptical projection; meridians are ellipses,
  parallels are straight horizontal lines.
- **Use-case**: Alternative to Aitoff; better for showing declination bands uniformly.

### 2.4 Azimuthal Equidistant
- **What**: All distances from the center point are preserved; distortion grows radially.
- **Use-case**: Wide-area finder charts, meteor-shower radiant maps.
- **Similarity to existing code**: Shares the polar-projection math skeleton; the scale
  factor becomes linear in angular distance rather than `2·tan(θ/2)`.

### 2.5 Mercator (equatorial strip)
- **What**: Conformal cylindrical projection; RA maps to x, Dec maps to `ln(tan(π/4 + dec/2))`.
- **Use-case**: Equatorial atlas strips, DSO survey strips near the ecliptic or celestial equator.
- **Caveat**: Extreme distortion near the poles; must clip at ±75° or so.

---

## 3. NGC / Deep-Sky Object Rendering

### 3.1 Type-differentiated symbols
The NGC catalog column 0 encodes the primary classification. Map each to a distinct symbol:

| Type | Current | Proposed symbol |
|------|---------|----------------|
| Galaxy (Gx) | Ellipse | Filled/unfilled ellipse (as now, but scaled and rotated) |
| Open cluster (OC) | Ellipse | Dashed circle |
| Globular cluster (GC) | Ellipse | Circle with central cross |
| Planetary nebula (PN) | Ellipse | Small circle with four short outward ticks |
| Bright nebula (BN) | Ellipse | Dashed rectangle |
| Supernova remnant (SNR) | Ellipse | Broken / dotted ellipse |
| Double/multiple star (D*) | Ellipse | Two overlapping small circles |
| Galaxy cluster (GCl) | Ellipse | Large dotted circle |

This only requires reading the existing type column from `ngc.csv` and a small dispatch in
the drawing routine.

### 3.2 Catalog-driven angular size and orientation
`ngc.csv` already stores major-axis, minor-axis, and position-angle columns. Use them:

- **Major axis** (arcmin) → scale to pixels using the projection's arcsec-per-pixel ratio at
  the object's sky position.
- **Minor axis** → set ellipse aspect ratio.
- **Position angle** → rotate the ellipse/rectangle to the correct orientation on-sky.
- **Floor**: Keep a minimum rendered radius (e.g. `max(computed_px, 3 × scaleR)`) so tiny
  objects remain visible.
- This replaces the current hard-coded `NGC_HALF_WIDTH = 10 / NGC_HALF_HEIGHT = 5`.

### 3.3 Magnitude-scaled brightness cue
Optionally vary the line width or stroke opacity of NGC outlines by surface brightness, so
bright, large objects (M31, M42) look more prominent than faint smudges.

### 3.4 Messier highlight mode
A `--highlight_messier` flag that fills Messier objects with a faint tint (e.g., 20% opacity
fill in `theme.ink`) to make them stand out on print charts.

### 3.5 Object-type filter CLI flags
`--ngc_types` accepting a comma-separated list of type codes, e.g.
`--ngc_types Gx,OC,GC` to render only galaxies, open clusters, and globular clusters.
Defaults to rendering all types (current behaviour).

---

## 4. Star Rendering

### 4.1 Color by spectral class / B–V index
The Tycho-2 catalog carries `BT` and `VT` magnitudes. The colour index `B−V = BT − VT − 0.09`
maps to approximate stellar colour:

| B−V | Colour | Spectral class |
|-----|--------|---------------|
| < −0.3 | Blue-white | O/B |
| −0.3 – 0.0 | White | A |
| 0.0 – 0.5 | Yellow-white | F/G |
| 0.5 – 1.0 | Yellow-orange | K |
| > 1.0 | Deep orange-red | M |

Each star dot would be drawn in the appropriate tint rather than a flat `theme.ink`. The
tint would be modulated per-theme so it still looks coherent on dark vs. light backgrounds.
A `--star_color` flag (on/off) controls the feature.

### 4.2 Variable star indicators
`doubles2.txt` already contains a flag column (`V` = visual variable, `G` = intrinsic variable, etc.).
Additionally, a small GCVS lookup table (downloadable as `varsum.txt` from CDS) could be
cross-matched against HIP IDs already in the catalog.

Proposed symbol: a small open triangle overlaid on the star circle, drawn with `theme.ink`
at 0.7× normal star radius. A `--show_variables` flag enables this layer.

### 4.3 Double / multiple star indicators
`doubles.txt` (Washington Double Star catalogue format) and `doubles2.txt` are present but
unused. The third column is the HIP number, which can be cross-matched directly.

Proposed symbol: the existing horizontal-bar treatment is already partially implemented
(`is_multiple_star()` draws a tick when `prox` indicates a close companion). Extend this:

- **Wide pairs** (separation > 5″): draw two overlapping circles.
- **Tight pairs** (< 5″): draw a figure-eight or the existing horizontal bar.
- A `--show_doubles` flag enables the enhanced rendering; the basic `prox`-based marker
  is always shown when `prox` data is present.

### 4.4 Proper-motion vectors
For high proper-motion stars (e.g. Barnard's Star, 61 Cygni) optionally draw a short arrow
in the direction of motion, scaled to 50-year travel. Enabled with `--show_pm`. This is
primarily a curiosity feature for educational charts.

---

## 5. New Sky-Feature Layers

### 5.1 Milky Way shading
Overlay a greyscale density contour of the Milky Way. A compact representation is the
`milkyway.dat` from the HEALPix sky maps or the polygonal Milky Way outline used by
Stellarium (freely available). Draw as a low-opacity filled polygon or a set of concentric
contour bands in `theme.milky_way` (a new theme color). Toggled by `--milky_way`.

### 5.2 Planet positions
Given a `--date YYYY-MM-DD` argument (or the existing `--epoch`), calculate topocentric
ecliptic coordinates for the eight planets using VSOP87 truncated series (or the `astropy`
library if it is acceptable to add as a dependency). Render planets as distinct symbols
(e.g. small circles with a planetary glyph or initial letter) in a new `theme.planet` color.

### 5.3 Ecliptic line (already partially present — enhance)
The ecliptic is already drawn. Enhancements:
- Optionally label zodiac constellation boundaries along the ecliptic.
- Show the galactic equator as a second great circle (`--galactic_equator`).

### 5.4 Constellation-art / stick-figure overlays
Beyond the existing figure-line data in `conlines.csv`, allow optional simplified
outline-art overlays (scalable SVG sprites per constellation) that can be composited at
low opacity behind the chart. This is a cosmetic/artistic feature for decorative prints.

### 5.5 Angular scale bar
Draw a small line segment in the chart corner annotated with its angular length (e.g.
"10°" for wide-field views, "1°" for gnomonic detail charts). The length is derived from
the projection's pixel-per-degree scale at the chart centre.

### 5.6 Field-of-view circle overlay
`--fov_circle DEG` draws a circle of the specified angular diameter centred on the target
position, useful for indicating a telescope's or binocular's true field of view. Useful
when using the chart as a finder chart.

---

## 6. Label & Annotation Improvements

### 6.1 Global label collision detection
Replace the current per-object radial search with a shared `LabelPlacementGrid` that all
objects (stars and NGC) write occupied bounding boxes into before each label is placed.
A simple approach: a boolean occupancy grid at label-pixel resolution. This eliminates
the star–NGC overlap problem and the Bayer-pair overlap problem in one shot.

### 6.2 Label priority ordering
Render labels in priority order so that important labels always get placed first:
1. Named stars (Bayer/Flamsteed, mag < `labelLimit`)
2. Messier objects
3. Bright NGC objects (mag < `ngc_max − 2`)
4. Remaining NGC objects
5. HIP/TYC identifiers (if `--show_hip`)

### 6.3 Star name disambiguation
Where two Bayer stars have the same letter (e.g. θ¹/θ²) draw a superscript numeral
(already attempted for theta-1/theta-2 in Taurus) using a smaller font.

### 6.4 DSO common names
Add a lookup table of well-known common names (`M 42` → "Orion Nebula", `M 45` → "Pleiades")
and draw them alongside or instead of the catalog ID, toggled by `--common_names`.

---

## 7. Output Format Improvements

### 7.1 SVG output
Add an SVG rendering backend alongside the current PIL/PNG backend. SVG output is infinitely
scalable, can be opened in Illustrator/Inkscape for post-processing, and is the natural
format for the planned web port. Implementation path: abstract the drawing calls behind a
`Renderer` protocol, then implement an `SVGRenderer` using Python's `xml.etree`.

### 7.2 PDF output
Wrap the PNG in a PDF page with correct physical dimensions (using `reportlab` or
`fpdf2`) so the output can be sent directly to a printer at the correct scale. Alternatively
generate a PDF via Pillow's built-in PDF writer (`img.save("out.pdf")`).

### 7.3 Multi-page atlas generation
A new `scripts/generate_atlas.py` that tiles the sky into overlapping chart panels at a
given projection and page size, assembles them into a numbered sequence, and optionally
produces a combined multi-page PDF. The grid of panels could cover:
- Full sky in stereographic at 30° overlap
- A declination strip for equatorial observers
- A custom bounding box provided as CLI arguments

---

## 8. Data & Catalog Improvements

### 8.1 Pluggable catalog format (tracked in issues.md)
Abstract the star-loading code (`render_catalog.py`) behind a `CatalogReader` interface so
that any catalog with RA/Dec/Mag/ProperMotion columns can be used. First candidates:
- **Gaia DR3** light curve summary (`gaia_source` table, CSV export up to mag 19)
- **Yale Bright Star Catalog** for a minimal high-quality bright-star subset
- **USNO-B1** for very deep charts

Each reader maps its column schema to the internal `StarRecord` namedtuple.

### 8.2 Integrate doubles data
Load `doubles.txt` (WDS catalog cross-matched to HIP) and `doubles2.txt` (observability
flags) into a `DoubleStarIndex` keyed by HIP number, used during star rendering to set
the `is_double` flag independently of the `prox` proximity indicator.

### 8.3 Variable star catalog
Download `gcvs5.dat` or `vsx.csv` (AAVSO Variable Star Index) and build a HIP/TYC-keyed
lookup table. Store a compact derived file (`data/variables_abbr.dat`) following the same
pipeline pattern as `tycho2_abbr_new2.dat`. The `sky_data.py` module would expose a
`load_variable_index()` function analogous to `load_doubles_index()`.

### 8.4 NGC type column normalization
The NGC type encoding in column 0 of `ngc.csv` is occasionally multi-valued (e.g. `**`
for uncertain type). Define a `NormalisedType` enum with values `GALAXY`, `OPEN_CLUSTER`,
`GLOBULAR`, `PLANETARY_NEBULA`, `BRIGHT_NEBULA`, `SNR`, `DOUBLE_STAR`, `GALAXY_CLUSTER`,
`UNKNOWN` and write a small parser that maps the raw column values.

---

## 9. Interactive / Web Features

*(Details in `WEB_PORT_PLAN.md` — these are the highest-value additions.)*

### 9.1 Parameter preview mode
A `--preview` flag that renders at 1/4 DPI and opens the result in the system image viewer
immediately, for fast iterative tuning of chart parameters.

### 9.2 YAML / TOML configuration file
Accept `--config myatlas.toml` to load any chart parameter from a file, with CLI flags
overriding file values. This allows complex multi-chart setups to be versioned and shared
without a long command line.

### 9.3 Named chart profiles
Store named profiles in the config file:
```toml
[profile.orion_gnomonic]
type = "gnomonic"
ra = 5.6
dec = 0
fov = 15
theme = "paper"
page_size = "A4"
```
Then `starchart --profile orion_gnomonic --out orion.png`.

---

## 10. Code Quality & Architecture

### 10.1 `Renderer` protocol / backend abstraction (prerequisite for §7.1)
Define `starchart/renderer.py` with a `Renderer` abstract base class exposing:
`draw_circle`, `draw_ellipse`, `draw_line`, `draw_text`, `draw_polygon`.
The current PIL code moves into `PilRenderer`; `SVGRenderer` is added in parallel.

### 10.2 Pixel-per-degree scale helper
Several proposed features (§3.2, §5.5, §5.6) need to know pixels-per-degree at a given
sky position. Centralise this as `projections.py::angular_scale(ctx, ra, dec) -> float`
(pixels per degree), computed from a finite-difference step.

### 10.3 Streaming star loading
For A0/A1 charts with `mag ≥ 12` the Tycho catalog pass is slow. A tile-indexed binary
format (RA-sorted with a 15-minute RA index header) would allow loading only the strips
overlapping the chart's bounding box, reducing I/O by 5–20× for narrow fields.

### 10.4 Test coverage for rendering primitives
Add unit tests for `calc_rad`, the label radial-search, and the projection transforms at
known reference coordinates, in addition to the existing smoke-render tests.

---

## Priority Summary

| Priority | Item | Effort |
|----------|------|--------|
| High | 1.1 Messier label fix | Trivial |
| High | 3.1 Type-differentiated NGC symbols | Small |
| High | 3.2 Catalog-driven NGC size + orientation | Small–Medium |
| High | 6.1 Global label collision grid | Medium |
| High | 8.2 Integrate doubles.txt data | Small |
| Medium | 4.1 Star color by B−V index | Medium |
| Medium | 4.2 Variable star indicators | Medium |
| Medium | 5.1 Milky Way shading layer | Medium |
| Medium | 5.5 Angular scale bar | Small |
| Medium | 7.2 PDF output | Small |
| Medium | 9.2 YAML/TOML config file | Medium |
| Lower | 2.1 Orthographic projection | Medium |
| Lower | 2.2 Aitoff / Hammer projection | Medium |
| Lower | 5.2 Planet positions | Large |
| Lower | 7.1 SVG output backend | Large |
| Lower | 7.3 Multi-page atlas generator | Large |
| Lower | 8.1 Pluggable catalog format | Large |
