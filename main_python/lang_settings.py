"""Which language a page starts in: the Hub's default and apps locked to one language (user 2026-12-13).

config/lang.json ships the defaults ({"default": "th", "apps": {}}); a change made on the Hub's
Settings card is kept per PC in .local/lang_settings.json (MICE_LANG_CONFIG moves it; QC uses a
throwaway). "default" is the language a browser that never picked starts in; the env MICE_LANG
(QC sets "en") still wins over it. An app listed in "apps" is LOCKED: its pages always show that
language and ignore the shared pick (peers.lang), e.g. the TV in Japanese for one event while
every other app follows the Hub. Only apps with their own lang/ folder can be locked, so an app
that never loads the language switch (Photobooth) stays out by data, not by a list here.
Pure functions over explicit paths, so the route, the check and tools share one rule.
"""
import json
import os
import re
from pathlib import Path

FALLBACK = "th"
CODE_RE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})?")


def languages(lang_dir):
    """[{code, name}] from shared/web/lang/*.json (one file = one language), English always there."""
    out = []
    for f in sorted(Path(lang_dir).glob("*.json")):
        try:
            out.append({"code": f.stem, "name": json.loads(f.read_text(encoding="utf-8")).get("name", f.stem)})
        except (OSError, ValueError):
            continue
    if not any(x["code"] == "en" for x in out):
        out.insert(0, {"code": "en", "name": "English"})
    return out


def lockable(apps):
    """[{id, name}] of the apps a language can be locked for: the ones with their own lang/ folder."""
    return [{"id": a["id"], "name": a.get("name") or a["id"]} for a in apps
            if (Path(a["manifest_dir"]) / "lang").is_dir()]


def _read(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read(defaults_file, saved_file):
    """{"default": code, "apps": {app_id: code}}: the saved choice over the shipped defaults."""
    base, saved = _read(defaults_file), _read(saved_file)
    out = {"default": str(saved.get("default") or base.get("default") or FALLBACK),
           "apps": {}}
    for src in (base.get("apps"), saved.get("apps") if "apps" in saved else None):
        if isinstance(src, dict):
            out["apps"] = {str(k): str(v) for k, v in src.items() if v}
    return out


def validate(change, codes, app_ids):
    """The settings a change asks for, or ValueError naming what is wrong. codes/app_ids: what exists."""
    if not isinstance(change, dict):
        raise ValueError("expected {default, apps}")
    default = str(change.get("default") or "")
    if default not in codes:
        raise ValueError("there is no language called %r" % default)
    apps = {}
    for app_id, code in (change.get("apps") or {}).items():
        if not code:
            continue                                  # empty = follows the Hub
        if app_id not in app_ids:
            raise ValueError("app %r has no language files, so it cannot be locked" % app_id)
        if str(code) not in codes:
            raise ValueError("there is no language called %r" % code)
        apps[str(app_id)] = str(code)
    return {"default": default, "apps": apps}


def save(saved_file, settings):
    """Whole file or nothing, so a page never reads half a choice."""
    path = Path(saved_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes((json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    os.replace(tmp, path)
    return settings


def start_language(settings):
    """What a page starts in when nobody picked: MICE_LANG first (QC), then the Hub's default."""
    env = os.environ.get("MICE_LANG", "")
    return env if CODE_RE.fullmatch(env) else settings.get("default") or FALLBACK


def locked_for(settings, app):
    """The language an app is locked to, or None when it follows the shared pick."""
    return (settings.get("apps") or {}).get(app["id"]) if app else None


def files(asset, data_dir):
    """(shipped defaults, this PC's saved choice). asset/data_dir come from the hub (main.py)."""
    saved = os.environ.get("MICE_LANG_CONFIG") or str(Path(data_dir) / ".local" / "lang_settings.json")
    return asset("config", "lang.json"), Path(saved)


def current(hub):
    """The settings this hub serves now (hub = the main module: asset, DATA)."""
    return read(*files(hub.asset, hub.DATA))
