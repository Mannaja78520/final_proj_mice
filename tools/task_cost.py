"""Tokens, added code and commits per merged pull request, to compare before and after a rule change.

    python tools/task_cost.py                     merged PRs, newest 100
    python tools/task_cost.py --split 2026-12-25  medians before and from that day

Tokens: Claude logs on this PC only, matched to a PR by its .staging/<task> folder (or branch
name), weighted by API price ratios (not the quota formula). Codex and Gemini work is not
counted, and a chat that serves two tasks is split only roughly: read medians, not single rows.
"""
import argparse
import collections
import json
import re
import statistics
import subprocess
from pathlib import Path

LOGS = Path.home() / ".claude" / "projects"
WORKTREE = re.compile(r"\.staging[/\\]+([A-Za-z0-9][A-Za-z0-9_-]*)")
SKIP = ("docs/", "handoff/")
MADE = ("AI_RULES.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "index.legacy.html", "app.legacy.js")


def weight(usage, model):
    """One call in 'Sonnet input tokens': cache read .1, cache write 2 or 1.25, output 5."""
    made = usage.get("cache_creation_input_tokens", 0)
    hour = (usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
    n = (usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0) * .1
         + hour * 2 + (made - hour) * 1.25 + usage.get("output_tokens", 0) * 5)
    for name, price in (("opus", 5 / 3), ("haiku", 1 / 3), ("fable", 10 / 3)):
        if name in (model or ""):
            return n * price
    return n


def short(branch):
    """A branch and its .staging worktree folder share the last part of the name."""
    return (branch or "").split("/")[-1]


def task_tokens(root=LOGS):
    """{task: weighted tokens}. Reads numbers, tool paths and branch names, never chat text.

    A chat's call belongs to the last .staging/<task> folder one of its tools touched, else to
    the branch the log line names. A call logged twice counts once.
    """
    total, seen = collections.Counter(), set()
    for path in Path(root).rglob("*.jsonl"):
        task = ""
        with path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get("message")
                if not isinstance(m, dict) or not m.get("usage"):
                    continue
                for block in m.get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        found = WORKTREE.findall(json.dumps(block.get("input")))
                        if found:
                            task = found[-1]
                key = (m.get("id"), d.get("requestId"))
                if key in seen:
                    continue
                seen.add(key)
                total[task or short(d.get("gitBranch"))] += weight(m["usage"], m.get("model"))
    return total


def code_lines(files):
    """Added lines a person or AI wrote: no records, no generated copies."""
    return sum(f["additions"] for f in files
               if not f["path"].startswith(SKIP) and not f["path"].endswith(MADE))


QUERY = """query($owner: String!, $name: String!, $n: Int!) { repository(owner: $owner, name: $name) {
  pullRequests(states: MERGED, first: $n, orderBy: {field: CREATED_AT, direction: DESC}) { nodes {
    number headRefName mergedAt commits { totalCount } files(first: 100) { nodes { path additions } } } } } }"""


def merged(limit):
    """Newest merged pull requests, at most 100 (one GitHub page)."""
    r = subprocess.run(["gh", "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}",
                        "-F", "n=%d" % min(limit, 100), "-f", "query=" + QUERY],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise SystemExit("gh: " + r.stderr.strip()[-300:])
    return [{**p, "files": p["files"]["nodes"], "commits": p["commits"]["totalCount"]}
            for p in json.loads(r.stdout)["data"]["repository"]["pullRequests"]["nodes"]]


def rows(prs, tokens):
    return [{"pr": p["number"], "day": p["mergedAt"][:10], "lines": code_lines(p["files"]),
             "commits": p["commits"], "tokens": tokens.get(short(p["headRefName"]), 0)}
            for p in sorted(prs, key=lambda p: p["mergedAt"])]


def medians(part):
    seen = [r["tokens"] for r in part if r["tokens"]]
    return "%d PRs, median added lines %s, commits %s, tokens %s (%d with Claude logs)" % (
        len(part),
        statistics.median(r["lines"] for r in part) if part else "-",
        statistics.median(r["commits"] for r in part) if part else "-",
        "%.0fk" % (statistics.median(seen) / 1000) if seen else "-", len(seen))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--split", help="YYYY-MM-DD: compare PRs merged before it with PRs from that day")
    a = ap.parse_args(argv)
    out = rows(merged(a.limit), task_tokens())
    if a.split:
        print("before %s: %s" % (a.split, medians([r for r in out if r["day"] < a.split])))
        print("from   %s: %s" % (a.split, medians([r for r in out if r["day"] >= a.split])))
    else:
        for r in out:
            print("#%(pr)-5d %(day)s  lines %(lines)-6d commits %(commits)-3d" % r, "tokens %.0fk" % (r["tokens"] / 1000))


if __name__ == "__main__":
    main()
