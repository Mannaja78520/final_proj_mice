"""tools/task_cost.py: tokens are counted once and land on the task whose folder the chat used."""
import json
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import task_cost as T  # noqa: E402

AREA = "tools"
TITLE = "task cost: tokens per merged pull request"
SLOW = False


def line(ident, branch, path=None):
    content = [{"type": "tool_use", "name": "Read", "input": {"file_path": path}}] if path else []
    return json.dumps({"requestId": ident, "gitBranch": branch, "message": {
        "id": ident, "model": "claude-sonnet", "usage": {"input_tokens": 100}, "content": content}})


def run(t):
    with tempfile.TemporaryDirectory() as tmp:
        log = [line("a", "claude/first"), line("a", "claude/first"),
               line("b", "HEAD", "E:\\repo\\.staging\\my-task\\tools\\x.py"), line("c", "HEAD"), "not json usage"]
        (Path(tmp) / "s.jsonl").write_text("\n".join(log), encoding="utf-8")
        got = T.task_tokens(tmp)
    t.eq(got["first"], 100, "a call logged twice counts once, under its branch")
    t.eq(got["my-task"], 200, "a worktree path moves this call and the next ones to that task")
    files = [{"path": "tools/a.py", "additions": 5}, {"path": "docs/b.md", "additions": 50},
             {"path": "CLAUDE.md", "additions": 1}]
    t.eq(T.code_lines(files), 5, "records and generated copies are not code")
    pr = {"number": 1, "headRefName": "claude/my-task", "mergedAt": "2026-01-02T00:00:00Z",
          "files": files, "commits": 3}
    row = T.rows([pr], got)[0]
    t.eq((row["lines"], row["commits"], row["tokens"]), (5, 3, 200), "a PR gets its task's tokens")
    t.ok("1 PRs" in T.medians([row]) and "-" in T.medians([]), "medians also work with no PR")
