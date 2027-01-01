"""Time the whole Voice chain on this PC: hear, think, speak. Talks to a running
Voice helper (`--url`). The questions are spoken by the helper itself, so no
microphone, camera or person is needed.
`python tools/voice_chain_bench.py --url http://127.0.0.1:8767`"""
import argparse
import json
import threading
import time
import urllib.request
import uuid

QUESTIONS = ["ห้องน้ำอยู่ที่ไหนคะ", "แนะนำตัวเองหน่อยได้ไหม", "หุ่นยนต์ทำอะไรได้บ้างคะ",
             "วันนี้อากาศร้อนมากเลยนะ", "ช่วยเล่าเรื่องแมวให้ฟังหน่อย", "ทำไมท้องฟ้าถึงเป็นสีฟ้าครับ"]


def post(url, body, kind="application/json", timeout=120):
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    t = time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(url, data, {"Content-Type": kind}), timeout=timeout) as r:
        got, head = r.read(), r.headers.get("Content-Type", "")
    return (json.loads(got) if "json" in head else got), time.perf_counter() - t


def one(url, q):
    wav, _ = post(url + "/say", {"text": q, "lang": "th", "format": "wav", "rate": 16000})
    if not isinstance(wav, bytes):
        return {"q": q, "error": wav.get("error")}
    heard, hear = post(url + "/transcribe?lang=th", wav, "audio/wav")
    rid, first = uuid.uuid4().hex, {}
    t0 = time.perf_counter()

    def wait_first():
        got, _ = post(url + "/first", {"id": rid, "wait": 60})
        if got.get("ok"):
            first.update(got, at=time.perf_counter() - t0)

    waiter = threading.Thread(target=wait_first)
    waiter.start()
    ans, think = post(url + "/ask", {"text": heard.get("text") or q, "early": rid, "lang": "th"})
    waiter.join()
    if not ans.get("ok"):
        return {"q": q, "heard": heard.get("text"), "hear": hear, "error": ans.get("error")}
    part = first.get("first") or first.get("text") or ans["answer"]
    ready = first.get("at", think)
    sound, speak = post(url + "/say", {"text": part, "lang": ans.get("lang") or "th"})
    return {"q": q, "heard": heard.get("text"), "source": ans.get("source"), "hear": hear,
            "first_sentence": ready, "think": think, "speak": speak, "total": hear + ready + speak,
            "spoke": isinstance(sound, bytes), "answer": ans["answer"]}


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
            print("%-6s hear %.2f  first sentence %.2f (all %.2f)  speak %.2f  = %.2f s  | %s -> %s" % (
                r["source"], r["hear"], r["first_sentence"], r["think"], r["speak"], r["total"],
                r["heard"], r["answer"][:80]))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
