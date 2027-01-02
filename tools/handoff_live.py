"""Live status of every repo and task, read fresh from git and GitHub each run (user 2026-12-10).

Why: several AIs with different memories reported stale status. A stored board is
already old when the next AI reads it, and a task file in one checkout does not
show a lease written on another branch. So nothing here is saved: each run
fetches git, reads every task file from every unmerged branch and worktree, and
asks GitHub once for all repos (PRs, CI, labels).

Which repos: config/board_repos.json plus the ones other configs already name
(split apps, friend apps). Add one: `python tools/handoff.py board add owner/name`.
`render` is pure (data in, text out) so QC can play it without a network.
"""
import concurrent.futures
import datetime
import json
import pathlib
import re
import subprocess
import sys

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent / "main_python"))

import ai_status
import handoff_lease as L
import handoff_tidy
import registry
import skill_updates
from limitwatch.agents import AgentRegistry
from limitwatch.calibration import QuotaCalibrator
from limitwatch.failover import FailoverPolicy
from limitwatch.late_challenge import answer_for
from limitwatch.pinger import AgentPinger
from limitwatch.quota import QuotaReader
from limitwatch.worktrees import is_git_repo, list_worktrees, main_worktree

CONFIG = "config/board_repos.json"
CLOUD_CONFIG = "config/cloud_board.json"
BRANCH_DAYS = 14        # older unmerged branches are history, not live work
RECENT_DAYS = 3         # only recent unpushed and PR-less branches are alarms
RED = ("FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "STARTUP_FAILURE", "ERROR")
REQUIRED = ("quick-qc", "full-qc")      # .github/workflows/auto-merge.yml merges only on these
OLDEST = datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)


def run(cmd, cwd, stdin=None):
    """(return code, stdout, stderr); a missing program or a hang is a failure, never a crash."""
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


# ---- repo list -----------------------------------------------------------

def slug(text):
    """'https://github.com/a/b.git' or 'a/b' -> 'a/b', else None."""
    m = re.match(r"^(?:.*github\.com[:/])?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", (text or "").strip())
    return "%s/%s" % m.groups() if m else None


def repo_config(root):
    cfg = registry.load(pathlib.Path(root) / CONFIG, {})
    return {"main": cfg.get("main", ""), "repos": list(cfg.get("repos", [])), "skip": list(cfg.get("skip", []))}


def repo_list(root):
    """Main repo first, then split apps, friend apps and the hand-added ones; one entry each."""
    cfg = repo_config(root)
    split = registry.load(pathlib.Path(root) / "config" / "split_apps.json", {})
    install = registry.load(pathlib.Path(root) / "config" / "install.json", {})
    found = [cfg["main"]]
    found += ["%s/%s" % (split.get("owner", ""), a.get("repo", "")) for a in split.get("apps", {}).values()]
    found += [a.get("repo", "") for a in install.get("friendApps", [])]
    skip = {s.lower() for s in cfg["skip"]}
    out, seen = [], set()
    for s in map(slug, found + cfg["repos"]):
        if s and s.lower() not in seen and s.lower() not in skip:
            seen.add(s.lower())
            out.append(s)
    return out


def edit_repos(root, name, remove=False):
    """Add or remove one repo in the config, keeping its comment header."""
    s = slug(name)
    if not s:
        raise ValueError("not a GitHub repo: %r (use owner/name or its URL)" % name)
    path = pathlib.Path(root) / CONFIG
    cfg = repo_config(root)
    cfg["repos"] = [r for r in cfg["repos"] if r.lower() != s.lower()]
    cfg["skip"] = [r for r in cfg["skip"] if r.lower() != s.lower()]
    cfg["skip" if remove else "repos"].append(s)
    head = []
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        if not line.startswith("//"):
            break
        head.append(line)
    path.write_bytes(("\n".join(head + [json.dumps(cfg, indent=2)]) + "\n").encode("utf-8"))
    return s


# ---- GitHub (one query for every repo) -----------------------------------

_CHECKS = ("statusCheckRollup { contexts(first: 40) { nodes { __typename "
           "... on CheckRun { name status conclusion } ... on StatusContext { context state } } } }")
_REPO = """r%d: repository(owner: "%s", name: "%s") {
  defaultBranchRef { name target { ... on Commit { oid committedDate messageHeadline """ + _CHECKS + """ } } }
  open: pullRequests(states: OPEN, first: 30, orderBy: {field: UPDATED_AT, direction: DESC}) { nodes {
    number title headRefName headRefOid baseRefName isCrossRepository isDraft mergeable updatedAt labels(first: 10) { nodes { name } }
    commits(last: 1) { nodes { commit { """ + _CHECKS + """ } } } } }
  merged: pullRequests(states: MERGED, first: %d, orderBy: {field: UPDATED_AT, direction: DESC}) { nodes { number title headRefName headRefOid baseRefName isCrossRepository mergedAt mergeCommit { oid } } }
  closed: pullRequests(states: CLOSED, first: 50, orderBy: {field: UPDATED_AT, direction: DESC}) { nodes { headRefName } }
  refs(refPrefix: "refs/heads/", first: 50, orderBy: {field: TAG_COMMIT_DATE, direction: DESC}) { nodes {
    name target { ... on Commit { committedDate } } } }
}"""


def ci_state(commit, required=()):
    """('RED'|'RUNNING'|'GREEN'|'NONE'|'PARTIAL', names) for one commit node."""
    nodes = (((commit or {}).get("statusCheckRollup") or {}).get("contexts") or {}).get("nodes") or []
    red, busy, names = [], [], set()
    for n in nodes:
        name = n.get("name") or n.get("context") or "?"
        result = n.get("conclusion") or n.get("state") or ""
        names.add(name)
        if result in RED:
            red.append(name)
        elif not result or result in ("PENDING", "EXPECTED"):
            busy.append(name)
    if red:
        return "RED", sorted(red)
    if busy:
        return "RUNNING", sorted(busy)
    if not nodes:
        return "NONE", []
    missing = [r for r in required if r not in names]
    return ("PARTIAL", missing) if missing else ("GREEN", [])


def merge_proof(pr):
    """Only a same-repository PR merged into main carries delivery proof."""
    if (pr.get("baseRefName") == "main" and pr.get("isCrossRepository") is False
            and pr.get("number") and pr.get("mergedAt") and pr.get("headRefName") and pr.get("headRefOid")):
        return (pr.get("mergeCommit") or {}).get("oid")
    return None


def _api_json(root, *args):
    rc, out, _ = run(["gh", "api", *args], root)
    if not rc:
        try:
            return json.loads(out)
        except ValueError:
            pass
    return None


def exact_head_ready(root, number, head):
    """Re-read required GitHub Actions runs and the draft before marking it ready."""
    repo = origin_slug(root)
    if not repo or not number or not head:
        return False
    url = f"repos/{repo}"
    pages = _api_json(root, "--paginate", "--slurp", f"{url}/commits/{head}/check-runs?filter=all&per_page=100")
    if not isinstance(pages, list):
        return False
    latest = {}
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("check_runs"), list):
            return False
        for check in page["check_runs"]:
            name = check.get("name")
            if (name in REQUIRED and check.get("head_sha") == head
                    and (check.get("app") or {}).get("slug") == "github-actions"
                    and check.get("id", 0) > latest.get(name, {}).get("id", 0)):
                latest[name] = check
    if not all(latest.get(name, {}).get("status") == "completed"
               and latest[name].get("conclusion") == "success" for name in REQUIRED):
        return False
    pr = _api_json(root, f"{url}/pulls/{number}")
    if not isinstance(pr, dict):
        return False
    source = pr.get("head") or {}
    return (pr.get("state") == "open" and pr.get("draft") is True and pr.get("mergeable") is True
            and (pr.get("base") or {}).get("ref") == "main" and source.get("sha") == head
            and ((source.get("repo") or {}).get("full_name") or "").lower() == repo.lower()
            and any(label.get("name") == "auto-merge" for label in pr.get("labels") or []))


def github(root, repos):
    """({slug: data or None}, error text). None = not found or no access."""
    if not repos:
        return {}, ""
    parts = []
    for i, s in enumerate(repos):
        owner, name = s.split("/")
        parts.append(_REPO % (i, owner, name, 100 if i == 0 else 1))
    rc, out, err = run(["gh", "api", "graphql", "-F", "query=@-"], root, ("query {\n%s\n}" % "\n".join(parts)).encode())
    try:
        data = json.loads(out).get("data")
    except ValueError:
        data = None
    if not data:
        return {}, (err.strip().splitlines() or ["gh gave no answer (rc %s)" % rc])[0][:160]
    return {s: data.get("r%d" % i) for i, s in enumerate(repos)}, ""


def cloud_github(root, items):
    """Fetch explicitly linked PRs by repository and number, including closed or old PRs."""
    queries, keys = [], []
    for item in items:
        repo, number = slug(item.get("repo")), item.get("pr")
        if not repo or type(number) is not int or number < 1:
            continue
        owner, name = repo.split("/")
        i = len(keys)
        keys.append((repo.lower(), number))
        queries.append('p%d: repository(owner: %s, name: %s) { pullRequest(number: %d) { number state isDraft mergeable headRefName headRefOid baseRefName isCrossRepository mergedAt mergeCommit { oid } labels(first: 10) { nodes { name } } commits(last: 1) { nodes { commit { %s } } } } }' %
                       (i, json.dumps(owner), json.dumps(name), number, _CHECKS))
    if not queries:
        return {}, ""
    rc, out, err = run(["gh", "api", "graphql", "-F", "query=@-"], root, ("query {\n%s\n}" % "\n".join(queries)).encode())
    try:
        payload = json.loads(out)
        if rc or payload.get("errors") or not isinstance(payload.get("data"), dict):
            raise ValueError("incomplete GitHub response")
        data = payload["data"]
        return {key: (data.get("p%d" % i) or {}).get("pullRequest") for i, key in enumerate(keys)}, ""
    except (ValueError, TypeError, AttributeError):
        return {}, (err.strip().splitlines() or ["GitHub cloud PR lookup failed"])[0][:160]


def cloud_rows(items, prs, error):
    """Render exact linked PR status; missing data never means completion."""
    rows = []
    for item in items:
        repo, number = slug(item.get("repo")), item.get("pr")
        if not repo or type(number) is not int or number < 1:
            rows.append("INVALID cloud tracking entry")
            continue
        label = "%s#%d" % (repo, number)
        pr = None if error else prs.get((repo.lower(), number))
        if not pr:
            rows.append("%s | UNKNOWN (GitHub lookup unavailable or PR inaccessible)" % label)
            continue
        state = pr.get("state")
        if state == "MERGED" and pr.get("mergedAt"):
            result = "MERGED"
        elif state == "CLOSED":
            result = "CLOSED without merge"
        elif state == "OPEN":
            commits = (pr.get("commits") or {}).get("nodes") or []
            ci, _ = ci_state((commits[-1].get("commit") or {}) if commits else {})
            result = "OPEN | CI %s%s%s" % (ci, " | draft" if pr.get("isDraft") else "", " | conflict" if pr.get("mergeable") == "CONFLICTING" else "")
        else:
            result = "UNKNOWN (incomplete PR state)"
        rows.append("%s | %s | head %s | %s" % (label, result, (pr.get("headRefOid") or "?")[:12], item.get("note", "")))
    return rows


_DEFAULT_CLOUD_SELECTION = {
    "max_candidates": 5,
    "exclude_paths": ["docs/ai_rules/", "AI_RULES.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md", "tools/ai_brief.txt", "firmware/"],
    "exclude_keywords": ["lab", "hardware", "robot", "hotspot", "bench", "com21", "solidwork", "urdf", "virtualbox", "pyinstaller", "micehub.exe", "windows-only", "servo", "esp32", "ota"],
}


def cloud_candidates(data, cfg=None):
    """Conservatively select Cloud-suitable tasks with explicit eligible/blocked/unknown lists.

    Never selects tasks when git/GitHub freshness is unavailable, when a task is already leased,
    queued, merged, has an open PR, touches protected rule/firmware paths, or needs local PC/lab hardware.
    """
    sel = dict(_DEFAULT_CLOUD_SELECTION)
    if isinstance(cfg, dict):
        sel.update({k: v for k, v in cfg.items() if v is not None})
    if data.get("fetch_error") or data.get("github_error") or data.get("cloud_error"):
        reasons = [r for r in (data.get("fetch_error"), data.get("github_error"), data.get("cloud_error")) if r]
        return {"eligible": [], "blocked": [], "unknown": ["freshness unavailable (%s)" % "; ".join(reasons)]}

    now = data.get("now")
    d = digest(data)
    active_names = {r.split(" (", 1)[0].strip() for r in (d.get("running") or [])}
    for row in d.get("queued") or []:
        active_names.add(row.split(" | ", 1)[0].strip())
    for row in d.get("merged") or []:
        active_names.add(row.split(" | ", 1)[0].strip())
    open_branches = set()
    for repo_data in (data.get("github") or {}).values():
        if not isinstance(repo_data, dict):
            continue
        for pr in ((repo_data.get("open") or {}).get("nodes") or []):
            if pr.get("headRefName"):
                open_branches.add(pr["headRefName"])

    ex_paths = [p.lower() for p in sel.get("exclude_paths") or []]
    ex_words = [w.lower() for w in sel.get("exclude_keywords") or []]
    max_n = max(1, int(sel.get("max_candidates", 5)))
    eligible, blocked, unknown = [], [], []

    for name, copies in sorted((data.get("copies") or {}).items()):
        if not copies:
            continue
        copy = newest(copies)
        task = L.Task(name, copy["text"])
        status = (task.f.get("Status") or "").strip().lower()
        waiting = (task.f.get("Waiting-for") or "").strip()
        branch = (task.f.get("Branch") or "").strip()
        if status == "done" or name in active_names or (branch and branch in open_branches) or (copy.get("branch") and copy["branch"] in open_branches):
            blocked.append("%s | already active, queued, merged, or has open PR" % name)
            continue
        if status == "blocked" or waiting:
            blocked.append("%s | blocked or waiting-for (%s)" % (name, waiting or status))
            continue
        body_low = (name + "\n" + task.text).lower()
        hit_path = next((p for p in ex_paths if p in body_low), None)
        if hit_path:
            blocked.append("%s | touches protected or firmware path (%s)" % (name, hit_path))
            continue
        hit_kw = next((w for w in ex_words if re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", body_low)), None)
        if hit_kw:
            blocked.append("%s | requires local PC or hardware (%s)" % (name, hit_kw))
            continue
        nxt = (L.next_step(task.text) or "").strip()
        if not nxt or nxt.startswith("<") or nxt.lower() in ("nothing", "none", "-", "(no next)"):
            unknown.append("%s | missing concrete Next step" % name)
            continue
        title = (task.text.splitlines()[0].lstrip("# ").strip() if task.text.splitlines() else name)
        brief_txt = "Task %s (%s): %s%s" % (name, title, nxt[:120], (" [branch %s]" % branch) if branch and branch != "-" else "")
        eligible.append({"task": name, "branch": branch, "title": title, "next": nxt[:120], "brief": brief_txt})

    return {"eligible": eligible[:max_n], "blocked": blocked, "unknown": unknown}


def origin_slug(root):
    """GitHub 'owner/name' for origin remote, or None for non-GitHub remotes (e.g. local bare test repos)."""
    rc, out, _ = run(["git", "remote", "get-url", "origin"], root)
    return slug(out) if rc == 0 else None


def merged_prs(root):
    """({headRefName}, {headRefOid}, error) for origin's merged PRs on GitHub; non-GitHub returns empty without error."""
    repo = origin_slug(root)
    if not repo:
        return set(), set(), ""
    data, err = github(root, [repo])
    if err or not data.get(repo):
        return set(), set(), err or "GitHub repo not read"
    nodes = ((data[repo].get("merged") or {}).get("nodes") or [])
    open_heads = {n.get("headRefName") for n in (data[repo].get("open") or {}).get("nodes") or []}
    nodes = [n for n in nodes if merge_proof(n) and n.get("headRefName") not in open_heads]
    names = {n["headRefName"] for n in nodes if n.get("headRefName")}
    oids = {n["headRefOid"] for n in nodes if n.get("headRefOid")}
    return names, oids, ""


# ---- local git: task copies across branches and worktrees ----------------

def _updated(text):
    return L.parse_stamp(L.fields(text).get("Updated", ""))


def _blobs(root, specs):
    """{spec: text} for many 'ref:path' in one git process."""
    if not specs:
        return {}
    try:
        p = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input="\n".join(specs).encode() + b"\n",
                           capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return {}
    out, raw, i = {}, p.stdout, 0
    for spec in specs:
        end = raw.find(b"\n", i)
        if end < 0:
            break
        head = raw[i:end].split()
        i = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            out[spec] = raw[i:i + size].decode("utf-8", "replace")
            i += size + 1
    return out


def fetch(root):
    rc, _, err = run(["git", "fetch", "--prune", "--quiet", "origin"], root)
    return "" if rc == 0 else (err.strip().splitlines() or ["git fetch failed"])[0][:160]


def branch_merged_in_git(root, branch):
    """True when `branch` has a non-first-parent commit merged into origin/main (ignores fresh unstarted branches)."""
    if not branch or branch in ("main", "master"):
        return False
    sha = ""
    for ref in ("refs/remotes/origin/" + branch, "refs/heads/" + branch):
        rc, out, _ = run(["git", "rev-parse", "--verify", "--quiet", ref], root)
        if rc == 0 and out.strip():
            sha = out.strip()
            break
    if not sha:
        return False
    rc, _, _ = run(["git", "merge-base", "--is-ancestor", sha, "origin/main"], root)
    if rc != 0:
        return False
    rc2, fp_out, _ = run(["git", "rev-list", "--first-parent", "-n", "500", "origin/main"], root)
    if rc2 != 0:
        return False
    return sha not in set(fp_out.splitlines())


def refs(root, now, merged_heads=()):
    """Unmerged local and remote branches with recent commits: [(ref, name, sha, time, local)]."""
    _, out, _ = run(["git", "for-each-ref", "--no-merged", "origin/main",
                     "--format=%(refname)%09%(objectname)%09%(committerdate:unix)", "refs/heads", "refs/remotes/origin"], root)
    found = []
    for line in out.splitlines():
        ref, sha, when = line.split("\t")
        local = ref.startswith("refs/heads/")
        name = ref[len("refs/heads/"):] if local else ref[len("refs/remotes/origin/"):]
        if sha in merged_heads or now.timestamp() - int(when) > BRANCH_DAYS * 86400:
            continue
        found.append((ref, name, sha, int(when), local))
    return found


def task_copies(root, now, branches, checkout_names=()):
    """{task name: [{text, source, branch}]} from origin/main, each branch that changed it, and every checkout."""
    root = pathlib.Path(root)
    wanted = []                                                   # (spec, task, source, branch, commit time)
    _, out, _ = run(["git", "ls-tree", "--name-only", "origin/main", "handoff/tasks/"], root)
    on_main = [p for p in out.splitlines() if p.endswith(".md")]
    wanted += [("origin/main:" + p, pathlib.Path(p).stem, "main", "", 0) for p in on_main]

    def changed(b):
        _, out, _ = run(["git", "diff", "--name-only", "--diff-filter=AM", "origin/main...%s" % b[0], "--", "handoff/tasks"], root)
        return b, [p for p in out.splitlines() if p.endswith(".md")]

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for (ref, name, _, when, local), paths in pool.map(changed, branches):
            wanted += [("%s:%s" % (ref, p), pathlib.Path(p).stem, ("local " if local else "") + name, name, when) for p in paths]
    texts = _blobs(root, [w[0] for w in wanted])
    # A task deleted on main is finished; a branch copy older than the deletion must not bring it back.
    _, out, _ = run(["git", "log", "origin/main", "--since=%d.days" % (BRANCH_DAYS * 2), "--diff-filter=D",
                     "--format=@%ct", "--name-only", "--", "handoff/tasks"], root)
    gone, when = {}, 0
    for line in out.splitlines():
        if line.startswith("@"):
            when = int(line[1:])
        elif line and line not in on_main:
            gone.setdefault(pathlib.Path(line).stem, when)
    # A task that lived only on a branch was never deleted on main: the archive says it is closed.
    rc, out, _ = run(["git", "show", "origin/main:" + handoff_tidy.ARCHIVE], root)
    for task, closed in (handoff_tidy.closed(out) if rc == 0 else {}).items():
        gone[task] = max(gone.get(task, 0), closed)
    copies = {}
    for spec, task, source, branch, when in wanted:
        # The file on main itself is open work: a task made again after it was closed must show.
        if spec in texts and (source == "main" or not (task in gone and gone[task] >= when)):
            copies.setdefault(task, []).append({"text": texts[spec], "source": source, "branch": branch})
    # Checkouts: a lease claimed, yielded, queued, or just lapsed but not committed yet is only visible here.
    wts = list_worktrees(root)
    if checkout_names and not wts and is_git_repo(root):
        raise OSError("could not list worktrees for task closeout")
    checkout_specs = []
    checkout_paths = ["handoff/tasks/%s.md" % name for name in sorted(set(checkout_names))]
    for wt in wts or [{"path": root, "branch": ""}]:
        tree, wt_branch = wt["path"], wt.get("branch", "")
        mine = tree.resolve() == root.resolve()
        staged = set()
        if checkout_names and not mine and tree.is_dir():
            rc, out, err = run(["git", "--literal-pathspecs", "diff", "--cached", "--name-only",
                                "--no-renames", "-z", "--", *checkout_paths], tree)
            if rc:
                raise OSError("could not inspect staged changes in %s: %s" % (tree, err.strip()))
            staged = set(out.split("\0"))
        paths = (tree / p for p in checkout_paths) if checkout_names else (tree / "handoff" / "tasks").glob("*.md")
        for f in paths:
            dirty = "handoff/tasks/" + f.name in staged
            try:
                if not checkout_names and now.timestamp() - f.stat().st_mtime > 86400:
                    continue
                text = f.read_text(encoding="utf-8", errors="replace")
            except FileNotFoundError:
                if not dirty:
                    continue
                text = ""
            except OSError:
                if checkout_names:
                    raise
                continue
            if not checkout_names and f.stem in gone:
                upd = _updated(text)
                if upd is None or upd.timestamp() <= gone[f.stem]:
                    continue
            task = L.Task(f.stem, text)
            queued = task.f.get("Queue", "").strip().lower() in ("auto", "paused")
            end = task.lease_end()
            recent_lease = end is not None and now - end.astimezone() <= datetime.timedelta(hours=24)
            if checkout_names or mine or task.live(now) or queued or recent_lease:
                copy = {
                    "text": text,
                    "source": "checkout " + tree.name,
                    "branch": wt_branch,
                    "worktree": str(tree),
                    "path": str(f),
                }
                copies.setdefault(f.stem, []).append(copy)
                if checkout_names and not mine:
                    copy["dirty"] = dirty
                    checkout_specs.append(("%s:handoff/tasks/%s" % (wt.get("head", ""), f.name), copy))
    if checkout_specs:
        committed = _blobs(root, sorted({spec for spec, _ in checkout_specs}))
        for spec, copy in checkout_specs:
            copy["dirty"] |= spec not in committed or copy["text"] != committed[spec].replace("\r\n", "\n")
    return copies


def newest(copies):
    return max(copies, key=lambda c: _updated(c["text"]) or OLDEST)


def _started_from_queue(task, copy):
    return bool(task.owner and task.branch and copy.get("branch") == task.branch and task.status == "doing"
                and task.f.get("Queue") == "auto")


def _only_queued(task, copy):
    """Queued text that nobody ever worked on, lying outside the task's own branch."""
    return bool(not task.owner and task.branch and copy.get("branch") != task.branch and task.status == "doing"
                and task.f.get("Queue") == "auto" and not task.f.get("Last commit", "").strip(" -"))


def resolve_copy(name, copies):
    """(copy, unsure_reason): newest copy by Updated across all branches/worktrees; flags missing/tied conflicts."""
    if len(copies) == 1:
        return copies[0], ""
    best = newest(copies)
    best_ts = _updated(best["text"])
    if best_ts is None:
        return best, "multiple copies without Updated timestamp"
    tied = [c for c in copies if _updated(c["text"]) == best_ts]
    # Queued and started within one minute: the claim on the task's own branch came after the queued text elsewhere.
    if any(_started_from_queue(L.Task(name, c["text"]), c) for c in tied):
        tied = [c for c in tied if not _only_queued(L.Task(name, c["text"]), c)]
        best = tied[0]
    sigs = set()
    for c in tied:
        t = L.Task(name, c["text"])
        sigs.add((t.owner, t.status, t.f.get("Lease-until", ""), t.f.get("Queue", "")))
    if len(sigs) > 1:
        return best, "conflicting copies share the newest Updated timestamp"
    # Prefer a copy with a non-main branch or worktree path when content is identical; keep on_main flag if present.
    on_main = any(c.get("source") == "main" for c in tied)
    best = sorted(tied, key=lambda c: (bool(c.get("branch")), bool(c.get("worktree"))))[-1]
    if on_main and best.get("source") != "main":
        best = dict(best, on_main=True)
    return best, ""


def live_copies(name, copies, now):
    """{owner: copy} holding a live lease now. A newer release or done copy cancels an older lease."""
    freed = max(
        [_updated(c["text"]) or OLDEST for c in copies
         if not L.Task(name, c["text"]).owner or L.Task(name, c["text"]).status == "done"],
        default=OLDEST,
    )
    out = {}
    for c in sorted(copies, key=lambda c: _updated(c["text"]) or OLDEST):
        task = L.Task(name, c["text"])
        if task.live(now) and task.status != "done" and (_updated(c["text"]) or OLDEST) >= freed:
            out[task.owner] = c
    return out


def truth(root, name, agent, now):
    """The task text `check` / `claim` must judge: another AI's live lease from anywhere, else the newest copy."""
    error = fetch(root)
    if error:
        raise RuntimeError("live task state unavailable: git fetch failed: %s" % error)
    merged_branches, _, error = merged_prs(root)
    if error:
        raise RuntimeError("live task state unavailable: GitHub not read: %s" % error)
    copies = task_copies(root, now, refs(root, now)).get(name)
    if not copies:
        raise RuntimeError("live task state unavailable: task not found on the board")
    latest, unsure = resolve_copy(name, copies)
    if unsure:
        raise RuntimeError("live task state ambiguous: %s" % unsure)
    task = L.Task(name, latest["text"])
    task_branch = task.branch
    if task_branch and task_branch not in ("main", "master") and task_branch in merged_branches:
        repo = origin_slug(root)
        data, error = github(root, [repo]) if repo else ({}, "merge timestamp unavailable")
        if error or not data.get(repo):
            raise RuntimeError("live merge evidence unavailable: %s" % (error or "repo not read"))
        if merged_task(task, latest, _merged_at(data[repo]), merged_files(root, {name: [latest]}, data[repo])):
            raise RuntimeError("task branch already merged: %s" % task_branch)
    live = live_copies(name, copies, now)
    if len(live) > 1:
        raise RuntimeError("live task state ambiguous: multiple live leases")
    others = [c for owner, c in live.items() if owner != agent]
    return (others[0] if others else latest)["text"]


# ---- collect and render --------------------------------------------------

def _parse_iso(text):
    if not text:
        return None
    try:
        return datetime.datetime.fromisoformat(str(text))
    except ValueError:
        return None


def agents_config_path(root):
    p = pathlib.Path(root) / "config" / "ai_agents.json"
    return p if p.is_file() else pathlib.Path(__file__).resolve().parent.parent / "config" / "ai_agents.json"


def _watch_state_path(root):
    root = pathlib.Path(root)
    main = main_worktree(root)
    for base in (main, root):
        cand = base / "_out" / "ai_watch" / "state.json"
        if cand.is_file():
            return cand
    return None


def load_watch_state(root):
    path = _watch_state_path(root)
    if not path:
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _limit_until(state, agent_id, now):
    rec = (state.get("availability") or {}).get(agent_id)
    until = _parse_iso(rec.get("unavailable_until")) if rec and rec.get("status") == "unavailable" else None
    lim = _parse_iso((state.get("limited") or {}).get(agent_id))
    candidates = [t for t in (until, lim) if t and t > now]
    return max(candidates) if candidates else None


def ai_limit_reason(state, agent_id, now):
    until = _limit_until(state, agent_id, now)
    rec = (state.get("availability") or {}).get(agent_id)
    if rec and rec.get("reason") == "program not found" and not (state.get("limited") or {}).get(agent_id):
        return "program not found on this PC"
    if until:
        return "limited until %s" % L.stamp(until)
    if rec and rec.get("status") == "unavailable":
        return "limited until unknown"
    if rec and rec.get("status") == "unknown":
        return "unknown (%s), asked again soon" % (rec.get("reason") or "no answer")
    return "unavailable"


def ai_skip_reason(state, reg, pinger, failover, quota, agent_id, now):
    """Empty string when `agent_id` can take work now, else a plain reason why it is skipped."""
    if not reg.enabled(agent_id):
        return "disabled by user"
    if failover and failover.is_paused(agent_id, now):
        until = failover.pause_until(agent_id, now)
        why = failover.pause_reason(agent_id)
        return "paused until %s%s" % (L.stamp(until), " (%s)" % why if why else "")
    if pinger and not pinger.is_available(agent_id, now):
        return ai_limit_reason(state, agent_id, now)
    if quota and quota.is_low(reg.min_left_percent, now):
        left = quota.min_left_percent(now)
        return "quota low (%d%% < %d%%)" % (round(left), int(reg.min_left_percent))
    return ""


def ai_statuses(root, now, quota_reader=None):
    """One line per configured AI: state + read-only quota (percent left, local reset, age)."""
    cfg_path = agents_config_path(root)
    if not cfg_path.is_file():
        return []
    reg = AgentRegistry.load(cfg_path, main_worktree(root) / "_out" / "ai_watch" / "provider_disabled")
    state = load_watch_state(root)
    pinger = AgentPinger(reg, None, root, state, now=lambda: now)
    failover = FailoverPolicy(reg, state)
    qreader = quota_reader if quota_reader is not None else QuotaReader(reg, now=lambda: now, watch_state=state)
    lines, extras = [], []
    for aid in reg.ids():
        q = pinger.read_quota(aid, qreader, now)
        if not reg.enabled(aid):
            base = "disabled by user"
        elif failover.is_paused(aid, now):
            until = failover.pause_until(aid, now)
            why = failover.pause_reason(aid)
            base = "paused until %s%s" % (L.stamp(until), " (%s)" % why if why else "")
        elif aid not in state["availability"] and aid not in state["limited"]:
            base = "unknown"
        elif pinger.is_available(aid, now):
            base = "free"
        else:
            base = ai_limit_reason(state, aid, now)
        max_age = float(reg.cfg.get("quota_parallel", {}).get("max_age_minutes", 30))
        qtext = q.format_summary(now, reg.min_left_percent, max_age_minutes=max_age) if q else "quota unknown"
        lines.append("%s | %s | %s" % (aid, base, qtext))
        if q:
            extras.extend(q.format_extra_pools(now, max_age_minutes=max_age))
    return lines + extras


def ai_calibration_lines(root, now=None):
    """One line per configured AI: calibrated tokens-per-1% (with p25..p75) or collecting status."""
    cfg_path = agents_config_path(root)
    if not cfg_path.is_file():
        return []
    reg = AgentRegistry.load(cfg_path)
    cal = QuotaCalibrator(root, now=(lambda: now) if now is not None else None)
    st = cal.load_state()
    return [cal.format_line(aid, st, now=now) for aid in reg.ids()]


def unpublished_count(root, ref, merged_heads):
    """Count commits absent from remote refs and locally known merged PR histories."""
    known = []
    if merged_heads:
        rc, out, _ = run(["git", "cat-file", "--batch-check"], root,
                         ("\n".join(sorted(merged_heads)) + "\n").encode("ascii"))
        if rc == 0:
            known = [parts[0] for line in out.splitlines() if len(parts := line.split()) >= 2 and parts[1] == "commit"]
    rc, out, _ = run(["git", "rev-list", "--count", ref, "--not", "--remotes=origin", *known], root)
    return int(out.strip()) if rc == 0 and out.strip().isdigit() else None


def collect(root, now, brief=False):
    """Everything render() / brief() need, read now. brief skips what its 5 lines do not print."""
    repos = repo_list(root)
    data = {"now": now, "repos": repos, "fetch_error": fetch(root), "root": main_worktree(root)}
    config = registry.load(pathlib.Path(root) / CLOUD_CONFIG, {})
    data["cloud_items"] = config.get("items", []) if isinstance(config, dict) else []
    data["cloud_selection"] = config.get("selection", {}) if isinstance(config, dict) else {}
    with concurrent.futures.ThreadPoolExecutor(2) as pool:      # GitHub and the AI quota readers are the slow parts
        hub = pool.submit(github, root, repos)
        ais = pool.submit(ai_statuses, root, now)
        data["github"], data["github_error"] = hub.result()
        data["ais"] = ais.result()
    data["cloud_prs"], data["cloud_error"] = cloud_github(root, data["cloud_items"])
    main = data["github"].get(repos[0]) if repos else None
    merged = {n["headRefOid"] for n in ((main or {}).get("merged") or {}).get("nodes", []) if merge_proof(n)}
    branches = refs(root, now, merged)
    data["copies"] = task_copies(root, now, branches)
    data["unpushed"] = []
    for ref, name, _, when, local in branches:
        if local and now.timestamp() - when <= RECENT_DAYS * 86400:
            count = unpublished_count(root, ref, merged)
            if count:
                data["unpushed"].append((name, count))
    data["calibration"] = [] if brief else ai_calibration_lines(root, now)
    data["skill_updates"] = "" if brief else skill_updates.board_line(root)
    return data


def _age(iso, now):
    try:
        then = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return "?"
    minutes = int((now - then).total_seconds() // 60)
    if minutes < 90:
        return "%dm" % max(minutes, 0)
    return "%dh" % (minutes // 60) if minutes < 48 * 60 else "%dd" % (minutes // 1440)


def _ci_text(state, names):
    return "CI %s%s" % (state, " (%s)" % ", ".join(names[:3]) if names else "")


def _merged_at(info):
    """{head branch: newest mergedAt or None} for one repo's merged PRs, minus heads that also have an open PR."""
    out = {}
    for n in ((info or {}).get("merged") or {}).get("nodes") or []:
        head = n.get("headRefName")
        if not merge_proof(n):
            continue
        when = None
        try:
            when = datetime.datetime.fromisoformat((n.get("mergedAt") or "").replace("Z", "+00:00"))
        except ValueError:
            pass
        if head not in out or (when and (out[head] is None or when > out[head])):
            out[head] = when
    for p in ((info or {}).get("open") or {}).get("nodes") or []:
        out.pop(p.get("headRefName"), None)        # a new PR on the same branch name is live work again
    return out


def merged_task_paths(root, oid, run=run):
    """Task paths introduced or changed by the commit landed on main."""
    rc, out, _ = run(["git", "diff", "--name-only", "--no-renames", oid + "^", oid, "--", "handoff/tasks/"], root)
    return set(out.splitlines()) if rc == 0 else set()


def merged_files(root, copies, info):
    """Read the task blobs changed by the latest proven merge per branch."""
    prs = {}
    for pr in ((info or {}).get("merged") or {}).get("nodes") or []:
        if merge_proof(pr):
            branch = pr["headRefName"]
            if pr["mergedAt"] > prs.get(branch, {}).get("mergedAt", ""):
                prs[branch] = pr
    candidates = {}
    for name, versions in copies.items():
        for copy in versions:
            for branch in {copy.get("branch"), L.fields(copy["text"]).get("Branch")} & prs.keys():
                candidates[name, branch] = merge_proof(prs[branch])
    if not candidates:
        return {}
    oids = sorted(set(candidates.values()))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        changed = dict(zip(oids, pool.map(lambda oid: merged_task_paths(root, oid), oids)))
    specs = {}
    for (name, branch), oid in candidates.items():
        path = "handoff/tasks/%s.md" % name
        if path in changed[oid]:
            specs[name, branch] = "%s:%s" % (oid, path)
    blobs = _blobs(root, sorted(set(specs.values())))
    return {key: blobs[spec] for key, spec in specs.items() if spec in blobs}


def merged_task(task, copy, merged, files=None):
    """Branch of a task whose PR already merged, else "". A merged task is not WORKING, running or STALE
    (user 2026-12-13: grill-one-round-1212 showed as working after PR #477 merged). A copy written after the merge is new work."""
    for branch in (task.f.get("Branch", ""), copy.get("branch", "")):
        if not branch or branch in ("main", "master") or branch not in merged:
            continue
        when, updated = merged[branch], _updated(copy["text"])
        if when and updated and updated <= when:
            if files is None or files.get((task.name, branch), "").replace("\r\n", "\n") == copy["text"].replace("\r\n", "\n"):
                return branch
    return ""


def digest(data):
    """The board sorted into lists; render() prints them all, brief() only counts and names."""
    now, repos = data["now"], data["repos"]
    problems, working, queued, prs, summary, idle, merged_rows = [], [], [], [], [], [], []
    running, red = [], []
    tasks = {}                      # name -> (Task, copy)
    by_branch = {}
    merged = _merged_at(data["github"].get(repos[0])) if repos else {}
    files = merged_files(data["root"], data["copies"], data["github"].get(repos[0])) if repos and data.get("root") else None
    for name, copies in sorted(data["copies"].items()):
        live = live_copies(name, copies, now)
        copy = list(live.values())[-1] if live else newest(copies)
        task = L.Task(name, copy["text"])
        tasks[name] = (task, copy)
        done_branch = merged_task(task, copy, merged, files)
        if not done_branch and files is not None and merged_task(task, copy, merged):
            problems.append("MERGE UNVERIFIED task %s: published task copy differs from the merge or is unavailable" % name)
        if len(live) > 1 and not done_branch:
            problems.append("CLASH task %s: live leases by %s" % (name, " and ".join(sorted(live))))
        for branch in {task.f.get("Branch", ""), copy["branch"]} - {"", "main"}:
            by_branch.setdefault(branch, []).append(name)
        row = L.board_line(task, now).split(" | ", 1)[1] + " | on " + copy["source"]
        eta, late = task.f.get("ETA", ""), task.f.get("Late", "")
        due = ai_status.eta_end(eta)
        overdue = bool(due and task.status != "done" and not done_branch and now.timestamp() > due)
        if eta:
            row += " | ETA %s%s%s" % (eta, " LATE" if overdue else "", " | why: " + late if late else "")
            row += "".join(" | %s: %s" % (word, task.f[key]) for word, key in (("left", "Left"), ("because", "ETA-why")) if task.f.get(key))
        answer = answer_for(data["root"], name, eta, late, now) if live and eta and data.get("root") else None
        asked = "%s challenged it: handoff.py check %s --agent <you>" % (answer["agent"], name) if answer else ""
        if asked and not overdue:
            row += " | missed %s, %s" % (answer["eta"], asked)
        if overdue and live:        # an older reason in Late does not cover the time that passed now
            problems.append("LATE task %s: past ETA %s and no new time (handoff.py eta %s <new time> --left ... --why ...)%s" % (
                name, eta, name, "; " + asked if asked else ""))
        end = task.lease_end()
        if done_branch:
            merged_rows.append("%s | PR of branch %s merged; task file still open (handoff.py tidy) | on %s" % (name, done_branch, copy["source"]))
            problems.append("MERGED task file still open, task %s: PR of branch %s merged" % (name, done_branch))
        elif live:
            working.insert(0 if overdue else len(working), row)      # late ones on top
            running.append("%s (%s)" % (name, L.vendor(task.owner)))
        elif task.status != "done" and task.f.get("Queue", "").strip().lower() == "auto":
            tier = task.f.get("Tier", "").strip() or "simple"
            reason = task.f.get("Queue-reason", "").strip() or "queued"
            queued.append("%s | tier %s | reason: %s | %s | on %s%s" % (
                name, tier, reason, L.next_step(task.text), copy["source"],
                " | ETA %s%s%s" % (eta, " LATE" if overdue else "", " | why: " + late if late else "") if eta else ""))
        elif task.lost(now):
            age = now - end.astimezone()
            age_note = " (expired over %d days)" % RECENT_DAYS if age > datetime.timedelta(days=RECENT_DAYS) else ""
            problems.append("STALE lease, task %s: %s stopped, lease ended %s%s" % (name, task.owner, task.f.get("Lease-until"), age_note))
        else:
            idle.append(row)
    for i, repo in enumerate(repos):
        info = data["github"].get(repo)
        short = repo.split("/")[1]
        if info is None:
            summary.append("%s | %s" % (repo, "NOT READ" if data["github_error"] else "not found or no access"))
            continue
        head = (info.get("defaultBranchRef") or {})
        commit = head.get("target") or {}
        state, names = ci_state(commit)
        if state == "RED":
            red.append("%s main" % short)
        open_prs = (info.get("open") or {}).get("nodes", [])
        heads = {p["headRefName"] for p in open_prs} | {head.get("name")}
        loose = [r["name"] for r in (info.get("refs") or {}).get("nodes", [])
                 if r["name"] not in heads and _age((r.get("target") or {}).get("committedDate"), now).endswith(("m", "h"))]
        summary.append("%s | %s %s %s ago %s | %s | open PRs %d%s" % (
            repo, head.get("name", "-"), (commit.get("oid") or "-")[:8], _age(commit.get("committedDate"), now),
            (commit.get("messageHeadline") or "")[:50], _ci_text(state, names), len(open_prs),
            " | pushed, no PR: " + ", ".join(loose[:4]) if loose else ""))
        for p in open_prs:
            commits = (p.get("commits") or {}).get("nodes") or [{}]
            state, names = ci_state(commits[-1].get("commit"), REQUIRED if i == 0 else ())
            labels = [l["name"] for l in (p.get("labels") or {}).get("nodes", [])]
            ref = "%s PR %d" % (short, p["number"])
            if state == "RED":
                red.append("PR %d" % p["number"] if i == 0 else ref)
            flags = [state] if state != "GREEN" else []
            if p.get("isDraft"):
                flags.append("draft")
            if p.get("mergeable") == "CONFLICTING":
                flags.append("conflict")
            owners = []
            for name in by_branch.get(p["headRefName"], []) if i == 0 else []:
                task = tasks[name][0]
                owners.append("%s (%s)" % (name, task.owner if task.live(now) else "no live lease"))
            prs.append("%s | %s | %s | %s | updated %s ago | %s | %s%s" % (
                ref, p["headRefName"], (p.get("headRefOid") or "?")[:8], _ci_text(state, names), _age(p.get("updatedAt"), now),
                ",".join(labels) or "no label", p["title"][:60], " | task " + "; ".join(owners) if owners else ""))
            if "auto-merge" in labels and state == "RED":
                problems.append("RULE %s: label auto-merge on red CI (%s)" % (ref, ", ".join(names[:3])))
            if "auto-merge" in labels and p.get("mergeable") == "CONFLICTING":
                problems.append("STUCK %s: label auto-merge but it conflicts with main" % ref)
            if "auto-merge" in labels and state in ("NONE", "PARTIAL") and _age(p.get("updatedAt"), now).endswith("d"):
                problems.append("STUCK %s: label auto-merge but required checks never ran" % ref)
            if i == 0 and not owners:
                problems.append("RULE %s (%s): no task file in handoff/tasks/" % (ref, p["headRefName"]))
    for name, count in data["unpushed"]:
        problems.append("NOT ON GITHUB: branch %s has %d commit(s) only on this PC" % (name, count))
    return {"problems": problems, "working": working, "queued": queued, "prs": prs, "summary": summary,
            "idle": idle, "running": running, "red": red, "merged": merged_rows}


MERGED_DAYS = 14                                   # merged PRs the page still shows as ticked


def _section_line(text, heading):
    """First real line under "## <heading>", else ""."""
    m = re.search(r"^## %s[ \t]*\n(.*?)(?=^## |\Z)" % heading, text, re.M | re.S)
    for line in (m.group(1) if m else "").splitlines():
        line = re.sub(r"^\s*([0-9]+[.)]|[-*])\s*", "", line).strip()
        if not handoff_tidy.EMPTY_STEP.match(line):
            return line[:240]
    return ""


def _title_of(text, name):
    return next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), name)


PART_OF = re.compile(r"^Part of `([\w.-]+)`", re.M)      # the line `split` and `link` write


def _goal(text):
    m = re.search(r"^## Goal[ \t]*\r?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def board_json(data):
    """The board as plain data for a page that shows it (Prasan's board tab, user 2027-01-01).

    One row per task file and one per recently merged PR. A row is ticked only by a merged PR:
    "done" = merged and nothing left in the task file, "merged" = code is in but the file still lists work."""
    now, repos = data["now"], data["repos"]
    info = (data["github"].get(repos[0]) if repos else None) or {}
    merged = _merged_at(info) if info else {}
    files = merged_files(data["root"], data["copies"], info) if data.get("root") else None
    open_prs = {p.get("headRefName"): p for p in (info.get("open") or {}).get("nodes") or []}
    rows = []
    for name, copies in sorted(data["copies"].items()):
        live = live_copies(name, copies, now)
        copy = list(live.values())[-1] if live else newest(copies)
        task, text = L.Task(name, copy["text"]), copy["text"]
        done_branch = merged_task(task, copy, merged, files)
        branches = [b for b in (copy.get("branch", ""), task.f.get("Branch", "")) if b not in ("", "main")]
        pr = next((open_prs[b] for b in branches if b in open_prs), None)
        blocked = _section_line(text, "Blocked")
        waiting = task.f.get("Waiting-for", "").strip() or blocked
        if done_branch:
            state = "merged" if _section_line(text, "Next") else "done"
        elif live:
            state = "working"
        elif task.status == "blocked" or waiting:
            state = "waiting"
        elif pr:
            state = "review"
        elif task.f.get("Queue", "").strip().lower() == "auto":
            state = "queued"
        else:
            state = "idle"
        # `link` keeps Updated, so a branch copy can tie with the chosen one: read the links of every tied copy
        tied = [text] + [c["text"] for c in copies if _updated(c["text"]) == _updated(text)]
        parent = next((p for t in reversed(tied) for p in PART_OF.findall(_goal(t)) if p != name), "")
        after = list(dict.fromkeys(a.strip() for t in tied for a in L.Task(name, t).f.get("After", "").split(",")
                                   if a.strip() and a.strip() != name))
        rows.append({"task": name, "part_of": parent, "after": after, "title": _title_of(text, name), "summary": _section_line(text, "สรุป"),
                     "state": state, "pr": pr.get("number") if pr else None,
                     "next": "" if state == "done" else _section_line(text, "Next"),
                     "waiting": "" if state in ("done", "merged") else waiting,
                     "owner": L.vendor(task.owner) if task.owner and state not in ("done", "merged") else "", "updated": task.f.get("Updated", ""),
                     "eta": "" if state == "done" else task.f.get("ETA", "")})
    since = now - datetime.timedelta(days=MERGED_DAYS)
    prs = []
    for node in (info.get("merged") or {}).get("nodes") or []:
        try:
            when = datetime.datetime.fromisoformat((node.get("mergedAt") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if when >= since:
            prs.append({"pr": node.get("number"), "title": node.get("title") or node.get("headRefName", ""),
                        "merged": node.get("mergedAt")})
    prs.sort(key=lambda r: r["merged"], reverse=True)
    found = digest(data)
    errors = [text for text in (data.get("fetch_error"), data.get("github_error")) if text]
    return {"made": now.isoformat(timespec="seconds"), "repo": repos[0] if repos else "", "errors": errors,
            "tasks": rows, "merged_prs": prs,
            "problems": [p for p in found["problems"] if not p.startswith("MERGED task file")]}


def _short(items, keep=4):
    return ", ".join(items[:keep]) + (" +%d more" % (len(items) - keep) if len(items) > keep else "") or "nothing"


def brief(data):
    """At most 5 short lines: cheap enough to print at every session start."""
    d = digest(data)
    quota = []
    for line in data.get("ais") or []:
        aid, state, text = (line.split(" | ", 2) + ["", ""])[:3]
        if state == "pool":                                      # extra model pools stay on the full board
            continue
        left = ["%s %s" % w for w in re.findall(r"(\w+) (\d+%)", text.split(" [LOW")[0])]
        word = state.split(" until")[0]
        quota.append("%s %s%s%s" % (aid, " ".join(left) or "quota ?", " LOW" if "[LOW" in text else "",
                                    "" if word in ("free", "unknown") else " " + word)
                     + (" STALE" if "[STALE]" in text else ""))
    warn = [w for w, bad in (("git fetch failed, branches may be old", data["fetch_error"]),
                             ("GitHub NOT read, say nothing about PR or CI", data["github_error"])) if bad]
    unread = "unknown" if data["github_error"] else None
    out = ["BOARD %s | running %d: %s | queued %d" % (L.stamp(data["now"]), len(d["running"]), _short(d["running"], 3),
                                                       len(d["queued"])),
           "red: %s | %d problem(s)" % (unread or _short(d["red"], 5), len(d["problems"])),
           "quota left: %s" % (" | ".join(quota) or "unknown")]
    if warn:
        out.append("WARNING " + "; ".join(warn))
    out.append("details: python tools/handoff.py board")
    return "\n".join(l[:200] for l in out)


def render(data, show_all=False):
    now = data["now"]
    d = digest(data)
    problems, working, queued, prs, summary, idle = (d[k] for k in ("problems", "working", "queued", "prs", "summary", "idle"))
    out = ["LIVE BOARD %s (read now, saved nowhere)" % L.stamp(now)]
    if data["fetch_error"]:
        out.append("WARNING git fetch failed (%s): branch data may be OLD" % data["fetch_error"])
    if data["github_error"]:
        out.append("WARNING GitHub not read (%s): do NOT report any PR or CI status" % data["github_error"])
    tracked = cloud_rows(data.get("cloud_items", []), data.get("cloud_prs", {}), data.get("cloud_error", "") or data.get("github_error", ""))
    if tracked:
        out.append("\n== CLOUD PR TRACKING (%d)" % len(tracked))
        out += tracked
    cands = cloud_candidates(data, data.get("cloud_selection"))
    if cands["eligible"] or cands["unknown"]:
        out.append("\n== CLOUD CANDIDATES (eligible %d | blocked %d | unknown %d)" % (
            len(cands["eligible"]), len(cands["blocked"]), len(cands["unknown"])))
        out += [c["brief"] for c in cands["eligible"]]
        out += ["UNKNOWN: " + u for u in cands["unknown"][:3]]
    if not show_all:   # the MERGED section below already counts these; one line each made a quarter of the board (tokens)
        problems = [p for p in problems if not p.startswith("MERGED task file still open")]
    for title, rows in (("PROBLEMS", problems), ("WORKING NOW (live lease): task | owner | until | sha | next | source", working),
                        ("QUEUED (auto-dispatch): task | tier | reason | next | source", queued),
                        ("OPEN PRS", prs), ("REPOS", summary)):
        out.append("\n== %s (%d)" % (title, len(rows)))
        out += rows or ["none"]
    out.append("\n== IDLE: %d unfinished tasks with no live lease%s" % (len(idle), "" if show_all else " (--all lists them)"))
    if show_all:
        out += idle
    if d["merged"]:
        out.append("\n== MERGED: %d tasks whose PR merged but the task file is still open%s" % (
            len(d["merged"]), "" if show_all else " (--all lists them)"))
        if show_all:
            out += d["merged"]
    ais = data.get("ais") or []
    if ais:
        out.append("\n== AIS (%d)" % len(ais))
        out += ais
    calib = data.get("calibration") or []
    if calib:
        out.append("\n== CALIBRATION (%d)" % len(calib))
        out += calib
    skills_line = data.get("skill_updates") or ""
    if skills_line:
        out.append("\n" + skills_line)
    return "\n".join(out)
