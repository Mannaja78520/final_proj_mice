"""A Microsoft voice that stops answering costs one short wait, not 10 s on every line.

Measured 2026-12-01: th-TH-PremwadeeNeural (the shipped Thai voice) failed 7
of 8 requests with ConnectionClosedBeforeAudio after 16.6 s, in the cloud and
on the PC alike, while th-TH-NiwatNeural answered 8 of 8 in 0.7-1.3 s. The
old code fell back to another voice only on NoAudioReceived, so every Thai
line waited the 10 s timeout and then the flat Windows voice spoke it (PC:
/say p50 7.3 s, p95 10.9 s; cloud old code: 10.0 s and no sound, 5 of 5).

Now the language's fallbackVoices voice joins after fallbackAfterSeconds (or
at once if the chosen one fails), a voice beaten that way is skipped for
voiceDownSeconds and then tried first again, and a stand-in's line is never
cached as the chosen voice. Cloud, new code: 5.6 s for the first line, then
1.1-2.4 s. A stand-in's line is kept in memory for RECENT_SECONDS so the
/say right after /ask's pre-speak reuses it (it was made twice before).

Driven through the real say() chain with a fake edge_tts module.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import time
import types
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "a Microsoft voice that stops answering is stood in for, fast, and comes back"
SLOW = False

CHOSEN, STAND_IN = "th-TH-PremwadeeNeural", "th-TH-NiwatNeural"
JOB = {"hedgeSeconds": 0.2, "timeoutSeconds": 3, "styles": "prosody",
       "fallbackAfterSeconds": 0.6, "voiceDownSeconds": 300}


def _fake_edge(state):
    import asyncio

    class Communicate:
        def __init__(self, text, voice, **kw):
            self.voice = voice
            state["asked"].append(voice)

        async def stream(self):
            if self.voice in state["broken"]:
                await asyncio.sleep(state["broken"][self.voice])
                raise RuntimeError("ConnectionClosedBeforeAudio")
            await asyncio.sleep(0.05)
            yield {"type": "audio", "data": (self.voice.encode() + bytes(range(256))) * 30}
    return types.SimpleNamespace(Communicate=Communicate)


def run(t):
    spec = importlib.util.spec_from_file_location(
        "mice_voice_service_standin", F.CODE / "apps" / "voice" / "service.py")
    svc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svc)
    import speaker
    state = {"asked": [], "broken": {CHOSEN: 5.0}}
    real_edge = sys.modules.get("edge_tts")
    sys.modules["edge_tts"] = _fake_edge(state)
    tmp = Path(tempfile.mkdtemp(prefix="qc_standin_"))
    try:
        cfg = json.loads((F.CODE / "config" / "voice.json").read_text(encoding="utf-8"))
        cfg.update({"presence": {"on": False}, "face": {"on": False}, "stt": {"enabled": False}})
        cfg["tts"].update({"voices": {"th": CHOSEN}, "fallbackVoices": {"th": [STAND_IN]},
                           "oneVoice": "", "mixedVoice": "", "style": ""})
        cfg["scenario"] = ""
        (tmp / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        b = svc.Brain(str(tmp / "voice.json"))
        b.cache_dir = tmp / "tts"
        real_service = b.service

        def service(pid):
            got = real_service(pid)
            if pid == "edge":
                got = dict(got, jobs=dict(got.get("jobs") or {}, speak=dict(JOB)))
            return got
        b.service = service
        speaker._VOICE_DOWN.clear()

        def say(text):
            state["asked"].clear()
            t0 = time.perf_counter()
            got, why = b.say(text, "th")
            return got, why, time.perf_counter() - t0, list(state["asked"])

        got, why, took, asked = say("ประโยคแรกครับ")
        t.ok(got and got.startswith(STAND_IN.encode()),
             "a chosen voice that gives nothing is stood in for by the language's backup voice",
             "why=%r asked=%r" % (why, asked))
        t.ok(took < 1.5, "the stand-in speaks after fallbackAfterSeconds, not after the 3 s timeout",
             "took %.2f s" % took)
        t.ok(not list((tmp / "tts").glob("*.wav")) if (tmp / "tts").exists() else True,
             "the stand-in's line is not cached as the chosen voice", "cache: %r" % (
                 [p.name for p in (tmp / "tts").glob("*")] if (tmp / "tts").exists() else []))

        got, why, took, asked = say("ประโยคที่สองครับ")
        t.ok(got and asked and asked[0] == STAND_IN and took < 0.5,
             "while the chosen voice is down, the next line goes to the stand-in at once",
             "took %.2f s, asked %r" % (took, asked))

        got2, why, took, asked = say("ประโยคที่สองครับ")   # /say right after /ask's pre-speak
        t.ok(got2 == got and not asked,
             "the same line asked again soon is not made twice (pre-speak then /say)",
             "asked %r" % asked)

        state["broken"].clear()                          # Microsoft fixed it
        speaker._VOICE_DOWN[CHOSEN] = time.time() - 301  # the down time is over
        got, why, took, asked = say("ประโยคที่สามครับ")
        t.ok(got and got.startswith(CHOSEN.encode()) and asked[0] == CHOSEN,
             "after voiceDownSeconds the chosen voice is asked first again and speaks",
             "asked %r" % asked)
        t.ok(CHOSEN not in speaker._VOICE_DOWN and list((tmp / "tts").glob("*.wav")),
             "a line in the chosen voice is cached, and it is no longer marked down",
             "down=%r" % speaker._VOICE_DOWN)
        got, why, took, asked = say("ประโยคที่สี่ครับ")
        t.ok(asked == [CHOSEN], "a healthy chosen voice never wakes the stand-in", "asked %r" % asked)
    finally:
        speaker._VOICE_DOWN.clear()
        if real_edge is not None:
            sys.modules["edge_tts"] = real_edge
        else:
            sys.modules.pop("edge_tts", None)
        shutil.rmtree(tmp, ignore_errors=True)
