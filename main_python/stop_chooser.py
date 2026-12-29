"""The Stop chooser: list the running apps and connected boards, stop only the ticked ones (user 2026-12-10).

The list is read at the moment of asking from what the hub already knows (partner apps, the programs it
started, the boards it can reach), so a new app or board appears by itself. A board goes to its safe state:
`safeStop` in firmware/config/modules.json, commands every firmware version already has.
"""
import threading
import time

import partner_stop

PLAIN = ["MOVE STOP"]
SAYS = "Show and sound stop"


def _types(hub):
    return hub.registry.modules() if hub.registry else {}


def _who(m):
    return ("#%s %s" % (m.get("id"), m.get("name") or "")).strip()


def boards(hub):
    return [m for m in hub.modules_here() if m.get("routes")]


def quiet_show(hub):
    """The show clock first (it would start the boards again), then speech. -> boards told STREAM OFF."""
    try:
        hub.show.stop(freeze=False, why="somebody pressed stop")
    except Exception:                                        # noqa: BLE001
        pass
    # MOVE STOP silences a song but not a live stream (A4-5).
    return hub.hub_speak.off_all(hub.hub_speak.SPEECH.silence())


def stop_boards(hub, mods, commands_of=lambda m: PLAIN):
    """One thread per board, all at once: a busy cable must not hold up the next board (A22-1)."""
    got = []

    def one(m):
        for r in m.get("routes") or []:        # the first route that answers: one board, many ways in
            try:
                said = [str(hub.dev_cmd(r.get("dev"), c) or "") for c in commands_of(m)]
            except Exception:                                # noqa: BLE001
                continue
            # MOVE STOP goes to every board, also one that does not know it; the others must be accepted.
            got.append((_who(m), not any(s.startswith("ERR") for s in said[1:])))
            return
        got.append((_who(m), False))

    threads = [threading.Thread(target=one, args=(m,), daemon=True) for m in mods]
    for th in threads:
        th.start()
    deadline = time.time() + hub.PEER_WAIT + 2
    for th in threads:
        th.join(max(0.1, deadline - time.time()))
    done = list(got)
    said = {w for w, _ok in done}
    stopped = [w for w, ok in done if ok]
    failed = [w for w, ok in done if not ok]
    return {"ok": not failed, "stopped": stopped, "failed": failed,
            "slow": [_who(m) for m in mods if _who(m) not in said]}


def _entries(hub):
    return hub.EXT.partners_here(hub._partner_templates())


def _ours(hub):
    return [hub.HERE.parent / "apps"]


def targets(hub, life):
    """What can be stopped right now."""
    apps = partner_stop.running(_entries(hub), _ours(hub), hub.children.CHILDREN.names())
    types = _types(hub)
    return {"ok": True, "mice": bool(life.state()["canStop"]),
            "apps": [{"key": k, "name": n} for k, n in apps.items()],
            "boards": [{"key": m["key"], "name": m.get("name") or _who(m),
                        "limp": "RELAX" in types.get(m.get("type"), {}).get("safeStop", []),
                        "says": types.get(m.get("type"), {}).get("stopSays", SAYS)}
                       for m in boards(hub)]}


def choose(hub, life, asked):
    """asked: {apps: [key], boards: [key], mice: bool}. Boards first, then apps, then MICE itself."""
    apps, keys = set(map(str, asked.get("apps") or [])), set(map(str, asked.get("boards") or []))
    out = {"ok": True, "stopped": [], "failed": [], "slow": [], "apps": []}
    entries = _entries(hub)
    now = partner_stop.running(entries, _ours(hub), hub.children.CHILDREN.names()) if asked.get("mice") else {}
    mods = [m for m in boards(hub) if m["key"] in keys]
    if mods:
        types = _types(hub)
        quiet_show(hub)
        out.update(stop_boards(hub, mods, lambda m: types.get(m.get("type"), {}).get("safeStop", PLAIN)))
    if apps:
        names = partner_stop.stop_all(entries, _ours(hub), only=apps)
        ended = hub.children.CHILDREN.stop_all(wanted=lambda n: partner_stop.child_key(n, entries) in apps)
        out["apps"] = sorted(set(names) | set(ended))
        hub.partner_launch.forget(apps)                  # a stopped app starts fresh on the next Open
    if asked.get("mice"):
        if not life.state()["canStop"]:
            return dict(out, ok=False)
        hub.STOP_KEEP.clear()
        hub.STOP_KEEP.update(set(now) - apps)                # left unticked: still running after MICE ends
        threading.Timer(1.0, life.stop).start()              # answer first: the stop ends this hub
    return out
