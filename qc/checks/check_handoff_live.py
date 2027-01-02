"""Live handoff board and `handoff.py send` contract check (user 2026-12-10).

Verifies with temp git repos and fake run/Popen (no network, no real CLIs):
- repo list from config/board_repos.json + split_apps.json + install.json and board add/remove
- newest copy wins and a newer release cancels an older live lease
- two live owners on one task are flagged as CLASH
- auto-merge label on red CI is flagged as RULE
- a failed gh call prints the do-NOT-report warning
- a lease written only on another branch makes `handoff.py check` answer HANDS_OFF
- a task whose branch PR merged is not WORKING, running or STALE; a truly running task still is (user 2026-12-13)
- `handoff.py send --dry-run` skips a limited AI, prints chosen AI + argv, claims/starts nothing,
  and refuses when a live lease exists
"""
import contextlib
import datetime
import io
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "tools"
TITLE = "Live handoff board & send: repo list, lease truth, clash/CI flags, offline check, and send --dry-run"
SLOW = False

BASE = (
    "# t\n\nOwner: \nConversation: \nLease-until: \nStatus: doing\n"
    "Updated: %s\nBranch: main\nLast commit: aaaa1111\n\n## Goal\nDemo goal\n\n## Next\n1. change demo.py step by step, then run its own check\n"
)


def _git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout.strip()


def _call(handoff, *argv):
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            handoff.main(list(argv))
        return 0, out.getvalue()
    except SystemExit as e:
        return (e.code if isinstance(e.code, int) else 1), out.getvalue() + str(e.code)


def _board_json(t, HL, now):
    """board --json: a tick only comes from a merged PR, and leftover work stays visible."""
    def copy(branch, status="doing", next_="-", blocked="nothing", waiting=""):
        text = ("# Title of %s\n\nOwner: \nStatus: %s\nWaiting-for: %s\nUpdated: 2026-01-01 00:00 +0000\n"
                "Branch: %s\n\n## Next\n%s\n\n## Blocked\n- %s\n" % (branch, status, waiting, branch, next_, blocked))
        return [{"text": text, "source": "origin/main", "branch": "main"}]
    stamp = now.isoformat()
    data = {"now": now, "repos": ["o/r"], "root": ".", "fetch_error": "", "github_error": "", "unpushed": [],
            "copies": {"a": copy("br/a"), "b": copy("br/b", next_="1. try the real camera"),
                       "c": copy("br/c", blocked="the user's click"), "d": copy("br/d"),
                       "e": copy("br/e", status="done", blocked="none yet")},
            "github": {"o/r": {"open": {"nodes": [{"number": 9, "headRefName": "br/d", "headRefOid": "1", "title": "t",
                                                   "updatedAt": stamp, "labels": {"nodes": []}, "commits": {"nodes": []}}]},
                               "merged": {"nodes": [{"number": 5, "title": "merged five", "headRefName": "br/a",
                                                     "headRefOid": "2", "mergedAt": stamp},
                                                    {"number": 6, "title": "old", "headRefName": "br/b",
                                                     "headRefOid": "3", "mergedAt": stamp}]}}}}
    merges = data["github"]["o/r"]["merged"]["nodes"]
    for pr in merges:
        pr.update(baseRefName="main", isCrossRepository=False, mergeCommit={"oid": str(pr["number"])})
    blobs = {f"{i}:handoff/tasks/{name}.md": data["copies"][name][0]["text"] for i, name in ((5, "a"), (6, "b"))}
    changed = {"5": {"handoff/tasks/a.md"}, "6": {"handoff/tasks/b.md"}}
    with (patch.object(HL, "_blobs", return_value=blobs),
          patch.object(HL, "merged_task_paths", side_effect=lambda root, oid: changed[oid])):
        out = HL.board_json(data)
    states = {r["task"]: r["state"] for r in out["tasks"]}
    t.eq(states, {"a": "done", "b": "merged", "c": "waiting", "d": "review", "e": "idle"},
         "board --json states: only a merged PR ticks, not a task that says done")
    t.eq([r["pr"] for r in out["merged_prs"]], [5, 6], "board --json lists recently merged PRs")
    t.ok(json.loads(json.dumps(out))["tasks"][2]["waiting"] == "the user's click", "board --json says what a task waits for",
         str(out["tasks"][2]))
    with (patch.object(HL, "_blobs", return_value=blobs),
          patch.object(HL, "merged_task_paths", side_effect=lambda root, oid: changed[oid])):
        changed["5"].clear()
        t.eq(HL.board_json(data)["tasks"][0]["state"], "idle", "a reused branch cannot prove delivery with an inherited blob")
        t.ok(any("MERGE UNVERIFIED task a:" in p for p in HL.digest(data)["problems"]),
             "an inherited blob leaves the task flagged for reconciliation")
        changed["5"].add("handoff/tasks/a.md")
        blobs["5:handoff/tasks/a.md"] += "\n## Next\nA newer task with the same Updated stamp.\n"
        t.eq(HL.board_json(data)["tasks"][0]["state"], "idle", "board refuses delivery when the exact merge blob differs")
        t.ok(any("MERGE UNVERIFIED task a:" in p for p in HL.digest(data)["problems"]),
             "digest flags a task whose published copy differs from the merge blob")
    t.ok(HL.merge_proof(dict(merges[0], baseRefName="dev")) is None, "merge_proof rejects a non-main base branch")
    t.ok(HL.merge_proof(dict(merges[0], isCrossRepository=True)) is None, "merge_proof rejects a cross-repository PR")


def _required_checks(t, HL):
    head = "current"
    runs = [{"id": i, "name": name, "head_sha": head, "app": {"slug": "github-actions"},
             "status": "completed", "conclusion": "success"} for i, name in enumerate(HL.REQUIRED, 1)]
    pr = {"state": "open", "draft": True, "mergeable": True, "base": {"ref": "main"},
          "head": {"sha": head, "repo": {"full_name": "o/r"}}, "labels": [{"name": "auto-merge"}]}
    with patch.object(HL, "origin_slug", return_value="o/r"), patch.object(HL, "run") as run:
        def ready(pages, live=pr):
            run.side_effect = [(0, json.dumps(pages), ""), (0, json.dumps(live), "")]
            return HL.exact_head_ready(".", 7, head)

        t.ok(ready([{"check_runs": runs}]), "both required successful runs release the exact draft")
        t.ok(not ready([{"check_runs": runs + [dict(runs[0], id=9, status="queued")]}]), "an older pass cannot release a queued rerun")
        t.ok(not ready([{"check_runs": runs}], dict(pr, labels=[])), "a withdrawn label prevents readiness")
        t.ok(not ready([{"check_runs": runs}], dict(pr, head=dict(pr["head"], sha="new"))), "a changed head invalidates approval readiness")
        run.side_effect = [(0, "malformed", "")]
        t.ok(not HL.exact_head_ready(".", 7, head), "unreadable checks leave the PR in draft")


def _task_links(t, handoff, HL, now):
    """Links written by `link` come back out of board --json, so the board can draw them."""
    text = "# T\n\nOwner: codex:1\nUpdated: 2026-01-01 00:00 +0000\nBranch: main\n\n## Goal\nx\n"
    linked = handoff._link(text, "kid", part_of="big", after="first, second")
    linked = handoff._link(linked, "kid", part_of="bigger")          # a new parent replaces the old one
    old = "Part of `old`."
    kept = handoff._link(text + "\n## Done\n%s\n" % old, "kid", part_of="big", after="first")
    t.ok(old in kept, "link leaves the history outside Goal alone")
    t.eq(handoff.fields(handoff._link(kept, "kid", after="second")).get("After"), "first, second",
         "a new link is added to what the task already waits for")
    split = handoff._link(text.replace("x\n", "Part of `big`. Done when: green\n"), "kid", part_of="other")
    t.ok("Done when: green" in split and "`big`" not in split, "a part made by split moves parent and keeps its goal")
    with tempfile.TemporaryDirectory() as tmp, patch.object(handoff, "TASKS", Path(tmp)):
        (Path(tmp) / "a.md").write_text("# a\n\nOwner:\nAfter: kid\n", encoding="utf-8")
        with contextlib.suppress(SystemExit):
            handoff._link(text, "kid", after="a")
            t.ok(False, "link refuses a circle of waits")
    idle = {"now": now, "repos": [], "root": ".", "fetch_error": "", "github_error": "", "unpushed": [], "github": {},
            "copies": {"kid": [{"text": text, "source": "origin/main", "branch": "main"},
                               {"text": handoff._link(text, "kid", after="first"), "source": "b", "branch": "claude/kid"}]}}
    t.eq(HL.board_json(idle)["tasks"][0]["after"], ["first"], "a link committed on a branch shows before anybody claims")
    data = {"now": now, "repos": [], "root": ".", "fetch_error": "", "github_error": "", "unpushed": [],
            "copies": {"kid": [{"text": linked, "source": "origin/main", "branch": "main"}]}, "github": {}}
    row = HL.board_json(data)["tasks"][0]
    t.eq((row["part_of"], row["after"], row["owner"]), ("bigger", ["first", "second"], "gpt"),
         "board --json carries parent, waits-for and owner")


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff
    import handoff_lease as L
    import handoff_live as HL

    now = datetime.datetime.now().astimezone()
    _repo_list_and_edit(t, handoff, HL)
    _merged_pr_commit_accounting(t, HL)
    _board_json(t, HL, now)
    _required_checks(t, HL)
    _task_links(t, handoff, HL, now)
    _copies_clash_ci_and_gh_fail(t, L, HL, now)
    _merged_task_not_working(t, L, HL, now)
    _cloud_tracking(t, HL)
    _cloud_candidates(t, HL, L, now)
    _untrusted_truth(t, HL, now)
    _branch_lease_and_send(t, handoff, L, HL, now)


def _cloud_tracking(t, HL):
    items = [{"repo": "owner/one", "pr": 1}, {"repo": "owner/two", "pr": 1}]
    prs = {("owner/one", 1): {"state": "MERGED", "mergedAt": "2026-01-01T00:00:00Z", "headRefOid": "abc"},
           ("owner/two", 1): {"state": "CLOSED", "headRefOid": "def"}}
    rows = HL.cloud_rows(items, prs, "")
    t.ok("MERGED" in rows[0] and "CLOSED without merge" in rows[1], "cloud tracks exact repo plus number", str(rows))
    rows = HL.cloud_rows(items, prs, "offline")
    t.ok(all("UNKNOWN" in row for row in rows), "cloud lookup failure is unknown", str(rows))
    rows = HL.cloud_rows(items, {("owner/one", 1): {"state": "MERGED"}}, "")
    t.ok(all("UNKNOWN" in row for row in rows), "missing merge timestamp or PR is unknown", str(rows))
    open_pr = {"state": "OPEN", "isDraft": True, "mergeable": "CONFLICTING", "headRefOid": "abc",
               "commits": {"nodes": [{"commit": {"statusCheckRollup": {"contexts": {"nodes": [
                   {"name": "build", "conclusion": "FAILURE"}]}}}}]}}
    row = HL.cloud_rows(items[:1], {("owner/one", 1): open_pr}, "")[0]
    t.ok("CI RED" in row and "draft" in row and "conflict" in row, "cloud shows current PR CI and blockers", row)
    out = '{"data":{"p0":{"pullRequest":{"number":1,"state":"MERGED"}}}}'
    with patch.object(HL, "run", return_value=(0, out, "")):
        result, error = HL.cloud_github(Path('.'), items[:1])
        t.ok(not error and result[("owner/one", 1)]["state"] == "MERGED", "exact cloud PR lookup reads GraphQL result", str(result))
    with patch.object(HL, "run", return_value=(0, '{"errors":[{}],"data":{}}', "")):
        result, error = HL.cloud_github(Path('.'), items[:1])
        t.ok(bool(error) and not result, "partial GraphQL errors fail closed", str(result))


def _cloud_candidates(t, HL, L, now):
    def mk(name, status="doing", branch="-", owner="", lease="", waiting="", extra="", nxt="1. Add unit test"):
        txt = (
            f"# Title {name}\n\n"
            f"Owner: {owner}\nLease-until: {lease}\nStatus: {status}\n"
            f"Waiting-for: {waiting}\nUpdated: {L.stamp(now)}\nBranch: {branch}\n\n"
            f"## Goal\n{extra or 'Pure Python helper refactor'}\n\n"
            f"## Next\n{nxt}\n"
        )
        return [{"source": "main", "branch": "main", "sha": "abc", "text": txt, "when": now}]

    base = {
        "now": now, "repos": ["o/r"], "fetch_error": "", "github_error": "", "cloud_error": "",
        "github": {"o/r": {"open": {"nodes": [{"number": 9, "headRefName": "br/open", "headRefOid": "111", "title": "t", "updatedAt": "2026-12-14T00:00:00Z", "labels": {"nodes": []}, "commits": {"nodes": []}}]}, "merged": {"nodes": []}}},
        "unpushed": [], "refs": {}, "ais": [],
        "copies": {
            "pure-soft": mk("pure-soft", branch="br/soft"),
            "active-lease": mk("active-lease", owner="claude", lease=L.stamp(now + datetime.timedelta(minutes=30))),
            "has-open-pr": mk("has-open-pr", branch="br/open"),
            "touches-rules": mk("touches-rules", extra="Edit docs/ai_rules/start_here.md"),
            "needs-lab": mk("needs-lab", extra="Verify on real robot COM21 bench"),
            "is-blocked": mk("is-blocked", status="blocked"),
            "no-next": mk("no-next", nxt="-"),
        },
    }
    res = HL.cloud_candidates(base)
    t.eq([c["task"] for c in res["eligible"]], ["pure-soft"], "only safe unassigned pure-software task is eligible")
    t.ok("Add unit test" in res["eligible"][0]["brief"], "eligible candidate exposes actionable brief", str(res["eligible"]))
    blocked_names = {b.split(" | ", 1)[0] for b in res["blocked"]}
    for must_block in ("active-lease", "has-open-pr", "touches-rules", "needs-lab", "is-blocked"):
        t.ok(must_block in blocked_names, f"{must_block} is excluded from Cloud candidates", str(res["blocked"]))
    t.ok(any(u.startswith("no-next |") for u in res["unknown"]), "task without concrete Next is marked unknown", str(res["unknown"]))
    off = HL.cloud_candidates(dict(base, github_error="offline"))
    t.ok(not off["eligible"] and bool(off["unknown"]), "offline/stale board fails closed with zero eligible candidates", str(off))


def _untrusted_truth(t, HL, now):
    text = BASE % L_stamp(now)
    copy = {"text": text, "source": "main", "branch": "main"}
    with patch.object(HL, "fetch", return_value="offline"):
        try:
            HL.truth(Path('.'), 't', 'codex', now)
        except RuntimeError as exc:
            t.ok('fetch failed' in str(exc), 'fetch failure blocks task decisions', str(exc))
        else:
            t.ok(False, 'fetch failure blocks task decisions', 'no error')
    with patch.object(HL, 'fetch', return_value=''), \
         patch.object(HL, 'merged_prs', return_value=(set(), set(), 'offline')):
        try:
            HL.truth(Path('.'), 't', 'codex', now)
        except RuntimeError as exc:
            t.ok('GitHub not read' in str(exc), 'GitHub failure blocks task decisions', str(exc))
        else:
            t.ok(False, 'GitHub failure blocks task decisions', 'no error')
    with patch.object(HL, 'fetch', return_value=''), patch.object(HL, 'merged_prs', return_value=(set(), set(), '')), \
         patch.object(HL, 'refs', return_value=[]), \
         patch.object(HL, 'task_copies', return_value={'t': [copy, dict(copy, text=text.replace('Owner: ', 'Owner: other'))]}):
        try:
            HL.truth(Path('.'), 't', 'codex', now)
        except RuntimeError as exc:
            t.ok('ambiguous' in str(exc), 'conflicting latest copies block task decisions', str(exc))
        else:
            t.ok(False, 'conflicting latest copies block task decisions', 'no error')

    branch = "claude/reopened"
    reopened = dict(copy, text=text.replace("Branch: main", "Branch: " + branch), branch=branch)
    old_merge = (now - datetime.timedelta(days=1)).isoformat()
    cloud = {"o/main": {"merged": {"nodes": [{"number": 1, "headRefName": branch, "mergedAt": old_merge,
                                             "headRefOid": "head", "baseRefName": "main", "isCrossRepository": False,
                                             "mergeCommit": {"oid": "squash"}}]}}}
    with patch.object(HL, "fetch", return_value=""), patch.object(HL, "merged_prs", return_value=({branch}, set(), "")), \
         patch.object(HL, "origin_slug", return_value="o/main"), patch.object(HL, "github", return_value=(cloud, "")), \
         patch.object(HL, "refs", return_value=[]), patch.object(HL, "task_copies", return_value={"t": [reopened]}):
        t.eq(HL.truth(Path("."), "t", "codex", now), reopened["text"],
             "task updated after historical merge can be claimed and sent again")


def L_stamp(now):
    return now.strftime('%Y-%m-%d %H:%M %z')


def _merged_pr_commit_accounting(t, HL):
    with tempfile.TemporaryDirectory(prefix="qc_merged_heads_") as d:
        root = Path(d)
        _git(root, "init")
        _git(root, "config", "user.name", "QC")
        _git(root, "config", "user.email", "qc@example.invalid")
        (root / "sample.txt").write_text("base", encoding="utf-8")
        _git(root, "add", "sample.txt")
        _git(root, "commit", "-m", "base")
        base = _git(root, "rev-parse", "HEAD")
        _git(root, "update-ref", "refs/remotes/origin/main", base)
        (root / "sample.txt").write_text("merged work", encoding="utf-8")
        _git(root, "commit", "-am", "merged work")
        merged = _git(root, "rev-parse", "HEAD")
        t.eq(HL.unpublished_count(root, "HEAD", {merged}), 0, "merged PR history is not reported as unpublished")
        (root / "sample.txt").write_text("new work", encoding="utf-8")
        _git(root, "commit", "-am", "new work")
        t.eq(HL.unpublished_count(root, "HEAD", {merged}), 1, "new work after a merged PR remains visible")
        t.eq(HL.unpublished_count(root, "HEAD", {"f" * 40}), 2, "unknown PR head never hides local commits")


def _repo_list_and_edit(t, handoff, HL):
    tmp = Path(tempfile.mkdtemp(prefix="qc_hl_repos_"))
    old = (handoff.ROOT, handoff.TASKS)
    try:
        (tmp / "config").mkdir(parents=True)
        (tmp / "config" / "board_repos.json").write_text(
            json.dumps({"main": "o/main", "repos": ["o/extra1"], "skip": ["o/skipme"]}),
            encoding="utf-8",
        )
        (tmp / "config" / "split_apps.json").write_text(
            json.dumps({"owner": "o", "apps": {"a": {"repo": "app1"}, "b": {"repo": "skipme"}}}),
            encoding="utf-8",
        )
        (tmp / "config" / "install.json").write_text(
            json.dumps({"friendApps": [{"repo": "f/friend1"}, {"repo": "o/main"}]}),
            encoding="utf-8",
        )
        repos = HL.repo_list(tmp)
        t.eq(repos, ["o/main", "o/app1", "f/friend1", "o/extra1"], "repo_list merges configs, skips, deduplicates")

        handoff.ROOT, handoff.TASKS = tmp, tmp / "handoff" / "tasks"
        rc, out = _call(handoff, "board", "add", "https://github.com/o/added.git")
        t.ok(rc == 0 and "o/added" in HL.repo_list(tmp), "board add appends repo to config", out)
        rc, out = _call(handoff, "board", "remove", "o/added")
        t.ok(rc == 0 and "o/added" not in HL.repo_list(tmp), "board remove hides repo from config", out)
    finally:
        handoff.ROOT, handoff.TASKS = old
        shutil.rmtree(tmp, ignore_errors=True)


def _copies_clash_ci_and_gh_fail(t, L, HL, now):
    t1 = now - datetime.timedelta(minutes=30)
    t2 = now - datetime.timedelta(minutes=10)
    t3 = now - datetime.timedelta(minutes=5)
    old_live = L.claim(BASE % L.stamp(t1), "claude:A", t1, "s1", 90)
    newer_release = L.release(old_live, t2)
    t.eq(
        HL.newest([{"text": old_live, "source": "b1", "branch": "b1"},
                   {"text": newer_release, "source": "b2", "branch": "b2"}])["source"],
        "b2",
        "newest copy wins by Updated timestamp",
    )
    t.eq(
        HL.live_copies("t", [{"text": old_live, "source": "b1", "branch": "b1"},
                              {"text": newer_release, "source": "b2", "branch": "b2"}], now),
        {},
        "a newer release cancels an older live lease",
    )

    live_a = L.claim(BASE % L.stamp(t2), "claude:A", t2, "s1", 90)
    live_b = L.claim(BASE % L.stamp(t3), "codex:B", t3, "s2", 90)
    data = {
        "now": now,
        "repos": ["o/main"],
        "fetch_error": "",
        "github_error": "",
        "github": {
            "o/main": {
                "defaultBranchRef": {"name": "main", "target": {"oid": "11112222", "committedDate": now.isoformat(), "messageHeadline": "init"}},
                "open": {"nodes": [{
                    "number": 7,
                    "title": "broken PR",
                    "headRefName": "feat/x",
                    "headRefOid": "33334444",
                    "isDraft": False,
                    "mergeable": "MERGEABLE",
                    "updatedAt": now.isoformat(),
                    "labels": {"nodes": [{"name": "auto-merge"}]},
                    "commits": {"nodes": [{"commit": {"statusCheckRollup": {"contexts": {"nodes": [
                        {"name": "full-qc", "conclusion": "FAILURE"}
                    ]}}}}]},
                }]},
                "refs": {"nodes": []},
            }
        },
        "copies": {"t": [{"text": live_a, "source": "b1", "branch": "b1"}, {"text": live_b, "source": "b2", "branch": "b2"}]},
        "unpushed": [],
        "ais": ["claude | free", "codex | unknown"],
    }
    text = HL.render(data)
    t.ok("CLASH task t: live leases by claude:A and codex:B" in text, "two live owners are flagged as CLASH", text)
    t.ok("RULE main PR 7: label auto-merge on red CI (full-qc)" in text, "auto-merge on red CI is flagged", text)
    t.ok(text.rstrip().endswith("codex | unknown"), "board ends with AI status lines", text)

    # Failed gh call prints do-NOT-report warning
    tmp = Path(tempfile.mkdtemp(prefix="qc_hl_gh_"))
    old_run = HL.run
    try:
        (tmp / "config").mkdir(parents=True)
        (tmp / "config" / "board_repos.json").write_text(json.dumps({"main": "o/main"}), encoding="utf-8")
        HL.run = lambda cmd, cwd, stdin=None: (1, "", "gh auth failed") if cmd[0] == "gh" else (0, "", "")
        rendered = HL.render(HL.collect(tmp, now))
        t.ok("WARNING GitHub not read" in rendered and "do NOT report any PR or CI status" in rendered,
             "failed gh call prints do-NOT-report warning", rendered)
    finally:
        HL.run = old_run
        shutil.rmtree(tmp, ignore_errors=True)


def _merged_task_not_working(t, L, HL, now):
    """grill-one-round-1212 after PR #477: the copy on main kept a live lease after its PR merged (user 2026-12-13)."""
    def task(branch, updated, agent):
        text = (BASE % L.stamp(updated)).replace("Branch: main", "Branch: " + branch)
        return L.claim(text, agent, updated, "c1", 90)

    def board(copies, merged, open_heads=(), at=now):
        info = {"defaultBranchRef": {"name": "main", "target": {}}, "refs": {"nodes": []},
                "merged": {"nodes": [{"number": i, "headRefName": b, "headRefOid": "m" * 8, "mergedAt": w,
                                      "baseRefName": "main", "isCrossRepository": False, "mergeCommit": {"oid": "squash"}}
                                     for i, (b, w) in enumerate(merged, 1)]},
                "open": {"nodes": [{"number": 9, "title": "again", "headRefName": h, "headRefOid": "o" * 8, "isDraft": False,
                                    "mergeable": "MERGEABLE", "updatedAt": at.isoformat(), "labels": {"nodes": []},
                                    "commits": {"nodes": [{}]}} for h in open_heads]}}
        return {"now": at, "repos": ["o/main"], "fetch_error": "", "github_error": "", "github": {"o/main": info},
                "copies": copies, "unpushed": [], "ais": []}

    started = now - datetime.timedelta(minutes=20)
    merged_at = (now - datetime.timedelta(minutes=5)).astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    done = task("codex/done", started, "codex:A")
    live = task("claude/live", started, "claude:B")
    copies = {"done": [{"text": done, "source": "main", "branch": ""}],
              "live": [{"text": live, "source": "claude/live", "branch": "claude/live"}]}
    d = HL.digest(board(copies, [("codex/done", merged_at)]))
    t.eq(d["running"], ["live (claude)"], "merged-PR task is not running; the truly running task still is")
    t.ok(all(not r.startswith("done ") for r in d["working"]), "merged-PR task is not in WORKING NOW", str(d["working"]))
    t.ok(any(r.startswith("live ") for r in d["working"]), "truly running task stays in WORKING NOW", str(d["working"]))
    t.ok(any(r.startswith("done | PR of branch codex/done merged") for r in d["merged"]), "merged-PR task is listed as merged",
         str(d["merged"]))
    text = HL.render(board(copies, [("codex/done", merged_at)]), show_all=True)
    t.ok("== MERGED: 1 tasks" in text and "done | PR of branch codex/done merged" in text, "board --all names the merged task", text)
    short = HL.render(board(copies, [("codex/done", merged_at)]))
    t.ok("MERGED task file still open" not in short and "== MERGED: 1 tasks" in short,
         "short board counts merged leftovers once, not one problem line each", short)
    t.ok("MERGED task file still open, task done" in text, "board --all still lists each merged leftover", text)
    t.ok("running 1: live (claude)" in HL.brief(board(copies, [("codex/done", merged_at)])), "brief counts only the running task")

    passed = (now - datetime.timedelta(hours=1)).astimezone().strftime("%Y-%m-%d %H:%M %z")
    slow = live.replace("Branch: claude/live", "Branch: claude/live\nETA: %s\nLate: an older reason" % passed)
    d = HL.digest(board(dict(copies, slow=[{"text": slow, "source": "claude/live", "branch": "claude/live"}]), []))
    t.ok(d["working"][0].startswith("slow ") and " LATE | why: an older reason" in d["working"][0], "board: late work first, with why", str(d["working"]))
    t.ok(any(p.startswith("LATE task slow") for p in d["problems"]), "board: an old reason does not hide a time that passed again", str(d["problems"]))

    with tempfile.TemporaryDirectory(prefix="qc_late_line_") as tmp:      # an answer about an older time is not this miss
        saved = Path(tmp) / ".local" / "ai_watch" / "challenges" / "slow.json"
        saved.parent.mkdir(parents=True)
        for eta, want in (("2026-01-01 10:00", False), (passed, True)):
            saved.write_text(json.dumps({"answer": {"eta": eta, "agent": "codex", "text": "too slow", "at": passed}}), encoding="utf-8")
            data = board(dict(copies, slow=[{"text": slow, "source": "claude/live", "branch": "claude/live"}]), [])
            line = next(p for p in HL.digest(dict(data, root=tmp))["problems"] if p.startswith("LATE task slow"))
            t.ok(("challenged it" in line) == want, "board LATE line with an answer about %s" % eta, line)
        ahead = (now + datetime.timedelta(hours=1)).astimezone().strftime("%Y-%m-%d %H:%M %z")
        moved = slow.replace("ETA: " + passed, "ETA: " + ahead).replace("Late: an older reason", "Late: missed %s: a slow test" % passed)
        data = board(dict(copies, slow=[{"text": moved, "source": "claude/live", "branch": "claude/live"}]), [])
        row = next(r for r in HL.digest(dict(data, root=tmp))["working"] if r.startswith("slow "))
        t.ok("codex challenged it: handoff.py check slow --agent" in row, "board still shows the answer after a new time", row)

    later = now + datetime.timedelta(hours=3)      # lease ended long ago: a merged task is not a STALE lease alarm
    d = HL.digest(board(copies, [("codex/done", merged_at)], at=later))
    t.ok(not any("STALE lease, task done" in p for p in d["problems"]), "merged-PR task is not flagged STALE after its lease ends", str(d["problems"]))
    t.ok(any("MERGED task file still open, task done" in p for p in d["problems"]), "merged leftover is a board problem", str(d["problems"]))
    old = HL.digest(board(copies, [("codex/done", merged_at)], at=now + datetime.timedelta(days=4)))
    t.ok(any("STALE lease, task live" in p and "expired over 3 days" in p for p in old["problems"]),
         "old expired lease remains a board problem", str(old["problems"]))
    t.ok(any("STALE lease, task live" in p for p in d["problems"]), "an unmerged lapsed task is still flagged STALE", str(d["problems"]))

    # Same branch name reused after the merge: a copy written later, or a new open PR, is live work again.
    reused = task("codex/done", now - datetime.timedelta(minutes=2), "codex:A")
    d = HL.digest(board({"done": [{"text": reused, "source": "codex/done", "branch": "codex/done"}]}, [("codex/done", merged_at)]))
    t.eq(d["running"], ["done (gpt)"], "work written after the merge on a reused branch name is still running")
    t.ok(not any("MERGED task file still open" in p or "STALE lease" in p for p in d["problems"]),
         "renewed or reopened work does not raise a false leftover alarm", str(d["problems"]))
    d = HL.digest(board(copies, [("codex/done", merged_at)], open_heads=["codex/done"]))
    t.ok("done (gpt)" in d["running"], "a merged branch with a new open PR is still running", str(d["running"]))


def _branch_lease_and_send(t, handoff, L, HL, now):
    tmp = Path(tempfile.mkdtemp(prefix="qc_hl_git_"))
    origin = tmp / "origin.git"
    repo = tmp / "repo"
    old = (handoff.ROOT, handoff.TASKS)
    old_run = HL.run
    try:
        subprocess.run(["git", "init", "--bare", str(origin)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        subprocess.run(["git", "clone", str(origin), str(repo)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _git(repo, "config", "user.email", "qc@example.com")
        _git(repo, "config", "user.name", "QC")
        _git(repo, "checkout", "-b", "main")
        (repo / "handoff" / "tasks").mkdir(parents=True)
        (repo / "config").mkdir(parents=True)
        (repo / "config" / "board_repos.json").write_text(json.dumps({"main": "o/main"}), encoding="utf-8")
        shutil.copyfile(F.CODE / "config" / "ai_agents.json", repo / "config" / "ai_agents.json")

        free_text = BASE % L.stamp(now - datetime.timedelta(minutes=20))
        tfile = repo / "handoff" / "tasks" / "t.md"
        tfile.write_bytes(free_text.encode("utf-8"))
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "init main")
        _git(repo, "push", "-u", "origin", "main")

        # Write a live lease only on another branch
        _git(repo, "checkout", "-b", "other-branch")
        claimed = L.claim(free_text, "claude:A", now, "claude s1", 60)
        tfile.write_bytes(claimed.encode("utf-8"))
        _git(repo, "add", "handoff/tasks/t.md")
        _git(repo, "commit", "-m", "claim on other branch")
        _git(repo, "checkout", "main")

        handoff.ROOT, handoff.TASKS = repo, repo / "handoff" / "tasks"
        rc, out = _call(handoff, "check", "t", "--agent", "codex:B")
        t.ok(rc == 3 and "HANDS_OFF" in out and "claude:A" in out,
             "lease written only on another branch makes check answer HANDS_OFF", out)

        # send refuses when a live lease exists
        rc, out = _call(handoff, "send", "t", "--dry-run")
        t.ok(rc != 0 and "HANDS_OFF" in out, "send refuses when live check says another AI holds a lease", out)

        # Remove the other branch so task is free, mark codex (first for hard work) limited in watcher state, test send --dry-run
        _git(repo, "branch", "-D", "other-branch")
        _git(repo, "checkout", "-b", "claude/t")         # the branch that holds the work: nothing is started on main
        tfile.write_text(L.set_field(tfile.read_text(encoding="utf-8"), "Branch", "claude/t"), encoding="utf-8")
        state_dir = repo / "_out" / "ai_watch"
        state_dir.mkdir(parents=True)
        until = (now + datetime.timedelta(hours=1)).astimezone(datetime.timezone.utc).isoformat()
        (state_dir / "state.json").write_text(json.dumps({
            "availability": {
                "codex": {"status": "unavailable", "unavailable_until": until, "reason": "usage limit"},
                "gemini": {"status": "available", "unavailable_until": None, "reason": "ok"},
            },
            "limited": {"codex": until},
        }), encoding="utf-8")

        popen_calls = []

        def fake_popen(argv, **kwargs):
            popen_calls.append(argv)
            raise AssertionError("Popen must not be called on --dry-run")

        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            handoff.send_cmd(["t", "--tier", "hard", "--dry-run"], popen_fn=fake_popen, quota_reader=False)
        send_out = out_buf.getvalue()
        t.ok("skipped codex" in send_out and "chosen gemini (tier hard)" in send_out and "argv:" in send_out,
             "send --dry-run skips limited AI and prints chosen AI + argv", send_out)
        t.eq(popen_calls, [], "send --dry-run starts nothing")
        t.eq(L.Task("t", tfile.read_text(encoding="utf-8")).owner, "", "send --dry-run claims nothing")
        planned = tfile.read_text(encoding="utf-8")
        tfile.write_text(planned.split("\n## ", 1)[0] + "\n", encoding="utf-8")
        try:
            handoff.send_cmd(["t", "--tier", "hard", "--dry-run"], popen_fn=fake_popen, quota_reader=False)
            said = "accepted"
        except SystemExit as e:
            said = str(e)
        t.contains(said, "refused: t has no", "send refuses a task without a plan (tools/plan_gate.py)")
        tfile.write_text(planned, encoding="utf-8")

        # Verify the saved watcher state without contacting GitHub or quota providers.
        HL.run = lambda cmd, cwd, stdin=None: (1, "", "offline") if cmd[0] == "gh" else old_run(cmd, cwd, stdin=stdin)
        with patch.object(HL, "QuotaReader", return_value=None):
            rc, board_out = _call(handoff, "board")
            rc_json, json_out = _call(handoff, "board", "--json")
        t.ok(rc == 0 and "codex | limited until" in board_out and "gemini | free" in board_out and "claude | unknown" in board_out,
             "board ends with AI status lines from saved watcher state", board_out[-300:])
        t.ok(rc_json == 0 and "tasks" in json.loads(json_out),
             "board --json prints the board as JSON", json_out[:200])
    finally:
        HL.run = old_run
        handoff.ROOT, handoff.TASKS = old
        shutil.rmtree(tmp, ignore_errors=True)
