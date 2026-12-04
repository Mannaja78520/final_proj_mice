"""Face recognition may run on the Intel NPU / iGPU only where this PC measured it as accurate and not slower.

PC run 2026-12-02 (docs/experiments/experiment-records.md "Face on the NPU"): the friend's engine (insightface
det_10g 320x320 + w600k_r50) runs on onnxruntime only. The same models through OpenVINO on the NPU / iGPU gave
the same people (cosine >= 0.999) and took the load off the RTX and the CPU. So tools/face_ov_bench.py measures each
PC once, under load, and apps/faces/ov_session.py swaps the two sessions only for a verdict saved for exactly this
hardware, drivers and detection size. User tolerance (2026-12-02): identity rate -0.5 points, wrong-person matches
never more, faces found -1 per 100, embedding cosine >= 0.98. Asserts on what reached the (fake) OpenVINO runtime
and on the sessions of a fake insightface app; the real numbers come from the PC run.
"""
import json
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

import qc as F

AREA = "faces"
TITLE = "Face recognition on an NPU / iGPU only where this PC measured it as accurate and not slower"
SLOW = False

ACC = {"identityRate": 99.21, "wrongPerson": 3, "falseAcceptLeaveOut": 11, "facesPer100Lost": 0.0, "cosMean": 0.9999}
ORDER = ["NPU", "GPU.0", "CUDA", "CPU"]


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "faces"))
    sys.path.insert(0, str(F.CODE / "tools"))
    import face_ov_bench as bench
    import ov_session as ovs
    cfg = ovs.load_config()
    tol = cfg["tolerance"]
    _tolerance(t, bench, tol, cfg)
    _decide(t, ovs, tol)
    _adapter(t, ovs)
    _apply(t, ovs)
    _autotest_pick(t)


def _tolerance(t, bench, tol, cfg):
    t.ok(tol == {"identityPoints": 0.5, "wrongPersonMore": 0, "facesLostPer100": 1, "cosineMean": 0.98},
         "the user's tolerance is in the config exactly (0.5 points, 0 more wrong people, 1 face per 100, cosine 0.98)", repr(tol))
    t.ok(cfg["detSize"] == 320 and cfg["freeOrder"][0] == "NPU", "det size stays the friend's 320; the NPU frees the most", repr(cfg))
    j = lambda **k: bench.judge(dict(ACC, **k), ACC, tol)[0]                    # noqa: E731
    t.ok(j(), "same numbers: inside", "")
    t.ok(j(identityRate=98.71), "identity 0.5 points lower: inside", "")
    t.ok(not j(identityRate=98.6), "identity 0.6 points lower: outside", "")
    t.ok(not j(wrongPerson=4), "one more wrong person: outside, even with a better identity rate", "")
    t.ok(not j(falseAcceptLeaveOut=12), "one more wrong greeting for a stranger: outside", "")
    t.ok(j(wrongPerson=2, falseAcceptLeaveOut=10), "fewer wrong people is fine", "")
    t.ok(j(facesPer100Lost=1.0) and not j(facesPer100Lost=1.5), "1 face per 100 lost: inside, 1.5: outside", "")
    t.ok(j(cosMean=0.98) and not j(cosMean=0.979), "cosine 0.98: inside, 0.979: outside", "")


def _decide(t, ovs, tol):
    bar = {"det": "ort_cuda", "rec": "ort_cuda", "p95": 40.0}

    def c(det, rec, p95, ok=True):
        return {"det": det, "rec": rec, "p95": p95, "ok": ok, "why": "" if ok else "x"}
    got, why = ovs.decide(bar, [c("ov:GPU.0", "ov:NPU", 22.0), c("ov:GPU.0", "ov:GPU.0", 21.0), c("ov:NPU", "ov:NPU", 39.0)], tol, ORDER)
    t.ok(got and (got["det"], got["rec"]) == ("ov:NPU", "ov:NPU"),
         "all pass and none is slower: the pair that frees the most (NPU+NPU) wins over the faster iGPU", repr((got, why)))
    got, why = ovs.decide(bar, [c("ov:NPU", "ov:NPU", 41.0), c("ov:GPU.0", "ov:NPU", 22.0)], tol, ORDER)
    t.ok(got and got["det"] == "ov:GPU.0" and "NPU" in why, "NPU+NPU slower than today at p95 under load: skipped, iGPU det + NPU rec used", repr((got, why)))
    got, why = ovs.decide(bar, [c("ov:NPU", "ov:NPU", 10.0, ok=False)], tol, ORDER)
    t.ok(got is None and "accuracy outside" in why, "faster but outside the accuracy tolerance: never used, today's path kept", repr((got, why)))
    got, why = ovs.decide(bar, [c("ov:NPU", "ov:NPU", 40.0)], tol, ORDER)
    t.ok(got is not None, "p95 exactly equal to today's: not worse, used", repr(got))
    got, _ = ovs.decide(bar, [c("ort_cuda", "ort_cuda", 1.0)], tol, ORDER)
    t.ok(got is None, "the bar itself is not a candidate", repr(got))
    got, why = ovs.decide({"det": "ort_cpu", "rec": "ort_cpu", "p95": 500.0},
                          [c("ov:CPU", "ov:CPU", 60.0), c("ov:GPU.0", "ov:GPU.0", 30.0)], tol, ORDER)
    t.ok(got and got["det"] == "ov:GPU.0", "PC with no NVIDIA: iGPU frees more than the OpenVINO CPU", repr((got, why)))
    got, why = ovs.decide(bar, [], tol, ORDER)
    t.ok(got is None and "no candidate" in why, "nothing measured: today's path, and it says why", why)


class _Port:
    def __init__(self, name, dims, out=False):
        self.name, self.dims = name, dims

    def get_any_name(self):
        return self.name

    def get_names(self):
        return {self.name, "alias_" + self.name}

    def get_partial_shape(self):
        return [types.SimpleNamespace(get_length=lambda d=d: d, is_dynamic=d < 0) for d in self.dims]


class _FakeOV(types.ModuleType):
    """Just enough of openvino: reads a 'model', reshapes, compiles, infers (output k = input sum + k)."""
    calls = []
    __version__ = "0.0-fake"

    class Core:
        available_devices = ["CPU", "GPU.0", "NPU"]

        def get_property(self, dev, prop):
            if prop == "FULL_DEVICE_NAME":
                return "fake " + dev
            raise RuntimeError("no such property")

        def set_property(self, p):
            _FakeOV.calls.append(("cache", dict(p)))

        def read_model(self, path):
            m = types.SimpleNamespace(path=path)
            m.inputs = [_Port("x", [1, 3, -1, -1])]
            m.reshape = lambda shapes, m=m: _FakeOV.calls.append(("reshape", dict(shapes)))
            return m

        def compile_model(self, model, device, props):
            _FakeOV.calls.append(("compile", device, dict(props)))
            comp = types.SimpleNamespace(outputs=[_Port("score", [1]), _Port("box", [1])])
            comp.create_infer_request = lambda: _Req(comp)
            return comp


class _Req:
    def __init__(self, comp):
        self.comp, self.last = comp, None

    def infer(self, feed):
        self.last = next(iter(feed.values()))
        _FakeOV.calls.append(("infer", self.last.shape))

    def get_output_tensor(self, k):
        n = self.last.shape[0]
        return types.SimpleNamespace(data=np.full((n, 2) if self.last.shape[0] > 1 else (7, 2), float(k)))


def _adapter(t, ovs):
    fake = _FakeOV("openvino")
    old = sys.modules.get("openvino")
    sys.modules["openvino"] = fake
    try:
        tmp = Path(tempfile.mkdtemp(prefix="qc_faceov_"))
        s = ovs.OVSession("det.onnx", "NPU", tmp / "cache", size=(320, 320))
        shape = s.get_inputs()[0].shape
        t.ok(shape == [1, 3, 320, 320] and not any(isinstance(d, str) for d in shape),
             "an NPU needs a static shape: the model is reshaped once and insightface reads fixed numbers", repr(shape))
        comp = [c for c in fake.calls if c[0] == "compile"]
        t.ok(comp and comp[0][1] == "NPU" and comp[0][2]["PERFORMANCE_HINT"] == "LATENCY"
             and comp[0][2]["CACHE_DIR"].replace("\\", "/").endswith("cache/NPU/1x3x320x320"),
             "compiled for the chosen device with the latency hint and a kernel cache folder of its own per device and shape", repr(comp))
        out = s.run(["box", "score"], {"images": np.zeros((1, 3, 320, 320), np.float32)})
        t.ok([float(o[0, 0]) for o in out] == [1.0, 0.0] and out[0].shape == (7, 2),
             "outputs come back in the order asked by name, and a detector's many rows are not cut to the batch", repr([o.shape for o in out]))
        for bad, label in ((np.zeros((0, 3, 320, 320), np.float32), "an empty batch"), (np.zeros((1, 3, 640, 640), np.float32), "another size")):
            try:
                s.run(None, {"x": bad})
                t.ok(False, label + " must be refused, not run", "")
            except ValueError:
                t.ok(True, label + " is refused", "")
        try:
            s.run(["nope"], {"x": np.zeros((1, 3, 320, 320), np.float32)})
            t.ok(False, "an unknown output name must fail, never map to another tensor", "")
        except KeyError:
            t.ok(True, "an unknown output name fails (no silent wrong tensor)", "")
        try:
            ovs.OVSession("det.onnx", "NPU", None)
            t.ok(False, "a dynamic input without a size must be refused", "")
        except ValueError:
            t.ok(True, "a dynamic input without a size is refused (kernels need one shape)", "")
        r = ovs.OVSession("rec.onnx", "NPU", None, size=(112, 112))
        fake.calls.clear()
        out = r.run(None, {"data": np.zeros((3, 3, 112, 112), np.float32)})
        t.ok(out[0].shape[0] == 3 and [c[1] for c in fake.calls if c[0] == "infer"] == [(1, 3, 112, 112)] * 3,
             "a batch of 3 on a static batch-1 model runs as 3 slices and comes back as 3 rows", repr(fake.calls))
        t.ok(s.get_providers() == ["OpenVINO:NPU"] and s.set_providers(["CPUExecutionProvider"]) is None,
             "set_providers (insightface calls it for ctx_id < 0) leaves the OpenVINO device alone", repr(s.get_providers()))
        shutil.rmtree(tmp, ignore_errors=True)
    finally:
        if old is None:
            sys.modules.pop("openvino", None)
        else:
            sys.modules["openvino"] = old


class _Model:
    def __init__(self, f):
        self.model_file, self.session, self.input_size = f, "ORT-" + f, (112, 112)


def _apply(t, ovs):
    fake = _FakeOV("openvino")
    old_ov, old_state, old_force = sys.modules.get("openvino"), ovs.STATE, os.environ.pop("FACE_OV_FORCE", None)
    tmp = Path(tempfile.mkdtemp(prefix="qc_faceov_"))
    ovs.STATE, ovs.LOG = tmp / "v.json", tmp / "log"
    sys.modules["openvino"] = fake
    app = types.SimpleNamespace(det_model=_Model("det.onnx"), models={"recognition": _Model("rec.onnx")})
    try:
        t.ok(ovs.apply(app) == {} and app.det_model.session == "ORT-det.onnx",
             "no verdict saved: the friend's sessions stay exactly as they are", repr(app.det_model.session))
        key = ovs.hardware_key(320)
        ovs.STATE.write_text(json.dumps({"key": key, "use": {"det": "GPU.0", "rec": "NPU"}}), encoding="utf-8")
        got = ovs.apply(app)
        t.ok(got == {"det": "GPU.0", "rec": "NPU"} and app.det_model.session.device == "GPU.0"
             and app.models["recognition"].session.device == "NPU", "a verdict for this hardware: det on the iGPU, embedding on the NPU", repr(got))
        app = types.SimpleNamespace(det_model=_Model("det.onnx"), models={"recognition": _Model("rec.onnx")})
        ovs.STATE.write_text(json.dumps({"key": dict(key, detSize=640), "use": {"det": "GPU.0", "rec": "NPU"}}), encoding="utf-8")
        t.ok(ovs.apply(app) == {} and app.det_model.session == "ORT-det.onnx",
             "a verdict made for another detection size / driver / chip is not used (measure again)", "")
        ovs.STATE.write_text(json.dumps({"key": key, "use": {"det": "GPU.0", "rec": "NPU"}}), encoding="utf-8")
        orig = ovs.OVSession
        ovs.OVSession = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("driver gone"))
        try:
            t.ok(ovs.apply(app) == {} and app.det_model.session == "ORT-det.onnx" and app.models["recognition"].session == "ORT-rec.onnx",
                 "OpenVINO fails while building: nothing is swapped, the friend's start goes on", "")
        finally:
            ovs.OVSession = orig
    finally:
        ovs.STATE = old_state
        if old_force is not None:
            os.environ["FACE_OV_FORCE"] = old_force
        if old_ov is None:
            sys.modules.pop("openvino", None)
        else:
            sys.modules["openvino"] = old_ov
        shutil.rmtree(tmp, ignore_errors=True)

def _autotest_pick(t):
    """NUC 155H 2026-12-03: ranking by freed chip alone put detection on the NPU (8x slower)."""
    import face_ov_autotest as auto
    got = auto.pick([(0, 33.0, "npu"), (2, 10.0, "igpu_npu"), (4, 12.0, "igpu")], 0.1)
    tie = auto.pick([(0, 10.5, "npu"), (2, 10.0, "igpu_npu")], 0.1)
    t.ok(got[2] == "igpu_npu" and tie[2] == "npu",
         "the fastest device pair wins; within 10 % the one that frees the most", "%s %s" % (got, tie))
    t.ok(auto.STEPS == ["detection", "recognition"], "timed on the steps the friend's engine runs", "")

