"""Layout and look of the tab, on top of the family styles in oneline_ui.py."""

PAGE_CSS = r"""
html, body { height: 100%; }
body { margin: 0; padding: 0; }
[hidden] { display: none !important; }
#file { position: absolute; width: 1px; height: 1px; opacity: 0; }
#copyPath { overflow-wrap: anywhere; font-size: 0.85em; user-select: text; }
#path { word-break: break-all; }
#path:empty, #msg:empty { display: none; }
.ol-button:disabled { opacity: .5; }
.ol-shapes label:has(input:disabled) { opacity: .35; }

.app { display: grid; grid-template-columns: 348px minmax(0, 1fr); height: 100vh; }
.panel { overflow-y: auto; border-right: 1px solid var(--ol-line); padding: 0 18px 24px; }
.panel h1 { margin: 16px 0 14px; font-size: 16px; font-weight: 600; }
.panel section { margin-bottom: 22px; }
.panel h2 { margin: 0 0 9px; font-size: 13px; font-weight: 600; }
.panel h2 span { font-weight: 400; color: var(--orca-muted); margin-left: 6px; }
.panel p { margin: 8px 0 0; }
.panel details { border-top: 1px solid var(--ol-line); }
.panel details > summary { padding: 12px 0; cursor: pointer; font-weight: 600; }
.panel details[open] { padding-bottom: 14px; }
.panel details details { margin-top: 10px; }
.panel details details[open] { padding-bottom: 0; }

.drop { border: 1.5px dashed var(--orca-muted); border-radius: 8px; padding: 14px; }
.drop.over, .app.over .drop { border-color: var(--orca-accent); border-style: solid; }
label.ol-button { display: inline-flex; align-items: center; justify-content: center; box-sizing: border-box; min-height: 36px; }
.drop .ol-button { width: 100%; }
.has-photo .drop { border: 0; padding: 0; }
.tips { margin: 12px 0 0; padding: 0; list-style: none; }
.tips li { padding: 3px 0 3px 18px; position: relative; color: var(--orca-muted); }
.tips li::before { content: ""; position: absolute; left: 3px; top: 10px; width: 6px; height: 6px;
  border-radius: 50%; background: var(--orca-accent); }
.crop-box { display: flex; justify-content: center; background: var(--ol-surface-2); border-radius: 6px;
  overflow: hidden; margin-bottom: 8px; }
#crop { display: block; max-width: 100%; max-height: 230px; cursor: move; touch-action: none; }
#crop:focus-visible { outline: 2px solid var(--orca-accent); outline-offset: -2px; }
.zoom { display: grid; grid-template-columns: auto 1fr; gap: 10px; align-items: center; margin-bottom: 8px; }
.photo-line { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.photo-line #fileName { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
.photo-line .ol-button { width: auto; flex: none; }
.verdict { border-left: 3px solid var(--ol-ok); padding: 2px 0 2px 10px; }
.verdict.todo { border-color: var(--ol-warn); }

.makes { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.makes button, .sizes button { font: inherit; color: inherit; background: var(--ol-surface); cursor: pointer;
  border: 1px solid var(--ol-line); border-radius: 6px; }
.makes button { padding: 9px 2px 7px; }
.makes svg { display: block; width: 38px; height: 34px; margin: 0 auto 4px; fill: none; stroke: currentColor;
  stroke-width: 1.5; stroke-linejoin: round; stroke-linecap: round; }
.makes .glow { fill: #ffc861; stroke: none; opacity: .75; }
.makes button.on, .sizes button.on { border-color: var(--orca-accent); box-shadow: inset 0 0 0 1px var(--orca-accent); }
.makes button:focus-visible, .sizes button:focus-visible { outline: 2px solid var(--orca-accent); outline-offset: 2px; }
.sizes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px; }
.sizes button { padding: 7px 4px; }
.sizes small { display: block; color: var(--orca-muted); }

.panel fieldset.ol-shapes { border: 0; margin: 0; padding: 0; display: grid;
  grid-template-columns: repeat(8, 1fr); gap: 5px; }
.panel fieldset.ol-shapes + fieldset.ol-shapes { margin-top: 6px; }
.panel .ol-shapes legend { padding: 0 0 5px; font-size: 12px; color: var(--orca-muted); }
.panel .ol-shapes label { width: 100%; min-width: 0; height: 34px; box-sizing: border-box; padding: 0; display: grid; place-items: center; }
.panel .ol-shapes label span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }

.wide-input { width: 172px; }
.ol-field select { background: var(--orca-bg); }
.setting { display: flex; justify-content: space-between; gap: 8px; padding: 3px 0; }
.suggestion { display: grid; grid-template-columns: 1fr auto; gap: 4px 10px; align-items: center; padding: 6px 0; }
.suggestion .ol-muted { grid-column: 1 / -1; }

.room { display: grid; grid-template-rows: minmax(260px, 1fr) auto auto; min-width: 0; min-height: 0; }
.stage { position: relative; min-height: 0; background: #14110f; color: #f3ede4; overflow: hidden; }
#previewBox { position: absolute; inset: 0; }
#c { display: block; width: 100%; height: 100%; }
#c.spins { cursor: ew-resize; touch-action: none; }
#previewBox.stale { opacity: .35; }
.lights { position: absolute; top: 14px; right: 16px; display: flex; background: rgba(20, 17, 15, .72);
  border: 1px solid rgba(255, 255, 255, .22); border-radius: 7px; padding: 3px; }
.lights button { font: inherit; border: 0; background: none; color: #f3ede4; padding: 6px 13px; border-radius: 5px; cursor: pointer; }
.lights button.on { background: #f3ede4; color: #1b1714; }
.lights button:focus-visible { outline: 2px solid #ffc861; }
.stage-note { position: absolute; left: 18px; top: 20px; max-width: 46%; font-size: 12px; opacity: .8; }
#sharpening { top: auto; bottom: 18px; }
#example { position: absolute; left: 0; right: 0; bottom: 22px; display: flex; justify-content: center; gap: 14px; align-items: center; }
#example p { margin: 0; background: rgba(20, 17, 15, .72); border-radius: 6px; padding: 7px 12px; }
#thicknessKey { position: absolute; left: 50%; bottom: 16px; transform: translateX(-50%); display: flex; gap: 10px;
  align-items: center; background: rgba(20, 17, 15, .72); padding: 6px 12px; border-radius: 6px; }
#thicknessKey canvas { width: 160px; height: 10px; border-radius: 2px; }

.notices { max-height: 34vh; overflow-y: auto; }
#readyNote { margin: 0; padding: 12px 20px 8px; }
#makeNote { text-wrap: balance; margin-bottom: 12px; }
.notices > * { padding: 11px 20px; border-top: 1px solid var(--ol-line); }
.notices h2 { margin: 0 0 4px; font-size: 13px; font-weight: 600; }
.note-line { display: flex; gap: 16px; align-items: center; justify-content: space-between; }
.note-line p { margin: 0; max-width: 78ch; }
.note-line .ol-button { flex: none; width: auto; }
#checks .ol-check { padding: 2px 0; }

.bar { display: flex; align-items: center; gap: 26px; padding: 13px 20px; border-top: 1px solid var(--ol-line);
  background: var(--ol-surface); }
.facts { display: flex; flex-wrap: wrap; gap: 6px 26px; flex: 1; min-width: 0; }
.facts.stale { opacity: .4; }
.facts div { white-space: nowrap; }
.facts span { display: block; font-size: 12px; color: var(--orca-muted); }
.facts b { font-size: 15px; font-weight: 600; }
.go { display: flex; flex-direction: column; align-items: flex-end; gap: 5px; min-width: 0; }
.go .ol-button { padding: 0 22px; height: 40px; font-size: 14px; }
.talk { padding: 9px 20px; border-top: 1px solid var(--ol-line); }
.next-step { display: flex; gap: 10px; align-items: baseline; font-size: 14px; font-weight: 600; }
.next-step::before { content: ""; flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--ol-ok); }
.next-step.care::before { background: var(--ol-warn); }
.talk:not(:has(> :not(:empty):not([hidden]))) { display: none; }

@media (max-width: 1000px) { .app { grid-template-columns: 300px minmax(0, 1fr); } .bar { flex-wrap: wrap; gap: 12px 20px; } }
@media (max-width: 720px) {
  .app { display: block; height: auto; }
  .panel { border-right: 0; overflow: visible; }
  .stage { height: 62vh; }
  .bar { position: sticky; bottom: 0; }
}
"""
