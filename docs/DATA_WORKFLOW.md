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

### Present But Not Yet Used By The Current Renderer

- `data/doubles.txt`
- `data/doubles2.txt`

These files are currently unreferenced by the active package code and scripts. They appear to be historical support files and should be treated as candidates for a later cleanup review, not as required runtime inputs.

They may still become useful if double-star marking is restored or redesigned in a future rendering pass, so they should be retained until that feature decision is made explicitly.

### Tycho-2 Full Catalog Files (Proper Motion Source)

These files are the complete Tycho-2 catalog from CDS catalogue I/259 (Høg et al. 2000, A&A 355, L27). They are present in `data/` and are the source for proper-motion data needed to support epoch-year coordinate propagation.

- `data/tyc_catalog.dat`
  - Tycho-2 main catalog, **2,539,913 star records**
  - fixed-width format, 206 bytes per record, pipe-delimited fields
  - contains: TYC ID, RA/Dec (ICRS J1991.25), **pmRA (mas/yr)**, **pmDE (mas/yr)**, BT/VT magnitudes, and error/correlation columns
  - key proper-motion columns (from CDS I/259 format description):
    - `pmRA` — positions 25–32 (F8.1 mas/yr), proper motion μ_α·cos(δ)
    - `pmDE` — positions 34–41 (F8.1 mas/yr), proper motion μ_δ
  - coordinates are epoch J1991.25; propagation to J2000 or any target epoch uses pmRA/pmDE

- `data/tyc_index.dat`
  - sky-region index for `tyc_catalog.dat`, **9,538 zone records**
  - used for fast spatial lookup over the main catalog; not a star data file

- `data/suppl_1.dat`
  - Tycho-2 Supplement 1, **17,588 star records**
  - Tycho-1 stars that were observed but not included in the main Tycho-2 solution
  - same pipe-delimited format as the main catalog but proper-motion fields may be sparse

- `data/suppl_2.dat`
  - Tycho-2 Supplement 2, **1,146 star records**
  - Hipparcos stars not present in Tycho-2 main or Supplement 1
  - proper-motion fields sparse

Combined coverage: **~2,558,647 stars**, closely matching the 2,557,496 star abbreviated file (`tycho2_abbr_new2.dat`).

### Hipparcos and Tycho-1 Files

- `data/hip_main.dat`
  - Hipparcos Main Catalogue (ESA 1997), **118,218 star records**
  - fixed-width, 450 bytes per record
  - contains: HIP number, RA/Dec (ICRS J1991.25), pmRA (mas/yr), pmDE (mas/yr), parallax, BT/VT magnitudes
  - highest-precision proper motions available for overlap stars

- `data/tyc_main.dat`
  - Tycho-1 Main Catalogue (ESA 1997), **1,058,332 star records**
  - fixed-width, 350 bytes per record
  - contains: TYC ID, RA/Dec (ICRS J1991.25), pmRA/pmDE, BT/VT magnitudes
  - superseded by `tyc_catalog.dat` (Tycho-2) for most purposes, but useful for cross-reference
  - proper-motion columns: bytes 88–95 (pmRA) and 97–104 (pmDE), per `data/ReadMe.txt`

- `data/ReadMe.txt`
  - CDS-format description file covering column layouts for `hip_main.dat` and `tyc_main.dat`
  - byte-by-byte format spec for `tyc_main.dat` starts at line 828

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

---

## Epoch Year Feature Plan

Last updated: 2026-04-13
Status: Ready to implement

### Background

All Tycho-2 and Hipparcos star positions are recorded at epoch **J1991.25** (JD 2448349.0625 TT) in the ICRS reference frame. The current renderer uses these coordinates directly, which effectively displays the sky as it appeared in 1991. For most observational purposes this is indistinguishable from J2000, but for high-precision printable charts or historical/future epoch views, a configurable epoch year is desirable.

Two levels of correction exist:

1. **Precession only** — rotates RA/Dec from J1991.25 to the target epoch using a precession matrix. Requires no extra data. Accuracy is limited only by ignoring individual stellar proper motion, which matters most for high-proper-motion stars (e.g. Barnard's Star moves ~10 arcsec/yr).

2. **Precession + proper motion** — applies the star's individual linear proper motion from J1991.25 to the target epoch, then precesses. Requires pmRA and pmDE per star. This is the correct approach for print-accurate charts at any epoch.

The Tycho-2 files now in `data/` provide full proper-motion coverage for ~2.56 million stars, making Phase 2 achievable without any external data fetch.

### Data Availability Summary

| Catalog | Stars | pmRA/pmDE available | Epoch |
|---|---|---|---|
| `tyco2_abbr_new2.dat` (current runtime) | 2,557,496 | **No** | J1991.25 |
| `tyc_catalog.dat` (Tycho-2 main) | 2,539,913 | **Yes** | J1991.25 |
| `suppl_1.dat` (Tycho-2 Supplement 1) | 17,588 | Partial | J1991.25 |
| `suppl_2.dat` (Tycho-2 Supplement 2) | 1,146 | Sparse | J1991.25 |
| `hip_main.dat` (Hipparcos) | 118,218 | **Yes** | J1991.25 |

### Implementation Plan

#### Phase 1: Precession-Only Epoch (no data changes required)

Estimated effort: small

Tasks:

1. Add `--epoch` CLI parameter (float, default `2000.0`, accepts e.g. `1950.0`, `2026.0`).
2. In `render_catalog.py` or a new `epoch.py` utility, implement an IAU 1976/2006 precession rotation from J1991.25 → target epoch:
   - compute `T = (epoch - 1991.25) / 100.0` in Julian centuries
   - apply the standard Lieske/IAU precession angles (ζ_A, θ_A, z_A) to rotate RA/Dec
   - this is a ~20-line spherical rotation using math
3. Apply the correction after catalog loading and before projection.
4. Add `--epoch` to `ChartSettings` dataclass and thread it through `cli.py` → `catalog.py` → render.
5. Document J1991.25 base epoch and precession-only limitation in help text.

Exit criteria:
- `--epoch 2000` produces the same star positions as the current default output
- `--epoch 1950` correctly shifts bright, high-proper-motion stars by a few arcseconds (visually invisible at most chart scales but verifiable against published coordinates)
- no binary cache rebuild required

#### Phase 2: Proper-Motion Augmented Catalog (new binary cache format)

Estimated effort: medium

Tasks:

1. Write a new catalog build script (e.g. `scripts/build_tycho2_pm_catalog.py`) that:
   - reads `data/tyc_catalog.dat` line by line (fixed-width, pipe-delimited)
   - extracts: TYC1, TYC2, TYC3, RAdeg, DEdeg, pmRA, pmDE, VTmag (and BTmag for color index)
   - reads `data/suppl_1.dat` for the ~17k supplement stars (pmRA/pmDE may be blank → store 0.0 with a flag)
   - writes a new binary cache with extended struct: `<12s d d f f f f` (tyc, ra, dec, mag, prox, pmRA, pmDE)
   - output: `generated/catalogs/tycho2_pm.bin`

2. Update `starchart/catalog.py` to support the new binary format:
   - detect format version by filename or a header magic byte
   - load pmRA/pmDE fields alongside existing ra, dec, mag, prox

3. Update `starchart/render_catalog.py` to apply proper-motion correction per star:
   - `ra_corrected  = ra  + (pmRA / cos(dec)) / 3600000.0 * Δt`
   - `dec_corrected = dec + pmDE               / 3600000.0 * Δt`
   - where `Δt = target_epoch - 1991.25` in years

4. Consider graceful fallback: if a star has pmRA == pmDE == 0.0 (supplement or missing data), apply precession only.

5. Add CLI flag `--catalog tycho2_pm` or auto-detect the new binary when `--epoch` differs from the default.

Exit criteria:
- Barnard's Star (TYC 425-2502-1) drifts correctly: ~33 arcsec over 33 years between J1991.25 and J2026.0
- Full scan of 2.5M stars at a target epoch completes within acceptable render time (<15s on typical hardware)
- existing `tycho2_abbr_new2.bin` cache still works unchanged when `--epoch` is not specified or equals the default

#### Phase 3: Verification Renders (deferred)

- generate a gnomonic detail chart of Barnard's Star region at epoch 1950, 1991.25, 2000, and 2026 for visual spot-check
- generate a stereo atlas at epoch 1900 and 2100 for long-baseline sanity

### Binary Catalog Format Reference

Current format (`tycho2_abbr_new2.bin`):

```python
struct.pack("<12s8s10sddff", tyc, hip, name, ra, dec, mag, prox)
# 12 + 8 + 10 + 8 + 8 + 4 + 4 = 54 bytes per record
```

Proposed extended format (`tycho2_pm.bin`):

```python
struct.pack("<12s d d f f f f", tyc, ra, dec, mag, prox, pmRA, pmDE)
# 12 + 8 + 8 + 4 + 4 + 4 + 4 = 44 bytes per record (drops hip/name, adds pmRA/pmDE)
```

Note: dropping `hip` and `name` from the binary cache is acceptable because those are only used for the label lookup (`tyc` is still present), and the text catalog remains available for any field not stored in the binary.

### Precession Formula Reference

Simple linear precession in RA and Dec from epoch T0 to epoch T1 (Julian years):

```
Δt = T1 - T0    (in Julian years)
ΔRA  ≈ (3.07234 + 1.33645 * sin(RA) * tan(Dec)) * Δt   [arcsec]
ΔDec ≈ 20.0426 * cos(RA) * Δt                           [arcsec]
```

For higher precision, use the full IAU 1976 rotation matrix (ζ_A, θ_A, z_A angles). At chart scales visible to the eye, even the first-order approximation is adequate except within a few degrees of the poles.

### Next Session Start For This Feature

1. Confirm the Tycho-2 column positions by reading the CDS readme for catalogue I/259 (not present in `data/ReadMe.txt` — that file covers Tycho-1 only). The column layout seen in `tyc_catalog.dat` samples confirms pipe-delimited fields; exact byte offsets for pmRA/pmDE need the I/259 readme.
2. Implement Phase 1 (precession-only, no data changes).
3. Validate against J2000 output (should be near-identical to current).
4. If Phase 1 confirms the plumbing, proceed with Phase 2 catalog build script.