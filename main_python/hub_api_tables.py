"""Export / import for every table the pages edit by hand (table_io.py does the work).

    GET  /api/tables/export?table=<id>&fmt=csv|xlsx   the table as a file
    POST /api/tables/preview  {table, file: <base64>}          what an import would change (login)
    POST /api/tables/apply    {table, file: <base64>, token}   import it, keeping a backup   (login)
    POST /api/tables/undo     {table}                          put back the last import      (login)

A new table is one entry in tables(): its columns, how to load it, how to save
it. Each one is saved through the same code its own page's Save button uses.
Backups of the rows from before an import: <data>/.local/table_backups/.
"""
import base64
import binascii
import os
import sys
from pathlib import Path

_GACHA_DIR = Path(__file__).resolve().parent.parent / "apps" / "gacha"
if _GACHA_DIR.is_dir() and str(_GACHA_DIR) not in sys.path:
    sys.path.insert(0, str(_GACHA_DIR))

import gacha as gm
import hub_api_faces
import hub_api_gacha as hg
import table_io as tio
import voice_prizes as vp

NOT_MINE = object()
_hub = None
C, TE = tio.Col, tio.TableError


def bind(hub):
    global _hub
    _hub = hub


def _ok(result):
    ok, why = result
    if not ok:
        raise TE(why)


# ---- Prize machines ---------------------------------------------------------------
def _cfg(key):
    return hg.gacha().cfg()[key]


def _save_cfg(change):
    _ok(hg.gacha().save_cfg(change))


def _kinds_load():
    return [dict(v, id=k) for k, v in (_cfg("items") or {}).items()]


def _kinds_save(rows, _before):
    _save_cfg({"items": {r["id"]: {k: v for k, v in r.items() if k != "id"} for r in rows}})


def _words_load():
    saved = _cfg("messages") or {}
    keys = list(gm.DEFAULT_MESSAGES) + [k for k in saved if k not in gm.DEFAULT_MESSAGES]
    return [{"key": k, "text": saved.get(k) or gm.DEFAULT_MESSAGES.get(k, "")} for k in keys]


def _words_save(rows, _before):
    # only words that differ from the built-in ones are stored
    _save_cfg({"messages": {r["key"]: r["text"] for r in rows
                            if r.get("text") and r["text"] != gm.DEFAULT_MESSAGES.get(r["key"])}})


def _rules_table(id_, part, names, key):
    def save(rows, _before):
        g = hg.gacha()
        _ok(g.save_rules(dict(g.rules(), **{part: [{n: str(r.get(n, "")) for n in names} for r in rows]})))
    return tio.Table(id_, [C(n, required=n == "item") for n in names],
                     lambda: hg.gacha().rules()[part], save, key=key)


def _voice_prizes_save(rows, _before):
    path = hg.prizes_path()
    now = vp._load(path)
    gm.write_json(Path(path), {"enabled": bool(now.get("enabled")),
                               "say": now.get("say", True) is not False, "rules": rows})


# ---- Voice ----------------------------------------------------------------------
def _topics_load():
    return vp._load(hg.topics_path()).get("topics") or []


def _topics_save(rows, _before):
    path = hg.topics_path()
    _ok(vp.save_topics(path, rows, vp._load(path).get("fallback")))


def _topic_check(rec):
    for p in rec.get("patterns") or []:
        _, err = C("patterns", "regex").parse(p)
        if err:
            return err
    return ""


def _voice(method, body=None):
    import json
    import urllib.error
    import urllib.request
    base, why = _hub.voice_service_url()
    if not base:
        raise TE(why, 503)
    req = urllib.request.Request(base + "/faq", method=method,
                                 data=json.dumps(body, ensure_ascii=False).encode("utf-8")
                                 if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read().decode("utf-8")).get("error") or e.code
        except ValueError:
            why = e.code
        raise TE("the voice helper refused: %s" % why, 409 if e.code == 409 else 502)
    except (urllib.error.URLError, OSError, ValueError):
        raise TE("the voice helper is not running, so the answers cannot be read or saved. "
                 "Start Voice first.", 503)


def _answers_load():
    return _voice("GET").get("faqs") or []


def _answers_save(rows, _before):
    state = _voice("GET")
    body = {"faqs": rows}
    for k in ("revision", "profile"):
        if k in state:
            body[k] = state[k]
    _voice("POST", body)


class MovesCol(C):
    """The moves an answer plays: one `module: move` per line."""

    def get(self, rec):
        moves = rec.get("moves")
        if not isinstance(moves, list):
            moves = [{"module": rec.get("module"), "move": rec.get("move")}] \
                if rec.get("module") or rec.get("move") else []
        return ["%s: %s" % (m.get("module") or "", m.get("move") or "") for m in moves] or None

    def parse(self, text):
        out = []
        for line in text.split("\n"):
            if not line.strip():
                continue
            module, sep, move = line.partition(":")
            if not sep:
                return None, "moves: write each one as module: move, for example nong: hello.yaml"
            out.append({"module": module.strip(), "move": move.strip()})
        return out or None, ""

    def put(self, rec, value):
        for k in ("moves", "move", "module"):
            rec.pop(k, None)
        if value:
            rec["moves"] = value
            for k in ("move", "module"):
                if value[0][k]:
                    rec[k] = value[0][k]


# ---- Faces ----------------------------------------------------------------------
def _faces_rules():
    got, code = hub_api_faces.ask("GET")
    if code != 200 or not got.get("ok", True) or not isinstance(got.get("rules"), dict):
        raise TE(got.get("error") or "the face rules could not be read", code if code != 200 else 502)
    return got["rules"]


def _faces_put(change):
    got, code = hub_api_faces.ask("POST", {"rules": dict(_faces_rules(), **change)})
    if code != 200 or not got.get("ok", True):
        raise TE(got.get("error") or "the face helper did not save the rules", code if code != 200 else 400)


def _titles_load():
    return [dict(v, id=k) for k, v in (_faces_rules().get("people") or {}).items()]


def _titles_save(rows, _before):
    _faces_put({"people": {r["id"]: {k: v for k, v in r.items() if k != "id"} for r in rows}})


def _milestone_check(rec):
    if not rec.get("at"):
        return "at is a number of people, 1 or more"
    if not (rec.get("text") or rec.get("move")):
        return "this milestone says nothing and moves nothing: fill text or move"
    return ""


# ---- the list -------------------------------------------------------------------
def tables():
    T = tio.Table
    found = [
        T("voice-answers",
          [C("questions", "lines", required=True), C("answer", required=True), C("answer_en"),
           C("answer_ja"), C("answer_zh"), MovesCol("moves")],
          _answers_load, _answers_save, key=("questions",)),
        T("voice-topics", [C("id", required=True), C("label"), C("patterns", "lines", required=True)],
          _topics_load, _topics_save, key=("id",), check=_topic_check),
        T("prize-machines",
          [C("id", required=True), C("label"), C("module"), C("item"), C("mode"), C("place"),
           C("near", "list")],
          lambda: _cfg("machines") or [], lambda rows, _b: _save_cfg({"machines": rows}), key=("id",)),
        T("prize-kinds", [C("id", required=True), C("label"), C("instead", "list")],
          _kinds_load, _kinds_save, key=("id",)),
        _rules_table("prize-rules-kinds", "items", gm.ITEM_COLS, ("event", "item")),
        _rules_table("prize-rules-people", "people", gm.PEOPLE_COLS, ("event", "person", "item")),
        T("prize-games",
          [C("game"), C("result"), C("min"), C("max"), C("item", required=True), C("machine"),
           C("person"), C("play_only", "flag")],
          lambda: _cfg("games") or [], lambda rows, _b: _save_cfg({"games": rows})),
        T("prize-voice",
          [C("topic", path=("when", "topic")), C("question", "regex", path=("when", "question")),
           C("answer", "regex", path=("when", "answer")), C("source", path=("when", "source")),
           C("event", path=("when", "event")), C("item", required=True)],
          lambda: vp._load(hg.prizes_path()).get("rules") or [], _voice_prizes_save,
          finish=lambda rec: dict(rec, when=rec.get("when") or {})),
        T("prize-words", [C("key", required=True), C("text", required=True)],
          _words_load, _words_save, key=("key",)),
        T("faces-titles", [C("id", required=True), C("title")],
          _titles_load, _titles_save, key=("id",)),
        T("faces-milestones", [C("at", "int", required=True), C("text"), C("move"), C("module")],
          lambda: _faces_rules().get("milestones") or [],
          lambda rows, _b: _faces_put({"milestones": rows}), key=("at",), check=_milestone_check),
    ]
    return {t.id: t for t in found}


PRIVATE = {"prize-rules-people", "faces-titles"}        # people's names: reading needs a login


def backups():
    return tio.Backups(os.environ.get("MICE_TABLE_BACKUPS")
                       or Path(_hub.DATA) / ".local" / "table_backups")


class TableRoutes:
    def api_tables(self, method, path, q):
        if not path.startswith("/api/tables/"):
            return NOT_MINE
        act = path[len("/api/tables/"):]
        try:
            if act == "export" and method == "GET":
                table = tables().get((q.get("table") or [""])[0])
                if not table:
                    raise TE("there is no table with that name", 404)
                if table.id in PRIVATE and not self.logged_in():
                    return self.send_json({"ok": False, "need_login": True,
                                           "error": "log in to export people's names"}, 401)
                fmt = (q.get("fmt") or ["csv"])[0]
                data, mime = tio.export(table, fmt)
                return self.send_bytes(data, mime, headers=(
                    ("Content-Disposition", 'attachment; filename="%s.%s"' % (table.id, fmt)),))
            if act not in ("preview", "apply", "undo"):
                raise TE("there is nothing at this address", 404)
            if method != "POST":
                raise TE("POST only here", 405)
            import json
            try:
                d = json.loads(self.body(limit=2 * tio.MAX_BYTES).decode() or "{}")
                table = tables().get(str(d.get("table") or ""))
                data = base64.b64decode(str(d.get("file") or ""), validate=True)
            except (ValueError, AttributeError, binascii.Error):
                raise TE("that request was not readable, or the file is too big")
            if not table:
                raise TE("there is no table with that name", 404)
            if act == "preview":
                return self.send_json(tio.preview(table, data))
            if act == "apply":
                return self.send_json(tio.apply(table, data, str(d.get("token") or ""),
                                                backups(), by=self.logged_in_user()))
            return self.send_json(tio.undo(table, backups()))
        except TE as e:
            return self.send_json({"ok": False, "error": str(e)}, e.code)
        except OSError as e:
            return self.send_json({"ok": False, "error": "the file could not be written (%s)" % e}, 500)
