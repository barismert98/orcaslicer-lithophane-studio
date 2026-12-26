"""Lithophane Studio for OrcaSlicer 2.5."""
import datetime
import json
import os
import re
import threading

import orca

from . import plate
from .core import calibration, color, filament_values, job, mesh, placement, plate_file, relief, settings, suggestions
from .core.image import GrayImage, RgbImage
from .ui import PAGE_HTML

JOB_FILE = "job.json"
LITHOPHANE_NAME = "lithophane"
STRIP_NAME = "calibration_strip"
COLOR_STRIP_NAME = "color_strip"
OWN_NAMES = (LITHOPHANE_NAME, STRIP_NAME, COLOR_STRIP_NAME)
COLOR_CHANNELS_SENT = 3  # the tab sends a color picture as red, green and blue bytes
FITTED_DIGITS = 3
SUPPORTED_NOZZLE = 0.4
NOZZLE_TOLERANCE = 0.001
TARGET_PRINTER = "Bambu Lab X1 Carbon"
DEFAULT_BED = (0.0, 0.0, 256.0, 256.0)  # mm, for a preset without a printable area
UNKNOWN_VERSION = "2.5.0"
CONFIRM_TITLE = "Lithophane Studio"
CONFIRM_YES = "yes"
USER_CANCELED_MARK = "was canceled"  # what OrcaSlicer puts in the error when the user stops a preset change
APPLY_JOIN_SECONDS = 2.0
NO_PRESET_TEXT = "no process preset is selected"
APPLY_REFUSED_TEXT = "the lithophane sets this itself, so change it on the object"
APPLY_CANCELED = {"type": "apply_canceled"}


COPY_SUFFIX = ".3mf"  # export_3mf_copy only writes paths with this ending
COPY_NAME = "{project} before Lithophane {stamp}"
COPY_STAMP = "%Y-%m-%d %H-%M"
UNTITLED = "Untitled"
# The plugin's file guard refuses paths that contain these, so such a project name is not used in a copy's name.
GUARDED_NAME_PARTS = ("conf", "cert", "secret")
FIRST_REPEAT = 2
COPIES_KEPT = 10  # older copies are deleted after a new one is saved
# Exactly the names copy_path writes, with or without its " (2)" repeat number, so no other file is ever deleted.
COPY_PATTERN = re.compile(r"^.+ before Lithophane \d{4}-\d{2}-\d{2} \d{2}-\d{2}(?: \(\d+\))?\.3mf$")


def copy_path(folder: str, project_path: str, now: datetime.datetime) -> str:
    """A new file for a copy of the project, never an existing one: "<project> before Lithophane <time>.3mf"."""
    project = os.path.splitext(os.path.basename(project_path))[0] if project_path else UNTITLED
    if not project or any(part in project.lower() for part in GUARDED_NAME_PARTS):
        project = UNTITLED
    stem = COPY_NAME.format(project=project, stamp=now.strftime(COPY_STAMP))
    path, repeat = os.path.join(folder, stem + COPY_SUFFIX), FIRST_REPEAT
    while os.path.exists(path):
        path = os.path.join(folder, f"{stem} ({repeat}){COPY_SUFFIX}")
        repeat += 1
    return path


def prune_copies(folder: str) -> None:
    """Keeps the newest COPIES_KEPT copies in `folder` and deletes older ones. A delete that fails is skipped, since
    tidying up must never stop an add."""
    try:
        names = [name for name in os.listdir(folder) if COPY_PATTERN.match(name)]
    except OSError:
        return
    newest_first = sorted(names, key=lambda name: (os.path.getmtime(os.path.join(folder, name)), name), reverse=True)
    for name in newest_first[COPIES_KEPT:]:
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass  # in use or already gone; the next save tries again


def save_project_copy() -> str:
    """Writes the open project, unsaved changes included, to a new file in the plugin's folder; UI thread only.

    The plugin's folder needs no permission prompt (see DECISIONS.md). OrcaSlicer leaves the project's name and saved
    state as they are. Raises ValueError with a plain sentence when no copy was written, so nothing gets added."""
    plater = orca.host.plater()
    path = copy_path(orca.host.plugin.storage(), plater.project_path() or "", datetime.datetime.now())
    try:
        written = plater.export_3mf_copy(path)
    except Exception as error:  # the host reports a missing 3D view, a refused path or a disk error this way
        raise ValueError(f"Could not save a copy of the project, so nothing was added: {error}") from error
    if written is False or not os.path.isfile(path):
        raise ValueError("Could not save a copy of the project, so nothing was added: OrcaSlicer did not write the file.")
    prune_copies(os.path.dirname(path))
    return path


def storage_path(name):
    return os.path.join(orca.host.plugin.storage(), name)


def read_job():
    try:
        with open(storage_path(JOB_FILE), encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def write_job(params):
    with open(storage_path(JOB_FILE), "w", encoding="utf-8") as handle:
        json.dump(params, handle)


def preset_value(key):
    try:
        return orca.host.preset_bundle().full_config_value(key)
    except (RuntimeError, KeyError):
        return None


def plate_is_supertack():
    """True or False from the presets; None when the plate type cannot be read."""
    value = preset_value("curr_bed_type")
    return None if value is None else str(value) == settings.DEFAULT_BED_TYPE


def printer_state():
    return {
        "nozzle": job.first_number(preset_value("nozzle_diameter")),
        "supported_nozzle": SUPPORTED_NOZZLE,
        "model": str(preset_value("printer_model") or ""),
        "target": TARGET_PRINTER,
        "plate_ok": plate_is_supertack(),
        "first_layer": job.first_number(preset_value("initial_layer_print_height")),
        "color_first_layer": color.FIRST_LAYER_HEIGHT,
        "tower_on": prime_tower_on(),
        "plate": plate_state(),
    }


def plate_objects() -> list:
    """The models in the open project; empty when OrcaSlicer cannot list them. UI thread only."""
    try:
        return list(orca.host.model().objects())
    except (AttributeError, RuntimeError) as error:
        print(f"Lithophane Studio: could not read the models on the plate: {error}")
        return []


def plate_state() -> dict:
    """What the page needs to know about the project.

    `own` is the number of the newest model this plugin made, 0 without one. A new add always gets a higher number,
    so it tells our model from any other that appears. `shared` and `overlapping` are about that same model.
    """
    models = plate_objects()
    own = newest_own_model(models)
    own_box = own and standing_box(own)
    others = [box for box in (standing_box(model) for model in models if model is not own) if box] if own_box else []
    bed = bed_box()
    return {
        "models": len(models), "unsaved": project_has_unsaved_changes(), "own": model_number(own) if own else 0,
        "shared": any(placement.plate_cell(box, bed) == placement.plate_cell(own_box, bed) for box in others),
        # OrcaSlicer moves every file imported as geometry to the middle of the bed, whatever place the file asks for,
        # so a second model lands on the first and only the user can move it.
        "overlapping": any(placement.overlap(own_box, box) for box in others),
    }


def model_number(model_object) -> int:
    """OrcaSlicer's own number for a model, which only goes up; 0 when it cannot tell. UI thread only."""
    try:
        return int(model_object.id())
    except (AttributeError, RuntimeError) as error:
        print(f"Lithophane Studio: could not read a model's number: {error}")
        return 0


def newest_own_model(models: list):
    own = [model for model in models if getattr(model, "name", "") in OWN_NAMES]
    return max(own, key=model_number, default=None)


def standing_box(model_object):
    """The room a model takes on the bed, or None when OrcaSlicer cannot tell. UI thread only."""
    try:
        box = model_object.bounding_box()
        return (box.min[0], box.min[1], box.max[0], box.max[1]) if box.defined else None
    except (AttributeError, RuntimeError) as error:
        print(f"Lithophane Studio: could not read where a model stands: {error}")
        return None


def bed_box() -> tuple:
    return placement.area_box(preset_value("printable_area")) or DEFAULT_BED


def bed_middle() -> tuple:
    return placement.middle_of(bed_box())


def prime_tower_on():
    """A color print changes filament, so the tab warns when the prime tower is off; None when unknown."""
    value = preset_value("enable_prime_tower")
    return None if value is None else str(value) not in ("0", "false")


def lithophane_object():
    """The newest lithophane on the plate, or None. A color lithophane is one object with a part per filament."""
    found = None
    for model_object in orca.host.model().objects():
        if model_object.name == LITHOPHANE_NAME:
            found = model_object
    return found


def own_value(model_object):
    """Looks up the value the lithophane sets itself: a part's own value wins over the object's, as in OrcaSlicer."""
    def lookup(key):
        for volume in model_object.volumes():
            if volume.is_model_part():
                value = volume.config_value(key)
                if value is not None:
                    return value
        return model_object.config_value(key)
    return lookup


def current_suggestions():
    """The print settings to change for the lithophane this tab made; empty when it is not on the plate. UI thread only."""
    params = read_job()
    if params is None:
        return []
    try:
        model_object = lithophane_object()
        if model_object is None:
            return []
        design = job.design_from(params)
        return suggestions.suggestions(design, bool(params.get("color_mode")), own_value(model_object), preset_value)
    except (RuntimeError, ValueError):
        return []


def suggestion_messages():
    return [row.as_message() for row in current_suggestions()]


def process_preset_name():
    try:
        preset = orca.host.preset_bundle().current_process_preset()
    except RuntimeError:
        return None
    return None if preset is None else str(preset.name)


def apply_failed(row_label, error):
    """Not an `error` message: a failed Apply changed nothing, and the tab keeps everything else as it is."""
    return {"type": "apply_error", "message": f"Could not change {row_label}: {error}"}


def user_canceled(error):
    return isinstance(error, RuntimeError) and USER_CANCELED_MARK in str(error)


def running_version():
    try:
        return str(orca.host.app_info()["version"])
    except (RuntimeError, KeyError):
        return UNKNOWN_VERSION


def project_has_unsaved_changes() -> bool:
    """Whether the open project or its presets have unsaved changes; the page then offers to save a copy first.

    What OrcaSlicer does with the tab's file depends on its own load setting: it may add the model, ask, or open the
    file as a new project, and only the last one asks to save. No plugin call tells which one is set, so the tab does
    not claim to know. UI thread only. An unreadable state counts as clean."""
    try:
        plater = orca.host.plater()
        return bool(plater.is_project_dirty() or plater.is_presets_dirty())
    except (AttributeError, RuntimeError) as error:
        print(f"Lithophane Studio: could not read whether the project has unsaved changes: {error}")
        return False


def require_supported_nozzle():
    nozzle = job.first_number(preset_value("nozzle_diameter"))
    if nozzle is not None and abs(nozzle - SUPPORTED_NOZZLE) > NOZZLE_TOLERANCE:
        raise ValueError(f"This version is made for a {SUPPORTED_NOZZLE} mm nozzle, and the printer preset has {nozzle} mm.")


def image_from_message(raw):
    """A gray picture, or the color picture the tab sends in color mode."""
    if not raw:
        return None
    if raw.get("channels") == COLOR_CHANNELS_SENT:
        return RgbImage.from_base64(raw["width"], raw["height"], raw["data"])
    return GrayImage.from_base64(raw["width"], raw["height"], raw["data"])


def color_image(raw):
    image = image_from_message(raw)
    if image is None:
        raise ValueError("Pick a picture first.")
    if not isinstance(image, RgbImage):
        raise ValueError("Color mode needs the picture in color. Pick the picture again.")
    return image


def gray_image(raw):
    image = image_from_message(raw)
    return image.gray() if isinstance(image, RgbImage) else image


def single_part(name, design, make_field):
    return lambda: [plate_file.Part(name, mesh.build_mesh(make_field(), design), 1)]


def build_and_place(name, make_parts, object_settings, path, center, version):
    """Builds the parts, writes the file and asks OrcaSlicer to load it. Runs off the UI thread."""
    parts = make_parts()
    reports = [mesh.check(part.mesh) for part in parts]
    if not all(report.closed and report.oriented for report in reports):
        raise ValueError("The model could not be closed. Try a slightly different size.")
    content = plate_file.project_bytes_parts(parts, name, object_settings, center, version)
    with open(path, "wb") as handle:
        handle.write(content)
    state = "added" if plate.add_to_plate(path) else "manual"
    return {
        "type": "added",
        "name": name,
        "path": path,
        "plate": state,
        "closed": True,
        "triangles": sum(len(part.mesh.triangles) for part in parts),
        "parts": [part.name for part in parts],
    }


def run_on_thread(work, *arguments):
    """Starts `work` on a thread and returns the thread. Where OrcaSlicer refuses threads it runs right here, slower but
    complete, and returns None."""
    thread = threading.Thread(target=work, args=arguments, daemon=True)
    try:
        thread.start()
    except PermissionError:
        work(*arguments)
        return None
    return thread


class LithophanePage(orca.pages.PagesPluginCapabilityBase):
    worker = None  # the thread building a model, so only one runs at a time
    preview_worker = None  # the thread drawing previews
    _preview_request = None  # the newest preview waiting to be drawn; an older one is dropped
    _preview_running = False
    _preview_lock = threading.Lock()
    apply_worker = None  # the thread writing a confirmed preset change, so only one runs at a time

    def get_name(self):
        return "Lithophane Studio"

    def get_ui(self):
        return PAGE_HTML

    def get_icon(self):
        """OrcaSlicer strips the extension, adds .svg and uses an existing path as it is."""
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.svg").replace("\\", "/")

    def on_message(self, data):
        handlers = {
            "init": self._init,
            "state": self._state,
            "preview": self._preview,
            "add": self._add,
            "strip": self._strip,
            "color_strip": self._color_strip,
            "fit_color": self._fit_color,
            "apply": self._apply,
        }
        handler = handlers.get(data.get("cmd"))
        if handler is None:
            return
        try:
            handler(data)
        except (ValueError, OSError) as error:
            self.post_message({"type": "error", "cmd": data.get("cmd"), "request": data.get("request"), "message": str(error)})
        except Exception as error:
            self.post_message({"type": "error", "cmd": data.get("cmd"), "request": data.get("request"), "message": f"Something went wrong: {error}"})
            raise

    def _init(self, _data):
        self.post_message({
            "type": "init",
            "params": job.opening_params(read_job()),
            "standard": job.default_params(),
            "printer": printer_state(),
            "suggestions": suggestion_messages(),
            "values_measured": filament_values.VALUES_ARE_MEASURED,
            "values_note": filament_values.SOURCE_NOTE,
            "shape_shares": job.shape_shares(),
            "limits": job.size_limits(),
            "color": {
                "names": [color.WHITE_NAME, *color.CHANNEL_NAMES],
                "measured": filament_values.COLOR_VALUES_ARE_MEASURED,
                "note": filament_values.COLOR_SOURCE_NOTE,
                "layers": [color.MIN_LAYERS, color.MAX_LAYERS],
                "pixel": [color.MIN_PIXEL, color.MAX_PIXEL],
            },
        })

    def _state(self, _data):
        self.post_message({"type": "state", "printer": printer_state(), "suggestions": suggestion_messages()})

    def on_unload(self):
        # OrcaSlicer does not know the write thread, so a change in flight gets a moment to finish.
        self.wait_for_apply(APPLY_JOIN_SECONDS)

    def wait_for_apply(self, timeout_seconds):
        """Waits for the preset change in flight; True when none is running afterwards."""
        worker = self.apply_worker
        if worker is None:
            return True
        worker.join(timeout_seconds)
        return not worker.is_alive()

    def _apply(self, data):
        """Asks before changing the process preset, then writes on a thread: commit() waits for the UI thread."""
        row = suggestions.find(current_suggestions(), data.get("key"))
        if row is None or not self.wait_for_apply(0.0):
            self.post_message(APPLY_CANCELED)
            return
        if not row.can_apply:
            self.post_message(apply_failed(row.label, APPLY_REFUSED_TEXT))
            return
        preset_name = process_preset_name()
        if preset_name is None:
            self.post_message(apply_failed(row.label, NO_PRESET_TEXT))
            return
        answer = orca.host.ui.message(suggestions.confirm_text(row, preset_name), CONFIRM_TITLE,
                                      buttons="yes_no", icon="question")
        if answer != CONFIRM_YES:
            self.post_message(APPLY_CANCELED)
            return
        self.apply_worker = run_on_thread(self._write_preset, row)

    def _write_preset(self, row):
        try:
            # A PresetEditor; its begin_update() is checked in the 2.5.2 source and in OrcaSlicer.
            process_editor = orca.host.preset.process
            transaction = process_editor.begin_update()
            transaction.set(row.key, row.value)
            transaction.commit()
        except Exception as error:  # OrcaSlicer raises ValueError or RuntimeError; either way nothing changed
            self.post_message(APPLY_CANCELED if user_canceled(error) else apply_failed(row.label, error))
            return
        self.post_message({"type": "applied", "key": row.key, "label": row.label, "after": row.after})

    def _preview(self, data):
        design = job.design_from(data["params"])
        if not data.get("image"):
            raise ValueError("Pick a picture to see the preview.")
        request = {"number": data.get("request"), "design": design, "printer": printer_state(), "color": None}
        if data["params"].get("color_mode"):
            request.update(image=color_image(data["image"]), color=job.color_from(data["params"]))
        else:
            request["image"] = gray_image(data["image"])
        with self._preview_lock:
            self._preview_request = request
            if self._preview_running:
                return
            self._preview_running = True
        self.preview_worker = run_on_thread(self._draw_previews)

    def _next_preview(self):
        """Takes the newest request, or marks the thread finished when there is none."""
        with self._preview_lock:
            request, self._preview_request = self._preview_request, None
            if request is None:
                self._preview_running = False
            return request

    def _superseded(self):
        with self._preview_lock:
            return self._preview_request is not None

    def _draw_previews(self):
        """A detailed preview takes seconds, so it runs here and gives way to a newer request.

        Any failure is reported and the loop goes on, so one bad request never leaves later previews waiting.
        """
        request = self._next_preview()
        while request is not None:
            try:
                self._draw_stages(request)
            except (ValueError, OSError) as error:
                self._post_preview_error(request, str(error))
            except Exception as error:
                self._post_preview_error(request, f"Could not draw the preview: {error}")
            request = self._next_preview()

    def _post_preview_error(self, request, message):
        self.post_message({"type": "error", "cmd": "preview", "request": request["number"], "message": message})

    def _draw_stages(self, request):
        stages = job.preview_stages(request["design"])
        for stage in stages:
            drawn = self._drawn_preview(request, stage)
            if drawn is None:
                return
            name = "final" if stage is stages[-1] else "quick"
            self.post_message({
                "type": "preview",
                "request": request["number"],
                "stage": name,
                "settings": settings.recommended(request["design"]),
                "printer": request["printer"],
                **drawn,
            })

    def _drawn_preview(self, request, stage):
        """The picture and its numbers, or None as soon as a newer request makes them useless."""
        if request["color"] is None:
            field = relief.build_field(stage, request["image"])
            draw_picture = lambda: job.preview_payload(stage, field)
            read_numbers = lambda: job.stats(request["design"], field)
        else:
            color_settings, palette = request["color"]
            color_plan, field = color.sketch(stage, request["image"], palette, color_settings)
            draw_picture = lambda: job.color_preview_payload(stage, color_plan, field, palette)
            read_numbers = lambda: job.color_stats(request["design"], color_plan, field)
        if self._superseded():
            return None
        drawn = {"preview": draw_picture(), "stats": read_numbers()}
        return None if self._superseded() else drawn

    def _add(self, data):
        require_supported_nozzle()
        design = job.design_from(data["params"])
        if not data.get("image"):
            raise ValueError("Pick a picture first.")
        if data["params"].get("color_mode"):
            image, (color_settings, palette) = color_image(data["image"]), job.color_from(data["params"])
            make_parts = lambda: color.build(design, image, palette, color_settings).parts
        else:
            image = gray_image(data["image"])
            make_parts = single_part(LITHOPHANE_NAME, design, lambda: relief.build_field(design, image))
        self._save_copy_if_asked(data)
        write_job(data["params"])
        self._start_build(LITHOPHANE_NAME, make_parts, settings.per_object(design))

    def _strip(self, data):
        require_supported_nozzle()
        self._save_copy_if_asked(data)
        strip = calibration.StripDesign()
        design = strip.as_design()
        make_parts = single_part(STRIP_NAME, design, lambda: calibration.build_strip_field(strip))
        self._start_build(STRIP_NAME, make_parts, settings.per_object(design))

    def _color_strip(self, data):
        """Squares of 0 to 6 layers of each color under white, to photograph against a light."""
        require_supported_nozzle()
        design = job.design_from({**data["params"], "color_mode": True})
        _settings, palette = job.color_from(data["params"])
        self._save_copy_if_asked(data)
        self._start_build(COLOR_STRIP_NAME, lambda: color.strip_parts(palette, design.layer_height), settings.per_object(design))

    def _fit_color(self, data):
        design = job.design_from({**data["params"], "color_mode": True})
        _settings, palette = job.color_from(data["params"])
        reading = data.get("reading") or {}
        fitted = color.fit_strip(reading.get("white"), list(reading.get("samples") or []), palette, design.layer_height)
        values = {
            name: [round(value, FITTED_DIGITS) for value in filament.attenuation_rgb]
            for name, filament in zip(job.COLOR_NAMES, fitted.colors)
        }
        self.post_message({"type": "color_values", "values": values})

    def _save_copy_if_asked(self, data):
        """With "Save a copy and add" the copy is written here, before anything is built or sent."""
        if data.get("save_copy"):
            self.post_message({"type": "copy_saved", "path": save_project_copy()})

    def _start_build(self, name, make_parts, object_settings):
        """A large panel takes half a minute, so the build leaves the UI thread.

        Everything that needs the host is read first: a plugin thread cannot reach the presets or the storage folder.
        """
        if self.worker is not None and self.worker.is_alive():
            raise ValueError("Still building the last model. Try again when it has finished.")
        arguments = (name, make_parts, object_settings, storage_path(f"{name}.3mf"), bed_middle(), running_version())
        self.worker = run_on_thread(self._build, *arguments)

    def _build(self, *arguments):
        try:
            self.post_message(build_and_place(*arguments))
        except (ValueError, OSError) as error:
            self.post_message({"type": "error", "message": str(error)})
        except Exception as error:
            self.post_message({"type": "error", "message": f"Could not build the model: {error}"})
            raise


@orca.plugin
class LithophaneStudioPlugin(orca.base):
    def register_capabilities(self):
        orca.request_permissions(threading=True)  # the model is built on a thread, so the slicer stays usable
        orca.register_capability(LithophanePage)
