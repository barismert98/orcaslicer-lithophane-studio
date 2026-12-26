"""Where things stand on the bed. A box is (min_x, min_y, max_x, max_y) in mm."""
import re

PLATE_STRIDE = 1.2  # OrcaSlicer sets the next plate a fifth of a bed further (LOGICAL_PART_PLATE_GAP, PartPlate.cpp)
AREA_CORNERS = r"([-\d.]+)x([-\d.]+)"  # how a preset writes corners: "0x0,256x0,256x256,0x256"


def area_box(area):
    """The box around a preset's area, or None when the preset has none."""
    corners = [(float(x), float(y)) for x, y in re.findall(AREA_CORNERS, str(area or ""))]
    if not corners:
        return None
    xs, ys = zip(*corners)
    return min(xs), min(ys), max(xs), max(ys)


def middle_of(box) -> tuple:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def plate_cell(box, bed) -> tuple:
    """Which plate a box stands on, counted in plates from the first one. All plates share one coordinate system."""
    (x, y), (bed_x, bed_y) = middle_of(box), middle_of(bed)
    width, depth = bed[2] - bed[0], bed[3] - bed[1]
    return round((x - bed_x) / (width * PLATE_STRIDE)), round((y - bed_y) / (depth * PLATE_STRIDE))


def overlap(first, second) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]
