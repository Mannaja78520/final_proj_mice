"""Export / import any hand-edited table as CSV or .xlsx, with preview, backup and undo.

One helper for every list a person edits on the hub's pages (voice answers,
prize tables, Faces titles ...). A table is one Table object: its columns and
how to load and save its records; this file does the rest:

  * export: CSV (UTF-8 with BOM, so Excel shows Thai) or a real .xlsx;
  * import: read either, check every row, say what would be added, changed and
    removed, and hand back a token. Nothing is written until the same file
    comes back with that token, and the token stops being good when the table
    changes in between;
  * backup: the records as they were are kept before every import, and undo
    puts them back unless the table was edited again since.

CSV text goes through gacha_sheet's csv_rows / rows_csv (the Google Sheet code),
so a sheet's download and a table's export are the same format. .xlsx is read
and written with the standard library: no extra package on the event PC.
Knows nothing about HTTP (hub_api_tables.py) or about any one table.
"""
import csv
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

_GACHA_DIR = Path(__file__).resolve().parent.parent / "apps" / "gacha"
if _GACHA_DIR.is_dir() and str(_GACHA_DIR) not in sys.path:
    sys.path.insert(0, str(_GACHA_DIR))

import gacha_sheet as gs

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 20000
KEEP_BACKUPS = 20
_lock = threading.RLock()


class TableError(Exception):
    """Words for the person; `code` is the HTTP status that fits."""

    def __init__(self, message, code=400):
        Exception.__init__(self, message)
        self.code = code


# ---- files ----------------------------------------------------------------------
def csv_bytes(rows):
    return ("﻿" + gs.rows_csv(rows)).encode("utf-8")


def read_csv(data):
    encs = ("utf-8-sig", "cp874")               # cp874: Excel on a Thai Windows, "Save as CSV"
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):    # Excel's "Unicode text": UTF-16, tabs
        encs = ("utf-16",)
    for enc in encs:
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise TableError("this file's text could not be read: save it as CSV UTF-8")
    head = text.split("\n", 1)[0]
    sep = max(",;\t", key=head.count)
    try:
        if sep == ",":
            return gs.csv_rows(text)
        return [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter=sep)]
    except csv.Error as e:
        raise TableError("this CSV could not be read (%s)" % e)


_BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _col_name(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def xlsx_bytes(rows):
    out = []
    for y, row in enumerate(rows):
        cells = "".join(
            '<c r="%s%d" t="inlineStr" s="1"><is><t xml:space="preserve">%s</t></is></c>'
            % (_col_name(x), y + 1, escape(_BAD_XML.sub("", str(v))))
            for x, v in enumerate(row) if str(v) != "")
        out.append('<row r="%d">%s</row>' % (y + 1, cells))
    width = max([len(r) for r in rows] or [1])
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg = "http://schemas.openxmlformats.org/package/2006"
    files = {
        "[Content_Types].xml": head + '<Types xmlns="%s/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>' % pkg,
        "_rels/.rels": head + '<Relationships xmlns="%s/relationships">'
            '<Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % (pkg, rel),
        "xl/_rels/workbook.xml.rels": head + '<Relationships xmlns="%s/relationships">'
            '<Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="%s/styles" Target="styles.xml"/></Relationships>' % (pkg, rel, rel),
        "xl/workbook.xml": head + '<workbook xmlns="%s" xmlns:r="%s"><sheets>'
            '<sheet name="Table" sheetId="1" r:id="rId1"/></sheets></workbook>' % (main, rel),
        # style 1 = text (@), so Excel does not turn "007" into 7 or "1-2" into a date
        "xl/styles.xml": head + '<styleSheet xmlns="%s">'
            '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
            '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
            '<borders count="1"><border/></borders>'
            '<cellStyleXfs count="1"><xf/></cellStyleXfs>'
            '<cellXfs count="2"><xf/><xf numFmtId="49" applyNumberFormat="1" applyAlignment="1">'
            '<alignment wrapText="1" vertical="top"/></xf></cellXfs></styleSheet>' % main,
        "xl/worksheets/sheet1.xml": head + '<worksheet xmlns="%s">'
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" state="frozen"/></sheetView></sheetViews>'
            '<cols><col min="1" max="%d" width="28" style="1" customWidth="1"/></cols>'
            '<sheetData>%s</sheetData></worksheet>' % (main, width, "".join(out)),
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text.encode("utf-8"))
    return buf.getvalue()


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _text_of(node):
    """The text of a shared or inline string: its <t>s, without phonetic guides."""
    out = []
    for child in node:
        name = _local(child.tag)
        if name == "t":
            out.append(child.text or "")
        elif name == "r":
            out.extend(t.text or "" for t in child if _local(t.tag) == "t")
    return "".join(out)


def read_xlsx(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > 8 * MAX_BYTES:
            raise TableError("this Excel file is too big")
        names = set(z.namelist())

        def xml(name):
            raw = z.read(name)
            if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
                raise TableError("this Excel file could not be read")
            return ET.fromstring(raw)

        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = [_text_of(si) for si in xml("xl/sharedStrings.xml")]
        # the first sheet in the workbook's own order, whatever its file is called
        path = "xl/worksheets/sheet1.xml"
        rels = {r.get("Id"): r.get("Target") for r in xml("xl/_rels/workbook.xml.rels")}
        for node in xml("xl/workbook.xml").iter():
            if _local(node.tag) == "sheet":
                rid = next((v for k, v in node.attrib.items() if _local(k) == "id"), None)
                target = rels.get(rid)
                if target:
                    path = target.lstrip("/") if target.startswith("/") else "xl/" + target
                break
        rows = []
        for row in xml(path).iter():
            if _local(row.tag) != "row":
                continue
            y = int(row.get("r") or len(rows) + 1) - 1
            if y >= MAX_ROWS:
                raise TableError("this file has more than %d rows" % MAX_ROWS)
            while len(rows) <= y:
                rows.append([])
            line = rows[y]
            for c in row:
                if _local(c.tag) != "c":
                    continue
                m = re.match(r"([A-Z]+)", c.get("r") or "")
                if m:
                    x = 0
                    for ch in m.group(1):
                        x = x * 26 + ord(ch) - 64
                    x -= 1
                else:
                    x = len(line)
                if x > 1000:
                    continue
                kind = c.get("t") or "n"
                v = next((n.text or "" for n in c if _local(n.tag) == "v"), "")
                if kind == "s":
                    v = shared[int(v)] if v else ""
                elif kind == "inlineStr":
                    v = next((_text_of(n) for n in c if _local(n.tag) == "is"), "")
                elif kind == "b":
                    v = "yes" if v == "1" else ""
                elif kind == "n" and re.fullmatch(r"-?\d+\.0+", v):
                    v = v.split(".")[0]
                while len(line) <= x:
                    line.append("")
                line[x] = v.replace("\r\n", "\n").strip()
        return rows
    except TableError:
        raise
    except (zipfile.BadZipFile, KeyError, IndexError, ValueError, ET.ParseError) as e:
        raise TableError("this Excel file could not be read (%s). Save it as .xlsx or CSV."
                         % type(e).__name__)


def read_ods(data):
    """Rows of the first sheet of a LibreOffice / OpenDocument spreadsheet."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > 8 * MAX_BYTES:
            raise TableError("this spreadsheet file is too big")
        raw = z.read("content.xml")
        if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
            raise TableError("this spreadsheet file could not be read")
        sheet = next(n for n in ET.fromstring(raw).iter() if _local(n.tag) == "table")

        def attr(node, name, default=""):
            return next((v for k, v in node.attrib.items() if _local(k) == name), default)

        def words(node):
            out = node.text or ""
            for c in node:
                kind = _local(c.tag)
                if kind == "s":
                    out += " " * min(int(attr(c, "c", "1")), 1000)
                elif kind == "tab":
                    out += "\t"
                elif kind == "line-break":
                    out += "\n"
                elif kind != "annotation":
                    out += words(c)
                out += c.tail or ""
            return out

        rows, y = [], 0
        for row in sheet.iter():
            if _local(row.tag) != "table-row":
                continue
            line, x = [], 0
            for c in row:
                if _local(c.tag) not in ("table-cell", "covered-table-cell"):
                    continue
                n = int(attr(c, "number-columns-repeated", "1"))
                v = "\n".join(words(p) for p in c if _local(p.tag) == "p").strip()
                kind = attr(c, "value-type")
                if kind == "boolean":
                    v = "yes" if attr(c, "boolean-value") == "true" else ""
                elif kind == "float":
                    v = re.sub(r"\.0+$", "", attr(c, "value", v))
                if v and x < 1000:          # empty runs can be a million cells wide
                    line.extend([""] * (x - len(line)))
                    line.extend([v] * min(n, 1000 - x))
                x += n
            n = int(attr(row, "number-rows-repeated", "1"))
            if line:
                if y + n > MAX_ROWS:
                    raise TableError("this file has more than %d rows" % MAX_ROWS)
                while len(rows) < y:
                    rows.append([])
                rows.extend(list(line) for _ in range(n))
            y += n
        return rows
    except TableError:
        raise
    except (zipfile.BadZipFile, KeyError, StopIteration, ValueError, ET.ParseError) as e:
        raise TableError("this spreadsheet file could not be read (%s). Save it as .xlsx or CSV."
                         % type(e).__name__)


def _is_ods(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        return "content.xml" in z.namelist() and "xl/workbook.xml" not in z.namelist()
    except zipfile.BadZipFile:
        return False


def read_file(data):
    """Rows of strings out of a .csv, .tsv, .xlsx or .ods file, told apart by content."""
    if not data:
        raise TableError("the file is empty")
    if len(data) > MAX_BYTES:
        raise TableError("this file is too big")
    if data[:4] == b"\xd0\xcf\x11\xe0":
        raise TableError("this is the old Excel format (.xls): save it as .xlsx or CSV")
    if data[:2] == b"PK":
        rows = read_ods(data) if _is_ods(data) else read_xlsx(data)
    else:
        rows = read_csv(data)
    if len(rows) > MAX_ROWS:
        raise TableError("this file has more than %d rows" % MAX_ROWS)
    return rows


# ---- columns --------------------------------------------------------------------
class Col:
    """One column: how a record's value becomes a cell and back.

    kind: text | lines (a list, one per line in the cell) | list (a list, commas)
          | int (a whole number or empty) | flag (yes or empty) | regex
    path: where the value sits in the record, default (name,)."""

    def __init__(self, name, kind="text", required=False, path=None):
        self.name, self.kind, self.required = name, kind, required
        self.path = tuple(path or (name,))

    def get(self, rec):
        v = rec
        for p in self.path:
            v = v.get(p) if isinstance(v, dict) else None
        return v

    def cell(self, rec):
        v = self.get(rec)
        if v is None or v is False:
            return ""
        if v is True:
            return "yes"
        if isinstance(v, (list, tuple)):
            joiner = {"list": ", ", "regex": "|"}.get(self.kind, "\n")
            return joiner.join(str(x) for x in v)
        return str(v)

    def parse(self, text):
        """-> (value or None for 'leave it out', error or '')."""
        t = text.strip()
        if not t:
            return None, ("%s is empty" % self.name if self.required else "")
        k = self.kind
        if k == "lines":
            return [x.strip() for x in t.split("\n") if x.strip()], ""
        if k == "list":
            return [x.strip() for x in re.split(r"[,\n]", t) if x.strip()], ""
        if k == "int":
            try:
                f = float(t)
            except ValueError:
                return None, "%s must be a number, not %s" % (self.name, t)
            if f != int(f) or f < 0:
                return None, "%s must be a whole number, not %s" % (self.name, t)
            return int(f), ""
        if k == "flag":
            low = t.lower()
            if low in ("yes", "y", "1", "true", "x", "✓", "ใช่"):
                return True, ""
            if low in ("no", "n", "0", "false", "ไม่"):
                return None, ""
            return None, "%s must be yes or empty, not %s" % (self.name, t)
        if k == "regex":
            try:
                re.compile(t)
            except re.error as e:
                return None, "%s is not a valid pattern (%s)" % (self.name, e)
            return t, ""
        return t, ""

    def put(self, rec, value):
        d = rec
        for p in self.path[:-1]:
            d = d.setdefault(p, {})
        if value is None:
            d.pop(self.path[-1], None)
        else:
            d[self.path[-1]] = value


class Table:
    """One editable table. Subclass or pass functions:

    load() -> list of records (dicts); save(records, before) stores them and
    raises TableError when it cannot. `key` = column names that identify a row
    (empty: rows are compared by position, their order matters)."""

    def __init__(self, id_, columns, load, save, key=(), check=None, finish=None):
        self.id, self.columns, self.key = id_, columns, tuple(key)
        self.load, self.save = load, save
        self.check = check          # check(record) -> error or ""
        self.finish = finish        # finish(record) -> the record as stored

    def rows(self, records):
        return [[c.name for c in self.columns]] + \
               [[c.cell(r) for c in self.columns] for r in records]

    def row_key(self, cells):
        return tuple(cells.get(k, "").strip().split("\n")[0].strip().lower() for k in self.key)

    def read(self, rows, records):
        """File rows + the table as it is -> (new records, errors, notes)."""
        rows = [r for r in rows]
        while rows and not any(str(c).strip() for c in rows[0]):
            rows.pop(0)
        if not rows:
            raise TableError("the file is empty")
        head = [str(h).strip().lower() for h in rows[0]]
        by_name = {c.name.lower(): c for c in self.columns}
        known = [by_name.get(h) for h in head]
        missing = [c.name for c in self.columns if (c.required or c.name in self.key)
                   and c not in known]
        if missing:
            raise TableError("the first row must hold the column names. Missing: %s. "
                             "Export the table to get a file with the right ones."
                             % ", ".join(missing))
        notes = []
        extra = [str(rows[0][i]).strip() for i, c in enumerate(known) if not c and head[i]]
        if extra:
            notes.append("columns not used: " + ", ".join(extra))
        old = {}
        if self.key:
            for r in records:
                old[self.row_key({c.name: c.cell(r) for c in self.columns})] = r
        out, errors, seen = [], [], {}
        for n, raw in enumerate(rows[1:], 2):
            cells = {}
            for i, c in enumerate(known):
                if c:
                    cells[c.name] = str(raw[i]) if i < len(raw) else ""
            if not any(v.strip() for v in cells.values()):
                continue
            rec = {}
            if self.key:
                k = self.row_key(cells)
                if k in seen:
                    errors.append({"row": n, "error": "the same row as row %d" % seen[k]})
                    continue
                seen[k] = n
                if k in old:                 # keep what the table knows and the file does not show
                    rec = json.loads(json.dumps(old[k]))
            bad = []
            for c in self.columns:
                if c.name not in cells:
                    continue
                before = c.cell(rec) if rec else None
                if before is not None and before.strip() == cells[c.name].strip():
                    continue                 # untouched cell: keep the stored value exactly
                value, err = c.parse(cells[c.name])
                if err:
                    bad.append(err)
                else:
                    c.put(rec, value)
            if not bad and self.finish:
                rec = self.finish(rec)
            if not bad and self.check:
                err = self.check(rec)
                if err:
                    bad.append(err)
            if bad:
                errors.append({"row": n, "error": "; ".join(bad)})
            else:
                out.append(rec)
        if not out and not errors:
            raise TableError("the file has column names but no rows")
        return out, errors, notes

    def diff(self, before, after):
        def cells(r):
            return {c.name: c.cell(r) for c in self.columns}

        def pairs(records):
            if self.key:
                return {self.row_key(cells(r)): cells(r) for r in records}
            return {(i,): cells(r) for i, r in enumerate(records)}

        a, b = pairs(before), pairs(after)
        label = self.key or (self.columns[0].name,)

        def name(c):
            t = " / ".join(c.get(k, "") for k in label if c.get(k, ""))
            return t.replace("\n", " ")[:120]

        out = {"added": [], "changed": [], "removed": [], "same": 0}
        for k, c in b.items():
            if k not in a:
                out["added"].append({"name": name(c), "cells": c})
            elif a[k] != c:
                out["changed"].append({"name": name(c), "fields": [
                    {"column": col, "old": a[k][col], "new": v}
                    for col, v in c.items() if a[k][col] != v]})
            else:
                out["same"] += 1
        for k, c in a.items():
            if k not in b:
                out["removed"].append({"name": name(c), "cells": c})
        return out


# ---- preview, apply, undo ---------------------------------------------------------
def _digest(*parts):
    h = hashlib.sha256()
    for p in parts:
        b = p if isinstance(p, bytes) else json.dumps(p, sort_keys=True, ensure_ascii=False).encode("utf-8")
        h.update(hashlib.sha256(b).digest())
    return h.hexdigest()


def export(table, fmt):
    rows = table.rows(table.load())
    if fmt == "xlsx":
        return xlsx_bytes(rows), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if fmt == "csv":
        return csv_bytes(rows), "text/csv; charset=utf-8"
    raise TableError("the format is csv or xlsx")


def preview(table, data):
    before = table.load()
    after, errors, notes = table.read(read_file(data), before)
    return {"ok": True, "token": _digest(table.id, data, before), "errors": errors,
            "notes": notes, "diff": table.diff(before, after), "rows": len(after)}


def apply(table, data, token, store, by=""):
    with _lock:
        before = table.load()
        if token != _digest(table.id, data, before):
            raise TableError("the table changed after the preview: choose the file again", 409)
        kept = json.loads(json.dumps(before))
        after, errors, _ = table.read(read_file(data), before)
        if errors:
            raise TableError("fix the rows marked in red first: nothing was imported")
        backup = store.add(table.id, kept, by)
        try:
            table.save(after, kept)
        except Exception:
            store.drop(backup)
            raise
        store.seal(backup, table.load())
        return {"ok": True, "rows": len(after)}


def undo(table, store):
    with _lock:
        backup = store.last(table.id)
        if not backup:
            raise TableError("there is no import to undo", 404)
        saved = json.loads(backup.read_text(encoding="utf-8"))
        now = table.load()
        if saved.get("after") != _digest(now):
            raise TableError("this table was edited after the import, so undo would lose that "
                             "work. The rows from before the import are kept in " + str(backup), 409)
        table.save(saved["before"], now)
        os.replace(backup, backup.with_suffix(".undone"))
        return {"ok": True, "rows": len(saved["before"])}


class Backups:
    """The rows from before each import: <folder>/<table>/<time>.json."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def add(self, table_id, before, by):
        d = self.folder / table_id
        d.mkdir(parents=True, exist_ok=True)
        p = d / ("%s-%06d.json" % (time.strftime("%Y%m%d-%H%M%S"), time.time_ns() // 1000 % 1000000))
        p.write_text(json.dumps({"by": by, "before": before, "after": ""}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
        return p

    def seal(self, path, after):
        saved = json.loads(path.read_text(encoding="utf-8"))
        saved["after"] = _digest(after)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
        kept = sorted(p for p in path.parent.iterdir() if p.suffix in (".json", ".undone"))
        for old in kept[:-KEEP_BACKUPS]:
            old.unlink()

    def drop(self, path):
        path.unlink()

    def last(self, table_id):
        d = self.folder / table_id
        found = sorted(d.glob("*.json")) if d.is_dir() else []
        return found[-1] if found else None
