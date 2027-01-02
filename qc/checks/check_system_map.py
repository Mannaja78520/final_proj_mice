"""The system map is current, every app is explained, and a change's reach is named.

User 2027-01-01: a map of what links to what, for the AIs and for a buyer. A stale
map is worse than none, so apps/room/map.json must equal what tools/system_map.py
reads from the code now.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

import browser
import fake_serial
import qc as F

# a wide frame, so the ring is the list on screen: choose a part, follow a detail link, then check focus & markup
DRIVER = """<!doctype html><meta charset="utf-8">
<iframe id="f" src="/app/room/map.html" style="width:1000px;height:800px"></iframe><script>
window.addEventListener('load', function(){ setTimeout(function(){
  var w = document.getElementById('f').contentWindow, d = w.document;
  var a = d.querySelector('#map-ring a[href="#voice"]');
  if (!a) return qcMark('MAP ring=missing').then(function(){ qcMark('done'); });
  a.focus(); w.location.hash = '#voice';
  setTimeout(function(){
    var now = d.activeElement;
    var openSpans = d.querySelectorAll('#map-one .tech .room-list li > p > span').length;
    qcMark('MAP focus=' + (now && now.getAttribute('href') === '#voice' ? 'kept' : 'lost') +
           ' card=' + (d.querySelector('#map-one h2') ? 'shown' : 'missing') +
           ' open=' + (openSpans > 0 ? 'spans' : 'codeonly'))
      .then(function(){
        var link = d.querySelector('#map-one .room-list a[href="#gacha"]');
        if (!link) return qcMark('MAP detail=missing').then(function(){ qcMark('done'); });
        link.focus(); link.click();
        setTimeout(function(){
          var h2 = d.querySelector('#map-one h2');
          qcMark('MAP detail=' + (h2 && d.activeElement === h2 && w.location.hash === '#gacha' ? 'heading' : 'lost'))
            .then(function(){
              w.location.hash = '#%';
              setTimeout(function(){
                qcMark('MAP badlink=' + (d.querySelector('#map-one').hidden ? 'ignored' : 'broke'))
                  .then(function(){ qcMark('done'); });
              }, 300);
            });
        }, 400);
      });
  }, 500);
}, 2500); });
</script>"""

AREA = "tooling"
TITLE = "system map: current, every part explained, impact named"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import system_map as m

    data = m.build(F.CODE)
    saved = (F.CODE / m.OUT).read_text(encoding="utf-8")
    t.ok(saved == m.dumps(data), "apps/room/map.json is current",
         "run: python tools/system_map.py build")

    mute = [n["id"] for n in data["nodes"] if not n["says"]]
    t.ok(not mute, "every part has a plain sentence", "add to 'says' in config/system_map.json: %s" % mute)

    strings = lambda lang: json.loads((F.CODE / "apps" / "room" / "lang" / (lang + ".json")).read_text(
        encoding="utf-8"))["strings"]
    prose = sorted({s.strip() for n in data["nodes"] for w in n["open"]
                    for s in re.split(r"`[^`]+`", w) if re.search(r"[A-Za-z]", s)})
    for lang in ("th", "zh", "ja"):
        have = strings(lang)
        miss = [n["id"] for n in data["nodes"] if n["says"] and not have.get(n["says"])]
        t.ok(not miss, "the sentences are translated (%s)" % lang, str(miss))
        miss_open = [s for s in prose if not have.get(s)]
        t.ok(not miss_open, "troubleshooting instructions are translated (%s)" % lang, str(miss_open))

    room_open = next(n["open"] for n in data["nodes"] if n["id"] == "room")
    t.ok(any("sign in" in w.lower() for w in room_open),
         "Command room checklist includes Hub sign-in", str(room_open))

    ids = {n["id"] for n in data["nodes"]}
    t.ok(not [l for l in data["links"] if l["from"] not in ids or l["to"] not in ids],
         "no link points at a missing part")
    link = {(l["from"], l["to"]): l["apis"] for l in data["links"]}
    t.ok("/api/gacha/game" in link.get(("all-jao", "gacha"), []), "a win reaching the prize machine is found")
    t.ok("/api/dev/cam.stream" in link.get(("camera", "boards"), [])
         and "/api/dev/cam.stream" in link.get(("voice", "boards"), [])
         and "/api/dev/cam" not in link.get(("camera", "boards"), []),
         "dotted stream endpoints stay intact (/api/dev/cam.stream)", str(link.get(("camera", "boards"))))

    hit = m.impact("main_python/hub_api_gacha.py", F.CODE, data)["apps"]
    t.ok({"gacha", "all-jao"} <= set(hit), "a prize route change names the app and its caller", str(hit))
    voice_hit = m.impact("apps/voice/service.py", F.CODE, data)["apps"]
    t.ok({"voice", "studio"} <= set(voice_hit), "a voice service change names Studio as a caller", str(voice_hit))
    t.ok("boards" in m.impact("firmware/src/core/Identity.cpp", F.CODE, data)["apps"],
         "a firmware change names the boards")
    t.ok("/api/people" in link.get(("faces", "reconize"), []), "a call the Hub does not answer goes to the outside program")
    t.ok("/api/voice/ask" in link.get(("voice", "gacha"), []), "a voice question that gives a prize is on the map")

    t.ok(not data["lost"], "every call in the code has an owner", str(data["lost"]))
    real_apis = m._apis

    def typo_route(paths):
        files = list(paths)
        out = real_apis(files)
        if any(p.name == "room.js" for p in files):
            return set(out) | {"/api/whoami/typo", "/api/gacha/typo"}
        return out

    m._apis = typo_route
    try:
        bad_route = m.build(F.CODE)["lost"]
    finally:
        m._apis = real_apis
    t.ok(any("/api/whoami/typo" in x for x in bad_route) and any("/api/gacha/typo" in x for x in bad_route),
         "an unknown path under a known Hub group is reported as unowned", str(bad_route))
    real = m._json

    def typo(code, rel):
        got = real(code, rel)
        if rel != "config/system_map.json":
            return got
        return dict(got, calls=got.get("calls", []) + [{"from": "voice", "to": "nowhere", "apis": []}])

    m._json = typo
    try:
        lost = m.build(F.CODE)["lost"]
    finally:
        m._json = real
    t.ok(any("nowhere" in x for x in lost), "a misspelled part in the hand-written links is reported", str(lost))
    t.ok("hub" in m.impact("main_python/main.py", F.CODE, data)["apps"], "a change of main.py names the Hub")

    import subprocess
    said = subprocess.run([sys.executable, str(F.CODE / "tools" / "systems.py"), "which", "main_python/hub_api_gacha.py"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    t.ok("affects:" in said and "gacha" in said, "systems.py which says what a file affects", said[-300:])

    import scope
    picked = scope.decide_branch(F.CODE, ["apps/voice/app.js"])
    t.ok("check_system_map" in picked[1], "a change in any app runs this check", str(picked))

    # parallel browser QC checks write _qc*.html beside Studio; local envs (.venv/venv/node_modules) must be skipped
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "real.html").write_text('fetch("/api/voice/status")', encoding="utf-8")
        (tmp / "_qcraw_1.html").write_text('fetch("/api/gacha/game")', encoding="utf-8")
        for skip in (".venv/lib", "venv/lib", "node_modules/pkg"):
            d = tmp / skip
            d.mkdir(parents=True)
            (d / "noise.py").write_text('"/api/whoami/typo"', encoding="utf-8")
        found = [p.name for p in m._sources(tmp)]
        t.ok(found == ["real.html"],
             "parallel QC driver files (_qc*) and local environments are skipped when building the map", str(found))

    # the browser part only when the page itself changed (or there is no branch to ask, the full suite)
    mine = scope.branch_changed(F.CODE)
    page = ("apps/room/map.", "apps/room/room.css")
    if (mine and not any(f.startswith(page) for f in mine)) or not browser.available():
        return
    fake_serial.reset()
    base, _main = F.start_hub()
    browser.raw_page(DRIVER, base, seconds=20)
    said = [x for x in fake_serial.qc_marks if x.startswith("MAP ")]
    t.ok(any("focus=kept card=shown open=spans" in x for x in said),
         "choosing a part with the keyboard keeps focus, shows details, and renders troubleshooting prose as spans", str(said))
    t.ok("MAP detail=heading" in said,
         "following a connection link in the detail card moves focus to the new heading", str(said))
    t.ok("MAP badlink=ignored" in said, "a broken link after # does not break the page", str(said))
