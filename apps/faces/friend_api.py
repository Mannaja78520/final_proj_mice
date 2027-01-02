"""What we asked Face_Regonize to build, spoken in ONE place (system A13).

The brief (Claude Doc "API ที่ขอจาก Face_Regonize", 2026-10-09) asks them for
POST /api/look, a per-camera "who is here now", strangers in the live feed and
a name each person likes to be called. Their main has all of it now (read
2027-01-01, their c847deb: look.py, nodes.py). The codename, visitor and zone
routes in `asks` are only on their branch feature/visitor-codename, not main.

So every route here is used only once THEIR /openapi.json lists it, and every
path and field name comes from config/partners.json `asks`. When their names
differ, the fix is that entry.
The watcher (service.py, look.py) and the voice helper both read through here,
so the two can never disagree about what a person looks like.

No picture is kept unless an admin switched it on for that camera: /api/look
is sent keep=false, and an answer that does not say "kept": false is then
treated as a refusal, never as a result.
"""
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

# Their self-description, per address: (fetched at, paths or None, why).
# Read again after this long, so their update is noticed without a restart.
SPEC_TTL = 30.0
_specs = {}


def asks(entry, name=""):
    a = (entry or {}).get("asks") or {}
    return a.get(name) or {} if name else a


def _api(entry):
    return str((entry or {}).get("api") or "").rstrip("/")


def spec_paths(entry, timeout=3.0):
    """({path: {method: ...}} or None, why). None = could not ask (app off)."""
    api = _api(entry)
    where = asks(entry).get("spec") or "/openapi.json"
    if not api:
        return None, "config/partners.json does not say where the face app is"
    now = time.time()
    got = _specs.get(api)
    if got and now - got[0] < SPEC_TTL:
        return got[1], got[2]
    try:
        with urllib.request.urlopen(api + where, timeout=timeout) as r:
            paths, why = (json.loads(r.read().decode("utf-8")).get("paths") or {}), ""
    except urllib.error.HTTPError as e:              # it answered: no description
        paths, why = {}, "%s answered %s" % (where, e.code)
    except (OSError, ValueError) as e:
        # Not cached: an app that is starting must be asked again next time.
        return None, "the face app is not answering (%s)" % e
    _specs[api] = (now, paths, why)
    return paths, why


def offers(entry, name, timeout=3.0):
    """(True | False | None, why). Whether their app has the route we asked
    for under `name` (look, present). None = could not ask."""
    a = asks(entry, name)
    if not a.get("path"):
        return False, "config/partners.json asks nothing called %s" % name
    paths, why = spec_paths(entry, timeout)
    if paths is None:
        return None, why
    if (paths.get(a["path"]) or {}).get(a.get("method") or "get"):
        return True, ""
    return False, why or "%s %s is not in their version yet" % (
        (a.get("method") or "get").upper(), a["path"])


def person(entry, raw, field_map=None):
    """One face or person from ANY of their answers, in our shape.

    `field_map` lets a source with its own names (the feed's `map`) win; the
    rest come from asks.person. A face is known only when its status says
    matched AND it carries a name or id - a stranger never gets a name here.
    """
    m = dict(asks(entry, "person"))
    m.update({k: v for k, v in (field_map or {}).items() if v})
    g = lambda k, d="": raw.get(m.get(k) or k, d) if isinstance(raw, dict) else d  # noqa: E731
    who = str(g("who") or "").strip()
    pid = str(g("id") or "")
    status = str(g("status") or ("matched" if who else "unknown"))
    known = status == (m.get("matched") or "matched") and bool(who or pid)
    box = g("box", None)
    if not (isinstance(box, list) and len(box) == 4
            and all(isinstance(v, (int, float)) for v in box)):
        box = None
    return {"who": who if known else "", "id": pid if known else "",
            "first": str(g("first") or "") if known else "",
            "known": known, "status": status,
            "callAs": str(g("callAs") or "") if known else "",
            "title": str(g("title") or "") if known else "",
            "lang": str(g("lang") or ""), "box": box, "score": g("score", None),
            "lastSeen": str(g("lastSeen") or "")}


def area(p):
    """The size of a face's box: the biggest one is the closest, and the
    closest is taken to be the person talking (brief 3.5 item 5)."""
    b = p.get("box")
    return max(0.0, (b[2] - b[0])) * max(0.0, (b[3] - b[1])) if b else 0.0


def nearest_first(people):
    return sorted(people, key=area, reverse=True)


def front(faces, cfg):
    """Who is being called (user 2026-12-25) -> (judged, face).

    One face out of everybody, known or not: the biggest of those close enough
    (`minSize`, face height as a part of the picture) and near the middle
    (`centerWidth`, a part of the width). Judged with face None = nobody is in
    front. Not judged = switched off, or boxes that are missing or not 0-1:
    the caller then does what it did before."""
    cfg = cfg if isinstance(cfg, dict) else {}
    if not cfg.get("on"):
        return False, None
    near = []
    for f in faces:
        b = f.get("box")
        if not b or len(b) != 4 or max(b) > 1.5:
            return False, None
        if (b[3] - b[1] >= float(cfg.get("minSize") or 0)
                and abs((b[0] + b[2]) / 2 - 0.5) <= float(cfg.get("centerWidth") or 1) / 2):
            near.append(f)
    return True, max(near, key=area) if near else None


def multipart(fields, file_field, jpeg):
    """(body, content type) for one JPEG plus plain fields."""
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                      % (b, k, v)).encode("utf-8"))
    parts.append(('--%s\r\nContent-Disposition: form-data; name="%s"; '
                  'filename="frame.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
                  % (b, file_field)).encode("utf-8"))
    parts += [jpeg, ("\r\n--%s--\r\n" % b).encode("utf-8")]
    return b"".join(parts), "multipart/form-data; boundary=" + b


def look(entry, token, jpeg, camera="", timeout=5.0, keep=False):
    """Ask who is in ONE frame. -> (state, faces, detail).

    state: "ok", "kept" (it did not promise to keep nothing - stop sending),
    or a name from asks.look.codes (busy, loading, tooBig, login, badImage),
    "refused" for any other answer, "off" when nothing answered.
    faces: our person() shape, nearest first, strangers included.
    keep: only for a camera an admin switched on (the Faces page). Their app
    may then keep face pictures, and "kept": true is accepted.
    """
    a = asks(entry, "look")
    if len(jpeg) > int(a.get("maxBytes") or 2 * 1024 * 1024):
        return "tooBig", [], "%d bytes is over their limit" % len(jpeg)
    fields = {k: str(v).replace("{camera}", camera)
              for k, v in (a.get("form") or {}).items()}
    fields[a.get("keepField") or "keep"] = "true" if keep else "false"
    body, ctype = multipart(fields, a.get("field") or "photo", jpeg)
    req = urllib.request.Request(_api(entry) + a["path"], data=body,
                                 headers={"Authorization": "Bearer " + token,
                                          "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            got = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return (a.get("codes") or {}).get(str(e.code), "refused"), [], "answered %s" % e.code
    except (OSError, ValueError) as e:
        return "off", [], str(e)
    # THE PROMISE IS READ, NOT ASSUMED: the whole point of this route is that
    # nothing is stored, and an answer that does not say so is not trusted.
    if not keep and got.get(a.get("kept") or "kept") is not False:
        return "kept", [], "the answer did not say kept: false"
    faces = []
    least = float(a.get("minSure") or 0)
    for raw in got.get(a.get("faces") or "faces") or []:
        if isinstance(raw, dict):
            sure = raw.get(a.get("sure") or "face_score")
            # Their detector also boxes the back of a head, unsurely. A face
            # they recognised is kept however unsure the box was.
            if (isinstance(sure, (int, float)) and sure < least
                    and not person(entry, raw)["known"]):
                continue
            # A code name rides along when their app has code names on.
            code = str(raw.get("codename") or "")
            faces.append(dict(person(entry, raw), codename=code) if code
                         else person(entry, raw))
    return "ok", nearest_first(faces), "%s ms" % got.get(a.get("took") or "took_ms", "?")


def identify(entry, token, jpeg, source, timeout=5.0):
    """Faces in ONE frame with a codename each, for a game or a photobooth.

    Unlike look(), their app may keep a small face crop here (its own setting,
    off by default), so this is only ever sent when somebody asks who is
    playing, never from the camera loop. None = could not ask.
    """
    a = asks(entry, "identify")
    fields = {k: str(v).replace("{camera}", source)
              for k, v in (a.get("form") or {}).items()}
    body, ctype = multipart(fields, a.get("field") or "photo", jpeg)
    req = urllib.request.Request(_api(entry) + a["path"], data=body,
                                 headers={"Authorization": "Bearer " + token,
                                          "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            got = json.loads(r.read().decode("utf-8"))
    except (urllib.error.HTTPError, OSError, ValueError):
        return None
    out = []
    for raw in got.get(a.get("faces") or "faces") or []:
        if isinstance(raw, dict):
            code = str(raw.get(a.get("codename") or "codename") or "")
            out.append(dict(person(entry, raw), codename=code))
    return nearest_first(out)


def _get(entry, token, path, timeout):
    """(their JSON, why). None = refused or not answering."""
    req = urllib.request.Request(_api(entry) + path,
                                 headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8")), ""
    except urllib.error.HTTPError as e:
        return None, "the face app answered %s" % e.code
    except (OSError, ValueError) as e:
        return None, "the face app is not answering (%s)" % e


def zone_present(entry, token, zone, seconds=10, timeout=3.0):
    """Who is at a place now. -> (answer or None, why). The answer is present()'s
    shape; each person also has a "codename" ("" when their app gave none)."""
    a = asks(entry, "zonePresent")
    top = int(a.get("maxSeconds") or 0)
    seconds = max(1, min(int(seconds), top)) if top else int(seconds)
    q = str(a.get("query") or "").replace(
        "{zone}", urllib.parse.quote(str(zone), safe="")).replace("{seconds}", str(seconds))
    got, why = _get(entry, token, a["path"] + ("?" + q if q else ""), timeout)
    if not isinstance(got, dict):
        return None, why or "the face app's answer was not understood"
    people = [dict(person(entry, p),
                   codename=str(p.get(a.get("codename") or "codename") or ""))
              for p in (got.get(a.get("people") or "people") or []) if isinstance(p, dict)]

    def num(k, d):
        v = got.get(a.get(k) or k)
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else d
    return {"facesNow": num("facesNow", len(people)),
            "unknownNow": num("unknownNow", sum(1 for p in people if not p["known"])),
            "people": people}, ""


PLAYERS_MAX = 8
PHOTO_PREFIX = "data:image/jpeg;base64,"
PHOTO_MAX = 80_000          # characters; a 160 px face is about 10 000


def zone_players(entry, token, zone, seconds=10, timeout=3.0):
    """Who can be picked as the player at a place. -> (answer or None, why).

    Only these fields are passed on, so a real name can never reach a screen
    even if their app starts sending one."""
    a = asks(entry, "zonePlayers")
    top = int(a.get("maxSeconds") or 0)
    seconds = max(1, min(int(seconds), top)) if top else int(seconds)
    q = str(a.get("query") or "").replace(
        "{zone}", urllib.parse.quote(str(zone), safe="")).replace("{seconds}", str(seconds))
    got, why = _get(entry, token, a["path"] + ("?" + q if q else ""), timeout)
    if not isinstance(got, dict) or not isinstance(got.get("people"), list):
        return None, why or "the face app's answer was not understood"
    picker = got.get("picker") if isinstance(got.get("picker"), dict) else {}
    wait = picker.get("timeout_s")
    if not isinstance(wait, (int, float)) or isinstance(wait, bool) or not math.isfinite(wait):
        wait = 10
    people = []
    for p in got["people"]:
        if not isinstance(p, dict) or not str(p.get("id") or ""):
            continue
        photo = str(p.get("photo") or "")
        if not photo.startswith(PHOTO_PREFIX) or len(photo) > PHOTO_MAX:
            photo = ""
        people.append({"id": str(p["id"])[:128], "codename": str(p.get("codename") or "")[:80],
                       "photo": photo, "closest": bool(p.get("closest")),
                       "publish": bool(p.get("publish"))})
    return {"picker": {"enabled": picker.get("enabled") is True,
                       "timeout_s": max(3, min(int(wait), 60))},
            "people": people[:PLAYERS_MAX]}, ""


def zone_play(entry, token, play, timeout=3.0):
    """Tell their app who started or finished playing. -> (ok, why)."""
    a = asks(entry, "zonePlays")
    req = urllib.request.Request(
        _api(entry) + a["path"], data=json.dumps(play).encode("utf-8"), method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read()
        return True, ""
    except urllib.error.HTTPError as e:
        return False, "the face app answered %s" % e.code
    except (OSError, ValueError) as e:
        return False, "the face app is not answering (%s)" % e


def play_event(d):
    """One start/end message from a game or the booth, checked. -> (play, why)."""
    if not isinstance(d, dict):
        return None, "send one play as JSON"
    zone, app = str(d.get("zone") or "").strip(), str(d.get("app") or "").strip()
    play_id, event = str(d.get("play_id") or "").strip(), d.get("event")
    players = d.get("players", [])
    if not zone or not app or not play_id or event not in ("start", "end"):
        return None, "a play needs zone, app, play_id and event (start or end)"
    if not isinstance(players, list) or len(players) > PLAYERS_MAX:
        return None, "players is a list of at most %d ids" % PLAYERS_MAX
    return {"zone": zone[:80], "app": app[:40], "play_id": play_id[:64], "event": event,
            "players": [str(p)[:128] for p in players if isinstance(p, str) and p],
            "guessed": d.get("guessed") is True}, ""


def zone_names(entry, token, timeout=3.0):
    """(the places set up in their app, why it is empty)."""
    ok, why = offers(entry, "zoneNames", timeout)
    if not ok:
        return [], why
    got, why = _get(entry, token, asks(entry, "zoneNames")["path"], timeout)
    if not isinstance(got, list):
        return [], why or "the face app's answer was not understood"
    return [str(z) for z in got if str(z).strip()], ""


def codenames(entry, token, timeout=3.0):
    """{registered person's name: codename} from their visitor list. No
    picture is sent. A name two codenames share is left out. None = could
    not ask."""
    a = asks(entry, "visitors")
    got, _why = _get(entry, token, a["path"] + "?limit=1000", timeout)
    if got is None:
        return None
    out, twice = {}, set()
    for row in got if isinstance(got, list) else []:
        if not isinstance(row, dict):
            continue
        name = str(row.get(a.get("name") or "name") or "").strip()
        code = str(row.get(a.get("codename") or "codename") or "")
        if name and code:
            if name in out and out[name] != code:
                twice.add(name)
            out[name] = code
    return {k: v for k, v in out.items() if k not in twice}


def present(entry, token, node, seconds=10, timeout=3.0):
    """Who one of THEIR cameras sees now. -> (answer or None, why).

    answer: {"facesNow", "unknownNow", "people": [person(), nearest first]}.
    """
    a = asks(entry, "present")
    path = a["path"].replace("{node_id}", urllib.request.quote(str(node), safe=""))
    # Their window is 1..30 s (657f396); a longer one asked of us is cut,
    # not sent to be refused.
    top = int(a.get("maxSeconds") or 0)
    seconds = max(1, min(int(seconds), top)) if top else int(seconds)
    q = str(a.get("query") or "").replace("{seconds}", str(seconds))
    req = urllib.request.Request(_api(entry) + path + ("?" + q if q else ""),
                                 headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            got = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return None, "their present answered %s" % e.code
    except (OSError, ValueError) as e:
        return None, "their present is not answering (%s)" % e
    # Their list names only recognised people (no status field): person()
    # counts a row with a name as matched.
    people = [person(entry, p) for p in (got.get(a.get("people") or "people") or [])
              if isinstance(p, dict)]
    known = [p for p in people if p["known"]]

    def num(k, d):
        v = got.get(a.get(k) or k)
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else d
    return {"facesNow": num("facesNow", len(people)),
            "unknownNow": num("unknownNow", len(people) - len(known)),
            "people": nearest_first(known)}, ""
