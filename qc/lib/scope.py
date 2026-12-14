"""Which checks a change needs - so a small change gets a small gate.

Asked 2026-09-16: *if we change some thing we can gate and qc about that ...
full check when edit the whole system or more than 1 system*.

The rules are DATA in qc/data/scope.json. decide() answers one of:
  ("full",   why)            core file, or more than maxSystems systems
  ("checks", [stems], why)   checks whose source names a changed file
  ("quick",  why)            a change no check names: run --quick as the floor

A scoped gate is a trade the user chose: faster, and it can miss a break in a
system the change did not name. `promote.py --full` is always there.
"""
import filecmp
import os
import re
from pathlib import Path

SKIP_DIRS = {".git", ".pio", "__pycache__", "node_modules", ".vscode", ".claude",
             "dist", "build", "patches", "patches_code", "generated", "tts_cache",
             "reports", "scratch"}
SKIP_EXT = {".pyc", ".pyo", ".tmp", ".exe", ".bin", ".elf", ".log", ".bak"}


CODE_EXT = {".py", ".js", ".html", ".css", ".cpp", ".h", ".ino"}


def _system_checks(code, paths, checks_dir=None):
    """Checks that docs/systems.json ties to the systems these paths belong to."""
    import sys
    if not (Path(code) / "docs" / "systems.json").is_file():
        return []                         # a tree with no map (check_scope's fakes)
    tools = str(Path(code) / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import systems
    reg = systems.load(code)
    out = []
    for sid in sorted({systems.owner(p, reg) for p in paths} - {None}):
        spec = next(s for s in reg["systems"] if s["id"] == sid)
        if spec.get("names") or spec.get("checks"):
            out += systems.checks_for(sid, code, reg)
    if checks_dir:                        # a test pointing at its own checks
        have = {f.stem for f in Path(checks_dir).glob("check_*.py")}
        out = [c for c in out if c in have]
    return out


def rules(code):
    import json
    raw = (Path(code) / "qc" / "data" / "scope.json").read_text(encoding="utf-8")
    # JSONC: drop // comments that are not inside a string
    raw = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*', lambda m: m.group(1) or "", raw)
    return json.loads(raw)


def _files(root):
    for parent, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".staging")]
        for n in names:
            f = Path(parent) / n
            if f.suffix not in SKIP_EXT:
                yield f.relative_to(root).as_posix()


def changed(work, main):
    """Paths that differ between a working tree and the tree it lands in."""
    work, main = Path(work), Path(main)
    out = []
    for rel in _files(work):
        dst = main / rel
        if not dst.is_file() or not filecmp.cmp(work / rel, dst, shallow=False):
            out.append(rel)
    return sorted(out)


def branch_changed(code):
    """Paths this git branch changes against origin/main, committed or not; None when
    there is no branch to compare (a plain copy, or no origin/main)."""
    import subprocess
    if not (Path(code) / ".git").exists():
        return None

    def git(*a):
        r = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=str(code), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout if r.returncode == 0 else None
    base = (git("merge-base", "origin/main", "HEAD") or "").strip()
    if not base:
        return None
    # numstat, not name-only: a file whose only difference is its line endings is not a change
    rows = [x.split("\t") for x in (git("diff", "--numstat", "--no-renames", base) or "").splitlines()]
    new = (git("ls-files", "--others", "--exclude-standard") or "").splitlines()
    return sorted({x[2] for x in rows if len(x) == 3 and x[:2] != ["0", "0"]} | set(new))


def _tight_needles(path, generic):
    """How a check names this ONE file: its path, its file name, its module import.
    decide() matches the bare stem, so "install" also found every "reinstall"."""
    p = Path(path)
    out = {path.lower()}
    if p.stem.lower() in generic or len(p.stem) < 4:
        out.add(p.parent.as_posix().lower() + "/" if len(p.parts) > 2 else path.lower())
    else:
        out.add(p.name.lower())
        if p.suffix == ".py":
            out |= {"import " + p.stem.lower(), '"%s"' % p.stem.lower()}
    return out


def decide_branch(code, paths, checks_dir=None):
    """decide() for a branch whose FULL suite runs once at the merge (tools/batch_land.py):
    the checks that name each changed file, plus the ones its system lists under `checks`.
    Never "full". Code that no check names falls back to its system's checks, then --quick."""
    r = rules(code)
    here = Path(checks_dir or Path(code) / "qc" / "checks")
    paths = [p for p in paths if not _under(p, list(r.get("ignore") or []) + list(r.get("ignoreInBranch") or []))]
    picked = [c for c in r.get("alwaysRunInBranch") or [] if (here / (c + ".py")).is_file()]
    if not paths:
        return ("checks", picked, "only notes and generated pages changed") if picked else (
            "quick", "only notes and generated pages changed")
    generic = {g.lower() for g in r.get("genericNames") or []}
    texts = [(f.stem, f.read_text(encoding="utf-8", errors="replace").lower())
             for f in sorted(here.glob("check_*.py")) if f.stem != "check_scope"]
    unnamed = []
    for p in paths:
        if p.startswith("qc/checks/"):
            got = [Path(p).stem] if (here / Path(p).name).is_file() else []
        else:
            # (?<!\w): "steps.py" must not find "footsteps.py"
            named = re.compile("|".join(r"(?<!\w)" + re.escape(n) for n in sorted(_tight_needles(p, generic))))
            got = [stem for stem, text in texts if named.search(text)]
        if not got and Path(p).suffix.lower() in CODE_EXT and not p.startswith("qc/checks/"):
            unnamed.append(p)
        picked += [c for c in got if c not in picked]
    for stem in _listed_checks(code, paths, [s for s, _t in texts]):
        if stem not in picked:
            picked.append(stem)
    if unnamed:                                   # code no check names: its whole system's checks
        more = _system_checks(code, unnamed, checks_dir)
        if not more:
            return ("quick", "no check names %s" % ", ".join(unnamed[:3]))
        picked += [c for c in more if c not in picked]
    return ("checks", picked, "%d files changed on this branch" % len(paths))


def _listed_checks(code, paths, stems):
    """Check globs that docs/systems.json lists by hand for the systems of these paths."""
    import fnmatch
    import sys
    if not (Path(code) / "docs" / "systems.json").is_file():
        return []
    if str(Path(code) / "tools") not in sys.path:
        sys.path.insert(0, str(Path(code) / "tools"))
    import systems
    reg = systems.load(code)
    mine = {systems.owner(p, reg) for p in paths}
    globs = [g for s in reg["systems"] if s["id"] in mine for g in s.get("checks") or []]
    return [s for s in stems if any(fnmatch.fnmatch(s, g) for g in globs)]


def _under(rel, pats):
    return any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in pats)


def system_of(rel, depth):
    parts = rel.split("/")
    n = depth.get(parts[0], 1)
    return "/".join(parts[:min(n, len(parts) - 1)] or parts[:1])


def decide(code, paths, checks_dir=None):
    r = rules(code)
    paths = [p for p in paths if not _under(p, r.get("ignore") or [])]
    if not paths:
        return ("quick", "only notes and the plan changed")
    core = [p for p in paths if _under(p, r.get("fullWhen") or [])]
    if core:
        return ("full", "a shared core file changed: %s" % ", ".join(core[:3]))
    # A check belongs to what it tests, so it is not a system of its own.
    systems = sorted({system_of(p, r.get("systemDepth") or {}) for p in paths
                      if not p.startswith("qc/checks/")}) or ["qc/checks"]
    if len(systems) > int(r.get("maxSystems") or 1):
        return ("full", "%d systems changed: %s" % (len(systems), ", ".join(systems)))

    generic = {g.lower() for g in r.get("genericNames") or []}
    needles = set()
    for p in paths:
        path = Path(p)
        stem = path.stem.lower()
        if stem.startswith("check_"):
            needles.add("#self:" + stem)
        elif stem in generic or len(stem) < 4:
            # its folder: apps/faces, not every index.html in the product
            needles.add(path.parent.as_posix().lower())
        else:
            needles.add(stem)

    picked = []
    for f in sorted(Path(checks_dir or Path(code) / "qc" / "checks").glob("check_*.py")):
        if "#self:" + f.stem in needles:
            picked.append(f.stem)
            continue
        if f.stem == "check_scope":
            continue                 # names every example path; not about them
        text = f.read_text(encoding="utf-8", errors="replace").lower()
        if any(n in text for n in needles if not n.startswith("#self:")):
            picked.append(f.stem)
    # ...plus the checks the file's system names in docs/systems.json (A26-93):
    # a check that drives /api/flash over HTTP never names hub_flash.py.
    for stem in _system_checks(code, paths, checks_dir):
        if stem not in picked:
            picked.append(stem)
    if not picked:
        code_files = [p for p in paths if Path(p).suffix.lower() in CODE_EXT]
        if code_files:
            # Code that no check names is code nothing here would test: the
            # quick floor would land it unread (Codex review 2026-09-22).
            return ("full", "no check names %s" % ", ".join(code_files[:3]))
        return ("quick", "no check names %s" % ", ".join(sorted(paths)[:3]))
    # checks every scoped gate runs whatever changed: the system map must not
    # drift just because the change did not name it (Codex review 2026-09-21)
    for stem in r.get("alwaysRun") or []:
        if stem not in picked and (Path(checks_dir or Path(code) / "qc" / "checks")
                                   / (stem + ".py")).is_file():
            picked.append(stem)
    return ("checks", picked, "%s changed" % systems[0])
