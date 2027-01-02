"""Every AI that works here is told HOW TO READ, not only how to answer.

Asked 2026-09-22 (A26-93): Codex and Antigravity could still open all of
main.py (~38k tokens) to find one function. tools/ai_brief.txt only covered
the answer style. The read rules now sit in AGENTS.md (Codex), GEMINI.md
(Antigravity) and ai_brief.txt (every agy prompt). This keeps all three.

Extended 2026-12-02 (ai-rules-gen-1202): CLAUDE.md, AGENTS.md, GEMINI.md, and
tools/ai_brief.txt are generated from ONE shared source in docs/ai_rules/ via
tools/build_ai_rules.py. This check fails on any hand-edit or stale output,
verifies CRLF line endings, and keeps CLAUDE.md within the 160-line budget.

Extended 2027-01-01 (rules-slim-0101): the rules for working on a task moved out of
the always-loaded files into docs/ai_rules/packs/task_work.md, because every call of
every chat paid for them. A rule that nobody opens is a lost rule, so this keeps the
pointer, the pack, its copy in the split repos, and the size of the loaded files.
"""
import importlib.util
import sys
import qc as F

AREA = "tools"
TITLE = "every AI is told how to read and generated rule files stay in sync"

MUST = ("systems.py which", "40-100 lines", "300 lines", "already read", "failing line only")
MAX_CLAUDE_LINES = 160
PACK = "docs/ai_rules/packs/task_work.md"
MOVED = ("Mandatory Handoff-First", "Project lifecycle", "Provider controls", "Scope & auto-split", "Task decisions", "Five steps",
         "Leases & board", "Shared memory", "Change log", "Merging", "Completion and recovery", "Agents (", "Stall and end", "Records",
         "Plan & fast delivery", "Model tiers and roles", "Tests, locks and packages", "How work is run here", "Working beside other AIs")
IN_EVERY_ENTRY = ("Never cut: tests, error handling", "Model for the work", "Disagree honestly", "Root cause", "Cameras in tests",
                  "Questions and grilling", "Report every finding", "Protected data", "Finish time")
MAX_BYTES = {"CLAUDE.md": 17000, "GEMINI.md": 18000, "AGENTS.md": 20000, "AI_RULES.md": 17500}


def _load_builder_cls():
    path = F.CODE / "tools" / "build_ai_rules.py"
    spec = importlib.util.spec_from_file_location("mice_build_ai_rules", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.AiRulesBuilder


def run(t):
    for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", "tools/ai_brief.txt"):
        text = (F.CODE / name).read_text(encoding="utf-8", errors="replace")
        gone = [m for m in MUST if m not in text]
        t.ok(not gone, "%s carries the read rules" % name,
             "missing: %s - an agent reads whole files again" % ", ".join(gone))

    # user 2026-12-11: experiment and thesis data is never deleted or summarized away, by any AI or script.
    for name in ("AI_RULES.md", "CLAUDE.md", "AGENTS.md", "GEMINI.md", "tools/ai_brief.txt", "tools/split_template/RULES.md"):
        text = (F.CODE / name).read_text(encoding="utf-8", errors="replace").lower()
        t.ok("thesis data" in text or "protected data (user" in text, "%s protects experiment and thesis data" % name)

    builder = _load_builder_cls()(repo_root=F.CODE)
    expected = builder.build_all()
    t.ok(len(expected) >= 4, "docs/ai_rules/manifest.json defines all 4 rule targets",
         "got %d targets" % len(expected))
    drifted = builder.check_all()
    t.ok(not drifted, "generated AI rule files match docs/ai_rules/ (build_ai_rules.py)",
         "out of sync (run python tools/build_ai_rules.py): %s" % ", ".join(drifted))

    claude_lines = len((F.CODE / "CLAUDE.md").read_bytes().splitlines())
    t.ok(claude_lines <= MAX_CLAUDE_LINES,
         "CLAUDE.md stays within %d lines" % MAX_CLAUDE_LINES,
         "CLAUDE.md has %d lines (> %d)" % (claude_lines, MAX_CLAUDE_LINES))

    pack = (F.CODE / PACK).read_text(encoding="utf-8")
    t.ok(all(m in pack for m in MOVED), "the task rules are all in %s" % PACK, "gone: %s" % [m for m in MOVED if m not in pack])
    for name, most in MAX_BYTES.items():
        raw = (F.CODE / name).read_bytes()
        lost = [m for m in IN_EVERY_ENTRY if m not in raw.decode("utf-8")]
        t.ok(not lost, "%s carries the rules for every answer" % name, "gone: %s" % lost)
        gate = [ln for ln in raw.decode("utf-8").splitlines()[:15] if PACK in ln and "BEFORE you change a file" in ln]
        t.ok(gate, "%s sends the AI to the task rules before it changes a file" % name, "no pointer in the first 15 lines")
        t.ok(len(raw) <= most, "%s stays small, every call pays for it" % name,
             "%d bytes (> %d): put rules that only some work needs in a pack" % (len(raw), most))
    t.ok(PACK in (F.CODE / "config" / "shared_rules.json").read_text(encoding="utf-8"), "the split repos get the task rules too",
         "their CLAUDE.md points to a file they do not have")
