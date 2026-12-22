"""The Hub's starting language and apps locked to one language (user 2026-12-13, option 3).

The user chose a starting language set on the Hub's Settings card plus a lock per app: an unlocked
app follows the one shared pick (check_lang_shared), a locked app always shows its own language.
This drives the real routes: anyone may READ the settings, only a logged-in user may CHANGE them,
a bad language or an app with no language files is refused, a saved default and lock are read back,
/lang/index.json tells a page of a locked app its language and tells other pages nothing, and the
switch script (MICE-lang.js) honours that and greys out its picker. The setting is written to a
throwaway file (start_hub sets MICE_LANG_CONFIG), never this PC's. Break it by dropping the
"/api/lang/settings" gate in hub_auth.py or the `locked` read in MICE-lang.js: it goes red.
"""
import json
import os

import qc as F

AREA = "hub"
TITLE = "the hub sets the starting language and can lock an app to one language"


def run(t):
    base, main = F.start_hub()
    saved = os.environ["MICE_LANG_CONFIG"]
    t.ok("mice_qc_lang_" in saved, "the setting goes to a throwaway file in QC", saved)

    s, b = F.get(base + "/api/lang/settings")
    got = json.loads(b)
    t.ok(s == 200 and got.get("ok"), "GET /api/lang/settings answers", b[:200])
    codes = {x["code"] for x in got.get("languages", [])}
    t.ok({"th", "en", "zh", "ja"} <= codes, "the four languages are offered", str(sorted(codes)))
    apps = {a["id"] for a in got.get("apps", [])}
    t.ok("tv" in apps, "an app with its own lang/ folder can be locked", str(sorted(apps)))
    t.ok("photobooth" not in apps, "an app with no language files cannot be locked", str(sorted(apps)))
    t.eq(got["settings"].get("apps"), {}, "no app is locked before anyone sets one")

    change = json.dumps({"default": "ja", "apps": {"tv": "en"}}).encode()
    F.logout_qc()
    s, b = F.post(base + "/api/lang/settings", change)
    t.ok(s in (401, 403), "a stranger cannot change the language settings", "%s %s" % (s, b[:120]))
    s, b = F.get(base + "/api/lang/settings")
    t.ok(s == 200, "but anyone may read them (the pages need them)", str(s))
    F.login(base)

    s, b = F.post(base + "/api/lang/settings", change)
    got = json.loads(b)
    t.ok(s == 200 and got.get("ok"), "a logged-in user saves a default and a lock", b[:200])
    t.eq(got["settings"], {"default": "ja", "apps": {"tv": "en"}}, "the saved settings are read back")
    with open(saved, encoding="utf-8") as f:
        t.eq(json.load(f).get("apps"), {"tv": "en"}, "the choice is kept in this PC's settings file")

    for bad, why in (({"default": "../x", "apps": {}}, "a bad default language"),
                     ({"default": "th", "apps": {"tv": "xx"}}, "a lock to a language that does not exist"),
                     ({"default": "th", "apps": {"photobooth": "en"}}, "a lock on an app with no language files")):
        s, b = F.post(base + "/api/lang/settings", json.dumps(bad).encode())
        t.ok(s == 400 and not json.loads(b).get("ok"), "%s is refused" % why, "%s %s" % (s, b[:120]))
    s, b = F.get(base + "/api/lang/settings")
    t.eq(json.loads(b)["settings"].get("apps"), {"tv": "en"}, "a refused change keeps the saved one")

    s, b = F.get(base + "/lang/index.json?page=/app/tv/")
    t.eq(json.loads(b).get("locked"), "en", "a TV page is told it is locked to English")
    s, b = F.get(base + "/lang/index.json?page=/app/gacha/")
    t.eq(json.loads(b).get("locked"), None, "an unlocked app is told nothing and follows the shared pick")
    s, b = F.get(base + "/lang/index.json")
    t.eq(json.loads(b).get("locked"), None, "the hub's own pages are never locked")

    os.environ["MICE_LANG"] = ""
    try:
        got = json.loads(F.get(base + "/lang/index.json")[1]).get("default")
    finally:
        os.environ["MICE_LANG"] = "off"
    t.eq(got, "ja", "a browser that never picked starts in the Hub's default")

    s, b = F.post(base + "/api/lang/settings", json.dumps({"default": "th", "apps": {"tv": ""}}).encode())
    t.eq(json.loads(b)["settings"].get("apps"), {}, "an empty lock means the app follows the hub again")

    js = (F.CODE / "shared" / "web" / "MICE-lang.js").read_text(encoding="utf-8")
    t.ok("encodeURIComponent(location.pathname)" in js, "the switch tells the hub which page it is on")
    t.ok("locked = idx.locked" in js, "the switch reads the page's lock")
    t.ok("sel.disabled = true" in js, "the picker is greyed out on a locked page")
    t.ok("?." not in js and "??" not in js, "the switch stays Chrome 75 safe")
    hub = (F.CODE / "main_python" / "web" / "hub.html").read_text(encoding="utf-8")
    t.ok('id="langDefault"' in hub and "langSettings.save()" in hub,
         "the Settings tab has the language card (hub.html rebuilt)")
