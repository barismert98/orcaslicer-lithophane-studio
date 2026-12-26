"""The big picture of the tab: the finished print in a room, with the light on, off, or shown as thickness.

What the light does to the plastic is measured in core/preview.py and arrives as `last.rgb`. This part only
places that picture: a warm lamp color, the glow around it and the table it stands on.
"""

PAGE_STAGE = r"""
// Thick plastic lets less blue through, so the dark parts of a lit print turn amber instead of gray.
var LAMP_STRENGTH = [1, 0.94, 0.83], LAMP_DEPTH = [0.88, 1.12, 1.55], PLASTIC = [232, 229, 223], OUTSIDE = 0;
var STAGE_FILL = 0.84, TABLE_SHARE = 0.86, REFLECTION = 0.3;
// Seen a little from above: how far the front of a round print hangs below its sides, as a share of the radius.
var TILT = 0.17;
var RELIEF_SHADING = 2.2, SHADE_DARKEST = 0.45, SHADE_LIGHTEST = 1.09;
var ROOMS = {
  lit: { wall: ["#1d1713", "#0c0908"], table: ["#241a13", "#0d0a08"] },
  off: { wall: ["#d5d0c8", "#bdb7ad"], table: ["#a89f93", "#bfb8ad"] },
  thickness: { wall: ["#1b1d1f", "#141516"], table: null }
};
var shownWide = 1;

function thicknessColor(value) {
  var position = (value - 1) / 254 * (THICKNESS_COLORS.length - 1), index = Math.min(Math.floor(position), THICKNESS_COLORS.length - 2), blend = position - index;
  var a = THICKNESS_COLORS[index], b = THICKNESS_COLORS[index + 1];
  return [a[0] + (b[0] - a[0]) * blend, a[1] + (b[1] - a[1]) * blend, a[2] + (b[2] - a[2]) * blend];
}

var LAMP_COLORS = [];
for (var level = 0; level < 256; level++) LAMP_COLORS.push(LAMP_STRENGTH.map(function (strength, c) { return 255 * strength * Math.pow(level / 255, LAMP_DEPTH[c]); }));

function litColor(i) {
  return last.color ? [last.rgb[i * 3], last.rgb[i * 3 + 1], last.rgb[i * 3 + 2]] : LAMP_COLORS[last.rgb[i * 3]];
}

// Room light from the upper left on white plastic: only the slope of the relief shows.
function reliefColor(i) {
  var t = last.thickness, x = i % last.width, here = t[i];
  var across = (x + 1 < last.width && t[i + 1] || here) - (x > 0 && t[i - 1] || here);
  var down = (t[i + last.width] || here) - (t[i - last.width] || here);
  var shade = 1 + (across + down) / 255 * RELIEF_SHADING * 0.5;
  shade = Math.min(SHADE_LIGHTEST, Math.max(SHADE_DARKEST, shade));
  return [PLASTIC[0] * shade, PLASTIC[1] * shade, PLASTIC[2] * shade];
}

function newCanvas(wide, high) {
  var c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(wide)); c.height = Math.max(1, Math.round(high));
  return c;
}

// The print itself, one pixel per sample, clear where there is no plastic.
function picture() {
  if (flatPicture) return flatPicture;
  var off = newCanvas(last.width, last.height), g = off.getContext("2d");
  var pixels = g.createImageData(last.width, last.height), d = pixels.data;
  var colorAt = { lit: litColor, off: reliefColor, thickness: function (i) { return thicknessColor(last.thickness[i]); } }[view];
  for (var i = 0; i < last.width * last.height; i++) {
    if (last.thickness[i] === OUTSIDE) continue;
    var color = colorAt(i);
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

function frontDrop(wrap, wide) { return TILT * wide / 2 / Math.sin(wrap.half) * (1 - Math.cos(wrap.half)); }

function drawWrapped(target, off, wrap, wide, high) {
  var reach = Math.sin(wrap.half), radius = wide / 2 / reach, lowest = Math.cos(wrap.half);
  if (last.form === "cylinder") drawLampInside(target, wide);
  target.imageSmoothingEnabled = true;
  for (var x = 0; x < wide; x++) {
    var angle = Math.asin(((x + 0.5) / wide * 2 - 1) * reach);
    var u = last.form === "cylinder" ? (((angle / wrap.arc + 0.5 + spin) % 1) + 1) % 1 : angle / wrap.arc + 0.5;
    var top = TILT * radius * (Math.cos(angle) - lowest);
    target.drawImage(off, Math.min(Math.floor(u * last.width), last.width - 1), 0, 1, last.height, x, top, 1, high);
  }
  shadeSides(target, wide, target.canvas.height);
}

function drawLampInside(target, wide) {
  var drop = TILT * wide / 2;
  target.fillStyle = { lit: "#ffe9bd", off: "#8f887e", thickness: "#2b2d30" }[view];
  target.beginPath(); target.ellipse(wide / 2, drop + 1, wide / 2 - 1, drop, 0, 0, 2 * Math.PI); target.fill();
}

// A round print is seen edge-on at its sides, so they look darker.
function shadeSides(target, wide, high) {
  if (view === "thickness") return;
  var side = view === "lit" ? "rgba(40,16,2,0.55)" : "rgba(50,42,34,0.5)";
  var shade = target.createLinearGradient(0, 0, wide, 0);
  shade.addColorStop(0, side); shade.addColorStop(0.28, "rgba(40,20,5,0)");
  shade.addColorStop(0.72, "rgba(40,20,5,0)"); shade.addColorStop(1, side);
  target.globalCompositeOperation = "source-atop";
  target.fillStyle = shade; target.fillRect(0, 0, wide, high);
  target.globalCompositeOperation = "source-over";
}

function drawBody(wrap, wide, high) {
  var body = newCanvas(wide, high + (wrap ? frontDrop(wrap, wide) : 0)), target = body.getContext("2d");
  if (wrap) { drawWrapped(target, picture(), wrap, body.width, high); return body; }
  target.imageSmoothingQuality = "high";
  // A clear border around the samples lets the scaling fade the outline instead of cutting it off square.
  var bordered = newCanvas(last.width + 2, last.height + 2);
  bordered.getContext("2d").drawImage(picture(), 1, 1);
  target.drawImage(bordered, 0, 0, wide, high);
  return body;
}

function drawRoom(target, wide, high, tableTop) {
  var room = ROOMS[view], wall = target.createLinearGradient(0, 0, 0, high);
  wall.addColorStop(0, room.wall[1]); wall.addColorStop(0.6, room.wall[0]); wall.addColorStop(1, room.wall[1]);
  target.fillStyle = wall; target.fillRect(0, 0, wide, high);
  if (tableTop === null) return;
  var table = target.createLinearGradient(0, tableTop, 0, high);
  table.addColorStop(0, room.table[0]); table.addColorStop(1, room.table[1]);
  target.fillStyle = table; target.fillRect(0, tableTop, wide, high - tableTop);
}

function drawGlow(target, body, x, y) {
  var across = body.width, tall = body.height, reach = Math.max(across, tall);
  var halo = target.createRadialGradient(x + across / 2, y + tall / 2, reach * 0.1, x + across / 2, y + tall / 2, reach * 1.05);
  halo.addColorStop(0, "rgba(255,190,110,0.42)"); halo.addColorStop(0.5, "rgba(255,160,80,0.14)"); halo.addColorStop(1, "rgba(255,140,60,0)");
  target.fillStyle = halo; target.fillRect(0, 0, target.canvas.width, target.canvas.height);
  target.save();
  target.globalAlpha = 0.55; target.filter = "blur(" + Math.round(reach * 0.035) + "px)";
  target.drawImage(body, x, y);
  target.restore();
}

function drawShadow(target, body, x, y) {
  target.save();
  target.shadowColor = "rgba(50,40,30,0.5)"; target.shadowBlur = body.height * 0.06;
  target.shadowOffsetX = body.height * 0.025; target.shadowOffsetY = body.height * 0.025;
  target.drawImage(body, x, y);
  target.restore();
}

function drawReflection(target, body, x, floor) {
  var room = Math.min(target.canvas.height - floor, body.height);
  if (room < 2) return;
  var mirror = newCanvas(body.width, room), g = mirror.getContext("2d");
  g.translate(0, body.height); g.scale(1, -1); g.drawImage(body, 0, 0); g.setTransform(1, 0, 0, 1, 0, 0);
  var fade = g.createLinearGradient(0, 0, 0, room);
  fade.addColorStop(0, "rgba(0,0,0,1)"); fade.addColorStop(1, "rgba(0,0,0,0)");
  g.globalCompositeOperation = "destination-in"; g.fillStyle = fade; g.fillRect(0, 0, mirror.width, room);
  target.save();
  target.globalAlpha = view === "lit" ? REFLECTION : REFLECTION / 2; target.filter = "blur(" + Math.max(1, Math.round(body.height * 0.012)) + "px)";
  target.drawImage(mirror, x, floor);
  target.restore();
}

function drawPreview() {
  if (!last) return;
  var c = el("c"), box = el("previewBox"), ratio = window.devicePixelRatio || 1;
  var wide = Math.max(40, box.clientWidth * ratio), high = Math.max(40, box.clientHeight * ratio);
  c.width = Math.round(wide); c.height = Math.round(high);
  c.className = last.form === "cylinder" ? "spins" : "";
  var target = c.getContext("2d"), wrap = wrapShape(), stands = ROOMS[view].table && el("orientation").value === "upright";
  var flatWide = wrap ? wrap.width : last.width, drop = wrap ? frontDrop(wrap, flatWide) : 0;
  var usable = high * (stands ? TABLE_SHARE : 1) * STAGE_FILL;
  var scale = Math.min(wide * STAGE_FILL / flatWide, usable / (last.height + drop));
  var body = drawBody(wrap, flatWide * scale, last.height * scale);
  var x = Math.round((wide - body.width) / 2), floor = high * TABLE_SHARE;
  var y = Math.round(stands ? floor - body.height : (high - body.height) / 2);
  shownWide = body.width / ratio;
  drawRoom(target, wide, high, stands ? floor - drop * scale * 0.5 - high * 0.03 : null);
  if (stands) drawReflection(target, body, x, floor);
  if (view === "lit") drawGlow(target, body, x, y);
  if (view === "off") drawShadow(target, body, x, y);
  target.drawImage(body, x, y);
}
window.addEventListener("resize", drawPreview);

function setView(next) {
  view = next; flatPicture = null;
  el("valuesNote").style.visibility = view === "lit" ? "" : "hidden";
  el("showLit").className = view === "lit" ? "on" : "";
  el("showOff").className = view === "off" ? "on" : "";
  el("showThickness").className = view === "thickness" ? "on" : "";
  el("thicknessKey").hidden = view !== "thickness";
  drawPreview();
}

function drawThicknessKey() {
  var scale = el("keyScale"), g = scale.getContext("2d");
  for (var x = 0; x < scale.width; x++) {
    g.fillStyle = "rgb(" + thicknessColor(1 + x / (scale.width - 1) * 254).map(Math.round).join(",") + ")";
    g.fillRect(x, 0, 1, scale.height);
  }
  el("keyThin").textContent = "Thin, bright"; el("keyThick").textContent = "Thick, dark";
}
drawThicknessKey();
"""
