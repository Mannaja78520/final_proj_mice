"""Test tools/skill_use.py against small synthetic Claude and Codex JSONL logs."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import skill_use  # noqa: E402

sys.path.insert(0, str(F.CODE / "qc" / "checks"))
import check_web_skills  # noqa: E402

AREA = "tools"
TITLE = "skill_use verifies opened skills from local logs without false reds"
SLOW = False


def _write_jsonl(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _claude_tool(name, inp, cwd=None):
    rec = {
        "type": "assistant",
        "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]},
    }
    if cwd:
        rec["cwd"] = cwd
    return json.dumps(rec)


def _codex_meta(cwd):
    return json.dumps({"type": "session_meta", "payload": {"cwd": cwd}})


def _codex_exec(cmd):
    return json.dumps({"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "input": cmd}})


def _codex_fc(cmd):
    return json.dumps({
        "type": "response_item",
        "payload": {"type": "function_call", "name": "shell", "arguments": json.dumps({"command": cmd})},
    })


def run(t):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        wt = root / "worktrees" / "demo-web-1223"
        other_wt = root / "worktrees" / "other-branch-9999"
        c_dir = root / "claude"
        x_dir = root / "codex"
        now = time.time()

        # 1. Claude Skill tool + Read SKILL.md + broken line
        c_log = c_dir / "proj-a" / "s1.jsonl"
        _write_jsonl(c_log, [
            "{not valid json",
            _claude_tool("Skill", {"skill": "webapp-design"}, cwd=str(wt)),
            _claude_tool("Read", {"file_path": str(wt / ".agents" / "skills" / "impeccable" / "SKILL.md")}),
        ])
        # 2. Claude log from another worktree (must NOT leak into wt)
        _write_jsonl(c_dir / "proj-a" / "s_other.jsonl", [
            _claude_tool("Skill", {"skill": "break-ui"}, cwd=str(other_wt)),
        ])
        # 3. Codex exec + function_call referencing SKILL.md
        _write_jsonl(x_dir / "2026" / "12" / "r1.jsonl", [
            _codex_meta(str(wt)),
            "{broken line",
            _codex_exec("cat .agents/skills/agent-browser/SKILL.md"),
            _codex_fc("Get-Content .agents\\skills\\fix-layout-shift\\SKILL.md"),
        ])
        # 4. Old log before `since` (must be skipped)
        old_log = c_dir / "proj-a" / "s_old.jsonl"
        _write_jsonl(old_log, [_claude_tool("Skill", {"skill": "old-skill"}, cwd=str(wt))])
        os.utime(old_log, (now - 10000, now - 10000))

        found = skill_use.opened("claude/demo-web-1223", wt, claude_dir=c_dir, codex_dir=x_dir, since=now - 60)
        t.ok(found is not None, "finds logs belonging to worktree", str(found))
        t.eq(found.get("claude"), {"webapp-design", "impeccable"}, "claude skills extracted and broken line skipped")
        t.eq(found.get("codex"), {"agent-browser", "fix-layout-shift"}, "codex exec and function_call skills extracted")

        # All named skills opened -> pass
        missing, note = skill_use.unopened(
            ["webapp-design", "impeccable", "agent-browser", "fix-layout-shift"], found
        )
        t.eq(missing, [], "no missing skills when all opened")
        t.eq(note, "", "empty note when all opened")

        # Only named, never opened (including one opened only in another worktree) -> red with skill name + how
        missing, note = skill_use.unopened(["webapp-design", "break-ui"], found)
        t.eq(missing, ["break-ui"], "unopened skill reported as missing")
        t.contains(note, "break-ui", "note names missing skill")
        t.contains(note, ".agents/skills/break-ui/SKILL.md", "note says how to open missing skill")

        # Command naming worktree folder from parent cwd matches the branch
        c_parent = root / "claude-parent"
        _write_jsonl(c_parent / "p" / "s2.jsonl", [
            _claude_tool("Bash", {"command": "cd worktrees/demo-web-1223 && git add -A && git commit -m x"}, cwd=str(root)),
            _claude_tool("Bash", {"command": "cat .agents/skills/animate/SKILL.md"}),
        ])
        f_parent = skill_use.opened("claude/demo-web-1223", wt, claude_dir=c_parent, codex_dir=root / "none", since=now - 60)
        t.ok(f_parent is not None and "animate" in f_parent.get("claude", set()),
             "chat naming worktree folder in command counts as belonging", str(f_parent))

        # A chat that only reads or names the branch lends it no skills
        c_look = root / "claude-look"
        _write_jsonl(c_look / "p" / "s3.jsonl", [
            _claude_tool("Bash", {"command": "cd worktrees/demo-web-1223 && git status"}, cwd=str(root)),
            _claude_tool("Read", {"file_path": str(wt / "a.html")}),
            _claude_tool("Skill", {"skill": "break-ui"}),
        ])
        t.eq(skill_use.opened("claude/demo-web-1223", wt, claude_dir=c_look, codex_dir=root / "none",
                              since=now - 60), None, "a chat that only looked at the branch does not count")

        # A chat that edits a file of the branch counts
        c_edit = root / "claude-edit"
        _write_jsonl(c_edit / "p" / "s4.jsonl", [
            _claude_tool("Edit", {"file_path": str(wt / "a.html")}, cwd=str(root)),
            _claude_tool("Skill", {"skill": "break-ui"}),
        ])
        f_edit = skill_use.opened("claude/demo-web-1223", wt, claude_dir=c_edit, codex_dir=root / "none",
                                  since=now - 60)
        t.eq((f_edit or {}).get("claude"), {"break-ui"}, "a chat that edited a file of the branch counts")

        # No log -> cannot be proven, never red
        t.eq(skill_use.opened("claude/missing", root / "nope-wt", claude_dir=c_dir, codex_dir=x_dir, since=now - 60),
             None, "returns None when no log matches worktree")
        missing, note = skill_use.unopened(["webapp-design"], None)
        t.eq(missing, [], "no log is never missing")
        t.contains(note, "cannot be proven", "no log says cannot be proven")

        # Gemini owner -> cannot be proven, never red
        missing, note = skill_use.unopened(["webapp-design", "break-ui"], found, owner="gemini")
        t.eq(missing, [], "gemini owner is never missing")
        t.contains(note, "cannot be proven", "gemini says cannot be proven")
        t.contains(note, "Gemini", "gemini note mentions Gemini")

        # check_web_skills.real_use_gap integration (local vs GITHUB_ACTIONS)
        page = "main_python/web/hub/parts/a.html"
        note_file = "docs/changelog/entries/x.md"
        base5 = "Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift\n"
        proof = "Web proof: hub page, 390 and 1280 px, console errors 0, clicked Save\n"
        old_ga = os.environ.get("GITHUB_ACTIONS")
        try:
            os.environ.pop("GITHUB_ACTIONS", None)
            gap_txt = check_web_skills.real_use_gap([page, note_file], lambda f: base5 + proof, found=found)
            t.contains(gap_txt, "break-ui", "real_use_gap names missing skill")
            t.contains(gap_txt, ".agents/skills/break-ui/SKILL.md", "real_use_gap says how to open missing skill")

            os.environ["GITHUB_ACTIONS"] = "true"
            t.eq(check_web_skills.real_use_gap([page, note_file], lambda f: base5 + proof, found=found),
                 "", "GITHUB_ACTIONS skips local log check")
        finally:
            if old_ga is None:
                os.environ.pop("GITHUB_ACTIONS", None)
            else:
                os.environ["GITHUB_ACTIONS"] = old_ga
