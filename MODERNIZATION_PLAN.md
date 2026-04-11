# Starchart Modernization Plan

Last updated: 2026-04-11
Status: Complete

## Confirmed Scope Decisions

Captured from the original developer on 2026-04-11.

### Required First-Pass User Options

Preserve these options in the first modernization pass:

- `type`
- `ra`
- `dec`
- `mag`
- `labels`
- `grid`
- `borders`
- `figures`
- `names`
- `ngc_max`
- `show_hip`

### Compatibility Decisions

- [x] Keep all three projections in scope: stereo, polar, and gnomonic
- [x] Target a close visual match rather than pixel-identical output
- [x] Treat `data/tycho2_abbr_new2.dat` as the canonical renderer input
- [x] Use a bundled-plus-fallback font strategy
- [x] Defer query and queryonly workflows from the first pass
- [x] Allow lower-priority flags to be removed or deferred if clearly documented
- [x] Optimize for balanced maintainability and performance rather than speed-at-all-costs

### Regression Targets

Use these chart families as the first-pass visual regression targets:

- stereo atlas charts
- polar charts
- gnomonic finder charts

Reference commands:

- use `scripts/generate_regression_charts.py` as the cross-platform regression entrypoint
- the old `generate_charts.bat` command set has been retired after its examples were moved into the regression workflow

## Goal

Modernize this repository from a legacy Python 2, script-oriented codebase into a maintainable Python 3 project that:

- runs on macOS, Linux, and Windows
- has a reproducible setup and documented dependencies
- preserves chart output behavior while fixing known correctness issues
- has a clear data-preparation workflow
- includes enough tests and automation to support safe future changes

## Current State Summary

The repository currently has one package-based rendering entrypoint in `starchart/app.py` and a now-retired set of one-off ingestion utilities that originally lived in `utils/`. The codebase is documented as Python 2.7-based and contains several modernization blockers:

- legacy data-preparation assumptions that were previously captured in retired `utils/` scripts
- no automated tests
- no CI or linting
- historical evidence of an embedded database credential in the retired utility area
- remaining structural concentration in the render orchestration code despite the new shared `starchart` helpers

## Guiding Principles

- Fix correctness and portability first.
- Keep behavior stable while refactoring.
- Prefer small, testable steps over a rewrite.
- Separate rendering, projection math, data loading, and CLI concerns.
- Treat data-generation scripts as part of the product, not disposable helpers.

## Known High-Priority Issues

### Critical

- [x] Fix the gnomonic projection logic in `chart.py`
- [x] Fix the south polar branch bug around `Decimal-80`
- [x] Replace Windows-specific font loading with cross-platform font discovery or bundled fonts
- [x] Remove plaintext credentials from the retired `utils/` area

### Important

- [x] Migrate the renderer to a supported Python 3 runtime
- [x] Retire the obsolete `utils/` scripts instead of migrating them
- [x] Replace deprecated Pillow font sizing calls
- [x] Centralize filesystem paths for data and output files
- [x] Add at least smoke-test coverage for chart generation
- [x] Ensure rendered canvas size respects page dimensions and the `factor` parameter

## Modernization Phases

## Phase 0: Baseline And Safety Net

Objective: establish a known baseline before changing behavior.

Tasks:

- [x] Record current sample commands that are expected to work
- [x] Preserve a few reference output images for visual comparison
- [x] Document required input data files and where they come from
- [x] Confirm which utility scripts are still part of the real workflow
- [x] Remove accidental repository noise such as `.DS_Store`

Exit criteria:

- A developer can identify the required data inputs and the expected output examples
- There is a minimal reference set for regression checking

## Phase 1: Runtime Upgrade And Portability

Objective: make the existing renderer run reliably on Python 3 and non-Windows systems.

Tasks:

- [x] Choose target runtime: Python 3.11 or 3.12
- [x] Add project metadata in `pyproject.toml`
- [x] Declare Pillow as an explicit dependency
- [x] Add a virtual-environment-friendly setup path
- [x] Replace hard-coded Windows font paths in `chart.py`
- [x] Ensure data files are resolved from the repository root, not the current working directory
- [x] Replace Python 2 syntax in the renderer
- [x] Verify that a simple chart can be generated on macOS

Exit criteria:

- The main chart command runs under Python 3 in this workspace
- Font loading and file lookup do not depend on Windows-specific paths

## Phase 2: Correctness Fixes

Objective: fix known bugs before refactoring.

Tasks:

- [x] Repair gnomonic projection math and horizon filtering
- [x] Fix the south polar declination branch
- [x] Audit coordinate transforms for each projection type
- [x] Verify label placement with the current Pillow API
- [x] Ensure output canvas sizing matches projection scaling for page size and `factor`
- [x] Replace magic values with named constants where they affect rendering logic

Exit criteria:

- Projection functions have direct tests
- Known runtime failures in chart generation are gone

## Phase 3: Structure The Application

Objective: split the monolithic script into maintainable modules.

Target structure:

- `src/starchart/cli.py`
- `src/starchart/render.py`
- `src/starchart/projections.py`
- `src/starchart/catalog.py`
- `src/starchart/models.py`
- `src/starchart/resources.py`

Tasks:

- [x] Extract argument parsing from `chart.py`
- [x] Extract projection math into a dedicated module
- [x] Extract star and NGC parsing/loading into dedicated modules
- [x] Replace global state with explicit settings objects
- [x] Introduce `dataclass` models for chart settings and catalog entries
- [x] Promote the package entrypoint and remove the root-level `chart.py` compatibility file

Progress note:

- shared catalog parsing, constants, and runtime binary helpers now live in `starchart/catalog.py`
- `starchart/app.py`, `scripts/build_runtime_catalog.py`, and `scripts/benchmark_storage.py` already reuse those shared helpers
- projection formulas and screen transforms now live in `starchart/projections.py`, with `starchart/app.py` calling into a shared projection context instead of keeping the math inline
- star and NGC loading now live in `starchart/render_catalog.py`, with `starchart/app.py` delegating runtime catalog parsing instead of inlining record decoding and coordinate assembly
- CLI parsing and output-path normalization now live in `starchart/cli.py`, while font/output helpers live in `starchart/resources.py`
- render-time mutable state is now carried through an explicit runtime object instead of module globals, and star/NGC render records now use dataclasses from `starchart/models.py`
- CLI parsing now returns a `ChartSettings` dataclass instead of a mutable `argparse.Namespace`, so render/query code depends on explicit settings fields rather than ad hoc parser output
- constellation border, figure, and name file loaders now live in `starchart/sky_data.py`, further reducing direct file I/O inside `starchart/app.py`
- render canvas creation now applies the same page-size and `factor` scaling assumptions used by the projection transforms, preventing clipped top-left-only output on scaled charts
- polar transforms now center on the factor-scaled canvas the same way stereo and gnomonic do, avoiding projection-family-specific factor drift
- the projection audit corrected three remaining transform issues: stereographic charts now honor non-equatorial declination centers, polar charts now rotate around the requested RA center, and gnomonic transforms now use canvas height for vertical centering
- render-time constants that materially affect chart layout now live as named values in `starchart/render.py` instead of being repeated inline across NGC markers, guide lines, grid ticks, and label search behavior
- regression renders from the latest code are being written under `generated/regression/`, and `generated/` is ignored by Git so validation artifacts do not pollute the repository
- the active CLI surface is now `python -m starchart` or the installed `starchart` console script, with the root-level `chart.py` file removed

Exit criteria:

- Rendering logic is callable from modules, not only through one script
- Most legacy globals have been removed from the application entrypoint

## Phase 4: Rebuild The Data Pipeline

Objective: turn legacy helper scripts into a documented, maintainable ingestion workflow.

Retired legacy scripts:

- former `utils/process_tycho.py`
- former `utils/process_flat.py`
- former `utils/create_xref.py`
- former `utils/create_hip_hd_xref.py`
- former `utils/strip_blanks.py`
- former `utils/remove_blanks.py`
- former `utils/format.py`
- former `utils/generate_sql_from_format.py`

Tasks:

- [x] Decide which legacy scripts are still needed
- [x] Delete or archive dead experimental scripts such as `utils/reg.py`
- [x] Remove the retired `utils/testcon.py` credential source from the repository
- [x] Retire the obsolete `utils/` directory instead of migrating retained scripts
- [x] Benchmark data-loading approaches: CSV parsing vs NoSQL lookup vs compact binary files
- [x] Measure cold-start and repeated-run performance for each approach against representative chart queries
- [x] Decide whether the project should stay file-based, adopt a local database, or generate binary assets
- [x] Document the end-to-end catalog generation process

Exit criteria:

- A new developer can reproduce derived data artifacts from documented inputs
- No active utility script requires Python 2 because the legacy utility directory has been retired

## Data Storage Evaluation

As part of modernization, explicitly evaluate whether a NoSQL database would outperform direct file parsing and whether either option is better than compact binary assets.

### Options To Compare

- Current-style delimited text parsing from CSV or pipe-delimited files
- Local NoSQL store for indexed lookup, such as SQLite alternatives are not NoSQL, so compare against document or key-value stores only if there is a strong operational reason
- Preprocessed compact binary files designed for direct loading into memory

### Expected Performance Characteristics

CSV or delimited text:

- simplest to inspect and regenerate
- usually the slowest option at runtime because parsing text and converting numbers is expensive
- acceptable for offline preprocessing and small datasets
- likely to remain slower than binary for repeated full-catalog scans

NoSQL database:

- may be faster than CSV for selective indexed queries such as object lookup by identifier, region, or magnitude band
- often slower than a well-designed binary format for sequential bulk scans used during full chart rendering
- adds operational complexity, database files, indexing strategy, and dependency overhead
- most valuable if the workload becomes highly interactive and query-driven rather than batch rendering

Compact binary assets:

- expected to be the fastest option for bulk loading and repeated render passes because parsing overhead is minimized
- usually smaller on disk and faster to transfer than text formats
- less human-readable, so preprocessing and schema documentation become mandatory
- best fit when the renderer repeatedly scans a large catalog to filter visible objects

### Working Hypothesis

For the Python modernization track, expected performance is:

1. Compact binary assets will likely be fastest for full chart generation.
2. NoSQL may beat CSV for targeted lookup workflows, but not necessarily for whole-sky filtering scans.
3. CSV or pipe-delimited text will remain the simplest baseline but likely the slowest in steady-state rendering.

### Decision Criteria

- startup latency for one chart render
- total render time across representative chart types
- repeated render performance in the same process
- disk footprint of prepared assets
- implementation complexity and maintenance burden
- portability and setup cost for future users

### Deliverable

Produce a short benchmark note during Phase 4 that records:

- dataset size used in the comparison
- hardware and runtime used
- measured timings for CSV, NoSQL, and binary approaches
- final recommendation with rationale

### Latest Benchmark Results

Full-catalog results captured on 2026-04-11 using `scripts/benchmark_storage.py` against all 2,557,496 rows in `data/tycho2_abbr_new2.dat`.

Render-style full scan with magnitude limit 8.0:

- CSV scan: 1.896 seconds average across 2 runs
- binary scan: 0.661 seconds average across 2 runs
- binary speedup over CSV: about 2.9x

Targeted identifier lookup with 25 sampled keys across the full catalog:

- CSV lookup by repeated scan: 19.718 seconds
- key-value lookup via `dbm`: 0.029 seconds
- key-value speedup over CSV: about 680x

Current recommendation from measured results:

1. Use compact binary data for render-time bulk scans.
2. Use an indexed key-value or NoSQL-style store only for targeted search and lookup workflows.
3. Keep CSV or pipe-delimited text as an import or debug format, not the primary runtime format.

Benchmark artifacts are stored under `generated/benchmarks/`.

## Phase 5: Testing And Automation

Objective: add enough automation to make future changes safe.

Tasks:

- [x] Add `pytest`
- [x] Add projection unit tests
- [x] Add catalog parsing tests
- [x] Add a smoke test that renders a small chart image
- [x] Cover stereo RA, polar, and gnomonic smoke paths
- [x] Add linting and formatting tools
- [x] Add CI for at least one Unix runner; optionally also Windows
- [x] Add pre-commit hooks if the repo becomes actively developed again

Exit criteria:

- Automated checks run locally and in CI
- Core rendering math is covered by tests

## Phase 6: Documentation And Usability

Objective: make the project understandable and easy to resume later.

Tasks:

- [x] Rewrite `readme.md` for Python 3
- [x] Add setup instructions for macOS, Linux, and Windows
- [x] Replace `generate_charts.bat` with a cross-platform documented workflow
- [x] Add examples for stereo, polar, and gnomonic charts
- [x] Document data provenance and current redistribution constraints
- [x] Add a troubleshooting section for fonts, data paths, and performance

Exit criteria:

- A future return to the repo does not require reverse-engineering the workflow again

## Cleanup Pass

Objective: remove obsolete files, generated noise, and dead compatibility leftovers once replacement paths are proven.

Tasks:

- [x] Remove the retired `utils/` directory after confirming it is unused
- [x] Delete credential-bearing legacy helper files instead of preserving sanitized dead code
- [x] Remove repository noise such as stray `.DS_Store` files and Python cache directories from the workspace
- [x] Remove dead helper code and unused constants discovered during modular extraction
- [x] Review the root directory for files that should be archived, documented, or deleted after the README rewrite
- [x] Move the bundled font asset out of the repository root and into a package-scoped asset path

Exit criteria:

- The active repository tree contains only current runtime code, current scripts, test assets, and intentional reference material
- Obsolete paths are either deleted or explicitly documented as historical references

Root directory review status:

- keep `pyproject.toml`, `readme.md`, and the active planning documents at the repository root
- move bundled runtime assets such as `RobotoMono-Regular.ttf` into package-scoped asset folders
- use the package entrypoint (`python -m starchart` or installed `starchart`) instead of a root-level script file
- retire root-only workflow files such as `generate_charts.bat` once a cross-platform replacement exists
- keep `data/doubles.txt` and `data/doubles2.txt` for now as possible future inputs for double-star rendering

## Recommended Order Of Work

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 5 for a minimal test harness
6. Phase 4 cleanup of legacy utils
7. Phase 6

Reasoning:

- Correctness and portability problems should be fixed before reorganizing files.
- A small shared package and binary runtime path are now in place, so the next highest-value work is to continue modular extraction out of `chart.py`.
- Minimal tests should be added before larger refactors spread beyond catalog handling.
- Utility-script cleanup is easier once the runtime, binary path, and module boundaries are more stable.

## Risks To Watch

- Rendering output may drift subtly during Pillow and font updates
- Some generated data files may not be reproducible without external source catalogs
- Refactoring too early could hide projection bugs instead of fixing them
- The repo may contain scripts that are no longer used but still encode important data assumptions
- A database-backed approach may add complexity without outperforming binary assets for bulk rendering

## Definition Of Done

The modernization effort is complete when:

- the project runs on Python 3 without Python 2 compatibility assumptions
- charts can be generated on macOS in this workspace
- cross-platform font and data path handling are in place
- the main rendering flow has automated coverage
- the data pipeline is documented and either modernized or intentionally retired
- the README reflects the real current workflow

## Work Log

### 2026-04-10

- Initial repository review completed
- Created modernization plan document
- Identified top issues: projection correctness, Windows-only font paths, Python 2 utilities, missing packaging/tests, embedded credential

### 2026-04-11

- Confirmed first-pass compatibility scope with the original developer
- Added `pyproject.toml` with Python 3.11+ and Pillow dependency metadata
- Updated the renderer for Python 3 runtime compatibility on macOS
- Replaced Windows-only font loading with bundled-plus-fallback font resolution
- Switched renderer data loading to repository-relative paths
- Fixed the south polar declination bug
- Fixed the gnomonic projection denominator and visibility filtering path
- Replaced deprecated Pillow text sizing with a compatible helper
- Validated stereo, south polar, and gnomonic chart generation with the local `.venv`
- Redirected generated images into the `generated/` subfolder
- Moved helper scripts into `scripts/` to keep the repository root cleaner
- Added `scripts/generate_regression_charts.py` to reproduce full-sky RA, polar, and gnomonic regression outputs
- Added `scripts/benchmark_storage.py` to scaffold CSV scan, binary scan, and key-value lookup benchmarks
- Ran full-catalog storage benchmarks and recorded the initial recommendation: binary for render scans, indexed key-value lookup for targeted search
- Added `scripts/build_runtime_catalog.py` and started wiring the renderer to support a runtime binary catalog cache
- Built a full runtime binary cache in `generated/catalogs/tycho2_abbr_new2.bin`
- Validated render-time binary loading in the renderer; the binary smoke render was faster than the text smoke render on the same command
- Extracted shared catalog constants and binary/text helpers into the `starchart` package for reuse across the renderer, builder, and benchmark tooling
- Refactored the renderer, `scripts/build_runtime_catalog.py`, and `scripts/benchmark_storage.py` to share catalog helpers via `starchart/catalog.py`
- Extracted projection math and transforms into `starchart/projections.py`
- Added `pytest` configuration and direct projection unit coverage in `tests/test_projections.py`
- Validated the projection refactor with `pytest` and a gnomonic smoke render through the CLI entrypoint
- Extracted star and NGC loading into `starchart/render_catalog.py`
- Added focused loader coverage in `tests/test_render_catalog.py` for label fallback and coordinate parsing behavior
- Validated the loader refactor with `pytest` and a second gnomonic smoke render through the CLI entrypoint
- Extracted CLI parsing into `starchart/cli.py` and runtime font/output helpers into `starchart/resources.py`
- Added parser coverage in `tests/test_cli.py` and an automated tiny-catalog render smoke test in `tests/test_chart_smoke.py`
- Fixed the query path to use shared NGC coordinate helpers after the loader extraction
- Validated the CLI/resource refactor with `pytest` and a third gnomonic smoke render through the CLI entrypoint
- Replaced remaining font and progress globals in the entrypoint with an explicit runtime object passed through the render path
- Added dataclass render models in `starchart/models.py` and updated loader and drawing code to use structured render records
- Validated the runtime/dataclass refactor with `pytest` and a fourth gnomonic smoke render through the CLI entrypoint
- Added a `ChartSettings` dataclass and updated `starchart/cli.py` to construct settings objects directly from parsed CLI values
- Fixed NGC query progress reporting after the earlier settings/runtime refactors
- Extracted boundary, figure, and constellation-name file loading into `starchart/sky_data.py`
- Added focused sky-data parsing coverage in `tests/test_sky_data.py`
- Fixed a canvas sizing regression where output images ignored the `factor` parameter even though projection transforms used it
- Added smoke-test coverage that asserts output image dimensions scale with page size and `factor`
- Expanded smoke coverage to include representative stereo RA charts and a polar chart alongside the gnomonic path
- Fixed a polar-specific scaling inconsistency where `factor` affected radius but not canvas centering
- Restored automatic creation of missing output directories before saving generated charts
- Generated and retained a reference chart set under `generated/regression/` from the latest code
- Removed the obsolete `utils/` directory after confirming it is no longer used in the current renderer or data workflow
- Eliminated the last credential-bearing utility by deleting the retired utility area from the repository
- Removed dead helper code from the render entrypoint and performed a workspace cleanup pass over cache and Finder noise
- Moved the bundled Roboto Mono font from the repository root into `starchart/assets/fonts/` so runtime assets no longer clutter the base folder
- Removed the root-level `chart.py` compatibility file and switched the project to package-first execution via `python -m starchart`
- Retired `generate_charts.bat` after promoting `scripts/generate_regression_charts.py` as the cross-platform regression workflow
- Added `docs/DATA_WORKFLOW.md` to document the active data inputs, generated artifacts, current runtime flow, and known provenance gaps
- Added Ruff-based lint and formatting configuration, plus a GitHub Actions CI workflow for lint and pytest on Unix
- Retained `data/doubles.txt` and `data/doubles2.txt` as explicitly documented future-feature candidates instead of treating them as immediate cleanup targets
- Extracted terminal output helpers into `starchart/terminal.py`, query flow into `starchart/query.py`, and draw orchestration into `starchart/render.py` so `starchart/app.py` is closer to a package entrypoint than a monolith
- Moved Bayer and Flamsteed name normalization into `starchart/naming.py` and added direct tests for the standalone query and naming modules
- Fixed remaining projection transform defects: stereographic declination centering, polar RA rotation, and gnomonic vertical centering
- Added focused regression coverage for the corrected projection behavior and extracted render-time magic values into named constants
- Added `.pre-commit-config.yaml`, documented local hook usage, and validated `python -m pre_commit run --all-files`
- Re-validated the current regression polar outputs and rendered a fresh `generated/regression/north.png` from the package entrypoint
- Closed the tracked modernization checklist after final status, documentation, and repo-memory cleanup

## Post-Modernization Follow-Ups

The modernization pass is complete. If development resumes later, the remaining optional follow-up work is:

1. Decide whether the retained doubles files should feed a restored double-star rendering feature.
2. Tighten data provenance and redistribution documentation if the bundled catalogs will be published.
3. Treat `WEB_PORT_PLAN.md` as a separate new project rather than part of the completed Python modernization track.

## Related Plans

- Python preservation and modernization: this document
- Browser rewrite alternative: `WEB_PORT_PLAN.md`

If the browser path becomes the preferred direction, use `WEB_PORT_PLAN.md` as the active plan and keep this file focused on the Python codebase.