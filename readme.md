# Starchart

Python 3 star chart renderer with eight projections, PNG export, and a local browser interface.

## Current Status

- runtime target: Python 3.11+
- supported projections: `stereo`, `polar`, `gnomonic`, `orthographic`, `aitoff`, `mollweide`, `azeq`, `mercator`
- active entrypoint: `python -m starchart`
- optional installed console script: `starchart`
- browser server: `python -m starchart.web`
- generated outputs and benchmark artifacts are written under `generated/`

The old root-level `chart.py` and `generate_charts.bat` workflows have been retired. The package entrypoint and the scripts under `scripts/` are now the supported surfaces.

## Setup

### macOS / Linux

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

### Windows PowerShell

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

Install the local git hooks for automatic checks before commits:

```bash
python -m pre_commit install
```

## Basic Usage

### Browser interface

Start the local web server from the repository after completing setup.

```bash
python -m starchart.web
```

Open the URL printed in the terminal. Starchart uses port 8000 when available and lets the operating system choose a free port if 8000 is in use. Use `--port 8001` for a fixed port or `--port 0` to always choose an available port.

The server binds to `127.0.0.1`. For a reverse proxy such as a named Tailscale Service, pass its exact HTTPS origin and use the same fixed local port as the proxy target.

```bash
python -m starchart.web --port 8001 --public-origin https://starchart.example.ts.net
```

Replace the example hostname with the Service URL from Tailscale. Limit proxy access to trusted users who should be able to browse the saved charts and run renders.

The form opens with A4 screen settings for a dark Mollweide chart. The preview opens the latest saved browser render, or generates a chart using those defaults on the first visit. Expand the settings sections to configure projection, output, layers, labels, fonts and catalogue options. Automatic fields follow the renderer's defaults for the selected presets. To centre a chart on a catalogue match, enter a search term and clear **Search without rendering**.

Drag the preview to pan and use the mouse wheel, trackpad pinch or zoom buttons to zoom. **Fit** recentres the whole chart and **100%** shows actual size. With the preview focused, use the arrow keys to pan and the plus and minus keys to zoom.

On phones, use the bottom navigation to switch between **Preview**, **Settings** and **Library**. Generating a chart returns to the preview automatically.

The browser saves each render under `generated/web/` and builds the PNG filename from the resolved render settings. Open **Library** to browse PNGs already in `generated/` or **Open PNGs** to preview images stored elsewhere on your device.

### Command line

Show CLI help:

```bash
python -m starchart --help
```

Example stereographic chart:

```bash
python -m starchart --type stereo --ra 6 --dec 0 --mag 6 --out smoke/stereo.png
```

Example north polar chart:

```bash
python -m starchart --type polar --dec 90 --mag 6 --factor 1 --out smoke/polar_north.png
```

Example gnomonic finder chart:

```bash
python -m starchart --type gnomonic --ra 3.8 --dec 24 --fov 10 --mag 6 --out smoke/gnomonic.png
```

Example printable chart using a named page size and theme:

```bash
python -m starchart --page-size A2 --theme atlas --type stereo --ra 6 --dec 0 --mag 9 --out print/stereo_a2_atlas.png
```

Generate a screen-resolution all-sky chart or centre a finder chart on a catalogue match:

```bash
python -m starchart --type mollweide --page-size A4 --target screen --theme dark --out screen/mollweide.png
python -m starchart --type gnomonic --page-size A4 --target screen --fov 10 --query N1976 --ngc --no-queryonly --out screen/orion.png
```

If you install the package, you can replace `python -m starchart` with `starchart` in the examples above.

## CLI Parameters

### Projection and catalogue

| Parameters | Behavior |
| --- | --- |
| `--type` (`-t`) | Projection. Use `stereo`, `polar`, `gnomonic`, `orthographic`, `aitoff`, `mollweide`, `azeq`, or `mercator`. Defaults to `stereo`. |
| `--ra` (`-r`), `--dec` (`-d`) | Chart centre in right ascension hours and declination degrees. Defaults to 6h and 0°. Use `--dec 90` or `--dec -90` for polar charts. |
| `--fov` (`-f`) | Gnomonic field of view in degrees. Defaults to 5°. |
| `--mag` (`-m`), `--ngc-max` | Faintest stellar and NGC object magnitudes to render. Defaults to 9 for each without a page-size preset. |
| `--catalogue` (`-c`), `--catalog-format` | Specify a catalogue path and choose `auto`, `text`, or `binary` for rendering. `auto` uses the binary cache when available. |
| `--epoch` | Target epoch year for proper-motion propagation. Defaults to 2026.0. Requires catalogue proper-motion data. |
| `--query` (`-q`), `--process` (`-p`), `--ngc` (`-n`) | Search the catalogues, stop after the first match, or search only NGC/IC objects. Star searches read the text catalogue. |
| `--queryonly`, `--no-queryonly` | A query prints matches by default. Use `--no-queryonly` to also render a chart centred on the first match. |
| `--filter` | Legacy flag. The renderer clips stars outside the canvas during catalogue loading. |

### Output and presets

| Parameters | Behavior |
| --- | --- |
| `--out` | Write a PNG. Relative paths go under `generated/`. Absolute paths are used as supplied. |
| `--page-size`, `--orientation` | Choose A0, A1, A2, A3, or A4, with `portrait` or `landscape`. With a page size selected, Starchart uses the projection's default orientation unless you specify one. |
| `--target`, `--dpi` | The default `print` target uses 300 DPI. The `screen` target uses 144 DPI and a canvas multiplier of 1. Explicit `--dpi` and `--factor` values take precedence. |
| `--width` (`-W`), `--height` (`-H`) | Chart dimensions in inches. Defaults to 8.27 by 11.69 without a page-size preset. |
| `--factor` (`-F`), `--scaleR` (`-S`) | Scale the canvas or drawn objects, respectively. Canvas pixels along each axis equal inches × DPI × factor, rounded down. |
| `--theme` | Choose `atlas`, `atlas_transparent`, `cyber`, `dark`, `daylight_blueprint`, `daylight_blueprint_transparent`, `ember`, `lagoon`, `noir_neon`, `paper`, `paper_transparent`, `solarized_bright`, `sunset_pop`, or `volcano`. Defaults to `paper`. |
| `--log-level` | Choose `CRITICAL`, `ERROR`, `WARNING`, `INFO`, or `DEBUG`. Defaults to `INFO`. |

A page-size preset supplies dimensions, magnitude and label cutoffs, catalogue selection, object scale, typography, and line widths. Explicit options override the corresponding defaults.

### Layers, labels, and typography

| Parameters | Behavior |
| --- | --- |
| `--labels`, `--grid`, `--borders`, `--figures`, `--names` | Draw object labels, the coordinate grid, constellation boundaries, figure lines, and constellation names. Use the corresponding `--no-…` flag to disable a layer. |
| `--legend`, `--scale-bar` | Show the symbol legend and angular scale. Use `--no-legend` or `--no-scale-bar` to disable them. |
| `--star-label-mode` | Choose `priority`, `proper`, `bayer`, `flamsteed`, `hipparchos`, `tycho`, or `none`. Use `hipparchos` to select HIP identifiers. The CLI still accepts the legacy `--show-hip` flag. |
| `--labelLimit` (`-l`), `--ngc-label-limit`, `--rmax` | Set stellar and NGC label magnitude cutoffs and the maximum label-placement search distance. |
| `--ngc-types` | Comma-separated object types. Choose from `galaxy`, `open_cluster`, `globular`, `planetary_nebula`, `nebula`, and `star_group`. The default includes all types. |
| `--highlight-messier`, `--common-names` | Tint Messier objects and include common names in deep-sky labels. |
| `--galactic-equator`, `--fov-circle` | Draw the galactic equator or a circle at the chart centre. Set the circle diameter in degrees. Zero hides the circle. |
| `--show-variables`, `--star-colors`, `--show-pm-trails` | Mark variable stars, tint stars using B−V data, and draw proper-motion trails where the catalogue provides the required data. |
| `--con-font`, `--bayer-font`, `--hip-font`, `--ngc-font` | Explicit font sizes in pixels. |
| `--con-font-pt`, `--bayer-font-pt`, `--hip-font-pt`, `--ngc-font-pt` | Set the preset-style font sizes. Values are rounded to whole pixels without DPI scaling. An explicit pixel option takes precedence. |
| `--figure-line-width`, `--con-line-width`, `--ecliptic-line-width`, `--tick-width` | Set line widths in pixels. |
| `--ecliptic-date-interval` | Label Sun dates every N degrees along the ecliptic. Zero disables the date labels. |

The CLI also accepts underscore aliases for some options, such as `--catalog_format`. Pass `--help` for the complete alias list.

## Regression Workflow

Cross-platform regression chart generation now lives in:

- `scripts/generate_regression_charts.py`

Run it with:

```bash
python scripts/generate_regression_charts.py
```

This writes the current regression set under `generated/regression/`.

To generate comparison batches for page-size and theme tuning, use:

```bash
python scripts/generate_preset_study.py --page-sizes A4 A3 A2 --themes paper atlas dark --dry-run
```

Remove `--dry-run` to execute the generated study commands. Outputs are written under `generated/review/` by default, and the selected review folder is cleared on each non-dry run.

The full-set and projection-preset scripts support `--targets print screen` for comparing render profiles:

```bash
python scripts/generate_full_set.py --page-sizes A4 --themes paper dark --targets print screen --dry-run
```

## Runtime Catalog Workflow

Build the optional binary runtime catalog cache:

```bash
python scripts/build_runtime_catalog.py
```

This produces a binary catalog under `generated/catalogs/` that can be used for faster render-time star loading.

To build a proper-motion-aware runtime cache from the full Tycho-2 catalog:

```bash
python scripts/build_runtime_catalog.py --catalogue data/tyc_catalog.dat
```

This writes `generated/catalogs/tyc_catalog_with_suppl.bin`, including proper-motion values and any available Tycho-2 supplements.

## Tests

Run the current automated suite with:

```bash
python -m pytest
```

## Lint And Format

Check lint:

```bash
python -m ruff check .
```

Check formatting:

```bash
python -m ruff format --check .
```

Apply formatting:

```bash
python -m ruff format .
```

Run the configured git hooks across the repository:

```bash
python -m pre_commit run --all-files
```

## Data Files

The active renderer expects repository-local data files under `data/`, including:

- the selected star catalogue, usually `data/tycho2_abbr_new2.dat` or `data/tyc_catalog.dat`, or its runtime cache
- `data/ngc.csv`
- constellation boundary, figure, and naming files used by the renderer

The CLI defaults to `data/tycho2_abbr_new2.dat` for custom-size charts and `data/tyc_catalog.dat` when you choose a named page size. Use `--catalogue` to select explicitly. The browser can fall back to the full Tycho-2 catalogue when its default source and cache are unavailable.

For proper-motion-aware epoch rendering, use `data/tyc_catalog.dat` (or its binary cache) because `data/tycho2_abbr_new2.dat` does not include `pmRA`/`pmDE`.

For the current end-to-end data workflow, generated artifact layout, and known provenance status, see `docs/DATA_WORKFLOW.md`.

## Data Provenance And Redistribution

The current repository distinguishes between runtime requirements and redistribution confidence.

- `data/tycho2_abbr_new2.dat` is the default abbreviated catalogue. Its exact historical derivation is still under review.
- `data/ngc.csv`, `data/boundaries.dat`, `data/conlines.csv`, and `data/names.csv` are active runtime inputs, but not every upstream sourcing detail has been fully reconstructed here.
- Files under `generated/` are local derived artifacts and should be treated as disposable outputs.

Conservative guidance for now:

- use the bundled data files locally for development and rendering in this repository
- do not assume every bundled data file is ready for third-party redistribution without checking upstream terms first
- prefer shipping code, instructions, and regenerated artifacts over republishing copied data files when provenance is incomplete

See `docs/DATA_WORKFLOW.md` for the currently documented provenance status and operational workflow.

## Repository Layout

- `pyproject.toml`: packaging metadata and tool configuration
- `data/`: repository-local runtime input data
- `docs/`: supporting operational documentation
- `docs/PRINT_PRESETS_PLAN.md`: follow-up implementation plan for named paper sizes, themes, and print-tuning work
- `docs/MODERNIZATION_PLAN.md`: active modernization tracker and completion log
- `docs/WEB_PORT_PLAN.md`: separate future browser-port planning document
- `starchart/`: package code
- `starchart/assets/fonts/`: bundled runtime font assets
- `starchart/assets/web/`: browser interface assets
- `scripts/`: cross-platform helper scripts that are still part of the active workflow
- `tests/`: automated test coverage
- `generated/`: local outputs, benchmarks, and regression renders

## Notes

- The legacy `utils/` directory has been retired.
- The browser rewrite remains a separate future option in `docs/WEB_PORT_PLAN.md`.
- See `docs/DATA_WORKFLOW.md` for the current operational workflow and the remaining provenance gaps.
- `data/doubles.txt` and `data/doubles2.txt` are being retained for now as potential future inputs for double-star rendering.

## Troubleshooting

### Fonts

- If labels render with an unexpected fallback font, verify that `starchart/assets/fonts/RobotoMono-Regular.ttf` exists in the checkout.
- The renderer falls back to system fonts and then Pillow's default font if none of the configured candidates can be loaded.
- If text sizing changes after a Pillow upgrade, regenerate a few charts with `python scripts/generate_regression_charts.py` and compare the output visually.

### Data Paths

- If the renderer reports missing catalog files, confirm that the selected star catalogue or its runtime cache exists, along with `data/ngc.csv` and the constellation data.
- Relative catalogue paths are resolved from the repository root.
- Relative output paths are written under `generated/`, so `--out smoke/test.png` becomes `generated/smoke/test.png`.
- Use `--epoch <year>` to apply stellar proper motion from base epoch J1991.25. Example: `--epoch 2026.0`.

### Performance

- For faster repeated renders, build the binary runtime cache with `python scripts/build_runtime_catalog.py`.
- Use `--catalog_format binary` or `--catalog_format auto` to take advantage of the generated cache.
- For epoch rendering with proper motion, prefer `--catalogue data/tyc_catalog.dat --catalog-format binary` after building `generated/catalogs/tyc_catalog_with_suppl.bin`.
- If startup or render time matters on a local machine, use `python scripts/benchmark_storage.py` to compare text, binary, and lookup-cache behavior with the current dataset.
