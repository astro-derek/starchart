# Starchart Web Port Plan

Last updated: 2026-04-12
Status: Not started

## Goal

Port the star chart renderer from the legacy Python script into a browser-based application using JavaScript or TypeScript and Canvas, while preserving the useful chart behavior from the current implementation.

## Why Choose This Track

Potential advantages:

- interactive charts instead of only static output
- easier distribution because the viewer runs in the browser
- simpler cross-platform usage once the app is built
- direct support for zooming, panning, toggling layers, and live parameter changes
- easier future publishing as a public website or embeddable tool

Potential disadvantages:

- this is a larger rewrite than a Python 3 migration
- rendering parity with the current script will take time
- large catalog files may need preprocessing or tiling for browser performance
- text layout and image export behavior will differ from Pillow

## Recommended Product Direction

Build a small single-page web app with these capabilities:

- render star charts in a browser using Canvas
- support stereographic, gnomonic, and polar projections
- load preprocessed catalog data from static assets
- expose chart parameters through a UI instead of command-line flags
- optionally export the current chart to PNG

Recommended stack:

- TypeScript
- Vite for development and build
- plain Canvas 2D API first
- optional React later only if UI complexity grows
- optional Web Workers for heavy catalog filtering

## Architectural Direction

Split the browser app into these concerns:

- `projection` module for coordinate math
- `catalog` module for loading and filtering star and NGC data
- `render` module for drawing stars, labels, grids, borders, and figures
- `state` module for chart options and current viewport
- `ui` module for controls and export actions
- `preprocess` scripts for converting raw catalog files into browser-friendly JSON or binary assets

## Suggested Web App Features

Minimum viable version:

- choose projection type
- choose center RA and declination
- choose magnitude cutoff
- toggle grid, borders, figures, names, and labels
- render the chart into a canvas element
- export the current canvas as PNG

Later features:

- zoom and pan
- hover or click object inspection
- search by HIP, HD, common name, NGC, or Messier ID
- responsive layout for desktop and tablet
- dark and light themes if desired
- SVG export for print workflows

## Web Port Phases

### Web Phase 0: Extract The Math Baseline

Objective: isolate the chart math before any UI work.

Tasks:

- [ ] Document the current projection formulas and transforms from `chart.py`
- [ ] Fix known math bugs in the existing Python implementation first, or at least document them clearly
- [ ] Create a small set of reference coordinates and expected screen outputs
- [ ] Identify rendering rules for stars, NGC objects, grid lines, and labels

Exit criteria:

- The projection and scaling logic is understood well enough to reimplement without copying bugs blindly

### Web Phase 1: Build A Browser Prototype

Objective: prove that the current charts can be drawn in Canvas.

Tasks:

- [ ] Create a new frontend project
- [ ] Build a canvas renderer that can draw points and lines from test data
- [ ] Port stereographic, gnomonic, and polar math to TypeScript
- [ ] Render a limited subset of stars from a small sample dataset
- [ ] Add a minimal control panel for projection, center, and magnitude limit

Exit criteria:

- A browser page can render a recognizable chart from sample data

### Web Phase 2: Data Pipeline For The Browser

Objective: make the catalog practical for frontend use.

Tasks:

- [ ] Define a compact browser-friendly star schema
- [ ] Convert `data/tycho2_abbr_new2.dat` into JSON, NDJSON, or a compact binary form
- [ ] Split large catalogs into tiles or chunks if load time is too high
- [ ] Decide whether preprocessing stays in Python or moves to JavaScript tooling
- [ ] Load constellation names, lines, borders, and NGC data as structured assets
- [ ] Benchmark browser-facing data strategies: text assets vs NoSQL-backed API vs compact binary assets
- [ ] Measure first-load time, interaction latency, and memory cost for each approach

Exit criteria:

- The app can load real chart data without freezing or loading excessive assets upfront

## Data Storage Evaluation

As part of the web-port track, evaluate whether browser delivery should stay file-based, move behind a NoSQL-backed service, or use compact binary assets.

### Options To Compare

- text assets such as JSON or NDJSON generated from the catalog
- a backend service backed by a NoSQL database for region and object queries
- compact binary assets fetched directly by the browser

### Expected Performance Characteristics

Text assets:

- easiest to debug and iterate on
- usually slower than binary because of transfer size, parse cost, and object allocation overhead in JavaScript
- reasonable for small samples and early prototypes
- may become a bottleneck once the browser loads large catalog regions

NoSQL-backed API:

- may outperform direct text loading when the app only needs small query results at a time
- useful for interactive search, region queries, and progressive loading
- introduces backend hosting, API design, caching, and operational cost
- will still often lose to prebuilt binary tiles for pure rendering throughput if the client needs large contiguous regions

Compact binary assets:

- expected to be the fastest delivery format for large browser-side render workloads
- minimizes parse overhead and network transfer size when designed well
- works especially well with chunked tiles and Web Workers
- requires preprocessing tooling and a documented binary schema

### Working Hypothesis

For the web-port track, expected performance is:

1. Compact binary tiles or chunks will likely be fastest for canvas rendering over large sky regions.
2. A NoSQL-backed API may be best for search-heavy or highly selective interactive features.
3. Plain text assets will be easiest for early prototypes but likely the slowest at scale.

### Decision Criteria

- initial page load time
- time to first rendered chart
- zoom and pan responsiveness
- search latency
- browser memory usage
- network payload size
- hosting and maintenance complexity

### Deliverable

Produce a short benchmark note during Web Phase 2 that records:

- dataset subset or tile size used in testing
- browser and machine used
- measured performance for text, NoSQL-backed API, and binary approaches
- final recommendation for the production architecture

### Web Phase 3: Rendering Parity

Objective: reach feature parity with the current renderer where it matters.

Tasks:

- [ ] Draw stars with size based on magnitude
- [ ] Draw NGC objects and labels
- [ ] Draw constellation borders and figure lines
- [ ] Draw coordinate grid and ecliptic
- [ ] Implement label-placement heuristics
- [ ] Compare selected outputs against Python reference charts

Exit criteria:

- The browser output is visually close enough to the current script for the same inputs

### Web Phase 4: Productize The Browser App

Objective: turn the prototype into a maintainable tool.

Tasks:

- [ ] Add responsive layout and better controls
- [ ] Add chart export
- [ ] Add search and object lookup
- [ ] Add test coverage for projection math and rendering helpers
- [ ] Add frontend build automation and deployment instructions
- [ ] Document the preprocessing workflow and static asset generation

Exit criteria:

- The app is usable without reading source code

## Key Technical Decisions To Make Early

- Canvas only vs Canvas plus SVG export
- static prebuilt data files vs dynamic backend API
- plain TypeScript modules vs React-based UI
- full catalog loading vs chunked loading by region or magnitude
- whether preprocessing remains in Python for convenience
- whether NoSQL adds enough query performance to justify backend complexity over binary tiles

## Recommended Starting Scope

If this track is chosen, start with a strict prototype goal:

- one web page
- one canvas
- one projection working end-to-end
- one small star catalog sample
- one export button

That keeps the rewrite bounded and gives a quick answer to the real question: whether the browser renderer is viable and pleasant enough to justify replacing the Python script.

## Decision Framework: Python Modernization Vs Web Port

Choose Python modernization first if:

- the main goal is to preserve the current batch chart workflow
- print-quality static outputs are the priority
- minimal rewrite risk matters most
- there is limited time available

Choose the web port first if:

- interactivity is the real long-term goal
- chart exploration in a browser is more valuable than CLI output
- a rewrite is acceptable
- future sharing or public hosting matters

## Hybrid Option

A practical middle path is:

1. Fix the projection math and portability issues in Python first.
2. Treat the corrected Python implementation as the reference behavior.
3. Build the web renderer against the corrected formulas and sample outputs.

This reduces the risk of reproducing old bugs in a new platform.

## Deferred Possibility: Interactive Canvas Plus Print Export

This remains a possibility, but implementation is intentionally deferred while print preset review is still in progress.

Proposed direction (not scheduled yet):

1. Use a viewport-sized interactive canvas for pan and zoom (for example, desktop-sized rendering rather than full A0 pixel dimensions).
2. Keep heavy filtering and projection work off the main UI thread using Web Workers.
3. Use chunked or tiled catalog assets so pan operations do not require full-catalog reloads.
4. Treat high-resolution print output as a separate export path instead of real-time interactive redraw at print scale.

Rationale for deferral:

- current effort is still focused on validating print presets and chart readability
- web interaction requirements and performance targets are still being reviewed
- premature implementation would increase scope before preset decisions are stable

## Definition Of Done

The web-port effort is complete when:

- a browser app can render the supported chart projections from real catalog data
- the rendering is close enough to the current Python output for equivalent inputs
- chart parameters are adjustable through a UI
- the app can export a chart image
- the preprocessing workflow is documented and repeatable
- the app can be built and run locally without reverse-engineering the source tree
- the chosen data strategy is backed by benchmark results rather than assumption

## Work Log

### 2026-04-10

- Added separate web-port planning document
- Defined phased browser rewrite path using TypeScript and Canvas

## Next Suggested Session Start

When resuming this track, start here:

1. Document the current projection formulas and fix known math bugs in the Python reference code
2. Create a minimal Vite plus TypeScript prototype with one canvas and one projection
3. Convert a small sample of catalog data into a browser-friendly format for early testing