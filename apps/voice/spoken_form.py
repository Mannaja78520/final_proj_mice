"""How a written word is SAID (2026-12-25): the speech models read "น้อง MICE"
as น้องไมค์. The pairs are data in config/voice_say.json; the text on screen
is not changed, only the text handed to the voice."""
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
PATH = CODE / "config" / "voice_say.json"
sys.path.insert(0, str(CODE / "tools"))
import registry                                      # noqa: E402

_cache = {"key": None, "data": {}}


def table(path=None):
    """The pairs file, read again when it changes. A broken file = no pairs."""
    p = Path(path) if path else PATH
    try:
        key = (p, p.stat().st_mtime)
    except OSError:
        return {}
    if _cache["key"] != key:
        try:
            data = registry.load(p) or {}
        except (OSError, ValueError):
            data = {}
        _cache.update(key=key, data=data)
    return _cache["data"]


def spoken(text, lang, data=None):
    """`text` with every written form of `lang` swapped for its spoken one.
    A Latin word matches whole words only, any case."""
    data = table() if data is None else data
    pairs = data.get(lang) if isinstance(data, dict) else None
    for pair in pairs or []:
        # The page's own list comes from a saved file: skip a broken row
        # instead of losing every spoken line.
        if not (isinstance(pair, (list, tuple)) and len(pair) == 2 and pair[0]
                and all(isinstance(x, str) for x in pair)):
            continue
        written, said = pair
        pat = re.escape(written)
        if written[:1].isascii() and written[:1].isalnum():
            pat = r"(?<![A-Za-z0-9])" + pat
        if written[-1:].isascii() and written[-1:].isalnum():
            pat = pat + r"(?![A-Za-z0-9])"
        text = re.sub(pat, lambda _m: said, text, flags=re.I)
    return text
