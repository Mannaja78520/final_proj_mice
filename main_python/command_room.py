"""The command room's answer (GET /api/room): every app, its state, a few numbers,
what needs a person, and which apps work together.

User 2026-12-23: one place to see all apps. It only READS what each app already
knows; no probe here may touch a board or a camera, because the page asks every
few seconds. Pairs and hidden apps are data in config/room.json.
"""
import json
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import ai_status
import peers

TIMEOUT = 1.0
RECENT_SECONDS = 30 * 60
# What the voice app answered lately (user 2026-12-23: what is it answering, to
# whom, from which device). Memory only, never written to disk: visitors' words.
ANSWERS = deque(maxlen=20)
ANSWERS_LOCK = threading.Lock()
# reading every task file takes over a second, and the page asks every 10 s
AI_SECONDS = 30
AI_SEEN = {"at": 0.0, "rows": []}


def _short(value, limit):
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def note_answer(sent, got, address, here):
    """Keep one /api/voice/ask exchange for the page. Never raises."""
    try:
        req = json.loads((sent or b"{}").decode("utf-8") or "{}")
        out = json.loads(got.decode("utf-8") or "{}")
        if not out.get("answer"):
            return
        row = {"ts": time.time(), "who": _short(out.get("person"), 60),
               "asked": _short(req.get("text"), 140), "said": _short(out.get("answer"), 200),
               "where": "" if here else str(address)}
        with ANSWERS_LOCK:
            ANSWERS.appendleft(row)
    except (ValueError, TypeError, AttributeError):
        pass


class CommandRoom:
    def __init__(self, hub):
        self.hub = hub

    def config(self):
        try:
            got = self.hub.registry.load(self.hub.asset("config", "room.json"))
        except Exception:                                    # noqa: BLE001 - broken file = no pairs
            got = {}
        return got if isinstance(got, dict) else {}

    def apps_to_show(self):
        hidden = set(self.config().get("hide") or []) | {"room"}
        return [a for a in self.hub.hub_apps()
                if a.get("show", True) and not a.get("web") and a.get("id") not in hidden]

    # ------------------------------------------------------- one app's card
    def card(self, app, here, neighbours):
        """`neighbours` is None inside the full hub, else {app id: its address}
        for the apps running beside this standalone one."""
        pid = app.get("needs")
        out = {"id": app["id"], "name": app.get("name") or app["id"],
               "path": app.get("path") or "", "state": "ready", "numbers": [],
               "problems": [], "start": ""}
        try:
            if pid:
                self.friend(out, pid)
            elif neighbours is not None and app["id"] != self.hub.ALONE[0].app["id"]:
                url = neighbours.get(app["id"])
                if url is None:
                    out.update(state="off", path="")
                    return out
                # 127.0.0.1 means nothing on a phone: link only at this PC
                out["path"] = url.rstrip("/") + out["path"] if here else ""
            extra = getattr(self, "of_" + app["id"].replace("-", "_"), None)
            if extra:
                extra(out)
        except Exception:                                    # noqa: BLE001 - one app must not blank the page
            out.update(state="unknown", numbers=[])
            out["problems"].append("Could not check this app")
        return out

    def friend(self, out, pid):
        entry, _error = self.hub.read_partner(pid)
        if not entry:
            out["state"] = "unknown"
            return
        url = (entry.get("api") or entry.get("open") or "").rstrip("/") + (entry.get("health") or "/")
        if not self.hub.partner_launch.answers(url, TIMEOUT):
            out.update(state="off", start=pid)

    @staticmethod
    def number(out, label, value):
        out["numbers"].append({"label": label, "value": value})

    # ----------------------------- what each app can say about itself
    def of_gacha(self, out):
        import hub_api_gacha
        machine = hub_api_gacha.gacha()
        per = machine.stats()
        self.number(out, "Prizes given in this event", sum(per["machine"].values()))
        self.number(out, "Refused in this event", sum(per["refused"].values()))
        self.number(out, "Prize machines", len(machine.cfg().get("machines") or []))

    def of_faces(self, out):
        import hub_api_faces
        got, code = hub_api_faces.ask("GET", what="/state", timeout=TIMEOUT)
        watching = code == 200 and bool(got.get("watching"))
        self.number(out, "Following faces now", "Yes" if watching else "No")

    def of_voice(self, out):
        state = self.hub.VOICE_HELPER.state()
        if state.get("running"):
            return
        out["state"] = "starting" if state.get("starting") else "off"
        if state.get("why"):
            out["problems"].append("The voice helper stopped")

    def of_camera(self, out):
        import cam_sources
        import hub_api_faces
        got = cam_sources.load()
        cams = got.get("cams") or {}
        self.number(out, "Cameras added", len(cams))
        if got.get("face") and hub_api_faces.ask("GET", what="/state", timeout=TIMEOUT)[1] != 200:
            out["problems"].append("Face recognition is on for a camera, but the face helper is not running")

    # ------------------------------------------------- what happens now
    def voice_now(self):
        cut = time.time() - RECENT_SECONDS
        with ANSWERS_LOCK:
            rows = [r for r in ANSWERS if r["ts"] >= cut][:5]
        return [dict({k: r[k] for k in ("who", "asked", "said", "where")},
                     at=time.strftime("%H:%M", time.localtime(r["ts"]))) for r in rows]

    def prizes_now(self):
        import hub_api_gacha
        machine = hub_api_gacha.gacha()
        rows = [r for r in machine.log_rows(100) if r.get("kind") == "dispense"][-5:]
        return [{"who": _short(r.get("person"), 60), "item": _short(machine.item_label(r.get("item")), 60),
                 "where": r.get("machine") or "", "at": str(r.get("time") or "")[:16]}
                for r in reversed(rows)]

    def cameras_now(self):
        import hub_api_faces

        def ask(camera=""):
            what = "/present?seconds=10" + ("&camera=" + quote(camera) if camera else "")
            got, code = hub_api_faces.ask("GET", what=what, timeout=TIMEOUT)
            return got if code == 200 and isinstance(got, dict) else {}

        everywhere = ask()
        out = []
        for camera in (everywhere.get("cameras") or [""])[:4]:
            got = ask(camera) if camera else everywhere
            names = [_short(p.get("callAs") or p.get("who"), 60)
                     for p in got.get("people") or [] if isinstance(p, dict)]
            if names or got.get("unknownNow"):
                out.append({"where": camera, "who": [n for n in names if n][:8],
                            "unknown": int(got.get("unknownNow") or 0)})
        return out

    def show_now(self):
        got = self.hub.show.status()
        if not got.get("running"):
            return []
        return [{"what": _short(got.get("name"), 60), "where": str(got.get("dev") or "")}]

    def ai_now(self):
        """The last list read; an old one starts a new read behind the page's back."""
        if time.time() - AI_SEEN["at"] >= AI_SECONDS:
            AI_SEEN["at"] = time.time()
            threading.Thread(target=self.read_ai, daemon=True).start()
        return AI_SEEN["rows"]

    def read_ai(self):
        got = ai_status.AiStatus.from_config(
            self.hub.DATA, self.hub.asset("config", "ai_status.json")).read()
        AI_SEEN["rows"] = [{"who": " ".join(x for x in (t.get("agent"), t.get("model")) if x),
                            "what": t.get("name") or "", "doing": _short(t.get("activity"), 120)}
                           for t in got.get("tasks") or [] if t.get("state") == "working"][:6]

    def now(self, admin=False):
        out = {}
        for key, ask in (("voice", self.voice_now), ("cameras", self.cameras_now),
                         ("shows", self.show_now), ("prizes", self.prizes_now),
                         ("ai", self.ai_now if admin else list)):
            try:
                out[key] = ask()
            except Exception:                                # noqa: BLE001 - one source must not blank the page
                out[key] = []
        return out

    # ------------------------------------------------------------ the page
    def read(self, here=True, admin=False):
        apps = self.apps_to_show()
        neighbours = None
        if self.hub.ALONE[0]:
            neighbours = {p.get("app"): p.get("url", "")
                          for p in peers.peers(skip_port=self.hub.ALONE[0].port)}
        with ThreadPoolExecutor(max_workers=8) as pool:
            cards = list(pool.map(lambda a: self.card(a, here, neighbours), apps))
        problems = [{"name": c["name"], "path": c["path"], "says": says}
                    for c in cards for says in c.pop("problems")]
        return {"ok": True, "apps": cards, "problems": problems,
                "pairs": self.pairs(cards), "now": self.now(admin)}

    def pairs(self, cards):
        by_id = {c["id"]: c for c in cards}
        out = []
        for pair in self.config().get("pairs") or []:
            a, b = by_id.get(pair.get("a")), by_id.get(pair.get("b"))
            if a and b:
                out.append({"a": a["name"], "b": b["name"], "does": pair.get("does") or "",
                            "off": [c["name"] for c in (a, b) if c["state"] != "ready"]})
        return out
