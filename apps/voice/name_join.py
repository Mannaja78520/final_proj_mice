"""Join the sound of a visitor's name to an answer already made."""
import array
import io
import math
import wave


def split_name(text, words):
    if not text or not words:
        return None
    parts = text.split(None, 1)
    if len(parts) != 2 or not parts[1].strip():
        return None
    return (parts[0], parts[1].strip()) if any(parts[0].startswith(w) for w in words) else None


def _read(data):
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                return None
            return array.array("h", w.readframes(w.getnframes())), w.getframerate()
    except Exception:
        return None


def _level(samples, rate):
    size = max(1, round(rate * 0.02))
    rms = [math.sqrt(sum(s * s for s in samples[i:i + size]) / size)
           for i in range(0, len(samples) - size + 1, size)]
    if not rms:
        return 0.0
    top = max(rms)
    good = sorted(r for r in rms if r > 0.1 * top)
    return good[len(good) // 2] if good else 0.0


def _cut(samples, rate, pre, post):
    peak = max(abs(s) for s in samples) if samples else 0
    if not peak:
        return None
    loud = [i for i, s in enumerate(samples) if abs(s) > 0.01 * peak]
    if not loud:
        return None
    return samples[max(0, loud[0] - round(pre * rate)):min(len(samples), loud[-1] + 1 + round(post * rate))]


def join(head_wav, rest_wav, gap=0.06):
    head, rest = _read(head_wav), _read(rest_wav)
    if not head or not rest or head[1] != rest[1]:
        return None
    head_samples, rate = head
    rest_samples = rest[0]
    head_cut = _cut(head_samples, rate, 0.1, 0.06)
    rest_cut = _cut(rest_samples, rate, 0.02, 0.4)
    if not head_cut or not rest_cut:
        return None
    level = _level(rest_samples, rate)
    head_level = _level(head_samples, rate)
    if not level or not head_level:
        return None
    factor = level / head_level
    scaled = array.array("h", [max(-32768, min(32767, round(s * factor))) for s in head_cut])
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(scaled.tobytes() + array.array("h", [0] * round(gap * rate)).tobytes() + rest_cut.tobytes())
    return out.getvalue()
