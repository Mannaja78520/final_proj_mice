"""Auto-merge merges only what its rules allow: the workflow's own script is run against a fake GitHub.

Asked 2026-12-14 (test-gap survey, item 1): auto-merge.yml squash-merges into main by itself, and
check_auto_merge_sweep only reads the workflow's text. Nothing ran the rules: who may add the label,
draft, fork, base branch, both required checks green on the latest commit, the head sha pinned, no
comment spam from the sweep. This check cuts the `script: |` block out of
.github/workflows/auto-merge.yml as it is (no copy of the logic lives here), runs it in node with a
fake `github`, `context` and `core`, and asserts which PRs it merges, comments on and deletes.
"""
import json
import re
import shutil
import subprocess

import qc as F

AREA = "tools"
TITLE = "auto-merge merges only a labelled, green, non-draft PR from this repo, labelled by an allowed user"

OWNER, REPO = "Mannaja78520", "final_proj_mice"
FULL = OWNER + "/" + REPO

# Runs the workflow script once per scenario. The fake GitHub answers from the scenario's data
# and records every write (merge, comment, branch delete).
RUNNER = r"""
const SCRIPT = process.argv[1];
const scenarios = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
(async () => {
  const out = {};
  for (const [name, s] of Object.entries(scenarios)) {
    const rec = {merged: [], comments: [], updated: [], removed: [], deleted: [], info: [], warning: [], error: null};
    Date.now = () => 1800000000000;
    rec.getCount = 0;
    let checked = false;
    const byNum = n => s.prs.find(p => p.number === n);
    const github = {
      paginate: async (fn, params) => fn.__list(params),
      rest: {
        pulls: {
          list: {__list: async () => s.prs.filter(p => p.state === 'open')},
          get: async ({pull_number}) => {
            const p = byNum(pull_number);
            if (s.changedPr && rec.getCount++) return {data: {...p, ...s.changedPr}};
            return {data: p};
          },
          merge: async (args) => {
            if (s.mergeError) throw new Error(s.mergeError);
            rec.merged.push(args);
            return {data: {merged: true}};
          },
        },
        issues: {
          listEvents: {__list: async ({issue_number}) =>
            (checked && s.lateEvents ? s.lateEvents : s.events || {})[issue_number] || []},
          listComments: {__list: async ({issue_number}) =>
            (checked && s.lateComments ? s.lateComments : s.comments || {})[issue_number] || []},
          createComment: async (args) => { rec.comments.push(args); return {data: {}}; },
          updateComment: async (args) => { rec.updated.push(args); return {data: {}}; },
          removeLabel: async (args) => { rec.removed.push(args); return {data: {}}; },
        },
        checks: {
          listForRef: {__list: async ({ref}) => {
            checked = true;
            return (s.runs || {})[ref] || [];
          }},
        },
        git: {
          deleteRef: async (args) => { rec.deleted.push(args.ref); return {data: {}}; },
        },
      },
    };
    const context = {repo: {owner: s.owner, repo: s.repo}, eventName: s.eventName, payload: s.payload || {}};
    const core = {info: m => rec.info.push(String(m)), warning: m => rec.warning.push(String(m))};
    try {
      await new AsyncFunction('github', 'context', 'core', SCRIPT)(github, context, core);
    } catch (e) {
      rec.error = String(e && e.stack || e);
    }
    out[name] = rec;
  }
  console.log(JSON.stringify(out));
})();
"""


def workflow_script(text):
    """The `script: |` block of the github-script step, dedented, exactly as GitHub runs it."""
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.strip() == "script: |"), None)
    if start is None:
        return None
    body = []
    indent = None
    for ln in lines[start + 1:]:
        if ln.strip() == "":
            body.append("")
            continue
        lead = len(ln) - len(ln.lstrip(" "))
        if indent is None:
            indent = lead
        if lead < indent:
            break
        body.append(ln[indent:])
    return "\n".join(body).rstrip() + "\n"


def pr(n, sha, label_on=True, **kw):
    p = {"number": n, "state": "open", "draft": False, "mergeable": True, "title": "PR %d" % n,
         "base": {"ref": "main"},
         "head": {"sha": sha, "ref": "branch-%d" % n, "repo": {"full_name": FULL}},
         "labels": [{"name": "auto-merge"}] if label_on else []}
    p.update(kw)
    return p


def labelled(*who):
    return [{"id": i + 1, "event": "labeled", "label": {"name": "auto-merge"}, "actor": {"login": w}} for i, w in enumerate(who)]


def check(name, conclusion="success", **kw):
    return dict({"name": name, "conclusion": conclusion, "id": 1,
                 "status": "completed", "app": {"slug": "github-actions"}}, **kw)


GREEN = [check("quick-qc"), check("full-qc")]


def one(p, events=None, runs=None, event="schedule", payload=None, **kw):
    """A scenario with one PR (n) and its label events and check runs on its head sha."""
    s = {"owner": OWNER, "repo": REPO, "eventName": event, "payload": payload or {},
         "prs": [p], "events": {p["number"]: labelled(OWNER) if events is None else events},
         "runs": {p["head"]["sha"]: [dict({"head_sha": p["head"]["sha"]}, **r)
                                      for r in (GREEN if runs is None else runs)]}}
    s.update(kw)
    return s


def scenarios():
    s = {}
    # ---- what may merge
    s["ok_owner"] = one(pr(1, "a1"))
    s["ok_chocolate"] = one(pr(2, "a2"), events=labelled("ChocolateOwO"))
    s["ok_kittifirst"] = one(pr(3, "a3"), events=labelled("Kittifirst"))
    s["ok_claude_bot"] = one(pr(4, "a4"), events=labelled("claude[bot]"))
    s["ok_manual_run"] = one(pr(5, "a5"), event="workflow_dispatch")
    s["rerun_passed"] = one(pr(6, "a6"), runs=GREEN + [check("full-qc", "failure", id=0)])
    # ---- what must not
    s["draft"] = one(pr(10, "b0", draft=True))
    s["closed"] = one(pr(11, "b1", state="closed"), event="pull_request",
                      payload={"pull_request": pr(11, "b1", state="closed")})
    s["base_not_main"] = one(pr(12, "b2", base={"ref": "dev"}))
    s["fork"] = one(pr(13, "b3", head={"sha": "b3", "ref": "x", "repo": {"full_name": "someone/" + REPO}}))
    s["fork_deleted"] = one(pr(14, "b4", head={"sha": "b4", "ref": "x", "repo": None}))
    s["outsider_label"] = one(pr(15, "b5"), events=labelled("stranger"))
    s["outsider_last"] = one(pr(16, "b6"), events=labelled(OWNER, "stranger"))
    s["no_label_event"] = one(pr(17, "b7"), events=[])
    s["full_qc_failed"] = one(pr(18, "b8"), runs=GREEN + [check("full-qc", "failure", id=2)])
    s["full_qc_missing"] = one(pr(19, "b9"), runs=[GREEN[0]])
    s["quick_qc_pending"] = one(pr(20, "c0"), runs=GREEN + [check("quick-qc", None, id=2, status="queued")])
    s["spoofed_check"] = one(pr(26, "c6"), runs=[GREEN[0], check("full-qc", app={"slug": "other-app"})])
    s["head_changed"] = one(pr(27, "c7"), changedPr={"head": pr(27, "new-head")["head"]})
    s["label_changed"] = one(pr(28, "c8"), changedPr={"labels": []})
    for key, who in (("outsider_readded", "stranger"), ("owner_readded", OWNER)):
        first, last = labelled(OWNER, who)
        removed = dict(last, event="unlabeled")
        last["id"] = 3
        s[key] = one(pr(29, "c9"), lateEvents={29: [last, first, removed]})
    head = "a" * 40
    def review(oid, ident, who=OWNER):
        return {"id": ident, "user": {"login": who}, "body": "<!-- ai-watch-review:%s -->\nverdict" % oid}
    pending = review("pending", 1)
    exact = review(head, 2)
    stale = review("b" * 40, 2)
    s["review_exact"] = one(pr(60, head), comments={60: [exact, pending]})
    s["review_pending"] = one(pr(61, head), lateComments={61: [pending]})
    s["review_stale"] = one(pr(62, head), comments={62: [pending, stale]})
    s["review_spoofed"] = one(pr(63, head), comments={63: [pending, review(head, 2, "stranger")]})
    s["green_on_old_sha"] = one(pr(21, "c1"), runs=[])
    s["green_on_old_sha"]["runs"] = {"old-sha": GREEN, "c1": []}
    s["draft_report"] = one(pr(25, "c5", head={"sha": "c5", "ref": "claude/draft-report-x", "repo": {"full_name": FULL}}))
    # payload says ready, a fresh read says draft (someone converted it after CI)
    s["stale_payload"] = one(pr(22, "c2", draft=True), event="pull_request",
                             payload={"pull_request": pr(22, "c2")})
    # sweep: only labelled PRs are looked at
    s["sweep_unlabelled"] = one(pr(23, "c3", label_on=False))
    # CI finished after someone took the label off: the fresh read has no label,
    # though the event list still shows it was once added by the owner
    s["label_removed"] = one(pr(24, "c4", label_on=False), event="workflow_run",
                             payload={"workflow_run": {"conclusion": "success", "head_sha": "c4"}})
    # ---- workflow_run: CI finished
    run_ok = {"workflow_run": {"conclusion": "success", "head_sha": "d1"}}
    s["ci_success"] = {"owner": OWNER, "repo": REPO, "eventName": "workflow_run", "payload": run_ok,
                       "prs": [pr(30, "d1"), pr(31, "d2")],
                       "events": {30: labelled(OWNER), 31: labelled(OWNER)},
                       "runs": {head: [dict(run, head_sha=head) for run in GREEN] for head in ("d1", "d2")}}
    s["ci_failed"] = dict(s["ci_success"], payload={"workflow_run": {"conclusion": "failure", "head_sha": "d1"}})
    # ---- a refused merge
    s["refused_event"] = one(pr(40, "e0"), event="workflow_run",
                             payload={"workflow_run": {"conclusion": "success", "head_sha": "e0"}},
                             mergeError="Head branch was modified")
    s["refused_sweep"] = one(pr(41, "e1"), mergeError="Head branch was modified")
    # A fixed fake clock, with a tracker comment from the previous sweep.
    now = 1800000000000
    def tracked(n, minutes, status="waiting", user="github-actions[bot]", label=1):
        return {n: [{"id": 200, "user": {"login": user},
                    "body": f"<!-- auto-merge-conflict:{label}:{now - minutes * 60000}:{status} -->\nprior state"}]}
    s["fresh_conflict"] = one(pr(50, "f0", mergeable=False), runs=[])
    s["recent_conflict"] = one(pr(51, "f1", mergeable=False), comments=tracked(51, 30))
    s["expired_conflict"] = one(pr(52, "f2", mergeable=False), comments=tracked(52, 60), runs=[])
    s["resolved_conflict"] = one(pr(53, "f3"), comments=tracked(53, 70))
    s["unknown_conflict"] = one(pr(54, "f4", mergeable=None), comments=tracked(54, 70))
    s["relabelled_conflict"] = one(pr(55, "f5", mergeable=False), events=labelled(OWNER, OWNER),
                                   comments=tracked(55, 70))
    s["spoofed_conflict"] = one(pr(56, "f6", mergeable=False), comments=tracked(56, 70, user="stranger"))
    s["resolved_again"] = one(pr(57, "f7", mergeable=False), comments=tracked(57, 70, status="resolved"))
    s["concurrent_fix"] = one(pr(58, "f8", mergeable=False), comments=tracked(58, 70),
                              changedPr={"mergeable": True})
    s["already_unlabelled"] = one(pr(59, "f9", label_on=False, mergeable=False),
                                  comments=tracked(59, 70, status="expired"))
    return s


def run(t):
    wf = F.CODE / ".github" / "workflows" / "auto-merge.yml"
    script = workflow_script(wf.read_text(encoding="utf-8"))
    if not t.ok(script and "github.rest.pulls.merge" in script,
                "the github-script block is found in auto-merge.yml", "no `script: |` block"):
        return
    node = shutil.which("node")
    if not t.ok(node, "node is available to run the workflow script", "install Node.js"):
        return
    r = subprocess.run([node, "-e", RUNNER, script], input=json.dumps(scenarios()),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    if not t.ok(r.returncode == 0 and r.stdout.strip(), "the workflow script runs under node",
                (r.stderr or r.stdout)[-800:]):
        return
    out = json.loads(r.stdout.strip().splitlines()[-1])
    for name, rec in out.items():
        t.ok(rec["error"] is None, "%s: the script does not throw" % name, rec["error"] or "")

    def merged(name):
        return [m["pull_number"] for m in out[name]["merged"]]

    # ---- allowed merges, and how
    m = out["ok_owner"]["merged"]
    t.eq([x["pull_number"] for x in m], [1], "a green PR labelled by the owner is merged")
    if m:
        t.eq(m[0].get("merge_method"), "squash", "the merge is a squash")
        t.eq(m[0].get("sha"), "a1", "the merge is pinned to the head sha the checks passed on")
        t.eq(m[0].get("commit_title"), "PR 1 (#1)", "the squash title is the PR title and number")
    t.eq(out["ok_owner"]["deleted"], [], "the merged branch ref is preserved so a concurrent push cannot be lost")
    for name, n, who in (("ok_chocolate", 2, "ChocolateOwO"), ("ok_kittifirst", 3, "Kittifirst"),
                         ("ok_claude_bot", 4, "claude[bot]")):
        t.eq(merged(name), [n], "a label added by %s is accepted" % who)
    t.eq(merged("ok_manual_run"), [5], "a manual run sweeps labelled PRs too")
    t.eq(merged("rerun_passed"), [6], "a newer successful rerun supersedes an older failure")
    t.eq(merged("review_exact"), [60], "the latest trusted verdict approves the exact green head")

    # ---- refusals
    for name, why in (("draft", "a draft PR"), ("closed", "a closed PR"),
                      ("base_not_main", "a PR into another branch than main"),
                      ("fork", "a PR from a fork"), ("fork_deleted", "a PR whose fork was deleted"),
                      ("outsider_label", "a PR labelled by someone not on the list"),
                      ("outsider_last", "a PR whose label was last added by someone not on the list"),
                      ("no_label_event", "a PR with no record of who added the label"),
                      ("full_qc_failed", "a PR whose full-qc failed"),
                      ("full_qc_missing", "a PR whose full-qc has not run"),
                      ("quick_qc_pending", "a PR whose quick-qc is still running"),
                      ("spoofed_check", "a PR with a required check from another app"),
                      ("head_changed", "a PR whose head changed during the check"),
                      ("label_changed", "a PR whose label was removed during the check"),
                      ("outsider_readded", "a PR relabelled by an outsider during QC lookup"),
                      ("owner_readded", "a PR with a new opt-in during QC lookup"),
                      ("review_pending", "a PR registered for review during QC lookup"),
                      ("review_stale", "a replacement head with green QC and only an older head's approval"),
                      ("review_spoofed", "a managed PR with an approval from an untrusted account"),
                      ("green_on_old_sha", "a PR green only on an older commit"),
                      ("draft_report", "a PR a person has to merge (draft-report branch)"),
                      ("stale_payload", "a PR that became a draft after the event was sent"),
                      ("sweep_unlabelled", "an unlabelled PR during the sweep"),
                      ("label_removed", "a PR whose label was taken off before CI finished")):
        t.eq(merged(name), [], "not merged: %s" % why)
        t.eq(out[name]["comments"], [], "no comment on a skipped PR (%s)" % name)
    t.ok(any("label added by stranger" in i for i in out["outsider_label"]["info"]),
         "the log names who added the label when it is refused", repr(out["outsider_label"]["info"]))

    # ---- CI finishing
    t.eq(merged("ci_success"), [30], "CI finishing merges only the PR whose head is the finished commit")
    t.eq(merged("ci_failed"), [], "a failed CI run merges nothing")

    # ---- a refused merge
    t.eq(len(out["refused_event"]["comments"]), 1, "a refused merge after CI finishes leaves one comment")
    t.eq(out["refused_event"]["deleted"], [], "a refused merge keeps the branch")
    t.eq(out["refused_sweep"]["comments"], [], "a refused merge during the sweep leaves no comment")
    t.ok(out["refused_sweep"]["warning"], "a refused merge is logged as a warning")

    # Conflict timeout is independent of required-check status, but never merges
    # a known conflict, unknown mergeability or old label event.
    for name in ("fresh_conflict", "recent_conflict", "unknown_conflict", "relabelled_conflict",
                 "spoofed_conflict", "resolved_again", "concurrent_fix", "already_unlabelled"):
        t.eq(out[name]["removed"], [], f"{name}: auto-merge label retained or already absent")
        t.eq(merged(name), [], f"{name}: no merge")
    t.eq(len(out["fresh_conflict"]["comments"]), 1, "first observation creates one bot tracker")
    t.eq(out["recent_conflict"]["comments"], [], "repeat sweep does not post another comment")
    expired = out["expired_conflict"]
    t.eq(len(expired["removed"]), 1, "one-hour conflict removes auto-merge")
    t.eq(len(expired["updated"]), 1, "expiration updates existing tracker with repair instructions")
    t.ok("expired" in expired["updated"][0]["body"], "expiration is persisted", expired["updated"])
    t.eq(expired["comments"], [], "expiration does not create duplicate comments")
    t.eq(expired["deleted"], [], "timeout preserves branch")
    t.eq(merged("resolved_conflict"), [53], "resolved conflict can merge after normal gates")
    t.ok("resolved" in out["resolved_conflict"]["updated"][0]["body"], "resolved marker resets clock", "")
    t.eq(out["unknown_conflict"]["updated"], [], "unknown mergeability leaves timer state alone")
    t.eq(len(out["spoofed_conflict"]["comments"]), 1, "untrusted marker cannot expire label")
    t.ok(":2:1800000000000:waiting" in out["relabelled_conflict"]["updated"][0]["body"],
         "new opt-in resets tracking clock", "")
    t.eq(out["concurrent_fix"]["updated"], [], "a fix during timeout verification is not overwritten")
