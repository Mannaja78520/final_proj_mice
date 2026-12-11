"""Security questions: the optional third way back into the hub (see hub_recovery.py).

The list and how many to pick are in config/security_questions.json. Answers are
kept only as salted slow hashes, in the same local file as the passwords, so it
works with no internet. Every answer must be right; the refusal never says which
one was wrong, and an unknown name costs the same time and gets questions too.
"""
import hashlib
import hmac
import json
import secrets
import unicodedata
from pathlib import Path

import hub_recovery

CONFIG = Path(__file__).resolve().parent.parent / "config" / "security_questions.json"
MIN_ANSWER, MAX_ANSWER = 2, 100
_FAKE_KEY = secrets.token_bytes(32)


def catalog() -> dict:
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    return {"pick": int(data["pick"]), "questions": data["questions"]}


def normalise(answer: str) -> str:
    """Capitals, spaces and punctuation do not matter. Thai marks are kept."""
    text = unicodedata.normalize("NFKC", str(answer or "")[:MAX_ANSWER]).casefold()
    return "".join(c for c in text if unicodedata.category(c)[0] in "LMN")


def _hash(answer: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", normalise(answer).encode(), salt,
                               hub_recovery._ITERATIONS)


def make(items):
    """[{"q": id, "a": answer}] -> (records to store, None) or (None, why)."""
    cat = catalog()
    known = {q["id"] for q in cat["questions"]}
    try:
        pairs = [(str(i["q"]), str(i["a"])) for i in items]
    except (TypeError, KeyError):
        return None, "choose the questions and type the answers"
    if len(pairs) != cat["pick"] or len({q for q, _ in pairs}) != cat["pick"] \
            or any(q not in known for q, _ in pairs):
        return None, "choose %d different questions" % cat["pick"]
    if any(len(normalise(a)) < MIN_ANSWER for _, a in pairs):
        return None, "every answer needs at least %d letters or numbers" % MIN_ANSWER
    out = []
    for q, a in pairs:
        salt = secrets.token_bytes(16)
        out.append({"q": q, "salt": salt.hex(), "hash": _hash(a, salt).hex()})
    return out, None


def asked(records, name: str):
    """The question ids to show for a name: its own, else a steady made-up set."""
    if records:
        return [r["q"] for r in records]
    cat = catalog()
    ids = [q["id"] for q in cat["questions"]]
    ids.sort(key=lambda q: hmac.new(_FAKE_KEY, ("%s/%s" % (name, q)).encode(), "sha256").digest())
    return ids[:cat["pick"]]


def check(records, answers) -> bool:
    """All right? Always pays for the same number of hashes, never stops early."""
    pick = catalog()["pick"]
    answers = list(answers) if isinstance(answers, list) else []
    good = bool(records) and len(answers) == len(records)
    for i in range(max(pick, len(records or []))):
        rec = records[i] if records and i < len(records) else None
        got = _hash(answers[i] if i < len(answers) else "",
                    bytes.fromhex(rec["salt"]) if rec else b"\0" * 16)
        if not (rec and hmac.compare_digest(got, bytes.fromhex(rec["hash"]))):
            good = False
    return good
