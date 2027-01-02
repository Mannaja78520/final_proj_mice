"""A visitor's name sound joined to an answer already made (user 2027-01-02).

"คุณ<ชื่อ>ครับ <saved answer>" used to be synthesised whole for every new
visitor although the answer's sound was already on disk. With
config/voice.json face.joinName on, only the name is made and the two are
joined; anything else is made whole as before.
"""
import array
import importlib.util
import inspect
import io
import json
import math
import shutil
import sys
import tempfile
import wave
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "a name sound is joined to an answer already made"

REST = "ห้องน้ำอยู่ทางซ้ายค่ะ"
RATE = 24000


def _wav(seconds, level, quiet=0.3, rate=RATE):
    """A tone between two silences."""
    hush = [0] * int(quiet * rate)
    tone = [int(level * 32767 * math.sin(2 * math.pi * 220 * i / rate))
            for i in range(int(seconds * rate))]
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(array.array("h", hush + tone + hush).tobytes())
    return out.getvalue()


def _read(data):
    with wave.open(io.BytesIO(data)) as w:
        return array.array("h", w.readframes(w.getnframes())), w.getframerate()


def _rms(samples):
    return math.sqrt(sum(s * s for s in samples) / max(1, len(samples)))


def _parts(t, nj):
    words = ("คุณ", "พี่", "ดร.")
    t.eq(nj.split_name("คุณสมชายครับ " + REST, words), ("คุณสมชายครับ", REST), "name in front is split off")
    t.eq(nj.split_name("พี่แพรว  " + REST, words), ("พี่แพรว", REST), "any address word, extra spaces")
    for text, why in ((REST, "no name"), ("คุณสมชายครับ", "a name alone"),
                      ("สวัสดีค่ะ " + REST, "a greeting is not a name"), ("", "nothing")):
        t.eq(nj.split_name(text, words), None, "no split: " + why)
    head, rest = _wav(0.5, 0.1), _wav(1.0, 0.4)
    got = nj.join(head, rest)
    if not t.ok(got, "two sounds join", None):
        return
    samples, rate = _read(got)
    t.eq(rate, RATE, "same sample rate")
    seconds = len(samples) / rate
    t.ok(1.5 < seconds < 2.4, "the silences at the joint are cut, both sounds are whole", seconds)
    loud = [i for i, s in enumerate(samples) if abs(s) > 1000]
    first, last = samples[loud[0]:loud[0] + RATE // 5], samples[loud[-1] - RATE // 5:loud[-1]]
    db = 20 * math.log10(_rms(first) / _rms(last))
    t.ok(abs(db) < 1.0, "the name is as loud as the answer", "%.1f dB" % db)
    gaps, run = [0], 0
    for s in samples[loud[0]:loud[-1]]:
        run = run + 1 if abs(s) < 200 else 0
        gaps.append(run)
    gap = max(gaps) / rate
    t.ok(0.05 <= gap <= 0.25, "a short pause between name and answer", "%.3f s" % gap)
    t.eq(nj.join(head, _wav(1.0, 0.4, rate=16000)), None, "different sample rates are not joined")
    t.eq(nj.join(b"not a wav", rest), None, "a broken file is not joined")
    t.eq(nj.join(_wav(0.5, 0.0), rest), None, "a silent name is not joined")


def run(t):
    spec = importlib.util.spec_from_file_location("mice_voice_service_namejoin",
                                                  F.CODE / "apps/voice/service.py")
    svc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svc)
    nj = sys.modules.get("name_join")
    if not t.ok(nj, "apps/voice/name_join.py is used by the service", None):
        return
    _parts(t, nj)
    tmp = Path(tempfile.mkdtemp(prefix="qc_namejoin_"))
    real = svc.providers.omni_speak
    try:
        cfg = tmp / "voice.json"
        cfg.write_text(json.dumps({
            "presence": {"on": False}, "face": {"on": False, "joinName": True},
            "stt": {"enabled": False}, "llm": {"enabled": False},
            "tts": {"enabled": True, "voices": {"th": "th-TH-PremwadeeNeural"}},
            "use": {"speak": ["local"]}}), encoding="utf-8")
        faq = tmp / "qa.json"
        faq.write_text(json.dumps({"faqs": []}), encoding="utf-8")
        brain = svc.Brain(str(cfg), str(faq))
        _speak(t, brain, svc, tmp)
    finally:
        svc.providers.omni_speak = real
        shutil.rmtree(tmp, ignore_errors=True)


def _speak(t, brain, svc, tmp):
    cache = tmp / "cache"
    cache.mkdir()
    real_path = brain._cache_path
    brain._cache_path = lambda ident, text, rate=None, pitch=None: cache / (
        real_path(ident, text, rate, pitch).name)
    brain.feeling_ready = lambda pid, prov: True
    brain.chain = lambda job: ["local"] if job == "speak" else []
    people = brain.people()["people"]
    pid = next(k for k, p in people.items() if p.get("engine") == "omni")
    brain.cfg["tts"]["voices"]["th"] = "person:" + pid
    said, broken = [], set()

    def fake(prov, key, job, text, lang, voice, timeout, style="", tempo=1.0, steps=None):
        said.append(text)
        if text in broken:
            return None, "no take passed"
        return _wav(1.0, 0.4) if text.endswith(REST) else _wav(0.5, 0.1), None
    svc.providers.omni_speak = fake

    def say(line):
        del said[:]
        data, why = brain.say(line, "th")
        t.ok(data, "spoken: " + line, why)
        return data, list(said)

    _, calls = say(REST)
    t.eq(calls, [REST], "the saved answer is made once")
    joined, calls = say("คุณสมชายครับ " + REST)
    t.eq(calls, ["คุณสมชาย"], "only the name is made, without its ending")
    t.ok(joined and 1.5 < len(_read(joined)[0]) / RATE < 2.4, "the name and the answer are one sound", None)
    again, calls = say("คุณสมชายครับ " + REST)
    t.eq((again == joined, calls), (True, []), "the joined line is kept")
    _, calls = say("คุณสมชายครับ เดินตรงไปค่ะ")
    t.eq(calls, ["คุณสมชายครับ เดินตรงไปค่ะ"], "an answer not made yet is spoken whole")
    broken.add("คุณแพรว")
    _, calls = say("คุณแพรวครับ " + REST)
    t.eq(calls, ["คุณแพรว", "คุณแพรวครับ " + REST], "a name that fails: the whole line")
    brain.cfg["face"]["joinName"] = False
    _, calls = say("คุณณัฐครับ " + REST)
    t.eq(calls, ["คุณณัฐครับ " + REST], "switched off: whole, as before")

    # The wording: the first address word goes in front of a bare name.
    answerer = sys.modules["answerer"]
    t.eq(answerer.format_multi_person("สมชาย", address=("พี่", "คุณ")), "พี่สมชาย", "the word can be set")
    t.eq(answerer.format_multi_person("คุณสมชาย", address=("พี่", "คุณ")), "คุณสมชาย", "never two words")

    # A face is seen: the name is made before anything is asked.
    brain.cfg["face"]["joinName"] = True
    brain.helper_held = lambda: True
    del said[:]
    worker = brain.pre_name("กนกวรรณ")
    if t.ok(worker, "seeing a face starts making the name", None):
        worker.join(20)
        t.ok(said == ["คุณกนกวรรณ"],
             "the name's sound is made ahead", said)
    t.eq(brain.pre_name("กนกวรรณ และ วิชัย"), None,
         "two people: nothing made ahead (a join only takes one name)")
    fl = sys.modules["face_link"].FaceLink.__new__(sys.modules["face_link"].FaceLink)
    seen = []
    fl.pre_name = seen.append
    fl._saw("กนกวรรณ")
    t.eq(seen, ["กนกวรรณ"], "a known face hands the name to the speaking half")
    t.ok(inspect.getsource(sys.modules["face_link"].FaceLink).count("self._saw(person)") >= 2,
         "both ways of knowing a face call it", None)
    brain.helper_held = lambda: False
    t.eq(brain.pre_name("วิชัย"), None, "no own voice loaded: nothing is started")

    # Saved answers are pre-made in the words a visitor will actually get.
    brain.helper_held = lambda: True
    brain.faqs = lambda: [{"answer": "ได้ครับ", "answer_en": "Yes", "answer_ja": "はい", "answer_zh": "好"}]
    brain.cache_dir = cache
    del said[:]
    brain.sync_faq_audio()
    t.contains(said, brain.manner_saved("ได้ครับ", "th"), "the sweep makes the manner's wording")
