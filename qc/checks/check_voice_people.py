"""Three tones to click, a fast speed, and saved women's and men's voices (A45-29).

User 2026-10-22: *โทนแบบเลือกได้ คลิกเป็น default ได้ซัก 3 โทน และขอมีแบบเร็ว
... เลือกเสียงได้ทั้งชายและหญิง* and *default clear ยังดูเป็น AI*, then *เร็วขึ้น
ได้แต่ไม่รวบคำ*. The Thai feeling voice copied its speaker from an Edge clip
(so it sounded like Edge). Prompted without one, the model invents its own
speaker: 32 global tokens. The clearest invented voices, judged by the Thai
whisper in scratch/voice-human-2026-10-22 (PC only), are DATA in
config/voice_people.json. This check holds:

  * every saved voice has a gender, 32 speaker tokens and a same-gender
    Edge backup; the helper lists it as "person:<id>" with its gender;
  * a line for a saved voice goes to the feeling voice FIRST with that
    speaker and the chosen speed as a tempo, its own cache name per voice
    and speed; feeling voice down = the backup Edge voice says it;
  * the server takes a speaker per request (and refuses a wrong one), and
    a tempo really changes the length, not the words;
  * `featured` names three known tones and `speeds` has a fast one, sent
    to the page; the page draws tiles that SAVE on click.

Whether a voice sounds human is a human judgement; tested against fakes.
"""
import importlib.util
import io
import json
import re
import shutil
import tempfile
import types
import urllib.error
import urllib.request
import wave
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "three tones to click, a fast speed, and saved women's and men's voices"


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, F.CODE / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    svc = _load("mice_voice_service_people", "apps/voice/service.py")
    tmp = Path(tempfile.mkdtemp(prefix="qc_people_"))
    try:
        cfg = tmp / "voice.json"
        cfg.write_text(json.dumps({
            "presence": {"on": False}, "face": {"on": False}, "stt": {"enabled": False},
            "llm": {"enabled": False},
            "tts": {"enabled": True, "rate": "+20%", "pitch": "+0Hz",
                    "voices": {"th": "th-TH-PremwadeeNeural", "en": "en-US-JennyNeural"}},
            "use": {"speak": ["edge", "local"]}}), encoding="utf-8")
        faq = tmp / "qa.json"
        faq.write_text(json.dumps({"faqs": []}), encoding="utf-8")
        brain = svc.Brain(str(cfg), str(faq))
        cache = tmp / "cache"
        cache.mkdir()
        real_path = brain._cache_path
        brain._cache_path = lambda ident, text, rate=None, pitch=None: cache / (
            real_path(ident, text, rate, pitch).name)
        brain.feeling_ready = lambda pid, prov: False
        _data(t, brain)
        _say(t, brain, svc)
        _agree(t, brain)
        _quick(t, brain)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    _server(t)
    _page(t)


def _data(t, brain):
    people = brain.people().get("people") or {}
    t.ok({p.get("gender") for p in people.values()} >= {"female", "male"},
         "there are saved voices for women AND men", sorted(people))
    # An OmniVoice voice copies a clip: no speaker numbers, but a stand-in
    # voice of the same gender that has them.
    def numbered(p):
        return len(p.get("speaker") or []) == 32 and all(isinstance(v, int) for v in p.get("speaker") or [])

    def whole(p):
        if p.get("engine") != "omni":
            return numbered(p)
        stand = people.get(p.get("fallback")) or {}
        return numbered(stand) and stand.get("gender") == p.get("gender")
    bad = [k for k, p in people.items()
           if p.get("gender") not in ("female", "male") or not whole(p)
           or "Neural" not in str(p.get("backup") or "") or not p.get("languages")]
    t.ok(not bad, "every saved voice has a gender, a way to speak, a backup voice and its languages", bad)
    rows = brain.voices_by_lang().get("th") or []
    own = [r for r in rows if r.get("own")]
    t.ok(len(own) == len([p for p in people.values() if "th" in p["languages"]])
         and all(r["name"].startswith("person:") and r["gender"] in ("Female", "Male") for r in own),
         "the Thai voice list offers every saved voice, with its gender", own[:2])
    real_list = getattr(brain, "_edge_list", None)
    brain._edge_list = [{"ShortName": "en-US-AvaMultilingualNeural", "Locale": "en-US", "Gender": "Female"},
                        {"ShortName": "en-US-JennyNeural", "Locale": "en-US", "Gender": "Female"}]
    try:
        also = [r for r in brain.voices_by_lang().get("th") or [] if r.get("also")]
        t.ok([r["name"] for r in also] == ["en-US-AvaMultilingualNeural"],
             "a many-language voice heard to speak Thai is offered for Thai, others are not", also)
    finally:
        brain._edge_list = real_list
    t.ok(abs(brain.tempo_of("+20%") - 1.2) < 1e-9 and abs(brain.tempo_of("-10%") - 0.9) < 1e-9
         and brain.tempo_of("") == 1.0, "a speed of +20% is a tempo of 1.2")


def _say(t, brain, svc):
    people = brain.people()["people"]
    pid = next(k for k, p in people.items() if p["gender"] == "male")
    brain.cfg["tts"]["voices"]["th"] = "person:" + pid
    t.eq(brain.speak_order("", brain.person("person:" + pid))[:1], ["feeling"],
         "a saved voice puts the feeling voice first")
    told, edged = [], []

    def fake_feel(prov, key, job, text, lang, voice, timeout, style="", emotion="", person=None, tempo=1.0):
        told.append((person and person.get("speaker"), person and person.get("gender"), tempo))
        return b"RIFF" + bytes([len(told)]) * 400, None
    real = svc.providers.feeling_speak
    svc.providers.feeling_speak = fake_feel
    brain._edge_speak = lambda voice, text, rate, pitch: edged.append(voice) or (b"ID3" + b"\x05" * 400, None)
    try:
        brain.feeling_ready = lambda pid_, prov: True
        a, why = brain.say("สวัสดีครับ", "th")
        t.ok(a and told and told[-1][0] == people[pid]["speaker"] and told[-1][1] == "male"
             and abs(told[-1][2] - 1.2) < 1e-9,
             "the line reaches the feeling voice with that speaker, its gender and the speed as tempo",
             (why, told[-1:]))
        other = next(k for k, p in people.items() if k != pid and p.get("engine") != "omni")
        brain.cfg["tts"]["voices"]["th"] = "person:" + other
        b, _ = brain.say("สวัสดีครับ", "th")
        t.ok(b and b != a, "another saved voice is another sound, never the first one's cache")
        brain.cfg["tts"]["rate"] = "+0%"
        c, _ = brain.say("สวัสดีครับ", "th")
        t.ok(c and c != b, "another speed is another sound too")
        brain.feeling_ready = lambda pid_, prov: False
        brain.cfg["tts"]["voices"]["th"] = "person:" + pid
        d, why = brain.say("ขอบคุณครับ", "th")
        t.ok(d and edged and edged[-1] == people[pid]["backup"],
             "feeling voice off: its same-gender backup voice says the line", (why, edged[-1:]))
    finally:
        svc.providers.feeling_speak = real
        brain.feeling_ready = lambda pid_, prov: False
        brain.cfg["tts"]["voices"]["th"] = "th-TH-PremwadeeNeural"
    _omni(t, brain, svc)
    _omni_safe(t, brain, svc)
    prov = _load("mice_voice_providers_people", "apps/voice/providers.py")
    sent = {}
    prov._call = lambda url, body=None, **k: sent.update(body) or b"RIFF" + b"\0" * 200
    prov.feeling_speak({"base": "http://x"}, "", {"tune": {"tailMs": 450}}, "x", "th", "", 5,
                       person={"speaker": [1] * 32, "gender": "male"}, tempo=1.2)
    t.ok(sent.get("speaker") == [1] * 32 and sent.get("gender") == "male"
         and sent.get("tune") == {"tailMs": 450, "tempo": 1.2},
         "the speaker, gender and tempo go to the server with the line", sent)


def _omni(t, brain, svc):
    """User 2026-12-26: the most natural voice is the default; without it the
    stand-in speaks."""
    people = brain.people()["people"]
    pid = next(k for k, p in people.items() if p.get("engine") == "omni")
    who = brain.person("person:" + pid)
    t.eq(brain.speak_order("", who)[:2], ["omni", "feeling"],
         "its own helper goes first, then the feeling voice with the stand-in")
    real_omni, real_feel = svc.providers.omni_speak, svc.providers.feeling_speak
    said, stood = [], []
    svc.providers.omni_speak = (lambda prov, key, job, text, lang, voice, timeout, style="", tempo=1.0, steps=None:
                                said.append((text, tempo, steps)) or (b"RIFF" + b"\x07" * 400, None))
    svc.providers.feeling_speak = (lambda prov, key, job, text, lang, voice, timeout, style="", emotion="",
                                   person=None, tempo=1.0:
                                   stood.append(person and person.get("speaker")) or (b"RIFF" + b"\x08" * 400, None))
    old_say, old_tts = brain.cfg.get("say"), dict(brain.cfg["tts"])
    try:
        brain.cfg["tts"]["voices"]["th"] = "person:" + pid
        brain.cfg["tts"]["rate"], brain.cfg["tts"]["omniSteps"] = "+40%", 20
        brain.cfg["say"] = {"th": [["เอไอ", "เอ ไอ"], ["เสีย"], "broken"]}
        brain.feeling_ready = lambda pid_, prov: True
        a, why = brain.say("หุ่นเอไอค่ะ", "th")
        t.ok(a and said and "เอ ไอ" in said[-1][0] and abs(said[-1][1] - 1.4) < 1e-9 and said[-1][2] == 20,
             "the page's word list, speed and care reach the OmniVoice helper", (why, said[-1:]))
        brain.feeling_ready = lambda pid_, prov: pid_ != "omni"
        b, why = brain.say("ลาก่อนค่ะ", "th")
        stand = people[people[pid]["fallback"]]["speaker"]
        t.ok(b and stood and stood[-1] == stand and len(said) == 1,
             "OmniVoice not ready: the stand-in voice says the line", (why, stood[-1:]))
    finally:
        svc.providers.omni_speak, svc.providers.feeling_speak = real_omni, real_feel
        brain.cfg["say"], brain.cfg["tts"] = old_say, old_tts
        brain.feeling_ready = lambda pid_, prov: False


def _omni_safe(t, brain, svc):
    """What another AI found in the plan (2026-12-26): a fresh PC's default, a
    shared-speaker mix-up, a full card, a broken take, a left-over helper."""
    import json
    import sys
    import threading
    import time
    import numpy as np
    shipped = json.loads(re.sub(r"(?m)^\s*//.*$", "", (F.CODE / "config" / "voice.json")
                                .read_text(encoding="utf-8")))["tts"]
    t.ok(shipped["voices"]["th"] == "person:nong" and shipped["rate"] == "+20%",
         "a fresh PC starts with the new voice at the picked speed", (shipped["voices"]["th"], shipped["rate"]))

    real_chain = brain.chain
    brain.chain = lambda job: ["omni", "edge"] if job == "speak" else real_chain(job)
    t.eq(brain.speak_order("", None), ["edge"],
         "saved as the shared speaker, OmniVoice is left out, so other voices still speak")
    brain.chain = real_chain
    t.eq(brain.services_view()["providers"]["omni"]["kind"], "omni", "the page is told which one it is")

    people = brain.people()["people"]
    pid = next(k for k, p in people.items() if p.get("engine") == "omni")
    real_omni, real_feel = svc.providers.omni_speak, svc.providers.feeling_speak
    old_tts, asked = dict(brain.cfg["tts"]), []

    def full(*a, **k):
        asked.append(1)
        raise svc.providers.Refused("it said no (503 no room on the card)")
    svc.providers.omni_speak = full
    svc.providers.feeling_speak = lambda *a, **k: (b"RIFF" + b"\x09" * 400, None)
    try:
        brain.cfg["tts"]["voices"] = dict(brain.cfg["tts"]["voices"], th="person:" + pid)
        brain.feeling_ready = lambda pid_, prov: True
        brain._rest = {}
        one, _ = brain.say("การ์ดเต็มหนึ่งค่ะ", "th")
        two, _ = brain.say("การ์ดเต็มสองค่ะ", "th")
        t.ok(one and two and len(asked) == 1,
             "no room on the card: the stand-in speaks, and OmniVoice rests instead of failing each line",
             len(asked))
        brain._rest["omni"] = time.time() - 3600
        brain.say("การ์ดเต็มสามค่ะ", "th")
        t.eq(len(asked), 2, "after the rest it is tried again")
    finally:
        svc.providers.omni_speak, svc.providers.feeling_speak = real_omni, real_feel
        brain.cfg["tts"], brain._rest = old_tts, {}
        brain.feeling_ready = lambda pid_, prov: False

    with tempfile.TemporaryDirectory() as tmp:
        old_m, brain._m = brain._m, lambda: types.SimpleNamespace(CODE=Path(tmp))
        try:
            none = brain.clip_stamp({"script": "apps/voice/tts_omni/server.py"})
            clip = Path(tmp) / ".local" / "tts_omni" / "reference.wav"
            clip.parent.mkdir(parents=True)
            clip.write_bytes(b"a")
            one = brain.clip_stamp({"script": "apps/voice/tts_omni/server.py"})
            clip.write_bytes(b"ab")
            two = brain.clip_stamp({"script": "apps/voice/tts_omni/server.py"})
        finally:
            brain._m = old_m
    t.ok(none == "" and one and two and one != two,
         "a new reference clip is a new cache name: no line is replayed in the old voice", (none, one, two))

    srv = _load("mice_tts_omni_people", "apps/voice/tts_omni/server.py")
    t.eq(srv.say_repeats("กลับดีๆ นะ ถามพี่ ๆ ใกล้ๆ ได้ คำแปลกๆ"), "กลับดีดี นะ ถามพี่พี่ ใกล้ใกล้ ได้ คำแปลกๆ",
         "the repeat mark is said as the word again; an unknown word is left alone")
    t.eq(srv.say_name("น้องมายซ์ งานไมซ์ ไมซ์ส์"), "น้องไมซ์ส์ งานไมซ์ส์ ไมซ์ส์",
         "the robot's name is written so its last s is said, once")
    for text, said in (("บูธ A หนึ่งสอง อยู่ซ้าย", "บูธ เอ หนึ่งสอง อยู่ซ้าย"),
                       ("ร้านกาแฟ Amazon และ WiFi", "ร้านกาแฟ อเมซอน และ ไวไฟ"),
                       ("กด ATM ได้ ที่ Check-in ค่ะ", "กด เอ ที เอ็ม ได้ ที่ เช็คอิน ค่ะ"),
                       ("ชื่อ Somchai ค่ะ", "ชื่อ Somchai ค่ะ"), ("Gate A", "Gate A")):
        t.eq(srv.say_latin(text), said, "English in a Thai line is said as Thai sounds: %s" % text)
    for text, said in (("ชั้น 1 ค่ะ", "ชั้น หนึ่ง ค่ะ"), ("รหัส Welcome2024 ค่ะ", "รหัส Welcome สองศูนย์สองสี่ ค่ะ"),
                       ("เปิด 8:00 - 17:30 น. ค่ะ", "เปิด แปดนาฬิกา - สิบเจ็ดนาฬิกาสามสิบนาที ค่ะ"),
                       ("ราคา 1,521 บาท", "ราคา หนึ่งพันห้าร้อยยี่สิบเอ็ด บาท"), ("ห้อง 101 กับ 10 คน", "ห้อง หนึ่งร้อยเอ็ด กับ สิบ คน"),
                       ("สูง 2.05 เมตร", "สูง สองจุดศูนย์ห้า เมตร"), ("โทร 02-123", "โทร ศูนย์สอง หนึ่งสองสาม"),
                       ("เหลือ 0 ที่", "เหลือ ศูนย์ ที่"), ("floor 1", "floor 1")):
        t.eq(srv.say_numbers(text), said, "digits in a Thai line are said as Thai words: %s" % text)
    bad = []
    srv.speak = lambda *a: (np.zeros(2400, dtype="float32"), list(bad), 4)
    srv.Handler.S, srv.Handler.cfg = {"device": "test"}, {"speed": 1.0, "steps": 12}

    def helper():
        httpd = srv.ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        return httpd, th, "http://127.0.0.1:%d" % httpd.server_address[1]

    httpd, th, base = helper()
    codes = []
    for fault in (["cut"], ["voice"], ["hole"]):
        bad[:] = fault
        try:
            svc.providers.omni_speak({"base": base}, "", {}, "ลองค่ะ", "th", "", timeout=5)
            codes.append(200)
        except svc.providers.Refused as e:
            codes.append(422 if "(422" in str(e) else str(e))
    t.eq(codes, [422, 422, 200], "a cut-off or wrong-voice take is refused; a small pause is still sent")

    for name, value in (("Origin", "http://evil.example"), ("Sec-Fetch-Mode", "no-cors"),
                        ("Host", "evil.example")):
        req = urllib.request.Request(base + "/quit", data=b"{}", method="POST", headers={name: value})
        try:
            urllib.request.urlopen(req, timeout=5).close()
            got = 200
        except urllib.error.HTTPError as e:
            got = e.code
        t.ok(got == 403 and th.is_alive(), "a web page cannot reach the helper (%s)" % name, got)

    takes = [["cut"], ["hole"], ["voice"], ["cut"]]
    real_faults, tried = srv.faults, iter(takes)
    srv.faults = lambda *a: next(tried)
    try:
        _x, worst, _n = srv.best_take(lambda seed, extra: np.zeros(10), "ลองค่ะ", 200.0, 1)
    finally:
        srv.faults = real_faults
    t.eq(worst, ["hole"], "a take that can be repaired is kept over a cut-off one")

    gap = np.zeros(int(0.4 * srv.RATE), dtype="float32")
    tone = 0.5 * np.sin(np.arange(srv.RATE // 2) * 0.05).astype("float32")
    split = np.concatenate([tone, gap, tone])
    closed = srv.close_holes(split, 0.15, 0.08)
    t.ok(srv.hole(split) > 0.3 and srv.hole(closed) <= 0.15 and len(closed) > 2 * len(tone),
         "a pause inside a phrase is closed up, and no sound is lost", (srv.hole(split), srv.hole(closed)))

    prov = {"base": base, "jobs": {"speak": {"start": {"python": [sys.executable],
                                                       "script": "apps/voice/tts_omni/server.py"}}}}
    ready = type(brain).feeling_ready
    t.ok(ready(brain, "left-over", prov) is True, "a helper running today's code is used")
    srv.CODE_STAMP = "older-code"
    t.ok(ready(brain, "left-over", prov) is False, "a helper left over from older code is not used")
    th.join(5)
    t.ok(not th.is_alive(), "and it is told to close")
    httpd.server_close()

    httpd, th, base = helper()
    real_service = brain.service
    brain.service = lambda p: dict(prov, base=base, kind="omni") if p == "omni" else real_service(p)
    try:
        brain.unload()
        th.join(5)
        t.ok(not th.is_alive(), "Unload closes the OmniVoice helper, so the card gets its memory back")
    finally:
        brain.service = real_service
        httpd.server_close()
    _omni_off(t, brain, svc, prov, pid)


def _omni_off(t, brain, svc, prov, pid):
    """After an unload, a cached line, the watcher, and two lines at once."""
    import copy
    import threading
    import time
    idle = _load("mice_idle_people", "apps/voice/idle_unload.py")
    starts, ready = [], type(brain).feeling_ready
    state = brain.helpers_state()
    t.ok(copy.copy(brain).helpers_state() is state, "the watcher's copy of the brain shares the helper state")

    state["up"]["omni"] = "x"
    t.ok(idle.IdleUnloader.holds_models(type("H", (), {"brain": brain})()) is True,
         "an OmniVoice helper alone counts as something to unload")

    real_service, real_omni, old_tts = brain.service, svc.providers.omni_speak, dict(brain.cfg["tts"])
    brain.service = lambda p: dict(real_service(p), base="http://127.0.0.1:9") if p == "omni" else real_service(p)
    svc.providers.omni_speak = lambda *a, **k: (b"RIFF" + b"\x0a" * 400, None)
    try:
        brain.cfg["tts"]["voices"] = dict(brain.cfg["tts"]["voices"], th="person:" + pid)
        brain.feeling_ready = lambda pid_, prov_: True
        brain.say("บรรทัดที่เก็บไว้ค่ะ", "th")
        brain.feeling_ready = lambda pid_, prov_: starts.append(1) or False
        brain.helpers_state()["off"] = True
        got, _ = brain.say("บรรทัดที่เก็บไว้ค่ะ", "th")
        t.ok(got and b"\x0a" in got and not starts,
             "a line made before plays with the helper closed", len(starts))
        brain.feeling_up()
        brain.say("คำตอบที่เตรียมไว้ค่ะ", "th", prebuild=True)
        t.ok(not starts, "after Unload the watcher and the saved answers do not start it again", len(starts))
        brain.say("มีคนถามจริงค่ะ", "th")
        t.ok(starts and not state["off"], "a line a visitor asks for starts it again", len(starts))
    finally:
        brain.service, svc.providers.omni_speak = real_service, real_omni
        brain.cfg["tts"] = old_tts
        brain.feeling_ready = lambda pid_, prov_: False

    opened = []

    class Proc:
        def poll(self):
            return None

        def terminate(self):
            pass

    real_popen, real_python = svc.subprocess.Popen, brain.helper_python
    svc.subprocess.Popen = lambda *a, **k: time.sleep(0.2) or opened.append(1) or Proc()
    brain.helper_python = lambda start: "python"
    try:
        quiet = dict(prov, base="http://127.0.0.1:9", kind="omni")
        two = [threading.Thread(target=ready, args=(brain, "twice", quiet)) for _ in range(2)]
        for th in two:
            th.start()
        for th in two:
            th.join(10)
        t.eq(len(opened), 1, "two lines at once start one helper")
    finally:
        svc.subprocess.Popen = real_popen
        del brain.helper_python
        brain._feeling_proc.pop("twice", None)
        state["up"].clear()

    _omni_fails_up(t, brain, svc, pid)
    _omni_loading(t, brain, svc, prov, pid)


def _omni_fails_up(t, brain, svc, pid):
    """OmniVoice is up and this line fails: no second model is started beside it."""
    real_omni, real_feel, old_tts = svc.providers.omni_speak, svc.providers.feeling_speak, dict(brain.cfg["tts"])
    asked = []

    def ready(p, v):                               # "omni" was up before the Voice started
        asked.append(p)
        if p == "omni":
            brain.helpers_state()["up"][p] = v.get("base") or "x"
        return True
    svc.providers.omni_speak = lambda *a, **k: (None, "timed out")
    svc.providers.feeling_speak = lambda *a, **k: (b"RIFF" + b"\x09" * 400, None)
    try:
        brain.cfg["tts"]["voices"] = dict(brain.cfg["tts"]["voices"], th="person:" + pid)
        brain.feeling_ready, brain._rest = ready, {}
        brain.say("ประโยคที่พูดไม่ทันค่ะ", "th")
        t.eq(asked, ["omni"], "OmniVoice up but the line failed: the other voice model is not started")
    finally:
        svc.providers.omni_speak, svc.providers.feeling_speak = real_omni, real_feel
        brain.cfg["tts"], brain._rest = old_tts, {}
        brain.feeling_ready = lambda pid_, prov: False
        brain.helpers_state()["up"].clear()


def _omni_loading(t, brain, svc, prov, pid):
    """While the OmniVoice helper is loading, and after it died."""
    import copy
    ready, started, dead = type(brain).feeling_ready, [], []

    class Loading:
        def poll(self):
            return 1 if dead else None

    quiet = dict(prov, base="http://127.0.0.1:9", kind="omni")
    early = copy.copy(brain)                       # the watcher copies before any start
    real_popen, real_python = svc.subprocess.Popen, brain.helper_python
    real_service, old_tts = brain.service, dict(brain.cfg["tts"])
    svc.subprocess.Popen = lambda *a, **k: started.append(1) or Loading()
    brain.helper_python = early.helper_python = lambda start: "python"
    brain.service = early.service = lambda p: quiet if p == "omni" else real_service(p)
    try:
        other = copy.copy(brain)
        other.__dict__.pop("_feeling_proc", None)
        other.helper_python, other.service = early.helper_python, early.service
        ready(brain, "omni", quiet)
        ready(early, "omni", quiet)
        t.eq(len(started), 1, "a copy of the brain made earlier does not start a second helper")
        brain.cfg["tts"]["voices"] = dict(brain.cfg["tts"]["voices"], th="person:" + pid)
        asked = []
        early.feeling_ready = lambda p, v: asked.append(p) or ready(early, p, v)
        early.say("คำตอบระหว่างกำลังโหลดค่ะ", "th", prebuild=True)
        t.eq(asked, ["omni"], "a line made ahead does not load a second voice model meanwhile")
        del asked[:]
        early.say("คำตอบสดระหว่างกำลังโหลดค่ะ", "th")
        t.eq(asked, ["omni"], "nor does a live line")
        stopped = []
        Loading.terminate = lambda self: stopped.append(1)
        other.quit_helpers()
        t.eq(stopped, [1], "unload from another copy stops a helper still loading")
        other.helpers_state()["off"] = False
        ready(brain, "omni", quiet)
        dead.append(1)
        ready(brain, "omni", quiet)
        t.ok(not brain.helper_held(), "a helper that stopped holds nothing", brain.helpers_state()["up"])
    finally:
        svc.subprocess.Popen = real_popen
        del brain.helper_python
        brain.service, brain.cfg["tts"] = real_service, old_tts
        for part in ("proc", "why", "at"):
            brain.helpers_state()[part].pop("omni", None)
        brain.helpers_state()["up"].clear()


def _agree(t, brain):
    """User 2026-10-22: *เสียงไทยชายหญิงมันมีลงท้ายต่างกัน ครับ/ค่ะ ทำให้ตรงกับภาษา*."""
    people = brain.people()["people"]
    man = next(k for k, p in people.items() if p["gender"] == "male")
    woman = next(k for k, p in people.items() if p["gender"] == "female")
    words = brain.people()["agree"]["th"]
    brain.cfg["tts"]["voices"]["th"] = "person:" + woman
    t.ok(brain.manner_answer("th")[:2] == (words["female"]["particle"], words["female"]["pronoun"]),
         "a woman's voice: model answers end with ค่ะ and say ดิฉัน", brain.manner_answer("th")[:2])
    said = brain.manner_saved("ผมช่วยได้ครับ เชิญทางนี้ครับ", "th")
    t.ok(said == "ดิฉันช่วยได้ค่ะ เชิญทางนี้ค่ะ", "and a saved answer is said with her ending too", said)
    brain.cfg["tts"]["voices"]["th"] = "person:" + man
    t.ok(brain.manner_answer("th")[:2] == ("ครับ", "ผม"), "a man's voice: ครับ and ผม",
         brain.manner_answer("th")[:2])
    t.ok(brain.manner_saved("ดิฉันช่วยได้ค่ะ", "th") == "ผมช่วยได้ครับ", "and his saved answers end with ครับ")
    t.ok(brain.agree_text("ยินดีต้อนรับครับ", "th", "person:" + woman) == "ยินดีต้อนรับค่ะ"
         and brain.agree_text("Hello", "en", "person:" + woman) == "Hello",
         "Try plays a sample in THAT voice's ending; other languages untouched")
    brain.cfg.setdefault("answer", {})["askWords"] = ["หรอ"]      # the shipped list has it
    said = brain.agree_text("อ้าว คุณจ้า กลับมาแล้วหรอครับ", "th", "person:" + woman, person="จ้า, จ้า")
    t.ok(said == "อ้าว คุณจ้า กลับมาแล้วหรอคะ",
         "a greeting takes the woman's ending and leaves the visitor's name alone", said)
    brain.cfg["answer"].pop("askWords")
    brain.cfg["tts"]["style"] = "sassy"
    own = (brain.styles()["styles"]["sassy"].get("answer") or {}).get("particle")
    t.ok(own and brain.manner_answer("th")[0] == own,
         "a manner with its own ending (the เจ๊ manner) still wins over the voice's", brain.manner_answer("th"))
    brain.cfg["tts"].pop("style", None)
    brain.cfg["tts"]["voices"]["th"] = "th-TH-PremwadeeNeural"


def _quick(t, brain):
    v = brain.styles_view()
    styles = brain.styles()["styles"]
    t.ok(len(v.get("featured") or []) == 3 and all(k in styles for k in v["featured"]),
         "three known tones are offered as the quick choice", v.get("featured"))
    sp = v.get("speeds") or {}
    rates = [int(re.sub(r"[^0-9+-]", "", s.get("rate") or "0") or 0) for s in sp.values()]
    t.ok(len(sp) >= 2 and max(rates) > 0 and 0 in rates,
         "the speeds include normal and a faster one", sp)


def _server(t):
    import numpy as np
    srv = _load("mice_tts_spark_people", "apps/voice/tts_spark/server.py")
    x = np.sin(np.linspace(0, 800, 16000)).astype("float32") * 0.5
    t.ok(srv.stretch(x, 16000, 1.0) is x, "tempo 1 leaves the sound as it is")
    if shutil.which("ffmpeg"):
        y = srv.stretch(x, 16000, 1.25)
        t.ok(abs(len(y) - len(x) / 1.25) < 400, "tempo 1.25 makes it 1.25 times shorter",
             "%d -> %d samples" % (len(x), len(y)))
        fast = srv.to_wav({"rate": 16000}, [x], {"leadMs": 0, "tailMs": 0, "fadeMs": 0, "pauseMs": 0,
                                                "tempo": 1.25})
        with wave.open(io.BytesIO(fast)) as w:
            t.ok(abs(w.getnframes() - len(x) / 1.25) < 400, "a tempo in the tune reaches the sound",
                 "%d frames" % w.getnframes())
    code = (F.CODE / "apps" / "voice" / "tts_spark" / "server.py").read_text(encoding="utf-8")
    t.ok('"that voice is not one this server can use"' in code and "ref)" in code,
         "the server takes a speaker per request and refuses a wrong one")
    wav = srv.to_wav({"rate": 16000}, [x], {"leadMs": 0, "tailMs": 0, "fadeMs": 0, "pauseMs": 0, "tempo": 1.0})
    with wave.open(io.BytesIO(wav)) as w:
        t.ok(w.getnframes() == len(x), "no tempo in the tune = the same length")


def _page(t):
    page = (F.CODE / "apps" / "voice" / "index.html").read_text(encoding="utf-8")
    t.ok(all('id="%s"' % i in page for i in ("toneTiles", "speedTiles", "voiceTiles")),
         "the Voice tab has the tone, speed and voice tiles")
    t.ok("fillQuick" in page and re.search(r"quickSave\(said\)\{\s*const ok = await this\.postConfig", page)
         and page.count("this.quickSave(") >= 3,
         "a click on a tone, a speed or a voice saves it")
    t.ok('"Female", "Women"' in page and '"Male", "Men"' in page,
         "the voices are shown as women and men")
