# Lithophane Studio

Turn a photo into a lithophane: a thin printed panel that shows the picture when a light shines through it. Pick a picture, see how it should look lit from behind, and send the model to the plate with the print settings already on it.

**How to use**
1. Open the Lithophane Studio tab and choose a picture. Drag it to position it, scroll to zoom.
2. Choose the shape, the size, the form and how the panel is printed. A preview appears at once and sharpens after a few seconds.
3. Press Add lithophane to plate. If OrcaSlicer asks, choose Import geometry only.
4. In Prepare, set Bed type to the plate on your printer and load white PLA.
5. Slice and print.

**What it does**
- Six frame shapes: square, circle, rectangle, oval, rounded rectangle and hexagon, with an opaque border.
- Flat panels, curved panels and full cylinders for lamps. Curved forms are previewed as they look from the front, and a lamp can be turned by dragging.
- The relief can face outward, or inward to leave a smooth outer face.
- A lamp can stand on a base ring with a round opening, which carries a small light such as an LED tealight and gives the print a wide first layer.
- A hanging loop for windows, ornaments or a keyring.
- Upright printing with a foot built into the model, so a tall thin panel has a wide base on the plate. Lying flat is also available.
- Each tone becomes the thickness that passes the matching share of the light, so midtones are worked out from how light fades in plastic.
- Limits how far each layer can overhang the one below, and keeps the brightest areas thick enough for two nozzle lines.
- Automatic tone preparation, with contrast and gamma sliders.
- A backlit preview and a thickness map.
- The layer height, walls, infill and speeds are stored on the object, so your own presets stay as they are.
- A printable strip of eight known thicknesses, labeled in tenths of a millimeter.

**What has been checked, and what is still an estimate**
- Every model is tested for a closed surface before it is written.
- The tab, adding to the plate and slicing have been run in OrcaSlicer 2.5.0 with a Bambu Lab X1 Carbon profile and a 0.4 mm nozzle.
- The inward relief, base ring and hanging loop have been sliced with OrcaSlicer's command line. No finished print is claimed here.
- The light values of the filament are theoretical estimates, and the preview depends on them, so a real print can look different. They will be refined in updates, and the tab says so while they are estimates.

**Notes**
- Made for a 0.4 mm nozzle and white PLA. Other colors absorb light differently.
- A printed lithophane takes hours: a 100 mm panel at 0.12 mm layers took OrcaSlicer's estimate about 3 to 4 hours.
- Adding to the plate automatically is Windows only. Elsewhere, the tab shows the file to import.
- A plugin cannot choose the plate type, so set Bed type in Prepare. The tab warns when it is not the Cool Plate SuperTack.
- A model lands in the middle of the plate, so arrange it clear of anything already there.
- OrcaSlicer asks once for permission to run a background thread, so the slicer stays usable while a model is built.
- Pictures are processed on your computer and nothing is uploaded.
- Free and open source, GPL-3.0-or-later.

Printed something? Leave a comment with a photo and your settings.
