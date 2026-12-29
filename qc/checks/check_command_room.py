"""The command room shows every app to signed-in staff only, and one broken app never blanks it.

User 2026-12-23. No friend program, board or camera is touched: the hub is the isolated QC
hub, and the app probes are replaced by stand-ins.
"""
import json
import threading
import types

import qc as F

AREA = "hub"
TITLE = "command room: sign-in, app cards, pairs, and a card that fails"
SLOW = False


def run(t):
    base, main = F.start_hub()
    F.logout_qc()                      # start_hub signs in by itself
    code, _ = F.get(base + "/api/room")
    t.eq(code, 401, "not signed in: refused")

    F.login(base)
    code, body = F.get(base + "/api/room")
    t.eq(code, 200, "signed in: answered")
    got = json.loads(body) if code == 200 else {}
    ids = [a["id"] for a in got.get("apps", [])]
    t.ok(ids and "room" not in ids, "lists the apps, and not itself", str(ids))

    import command_room

    def app(app_id, **more):
        return dict(id=app_id, name=app_id, path="/app/%s/" % app_id, **more)

    hub = types.SimpleNamespace(
        ALONE=[None],
        read_partner=lambda pid: ({"open": "http://127.0.0.1:1"}, None),
        partner_launch=types.SimpleNamespace(answers=lambda url, timeout: False))
    room = command_room.CommandRoom(hub)
    card = room.card(app("friend", needs="all-jao"), True, None)
    t.eq((card["state"], card["start"]), ("off", "all-jao"), "a closed friend app can be started")

    def boom(out):
        raise RuntimeError("broken")
    room.of_bad = boom
    card = room.card(app("bad"), True, None)
    t.eq(card["state"], "unknown", "an app that fails is 'not known'")
    t.ok(card["problems"], "and is listed as needing a person")

    room.config = lambda: {"pairs": [{"a": "friend", "b": "bad", "does": "x"}]}
    pairs = room.pairs([room.card(app("friend", needs="all-jao"), True, None), card])
    t.eq(pairs[0]["off"], ["friend", "bad"], "a pair names which side is not ready")

    # "right now": the answered question is kept for staff, a failed one is not
    command_room.ANSWERS.clear()
    command_room.note_answer(b'{"text": "where is the toilet"}',
                             b'{"ok": true, "answer": "Left side", "person": "Blue Fox"}', "10.0.0.7", False)
    command_room.note_answer(b'{"text": "x"}', b'{"ok": false, "error": "no"}', "10.0.0.7", False)
    command_room.note_answer(b"not json", b"nor this", "10.0.0.7", False)
    rows = room.voice_now()
    t.eq([(r["who"], r["asked"], r["said"], r["where"]) for r in rows],
         [("Blue Fox", "where is the toilet", "Left side", "10.0.0.7")], "who asked what, and from where")
    hub.show = types.SimpleNamespace(status=lambda: {"running": True, "name": "Hello", "dev": "nong-1"})
    now = room.now()                   # this stand-in hub has no AI files: that part stays empty
    t.eq((now["shows"], now["ai"]), ([{"what": "Hello", "where": "nong-1"}], []),
         "a failing source is empty and the others still answer")

    # AI work: administrators only, named by the task title (made-up task, throwaway folder)
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        base_dir = Path(tmp).resolve()
        (base_dir / "handoff" / "tasks").mkdir(parents=True)
        (base_dir / "HANDOFF.md").write_text("x", encoding="utf-8")
        (base_dir / "handoff" / "tasks" / "a.md").write_text(
            "# Paint the sign\n\nOwner: claude\n\n## Doing now\nMixing paint\n", encoding="utf-8")
        hub.DATA, hub.asset = base_dir, lambda *parts: base_dir / "none.json"
        command_room.AI_SEEN.update(at=0.0, rows=[])
        room.read_ai()
        command_room.AI_SEEN["at"] = 10 ** 12        # fresh: no background read in this check
        rows = room.now(admin=True)["ai"]
        t.eq([(r["what"], r["doing"]) for r in rows], [("Paint the sign", "Mixing paint")], "an administrator sees the task")
        t.eq(room.now()["ai"], [], "other staff do not")
    command_room.AI_SEEN.update(at=0.0, rows=[])
    command_room.ANSWERS.clear()

    # the technician page: staff only, reads caches, never searches
    import tech_room

    def no_search(*a, **k):
        raise AssertionError("the technician page must not search")

    with tempfile.TemporaryDirectory() as tmp:
        base_dir = Path(tmp).resolve()
        (base_dir / ".local" / "logs").mkdir(parents=True)
        (base_dir / ".local" / "logs" / "hub.log").write_text(
            "all fine\n[hub] usb probe: failed\n", encoding="utf-8")
        (base_dir / "reports").mkdir()
        for name, status in (("1.json", "open"), ("2.json", "closed")):
            (base_dir / "reports" / name).write_text(
                json.dumps({"text": name, "status": status}), encoding="utf-8")
        claims = base_dir / "claims"
        claims.mkdir()
        for dev, port in (("live cam", 1), ("dead cam", 2)):
            (claims / ("cam-%d.json" % port)).write_text(
                json.dumps({"dev": dev, "port": port}), encoding="utf-8")
        real_peers = (tech_room.peers.folder, tech_room.peers.answers)
        tech_room.peers.folder, tech_room.peers.answers = lambda: claims, lambda port: port == 1
        try:
            tech = tech_room.TechRoom(types.SimpleNamespace(
                DATA=base_dir, REPORTS=base_dir / "reports", _reports_lock=threading.Lock(),
                _usbscan_cache={"at": 0.0, "usb": [
                    {"port": "COM9", "module": {"chip": "a", "name": "Nong", "type": "nong"}}]},
                MODULES=types.SimpleNamespace(age=None, find=no_search, cached=lambda: [
                    {"chip": "a", "ip": "10.0.0.5"}]),
                serial_ports_cached=lambda: [{"port": "COM9"}, {"port": "COM10"}],
                _flash_ports=set(), usb_in_use=lambda port: port == "COM9", _usb_open={},
                probe_usb_all=no_search, scan_modules=no_search))
            got = tech.read(admin=True)
            t.eq([(b["name"], [r["how"] for r in b["routes"]]) for b in got["boards"]],
                 [("Nong", ["cable", "wifi"])], "one board, both ways in, from the last search")
            t.eq([p["state"] for p in got["ports"]], ["busy", "free"], "what each port is doing")
            t.eq((got["searched"], got["failed"]), (None, []), "never searched, and every part answered")
            t.eq(got["log"], ["[hub] usb probe: failed"], "an administrator sees the error lines")
            t.eq(tech.read()["log"], None, "other staff do not")
            t.eq([r["text"] for r in got["reports"]], ["1.json"], "only open reports")
            t.eq([c["camera"] for c in got["cameras"]], ["live cam"], "a dead holder is left out")

            # two boards with no chip and the same id, on two buses, are two boards
            tech.hub._usbscan_cache = {"at": 1.0, "usb": [
                {"port": p, "rs485": [{"type": "lift", "id": 5}]} for p in ("COM3", "COM4")]}
            tech.hub.serial_ports_cached = lambda: 1 / 0
            got = tech.read()
            t.eq(len([b for b in got["boards"] if b["type"] == "lift"]), 2, "one board per bus")
            t.ok(got["searched"] is not None, "one search is enough to say when")
            t.eq((got["failed"], got["ports"]), (["ports"], []), "one broken part, the rest still shown")
        finally:
            tech_room.peers.folder, tech_room.peers.answers = real_peers

    code, _ = F.get(base + "/api/tech-room")
    t.eq(code, 200, "the technician page answers a signed-in person")
    F.logout_qc()
    code, _ = F.get(base + "/api/tech-room")
    t.eq(code, 401, "not signed in: refused")
    code, _ = F.get(base + "/app/room/tech.html")
    t.eq(code, 200, "the page itself is served")
    code, body = F.get(base + "/app/room/")
    t.ok(b"/app/room/tech.html" in (body if isinstance(body, bytes) else body.encode("utf-8")),
         "the command room links to the technician page")
