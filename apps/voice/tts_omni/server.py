"""The robot's own Thai voice, made on this PC by OmniVoice (user 2026-12-26).

The owner picked this voice by ear (*เอาเป็น default แบบนี้ได้ไหม*). OmniVoice
(k2-fsa/OmniVoice) copies the voice of one reference clip; its weights are
CC BY-NC: non-commercial use only. The reference clip is a SYNTHETIC voice.

Runs in its OWN venv (.local/tts_omni/venv). Nothing here is in git except this
code: venv, model and reference clip stay in .local (public repo, and not under
apps/: every file there is served to the WiFi with no login). Setup on another
PC: README.md beside this file.

    POST /speak {"text", "speed"?, "steps"?, "seed"?} -> audio/wav
    GET  /health

One line is made, then CHECKED (the voice did not change sex or squeak, the
last word is not cut off, no hole inside a phrase). A failed check makes the
line again with the next seed; the best take is sent. A hole left in the best
take is closed up, so a phrase is never sent split in two. A best take that is still
the wrong voice or cut off is refused (422), so it is never played or cached.

    POST /quit -> close and free the graphics memory
"""
import argparse
import hashlib
import io
import json
import re
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
NEEDS_MIB = 3400          # measured 2026-12-26: about 3.2 GB while speaking
RATE = 24000
STEPS = (8, 32)            # fewer is faster; under 8 the voice breaks up
SPEED = (0.8, 1.5)
TRIES = 4
BROKEN = {"voice", "cut"}  # a best take with one of these is not sent: another voice speaks
# Voice asks a helper made from older code to quit (it outlives a restart of Voice).
CODE_STAMP = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:12]


def level(x, win):
    return np.array([np.sqrt((x[i:i + win] ** 2).mean()) for i in range(0, max(1, len(x) - win + 1), win)])


def pitches(x, rate=RATE):
    """Pitch of each voiced 40 ms frame (autocorrelation)."""
    n, hop, out = int(0.04 * rate), int(0.02 * rate), []
    peak = np.abs(x).max() or 1.0
    lo, hi = rate // 500, rate // 70
    for i in range(0, len(x) - n, hop):
        f = x[i:i + n] - x[i:i + n].mean()
        if np.sqrt((f ** 2).mean()) < 0.03 * peak:
            continue
        spec = np.fft.rfft(f, 2 * n)
        ac = np.fft.irfft(spec * np.conj(spec))[:n]
        if ac[0] <= 0:
            continue
        seg = ac[lo:hi] / ac[0]
        best = seg.max()
        if best < 0.45:
            continue
        # the first peak near the best one, so an octave below is not picked
        k = next((j for j in range(1, len(seg) - 1)
                  if seg[j] >= 0.85 * best and seg[j - 1] <= seg[j] >= seg[j + 1]), int(seg.argmax()))
        out.append((i / rate, rate / (lo + k)))
    return out


def pitch(x):
    """(middle pitch, lowest one-second stretch). (0, 0) = no voice heard."""
    track = pitches(x)
    if not track:
        return 0.0, 0.0
    t, f = np.array(track).T
    windows = [np.median(f[(t >= s) & (t < s + 1)]) for s in np.arange(0, t.max() + 0.01, 0.5)
               if ((t >= s) & (t < s + 1)).sum() >= 8]
    return float(np.median(f)), float(min(windows or [np.median(f)]))


def tail_db(x):
    """Loudness of the last 40 ms against the peak. High = cut off mid-word."""
    last = x[-int(0.04 * RATE):]
    return float(20 * np.log10((np.sqrt((last ** 2).mean()) + 1e-9) / (np.abs(x).max() + 1e-9)))


def hole(x):
    """Longest quiet stretch in seconds between the first and last sound."""
    e = level(x, int(0.01 * RATE))
    loud = np.nonzero(e > np.abs(x).max() * 10 ** (-35 / 20))[0]
    return (int(np.diff(loud).max()) - 1) * 0.01 if len(loud) > 1 else 0.0


def hole_limit(text):
    """The longest pause in seconds a line may have."""
    return 0.45 if " " in text.strip() else 0.15


def faults(x, text, voice):
    """What is wrong with this take (empty = good). `voice` = the reference's
    (pitch, lowest stretch). A space in Thai text is a breath, so a longer hole
    is fine there; without one the words must run together (user 2026-12-26:
    "เยี่ยมชม" came out as two words)."""
    mid, low = pitch(x)
    out = []
    if not (0.77 * voice[0] <= mid <= 1.25 * voice[0] and low >= 0.68 * voice[0]):
        out.append("voice")
    if tail_db(x) > -40:
        out.append("cut")
    if hole(x) > hole_limit(text):
        out.append("hole")
    return out


def close_holes(x, limit, keep):
    """Shorten every quiet stretch longer than `limit` seconds to `keep`."""
    w = int(0.01 * RATE)
    loud = np.nonzero(level(x, w) > np.abs(x).max() * 10 ** (-35 / 20))[0]
    parts, start = [], 0
    for a, b in zip(loud[:-1], loud[1:]):
        if (b - a - 1) * 0.01 > limit:
            half = int(keep / 2 * RATE)
            parts.append(x[start:(a + 1) * w + half])
            start = b * w - half
    parts.append(x[start:])
    return np.concatenate(parts)


def trim(x):
    """Silent edges off, keeping 0.25 s after the last sound, short fades."""
    win = int(0.02 * RATE)
    loud = np.nonzero(level(x, win) > np.abs(x).max() * 10 ** (-45 / 20))[0]
    if not len(loud):
        return x
    y = x[max(0, loud[0] * win - int(0.1 * RATE)):(loud[-1] + 1) * win + int(0.25 * RATE)].copy()
    k = min(int(0.02 * RATE), len(y) // 2)
    y[:k] *= np.linspace(0, 1, k)
    y[-k:] *= np.linspace(1, 0, k)
    return np.concatenate([y, np.zeros(int(0.15 * RATE), dtype=y.dtype)])


def best_take(make, text, voice, seed):
    """make(seed, extra seconds) -> samples. Returns (samples, faults, tries)."""
    extra, best = (0.25 if len(text) < 16 else 0.45), None
    for i in range(TRIES):
        x = make(seed + i, extra)
        bad = faults(x, text, voice)
        rank = lambda faulty: (bool(BROKEN & set(faulty)), len(faulty))
        if best is None or rank(bad) < rank(best[1]):
            best = (x, bad)
        if not bad:
            break
        if "cut" in bad:
            extra += 0.3
    return best[0], best[1], i + 1


def to_wav(x):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def load(runtime, device_name):
    import soundfile
    import torch
    from omnivoice import OmniVoice
    sys.path.insert(0, str(HERE.parent))
    from resources import VoiceResources
    resources = VoiceResources(HERE.parents[2])
    budget, _memory = resources.torch_plan(torch)
    picked = resources.pick_device(budget, device_name)
    if not picked.startswith("cuda"):
        # 6 to 14 s a line on the CPU (measured 2026-12-26): another voice must speak.
        raise MemoryError("OmniVoice needs a graphics card")
    # Its own number, not a key in resource_policy.json: that file is read by the
    # whole Hub and refuses any key it does not know.
    free = next((g["budgetMiB"] for g in budget["gpus"] if picked == "cuda:%s" % g["index"]), 0)
    if free < NEEDS_MIB:
        raise MemoryError("OmniVoice needs %d MiB of free video memory, %d is free for it" % (NEEDS_MIB, free))
    ref, said = runtime / "reference.wav", (runtime / "reference.txt").read_text(encoding="utf-8").strip()
    model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=picked, dtype=torch.float16)
    resources.mark("tts:omni", budget, picked)
    prompt = model.create_voice_clone_prompt(ref_audio=str(ref), ref_text=said)
    wav = soundfile.read(str(ref), dtype="float32")
    assert wav[1] == RATE, "the reference clip must be %d Hz" % RATE
    return {"torch": torch, "model": model, "prompt": prompt, "device": picked, "voice": pitch(wav[0])}


# OmniVoice reads the repeat mark ๆ as nothing: ดีๆ came out as ดี in 4 of 4
# takes, ดีดี was said in full (2026-12-27). Thai has no spaces, so the word
# to repeat is looked up here; a word not on the list keeps its mark.
REPEATED = sorted("""ดี ใกล้ ไกล ข้าง ช้า เร็ว เบา ดัง จริง มาก น้อย นาน บ่อย เล่น ต่าง อื่น สั้น ยาว
    ง่าย ยาก เรื่อย ค่อย สวย เด็ก พี่ น้อง เพื่อน ลุง ป้า ใหญ่ เล็ก สูง ใหม่ เก่า สด ร้อน เย็น เงียบ
    แรก หลัง สบาย คล้าย เฉย ตรง ชัด ทุก คน วัน อย่าง ลึก กลาง แถว ริม รอบ พวก ไป มา""".split(), key=len, reverse=True)


def say_repeats(text):
    """ดีๆ -> ดีดี, for the words we know."""
    return re.sub("(%s) ?ๆ" % "|".join(REPEATED), r"\1\1", text)


def say_name(text):
    """The robot's name with its last s: มายซ์ lost it and was heard right in 8 of
    48 clips, ไมซ์ส์ in 39 of 48 (docs/experiments/experiment-records.md, 2026-12-27)."""
    return re.sub("(?:มายซ์|ไมซ์)(?!ส์)", "ไมซ์ส์", text)


DIGITS = "ศูนย์ หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า".split()


def number_words(n):
    """21 -> ยี่สิบเอ็ด. Up to 9,999,999."""
    out = ""
    for size, unit in ((1000000, "ล้าน"), (100000, "แสน"), (10000, "หมื่น"), (1000, "พัน"), (100, "ร้อย"), (10, "สิบ")):
        d, rest = n // size, n % size
        if d:
            out += ({1: "", 2: "ยี่"}.get(d, DIGITS[d]) if size == 10 else DIGITS[d]) + unit
        n = rest
    return out + ("เอ็ด" if n == 1 and out else DIGITS[n] if n or not out else "")


def say_numbers(text):
    """Digits in a Thai line -> Thai words: the model read "Welcome2024" wrong in
    4 of 4 takes and the same number in words right in 4 of 4 (2026-12-27).
    A code (letters or 0 in front, dashes, very long) is said digit by digit."""
    if not re.search("[ก-๙]", text):
        return text
    each = lambda s: "".join(DIGITS[int(c)] for c in s if c.isdigit())
    text = re.sub(r"[0-9]+(?:-[0-9]+){2,}|0[0-9]+-[0-9]+", lambda m: " ".join(each(p) for p in m[0].split("-")), text)
    text = re.sub(r"(?<=[A-Za-z])[0-9]+", lambda m: " " + each(m[0]), text)
    text = re.sub(r"\b([01]?[0-9]|2[0-4])(?::([0-5][0-9])(?: ?น\.)?|\.([0-5][0-9]) ?น\.)", lambda m: number_words(int(m[1])) + "นาฬิกา"
                  + (number_words(int(m[2] or m[3])) + "นาที" if int(m[2] or m[3]) else ""), text)
    text = re.sub(r"(?<=[0-9]),(?=[0-9]{3})", "", text)
    text = re.sub(r"([0-9])\.([0-9]+)", lambda m: m[1] + "จุด" + each(m[2]), text)
    return re.sub(r"[0-9]+", lambda m: each(m[0]) if len(m[0]) > 7 or (m[0][0] == "0" and len(m[0]) > 1)
                  else number_words(int(m[0])), text)


def say_latin(text, path=HERE.parents[2] / "config" / "voice_latin.json"):
    """English words in a Thai line -> Thai sounds: with Latin letters the voice
    came out male (config/voice_latin.json says what was measured)."""
    if not re.search("[ก-๙]", text):
        return text
    try:
        table = json.loads("".join(l for l in path.read_text(encoding="utf-8").splitlines(True)
                                   if not l.lstrip().startswith("//")))
    except (OSError, ValueError):
        return text                     # no list: the line is said as written

    words = {k.lower(): v for k, v in table["words"].items()}

    def thai(m):
        word = m[0].lower()
        if word in words:
            return words[word]
        if len(word) <= 3 and (m[0].isupper() or len(word) == 1):   # a code: A, B, ATM
            return " ".join(table["letters"][c] for c in word)
        return m[0]
    return re.sub("[A-Za-z]+(?:-[A-Za-z]+)*", thai, text)


def speak(S, text, speed, steps, seed):
    text = say_latin(say_numbers(say_repeats(say_name(text))))
    torch, model, prompt = S["torch"], S["model"], S["prompt"]
    guess = (model._estimate_target_tokens(text, prompt.ref_text, prompt.ref_audio_tokens.shape[-1])
             / model.audio_tokenizer.config.frame_rate)

    def make(s, extra):
        torch.manual_seed(s)                 # the same line sounds the same next time
        # Our own length and no post-processing: the model's own trim and fade
        # cut the last word off (measured 2026-12-26).
        return np.asarray(model.generate(
            text=text, language="th", voice_clone_prompt=prompt, num_step=steps,
            duration=guess / speed + extra, postprocess_output=False, pad_duration=0.0,
            fade_duration=0.0)[0], dtype="float32").squeeze()

    x, bad, tries = best_take(make, text, S["voice"], seed)
    if "hole" in bad:
        x = close_holes(x, hole_limit(text), 0.3 if " " in text.strip() else 0.08)
    return trim(x), bad, tries


class Handler(BaseHTTPRequestHandler):
    S, lock, cfg = None, threading.Lock(), {}

    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _from_a_web_page(self):
        """No password here, so a page open on this PC must not reach it: every
        browser request carries Origin or Sec-Fetch-*, and a DNS-rebinding page
        names its own host in Host."""
        host = (self.headers.get("Host") or "").strip().rsplit(":", 1)[0].lower()
        if (self.headers.get("Origin") or host not in ("", "127.0.0.1", "localhost")
                or any(k.lower().startswith("sec-fetch-") for k in self.headers.keys())):
            # Windows cuts the line when a reply is sent with the body unread.
            n = self.headers.get("Content-Length") or "0"
            self.rfile.read(min(int(n), 64 * 1024) if n.isdigit() else 0)
            self._json({"ok": False, "error": "a web page cannot use this helper"}, 403)
            return True
        return False

    def do_GET(self):                                 # noqa: N802
        if self._from_a_web_page():
            return
        if self.path.rstrip("/") == "/health":
            return self._json({"ok": True, "service": "tts-omni", "device": self.S["device"],
                               "code": CODE_STAMP})
        self._json({"ok": False, "error": "unknown address"}, 404)

    def do_POST(self):                                # noqa: N802
        if self._from_a_web_page():
            return
        if self.path.rstrip("/") == "/quit":
            self._json({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path.rstrip("/") != "/speak":
            return self._json({"ok": False, "error": "unknown address"}, 404)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 64 * 1024:
                return self._json({"ok": False, "error": "that text is too long to speak"}, 400)
            req = json.loads(self.rfile.read(n).decode("utf-8")) if n else {}
            text = str(req.get("text") or "").strip()
            speed = min(SPEED[1], max(SPEED[0], float(req.get("speed") or self.cfg["speed"])))
            steps = min(STEPS[1], max(STEPS[0], int(req.get("steps") or self.cfg["steps"])))
            seed = int(req.get("seed") or int(hashlib.md5(text.encode()).hexdigest()[:8], 16))
        except (ValueError, TypeError, AttributeError):
            return self._json({"ok": False, "error": "that request was not readable"}, 400)
        if not text:
            return self._json({"ok": False, "error": "there was nothing to speak"}, 400)
        t0 = time.time()
        try:
            with self.lock:                           # one GPU job at a time
                x, bad, tries = speak(self.S, text, speed, steps, seed)
        except RuntimeError as exc:                   # graphics memory taken by someone else
            return self._json({"ok": False, "error": "it could not make that line: %s" % exc}, 503)
        if BROKEN & set(bad):
            return self._json({"ok": False, "error": "no take passed the check: %s" % ", ".join(bad)}, 422)
        wav = to_wav(x)
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(wav)))
        self.send_header("X-Seconds", "%.3f" % (time.time() - t0))
        self.send_header("X-Tries", str(tries))
        self.send_header("X-Faults", ",".join(bad))
        self.end_headers()
        self.wfile.write(wav)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--runtime", default=str(HERE.parents[2] / ".local" / "tts_omni"))
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--steps", type=int, default=12)
    a = ap.parse_args()
    Handler.cfg = {"speed": a.speed, "steps": a.steps}
    Handler.S = load(Path(a.runtime), a.device)
    speak(Handler.S, "สวัสดีค่ะ", a.speed, a.steps, 1)     # first line pays the warm-up, not a visitor
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print("[tts-omni] ready on 127.0.0.1:%d (%s)" % (a.port, Handler.S["device"]), flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
