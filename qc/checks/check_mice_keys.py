"""Browser settings saved under the old lowercase names move to MICE names.

User 2026-12-10: every name becomes MICE, and everything keeps working like
before. Language, theme, display mode and password-snooze choices live in the
browser under keys like mice.lang and mice_theme. Pages now write MICE.lang /
MICE_theme. So nobody loses a choice: shared/web/mice.js copies every old key
to its new name once (old key kept, an existing new key never overwritten),
and pages that read a key before mice.js loads (first-paint theme scripts,
standalone apps) read the new key, else the old one.
"""

import json
from pathlib import Path
import re
import shutil
import subprocess

import qc as F

AREA = "hub"
TITLE = "Saved browser settings move from the old names to MICE names"
SLOW = False

OLD_KEY = r"""(["'])mice[._](?:lang|theme|display_mode|tv_mode|tech|visitor|pw\.snooze\.|webapp\.anyway\.)"""
SET_OLD = re.compile(r"[Ss]torage\.setItem\(" + OLD_KEY)
GET_OLD = re.compile(r"[Ss]torage\.getItem\(" + OLD_KEY)
FALLBACK = re.compile(r"getItem\((['\"])MICE([._][\w.]*)\1\) \|\| [\w.]*[Ss]torage\.getItem\(\1mice\2\1\)")
SKIP = ("firmware/", "handoff/", "reports/", "docs/", "qc/", "tools/")

MIGRATE_JS = r"""
const vm = require("vm"), fs = require("fs");
function store(init) {
  const m = new Map(Object.entries(init));
  return {get length() { return m.size; }, key: i => [...m.keys()][i],
          getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)),
          removeItem: k => m.delete(k), dump: () => Object.fromEntries(m)};
}
const local = store({"mice.lang": "ja", "mice_theme": "daylight", "MICE_display_mode": "fast",
                     "mice_display_mode": "auto", "mice.pw.snooze.bob": "99"});
const session = store({"mice.visitor": "1"});
const node = () => ({style: {}, classList: {add() {}, remove() {}, toggle() {}, contains() { return false; }},
                     setAttribute() {}, getAttribute() { return null; }, appendChild() {}, querySelectorAll: () => []});
const doc = {documentElement: node(), readyState: "complete", addEventListener() {}, dispatchEvent() {},
             querySelector: () => null, querySelectorAll: () => [], getElementById: () => null,
             createElement: node, head: node(), body: node(), styleSheets: []};
const box = {localStorage: local, sessionStorage: session, document: doc, console,
             getComputedStyle: () => ({getPropertyValue: () => ""}), setTimeout() {}, setInterval() {},
             CustomEvent: function () {}, Event: function () {}, fetch: () => new Promise(() => {}),
             location: {pathname: "/", search: "", hostname: "x"}, navigator: {}};
box.window = box;
try { vm.runInNewContext(fs.readFileSync(process.argv[1], "utf8"), box); } catch (e) { /* the rest of the page needs a real DOM */ }
console.log(JSON.stringify({local: local.dump(), session: session.dump()}));
"""


def run(t):
    root = Path(F.CODE)
    files = subprocess.run(["git", "ls-files", "*.js", "*.mjs", "*.html"], cwd=root,
                           capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split("\n")
    writes, bare_reads = [], []
    for name in files:
        if not name or name.startswith(SKIP) or "/patches/" in name:
            continue
        for n, line in enumerate((root / name).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if SET_OLD.search(line):
                writes.append("%s:%d" % (name, n))
            reads = len(GET_OLD.findall(line))
            if reads > len(FALLBACK.findall(line)):
                bare_reads.append("%s:%d" % (name, n))
    t.ok(not writes, "pages save settings under the MICE names only", ", ".join(writes[:5]))
    t.ok(not bare_reads, "an old key is read only as the fallback after its MICE key", ", ".join(bare_reads[:5]))

    node = shutil.which("node")
    if not node:
        t.ok(True, "node is not installed; the key move is not run here")
        return
    r = subprocess.run([node, "-e", MIGRATE_JS, str(root / "shared/web/MICE.js")],
                       capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        got = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        t.ok(False, "mice.js ran in the fake browser", (r.stderr or r.stdout)[-300:])
        return
    local, session = got["local"], got["session"]
    t.eq(local.get("MICE.lang"), "ja", "the saved language moves to MICE.lang")
    t.eq(local.get("MICE_theme"), "daylight", "the saved theme moves to MICE_theme")
    t.eq(local.get("MICE.pw.snooze.bob"), "99", "a per-person key moves with its suffix")
    t.eq(local.get("MICE_display_mode"), "fast", "a newer MICE value is never overwritten by the old one")
    t.eq(local.get("mice_theme"), "daylight", "the old key stays for an older page")
    t.eq(session.get("MICE.visitor"), "1", "session keys move too")
