"""Lithophane Studio for OrcaSlicer 2.5."""
import json
import os
import threading

import orca

from . import plate
from .core import calibration, filament_values, job, mesh, plate_file, relief, settings
from .core.image import GrayImage
from .ui import PAGE_HTML

JOB_FILE = "job.json"
LITHOPHANE_NAME = "lithophane"
STRIP_NAME = "calibration_strip"
SUPPORTED_NOZZLE = 0.4
NOZZLE_TOLERANCE = 0.001
TARGET_PRINTER = "Bambu Lab X1 Carbon"
DEFAULT_BED_CENTER = (128.0, 128.0)
UNKNOWN_VERSION = "2.5.0"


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
    }


def running_version():
    try:
        return str(orca.host.app_info()["version"])
    except (RuntimeError, KeyError):
        return UNKNOWN_VERSION


def require_supported_nozzle():
    nozzle = job.first_number(preset_value("nozzle_diameter"))
    if nozzle is not None and abs(nozzle - SUPPORTED_NOZZLE) > NOZZLE_TOLERANCE:
        raise ValueError(f"This version is made for a {SUPPORTED_NOZZLE} mm nozzle, and the printer preset has {nozzle} mm.")


def image_from_message(raw):
    return GrayImage.from_base64(raw["width"], raw["height"], raw["data"]) if raw else None


def build_and_place(name, design, make_field, path, center, version):
    """Builds the model, writes the file and asks OrcaSlicer to load it. Runs off the UI thread."""
    built = mesh.build_mesh(make_field(), design)
    report = mesh.check(built)
    if not (report.closed and report.oriented):
        raise ValueError("The model could not be closed. Try a slightly different size.")
    content = plate_file.project_bytes(built, name, settings.per_object(design), center, version)
    with open(path, "wb") as handle:
        handle.write(content)
    state = "added" if plate.add_to_plate(path) else "manual"
    return {"type": "added", "name": name, "path": path, "plate": state, "closed": report.closed, "triangles": len(built.triangles)}


class LithophanePage(orca.pages.PagesPluginCapabilityBase):
    worker = None  # the thread building a model, so only one runs at a time
    preview_worker = None  # the thread drawing previews
    _preview_request = None  # the newest preview waiting to be drawn; an older one is dropped
    _preview_running = False
    _preview_lock = threading.Lock()

    def get_name(self):
        return "Lithophane Studio"

    def get_ui(self):
        return PAGE_HTML

    def get_icon(self):
        """OrcaSlicer strips the extension, adds .svg and uses an existing path as it is."""
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.svg").replace("\\", "/")

    def on_message(self, data):
        handlers = {"init": self._init, "state": self._state, "preview": self._preview, "add": self._add, "strip": self._strip}
        handler = handlers.get(data.get("cmd"))
        if handler is None:
            return
        try:
            handler(data)
        except (ValueError, OSError) as error:
            self.post_message({"type": "error", "message": str(error)})

    def _init(self, _data):
        self.post_message({
            "type": "init",
            "params": job.opening_params(read_job()),
            "printer": printer_state(),
            "values_measured": filament_values.VALUES_ARE_MEASURED,
            "values_note": filament_values.SOURCE_NOTE,
        })

    def _state(self, _data):
        self.post_message({"type": "state", "printer": printer_state()})

    def _preview(self, data):
        design = job.design_from(data["params"])
        image = image_from_message(data.get("image"))
        if image is None:
            raise ValueError("Pick a picture to see the preview.")
        request = {"design": design, "image": image, "printer": printer_state()}
        with self._preview_lock:
            self._preview_request = request
            if self._preview_running:
                return
            self._preview_running = True
        self.preview_worker = threading.Thread(target=self._draw_previews, daemon=True)
        self.preview_worker.start()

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
        """A detailed preview takes seconds, so it runs here and gives way to a newer request."""
        request = self._next_preview()
        while request is not None:
            try:
                self._draw_stages(request)
            except (ValueError, OSError) as error:
                self.post_message({"type": "error", "message": str(error)})
            request = self._next_preview()

    def _draw_stages(self, request):
        stages = job.preview_stages(request["design"])
        for index, stage in enumerate(stages):
            if index and self._superseded():
                return
            self._post_preview(request, stage, index == len(stages) - 1)

    def _post_preview(self, request, stage, final):
        field = relief.build_field(stage, request["image"])
        self.post_message({
            "type": "preview",
            "stage": "final" if final else "quick",
            "preview": job.preview_payload(stage, field),
            "stats": job.stats(request["design"], field),
            "settings": settings.recommended(request["design"]),
            "printer": request["printer"],
        })

    def _add(self, data):
        require_supported_nozzle()
        design = job.design_from(data["params"])
        image = image_from_message(data.get("image"))
        if image is None:
            raise ValueError("Pick a picture first.")
        write_job(data["params"])
        self._start_build(LITHOPHANE_NAME, design, lambda: relief.build_field(design, image))

    def _strip(self, _data):
        require_supported_nozzle()
        strip = calibration.StripDesign()
        self._start_build(STRIP_NAME, strip.as_design(), lambda: calibration.build_strip_field(strip))

    def _start_build(self, name, design, make_field):
        """A large panel takes half a minute, so the build leaves the UI thread.

        Everything that needs the host is read first: a plugin thread cannot reach the presets or the storage folder.
        """
        if self.worker is not None and self.worker.is_alive():
            raise ValueError("Still building the last model. Try again when it has finished.")
        center = job.bed_center(preset_value("printable_area"), DEFAULT_BED_CENTER)
        arguments = (name, design, make_field, storage_path(f"{name}.3mf"), center, running_version())
        self.worker = threading.Thread(target=self._build, args=arguments, daemon=True)
        self.worker.start()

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
