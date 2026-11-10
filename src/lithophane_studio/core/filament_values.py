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
