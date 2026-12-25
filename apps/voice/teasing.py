"""Prepared teasing lines for small talk (2026-12-25).

The lines and the words that pick them are DATA in config/voice_teasing.json.
Pure functions, so they can be tested alone (qc/checks/check_voice_teasing.py);
service.py decides when to ask.
"""
import random
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
PATH = CODE / "config" / "voice_teasing.json"
sys.path.insert(0, str(CODE / "tools"))
import registry                                      # noqa: E402

_cache = {"mtime": None, "data": {}}


def table(path=None):
    """The lines file, read again when it changes. A broken file = no lines."""
    p = Path(path) if path else PATH
    try:
        m = p.stat().st_mtime
    except OSError:
        return {}
    if _cache["mtime"] != (p, m):
        try:
            data = registry.load(p) or {}
        except (OSError, ValueError):
            data = {}
        _cache.update(mtime=(p, m), data=data)
    return _cache["data"]


def topic_of(text, data=None):
    """The small-talk topic `text` belongs to, or None (then ask as usual)."""
    data = table() if data is None else data
    said = re.sub(r"\s+", "", text or "").lower()
    if not said or len(said) > int(data.get("maxChars") or 45):
        return None
    if any(w.lower() in said for w in data.get("never") or []):
        return None
    for topic in data.get("topics") or []:
        # thanks / bye open or close longer sentences, so they keep a short limit
        if len(said) > int(topic.get("maxChars") or len(said)):
            continue
        if any(w.lower() in said for w in topic.get("match") or []):
            return topic
    return None


def gesture_for(text, data=None):
    """The arm gesture of `text`'s topic (config/gestures.json), or ""."""
    return str((topic_of(text, data) or {}).get("gesture") or "")


def line_for(topic, me, end, name="", last=None, choose=random.choice):
    """One line of `topic` in this voice's words, never the same twice running.
    `last` is a dict the caller keeps: topic id -> the line said last."""
    lines = list(topic.get("lines") or [])
    if not lines:
        return ""
    last = {} if last is None else last
    fresh = [x for x in lines if x != last.get(topic.get("id"))] or lines
    line = choose(fresh)
    last[topic.get("id")] = line
    ask = "คะ" if end == "ค่ะ" else end
    name = (" %s " % name) if name else ""
    out = (line.replace("{me}", me).replace("{end}", end)
           .replace("{q}", ask).replace("{name}", name))
    return re.sub(r"\s+", " ", out).strip()
