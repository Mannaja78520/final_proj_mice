"""PR body check: code changes must have a filled 'Not run:' line."""
import importlib.util
import json
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "PR body requires a filled Not run line for code changes"
SLOW = False


def load(rel):
    spec = importlib.util.spec_from_file_location("mod_" + Path(rel).stem, str(F.CODE / rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(t):
    M = load("tools/pr_body.py")
    CL = load("qc/checks/check_changelog.py")
    code = ["tools/example.py"]
    notes = ["handoff/tasks/x.md", "docs/PLAN.html", "docs/changelog/entries/2026-12-23-x.md"]

    # Valid answers pass.
    t.eq(M.gap("Not run: real robot hardware", code), "", "filled English Not run passes")
    t.eq(M.gap("Not run: nothing, all of it was run", code), "", "'nothing, all of it was run' passes")
    t.eq(M.gap("Not run: ไม่ได้รันบนหุ่นจริง", code), "", "Thai text passes")
    t.eq(M.gap("- **Not run:** browser test", code), "", "markdown bullet/bold passes")
    t.eq(M.gap("Checks run: qc pass\nNot run: hardware\n", code), "", "multiline body with Not run passes")
    t.eq(M.gap("", notes), "", "notes-only change needs no Not run line")
    t.eq(M.gap("Not run: <placeholder>\nNot run: hardware test", code), "", "filled line alongside template line passes")

    # Missing, empty, and placeholder values fail and name 'Not run:'.
    for label, body in [
        ("missing line", "## What and why\nFixed bug.\n"),
        ("empty value", "Not run:   \n"),
        ("comment only", "Not run: <!-- fill me -->\n"),
        ("angle placeholder", "Not run: <what was not run and why>\n"),
        ("bracket placeholder", "Not run: [fill in]\n"),
        ("TBD", "Not run: TBD\n"),
        ("TODO", "Not run: todo\n"),
        ("dashes only", "Not run: ---\n"),
        ("dots only", "Not run: ...\n"),
    ]:
        msg = M.gap(body, code)
        t.ok(bool(msg) and "Not run:" in msg, label + " fails and names Not run:", repr(msg))

    # Code mixed with notes still fails when missing.
    msg = M.gap("", notes + code)
    t.ok(bool(msg) and "Not run:" in msg, "code mixed with notes fails without Not run:", repr(msg))

    # Exempt list stays in sync with check_changelog.
    t.eq(tuple(M.EXEMPT), tuple(CL.EXEMPT), "EXEMPT matches check_changelog.EXEMPT")

    # Event helper: old branch without tools/pr_body.py is skipped; current branch is enforced.
    with tempfile.TemporaryDirectory() as tmp:
        ev = Path(tmp) / "event.json"
        ev.write_text(json.dumps({"pull_request": {"body": "no line here", "base": {"sha": "a"}, "head": {"sha": "b"}}}), encoding="utf-8")
        ok, msg = M.check_event(ev, has_checker=lambda _: False, files_fn=lambda a, b: code)
        t.ok(ok and "skip" in msg, "branch predating tools/pr_body.py is skipped", msg)
        ok, msg = M.check_event(ev, has_checker=lambda _: True, files_fn=lambda a, b: code)
        t.ok(not ok and "Not run:" in msg, "branch with tools/pr_body.py fails when missing Not run:", msg)
        ev.write_text(json.dumps({"pull_request": {"body": "Not run: nothing, all of it was run", "base": {"sha": "a"}, "head": {"sha": "b"}}}), encoding="utf-8")
        ok, msg = M.check_event(ev, has_checker=lambda _: True, files_fn=lambda a, b: code)
        t.ok(ok, "branch with tools/pr_body.py passes when filled", msg)

    # Template includes both lines.
    tpl = (F.CODE / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    t.ok("Checks run:" in tpl and "Not run:" in tpl, "PR template has Checks run: and Not run: lines")

    # Workflow reads event file and never interpolates PR body into shell.
    ci = (F.CODE / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    t.ok("tools/pr_body.py --event" in ci, "ci.yml runs tools/pr_body.py --event")
    t.ok("pull_request.body" not in ci, "ci.yml never puts untrusted PR body into shell")
