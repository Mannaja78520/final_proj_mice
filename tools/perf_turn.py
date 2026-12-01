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
    subprocess.run(cmd, check=True, capture_output=True)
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
    ap.add_argument("--only", default="a,b")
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
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("hear", "speak"):
        if k in out:
            print(k, "before", json.dumps(out[k]["before"]), "after", json.dumps(out[k]["after"]),
                  ("same words %d/%d" % (out[k]["same"], len(out[k]["rows"]))) if k == "hear" else "")
    if "hear" in out and out["hear"]["same"] != len(out["hear"]["rows"]):
        print("NOTE: some clips were heard differently - see", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
