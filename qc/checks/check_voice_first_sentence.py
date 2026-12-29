"""A model answer's first sentence is spoken while the model writes the rest - same words.

Before 2026-12-01 (round 3) the visitor heard nothing until the model had
written the WHOLE answer and its sound was made: on the PC with the other apps
running, /ask took 0.71 s median but 7.0 s p95 (2026-11-27 records). Now the
helper reads the model's words as they are written (providers._stream_text),
and its first whole sentence is given to the page (/first) once the next one
has begun. The page says it, then the rest.

What must never change is the answer. The sentence given early goes through
the same finishing steps as the whole reply (Answerer.generate's one `check`),
is given only when later words leave it unchanged, and the page says the
whole answer after it if the answer ever does not start with it. Off when
tts.speakFirstSentence is false, for a verse, or when tts.mixedVoice could put
the rest in another voice.

Part 1 drives the real HTTP handler with a fake OpenAI-shape model server
that writes slowly; part 2 runs the page's own conversation loop in node.
"""
import importlib.util
import json
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "a model answer's first sentence is spoken while the rest is written, same words"
SLOW = False

PIECE_S = 0.04       # the fake model writes one piece every 40 ms
REPLIES = {
    "ที่จอดรถ": "ที่จอดรถอยู่ชั้นใต้ดินครับ เดินลงลิฟต์ฝั่งซ้ายแล้วเลี้ยวขวาได้เลยครับ มีที่ว่างเยอะครับ",
    "parking": "The car park is under the hall. Take the lift on the left and turn right.",
    "สั้น": "ได้เลยครับ",
    "ในเครื่องหมายคำพูด": "\"ห้องน้ำอยู่ชั้นหนึ่งครับ เดินตรงไปได้เลยครับ\"",
    "ผิดภาษา": "The toilet is on the first floor. Walk straight ahead.",
    # clean() swaps this whole line for a canned verse: later words change the start
    "ขอโทษ": "ขอโทษครับ ผมไม่สามารถแต่งกลอนได้ครับ",
    "ไวไฟ": "รหัส WiFi อยู่ที่ป้ายหน้างานครับ เดินไปทางซ้ายได้เลยครับ",
    "thinking": "<think>They ask. About parking.</think>The car park is under the hall. Take the lift.",
}
WHOLE = ("ขอโทษ",)   # sent in one piece, so the later words are there when the first end is seen


class _Model(BaseHTTPRequestHandler):
    """An OpenAI-shape chat server: streams pieces when asked, else answers whole."""
    calls = []

    def log_message(self, *a):
        pass

    def do_GET(self):                                         # noqa: N802
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data": [{"id": "fake"}]}')

    def do_POST(self):                                        # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        asked = body["messages"][-1]["content"]
        reply = next((v for k, v in REPLIES.items() if k in asked), "ไม่ทราบครับ")
        self.calls.append({"stream": bool(body.get("stream")), "asked": asked})
        size = len(reply) if any(k in asked for k in WHOLE) else 4
        pieces = [reply[i:i + size] for i in range(0, len(reply), size)]
        self.send_response(200)
        if not body.get("stream"):
            time.sleep(PIECE_S * len(pieces))
            data = json.dumps({"choices": [{"message": {"content": reply}}]}).encode()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for p in pieces:
            time.sleep(PIECE_S)
            chunk = {"choices": [{"delta": {"content": p}}]}
            self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")


def _post(port, path, body, timeout=20):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path),
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _ask(port, text, rid="", **extra):
    """/ask (with /first beside it when rid): -> (answer, first, t_first, t_ask)."""
    got = {}
    t0 = time.perf_counter()

    def first():
        got["first"] = _post(port, "/first", {"id": rid, "wait": 10})
        got["t_first"] = time.perf_counter() - t0
    th = threading.Thread(target=first) if rid else None
    if th:
        th.start()
    body = dict({"text": text, "lang": extra.pop("lang", "th")}, **extra)
    if rid:
        body["early"] = rid
    a = _post(port, "/ask", body)
    t_ask = time.perf_counter() - t0
    if th:
        th.join(15)
    return a, got.get("first"), got.get("t_first"), t_ask


def server_part(t):
    spec = importlib.util.spec_from_file_location(
        "mice_voice_service_first", F.CODE / "apps" / "voice" / "service.py")
    svc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svc)
    model = ThreadingHTTPServer(("127.0.0.1", 0), _Model)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    tmp = Path(tempfile.mkdtemp(prefix="qc_first_"))
    try:
        cfg = json.loads((F.CODE / "config" / "voice.json").read_text(encoding="utf-8"))
        cfg.update({"faqAskAgain": 0, "presence": {"on": False}, "face": {"on": False},
                    "stt": {"enabled": False}, "scenario": ""})
        cfg.setdefault("use", {})["think"] = ["ollama"]      # its entry is swapped for the fake below
        cfg["tts"].update({"preSpeak": True, "speakFirstSentence": True, "oneVoice": "", "mixedVoice": ""})
        cfg["tts"]["voices"]["th"] = "th-TH-PremwadeeNeural"   # this check fakes the online voice
        (tmp / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        (tmp / "qa.json").write_text(json.dumps({"faqs": []}), encoding="utf-8")
        b = svc.Brain(str(tmp / "voice.json"), str(tmp / "qa.json"))
        b.cache_dir = tmp / "tts"
        b._edge_list = []                                   # offline: no voice list call
        real_service = b.service
        fake = {"says": "fake", "kind": "openai", "base": "http://127.0.0.1:%d/v1" % model.server_address[1],
                "jobs": {"think": {"model": "fake", "maxTokens": 64, "temperature": 0}}}
        b.service = lambda pid: dict(fake) if pid == "ollama" else real_service(pid)
        made, voices = [], []

        def fake_edge(voice, text, rate, pitch, _tried=()):
            made.append(text)
            voices.append((voice, text))
            return b"ID3" + bytes(range(256)) * 20, None
        b._edge_speak = fake_edge
        svc.VoiceHandler.brain = b
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), svc.VoiceHandler)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            whole, _, _, _ = _ask(port, "ที่จอดรถอยู่ไหน")          # no id: as before round 3
            time.sleep(0.4)                             # its own pre-speak finishes first
            _Model.calls.clear()
            made.clear()
            a, f, t_first, t_ask = _ask(port, "ที่จอดรถอยู่ไหน", "r1")
            t.ok(a.get("answer") == whole.get("answer") and a.get("ok"),
                 "the answer is word for word the one given without the early sentence",
                 "with %r / without %r" % (a.get("answer"), whole.get("answer")))
            t.ok(f and f.get("ok") and f.get("text") == "ที่จอดรถอยู่ชั้นใต้ดินครับ" and f.get("lang") == "th",
                 "the first whole sentence (ended by its polite particle) is given", json.dumps(f, ensure_ascii=False))
            t.ok(t_first is not None and t_first < t_ask - 0.3,
                 "it is given while the model is still writing the rest",
                 "first after %.2f s, whole answer after %.2f s" % (t_first or -1, t_ask))
            t.ok(a.get("early") == f.get("text") and a["answer"].startswith(a["early"]),
                 "the answer says which sentence went early, and starts with it", json.dumps(a, ensure_ascii=False))
            t.ok(_Model.calls and _Model.calls[0]["stream"], "the model was read as it writes", repr(_Model.calls))
            time.sleep(0.4)
            rest = a["answer"][len(a["early"]):].strip()
            t.ok(sorted(made) == sorted([a["early"], rest]),
                 "the sound of the first sentence and of the rest is made at once, not of the whole answer",
                 "made %r" % made)

            a, f, _, _ = _ask(port, "where is the parking", "r2", lang="en")
            t.ok(f and f.get("text") == "The car park is under the hall." and a["answer"].startswith(f["text"]),
                 "English: the first sentence ends at its full stop", json.dumps([a, f], ensure_ascii=False))

            named, _, _, _ = _ask(port, "ที่จอดรถอยู่ไหน", person="สมชาย")
            a, f, _, _ = _ask(port, "ที่จอดรถอยู่ไหน", "r3", person="สมชาย")
            t.ok(a.get("answer") == named.get("answer") and f and f.get("ok")
                 and a["answer"].startswith(f["text"]) and "สมชาย" in f["text"],
                 "with a visitor's name the early sentence carries the name, and the answer is unchanged",
                 json.dumps([named, a, f], ensure_ascii=False))

            plain, _, _, _ = _ask(port, "thinking out loud", lang="en")
            a, f, _, _ = _ask(port, "thinking out loud", "r-think", lang="en")
            t.ok(f and f.get("text") == "The car park is under the hall." and a.get("answer") == plain.get("answer"),
                 "a thinking model's <think> block is never said; the first real sentence is",
                 json.dumps([plain, a, f], ensure_ascii=False))

            for q, why in (("สั้น", "a one-sentence answer"),
                           ("ในเครื่องหมายคำพูด", "an answer wrapped in quotes (they come off at the end)"),
                           ("ขอโทษ", "a first sentence the later words change (clean swaps the line)")):
                plain, _, _, _ = _ask(port, q)
                a, f, _, _ = _ask(port, q, "r-" + q)
                t.ok(f and not f.get("ok") and f.get("done") and a.get("answer") == plain.get("answer")
                     and "early" not in a,
                     "nothing is given early for %s; /first is told it is done" % why,
                     json.dumps([plain, a, f], ensure_ascii=False))

            a, f, _, _ = _ask(port, "ผิดภาษา", "r-lang")
            t.ok(f and not f.get("ok") and not a.get("ok"),
                 "a reply in the wrong language is never given early", json.dumps([a, f], ensure_ascii=False))

            b.cfg["tts"]["mixedVoice"] = "th-TH-NiwatNeural"   # a Thai voice other than the own one
            a, f, _, _ = _ask(port, "ที่จอดรถอยู่ไหน", "r-mixed")
            t.ok(f and not f.get("ok") and a.get("ok"),
                 "not split when the words still to come could change the voice (tts.mixedVoice)", json.dumps(f))
            voices.clear()
            a, f, _, _ = _ask(port, "ไวไฟ", "r-mixed2")
            time.sleep(0.4)
            want = "th-TH-NiwatNeural"
            t.ok(f and f.get("ok") and f.get("voice") == want and a.get("earlyVoice") == want
                 and {v for v, _ in voices} == {want} and len(voices) == 2,
                 "a first sentence in two languages already settles the mixed voice: both parts are made in it",
                 json.dumps([a, f, voices], ensure_ascii=False))
            b.cfg["tts"]["mixedVoice"] = ""
            b.cfg["tts"]["speakFirstSentence"] = False
            a, f, _, _ = _ask(port, "ที่จอดรถอยู่ไหน", "r-off")
            t.ok(f and not f.get("ok") and "early" not in a and not _Model.calls[-1]["stream"],
                 "tts.speakFirstSentence false turns it off (the model is asked as before)", json.dumps(f))
        finally:
            httpd.shutdown()
    finally:
        model.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


_HARNESS = r"""
import fs from "fs";
const js = fs.readFileSync(%s, "utf8");
const el = (id) => ({id, style: {}, hidden: true, textContent: "", checked: false,
  innerHTML: "", value: "", dataset: {}, children: [], options: [],
  classList: {toggle() {}, add() {}, remove() {}, contains: () => false},
  appendChild() {}, prepend() {}, remove() {}, focus() {}, blur() {},
  setAttribute() {}, removeAttribute() {}, scrollIntoView() {},
  querySelector: () => null, querySelectorAll: () => [], addEventListener() {}});
const els = {}; const store = {};
globalThis.localStorage = {getItem: k => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; }};
globalThis.document = {hidden: false, body: el("body"), querySelector: () => null,
  querySelectorAll: () => [], getElementById: id => (els[id] = els[id] || el(id)),
  createElement: (tag) => el(tag), createTextNode: () => el("text"), addEventListener() {}};
Object.defineProperty(globalThis, "navigator", {configurable: true, writable: true,
  value: {mediaDevices: {enumerateDevices: async () => []}}});
const sleep = ms => new Promise(r => setTimeout(r, ms));
let plan, seen, t0;
globalThis.fetch = async (u, o) => {
  u = String(u);
  if (u.startsWith("/api/speak")) return {ok: true, json: async () => ({speaking: false, quietFor: 99})};
  if (u.startsWith("/api/voice/ask")) {
    const body = JSON.parse(o.body); seen.askId = body.early || null;
    await sleep(plan.askMs);
    return {ok: true, json: async () => plan.answer};
  }
  if (u.startsWith("/api/voice/first")) {
    seen.firstId = JSON.parse(o.body).id;
    await sleep(plan.firstMs);
    return {ok: true, json: async () => plan.first};
  }
  return {ok: true, json: async () => ({ok: true, config: {tts: {}, stt: {}, llm: {}},
                                        faqs: [], parts: {}, modules: [], sequences: []})};
};
globalThis.window = globalThis;
globalThis.MICELogin = {mount() {}};
eval(js);
const app = globalThis.voiceApp;
app.$("sound").checked = true;
app.deviceVoice = () => null;
app.speakAndWait = async (text, lang, signal, voice) => {
  seen.said.push({text, at: Math.round(performance.now() - t0), voice: voice ? voice.voice : ""}); await sleep(60); };
async function turn(p, cfgOn = true) {
  plan = p; seen = {said: []};
  app.cfg = {tts: {speakFirstSentence: cfgOn}, conversation: {}};
  let n = 0;
  app.convListenOnce = async () => { if (n++) { app.stopConv(); return null; }
    app.convEarly = {speech: 1, stop: new AbortController(),
                     heard: Promise.resolve({ok: true, text: "question", language: "th"})};
    return new Blob(["y"]); };
  app.convActive = false;
  t0 = performance.now();
  await app.startConv();
  return seen;
}
const A = "ที่จอดรถอยู่ชั้นใต้ดินครับ", B = "เดินลงลิฟต์ฝั่งซ้ายครับ";
const out = {};
out.early = await turn({askMs: 400, firstMs: 80, first: {ok: true, text: A, lang: "th"},
                        answer: {ok: true, answer: A + " " + B, lang: "th", source: "model", early: A}});
out.late = await turn({askMs: 50, firstMs: 300, first: {ok: true, text: A, lang: "th"},
                       answer: {ok: true, answer: A + " " + B, lang: "th", source: "model", early: A}});
out.mismatch = await turn({askMs: 300, firstMs: 50, first: {ok: true, text: "อย่างอื่นครับ", lang: "th"},
                           answer: {ok: true, answer: A + " " + B, lang: "th", source: "model"}});
out.none = await turn({askMs: 100, firstMs: 150, first: {ok: false, done: true},
                       answer: {ok: true, answer: A + " " + B, lang: "th", source: "model"}});
out.voice = await turn({askMs: 300, firstMs: 50, first: {ok: true, text: A, lang: "th", voice: "V"},
                        answer: {ok: true, answer: A + " " + B, lang: "th", source: "model", early: A, earlyVoice: "V"}});
out.off = await turn({askMs: 100, firstMs: 10, first: {ok: true, text: A, lang: "th"},
                      answer: {ok: true, answer: A + " " + B, lang: "th", source: "model"}}, false);
console.log(JSON.stringify(out));
process.exit(0);
"""


def page_part(t):
    node = shutil.which("node")
    if not node:
        t.give_up("node is not installed - the page's own loop cannot run here")
    src = str(F.CODE / "apps" / "voice" / "app.js").replace("\\", "/")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "first_sentence.mjs"
        f.write_text(_HARNESS % json.dumps(src), encoding="utf-8")
        r = subprocess.run([node, str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = [x for x in (r.stdout or "").splitlines() if x.startswith("{")]
    if not t.ok(line, "the page's conversation loop runs", "node said: %s %s" % (r.stdout[-200:], r.stderr[-600:])):
        return
    got = json.loads(line[-1])
    A, B = "ที่จอดรถอยู่ชั้นใต้ดินครับ", "เดินลงลิฟต์ฝั่งซ้ายครับ"
    e = got["early"]
    t.ok([s["text"] for s in e["said"]] == [A, B] and e["said"][0]["at"] < 300 and e["askId"] and e["askId"] == e["firstId"],
         "the page says the first sentence before the answer is finished, then exactly the rest",
         json.dumps(e, ensure_ascii=False))
    t.ok([s["text"] for s in got["late"]["said"]] == [A, B],
         "an answer that comes before its first sentence is still said in the two parts that were made",
         json.dumps(got["late"], ensure_ascii=False))
    t.ok([s["text"] for s in got["mismatch"]["said"]] == ["อย่างอื่นครับ", A + " " + B],
         "if the answer does not start with what was said, the whole answer is said after it",
         json.dumps(got["mismatch"], ensure_ascii=False))
    t.ok([(s["text"], s["voice"]) for s in got["voice"]["said"]] == [(A, "V"), (B, "V")],
         "both parts are said in the voice the helper settled", json.dumps(got["voice"], ensure_ascii=False))
    t.ok([s["text"] for s in got["none"]["said"]] == [A + " " + B],
         "no early sentence: the whole answer is said as before", json.dumps(got["none"], ensure_ascii=False))
    t.ok([s["text"] for s in got["off"]["said"]] == [A + " " + B] and not got["off"].get("firstId")
         and not got["off"].get("askId"),
         "tts.speakFirstSentence false: the page asks as before", json.dumps(got["off"], ensure_ascii=False))


def unit_part(t):
    """Finishing runs every guard: it must run at a new sentence end, not per piece written."""
    import sys
    sys.path.insert(0, str(F.CODE / "apps" / "voice"))
    import first_part
    calls, given = [], []

    def finish(raw):            # later words change the start: never settles, keeps looking
        calls.append(raw)
        return ("ว่า " if len(raw) > 11 else "") + raw.strip()
    fs = first_part.FirstSentence(finish, lambda f, v: given.append(f), ("ครับ",), 6)
    text = "คุณมานะครับ ควรดื่มน้ำให้เพียงพอ อยู่ในที่ร่มและสวมเสื้อผ้าที่ระบายอากาศได้ดีนะครับ"
    for i in range(1, len(text) + 1):
        fs.feed(text[:i])
    t.ok(len(calls) <= 4 and not given,
         "the finishing steps run at each new sentence end only, not for every letter written",
         "%d calls for %d pieces, given %r" % (len(calls), len(text), given))


def run(t):
    unit_part(t)
    server_part(t)
    page_part(t)
