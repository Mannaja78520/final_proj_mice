"""A saved voice made from a sound file: consent first, this PC only, never in Git.

User 2026-12-24: the Voice page takes mp3, wav, m4a and whatever ffmpeg reads,
cuts the usable parts, warns about a second speaker or music, lets the person
listen before saving, needs their own tick that the voice is theirs or its owner
allowed it (records owner and date), and lets them delete it.

The speaker numbers are made by a fake here (the real one needs the Spark venv
and a graphics card); how the voice SOUNDS is a person's call. Sounds are made
tones: two pitches stand for two people.
"""
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "add a voice from a file: consent, warnings, delete, signed-in only"


def _talk(np, hz, seconds, rate=16000, hum=0.0):
    """`seconds` of voice-like tone bursts at `hz` with quiet gaps between."""
    t = np.arange(int(rate * 2.5)) / rate
    burst = sum(np.sin(2 * np.pi * hz * k * t) / k for k in (1, 2, 3)) * 0.3
    one = np.concatenate([burst, np.zeros(int(rate * 0.6))])
    x = np.concatenate([one] * int(seconds / 3.1 + 1))[:int(rate * seconds)]
    return (x + hum * np.random.default_rng(1).standard_normal(len(x))).astype("float32")


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "voice"))
    sys.path.insert(0, str(F.CODE / "tools"))
    import json
    import shutil

    import numpy as np
    import voice_import as V

    t.ok(V.BACKUP["female"] != V.BACKUP["male"], "each gender has its own backup voice")
    sys.path.insert(0, str(F.CODE / "main_python"))
    import hub_auth
    t.ok(all(hub_auth.gated(p, m) for p in ("/api/voice/import", "/api/voice/import/preview")
             for m in ("GET", "POST")),
         "adding, listing and hearing an added voice all need a sign-in")
    page = (F.CODE / "apps" / "voice" / "index.template.html").read_text(encoding="utf-8")
    box = page[page.index('id="importConsent"') - 80:page.index('id="importConsent"') + 80]
    t.ok("checked" not in box, "the consent box is never ticked for the person")
    speaker = (F.CODE / "apps" / "voice" / "tts_spark" / "speaker.py").read_text(encoding="utf-8")
    t.contains(speaker, "Path(path).unlink(missing_ok=True)", "the joined copy of a voice is not left in Temp")
    stored(t, V, json)
    over_http(t, V, np, json)
    over_hub(t, json)
    review_fixes(t, V, np)
    if not shutil.which("ffmpeg"):
        t.ok(True, "ffmpeg is not on this PC: the sound steps were not run")
        return

    def refused(call):
        try:
            call()
        except V.Refused as e:
            return str(e)
        return ""

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "voice"
        imports = V.Imports(folder, tokenize=lambda place: list(range(32)))

        def upload(x):
            path = Path(tmp) / "in.wav"
            V.write_wav(path, x)
            return path.read_bytes()

        t.eq(refused(lambda: imports.check(b"not a sound")), "unreadable", "a file that is not sound is refused")
        t.eq(refused(lambda: imports.check(upload(_talk(np, 150, 4)))), "too_short", "4 seconds is too short")
        got = imports.check(upload(_talk(np, 150, 20)))
        t.ok(got["seconds"] >= 8 and not got["warnings"], "one clear voice gives a preview, no warning", str(got))
        t.ok(imports.preview(got["id"])[:4] == b"RIFF", "the preview can be heard before saving")
        t.eq([p.name for p in (folder / "imported" / "_pending" / got["id"]).iterdir()], ["preview.wav"],
             "the uploaded file itself is not kept")
        two = imports.check(upload(np.concatenate([_talk(np, 130, 20), _talk(np, 250, 10)])))
        t.ok("two_voices" in two["warnings"], "a second pitch is warned about", str(two))
        noisy = imports.check(upload(_talk(np, 150, 20, hum=0.05)))
        t.ok("noisy" in noisy["warnings"], "a sound behind the voice is warned about", str(noisy))

        got = imports.check(upload(_talk(np, 150, 20)))
        args = (got["id"], "ลุงใจดี", "Somchai", "male")
        t.eq(refused(lambda: imports.save(*args, False)), "no_consent", "not saved without the tick")
        t.eq(refused(lambda: imports.save(*args, "yes")), "no_consent", "only a real tick counts")
        t.eq(refused(lambda: imports.save(got["id"], "x", " ", "male", True)), "need_names", "the owner is named")
        ident = imports.save(*args, True, today="2026-12-25")
        kept = json.loads((folder / "imported" / ident / "voice.json").read_text(encoding="utf-8"))
        t.eq((kept["owner"], kept["date"], kept["consent"]), ("Somchai", "2026-12-25", True),
             "the owner's name and the date are recorded")
        t.ok("speaker" not in imports.listing()[0], "the list never sends the speaker numbers")
        entry = V.people(folder)["import-" + ident]
        t.eq((entry["gender"], len(entry["speaker"])), ("male", 32), "it becomes a saved voice")
        t.eq(refused(lambda: imports.delete("../..")), "not_found", "a path is not an id")
        imports.delete(ident)
        t.ok(not (folder / "imported" / ident).exists() and not V.people(folder), "delete removes sound and voice")


def _waiting(V, imports):
    """A checked file waiting to be saved, made without ffmpeg."""
    import numpy as np
    ident = "0123456789ab"
    place = imports.root / "_pending" / ident
    place.mkdir(parents=True, exist_ok=True)
    V.write_wav(place / "preview.wav", np.zeros(1600, dtype="float32"))
    return ident


def stored(t, V, json):
    """Save, list, use and delete need no sound tools."""
    with tempfile.TemporaryDirectory() as tmp:
        imports = V.Imports(Path(tmp), tokenize=lambda place: [1, 2])
        ident = imports.save(_waiting(V, imports), "a", "b", "female", True, today="2026-12-25")
        t.eq([v["id"] for v in imports.listing()], [ident], "a saved voice is listed without ffmpeg")
        t.ok("import-" + ident in V.people(Path(tmp)), "and is offered as a voice")
        imports.delete(ident)
        t.eq(imports.listing(), [], "and can be deleted")


def over_hub(t, json):
    """The hub's door to the import: this PC, this hub's own pages, a login and a size limit."""
    import http.client
    import os

    base, _main = F.start_hub()
    port = int(base.rsplit(":", 1)[1])

    def post(headers, body=b"x"):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        try:
            c.putrequest("POST", "/api/voice/import?step=check")
            for k, v in dict({"Content-Length": str(len(body))}, **headers).items():
                c.putheader(k, v)
            c.endheaders()
            c.send(body)
            r = c.getresponse()
            return r.status, json.loads(r.read() or b"{}")
        finally:
            c.close()

    status, got = post({})
    t.eq(status, 401, "the hub asks for a login first")
    cookie = {"Cookie": F.login(base)}
    status, got = post(dict(cookie, Origin="http://evil.example"))
    t.eq((status, got.get("code")), (403, "this_pc_only"), "another website cannot add a voice")
    status, got = post(dict(cookie, **{"Content-Length": str(64 * 1048576 + 1)}), b"")
    t.eq((status, got.get("code")), (400, "too_big"), "a file over 64 MB is refused before it is read")
    with tempfile.TemporaryDirectory(prefix="qc_far_") as tmp:
        far = Path(tmp) / "voice.json"
        far.write_text(json.dumps({"service": "http://192.0.2.7:8767"}), encoding="utf-8")
        old = os.environ.get("MICE_VOICE_CONFIG")
        os.environ["MICE_VOICE_CONFIG"] = str(far)
        try:
            status, got = post(cookie)
        finally:
            os.environ.pop("MICE_VOICE_CONFIG")
            if old is not None:
                os.environ["MICE_VOICE_CONFIG"] = old
    t.eq((status, got.get("code")), (403, "this_pc_only"), "a voice file never goes to a helper on another computer")


def review_fixes(t, V, np):
    """What an independent review found: clipping, the temporary copy, the far helper."""
    x = np.zeros(int(V.RATE * 2), dtype="float32")
    x[:V.RATE] = _talk(np, 200, 1.0)
    x = np.clip(x * 8, -1, 1) * 0.9          # clipped in the file, then made quieter by the gain
    try:
        V.choose([(0.0, 1.0)], x, 0.99 * 0.9)
        t.ok(False, "a clipped part is left out", "it was kept")
    except V.Refused as e:
        t.eq(str(e), "no_speech", "a clipped part is left out after the level is changed")
    made = (F.CODE / "apps" / "voice" / "voice_import.py").read_text(encoding="utf-8")
    t.contains(made, "TMP=tmp, TEMP=tmp", "the voice maker keeps its copy inside the waiting folder")
    service = (F.CODE / "apps" / "voice" / "service.py").read_text(encoding="utf-8")
    t.ok("    @guarded\n    def do_POST" not in service, "a long import does not hold the character lock")


def over_http(t, V, np, json):
    """The real helper's HTTP door: save, wiring into the voices, delete, default."""
    import importlib.util
    import threading
    import urllib.error
    import urllib.request
    from http.server import ThreadingHTTPServer

    spec = importlib.util.spec_from_file_location("qc_import_service", F.CODE / "apps" / "voice" / "service.py")
    svc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svc)
    with tempfile.TemporaryDirectory(prefix="qc_import_") as tmp:
        root = Path(tmp)
        config, faq = root / "voice.json", root / "qa.json"
        config.write_text(json.dumps({"tts": {"enabled": False}, "stt": {"enabled": False},
                                      "llm": {"enabled": False}, "face": {"on": False},
                                      "presence": {"on": False}}), encoding="utf-8")
        faq.write_text('{"faqs": []}', encoding="utf-8")
        brain = svc.Brain(config, faq)
        brain.enable_profiles()

        class Handler(svc.VoiceHandler):
            def log_message(self, *args):
                pass

            def imports(self):
                return svc.voice_import.Imports(self.brain.user_voice_folder(), tokenize=lambda place: [1, 2])

        Handler.brain = brain
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d" % server.server_port

        def call(path, body=None, headers=None):
            data = None if body is None else json.dumps(body).encode()
            req = urllib.request.Request(url + path, data=data, headers=headers or {})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())

        try:
            imports = V.Imports(brain.user_voice_folder())
            args = {"id": _waiting(V, imports), "name": "a", "owner": "b", "gender": "male", "consent": True}
            t.eq(call("/import?step=save", args, {"Origin": "http://evil.example"})[0], 403,
                 "a web page cannot reach the helper directly")
            status, got = call("/import?step=save", args)
            t.eq(status, 200, "saved through the helper")
            t.ok("import-" + str(got.get("id")) in brain.people().get("people", {}),
                 "the helper offers the added voice", str(got))
            t.eq(len(call("/import")[1]["voices"]), 1, "it is listed")
            added = "person:import-" + str(got.get("id"))
            brain.cfg["tts"]["voices"] = {"th": "th-TH-NiwatNeural"}
            t.ok(added in [v["name"] for v in brain.voices_by_lang().get("th", [])],
                 "the added voice is in the Thai voice list", str(brain.voices_by_lang().get("th"))[:120])
            brain.cfg["tts"]["oneVoice"] = added
            t.eq(brain.resolve_voice("th")[1], added, "and can be chosen")
            brain.active_scenario = lambda: {"voice": "person:import-000000000000"}
            t.eq(brain.resolve_voice("th")[1], added, "an event naming a deleted voice leaves the chosen one")
            del brain.active_scenario
            t.eq(call("/import?step=delete", {"id": got.get("id")})[0], 200, "and deleted")
            t.eq(brain.resolve_voice("th")[1], "th-TH-NiwatNeural",
                 "a deleted voice that was chosen gives way to the voice for the language")
            brain.cfg["tts"]["voices"] = {"th": added}
            brain.cfg["tts"]["oneVoice"] = ""
            t.eq(brain.resolve_voice("th")[1], "th-TH-PremwadeeNeural", "also when the language list names it")
            store = brain.profiles
            waiting = store.folder(store.active) / "voice" / "imported" / "_pending" / "0123456789ab"
            waiting.mkdir(parents=True)
            (waiting / "preview.wav").write_bytes(b"not saved yet")
            made = store.create("qc copy", store.active)
            t.ok(not list(store.folder(made).rglob("_pending")), "a copied character gets no unsaved voice file")
            store.write(store.root / "active.json", {"name": "default"})
            status, got = call("/import?step=delete", {"id": "0123456789ab"})
            t.eq((status, got.get("code")), (409, "default_character"), "the default character is never written")
        finally:
            server.shutdown()
            server.server_close()
