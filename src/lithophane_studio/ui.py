"""The page shown in the Lithophane Studio tab."""
from .oneline_ui import CSS

_PAGE = r"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
/*ONELINE_CSS*/
.app { height: 100vh; display: grid; gap: var(--ol-pad); padding: var(--ol-pad);
  grid-template-columns: 340px minmax(0, 1fr) 300px; grid-template-rows: minmax(0, 1fr) auto;
  grid-template-areas: "controls stage status" "controls stage actions"; }
.controls { grid-area: controls; display: flex; flex-direction: column; gap: 12px; overflow-y: auto; min-height: 0; }
.stagewrap { grid-area: stage; display: flex; flex-direction: column; gap: 12px; min-height: 0; min-width: 0; }
.status { grid-area: status; display: flex; flex-direction: column; gap: 12px; overflow-y: auto; min-height: 0; }
.actions { grid-area: actions; display: grid; gap: var(--ol-gap); }
.stage { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: var(--ol-pad); flex: 1; min-height: 0; }
.source { overflow-y: auto; }
#crop { width: 100%; display: block; border-radius: var(--ol-radius); background: var(--ol-surface-2); cursor: move; touch-action: none; }
.result { padding: 12px; display: flex; flex-direction: column; min-height: 0; min-width: 0; }
.result .ol-preview { flex: 1; padding: 12px; overflow: hidden; background: #121212; margin-top: 8px; }
#c { display: block; }
#file { position: absolute; width: 1px; height: 1px; opacity: 0; }
#fileName { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#path { word-break: break-all; }
.ol-slider-row[hidden] { display: none; }
.ol-button:disabled { opacity: 0.5; cursor: default; }
.ol-metric[hidden] { display: none; }
#c.spins { cursor: ew-resize; touch-action: none; }
.setting { display: flex; justify-content: space-between; gap: 8px; }
.ol-field select { background: var(--orca-bg); }
.wide-input { width: 160px; }
@media (max-width: 1240px) {
  .app { grid-template-columns: 320px minmax(0, 1fr); grid-template-rows: minmax(0, 1fr) auto auto;
    grid-template-areas: "controls stage" "controls status" "controls actions"; }
  .status { flex-direction: row; max-height: 190px; }
  .status > * { flex: 1; min-width: 0; overflow-y: auto; }
  .stage { grid-template-columns: 200px minmax(0, 1fr); }
}
@media (max-width: 760px) {
  .app { display: block; height: auto; min-height: 100%; }
  .controls, .status, .stagewrap { overflow: visible; margin-bottom: 12px; }
  .stage { grid-template-columns: minmax(0, 1fr); }
  .status { flex-direction: column; max-height: none; }
  .result .ol-preview { min-height: 320px; }
  .actions { position: sticky; bottom: 0; background: var(--orca-bg); padding: 8px 0; }
}
</style>
</head>
<body>
<form class="app" id="f" onsubmit="return false">
  <div class="controls">
    <h1>Lithophane Studio</h1>
    <div class="ol-card">
      <h2>Shape and size</h2>
      <fieldset class="ol-shapes" id="shapes">
        <legend>Frame shape</legend>
        <label><input type="radio" name="shape" value="square"><i class="square" aria-hidden="true"></i><span>Square</span></label>
        <label><input type="radio" name="shape" value="circle"><i class="circle" aria-hidden="true"></i><span>Circle</span></label>
        <label><input type="radio" name="shape" value="rectangle"><i class="rectangle" aria-hidden="true"></i><span>Rectangle</span></label>
        <label><input type="radio" name="shape" value="oval"><i class="oval" aria-hidden="true"></i><span>Oval</span></label>
        <label><input type="radio" name="shape" value="rounded_rectangle" aria-label="Rounded rectangle"><i class="rounded_rectangle" aria-hidden="true"></i><span>Rounded</span></label>
        <label><input type="radio" name="shape" value="hexagon"><i class="hexagon" aria-hidden="true"><svg viewBox="0 0 14 14"><polygon points="1,7 4,1.8 10,1.8 13,7 10,12.2 4,12.2"/></svg></i><span>Hexagon</span></label>
      </fieldset>
      <label class="ol-field"><span id="widthLabel">Picture width</span> <span class="ol-input unit"><input id="width" type="number" step="1" min="20" max="230"><small>mm</small></span></label>
      <label class="ol-field" id="heightRow">Picture height <span class="ol-input unit"><input id="height" type="number" step="1" min="20" max="230"><small>mm</small></span></label>
      <div class="ol-slider-row"><label for="frame">Frame</label><input class="ol-slider" id="frame_slider" type="range" aria-label="Frame" min="0" max="15" step="0.5"><span class="ol-input unit"><input id="frame" type="number" min="0" max="15" step="0.5"><small>mm</small></span></div>
    </div>
    <div class="ol-card">
      <h2>Form</h2>
      <label class="ol-field">Form <span class="ol-input wide-input"><select id="form"><option value="flat">Flat panel</option><option value="curved">Curved panel</option><option value="cylinder">Lamp cylinder</option></select></span></label>
      <div class="ol-slider-row" id="arcRow"><label for="arc_degrees">Curve</label><input class="ol-slider" id="arc_degrees_slider" type="range" aria-label="Curve" min="20" max="330" step="5"><span class="ol-input unit"><input id="arc_degrees" type="number" min="20" max="330" step="5"><small>deg</small></span></div>
      <label class="ol-field">Print position <span class="ol-input wide-input"><select id="orientation"><option value="upright">Upright, finest detail</option><option value="lying">Lying flat</option></select></span></label>
      <label class="ol-field" id="reliefRow">Relief faces <span class="ol-input wide-input"><select id="relief_side"><option value="outside">Outward</option><option value="inside">Inward, smooth outside</option></select></span></label>
      <label class="ol-field" id="ringRow">Base ring for a light <input id="base_ring" type="checkbox"></label>
      <label class="ol-field" id="openingRow">Light opening <span class="ol-input unit"><input id="ring_opening" type="number" step="1" min="10" max="200"><small>mm</small></span></label>
      <div class="ol-muted" id="openingNote" style="margin-bottom:6px">Pick a light wider than the opening that fits the room inside.</div>
      <label class="ol-field" id="hangerRow">Hanging loop <input id="hanger" type="checkbox"></label>
    </div>
    <div class="ol-card">
      <h2>Light through the print</h2>
      <div class="ol-slider-row"><label for="thin">Brightest</label><input class="ol-slider" id="thin_slider" type="range" aria-label="Brightest" min="0.6" max="1.6" step="0.05"><span class="ol-input unit"><input id="thin" type="number" min="0.6" max="1.6" step="0.05"><small>mm</small></span></div>
      <div class="ol-slider-row"><label for="thick">Darkest</label><input class="ol-slider" id="thick_slider" type="range" aria-label="Darkest" min="2" max="5" step="0.1"><span class="ol-input unit"><input id="thick" type="number" min="2" max="5" step="0.1"><small>mm</small></span></div>
    </div>
    <details class="ol-card">
      <summary>Tone: auto, contrast, gamma</summary>
      <label class="ol-field">Auto tone <input id="auto_tone" type="checkbox"></label>
      <div class="ol-slider-row"><label for="contrast">Contrast</label><input class="ol-slider" id="contrast_slider" type="range" aria-label="Contrast" min="0.5" max="2.5" step="0.05"><span class="ol-input"><input id="contrast" type="number" min="0.5" max="2.5" step="0.05"></span></div>
      <div class="ol-slider-row"><label for="gamma">Gamma</label><input class="ol-slider" id="gamma_slider" type="range" aria-label="Gamma" min="0.5" max="2" step="0.05"><span class="ol-input"><input id="gamma" type="number" min="0.5" max="2" step="0.05"></span></div>
    </details>
    <details class="ol-card">
      <summary>Detail and filament</summary>
      <label class="ol-field">Layer height <span class="ol-input wide-input"><select id="layer_height"><option value="0.08">0.08 mm, finest</option><option value="0.12">0.12 mm</option><option value="0.16">0.16 mm, quicker</option></select></span></label>
      <label class="ol-field">Sample spacing <span class="ol-input unit"><input id="pitch" type="number" step="0.05" min="0.2" max="1"><small>mm</small></span></label>
      <label class="ol-field">Filament light loss <span class="ol-input unit"><input id="attenuation" type="number" step="0.02" min="0.2" max="4"><small>/mm</small></span></label>
      <div class="ol-muted" style="margin-top:8px">How much of the light each millimeter of this filament absorbs. Higher values print thinner.</div>
    </details>
  </div>

  <div class="stagewrap">
    <div class="stage">
      <div class="ol-card source">
        <h2>Picture</h2>
        <canvas id="crop" width="540" height="540" title="Drag to move, scroll to zoom"></canvas>
        <div class="ol-muted" style="margin:8px 0 12px">Drag to move, scroll to zoom</div>
        <div class="ol-muted" id="fileName" style="margin-bottom:8px">No picture yet</div>
        <label class="ol-field">Zoom <span class="ol-input unit"><input id="zoom" type="number" step="0.1" min="1" max="8" value="1"><small>x</small></span></label>
        <label class="ol-field">Left / right <span class="ol-input unit"><input id="panx" type="number" step="5" min="-100" max="100" value="0"><small>%</small></span></label>
        <label class="ol-field">Up / down <span class="ol-input unit"><input id="pany" type="number" step="5" min="-100" max="100" value="0"><small>%</small></span></label>
        <label class="ol-button quiet" style="margin-top:12px;cursor:pointer" id="fileLabel">Choose a picture<input id="file" type="file" accept="image/*"></label>
      </div>
      <div class="ol-card result">
        <h2>With a light behind it</h2>
        <div class="ol-segments">
          <button type="button" class="on" id="showLit">Backlit</button>
          <button type="button" id="showThickness">Thickness</button>
        </div>
        <div class="ol-preview" id="previewBox"><canvas id="c" width="10" height="10"></canvas></div>
        <div class="ol-muted" id="valuesNote" style="margin-top:8px" hidden></div>
      </div>
    </div>
    <div class="ol-metrics">
      <div class="ol-metric"><span class="ol-muted">Printed size</span><b id="mSize">-</b></div>
      <div class="ol-metric"><span class="ol-muted">Filament</span><b id="mGrams">-</b></div>
      <div class="ol-metric"><span class="ol-muted">Bright to dark</span><b id="mContrast">-</b></div>
      <div class="ol-metric" id="insideMetric" hidden><span class="ol-muted">Room inside</span><b id="mInside">-</b></div>
    </div>
  </div>

  <div class="status">
    <div class="ol-card">
      <h2>Before you slice</h2>
      <div id="checks"></div>
      <div class="ol-muted" style="margin-top:12px">Made for white PLA. Other colors absorb light differently.</div>
    </div>
    <div class="ol-card">
      <h2>Set on the model for you</h2>
      <div class="ol-muted" id="settings">Shown after the first preview.</div>
    </div>
  </div>

  <div class="actions">
    <div class="ol-muted" id="msg"></div>
    <div class="ol-muted" id="path"></div>
    <button type="button" class="ol-button" id="add">Add lithophane to plate</button>
    <button type="button" class="ol-button quiet" id="strip" title="A row of eight known thicknesses, to see how your filament passes light">Add calibration strip to plate</button>
  </div>
</form>
<script>
var CROP_LONG_SIDE = 540, IMAGE_LONG_SIDE = 1000, PREVIEW_DELAY = 350, STATE_INTERVAL = 4000;
var THICKNESS_COLORS = [[253, 231, 37], [53, 183, 121], [49, 104, 142], [68, 1, 84]];
var NUMBER_FIELDS = ["width", "height", "frame", "arc_degrees", "thin", "thick", "contrast", "gamma", "pitch", "attenuation", "ring_opening"];
var CHECKBOXES = ["auto_tone", "base_ring", "hanger"], CHOICES = ["form", "orientation", "relief_side"];
var SLIDERS = ["frame", "arc_degrees", "thin", "thick", "contrast", "gamma"];
var ONE_SIZE_HEIGHT_SHARE = { square: 1, circle: 1, hexagon: Math.sqrt(3) / 2 };
var ONE_SIZE_LABEL = { square: "Picture side", circle: "Picture diameter", hexagon: "Across corners" };
var SETTING_LABELS = { layer_height: "Layer height", wall_loops: "Walls", sparse_infill_density: "Infill", sparse_infill_pattern: "Infill pattern", wall_generator: "Wall generator", outer_wall_speed: "Outer wall speed", inner_wall_speed: "Inner wall speed", seam_position: "Seam", brim_type: "Brim" };
var image = null, source = null, timer = null, encodeTimer = null, ready = false, printer = null, last = null, view = "lit", flatPicture = null, spin = 0;
var send = function (m) { window.orca.postMessage(m); };
var el = function (i) { return document.getElementById(i); };

function msg(t, err) { var m = el("msg"); m.textContent = t || ""; m.className = err ? "ol-error" : "ol-muted"; }
function currentShape() { return document.querySelector('input[name="shape"]:checked').value; }
function isOneSize() { return currentShape() in ONE_SIZE_HEIGHT_SHARE; }

function params() {
  var p = { shape: currentShape(), layer_height: parseFloat(el("layer_height").value) };
  CHOICES.forEach(function (f) { p[f] = el(f).value; });
  CHECKBOXES.forEach(function (f) { p[f] = el(f).checked; });
  NUMBER_FIELDS.forEach(function (f) { p[f] = parseFloat(el(f).value); });
  if (isOneSize()) p.height = p.width * ONE_SIZE_HEIGHT_SHARE[currentShape()];
  return p;
}

function setParams(p) {
  NUMBER_FIELDS.forEach(function (f) { el(f).value = Math.round(p[f] * 1000) / 1000; });
  CHECKBOXES.forEach(function (f) { el(f).checked = !!p[f]; });
  CHOICES.forEach(function (f) { el(f).value = p[f]; });
  el("layer_height").value = p.layer_height;
  document.querySelector('input[name="shape"][value="' + p.shape + '"]').checked = true;
  SLIDERS.forEach(function (f) { el(f + "_slider").value = el(f).value; });
  showFields();
}

function showFields() {
  var cylinder = el("form").value === "cylinder";
  if (cylinder) document.querySelector('input[name="shape"][value="rectangle"]').checked = true;
  document.querySelectorAll('input[name="shape"]').forEach(function (r) { r.disabled = cylinder && r.value !== "rectangle"; });
  el("arcRow").hidden = el("form").value !== "curved";
  el("reliefRow").hidden = el("orientation").value === "lying";
  el("ringRow").hidden = !cylinder;
  el("openingRow").hidden = !cylinder || !el("base_ring").checked;
  el("openingNote").hidden = el("openingRow").hidden;
  el("hangerRow").hidden = cylinder;
  el("heightRow").hidden = isOneSize();
  el("widthLabel").textContent = cylinder ? "Around the lamp" : (ONE_SIZE_LABEL[currentShape()] || "Picture width");
}

function check(done, title, detail) {
  var row = document.createElement("div"), mark = document.createElement("i"), body = document.createElement("div");
  row.className = done ? "ol-check" : "ol-check todo";
  mark.textContent = done ? "✓" : "!";
  body.textContent = title;
  if (detail) {
    var note = document.createElement("div");
    note.className = "ol-muted"; note.textContent = detail;
    body.appendChild(note);
  }
  row.appendChild(mark); row.appendChild(body);
  el("checks").appendChild(row);
}

function renderChecks() {
  el("checks").innerHTML = "";
  check(!!image, image ? "Picture loaded" : "Pick a picture");
  if (!printer) return;
  var nozzleOk = printer.nozzle === null || Math.abs(printer.nozzle - printer.supported_nozzle) <= 0.001;
  check(nozzleOk, nozzleOk ? "Nozzle is " + printer.supported_nozzle + " mm" : "Use a " + printer.supported_nozzle + " mm nozzle",
    nozzleOk ? "" : "The printer preset has a " + printer.nozzle + " mm nozzle.");
  if (printer.model && printer.model.indexOf(printer.target) < 0) check(false, "Not tested on this printer", "This version is tuned for the " + printer.target + ".");
  if (printer.plate_ok === false) check(false, "Check the plate type", "The plate selected is not the Cool Plate SuperTack. In Prepare, click the plate settings and set Bed type to the plate on your printer.");
  else if (printer.plate_ok === true) check(true, "Plate is Cool Plate SuperTack");
}

function renderSettings(values) {
  var box = el("settings"); box.innerHTML = ""; box.className = "ol-muted";
  Object.keys(SETTING_LABELS).forEach(function (key) {
    if (values[key] === undefined) return;
    var row = document.createElement("div"), name = document.createElement("span"), value = document.createElement("span");
    row.className = "setting"; name.textContent = SETTING_LABELS[key]; value.textContent = readable(key, values[key]);
    row.appendChild(name); row.appendChild(value); box.appendChild(row);
  });
}

function readable(key, value) {
  if (key === "brim_type") return value === "no_brim" ? "None" : "Outer only";
  if (key === "outer_wall_speed" || key === "inner_wall_speed") return value + " mm/s";
  if (key === "layer_height") return value + " mm";
  return String(value);
}

function renderMetrics(s) {
  el("mSize").textContent = s.width_mm + " x " + s.height_mm + " mm";
  el("mGrams").textContent = "about " + Math.round(s.grams) + " g";
  el("mContrast").textContent = s.contrast_ratio + " : 1";
  el("insideMetric").hidden = s.inside_mm === null;
  if (s.inside_mm !== null) el("mInside").textContent = s.inside_mm + " mm";
}

function request() {
  if (!ready) return;
  clearTimeout(timer);
  timer = setTimeout(function () {
    if (!image) { msg("Pick a picture to see the preview."); return; }
    msg("Computing...");
    send({ cmd: "preview", params: params(), image: image });
  }, PREVIEW_DELAY);
}

function decode(data) {
  var s = atob(data), out = new Uint8Array(s.length);
  for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

function thicknessColor(value) {
  var position = (value - 1) / 254 * (THICKNESS_COLORS.length - 1), index = Math.min(Math.floor(position), THICKNESS_COLORS.length - 2), blend = position - index;
  var a = THICKNESS_COLORS[index], b = THICKNESS_COLORS[index + 1];
  return [a[0] + (b[0] - a[0]) * blend, a[1] + (b[1] - a[1]) * blend, a[2] + (b[2] - a[2]) * blend];
}

function picture() {
  if (flatPicture) return flatPicture;
  var off = document.createElement("canvas"); off.width = last.width; off.height = last.height;
  var g = off.getContext("2d"), pixels = g.createImageData(last.width, last.height), d = pixels.data;
  for (var i = 0; i < last.width * last.height; i++) {
    var color;
    if (view === "lit") color = [last.rgb[i * 3], last.rgb[i * 3 + 1], last.rgb[i * 3 + 2]];
    else color = last.thickness[i] ? thicknessColor(last.thickness[i]) : [18, 18, 18];
    d[i * 4] = color[0]; d[i * 4 + 1] = color[1]; d[i * 4 + 2] = color[2]; d[i * 4 + 3] = 255;
  }
  g.putImageData(pixels, 0, 0);
  flatPicture = off;
  return off;
}

// What a curved form looks like from the front: the visible half of the arc, foreshortened at the sides.
function wrapShape() {
  if (last.form === "cylinder") return { half: Math.PI / 2, width: last.width / Math.PI, arc: 2 * Math.PI };
  if (last.form !== "curved") return null;
  var arc = last.arc_degrees * Math.PI / 180, half = Math.min(arc / 2, Math.PI / 2);
  return { half: half, width: 2 * last.width / arc * Math.sin(half), arc: arc };
}

function drawWrapped(target, off, wrap, wide, high) {
  var reach = Math.sin(wrap.half);
  target.imageSmoothingEnabled = false;
  for (var x = 0; x < wide; x++) {
    var angle = Math.asin(((x + 0.5) / wide * 2 - 1) * reach);
    var u = last.form === "cylinder" ? (((angle / wrap.arc + 0.5 + spin) % 1) + 1) % 1 : angle / wrap.arc + 0.5;
    target.drawImage(off, Math.min(Math.floor(u * last.width), last.width - 1), 0, 1, last.height, x, 0, 1, high);
  }
}

function drawPreview() {
  if (!last) return;
  var box = el("previewBox"), room = Math.max(box.clientWidth - 24, 40), roomHigh = Math.max(box.clientHeight - 24, 40);
  var wrap = wrapShape(), shownWidth = wrap ? wrap.width : last.width, c = el("c"), ratio = window.devicePixelRatio || 1;
  var scale = Math.min(room / shownWidth, roomHigh / last.height) * ratio, off = picture();
  c.width = Math.max(1, Math.round(shownWidth * scale)); c.height = Math.max(1, Math.round(last.height * scale));
  c.style.width = (c.width / ratio) + "px"; c.style.height = (c.height / ratio) + "px";
  c.className = last.form === "cylinder" ? "spins" : "";
  var target = c.getContext("2d");
  if (wrap) { drawWrapped(target, off, wrap, c.width, c.height); return; }
  target.imageSmoothingEnabled = true; target.imageSmoothingQuality = "high";
  target.drawImage(off, 0, 0, c.width, c.height);
}
window.addEventListener("resize", drawPreview);

function setView(next) {
  view = next; flatPicture = null;
  el("showLit").className = view === "lit" ? "on" : "";
  el("showThickness").className = view === "lit" ? "" : "on";
  drawPreview();
}

var addedNotes = {
  added: "Sent to the plate. If OrcaSlicer asks, choose Import geometry only. Then go to Prepare, arrange it clear of other parts, press Slice and Print.",
  manual: "Saved, but it could not be added automatically. Drop this file on the plate:"
};

window.orca.onMessage(function (m) {
  if (m.type === "init") {
    setParams(m.params); printer = m.printer; ready = true; msg("");
    el("valuesNote").textContent = m.values_note; el("valuesNote").hidden = m.values_measured;
    renderChecks(); request();
  } else if (m.type === "state") {
    printer = m.printer; renderChecks();
  } else if (m.type === "preview") {
    last = { width: m.preview.width, height: m.preview.height, form: m.preview.form, arc_degrees: m.preview.arc_degrees, rgb: decode(m.preview.rgb), thickness: decode(m.preview.thickness) };
    flatPicture = null;
    printer = m.printer; msg(m.stage === "quick" ? "Sharpening the preview..." : ""); renderMetrics(m.stats); renderSettings(m.settings); renderChecks(); drawPreview();
  } else if (m.type === "added") {
    setBusy(false); msg(addedNotes[m.plate]);
    el("path").textContent = m.plate === "manual" ? m.path : "";
  } else if (m.type === "error") {
    setBusy(false); msg(m.message, true);
  }
});

function setBusy(busy) { el("add").disabled = busy; el("strip").disabled = busy; }
function num(id, low, high, fallback) { var v = parseFloat(el(id).value); return isNaN(v) ? fallback : Math.min(high, Math.max(low, v)); }

function artAspect() {
  if (isOneSize()) return 1 / ONE_SIZE_HEIGHT_SHARE[currentShape()];
  return num("width", 1, 1000, 1) / num("height", 1, 1000, 1);
}

function cropBox() {
  var aspect = artAspect(), zoom = num("zoom", 1, 8, 1);
  var fitsWide = source.width / source.height > aspect;
  var high = (fitsWide ? source.height : source.width / aspect) / zoom, wide = high * aspect;
  var freeX = (source.width - wide) / 2, freeY = (source.height - high) / 2;
  return { wide: wide, high: high, freeX: freeX, freeY: freeY,
    x: freeX + freeX * num("panx", -100, 100, 0) / 100, y: freeY + freeY * num("pany", -100, 100, 0) / 100 };
}

function drawCrop() {
  if (!source) return;
  var c = el("crop"), aspect = artAspect();
  c.width = aspect >= 1 ? CROP_LONG_SIDE : Math.round(CROP_LONG_SIDE * aspect);
  c.height = aspect >= 1 ? Math.round(CROP_LONG_SIDE / aspect) : CROP_LONG_SIDE;
  var b = cropBox();
  c.getContext("2d").drawImage(source, b.x, b.y, b.wide, b.high, 0, 0, c.width, c.height);
}

function encode() {
  clearTimeout(encodeTimer); encodeTimer = null;
  if (!source) return;
  var b = cropBox(), shrink = Math.min(IMAGE_LONG_SIDE / Math.max(b.wide, b.high), 1);
  var wide = Math.max(1, Math.round(b.wide * shrink)), high = Math.max(1, Math.round(b.high * shrink));
  var c = document.createElement("canvas"); c.width = wide; c.height = high;
  var g = c.getContext("2d");
  g.drawImage(source, b.x, b.y, b.wide, b.high, 0, 0, wide, high);
  var d = g.getImageData(0, 0, wide, high).data, out = new Uint8Array(wide * high);
  for (var i = 0; i < out.length; i++) out[i] = Math.round(0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]);
  var s = ""; for (var k = 0; k < out.length; k += 8192) s += String.fromCharCode.apply(null, out.subarray(k, k + 8192));
  image = { width: wide, height: high, data: btoa(s) };
  renderChecks();
  request();
}

function moved() { drawCrop(); clearTimeout(encodeTimer); encodeTimer = setTimeout(encode, 200); }

SLIDERS.forEach(function (f) {
  el(f + "_slider").addEventListener("input", function () { el(f).value = el(f + "_slider").value; });
  el(f + "_slider").addEventListener("change", request);
  el(f).addEventListener("input", function () { el(f + "_slider").value = el(f).value; });
});
NUMBER_FIELDS.concat(CHOICES, CHECKBOXES, ["layer_height"]).forEach(function (f) {
  el(f).addEventListener("change", function () { showFields(); request(); });
});
document.querySelectorAll('input[name="shape"]').forEach(function (r) { r.addEventListener("change", function () { showFields(); moved(); request(); }); });
["zoom", "panx", "pany", "width", "height"].forEach(function (id) { el(id).addEventListener("input", moved); });
el("form").addEventListener("change", moved);

var spinDrag = null;
el("c").addEventListener("pointerdown", function (ev) {
  if (!last || last.form !== "cylinder") return;
  spinDrag = { x: ev.clientX, spin: spin };
  el("c").setPointerCapture(ev.pointerId);
});
el("c").addEventListener("pointermove", function (ev) {
  if (!spinDrag) return;
  spin = spinDrag.spin - (ev.clientX - spinDrag.x) / el("c").clientWidth / 2;
  drawPreview();
});
el("c").addEventListener("pointerup", function () { spinDrag = null; });

var drag = null;
el("crop").addEventListener("pointerdown", function (ev) {
  if (!source) return;
  drag = { x: ev.clientX, y: ev.clientY, panx: num("panx", -100, 100, 0), pany: num("pany", -100, 100, 0) };
  el("crop").setPointerCapture(ev.pointerId);
});
el("crop").addEventListener("pointermove", function (ev) {
  if (!drag) return;
  var b = cropBox(), scale = b.wide / el("crop").clientWidth;
  if (b.freeX > 0) el("panx").value = Math.round(Math.min(100, Math.max(-100, drag.panx - (ev.clientX - drag.x) * scale / b.freeX * 100)));
  if (b.freeY > 0) el("pany").value = Math.round(Math.min(100, Math.max(-100, drag.pany - (ev.clientY - drag.y) * scale / b.freeY * 100)));
  moved();
});
el("crop").addEventListener("pointerup", function () { drag = null; });
el("crop").addEventListener("wheel", function (ev) {
  if (!source) return;
  ev.preventDefault();
  el("zoom").value = (Math.min(8, Math.max(1, num("zoom", 1, 8, 1) * (ev.deltaY < 0 ? 1.1 : 0.9)))).toFixed(2);
  moved();
}, { passive: false });

el("file").addEventListener("change", function (ev) {
  var file = ev.target.files[0];
  if (!file) return;
  var reader = new FileReader();
  reader.onload = function () {
    var img = new Image();
    img.onload = function () {
      source = img;
      el("fileName").textContent = file.name;
      el("fileLabel").firstChild.textContent = "Choose another picture";
      el("zoom").value = 1; el("panx").value = 0; el("pany").value = 0;
      if (!isOneSize()) el("height").value = Math.round(num("width", 20, 230, 100) * img.height / img.width);
      drawCrop(); encode();
    };
    img.onerror = function () { msg("This image could not be read.", true); };
    img.src = reader.result;
  };
  reader.readAsDataURL(file);
});

el("add").addEventListener("click", function () {
  if (encodeTimer !== null) encode();
  if (!image) { msg("Pick a picture first.", true); return; }
  setBusy(true); msg("Building the model. A large panel takes up to a minute...");
  send({ cmd: "add", params: params(), image: image });
});
el("strip").addEventListener("click", function () {
  setBusy(true); msg("Building the strip...");
  send({ cmd: "strip" });
});
el("showLit").addEventListener("click", function () { setView("lit"); });
el("showThickness").addEventListener("click", function () { setView("thickness"); });

// The presets change on other tabs, so re-read them when this tab comes back and while it is shown.
document.addEventListener("visibilitychange", function () { if (!document.hidden) send({ cmd: "state" }); });
setInterval(function () { if (!document.hidden) send({ cmd: "state" }); }, STATE_INTERVAL);
send({ cmd: "init" });
</script>
</body>
</html>
"""

PAGE_HTML = _PAGE.replace("/*ONELINE_CSS*/", CSS)
