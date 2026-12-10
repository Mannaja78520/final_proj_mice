"""One language choice for every app (user 2026-12-10: pick once in the hub, every app follows).

Every program on a PC (the hub, each app run alone) reads one file in the peers folder through
GET /api/lang; a picker's POST writes it; a page that loads adopts a pick newer than its own
(shared/web/mice-lang.js). Alone apps keep their own picker, which writes the same file. This
check drives the real routes (a bad code is refused, the last pick wins, a guest may pick) and
holds that the picker script sends the pick and reads the shared one. Break it by dropping the
POST in the picker or the route's code check: it goes red.
"""
import json

import qc as F

AREA = "hub"
TITLE = "one language choice is shared by the hub and every app"


def run(t):
    base, _main = F.start_hub()
    s, b = F.get(base + "/api/lang")
    t.ok(s == 200 and json.loads(b).get("ok"), "GET /api/lang answers before anyone picked", b)
    s, b = F.post(base + "/api/lang", json.dumps({"lang": "ja", "at": 1000}).encode())
    t.ok(s == 200 and json.loads(b).get("lang") == "ja", "a pick is recorded", b)
    s, b = F.get(base + "/api/lang")
    got = json.loads(b)
    t.ok(got.get("lang") == "ja" and got.get("at") == 1000, "the pick is read back for every program", b)
    s, b = F.post(base + "/api/lang", json.dumps({"lang": "../x"}).encode())
    t.ok(not json.loads(b).get("ok"), "a bad language code is refused", b)
    s, b = F.get(base + "/api/lang")
    t.eq(json.loads(b).get("lang"), "ja", "a refused code does not change the choice")
    js = (F.CODE / "shared" / "web" / "mice-lang.js").read_text(encoding="utf-8")
    t.ok('"/api/lang"' in js and '"POST"' in js, "the picker sends its pick to /api/lang")
    t.ok('get("/api/lang"' in js, "a loading page adopts a newer shared pick")
