"""Every camera the rig can see, as ONE list (user 2026-11-23).

Asked for: *one camera system - ESP32-CAM boards and any other camera used at
the same time by recording, face recognition and, later, a window or stream for
other people*. cam_relay.py already makes ONE connection per camera and feeds
every viewer; what was missing is a single place that knows which cameras exist
and can open any of them the same way.

What is switched on for a camera (live view, virtual camera, face recognition,
how it is mounted) is kept under the PHYSICAL camera, not its name (user
2026-12-23): see cam_identity.py.

A camera is named by its `dev`, the string the hub already uses everywhere:

    wifi:<ip>     an ESP32-CAM board (found by the scan)
    pc:<name>     a webcam on this PC (found by ffmpeg)
    cam:<id>      one a person added: a network link, or the demo camera

`relay_for(dev)` gives the shared relay for any of them, so
/api/dev/cam.stream?dev=<dev> works for all, and the face watcher, the watch
window and a recording all read the same relay. What a person added lives in
.local/cameras.json (git-ignored: a link can carry a camera's password);
what KINDS exist is data (config/cameras.json).
"""
import ipaddress
import json
import os
import re
import secrets
import sys
import threading
import time
import urllib.parse
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_MAIN_PYTHON = _HERE.parent.parent / "main_python"
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if _MAIN_PYTHON.is_dir() and str(_MAIN_PYTHON) not in sys.path:
    sys.path.insert(0, str(_MAIN_PYTHON))

import cam_identity                                        # noqa: E402
import cam_relay                                           # noqa: E402
import camera_share                                        # noqa: E402
import cam_web                                             # noqa: E402
import peers                                               # noqa: E402

_hub = None
_lock = threading.Lock()


def bind(hub):
    global _hub
    _hub = hub


class UrlCamRelay(cam_relay.PcCamRelay):
    """A camera reached by a link (or the demo): read by one ffmpeg, shared."""
    GONE = "the camera gave no picture - check the link, its password, and that it is switched on"


def config():
    """config/cameras.json, read per call (MICE_CAMERAS_CONFIG points a check at its own)."""
    path = Path(os.environ.get("MICE_CAMERAS_CONFIG") or _hub.asset("config", "cameras.json"))
    try:
        return _hub.registry.load(path) or {}
    except Exception:                                        # noqa: BLE001
        return {}


def store_path():
    return Path(os.environ.get("MICE_CAMERAS_DATA") or
                (Path(_hub.DATA) / ".local" / "cameras")) / "cameras.json"


def load():
    try:
        got = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    got.setdefault("sources", [])
    got.setdefault("face", [])
    got.setdefault("turn", {})
    got.setdefault("cams", {})
    return got


def save(data):
    p = store_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


# ------------------------------------------------------------ validating
def check_link(link, kind):
    """-> (clean link, why-not). Only the schemes the kind allows, and never
    this PC or a link-local address: ffmpeg runs with the hub's rights, so a
    link to 127.0.0.1 (the hub itself, a loop) or 169.254.x (cloud metadata)
    would turn "add a camera" into "read anything on this PC"."""
    link = (link or "").strip()
    if not link or len(link) > 300 or any(c in link for c in " \t\r\n\0"):
        return "", "that link is empty, too long or has spaces in it"
    u = urllib.parse.urlparse(link)
    if u.scheme.lower() not in (kind.get("schemes") or []):
        return "", "the link must start with " + " or ".join(
            s + "://" for s in kind.get("schemes") or [])
    host = (u.hostname or "").lower()
    if not host:
        return "", "that link has no camera address in it"
    try:
        ip = ipaddress.ip_address(host)
        bad = ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast
    except ValueError:
        bad = host == "localhost" or host.endswith(".localhost")
    if bad:
        return "", "that address is this PC itself - give the camera's own address"
    return link, ""


def mask(link):
    """The link without its login: what a page or a log may show."""
    u = urllib.parse.urlparse(link)
    return "%s://%s%s" % (u.scheme, u.hostname or "", (":%d" % u.port) if u.port else "")


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:20]
    return s or "camera"


# ------------------------------------------------------------ add / remove
def add(name, kind, link=""):
    """-> (source, why-not)."""
    kinds = config().get("kinds") or {}
    spec = kinds.get(kind)
    name = " ".join((name or "").split())[:40]
    if not spec:
        return None, "unknown kind of camera"
    if not name:
        return None, "give the camera a name"
    value = ""
    if spec.get("needs") == "value":
        value, why = check_link(link, spec)
        if why:
            return None, why
    with _lock:
        data = load()
        if len(data["sources"]) >= int(config().get("maxSources") or 32):
            return None, "that is as many added cameras as this hub keeps"
        if any(s["name"].lower() == name.lower() for s in data["sources"]):
            return None, "a camera is already called that"
        src = {"id": "%s-%s" % (slug(name), secrets.token_hex(2)), "name": name,
               "kind": kind, "value": value}
        data["sources"].append(src)
        save(data)
    return src, ""


def remove(sid):
    with _lock:
        data = load()
        keep = [s for s in data["sources"] if s["id"] != sid]
        if len(keep) == len(data["sources"]):
            return False
        data["sources"] = keep
        data["face"] = [d for d in data["face"] if d != "cam:" + sid]
        data["cams"].pop("cam:" + sid, None)
        save(data)
    # let go of the camera now: nobody should keep watching a removed source
    with cam_relay.CamRelay._all_lock:
        cam_relay.CamRelay._all.pop("cam:" + sid, None)
    return True


_keys = {}            # dev -> identity key, as last listed


def key_of(dev, data=None):
    """The physical camera behind `dev` (boards and added cameras: their id)."""
    if dev.startswith("cam:"):
        return dev
    if dev.startswith("pc:"):
        found = cam_relay.listed_device(dev[3:])
        if found is not None:
            return cam_identity.key_for(found.name, found.alt_name)
    if dev in _keys:
        return _keys[dev]
    cams = (data or load())["cams"]
    return next((k for k, c in cams.items() if c.get("dev") == dev), dev)


def _adopt_old(data, key, dev):
    """Move what was kept under the camera's name (before 2026-12-23)."""
    changed = False
    if dev in data["face"]:
        data["face"].remove(dev)
        data["cams"].setdefault(key, {"dev": dev})["face"] = True
        changed = True
    if dev in data["turn"]:
        data["cams"].setdefault(key, {"dev": dev})["turn"] = data["turn"].pop(dev)
        changed = True
    return changed


def set_pref(dev, what, value):
    """Remember one switch of one camera. Only one camera is shared as the
    virtual camera at a time (one driver), so "share" moves."""
    with _lock:
        data = load()
        key = key_of(dev, data)
        _adopt_old(data, key, dev)
        if what == "share":
            for c in data["cams"].values():
                c.pop("share", None)
        entry = data["cams"].setdefault(key, {})
        entry["dev"] = dev
        if value:
            entry[what] = value
        else:
            entry.pop(what, None)
        save(data)
    return key


def stop_sharing():
    """The virtual camera was switched off by a person: do not start it again."""
    with _lock:
        data = load()
        for c in data["cams"].values():
            c.pop("share", None)
        save(data)


def set_face(dev, on):
    """Mark a camera as one the face watcher reads (the watcher follows this list)."""
    set_pref(dev, "face", bool(on))


def set_turn(dev, deg):
    """Keep how far this PC turns a camera's picture; a running reader restarts."""
    if deg != 0 and deg not in cam_relay.TURNS:
        return False
    set_pref(dev, "turn", deg)
    with cam_relay.CamRelay._all_lock:
        relay = cam_relay.CamRelay._all.get(dev)
    if relay is not None:
        relay.turn = deg
    return True


def set_mirror(dev, on):
    """Keep whether this PC flips a camera's picture left to right; a running
    reader restarts."""
    set_pref(dev, "mirror", bool(on))
    with cam_relay.CamRelay._all_lock:
        relay = cam_relay.CamRelay._all.get(dev)
    if relay is not None:
        relay.mirror = bool(on)


def use_old(dev, old):
    """Give a camera never seen before the settings of one that is gone (the
    same model moved to another USB port). -> False if that is not so."""
    with _lock:
        data = load()
        key = key_of(dev, data)
        model = cam_identity.model_of(key)
        if (not model or key in data["cams"] or old not in data["cams"]
                or cam_identity.model_of(old) != model):
            return False
        data["cams"][key] = dict(data["cams"].pop(old), dev=dev)
        save(data)
    return True


def _turn_of(dev, got):
    """Set the saved turn and mirror on a reader (a face stream uses its parent's)."""
    relay = got[0]
    if relay is not None:
        data = load()
        entry = data["cams"].get(key_of(dev, data)) or {}
        reader = getattr(relay, "parent", relay)
        reader.turn = entry.get("turn") or data["turn"].get(dev, 0)
        reader.mirror = bool(entry.get("mirror"))
    return got


# ------------------------------------------------------------ opening one
def _expand(spec, link):
    run = []
    scheme = urllib.parse.urlparse(link).scheme.lower() if link else ""
    for a in spec.get("run") or []:
        if a == "{input}":
            run += list((spec.get("extra") or {}).get(scheme, [])) + ["-i", link]
        else:
            run.append(str(a))
    return run


def relay_for(dev, pc_cfg=None, stream=""):
    """(relay, why-not) for any camera that is read by the hub itself
    (pc: and cam:). A board (wifi:) is the caller's own path."""
    if dev.startswith("pc:"):
        return _pc_or_peer(dev, pc_cfg or {}, stream=stream)
    if dev.startswith("cam:"):
        src = next((s for s in load()["sources"] if s["id"] == dev[4:]), None)
        spec = (config().get("kinds") or {}).get(src["kind"]) if src else None
        if not src or not spec:
            return None, "no camera is added with that name"
        return _turn_of(dev, (UrlCamRelay.get(dev, run=_expand(spec, src.get("value", ""))), ""))
    if dev.startswith("web:"):
        relay = cam_web.get(dev)
        return (relay, "") if relay else (None, "that device is not sending its camera now")
    return None, "not a camera the hub reads itself"


_claims = {}          # dev -> (when, (mine, owner)): asking the folder every frame is waste


def _pc_or_peer(dev, pc_cfg, stream=""):
    """This PC's webcam, opened by ONE program on the PC (user 2026-11-23).

    Whoever asks first owns the camera (peers.claim_camera); a second MICE
    program - the hub and Voice alone, two apps alone - reads the OWNER's
    picture instead of opening the webcam again, which gives black frames."""
    if dev == "pc:":
        # "the first webcam": claim it under its real name, or this and the
        # named form of the same camera would be two claims and two opens
        # (PC test 2026-11-23: Cameras alone, then the hub = 503 for both).
        names = cam_relay.pc_devices(pc_cfg)
        if names:
            dev = "pc:" + names[0]
    now = time.time()
    when, got = _claims.get(dev, (0.0, None))
    if not got or now - when > 5:
        got = camera_share.acquire(dev, _hub.PORT, app_id="camera", stream=stream, can_share_stream=True)
        _claims[dev] = (now, got)
    if got.get("mode") == "owner":
        return _turn_of(dev, cam_relay.pc_relay(pc_cfg, dev[3:], stream=stream))
    if got.get("mode") == "shared" and got.get("streamUrl"):
        spec = (config().get("kinds") or {}).get("link")
        if not spec:
            return None, camera_share.busy_notice()["message"]
        key = dev + "@peer" + ((":" + stream) if stream else "")
        return UrlCamRelay.get(key, run=_expand(spec, got["streamUrl"])), ""
    return None, got.get("error") or camera_share.busy_notice()["message"]


def is_hub_read(dev):
    return dev.startswith(("pc:", "cam:", "web:"))


# ------------------------------------------------------------ the list
def _relays(dev):
    """Every relay that serves `dev`, also one borrowed from another program
    that already holds the camera (key "<dev>@peer[:stream]")."""
    if dev.startswith("web:"):
        relay = cam_web.get(dev)
        return [relay] if relay else []
    key = dev[5:] if dev.startswith("wifi:") else dev
    with cam_relay.CamRelay._all_lock:
        return [r for k, r in cam_relay.CamRelay._all.items()
                if k == key or k.startswith(key + "@peer")]


def _usage(dev):
    """(count, list) of who watches `dev`, both from one read per relay so the
    number on the card never disagrees with the list under it."""
    count, out = 0, []
    for r in _relays(dev):
        if hasattr(r, "viewer_list"):
            with r.cond:
                found = r.viewer_list()
            count, out = count + len(found), out + found
        else:
            count += r.viewers
    return count, out


def listing(boards, pc_names):
    """Every camera, one shape. `boards` = [{dev,name,id,ip}] of ESP32 cameras
    (the caller's scan), `pc_names` = this PC's webcams."""
    rows = [(b["dev"], b.get("name") or ("camera %s" % b.get("id")), "esp32",
             "board:%s" % (b.get("chip") or b.get("id") or b["dev"]),
             {"id": b.get("id"), "live": b["dev"].startswith("wifi:"),
              "where": b["dev"].split(":", 1)[-1]}) for b in boards]
    for n in pc_names:
        rows.append(("pc:" + n, n, "usb", None, {"where": "this PC"}))
    rows += [("web:" + sid, name, "web", "web:" + sid, {"where": "another device's browser"})
             for sid, name, _v in cam_web.rows()]
    kinds = config().get("kinds") or {}
    with _lock:
        data = load()
        for s in data["sources"]:
            spec = kinds.get(s["kind"]) or {}
            rows.append(("cam:" + s["id"], s["name"], s["kind"], "cam:" + s["id"],
                         {"removable": True, "id": s["id"], "known": bool(spec),
                          "where": mask(s["value"]) if s.get("value") else spec.get("label", "")}))
        before = json.dumps(data, sort_keys=True)
        for i, (dev, name, kind, key, more) in enumerate(rows):
            if key is None:
                found = cam_relay.listed_device(name)
                key = cam_identity.key_for(name, found.alt_name if found else "")
            _keys[dev] = key
            _adopt_old(data, key, dev)
            if key in data["cams"]:
                # a name like "#2" can move to another camera: one owner each
                for other in data["cams"].values():
                    if other.get("dev") == dev:
                        other.pop("dev")
                data["cams"][key].update(dev=dev, name=name)
            rows[i] = (dev, name, kind, key, more)
        if json.dumps(data, sort_keys=True) != before:
            save(data)

    here = {r[3] for r in rows}
    out = []
    for dev, name, kind, key, more in rows:
        kept = data["cams"].get(key) or {}
        viewers, watching = _usage(dev)
        d = {"dev": dev, "name": name, "kind": kind, "key": key,
             "viewers": viewers, "viewerList": watching,
             "face": bool(kept.get("face")),
             "keepLive": bool(kept.get("live")), "share": bool(kept.get("share")),
             "live": True, "removable": False, "turn": kept.get("turn", 0),
             "mirror": bool(kept.get("mirror"))}
        model = cam_identity.model_of(key)
        if model and not kept:
            d["previous"] = [{"key": k, "name": c.get("name") or "camera"}
                             for k, c in data["cams"].items()
                             if k not in here and cam_identity.model_of(k) == model]
        d.update(more)
        out.append(d)
    return out
