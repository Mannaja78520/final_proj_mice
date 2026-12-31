"""A branch that changes a web screen names every web skill the AI ran and what it saw in a browser.

User 2026-12-18: the web skills are mandatory. Until 2026-12-23 one known name was enough and
`apps/*.js` was not looked at, so a screen could pass with one skill and no browser. Which skills
are needed is data: `must_run` in config/skills_packs.json. This proves that the AI wrote the
lines, not that the work was good; the browser checks of the QC suite test the pages themselves.
"""
import os
import re
import subprocess
import sys

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import skill_pick  # noqa: E402
import skill_use  # noqa: E402

AREA = "tools"
TITLE = "a web screen change names all web skills and its browser proof"
SLOW = False

NOTES = ("docs/changelog/entries/", "handoff/tasks/")
SKILLS = re.compile(r"^Web skills:[ \t]*(.+)$", re.M)
PROOF = re.compile(r"^Web proof:[ \t]*(.+)$", re.M)
NONE = re.compile(r"none\s*-\s*\S.{9,}")
PHONE, DESK = 430, 1200       # one width a phone has, one width a desktop has
RESTYLE = 40                  # this many new CSS lines is a new look, not a fix


def is_new_look(new_screens, css_lines):
    """A new page or stylesheet, or a large restyle: it also needs frontend-design (user 2027-01-01)."""
    return bool(new_screens) or css_lines >= RESTYLE


def proof_gap(text):
    """What the `Web proof:` lines do not say; '' when they are complete."""
    said = " ".join(PROOF.findall(text))
    if not said:
        return "add 'Web proof: <page>, 390 and 1280 px, console errors 0, <what you clicked>'"
    widths = [int(n) for n in re.findall(r"\b(\d{3,4})\b", said)]
    if not any(300 <= w <= PHONE for w in widths) or not any(DESK <= w <= 4000 for w in widths):
        return "Web proof needs a phone width (390) and a desktop width (1280)"
    if not re.search(r"console errors?:?\s*\d+", said):
        return "Web proof needs 'console errors <number>'"
    return ""


def gap(files, read, added="", new_look=False):
    """What this change still has to write down; '' when nothing."""
    need = skill_pick.must_run(files, added, F.CODE, new_look)
    if not need:
        return ""
    text = "\n".join(read(f) for f in files if f.startswith(NOTES) and f.endswith(".md"))
    lines = SKILLS.findall(text)
    if any(NONE.match(x.strip()) for x in lines):
        return ""
    said = set(re.findall(r"[a-z][a-z-]+", " ".join(lines)))
    left = [s for s in need if s not in said]
    return ("skills not named: " + ", ".join(left)) if left else proof_gap(text)


def named_skills(files, read, added="", new_look=False):
    """Skills named on `Web skills:` lines when this change needs web skills; None for `none - ...`."""
    need = skill_pick.must_run(files, added, F.CODE, new_look)
    if not need:
        return []
    text = "\n".join(read(f) for f in files if f.startswith(NOTES) and f.endswith(".md"))
    lines = SKILLS.findall(text)
    if any(NONE.match(x.strip()) for x in lines):
        return None
    said = set(re.findall(r"[a-z][a-z-]+", " ".join(lines)))
    return [s for s in need if s in said]


def task_owner(files, read):
    """Owner: header from any touched handoff task file, or ''."""
    for f in files:
        if f.startswith("handoff/tasks/") and f.endswith(".md"):
            m = re.search(r"^Owner:[ \t]*(\S+)", read(f), re.M)
            if m:
                return m.group(1)
    return ""


def real_use_gap(files, read, added="", *, new_look=False, branch="", worktree=None, found=None,
                 use_logs=False):
    """Return error text when named web skills were never opened in this branch's chat logs.

    GitHub Actions and Gemini-owned tasks have no verifiable skill-open logs, so they
    cannot be proven here and never fail.
    """
    named = named_skills(files, read, added, new_look)
    if not named:
        return ""
    if os.environ.get("GITHUB_ACTIONS"):
        return ""
    owner = task_owner(files, read)
    if use_logs:
        found = skill_use.opened(branch, worktree or F.CODE)
    missing, note = skill_use.unopened(named, found, owner=owner)
    return note if missing else ""


def git(*args):
    r = subprocess.run(["git", *args], cwd=str(F.CODE), capture_output=True, text=True,
                       encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.strip() if r.returncode == 0 else None


def read(rel):
    p = F.CODE / rel
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def run(t):
    note = "docs/changelog/entries/x.md"
    page = "main_python/web/hub/parts/a.html"
    base5 = "Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift"
    proof = "\nWeb proof: hub page, 390 and 1280 px, console errors 0, clicked Save\n"
    moves = ".a{transition: opacity .2s}"
    for label, files, text, added, red in (
            ("a screen change with no line is refused", [page], "", "", True),
            ("an empty claim is refused", [page, note], "Web skills: yes\n", "", True),
            ("one or two names are refused", [page, note], "Web skills: agent-browser, break-ui" + proof, "", True),
            ("all names with browser proof pass", [page, note], base5 + proof, "", False),
            ("all names without browser proof are refused", [page, note], base5 + "\n", "", True),
            ("proof with one width is refused", [page, note],
             base5 + "\nWeb proof: hub page, 1280 px, console errors 0\n", "", True),
            ("proof without the console count is refused", [page, note],
             base5 + "\nWeb proof: hub page, 390 and 1280 px\n", "", True),
            ("new motion also needs the motion skills", [page, note], base5 + proof, moves, True),
            ("new motion with the motion skills passes", [page, note],
             base5 + ", animate, review-animations" + proof, moves, False),
            ("none with a reason passes", [page, note], "Web skills: none - only a comment changed\n", "", False),
            ("none without a reason is refused", [page, note], "Web skills: none\n", "", True),
            ("a backend change needs no line", ["tools/plan.py"], "", "", False),
            ("a test page is not a screen", ["qc/web/x.html"], "", "", False),
            ("an app page counts as a screen", ["apps/voice/parts/x.css"], "", "", True),
            ("an app script counts as a screen", ["apps/camera/app.js"], "", "", True)):
        said = gap(files, lambda f, x=text: x, added)
        t.ok(bool(said) == red, label, said)
    for label, text, red in (("a new look without frontend-design is refused", base5 + proof, True),
                             ("a new look with frontend-design passes", base5 + ", frontend-design" + proof, False)):
        said = gap([page, note], lambda f, x=text: x, "", True)
        t.ok(bool(said) == red, label, said)
    t.ok(is_new_look(["a.css"], 0) and is_new_look([], RESTYLE) and not is_new_look([], RESTYLE - 1),
         "a new screen file or a large restyle counts as a new look")
    base = git("merge-base", "origin/main", "HEAD")
    if not base:
        return
    # committed changes only: a QC run rebuilds some web pages in the working tree
    files = (git("diff", "--name-only", "--diff-filter=d", base, "HEAD") or "").splitlines()
    screens = [f for f in files if skill_pick.is_screen(f, F.CODE)]
    diff = git("diff", "-U0", base, "HEAD", "--", *screens) if screens else ""
    added = "\n".join(x[1:] for x in (diff or "").splitlines() if x.startswith("+") and not x.startswith("+++"))
    new = (git("diff", "--name-only", "--diff-filter=A", base, "HEAD") or "").splitlines()
    css = [f for f in screens if f.endswith(".css")]
    numstat = git("diff", "--numstat", base, "HEAD", "--", *css) if css else ""
    new_look = is_new_look([f for f in new if f in screens and f.endswith((".html", ".css"))],
                           sum(int(x.split()[0]) for x in (numstat or "").splitlines() if x[:1].isdigit()))
    said = gap(files, read, added, new_look)
    t.ok(not said, "this branch's web screen changes name the web skills and the browser proof",
         said + " | write it in your change-log entry after really running them "
         "(or 'Web skills: none - <reason>'); changed: " + ", ".join(screens[:5]))
    named = named_skills(files, read, added, new_look)
    if not said and named:
        branch = git("rev-parse", "--abbrev-ref", "HEAD") or ""
        if os.environ.get("GITHUB_ACTIONS"):
            t.ok(True, "this branch's named web skills were opened in chat logs",
                 "cannot be proven here (GitHub Actions has no chat logs)")
        else:
            owner = task_owner(files, read)
            found = None if owner.strip().lower() == "gemini" else skill_use.opened(branch, F.CODE)
            missing, note = skill_use.unopened(named, found, owner=owner)
            t.ok(not missing, "this branch's named web skills were opened in chat logs", note)
