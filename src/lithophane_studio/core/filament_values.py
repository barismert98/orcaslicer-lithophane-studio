"""The light values of the filament. Measured values go here, and only here.

The strip's fit in `calibration.py` returns the attenuation and stretch to copy in. Set
VALUES_ARE_MEASURED to True and rewrite SOURCE_NOTE when they are real measurements; the tab
stops calling them estimates.
"""

VALUES_ARE_MEASURED = False
SOURCE_NOTE = "These light values are estimates for white PLA, to be refined in updates. A real print can look different."
FILAMENT_NAME = "White PLA"

# Light lost per millimeter for red, green and blue, in T(t) = exp(-k * t^stretch).
# Starting point: between 50% per millimeter (k = 0.69), a published figure for pearl PLA, and about
# 0.85 guessed from filament transmission distances. Blue is highest because thick white PLA turns yellow.
ATTENUATION_RGB = (0.72, 0.80, 0.95)
STRETCH = 1.0  # 1 is a plain exponential; a measured curve can come out lower

# How far light spreads sideways inside the plastic, as a Gaussian sigma in millimeters.
SCATTER_BASE_MM = 0.10  # at zero thickness
SCATTER_PER_MM = 0.15  # added per millimeter of plastic crossed

# Color mode: ordinary cyan, magenta and yellow PLA printed in thin layers over the white above.
# Light lost per millimeter for red, green and blue. Each color passes its own hue and blocks the
# other two: cyan blocks red, magenta green, yellow blue. Ordinary PLA carries more pigment than a
# translucent one, so it blocks harder and also dims the hues it passes; the color layers are kept
# thin for that. Guessed, not measured: the color strip's fit returns measured triples.
COLOR_VALUES_ARE_MEASURED = False
COLOR_SOURCE_NOTE = (
    "These color light values are estimates for ordinary cyan, magenta and yellow PLA over white. "
    "Colors depend a lot on the filament, so print the color strip first and measure your own."
)
CYAN_ATTENUATION_RGB = (9.0, 2.0, 1.2)
MAGENTA_ATTENUATION_RGB = (1.5, 9.0, 2.5)
YELLOW_ATTENUATION_RGB = (0.8, 2.0, 9.0)
