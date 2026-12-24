"""tools/share_rules.py: the newest rules and skills reach every other repo, and a repo's own words are never lost.

Runs on throwaway git repos in a temp folder. No network and no GitHub: a stand-in takes the pull request calls.
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import share_rules as S  # noqa: E402
import split_app  # noqa: E402

AREA = "tools"
TITLE = "changed rules and skills reach every other repo, and a repo keeps its own words"

CFG = {"enabled": True, "every_minutes": 60, "retry_minutes": 30, "quiet_hours": 2, "max_wait_hours": 24,
       "branch": "mice-sync/rules", "label": "auto-merge", "skills": ["one"], "earlier": [S.blob_id(b"sent by hand\n")],
       "kinds": {"friend": {"files": {"MICE_AI_RULES.md": "tools/shared_rules/friend_rules.md"}, "if_missing": {"AGENTS.md": "tools/shared_rules/a.md"}},
                 "split": {"files": {"AI_RULES.md": "AI_RULES.md", "qc/run_qc.py": "tools/split_template/run_qc.py"}}},
       "repos": [{"repo": "x/friend", "kind": "friend"}, {"repo": "x/split", "kind": "split", "app": "demo"}]}


class FakeHub:
    """Remembers pull requests instead of calling GitHub."""

    def __init__(self, box):
        self.box, self.prs, self.calls = box, {}, []

    def author(self):
        return "qc", "qc@users.noreply.github.com"

    def url(self, repo):
        return (self.box / (repo.split("/")[1] + ".git")).as_uri()

    def last(self, repo, branch):
        return self.prs.get(repo)

    def open(self, repo, branch, title, text, label):
        self.prs[repo] = {"number": 1, "state": "OPEN", "url": "pr/" + repo, "headRefOid": ""}
        self.calls.append(("open", repo, text))
        return "pr/" + repo, ""

    def renew(self, repo, url, text):
        self.calls.append(("renew", repo, text))


def g(where, *args, data=None):
    r = subprocess.run(["git", "-C", str(where), "-c", "user.name=qc", "-c", "user.email=qc@example.com", "-c", "core.autocrlf=false", *args],
                       input=data, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise RuntimeError("git %s: %s" % (args[0], r.stderr.decode("utf-8", "replace")))
    return r.stdout.decode("utf-8")


def put(root, files):
    for path, text in files.items():
        p = root / path
        if text is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode("utf-8"))
    g(root, "add", "-A")
    g(root, "commit", "-qm", "x")


def make_target(box, name, files):
    work = box / name
    work.mkdir()
    g(work, "init", "-q", "-b", "main")
    put(work, files)
    g(box, "clone", "-q", "--bare", str(work), str(box / (name + ".git")))
    g(box / (name + ".git"), "config", "uploadpack.allowFilter", "true")
    g(box / (name + ".git"), "config", "uploadpack.allowAnySHA1InWant", "true")
    g(work, "remote", "add", "origin", str(box / (name + ".git")))
    return work


def merge(box, hub, name):
    """What GitHub does when the pull request goes in."""
    bare = box / (name + ".git")
    g(bare, "update-ref", "refs/heads/main", "refs/heads/mice-sync/rules")
    head = g(bare, "rev-parse", "refs/heads/mice-sync/rules").strip()
    hub.prs["x/" + name] = {"number": 1, "state": "MERGED", "url": "pr/x/" + name, "headRefOid": head}
    g(box / name, "pull", "-q", "--ff-only", "origin", "main")


def plan_table(t):
    known = {"old"}
    for label, have, want, once, record, expect in (
            ("a missing file is added", {}, {"a": "new"}, (), {}, ("add", ["a"])),
            ("a file we sent and nobody edited is updated", {"a": "v1"}, {"a": "new"}, (), {"a": "v1"}, ("change", ["a"])),
            ("a copy made by hand from an older version is updated", {"a": "old"}, {"a": "new"}, (), {}, ("change", ["a"])),
            ("a file edited there is kept and named", {"a": "mine"}, {"a": "new"}, (), {"a": "v1"}, ("kept", ["a"])),
            ("a file that repo deleted stays deleted", {}, {"a": "new"}, (), {"a": "v1"}, ("kept", ["a"])),
            ("the same name in other letter case counts as there", {"agents.md": "mine"}, {"AGENTS.md": "new"}, ("AGENTS.md",), {}, ("kept", ["AGENTS.md"])),
            ("a file we no longer send is removed when nobody edited it", {"a": "v1"}, {}, (), {"a": "v1"}, ("delete", ["a"])),
            ("a file we no longer send but edited there stays", {"a": "mine"}, {}, (), {"a": "v1"}, ("delete", [])),
            ("an entry file is never replaced, even when it equals an older version of ours", {"AGENTS.md": "old"}, {"AGENTS.md": "new"},
             ("AGENTS.md",), {}, ("change", [])),
            ("the current version needs nothing", {"a": "new"}, {"a": "new"}, (), {}, ("change", []))):
        got = S.plan(have, want, set(once), record, known)
        t.eq(got[expect[0]], expect[1], label)
        t.ok(sum(len(v) for v in got.values()) == len(expect[1]), label + ": and nothing else", str(got))
    got = S.plan({"AGENTS.md": "mine"}, {"AGENTS.md": "new"}, {"AGENTS.md"}, {}, known)
    t.ok(not any(got.values()), "a repo's own entry file is left alone without a word", str(got))


def rounds(t, box):
    mice = box / "mice"
    mice.mkdir()
    g(mice, "init", "-q", "-b", "main")
    source = {S.CONFIG: "// note\n" + json.dumps(CFG), "config/split_apps.json": json.dumps(
                  {"core": {"repo": "mice-core"}, "apps": {"demo": {"split_on": "2026-12-11"}}}),
              "AI_RULES.md": "shared rules 1\n", "CLAUDE.md": "claude 1\n", "AGENTS.md": "agents 1\n", "GEMINI.md": "gemini 1\r\n",
              ".agents/skills/one/SKILL.md": "skill 1\n", ".agents/skills/two/SKILL.md": "not sent\n",
              "tools/shared_rules/friend_rules.md": "friend rules 1\n", "tools/shared_rules/a.md": "read the rules\n",
              "tools/shared_rules/skills_readme.md": "list\n",
              "tools/split_template/RULES.md": "# {name} {id} {core_repo} {date}\n", "tools/split_template/run_qc.py": "qc 1\n"}
    put(mice, source)
    friend = make_target(box, "friend", {"app.py": "app\n", "MICE_AI_RULES.md": "sent by hand\n", "AGENTS.md": "their own words\n"})
    split = make_target(box, "split", {"mice-app.json": '{"name": "Demo"}', "CLAUDE.md": "their edit\n"})
    hub = FakeHub(box)

    def go(name, **kw):
        entry = next(e for e in CFG["repos"] if e["repo"] == "x/" + name)
        return S.send(S.Source(mice, "HEAD"), entry, hub, **kw)

    t.contains(go("friend", dry=True), "would send 2 new, 1 updated, 0 removed", "show says what would go and sends nothing")
    t.eq(hub.calls, [], "show opens no pull request")
    t.contains(go("friend"), "opened pr/x/friend", "the first run opens a pull request")
    t.contains(go("friend"), "waiting for pr/x/friend", "the next hour does not push the same thing again")
    put(mice, {".agents/skills/one/SKILL.md": "skill 2\n"})
    t.contains(go("friend"), "renewed pr/x/friend", "a newer rule goes into the pull request that is still open")
    merge(box, hub, "friend")
    here = lambda p: (friend / p).read_bytes().decode()  # noqa: E731
    t.eq((here("MICE_AI_RULES.md"), here(".agents/skills/one/SKILL.md"), here("app.py"), here("AGENTS.md")),
         ("friend rules 1\n", "skill 2\n", "app\n", "their own words\n"), "rules and skills are new, the app and its own words are untouched")
    t.ok(not (friend / ".agents/skills/two").exists(), "a skill that is not on the list is not sent")
    t.contains(go("friend"), "up to date", "after the merge there is nothing to send")

    put(friend, {".agents/skills/one/SKILL.md": "their better skill\n"})
    g(friend, "push", "-q", "origin", "main")
    put(mice, {".agents/skills/one/SKILL.md": "skill 3\n"})
    t.contains(go("friend"), "up to date. Kept as edited there: .agents/skills/one/SKILL.md", "a file edited there is never overwritten")

    put(mice, {"tools/shared_rules/friend_rules.md": "friend rules 2\n"})
    go("friend")
    t.contains(hub.calls[-1][2], "Left as it is, because it was changed in this repo: `.agents/skills/one`", "the pull request names what it left alone")
    g(friend, "fetch", "-q", "origin", "mice-sync/rules")
    g(friend, "checkout", "-q", "-B", "theirs", "FETCH_HEAD")
    put(friend, {"note.txt": "a person was here\n"})
    g(friend, "push", "-q", "origin", "theirs:mice-sync/rules")
    put(mice, {"tools/shared_rules/friend_rules.md": "friend rules 3\n"})
    t.contains(go("friend"), "left alone: somebody added a commit", "a commit a person added to our branch is not pushed away")
    theirs = g(friend, "rev-parse", "theirs").strip()
    was = hub.prs.pop("x/friend")
    t.contains(go("friend", again=True), "left alone: somebody added a commit to mice-sync/rules", "the same without any pull request")
    hub.prs["x/friend"] = dict(was, state="CLOSED")
    t.contains(go("friend", again=True), "left alone", "and after the pull request was closed, even when asked to send again")
    t.eq(g(box / "friend.git", "rev-parse", "refs/heads/mice-sync/rules").strip(), theirs, "their commit is still the tip of the branch")
    g(friend, "push", "-q", "-f", "origin", "%s~1:refs/heads/mice-sync/rules" % theirs)
    t.contains(go("friend"), "stopped: pr/x/friend was closed", "a closed pull request is not opened again by itself")
    t.contains(go("friend", again=True), "opened", "it is sent again when asked")

    t.contains(go("split"), "Kept as edited there: CLAUDE.md", "a split app keeps a rule file edited there")
    merge(box, hub, "split")
    agents = (split / "AGENTS.md").read_bytes().decode()
    t.ok("# Demo demo mice-core 2026-12-11" in agents and agents.endswith("agents 1\n") and "MICE AGENTS.md" in agents,
         "a split app gets its own head and the full shared rules, with the day it was split", agents[:200])
    t.eq((split / "qc/run_qc.py").read_bytes(), b"qc 1\n", "a split app gets the QC script that skips the skills")
    t.eq(set(json.loads((split / S.RECORD).read_text(encoding="utf-8"))["files"]),
         {"AGENTS.md", "GEMINI.md", "AI_RULES.md", "qc/run_qc.py", ".agents/skills/one/SKILL.md", S.README}, "the record lists what we sent, not the kept file")
    t.eq(json.loads((split / S.RECORD).read_text(encoding="utf-8"))["kept"], ["CLAUDE.md"], "and names the kept file apart, for tools/publish_split.py")
    t.ok(b"\r" not in (split / "GEMINI.md").read_bytes(), "a rule file stored with Windows line ends arrives with plain ones", "")
    t.contains(go("split"), "up to date", "a second run changes nothing")

    put(mice, {".agents/skills/one/old.md": "a page we stop sending\n"})
    go("split")
    merge(box, hub, "split")
    t.ok((split / ".agents/skills/one/old.md").exists(), "a new page of a skill arrives", "")
    put(mice, {".agents/skills/one/old.md": None})
    t.contains(go("split"), "0 new, 0 updated, 1 removed", "a page we no longer send is taken away again")
    merge(box, hub, "split")
    t.ok(not (split / ".agents/skills/one/old.md").exists() and (split / "AGENTS.md").exists(), "only that page is gone after the merge", "")


def hourly(t, box):
    """The run the watchdog starts: when it waits, what it skips, what it tries again."""
    mice, hub, sent, fail = box / "mice", FakeHub(box), [], set()
    g(mice, "remote", "add", "origin", str(mice))
    (mice / ".git" / "info" / "exclude").write_text(".local/\n", encoding="utf-8")

    def send(src, entry, hub, again=False, dry=False):
        sent.append(entry["repo"])
        if entry["repo"] in fail:
            raise S.Failed("no network")
        return "up to date."

    def tick(**kw):
        sent.clear()
        code = S.run(mice, hub, **kw)
        return code, list(sent)

    def minutes():
        when = S.dt.datetime.fromisoformat((mice / S.NEXT).read_text(encoding="utf-8"))
        return round((when - S.dt.datetime.now().astimezone()).total_seconds() / 60)

    both, real, state = ["x/friend", "x/split"], S.send, mice / ".local" / "share_rules.json"
    S.send = send
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            state.parent.mkdir(exist_ok=True)
            state.write_text(json.dumps({"sent_at": time.time()}), encoding="utf-8")
            t.eq(tick(), (0, []), "a change of a minute ago waits for the last change")
            t.eq((tick(dry=True)[1], "repos" in json.loads(state.read_text(encoding="utf-8"))), (both, False), "show looks at all and notes nothing")
            state.unlink()
            fail.add("x/split")
            t.eq((tick(), minutes()), ((1, both), 30), "one repo that fails does not stop the others, and the next try is sooner")
            t.ok("sent_at" not in json.loads(state.read_text(encoding="utf-8")), "a round with a failure does not count as sent", "")
            fail.clear()
            t.eq((tick(), minutes()), ((0, ["x/split"]), 60), "the next round looks only at the repo that failed")
            state.write_text(json.dumps(dict(json.loads(state.read_text(encoding="utf-8")), sent_at=0)), encoding="utf-8")
            t.eq(tick(), (0, []), "nothing new: no repo is copied again every hour")
            t.eq(tick(now=True), (0, both), "asked by hand, it looks at every repo")
            old = json.loads(state.read_text(encoding="utf-8"))
            old["sent_at"] = old["repos"]["x/friend"]["looked"] = 0
            state.write_text(json.dumps(old), encoding="utf-8")
            t.eq(tick(), (0, ["x/friend"]), "once a day it looks again anyway")
            put(mice, {S.CONFIG: json.dumps(dict(CFG, quiet_hours=0))})
            t.eq(tick(), (0, both), "a change to the list of repos is a change too")
            put(mice, {S.CONFIG: json.dumps(dict(CFG, enabled=False))})
            t.eq(tick(), (0, []), "switched off in the config, it sends nothing")
            t.ok(not (mice / ".local" / "share_rules.lock").exists(), "the lock is gone after each run", "")
    finally:
        S.send = real


def real_files(t):
    cfg = json.loads("\n".join(l for l in (F.CODE / S.CONFIG).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("//")))
    apps = split_app.load_json(F.CODE / "config" / "split_apps.json")["apps"]
    missing = [s for s in cfg["skills"] if not (F.CODE / ".agents/skills" / s).exists()]
    missing += [v for k in cfg["kinds"].values() for v in list(k["files"].values()) + list(k.get("if_missing", {}).values()) if not (F.CODE / v).is_file()]
    t.eq(missing, [], "every skill and file on the list exists")
    for e in cfg["repos"]:
        if e["kind"] == "split":
            t.ok(re.fullmatch(r"\d{4}-\d\d-\d\d", apps[e["app"]].get("split_on", "")), e["app"] + " has the day it was split", str(apps[e["app"]])[:80])
    readme = (F.CODE / "tools/shared_rules/skills_readme.md").read_text(encoding="utf-8")
    t.eq([s for s in cfg["skills"] if "LICENSE" not in s and s not in readme], [], "the skill list a repo gets names every skill")
    t.eq(S.CHECKED.read_text(encoding="utf-8").strip(), S.rules_digest(),
         "the short rules for friend repos were read again after docs/ai_rules changed (then: python tools/share_rules.py confirm)")
    qc = (F.CODE / "tools/split_template/run_qc.py").read_text(encoding="utf-8")
    t.ok('".agents/skills/"' in qc, "a split app's QC does not read the copied skills as app code", "")


def run(t):
    plan_table(t)
    cfg = {"quiet_hours": 2, "max_wait_hours": 24}
    now = 1_000_000
    t.eq([S.due(cfg, now - h * 3600, now - s * 3600, now) for h, s in ((1, 3), (3, 3), (1, 25))], [False, True, True],
         "a busy day goes out as one pull request, but never later than a day")
    with tempfile.TemporaryDirectory(prefix="qc_share_", ignore_cleanup_errors=True) as d:
        root = Path(d)
        rounds(t, root)
        hourly(t, root)
        lock = S.take_lock(root)
        t.ok(lock and S.take_lock(root) is None, "two runs never work at the same time", "")
    real_files(t)
