"""How long one spoken turn waits, before and after "hear early" + "pre-speak" (2026-12-01).

    python tools/perf_turn.py --voice http://127.0.0.1:8777 --out .local/perf/turn.json

A. Hear early (apps/voice/app.js convRecord). Speech clips are made by the
   helper's own /say from the saved questions, then each is sent twice to
   /transcribe: ending in earlyHearMs of quiet room (what the early hearing
   sends) and in endSilenceMs of it (what was sent before). Reports whether
   the words are the same, and the wait after the last word:
       before = endSilence + hear(long clip)
       after  = max(endSilence, earlyHear + hear(short clip))
B. Pre-speak (Brain.pre_speak). Unique lines (so nothing is cached):
       before = /say of a line nobody made yet
       after  = /ask "read this: <line>", the page's delay, then /say of it
   Needs a helper with tts.preSpeak true for "after".
C. First sentence early (round 3, apps/voice/first_part.py). Questions no saved
   answer fits, so the model writes; each asked both ways, order alternating:
       before = /ask, the page's delay, /say of the whole answer
       after  = /ask with /first beside it: /first, the delay, /say of the
                first sentence (or the "before" path when none came early)
   Also: same words both ways, and the pause between the first sentence's end
   (its sound's length) and the rest being ready.
D. Words only: each question asked plain, plain, early, early, plain. Shows
   whether a word difference comes from reading the reply as it is written or
   from the model itself (the first ask of a question reads it cold).
Raw numbers go to --out; nothing is kept in git.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]


def post(url, body, kind="application/json"):
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": kind})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as r:
        got = r.read()
        ctype = r.headers.get("Content-Type", "")
    return got, ctype, time.perf_counter() - t0


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def summary(xs):
    return {"n": len(xs), "p50": pct(xs, .5), "p95": pct(xs, .95), "max": max(xs) if xs else None}


def clip_with_quiet(ffmpeg, speech, quiet_s, noise, out):
    """[0.3 s quiet][speech][quiet_s quiet] as 16 kHz mono WAV; quiet = faint white noise."""
    q = "anoisesrc=color=white:amplitude=%s:sample_rate=16000:duration=%s"
    cmd = [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", q % (noise, 0.3), "-i", str(speech),
           "-f", "lavfi", "-i", q % (noise, quiet_s), "-filter_complex",
           "[1:a]aresample=16000,aformat=channel_layouts=mono[s];[0:a][s][2:a]concat=n=3:v=0:a=1",
           "-ar", "16000", "-ac", "1", str(out)]
    subprocess.run(cmd, check=True, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return out.read_bytes()


def part_a(a, tmp):
    faqs = json.loads((CODE / "apps" / "voice" / "qa_data.json").read_text(encoding="utf-8"))["faqs"]
    qs = [q for it in faqs for q in it.get("questions", [])][::max(1, a.every)][: a.clips]
    rows = []
    for i, q in enumerate(qs):
        snd, ctype, _ = post(a.voice + "/say", {"text": q})
        if "json" in ctype:
            print("  skip (no sound):", q)
            continue
        sp = tmp / ("s%d.mp3" % i)
        sp.write_bytes(snd)
        row = {"question": q}
        for name, quiet in (("short", a.early / 1000), ("long", a.end / 1000)):
            wav = clip_with_quiet(a.ffmpeg, sp, quiet, a.noise, tmp / ("c%d_%s.wav" % (i, name)))
            got, _, took = post(a.voice + "/transcribe?lang=auto", wav, "audio/wav")
            got = json.loads(got)
            row[name] = {"text": got.get("text", ""), "s": took, "ok": got.get("ok")}
        row["same"] = row["short"]["text"].strip() == row["long"]["text"].strip()
        row["before"] = a.end / 1000 + row["long"]["s"]
        row["after"] = max(a.end / 1000, a.early / 1000 + row["short"]["s"])
        rows.append(row)
        print("  %-28s same=%s before %.2f s after %.2f s" % (q[:28], row["same"], row["before"], row["after"]))
    return rows


def part_b(a):
    rows = []
    stamp = int(time.time())
    for i in range(a.lines):
        line = "ทดสอบความเร็วรอบที่ %d เลข %d ขอบคุณที่มาเที่ยวงานของเราวันนี้ครับ" % (i, stamp)
        _, _, cold = post(a.voice + "/say", {"text": line + " ก"})        # never made before
        ans, _, ask_s = post(a.voice + "/ask", {"text": "อ่านข้อความ: " + line})
        ans = json.loads(ans)
        time.sleep(a.page_delay / 1000)
        snd, ctype, say_s = post(a.voice + "/say", {"text": ans.get("answer", ""), "lang": ans.get("lang", "")})
        rows.append({"cold_say": cold, "ask": ask_s, "say_after": say_s,
                     "source": ans.get("source"), "sound": "json" not in ctype,
                     "before": a.page_delay / 1000 + cold, "after": a.page_delay / 1000 + say_s})
        print("  line %d: sound ready after the answer: before %.2f s after %.2f s"
              % (i, rows[-1]["before"], rows[-1]["after"]))
    return rows


QUESTIONS_C = [
    ("th", "เล่าเรื่องสนุกๆ เกี่ยวกับหุ่นยนต์ให้ฟังหน่อย"), ("th", "แนะนำวิธีพักผ่อนหลังเดินงานทั้งวันหน่อย"),
    ("th", "ช่วยอธิบายว่าปัญญาประดิษฐ์คืออะไรแบบง่ายๆ"), ("th", "อากาศร้อนแบบนี้ควรดูแลตัวเองยังไงดี"),
    ("th", "ถ่ายรูปให้สวยต้องทำยังไงบ้าง"), ("th", "ทำไมท้องฟ้าถึงเป็นสีฟ้า"),
    ("th", "ออกกำลังกายตอนเช้ามีข้อดีอย่างไร"), ("th", "ช่วยพูดให้กำลังใจคนที่เหนื่อยหน่อย"),
    ("th", "หุ่นยนต์จะช่วยงานคนในอนาคตได้อย่างไร"), ("th", "ดื่มน้ำวันละเท่าไหร่ถึงจะพอ"),
    ("en", "Tell me something fun about robots."), ("en", "How do I take a good photo with my phone?"),
    ("en", "Why is the sky blue?"), ("en", "Give me a tip for a long day on my feet."),
    ("en", "What is artificial intelligence in simple words?"),
]
NAMES_C = ["สมชาย", "สมหญิง", "มานะ", "มานี", "ปิติ", "ชูใจ", "วีระ", "ดวงใจ", "อารี", "ประเสริฐ"]


def sound_seconds(snd, ctype):
    """How long a clip plays: WAV from its header, the natural voice's MP3 at 48 kbit/s."""
    if "wav" in ctype:
        import io
        import wave
        with wave.open(io.BytesIO(snd)) as w:
            return w.getnframes() / float(w.getframerate())
    return len(snd) * 8 / 48000.0


def evict(a):
    """--evict: unload the model and load it again with a tiny prompt, so neither way
    finds the question already read. Ollama keeps read prompts; on a CPU that alone
    was a 10 s head start for whichever way went second (cloud 2026-12-01)."""
    if a.evict:
        base, model = a.evict.rsplit("|", 1)
        url = base.rstrip("/") + "/api/generate"
        post(url, {"model": model, "keep_alive": 0})
        post(url, {"model": model, "prompt": "ok", "stream": False, "options": {"num_predict": 1}})


def part_c(a):
    rows = []
    person = NAMES_C[int(time.time()) % len(NAMES_C)]     # new words each run: no clip is cached
    qs = QUESTIONS_C[: a.questions]
    for i, (lang, q) in enumerate(qs):
        try:
            row = one_c(a, i, lang, q, person)
        except Exception as e:                              # noqa: BLE001 - one bad ask is a row, not the run
            print("  skip %r: %s" % (q[:30], e))
            continue
        rows.append(row)
        print("  %-30s same=%s early=%s first sound: before %.2f s after %.2f s%s"
              % (q[:30], row["same"], bool(row["after"]["early"]), row["before"]["sound"], row["after"]["sound"],
                 (" gap %.2f s" % row["after"]["gap"]) if "gap" in row["after"] else ""))
    return rows


def one_c(a, i, lang, q, person):
    """One question asked both ways (part C)."""
    import threading
    row = {"question": q, "lang": lang, "person": person}
    for mode in (("before", "after") if i % 2 == 0 else ("after", "before")):
        evict(a)
        body = {"text": q, "lang": lang, "person": person}
        t0 = time.perf_counter()
        if mode == "before":
            ans, _, ask_s = post(a.voice + "/ask", body)
            ans = json.loads(ans)
            if not ans.get("ok"):
                raise RuntimeError("before: " + str(ans.get("error")))
            time.sleep(a.page_delay / 1000)
            snd, ctype, say_s = post(a.voice + "/say", {"text": ans.get("answer", ""), "lang": lang})
            row["before"] = {"answer": ans.get("answer"), "source": ans.get("source"), "ask": ask_s,
                             "sound": time.perf_counter() - t0, "say": say_s}
            continue
        rid = "perf%d%d" % (int(time.time() * 1000), i)
        box = {}

        def ask():
            got, _, took = post(a.voice + "/ask", dict(body, early=rid))
            box["ans"], box["ask"] = json.loads(got), took
        th = threading.Thread(target=ask)
        th.start()
        f, _, first_s = post(a.voice + "/first", {"id": rid, "wait": 60})
        f = json.loads(f)
        out = {"first_at": first_s if f.get("ok") else None, "early": f.get("text") or ""}
        if f.get("ok"):
            time.sleep(a.page_delay / 1000)
            snd, ctype, out["say_first"] = post(a.voice + "/say", {"text": f["text"], "lang": lang})
            out["sound"] = time.perf_counter() - t0
            end1 = time.perf_counter() + sound_seconds(snd, ctype)
            th.join(120)
            ans = box["ans"]
            time.sleep(max(0.0, end1 - time.perf_counter()))       # the first sentence plays
            rest = ans.get("answer", "")[len(f["text"]):].strip() if ans.get("answer", "").startswith(f["text"]) else ans.get("answer", "")
            if rest:
                _, _, rest_s = post(a.voice + "/say", {"text": rest, "lang": lang})
                out["gap"] = time.perf_counter() - end1
                out["say_rest"] = rest_s
        else:
            th.join(120)
            ans = box["ans"]
            time.sleep(a.page_delay / 1000)
            snd, ctype, say_s = post(a.voice + "/say", {"text": ans.get("answer", ""), "lang": lang})
            out["sound"] = time.perf_counter() - t0
        out.update(answer=ans.get("answer"), source=ans.get("source"), ask=box["ask"],
                   starts_with=bool(out["early"]) and (ans.get("answer") or "").startswith(out["early"]))
        row["after"] = out
    row["same"] = row["before"]["answer"] == row["after"]["answer"]
    return row


def part_d(a):
    rows = []
    person = NAMES_C[int(time.time()) % len(NAMES_C)]
    for i, (lang, q) in enumerate(QUESTIONS_C[: a.questions]):
        got = []
        for k, early in enumerate((False, False, True, True, False)):
            body = {"text": q, "lang": lang, "person": person}
            if early:
                body["early"] = "words%d%d%d" % (int(time.time() * 1000), i, k)
            ans, _, took = post(a.voice + "/ask", body)
            ans = json.loads(ans)
            got.append({"early": early, "answer": ans.get("answer"), "source": ans.get("source"), "s": took})
        texts = [g["answer"] for g in got]
        row = {"question": q, "asks": got, "plain_same": texts[1] == texts[4],
               "cold_same": texts[0] == texts[1], "early_same": texts[2] == texts[3] == texts[1]}
        rows.append(row)
        print("  %-30s cold=warm %s  warm plain=plain %s  early=plain %s"
              % (q[:30], row["cold_same"], row["plain_same"], row["early_same"]))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--voice", default="http://127.0.0.1:8767")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--clips", type=int, default=20)
    ap.add_argument("--every", type=int, default=7, help="take every Nth saved question")
    ap.add_argument("--early", type=float, default=500, help="earlyHearMs")
    ap.add_argument("--end", type=float, default=1500, help="endSilenceMs")
    ap.add_argument("--noise", default="0.003", help="quiet-room noise amplitude (page calls rms < 0.01 quiet)")
    ap.add_argument("--lines", type=int, default=10)
    ap.add_argument("--page-delay", type=float, default=150, help="ms from /ask answer to /say request")
    ap.add_argument("--evict", default="", help='part C: "<ollama url>|<model>" to clear its prompt cache before each ask')
    ap.add_argument("--questions", type=int, default=len(QUESTIONS_C), help="part C: how many questions")
    ap.add_argument("--only", default="a,b", help="parts to run: a, b, c, d")
    ap.add_argument("--out", default=str(CODE / ".local" / "perf" / "turn.json"))
    a = ap.parse_args()
    out = {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "args": vars(a)}
    with tempfile.TemporaryDirectory() as d:
        if "a" in a.only:
            print("A. hear early")
            rows = part_a(a, Path(d))
            out["hear"] = {"rows": rows, "same": sum(r["same"] for r in rows),
                           "before": summary([r["before"] for r in rows]),
                           "after": summary([r["after"] for r in rows])}
    if "b" in a.only:
        print("B. pre-speak")
        rows = part_b(a)
        out["speak"] = {"rows": rows, "before": summary([r["before"] for r in rows]),
                        "after": summary([r["after"] for r in rows])}
    if "c" in a.only:
        print("C. first sentence early")
        rows = [r for r in part_c(a) if r["before"]["source"] == "model"]
        out["first"] = {"rows": rows, "same": sum(r["same"] for r in rows),
                        "early": sum(bool(r["after"]["early"]) for r in rows),
                        "before": summary([r["before"]["sound"] for r in rows]),
                        "after": summary([r["after"]["sound"] for r in rows]),
                        "ask_before": summary([r["before"]["ask"] for r in rows]),
                        "ask_after": summary([r["after"]["ask"] for r in rows]),
                        "gap": summary([r["after"]["gap"] for r in rows if "gap" in r["after"]])}
    if "d" in a.only:
        print("D. words only")
        rows = [r for r in part_d(a) if r["asks"][0]["source"] == "model"]
        out["words"] = {"rows": rows, "cold_same": sum(r["cold_same"] for r in rows),
                        "plain_same": sum(r["plain_same"] for r in rows),
                        "early_same": sum(r["early_same"] for r in rows)}
        print("words: cold=warm %d/%d, warm plain=plain %d/%d, early=plain %d/%d" % (
            out["words"]["cold_same"], len(rows), out["words"]["plain_same"], len(rows),
            out["words"]["early_same"], len(rows)))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if "first" in out:
        fs = out["first"]
        print("first sound before", json.dumps(fs["before"]), "after", json.dumps(fs["after"]),
              "same words %d/%d, early %d, gap %s" % (fs["same"], len(fs["rows"]), fs["early"], json.dumps(fs["gap"])))
    for k in ("hear", "speak"):
        if k in out:
            print(k, "before", json.dumps(out[k]["before"]), "after", json.dumps(out[k]["after"]),
                  ("same words %d/%d" % (out[k]["same"], len(out[k]["rows"]))) if k == "hear" else "")
    if "hear" in out and out["hear"]["same"] != len(out["hear"]["rows"]):
        print("NOTE: some clips were heard differently - see", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
