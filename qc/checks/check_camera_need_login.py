"""The Cameras page says "log in first" at the control that was refused.

Runs the page's own CameraApp class in node with a tiny fake DOM, so it needs
no browser. Skipped when node is not installed.
"""
import json
import shutil
import subprocess

import qc as F

SCRIPT = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[1], "utf8")
  .replace("window.cameraApp = new CameraApp();", "return CameraApp;");
const calls = {refresh: 0, focus: 0, unfolded: false};
const listeners = {};
let boxes = [];
function el(tag) {
  return {tag, className: "", textContent: "", kids: [], attrs: {},
    setAttribute(k, v) { this.attrs[k] = v; },
    append(...n) { this.kids.push(...n); },
    remove() { boxes = boxes.filter(b => b !== this); }};
}
const login = {classList: {remove: c => { calls.unfolded = c === "mlfold"; }},
  scrollIntoView() {}, querySelector: s => s === ".mlUser" ? {focus: () => calls.focus++} : null};
const card = {querySelectorAll: () => boxes.slice()};
const label = {after: b => boxes.push(b)};
const at = {closest: s => s === ".cam" ? card : label};
global.window = {MICELogin: {mount() {}, refresh() { calls.refresh++; return Promise.resolve(); }}};
global.document = {createElement: el, querySelectorAll: () => boxes.slice(),
  getElementById: id => id === "loginHere" ? login : {},
  addEventListener: (n, f) => { listeners[n] = f; }};
const App = new Function(src)();
(async () => {
  const app = new (class extends App { load() {} loadKinds() {} })();
  app.init();
  app.needLogin(at, "Not shared.");
  app.needLogin(at, "Not shared.");
  const out = {count: boxes.length, role: boxes[0].attrs.role, words: boxes[0].kids[0].textContent,
    refreshOnShow: calls.refresh};
  boxes[0].kids[1].onclick();
  await new Promise(r => setTimeout(r, 0));
  out.unfolded = calls.unfolded;
  out.focus = calls.focus;
  listeners["mice-auth"]({detail: {authed: false}});
  out.keptWhenNotAuthed = boxes.length;
  listeners["mice-login"]({detail: {authed: true}});
  out.afterLogin = boxes.length;
  console.log(JSON.stringify(out));
})();
"""


def run(t):
    node = shutil.which("node")
    if not node:
        t.ok(True, "node not installed: camera log-in notice check not run", "")
        return
    app_js = F.CODE / "apps" / "camera" / "app.js"
    r = subprocess.run([node, "-e", SCRIPT.replace("process.argv[1]", json.dumps(str(app_js)))],
                       capture_output=True, text=True, encoding="utf-8", timeout=60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode or not r.stdout.strip():
        t.ok(False, "the page's notice code runs", r.stderr[-400:])
        return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    t.eq((o["count"], o["role"], o["words"]), (1, "alert", "Not shared."),
         "one notice, announced, with the reason")
    t.ok(o["refreshOnShow"] == 1 + 1, "a stale login box is asked again", o)
    t.ok(o["unfolded"] and o["focus"] == 1, "its button opens the login box and focuses it", o)
    t.eq((o["keptWhenNotAuthed"], o["afterLogin"]), (1, 0), "the notice goes once logged in")
