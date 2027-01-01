"""Is there a written plan before the work, and does it cover the work? One answer for the task tools and for QC.

    python tools/plan_gate.py                              what this branch still misses (nothing = fine)
    python tools/plan_gate.py review <task> [--by claude]  another AI argues against the plan, at most 2 rounds

WHY (user 2026-12-23): the rules asked for a plan first, but most branches of that day wrote the
task file together with the code or left the template text in it. Agreed the same day:
- small (under 4 files and 150 lines, nothing risky): no plan;
- medium: a short plan, committed before the change grows past that size;
- large (8 files) or risky: the plan is also argued with one other AI, at most 2 rounds.
Short is where a plan starts, not its limit: it must name every file the change really touches.
`gap` reads one task file, `branch_gap` reads the history of a branch.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = "tools/plan_gate.py"
LEAST = 40                     # characters of real plan text; "fix it" is not a plan
PLAN_SECTIONS = ("Plan", "Doing now", "Next", "Next step", "Next steps")
FILES, LINES = 4, 150          # from here a change needs a plan (user 2026-12-23)
LARGE = 8                      # from here another AI reads the plan too
ROUNDS = 2                     # then the writer or the user decides, so two AIs never argue for ever
NOT_CODE = ("docs/", "handoff/", "qc/checks/")            # notes, and tests: they never make a change "bigger"
RULES = "docs/ai_rules/"
NO_COUNT = (".md", ".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".ico")
# A mistake here stops every AI, every page or the robot: always a plan and a second AI.
RISK = (RULES, ".github/", "qc/run_qc.py", "qc/lib/", "tools/handoff.py", "tools/handoff_lease.py",
        "tools/limitwatch/", "tools/ai_watch.py", "tools/plan_gate.py", "config/ai_agents.json",
        "config/ai_model_tiers.json", ".claude/settings.json", "tools/hooks.py", "tools/objection.py", "main_python/hub_auth.py", "firmware/src/core/", "uninstall.ps1")
BRIEF = "tools/ai_brief.txt"
LATE = re.compile(r"^Late plan:[ \t]*(\S.{14,})$", re.M)
ENTRIES = "docs/changelog/entries/"
HOW = "write ## Goal and ## Doing now (what, which files, how it is checked) in the task file and commit it"


def _section(text, name):
    m = re.search(r"^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(name), text, re.M | re.S)
    return m.group(1) if m else ""


def _real(body):
    """The text a person or an AI wrote: no template placeholders, comments or list marks."""
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    # <the next concrete step ...> goes; <id>, "< 4 files" and "a -> b" are real text, so one line at a time.
    body = re.sub(r"<[A-Za-z][^<>\n]*\s[^<>\n]*>", "", body)
    return " ".join(re.sub(r"^[\s\-*\d.)]+", "", line).strip() for line in body.splitlines()).strip()


def gap(text):
    """What a task file still misses before work may start; '' when it has a goal and a plan."""
    text = text.replace("\r\n", "\n")
    header = re.search(r"^Goal:[ \t]*(\S.*)$", text.split("\n## ", 1)[0], re.M)
    if not header and not _real(_section(text, "Goal")):
        return "no goal"
    if len(" ".join(_real(_section(text, s)) for s in PLAN_SECTIONS).strip()) < LEAST:
        return "no plan"
    return ""


def is_code(path):
    return path.startswith(RULES) or not (path.startswith(NOT_CODE) or path.endswith(NO_COUNT))


def risky(files):
    return [f for f in files if f.startswith(RISK)]


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout if p.returncode == 0 else None


def built_pages(root):
    """Files a program writes (tools/build_web.py, tools/build_ai_rules.py): their sources count, not they."""
    try:
        data = json.loads((Path(root) / "tools" / "web_build.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {BRIEF}
    out = {BRIEF, "main_python/api_index.json"} | {p["out"] for p in data.get("pages", []) if "out" in p}
    for app in data.get("inline_apps", []) + [data.get("studio", {}).get("path", "-")]:
        out |= {app + "/index.html", app + "/index.legacy.html"}
    studio = data.get("studio", {}).get("path", "-")
    return out | {studio + "/app.js", studio + "/app.legacy.js"}


def change(root, base, sha="HEAD"):
    """({code file: changed lines}) of base...sha as one sum; a deleted file counts, a built page does not."""
    built, out = built_pages(root), {}
    text = _git(root, "-c", "core.quotepath=off", "diff", "--numstat", "--no-renames", "%s...%s" % (base, sha)) or ""
    for line in text.splitlines():
        add, gone, path = line.split("\t", 2)
        if is_code(path) and path not in built:
            out[path] = sum(int(n) for n in (add, gone) if n.isdigit())
    return out


def size(files):
    """(files, lines); the four language files of one page count as one file."""
    groups = {}
    for path, lines in files.items():
        key = re.sub(r"/lang/[a-z]{2}\.json$", "/lang/", path)
        groups[key] = max(groups.get(key, 0), lines)
    return len(groups), sum(groups.values())


def level(files):
    """small = no plan, medium = a plan, large = a plan that another AI argued with."""
    count, lines = size(files)
    if count >= LARGE or risky(files):
        return "large"
    return "medium" if count >= FILES or lines >= LINES else "small"


def uncovered(files, plan):
    """Changed files the plan does not name: by path, by file name, or by a folder at least two deep."""
    folders = re.findall(r"[\w.\-]+(?:/[\w.\-]+)+/(?![\w.\-])", plan)
    return [f for f in files if f not in plan and not any(f.startswith(d) for d in folders)
            and not re.search(r"(?<![\w.\-/])%s(?![\w\-])" % re.escape(f.rsplit("/", 1)[-1]), plan)]


def plan_text(text):
    return "\n".join(_real(_section(text.replace("\r\n", "\n"), s)) for s in PLAN_SECTIONS)


def review_gap(text):
    """'' when another AI agreed with the plan, or two rounds are over and the decision is written down."""
    body = _section(text.replace("\r\n", "\n"), "Plan review")
    said = re.findall(r"^- Round \d+, \S+: (APPROVE|CHANGES)", body, re.M)
    if said and said[-1] == "APPROVE":
        return ""
    if not said:
        return "no other AI has read the plan: python tools/plan_gate.py review <task>"
    if len(said) < ROUNDS:
        return "the other AI asked for changes: change the plan or answer it, then ask once more"
    return "" if re.search(r"^Plan decision:[ \t]*\S.{14,}$", body, re.M) else (
        "%d rounds without agreement: write 'Plan decision: <who> - <which way and why>' under ## Plan review" % ROUNDS)


def branch_gap(root=ROOT, main="origin/main"):
    """What this branch's plan misses; '' when it is fine, small, or older than this gate."""
    base = (_git(root, "merge-base", main, "HEAD") or "").strip()
    if not base:
        return ""
    if re.search(r"^batch: #\d", _git(root, "log", "--first-parent", "--merges", "--format=%s", base + "..HEAD") or "", re.M):
        return ""              # built by tools/batch_land.py from pull requests; each one was judged alone
    commits = (_git(root, "rev-list", "--reverse", "--topo-order", "--no-merges", base + "..HEAD") or "").split()
    # With merge commits only, the branch may still carry edits that were made inside a merge.
    if _git(root, "cat-file", "-e", (commits[0] + "^" if commits else base) + ":" + SELF) is None:
        return ""              # the branch started before this gate existed
    files = change(root, base)
    need = level(files)
    if need == "small":
        return ""
    plans, loose, last, late_at, grown = [], [], {}, "", False
    early, told = set(), {}    # task files planned before the branch grew; every reviewed plan text of each one
    for sha in commits:
        touched = (_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", sha) or "").splitlines()
        # The size is asked before this commit's own plan counts: plan and code in one commit is not "first".
        if not plans and not grown and level(change(root, base, sha)) != "small":
            grown, late_at = True, sha[:8]
            early = set(told)
        for f in touched:
            if f.startswith("handoff/tasks/") and f.endswith(".md"):
                text = _git(root, "show", "%s:%s" % (sha, f)) or ""
                if gap(text) or re.search(r"^Status:[ \t]*done\b", _git(root, "show", "%s:%s" % (base, f)) or "", re.M):
                    continue   # no plan, or the plan of a task that was finished before this branch
                told[f] = told.get(f, "") + ("" if review_gap(text) else "\n" + plan_text(text))
                if len(uncovered(files, plan_text(text))) < len(files):
                    plans.append(plan_text(text))
                    last[f] = text
                else:
                    loose.append(plan_text(text))      # another task: it names nothing that changed here
    if not plans and not loose:
        return "%d files and %d lines changed without a plan: %s" % (size(files) + (HOW,))
    left = uncovered(files, "\n".join(plans or loose))
    if left:
        return ("the plan does not name %s. Extend ## Doing now in the task file (file, why, how it is checked)"
                % ", ".join(left[:6]) + (" and %d more" % (len(left) - 6) if len(left) > 6 else ""))
    entries = (_git(root, "diff", "--name-only", "--diff-filter=d", base, "HEAD") or "").splitlines()
    # A plan that came first and was extended later is not late, even when it first named other files.
    if late_at and not early & set(last) and not any(
            LATE.search(_git(root, "show", "HEAD:" + f) or "") for f in entries if f.startswith(ENTRIES)):
        return ("the change was already past the size of a small one in commit %s, before a plan was committed. Add "
                "'Late plan: <why it came late>' to the change-log entry" % late_at)
    import objection            # here: objection.py reads this module
    if last and objection.applies(root, main) and all(objection.gap(t) or objection.missing(t, root, base) for t in last.values()):
        return "no record that the ask was questioned: %s (a cited path must exist or be in the plan)" % (objection.HOW % next(iter(last)))
    open_plans = [t for t in last.values() if review_gap(t)]
    left = uncovered(files, "\n".join(told[f] for f, t in last.items() if not review_gap(t)))
    if need == "large" and left:
        why = "touches " + risky(files)[0] if risky(files) else "%d files" % size(files)[0]
        return "large or risky change (%s): %s" % (why, review_gap(open_plans[-1]) if open_plans else (
            "the reviewed plan does not name " + ", ".join(left[:6])))
    return ""


ASK = ("You did not write this plan and must argue against it. Read the task file %s and the files it names, with your "
       "file reading tools only: run no command, edit nothing. Look for: a wrong assumption (check it in the code), a "
       "missed file or caller, work of others or data that could be lost, a missing test, a simpler way. If earlier "
       "rounds are answered in ## Plan review, weigh the answers and do not repeat them. At most 8 lines, only what you "
       "are over 80%% sure of. End with one last line, exactly VERDICT: APPROVE or VERDICT: CHANGES")


def review(name, by="claude", root=ROOT, ask=None):
    """One round: the first AI that answers, another vendor before a fresh chat of the writer's own."""
    path = Path(root) / "handoff" / "tasks" / (Path(name).stem + ".md")
    text = path.read_text(encoding="utf-8")
    if gap(text):
        return "refused: the task has %s. First %s" % (gap(text), HOW)
    done = len(re.findall(r"^- Round \d+, ", _section(text, "Plan review"), re.M))
    if done >= ROUNDS:
        return "refused: %d rounds are over. %s" % (done, review_gap(text) or "The plan is settled.")
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import handoff_lease as L
    by = by.split(":")[0]
    by_vendor = L.vendor(by)
    for who in sorted(("codex", "gemini", "claude"), key=lambda w: L.vendor(w) == by_vendor):
        answer = (ask or _ask)(who, ASK % path.relative_to(root).as_posix(), root)
        verdict = re.findall(r"^\W*VERDICT:\W*(APPROVE|CHANGES)\W*$", answer or "", re.M)
        if not verdict:
            continue           # switched off, out of quota or no clear answer: never a pass
        points = [re.sub(r"^[\s\-*#]+", "", x) for x in answer.splitlines() if x.strip() and "VERDICT:" not in x]
        if L.vendor(who) == by_vendor:
            points.append("(a fresh chat of the writer's own AI: no other one was free)")
        entry = "- Round %d, %s: %s\n%s" % (done + 1, who, verdict[-1], "".join("  - %s\n" % x for x in points[-10:]))
        if "\n## Plan review" not in text:
            text = text.rstrip() + "\n\n## Plan review\n"
        head, rest = text.split("\n## Plan review", 1)
        old, mark, after = rest.partition("\n## ")
        path.write_text(head + "\n## Plan review" + old.rstrip() + "\n" + entry + mark + after, encoding="utf-8",
                        newline="\n")
        return "%s says %s (round %d of %d), written in %s" % (who, verdict[-1], done + 1, ROUNDS, path.name)
    return "refused: no AI gave a clear answer; the plan is not reviewed"


def _ask(who, prompt, root):
    try:
        p = subprocess.run([sys.executable, str(ROOT / "tools" / "ai_advisor.py"), "--provider", who, "--raw", "--cwd",
                            str(root), "--ask", prompt], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return ""
    return p.stdout if p.returncode == 0 else ""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do")
    r = sub.add_parser("review")
    r.add_argument("task")
    r.add_argument("--by", default="claude", help="the AI that wrote the plan")
    a = ap.parse_args(argv)
    said = review(a.task, a.by) if a.do else branch_gap()
    print(said or "plan: ok")
    return 1 if (said and not a.do) or said.startswith("refused") else 0


if __name__ == "__main__":
    sys.exit(main())
