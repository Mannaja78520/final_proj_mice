"""An answer's sound is being made before the page asks for it, and is made once.

Before 2026-12-01 the Voice helper made an answer's sound only when the page
asked (/say), after the page had the answer (/ask), had drawn it and had sent
the next request through the hub: that round trip came first, then the whole
speech request (0.3-1.1 s from Microsoft's voice, measured in the cloud
2026-12-01). Now /ask starts the same sound in the background as it answers
(tts.preSpeak), with the same voice and cache key; /say then finds it ready,
or waits for that one rather than asking the service a second time.

Driven through the real HTTP handler and the real speak chain, with only the
speech service faked (slow on purpose).
"""
import importlib.util
import json
import shutil
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "an answer's sound starts with the answer, and is made once"
SLOW = False

MAKE_S = 0.6
FAQS = [{"questions": ["ห้องน้ำอยู่ไหน", "where is the toilet"],
         "answer": "ห้องน้ำอยู่ชั้นหนึ่งครับ"},
        {"questions": ["เพลงประจำงาน"], "answer": "นี่คือเพลงครับ", "audio": "song.mp3"}]


def _service():
    spec = importlib.util.spec_from_file_location(
        "mice_voice_service_prespeak", F.CODE / "apps" / "voice" / "service.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _post(port, path, body):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path),
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read()
        kind = r.headers.get("Content-Type", "")
    return data, kind, time.perf_counter() - t0


def run(t):
    svc = _service()
    tmp = Path(tempfile.mkdtemp(prefix="qc_prespeak_"))
    try:
        cfg = json.loads((F.CODE / "config" / "voice.json").read_text(encoding="utf-8"))
        cfg.update({"faqAskAgain": 0, "presence": {"on": False}, "face": {"on": False},
                    "stt": {"enabled": False}})
        cfg["tts"]["preSpeak"] = True
        cfg["tts"]["voices"]["th"] = "th-TH-PremwadeeNeural"   # this check fakes the online voice
        (tmp / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        (tmp / "qa.json").write_text(json.dumps({"faqs": FAQS}, ensure_ascii=False), encoding="utf-8")
        brain = svc.Brain(str(tmp / "voice.json"), str(tmp / "qa.json"))
        brain.cache_dir = tmp / "tts"
        made = []

        def fake_edge(voice, text, rate, pitch, _tried=()):
            made.append((voice, text))
            time.sleep(MAKE_S)
            return b"ID3" + bytes(range(256)) * 40, None
        brain._edge_speak = fake_edge
        svc.VoiceHandler.brain = brain
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), svc.VoiceHandler)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            a, _, _ = _post(port, "/ask", {"text": "ห้องน้ำอยู่ไหน"})
            a = json.loads(a)
            t.ok(a.get("ok") and a.get("source") == "faq", "the saved answer is found", json.dumps(a, ensure_ascii=False))
            time.sleep(0.3)                            # the page draws, then asks to speak
            snd, kind, took = _post(port, "/say", {"text": a["answer"], "lang": a.get("lang", "")})
            t.ok(len(snd) > 1000 and "json" not in kind, "the answer is spoken", "type %s, %d bytes" % (kind, len(snd)))
            t.ok(took < MAKE_S - 0.15,
                 "/say waits only for what is left of the sound started with the answer",
                 "took %.0f ms, making it takes %.0f ms" % (took * 1000, MAKE_S * 1000))
            t.ok(len(made) == 1, "the speech service was asked once, not twice", "asked %d times" % len(made))

            made.clear()
            _post(port, "/ask", {"text": "เพลงประจำงาน"})
            time.sleep(0.2)
            t.ok(not made, "an answer that plays its own recorded clip is not spoken in advance",
                 "asked %r" % made)

            # The robot's own voice loads for ~40 s: /preload starts it too, so
            # the first new answer is not spoken by the stand-in (2027-01-02).
            woke = []
            brain.feeling_ready = lambda pid, prov: woke.append(pid)
            brain.preload = lambda force=False: True      # the big models: not this check's job
            _post(port, "/preload", {})
            t.ok(not woke, "a chosen online voice starts no helper", "started %r" % woke)
            brain.cfg["tts"]["voices"]["th"] = "person:nong"
            _post(port, "/preload", {})
            t.ok(woke == ["omni"], "/preload starts the chosen own voice's helper", "started %r" % woke)
            brain.cfg["tts"]["voices"]["th"] = "th-TH-PremwadeeNeural"

            brain.cfg["tts"]["preSpeak"] = False
            brain.cfg["faqAskAgain"] = 0
            made.clear()
            _post(port, "/ask", {"text": "where is the toilet"})
            time.sleep(0.2)
            t.ok(not made, "tts.preSpeak false turns it off", "asked %r" % made)
        finally:
            httpd.shutdown()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
