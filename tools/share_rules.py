"""Send the newest AI rules and skills to every other repo by pull request, whenever they change (user 2026-12-24).

Before this, nothing sent them: the friend repos still had the rules copied by hand on 10 December. The list of
repos and files is config/shared_rules.json; the short texts for friend repos are in tools/shared_rules/. Everything
sent is read from origin/main, never from the working copy.

- A repo keeps its own words. A file somebody edited there is left alone and named in the pull request.
  `.agents/mice-shared.json` in the repo says which files came from here and what they held.
- One pull request per repo (branch `mice-sync/rules`), renewed when the rules change again. A pull request that was
  closed without merging stays closed until `run --again`.
- Only rules, skills and the QC script of a split app are sent. App code is never touched.

python tools/share_rules.py show [--repo part]     what would be sent; changes nothing
python tools/share_rules.py run [--repo part] [--now] [--again]    send it (tools/rc_watchdog.ps1 calls this once an hour)
python tools/share_rules.py confirm                the short friend rules were read again after docs/ai_rules changed
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import split_app  # noqa: E402

CODE = HERE.parent
CONFIG = "config/shared_rules.json"
RECORD = split_app.SHARED_RECORD
README = ".agents/skills/README.md"
CHECKED = HERE / "shared_rules" / "checked.txt"
NEXT = ".local/share_rules_next"          # rc_watchdog.ps1 writes it too: before this time nothing starts
KEY = re.compile(r"^Shared-files: ([0-9a-f]{40})$", re.M)
LOCK_SECONDS = 3600


class Failed(Exception):
    """A step did not work. The text says which one; the next hourly run tries again."""


def git(where, *args, data=None, env=None, check=True):
    r = subprocess.run(["git", "-C", str(where), *args], input=data, capture_output=True, timeout=900,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0", **(env or {})),
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if check and r.returncode:
        raise Failed("git %s: %s" % (args[0], r.stderr.decode("utf-8", "replace").strip()[-300:]))
    return r.stdout


def gh(*args, data=None):
    r = subprocess.run(["gh", *args], input=data, capture_output=True, timeout=300,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise Failed("gh %s: %s" % (" ".join(args[:2]), r.stderr.decode("utf-8", "replace").strip()[-300:]))
    return r.stdout.decode("utf-8")


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree(repo, ref, *paths):
    """{path: (mode, blob id)} of one commit."""
    out = {}
    for row in git(repo, "ls-tree", "-r", "-z", ref, "--", *paths).split(b"\0"):
        if row:
            meta, path = row.decode("utf-8").split("\t", 1)
            mode, _, sha = meta.split()
            out[path] = (mode, sha)
    return out


# ---- what every repo should hold -------------------------------------------

class Source:
    """The shared files at one MICE commit."""

    def __init__(self, root, ref):
        self.root = root
        self.sha = git(root, "rev-parse", ref).decode().strip()
        text = self.text(CONFIG)
        self.cfg = json.loads("\n".join(l for l in text.splitlines() if not l.lstrip().startswith("//")))
        self._history = None

    def text(self, path):
        """With plain line ends, as split_app.write() makes them: some rule files are stored with Windows ones."""
        return git(self.root, "show", "%s:%s" % (self.sha, path)).decode("utf-8").replace("\r\n", "\n")

    def sources(self):
        """The MICE paths that can change what a repo gets."""
        out = [CONFIG, "config/split_apps.json"] + [".agents/skills/" + s for s in self.cfg["skills"]] + ["tools/shared_rules", "tools/split_template", *split_app.RULE_FILES]
        for kind in self.cfg["kinds"].values():
            out += list(kind["files"].values()) + list(kind.get("if_missing", {}).values())
        return sorted(set(out))

    def changed(self):
        """(time, commit) of the last change to anything a repo gets."""
        when, _, commit = git(self.root, "log", "-1", "--format=%ct %H", self.sha, "--", *self.sources()).decode().strip().partition(" ")
        return int(when or 0), commit

    def history(self):
        """Every blob id the shared files ever had in MICE: an older copy in a repo is ours, not an edit."""
        if self._history is None:
            raw = git(self.root, "log", "--format=", "--raw", "--no-abbrev", "--no-renames", self.sha, "--", *self.sources()).decode("utf-8")
            self._history = {w for l in raw.splitlines() if l.startswith(":") for w in l.split()[2:4]} | set(self.cfg["earlier"])
        return self._history

    def wanted(self, entry, app_name):
        """({path: (mode, bytes or blob id)}, paths a repo may have its own version of)."""
        kind = self.cfg["kinds"][entry["kind"]]
        want = tree(self.root, self.sha, *[".agents/skills/" + s for s in self.cfg["skills"]])
        want[README] = ("100644", self.text("tools/shared_rules/skills_readme.md").encode("utf-8"))
        once = kind.get("if_missing", {})
        for path, src in list(kind["files"].items()) + list(once.items()):
            want[path] = ("100644", self.text(src).encode("utf-8"))
        if entry["kind"] == "split":
            cfg = json.loads("\n".join(l for l in self.text("config/split_apps.json").splitlines() if not l.lstrip().startswith("//")))
            template = self.text("tools/split_template/RULES.md")
            for name in split_app.RULE_FILES:
                want[name] = ("100644", split_app.rule_file(name, entry["app"], app_name, cfg["core"]["repo"],
                                                            cfg["apps"][entry["app"]]["split_on"], template, self.text(name)).encode("utf-8"))
        return want, set(once)


def plan(have, want, once, record, known):
    """What to do in one repo. have, want, record: {path: blob id}. Pure, held by check_share_rules.

    A file there that still holds what we sent is ours: changed, or deleted when we no longer send it. Anything else
    belongs to the repo. A file we sent that the repo deleted stays deleted.
    """
    out = {"add": [], "change": [], "delete": [], "kept": []}
    names = {p.casefold(): p for p in have}
    for path, new in sorted(want.items()):
        now = have.get(path)
        if now == new:
            continue
        if now is None:
            own = names.get(path.casefold())          # AGENTS.md and agents.md are one file on Windows
            if path in record or own:
                out["kept"].append(path)
            else:
                out["add"].append(path)
        elif now == record.get(path) or (now in known and path not in once):
            out["change"].append(path)
        elif path not in once:
            out["kept"].append(path)
    out["delete"] = sorted(p for p in record if p not in want and have.get(p) == record[p])
    return out


# ---- one repo --------------------------------------------------------------

def prepare(src, entry, url, box):
    """Look at the repo's main and build the commit it should get. Returns None when nothing is missing."""
    repo = Path(box) / "repo"
    git(box, "clone", "-q", "--bare", "--depth", "1", "--filter=blob:none", url, str(repo))
    base = git(repo, "rev-parse", "HEAD").decode().strip()
    tip = tree(repo, base)
    read = lambda p: json.loads(git(repo, "cat-file", "blob", tip[p][1]).decode("utf-8")) if p in tip else {}  # noqa: E731
    name = read("mice-app.json").get("name", entry["app"]) if entry["kind"] == "split" else ""
    want, once = src.wanted(entry, name)
    ids = {p: v if isinstance(v, str) else blob_id(v) for p, (_, v) in want.items()}
    record = read(RECORD).get("files", {})
    todo = plan({p: v[1] for p, v in tip.items()}, ids, once, record, src.history())
    todo.update(repo=repo, base=base)
    writes = todo["add"] + todo["change"]
    if not writes and not todo["delete"]:
        return dict(todo, commit=None)
    lines = []
    for path in writes:
        mode, body = want[path]
        data = git(src.root, "cat-file", "blob", body) if isinstance(body, str) else body
        got = git(repo, "hash-object", "-w", "--stdin", data=data).decode().strip()
        if got != ids[path]:
            raise Failed("%s was not stored as it is in MICE" % path)
        lines.append("%s %s\t%s" % (mode, got, path))
    files = {p: s for p, s in record.items() if p in want}          # a kept file stays on the list as we last sent it
    files.update({p: ids[p] for p in ids if p in writes or tip.get(p, ("", ""))[1] == ids[p]})
    body = json.dumps({"about": "Files MICE sent here (tools/share_rules.py). A file edited here is kept and never overwritten.",
                       "from": src.sha, "files": files, "kept": todo["kept"]}, indent=1, sort_keys=True) + "\n"
    lines.append("100644 %s\t%s" % (git(repo, "hash-object", "-w", "--stdin", data=body.encode()).decode().strip(), RECORD))
    lines += ["0 %s\t%s" % ("0" * 40, p) for p in todo["delete"]]
    git(repo, "read-tree", base)
    git(repo, "update-index", "--index-info", data=("\n".join(lines) + "\n").encode("utf-8"))
    # what this pull request changes, without the MICE commit: the same list again needs no new push
    key = hashlib.sha1("\n".join(sorted(l for l in lines if not l.endswith("\t" + RECORD))).encode()).hexdigest()
    todo["tree"], todo["key"] = git(repo, "write-tree", "--missing-ok").decode().strip(), key
    return todo


def message(src, todo):
    n = len(todo["add"]) + len(todo["change"]) + len(todo["delete"])
    return "Update shared AI rules and skills from MICE\n\n%d files, from MICE %s.\n\nShared-files: %s\n" % (n, src.sha[:8], todo["key"])


def body(entry, todo):
    def names(paths):
        short = sorted({"/".join(p.split("/")[:3]) if p.startswith(".agents/skills/") else p for p in paths})
        return ", ".join("`%s`" % p for p in short)
    rows = ["The rules and skills AI helpers follow in this repo are now the newest ones from MICE.", ""]
    for key, label in (("add", "New"), ("change", "Updated"), ("delete", "Removed, MICE no longer uses it"),
                       ("kept", "Left as it is, because it was changed in this repo")):
        if todo[key]:
            rows.append("- %s: %s" % (label, names(todo[key])))
    rows += ["", "This repo's own rules still come first. No app code changes." +
             (" The app's QC script and its workflows come along, so QC does not read the copied skills as app code." if entry["kind"] == "split" else ""),
             "", "Checks run: each file was compared with the copy in MICE.", "Not run: this repo's own tests, except what its checks run on this pull request.",
             "", "Sent by MICE `tools/share_rules.py`. Close this pull request to stop further ones.", "",
             "🤖 Generated with [Claude Code](https://claude.com/claude-code)"]
    return "\n".join(rows) + "\n"


class GitHub:
    """The pull request side, apart so the check can stand in for it."""

    def author(self):
        if not hasattr(self, "_me"):
            me = json.loads(gh("api", "user"))
            self._me = (me["login"], "%s+%s@users.noreply.github.com" % (me["id"], me["login"]))
        return self._me

    def url(self, repo):
        return "https://github.com/%s.git" % repo

    def last(self, repo, branch):
        got = json.loads(gh("pr", "list", "-R", repo, "--head", branch, "--state", "all", "--limit", "1", "--json", "number,state,url,headRefOid"))
        return got[0] if got else None

    def open(self, repo, branch, title, text, label):
        url = gh("pr", "create", "-R", repo, "--head", branch, "--title", title, "--body-file", "-", data=text.encode("utf-8")).strip()
        return url, self.label(repo, url, label)

    def renew(self, repo, url, text):
        """The label is not set again: a person who took it off wants to hold the pull request."""
        gh("pr", "edit", url, "-R", repo, "--body-file", "-", data=text.encode("utf-8"))

    def label(self, repo, url, label):
        try:
            gh("pr", "edit", url, "-R", repo, "--add-label", label)
            return ""
        except Failed:
            return " (no `%s` label there: a person merges it)" % label


def send(src, entry, hub, again=False, dry=False):
    """One repo. Returns the line for the log."""
    branch, label, repo = src.cfg["branch"], src.cfg["label"], entry["repo"]
    box = tempfile.mkdtemp(prefix="share_rules_")
    try:
        todo = prepare(src, entry, hub.url(repo), box)
        kept = " Kept as edited there: %s." % ", ".join(todo["kept"]) if todo["kept"] else ""
        if "key" not in todo:
            return "up to date." + kept
        count = "%d new, %d updated, %d removed" % tuple(len(todo[k]) for k in ("add", "change", "delete"))
        if dry:
            return "would send %s.%s" % (count, kept)
        clone, ref = todo["repo"], "refs/heads/" + branch
        there = git(clone, "ls-remote", "origin", ref).decode().split()
        old = there[0] if there else ""
        last = hub.last(repo, branch)
        if last and last["state"] == "CLOSED" and not again:
            return "stopped: %s was closed without merging. Send again with `run --again --repo %s`." % (last["url"], repo)
        if old:
            git(clone, "fetch", "-q", "--depth", "1", "origin", ref)
            sent = KEY.search(git(clone, "log", "-1", "--format=%B", "FETCH_HEAD").decode("utf-8"))
            merged = last and last["state"] == "MERGED" and last["headRefOid"] == old      # that work is on main already
            if not sent and not merged:
                return "left alone: somebody added a commit to %s." % (last["url"] if last else branch)
            if sent and sent.group(1) == todo["key"] and last and last["state"] == "OPEN":
                return "waiting for %s to merge.%s" % (last["url"], kept)
        name, mail = hub.author()
        who = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": mail, "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": mail}
        commit = git(clone, "commit-tree", todo["tree"], "-p", todo["base"], data=message(src, todo).encode(), env=who).decode().strip()
        git(clone, "push", "-q", "--force-with-lease=%s:%s" % (ref, old), "origin", "%s:%s" % (commit, ref))
        text = body(entry, todo)
        if last and last["state"] == "OPEN":
            hub.renew(repo, last["url"], text)
            return "renewed %s: %s.%s" % (last["url"], count, kept)
        url, note = hub.open(repo, branch, "Update shared AI rules and skills from MICE", text, label)
        return "opened %s: %s.%s%s" % (url, count, kept, note)
    finally:
        shutil.rmtree(box, onerror=_unlock)


def _unlock(func, path, _):
    """git marks its object files read-only; Windows then refuses to delete them."""
    try:
        os.chmod(path, 0o700)
        func(path)
    except OSError:
        pass


# ---- the hourly run ----------------------------------------------------------

def due(cfg, changed_at, sent_at, now):
    """A burst of rule changes goes out as one pull request: wait for a quiet stretch, but not longer than a day."""
    return now - changed_at >= cfg["quiet_hours"] * 3600 or now - sent_at >= cfg["max_wait_hours"] * 3600


def write_next(root, minutes):
    p = root / NEXT
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text((dt.datetime.now().astimezone() + dt.timedelta(minutes=minutes)).isoformat(timespec="seconds"), encoding="utf-8")


def take_lock(root):
    p = root / ".local" / "share_rules.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        if p.exists() and time.time() - p.stat().st_mtime > LOCK_SECONDS:
            p.unlink()                      # the run that made it was cut off
        with open(p, "x", encoding="utf-8") as fh:
            fh.write(str(os.getpid()))
        return p
    except OSError:
        return None


def run(root, hub, part="", now=False, again=False, dry=False):
    lock = None if dry else take_lock(root)
    if not dry:
        if not lock:
            print("another run is still going")
            return 0
        write_next(root, 60)
    try:
        return _run(root, hub, part, now, again, dry)
    finally:
        if lock:
            lock.unlink(missing_ok=True)


def _run(root, hub, part, now, again, dry):
    try:
        git(root, "fetch", "-q", "origin", "main")
    except Failed as e:
        print("could not reach GitHub:", e)
        if not dry:
            write_next(root, 30)
        return 1
    src = Source(root, "origin/main")
    state_file = root / ".local" / "share_rules.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    changed_at, commit = src.changed()
    if not dry:
        write_next(root, src.cfg["every_minutes"])
        if not src.cfg["enabled"] and not now:
            print("switched off in", CONFIG)
            return 0
        if not now and not due(src.cfg, changed_at, state.get("sent_at", 0), time.time()):
            print("the rules changed less than %s hours ago: waiting for the last change" % src.cfg["quiet_hours"])
            return 0
    bad, repos = 0, state.setdefault("repos", {})
    for entry in src.cfg["repos"]:
        if part.lower() not in entry["repo"].lower():
            continue
        before = repos.get(entry["repo"], {})
        if not (dry or now or again) and before.get("done") == commit and time.time() - before.get("looked", 0) < src.cfg["max_wait_hours"] * 3600:
            continue                    # this version was handled there: one look a day is enough, not one clone an hour
        done = commit
        try:
            line = send(src, entry, hub, again, dry)
        except (Failed, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
            bad, line, done = bad + 1, "FAILED: %s" % e, ""
        print("%s: %s" % (entry["repo"], line), flush=True)
        if dry:
            continue
        repos[entry["repo"]] = {"done": done, "looked": time.time(), "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "from": src.sha[:8], "said": line}
    if not dry:
        if not bad and not part:
            state["sent_at"] = time.time()
        state_file.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
        if bad:
            write_next(root, src.cfg["retry_minutes"])
    return 1 if bad else 0


# ---- the short friend rules follow the full ones -------------------------------

def rules_digest(root=CODE):
    """One id for the rule texts the short friend file is a summary of."""
    h = hashlib.sha256()
    base = Path(root) / "docs" / "ai_rules"
    for p in sorted(list(base.glob("*.md")) + list((base / "packs").glob("*.md"))):
        h.update(p.name.encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("show", "run", "confirm"))
    ap.add_argument("--repo", default="", help="only repos with this in the name")
    ap.add_argument("--now", action="store_true", help="do not wait for a quiet stretch")
    ap.add_argument("--again", action="store_true", help="send again after a pull request was closed")
    a = ap.parse_args(argv)
    if a.cmd == "confirm":
        CHECKED.write_text(rules_digest() + "\n", encoding="utf-8", newline="\n")
        print("noted: tools/shared_rules/ was read again and fits the rules of today")
        return 0
    return run(CODE, GitHub(), a.repo, a.now or bool(a.repo), a.again, a.cmd == "show")


if __name__ == "__main__":
    sys.exit(main())
