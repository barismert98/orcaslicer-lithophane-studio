"""What is on the tab, in the order someone with a photo needs it."""

PAGE_MARKUP = r"""
<form class="app" id="f" onsubmit="return false">
<div class="panel">
  <h1>Lithophane Studio</h1>

  <section id="photoSection">
    <h2>Your photo</h2>
    <div class="drop">
      <div id="photoTools" hidden>
        <div class="crop-box"><canvas id="crop" width="540" height="540" tabindex="0" title="Drag to move, scroll to zoom"
          aria-label="Your photo. Drag or use the arrow keys to move it, scroll to zoom."></canvas></div>
        <div class="zoom"><label for="zoom">Zoom</label>
          <input class="ol-slider" id="zoom" type="range" min="1" max="8" step="0.1" value="1"></div>
        <input id="panx" type="hidden" value="0"><input id="pany" type="hidden" value="0">
      </div>
      <div class="photo-line"><span id="fileName" hidden>No picture yet</span>
        <label class="ol-button" id="fileLabel">Choose your photo<input id="file" type="file" accept="image/*"></label></div>
      <ul class="tips" id="tips">
        <li>One face or one pet, close up</li>
        <li>Clear light and shadow, not a dim room</li>
        <li>A plain background; zoom in to crop the rest</li>
      </ul>
      <p class="verdict" id="verdict" hidden></p>
    </div>
  </section>

  <section>
    <h2>What do you want to make?</h2>
    <div class="makes" id="makes">
      <button type="button" data-make="panel"><svg viewBox="0 0 38 34" aria-hidden="true"><rect class="glow" x="9" y="5" width="20" height="21"/><rect x="7" y="3" width="24" height="25"/><path d="M4 31h30"/></svg>Panel</button>
      <button type="button" data-make="curved"><svg viewBox="0 0 38 34" aria-hidden="true"><path class="glow" d="M6 6q13 6 26 0v20q-13 6-26 0z"/><path d="M6 6q13 6 26 0v20q-13 6-26 0z"/></svg>Curved</button>
      <button type="button" data-make="lamp"><svg viewBox="0 0 38 34" aria-hidden="true"><path class="glow" d="M9 7v20q10 5 20 0V7q-10 5-20 0z"/><ellipse cx="19" cy="7" rx="10" ry="3.5"/><path d="M9 7v20q10 5 20 0V7"/></svg>Lamp</button>
      <button type="button" data-make="keychain" id="keychain"><svg viewBox="0 0 38 34" aria-hidden="true"><path class="glow" d="M19 31 8.500 20.500a6.300 6.300 0 0 1 10.500-6.700 6.300 6.300 0 0 1 10.500 6.700z"/><path d="M19 31 8.500 20.500a6.300 6.300 0 0 1 10.500-6.700 6.300 6.300 0 0 1 10.500 6.700z"/><circle cx="19" cy="6.500" r="4"/></svg>Keychain</button>
    </div>
    <p class="ol-muted" id="makeNote"></p>
    <p id="ringNote" hidden>This lamp has no base ring: it needs a frame of at least 3 mm and room inside for a 10 mm opening.</p>
    <div id="lampRows">
      <label class="ol-field" id="ringRow">Base ring for a light <input id="base_ring" type="checkbox"></label>
      <label class="ol-field" id="openingRow">Light opening <span class="ol-input unit"><input id="ring_opening" type="number" step="1" min="10" max="200"><small>mm</small></span></label>
      <p class="ol-muted" id="openingNote">Use a light wider than the opening and narrower than the room inside.</p>
      <div class="ol-field" id="insideMetric" hidden><span>Room inside for the light</span><b id="mInside">-</b></div>
    </div>
    <div class="ol-slider-row" id="arcRow"><label for="arc_degrees">Curve</label><input class="ol-slider" id="arc_degrees_slider" type="range" aria-label="Curve" min="20" max="330" step="5"><span class="ol-input unit"><input id="arc_degrees" type="number" min="20" max="330" step="5"><small>&deg;</small></span></div>
    <select id="form" hidden><option value="flat">Flat panel</option><option value="curved">Curved panel</option><option value="cylinder">Lamp cylinder</option></select>
  </section>

  <section id="shapeSection">
    <h2>Shape <span id="shapeName"></span></h2>
    <fieldset class="ol-shapes" id="shapes" aria-label="Frame shape">
      <label><input type="radio" name="shape" value="rectangle"><i class="rectangle" aria-hidden="true"></i><span>Rectangle</span></label>
      <label><input type="radio" name="shape" value="square"><i class="square" aria-hidden="true"></i><span>Square</span></label>
      <label><input type="radio" name="shape" value="rounded_rectangle" aria-label="Rounded rectangle"><i class="rounded_rectangle" aria-hidden="true"></i><span>Rounded</span></label>
      <label><input type="radio" name="shape" value="circle"><i class="circle" aria-hidden="true"></i><span>Circle</span></label>
      <label><input type="radio" name="shape" value="oval"><i class="oval" aria-hidden="true"></i><span>Oval</span></label>
      <label><input type="radio" name="shape" value="hexagon"><i class="hexagon" aria-hidden="true"><svg viewBox="0 0 14 14"><polygon points="1,7 4,1.8 10,1.8 13,7 10,12.2 4,12.2"/></svg></i><span>Hexagon</span></label>
    </fieldset>
    <fieldset class="ol-shapes" id="keychainShapes" aria-label="Figure shapes"><!--KEYCHAIN_SHAPES--></fieldset>
  </section>

  <section>
    <h2>Size</h2>
    <div class="sizes" id="sizes">
      <button type="button" data-size="0">Small<small></small></button>
      <button type="button" data-size="1">Medium<small></small></button>
      <button type="button" data-size="2">Large<small></small></button>
    </div>
    <label class="ol-field"><span id="widthLabel">Picture width</span> <span class="ol-input unit"><input id="width" type="number" min="20" max="230" step="1"><small>mm</small></span></label>
    <label class="ol-field" id="heightRow">Picture height <span class="ol-input unit"><input id="height" type="number" min="20" max="230" step="1"><small>mm</small></span></label>
  </section>

  <details id="tuneDetails">
    <summary>Adjust the picture</summary>
    <label class="ol-field">Auto tone <input id="auto_tone" type="checkbox"></label>
    <div class="ol-slider-row"><label for="contrast">Contrast</label><input class="ol-slider" id="contrast_slider" type="range" aria-label="Contrast" min="0.5" max="2.5" step="0.05"><span class="ol-input unit"><input id="contrast" type="number" min="0.5" max="2.5" step="0.05"></span></div>
    <div class="ol-slider-row"><label for="gamma">Midtones</label><input class="ol-slider" id="gamma_slider" type="range" aria-label="Midtones" min="0.5" max="2" step="0.05"><span class="ol-input unit"><input id="gamma" type="number" min="0.5" max="2" step="0.05"></span></div>
    <p class="ol-muted">Lower midtones brighten the picture, higher ones darken it.</p>
    <p><button type="button" class="ol-button quiet" id="resetPicture">Back to the standard picture</button></p>
  </details>

  <details id="frameDetails">
    <summary>Frame and hanging</summary>
    <div class="ol-slider-row"><label for="frame">Frame</label><input class="ol-slider" id="frame_slider" type="range" aria-label="Frame" min="0" max="15" step="0.5"><span class="ol-input unit"><input id="frame" type="number" min="0" max="15" step="0.5"><small>mm</small></span></div>
    <label class="ol-field" id="radiusRow">Corner radius <span class="ol-input unit"><input id="corner_radius" type="number" min="0" max="6" step="0.5"><small>mm</small></span></label>
    <label class="ol-field" id="keyringRow">Hang it by <span class="ol-input wide-input"><select id="keyring"><!--KEYRING_OPTIONS--></select></span></label>
    <label class="ol-field" id="holeRow">Hole <span class="ol-input wide-input"><select id="hole_size"><!--HOLE_OPTIONS--></select></span></label>
    <label class="ol-field" id="positionRow">Position <span class="ol-input wide-input"><select id="position"><!--POSITION_OPTIONS--></select></span></label>
    <div class="ol-muted" id="loopNote" style="margin-bottom:6px" hidden>On a curved panel the top of this opening prints as a curved bridge, so OrcaSlicer warns about a floating cantilever. Round tab avoids it.</div>
    <label class="ol-field" id="cornersRow">Corners <span class="ol-input wide-input"><select id="corners"><!--CORNER_OPTIONS--></select></span></label>
  </details>

  <details id="colorCard">
    <summary>Print in color</summary>
    <label class="ol-field">Color picture, needs an AMS <input id="color_mode" type="checkbox"></label>
    <p class="ol-muted" id="colorAbout">Thin cyan, magenta and yellow layers under a white relief, for a light behind it. Flat panels and keychains, printed lying flat.</p>
    <div id="colorRows">
      <p id="stripFirst">Print the color strip first. Colors depend a lot on the filament, and the strip shows how yours let light through.</p>
      <label class="ol-field">Color layers <span class="ol-input unit"><input id="color_layers" type="number" min="/*COLOR_MIN_LAYERS*/" max="/*COLOR_MAX_LAYERS*/" step="1"></span></label>
      <label class="ol-field">Color dot size <span class="ol-input unit"><input id="color_pixel" type="number" min="/*COLOR_MIN_PIXEL*/" max="/*COLOR_MAX_PIXEL*/" step="0.1"><small>mm</small></span></label>
      <p class="ol-muted">AMS slot of each filament</p>
      <!--SLOT_FIELDS-->
      <p class="ol-muted" id="amsOrder"></p>
      <p id="colorNote" hidden></p>
      <p class="ol-muted" id="colorValuesNote" hidden>Using your measured colors. <a href="#" id="resetColor">Go back to the estimates</a></p>
      <details><summary>Measure your colors</summary>
        <p class="ol-muted">Print the color strip: three rows, cyan, magenta and yellow from the top, of squares with 0 to 6 color layers. Hold it against a white light, take a photo and pick the colors of the squares below.</p>
        <button type="button" class="ol-button quiet" id="colorStrip">Add color strip to plate</button> <button type="button" class="ol-button quiet" id="colorStripCopy" hidden>Save a copy and add strip</button>
        <label class="ol-field">First square, white only <input id="read_white" type="color" value="#f4f1e8"></label>
        <label class="ol-field">Cyan, fourth square <input id="read_cyan" type="color" value="#4fb3c8"></label>
        <label class="ol-field">Magenta, fourth square <input id="read_magenta" type="color" value="#c85a8c"></label>
        <label class="ol-field">Yellow, fourth square <input id="read_yellow" type="color" value="#e8d25a"></label>
        <button type="button" class="ol-button quiet" id="fitColor">Use these colors</button>
      </details>
    </div>
  </details>

  <details id="printDetails">
    <summary>Print details</summary>
    <label class="ol-field">Layer height <span class="ol-input wide-input"><select id="layer_height"><option value="0.08">0.08 mm, finest</option><option value="0.12">0.12 mm</option><option value="0.16">0.16 mm, quicker</option></select></span></label>
    <label class="ol-field" id="reliefRow">Raised side <span class="ol-input wide-input"><select id="relief_side"><option value="outside">Outward</option><option value="inside">Inward, smooth outside</option></select></span></label>
    <label class="ol-field">Print position <span class="ol-input wide-input"><select id="orientation"><option value="upright">Upright, finest detail</option><option value="lying">Lying flat, flat panels only</option></select></span></label>
    <div class="ol-slider-row"><label for="thin">Thinnest</label><input class="ol-slider" id="thin_slider" type="range" aria-label="Thinnest, the brightest part" min="0.6" max="1.6" step="0.05"><span class="ol-input unit"><input id="thin" type="number" min="0.6" max="1.6" step="0.05"><small>mm</small></span></div>
    <div class="ol-slider-row"><label for="thick">Thickest</label><input class="ol-slider" id="thick_slider" type="range" aria-label="Thickest, the darkest part" min="2" max="5" step="0.1"><span class="ol-input unit"><input id="thick" type="number" min="2" max="5" step="0.1"><small>mm</small></span></div>
    <label class="ol-field">Sample spacing <span class="ol-input unit"><input id="pitch" type="number" min="0.2" max="1" step="0.05"><small>mm</small></span></label>
    <div class="ol-field"><span>Bright to dark</span><b id="mContrast">-</b></div>
    <h2 style="margin-top:14px">Set on the model for you</h2>
    <div id="settings" class="ol-muted">Shown after the first preview.</div>
    <details><summary>Match your filament</summary>
      <label class="ol-field">Filament light loss <span class="ol-input unit"><input id="attenuation" type="number" min="0.2" max="4" step="0.02"><small>/mm</small></span></label>
      <p class="ol-muted">How much of the light each millimeter of this filament absorbs. Higher values print thinner.</p>
      <p><button type="button" class="ol-button quiet" id="strip" title="A row of eight known thicknesses, to see how your filament passes light">Add calibration strip to plate</button> <button type="button" class="ol-button quiet" id="stripCopy" hidden>Save a copy and add strip</button></p>
    </details>
  </details>
</div>

<div class="room">
  <div class="stage" id="stage">
    <div id="previewBox"><canvas id="c" width="10" height="10"></canvas></div>
    <div class="lights" role="group" aria-label="Light">
      <button type="button" id="showLit" class="on">Light on</button><button type="button" id="showOff">Light off</button><button type="button" id="showThickness">Thickness</button>
    </div>
    <div class="stage-note" id="valuesNote" hidden></div>
    <div class="stage-note" id="sharpening" hidden>Sharpening the preview...</div>
    <div id="thicknessKey" hidden><span id="keyThin"></span><canvas id="keyScale" width="160" height="1"></canvas><span id="keyThick"></span></div>
    <div id="example"><p>This is an example. Choose your photo to see yours lit up.</p></div>
  </div>

  <div class="notices">
    <div id="checksBox" hidden><h2>Before you slice</h2><div id="checks"></div></div>
    <div id="suggestCard" hidden><h2>Print settings to change</h2><div id="suggestions"></div><div id="suggestMsg"></div></div>
    <div id="plateNote" class="note-line" hidden>
      <p><b>Your plate already has models on it.</b> If OrcaSlicer asks how to open the file, choose <b>Import geometry only</b> to keep them. Open as project replaces them.</p>
      <button type="button" class="ol-button quiet" id="saveCopyAdd" hidden>Save a copy and add</button>
    </div>
    <div id="copyNote" hidden>Copy saved, unsaved changes included:<div id="copyPath"></div>When OrcaSlicer asks to save, No is safe.</div>
  </div>

  <div>
    <div class="talk"><div id="msg" role="status"></div><div id="path"></div></div>
    <p id="readyNote" class="ol-muted" hidden>Layer height, solid infill and slow walls are already set on the model. You only slice and print.</p>
    <div class="bar">
      <div class="facts">
        <div><span>Printed size</span><b id="mSize">-</b></div>
        <div><span>Print time</span><b id="mTime">-</b></div>
        <div><span>Filament</span><b id="mGrams">-</b></div>
        <div id="changesMetric" hidden><span>Filament changes</span><b id="mChanges">-</b></div>
        <div id="filamentNote"><span>Use</span><b>White PLA</b></div>
      </div>
      <div class="go"><button type="button" class="ol-button" id="add" disabled>Add lithophane to plate</button></div>
    </div>
  </div>
</div>
</form>
"""
