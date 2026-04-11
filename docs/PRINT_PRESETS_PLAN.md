# Print Presets And Themes Plan

Last updated: 2026-04-11
Status: In progress

## Goal

Add a print-oriented preset system that makes the renderer practical for named paper sizes, visual themes, and future default-tuning work without forcing users to hand-tune page geometry, scale factors, and font sizes for every chart.

The target user experience is:

- choose a page size such as `A0`, `A1`, `A2`, `A3`, or `A4`
- choose a theme such as `paper`, `atlas`, or `dark`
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
- theme definitions for `paper`, `atlas`, and `dark`
- renderer theme plumbing in `starchart/render.py`
- manual CLI overrides still take precedence over page-size defaults
- `scripts/generate_preset_study.py` for repeatable comparison batches
- preset-study batching for orientation-aware output naming and output grouping under `generated/preset_studies/`

Validated outcomes so far:

- parser and preset precedence are covered by tests
- landscape page orientation parsing is covered by tests
- the renderer passes the full automated suite after the feature landed
- a real preview render succeeded with `--page-size A3 --theme dark`

Not implemented yet:

- no reviewed second-pass tuning update has been applied to `PAGE_RENDER_DEFAULTS`
- no named render-profile layer exists yet beyond page size plus theme
- no page-area versus plot-area layout model exists for square projections
- no per-page default for `mag` has been introduced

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
- paper, atlas, and dark themes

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

Status: ready to resume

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

Resume with Phase 2.

Suggested sequence:

1. Run a small portrait study batch for `A3` and `A2` across `paper`, `atlas`, and `dark`.
2. Review stereo, polar, and gnomonic outputs side by side, with special attention to square-projection use of rectangular pages.
3. Adjust the seeded defaults in `starchart/presets.py` only if the review shows clear improvement rather than taste-only drift.
4. Decide whether `mag` should also become part of the per-page default table.
5. If the review exposes repeated intent patterns, decide whether Phase 3 profiles should start before broader default churn.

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

Outputs land under:

- `generated/preset_studies/`

Current best use of this script:

- explore `labelLimit` and `scaleR` around the seeded per-page defaults
- compare theme readability without changing unrelated geometry defaults
- gather evidence before editing `PAGE_RENDER_DEFAULTS`

## Decisions Still Open

- whether `mag` should vary by page size by default
- whether named render profiles should be introduced before or after tuning the current page defaults
- how much of the page should be reserved as margin for square projections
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