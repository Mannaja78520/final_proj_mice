"""An onnxruntime.InferenceSession look-alike that runs on OpenVINO (Intel iGPU / NPU / CPU).

Why (docs/experiments/experiment-records.md "Face on the NPU", 2026-12-02): the friend's face
backend (Face_Regonize, insightface det_10g + w600k_r50) only uses onnxruntime; onnxruntime-openvino
did not register on the PC, but OpenVINO's own runtime ran both models on the Intel iGPU and NPU.
insightface calls only get_inputs / get_outputs / run / get_providers / set_providers on a model's
`.session`, so this class is dropped in place of that session. Nothing here runs unless
`apply()` is called, and `apply()` does nothing without a verdict saved by tools/face_ov_bench.py
(.local/face/face_openvino.json) or the env FACE_OV_FORCE ("det=GPU.0,rec=NPU"). Any failure =
the friend's own CUDA/CPU sessions stay as they are.
Data: config/face_openvino.json.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "face_openvino.json"
STATE = ROOT / ".local" / "face" / "face_openvino.json"
LOG = ROOT / ".local" / "face" / "face_openvino.log"


def log(text):
    try:
        import time
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def load_config(path=CONFIG):
    sys.path.insert(0, str(ROOT / "tools"))
    from registry import strip_jsonc
    return json.loads(strip_jsonc(Path(path).read_text(encoding="utf-8")))


class _Meta:
    """What insightface reads from get_inputs()[0] / get_outputs(): .name and .shape."""

    def __init__(self, name, shape):
        self.name = name
        self.shape = shape


class OVSession:
    """Compiled OpenVINO model with the few InferenceSession methods insightface uses.

    shape: {"batch": 1, "size": (w, h) or None}. NPU needs static shapes, so the model is
    reshaped once to batch x 3 x h x w; a larger batch is run in slices of `batch`.
    """

    def __init__(self, model_file, device, cache_dir, size=None, batch=1, core=None):
        import openvino as ov
        self.device = device
        core = core or ov.Core()
        if cache_dir:
            Path(cache_dir).mkdir(parents=True, exist_ok=True)
            core.set_property({"CACHE_DIR": str(cache_dir)})
        model = core.read_model(str(model_file))
        inp = model.inputs[0]
        self._in_name = inp.get_any_name()
        dims = [3, size[1], size[0]] if size else [d.get_length() for d in list(inp.get_partial_shape())[1:]]
        self.batch = batch
        model.reshape({self._in_name: [batch] + dims})
        self.compiled = core.compile_model(model, device, {"PERFORMANCE_HINT": "LATENCY"})
        self._req = self.compiled.create_infer_request()
        self._inputs = [_Meta(self._in_name, [batch] + dims)]
        self._outputs = [_Meta(o.get_any_name(), None) for o in self.compiled.outputs]
        # ONNX output names ("448") can sit under a second name in OpenVINO: match on any of them.
        self._by_name = {n: k for k, o in enumerate(self.compiled.outputs) for n in o.get_names()}

    def get_inputs(self):
        return self._inputs

    def get_outputs(self):
        return self._outputs

    def get_providers(self):
        return ["OpenVINO:" + self.device]

    def set_providers(self, providers):
        """insightface calls this with CPU when ctx_id < 0: the OpenVINO device stays."""

    def run(self, output_names, feed):
        x = np.ascontiguousarray(next(iter(feed.values())), dtype=np.float32)
        order = [self._by_name.get(o, k) for k, o in enumerate(output_names or [m.name for m in self._outputs])]
        if x.shape[0] == self.batch:                             # det (outputs have no batch axis) and rec batch 1
            self._req.infer({self._in_name: x})
            return [self._req.get_output_tensor(k).data.copy() for k in order]
        parts = []                                               # rec with another batch: slices of the static batch
        for i in range(0, x.shape[0], self.batch):
            chunk = x[i:i + self.batch]
            if chunk.shape[0] < self.batch:
                chunk = np.concatenate([chunk, np.zeros((self.batch - chunk.shape[0],) + chunk.shape[1:], np.float32)])
            self._req.infer({self._in_name: chunk})
            parts.append([self._req.get_output_tensor(k).data.copy() for k in order])
        return [np.concatenate([p[k] for p in parts])[:x.shape[0]] for k in range(len(order))]


def model_files(app):
    """{'det': path, 'rec': path} of the two onnx files the FaceAnalysis app loaded."""
    return {"det": app.det_model.model_file, "rec": app.models["recognition"].model_file}


def chosen():
    """{'det': device, 'rec': device} to use on this PC, or {} (= keep the friend's path)."""
    force = os.environ.get("FACE_OV_FORCE", "").strip()
    if force:
        return dict(p.split("=", 1) for p in force.split(",") if "=" in p)
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
        return dict(state.get("use") or {})
    except (OSError, ValueError):
        return {}


def apply(app, det_size=(320, 320)):
    """Swap the sessions of a prepared insightface FaceAnalysis for OpenVINO ones when this PC's
    verdict says so. Returns the {'det':..,'rec':..} devices used, or {} when nothing changed."""
    use = chosen()
    if not use:
        return {}
    try:
        cfg = load_config()
        cache = ROOT / cfg.get("cacheFolder", ".local/face/cache")
        files = model_files(app)
        new = {}
        import openvino as ov
        core = ov.Core()
        if "det" in use:
            new["det"] = OVSession(files["det"], use["det"], cache, size=det_size, core=core)
        if "rec" in use:
            rec = app.models["recognition"]
            new["rec"] = OVSession(files["rec"], use["rec"], cache, size=tuple(rec.input_size), core=core)
    except Exception as e:                                       # noqa: BLE001 - never block the friend's start
        log("not applied, the friend's sessions stay: %r" % (e,))
        return {}
    if "det" in new:
        app.det_model.session = new["det"]
    if "rec" in new:
        app.models["recognition"].session = new["rec"]
    log("applied %s" % use)
    return use
