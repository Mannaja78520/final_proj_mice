"""Google AI Studio voices stay optional and send only what was allowed.

Owner 2026-12-25: nothing on by default; live speaking is an admin switch; a
visitor's name goes to Google only with names AND a paid key, else "คุณพี่";
lines made ahead play later with no key and no net; one talk, one voice (no
other voice stands in); keys never reach the page. A fake stands in for
Google, so this asserts on what REACHED the speaking call. It does NOT prove
that Google accepts the request: no key was on this PC when it was written.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Google voices are off until turned on, send no name unless allowed, and keep made lines"

NAME = "ทดสอบชื่อ"


def _service():
    spec = importlib.util.spec_from_file_location(
        "mice_voice_service_google", F.CODE / "apps" / "voice" / "service.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    svc = _service()
    google = sys.modules["google_voice"]
    tmp = Path(tempfile.mkdtemp(prefix="qc_google_"))
    wires = svc.providers.WIRES["gemini"]
    real_wire = wires["speak"]
    try:
        cfg = tmp / "voice.json"
        cfg.write_text(json.dumps({
            "presence": {"on": False}, "face": {"on": False}, "stt": {"enabled": False},
            "llm": {"enabled": False},
            "tts": {"enabled": True, "rate": "+0%", "pitch": "+0Hz",
                    "voices": {"th": "th-TH-PremwadeeNeural", "en": "en-US-JennyNeural"}},
            "use": {"speak": ["gemini", "edge", "local"]},
        }), encoding="utf-8")
        faq = tmp / "qa.json"
        faq.write_text(json.dumps({"faqs": [{"id": "a", "q": "ห้องน้ำ", "answer": "ทางซ้ายค่ะ"}]}),
                       encoding="utf-8")
        brain = svc.Brain(str(cfg), str(faq))
        brain.cache_dir = tmp / "tts"
        brain.cache_dir.mkdir()
        brain.voice_gender = lambda lang: ""
        brain.feeling_ready = lambda pid, prov: False
        sent, others, key = [], [], {"gemini": "test-key"}
        brain.key_for = lambda pid: key.get(pid, "")

        def fake(prov, k, job, text, lang, voice, timeout, style=""):
            sent.append({"text": text, "voice": job.get("voice"), "style": style})
            return b"RIFF" + bytes([len(sent) % 250 + 1]) * 400, None
        wires["speak"] = fake
        brain._edge_speak = lambda *a, **k: (others.append("edge") or b"ID3" + b"\x01" * 400, None)
        brain._windows_speak = lambda *a, **k: (others.append("pc") or b"RIFF" + b"\x02" * 400, None)

        _defaults(t, google)
        _live(t, brain, google, sent, others)
        _kept(t, brain, sent, key)
        _names(t, brain, google, sent)
        _greeting(t)
        _preparing(t, google)
        _http(t, brain, svc, sent, key, cfg)
    finally:
        wires["speak"] = real_wire
        google._names.clear()
        shutil.rmtree(tmp, ignore_errors=True)


def _defaults(t, google):
    s = google.settings({})
    t.ok(not (s["live"] or s["names"] or s["paid"]), "live, names and paid are all off by default", s)
    s = google.settings({"google": {"live": "false", "names": 1, "paid": "yes", "voice": "Nobody"}})
    t.ok(not (s["live"] or s["names"] or s["paid"]), "only a real true turns a switch on", s)
    t.eq(s["voice"], "Kore", "an unknown voice falls back to Kore")


def _live(t, brain, google, sent, others):
    sound, why = brain.say("สวัสดีค่ะ", "th")
    t.ok(sound is None and not sent, "live off: a new line is not sent to Google", (why, sent))
    t.contains(why, google.LIVE_OFF, "and the reason says live speaking is off")
    t.ok(not others, "and no other voice stands in", others)
    brain.cfg["google"] = {"live": True, "voice": "Puck", "style": "cheerful"}
    sound, why = brain.say("สวัสดีค่ะ", "th")
    t.ok(sound and len(sent) == 1, "live on: the line goes to Google", why)
    t.eq((sent[0]["voice"], sent[0]["style"]), ("Puck", "cheerful"),
         "with the chosen voice and speaking style")
    brain.say("สวัสดีค่ะ", "th")
    t.eq(len(sent), 1, "the same line again comes from the cache")
    brain.cfg["google"] = {"voice": "Puck"}


def _kept(t, brain, sent, key):
    n = len(sent)
    sound, why = brain.say("ยินดีต้อนรับค่ะ", "th", keep=True)
    t.ok(sound and len(sent) == n + 1, "a line can be made ahead while live is off", why)
    t.ok(list((brain.cache_dir / "google_kept").glob("*.wav")),
         "it is kept in its own folder, out of the nightly tidy")
    key.clear()
    again, why = brain.say("ยินดีต้อนรับค่ะ", "th")
    t.ok(again == sound and len(sent) == n + 1,
         "it then plays with no key, no live switch and no new request", why)
    key["gemini"] = "test-key"


def _names(t, brain, google, sent):
    google.remember(NAME)
    line = "สวัสดีคุณ" + NAME + " ค่ะ"
    for paid, names in ((False, False), (False, True), (True, False)):
        brain.cfg["google"] = {"live": True, "names": names, "paid": paid,
                               "style": "s%d%d" % (paid, names)}
        sent.clear()
        brain.say(line, "th")
        got = sent[-1]["text"] if sent else ""
        t.ok(sent and NAME not in got and google.STAND_IN_NAME in got,
             "names=%s paid=%s: the name is not sent" % (names, paid), got)
    brain.cfg["google"] = {"live": True, "names": True, "paid": True, "style": "named"}
    sent.clear()
    brain.say(line, "th")
    t.ok(sent and NAME in sent[-1]["text"], "names and a paid key together: the name is sent", sent)
    brain.cfg["google"] = {}
    ahead = brain.lines_to_make()
    t.ok(("ทางซ้ายค่ะ", "th") in ahead or any("ทางซ้าย" in x for x, _l in ahead),
         "saved answers are among the lines made ahead", ahead[:3])
    t.ok(not any(NAME in x for x, _l in ahead), "no name in them while names are off")
    brain.cfg["use"] = {"speak": ["gemini", "edge"]}
    brain.cfg["google"] = {"live": False}
    heard = brain._named("ทางซ้ายค่ะ", NAME, "th")
    t.eq(heard, "ทางซ้ายค่ะ", "live off: the reply leaves the name out, so a made line fits")
    brain.cfg["google"] = {"live": True}
    t.ok(NAME in brain._named("ทางซ้ายค่ะ", NAME, "th"), "live on: the name is added as usual")
    google.remember("Ann")
    google.remember("นา")
    t.eq(google.strip_names("annual report"), "annual report", "a short name never eats a word")
    t.eq(google.strip_names("รอสักนาที"), "รอสักนาที", "a short Thai name never eats a word")
    for line in ("สวัสดีคุณนาครับ", "สวัสดีนาครับ", "Hello Ann."):
        got = google.strip_names(line)
        t.ok(google.STAND_IN_NAME in got, "a short name is still taken out: " + line, got)
    google.remember("Somchai Jaidee")
    got = google.strip_names("สวัสดีคุณSomchai ครับ")
    t.ok("Somchai" not in got, "the first word of a full name is taken out too", got)
    google.remember("พี่บอส")
    google.remember("น้ำ")
    got = google.strip_names("สวัสดีบอสครับ")
    t.ok("บอส" not in got, "a title glued to a name is not part of the name", got)
    t.eq(google.strip_names("ห้องน้ำค่ะ"), "ห้องน้ำค่ะ", "a short name inside a word stays")
    with brain.as_google():
        brain.cfg["google"] = {"gender": "male"}
        t.eq(type(brain).voice_gender(brain, "th"), "male", "lines made before Google is picked use its gender")
    google.remember("พี่ Ton")
    t.eq(google.strip_names("พี่ไปไหน"), "พี่ไปไหน", "a form of address alone is never a name")
    brain.cfg["use"] = {"speak": ["gemini", "edge"]}
    real_person, real_order = brain.person, brain.speak_order
    brain.person = lambda named: {"backup": "th-TH-PremwadeeNeural"}
    brain.speak_order = lambda skey, who=None: ["no-such-feeling", "gemini", "edge"]
    others = []
    brain._edge_speak = lambda *a, **k: (others.append("edge") or b"ID3" + b"\x01" * 400, None)
    brain.say("ประโยคของเสียงที่บันทึก", "th")
    t.ok(not others, "Google chosen: a saved voice that is down gets no other voice", others)
    brain.person, brain.speak_order = real_person, real_order


def _greeting(t):
    spec = importlib.util.spec_from_file_location("mice_faces_rules_google",
                                                  F.CODE / "apps" / "faces" / "rules.py")
    rules = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rules)
    got, why = rules.decide(
        {"hasCamera": True, "camera": "1", "known": True, "who": NAME, "id": "7"},
        {"greet": True, "cameras": {"1": {"role": "door", "wording": {
            k: "สวัสดีคุณ{name}" for k in ("known", "already", "unknown")}}}},
        {})
    t.ok(got and NAME in got.get("person", ""), "a greeting says whose name it carries", why)


def _switched(t, brain, google, sent, call):
    """Another character picked while lines are being made: the job stops."""
    old_dir, old_lines = brain.cache_dir, brain.lines_to_make
    brain.lines_to_make = lambda: [("บรรทัดหนึ่ง", "th"), ("บรรทัดสอง", "th")]
    brain._google_prep = google.Preparing(pause=0.5)
    sent.clear()
    call({"action": "prepare"})
    end = time.time() + 5
    while not sent and time.time() < end:
        time.sleep(0.01)
    brain.cache_dir = old_dir / "other"
    while brain._google_prep.view()["running"] and time.time() < end:
        time.sleep(0.01)
    t.eq(len(sent), 1, "a character switch stops the making of lines")
    brain.cache_dir, brain.lines_to_make = old_dir, old_lines
    page = (F.CODE / "apps" / "voice" / "app.js").read_text(encoding="utf-8")
    t.ok('if (chain[0] === "gemini") return null;' in page,
         "the page's own voice never answers for Google")


def _preparing(t, google):
    def done(maker, lines):
        maker.start(lines, make)
        end = time.time() + 5
        while maker.view()["running"] and time.time() < end:
            time.sleep(0.01)
        return maker.view()

    calls = []

    def make(text, lang):
        calls.append(text)
        return True, "" if text.startswith("ok") else text

    got = done(google.Preparing(pause=0), [("ok1", "th"), ("ok2", "th")])
    t.ok(got["done"] == 2 and not got["failed"] and not got["running"], "lines are made and counted", got)
    calls.clear()
    done(google.Preparing(pause=0), [("bad%d" % i, "th") for i in range(6)])
    t.eq(len(calls), 3, "three failures in a row stop it")
    calls.clear()
    done(google.Preparing(pause=0), [("429 too many", "th"), ("ok3", "th")])
    t.eq(len(calls), 1, "a 429 (out of allowance) stops it at once")


def _http(t, brain, svc, sent, key, cfg):
    brain.cfg["google"] = {}
    svc.VoiceHandler.brain = brain
    server = ThreadingHTTPServer(("127.0.0.1", 0), svc.VoiceHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/google" % server.server_address[1]

    def call(body=None, raw=None):
        data = raw if raw is not None else (None if body is None else json.dumps(body).encode("utf-8"))
        try:
            with urllib.request.urlopen(urllib.request.Request(base, data=data), timeout=10) as r:
                return r.status, r.headers.get("Content-Type"), r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Content-Type"), e.read()

    try:
        code, _kind, body = call()
        view = json.loads(body)
        t.ok(code == 200 and view["hasKey"] and len(view["voices"]) == 30,
             "the page gets the settings and the 30 voices", code)
        t.ok(b"test-key" not in body, "and never the key itself")
        code, _kind, body = call({"action": "save", "settings": {"voice": "Puck", "live": "yes"}})
        saved = json.loads(cfg.read_text(encoding="utf-8")).get("google") or {}
        t.ok(code == 200 and saved.get("voice") == "Puck" and saved.get("live") is False,
             "saving keeps only clean values", (code, saved))
        sent.clear()
        code, kind, _body = call({"action": "try"})
        t.ok(code == 200 and kind == "audio/wav", "trying the voice answers with sound", (code, kind))
        key.clear()
        code, _kind, body = call({"action": "try"})
        t.ok(code == 400 and json.loads(body)["code"] == "no_key", "no key: says so plainly", code)
        code, _kind, body = call(raw=b"not json")
        t.eq(code, 400, "unreadable input is refused")
        key["gemini"] = "test-key"
        _switched(t, brain, sys.modules["google_voice"], sent, call)
        # A greeting from the hub, the helper just started: it has seen no name yet.
        google = sys.modules["google_voice"]
        google._names.clear()
        brain.cfg["google"] = {"live": True}
        sent.clear()
        urllib.request.urlopen(urllib.request.Request(
            base.replace("/google", "/say"), data=json.dumps(
                {"text": "สวัสดีคุณ" + NAME, "lang": "th", "person": NAME}).encode("utf-8")),
            timeout=10).read()
        t.ok(sent and NAME not in sent[-1]["text"],
             "/say takes the greeting's name out before Google", sent)
    finally:
        server.shutdown()
        server.server_close()
