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
