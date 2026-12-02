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
import queue
import sys
import threading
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
    `hint` ("LATENCY" or "THROUGHPUT") and `num_requests` (>= 1) allow concurrent async
    infer requests for the staged multi-camera pipeline without breaking single-lane callers.
    """

    def __init__(self, model_file, device, cache_dir, size=None, batch=1, core=None, hint="LATENCY", num_requests=1):
        import openvino as ov
        self.device = device
        self.hint = str(hint or "LATENCY")
        self.num_requests = max(1, int(num_requests))
        core = core or ov.Core()
        model = core.read_model(str(model_file))
        inp = model.inputs[0]
        self._in_name = inp.get_any_name()
        shape = list(inp.get_partial_shape())[1:]
        if size:
            self._dims = [3, size[1], size[0]]
        elif any(d.is_dynamic for d in shape):
            raise ValueError("a dynamic input needs a size: NPU / GPU kernels are built for one static shape")
        else:
            self._dims = [d.get_length() for d in shape]
        self.batch = batch
        model.reshape({self._in_name: [batch] + self._dims})
        cfg = {"PERFORMANCE_HINT": self.hint}
        if self.hint == "THROUGHPUT" and self.num_requests > 1:
            cfg["PERFORMANCE_HINT_NUM_REQUESTS"] = self.num_requests
        if cache_dir:
            # one folder per device, shape, and hint (when non-default): blobs never collide
            tag = "x".join(str(n) for n in [batch] + self._dims)
            if self.hint != "LATENCY":
                tag += "_" + self.hint.lower()
            sub = Path(cache_dir) / device.replace(":", "_") / tag
            sub.mkdir(parents=True, exist_ok=True)
            cfg["CACHE_DIR"] = str(sub)
        self.compiled = core.compile_model(model, device, cfg)
        self._req = self.compiled.create_infer_request()
        self._lock = threading.Lock()                           # used when num_requests == 1
        self._pool = None
        if self.num_requests > 1:
            self._pool = queue.Queue(maxsize=self.num_requests)
            self._pool.put(self._req)
            for _ in range(self.num_requests - 1):
                self._pool.put(self.compiled.create_infer_request())
        self._inputs = [_Meta(self._in_name, [batch] + self._dims)]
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

    def _infer_one(self, req, chunk, order):
        feed = {self._in_name: chunk}
        if hasattr(req, "start_async") and hasattr(req, "wait"):
            req.start_async(feed)
            req.wait()
        else:
            req.infer(feed)
        return [req.get_output_tensor(k).data.copy() for k in order]

    def _run_with_req(self, req, x, order):
        if x.shape[0] == self.batch:                         # det (outputs have no batch axis) and rec batch 1
            return self._infer_one(req, x, order)
        parts = []                                           # rec with another batch: slices of the static batch
        for i in range(0, x.shape[0], self.batch):
            chunk = x[i:i + self.batch]
            if chunk.shape[0] < self.batch:
                chunk = np.concatenate([chunk, np.zeros((self.batch - chunk.shape[0],) + chunk.shape[1:], np.float32)])
            parts.append(self._infer_one(req, chunk, order))
        return [np.concatenate([p[k] for p in parts])[:x.shape[0]] for k in range(len(order))]

    def run(self, output_names, feed):
        x = np.ascontiguousarray(next(iter(feed.values())), dtype=np.float32)
        if x.shape[0] == 0 or list(x.shape[1:]) != self._dims:
            raise ValueError("input %s does not fit the compiled shape %s" % (list(x.shape), [self.batch] + self._dims))
        names = output_names or [m.name for m in self._outputs]
        order = [self._by_name[o] for o in names]                # a wrong name must fail, never map to another tensor
        if self._pool is not None:
            req = self._pool.get()
            try:
                return self._run_with_req(req, x, order)
            finally:
                self._pool.put(req)
        with self._lock:
            return self._run_with_req(self._req, x, order)


def model_files(app):
    """{'det': path, 'rec': path} of the two onnx files the FaceAnalysis app loaded."""
    return {"det": app.det_model.model_file, "rec": app.models["recognition"].model_file}


def hardware_key(det_size=320):
    """What a verdict is only valid for: this PC's OpenVINO devices + driver versions, and the detection size.
    A new chip, a new NPU/GPU driver, a new OpenVINO or another det size = measure again."""
    try:
        import openvino as ov
        core = ov.Core()
        rows = []
        for d in core.available_devices:
            row = [d, str(core.get_property(d, "FULL_DEVICE_NAME"))]
            for prop in ("NPU_DRIVER_VERSION", "DRIVER_VERSION", "DEVICE_ARCHITECTURE"):
                try:
                    row.append(str(core.get_property(d, prop)))
                    break
                except Exception:                                # noqa: BLE001
                    pass
            rows.append(row)
        return {"openvino": str(ov.__version__), "devices": rows, "detSize": int(det_size)}
    except Exception:                                            # noqa: BLE001 - no OpenVINO: no verdict can hold
        return {}


def rank(engine, order):
    """Position of an engine in config 'freeOrder' (lower = frees more VRAM / CPU for the other apps)."""
    key = {"ort_cuda": "CUDA", "ort_cpu": "CPU"}.get(engine, engine[3:] if engine.startswith("ov:") else engine)
    return order.index(key) if key in order else len(order)


def decide(bar, tried, tol, order, slack=0.0):
    """The device pair this PC should use, or None (= keep the path it has today), and why.

    bar:   {"det": engine, "rec": engine, "p95": ms of one face step under full load} = today's path.
    tried: [{"det", "rec", "p95", "ok" (accuracy inside the tolerance), "why" (if not ok)}].
    A candidate passes when accuracy is inside the tolerance AND its p95 under full load is not worse than
    today's (times 1 + slack). Of those, the one that frees the most (sum of freeOrder ranks, NPU first),
    then the lowest p95. Accuracy is never traded for speed or for freeing memory.
    """
    passing, notes = [], []
    for c in tried:
        pair = "%s+%s" % (c["det"], c["rec"])
        if (c["det"], c["rec"]) == (bar["det"], bar["rec"]):
            continue
        if not c.get("ok"):
            notes.append("%s: accuracy outside tolerance (%s)" % (pair, c.get("why", "")))
        elif c["p95"] > bar["p95"] * (1.0 + slack):
            notes.append("%s: p95 %.1f ms under load is worse than today's %.1f ms" % (pair, c["p95"], bar["p95"]))
        else:
            passing.append(c)
    if not passing:
        return None, "kept %s+%s: nothing passed. %s" % (bar["det"], bar["rec"], "; ".join(notes) or "no candidate")
    best = min(passing, key=lambda c: (rank(c["det"], order) + rank(c["rec"], order), c["p95"]))
    return best, "%s+%s: p95 %.1f ms under load vs today's %.1f ms, accuracy inside the tolerance; frees the most of %d passing" % (
        best["det"], best["rec"], best["p95"], bar["p95"], len(passing))


def chosen(det_size=320):
    """{'det': device, 'rec': device} to use on this PC, or {} (= keep the friend's path)."""
    force = os.environ.get("FACE_OV_FORCE", "").strip()
    if force:
        return dict(p.split("=", 1) for p in force.split(",") if "=" in p)
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if state.get("key") != hardware_key(det_size):
        log("verdict is for other hardware, drivers or det size: not used; run tools/face_ov_bench.py auto")
        return {}
    return dict(state.get("use") or {})


def apply(app, det_size=(320, 320)):
    """Swap the sessions of a prepared insightface FaceAnalysis for OpenVINO ones when this PC's
    verdict says so. Returns the {'det':..,'rec':..} devices used, or {} when nothing changed."""
    use = chosen(det_size[0])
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
