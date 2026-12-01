"""Finding the saved answer is fast AND picks exactly what it picked before.

Measured 2026-12-01 on the shipped qa_data.json (24 entries, 362 questions):
faq_best took 21 ms p50 / 35 ms p95 per question asked, pure Python holding
the Voice process's lock against Whisper, the HTTP threads and the local model.
Profile: 37% working out each saved question's language letter by letter,
21% re-applying the loanword table to each saved question, the rest
SequenceMatcher re-indexing the same question every time.

The fix keeps the answer identical: per-question work is remembered (keyed by
the loanword table, so an edit applies at once), one indexed SequenceMatcher per
question per thread, and the full ratio() is skipped only when its upper bound
(quick_ratio) cannot beat the best score so far. After: 2.8 ms p50 / 7.6 ms p95;
2147 inputs gave the same score and the same entry as the old code.

This proves both halves: the same winner as a plain reference, and the cached
work really is reused (counted calls, not timings, so load cannot flake it).
"""
import importlib.util
import json
import random
import sys
import unicodedata
from difflib import SequenceMatcher

import qc as F

AREA = "voice"
TITLE = "saved answers are matched fast, with exactly the old result"
SLOW = False


def _brain():
    vdir = F.CODE / "apps" / "voice"
    sys.path.insert(0, str(vdir))
    path = vdir / "service.py"
    spec = importlib.util.spec_from_file_location("voice_faq_speed_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["voice_faq_speed_check"] = mod
    spec.loader.exec_module(mod)
    b = mod.Brain.__new__(mod.Brain)
    b.cfg = {"faqThreshold": 0.75}
    data = json.loads((vdir / "qa_data.json").read_text(encoding="utf-8"))["faqs"]
    b.faqs = lambda: json.loads(json.dumps(data))
    return b, data


def _reference(b, text):
    """The matcher as it was before 2026-12-01, kept as the yardstick."""
    import intents
    from langs import detect_lang
    import re
    best, hit = 0.0, None
    got = intents.loanwords(text.strip().lower())
    stops = set(b.faq_stop_words())
    stops |= {intents.loanwords(w.lower()) for w in stops}
    norm_got = re.sub(r'^(ช่วยบอกหน่อย|รบกวนถามหน่อย|อยากทราบว่า|อยากรู้ว่า|ขอถามหน่อย|สอบถามหน่อย|ช่วยแนะนำหน่อย|please tell me |can you tell me |could you tell me )', '', got)
    norm_got = re.sub(r'(ครับ|ค่ะ|คะ|หน่อยครับ|หน่อยค่ะ|หน่อย|จ้า|จ๊ะ| please)[.!?]*$', '', norm_got).strip()
    short = lambda v: "".join(c for c in v if not c.isspace() and not unicodedata.category(c).startswith("P"))  # noqa: E731
    for item in b.faqs():
        for q in item.get("questions", []):
            qc = intents.loanwords(q.strip().lower())
            if item.get("wholeQuestion"):
                nq, ng = short(qc), short(norm_got)
                if min(len(ng), len(nq)) / max(len(ng), len(nq), 1) < 0.8:
                    continue
            score = max(SequenceMatcher(None, got, qc).ratio(),
                        SequenceMatcher(None, norm_got, qc).ratio() if norm_got else 0.0)
            cjk = detect_lang(qc) in ("th", "ja", "zh", "ko")
            if len(qc) >= 6:
                if qc in got or (norm_got and qc in norm_got):
                    score = max(score, 0.80 + 0.15 * min(1.0, len(qc) / max(len(got), 1)))
                elif (got in qc and len(got) >= 8) or (norm_got and norm_got in qc and len(norm_got) >= 8):
                    score = max(score, 0.75 + 0.15 * min(1.0, max(len(got), len(norm_got)) / max(len(qc), 1)))
            elif len(qc) >= 3 and cjk:
                if qc in got or (norm_got and qc in norm_got):
                    score = max(score, 0.80 + 0.15 * min(1.0, len(qc) / max(len(got), 1)))
            if (cjk and len(got) >= 3 and got not in stops
                    and got in qc and len(got) / max(len(qc), 1) >= 0.25):
                score = max(score, 0.76 + 0.15 * (len(got) / max(len(qc), 1)))
            if score > best:
                best, hit = score, item
    return best, hit


def run(t):
    b, data = _brain()
    import intents
    qs = [q for it in data for q in it.get("questions", [])]
    rnd = random.Random(7)
    inputs = set(qs[::3])
    for q in qs[::5]:
        inputs |= {q[: max(1, len(q) // 2)], "ช่วยบอกหน่อย" + q + "ครับ", q.upper()}
    for _ in range(60):
        x, y = rnd.choice(qs), rnd.choice(qs)
        inputs.add(x[: len(x) // 2] + y[len(y) // 2:])
    inputs |= {"", "อะไร", "ไป", "how are you", "ไวไฟ", "?"}
    diff = []
    for text in sorted(inputs):
        old, new = _reference(b, text), b.faq_best(text)
        if old[0] != new[0] or old[1] != new[1]:
            diff.append((text, round(old[0], 4), round(new[0], 4)))
    t.ok(not diff, "faq_best picks the same entry with the same score as the plain matcher",
         "%d of %d differ, e.g. %r" % (len(diff), len(inputs), diff[:3]))

    # Reuse, counted: after one warm-up, a question must not redo the loanword
    # table for every saved question, nor run the full ratio() for every one.
    calls = {"loan": 0, "ratio": 0}
    real_loan, real_ratio = intents.loanwords, SequenceMatcher.ratio

    def loan(*a, **k):
        calls["loan"] += 1
        return real_loan(*a, **k)

    def ratio(self):
        calls["ratio"] += 1
        return real_ratio(self)

    b.faq_best("ตู้นี้ทำอะไรได้บ้าง")
    intents.loanwords, SequenceMatcher.ratio = loan, ratio
    try:
        b.faq_best("ตู้นี้ทำอะไรได้บ้าง")
    finally:
        intents.loanwords, SequenceMatcher.ratio = real_loan, real_ratio
    stops = len(b.faq_stop_words()) + 2
    t.ok(calls["loan"] <= stops,
         "a warm question re-reads no saved question through the loanword table",
         "loanwords ran %d times for %d saved questions (allowed %d)" % (calls["loan"], len(qs), stops))
    t.ok(calls["ratio"] < len(qs) // 2,
         "the full similarity is skipped where its upper bound cannot win",
         "ratio() ran %d times for %d saved questions" % (calls["ratio"], len(qs)))
