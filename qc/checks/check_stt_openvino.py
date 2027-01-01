"""Thai hearing moves to an Intel built-in GPU only where that PC measured it as accurate.

NUC test 2026-12-01/02 (docs/experiments/experiment-records.md "Whisper on OpenVINO"):
with no NVIDIA card the Voice heard Thai with faster-whisper int8 on the CPU (~8 s per
clip on a 155H). The same model through OpenVINO on the laptop's 4 Xe iGPU: 2.99 s,
similarity 0.754 vs 0.741 (fp16, beam 5); the NPU (beam 1 only) fell below at 0.653.
So: tools/stt_ov_bench.py measures each PC once against the CPU path exactly as the
Voice runs it (listener._transcribe), a candidate wins only when as accurate on BOTH
counts and faster, and apps/voice/resources.py uses it only with that saved verdict for
exactly this PC. Any OpenVINO failure while hearing reloads the CPU model.
Asserts on what reached the (fake) OpenVINO pipeline, Popen and the model loader.
Tested against fakes; the real numbers come from the PC run.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import qc as F

AREA = "voice"
TITLE = "Thai hearing on a built-in GPU only where this PC measured it as accurate"
SLOW = False

DEVS = ("2026.5.0", [("CPU", "Intel Core Ultra 7 155H"), ("GPU.0", "Intel(R) Arc(TM) Graphics"),
                     ("NPU", "Intel(R) AI Boost")])
MID = "Thaweewat/whisper-th-medium-ct2"


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "voice"))
    sys.path.insert(0, str(F.CODE / "tools"))
    import ov_whisper as ovw
    import stt_ov_bench as bench
    tmp = Path(tempfile.mkdtemp(prefix="qc_sttov_"))
    try:
        _decide(t, bench)
        cfg = dict(ovw.load_config(), folder=str(tmp / "stt_ov"))
        _config(t, cfg)
        _choice(t, ovw, cfg, tmp)
        _measure(t, ovw, cfg, tmp)
        _pipeline(t, ovw, cfg)
        _loader(t, ovw)
        _listener(t, bench)
        _no_clips(t, ovw, bench, cfg, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _decide(t, bench):
    bar = {"similarity": 0.741, "exact": 1, "seconds": 7.9}
    gpu5 = {"device": "GPU.0", "beams": 5, "ok": True, "similarity": 0.754, "exact": 1, "seconds": 2.99}
    gpu1 = {"device": "GPU.0", "beams": 1, "ok": True, "similarity": 0.640, "exact": 0, "seconds": 1.81}
    npu1 = {"device": "NPU", "beams": 1, "ok": True, "similarity": 0.653, "exact": 0, "seconds": 1.44}
    got, why = bench.decide(bar, [gpu5, gpu1, npu1])
    t.ok(got == {"device": "GPU.0", "beams": 5} and "0.754" in why and "0.741" in why,
         "laptop numbers: iGPU fp16 beam 5 passes, the faster but worse NPU/beam 1 do not", repr((got, why)))
    got = [bool(bench.decide(bar, [dict(gpu5, seconds=s)])[0]) for s in (7.82, 7.9)]
    t.ok(got == [True, False], "1% faster with equal quality is taken, equal speed is not", repr(got))
    slow = dict(gpu5, seconds=99.0)
    got, _, second = bench.confirm(bar, [gpu5], 0, lambda row: (bar, row))
    t.ok(got and len(second) == 1, "a gain that shows again in the second round is taken", repr(got))
    got, why, second = bench.confirm(bar, [gpu5], 0, lambda row: (bar, slow))
    t.ok(got is None and "did not show again" in why, "a gain of one round only is not taken", why)
    got, _ = bench.decide(bar, [dict(gpu5, seconds=8.5)])
    t.ok(got is None, "as accurate but slower than the CPU path: not used", repr(got))
    got, _ = bench.decide(bar, [dict(gpu5, exact=0, similarity=0.80)])
    t.ok(got is None, "fewer exact clips than the CPU path: not used, even with a higher mean", repr(got))
    got, _ = bench.decide(bar, [dict(gpu5, similarity=0.7409)])
    t.ok(got is None, "a hair below the CPU path's similarity: not used", repr(got))
    got, why = bench.decide(bar, [dict(gpu5, ok=False, error="x"), npu1])
    t.ok(got is None and "no candidate" in why, "nothing passes: the CPU path stays, and says why", why)
    pc = {"similarity": 0.9781, "exact": 4, "seconds": 7.10}
    g5 = dict(gpu5, similarity=0.9837, exact=3, seconds=2.92)
    t.ok(bench.decide(pc, [g5])[0] is None, "no slack: one exact clip fewer blocks it", "")
    got, _ = bench.decide(pc, [g5, dict(gpu1, similarity=0.9737, exact=4, seconds=2.11)], exact_slack=1)
    t.ok(got == {"device": "GPU.0", "beams": 5},
         "PC run: fewer wrong characters, one exact clip of 7 fewer, slack 1: iGPU beam 5", repr(got))
    t.ok(bench.decide(pc, [dict(g5, similarity=0.9737, exact=4)], exact_slack=1)[0] is None,
         "the slack never covers a lower character similarity", "")
    t.ok(bench.decide(pc, [dict(g5, exact=2)], exact_slack=1)[0] is None, "two exact clips fewer: not used", "")
    got, _ = bench.decide(bar, [dict(gpu1, similarity=0.75, exact=1), gpu5])
    t.ok(got == {"device": "GPU.0", "beams": 5}, "two pass: the better text wins over the faster", repr(got))
    s = bench.score(["สวัสดี ครับ", "ห้องน้ำ"], ["สวัสดีครับ", "ห้องนอน"])
    t.ok(s["exact"] == 1 and 0.5 < s["similarity"] < 1, "score ignores spaces, counts exact clips", repr(s))


def _config(t, cfg):
    row = cfg["models"].get(MID) or {}
    t.ok(len(row.get("revision", "")) == 40 and row.get("source") == "biodatlab/whisper-th-medium-combined",
         "the export is pinned to the revision the ct2 model came from (today's main read 0.51-0.59)", repr(row))
    t.ok(cfg["generation"].get("no_repeat_ngram_size") == 4 and cfg.get("weightFormat") == "fp16",
         "fp16 and the anti-loop setting that gave the measured numbers", repr(cfg["generation"]))
    sys.path.insert(0, str(F.CODE / "tools"))
    from resource_hardware import load_profiles

    intel = load_profiles()["intel-nuc"]["pipExtras"]
    t.ok(any(p.startswith("openvino-genai") for p in intel),
         "the installer gives an Intel-only PC the OpenVINO runtime", repr(intel))
    t.ok(not any(p.lower().startswith(("torch", "transformers", "optimum")) for p in intel),
         "the export tools never enter the Voice's own Python (own venv)", repr(intel))


def _choice(t, ovw, cfg, tmp):
    book = ovw.Verdicts(tmp / "verdicts.json")
    probe = lambda: DEVS                                            # noqa: E731
    t.ok(ovw.choice(MID, cfg, book, probe) is None, "not measured yet: CPU path", "")
    k = ovw.key(cfg, MID, *DEVS)
    book.put(MID, {"key": k, "choice": {"device": "GPU.0", "beams": 5}, "why": "x"})
    t.ok(ovw.choice(MID, cfg, book, probe) is None, "measured but the export is gone: CPU path", "")
    out = ovw.folder(cfg, MID)
    out.mkdir(parents=True)
    (out / "openvino_encoder_model.xml").write_text("x", encoding="utf-8")
    t.ok(ovw.choice(MID, cfg, book, probe) == {"device": "GPU.0", "beams": 5},
         "measured on this PC, export on disk: the built-in GPU hears", "")
    newer = (DEVS[0], DEVS[1][:2] + [("NPU", "Intel(R) AI Boost 2")])
    t.ok(ovw.choice(MID, cfg, book, lambda: newer) is None, "a changed device/driver measures again first", "")
    t.ok(ovw.choice(MID, cfg, book, lambda: ("2027.0.0", DEVS[1])) is None, "a new OpenVINO measures again first", "")
    t.ok(not ovw.usable(cfg, "GPU.1", "NVIDIA GeForce RTX 5070 Ti Laptop GPU") and ovw.usable(cfg, "GPU.0", DEVS[1][1][1])
         and ovw.usable(cfg, "NPU", "Intel(R) AI Boost"), "an NVIDIA card listed by OpenVINO is never a candidate", "")
    t.ok(ovw.key(dict(cfg, exactSlack=2), MID, *DEVS) != k, "a changed pass rule measures again", "")
    t.ok(ovw.choice("medium", cfg, book, probe) is None, "a model not in config/stt_openvino.json is never moved", "")
    book.put(MID, {"key": k, "choice": None, "why": "no candidate"})
    t.ok(ovw.choice(MID, cfg, book, probe) is None, "measured and nothing passed: CPU path", "")


def _measure(t, ovw, cfg, tmp):
    book = ovw.Verdicts(tmp / "m.json")
    seen, clock = [], [1000.0]

    def popen(cmd, **kw):
        seen.append((cmd, kw))
    go = lambda probe=lambda: DEVS: ovw.maybe_measure(MID, cfg, book, probe, popen, lambda: clock[0])  # noqa: E731
    with patch.object(ovw, "LOG", tmp / "log.txt"):
        t.ok(go(lambda: (None, [])) != "started" and not seen, "no OpenVINO installed: nothing started", "")
        t.ok(go(lambda: ("2026.5.0", [("CPU", "x")])) != "started" and not seen,
             "OpenVINO but no GPU/NPU: nothing started", "")
        t.ok(go(lambda: ("2026.5.0", [("CPU", "x"), ("GPU.0", "NVIDIA GeForce RTX 4060")])) != "started" and not seen,
             "only an NVIDIA card seen by OpenVINO: nothing started", "")
        t.ok(go() == "started" and len(seen) == 1, "first load on a NUC: the measurement starts", repr(seen))
        cmd, kw = seen[0]
        t.ok(str(cmd[1]).endswith("stt_ov_bench.py") and cmd[2] == MID,
             "it runs tools/stt_ov_bench.py for this model", repr(cmd))
        low = (kw.get("creationflags", 0) & 0x4000) or callable(kw.get("preexec_fn"))
        t.ok(low, "at low priority (the user's apps first)", repr(kw))
        t.ok(go() == "measuring" and len(seen) == 1, "a second load while it runs starts no second copy", "")
        clock[0] += 7 * 3600
        t.ok(go() == "started" and len(seen) == 2, "a measurement that died is tried again after retryHours", "")
        book.put(MID, {"key": ovw.key(cfg, MID, *DEVS), "choice": None, "why": "no candidate"})
        t.ok(go() == "measured already" and len(seen) == 2, "a finished verdict is not measured again", "")


def _pipeline(t, ovw, cfg):
    import numpy as np
    got = {}

    class Gen:
        pass

    class Pipe:
        fail = False

        def get_generation_config(self):
            return Gen()

        def generate(self, audio, gen):
            if self.fail:
                raise ValueError("Cannot set a new bigger shape")
            got.update(gen.__dict__, n=len(audio))
            return SimpleNamespace(texts=[" ห้องน้ำอยู่ไหน "])
    fw = SimpleNamespace(decode_audio=lambda p: np.zeros(16000, dtype=np.float32))
    with patch.dict(sys.modules, {"faster_whisper": fw}):
        m = ovw.OvWhisper(MID, "GPU.0", 5, cfg=cfg, pipeline=Pipe())
        segs, info = m.transcribe("clip.webm", language="th", initial_prompt="ตู้มหัศจรรย์ MICE", beam_size=1)
        t.ok(segs[0].text == "ห้องน้ำอยู่ไหน" and info.language == "th", "text and language come back", repr(segs[0].text))
        t.ok(got.get("num_beams") == 5 and got.get("language") == "<|th|>" and got.get("no_repeat_ngram_size") == 4
             and got.get("return_timestamps") is False and got.get("n") == 16000,
             "the measured settings reach the pipeline (beams from the verdict, not the CPU path's)", repr(got))
        t.ok("initial_prompt" not in got, "the context prompt is not sent (it cost text in the test)", repr(got))
        t.ok(m.batched is False, "the listener does not wrap it in faster-whisper's batch pipeline", "")
        p = Pipe()
        p.fail = True
        try:
            ovw.OvWhisper(MID, "NPU", 1, cfg=cfg, pipeline=p).transcribe("clip.webm", language="th")
            t.ok(False, "a failing OpenVINO run raises", "")
        except RuntimeError as e:
            t.ok("openvino" in str(e), "a failing run says openvino (listener then reloads the CPU model)", str(e))


def _loader(t, ovw):
    from resources import VoiceResources
    loads, measured = [], []

    def factory(mid, **kw):
        loads.append(kw.get("device"))
        return "ct2-" + kw.get("device")

    class Fake:
        def __init__(self, mid, device, beams=5, cfg=None):
            self.device, self.beams = device, beams

    def res(device="cpu"):
        r = VoiceResources.__new__(VoiceResources)
        r.resident, r.policy = {}, None
        r.plan = lambda fresh=False: {"device": device, "deviceIndex": 0, "cpuThreads": 2, "workers": 1,
                                      "ramBudgetMiB": 4096, "gpus": []}
        r.admit = lambda *a: None
        r.verify_gpus = lambda plan, *_: plan
        r._stt_cuda_runtime = lambda: True
        r.place = lambda *a: {"device": "cuda", "why": "fits", "card": None}
        r.vram = lambda: SimpleNamespace(loaded=lambda *a: None, released=lambda *a: None)
        return r
    pick = {"device": "GPU.0", "beams": 5}
    with patch.object(ovw, "choice", lambda mid: pick), patch.object(ovw, "OvWhisper", Fake), \
            patch.object(ovw, "maybe_measure", lambda mid: measured.append(mid)):
        r = res()
        got = r.whisper(MID, factory)
        t.ok(isinstance(got, Fake) and got.device == "GPU.0" and not loads,
             "no NVIDIA, verdict says iGPU: OpenVINO hears, ct2 is not loaded", repr((got, loads)))
        t.ok(r.resident.get("stt:" + MID, {}).get("actualDevice") == "openvino:GPU.0",
             "the status page sees where it runs", repr(r.resident))
        got = r.whisper(MID, factory, force_cpu=True)
        t.ok(got == "ct2-cpu", "after an OpenVINO failure (force_cpu) the CPU model loads", repr(got))
        loads.clear()
        got = res("cuda").whisper(MID, factory)
        t.ok(got == "ct2-cuda" and loads == ["cuda"], "an NVIDIA PC keeps its CUDA path untouched", repr(loads))
    with patch.object(ovw, "choice", lambda mid: None), patch.object(ovw, "maybe_measure", lambda mid: measured.append(mid)):
        got = res().whisper(MID, factory)
        t.ok(got == "ct2-cpu" and measured == [MID], "no verdict yet: CPU now, measurement asked", repr((got, measured)))

    class Broken(Fake):
        def __init__(self, *a, **k):
            raise RuntimeError("GPU plugin missing")
    with patch.object(ovw, "choice", lambda mid: pick), patch.object(ovw, "OvWhisper", Broken), \
            patch.object(ovw, "LOG", Path(tempfile.gettempdir()) / "qc_sttov.log"):
        got = res().whisper(MID, factory)
        t.ok(got == "ct2-cpu", "OpenVINO fails to load: the CPU model loads, nothing breaks", repr(got))


def _listener(t, bench):
    spec = importlib.util.spec_from_file_location("stt_ov_check_svc", F.CODE / "apps/voice/service.py")
    svc = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = svc
    spec.loader.exec_module(svc)
    calls, built, loaded = [], [], []

    class Model:
        def __init__(self, name, batched=True, fail=False):
            self.name, self.fail = name, fail
            if not batched:
                self.batched = False

        def transcribe(self, path, **kw):
            calls.append((self.name, kw))
            if self.fail:
                raise RuntimeError("openvino GPU.0: device lost")
            return [SimpleNamespace(text="ไทย", no_speech_prob=0.1)], SimpleNamespace(language="th")

    class Batch:
        def __init__(self, model):
            built.append(model)
            self.model = model

        def transcribe(self, path, **kw):
            return self.model.transcribe(path, **kw)

    def cpu(mid, **kw):
        loaded.append((mid, kw.get("device")))
        return Model("ct2 cpu")
    fake = SimpleNamespace(BatchedInferencePipeline=Batch, WhisperModel=cpu)
    with patch.dict(sys.modules, {"faster_whisper": fake}):
        b = svc.Brain.__new__(svc.Brain)
        b.cfg = {"stt": {"enabled": True, "model": "small"},
                 "providers": {"local": {"hear": {"byLanguage": {"th": "thai-model"}, "batchSize": 8}}}}
        b._stt, b._stt_loaded_model, b._stt_err = Model("general"), "small", None
        b._stt_own = {"thai-model": Model("openvino", batched=False)}
        b._lock = threading.Lock()
        from resources import VoiceResources
        b._resources = VoiceResources.__new__(VoiceResources)
        b._resources.resident, b._resources.policy = {}, SimpleNamespace(registry=json.loads(
            (F.CODE / "config/resource_policy.json").read_text(encoding="utf-8")))
        b._resources.plan = lambda fresh=False: {"device": "cpu", "deviceIndex": 0, "cpuThreads": 2, "workers": 1,
                                                 "ramBudgetMiB": 4096, "gpus": []}
        b._whisper("clip.wav", "th", b.cfg["stt"])
        t.ok(calls[-1][0] == "openvino" and "batch_size" not in calls[-1][1] and not built,
             "the OpenVINO model is called directly, never wrapped in a batch pipeline", repr(calls[-1]))
        b._stt_own["thai-model"] = Model("openvino", batched=False, fail=True)
        got, why = b._listen_local(b"clip", "th", b.cfg["stt"])
        t.ok(got and got["text"] == "ไทย" and loaded[-1] == ("thai-model", "cpu"),
             "an OpenVINO failure mid-hearing reloads the CPU model and still hears", repr((got, why, loaded)))

        shipped = bench._ShippedListener()
        bar = Model("bar")
        shipped.text(bar, "clip.wav", "th")
        kw = calls[-1][1]
        t.ok(calls[-1][0] == "bar" and "ตู้มหัศจรรย์" in str(kw.get("initial_prompt"))
             and kw.get("beam_size") == int(shipped.cfg.get("stt", {}).get("beam") or 1) and kw.get("vad_filter"),
             "the bar is the CPU path as the Voice runs it (its prompt, beam and VAD)", repr(kw))

def _no_clips(t, ovw, bench, cfg, tmp):
    """NUC 2026-12-03: a broken audio decoder gave 0 clips and the verdict stuck for ever."""
    book = ovw.Verdicts(tmp / "kept.json")
    for row in ({"key": "a", "choice": None, "why": "old"}, {"key": "b", "startedAt": 1}, {"key": "b", "choice": None}):
        book.put(MID, row)
    t.ok([r["why"] for r in book.get(MID).get("earlier", [])] == ["old"],
         "a new measurement keeps the finished one before it", repr(book.get(MID)))
    book = ovw.Verdicts(tmp / "noclips.json")
    keep = ovw.devices, bench.export, bench.clips
    ovw.devices, bench.export, bench.clips = (lambda: DEVS), (lambda m, c: True), (lambda c: [])
    try:
        bench.measure(MID, cfg, book)
    finally:
        ovw.devices, bench.export, bench.clips = keep
    row = book.get(MID) or {}
    t.ok("choice" not in row and row.get("startedAt"),
         "too few test clips is not a final verdict: measured again later", repr(row))
