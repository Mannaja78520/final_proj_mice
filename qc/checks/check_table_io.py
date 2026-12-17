"""Export / import of the hand-edited tables: round trip, preview, backup, undo, bad rows."""
import io
import json
import os
import sys
import tempfile
import types
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "tables as CSV / Excel: preview first, bad rows import nothing, backup and undo"

ROOT = Path(__file__).resolve().parents[2]


def run(t):
    for p in (ROOT / "main_python", ROOT / "tools"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import hub_api_gacha as hg
    import hub_api_tables as ht
    import table_io as tio
    keep = {k: os.environ.get(k) for k in
            ("MICE_GACHA_CONFIG", "MICE_GACHA_DATA", "MICE_VOICE_TOPICS", "MICE_VOICE_PRIZES")}
    old_voice, old_ask, old_gacha, old_hub = ht._voice, ht.hub_api_faces.ask, hg._gacha, hg._hub
    hg._hub = types.SimpleNamespace(dev_cmd=None, DATA="")
    with tempfile.TemporaryDirectory(prefix="mice-tables-") as tmp:
        try:
            _checks(t, Path(tmp), hg, ht, tio)
        finally:
            ht._voice, ht.hub_api_faces.ask, hg._gacha, hg._hub = old_voice, old_ask, old_gacha, old_hub
            for k, v in keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    _other_formats(t, tio)
    _over_http(t)


def _checks(t, tmp, hg, ht, tio):
    def refused(fn):
        try:
            fn()
        except tio.TableError as e:
            return str(e)
        return ""

    os.environ["MICE_GACHA_CONFIG"] = str(tmp / "gacha.json")
    os.environ["MICE_GACHA_DATA"] = str(tmp / "gacha")
    os.environ["MICE_VOICE_TOPICS"] = str(tmp / "topics.json")
    os.environ["MICE_VOICE_PRIZES"] = str(tmp / "prizes.json")
    hg._gacha = None
    (tmp / "gacha.json").write_text(json.dumps({
        "machines": [{"id": "m1", "label": "ตู้หน้าเวที", "module": "gacha1", "item": "keychain",
                      "dev": "wifi:10.0.0.9", "near": ["m2"]},
                     {"id": "m2", "label": "ตู้ข้างประตู", "item": "sticker"}],
        "items": {"keychain": {"label": "พวงกุญแจ", "instead": ["sticker"]}},
        "games": [{"game": "quiz", "min": "80%", "item": "keychain", "play_only": True}],
    }, ensure_ascii=False), encoding="utf-8")
    (tmp / "topics.json").write_text(json.dumps({"fallback": "other", "topics": [
        {"id": "food", "label": "อาหาร", "patterns": ["กิน|ข้าว", "food"]}]}, ensure_ascii=False),
        encoding="utf-8")
    (tmp / "prizes.json").write_text(json.dumps({"enabled": True, "say": True, "rules": [
        {"when": {"topic": "prize", "question": ["a|b"]}, "item": "keychain"},
        {"when": {}, "item": "sticker"}]}), encoding="utf-8")
    hg.gacha().save_rules({"items": [{"event": "fair", "item": "keychain", "total": "10"}],
                           "people": [{"event": "fair", "person": "มานะ", "item": "keychain", "times": "2"}]},
                          why="test")
    voice = {"faqs": [{"questions": ["สวัสดี", "hello"], "answer": "สวัสดีครับ", "answer_en": "Hi",
                       "moves": [{"module": "nong", "move": "hello.yaml"}], "move": "hello.yaml",
                       "module": "nong", "wholeQuestion": True},
                      {"questions": ["ห้องน้ำ"], "answer": "ทางซ้าย", "move": "point.yaml"}]}

    def fake_voice(method, body=None):
        if method == "POST":
            voice["faqs"] = body["faqs"]
        return json.loads(json.dumps(voice))
    faces = {"rules": {"greet": True, "people": {"p1": {"title": "คุณ"}},
                       "milestones": [{"at": 100, "text": "ครบร้อยแล้ว"}]}}

    def fake_ask(method, body=None, what="/rules"):
        if method == "POST":
            faces["rules"] = body["rules"]
        return {"ok": True, "rules": json.loads(json.dumps(faces["rules"]))}, 200
    ht._voice, ht.hub_api_faces.ask = fake_voice, fake_ask

    tables = ht.tables()
    store = tio.Backups(tmp / "backups")
    t.eq(len(tables), 11, "eleven hand-edited tables can be exported and imported")

    for name, table in sorted(tables.items()):
        before = table.load()
        for fmt in ("csv", "xlsx"):
            data, _mime = tio.export(table, fmt)
            got = tio.preview(table, data)
            d = got["diff"]
            t.ok(not got["errors"] and not d["added"] and not d["changed"] and not d["removed"],
                 "%s: its own %s export imports as no change" % (name, fmt), str(got))
        t.eq(table.load(), before, "%s: export and preview write nothing" % name)

    csv_data, _ = tio.export(tables["prize-kinds"], "csv")
    t.ok(csv_data.startswith(b"\xef\xbb\xbf"), "the CSV starts with a BOM, so Excel shows Thai")
    t.eq(tio.read_file("id,label\nk,ไทย\n".encode("cp874")), [["id", "label"], ["k", "ไทย"]],
         "a CSV saved by Thai Excel (cp874) is read")

    m = tables["prize-machines"]
    rows = m.rows(m.load())
    rows[1][1] = "ตู้ใหม่"
    rows.append(["m3", "ตู้สาม", "", "sticker", "", "", "m1, m2"])
    del rows[2]
    for data in (tio.csv_bytes(rows), tio.xlsx_bytes(rows)):
        got = tio.preview(m, data)
        d = got["diff"]
        t.eq([len(d["added"]), len(d["changed"]), len(d["removed"])], [1, 1, 1],
             "preview names one added, one changed, one removed row")
    before = m.load()
    t.ok(refused(lambda: tio.apply(m, data, "wrong", store)), "apply without the preview's token is refused")
    t.eq(m.load(), before, "a refused apply writes nothing")
    tio.apply(m, data, got["token"], store)
    now = {r["id"]: r for r in m.load()}
    t.eq(sorted(now), ["m1", "m3"], "apply stores the file's rows")
    t.eq(now["m1"].get("dev"), "wifi:10.0.0.9", "a field the file has no column for is kept")
    t.eq(now["m3"].get("near"), ["m1", "m2"], "a comma cell becomes a list")
    t.ok(store.last(m.id) is not None, "a backup is kept")
    tio.undo(m, store)
    t.eq(m.load(), before, "undo puts the rows back exactly")
    t.ok(refused(lambda: tio.undo(m, store)), "a second undo has nothing to do")

    got = tio.preview(m, data)
    tio.apply(m, data, got["token"], store)
    hg.gacha().save_cfg({"machines": m.load() + [{"id": "hand"}]})
    t.ok(refused(lambda: tio.undo(m, store)), "undo is refused after a later edit on the page")
    t.ok(any(r["id"] == "hand" for r in m.load()), "the later edit is still there")

    stale = tio.csv_bytes(m.rows(m.load()[:1]))
    token = tio.preview(m, stale)["token"]
    hg.gacha().save_cfg({"machines": m.load() + [{"id": "hand2"}]})
    t.ok(refused(lambda: tio.apply(m, stale, token, store)), "an old preview cannot overwrite a newer edit")

    ms = tables["faces-milestones"]
    bad = tio.csv_bytes([["at", "text", "move"], ["ร้อย", "x", ""], ["50", "", ""], ["20", "ดี", ""], ["20", "ซ้ำ", ""]])
    got = tio.preview(ms, bad)
    t.eq(sorted(e["row"] for e in got["errors"]), [2, 3, 5], "each bad row is named by its row number")
    t.ok(refused(lambda: tio.apply(ms, bad, got["token"], store)), "a file with a bad row imports nothing")
    t.eq(faces["rules"]["milestones"], [{"at": 100, "text": "ครบร้อยแล้ว"}], "the milestones are untouched")

    tp = tables["voice-topics"]
    got = tio.preview(tp, tio.csv_bytes([["id", "label", "patterns"], ["x", "X", "("]]))
    t.ok(got["errors"], "a broken pattern is a row error")
    t.ok(refused(lambda: tio.preview(tp, tio.csv_bytes([["name"], ["x"]]))), "a file without the columns is refused")
    t.ok(refused(lambda: tio.preview(tp, tio.csv_bytes([["id", "label", "patterns"]]))), "a file with no rows is refused")
    t.ok(refused(lambda: tio.read_file(b"")), "an empty file is refused")
    t.ok(refused(lambda: tio.read_file(b"PK\x03\x04junk")), "a broken xlsx is refused")

    va = tables["voice-answers"]
    rows = va.rows(va.load())
    rows[1][rows[0].index("answer")] = "หวัดดีครับ"
    data = tio.xlsx_bytes(rows)
    tio.apply(va, data, tio.preview(va, data)["token"], store)
    t.eq(voice["faqs"][0]["answer"], "หวัดดีครับ", "an edited answer reaches the voice helper")
    t.ok(voice["faqs"][0].get("wholeQuestion") is True, "an answer's other settings are kept")
    t.eq(voice["faqs"][1], {"questions": ["ห้องน้ำ"], "answer": "ทางซ้าย", "move": "point.yaml"},
         "a row nobody touched is stored exactly as it was")

    w = tables["prize-words"]
    rows = w.rows(w.load())
    rows[1][1] = "รับ{item}ตรงนี้"
    data = tio.csv_bytes(rows)
    tio.apply(w, data, tio.preview(w, data)["token"], store)
    t.eq(hg.gacha().cfg()["messages"], {"here": "รับ{item}ตรงนี้"},
         "only words that differ from the built-in ones are stored")

    try:
        import openpyxl
    except ImportError:
        return                       # our own reader and writer are already checked above
    wb = openpyxl.load_workbook(io.BytesIO(tio.xlsx_bytes([["a", "b"], ["ไทย", "007"]])))
    t.eq([[c.value for c in r] for r in wb.active.iter_rows()], [["a", "b"], ["ไทย", "007"]],
         "another program reads our .xlsx")
    wb = openpyxl.Workbook()
    wb.active.append(["at", "text"])
    wb.active.append([30, "สามสิบ"])
    buf = io.BytesIO()
    wb.save(buf)
    t.eq(tio.read_file(buf.getvalue()), [["at", "text"], ["30", "สามสิบ"]], "we read another program's .xlsx")


def _other_formats(t, tio):
    """.tsv, Excel's UTF-16 text and LibreOffice .ods read as the same rows."""
    import zipfile
    want = [["id", "label"], ["pin", "\u0e40\u0e02\u0e47\u0e21"]]
    tsv = "id\tlabel\npin\t\u0e40\u0e02\u0e47\u0e21\n"
    t.eq(tio.read_file(tsv.encode("utf-8")), want, "a .tsv file is read")
    t.eq(tio.read_file(tsv.encode("utf-16")), want, "Excel's Unicode text (UTF-16) is read")

    def cell(v):
        return "<table:table-cell office:value-type='string'><text:p>%s</text:p></table:table-cell>" % v
    xml = ("<office:document-content xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0'"
           " xmlns:table='urn:oasis:names:tc:opendocument:xmlns:table:1.0'"
           " xmlns:text='urn:oasis:names:tc:opendocument:xmlns:text:1.0'>"
           "<office:body><office:spreadsheet><table:table>"
           + "".join("<table:table-row>%s<table:table-cell table:number-columns-repeated='16000'/>"
                     "</table:table-row>" % "".join(cell(v) for v in row) for row in want)
           + "<table:table-row table:number-rows-repeated='1048000'><table:table-cell/></table:table-row>"
           "</table:table></office:spreadsheet></office:body></office:document-content>")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("content.xml", xml.encode("utf-8"))
    t.eq(tio.read_file(out.getvalue()), want, "a LibreOffice .ods file is read")


def _over_http(t):
    """The routes are wired into the hub, and writing needs a login."""
    import urllib.error
    import urllib.request
    base, _main = F.start_hub()

    def post(path, cookie):
        req = urllib.request.Request(base + path, data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json"})
        if cookie and F._cookie[0]:
            req.add_header("Cookie", F._cookie[0])
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    F.logout_qc()
    for act in ("preview", "apply", "undo"):
        t.eq(post("/api/tables/" + act, False), 401, "%s without a login is refused" % act)
    F.login(base)
    t.eq(post("/api/tables/preview", True), 404, "a logged-in request for no table is answered by the tables routes")
