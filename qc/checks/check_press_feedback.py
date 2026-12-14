"""A press that has nothing to show still answers, and a dropped friend feed says so in plain words.

Found 2026-11-21 by walking every hub page as a stranger: TV Refresh and Talk looked dead
without a service, and the faces page said only "not seeing anybody" when the friend's
feed had dropped (service state live=false), which reads like nobody is there.

2026-12-14 (user): TV Refresh said "Updated" even when the hub was down, because loadSequences and
poll swallowed their errors. The TV script now runs for real (node, stubbed fetch) and Refresh must
say "Updated" only when the show list and the status both came back; the now-playing live region is
written only when its words change, so screen readers do not repeat it on every poll.
"""
import json
import re
import shutil
import subprocess

import qc as F

# fake hub answers per path: "down" = no connection, "500" = an error status, else the JSON body
NONG = {"modules": [{"type": "nong", "dev": "usb:COM3", "name": "Nong"}]}
TV_CASES = [
    ("everything answers", {"/api/list": {"files": ["a.yaml"]}, "/api/modules": NONG,
                            "/api/dev/status": {"type": "nong", "module": {"joints": []}}, "/api/play": {"running": False}},
     "Updated "),
    ("hub down", {"/api/list": "down", "/api/modules": "down", "/api/dev/status": "down", "/api/play": "down"},
     "Could not reach the hub"),
    ("show list fails", {"/api/list": "500", "/api/modules": NONG, "/api/dev/status": {"type": "nong"},
                         "/api/play": {"running": False}}, "Could not reach the hub"),
    ("robot silent", {"/api/list": {"files": []}, "/api/modules": NONG, "/api/dev/status": "500",
                      "/api/play": {"running": False}}, "but Nong did not"),
]

TV_DRIVER = r"""
function el(){return {textContent:"",disabled:false,attrs:{},style:{},classList:{toggle(){},add(){},remove(){}},
  setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return k in this.attrs?this.attrs[k]:null},
  replaceChildren(){},appendChild(){},value:""};}
const els={};
globalThis.window={innerWidth:1280};
globalThis.document={hidden:false,getElementById:id=>els[id]||(els[id]=el()),addEventListener(){},
  querySelectorAll:()=>[],createElement:()=>el()};
globalThis.Option=function(){}; globalThis.MICE={fail(){}};
globalThis.localStorage={getItem(){return null},setItem(){}};
globalThis.setInterval=()=>0; globalThis.clearInterval=()=>{}; console.warn=()=>{};
let routes={};
globalThis.fetch=async u=>{const k=Object.keys(routes).find(p=>u.startsWith(p)); const r=routes[k];
  if(r==="down") throw new Error("no connection"); return {ok:r!==undefined&&r!=="500",json:async()=>r};};
const CASES=%s;
%s
(async()=>{
  const out=[];
  for(const [name,r] of CASES){routes=r; app.activeDev=""; await app.refresh();
    out.push([name,els.refreshNote.textContent,els.refreshBtn.disabled]);}
  let writes=0, v=""; Object.defineProperty(els.nowSeq,"textContent",{get:()=>v,set:x=>{v=x;writes++;}});
  app.titleText=undefined;
  for(let i=0;i<5;i++) app.updatePlayState({running:true,name:"show.yaml",total_ms:1000,at_ms:i*200});
  out.push(["title writes",writes,(els.playProgressBar||el()).getAttribute("aria-valuenow")]);
  console.log(JSON.stringify(out));
})();
"""

AREA = "web"
TITLE = "Talk, TV Refresh and a dropped face feed give the person a plain answer"
SLOW = False


def run(t):
    rd = lambda p: (F.CODE / p).read_text(encoding="utf-8", errors="replace")
    tv, voice, faces = rd("apps/tv/index.html"), rd("apps/voice/app.js"), rd("apps/faces/index.html")
    t.ok('"Refreshing…"' in tv and "Updated " in tv and "Could not reach the hub" in tv,
         "TV Refresh says refreshing, then when it updated or that the hub did not answer", "")
    tv_refresh(t, tv)
    t.ok('"opening the microphone…"' in voice.split("async talk()")[1][:400],
         "Talk answers at once, before the browser asks for the microphone", "")
    t.ok("state.live === false" in faces and "reconnecting by itself" in faces,
         "a dropped face feed says it is reconnecting and what to check", "")


def tv_refresh(t, tv):
    m = re.search(r'<script>\s*("use strict";.*?)</script>', tv, re.S)
    node = shutil.which("node")
    if not t.ok(m and node, "the TV script and node are there to run Refresh for real", "install Node.js"):
        return
    code = m.group(1).replace("const app = new TVRemoteApp();", "globalThis.app = new TVRemoteApp();")
    code = code.replace('document.addEventListener("DOMContentLoaded", () => app.init());', "")
    run = subprocess.run([node, "-e", TV_DRIVER % (json.dumps([[n, r] for n, r, _ in TV_CASES]), code)],
                         capture_output=True, text=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        got = json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        t.ok(False, "the TV script runs under node", (run.stderr or run.stdout)[-400:])
        return
    for (name, _, want), (_, note, disabled) in zip(TV_CASES, got):
        t.ok(want in note and not disabled, "TV Refresh, %s: says '%s' and frees the button" % (name, want.strip()), repr(note))
    t.eq(got[-1][1:], [1, "80"], "the now-playing line is written once for 5 polls of the same show; progress is announced")
