"""Time the whole Voice chain on this PC: hear, think, speak. Talks to a running
Voice helper (`--url`). The questions are spoken by the helper itself, so no
microphone, camera or person is needed. A line spoken before comes from the
cache and hides the time to make its sound: the `voice` column says which.
`python tools/voice_chain_bench.py --url http://127.0.0.1:8767`"""
import argparse
import json
import threading
import time
import urllib.request
import uuid

QUESTIONS = ["ห้องน้ำอยู่ที่ไหนคะ", "แนะนำตัวเองหน่อยได้ไหม", "หุ่นยนต์ทำอะไรได้บ้างคะ",
             "วันนี้อากาศร้อนมากเลยนะ", "ช่วยเล่าเรื่องแมวให้ฟังหน่อย", "ทำไมท้องฟ้าถึงเป็นสีฟ้าครับ",
             "where is the restroom please"]


def post(url, body, kind="application/json", timeout=120):
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    t = time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(url, data, {"Content-Type": kind}), timeout=timeout) as r:
        got, head = r.read(), r.headers.get("Content-Type", "")
    return (json.loads(got) if "json" in head else got), time.perf_counter() - t


def one(url, q):
    lang = "en" if q.isascii() else "th"
    wav, _ = post(url + "/say", {"text": q, "lang": lang, "format": "wav", "rate": 16000})
    if not isinstance(wav, bytes):
        return {"q": q, "error": wav.get("error")}
    heard, hear = post(url + "/transcribe?lang=" + lang, wav, "audio/wav")
    if not heard.get("text"):
        return {"q": q, "error": "heard nothing: %s" % heard.get("error")}
    rid, first = uuid.uuid4().hex, {}
    asked = time.time()
    t0 = time.perf_counter()

    def say(text, voice=""):            # the moment its sound can start playing
        sound, _ = post(url + "/say", {"text": text, "lang": lang, **({"voice": voice} if voice else {})})
        if isinstance(sound, bytes):
            first["audio"] = time.perf_counter() - t0

    def wait_first():                   # as the page does: speak while /ask still thinks
        got, _ = post(url + "/first", {"id": rid, "wait": 60})
        part = got.get("first") or got.get("text")
        if part:
            say(part, got.get("voice") or "")

    waiter = threading.Thread(target=wait_first)
    waiter.start()
    ans, think = post(url + "/ask", {"text": heard["text"], "early": rid, "lang": lang})
    waiter.join()
    if not ans.get("ok"):
        return {"q": q, "heard": heard["text"], "error": ans.get("error")}
    if "audio" not in first:
        say(ans["answer"])
    if "audio" not in first:
        return {"q": q, "heard": heard["text"], "error": "no sound came back"}
    by = ans.get("source")
    with urllib.request.urlopen(url + "/services", timeout=10) as r:
        last = json.loads(r.read()).get("last") or {}
    if by == "model":                   # which model: a weak fallback must not pass as the main one
        by = (last.get("think") or {}).get("by") or by
    made = last.get("speak") or {}       # only sound made for this answer is newer than the question
    voice = made.get("ms", 0) / 1000 if made.get("at", 0) >= asked and made.get("ms", 0) >= 50 else None
    return {"q": q, "heard": heard["text"], "by": by, "hear": hear, "think": think,
            "sound": first["audio"], "total": hear + first["audio"], "voice": voice,
            "answer": ans["answer"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default="http://127.0.0.1:8767")
    ap.add_argument("--json", help="also write the rows to this file")
    ap.add_argument("questions", nargs="*")
    a = ap.parse_args()
    rows = []
    for q in a.questions or QUESTIONS:
        r = one(a.url.rstrip("/"), q)
        rows.append(r)
        if r.get("error"):
            print("FAIL %s: %s" % (q, r["error"]))
        else:
            print("%-6s hear %.2f  first sound +%.2f (whole answer %.2f, voice %s)  = %.2f s  | %s -> %s" % (
                r["by"], r["hear"], r["sound"], r["think"], "cached" if r["voice"] is None else "%.2f" % r["voice"],
                r["total"], r["heard"], r["answer"][:80]))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
