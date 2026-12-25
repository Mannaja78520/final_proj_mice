"""Add a saved voice from a sound file (Voice page, signed-in people only).

check(bytes) turns any file ffmpeg can read into a preview of the parts that will
be learned from, with warnings. save(...) needs the person's own tick that the
voice is theirs or its owner allowed it, then makes the speaker numbers with
apps/voice/tts_spark/speaker.py. delete(id) removes one.

Everything stays in the character's `voice/imported/` folder on this PC (.local,
never in Git, never in the exe). The uploaded file itself is deleted as soon as
the preview is cut.

The "one voice" and "music behind it" warnings are simple measurements (voice
pitch, loudness between words), not proof. The person listens and decides.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1]
sys.path.insert(0, str(CODE / "tools"))

RATE = 16000
MOST_BYTES = 64 * 1048576
MOST_SECONDS = 900          # only this much of a long file is read
LEAST_SPEECH = 8.0          # seconds of clear speech needed
MOST_REFERENCE = 30.0       # the voice model reads at most this much
PAUSE = 0.3
LONGEST_PART = 8.0
SPLIT_GAP = 1.08          # nothing is spoken between the two groups this far apart
SPLIT_MEANS = 1.18        # and their average pitches differ this much
QUIET_GAP_DB = 25           # speech must stand this far above the gaps
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Refused(ValueError):
    """A plain reason code the page translates."""


def decode(path):
    """Any sound or video file -> mono float32 at RATE. Local files only: a
    playlist inside an upload must not make ffmpeg fetch from the network."""
    import numpy as np
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-i", str(path),
             "-vn", "-t", str(MOST_SECONDS), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
            capture_output=True, check=True, timeout=300, creationflags=NO_WINDOW).stdout
    except FileNotFoundError:
        raise Refused("no_ffmpeg")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise Refused("unreadable")
    return np.frombuffer(raw, dtype="<f4").copy()


def pitch(x):
    """Median speaking pitch in Hz, or 0 when too little of it has a clear pitch."""
    import numpy as np
    size, step = int(RATE * 0.04), int(RATE * 0.02)
    low, high = RATE // 400, RATE // 60
    found = []
    loud = np.sqrt(np.mean(x ** 2) + 1e-12)
    for at in range(0, len(x) - size, step):
        frame = x[at:at + size] - x[at:at + size].mean()
        if np.sqrt(np.mean(frame ** 2)) < 0.5 * loud:
            continue
        spectrum = np.fft.rfft(frame, size * 2)
        same = np.fft.irfft(spectrum * np.conj(spectrum))[:size]
        if same[0] <= 0:
            continue
        span = same[low:high] / same[0]
        best = span.max()
        if best < 0.4:
            continue
        # the shortest repeat that is nearly as good, so a pitch is not halved
        lag = low + int(np.argmax(span >= 0.9 * best))
        while lag + 1 < high and same[lag + 1] > same[lag]:
            lag += 1
        found.append(RATE / lag)
    return float(np.median(found)) if len(found) >= 10 else 0.0


def gap_db(x):
    """How far the words stand above the quiet between them."""
    import numpy as np
    n = int(RATE * 0.05)
    frames = x[:len(x) // n * n].reshape(-1, n)
    if not len(frames):
        return 0.0
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-7)
    return float(np.percentile(db, 90) - np.percentile(db, 8))


def clips_of(wav, x):
    """[(start, end)] of each stretch of speech between two quiet gaps (cut with
    config/voice_clips.json `cut`). Short stretches are not joined, so one clip
    seldom holds two people."""
    import voice_clips
    cut = voice_clips.settings()["cut"]
    total = len(x) / RATE
    out = []
    for start, end in voice_clips.speech_runs(voice_clips.silences(wav, cut["noiseDb"], cut["silenceSeconds"]), total):
        parts = int((end - start) // LONGEST_PART) + 1
        step = (end - start) / parts
        for k in range(parts):
            a, b = start + k * step, start + (k + 1) * step
            if b - a >= 0.6:
                out.append((max(0.0, a - (cut["leadSeconds"] if k == 0 else 0)),
                            min(total, b + (cut["tailSeconds"] if k == parts - 1 else 0))))
    return out


def one_voice(heard):
    """The [(start, end, hz)] of one voice. While the pitches fall into two groups
    with a clear gap between them, the group that talks more stays. Two people
    with nearly the same pitch look like one: the person has to listen."""
    import numpy as np
    kept = sorted(heard, key=lambda c: c[2])
    while True:
        best = None
        for k in range(1, len(kept)):
            low, high = kept[:k], kept[k:]
            if high[0][2] / low[-1][2] < SPLIT_GAP:
                continue
            w = [[e - s for s, e, _ in g] for g in (low, high)]
            means = [np.average([c[2] for c in g], weights=v) for g, v in zip((low, high), w)]
            apart = means[1] / means[0]
            score = sum(w[0]) * sum(w[1]) * (means[1] - means[0]) ** 2
            if apart >= SPLIT_MEANS and (best is None or score > best[0]):
                best = (score, max((low, high), key=lambda g: sum(e - s for s, e, _ in g)))
        if best is None:
            return sorted(kept)
        kept = best[1]


def choose(clips, x, full=0.99):
    """`full` is the level that was full scale in the file, before it was made louder or quieter.
    The clips of the voice heard most, and the warnings. Pure apart from numpy."""
    import numpy as np
    heard = []
    for start, end in clips:
        part = x[int(start * RATE):int(end * RATE)]
        if len(part) and np.mean(np.abs(part) > full) < 0.001:       # no clipped parts
            hz = pitch(part)
            if hz:
                heard.append((start, end, hz))
    if not heard:
        raise Refused("no_speech")
    seconds = [e - s for s, e, _ in heard]
    kept = one_voice(heard)
    warnings = []
    if sum(e - s for s, e, _ in kept) < 0.8 * sum(seconds):
        warnings.append("two_voices")
    if gap_db(x) < QUIET_GAP_DB:
        warnings.append("noisy")
    used, total = [], 0.0
    for start, end, _ in kept:
        if total + (end - start) > MOST_REFERENCE:
            continue
        used.append((start, end))
        total += end - start + PAUSE
    if total < LEAST_SPEECH:
        raise Refused("too_short")
    return used, warnings


def write_wav(path, x):
    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


class Imports:
    def __init__(self, folder, tokenize=None):
        """`folder` is the character's voice/ folder."""
        self.root = Path(folder) / "imported"
        self.tokenize = tokenize or self._spark

    def _dir(self, ident, pending=False):
        ident = str(ident or "")
        if len(ident) != 12 or any(c not in "0123456789abcdef" for c in ident):
            raise Refused("not_found")
        return (self.root / "_pending" if pending else self.root) / ident

    def check(self, data):
        """The uploaded file -> {id, seconds, parts, warnings}; preview.wav waits to be saved."""
        import numpy as np
        if not data:
            raise Refused("unreadable")
        if len(data) > MOST_BYTES:
            raise Refused("too_big")
        shutil.rmtree(self.root / "_pending", ignore_errors=True)    # one waiting file at a time
        ident = uuid.uuid4().hex[:12]
        place = self._dir(ident, pending=True)
        place.mkdir(parents=True)
        try:
            with tempfile.TemporaryDirectory(dir=str(place)) as work:
                source = Path(work) / "upload.bin"
                source.write_bytes(data)
                x = decode(source)
                if len(x) < RATE:
                    raise Refused("too_short")
                gain = 0.9 / max(float(np.abs(x).max()), 0.05)        # a quiet file is not a silent one
                x = x * gain
                if float(np.abs(x).max()) < 0.05:
                    raise Refused("no_speech")
                whole = Path(work) / "whole.wav"
                write_wav(whole, x)
                used, warnings = choose(clips_of(whole, x), x, 0.99 * gain)
            gap = np.zeros(int(RATE * PAUSE), dtype="float32")
            joined = np.concatenate([p for s, e in used for p in (x[int(s * RATE):int(e * RATE)], gap)])
            write_wav(place / "preview.wav", joined[:int(RATE * MOST_REFERENCE)])
        except BaseException:
            shutil.rmtree(place, ignore_errors=True)
            raise
        return {"id": ident, "seconds": round(min(len(joined) / RATE, MOST_REFERENCE), 1),
                "parts": len(used), "warnings": warnings}

    def preview(self, ident):
        for pending in (True, False):
            path = self._dir(ident, pending) / "preview.wav"
            if path.is_file():
                return path.read_bytes()
        raise Refused("not_found")

    def _spark(self, place):
        runtime = CODE / ".local" / "tts_spark"
        python = next((p for p in (runtime / "venv" / "Scripts" / "python.exe", runtime / "venv" / "bin" / "python")
                       if p.is_file()), None)
        if not python:
            raise Refused("not_installed")
        out = place / "speaker.json"
        # its temporary copy of the voice stays in this folder, and goes even when the run is killed
        with tempfile.TemporaryDirectory(dir=str(place)) as tmp:
            done = subprocess.run([str(python), str(HERE / "tts_spark" / "speaker.py"), str(place),
                                   "--runtime", str(runtime), "--names", "preview.wav", "--out", str(out)],
                                  capture_output=True, text=True, timeout=600, creationflags=NO_WINDOW,
                                  env=dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp))
        if done.returncode or not out.is_file():
            raise Refused("make_failed")
        return json.loads(out.read_text(encoding="utf-8"))["speaker"]

    def save(self, ident, name, owner, gender, consent, today=None):
        name, owner = str(name or "").strip()[:60], str(owner or "").strip()[:60]
        if consent is not True:
            raise Refused("no_consent")          # only the person's own tick, never a default
        if not name or not owner:
            raise Refused("need_names")
        if gender not in ("female", "male"):
            raise Refused("need_gender")
        place = self._dir(ident, pending=True)
        if not (place / "preview.wav").is_file():
            raise Refused("not_found")
        tokens = self.tokenize(place)
        entry = {"says": name, "owner": owner, "gender": gender, "consent": True,
                 "date": today or datetime.date.today().isoformat(), "speaker": tokens}
        (place / "voice.json").write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        (place / "speaker.json").unlink(missing_ok=True)
        place.rename(self._dir(ident))
        return ident

    def delete(self, ident):
        place = self._dir(ident)
        if not (place / "voice.json").is_file():
            raise Refused("not_found")
        shutil.rmtree(place)

    def listing(self):
        """Saved voices without their speaker numbers."""
        return [{"id": i, "says": v["says"], "owner": v["owner"], "gender": v["gender"], "date": v.get("date", "")}
                for i, v in saved(self.root)]


def saved(root):
    """[(id, entry)] of every complete, consented voice under `root`."""
    found = []
    for path in sorted(Path(root).glob("*/voice.json")):
        try:
            v = json.loads(path.read_text(encoding="utf-8"))
            if v["consent"] is True and v["speaker"] and v["says"] and v["gender"] and v["owner"]:
                found.append((path.parent.name, v))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return found


BACKUP = {"female": "th-TH-PremwadeeNeural", "male": "th-TH-NiwatNeural"}


def people(folder):
    """The imported voices as entries of config/voice_people.json's `people`."""
    if folder is None:
        return {}
    return {"import-" + i: {"says": v["says"], "gender": v["gender"], "languages": ["th"],
                            "speaker": v["speaker"], "backup": BACKUP.get(v["gender"], "")}
            for i, v in saved(Path(folder) / "imported")}
