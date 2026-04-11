# Data Workflow

This document records the current data inputs, generated artifacts, and known provenance for the modernized Python renderer.

## Current Runtime Inputs

The active renderer reads repository-local files from `data/`.

### Required For Chart Rendering

- `data/tycho2_abbr_new2.dat`
  - canonical text star catalog for runtime rendering
  - repository-local derived file used by the current renderer and benchmark scripts
  - ignored by Git because of size and local availability requirements

- `data/ngc.csv`
  - NGC and Messier object catalog used for deep-sky overlays and labels
  - parsed directly by the runtime renderer

- `data/boundaries.dat`
  - constellation boundary line segments
  - loaded by `starchart.sky_data.load_boundaries`

- `data/conlines.csv`
  - constellation figure line segments
  - loaded by `starchart.sky_data.load_figures`

- `data/names.csv`
  - constellation label anchor positions
  - loaded by `starchart.sky_data.load_names`

### Present But Not Used By The Current Renderer

- `data/doubles.txt`
- `data/doubles2.txt`

These files are currently unreferenced by the active package code and scripts. They appear to be historical support files and should be treated as candidates for a later cleanup review, not as required runtime inputs.

They may still become useful if double-star marking is restored or redesigned in a future rendering pass, so they should be retained until that feature decision is made explicitly.

## Known Provenance

Known upstream references preserved from the legacy project documentation:

- Tycho-2 catalog: http://cdsarc.u-strasbg.fr/viz-bin/Cat?I/259
- Revised New General Catalogue reference: http://www.klima-luft.de/steinicke/ngcic/rev2000/Explan.htm

What is known today:

- `data/tycho2_abbr_new2.dat` is the canonical renderer input for stars.
- `data/ngc.csv` is the active deep-sky catalog input.
- `boundaries.dat`, `conlines.csv`, and `names.csv` are bundled support files required by the renderer.

What is still not fully reconstructed:

- the exact historical generation pipeline that produced `data/tycho2_abbr_new2.dat`
- the original source or transformation history for some bundled support files
- redistribution constraints for all bundled data files

Because of those gaps, this document describes the current operational workflow, not a fully reproducible historical ingest chain.

## Redistribution Guidance

Current guidance is intentionally conservative.

Safe assumptions:

- treat files under `generated/` as local derived artifacts that can be deleted and regenerated
- treat `generated/catalogs/tycho2_abbr_new2.bin` as a cache derived from the local canonical text catalog
- treat the code and documentation in this repository as the primary portable assets

Assumptions to avoid until upstream review is complete:

- do not assume `data/tycho2_abbr_new2.dat` is ready for redistribution as-is
- do not assume every bundled support file has a fully documented relicensing path
- do not assume this repository preserves complete attribution history for all historical transformations

Practical recommendation:

1. Use the bundled data files locally for development and rendering in this repository.
2. If publishing or repackaging the project, review upstream catalog terms before redistributing bundled data files.
3. Prefer distributing regeneration instructions, code, and derived caches when the source-data license position is unclear.

## Current Operational Workflow

### 1. Keep The Canonical Text Catalog Available

The renderer expects `data/tycho2_abbr_new2.dat` to be present locally.

Default CLI behavior:

- `python -m starchart` reads the text catalog unless `--catalog_format binary` is requested or a binary cache is auto-detected and `--catalog_format auto` is in effect.

### 2. Optionally Build A Binary Runtime Cache

Build a fixed-width binary cache for faster render-time loading:

```bash
python scripts/build_runtime_catalog.py
```

Default output:

- `generated/catalogs/tycho2_abbr_new2.bin`

This binary file is a derived cache. It supplements the text catalog and can be regenerated from it.

### 3. Render Charts

Use the package entrypoint:

```bash
python -m starchart --type stereo --ra 6 --dec 0 --mag 6 --out smoke/stereo.png
```

Or, after installation:

```bash
starchart --type stereo --ra 6 --dec 0 --mag 6 --out smoke/stereo.png
```

The renderer reads:

- the star catalog from `data/tycho2_abbr_new2.dat` or the generated binary cache
- `data/ngc.csv` for deep-sky objects
- `boundaries.dat`, `conlines.csv`, and `names.csv` for sky overlays

Generated images are written under `generated/` when relative output paths are supplied.

### 4. Generate The Regression Chart Set

Use the cross-platform regression runner:

```bash
python scripts/generate_regression_charts.py
```

Outputs are written under:

- `generated/regression/`

This script replaces the old Windows-only batch workflow.

### 5. Run Storage Benchmarks

Prepare benchmark caches:

```bash
python scripts/benchmark_storage.py prepare
```

Run full-scan benchmark:

```bash
python scripts/benchmark_storage.py scan --repeats 2
```

Run lookup benchmark:

```bash
python scripts/benchmark_storage.py lookup --sample-size 25
```

Outputs are written under:

- `generated/benchmarks/`

## Generated Artifacts

The modernized workflow intentionally keeps generated outputs out of source control.

Primary generated locations:

- `generated/catalogs/`
  - runtime binary catalog caches
- `generated/regression/`
  - regression chart outputs
- `generated/benchmarks/`
  - benchmark caches and JSON results

These artifacts are reproducible from the current local data inputs, with the exception that the original historical creation of the canonical text star catalog is not yet fully reconstructed.

## Practical Recommendation

Treat the current project data model like this:

1. `data/tycho2_abbr_new2.dat` is the required canonical local source for stars.
2. Files under `generated/` are disposable derived artifacts.
3. `ngc.csv`, `boundaries.dat`, `conlines.csv`, and `names.csv` are required bundled support data.
4. `doubles.txt` and `doubles2.txt` are retained as possible future inputs for double-star marking, but they are not part of the current runtime path.

## Remaining Documentation Gaps

Still outstanding:

- exact historical derivation of `data/tycho2_abbr_new2.dat`
- source attribution review for bundled support files beyond the currently recorded references
- a decision on whether the retained doubles files should be integrated into a double-star feature or archived later