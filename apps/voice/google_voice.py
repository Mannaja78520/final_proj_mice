"""Google AI Studio (Gemini) voices: the settings, what may be sent, and lines
made ahead of time (2026-12-25).

Nothing here is on by default. Three rules the owner set:
  * live speaking (sending a new line to Google while someone waits) is a
    switch, off until a signed-in person turns it on;
  * a registered visitor's name goes to Google only when names are switched on
    AND the person says the key is a paid one (Google may use free-tier text to
    improve its products); otherwise the name becomes "คุณพี่";
  * one conversation, one voice: when Google is the chosen speaker no other
    voice stands in, not even with the network down.
Only text is ever sent. Keys live in the key file (providers.py), not here.
"""
import hashlib
import re
import threading

# Name -> Google's one-word description (speech generation docs, read 2026-12-25).
VOICES = (
    ("Zephyr", "Bright"), ("Puck", "Upbeat"), ("Charon", "Informative"), ("Kore", "Firm"),
    ("Fenrir", "Excitable"), ("Leda", "Youthful"), ("Orus", "Firm"), ("Aoede", "Breezy"),
    ("Callirrhoe", "Easy-going"), ("Autonoe", "Bright"), ("Enceladus", "Breathy"),
    ("Iapetus", "Clear"), ("Umbriel", "Easy-going"), ("Algieba", "Smooth"),
    ("Despina", "Smooth"), ("Erinome", "Clear"), ("Algenib", "Gravelly"),
    ("Rasalgethi", "Informative"), ("Laomedeia", "Upbeat"), ("Achernar", "Soft"),
    ("Alnilam", "Firm"), ("Schedar", "Even"), ("Gacrux", "Mature"),
    ("Pulcherrima", "Forward"), ("Achird", "Friendly"), ("Zubenelgenubi", "Casual"),
    ("Vindemiatrix", "Gentle"), ("Sadachbia", "Lively"), ("Sadaltager", "Knowledgeable"),
    ("Sulafat", "Warm"),
)
PROVIDER = "gemini"
STAND_IN_NAME = "คุณพี่"
# Forms of address: never a name by themselves (stripping "พี่" would eat words).
HONORIFICS = frozenset(("คุณ", "คุณพี่", "คุณน้อง", "พี่", "น้อง", "ลุง", "ป้า", "อาจารย์", "ดร.",
                        "mr", "mr.", "ms", "ms.", "mrs", "mrs.", "dr", "dr."))
# Titles often written glued to a Thai name ("พี่บอส"): longest first.
GLUED = ("คุณพี่", "คุณน้อง", "นางสาว", "อาจารย์", "คุณ", "น้อง", "นาย", "นาง", "พี่", "ลุง", "ป้า", "ดร.")
TITLE = "(?:(?:" + "|".join(re.escape(x) for x in GLUED) + r")\s*)"
LIVE_OFF = "live speaking with Google is off, so only lines made ahead are spoken"
# About 10 requests a minute on a free key.
PAUSE_SECONDS = 7.0
_names = set()


def settings(cfg):
    got = (cfg or {}).get("google") or {}
    voice = str(got.get("voice") or "Kore")
    return {
        "voice": voice if voice in dict(VOICES) else "Kore",
        "gender": "male" if got.get("gender") == "male" else "female",
        "style": str(got.get("style") or "").strip()[:200],
        # Only a real true turns a switch on: a typo in voice.json stays off.
        "live": got.get("live") is True,
        "names": got.get("names") is True,
        "paid": got.get("paid") is True,
    }


def chosen(brain):
    """Is Google the first speaker on this PC?"""
    try:
        chain = brain.chain("speak")
    except AttributeError:          # a check's stand-in with no services
        return False
    return bool(chain) and chain[0] == PROVIDER


def names_allowed(s):
    return s["names"] and s["paid"]


def remember(person):
    """Every visitor name the helper handled, so it can be taken out again.
    The first word is kept too: the robot often says only that ("คุณสมชาย")."""
    for name in re.split(r"\s+(?:และ|and)\s+|,\s*", str(person or "")):
        words = name.split()
        short = next((w for w in words if w.casefold() not in HONORIFICS), "")
        bare = next((short[len(t):] for t in GLUED if short.startswith(t)), "")
        for one in (name.strip(), short, bare):
            if len(one) >= 2 and one != "ทุกท่าน" and one.casefold() not in HONORIFICS:
                _names.add(one)


def strip_names(text, names=None):
    for name in sorted(_names if names is None else names, key=len, reverse=True):
        title, one = TITLE, re.escape(name)
        if re.search(r"[A-Za-z]", name):        # "Ann" must not eat "annual"
            pattern = title + r"?(?<![A-Za-z])" + one + r"(?![A-Za-z])"
        elif len(name) < 4:
            # Thai has no spaces between words ("นา" is inside "นาที"), so a short
            # name counts after a form of address, or alone between a word
            # break (or "สวัสดี") and an ending: "ห้องน้ำค่ะ" keeps its "น้ำ".
            pattern = (title + one + r"|(?:(?<![\u0E00-\u0E7F])|(?<=สวัสดี))" + one
                       + r"(?=$|[^\u0E00-\u0E7F]|ครับ|ค่ะ|คะ|และ|นะ|จ้า|จ๊ะ|จ๋า)")
        else:
            pattern = title + "?" + one
        text = re.sub(pattern, STAND_IN_NAME, text, flags=re.I)
    return text


def lines_only(brain):
    """Google speaks and live is off: only lines made ahead have a sound, and
    no line can be made ahead for a name."""
    return chosen(brain) and not settings(brain.cfg)["live"]


def request(cfg, job, text, manner_style):
    """(job to send, text to send, style, cache name) for one line."""
    s = settings(cfg)
    job = dict(job, voice=s["voice"])
    sent = text if names_allowed(s) else strip_names(text)
    style = "; ".join(x for x in (s["style"], manner_style) if x)
    ident = "%s:%s:%s:%s" % (PROVIDER, job.get("model"), s["voice"], style)
    return job, sent, style, ident


def kept_path(cache_dir, ident, text):
    """Lines made ahead live in their own folder: the nightly tidy of the sound
    cache looks only at the folder above."""
    key = hashlib.md5(("%s\n%s" % (ident, text)).encode("utf-8")).hexdigest()
    return cache_dir / "google_kept" / (key + ".wav")


class Preparing:
    """Make a list of lines ahead, one at a time, in the background."""

    def __init__(self, pause=PAUSE_SECONDS):
        self.pause = pause
        self.lock = threading.Lock()
        self.stopping = threading.Event()
        self.state = {"running": False, "done": 0, "total": 0, "failed": 0, "why": ""}

    def view(self):
        with self.lock:
            return dict(self.state)

    def start(self, lines, make):
        """make(text, lang) -> (made a request?, why-not or "")."""
        with self.lock:
            if self.state["running"]:
                return False
            self.state = {"running": True, "done": 0, "total": len(lines), "failed": 0, "why": ""}
            self.stopping.clear()
        threading.Thread(target=self._run, args=(lines, make), name="google-prepare",
                         daemon=True).start()
        return True

    def stop(self):
        self.stopping.set()

    def _run(self, lines, make):
        in_a_row = 0
        try:
            for text, lang in lines:
                if self.stopping.is_set():
                    break
                try:
                    asked, why = make(text, lang)
                except Exception as e:                      # noqa: BLE001
                    asked, why = True, "%s: %s" % (e.__class__.__name__, e)
                with self.lock:
                    if why:
                        self.state["failed"] += 1
                        self.state["why"] = why[:300]
                    else:
                        self.state["done"] += 1
                # Out of allowance or no network: stop, do not hammer.
                in_a_row = in_a_row + 1 if why else 0
                if in_a_row >= 3 or "429" in (why or ""):
                    break
                if asked and self.stopping.wait(self.pause):
                    break
        finally:
            with self.lock:
                self.state["running"] = False
            self.stopping.clear()
