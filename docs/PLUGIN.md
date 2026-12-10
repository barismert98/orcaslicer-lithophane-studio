# Lithophane Studio

Turn a photo into a lithophane: a thin printed panel that shows the picture when a light shines through it, in white or in color.
Pick a picture, see how it should look lit from behind, and send the model to the plate with the print settings already on it.

### How to install
Press **Subscribe** on this page, sign in to OrcaSlicer 2.5.0 or later with the same account, then activate the plugin on the Plugins tab. The **Lithophane Studio** tab then appears.

### How to use
1. Open the Lithophane Studio tab and choose a picture. Drag it to position it, scroll to zoom.
2. Choose the shape, the size, the form and how the panel is printed. A preview appears at once and sharpens after a few seconds.
3. Press **Add lithophane to plate**. If OrcaSlicer asks, choose Import geometry only.
4. In Prepare, set Bed type to the plate on your printer and load white PLA.
5. If the tab lists print settings to change, press Apply on each one you want, then save the preset.
6. Slice and print.

### What it does
- Six frame shapes: square, circle, rectangle, oval, rounded rectangle and hexagon, plus the keychain shapes below, with an opaque border.
- Flat panels, curved panels and full cylinders for lamps. Curved forms are previewed as they look from the front, and a lamp can be turned by dragging.
- The relief can face outward, or inward to leave a smooth outer face.
- A lamp can stand on a base ring with a round opening, which carries a small light such as an LED tealight and gives the print a wide first layer.
- A keyring: a hole in the corner, a hole inside, a round tab, a hanging loop or a strap slot, with a 4, 5 or 6 mm hole on the left, right or top. The hole always keeps 3 mm of plastic between it and the picture.
- Square and rectangle frames can have round, chamfered or sharp corners.
- Eight keychain shapes: heart, star, flower, cloud, drop, shield, bone and paw. **Make it a keychain** sets the usual size, a round tab on top and printing lying flat, so no foot is left on it.
- Upright printing with a foot built into the model, so a tall thin panel has a wide base on the plate. A flat panel can also print lying flat; curved panels and lamps always print upright.
- Each tone becomes the thickness that passes the matching share of the light, so midtones are worked out from how light fades in plastic.
- Limits how far each layer can overhang the one below, and keeps the brightest areas thick enough for two nozzle lines.
- Automatic tone preparation, with contrast and gamma sliders.
- A backlit preview, a thickness map, and estimates of the filament and the print time.
- The layer height, walls, infill and speeds are stored on the object, so your own presets stay as they are.
- A printable strip of eight known thicknesses, labeled in tenths of a millimeter.

### Color mode
- Prints a backlit color lithophane with an AMS: thin layers of ordinary cyan, magenta and yellow PLA under a white relief.
- Print the color strip first. Colors depend a lot on the filament, and the strip shows how yours let light through.
- Each small square of the picture, 0.8 mm by default, takes the mix of color layers and the white thickness that comes closest to its color.
- The model arrives as one object with four parts, white, cyan, magenta and yellow, each set to its AMS slot. The tab shows the order to load: slot 1 white, 2 cyan, 3 magenta, 4 yellow by default, and each slot can be changed.
- The number of layers per color (1 to 5) and the color pixel size (0.4 to 1.6 mm) can be set. More layers give stronger colors and more filament changes.
- A color preview, and the number of filament changes with the time they add.
- A color strip prints 0 to 6 layers of each color under white. Type the colors you see with a light behind it, and the tab uses them in place of its estimates.
- For flat panels and keychains, printed lying flat. Curved panels and lamps stay white.

### Print settings to change
- With a lithophane on the plate, the tab lists the walls and infill that would spoil it, and in color mode the prime tower and first layer height, each with its value now, the value it needs and a one-line reason. Settings that are already right are not listed.
- Apply asks first, naming the process preset and the change, then changes it in OrcaSlicer. The preset then shows as modified; save it to keep the change. Every object that uses the preset gets it.
- A value the lithophane carries itself is not changed for you: the row says to change it in the object's settings.

### What has been checked, and what is still an estimate
- Every model is tested for a closed surface before it is written.
- Inside OrcaSlicer 2.5.2 with a Bambu Lab X1 Carbon profile and a 0.4 mm nozzle, each of these was added from the tab and sliced: a lamp with the relief outward on a base ring, a curved panel with the relief inward and a hanging loop, a heart keychain with a round tab, and a color lithophane, which arrived as four parts on AMS slots 1 to 4. The lamp and the curved panel showed their wrapped preview. Apply was checked there with Yes and No.
- Lithophanes made with the tab have been printed on a Bambu Lab X1 Carbon and came out well. Lamps, curved panels, keychains and color mode have not been printed yet.
- The light values of the filament are theoretical estimates, and the preview depends on them, so a real print can look different. They will be refined in updates, and the tab says so while they are estimates.
- The light values of the cyan, magenta and yellow filaments are estimates too, so a color print can look different from its preview until you measure your own with the color strip.

### Notes
- Made for a 0.4 mm nozzle and white PLA. Other colors absorb light differently.
- Color mode is made for ordinary cyan, magenta and yellow PLA in 0.08 mm layers, which the tab picks when color is turned on. It needs a 0.2 mm first layer and the prime tower on, and the tab checks both. A color print changes filament on most of its first layers, so it takes longer than a white one.
- Adding after Apply: Apply leaves the project modified. If you then add a lithophane, OrcaSlicer first asks whether to save the project, then whether to save or discard the changed preset values, and opens the new model as a new project, so the models already on the plate are removed. To avoid it, add all your lithophanes first and press Apply after the last one. If you need to add another later, save the project first so the models on the plate can be opened again, then answer No to saving the project and Save to the preset values to keep the applied settings.
- On a curved panel, a hanging loop or strap slot prints the top of its opening as a curved bridge, and OrcaSlicer warns about a floating cantilever. The tab says so; Round tab avoids it.
- A keychain prints lying flat, so it shows whole layers of thickness rather than smooth tone. The preview draws those steps.
- A printed lithophane takes hours: a 100 mm panel at 0.12 mm layers took OrcaSlicer's estimate about 3 hours. The tab's print time is a rough guide; the slicer's estimate is the one to trust.
- Adding to the plate automatically is Windows only. Elsewhere, the tab shows the file to import.
- A plugin cannot choose the plate type, so set Bed type in Prepare. The tab warns when it is not the Cool Plate SuperTack.
- A model lands in the middle of the plate, so arrange it clear of anything already there.
- Installs numpy and manifold3d. OrcaSlicer asks once for permission to run a background thread, so the slicer stays usable while a model is built.
- Pictures are processed on your computer and nothing is uploaded.
- Free and open source, GPL-3.0-or-later. Source, issues and releases on GitHub: [barismert98/orcaslicer-lithophane-studio](https://github.com/barismert98/orcaslicer-lithophane-studio)

Printed something? Leave a comment with a photo and your settings.
