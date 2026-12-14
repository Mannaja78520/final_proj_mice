#!/usr/bin/env python3
"""Auto-install OpenVINO into Face_Regonize and benchmark Intel NPU / iGPU vs baseline.

    python tools/face_ov_autotest.py                 # measure once per PC, save .local/face/face_openvino.json
    python tools/face_ov_autotest.py --force         # re-measure even if a verdict already exists
    python tools/face_ov_autotest.py --friend DIR    # explicit Face_Regonize folder

Works on a brand-new PC even when Face_Regonize's database has 0 registered people
(uses insightface's bundled multi-face test photo 't1' in 4 camera-like variants).
If a candidate (NPU / GPU.0) matches baseline accuracy (cosine >= 0.98, faces within
tolerance) and is at least as fast as baseline, writes .local/face/face_openvino.json
so partner_launch passes MICE_FACE_OV; Reconize uses it only if its engine has the OpenVINO hook. Otherwise
saves use=null so Reconize stays on its default CPU/CUDA path.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPENVINO_PIN = "openvino==2026.5.0"


class FaceOvAutoTest:
    """Installs OpenVINO into Face_Regonize's venv and picks the fastest accurate device."""

    def __init__(self, root=ROOT, friend=None, force=False):
        self.root = Path(root)
        self.friend = Path(friend) if friend else self._find_friend()
        self.force = force
        self.state_file = self.root / ".local" / "face" / "face_openvino.json"
        self.friend_py = self.friend / "backend" / ".venv" / "Scripts" / "python.exe"
        if not self.friend_py.is_file():
            alt = self.friend / "backend" / ".venv" / "bin" / "python"
            if alt.is_file():
                self.friend_py = alt

    def _find_friend(self):
        env = os.environ.get("FACE_REGONIZE")
        if env:
            return Path(env)
        for p in self.root.parents:
            if (p / "Face_Regonize").is_dir():
                return p / "Face_Regonize"
        return self.root.parent / "Face_Regonize"

    def ensure_openvino(self):
        """Make sure openvino is importable inside Face_Regonize's own venv."""
        if not self.friend_py.is_file():
            return False, "Face_Regonize venv not found"
        chk = subprocess.run([str(self.friend_py), "-c", "import openvino; print(openvino.__version__)"],
                             capture_output=True, text=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if chk.returncode == 0:
            return True, chk.stdout.strip()
        print("Installing %s into Face_Regonize venv..." % OPENVINO_PIN, flush=True)
        ins = subprocess.run(
            [str(self.friend_py), "-m", "pip", "install", "--disable-pip-version-check", "--quiet", OPENVINO_PIN],
            capture_output=True, text=True, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if ins.returncode != 0:
            return False, (ins.stderr or ins.stdout).strip().splitlines()[-1] if (ins.stderr or ins.stdout) else "pip failed"
        return True, OPENVINO_PIN

    def run(self):
        if not self.friend_py.is_file():
            print("Face OpenVINO test skipped: Face_Regonize venv not found.", flush=True)
            return 0
        if not self.force and self.state_file.is_file():
            try:
                cur = json.loads(self.state_file.read_text(encoding="utf-8"))
                if cur.get("measuredAt"):
                    print("Face OpenVINO verdict already saved: %s" % cur.get("reason", ""), flush=True)
                    return 0
            except (OSError, ValueError):
                pass
        ok, detail = self.ensure_openvino()
        if not ok:
            print("Face OpenVINO test skipped (%s)." % detail, flush=True)
            return 0
        # Run the actual inference benchmark inside Face_Regonize's Python (which has insightface + openvino).
        script = str(Path(__file__).resolve())
        cmd = [str(self.friend_py), script, "--worker", "--root", str(self.root), "--friend", str(self.friend)]
        res = subprocess.run(cmd, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return res.returncode


def _variants(img):
    import cv2
    import numpy as np

    rng = np.random.default_rng(7)
    h, w = img.shape[:2]
    s = 640.0 / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)))
    _, buf = cv2.imencode(".jpg", cv2.resize(img, None, fx=0.5, fy=0.5), [cv2.IMWRITE_JPEG_QUALITY, 35])
    low = cv2.resize(cv2.imdecode(buf, 1), (img.shape[1], img.shape[0]))
    dark = np.clip(img.astype(np.float32) * 0.5 + rng.normal(0, 6, img.shape), 0, 255).astype(np.uint8)
    return [img, low, dark, cv2.GaussianBlur(img, (0, 0), 3)]


def _pair_cosine(base_faces, cand_faces):
    import numpy as np

    if not base_faces or not cand_faces:
        return []
    sims = []
    for bf in base_faces:
        bc = (bf.bbox[:2] + bf.bbox[2:]) * 0.5
        best = min(cand_faces, key=lambda cf: float(np.linalg.norm(((cf.bbox[:2] + cf.bbox[2:]) * 0.5) - bc)))
        bn = bf.normed_embedding
        cn = best.normed_embedding
        if bn is not None and cn is not None:
            sims.append(float(np.dot(bn, cn)))
    return sims


def _measure(app, frames, runs=3):
    # Warm up once (compiles NPU/iGPU kernels), then time `runs` passes.
    app.get(frames[0])
    times, outputs = [], []
    for r in range(runs):
        pass_out = []
        for f in frames:
            t0 = time.perf_counter()
            faces = app.get(f)
            times.append((time.perf_counter() - t0) * 1000.0)
            if r == 0:
                pass_out.append(faces)
        if r == 0:
            outputs = pass_out
    times.sort()
    p50 = times[len(times) // 2]
    p95 = times[min(len(times) - 1, int(len(times) * 0.95))]
    total_faces = sum(len(x) for x in outputs)
    return {"p50": round(p50, 1), "p95": round(p95, 1), "faces": total_faces, "outputs": outputs}


STEPS = ["detection", "recognition"]      # what the friend's engine runs, nothing more


def pick(passing, tie):
    """passing = (free rank, p50 ms, ...). Fastest wins; within `tie` of it the one freeing most.

    Rank alone chose the NPU for detection on the 155H, where the iGPU is 8x faster at it."""
    best = min(p[1] for p in passing)
    return min((p for p in passing if p[1] <= best * (1.0 + tie)), key=lambda p: (p[0], p[1]))


def _worker(root, friend):
    import numpy as np
    import onnxruntime as ort
    import openvino as ov
    from insightface.app import FaceAnalysis
    from insightface.data import get_image

    sys.path.insert(0, str(root / "apps" / "faces"))
    sys.path.insert(0, str(root / "tools"))
    import ov_session

    cfg = ov_session.load_config()
    tol = cfg.get("tolerance", {})
    cos_min = float(tol.get("cosineMean", 0.98))
    free_order = cfg.get("freeOrder", ["NPU", "GPU.0", "CUDA", "CPU"])

    devs = list(ov.Core().available_devices)
    has_npu = "NPU" in devs
    igpu = next((d for d in devs if d.startswith("GPU")), "")
    has_cuda = "CUDAExecutionProvider" in ort.get_available_providers()
    if not has_npu and not igpu:
        verdict = {
            "key": ov_session.hardware_key(320), "use": None,
            "reason": "no Intel NPU or iGPU in OpenVINO (%s): keeping default path" % ", ".join(devs),
            "devices": devs, "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        ov_session.STATE.parent.mkdir(parents=True, exist_ok=True)
        ov_session.STATE.write_text(json.dumps(verdict, indent=1), encoding="utf-8")
        print(verdict["reason"], flush=True)
        return 0

    frames = _variants(get_image("t1"))
    bar_name = "ort_cuda" if has_cuda else "ort_cpu"
    bar_prov = ["CUDAExecutionProvider", "CPUExecutionProvider"] if has_cuda else ["CPUExecutionProvider"]
    bar_app = FaceAnalysis(name="buffalo_l", providers=bar_prov, allowed_modules=STEPS)
    bar_app.prepare(ctx_id=0 if has_cuda else -1, det_size=(320, 320))
    bar = _measure(bar_app, frames)

    # Candidate pairs in preference order
    cands = []
    if has_npu:
        cands.append(("npu", "NPU", "NPU"))
    if igpu and has_npu:
        cands.append(("igpu_npu", igpu, "NPU"))
    if igpu:
        cands.append(("igpu", igpu, igpu))

    tried = {bar_name: {"p50": bar["p50"], "p95": bar["p95"], "faces": bar["faces"], "ok": True}}
    passing = []
    for name, det_dev, rec_dev in cands:
        prev_force = os.environ.get("FACE_OV_FORCE")
        try:
            app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=STEPS)
            app.prepare(ctx_id=-1, det_size=(320, 320))
            os.environ["FACE_OV_FORCE"] = "det=%s,rec=%s" % (det_dev, rec_dev)
            if not ov_session.apply(app, det_size=(320, 320)):
                tried[name] = {"det": det_dev, "rec": rec_dev, "ok": False, "why": "apply returned empty"}
                continue
            m = _measure(app, frames)
            sims = []
            for bf, cf in zip(bar["outputs"], m["outputs"]):
                sims.extend(_pair_cosine(bf, cf))
            cos_mean = float(np.mean(sims)) if sims else 0.0
            lost_pct = ((bar["faces"] - m["faces"]) / max(1, bar["faces"])) * 100.0
            acc_ok = cos_mean >= cos_min and lost_pct <= float(tol.get("facesLostPer100", 1))
            speed_ok = m["p50"] <= bar["p50"] * (1.0 + float(cfg.get("p95Slack", 0.0)))
            ok = acc_ok and speed_ok
            why = "ok" if ok else ("accuracy (cos=%.4f, lost=%.1f%%)" % (cos_mean, lost_pct) if not acc_ok else "slower (%.1fms vs %.1fms)" % (m["p50"], bar["p50"]))
            tried[name] = {"det": det_dev, "rec": rec_dev, "p50": m["p50"], "p95": m["p95"], "faces": m["faces"], "cosine": round(cos_mean, 4), "ok": ok, "why": why}
            if ok:
                rank = (free_order.index(det_dev) if det_dev in free_order else 99) + (free_order.index(rec_dev) if rec_dev in free_order else 99)
                passing.append((rank, m["p50"], name, det_dev, rec_dev))
        except Exception as e:  # noqa: BLE001
            tried[name] = {"det": det_dev, "rec": rec_dev, "ok": False, "why": str(e)[:120]}
        finally:
            if prev_force is None:
                os.environ.pop("FACE_OV_FORCE", None)
            else:
                os.environ["FACE_OV_FORCE"] = prev_force

    if passing:
        _, p50, name, det_dev, rec_dev = pick(passing, float(cfg.get("stageTie", 0.1)))
        use = {"det": det_dev, "rec": rec_dev}
        reason = "OpenVINO %s (det=%s, rec=%s) passed: %.1f ms vs %s %.1f ms" % (name, det_dev, rec_dev, p50, bar_name, bar["p50"])
    else:
        use = None
        reason = "no OpenVINO device beat %s (%.1f ms) within accuracy tolerance: keeping default path" % (bar_name, bar["p50"])

    verdict = {
        "key": ov_session.hardware_key(320), "use": use, "reason": reason,
        "detSize": 320, "devices": devs, "bar": {"engine": bar_name, "p50": bar["p50"], "p95": bar["p95"]},
        "tried": tried, "measuredAt": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    ov_session.STATE.parent.mkdir(parents=True, exist_ok=True)
    ov_session.STATE.write_text(json.dumps(verdict, indent=1), encoding="utf-8")
    ov_session.log("autotest verdict: " + reason)
    print(reason, flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="re-measure even if a verdict exists")
    ap.add_argument("--friend", default="", help="Face_Regonize folder")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.worker:
        return _worker(Path(a.root), Path(a.friend))
    return FaceOvAutoTest(root=a.root, friend=a.friend or None, force=a.force).run()


if __name__ == "__main__":
    sys.exit(main())
