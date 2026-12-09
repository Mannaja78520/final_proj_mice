"""One language = a shared pack + the pack of the app whose page is open.

shared/web/lang/<code>.json holds the texts of the hub pages and of shared parts.
Each app keeps its own texts in apps/<id>/lang/<code>.json ({"strings": {...}}), so an
app folder carries its translations with it (user 2026-12-09: apps must run on their
own). The page says where it is (`?page=/app/gacha/`); the registry says which app
that is, so a new app with a lang/ folder needs no code here. An app's entry wins
over the shared one. Pure functions, no server state: also used by tools/lang.py.
"""
import json
from pathlib import Path


def app_for_page(apps, page):
    """The registered app whose served path is the longest prefix of `page`, or None."""
    best = None
    for a in apps:
        p = a.get("path") or ""
        if p and (page == p.rstrip("/") or page.startswith(p)) and (not best or len(p) > len(best["path"])):
            best = a
    return best


def app_pack_file(app, code):
    return Path(app["manifest_dir"]) / "lang" / (code + ".json")


def read_strings(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")).get("strings", {})
    except (OSError, ValueError):
        return {}


def merged(shared_file, apps, page, code):
    """The shared pack with the open app's texts laid over it (JSON text), or None if no shared pack."""
    shared = Path(shared_file)
    if not shared.is_file():
        return None
    data = json.loads(shared.read_text(encoding="utf-8"))
    app = app_for_page(apps, page) if page else None
    if app:
        data["strings"] = dict(data.get("strings", {}), **{k: v for k, v in read_strings(app_pack_file(app, code)).items() if v})
    return json.dumps(data, ensure_ascii=False)
