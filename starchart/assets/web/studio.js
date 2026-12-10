import { ChartViewport } from "./viewport.js";

const initialSettings = {
  type: "mollweide",
  target: "screen",
  page_size: "A4",
  theme: "dark",
};

const groups = [
  ["Sky and projection", [
    ["type", "Projection", { wide: true }],
    ["ra", "Right ascension (h)"],
    ["dec", "Declination (°)", { min: -90, max: 90 }],
    ["mag", "Star magnitude limit", { automatic: true }],
    ["epoch", "Epoch (year)"],
    ["fov", "Gnomonic FOV (°)"],
    ["theme", "Theme"],
  ]],
  ["Output and page size", [
    ["target", "Render target"],
    ["page_size", "Page preset", { empty: "Custom" }],
    ["orientation", "Orientation", { empty: "Automatic" }],
    ["dpi", "Resolution (DPI)", { min: 0, automatic: true }],
    ["width", "Width (in)", { min: 0, automatic: true }],
    ["height", "Height (in)", { min: 0, automatic: true }],
    ["factor", "Size multiplier", { min: 0, automatic: true }],
    ["scaleR", "Object scale", { automatic: true }],
  ]],
  ["Chart layers", [
    ["grid", "Coordinate grid"],
    ["borders", "Constellation borders"],
    ["figures", "Constellation lines"],
    ["labels", "Object labels"],
    ["legend", "Symbol legend"],
    ["scale_bar", "Angular scale bar"],
    ["galactic_equator", "Galactic equator"],
    ["names", "Constellation names", { wide: true, empty: "Automatic" }],
    ["fov_circle", "Field-of-view circle (°)", { min: 0 }],
    ["ecliptic_date_interval", "Ecliptic dates (° apart)", { min: 0 }],
  ]],
  ["Stars and deep-sky objects", [
    ["star_label_mode", "Star label system", { wide: true }],
    ["labelLimit", "Star label magnitude", { automatic: true }],
    ["ngc_max", "NGC magnitude limit", { automatic: true }],
    ["ngc_label_limit", "NGC label magnitude", { automatic: true }],
    ["rmax", "Label distance (px)", { min: 0 }],
    ["ngc_types", "NGC object types", {
      wide: true,
      placeholder: "All types",
      hint: "Separate types with commas. Options include galaxy, open_cluster, globular, planetary_nebula, nebula and star_group.",
    }],
    ["show_hip", "HIP label fallback"],
    ["highlight_messier", "Highlight Messier objects"],
    ["common_names", "Common DSO names"],
    ["show_variables", "Variable star markers"],
    ["star_colors", "B−V star colors"],
    ["show_pm_trails", "Proper-motion trails"],
    ["filter", "Filter out-of-bounds stars", { wide: true }],
  ]],
  ["Typography and line widths", [
    ["con_font", "Constellation font (px)", { automatic: true }],
    ["con_font_pt", "Constellation font (pt)", { automatic: true }],
    ["bayer_font", "Bayer font (px)", { automatic: true }],
    ["bayer_font_pt", "Bayer font (pt)", { automatic: true }],
    ["hip_font", "HIP font (px)", { automatic: true }],
    ["hip_font_pt", "HIP font (pt)", { automatic: true }],
    ["ngc_font", "NGC font (px)", { automatic: true }],
    ["ngc_font_pt", "NGC font (pt)", { automatic: true }],
    ["figure_line_width", "Figure lines (px)", { automatic: true }],
    ["con_line_width", "Border lines (px)", { automatic: true }],
    ["ecliptic_line_width", "Ecliptic line (px)", { automatic: true }],
    ["tick_width", "Tick lines (px)", { automatic: true }],
  ]],
  ["Catalogue and search", [
    ["catalogue", "Catalogue path", {
      wide: true,
      placeholder: "Automatic",
      hint: "Use a local path, absolute or relative to the repository.",
    }],
    ["catalog_format", "Catalogue format"],
    ["log_level", "Terminal log level"],
    ["query", "Find an object", { wide: true, placeholder: "e.g. Sirius or N1976" }],
    ["process", "First match only"],
    ["ngc", "Search NGC only"],
    ["queryonly", "Search without rendering", { wide: true }],
  ]],
];

const displayNames = {
  stereo: "Stereographic",
  azeq: "Azimuthal equidistant",
  hipparchos: "Hipparcos",
  auto: "Automatic",
};

const form = document.getElementById("settings");
const optionPanel = document.getElementById("options");
const reset = document.getElementById("reset");
const generate = document.getElementById("generate");
const generateLabel = document.getElementById("generate-label");
const status = document.getElementById("status");
const viewport = document.getElementById("viewport");
const empty = document.getElementById("empty");
const preview = document.getElementById("chart");
const download = document.getElementById("download");
const zoomTools = document.getElementById("zoom-tools");
const chartViewport = new ChartViewport(viewport, preview);
const library = document.getElementById("library");
const libraryStatus = document.getElementById("library-status");
const chartSearch = document.getElementById("chart-search");
const chartFiles = document.getElementById("chart-files");
const chartList = document.getElementById("chart-list");
const queryResults = document.getElementById("query-results");
const matchesOutput = document.getElementById("matches");
const workspace = document.getElementById("workspace");
const mobileNavigation = document.getElementById("mobile-navigation");
const mobilePreview = document.getElementById("mobile-preview");
const mobileSettings = document.getElementById("mobile-settings");
const previewHeading = document.getElementById("preview-heading");
const controls = new Map();
let activeChart;
let savedCharts = [];
const localCharts = new Map();
const chartDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

function displayName(value) {
  return displayNames[value] ?? value[0].toUpperCase() + value.slice(1).replaceAll("_", " ");
}

function field(name, labelText, meta, config = {}) {
  const wrapper = document.createElement("div");
  wrapper.className = config.wide ? "field wide" : "field";
  const label = document.createElement("label");
  label.htmlFor = name;
  label.textContent = labelText;

  const choices = meta.choices ?? (name === "names" ? ["true", "false"] : null);
  const input = document.createElement(choices ? "select" : "input");
  input.id = name;
  input.name = name;
  input.title = meta.help ?? "";
  const initial = initialSettings[name] ?? meta.default ?? "";

  if (choices) {
    if (config.empty) {
      const emptyChoice = new Option(config.empty, "");
      input.add(emptyChoice);
      emptyChoice.defaultSelected = !(name in initialSettings);
    }
    for (const choice of choices) {
      const text = choice === "true" ? "Show" : choice === "false" ? "Hide" : displayName(choice);
      const option = new Option(text, choice);
      input.add(option);
      option.defaultSelected = choice === initial && (!config.empty || name in initialSettings);
    }
    input.value = config.empty && !(name in initialSettings) ? "" : initial;
    const shell = document.createElement("div");
    shell.className = "select-shell";
    shell.append(input);
    wrapper.append(label, shell);
  } else if (["toggle", "flag"].includes(meta.kind)) {
    input.type = "checkbox";
    input.defaultChecked = initial;
    wrapper.classList.add("checkbox");
    wrapper.append(input, label);
  } else {
    const numeric = meta.kind === "integer" || meta.kind === "number";
    input.type = numeric ? "number" : "text";
    input.placeholder = config.placeholder ?? (config.automatic ? "Automatic" : String(initial));
    if (numeric) {
      input.step = meta.kind === "integer" ? "1" : "any";
      if (config.min !== undefined) input.min = config.min;
      if (config.max !== undefined) input.max = config.max;
    }
    wrapper.append(label, input);
  }
  if (config.hint) {
    const hint = document.createElement("small");
    hint.id = `${name}-hint`;
    hint.textContent = config.hint;
    input.setAttribute("aria-describedby", hint.id);
    wrapper.append(hint);
  }
  controls.set(name, { input, kind: meta.kind });
  return wrapper;
}

function addGroup(title, entries, metadata, open = false) {
  const details = document.createElement("details");
  details.className = "option-group";
  details.open = open;
  const summary = document.createElement("summary");
  summary.textContent = title;
  const fields = document.createElement("div");
  fields.className = "fields";
  for (const [name, label, config] of entries) {
    if (metadata[name]) fields.append(field(name, label, metadata[name], config));
  }
  details.append(summary, fields);
  optionPanel.append(details);
}

function readForm() {
  const values = {};
  for (const [name, { input, kind }] of controls) {
    if (input.type === "checkbox") {
      values[name] = input.checked;
    } else if (input.value.trim() !== "") {
      if (kind === "number" || kind === "integer") {
        values[name] = input.valueAsNumber;
      } else if (kind === "toggle") {
        values[name] = input.value === "true";
      } else {
        values[name] = input.value.trim();
      }
    }
  }
  return values;
}

function setStatus(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}

function showMobileView(view) {
  if (!mobileNavigation.getClientRects().length) return;
  workspace.dataset.view = view;
  const settings = view === "settings";
  mobilePreview.toggleAttribute("aria-current", !settings);
  mobileSettings.toggleAttribute("aria-current", settings);
  (settings ? mobileSettings : mobilePreview).setAttribute("aria-current", "true");
  window.scrollTo(0, 0);
  const heading = settings ? document.getElementById("settings-title") : previewHeading;
  heading.focus({ preventScroll: true });
}

function showChart(chart) {
  if (activeChart?.url === chart.url && !preview.hidden) return;
  activeChart = chart;
  chartViewport.clear();
  preview.hidden = true;
  empty.hidden = false;
  zoomTools.hidden = true;
  download.hidden = true;
  document.getElementById("chart-details").hidden = true;
  preview.alt = chart.projection
    ? `${displayName(chart.projection)} star chart centered at RA ${chart.ra}h and Dec ${chart.dec}°`
    : chart.filename;
  preview.src = chart.url;
}

function showLoadedChart() {
  const chart = activeChart;
  preview.hidden = false;
  empty.hidden = true;
  download.href = chart.url;
  download.download = chart.filename;
  download.hidden = false;
  zoomTools.hidden = false;
  document.getElementById("chart-details").hidden = false;
  const name = document.getElementById("chart-name");
  name.textContent = chart.projection
    ? `${displayName(chart.projection)} · ${displayName(chart.theme)}`
    : chart.filename;
  name.title = chart.filename;
  document.getElementById("chart-size").textContent =
    `${preview.naturalWidth} × ${preview.naturalHeight} px`;
  chartViewport.show();
}

async function loadSavedCharts() {
  const response = await fetch("/api/charts");
  if (!response.ok) throw new Error("Could not load saved charts.");
  savedCharts = (await response.json()).charts;
}

function selectChart(chart) {
  library.close();
  setStatus("");
  showMobileView("preview");
  showChart(chart);
  previewHeading.scrollIntoView({ block: "nearest" });
}

function renderLibrary() {
  const query = chartSearch.value.trim().toLocaleLowerCase();
  const charts = [...localCharts.values(), ...savedCharts];
  const filtered = charts.filter(chart => (chart.path ?? chart.filename).toLocaleLowerCase().includes(query));
  chartList.replaceChildren();
  if (!filtered.length) {
    libraryStatus.textContent = query ? "No charts match this search." : "No saved charts yet.";
    return;
  }
  libraryStatus.textContent = `${filtered.length} ${filtered.length === 1 ? "chart" : "charts"}`;
  const list = document.createDocumentFragment();
  for (const chart of filtered) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    if (chart.url === activeChart?.url) button.setAttribute("aria-current", "true");
    const title = document.createElement("span");
    title.textContent = chart.filename;
    const detail = document.createElement("small");
    const folder = chart.path?.slice(0, -chart.filename.length);
    const location = chart.path ? `generated/${folder}` : "Opened from this device";
    detail.textContent = `${location} · ${chartDate.format(chart.modified * 1000)}`;
    button.append(title, detail);
    button.addEventListener("click", () => selectChart(chart));
    item.append(button);
    list.append(item);
  }
  chartList.append(list);
}

async function openLibrary() {
  library.showModal();
  chartSearch.value = "";
  chartList.replaceChildren();
  libraryStatus.textContent = "Loading saved charts…";
  try {
    await loadSavedCharts();
    renderLibrary();
  } catch (error) {
    renderLibrary();
    libraryStatus.textContent = error.message;
  }
}

function openLocalCharts() {
  let first = null;
  for (const file of chartFiles.files) {
    if (!file.name.toLowerCase().endsWith(".png")) continue;
    const key = `${file.name}:${file.size}:${file.lastModified}`;
    if (!localCharts.has(key)) {
      localCharts.set(key, {
        url: URL.createObjectURL(file),
        filename: file.name,
        modified: file.lastModified / 1000,
      });
    }
    first ??= localCharts.get(key);
  }
  chartFiles.value = "";
  if (first) selectChart(first);
}

function showMatches(matches, query) {
  queryResults.hidden = !query;
  if (!query) return;
  const count = matches.length;
  document.getElementById("match-count").textContent =
    count === 0 ? `No matches for “${query}”.` : `${count} ${count === 1 ? "match" : "matches"} for “${query}”.`;
  matchesOutput.textContent = matches.join("\n\n");
  matchesOutput.hidden = count === 0;
}

async function submitSettings({ initial = false } = {}) {
  const values = readForm();
  const searchOnly = values.query && values.queryonly;
  const working = searchOnly ? "Searching catalogue…" : "Generating chart…";
  generate.disabled = true;
  generateLabel.textContent = working;
  queryResults.hidden = true;
  setStatus(working);
  try {
    const response = await fetch("/api/render", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    if (result.chart) showChart(result.chart);
    showMatches(result.matches, values.query);
    setStatus(result.chart ? "Chart ready." : "Catalogue search complete.");
    if (!initial) {
      if (!result.chart && values.query) queryResults.scrollIntoView({ block: "nearest" });
    }
  } catch (error) {
    setStatus(error.message, true);
    if (!initial && workspace.dataset.view === "preview") {
      status.scrollIntoView({ block: "nearest" });
    }
  } finally {
    generate.disabled = false;
    updateAction();
  }
}

function updateAction() {
  const { query, queryonly } = readForm();
  generateLabel.textContent = query && queryonly ? "Search catalogue" : "Generate chart";
}

async function start() {
  const libraryReady = loadSavedCharts().catch(() => {});
  const response = await fetch("/api/options");
  if (!response.ok) throw new Error("Could not load chart settings.");
  const metadata = await response.json();
  groups.forEach(([title, entries], index) => addGroup(title, entries, metadata, index === 0));
  const remaining = Object.keys(metadata).filter(name => !controls.has(name));
  if (remaining.length) {
    addGroup("Other options", remaining.map(name => [name, displayName(name)]), metadata);
  }
  reset.disabled = false;
  await libraryReady;
  const latest = savedCharts.find(chart => chart.path.startsWith("web/"));
  if (latest) {
    showChart(latest);
    setStatus("");
    generate.disabled = false;
  } else {
    await submitSettings({ initial: true });
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  if (!generate.disabled) {
    showMobileView("preview");
    submitSettings();
  }
});
form.addEventListener("input", () => {
  if (!generate.disabled) updateAction();
});
form.addEventListener("reset", () => requestAnimationFrame(updateAction));
document.getElementById("browse-charts").addEventListener("click", openLibrary);
mobilePreview.addEventListener("click", () => showMobileView("preview"));
mobileSettings.addEventListener("click", () => showMobileView("settings"));
document.getElementById("mobile-library").addEventListener("click", openLibrary);
document.getElementById("open-files").addEventListener("click", () => chartFiles.click());
chartSearch.addEventListener("input", renderLibrary);
chartFiles.addEventListener("change", openLocalCharts);
preview.addEventListener("load", showLoadedChart);
preview.addEventListener("error", () => setStatus("The chart image could not be loaded.", true));

start().catch(error => setStatus(error.message, true));
