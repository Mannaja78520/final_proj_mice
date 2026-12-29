"""This PC's apps as extensions: what is installed here, where, how to update (A51-2).

User 2026-10-27: the hub is the centre, and every venue PC may have a
different set - no face app, no photo booth, no prize machine - or one more
than ours. So nothing here is a fixed list:

  * an app folder says what it is with ONE file, `mice-app.json`
    (docs/extensions.md). A friend's app without that file is recognised by
    our template for it: its entry in config/partners.json and that entry's
    "detect" list, because we never write into a friend's folder;
  * what is installed on THIS PC lives in extensions.json beside
    hub_auth.json: never in git, never promoted, one per machine;
  * "remove" only takes an app off this PC's list (it hides a shipped one);
    nothing on disk is deleted;
  * a partner's folder may be written {data}/... or {parent}/... so the repo
    can move or be renamed (code -> mice_system) without breaking it.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

MANIFEST = "mice-app.json"     # the one file an app keeps in its own folder
OUR_MANIFEST = "app.json"      # the same idea for apps inside our apps/ folder
UPDATE_TIMEOUT = 300           # a git pull over a slow venue network
# an update must not flash a console window over the venue screen
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _jsonc(text):
    # registry files may carry // comments; a line comment only, never in a string
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", text))


def _slug(name):
    s = re.sub(r"[^a-z0-9-]+", "-", str(name).lower()).strip("-")
    return s or "app"


class Extensions:
    """One PC's installed apps. Pure logic: the hub hands in its paths."""

    def __init__(self, store, data_root, partners=lambda: {}, apps=lambda: []):
        self.store = Path(store)
        self.data_root = Path(data_root)
        self.partners = partners       # () -> raw config/partners.json entries
        self.apps = apps               # () -> the registry's shipped apps
        self._read = (None, {})        # (the file's time and size, what was in it)

    # ---- this PC's list -----------------------------------------------------
    def state(self):
        # One list of cards asks this about forty times: the file is read again
        # only when it changed (10 screens at once: /api/apps 176 ms, 2026-12-04).
        try:
            st = self.store.stat()
            mark = (st.st_mtime_ns, st.st_size)
            if self._read[0] != mark:
                self._read = (mark, _jsonc(self.store.read_text(encoding="utf-8")))
            got = self._read[1]
        except (OSError, ValueError):
            got = {}
        guest = got.get("guest")
        if isinstance(guest, list):
            guest = [str(x) for x in guest if isinstance(x, str) and x]
        else:
            guest = None
        return {"version": 1, "added": dict(got.get("added") or {}),
                "hidden": list(got.get("hidden") or []),
                "guest": guest,
                "guestTheme": (got["guestTheme"] if got.get("guestTheme") in
                               ("night", "christmas", "light") else "night"),
                "showMode": got.get("showMode") is True}

    def _save(self, st):
        self.store.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.store.with_name(self.store.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(st, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.store)
        self._read = (None, {})

    # ---- folders --------------------------------------------------------------
    def expand(self, folder):
        """{data} is the hub's own tree, {parent} the folder it sits in."""
        if not folder:
            return ""
        return (str(folder).replace("{data}", str(self.data_root))
                .replace("{parent}", str(self.data_root.parent))
                .replace("{home}", str(Path.home())))

    def detect(self, folder):
        """What app this folder holds, or None. Their own file wins over ours."""
        f = Path(self.expand(folder)).expanduser()
        if not f.is_dir():
            return None
        for name, source in ((MANIFEST, "their mice-app.json"),
                             (OUR_MANIFEST, "app.json")):
            man = f / name
            if man.is_file():
                try:
                    cfg = _jsonc(man.read_text(encoding="utf-8"))
                except (OSError, ValueError) as e:
                    return {"id": _slug(f.name), "folder": str(f), "error":
                            "%s could not be read (%s)" % (man, e)}
                if not isinstance(cfg, dict):
                    return {"id": _slug(f.name), "folder": str(f), "error":
                            "%s must be a JSON object" % man}
                return {"id": _slug(cfg.get("id") or f.name), "kind": cfg.get("kind") or "app",
                        "name": cfg.get("name") or f.name, "folder": str(f),
                        "source": source, "manifest": cfg}
        for pid, entry in (self.partners() or {}).items():
            need = entry.get("detect") if isinstance(entry, dict) else None
            if need and all((f / rel).exists() for rel in need):
                return {"id": pid, "kind": "partner", "name": entry.get("name") or pid,
                        "folder": str(f), "source": "config/partners.json"}
        return None

    # ---- add / remove / restore ---------------------------------------------------
    def add(self, folder):
        got = self.detect(folder)
        if not got:
            raise ValueError("no app found in %s" % folder)
        if got.get("error"):
            raise ValueError(got["error"])
        st = self.state()
        st["added"][got["id"]] = {"folder": got["folder"], "kind": got["kind"],
                                  "name": got["name"], "source": got["source"],
                                  "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        st["hidden"] = [x for x in st["hidden"] if x != got["id"]]
        self._save(st)
        return got

    def remove(self, app_id):
        """Off this PC's list. A shipped app or a partner is hidden; nothing
        on disk is touched."""
        st = self.state()
        st["added"].pop(app_id, None)
        if app_id not in st["hidden"] and (app_id in self._shipped_ids()
                                           or app_id in (self.partners() or {})):
            st["hidden"].append(app_id)
        self._save(st)

    def restore(self, app_id):
        st = self.state()
        st["hidden"] = [x for x in st["hidden"] if x != app_id]
        self._save(st)

    def guest_ids(self):
        """App ids selected for the touchscreen TV / guest screen, or None: nobody chose yet."""
        return self.state().get("guest")

    def set_guest(self, ids):
        """Save which tools appear on the touchscreen TV / guest screen (None = the default)."""
        st = self.state()
        if ids is None:
            st["guest"] = None
        else:
            if not isinstance(ids, list):
                raise ValueError("guest ids must be a list or null")
            clean = []
            for x in ids:
                s = str(x or "").strip()
                if s and s not in clean:
                    clean.append(s)
            st["guest"] = clean
        self._save(st)
        return st["guest"]

    def set_show_mode(self, on):
        """Visitors land on /guest/ and admin screens ask for a login (show_mode.py)."""
        st = self.state()
        st["showMode"] = on is True
        self._save(st)
        return st["showMode"]

    def set_guest_theme(self, theme):
        if theme not in ("night", "christmas", "light"):
            raise ValueError("choose a theme for the guest screen")
        st = self.state()
        st["guestTheme"] = theme
        self._save(st)

    def guest_apps(self, apps):
        """Filter already-visible apps to the ones chosen for the guest / TV screen.
        Technical-only tools (AI work, Lab Test) never appear on the guest screen.
        Nothing chosen yet = the apps made for visitors ("play" in app.json): a
        fresh install must not offer the studio or the board tools on the TV."""
        public = [a for a in apps if not a.get("tech")]
        chosen = self.guest_ids()
        if chosen is None:
            return [a for a in public if a.get("play")]
        wanted = set(chosen)
        return [a for a in public if a.get("id") in wanted]

    @staticmethod
    def tell_apart(apps):
        """Two listed cards with one name: an app that has a "twinName" in its
        app.json takes it, so a visitor can choose. Alone it keeps its name."""
        names = [a.get("name") for a in apps]
        return [dict(a, name=a["twinName"])
                if a.get("twinName") and names.count(a.get("name")) > 1 else a
                for a in apps]

    def _shipped_ids(self):
        return {a.get("id") for a in (self.apps() or [])}

    # ---- what the hub shows ---------------------------------------------------------
    def partner(self, pid, entry):
        """The partner entry as THIS PC has it: its folder (this PC's choice
        first), and whether it is here at all."""
        if not isinstance(entry, dict):
            return entry
        st = self.state()
        out = dict(entry)
        mine = st["added"].get(pid) or {}
        out["folder"] = self.expand(mine.get("folder") or entry.get("folder") or "")
        out["installed"] = (pid not in st["hidden"]
                            and bool(out["folder"]) and Path(out["folder"]).is_dir())
        return out

    def partners_here(self, templates):
        """config/partners.json as THIS PC has it: an added folder whose own
        mice-app.json says kind "partner" overrides our template field by
        field, or adds a partner we never had a template for."""
        out = {k: v for k, v in (templates or {}).items()}
        for pid, e in self.state()["added"].items():
            if e.get("kind") != "partner":
                continue
            got = self.detect(e.get("folder")) or {}
            man = got.get("manifest") or {}
            if man:
                merged = dict(out.get(pid) or {})
                merged.update({k: v for k, v in man.items() if k not in ("id", "kind")})
                out[pid] = merged
        return {k: self.partner(k, v) for k, v in out.items()}

    def visible(self, app, partners):
        """An app is listed unless this PC removed it, or the partner it
        needs ("needs" in its app.json) is not installed here."""
        if app.get("id") in self.state()["hidden"]:
            return False
        need = app.get("needs")
        if need:
            p = (partners or {}).get(need)
            return bool(isinstance(p, dict) and p.get("installed"))
        return True

    def extra_apps(self):
        """Web apps added from folders outside apps/ (kind "app" with a page)."""
        out = []
        for app_id, e in self.state()["added"].items():
            if e.get("kind") != "app":
                continue
            got = self.detect(e.get("folder"))
            if not got or got.get("error"):
                continue
            cfg = got["manifest"]
            # The same partner already has a shipped card: an older install added
            # its own page for it, and the person saw Photobooth APOE twice.
            if cfg.get("needs") and any(a.get("needs") == cfg["needs"] for a in self.apps() or []):
                continue
            out.append({"id": app_id, "name": cfg.get("name") or app_id,
                        "blurb": cfg.get("blurb") or "", "icon": cfg.get("icon") or "", "image": cfg.get("image") or "",
                        "order": cfg.get("order", 100), "help": cfg.get("help") or "",
                        "needs": cfg.get("needs") or "", "play": bool(cfg.get("play")), "entry": cfg.get("entry") or "index.html",
                        "manifest_dir": Path(got["folder"]),
                        "dir": Path(got["folder"]) / (cfg.get("root") or ""),
                        "path": cfg.get("url") or "/app/%s/" % app_id, "added": True})
        return out

    @staticmethod
    def same_folder(path):
        """One spelling for a folder: case, slashes and ".." folded, so
        two paths to the same folder compare equal (2026-11-05)."""
        try:
            return os.path.normcase(os.path.realpath(str(path)))
        except (OSError, ValueError):
            return os.path.normcase(os.path.normpath(str(path)))

    def candidates(self):
        """Folders on this PC that hold an app not on the list yet: beside
        the hub's tree, and where each partner is configured.

        Not offered again (user 2026-11-05: Reconize, All-Jao Games and
        Photobooth showed as "ready to add" while already in All apps):
        an app already added, a partner already installed here (it is listed
        from its template, so it is never in "added"), any folder that is one
        of those by real path, and parked copies (names starting "_" or ".").
        One entry per app id: a second folder holding the same app collapses."""
        st = self.state()
        known_ids = set(st["added"])
        known_dirs = {self.same_folder(self.expand(e.get("folder")))
                      for e in st["added"].values() if e.get("folder")}
        for pid, entry in (self.partners() or {}).items():
            mine = self.partner(pid, entry)
            if isinstance(mine, dict) and mine.get("installed"):
                known_ids.add(pid)
                known_dirs.add(self.same_folder(mine["folder"]))
        spots = []
        parent = self.data_root.parent
        if parent.is_dir():
            spots += [d for d in sorted(parent.iterdir()) if d.is_dir()
                      and not d.name.startswith(("_", "."))
                      and d.resolve() != self.data_root.resolve()]
        for entry in (self.partners() or {}).values():
            if isinstance(entry, dict) and entry.get("folder"):
                spots.append(Path(self.expand(entry["folder"])))
        seen, out = set(), []
        for d in spots:
            key = self.same_folder(d)
            if key in seen or key in known_dirs:
                continue
            seen.add(key)
            try:
                got = self.detect(d)
            except OSError:
                continue
            if not got or got.get("error") or got["id"] in known_ids:
                continue
            known_ids.add(got["id"])
            out.append(got)
        return out

    # ---- update -----------------------------------------------------------------------
    def update_command(self, app_id, entry=None):
        """(folder, argv) for updating an app: its own "update" list, else
        our template's, else a fast-forward git pull when it is a git folder."""
        st = self.state()
        folder = (st["added"].get(app_id) or {}).get("folder") or \
            self.expand((entry or {}).get("folder") or "")
        if not folder:
            return None, None
        got = self.detect(folder) or {}
        argv = ((got.get("manifest") or {}).get("update")
                or (entry or {}).get("update"))
        if not argv and (Path(folder) / ".git").exists():
            argv = ["git", "pull", "--ff-only"]
        return folder, argv

    def check(self, app_id, entry=None):
        """Is a newer version waiting? Only a git folder can say so without
        running the app's own update: fetch, then count the commits we lack.
        {"state": "new" | "current" | "unknown" | "error"} - an app with its
        own update command but no git cannot be checked, so it stays "unknown"
        (user 2026-11-05: Update must not sit on every app)."""
        folder, argv = self.update_command(app_id, entry)
        if not folder or not argv:
            return {"state": "none"}
        own = bool(((self.detect(folder) or {}).get("manifest") or {}).get("update")
                   or (entry or {}).get("update"))
        if own or not (Path(folder) / ".git").exists():
            return {"state": "unknown"}
        try:
            for cmd in (["git", "fetch", "--quiet"],
                        ["git", "rev-list", "--count", "HEAD..@{u}"]):
                r = subprocess.run(cmd, cwd=folder, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=60,
                                   stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
                if r.returncode != 0:
                    return {"state": "error", "detail": (r.stderr or r.stdout)[-300:]}
            behind = int((r.stdout or "0").strip() or 0)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return {"state": "error", "detail": str(e)}
        return {"state": "new" if behind else "current", "behind": behind}

    def update(self, app_id, entry=None):
        folder, argv = self.update_command(app_id, entry)
        if not folder or not argv:
            return {"ok": False, "error": "no way to update %s is known" % app_id}
        if argv == ["git", "pull", "--ff-only"] and (entry or {}).get("afterUpdate"):
            from app_update import AppUpdate
            return dict(AppUpdate(folder, entry, timeout=UPDATE_TIMEOUT).run(), folder=folder)
        try:
            r = subprocess.run(argv, cwd=folder, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=UPDATE_TIMEOUT,
                               stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError) as e:
            return {"ok": False, "error": str(e), "command": argv}
        out = ((r.stdout or "") + (r.stderr or ""))[-2000:]
        res = {"ok": r.returncode == 0, "command": argv, "folder": folder, "output": out}
        if r.returncode != 0:
            if argv[:2] == ["git", "pull"]:
                from app_update import AppUpdate
                res["error"] = AppUpdate.why(out)
            else:
                lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
                res["error"] = lines[-1][:240] if lines else ("update failed (exit %d)" % r.returncode)
            if out.strip():
                res["detail"] = out.strip()
        return res
