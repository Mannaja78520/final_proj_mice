"""Theme packs install like extensions, and a pack that is hard to read is refused (2026-11-23).

User 2026-11-23: themes like VS Code extensions - install a pack, press Use - with a cute
"Cloudy" and a second pretty one, and pictures that follow dark/light. The text stays WCAG AA
in every pack, built in or installed, so the gate is in theme_packs.py itself and this
proves it: break the contrast floor, the traversal guard or the SVG guard and a line fails.
"""
import io
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "theme packs: built-ins are readable, install/remove work, unsafe or unreadable packs are refused"

GOOD = {"id": "qcpack", "name": "QC Pack", "mode": "light", "note": "test",
        "colors": {"bg": "#ffffff", "card": "#fafafa", "sunk": "#eeeeee", "line": "#cccccc",
                   "txt": "#111111", "mut": "#555555", "acc": "#0b3d91", "on-acc": "#ffffff",
                   "btn": "#eeeeee", "ok": "#146c43", "warn": "#8a4b00", "err": "#a01c2c"}}


def pack(cfg, extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("theme.json", json.dumps(cfg))
        for k, v in (extra or {}).items():
            z.writestr(k, v)
    return buf.getvalue()


def refused(T, data):
    try:
        T.install(data)
    except Exception as e:                                  # noqa: BLE001
        return str(e)
    return ""


def run(t):
    sys.path.insert(0, str(F.HUB))
    import theme_packs as TP

    box = Path(tempfile.mkdtemp(prefix="qc_themes_"))
    try:
        T = TP.ThemePacks(F.CODE / "shared" / "web" / "themes", box)
        ids = {c["id"]: c for c in T.all()}
        for need, mode in (("cloudy", "light"), ("cream", "light"), ("aurora", "dark")):
            t.ok(need in ids and ids[need]["mode"] == mode, "built-in pack %s (%s) is there" % (need, mode),
                 sorted(ids))
        # A folder in themes/ that fails its own rules would silently vanish from the list.
        folders = sorted(p.name for p in (F.CODE / "shared" / "web" / "themes").iterdir() if p.is_dir())
        t.ok(sorted(ids) == folders, "every built-in pack folder passes validation", (sorted(ids), folders))
        css = T.css()
        t.ok(':root[data-theme="cloudy"]' in css and '--theme-mode:"dark"' in css,
             "packs become CSS blocks that declare light/dark", css[:80])

        T2 = TP.ThemePacks(box / "none", box / "user")
        t.eq(refused(T2, pack(GOOD)), "", "a readable pack installs")
        t.ok([c["id"] for c in T2.all()] == ["qcpack"], "the installed pack is listed", T2.all())
        low = json.loads(json.dumps(GOOD)); low["id"] = "faint"; low["colors"]["txt"] = "#999999"
        why = refused(T2, pack(low))
        t.ok("readable" in why and "faint" not in [c["id"] for c in T2.all()],
             "grey-on-white text is refused with its ratio", why)
        for bad_id in ("Bad Id", "../x", "midnight"):
            c = json.loads(json.dumps(GOOD)); c["id"] = bad_id
            t.ok(refused(T2, pack(c)) != "", "id %r is refused" % bad_id)
        c = json.loads(json.dumps(GOOD)); c["id"] = "withsvg"; c["art"] = "a.svg"
        t.ok("active content" in refused(T2, pack(c, {"a.svg": "<svg><script>x</script></svg>"})),
             "an SVG with a script is refused")
        t.eq(refused(T2, pack(c, {"a.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>"})), "", "a clean SVG is accepted")
        t.ok(T2.file("withsvg", "a.svg") is not None and T2.file("withsvg", "theme.json") is None,
             "only pictures a pack names are served", "")
        c["mode"] = "purple"
        t.ok(refused(T2, pack(c)) != "", "mode must be light or dark")
        builder_pack(t, T2, TP)
        T2.remove("qcpack")
        t.ok("qcpack" not in [x["id"] for x in T2.all()], "an installed pack can be removed", "")
        try:
            T.remove("cloudy"); gone = False
        except TP.ThemePackError:
            gone = True
        t.ok(gone and "cloudy" in {c["id"] for c in T.all()}, "a built-in pack cannot be removed", "")
        theme_settings_checks(t, box, T)
    finally:
        shutil.rmtree(box, ignore_errors=True)


def builder_pack(t, T2, TP):
    """The theme maker (web-design-skills-1210) saves a bare theme.json through install(),
    and Change saves again under the same id. Its readability lines in themes.js must use
    the same floors as theme_packs.py, or the page says "readable" and the save is refused."""
    import re
    made = json.loads(json.dumps(GOOD))
    made.update({"id": "my-theme", "name": {"en": "Show night", "th": "\u0e04\u0e37\u0e19\u0e42\u0e0a\u0e27\u0e4c"},
                 "note": "", "author": "theme maker", "version": 1})
    t.eq(refused(T2, json.dumps(made).encode("utf-8")), "", "a theme.json from the theme maker installs")
    made["colors"]["acc"] = "#7a1f5c"
    t.eq(refused(T2, json.dumps(made).encode("utf-8")), "", "saving the same id again (Change) is accepted")
    got = [c for c in T2.all() if c["id"] == "my-theme"]
    t.ok(len(got) == 1 and got[0]["colors"]["acc"] == "#7a1f5c", "Change replaces the theme, not a second copy",
         [c["id"] for c in T2.all()])
    T2.remove("my-theme")
    js = (F.CODE / "main_python" / "web" / "home" / "parts" / "themes.js").read_text(encoding="utf-8")
    m = re.search(r"FLOORS\(\)\s*\{\s*return\s*\{([^}]*)\}", js)
    floors = dict((k, float(v)) for k, v in re.findall(r"(\w+):\s*([\d.]+)", m.group(1))) if m else {}
    want = {"text": TP.MIN_TEXT, "muted": TP.MIN_MUTED, "accent": TP.MIN_ACCENT, "onAccent": TP.MIN_ON_ACC, "state": 3.0}
    t.eq(floors, want, "the theme maker's readability floors match theme_packs.py")
    maker_logic(t)


# Runs the ThemeBuilder class from themes.js with no page: the colours it works out by itself
# must pass its own readability lines (or a person who changes only the four main colours is
# told "fix the lines marked" for colours they never touched), and a new theme's id must never
# be the id of a built-in or another installed theme (saving would replace it without asking).
MAKER_JS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const TB = eval('(' + src.slice(src.indexOf('class ThemeBuilder'),
                                src.indexOf("document.addEventListener('DOMContentLoaded'")) + ')');
const out = {derived: [], ids: {}};
const starts = [['#f6f7fb', '#ffffff', '#1f2937', '#4338ca'], ['#18191d', '#23252b', '#e7e9ee', '#8ab4ff'],
                ['#fff7e6', '#ffffff', '#2b2118', '#9a3412'], ['#0e1424', '#172036', '#e8f0ff', '#5eead4']];
starts.forEach(s => {
  const b = Object.create(TB.prototype);
  b.colors = {bg: s[0], card: s[1], txt: s[2], acc: s[3], ok: '#15803d', warn: '#b45309', err: '#b91c1c'};
  b.touched = {}; b.baseMode = 'light'; b.derive();
  out.derived.push(b.checks().filter(c => c.got < c.need).map(c => c.words));
});
const y = Object.create(TB.prototype);
y.gallery = {list: [{id: 'indigo'}, {id: 'show-night'}, {id: 'my-theme'}]}; y.editId = '';
['Show Night', 'Indigo', 'Party 2026!', 'x'].forEach(n => { out.ids[n] = y.idFor(n); });
y.editId = 'show-night'; out.ids.edit = y.idFor('Other name');
console.log(JSON.stringify(out));
"""


def maker_logic(t):
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        t.ok(True, "node is not installed; the theme maker's own colours are not checked here")
        return
    js = F.CODE / "main_python" / "web" / "home" / "parts" / "themes.js"
    r = subprocess.run([node, "-e", MAKER_JS, str(js)], capture_output=True, text=True, timeout=60)
    try:
        got = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        t.ok(False, "the theme maker's script runs", (r.stdout + r.stderr)[-400:])
        return
    t.eq(got["derived"], [[], [], [], []], "colours the theme maker works out by itself pass its own checks")
    ids = got["ids"]
    t.eq([ids["Show Night"], ids["Indigo"], ids["Party 2026!"], ids["x"], ids["edit"]],
         ["show-night-2", "indigo-2", "party-2026", "my-theme-2", "show-night"],
         "a new theme never takes the id of another theme; Change keeps its own")


def theme_settings_checks(t, box, T):
    import datetime
    import theme_settings as TS

    defaults = F.CODE / "config" / "themes.json"
    saved = box / "theme_settings.json"
    cfg = TS.read(defaults, saved)
    t.eq(cfg["default"], "indigo", "config/themes.json default is indigo")
    t.ok(len(cfg["event"]["schedule"]) >= 2, "config/themes.json has seasonal event schedule", cfg["event"])

    # Seasonal schedule matching including year-wrap (12-25 to 01-05) and Songkran (04-12 to 04-16)
    ev_ny = TS.active_event(cfg, today=datetime.date(2026, 12, 31))
    t.ok(ev_ny and ev_ny["theme"] == "aurora", "New Year schedule matches Dec 31", ev_ny)
    ev_ny2 = TS.active_event(cfg, today=datetime.date(2027, 1, 2))
    t.ok(ev_ny2 and ev_ny2["theme"] == "aurora", "New Year schedule wraps into Jan 2", ev_ny2)
    ev_sk = TS.active_event(cfg, today=datetime.date(2026, 4, 13))
    t.ok(ev_sk and ev_sk["theme"] == "cloudy", "Songkran schedule matches Apr 13", ev_sk)
    t.eq(TS.active_event(cfg, today=datetime.date(2026, 6, 15)), None, "off-season date has no active event")

    # Save & resolve: default, event override, per-app follow vs override
    theme_ids = TS.all_theme_ids(T, F.CODE / "shared" / "web" / "themes.css")
    valid = TS.validate(
        {"default": "midnight",
         "event": {"enabled": True, "override": "cream"},
         "apps": {"gacha": {"follow": False, "theme": "daylight"}, "tv": {"follow": True, "theme": ""}}},
        theme_ids,
        {"gacha", "tv"},
        base_schedule=cfg["event"]["schedule"],
    )
    TS.save(saved, valid)
    reloaded = TS.read(defaults, saved)
    res_hub = TS.resolve_for_page(reloaded, app=None, today=datetime.date(2026, 6, 15))
    t.eq(res_hub["effective"], "cream", "event override wins over default on Hub")
    res_tv = TS.resolve_for_page(reloaded, app={"id": "tv"}, today=datetime.date(2026, 6, 15))
    t.eq(res_tv["effective"], "cream", "app with follow=True follows Hub active theme")
    res_gacha = TS.resolve_for_page(reloaded, app={"id": "gacha"}, today=datetime.date(2026, 6, 15))
    t.eq(res_gacha["effective"], "daylight", "app with follow=False keeps its own override")
    t.ok(res_gacha["app_follow"] is False, "app_follow is False for overridden app")

    # Validation refuses unknown theme, unknown app, or follow=False without theme
    for bad in (
        {"default": "no-such-theme", "event": {}, "apps": {}},
        {"default": "indigo", "event": {"override": "no-such-theme"}, "apps": {}},
        {"default": "indigo", "event": {}, "apps": {"unknown_app": {"follow": False, "theme": "midnight"}}},
        {"default": "indigo", "event": {}, "apps": {"tv": {"follow": False, "theme": ""}}},
    ):
        err = ""
        try:
            TS.validate(bad, theme_ids, {"gacha", "tv"})
        except ValueError as e:
            err = str(e)
        t.ok(err != "", "invalid theme settings payload is refused", bad)

    # Gate & client sync checks
    auth_src = (F.CODE / "main_python" / "hub_auth.py").read_text(encoding="utf-8")
    t.ok('"/api/themes/settings"' in auth_src, "/api/themes/settings is in GATED_POST")
    mice_js = (F.CODE / "shared" / "web" / "MICE.js").read_text(encoding="utf-8")
    t.ok("/api/themes/settings" in mice_js and "syncFromHub" in mice_js, "MICE.js syncs theme settings from Hub")
