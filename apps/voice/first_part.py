"""The first sentence of a model answer, spoken while the model writes the rest.

Round 3 of the speed work (2026-12-01). A model answer used to be spoken only
after the model had written ALL of it: on the PC with the other apps running,
asking took 0.71 s median but 7.0 s p95 (2026-11-27 records), and the visitor
heard nothing until then. Now the model's words arrive as they are written
(providers._stream_text) and the first whole sentence goes to the page as soon
as the model has started the next one.

The answer is NOT changed by this. The sentence given early is the reply so
far put through the very same finishing steps as the whole reply (one
function, Answerer._finish), and it is given only when the words written after
it do not change it. The page checks the whole answer still starts with it;
if it ever does not, the page says the whole answer as before.
"""
import re
import threading
import time

# A sentence ends at . ! ? (and the CJK ones) or a line break - or, in Thai,
# which has no full stop, at a polite particle followed by a space.
_STOPS = r"[.!?。！？]"


def sentence_ends(text, particles=()):
    """Where each whole sentence ends, counting only those the next one has begun after."""
    ends = [_STOPS] + [re.escape(p) for p in sorted(particles or (), key=len, reverse=True) if p]
    return [m.end() for m in re.finditer("(?:%s)(?=\\s+\\S)|\\n(?=\\s*\\S)" % "|".join(ends), text or "")]


class FirstSentence:
    """Watches one reply being written and gives its first sentence once.

    `finish(raw)` -> the finished answer for these raw words, or None (the same
    steps the whole reply goes through); `voice_of(first)` -> (ok, voice): may
    it be said apart from the rest, and in which voice ("" = as /say picks);
    `give(text, voice)` is called at most once.
    """

    QUOTES = "\"'“‘«"

    def __init__(self, finish, give, particles=(), min_chars=6, voice_of=None):
        self.finish, self.give, self.voice_of = finish, give, voice_of or (lambda first: (True, ""))
        self.particles, self.min_chars = tuple(particles or ()), int(min_chars)
        self.given, self.over, self.looked = "", False, 0

    def feed(self, raw):
        if self.given or self.over:
            return
        raw = raw or ""
        # A reply wrapped whole in quotes loses them at the end (unquote_whole):
        # its first sentence would keep the opening one, so none is given early.
        if raw.lstrip()[:1] in self.QUOTES:
            return
        # A thinking model writes <think>...</think> first, and only a CLOSED
        # block is taken off (clean): no sentence counts until it is closed.
        start = 0
        if "<think>" in raw:
            if "</think>" not in raw:
                return
            start = raw.rindex("</think>") + len("</think>")
        # Looked at only when a sentence end is NEW: finishing runs every guard,
        # so it is not redone for every few letters the model writes.
        ends = [i for i in sentence_ends(raw, self.particles) if i > start]
        if len(ends) <= self.looked:
            return
        self.looked = len(ends)
        # The first end that leaves a sentence long enough ("Dr." is not one).
        for i in ends:
            first = self.finish(raw[:i])
            if first and len(first) >= self.min_chars:
                break
        else:
            return
        so_far = self.finish(raw)                  # more words must not change it
        if not so_far or not so_far.startswith(first) or len(so_far) <= len(first):
            return
        ok, voice = self.voice_of(first)
        self.over = True                           # the first sentence is settled either way
        if ok:
            self.given = first
            self.give(first, voice)


class FirstParts:
    """The first sentences waiting for their page, by the id the page chose.

    /ask (writing) and /first (the page waiting) may arrive in either order,
    so whichever comes first makes the slot. Slots are dropped after KEEP s.
    """

    KEEP = 120

    def __init__(self):
        # _guard, not _lock: this guards a dict, not the GPU (check_job_scheduler
        # reads a Voice "_lock" attribute as a GPU lock that skips the scheduler).
        self._guard = threading.Lock()
        self._slots = {}

    def _slot(self, rid):
        now = time.time()
        with self._guard:
            for k in [k for k, v in self._slots.items() if now - v["at"] > self.KEEP]:
                del self._slots[k]
            return self._slots.setdefault(rid, {"at": now, "text": "", "lang": "", "voice": "",
                                                "done": False, "ready": threading.Event()})

    def give(self, rid, text, lang="", voice=""):
        s = self._slot(rid)
        s.update(text=text, lang=lang, voice=voice)
        s["ready"].set()

    def close(self, rid):
        """The answer is finished: a page still waiting is told nothing came early."""
        s = self._slot(rid)
        s["done"] = True
        s["ready"].set()

    def given(self, rid):
        """(text, voice) given early for this answer; ("", "") when none."""
        with self._guard:
            s = self._slots.get(rid) or {}
        return s.get("text") or "", s.get("voice") or ""

    def wait(self, rid, timeout):
        s = self._slot(rid)
        s["ready"].wait(max(0.0, float(timeout)))
        if s["text"]:
            return {"ok": True, "text": s["text"], "lang": s["lang"], "voice": s["voice"]}
        return {"ok": False, "done": s["done"]}
