# Starchart

Python 3 star chart renderer for stereographic, gnomonic, and polar charts.

## Current Status

- runtime target: Python 3.11+
- supported projections: `stereo`, `polar`, `gnomonic`
- active entrypoint: `python -m starchart`
- optional installed console script: `starchart`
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

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Use `--port 8001` to choose another port.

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

Supported page sizes currently include `A0`, `A1`, `A2`, `A3`, and `A4`. Use `--orientation landscape` to swap the preset width and height. Manual flags such as `--width`, `--height`, `--scaleR`, `--factor`, and the font-size flags still override preset defaults when needed.

Supported themes currently include `paper`, `atlas`, `dark`, `ember`, `cyber`, `solarized_bright`, `lagoon`, `sunset_pop`, `noir_neon`, `volcano`, and `daylight_blueprint`.

If you install the package, you can replace `python -m starchart` with `starchart` in the examples above.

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

This writes `generated/catalogs/tyc_catalog.bin`, including `pmRA`/`pmDE` values.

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

- `data/tycho2_abbr_new2.dat`
- `data/ngc.csv`
- constellation boundary, figure, and naming files used by the renderer

The renderer uses `data/tycho2_abbr_new2.dat` as the canonical text input for chart generation. A generated binary cache can supplement it, but does not replace the source dataset.

For proper-motion-aware epoch rendering, use `data/tyc_catalog.dat` (or its binary cache) because `data/tycho2_abbr_new2.dat` does not include `pmRA`/`pmDE`.

For the current end-to-end data workflow, generated artifact layout, and known provenance status, see `docs/DATA_WORKFLOW.md`.

## Data Provenance And Redistribution

The current repository distinguishes between runtime requirements and redistribution confidence.

- `data/tycho2_abbr_new2.dat` is required for local rendering, but its exact historical derivation is not yet fully reconstructed in this repository.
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

- If the renderer reports missing catalog files, confirm that required inputs exist under `data/`, especially `data/tycho2_abbr_new2.dat` and `data/ngc.csv`.
- Relative catalogue paths are resolved from the repository root.
- Relative output paths are written under `generated/`, so `--out smoke/test.png` becomes `generated/smoke/test.png`.
- Use `--epoch <year>` to apply stellar proper motion from base epoch J1991.25. Example: `--epoch 2026.0`.

### Performance

- For faster repeated renders, build the binary runtime cache with `python scripts/build_runtime_catalog.py`.
- Use `--catalog_format binary` or `--catalog_format auto` to take advantage of the generated cache.
- For epoch rendering with proper motion, prefer `--catalogue data/tyc_catalog.dat --catalog_format binary` after building `generated/catalogs/tyc_catalog.bin`.
- If startup or render time matters on a local machine, use `python scripts/benchmark_storage.py` to compare text, binary, and lookup-cache behavior with the current dataset.
