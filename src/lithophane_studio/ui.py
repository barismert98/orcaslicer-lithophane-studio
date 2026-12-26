"""The page shown in the Lithophane Studio tab."""
import json

from .core import color, keychain, keyring, keyring_outline
from .example_photo import EXAMPLE_PHOTO_URL
from .oneline_ui import CSS
from .page_markup import PAGE_MARKUP
from .page_script import PAGE_SCRIPT
from .page_stage import PAGE_STAGE
from .page_style import PAGE_CSS

_PAGE = (
    '<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n<style>\n'
    + CSS
    + PAGE_CSS
    + "</style>\n</head>\n<body>"
    + PAGE_MARKUP
    + "<script>"
    + PAGE_SCRIPT.replace("/*STAGE*/", PAGE_STAGE).replace("/*EXAMPLE_PHOTO*/", EXAMPLE_PHOTO_URL)
    + "</script>\n</body>\n</html>\n"
)

KEYCHAIN_LABELS = {"heart": "Heart", "star": "Star", "flower": "Flower", "cloud": "Cloud", "drop": "Drop", "shield": "Shield", "bone": "Bone", "paw": "Paw"}


def _keychain_buttons() -> str:
    button = (
        '<label><input type="radio" name="shape" value="{name}">'
        '<i class="hexagon" aria-hidden="true"><svg viewBox="0 0 14 14" style="fill:currentColor;stroke:none">{icon}</svg></i>'
        "<span>{label}</span></label>"
    )
    return "".join(button.format(name=name, icon=keychain.icon_polygons(name), label=KEYCHAIN_LABELS[name]) for name in keychain.KEYCHAIN_SHAPES)


COLOR_SLOT_COUNT = 1 + color.COLOR_CHANNELS
AMS_SLOTS = range(1, 1 + COLOR_SLOT_COUNT)


def _slot_fields() -> str:
    """One AMS slot choice per filament, white first, set to slots 1 to 4 until the saved job says otherwise."""
    names = (color.WHITE_NAME, *color.CHANNEL_NAMES)
    options = "".join(f'<option value="{slot}">Slot {slot}</option>' for slot in AMS_SLOTS)
    row = '<label class="ol-field">{name} <span class="ol-input wide-input"><select id="slot_{index}">{options}</select></span></label>'
    return "".join(row.format(name=name, index=index, options=options) for index, name in enumerate(names))


def _options(values, label) -> str:
    return "".join(f'<option value="{value}">{label(value)}</option>' for value in values)


PAGE_HTML = (
    _PAGE.replace("<!--KEYCHAIN_SHAPES-->", _keychain_buttons())
    .replace("<!--KEYRING_OPTIONS-->", _options(keyring.KEYRINGS, keyring.LABELS.get))
    .replace("<!--HOLE_OPTIONS-->", _options([f"{size:g}" for size in keyring.HOLE_SIZES], lambda size: f"{size} mm"))
    .replace("<!--POSITION_OPTIONS-->", _options(keyring.POSITIONS, keyring.LABELS.get))
    .replace("<!--CORNER_OPTIONS-->", _options(keyring.CORNERS, keyring.LABELS.get))
    .replace("/*KEYRING_MIN_FRAME*/", f"{keyring_outline.MIN_KEYRING_FRAME:g}")
    .replace("/*SLOT_OPENINGS*/", json.dumps([keyring.LOOP, keyring.SLOT]))
    .replace("<!--SLOT_FIELDS-->", _slot_fields())
    .replace("/*COLOR_LAYER_HEIGHT*/", f"{color.COLOR_LAYER_HEIGHT}")
    .replace("/*COLOR_MIN_LAYERS*/", f"{color.MIN_LAYERS}")
    .replace("/*COLOR_MAX_LAYERS*/", f"{color.MAX_LAYERS}")
    .replace("/*COLOR_MIN_PIXEL*/", f"{color.MIN_PIXEL}")
    .replace("/*COLOR_MAX_PIXEL*/", f"{color.MAX_PIXEL}")
)
