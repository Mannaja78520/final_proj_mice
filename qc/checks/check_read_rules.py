"""Every AI that works here is told HOW TO READ, not only how to answer.

Asked 2026-09-22 (A26-93): Codex and Antigravity could still open all of
main.py (~38k tokens) to find one function. tools/ai_brief.txt only covered
the answer style. The read rules now sit in AGENTS.md (Codex), GEMINI.md
(Antigravity) and ai_brief.txt (every agy prompt). This keeps all three.

Extended 2026-12-02 (ai-rules-gen-1202): CLAUDE.md, AGENTS.md, GEMINI.md, and
tools/ai_brief.txt are generated from ONE shared source in docs/ai_rules/ via
tools/build_ai_rules.py. This check fails on any hand-edit or stale output,
verifies CRLF line endings, and keeps CLAUDE.md within the 160-line budget.
"""
import importlib.util
import sys
import qc as F

AREA = "tools"
TITLE = "every AI is told how to read and generated rule files stay in sync"

MUST = ("systems.py which", "40-100 lines", "300 lines", "already read", "failing line only")
MAX_CLAUDE_LINES = 160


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
