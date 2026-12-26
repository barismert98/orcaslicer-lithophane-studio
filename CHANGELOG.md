# Changelog

## 2.3.0
- A new tab. The picture as it looks with a light behind it now takes most of the window and stays in view while you change things. Light on, Light off and Thickness switch what you see.
- Start by saying what you are making: a flat panel, a curved panel, a lamp or a keychain. Each one sets the shape, the size and how it prints. Everything that could be set before is still there, folded away until you want it.
- Drop a photo on the tab, paste it, or choose it. Until then the tab shows an example, so you can see what you will get.
- The tab tells you what makes a photo work, and says so when yours is too small for the size you chose or is almost one tone.
- "Back to the standard picture" undoes your changes to the contrast and gamma.
- The warning about unsaved changes is gone. It described what happens only when OrcaSlicer is set to open every file as a project. With models on the plate, the tab now says which answer keeps them: Import geometry only. "Save a copy and add" is still there when the project has unsaved changes, and the two calibration strips offer the same.
- After an add, the tab says that the lithophane is on the plate and what to do next. OrcaSlicer puts an added lithophane in the middle of the plate, so when it lands on another model the tab tells you, and names the key that moves them apart: Shift+A.
- While a new picture is being worked out, the old one is dimmed. Before, the previous photo could stay on screen looking finished for several seconds, and a slow detailed preview held up the next one.
- Trying the keychain and going back to a panel, a curved panel or a lamp brings back the shape you had, unless you picked another shape yourself.
- In color mode with other models in the project, the tab says that a color print needs its own plate. OrcaSlicer slices a prime tower only when every model on the plate has the same layer height. The note after an add says the same, and tells "next to" from "on top of". A model on another plate is not counted.
- After an add, the tab says "It is on your plate" only when a new lithophane really arrived. An add you cancel in OrcaSlicer is not reported as done when another model is opened later.
- Dropping a second photo while a large first one is still being read keeps the second one.
- A small picture without a key ring is called a panel. Only one with a key ring is called a keychain.
- Projects and settings from earlier versions keep working.

## 2.2.4
- With unsaved changes, the tab now offers three choices before adding: "Save a copy and add" first writes the open project, unsaved changes included, to a new .3mf in the plugin's folder and then adds the lithophane; "Add without saving" adds it straight away; "Cancel" adds nothing.
- After saving a copy, the tab shows where the copy went, as a full path you can select and copy. OrcaSlicer still asks whether to save the project; No is safe once the copy is saved.
- Only the ten newest copies are kept; older ones are deleted after each new copy, and no other file in the folder is touched.

## 2.2.3
- Before adding to a project with unsaved changes, the tab now says that OrcaSlicer will ask to save first and then open the lithophane as a new project, so the models on the plate will not stay. The calibration strips ask the same way.
- The note after adding no longer says to arrange the lithophane clear of other parts: OrcaSlicer opens it as a new project.

## 2.2.2
- The print time estimate now follows how busy the picture is, refitted to OrcaSlicer slices of sixteen varied photos and forms. The 80 mm portrait that read 19 percent low is now within 1 percent; upright prints land within 5 percent and prints lying flat within 5 percent.
- The filament of curved panels and lamps now counts the inside of the bend as shorter around. A lamp with the relief inward read 7 percent high, and 9 percent with a base ring; both are now within 3 percent of the slicer.

## 2.2.1 (2026-12-11)
- First public version. Published on Orca Cloud (review: Low risk) and on GitHub as release v2.2.1.
- On a curved panel with a hanging loop or strap slot, the tab now says that OrcaSlicer warns about a floating cantilever there, because the opening's top prints as a curved bridge, and that Round tab avoids it.
- New logo: the lit window with the pine, in the blue, cream and coral shared by the plugin family.

## 2.2.0
- In color mode, the prime tower and the 0.2 mm first layer are now rows with Apply too, instead of warnings only.
- Color mode checked inside OrcaSlicer: the color lithophane reaches the plate as four parts on AMS slots 1 to 4 and slices.

## 2.1.0
- "Print settings to change": with a lithophane on the plate, the tab lists the walls and infill that would spoil it, each with its value now, the value it needs and why.
- Apply asks first, naming the process preset and the change, then changes the preset. Save the preset in OrcaSlicer to keep it.
- A setting the lithophane carries itself is never changed for you: its row says to change it on the object.
- The list needs no input and only shows settings that would actually change something.

## 2.0.0
- Color mode: a backlit color lithophane from thin layers of ordinary cyan, magenta and yellow PLA under a white relief, for an AMS. Turning it on picks 0.08 mm layers.
- Each color pixel takes the mix of color layers and white thickness closest to its color.
- The model arrives as four parts, each set to its AMS slot, and the tab shows the order to load them.
- Layers per color and the color pixel size can be set.
- A color preview, and the filament changes with the time they add.
- A color strip, and typed readings of it that replace the color estimates. The tab asks for the strip first.
- Checks for the 0.2 mm first layer and the prime tower in color mode.

## 1.3.0
- Keyring options shared with the other keychain plugins: none, hole in the corner, hole inside, round tab, hanging loop and strap slot, with a 4, 5 or 6 mm hole on the left, right or top.
- Every keyring hole keeps 3 mm of plastic around it and away from the picture.
- Round, chamfered or sharp corners on square and rectangle frames.
- "Make it a keychain" now adds a round tab on top, which suits every keychain shape.
- Settings saved by older versions open with their loop mapped to the new keyring choices.

## 1.2.0
- An estimated print time next to the filament.
- Curved panels and lamps always print upright; lying flat is for flat panels only.
- Sizes, frame, contrast, gamma and light loss are checked, and a wrong value shows a message instead of stopping the preview.
- A lamp with a frame under 3 mm leaves out its base ring and says so, instead of refusing to build.
- The lamp's size field reaches as far as the plate allows.
- Keychain shapes keep a frame of at least 1 mm, so their parts stay joined.
- Shapes with several lower points, such as the star, stand on separate pads, so no closed window is left above the foot.
- The preview dims after an error, and shapes a form cannot use are grayed out.
- Clearer note about which light fits a lamp.

## 1.1.0
- Keyring hole, as well as the hanging loop.
- Eight keychain frame shapes: heart, star, flower, cloud, drop, shield, bone and paw.
- A button that sets the usual keychain size, hole and flat printing.
- The preview of a flat print shows its whole layers.

## 1.0.0
- Photo to thickness through a filament light model with automatic tone preparation.
- Closed meshes for flat, curved and cylinder forms in the print orientation, with six frame shapes and a built-in foot.
- Backlit preview with sideways scatter and warm tint.
- Printed calibration strip and a fit of the filament curve from a photo of it.
- Lithophane Studio tab: picture, shape, form, thickness, tone, backlit and thickness previews, and buttons that send the lithophane or a calibration strip to the plate.
- Print settings travel with the object, so the user's presets stay as they are.
- Filament light values live in one file, and the tab calls them estimates until they are measured.
- One-step logo and tab icon swap.
- Relief can face inward, for a smooth outer face.
- A base ring with a round opening carries a small light in a lamp.
- A hanging loop for panels.
- Curved forms and lamps are previewed from the front, and a lamp turns by dragging.
