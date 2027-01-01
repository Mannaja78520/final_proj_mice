"""The system map is current, every app is explained, and a change's reach is named.

User 2027-01-01: a map of what links to what, for the AIs and for a buyer. A stale
map is worse than none, so apps/room/map.json must equal what tools/system_map.py
reads from the code now.
"""
import json
import sys

import qc as F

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
    for lang in ("th", "zh", "ja"):
        have = strings(lang)
        miss = [n["id"] for n in data["nodes"] if n["says"] and not have.get(n["says"])]
        t.ok(not miss, "the sentences are translated (%s)" % lang, str(miss))

    ids = {n["id"] for n in data["nodes"]}
    t.ok(not [l for l in data["links"] if l["from"] not in ids or l["to"] not in ids],
         "no link points at a missing part")
    link = {(l["from"], l["to"]): l["apis"] for l in data["links"]}
    t.ok("/api/gacha/game" in link.get(("all-jao", "gacha"), []), "a win reaching the prize machine is found")

    hit = m.impact("main_python/hub_api_gacha.py", F.CODE, data)["apps"]
    t.ok({"gacha", "all-jao"} <= set(hit), "a prize route change names the app and its caller", str(hit))
    t.ok("boards" in m.impact("firmware/src/core/Identity.cpp", F.CODE, data)["apps"],
         "a firmware change names the boards")
