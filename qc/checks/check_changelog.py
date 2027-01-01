"""Every change adds a short change-log entry (patch-notes style: kind + one plain line, optional problem/method/numbers).

Asked 2026-11-25: the project report needs, per version, what changed, how it
works, the problem and the method that fixed it. Entries are one file each
(docs/changelog/entries/) so parallel agents never clash; docs/CHANGELOG.md is
generated. This validates the entries and the page, proves the validator can
fail, and fails a branch that changes code without adding an entry.
"""
import re
import importlib.util
import subprocess
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "every change has a change-log entry and the page is current"
SLOW = False
# Paths whose change needs no entry (records, generated pages, task notes). Data: add a prefix.
EXEMPT = ("docs/changelog/", "docs/CHANGELOG.md", "docs/systems/", "docs/PLAN.html", "docs/BRIDGE.md",
          "handoff/", "qc/last_run.log", "promt.md", "PATCHES.md")


def load():
    spec = importlib.util.spec_from_file_location("changelog_under_test", str(F.CODE / "tools" / "changelog.py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    return M


def git(*args):
    r = subprocess.run(["git", *args], cwd=str(F.CODE), capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.strip() if r.returncode == 0 else None


def changed_vs_main():
    base = git("merge-base", "origin/main", "HEAD")
    if not base:
        return None            # no origin/main here (zip copy, promote staging): nothing to compare
    files = (git("diff", "--name-only", base) or "").splitlines()
    committed = (git("diff", "--name-only", base, "HEAD") or "").splitlines()
    return drop_rewritten([f for f in files if f], committed)


def drop_rewritten(files, committed):
    """A QC run itself rewrites PLAN.html's data file; only a committed edit of it counts (full QC on main failed)."""
    return [f for f in files if f != "docs/plan_state.js" or f in committed]


def untested(files):
    """Product code changed with no file under qc/ beside it. Words, pictures and data are not code."""
    code = [f for f in files if f.startswith(("main_python/", "apps/", "shared/", "tools/", "nong/", "firmware/"))
            and f.endswith((".py", ".js", ".css", ".html", ".h", ".cpp", ".ino")) and "/help" not in f]
    return [] if any(f.startswith("qc/") for f in files) else code


def run(t):
    M = load()
    bad = M.problems()
    t.ok(not bad, "every entry is valid and docs/CHANGELOG.md is current", "; ".join(bad))

    # Proof it can fail: a template placeholder, a bad date and a stale page are refused.
    with tempfile.TemporaryDirectory() as tmp:
        M.ENTRIES = Path(tmp) / "entries"
        M.ENTRIES.mkdir()
        M.PAGE = Path(tmp) / "page.md"
        (M.ENTRIES / "2026-01-01-x.md").write_text(
            "---\ndate: 2026-01-01\nkind: fixed\nprs: 1\narea: qc\ntitle: t\n---\nMethod: real\n", encoding="utf-8")
        M.PAGE.write_text(M.render(), encoding="utf-8")
        t.ok(not M.problems(), "a clean entry passes", "; ".join(M.problems()))
        (M.ENTRIES / "2026-01-01-x.md").write_text(
            "---\ndate: 2026-01-01\nkind: fixed\nprs: 1\narea: qc\ntitle: t\n---\nMethod: (optional) how\n", encoding="utf-8")
        t.ok(any("placeholder" in p for p in M.problems()), "an unfilled placeholder is refused", "the log would show template text")
        (M.ENTRIES / "2026-01-01-x.md").write_text(
            "---\ndate: 2026-01-01\nkind: fixed\nprs: 1\narea: qc\ntitle: changed\n---\nMethod: real\n", encoding="utf-8")
        t.ok(any("stale" in p for p in M.problems()), "a page not rebuilt after an edit is refused", "page and entries disagree")

        # Who did it and when (user 2026-12-03): needed from BY_FROM on, oldest first, a known name.
        head = "---\ndate: 2026-12-05\nkind: fixed\nprs: 1\narea: qc\ntitle: t\n---\nMethod: real\n"
        one = M.ENTRIES / "2026-12-05-x.md"
        (M.ENTRIES / "2026-01-01-x.md").unlink()

        def said(by):
            one.write_text(head + by, encoding="utf-8")
            M.PAGE.write_text(M.render(), encoding="utf-8")
            return "; ".join(M.problems())
        good = "By: 2026-12-05 09:00 gemini - first version\nBy: 2026-12-05 11:30 claude - fixed it\n"
        t.eq(said(good), "", "two AIs in the order they worked are accepted")
        t.ok("gemini - first version → 2026-12-05 11:30 claude" in M.PAGE.read_text(encoding="utf-8"),
             "the page shows who did what, in order")
        t.ok("say who" in said(""), "an entry that names nobody is refused")
        t.ok("oldest first" in said("".join(reversed(good.splitlines(True)))), "the wrong order is refused")
        t.ok("not one of" in said("By: 2026-12-05 09:00 somebody - x\n"), "an unknown name is refused")

        # A fix says whether it was fixed before (user 2026-12-27); check_escalate then wants the failed try.
        one.unlink()
        one = M.ENTRIES / "2026-12-28-x.md"
        head = head.replace("2026-12-05", M.FIXED_FROM)
        by = "By: 2026-12-28 09:00 claude - t\n"
        t.ok("Fixed before" in said(by), "a fix without the line is refused")
        t.eq(said("Fixed before: no\n" + by), "", "a first fix says no")
        t.eq(said("Fixed before: #12, #15 - the bars came back\n" + by), "", "a repeated fix names the pull requests")
        t.ok("Fixed before" in said("Fixed before: yes\n" + by), "a bare yes is refused")

    t.eq(drop_rewritten(["docs/plan_state.js", "a.py"], []), ["a.py"], "a test run's own rewrite is not a code change")
    t.eq(drop_rewritten(["docs/plan_state.js"], ["docs/plan_state.js"]), ["docs/plan_state.js"], "a committed edit still is")
    t.eq(untested(["apps/x.py"]), ["apps/x.py"], "code with no check is named")
    t.eq(untested(["apps/x.py", "qc/checks/c.py"]), [], "code with its check passes")
    t.eq(untested(["docs/a.md", "main_python/web/help.html"]), [], "words need no check")
    files = changed_vs_main()
    if files is None:
        return
    code = [f for f in files if not f.startswith(EXEMPT)]
    added = [f for f in files if f.startswith("docs/changelog/entries/")]
    t.ok(not code or added, "a branch that changes code adds a change-log entry",
         "run python tools/changelog.py new <slug> \"<title>\" --kind fixed --area <area>; changed: " + ", ".join(code[:5]))
    # New work ships with its test (user 2027-01-01); an entry line "Test: none - <why>" says why not.
    why = any(re.search(r"(?m)^Test: none - \S", (F.CODE / f).read_text(encoding="utf-8"))
              for f in added if (F.CODE / f).is_file())
    t.ok(untested(files) == [] or why, "a branch that changes the product adds or changes a check",
         "add it under qc/checks/, or write `Test: none - <why>` in the entry; changed: " + ", ".join(untested(files)[:5]))
