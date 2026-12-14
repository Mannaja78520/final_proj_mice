"""A language is one file; the hub lists the folder and every page can switch.

User 2026-11-21: Thai first, every language must work, adding one must be easy.
shared/web/lang/<code>.json = {"name", "strings": {English text: translation}};
/lang/index.json lists them; shared/web/MICE-lang.js (loaded by MICE-ui.js)
builds the picker and swaps the texts. A text with no entry stays English.
"""
import json

import qc as F

AREA = "hub"
TITLE = "languages: listed from a folder, Thai ships, a bad name is refused"
SLOW = False


def run(t):
    base, _main = F.start_hub()
    code, text = F.get(base + "/lang/index.json")
    langs = json.loads(text).get("languages", []) if code == 200 else []
    codes = [l["code"] for l in langs]
    t.ok("en" in codes and "th" in codes, "English and Thai are offered", str(codes))
    for c in codes:
        if c == "en":
            continue
        code, body = F.get(base + "/lang/%s.json" % c)
        data = json.loads(body) if code == 200 else {}
        t.ok(code == 200 and data.get("name") and len(data.get("strings", {})) > 50,
             "%s has a name and strings" % c, str(code))
    code, _ = F.get(base + "/lang/..%2Fmain.json")
    t.ok(code == 404, "a path trick is refused", str(code))
    code, js = F.get(base + "/MICE-lang.js")
    t.ok(code == 200 and "MICE.lang" in js, "the switch script is served")
    code, ui = F.get(base + "/MICE-ui.js")
    t.ok('/MICE-lang.js' in ui, "every page that loads MICE-ui.js gets the switch")
    t.ok("?." not in js and "??" not in js, "the switch is Chrome 75 safe")
    import os
    got = json.loads(F.get(base + "/lang/index.json")[1]).get("default")
    t.ok(got == "off", "QC pages are left as written (MICE_LANG=off)", str(got))
    os.environ["MICE_LANG"] = "th"
    try:
        got = json.loads(F.get(base + "/lang/index.json")[1]).get("default")
    finally:
        os.environ["MICE_LANG"] = "off"
    t.ok(got == "th", "a hub with no setting offers Thai first", str(got))
    # English turns the page's own Thai back into English (lang/en.json)
    en = json.loads(F.get(base + "/lang/en.json")[1])
    t.ok(sum(1 for k in en["strings"] if any("฀" <= c <= "๿" for c in k)) > 40,
         "English has entries for the Thai text the pages carry")
    t.ok(codes.count("en") == 1, "English is listed once", str(codes))
    # Per-app packs (user 2026-12-09): an app's own texts live in apps/<id>/lang/<code>.json and
    # are laid over the shared pack only on that app's pages, so an app folder carries its words.
    from pathlib import Path as _P
    for app_id, page in (("gacha", "/app/gacha/"), ("studio", "/studio/"), ("voice", "/app/voice/")):
        mine = json.loads((_P(F.CODE) / "apps" / app_id / "lang" / "ja.json").read_text(encoding="utf-8"))["strings"]
        key = next((k for k, v in mine.items() if v), None)
        t.ok(key is not None, "%s keeps its own ja texts" % app_id)
        on = json.loads(F.get(base + "/lang/ja.json?page=" + page)[1])["strings"]
        off = json.loads(F.get(base + "/lang/ja.json")[1])["strings"]
        t.ok(key and on.get(key) == mine[key], "%s page gets its texts" % app_id, str(key))
        t.ok(key and key not in off, "the shared pack does not carry %s's texts" % app_id, str(key))
    shared_th = json.loads((_P(F.CODE) / "shared/web/lang/th.json").read_text(encoding="utf-8"))["strings"]
    dup = [a.name for a in (_P(F.CODE) / "apps").glob("*/lang") for k in
           json.loads((a / "th.json").read_text(encoding="utf-8"))["strings"] if k in shared_th]
    t.ok(not dup, "no text sits in both the shared pack and an app pack", str(dup[:3]))
    # the hub Home shows "<icon> <name>" of every app, so those texts must stay in the shared pack
    # (found by the first full QC: "TV Remote" stayed English on Home in zh and ja)
    import re as _re
    tiles = set()
    for man in (_P(F.CODE) / "apps").glob("*/app.json"):
        d = json.loads(_re.sub(r"(?m)^\s*//.*$", "", man.read_text(encoding="utf-8")))
        tiles |= {("%s %s" % (d.get("icon", ""), d.get("name", ""))).strip(), d.get("name", ""), d.get("blurb", "")}
    leaked = [(a.parent.name, k) for a in (_P(F.CODE) / "apps").glob("*/lang/*.json")
              for k in json.loads(a.read_text(encoding="utf-8"))["strings"] if k in tiles]
    t.ok(not leaked, "an app's tile text (icon + name, blurb) stays in the shared pack", str(leaked[:3]))
    # shipped move names are DATA: the TV page lists them too, so their words must be shared (the split put
    # "all move" in Studio's pack and TV Remote showed it untranslated, found 2026-12-10)
    moves = {p.stem.replace("_", " ") for p in (_P(F.CODE) / "nong/main_python_set_nong/sequences").glob("*.yaml")}
    hidden = [(a.parent.name, k) for a in (_P(F.CODE) / "apps").glob("*/lang/*.json")
              for k in json.loads(a.read_text(encoding="utf-8"))["strings"] if k in moves]
    t.ok("all move" in moves and not hidden, "a shipped move's name is translated on every page that lists it", str(hidden[:3]))
    import subprocess as _sp, sys as _sys, tempfile
    sheet = _P(tempfile.mkdtemp()) / "g.csv"
    r = _sp.run([_sys.executable, str(_P(F.CODE) / "tools" / "lang.py"), "export", "gacha", str(sheet)],
                capture_output=True, text=True, encoding="utf-8", timeout=30)
    head = sheet.read_text(encoding="utf-8-sig").splitlines()[0] if sheet.is_file() else ""
    t.ok(r.returncode == 0 and head.startswith("text,") and "ja" in head, "a translator's sheet is exported per app", r.stdout + r.stderr)
    t.ok(not (_P(F.CODE) / "apps/photobooth/lang").exists() and not (_P(F.CODE) / "apps/photobooth-apoe/lang").exists(),
         "Photobooth keeps the shared packs (left out of the split)")
    # A new language is one file (docs/LANGUAGES.md, tools/lang.py): started empty it
    # is listed, valid, and changes nothing on the page until entries are filled.
    import shutil
    import subprocess
    import sys
    from pathlib import Path
    tool = Path(F.CODE) / "tools" / "lang.py"
    pack = Path(F.CODE) / "shared" / "web" / "lang" / "zz.json"
    try:
        r = subprocess.run([sys.executable, str(tool), "new", "zz", "Test language"],
                           capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t.ok(r.returncode == 0 and pack.is_file(), "tools/lang.py new starts a pack", r.stdout + r.stderr)
        listed = [l["code"] for l in json.loads(F.get(base + "/lang/index.json")[1])["languages"]]
        t.ok("zz" in listed, "a new pack file is in the picker with no other change", str(listed))
        r = subprocess.run([sys.executable, str(tool), "check"], capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t.ok(r.returncode == 0, "an all-empty pack is valid", r.stdout)
        r = subprocess.run([sys.executable, str(tool), "missing", "zz"], capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t.ok(len(r.stdout.splitlines()) > 100, "missing lists what is still to translate")
        js = (Path(F.CODE) / "shared/web/MICE-lang.js").read_text(encoding="utf-8")
        t.ok("if (!dict[t]) return null" in js, "an empty entry keeps the page's own text")
        t.ok("if (dict[t] === t) return null" in js, "a text that translates to itself is not written back (observer loop)")
        code, hz = F.get(base + "/lang/help/zh.json")
        hz = json.loads(hz) if code == 200 else {}
        t.ok(code == 200 and len(hz.get("strings", {})) > 300, "the Help texts are served in Chinese", str(code))
        t.ok("/lang/help/" in js, "the Help page loads its own texts")
        t.ok("e.key === KEY" in js and "searchParams.set(\"lang\"" in js, "other tabs are told of a language change and partner links carry ?lang=")
    finally:
        for stray in list(_P(F.CODE).glob("shared/web/lang/zz.json")) + list(_P(F.CODE).glob("apps/*/lang/zz.json")):
            stray.unlink()          # tools/lang.py new makes an empty pack in every app too
