"""Hub theme settings: default theme, seasonal/event themes, and per-app follow-Hub overrides.

config/themes.json ships the defaults; changes saved in Hub Settings > Themes are kept per PC in
.local/theme_settings.json (MICE_THEME_CONFIG moves it; QC uses a throwaway).
Pure functions over explicit paths, so hub_api_themes.py and QC checks share one rule.
"""
import datetime
import json
import os
import re
from pathlib import Path

FALLBACK = "indigo"
CSS_THEMES = ("indigo", "midnight", "carnival", "daylight")
MMDD_RE = re.compile(r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")


def _read(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def all_theme_ids(packs=None, css_file=None):
    """Set of valid theme IDs from shared/web/themes.css and ThemePacks."""
    ids = set(CSS_THEMES)
    if css_file and Path(css_file).is_file():
        try:
            text = Path(css_file).read_text(encoding="utf-8")
            ids.update(re.findall(r'\[data-theme=["\']?([\w-]+)["\']?\]', text))
        except OSError:
            pass
    if packs is not None:
        ids.update(c["id"] for c in packs.all())
    return ids


def themeable_apps(apps):
    """[{id, name}] of registered apps that have a web path."""
    return [{"id": a["id"], "name": a.get("name") or a["id"]}
            for a in (apps or []) if a.get("id") and a.get("path")]


def _normalize_schedule(items):
    out = []
    for entry in (items or []):
        if not isinstance(entry, dict):
            continue
        start, end = str(entry.get("start") or ""), str(entry.get("end") or "")
        theme = str(entry.get("theme") or "")
        if not (MMDD_RE.match(start) and MMDD_RE.match(end) and theme):
            continue
        name = entry.get("name")
        if isinstance(name, str):
            name = {"en": name}
        elif not isinstance(name, dict):
            name = {"en": str(entry.get("id") or theme)}
        out.append({
            "id": str(entry.get("id") or theme),
            "name": name,
            "theme": theme,
            "start": start,
            "end": end,
        })
    return out


def _normalize_apps(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for app_id, val in raw.items():
        aid = str(app_id)
        if isinstance(val, dict):
            follow = bool(val.get("follow", True))
            theme = str(val.get("theme") or "")
        else:
            theme = str(val or "")
            follow = not bool(theme)
        out[aid] = {"follow": follow, "theme": theme}
    return out


def read(defaults_file, saved_file):
    """Merge shipped config/themes.json with per-PC .local/theme_settings.json."""
    base, saved = _read(defaults_file), _read(saved_file)
    base_ev = base.get("event") if isinstance(base.get("event"), dict) else {}
    saved_ev = saved.get("event") if isinstance(saved.get("event"), dict) else {}
    schedule_src = saved_ev["schedule"] if "schedule" in saved_ev else base_ev.get("schedule")
    apps = _normalize_apps(base.get("apps"))
    apps.update(_normalize_apps(saved.get("apps")))
    return {
        "default": str(saved.get("default") or base.get("default") or FALLBACK),
        "event": {
            "enabled": bool(saved_ev["enabled"]) if "enabled" in saved_ev else bool(base_ev.get("enabled", True)),
            "override": str(saved_ev["override"] if "override" in saved_ev else (base_ev.get("override") or "")),
            "schedule": _normalize_schedule(schedule_src),
        },
        "apps": apps,
    }


def active_event(settings, today=None):
    """Return the active event theme dict, or None when no event override/schedule applies."""
    ev = (settings or {}).get("event") or {}
    override = str(ev.get("override") or "")
    if override:
        return {
            "id": "override",
            "theme": override,
            "source": "override",
            "name": {"en": "Event override", "th": "ธีมงานอีเวนต์", "zh": "活动主题覆盖", "ja": "イベント上書き"},
        }
    if not ev.get("enabled", True):
        return None
    today = today or datetime.date.today()
    mmdd = today.strftime("%m-%d")
    for entry in ev.get("schedule") or []:
        start, end = str(entry.get("start") or ""), str(entry.get("end") or "")
        if not (MMDD_RE.match(start) and MMDD_RE.match(end)):
            continue
        matched = (start <= mmdd <= end) if start <= end else (mmdd >= start or mmdd <= end)
        if matched and entry.get("theme"):
            return {
                "id": str(entry.get("id") or ""),
                "theme": str(entry["theme"]),
                "source": "schedule",
                "name": entry.get("name") or {},
                "start": start,
                "end": end,
            }
    return None


def resolve_for_page(settings, app=None, today=None):
    """Compute effective theme for a page (Hub or app) from default, active event, and app override."""
    ev = active_event(settings, today=today)
    hub_active = ev["theme"] if (ev and ev.get("theme")) else (settings.get("default") or FALLBACK)
    app_id = app["id"] if app else ""
    entry = ((settings.get("apps") or {}).get(app_id) or {}) if app_id else {}
    app_follow = bool(entry.get("follow", True))
    app_theme = str(entry.get("theme") or "")
    effective = hub_active if (app_follow or not app_theme) else app_theme
    return {
        "hub_active": hub_active,
        "effective": effective,
        "app_id": app_id,
        "app_follow": app_follow,
        "app_theme": app_theme,
        "event": ev,
    }


def validate(change, theme_ids, app_ids, base_schedule=None):
    """Validate and normalize a theme settings payload, or raise ValueError."""
    if not isinstance(change, dict):
        raise ValueError("expected {default, event, apps}")
    default = str(change.get("default") or "")
    if default not in theme_ids:
        raise ValueError("there is no theme called %r" % default)

    ev_in = change.get("event") if isinstance(change.get("event"), dict) else {}
    enabled = bool(ev_in.get("enabled", True))
    override = str(ev_in.get("override") or "")
    if override and override not in theme_ids:
        raise ValueError("there is no theme called %r" % override)

    if "schedule" in ev_in:
        if not isinstance(ev_in["schedule"], list):
            raise ValueError("event.schedule must be a list")
        schedule = []
        for entry in ev_in["schedule"]:
            if not isinstance(entry, dict):
                raise ValueError("each schedule entry must be an object")
            th = str(entry.get("theme") or "")
            start, end = str(entry.get("start") or ""), str(entry.get("end") or "")
            if th not in theme_ids:
                raise ValueError("schedule theme %r does not exist" % th)
            if not (MMDD_RE.match(start) and MMDD_RE.match(end)):
                raise ValueError("schedule dates must be MM-DD")
            name = entry.get("name")
            if isinstance(name, str):
                name = {"en": name}
            elif not isinstance(name, dict):
                name = {"en": str(entry.get("id") or th)}
            schedule.append({
                "id": str(entry.get("id") or th),
                "name": name,
                "theme": th,
                "start": start,
                "end": end,
            })
    else:
        schedule = _normalize_schedule(base_schedule)

    apps = {}
    for app_id, val in (change.get("apps") or {}).items():
        if app_id not in app_ids:
            raise ValueError("unknown app %r" % app_id)
        if isinstance(val, dict):
            follow = bool(val.get("follow", True))
            theme = str(val.get("theme") or "")
        else:
            theme = str(val or "")
            follow = not bool(theme)
        if theme and theme not in theme_ids:
            raise ValueError("there is no theme called %r" % theme)
        if not follow and not theme:
            raise ValueError("app %r needs a theme when not following the Hub" % app_id)
        if not follow or theme:
            apps[str(app_id)] = {"follow": follow, "theme": theme}

    return {
        "default": default,
        "event": {"enabled": enabled, "override": override, "schedule": schedule},
        "apps": apps,
    }


def save(saved_file, settings):
    """Atomic write so a page never reads half-written settings."""
    path = Path(saved_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes((json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    os.replace(tmp, path)
    return settings


def files(asset, data_dir):
    """(shipped defaults, per-PC saved file)."""
    saved = os.environ.get("MICE_THEME_CONFIG") or str(Path(data_dir) / ".local" / "theme_settings.json")
    return asset("config/themes.json"), saved


def current(hub):
    """Read current theme settings for a hub module."""
    return read(*files(hub.asset, hub.DATA))
