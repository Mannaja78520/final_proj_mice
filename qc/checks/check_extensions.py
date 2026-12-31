"""This PC's apps are extensions: added by folder, removed, updated (A51-2).

User 2026-10-27: the hub is the centre, and a venue PC may have no face app,
no photo booth or no prize machine - or one app more than ours. "Everything
may be missing or extra at any time, and adding must always work." So:

  * a folder says what app it is with mice-app.json (their file, wins), our
    app.json, or a partner's "detect" list in config/partners.json - we
    never write into a friend's folder to recognise it;
  * this PC's list is a file of the machine's (extensions.json), never git;
  * remove hides, never deletes; restore brings a shipped app back;
  * an app that "needs" a partner is not listed where that partner is not
    installed - a client without Reconize sees no Reconize tile;
  * a partner folder written {parent}/... follows the tree when it moves
    (code -> mice_system), and this PC's chosen folder wins;
  * update runs the app's own "update" command (else git pull --ff-only).

Driven against throwaway folders, then through the running hub's routes.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "apps are extensions of this PC: add by folder, remove, update, missing ones hidden"


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def run(t):
    sys.path.insert(0, str(F.HUB))
    import extensions as X

    box = Path(tempfile.mkdtemp(prefix="qc_ext_"))
    try:
        data = box / "mice_system"                 # the hub's own tree
        data.mkdir()
        friend = box / "Face_Regonize"             # a friend's app, no file of ours
        _write(friend / "Start Reconize.vbs", "x")
        (friend / "backend").mkdir()
        (friend / "frontend").mkdir()
        theirs = box / "LuckyDraw"                 # an app that ships mice-app.json
        _write(theirs / X.MANIFEST, json.dumps({
            "id": "lucky-draw", "name": "Lucky draw", "kind": "app", "icon": "🎲",
            "entry": "index.html",
            "update": [sys.executable, "-c", "print('updated lucky draw')"]}))
        _write(theirs / "index.html", "<h1>lucky</h1>")
        (box / "Holiday photos").mkdir()           # not an app at all
        templates = {"reconize": {"name": "Reconize", "folder": "{parent}/Face_Regonize",
                                  "detect": ["Start Reconize.vbs", "backend", "frontend"]},
                     "booth": {"name": "Booth", "folder": str(box / "nowhere"),
                               "detect": ["scripts/run-main.ps1"]}}
        shipped = [{"id": "faces", "needs": "reconize"}, {"id": "gacha"},
                   {"id": "booth-app", "needs": "booth"}]
        E = X.Extensions(box / "pc" / "extensions.json", data,
                         partners=lambda: templates, apps=lambda: shipped)

        # ---- folders follow the tree ------------------------------------
        t.eq(Path(E.expand("{parent}/Face_Regonize")).resolve(), friend.resolve(),
             "{parent} is the folder the hub's tree sits in")
        rec = E.partner("reconize", templates["reconize"])
        t.ok(rec["installed"] and Path(rec["folder"]).resolve() == friend.resolve(),
             "a partner beside the tree is found and installed", rec)
        booth = E.partner("booth", templates["booth"])
        t.ok(not booth["installed"], "a partner whose folder is missing is not installed", booth)

        # ---- missing partners hide their apps -----------------------------
        parts = {k: E.partner(k, v) for k, v in templates.items()}
        shown = [a["id"] for a in shipped if E.visible(a, parts)]
        t.eq(shown, ["faces", "gacha"],
             "an app whose partner is not on this PC is not listed")

        # ---- what a folder is ---------------------------------------------
        t.eq((E.detect(friend) or {}).get("id"), "reconize",
             "a friend's folder is known by our template, nothing written into it")
        t.ok(sorted(p.name for p in friend.rglob("*")) ==
             sorted(["Start Reconize.vbs", "backend", "frontend"]),
             "and the friend's folder is untouched", "")
        got = E.detect(theirs) or {}
        t.ok(got.get("id") == "lucky-draw" and got.get("source") == "their mice-app.json",
             "their own mice-app.json says what the app is", got)
        t.eq(E.detect(box / "Holiday photos"), None, "a folder with no app is not an app")
        found = sorted(c["id"] for c in E.candidates())
        t.ok("lucky-draw" in found,
             "apps beside the tree are offered before anyone types a folder", found)
        # 2026-11-05: an app already in All apps was offered again as "ready to add"
        t.ok("reconize" not in found,
             "a partner already installed here is not offered again", found)
        copy = box / "Face_Regonize_copy"          # same app, second folder
        shutil.copytree(friend, copy)
        parked = box / "_to_delete" / "Face_Regonize_crash"   # parked copy: never offered
        shutil.copytree(friend, parked)
        t.eq(sorted(c["id"] for c in E.candidates()), ["lucky-draw"],
             "a second or parked copy of an installed app is not offered")
        E.remove("reconize")                       # hidden: findable again, once
        again = [c["id"] for c in E.candidates()]
        t.eq(again.count("reconize"), 1,
             "a removed partner is offered once, its duplicate folders collapse")
        E.restore("reconize")
        t.ok(E.same_folder(str(friend).upper().replace("\\", "/")) == E.same_folder(friend),
             "folder paths compare equal whatever the case or slashes", "")
        shutil.rmtree(copy)
        shutil.rmtree(box / "_to_delete")

        # ---- add / remove / restore -------------------------------------------
        E.add(str(theirs))
        extra = E.extra_apps()
        t.ok(len(extra) == 1 and extra[0]["path"] == "/app/lucky-draw/"
             and Path(extra[0]["dir"]) == theirs,
             "an added app is served from its own folder", extra)
        try:
            E.add(str(box / "Holiday photos"))
            t.ok(False, "adding a folder with no app is refused", "it was added")
        except ValueError:
            t.ok(True, "adding a folder with no app is refused", "")
        moved = box / "elsewhere" / "FR"
        shutil.copytree(friend, moved)
        E.add(str(moved))
        t.eq(E.partner("reconize", templates["reconize"])["folder"], str(moved),
             "this PC's chosen folder wins over the shipped one")
        E.remove("gacha")
        t.ok(not E.visible({"id": "gacha"}, parts), "removing a shipped app hides it here", "")
        E.restore("gacha")
        t.ok(E.visible({"id": "gacha"}, parts), "and restore brings it back", "")
        E.remove("lucky-draw")
        t.eq(E.extra_apps(), [], "removing an added app takes it off the list")
        t.ok((theirs / "index.html").is_file(), "and deletes nothing on disk", "")
        stored = json.loads((box / "pc" / "extensions.json").read_text(encoding="utf-8"))
        t.ok("lucky-draw" not in stored["added"] and "reconize" in stored["added"],
             "the list is one file of this PC's", stored)

        # ---- their own file makes a partner official ---------------------------
        _write(moved / X.MANIFEST, json.dumps({"id": "reconize", "kind": "partner",
                                               "open": "http://127.0.0.1:5999"}))
        here = E.partners_here(templates)
        t.ok(here["reconize"].get("open") == "http://127.0.0.1:5999"
             and here["reconize"].get("detect") == templates["reconize"]["detect"],
             "a friend's own mice-app.json overrides our template field by field",
             here["reconize"])

        # ---- check: only a real newer version is called new (2026-11-05) -----
        import subprocess as sp
        up_src, up_clone = box / "up_src", box / "up_clone"
        def git(cwd, *a):
            sp.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@x", *a], cwd=cwd,
                   check=True, capture_output=True)
        up_src.mkdir()
        git(up_src, "init", "-q")
        _write(up_src / "a.txt", "1")
        git(up_src, "add", "."); git(up_src, "commit", "-qm", "one")
        sp.run(["git", "clone", "-q", str(up_src), str(up_clone)], check=True, capture_output=True)
        t.eq(E.check("x", {"folder": str(up_clone)}).get("state"), "current",
             "a git folder with nothing new is up to date")
        _write(up_src / "a.txt", "2")
        git(up_src, "commit", "-qam", "two")
        got = E.check("x", {"folder": str(up_clone)})
        t.ok(got.get("state") == "new" and got.get("behind") == 1,
             "a git folder behind its remote is marked as having an update", got)
        E.add(str(theirs))                         # back on the list for this test
        t.eq(E.check("lucky-draw").get("state"), "unknown",
             "an app with only its own update command cannot be checked")
        t.eq(E.check("gacha").get("state"), "none", "an app with no way to update is not marked")

        # ---- update ---------------------------------------------------------------
        E.add(str(theirs))
        up = E.update("lucky-draw")
        t.ok(up.get("ok") and "updated lucky draw" in up.get("output", ""),
             "update runs the app's own update command in its folder", up)
        t.ok(not E.update("gacha").get("ok"), "an app with no known way to update says so", "")

        # Failed update must include an error reason (not empty -> "the hub said no (200)")
        _write(up_clone / "a.txt", "local-edit")
        git(up_clone, "commit", "-qam", "local diverge")
        bad_git = E.update("x", {"folder": str(up_clone)})
        t.ok(not bad_git.get("ok") and bad_git.get("error") and "own changes" in bad_git.get("error", ""),
             "a diverged git update returns a plain-language error instead of no error", bad_git)
        t.ok(bool(bad_git.get("detail")), "failed git update exposes raw detail for tech view", bad_git)

        broken = box / "BrokenApp"
        _write(broken / X.MANIFEST, json.dumps({
            "id": "broken-app", "name": "Broken app", "kind": "app", "entry": "index.html",
            "update": [sys.executable, "-c", "import sys; print('boom reason', file=sys.stderr); sys.exit(2)"]}))
        _write(broken / "index.html", "<h1>broken</h1>")
        E.add(str(broken))
        bad_cmd = E.update("broken-app")
        t.ok(not bad_cmd.get("ok") and "boom reason" in bad_cmd.get("error", ""),
             "a failing custom update command reports its error message", bad_cmd)
    finally:
        shutil.rmtree(box, ignore_errors=True)

    # ---- one store per machine, never in git ---------------------------------------
    ignored = (F.CODE / ".gitignore").read_text(encoding="utf-8")
    t.contains(ignored, "main_python/extensions.json", "git never keeps this PC's list")
    t.contains((F.CODE / "promote.py").read_text(encoding="utf-8"), '"extensions.json"',
               "and a promote never copies one PC's list over another's")
    for app, pid in (("faces", "reconize"), ("photobooth", "photobooth"),
                     ("photobooth-apoe", "photobooth-apoe"), ("all-jao", "all-jao")):
        cfg = json.loads("\n".join(l for l in (F.CODE / "apps" / app / "app.json")
                                   .read_text(encoding="utf-8").splitlines()
                                   if not l.strip().startswith("//")))
        t.eq(cfg.get("needs"), pid, "the %s tile needs %s installed" % (app, pid))

    # two booths on one screen must not read the same (2026-12-24, seen on the NUC)
    two = [json.loads("\n".join(l for l in (F.CODE / "apps" / a / "app.json").read_text(encoding="utf-8")
                                 .splitlines() if not l.lstrip().startswith("//")))
           for a in ("photobooth", "photobooth-apoe")]
    from extensions import Extensions
    both = [a["name"] for a in Extensions.tell_apart(two)]
    alone = [a["name"] for a in Extensions.tell_apart(two[1:])]
    t.ok(both == ["Photobooth", "Photobooth APOE"] and alone == ["Photobooth"],
         "the APOE booth card is told apart only when both booths are listed",
         "both=%s alone=%s" % (both, alone))

    # ---- through the hub --------------------------------------------------------------
    base, main = F.start_hub()
    code, body = F.get(base + "/api/extensions")
    d = json.loads(body) if code == 200 else {}
    t.ok(d.get("ok") and isinstance(d.get("apps"), list) and isinstance(d.get("found"), list),
         "GET /api/extensions lists apps, partners and what was found", body[:200])
    code, body = F.post(base + "/api/extensions/remove", json.dumps({"id": "gacha"}).encode())
    _, apps = F.get(base + "/api/apps")
    gone = "gacha" not in [a["id"] for a in json.loads(apps).get("apps", [])]
    F.post(base + "/api/extensions/restore", json.dumps({"id": "gacha"}).encode())
    _, apps = F.get(base + "/api/apps")
    back = "gacha" in [a["id"] for a in json.loads(apps).get("apps", [])]
    t.ok(code == 200 and gone and back,
         "removing through the hub hides the tile, restoring brings it back",
         "%s %s %s" % (code, gone, back))

    # ---- web app hiding + touchscreen TV guest tool selection (2026-12-03) ----------
    code_w, _ = F.post(base + "/api/extensions/remove", json.dumps({"id": "apoe"}).encode())
    _, apps_w = F.get(base + "/api/apps")
    apoe_gone = "apoe" not in [a["id"] for a in json.loads(apps_w).get("apps", [])]
    F.post(base + "/api/extensions/restore", json.dumps({"id": "apoe"}).encode())
    _, apps_w2 = F.get(base + "/api/apps")
    apoe_back = "apoe" in [a["id"] for a in json.loads(apps_w2).get("apps", [])]
    t.ok(code_w == 200 and apoe_gone and apoe_back,
         "online web apps (apoe) can be hidden and restored in the Hub",
         "%s %s %s" % (code_w, apoe_gone, apoe_back))

    code_g, _ = F.post(base + "/api/extensions/guest", json.dumps({"ids": ["apoe"]}).encode())
    _, g_apps = F.get(base + "/api/apps?view=guest")
    _, h_apps = F.get(base + "/api/apps")
    g_ids = [a["id"] for a in json.loads(g_apps).get("apps", [])]
    h_ids = [a["id"] for a in json.loads(h_apps).get("apps", [])]
    F.post(base + "/api/extensions/guest", json.dumps({"ids": None}).encode())
    t.ok(code_g == 200 and g_ids == ["apoe"] and len(h_ids) > 1,
         "guest TV view shows only the selected tools while Hub keeps all visible tools",
         "guest=%s hub=%d" % (g_ids, len(h_ids)))
    code_page, page_body = F.get(base + "/guest/")
    code_plain, _ = F.get(base + "/guest")
    ui_js = (F.CODE / "shared/web/MICE-ui.js").read_text(encoding="utf-8")
    t.ok(code_page == 200 and code_plain == 200 and "/api/apps?view=guest" in page_body
         and '"from", "guest"' in page_body and '"/guest/"' in ui_js,
         "/guest/ serves the touchscreen TV guest launcher and keeps back navigation inside /guest/",
         "%s %s" % (code_page, code_plain))
    t.ok("requestFullscreen" in page_body and "guest-stage" in page_body and 'mice: "guest-home"' in page_body,
         "the guest page goes full screen and opens activities over itself, so it stays full screen")

    # ---- tech-only tools (AI work, Lab Test) gated behind tech switch & excluded from guest TV ----
    _, all_apps = F.get(base + "/api/apps")
    _, def_guest = F.get(base + "/api/apps?view=guest")
    tech_ids = {a["id"] for a in json.loads(all_apps).get("apps", []) if a.get("tech")}
    def_guest_ids = {a["id"] for a in json.loads(def_guest).get("apps", [])}
    t.ok({"ai-status", "lab-test"} <= tech_ids and not ({"ai-status", "lab-test"} & def_guest_ids),
         "AI work and Lab Test are marked tech-only and excluded from the default guest TV view",
         "tech=%s guest=%s" % (sorted(tech_ids), sorted(def_guest_ids)))
    code_lt, lt_body = F.get(base + "/api/lab-tests")
    lt_tests = json.loads(lt_body).get("tests", []) if code_lt == 200 else []
    code_bad, _ = F.post(base + "/api/lab-tests/run", json.dumps({"id": "not-a-test", "mode": "dry_run"}).encode())
    t.ok(code_lt == 200 and len(lt_tests) >= 1 and code_bad == 400,
         "GET /api/lab-tests lists config/lab_tests.d/ entries and POST /api/lab-tests/run rejects unknown ids",
         "%s %d %s" % (code_lt, len(lt_tests), code_bad))

    # ---- show mode: a visitor stays on the play pages (2026-12-03) --------------------
    import show_mode
    sm = show_mode.ShowMode(X.Extensions(box / "show.json", data, partners=lambda: {}, apps=lambda: []))
    cards = [{"id": "apoe", "path": "/app/apoe/"}, {"id": "studio", "path": "/studio/"}]
    sm.ext.set_guest(["apoe"])
    t.ok(not sm.on() and sm.ext.set_show_mode(True) and sm.on(), "show mode is off until an admin turns it on")
    shut = [p for p in ("/", "/hub", "/studio/", "/mod", "/module.html", "/docs/PLAN.html",
                        "/app/studio/", "/app/apoe/../studio/", "/app/", "/play/other/") if sm.allows(p, cards)]
    t.ok(not shut, "admin screens and unticked apps are held back", str(shut))
    lost = [p for p in ("/guest/", "/admin", "/app/apoe/", "/play/apoe/x", "/mice.js")
            if not sm.allows(p, cards)]
    t.ok(not lost, "the play page, the sign-in and ticked apps stay open", str(lost))
    import http.client
    import types
    import urllib.error
    import urllib.request

    def visitor(path, body=None):               # no cookie: F.get/post are signed in
        req = urllib.request.Request(base + path, data=body, method="POST" if body else "GET")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, ""

    def hop(path):                              # a visitor, redirects not followed
        c = http.client.HTTPConnection(base.split("//")[1], timeout=30)
        c.request("GET", path)
        r = c.getresponse()
        r.read()
        c.close()
        return r.status, r.getheader("Location")

    every = [a["path"].split("#")[0] for a in json.loads(F.get(base + "/api/apps")[1])["apps"]
             if a.get("path", "").startswith("/") and a["path"].split("/")[1] not in sm.OPEN]
    F.post(base + "/api/extensions/guest", json.dumps({"ids": []}).encode())
    F.post(base + "/api/extensions/show", json.dumps({"on": True}).encode())
    try:
        got = {p: hop(p) for p in every}
        stuck = []                              # the signed-in admin, Guest still on
        for p in every:
            with urllib.request.urlopen(F._with_cookie(urllib.request.Request(base + p)), timeout=30) as r:
                if "/admin?next=" in r.geturl() or "/guest/" in r.geturl():
                    stuck.append(p)
        main.ALONE[0] = types.SimpleNamespace(app={"id": "studio", "path": "/studio/"}, port=0,
                                              other_app_page=lambda *a: None, way_back=lambda: b"")
        shut_alone = [hop("/studio/")[0], hop("/")[0], hop("/guest/")[1]]
    finally:
        main.ALONE[0] = None
        F.post(base + "/api/extensions/show", json.dumps({"on": False}).encode())
        F.post(base + "/api/extensions/guest", json.dumps({"ids": None}).encode())
    bad = {p: g for p, g in got.items() if g != (302, sm.refused_to(p))}
    t.ok(every and not bad, "every app card refused to a visitor goes to the sign-in that remembers it",
         "%d cards %s" % (len(every), bad))
    t.ok(not stuck, "every app card opens for a signed-in admin while Guest mode is on", str(stuck))
    t.ok(shut_alone == [403, 403, "/studio/"],
         "--alone with its app shut to guests ends on a page that says so, not in a loop", str(shut_alone))

    t.eq(sm.refused_to("/"), "/guest/", "a visitor's front page is the play page")
    t.eq(sm.refused_to("/app/faces/", "lang=en"), "/admin?next=/app/faces/%3Flang%3Den",
         "an app asked for by name goes to the sign-in, not silently to the play page")
    F.post(base + "/api/extensions/guest", json.dumps({"ids": ["apoe"]}).encode())
    code_anon, _ = visitor("/api/extensions/show", b'{"on": true}')
    code_on, _ = F.post(base + "/api/extensions/show", json.dumps({"on": True}).encode())
    try:
        _, front = visitor("/")
        _, admin = visitor("/admin")
        _, signed = F.get(base + "/")
        code_chg, _ = visitor("/api/extensions/guest", b'{"ids": null}')
        with urllib.request.urlopen(base + "/studio/", timeout=30) as r:
            landed = r.geturl()
        told = json.loads(visitor("/api/whoami")[1])
    finally:
        F.post(base + "/api/extensions/show", json.dumps({"on": False}).encode())
        F.post(base + "/api/extensions/guest", json.dumps({"ids": None}).encode())
    t.ok(code_anon == 401 and code_on == 200, "only a signed-in admin turns show mode on",
         "%s %s" % (code_anon, code_on))
    play = "/api/apps?view=guest"
    t.ok(play in front and play not in admin and play not in signed,
         "in show mode a visitor's front page is the play page; /admin and an admin get the hub")
    t.eq(code_chg, 401, "in show mode a visitor cannot change the list, even on the hub PC")
    t.ok(landed == base + "/admin?next=/studio/" and told["showMode"] is True,
         "a refused app card lands on the sign-in that remembers it", "%s %s" % (landed, told.get("showMode")))

    t.ok(str(main.EXT.store) != str(Path(main.HERE) / "extensions.json"),
         "QC never touches this PC's real list", str(main.EXT.store))
