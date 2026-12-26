"""Behavior of the tab: one script, plain ES5 for the embedded browser."""

PAGE_SCRIPT = r"""
var CROP_LONG_SIDE = 540, IMAGE_LONG_SIDE = 1000, PREVIEW_DELAY = 350, STATE_INTERVAL = 4000;
var THICKNESS_COLORS = [[253, 231, 37], [53, 183, 121], [49, 104, 142], [68, 1, 84]];
var NUMBER_FIELDS = ["width", "height", "frame", "arc_degrees", "thin", "thick", "contrast", "gamma", "pitch", "attenuation", "ring_opening", "hole_size", "corner_radius", "color_layers", "color_pixel"];
var PICTURE_FIELDS = ["contrast", "gamma"], standard = {};
var CHECKBOXES = ["auto_tone", "base_ring", "color_mode"], CHOICES = ["form", "orientation", "relief_side", "keyring", "position", "corners"];
var SLIDERS = ["frame", "arc_degrees", "thin", "thick", "contrast", "gamma"];
var ONE_SIZE_HEIGHT_SHARE = {}, KEYCHAIN_SIZE = 40, KEYCHAIN_FRAME = 3, KEYCHAIN_FIRST_SHAPE = "heart", KEYCHAIN_MIN_FRAME = 1, KEYRING_MIN_FRAME = /*KEYRING_MIN_FRAME*/;
var CORNERED_SHAPES = ["square", "rectangle"];
// Keyrings whose opening is a wide slot: upright on a curved panel its top is a curved bridge.
var SLOT_OPENINGS = /*SLOT_OPENINGS*/;
var COLOR_CHANNELS_SENT = 3, LAYER_TOLERANCE = 0.001;
var colorNames = ["White", "Cyan", "Magenta", "Yellow"], colorValues = null;
var FILAMENT_NOTES = { mono: "White PLA", color: "White, cyan, magenta and yellow PLA" };
var FILAMENT_TITLES = { mono: "Made for white PLA. Other colors absorb light differently.",
  color: "Made for white PLA with ordinary cyan, magenta and yellow PLA in thin layers. The colors you see are estimates until you measure your own with the color strip." };
var limits = { min: 20, flat_max: 230, around_max: 753 }, TIME_ROUNDING = 5;
var ONE_SIZE_LABEL = { square: "Picture side", circle: "Picture diameter", hexagon: "Across corners" };
var SETTING_LABELS = { layer_height: "Layer height", wall_loops: "Walls", sparse_infill_density: "Infill", sparse_infill_pattern: "Infill pattern", wall_generator: "Wall generator", outer_wall_speed: "Outer wall speed", inner_wall_speed: "Inner wall speed", seam_position: "Seam", brim_type: "Brim" };
var suggestions = [], applying = false;
var image = null, source = null, timer = null, encodeTimer = null, ready = false, printer = null, last = null, view = "lit" /* or "off", "thickness" */, flatPicture = null, spin = 0;
// The example keeps the preview alive until a photo is chosen. It is never `image`, so it can never be added to the plate.
var UPDATING = "Updating the preview...", newestPreview = 0;
var example = null, shapeTouched = false, shapeBeforeKeychain = null, modelsBeforeAdd = null, ownBeforeAdd = null, justAdded = false;
var KEYCHAIN_LARGEST = 60, LAMP_FRAME = 3, PANEL_FRAME = 4, LAMP_HEIGHT = { min: 80, max: 180 };
// Small, medium and large, in mm: the long side, or the way around for a lamp.
var SIZES = { panel: [100, 140, 180], curved: [120, 150, 180], lamp: [200, 250, 300], keychain: [35, 40, 50] };
var USUAL_SIZE = { panel: 0, curved: 1, lamp: 1, keychain: 1 };
var valuesNote = "", COLOR_VALUES_NOTE = "An estimate for ordinary PLA. Colors in a real print can look different.";
var MAKE_NOTES = {
  panel: "Stands on a shelf by itself. Put a light or a window behind it.",
  lying: "Has no foot to stand on: hang it in a window or lean it against a light.",
  curved: "Stands by itself and wraps around a small light.",
  lamp: "A round shade for a small LED light. Drag the picture to turn it.",
  keychain: "Small, with a tab for a key ring. Zoom in until one face fills it."
};
// What the photo check looks for. The backend stretches every photo to its full range, so a dim or pale photo still
// prints well; what it cannot save is a photo with almost no tones, or one whose subject is a small light spot in the
// dark. Tried in the preview: a cat photo at 40% contrast (39 levels) is fine, the moon (26 levels) is only blotches.
// So few tones are a fault only when they are also crowded together, as on the moon; a dark cat with 25 spreads evenly.
var CHECK_SAMPLE = 64, FEWEST_TONES = 12, FEW_TONES = 30, CROWDED_MIDDLE = 0.33, DULL_TONES = 60, MOSTLY_DARK_SHARE = 0.25, PIXELS_PER_MM = 2.5;
var send = function (m) { window.orca.postMessage(m); };
var el = function (i) { return document.getElementById(i); };

function msg(t, err) { var m = el("msg"); m.textContent = t || ""; m.className = err ? "ol-error" : "ol-muted"; }
function msgNextStep(t, needsCare) { msg(t); el("msg").className = needsCare ? "next-step care" : "next-step"; }
function currentShape() { return document.querySelector('input[name="shape"]:checked').value; }
function isOneSize() { return currentShape() in ONE_SIZE_HEIGHT_SHARE; }

function params() {
  var p = { shape: currentShape(), layer_height: parseFloat(el("layer_height").value) };
  CHOICES.forEach(function (f) { p[f] = el(f).value; });
  CHECKBOXES.forEach(function (f) { p[f] = el(f).checked; });
  NUMBER_FIELDS.forEach(function (f) { p[f] = parseFloat(el(f).value); });
  if (isOneSize()) p.height = p.width * ONE_SIZE_HEIGHT_SHARE[currentShape()];
  p.color_slots = colorNames.map(function (_, i) { return parseInt(el("slot_" + i).value, 10); });
  p.color_values = colorValues;
  return p;
}

function setParams(p) {
  NUMBER_FIELDS.forEach(function (f) { el(f).value = Math.round(p[f] * 1000) / 1000; });
  CHECKBOXES.forEach(function (f) { el(f).checked = !!p[f]; });
  CHOICES.forEach(function (f) { el(f).value = p[f]; });
  el("layer_height").value = p.layer_height;
  (p.color_slots || []).forEach(function (slot, i) { el("slot_" + i).value = slot; });
  colorValues = p.color_values || null;
  document.querySelector('input[name="shape"][value="' + p.shape + '"]').checked = true;
  SLIDERS.forEach(function (f) { el(f + "_slider").value = el(f).value; });
  showFields(); wasOneSize = isOneSize();
}

function inColor() { return el("color_mode").checked; }

function showValuesNote() { el("valuesNote").textContent = inColor() ? COLOR_VALUES_NOTE : valuesNote; }

// Color bands are layers, so a color print is a flat panel lying on the plate.
function showColorFields() {
  var colored = inColor();
  if (colored) { el("form").value = "flat"; el("orientation").value = "lying"; }
  el("form").querySelectorAll('option').forEach(function (o) { o.disabled = colored && o.value !== "flat"; });
  el("orientation").querySelector('option[value="upright"]').disabled = colored;
  el("colorRows").hidden = !colored;
  el("colorValuesNote").hidden = !colorValues;
  el("filamentNote").querySelector("b").textContent = colored ? FILAMENT_NOTES.color : FILAMENT_NOTES.mono;
  el("filamentNote").title = colored ? FILAMENT_TITLES.color : FILAMENT_TITLES.mono;
  el("amsOrder").textContent = "AMS order: " + colorNames.map(function (name, i) { return "slot " + el("slot_" + i).value + " " + name; }).join(", ");
}

function showFields() {
  showColorFields();
  var cylinder = el("form").value === "cylinder", bent = el("form").value !== "flat";
  var noKeyring = cylinder || el("keyring").value === "none";
  if (cylinder) document.querySelector('input[name="shape"][value="rectangle"]').checked = true;
  document.querySelectorAll('input[name="shape"]').forEach(function (r) { r.disabled = cylinder && r.value !== "rectangle"; });
  // A curved panel or a lamp lying on the plate would be an arch with nothing under it.
  if (bent) el("orientation").value = "upright";
  el("orientation").querySelector('option[value="lying"]').disabled = bent;
  var lowestFrame = Math.max(isKeychainShape() ? KEYCHAIN_MIN_FRAME : 0, noKeyring ? 0 : KEYRING_MIN_FRAME);
  el("frame").min = lowestFrame; el("frame_slider").min = lowestFrame;
  if (parseFloat(el("frame").value) < lowestFrame) { el("frame").value = lowestFrame; el("frame_slider").value = lowestFrame; }
  el("width").min = limits.min; el("height").min = limits.min;
  el("width").max = cylinder ? limits.around_max : limits.flat_max; el("height").max = limits.flat_max;
  el("arcRow").hidden = el("form").value !== "curved";
  el("reliefRow").hidden = el("orientation").value === "lying";
  el("ringRow").hidden = !cylinder;
  el("openingRow").hidden = !cylinder || !el("base_ring").checked;
  el("openingNote").hidden = el("openingRow").hidden;
  el("keyringRow").hidden = cylinder;
  el("holeRow").hidden = noKeyring; el("positionRow").hidden = noKeyring;
  // OrcaSlicer flags that bridge as a floating cantilever; the note says why and what avoids it.
  el("loopNote").hidden = el("form").value !== "curved" || SLOT_OPENINGS.indexOf(el("keyring").value) < 0;
  el("cornersRow").hidden = CORNERED_SHAPES.indexOf(currentShape()) < 0;
  el("radiusRow").hidden = el("cornersRow").hidden || el("corners").value === "sharp";
  el("heightRow").hidden = isOneSize();
  showMake();
  el("widthLabel").textContent = cylinder ? "Around the lamp" : (ONE_SIZE_LABEL[currentShape()] || "Picture width");
}

function setField(id, value) {
  el(id).value = value;
  if (SLIDERS.indexOf(id) >= 0) el(id + "_slider").value = value;
}

function longSide() { return isOneSize() ? num("width", 1, 1000, 1) : Math.max(num("width", 1, 1000, 1), num("height", 1, 1000, 1)); }

function pickShape(shape) { document.querySelector('input[name="shape"][value="' + shape + '"]').checked = true; }

function currentMake() {
  if (el("form").value === "cylinder") return "lamp";
  if (el("form").value === "curved") return "curved";
  return longSide() <= KEYCHAIN_LARGEST && el("keyring").value !== "none" ? "keychain" : "panel";
}

function showMake() {
  var make = currentMake(), size = make === "lamp" ? num("width", 1, 1000, 1) : longSide();
  document.querySelectorAll("#makes button").forEach(function (b) {
    var on = b.dataset.make === make, bent = b.dataset.make === "curved" || b.dataset.make === "lamp";
    b.classList.toggle("on", on); b.setAttribute("aria-pressed", on);
    b.disabled = bent && inColor(); b.title = b.disabled ? "Color pictures are flat. Turn off Color picture first." : "";
  });
  el("makeNote").textContent = MAKE_NOTES[make === "panel" && el("orientation").value === "lying" ? "lying" : make];
  document.querySelectorAll("#sizes button").forEach(function (b) {
    var value = SIZES[make][Number(b.dataset.size)];
    b.classList.toggle("on", value === size); b.setAttribute("aria-pressed", value === size);
    b.querySelector("small").textContent = (make === "lamp" ? Math.round(value / Math.PI) : value) + " mm" + (make === "lamp" ? " wide" : "");
  });
  el("shapeSection").hidden = make === "lamp";
  el("frameDetails").querySelector("summary").textContent = make === "lamp" ? "Frame" : "Frame and hanging";
  el("shapeName").textContent = document.querySelector('input[name="shape"]:checked').parentNode.textContent.trim();
}

function photoRatio() { var shown = source || example; return shown ? shown.width / shown.height : 1; }

// Width and height for a long side, or a way around a lamp, with the picture's own proportions kept.
function fitSize(size, ratio) {
  var lamp = el("form").value === "cylinder";
  if (lamp) {
    el("width").value = size;
    el("height").value = Math.round(Math.min(LAMP_HEIGHT.max, Math.max(LAMP_HEIGHT.min, size / ratio)));
  } else if (isOneSize()) {
    el("width").value = size;
  } else {
    el("width").value = Math.max(limits.min, Math.round(ratio >= 1 ? size : size * ratio));
    el("height").value = Math.max(limits.min, Math.round(ratio >= 1 ? size / ratio : size));
  }
}

function refresh() { showFields(); moved(); request(); }

// The keychain button brought its own shape; one the user picked stays.
function leaveKeychain() {
  setField("frame", PANEL_FRAME);
  if (!shapeBeforeKeychain) return;
  pickShape(shapeBeforeKeychain); shapeBeforeKeychain = null;
  wasOneSize = isOneSize(); showWhole(photoRatio());
}

function startMake(make) {
  var before = currentMake();
  if (make === before) return;
  el("form").value = { panel: "flat", curved: "curved", lamp: "cylinder" }[make];
  el("keyring").value = "none";
  if (!inColor()) el("orientation").value = "upright";
  if (before === "keychain") leaveKeychain();
  if (make === "lamp") { setField("frame", Math.max(LAMP_FRAME, num("frame", 0, 15, LAMP_FRAME))); el("base_ring").checked = true; }
  showFields();
  fitSize(SIZES[make][USUAL_SIZE[make]], photoRatio());
  refresh();
}

function check(done, title, detail) {
  if (done) return;
  var row = document.createElement("div"), mark = document.createElement("i"), body = document.createElement("div");
  row.className = "ol-check todo";
  mark.textContent = "!";
  body.textContent = title;
  if (detail) {
    var note = document.createElement("div");
    note.className = "ol-muted"; note.textContent = detail;
    body.appendChild(note);
  }
  row.appendChild(mark); row.appendChild(body);
  el("checks").appendChild(row);
}

// Only what needs doing is listed; with nothing to do one quiet line says so.
function renderChecks() {
  el("checks").innerHTML = "";
  if (printer) renderPrinterChecks();
  el("checksBox").hidden = !el("checks").children.length;
  el("readyNote").hidden = !printer || !image || !el("checksBox").hidden || suggestions.length > 0 || justAdded;
}

function renderPrinterChecks() {
  var nozzleOk = printer.nozzle === null || Math.abs(printer.nozzle - printer.supported_nozzle) <= 0.001;
  check(nozzleOk, "Use a " + printer.supported_nozzle + " mm nozzle", "The printer preset has a " + printer.nozzle + " mm nozzle.");
  if (printer.model && printer.model.indexOf(printer.target) < 0) check(false, "Not tested on this printer", "This version is tuned for the " + printer.target + ".");
  if (printer.plate_ok === false) check(false, "Check the plate type", "The plate selected is not the Cool Plate SuperTack. In Prepare, click the plate settings and set Bed type to the plate on your printer.");
  if (inColor()) renderColorChecks();
}

function onPlate() { return printer && printer.plate ? printer.plate.models : 0; }

function newestOwn() { return printer && printer.plate && printer.plate.own || 0; }

// Before an add, any model in the project may be in the way. Once it is added, only one on the same plate is.
function sharesPlate() { return followsAdded() ? printer.plate.shared : onPlate() > 0; }

var COPY_BUTTONS = ["saveCopyAdd", "stripCopy", "colorStripCopy"];

// True under every OrcaSlicer load setting: the question comes only if OrcaSlicer is set to ask.
function renderPlate() {
  el("plateNote").hidden = !image || justAdded || !onPlate();
  COPY_BUTTONS.forEach(function (id) { el(id).hidden = !printer || !printer.plate || !printer.plate.unsaved; });
}

function suggested(key) { return suggestions.some(function (row) { return row.key === key; }); }

// One row per setting the lithophane needs changed. Apply asks OrcaSlicer before it writes the process preset.
function renderSuggestions(rows) {
  suggestions = rows || [];
  var box = el("suggestions"); box.innerHTML = "";
  el("suggestCard").hidden = !suggestions.length && !el("suggestMsg").textContent;
  suggestions.forEach(function (row) {
    var line = document.createElement("div"), change = document.createElement("b"), reason = document.createElement("div");
    line.className = "suggestion";
    change.textContent = row.label + " " + row.before + " → " + row.after;
    reason.className = "ol-muted"; reason.textContent = row.can_apply ? row.reason : row.reason + " " + row.note;
    line.appendChild(change);
    if (row.can_apply) {
      var apply = document.createElement("button");
      apply.type = "button"; apply.className = "ol-button apply"; apply.textContent = "Apply"; apply.dataset.key = row.key;
      apply.disabled = applying;
      apply.onclick = function () { applyRow(row.key); };
      line.appendChild(apply);
    } else {
      line.appendChild(document.createElement("span"));
    }
    line.appendChild(reason); box.appendChild(line);
  });
}

function applyRow(key) {
  applying = true; suggestMsg(""); renderSuggestions(suggestions);
  send({ cmd: "apply", key: key });
}

function applyDone(text) {
  applying = false; suggestMsg(text); renderSuggestions(suggestions); send({ cmd: "state" });
}

function suggestMsg(text) { el("suggestMsg").textContent = text || ""; }

function renderColorChecks() {
  var wanted = printer.color_first_layer, first = printer.first_layer;
  if (first !== null && first !== undefined && !suggested("initial_layer_print_height")) {
    var firstOk = Math.abs(first - wanted) <= LAYER_TOLERANCE;
    check(firstOk, firstOk ? "First layer is " + wanted + " mm" : "Set the first layer to " + wanted + " mm",
      firstOk ? "" : "The colors stand on a white first layer of " + wanted + " mm. Set Initial layer height to " + wanted + " mm in the process settings.");
  }
  if (suggested("enable_prime_tower")) { /* the row under Print settings to change says it */ }
  else if (printer.tower_on === false) check(false, "Turn the prime tower on", "A color print changes filament on many layers. The prime tower keeps the old color off the picture.");
  else if (printer.tower_on === true) check(true, "Prime tower is on");
  // OrcaSlicer refuses to slice a prime tower with mixed layer heights, and reports it only after the add.
  check(!sharesPlate(), "Give a color print its own plate", "OrcaSlicer slices a prime tower only when every model on the plate has the same layer height. Your project already has other models.");
  check(false, "Check each part's filament", "After adding, each color part shows its AMS slot in the object list. Make sure the slots hold " + colorNames.join(", ") + ".");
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

function readableTime(minutes) {
  var rounded = Math.max(TIME_ROUNDING, Math.round(minutes / TIME_ROUNDING) * TIME_ROUNDING), hours = Math.floor(rounded / 60), rest = rounded % 60;
  if (!hours) return "about " + rest + " min";
  return "about " + hours + " h" + (rest ? " " + rest + " min" : "");
}

function renderMetrics(s) {
  el("mSize").textContent = s.width_mm + " x " + s.height_mm + " mm";
  el("mGrams").textContent = "about " + Math.round(s.grams) + " g";
  el("mTime").textContent = readableTime(s.minutes);
  var wantsRing = el("form").value === "cylinder" && el("base_ring").checked;
  el("ringNote").hidden = !wantsRing || s.base_ring;
  el("openingRow").hidden = el("openingRow").hidden || !s.base_ring;
  el("openingNote").hidden = el("openingRow").hidden;
  if (s.inside_mm !== null) el("openingNote").textContent = "Use a light wider than the opening and narrower than " + Math.floor(s.inside_mm) + " mm, the room inside.";
  el("mContrast").textContent = s.contrast_ratio + " : 1";
  el("changesMetric").hidden = s.filament_changes === undefined;
  if (s.filament_changes !== undefined) el("mChanges").textContent = "about " + s.filament_changes;
  el("insideMetric").hidden = s.inside_mm === null;
  if (s.inside_mm !== null) el("mInside").textContent = s.inside_mm + " mm";
}

// Until its own reply arrives, the picture on screen shows an earlier photo or setting and has to look that way.
function waitForPreview() {
  stale(true); el("sharpening").hidden = true;
  if (!building) msg(UPDATING);
}

// A detailed preview takes seconds, so the reply to an earlier request can arrive after a newer one was sent.
function isOutdatedPreview(m) {
  return (m.type === "preview" || m.cmd === "preview") && m.request !== newestPreview;
}

function request() {
  if (!ready) return;
  clearTimeout(timer); justAdded = false; renderPlate();
  if (!source && !example) return;
  var number = ++newestPreview;
  waitForPreview();
  timer = setTimeout(function () {
    send({ cmd: "preview", request: number, params: params(), image: image || encodePicture(example) });
  }, PREVIEW_DELAY);
}

function decode(data) {
  var s = atob(data), out = new Uint8Array(s.length);
  for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

var addedNotes = {
  added: "Sent to your plate. Next: open Prepare and slice.",
  asked: "Sent to OrcaSlicer. If it asks how to open the file, choose Import geometry only. Next: open Prepare and slice.",
  manual: "Saved, but it could not be added automatically. Drop this file on the plate:"
};
var ON_PLATE_NOTE = "It is on your plate. Next: open Prepare, then Slice plate and print.";

var OVERLAPPING_NOTE = "It is on your plate, but on top of another model. In Prepare, press Shift+A: OrcaSlicer moves them apart. Then slice.";
var COLOR_BESIDE_NOTE = "It is on your plate, next to another model. A color print needs its own plate: in Prepare, move it to a new plate, then slice.";
var COLOR_OVERLAPPING_NOTE = "It is on your plate, but on top of another model. A color print needs its own plate: in Prepare, move it to a new plate, then slice.";
var addedParts = "", addedModel = 0, toldNote = "";

function onPlateNote() {
  var plate = printer.plate;
  if (addedParts && plate.shared) return plate.overlapping ? COLOR_OVERLAPPING_NOTE : COLOR_BESIDE_NOTE;
  return plate.overlapping ? OVERLAPPING_NOTE : ON_PLATE_NOTE;
}

function followsAdded() { return justAdded && addedModel > 0 && newestOwn() === addedModel; }

// Only a newer model of ours proves the add; after Cancel the neutral note stays, whatever else the user adds.
// A proved add is then followed until the next change, so the note about another model goes away once they stand apart.
function confirmAdded() {
  if (building) return;
  if (ownBeforeAdd !== null && newestOwn() > ownBeforeAdd) { ownBeforeAdd = null; addedModel = newestOwn(); toldNote = ""; }
  else if (!followsAdded()) return;
  var note = onPlateNote();
  if (note === toldNote) return;
  toldNote = note;
  msgNextStep(note + addedParts, printer.plate.overlapping);
}

window.orca.onMessage(function (m) {
  if (isOutdatedPreview(m)) return;
  if (m.type === "init") {
    ONE_SIZE_HEIGHT_SHARE = m.shape_shares; limits = m.limits || limits;
    standard = m.standard; setParams(m.params); printer = m.printer; ready = true; msg(""); renderSuggestions(m.suggestions);
    valuesNote = m.values_note; showValuesNote(); el("valuesNote").hidden = m.values_measured;
    if (m.color) { colorNames = m.color.names; el("colorNote").textContent = m.color.note; el("colorNote").hidden = m.color.measured; showFields(); }
    renderChecks(); renderPlate(); loadExample();
  } else if (m.type === "state") {
    printer = m.printer; renderSuggestions(m.suggestions); confirmAdded(); renderChecks(); renderPlate();
  } else if (m.type === "applied") {
    applyDone(m.label + " is now " + m.after + " in the process preset. Save the preset to keep it.");
  } else if (m.type === "apply_canceled") {
    applyDone("");
  } else if (m.type === "apply_error") {
    applyDone(m.message);
  } else if (m.type === "preview") {
    last = { width: m.preview.width, height: m.preview.height, form: m.preview.form, arc_degrees: m.preview.arc_degrees, color: inColor(), rgb: decode(m.preview.rgb), thickness: decode(m.preview.thickness) };
    flatPicture = null; stale(false);
    printer = m.printer; if (el("msg").textContent === UPDATING) msg(""); el("sharpening").hidden = m.stage !== "quick"; renderMetrics(m.stats); renderSettings(m.settings); renderChecks(); renderPlate(); drawPreview();
  } else if (m.type === "color_values") {
    colorValues = m.values; setBusy(false); showFields(); msg("Your measured colors are in use."); request();
  } else if (m.type === "added") {
    setBusy(false); addedParts = partsNote(m.parts); addedModel = 0; justAdded = m.plate === "added";
    msg((m.plate === "added" && modelsBeforeAdd ? addedNotes.asked : addedNotes[m.plate]) + addedParts);
    el("path").textContent = m.plate === "manual" ? m.path : "";
    renderPlate(); send({ cmd: "state" });
  } else if (m.type === "copy_saved") {
    el("copyPath").textContent = m.path; el("copyNote").hidden = false; msg(BUILDING);
  } else if (m.type === "error") {
    setBusy(false); msg(m.message, true); if (m.cmd === "preview") stale(true); else ownBeforeAdd = null;
  }
});

function partsNote(parts) {
  if (!parts || parts.length < 2) return "";
  return " It has " + parts.length + " parts: " + parts.join(", ") + ". Check each part's filament before slicing.";
}

// The picture and its numbers belong to an earlier photo or setting.
function stale(old) { el("previewBox").classList.toggle("stale", old); document.querySelector(".facts").classList.toggle("stale", old); }
function setBusy(busy) { building = busy; ["strip", "colorStrip", "fitColor"].concat(COPY_BUTTONS).forEach(function (id) { el(id).disabled = busy; }); el("add").disabled = busy || !image; }
function num(id, low, high, fallback) { var v = parseFloat(el(id).value); return isNaN(v) ? fallback : Math.min(high, Math.max(low, v)); }

function artAspect() {
  if (isOneSize()) return 1 / ONE_SIZE_HEIGHT_SHARE[currentShape()];
  return num("width", 1, 1000, 1) / num("height", 1, 1000, 1);
}

function cropBox(photo) {
  var aspect = artAspect(), zoom = num("zoom", 1, 8, 1);
  var fitsWide = photo.width / photo.height > aspect;
  var high = (fitsWide ? photo.height : photo.width / aspect) / zoom, wide = high * aspect;
  var freeX = (photo.width - wide) / 2, freeY = (photo.height - high) / 2;
  return { wide: wide, high: high, freeX: freeX, freeY: freeY,
    x: freeX + freeX * num("panx", -100, 100, 0) / 100, y: freeY + freeY * num("pany", -100, 100, 0) / 100 };
}

function drawCrop() {
  if (!source) return;
  var c = el("crop"), aspect = artAspect();
  c.width = aspect >= 1 ? CROP_LONG_SIDE : Math.round(CROP_LONG_SIDE * aspect);
  c.height = aspect >= 1 ? Math.round(CROP_LONG_SIDE / aspect) : CROP_LONG_SIDE;
  var b = cropBox(source);
  c.getContext("2d").drawImage(source, b.x, b.y, b.wide, b.high, 0, 0, c.width, c.height);
}

function encodePicture(photo) {
  var b = cropBox(photo), shrink = Math.min(IMAGE_LONG_SIDE / Math.max(b.wide, b.high), 1);
  var wide = Math.max(1, Math.round(b.wide * shrink)), high = Math.max(1, Math.round(b.high * shrink));
  var g = newCanvas(wide, high).getContext("2d");
  g.drawImage(photo, b.x, b.y, b.wide, b.high, 0, 0, wide, high);
  var d = g.getImageData(0, 0, wide, high).data, colored = inColor();
  var out = colored ? rgbBytes(d, wide * high) : grayBytes(d, wide * high);
  var s = ""; for (var k = 0; k < out.length; k += 8192) s += String.fromCharCode.apply(null, out.subarray(k, k + 8192));
  return colored ? { width: wide, height: high, channels: 3, data: btoa(s) } : { width: wide, height: high, data: btoa(s) };
}

function encode() {
  clearTimeout(encodeTimer); encodeTimer = null;
  if (!source) return;
  image = encodePicture(source);
  showPhotoState(); renderChecks();
  request();
}

function showPhotoState() {
  document.querySelector(".app").classList.add("has-photo");
  el("photoTools").hidden = false; el("fileName").hidden = false; el("fileLabel").classList.add("quiet");
  el("example").hidden = true; el("tips").hidden = true;
  if (!building) el("add").disabled = false;
  renderVerdict();
}

// The tones of the part of the photo that will be printed, 0 to 255.
function photoTones() {
  var b = cropBox(source), g = newCanvas(CHECK_SAMPLE, CHECK_SAMPLE).getContext("2d");
  g.drawImage(source, b.x, b.y, b.wide, b.high, 0, 0, CHECK_SAMPLE, CHECK_SAMPLE);
  var gray = grayBytes(g.getImageData(0, 0, CHECK_SAMPLE, CHECK_SAMPLE).data, CHECK_SAMPLE * CHECK_SAMPLE).sort();
  function level(share) { return gray[Math.floor(gray.length * share)]; }
  var darkest = level(0.05);
  return { spread: level(0.95) - darkest, middleHalf: level(0.75) - level(0.25), median: level(0.5) - darkest };
}

function tooFewPixels() { return cropBox(source).wide / num("width", 1, 1000, 1) < PIXELS_PER_MM; }

function almostOneTone(tones) {
  return tones.spread < FEWEST_TONES || (tones.spread < FEW_TONES && tones.middleHalf < CROWDED_MIDDLE * tones.spread);
}

// Judged in the words of someone choosing a photo.
function photoProblem(tones) {
  if (tooFewPixels()) return "This photo has too few pixels for this size and will look soft. Use the original photo, zoom out, or pick a smaller size.";
  if (almostOneTone(tones)) return "This photo is almost one tone, so there is little to show. One with clearer light and shadow will print better.";
  if (tones.median / tones.spread < MOSTLY_DARK_SHARE) return "Most of this photo is dark, so little light will come through. Zoom in on the bright part, or use a brighter one.";
  return "";
}

function goodPhotoNote(tones) {
  if (tones.spread < DULL_TONES && el("auto_tone").checked) return "This photo is flat, but it will print well: its light and dark parts are stretched for you.";
  return "Good photo: clear light and dark parts.";
}

function renderVerdict() {
  var tones = photoTones(), problem = photoProblem(tones);
  el("verdict").hidden = false; el("verdict").className = problem ? "verdict todo" : "verdict";
  el("verdict").textContent = problem || goodPhotoNote(tones);
}

function loadExample() {
  var img = new Image();
  img.onload = function () { example = img; showWhole(img.width / img.height); showFields(); request(); };
  img.src = EXAMPLE_PHOTO;
}

function grayBytes(d, count) {
  var out = new Uint8Array(count);
  for (var i = 0; i < count; i++) out[i] = Math.round(0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]);
  return out;
}

function rgbBytes(d, count) {
  var out = new Uint8Array(count * COLOR_CHANNELS_SENT);
  for (var i = 0; i < count; i++) for (var c = 0; c < COLOR_CHANNELS_SENT; c++) out[i * COLOR_CHANNELS_SENT + c] = d[i * 4 + c];
  return out;
}

function moved() { drawCrop(); clearTimeout(encodeTimer); encodeTimer = setTimeout(encode, 200); }

SLIDERS.forEach(function (f) {
  el(f + "_slider").addEventListener("input", function () { el(f).value = el(f + "_slider").value; });
  el(f + "_slider").addEventListener("change", request);
  el(f).addEventListener("input", function () { el(f + "_slider").value = el(f).value; });
});
// Runs before the listeners below, while the form still says what the user had chosen.
el("color_mode").addEventListener("change", function () {
  // ordinary PLA only lets light through thin color layers, so color mode starts on the thinnest layer
  if (inColor()) el("layer_height").value = "/*COLOR_LAYER_HEIGHT*/";
  // color prints flat only; a lamp's way around would be too wide for a panel, so a bent form starts over as one
  if (inColor() && el("form").value !== "flat") startMake("panel");
  showValuesNote(); encode();
});
NUMBER_FIELDS.concat(CHOICES, CHECKBOXES, ["layer_height"]).forEach(function (f) {
  el(f).addEventListener("change", function () { showFields(); request(); });
});
var wasOneSize = true;
function changeShape() {
  shapeTouched = true; shapeBeforeKeychain = null;
  if (!isOneSize() && wasOneSize) fitSize(num("width", 1, 1000, 100), photoRatio());
  wasOneSize = isOneSize();
  refresh();
}
document.querySelectorAll('input[name="shape"]').forEach(function (r) { r.addEventListener("change", changeShape); });
["zoom", "width", "height"].forEach(function (id) { el(id).addEventListener("input", moved); });
el("form").addEventListener("change", moved);
colorNames.forEach(function (_, i) { el("slot_" + i).addEventListener("change", function () { showFields(); request(); }); });

var spinDrag = null;
el("c").addEventListener("pointerdown", function (ev) {
  if (!last || last.form !== "cylinder") return;
  spinDrag = { x: ev.clientX, spin: spin };
  el("c").setPointerCapture(ev.pointerId);
});
el("c").addEventListener("pointermove", function (ev) {
  if (!spinDrag) return;
  spin = spinDrag.spin - (ev.clientX - spinDrag.x) / shownWide / 2;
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
  var b = cropBox(source), scale = b.wide / el("crop").clientWidth;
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

el("crop").addEventListener("keydown", function (ev) {
  var step = { ArrowLeft: ["panx", -5], ArrowRight: ["panx", 5], ArrowUp: ["pany", -5], ArrowDown: ["pany", 5] }[ev.key];
  if (!source || !step) return;
  ev.preventDefault();
  el(step[0]).value = Math.min(100, Math.max(-100, num(step[0], -100, 100, 0) + step[1]));
  moved();
});

function takePhoto(img, name) {
  var ratio = img.width / img.height;
  source = img;
  el("fileName").textContent = name;
  el("fileLabel").firstChild.textContent = "Choose another photo";
  el("zoom").value = 1; el("panx").value = 0; el("pany").value = 0;
  showWhole(ratio); showFields(); drawCrop(); encode();
}
var SQUARE_ENOUGH = 1.12;

// Until the user picks a shape, the photo decides: a square cuts the sides off most phone photos.
function showWhole(ratio) {
  var long = longSide(), nearlySquare = ratio <= SQUARE_ENOUGH && ratio >= 1 / SQUARE_ENOUGH;
  if (!shapeTouched && ["square", "rectangle"].indexOf(currentShape()) >= 0) {
    pickShape(nearlySquare ? "square" : "rectangle"); wasOneSize = nearlySquare;
  }
  if (!isOneSize()) fitSize(el("form").value === "cylinder" ? num("width", 1, 1000, 1) : long, ratio);
}

// A large photo can take longer to read than one dropped after it. Only the photo chosen last counts.
var newestPhoto = 0;
function readPhoto(file) {
  if (!file) return;
  var photo = ++newestPhoto, reader = new FileReader();
  reader.onload = function () {
    var img = new Image();
    img.onload = function () { if (photo === newestPhoto) takePhoto(img, file.name); };
    img.onerror = function () { if (photo === newestPhoto) msg("This file could not be read as a photo. JPG, PNG and WebP work.", true); };
    img.src = reader.result;
  };
  reader.readAsDataURL(file);
}
el("file").addEventListener("change", function (ev) { readPhoto(ev.target.files[0]); });

// A photo can also be dropped anywhere on the tab, or pasted.
var app = document.querySelector(".app");
document.addEventListener("dragover", function (ev) { ev.preventDefault(); app.classList.add("over"); });
document.addEventListener("dragleave", function (ev) { if (!ev.relatedTarget) app.classList.remove("over"); });
document.addEventListener("drop", function (ev) { ev.preventDefault(); app.classList.remove("over"); readPhoto(ev.dataTransfer.files[0]); });
document.addEventListener("paste", function (ev) { readPhoto(ev.clipboardData && ev.clipboardData.files[0]); });

document.querySelectorAll("#makes button").forEach(function (b) {
  if (b.id !== "keychain") b.addEventListener("click", function () { startMake(b.dataset.make); });
});
document.querySelectorAll("#sizes button").forEach(function (b) {
  b.addEventListener("click", function () { fitSize(SIZES[currentMake()][Number(b.dataset.size)], artAspect()); refresh(); });
});

function isKeychainShape() { return !!document.querySelector('#keychainShapes input:checked'); }

// One press for the usual keychain: small, lying flat so no foot is left on it, with a round tab on top.
// A tab suits every shape; a hole in the corner would grow a square block over a heart's or a paw's curves.
el("keychain").addEventListener("click", function () {
  if (!isKeychainShape()) { shapeBeforeKeychain = currentShape(); pickShape(KEYCHAIN_FIRST_SHAPE); }
  el("form").value = "flat"; el("orientation").value = "lying"; el("keyring").value = "tab"; el("position").value = "top";
  setField("frame", KEYCHAIN_FRAME); wasOneSize = true;
  el("width").value = KEYCHAIN_SIZE;
  refresh();
});

var BUILDING = "Building the model. A large panel takes up to a minute...", building = false;
function sendAdd(request, busyText) {
  modelsBeforeAdd = onPlate(); ownBeforeAdd = newestOwn();
  el("copyNote").hidden = true; el("path").textContent = ""; setBusy(true); msg(busyText);
  send(request);
}
function addRequest(extra) {
  if (encodeTimer !== null) encode();
  return Object.assign({ cmd: "add", params: params(), image: image }, extra);
}
el("add").addEventListener("click", function () {
  if (!image) return;
  sendAdd(addRequest({}), BUILDING);
});
var SAVING_COPY = "Saving a copy of the project...";
// OrcaSlicer may ask to save the project while it opens the file. A copy written first makes No safe there.
el("saveCopyAdd").addEventListener("click", function () {
  sendAdd(addRequest({ save_copy: true }), SAVING_COPY);
});
el("strip").addEventListener("click", function () {
  sendAdd({ cmd: "strip" }, "Building the strip...");
});
el("stripCopy").addEventListener("click", function () {
  sendAdd({ cmd: "strip", save_copy: true }, SAVING_COPY);
});
el("colorStrip").addEventListener("click", function () {
  sendAdd({ cmd: "color_strip", params: params() }, "Building the color strip...");
});
el("colorStripCopy").addEventListener("click", function () {
  sendAdd({ cmd: "color_strip", params: params(), save_copy: true }, SAVING_COPY);
});
el("fitColor").addEventListener("click", function () {
  setBusy(true); msg("Working out your colors...");
  send({ cmd: "fit_color", params: params(), reading: { white: el("read_white").value,
    samples: [el("read_cyan").value, el("read_magenta").value, el("read_yellow").value] } });
});
el("resetPicture").addEventListener("click", function () {
  PICTURE_FIELDS.forEach(function (id) { setField(id, standard[id]); });
  el("auto_tone").checked = standard.auto_tone;
  refresh();
});
el("resetColor").addEventListener("click", function (ev) {
  ev.preventDefault(); colorValues = null; showFields(); msg("Back to the estimated colors."); request();
});
el("showLit").addEventListener("click", function () { setView("lit"); });
el("showOff").addEventListener("click", function () { setView("off"); });
el("showThickness").addEventListener("click", function () { setView("thickness"); });

/*STAGE*/
var EXAMPLE_PHOTO = "/*EXAMPLE_PHOTO*/";
// The presets change on other tabs, so re-read them when this tab comes back and while it is shown.
document.addEventListener("visibilitychange", function () { if (!document.hidden) send({ cmd: "state" }); });
setInterval(function () { if (!document.hidden) send({ cmd: "state" }); }, STATE_INTERVAL);
send({ cmd: "init" });
"""
