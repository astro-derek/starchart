# Print Presets And Themes Plan

Last updated: 2026-04-13
Status: In progress

## Goal

Add a print-oriented preset system that makes the renderer practical for named paper sizes, visual themes, and future default-tuning work without forcing users to hand-tune page geometry, scale factors, and font sizes for every chart.

The target user experience is:

- choose a page size such as `A0`, `A1`, `A2`, `A3`, or `A4`
- choose a theme such as `paper`, `atlas`, `dark`, or one of the high-contrast color themes
- get a printable chart with a reasonable default density and label treatment
- keep the current low-level flags available as explicit overrides

## Why This Track Exists

The renderer already supports large printable output, but only through manual combinations of:

- `width`
- `height`
- `dpi`
- `factor`
- `scaleR`
- `labelLimit`
- `bayer_font`
- `hip_font`
- `ngc_font`
- `con_font`

That works for one-off command lines, but it is not a good long-term surface for:

- repeatable print workflows
- theme experiments
- future atlas-style defaults
- regression-style parameter studies

## Current Implementation Status

Already implemented:

- CLI support for `--page-size`
- CLI support for `--orientation`
- CLI support for `--theme`
- page-size geometry presets for `A0` through `A4`
- first-pass per-size visual defaults in `starchart/presets.py`
- theme definitions for baseline and high-contrast color variants
- renderer theme plumbing in `starchart/render.py`
- manual CLI overrides still take precedence over page-size defaults
- `scripts/generate_preset_study.py` for repeatable comparison batches
- preset-study batching for orientation-aware output naming and output grouping under `generated/review/`

Validated outcomes so far:

- parser and preset precedence are covered by tests
- landscape page orientation parsing is covered by tests
- the renderer passes the full automated suite after the feature landed
- a real preview render succeeded with `--page-size A3 --theme dark`

Not implemented yet:

- stereo-focused tuning updates have been applied to `PAGE_RENDER_DEFAULTS` and projection-aware `mag` defaults, but polar and gnomonic confirmation is still pending
- no named render-profile layer exists yet beyond page size plus theme
- no page-area versus plot-area layout model exists for square projections
- no named intent/profile layer exists above the current per-page default `mag` and label-density tables

## Current Constraints

### Projection Layout Constraint

`gnomonic` and `polar` charts still force a square drawing surface during render-arg preparation.

Current effect:

- page size affects the source width
- the chart viewport is still square for those projections
- there is not yet a first-class page-layout concept with margins and a dedicated plotting area

Implication:

- the current preset work is usable now
- true page-aware layout for square projections is still a follow-up task

### Large-Format Memory Constraint

Large page sizes can become expensive quickly once `dpi` and `factor` are applied.

Important consequence:

- preset defaults must stay conservative for larger sheets
- `A0` and `A1` should generally avoid large `factor` defaults
- any future poster-oriented profile should be tested against real render memory use

### Visual Tuning Constraint

The seeded defaults are intentionally reasonable, not final.

They still need visual review across:

- stereo atlas pages
- north and south polar pages
- gnomonic detail pages
- baseline and high-contrast theme families

## Architectural Direction

Treat the feature as three layers:

### 1. Page Preset Layer

Responsible for:

- named sheet sizes
- portrait and landscape orientation
- base width and height in inches

This layer should stay independent from projection math.

### 2. Render Default Layer

Responsible for:

- `factor`
- `scaleR`
- `labelLimit`
- font sizes
- line widths

This layer should provide page-size-sensitive defaults but never block explicit user overrides.

### 3. Theme Layer

Responsible for:

- background color
- frame color
- coordinate grid color
- ecliptic color
- star and NGC ink color
- label colors
- constellation figure and border colors

This layer should remain fully orthogonal to page size.

## Work Phases

### Phase 1: Foundational Presets

Status: complete

Completed work:

- add page size, orientation, and theme CLI options
- move colors into named theme objects
- add first-pass page-size default table
- preserve manual flag override behavior

Exit criteria:

- a user can render by named paper size and theme without manually calculating width and height

### Phase 2: Visual Tuning Study

Status: in progress

Objective: determine whether the seeded defaults are actually the right printable defaults.

Tasks:

- generate comparison sets for `A4`, `A3`, `A2`, `A1`, and `A0`
- compare `paper`, `atlas`, and `dark`
- review at least stereo, polar, and gnomonic chart families
- sweep `labelLimit` around the page default
- sweep `scaleR` around the page default
- decide whether some page sizes also need a different `mag` default

Deliverable:

- a shortlist of preferred defaults for each size and theme family
- if the review clearly favors them, an updated `PAGE_RENDER_DEFAULTS` table in `starchart/presets.py`

Exit criteria:

- seeded defaults are replaced with visually reviewed defaults

### Phase 2 Execution Snapshot (2026-04-12)

Validated batch sizing:

- planned portrait subset (`A3`, `A2`; three themes; stereo/polar/gnomonic; 3x3 label/scale offsets) expands to 162 renders
- formula: page sizes (2) x themes (3) x charts (3) x label offsets (3) x scale offsets (3) = 162

Execution cadence for this pass:

1. Run one chart family at a time to keep review manageable.
2. Compare all three themes at fixed page size and chart family before changing any defaults.
3. Record preferred `labelLimit` and `scaleR` per page size only when at least two chart families agree.
4. Treat gnomonic disagreements as a layout follow-up unless the same issue appears in stereo and polar.

Suggested run slices:

- Slice 1: `A3` + `stereo_wide` + all themes + 3x3 offsets (27 renders)
- Slice 2: `A3` + `polar_north` + all themes + 3x3 offsets (27 renders)
- Slice 3: `A3` + `gnomonic_detail` + all themes + 3x3 offsets (27 renders)
- Slice 4-6: repeat the same three slices for `A2` (81 more renders)

Review scorecard (per output image):

- label readability at arm's-length print distance (pass/fail)
- label collision pressure (1 to 5)
- deep-sky clutter versus legibility (1 to 5)
- constellation line dominance versus star field (1 to 5)
- theme contrast suitability for print (1 to 5)

Default update gate:

- update `PAGE_RENDER_DEFAULTS` only when a candidate improves median score in at least two chart families for a page size
- if improvements are tied by theme taste only, keep existing defaults and defer to named profiles in Phase 3
- if a candidate needs theme-specific geometry defaults, reject it and keep geometry theme-agnostic

### Phase 2 Run Log

#### 2026-04-12: Slice 1 (`A3` + `stereo_wide`)

Run command:

```bash
python scripts/generate_preset_study.py --page-sizes A3 --themes paper atlas dark --charts stereo_wide --label-offsets -0.5 0 0.5 --scale-offsets -0.25 0 0.25
```

Outcome:

- completed 27 of 27 renders under `generated/review/A3/stereo_wide/`
- generated review contact sheet at `generated/review/A3_stereo_wide_slice1_contact.png`
- no renderer crashes or data-loading errors observed during this slice

First-pass visual notes (provisional):

- `scaleR=1.0` feels slightly tight around the dense star field for this stereo view
- `scaleR=1.5` reduces local emphasis more than needed for this chart
- `scaleR=1.25` appears to be the most balanced center framing for this slice
- `labelLimit=5.5` is a bit sparse; `labelLimit=6.5` starts to feel busy; `labelLimit=6.0` is the best compromise in this first pass
- dark theme has the strongest readability at a glance, while paper and atlas remain print-friendly but subtler

Provisional candidate for `A3` from Slice 1 only:

- `labelLimit=6.0`
- `scaleR=1.25`

Confidence note:

- treat this as stereo-only evidence until Slice 2 (`polar_north`) and Slice 3 (`gnomonic_detail`) either confirm or reject it

#### 2026-04-12: Slice 2 (`A3` + `polar_north`)

Run command:

```bash
python scripts/generate_preset_study.py --page-sizes A3 --themes paper atlas dark --charts polar_north --label-offsets -0.5 0 0.5 --scale-offsets -0.25 0 0.25
```

Outcome:

- completed 27 of 27 renders under `generated/review/A3/polar_north/`
- no renderer crashes or data-loading errors observed during this slice
- run completed with `Prepared 27 study command(s)`

Execution notes:

- polar chart runs consistently rendered dense fields (`drew 140969 stars`, `drew 429 ngc objects`)
- no contact sheet has been generated for this slice yet

#### 2026-04-12: Slice 3 (`A3` + `gnomonic_detail`)

Run command:

```bash
python scripts/generate_preset_study.py --page-sizes A3 --themes paper atlas dark --charts gnomonic_detail --label-offsets -0.5 0 0.5 --scale-offsets -0.25 0 0.25
```

Outcome:

- completed 27 of 27 renders under `generated/review/A3/gnomonic_detail/`
- no renderer crashes or data-loading errors observed during this slice
- run completed with `Prepared 27 study command(s)`

Execution notes:

- gnomonic chart runs were stable (`drew 4347 stars`)
- the chosen gnomonic window returned a small NGC candidate set (`returning 21 ngc objects`) and drew none in-view (`drew 0 ngc objects`) across these runs
- no contact sheet has been generated for this slice yet

#### 2026-04-12: Focused `A4` pass (`mag=6`)

Objective:

- reduce A4 star density for first print-readability review and verify proportion of text against a brighter-star subset

Run commands (paper theme):

```bash
python -m starchart --page-size A4 --orientation portrait --theme paper --type stereo --ra 6 --dec 0 --mag 6 --labelLimit 6.0 --scaleR 1.25 --factor 2.0 --con_font 56 --bayer_font 14 --hip_font 12 --ngc_font 12 --out review/current/A4_mag6_pass1/stereo_wide__theme-paper__mag-6__scale-1p25.png
python -m starchart --page-size A4 --orientation portrait --theme paper --type polar --ra 0 --dec 90 --mag 6 --labelLimit 6.0 --scaleR 1.25 --factor 2.0 --con_font 56 --bayer_font 14 --hip_font 12 --ngc_font 12 --out review/current/A4_mag6_pass1/polar_north__theme-paper__mag-6__scale-1p25.png
python -m starchart --page-size A4 --orientation portrait --theme paper --type gnomonic --ra 3.8 --dec 24 --fov 10 --ngc_max 9 --show_hip --mag 6 --labelLimit 6.0 --scaleR 1.25 --factor 2.0 --con_font 56 --bayer_font 14 --hip_font 12 --ngc_font 12 --out review/current/A4_mag6_pass1/gnomonic_detail__theme-paper__mag-6__scale-1p25.png
```

Outcome:

- completed 3 of 3 renders under `generated/review/current/A4_mag6_pass1/`
- star counts dropped substantially versus prior A4 baseline runs:
	- stereo: `drew 1646 stars`
	- polar: `drew 338 stars`
	- gnomonic: `drew 19 stars`
- no renderer crashes or data-loading errors observed

#### 2026-04-12: Font sizing model update (pt-based)

Change:

- renderer workflow now supports point-size font inputs (`*_font_pt`) and converts them to pixel sizes using `dpi`
- page defaults now store per-size font defaults as points instead of raw pixels
- explicit pixel font flags (`--con_font`, `--bayer_font`, `--hip_font`, `--ngc_font`) still work and take precedence over point-size settings

Reason:

- improves print-oriented consistency by defining type sizes in print units while preserving per-page flexibility and backwards-compatible overrides

#### 2026-04-12: Focused `A4` pass 3 (targeted by chart type)

Objective:

- apply chart-specific changes from review feedback before moving to the next paper size

Run profile:

- stereo: keep bright-star subset (`mag=6`), reduce NGC density (`ngc_max=6`)
- polar: keep bright-star subset (`mag=6`) with north-polar centering for widest practical circle in current projection
- gnomonic: use deeper star subset (`mag=15`) and larger symbol scale (`scaleR=1.75`)

Outcome:

- completed 3 of 3 renders under `generated/review/current/A4_pass3_targeted/`
- stereo NGC objects dropped from 429 to 165 with `ngc_max=6`
- gnomonic star field expanded from 19 (`mag=6`) to 4347 (`mag=15`) with larger symbol scale
- no renderer crashes or data-loading errors observed

#### 2026-04-12: Visual readability pass 1 (label styling)

Objective:

- improve dense-field readability without changing chart geometry defaults

Implemented changes:

- added class-specific label colors in theme definitions (`star_label`, `ngc_label`)
- rendered star and NGC labels with a subtle contrast halo (`stroke_width=2`) for improved separation from stars and linework
- kept constellation-name styling unchanged for this pass

Validation:

- targeted tests pass after aligning existing preset-based expectations:
	- `tests/test_cli.py`
	- `tests/test_render_catalog.py`

Generated comparison set:

- `generated/review/visual_pass1/`
- scope: `A2`, themes `paper`, `atlas`, `dark`, `ember`, `cyber`, `solarized_bright`
- chart families: `stereo_wide`, `polar_north`, `gnomonic_detail`
- output count: 18 renders (6 themes x 3 chart families)

Carry-forward questions for review:

- does halo thickness (`2`) feel right for both print and screen previews?
- should NGC label color be pushed further from star-label hue in each theme?
- should constellation-name labels also adopt halo, or remain flat for hierarchy?

#### 2026-04-12: Visual readability pass 2 (line hierarchy)

Objective:

- reduce line-driven clutter so stars and labels stay primary in dense fields

Implemented changes:

- projection-aware grid contrast scaling:
	- stereo: 70% coordinate alpha
	- polar: 62% coordinate alpha
	- gnomonic: 50% coordinate alpha
- reduced constellation dominance with projection-aware alpha on:
	- constellation border lines
	- constellation figure lines

Validation:

- targeted tests pass:
	- `tests/test_cli.py`
	- `tests/test_render_catalog.py`

Generated comparison set:

- `generated/review/visual_pass2/`
- scope: `A2`, themes `paper`, `atlas`, `dark`, `ember`, `cyber`, `solarized_bright`
- chart families: `stereo_wide`, `polar_north`, `gnomonic_detail`
- output count: 18 renders

Carry-forward questions for review:

- does gnomonic at 50% grid alpha still give enough orientation cues for print use?
- do constellation figures feel too quiet in stereo after alpha reduction?
- should border and figure alpha be unified or remain separately tuned?

#### 2026-04-13: Stereo preset acceptance pass (`A2`, `A1`, `A0`)

Objective:

- confirm that the current large-format stereo defaults are good enough to freeze for now before moving on to cross-projection review

Outcome:

- accepted the current stereo defaults for `A2`, `A1`, and `A0` as good enough for the current print-tuning pass
- confirmed that review renders should continue to land only under `generated/review/`
- cleaned up an accidental nested output folder created by passing a `generated/...` path directly to the CLI

Accepted stereo defaults now reflected in `starchart/presets.py`:

- `A2`: `factor=1.5`, `scaleR=1.0`, `mag=8.0`, `labelLimit=4.0`
- `A1`: `factor=1.0`, `scaleR=1.0`, `mag=10.0`, `labelLimit=7.0`
- `A0`: `factor=1.0`, `scaleR=1.0`, `mag=14.0`, `labelLimit=6.0`

Current stereo review status:

- `A4`: accepted for now
- `A3`: accepted for now
- `A2`: accepted for stereo
- `A1`: accepted for stereo
- `A0`: accepted for stereo

Confidence note:

- this closes the stereo-only portion of Phase 2 for now, but does not yet close polar or gnomonic validation for the same page sizes

### Phase 3: Named Render Profiles

Status: not started

Objective: separate paper size from chart density intent.

Proposed profile families:

- `atlas`
- `poster`
- `finder`

Expected responsibilities:

- choose label density
- choose object scale treatment
- choose default line widths
- optionally choose projection-specific tuning deltas

Exit criteria:

- page size answers “how large is the sheet”
- profile answers “how dense should the page feel”

### Phase 3.5: Deferred Future Projections

Status: deferred until current print preset review is accepted

Candidate projection additions that fit the current renderer architecture:

- azimuthal equidistant
	- good for distance-aware polar and local-sky charts
	- expected low implementation risk relative to current azimuthal code paths
- lambert azimuthal equal-area
	- useful where area preservation matters in wide-field charts
	- expected medium implementation risk
- orthographic
	- useful for globe-style presentation outputs and outreach visuals
	- expected low to medium implementation risk
- hammer-aitoff (later)
	- useful for full-sky maps
	- expected higher implementation risk due to full-sky wrapping and layout work

Out of scope for current phase:

- no projection additions before the current A0/A1/A2 preset and visual-readability review is closed
- no CLI/API surface expansion for new projections until at least one prototype projection has parity tests

### Phase 4: Square-Projection Page Layout

Status: not started

Objective: make `polar` and `gnomonic` truly page-aware instead of simply squaring the canvas.

Tasks:

- introduce the concept of a page area versus a plot area
- center square plot regions inside rectangular paper sizes
- decide how margins, copyright text, and labels should use the leftover page area
- update tests to reflect the new behavior explicitly

Exit criteria:

- a named page size means the same thing for all three projection types

### Phase 5: Documentation And Reference Workflows

Status: partially complete

Tasks:

- [x] keep `readme.md` aligned with the new CLI surface
- [ ] record recommended print commands for common sizes
- [ ] document theme intent and tradeoffs
- [x] document study-script usage for future tuning work

Exit criteria:

- future tuning sessions do not require rediscovering the intended workflow

## Recommended Next Session Start

Stereo defaults are good enough for now across `A4` through `A0`. The next session should validate the same pages across the remaining chart families before starting named profiles.

Suggested sequence:

1. Review `generated/review/visual_pass1/` and score halo readability plus star/NGC label distinction by theme.
2. Review `generated/review/visual_pass2/` against pass 1 and score grid readability vs clutter for each projection.
3. Run a focused `polar_north` confirmation pass for `A2`, `A1`, and `A0` with current defaults and a small theme set (`paper`, `atlas`, `dark`).
4. Run the same focused confirmation pass for `gnomonic_detail`.
5. Decide whether halo width stays at `2` or needs a micro-pass at `1` after the cross-projection review.
6. If needed, tune only `star_label` and `ngc_label` theme values and regenerate the same `A2` pass for direct comparison.
7. Keep `PAGE_RENDER_DEFAULTS` unchanged unless at least two chart families disagree with the accepted stereo settings for a given size.
8. If polar and gnomonic remain acceptable, move to Phase 3 named render profiles.

## Study Workflow

Use the study runner to generate repeatable batches instead of manually assembling commands.

Example dry run:

```bash
python scripts/generate_preset_study.py --page-sizes A4 A3 A2 --themes paper atlas dark --dry-run
```

Example real run for a smaller review set:

```bash
python scripts/generate_preset_study.py --page-sizes A3 A2 --themes paper atlas dark --charts stereo_wide polar_north gnomonic_detail --label-offsets -0.5 0 0.5 --scale-offsets -0.25 0 0.25
```

Expected output count for that command:

- `162` images total

Outputs land under:

- `generated/review/`

Output hygiene rule:

- non-dry runs clear the selected review output folder before rendering so each run produces a clean set
- keep review artifacts under `generated/review/` (including optional subfolders such as `generated/review/visual_pass1/`)

Current best use of this script:

- explore `labelLimit` and `scaleR` around the seeded per-page defaults
- compare theme readability without changing unrelated geometry defaults
- gather evidence before editing `PAGE_RENDER_DEFAULTS`

## Decisions Still Open

- whether `mag` should vary by page size by default
- whether named render profiles should be introduced before or after tuning the current page defaults
- how much of the page should be reserved as margin for square projections

## Deferred Research Topics

### Solar System Objects (Planets, Minor Planets, Asteroids)

Status: research required

Questions to answer before implementation:

- **Ephemeris source**: what is the best available Python-accessible ephemeris for planet positions?
  - Options to evaluate: `astropy` (built-in ERFA/SOFA), `skyfield` (JPL DE440/DE421 kernels), `ephem` (legacy), direct VSOP87 implementation
  - Criteria: license, accuracy at chart scales, install footprint, offline-capable
- **Object scope**: which bodies should be supported in a first pass?
  - Major planets: Mercury through Neptune (high value, well-determined orbits)
  - Moon: useful for finder charts, but fast-moving — epoch must be exact
  - Pluto / dwarf planets: lower priority
  - Named asteroids and minor planets: likely deferred; requires MPC or SPICE kernel
- **Data model**: how are solar system objects represented at render time?
  - They are defined by a computed (RA, Dec, magnitude, angular diameter) at a specific JD
  - Different from catalog stars: positions must be recomputed per chart date, not stored in a static cache
  - Need a `SolarSystemObject` or similar model alongside the existing `StarRecord` and `NGCObject`
- **Integration point**: where in the render pipeline do ephemeris objects enter?
  - Natural fit: alongside NGC objects in `render_catalog.py` after catalog load
  - The query region test (within FOV) would apply the same way as for NGC objects
  - Labels and symbols would need a new visual treatment (planetary disk symbol, magnitude-based size)
- **Date input**: planets require a chart date (JD or calendar date), which is related to but separate from the epoch-year feature
  - `--date` CLI param (ISO date string, default today) is the obvious surface
  - This is compatible with the planned `--epoch` parameter but serves a different purpose: `--epoch` moves star positions; `--date` places solar system objects

Suggested first research task:

1. Compare `skyfield` vs `astropy.coordinates.get_body` for Mercury–Neptune position accuracy and API simplicity.
2. Determine if an offline-capable option exists without requiring large kernel downloads at render time.
3. Prototype a `get_planet_positions(date, ra_center, dec_center, fov)` function that returns `[(name, ra, dec, vmag), ...]` for planets within the FOV.
4. Decide whether to integrate into the existing CLI and catalog pipeline or treat as an optional overlay module.
- whether dark mode should eventually use slightly different default font or line widths for print readability

## Risks To Watch

- A0 and A1 jobs may become memory-heavy if defaults drift upward
- dark mode may need projection-specific or print-specific contrast adjustments
- square projections will remain slightly conceptually inconsistent until plot-area layout is introduced
- too many preset combinations can make the system hard to explain if profile and page-size responsibilities are not kept separate

## Definition Of Done

This track is complete when:

- named page sizes produce reviewed printable defaults
- manual overrides remain available and predictable
- themes are stable and intentionally documented
- stereo, polar, and gnomonic all have a clear page-layout story
- the study workflow is repeatable and documented for future adjustments