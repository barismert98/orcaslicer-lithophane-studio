"""Process settings that would spoil the lithophane on the plate, each with the value it wants.

The lithophane carries its own layer height, walls and infill as object settings, and those win
over the process preset. So a setting only gets a row when the value in effect for the
lithophane is wrong: either the object no longer carries its own value and the preset's is
wrong, which Apply can fix in the preset, or the object itself holds a wrong value, which only
the user can change on the object. Settings that only the preset carries (prime tower, first
layer) are checked in the preset alone.

No `orca` import here: the plugin reads the values and hands them in as lookups.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from . import color, relief, settings

Lookup = Callable[[str], Optional[str]]

PRESET = "preset"  # the process preset is in effect, so Apply can change it
OBJECT = "object"  # the lithophane sets the value itself; the user changes it there

WALLS_KEY = "wall_loops"
INFILL_KEY = "sparse_infill_density"
PRIME_TOWER_KEY = "enable_prime_tower"
FIRST_LAYER_KEY = "initial_layer_print_height"

FULL_INFILL_PERCENT = 100.0
PERCENT_SIGN = "%"
TOWER_ON = "1"
TOWER_OFF_VALUES = ("0", "false")
LAYER_TOLERANCE = 0.001  # mm; preset values come back as text such as "0.2"

OBJECT_INSTRUCTION = "The lithophane sets this itself: change it in its settings in the object list."


@dataclass(frozen=True)
class Suggestion:
    key: str
    label: str
    before: str  # the value in effect, as the tab shows it
    after: str  # the wanted value, as the tab shows it
    value: str  # the wanted value in OrcaSlicer's serialized form, which Apply writes
    reason: str
    source: str  # PRESET or OBJECT

    @property
    def can_apply(self) -> bool:
        return self.source == PRESET

    def as_message(self) -> dict:
        return {"key": self.key, "label": self.label, "before": self.before, "after": self.after,
                "reason": self.reason, "source": self.source, "can_apply": self.can_apply,
                "note": "" if self.can_apply else OBJECT_INSTRUCTION}


def parse_number(text: Optional[str]) -> Optional[float]:
    """The first number in an OrcaSlicer value ("15%", "0.2", "2,2"); None when there is none."""
    if text is None:
        return None
    first = str(text).split(",")[0].strip().rstrip(PERCENT_SIGN)
    try:
        return float(first)
    except ValueError:
        return None


def _format_number(value: float) -> str:
    return f"{value:g}"


@dataclass(frozen=True)
class _Rule:
    """One setting: what the lithophane wants and whether a value falls short of it."""
    key: str
    label: str
    reason: str
    wanted: Callable[[relief.Design], str]
    is_wrong: Callable[[str, str], bool]  # (value in effect, wanted value)


def _wanted_walls(design: relief.Design) -> str:
    return str(settings.recommended(design)[WALLS_KEY])


def _too_few(current: str, wanted: str) -> bool:
    number = parse_number(current)
    return number is not None and number < float(wanted)


def _wanted_infill(_design: relief.Design) -> str:
    return _format_number(FULL_INFILL_PERCENT) + PERCENT_SIGN


def _infill_short(current: str, _wanted: str) -> bool:
    number = parse_number(current)
    return number is not None and number < FULL_INFILL_PERCENT


def _tower_off(current: str, _wanted: str) -> bool:
    return str(current).strip().lower() in TOWER_OFF_VALUES


def _first_layer_differs(current: str, wanted: str) -> bool:
    number = parse_number(current)
    return number is not None and abs(number - float(wanted)) > LAYER_TOLERANCE


# The lithophane also sets these on itself, so the object's own value is checked first.
OBJECT_RULES = (
    _Rule(WALLS_KEY, "Walls",
          "Fewer walls than the thickest area needs leave gaps that show as dark lines against the light.",
          _wanted_walls, _too_few),
    _Rule(INFILL_KEY, "Infill",
          "Below 100% the infill pattern shows through the picture as light and dark patches.",
          _wanted_infill, _infill_short),
)

# Only the preset carries these, and only a color lithophane needs them.
COLOR_PRESET_RULES = (
    _Rule(PRIME_TOWER_KEY, "Prime tower",
          "A color print changes filament on many layers; the tower keeps the old color off the picture.",
          lambda _design: TOWER_ON, _tower_off),
    _Rule(FIRST_LAYER_KEY, "First layer height",
          f"The colors stand on a white first layer of {_format_number(color.FIRST_LAYER_HEIGHT)} mm.",
          lambda _design: _format_number(color.FIRST_LAYER_HEIGHT), _first_layer_differs),
)

# Keys whose Apply has been seen working inside OrcaSlicer. A rule outside this set is not
# offered: its check stays a warning on the tab.
APPLY_VERIFIED_KEYS = frozenset({WALLS_KEY, INFILL_KEY, PRIME_TOWER_KEY, FIRST_LAYER_KEY})


def _shown_value(key: str, value: str) -> str:
    if key == PRIME_TOWER_KEY:
        return "off" if _tower_off(value, "") else "on"
    return str(value)


def _row(rule: _Rule, current: str, wanted: str, source: str) -> Suggestion:
    return Suggestion(rule.key, rule.label, _shown_value(rule.key, current), _shown_value(rule.key, wanted),
                      wanted, rule.reason, source)


def _object_row(rule: _Rule, design: relief.Design, object_value: Lookup, preset_value: Lookup) -> Optional[Suggestion]:
    wanted = rule.wanted(design)
    own = object_value(rule.key)
    if own is not None:
        return _row(rule, own, wanted, OBJECT) if rule.is_wrong(own, wanted) else None
    return _preset_row(rule, design, preset_value)


def _preset_row(rule: _Rule, design: relief.Design, preset_value: Lookup) -> Optional[Suggestion]:
    wanted = rule.wanted(design)
    current = preset_value(rule.key)
    if current is None or not rule.is_wrong(current, wanted):
        return None
    return _row(rule, current, wanted, PRESET)


def suggestions(design: relief.Design, in_color: bool, object_value: Lookup, preset_value: Lookup,
                verified: frozenset = APPLY_VERIFIED_KEYS) -> list[Suggestion]:
    """The rows for a lithophane made from `design` that is on the plate.

    `object_value(key)` is the value the object or one of its parts sets itself, or None;
    `preset_value(key)` is the process preset's value, or None when unreadable.
    """
    rows = [_object_row(rule, design, object_value, preset_value) for rule in OBJECT_RULES if rule.key in verified]
    if in_color:
        rows += [_preset_row(rule, design, preset_value) for rule in COLOR_PRESET_RULES if rule.key in verified]
    return [row for row in rows if row is not None]


def find(rows: list[Suggestion], key: str) -> Optional[Suggestion]:
    return next((row for row in rows if row.key == key), None)


def confirm_text(row: Suggestion, preset_name: str) -> str:
    return (f'Change {row.label} from {row.before} to {row.after} in process preset "{preset_name}"? '
            "Every object that uses this preset gets the change. Save the preset in OrcaSlicer to keep it.")
