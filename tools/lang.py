"""Language packs for the hub pages: list, start a new one, see what is missing.

A pack is ONE file per language per app: shared/web/lang/<code>.json holds the hub pages and
shared parts; apps/<id>/lang/<code>.json holds that app's own texts, so an app folder travels
with its translations (the page sends ?page=, main_python/lang_packs.py lays the app's file over
the shared one). Shape: {"name": "Français", "strings": {"<text on the page>": "<translation>"}}
(the name only in the shared file).
The hub lists the folder by itself (/lang/index.json) and every page's picker
shows the new language - no code changes. An entry left "" (empty) or missing
keeps the page's own text, so a half-finished pack never breaks a page.
The keys are the texts the pages carry: English ones (th.json) and the Thai
ones (en.json). Full how-to: docs/LANGUAGES.md.

    python tools/lang.py list                 packs and how complete each is
    python tools/lang.py new fr "Français"    start a pack with every key, empty
    python tools/lang.py missing fr [gacha]   keys still empty/missing (all packs, or one app / shared)
    python tools/lang.py export gacha [file.csv]   a sheet for a translator (one row per text, a column per language)
    python tools/lang.py import gacha file.csv    put the filled sheet back (empty cells change nothing)
    python tools/lang.py check                every pack is valid JSON with name + strings
"""
import csv
import json
import sys
from pathlib import Path

LANG = Path(__file__).resolve().parent.parent / "shared" / "web" / "lang"
APPS = Path(__file__).resolve().parent.parent / "apps"


def scopes():
    """{"shared": <folder>, "<app id>": <folder>} - every folder that holds language packs."""
    out = {"shared": LANG}
    for d in sorted(APPS.glob("*/lang")):
        out[d.parent.name] = d
    return out


def read(code, scope="shared"):
    f = scopes()[scope] / (code + ".json")
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {"strings": {}}


def all_keys(scope="shared"):
    keys = {}
    for code in ("th", "en"):          # the two packs that name every text the pages carry
        for k in read(code, scope).get("strings", {}):
            keys[k] = 1
    return list(keys)


def done(code, scope="shared"):
    s = read(code, scope).get("strings", {})
    return sum(1 for k in all_keys(scope) if s.get(k))


def write(scope, code, pack):
    target = scopes()[scope] / (code + ".json")
    target.write_text(json.dumps(pack, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return target


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "list"
    if cmd == "list":
        for scope in scopes():
            total = len(all_keys(scope))
            for f in sorted(scopes()[scope].glob("*.json")):
                d = read(f.stem, scope)
                print("%-10s %-6s %-14s %4d / %d texts" % (scope, f.stem, d.get("name", "-"), done(f.stem, scope), total))
    elif cmd == "new" and len(argv) >= 4:
        code, name = argv[2], argv[3]
        if (LANG / (code + ".json")).exists():
            sys.exit("%s.json already exists; edit it, or run: missing %s" % (code, code))
        for scope in scopes():       # the shared pack and every app that keeps its own texts
            pack = {"strings": {k: "" for k in all_keys(scope)}}
            if scope == "shared":
                pack = {"name": name, **pack}
            print("created %s with %d empty entries" % (write(scope, code, pack), len(pack["strings"])))
    elif cmd == "missing" and len(argv) >= 3:
        only = argv[3] if len(argv) > 3 else ""      # optional: one app id, or "shared"
        for scope in scopes():
            if only and scope != only:
                continue
            s = read(argv[2], scope).get("strings", {})
            for k in all_keys(scope):
                if not s.get(k):
                    print(k)
    elif cmd in ("export", "import") and len(argv) >= 3:
        # A translator's sheet: one row per text, one column per language (opens in Excel).
        scope, path = argv[2], Path(argv[3] if len(argv) > 3 else scope + "-translations.csv")
        codes = [f.stem for f in sorted(LANG.glob("*.json"))]
        if scope not in scopes():
            sys.exit("no such app/pack: %s (see: list)" % scope)
        if cmd == "export":
            keys = []
            for c in codes:
                keys += [k for k in read(c, scope).get("strings", {}) if k not in keys]
            with open(path, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["text"] + codes)
                for k in keys:
                    w.writerow([k] + [read(c, scope).get("strings", {}).get(k, "") for c in codes])
            print("wrote %s: %d texts x %s" % (path, len(keys), ", ".join(codes)))
        else:
            rows = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
            for c in codes:
                pack = read(c, scope)
                for r in rows:
                    if r.get(c, "").strip():
                        pack.setdefault("strings", {})[r["text"]] = r[c]
                write(scope, c, pack)
            print("imported %d rows into %s" % (len(rows), scope))
    elif cmd == "check":
        bad = 0
        for scope, folder in scopes().items():
            for f in sorted(folder.glob("*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                    assert isinstance(d.get("strings"), dict)
                    assert scope != "shared" or isinstance(d.get("name"), str)
                    assert all(isinstance(v, str) for v in d["strings"].values())
                except Exception as e:      # noqa: BLE001
                    bad += 1
                    print("BAD", scope, f.name, e)
        sys.exit(1 if bad else 0)
    else:
        print(__doc__)


if __name__ == "__main__":
    # Windows pipes default to cp1252, which cannot print Thai or an arrow (QC crashed there, 2026-11-22).
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    main(sys.argv)
