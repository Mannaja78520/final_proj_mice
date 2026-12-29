"""Speech-in reaches the helper honestly, and the recogniser is told right.

A20-7: local STT, never Thai-only - the language comes from the request hint,
else the store's stt.language, else it is DETECTED; bias words ride along per
language; adding a language is one entry in config/voice.json and no code.

This PC has no faster_whisper, so the heavy half is faked IN PROCESS while
everything around it runs for real:

  1. the route is GATED like every command that may move a rig;
  2. helper off / stt switched off -> plain words naming the switch;
  3. audio bytes travel the hub->helper hop untouched (JSON decoding them
     would destroy them - that was the trap);
  4. the recogniser call itself: hint beats store, store beats detect,
     detect passes NO prompt (it cannot know the language yet),
     condition_on_previous_text=False always, bias from the store,
     and the temp audio file does not leak.
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import qc as F

AREA = "tools"
TITLE = "speech-in is gated, honest about being off, and tells the recogniser right"

PORT = F._free_port()


def boot_helper(cfg, tmp):
    log = open(tmp / "svc.log", "wb")
    proc = subprocess.Popen(
        [sys.executable, str(F.CODE / "apps" / "voice" / "service.py"),
         "--config", str(cfg), "--port", str(PORT)],
        stdout=log, stderr=subprocess.STDOUT,
        env=dict(os.environ, PYTHONUNBUFFERED="1"), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    # 15 s was not enough in a busy full run (2026-12-25): wait longer, stop at once if it died.
    deadline = time.time() + 120
    while time.time() < deadline and proc.poll() is None:
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/health" % PORT, timeout=2) as r:
                if json.loads(r.read()).get("ok"):
                    return proc
        except Exception:                           # noqa: BLE001
            time.sleep(0.3)
    proc.terminate()
    return None


def post_bytes(base, path, data, cookie=None):
    req = urllib.request.Request(base + path, data=data, method="POST")
    if cookie:
        req.add_header("Cookie", cookie)
    req.add_header("Content-Type", "audio/webm")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def load_service_module():
    spec = importlib.util.spec_from_file_location(
        "mice_voice_service", F.CODE / "apps" / "voice" / "service.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeSeg:
    def __init__(self, text):
        self.text = text


class FakeInfo:
    language = "xx"


class FakeSTT:
    def __init__(self, texts=("hello ", "there")):
        self.texts = texts
        self.paths, self.kwargs = [], []

    def transcribe(self, path, **kw):
        self.paths.append(path)
        self.kwargs.append(kw)
        return iter([FakeSeg(t) for t in self.texts]), FakeInfo()


def run(t):
    # a fresh install pulled PyAV 19 and no speech was ever heard: the cap must stay until faster-whisper is fixed
    reqs = (F.CODE / "requirements.txt").read_text(encoding="utf-8")
    t.ok(any(line.split("#")[0].strip() == "av>=11,<19" for line in reqs.splitlines()),
         "requirements keep PyAV below 19 (faster-whisper cannot read audio with 19)", "")
    # ---- the store under test: two languages as DATA -------------------
    tmp = Path(tempfile.mkdtemp(prefix="mice_stt_qc_"))
    cfg = tmp / "voice.json"
    cfg.write_text(json.dumps({
        "service": "http://127.0.0.1:%d" % PORT,
        "faqThreshold": 0.75,
        "stt": {"enabled": False, "model": "small", "language": "",
                "languages": {
                    "th": {"bias": "ห้องน้ำ หุ่นยนต์"},
                    "en": {"bias": "toilet robot"}}},
        "llm": {"enabled": False}, "tts": {"enabled": False},
        # No language's own model here: one would download for real (4c tests it).
        "providers": {"local": {"hear": {"byLanguage": {}, "batchSize": 1, "contextByLanguage": {}, "decodeByLanguage": {"th": {}}}}},
    }, ensure_ascii=False), encoding="utf-8")
    os.environ["MICE_VOICE_CONFIG"] = str(cfg)

    base, _main = F.start_hub()
    cookie = F.login(base)

    # ---- 1: the gate ---------------------------------------------------
    st, got = post_bytes(base, "/api/voice/transcribe", b"riff")
    t.eq(st, 401, "listening without logging in is refused")
    t.ok(got.get("need_login"), "...with the login request", json.dumps(got)[:100])

    # ---- 2+3: through the hub, the switch-off is what comes back -------
    proc = boot_helper(cfg, tmp)
    try:
        if not t.ok(proc is not None, "the real helper came up"):
            return
        st, got = post_bytes(base, "/api/voice/transcribe",
                             b"RIFFnot really audio", cookie)
        t.ok(not got.get("ok") and "off in config/voice.json" in got.get("error", ""),
             "stt switched off says so in plain words",
             json.dumps(got, ensure_ascii=False)[:150])
        st, got = post_bytes(base, "/api/voice/transcribe", b"", cookie)
        t.eq(st, 400, "an empty recording is refused before any model runs")

        st, body = F.get(base + "/api/voice/health")
        parts = (json.loads(body) or {}).get("parts", {})
        t.ok("stt" in parts, "health reports the speech half too",
             body[:150])
    finally:
        os.environ.pop("MICE_VOICE_CONFIG", None)
        if proc:
            proc.terminate()

    # ---- 4: what the recogniser is actually told (in process) ----------
    # The fake below STANDS IN for a loaded model, so this store copy says
    # enabled - A20-12 made the switch outrank whatever is cached, and an
    # off store must refuse before any model, real or fake, is asked.
    cfg_on = tmp / "voice_on.json"
    on = json.loads(cfg.read_text(encoding="utf-8"))
    on["stt"]["enabled"] = True
    cfg_on.write_text(json.dumps(on, ensure_ascii=False), encoding="utf-8")
    svc = load_service_module()
    brain = svc.Brain(cfg_on, tmp / "qa.json")
    fake = FakeSTT()
    brain._stt = fake

    got, err = brain.listen(b"RIFFdata", hint="th")
    t.ok(err is None and got["text"] == "hello there",
         "segments join into one transcript", repr((got, err)))
    k = fake.kwargs[-1]
    t.ok(k.get("condition_on_previous_text") is False,
         "each utterance stands alone (condition_on_previous_text=False)")
    t.eq(k.get("language"), "th", "the request hint wins")
    # Thai has no spaces: the anti-repeat settings took the PC's Thai test
    # from 2.3% to 28% letters wrong (8 clips, 2026-10-19).
    t.ok("repetition_penalty" not in k and "no_repeat_ngram_size" not in k,
         "Thai is decoded without the anti-repeat settings", repr(k))
    t.eq(k.get("initial_prompt"), "ห้องน้ำ หุ่นยนต์",
         "...and gets that language's bias words from the store")

    brain.listen(b"x")                       # no hint, store language empty
    t.ok(fake.kwargs[-1].get("language") is None,
         "store language empty means DETECT, not a hardcoded default")
    t.ok(fake.kwargs[-1].get("initial_prompt") is None,
         "detecting passes no bias prompt - it cannot know the language yet")
    t.ok(all(not os.path.exists(p) for p in fake.paths),
         "the temp audio files are cleaned up")

    # ---- 4b: the unsure-detection fallback is DATA (A26-80) -------------
    # An un-gated edit on 2026-09-18 hardcoded th, the language list and 0.75
    # in listen() twice. Now it lives in stt.fallback: with it, an unsure
    # detection (FakeInfo says "xx") gets a second pass in that language;
    # without it, detection stays detection.
    fb = json.loads(cfg_on.read_text(encoding="utf-8"))
    fb["stt"]["fallback"] = {"language": "en", "when_not_in": ["th", "en"],
                             "min_probability": 0.5}
    cfg_fb = tmp / "voice_fb.json"
    cfg_fb.write_text(json.dumps(fb, ensure_ascii=False), encoding="utf-8")
    brain_fb = svc.Brain(cfg_fb, tmp / "qa.json")
    fake_fb = FakeSTT()
    brain_fb._stt = fake_fb
    brain_fb.listen(b"x")
    t.ok(len(fake_fb.kwargs) == 2 and fake_fb.kwargs[-1].get("language") == "en"
         and fake_fb.kwargs[-1].get("initial_prompt") == "toilet robot",
         "an unsure detection is retried in the store's fallback language",
         repr([k.get("language") for k in fake_fb.kwargs]))
    # A45-1: an event's own main language wins (user 2026-10-19: global events)
    brain_fb.cfg["scenarios"] = [{"name": "Expo", "prompt": "x", "language": "ja"}]
    brain_fb.cfg["scenario"] = "Expo"
    brain_fb.listen(b"x")
    t.contains(brain_fb.stt_status(), "last heard by small", "the fallback pass reports the general model")
    t.ok(fake_fb.kwargs[-1].get("language") == "ja",
         "...in the scenario's own main language when it has one",
         repr([k.get("language") for k in fake_fb.kwargs]))
    # ---- 4c: a language with its own trained model (A45-1) --------------
    # Thai through whisper "small" got 28% of the letters wrong with room
    # noise, the Thai-trained model 2.3% (2026-10-19). It hears Thai only,
    # so the general model's quick look picks it, and only for Thai.
    class Looker(FakeSTT):
        said = ("th", 0.9, [])

        def detect_language(self, audio):
            return self.said
    gen, thai = Looker(texts=("general",)), FakeSTT(texts=("ไทย",))
    brain_fb.cfg["providers"] = {"local": {"hear": {"byLanguage": {"th": "thai-model"}, "batchSize": 1, "contextByLanguage": {}, "decodeByLanguage": {"th": {}}}}}
    brain_fb.cfg["scenario"] = ""
    brain_fb._stt, brain_fb._stt_own = gen, {"thai-model": thai}
    svc_decode = sys.modules["faster_whisper"] if "faster_whisper" in sys.modules else None
    sys.modules["faster_whisper"] = SimpleNamespace(decode_audio=lambda p: b"")
    try:
        got_th, _ = brain_fb.listen(b"x")
        t.contains(brain_fb.stt_status(), "thai-model for th loaded", "health names the loaded Thai model")
        t.contains(brain_fb.stt_status(), "last heard by thai-model", "health names the model that heard Thai")
        Looker.said = ("en", 0.95, [])
        got_en, _ = brain_fb.listen(b"x")
        t.ok("last heard by thai-model" not in brain_fb.stt_status(),
             "an English clip updates the last hearing model")
        got_hint, _ = brain_fb.listen(b"x", hint="th")
    finally:
        if svc_decode is None:
            sys.modules.pop("faster_whisper", None)
        else:
            sys.modules["faster_whisper"] = svc_decode
    t.ok(got_th and got_th["text"] == "ไทย" and thai.kwargs[0].get("language") == "th",
         "Thai, by a quick look, goes to the Thai-trained model", repr((got_th, thai.kwargs[:1])))
    t.ok(got_en and got_en["text"] == "general",
         "...and English stays with the general model", repr(got_en))
    t.ok(gen.kwargs[-1].get("no_repeat_ngram_size") == 3
         and "no_repeat_ngram_size" not in thai.kwargs[0],
         "...keeping its anti-repeat settings, which Thai does not get",
         repr((gen.kwargs[-1], thai.kwargs[0])))
    t.ok("thai-model for th" in brain_fb.stt_status() and "last heard by thai-model" in brain_fb.stt_status(),
         "the status names the Thai model and that it heard last", brain_fb.stt_status())
    t.ok(got_hint and got_hint["text"] == "ไทย" and len(thai.kwargs) == 2,
         "Thai asked for by the page goes there too", repr(got_hint))
    t.ok(len(fake.kwargs) == 2,
         "with no fallback in the store there is no second pass",
         "calls: %d" % len(fake.kwargs))

    # A transient download error must disappear after a successful preload.
    brain_fb._stt_own = {}
    brain_fb._stt = gen
    brain_fb._stt_loaded_model = "small"
    brain_fb._cfg_mtime = brain_fb.cfg_path.stat().st_mtime_ns
    def fail_model(mid, unload=None):
        raise OSError("temporary download failure")
    brain_fb._whisper_model = fail_model
    brain_fb.preload()
    brain_fb._preload_thread.join(5)
    t.contains(brain_fb.stt_status(), "temporary download failure", "preload reports a model failure")
    brain_fb._whisper_model = lambda mid, unload=None: thai
    brain_fb.preload()
    brain_fb._preload_thread.join(5)
    t.ok("could not load" not in brain_fb.stt_status() and brain_fb._stt_own.get("thai-model") is thai,
         "a successful preload retry clears that model's failure", brain_fb.stt_status())

    class ChangingErrors(dict):
        def items(self):
            for item in super().items():
                yield item
                self["other-model"] = "failed while status was read"
    brain_fb._stt_own_err = ChangingErrors({"unloaded-model": "download failed"})
    t.contains(brain_fb.stt_status(), "download failed", "health snapshots errors while preload updates them")
    brain_fb._stt_own_err = {}

    fake2 = FakeSTT(texts=("", ""))
    brain._stt = fake2
    got, _err = brain.listen(b"x", hint="en")
    t.ok(got is not None and got["text"] == "",
         "an empty transcript comes back as data, not an exception")

    # ---- 5: the handler turns that into visitor words ------------------
    def handler_call(body, result):
        h = SimpleNamespace(brain=brain, path="/transcribe",
                            headers={"Content-Length": str(len(body))},
                            rfile=io.BytesIO(body))
        h._json = lambda obj, code=200: result.append((obj, code))
        svc.VoiceHandler.do_transcribe(h)
        return result[-1]

    out = []
    obj, code = handler_call(b"", out)
    t.ok("no sound arrived" in obj.get("error", ""),
         "empty body names what to do, before touching the model")
    obj, _code = handler_call(b"riff", out)
    t.ok(not obj.get("ok") and "say it again" in obj.get("error", ""),
         "a wordless recording asks the visitor to try again",
         json.dumps(obj, ensure_ascii=False)[:120])
