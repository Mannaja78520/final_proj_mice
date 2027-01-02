"""Conversation mode starts hearing during the end-of-question silence, never on a guess that changed.

Before 2026-12-01 a question was sent to be heard only after the visitor had
been quiet for 1.5 s (the only way to know they finished), and hearing took
0.75 s median / 2.2 s p95 on the PC GPU with the other apps running
(2026-11-25). So every turn waited silence + hearing, one after the other.

Now the clip so far goes to the helper once the quiet reaches
conversation.earlyHearMs (500 ms). If the visitor speaks again, that request
is cancelled and its answer can never be used; only a clip that ends in the
SAME silence is. The words heard are therefore the same words, only sooner.
A guess that failed is not trusted: the whole clip is heard as before.

This runs the page's own recorder and loop in node with a fake microphone.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "conversation hears early during the end silence, never a stale guess"
SLOW = False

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
const seen = {hear: [], asked: []};
let app;
globalThis.fetch = async (u, o) => {
  u = String(u);
  if (u.startsWith("/api/speak")) return {ok: true, json: async () => ({speaking: false, quietFor: 99})};
  if (u.startsWith("/api/voice/transcribe")) {
    const rec = {at: performance.now(), signal: o && o.signal, size: o && o.body && o.body.size};
    seen.hear.push(rec);
    return {ok: true, json: async () => ({ok: true, text: "heard " + seen.hear.length, language: "en",
                                          complete: globalThis.isComplete === true})};
  }
  if (u.startsWith("/api/voice/ask")) {
    seen.asked.push(JSON.parse(o.body).text);
    app.stopConv();
    return {ok: true, json: async () => ({ok: false, error: "enough"})};
  }
  return {ok: true, json: async () => ({ok: true, config: {tts: {}, stt: {}, llm: {}},
                                        faqs: [], parts: {}, modules: [], sequences: []})};
};
globalThis.window = globalThis;
globalThis.MICELogin = {mount() {}};
class FakeRec {
  constructor() { this.state = "inactive"; this.n = 0; }
  start() { this.state = "recording"; }
  push() { this.n++; const b = new Blob(["x".repeat(this.n)]); setTimeout(() => this.ondataavailable({data: b}), 5); }
  requestData() { this.push(); }
  stop() { this.state = "inactive"; this.push(); setTimeout(() => this.onstop(), 20); }
}
globalThis.MediaRecorder = FakeRec;
eval(js);
app = globalThis.voiceApp;
app.convActive = true;

// talk(spans): the microphone is "speaking" inside each [from, to] ms span.
async function record(spans, conv) {
  app.cfg = {conversation: conv};
  app.convEarly = null;
  seen.hear = [];
  const t0 = performance.now();
  app.convRms = () => { const t = performance.now() - t0; return !spans.some(([a, b]) => t >= a && t < b); };
  const blob = await app.convRecord({getTracks: () => []}, {}, {});
  const done = performance.now() - t0;
  const early = app.convEarly;
  return {done, blob: blob.size, hears: seen.hear.map(h => ({at: h.at - t0, aborted: !!(h.signal && h.signal.aborted)})),
          early: early ? await early.heard : null};
}
const out = {};
out.plain = await record([[0, 300]], {endSilenceMs: 1500, earlyHearMs: 500});
out.resumed = await record([[0, 300], [1000, 1300]], {endSilenceMs: 1500, earlyHearMs: 500});
out.off = await record([[0, 300]], {endSilenceMs: 1500, earlyHearMs: 0});
globalThis.isComplete = true;
out.complete = await record([[0, 300]], {endSilenceMs: 1500, earlyHearMs: 500, completeSilenceMs: 800});
out.completeOff = await record([[0, 300]], {endSilenceMs: 1500, earlyHearMs: 500, completeSilenceMs: 0});
globalThis.isComplete = false;

// The loop: an early hearing that held is used, with no second request.
app.convListenOnce = async () => { app.convEarly = {speech: 1, stop: new AbortController(),
  heard: Promise.resolve({ok: true, text: "early words", language: "en"})}; return new Blob(["y"]); };
seen.hear = []; seen.asked = []; app.convActive = false;
await app.startConv();
out.loopUsed = {hears: seen.hear.length, asked: seen.asked.slice()};
// A failed guess is not trusted: the whole clip is heard.
app.convListenOnce = async () => { app.convEarly = {speech: 1, stop: new AbortController(),
  heard: Promise.resolve({ok: false, error: "busy"})}; return new Blob(["y"]); };
seen.hear = []; seen.asked = []; app.convActive = false;
await app.startConv();
out.loopFailed = {hears: seen.hear.length, asked: seen.asked.slice()};
console.log(JSON.stringify(out));
process.exit(0);
"""


def run(t):
    node = shutil.which("node")
    if not node:
        t.give_up("node is not installed - the page's own loop cannot run here")
    src = str(F.CODE / "apps" / "voice" / "app.js").replace("\\", "/")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "early_hear.mjs"
        f.write_text(_HARNESS % json.dumps(src), encoding="utf-8")
        r = subprocess.run([node, str(f)], capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    line = [x for x in (r.stdout or "").splitlines() if x.startswith("{")]
    if not t.ok(line, "the page's recorder and loop run",
                "node said: %s %s" % (r.stdout[-200:], r.stderr[-600:])):
        return
    got = json.loads(line[-1])
    p = got["plain"]
    first = p["hears"][0]["at"] if p["hears"] else None
    t.ok(len(p["hears"]) == 1 and first is not None and 700 <= first <= 1100 and p["done"] >= 1700,
         "hearing starts about 500 ms into the quiet, ~1 s before the question is known to be over",
         json.dumps(p))
    t.ok(p["early"] and p["early"].get("text") == "heard 1" and not p["hears"][0]["aborted"],
         "the early hearing is kept for the loop", json.dumps(p))
    rs = got["resumed"]
    t.ok(len(rs["hears"]) == 2 and rs["hears"][0]["aborted"] and not rs["hears"][1]["aborted"]
         and rs["early"] and rs["early"].get("text") == "heard 2",
         "speaking again cancels the guess; only the hearing after the last words is kept",
         json.dumps(rs))
    t.ok(not got["off"]["hears"] and got["off"]["early"] is None,
         "earlyHearMs 0 turns it off", json.dumps(got["off"]))
    c, co = got["complete"], got["completeOff"]
    t.ok(c["done"] < 1500 and c["early"] and c["early"].get("text") and co["done"] >= 1700,
         "a complete saved question ends the turn after completeSilenceMs, 0 turns it off",
         json.dumps([c, co]))
    _complete_rule(t)
    lu = got["loopUsed"]
    t.ok(lu["hears"] == 0 and lu["asked"] == ["early words"],
         "the loop asks with the early words and sends no second hearing", json.dumps(lu))
    lf = got["loopFailed"]
    t.ok(lf["hears"] == 1 and len(lf["asked"]) == 1,
         "a failed early hearing is replaced by hearing the whole clip", json.dumps(lf))


def _complete_rule(t):
    """Which heard words may end the turn early (apps/voice/faq.py)."""
    sys.path[:0] = [str(F.CODE / "apps" / "voice"), str(F.CODE / "main_python")]
    from faq import Faq

    class Saved(Faq):
        cfg = {}

        def faqs(self):
            return [{"questions": ["where is the toilet"]},
                    {"questions": ["what time do you open"]},
                    {"questions": ["what time do you open on sunday"]},
                    {"questions": ["hello"], "wholeQuestion": True}]

    yes = Saved().complete_question
    got = [yes("Where is the toilet?"), yes("where is the"), yes("hello"),
           yes("what time do you open")]
    t.ok(got == [True, False, False, False],
         "only a whole saved question that starts no longer one counts", str(got))
    got = [yes("ห้องน้ำไปทางไหนครับ"), yes("มีที่จอดรถไหมคะ"), yes("ห้องน้ำ อยู่ ที่ไหน ครับผม?"),
           yes("น้องคะ"), yes("สวัสดีครับ"), yes("ห้องน้ำอยู่ที่ไหน"), yes("อะไรครับ"),
           yes("ผมอยากถามอะไรหน่อยครับ")]
    t.ok(got == [True, True, True, False, False, False, False, False],
         "a Thai question word plus a polite particle also counts", str(got))
