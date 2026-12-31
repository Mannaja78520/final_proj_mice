"""Which skills a file or a change needs, read from config/skills_packs.json.

`systems.py which <file>` prints the answer, so every AI sees it before it reads code.
check_web_skills uses the same data, so the advice and the check cannot differ.
To change a rule edit the profile: departments, paths, must_run, code_words.
"""
import json
import re
from fnmatch import fnmatch
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent


def profiles(code=CODE):
    return json.loads((code / "config" / "skills_packs.json").read_text(encoding="utf-8"))["profiles"]


def _on_path(p, rel):
    return any(fnmatch(rel, g) for g in p.get("paths", ())) and \
        not any(fnmatch(rel, g) for g in p.get("not_paths", ()))


def is_screen(rel, code=CODE):
    """True for a file that a person sees as a web page."""
    return _on_path(profiles(code)["web-ui"], rel)


def for_file(rel, system=None, code=CODE):
    """Skill names for one file: profiles whose paths match it, plus those that go by system only."""
    out = []
    for p in profiles(code).values():
        fits = _on_path(p, rel) if "paths" in p else system in p.get("departments", ())
        if fits and not p.get("on_demand_only"):
            out += [s for s in p["skills"] if s not in out]
    return out


def must_run(files, added="", code=CODE, new_look=False):
    """The skills a change has to name. `added` is the text of its new lines;
    `new_look` is a new screen file or a large restyle."""
    if not any(is_screen(f, code) for f in files):
        return []
    ps = profiles(code)
    need = list(ps["web-ui"]["must_run"])
    if new_look:
        need += [s for s in ps["web-ui"]["new_look_skills"] if s not in need]
    if re.search(ps["motion"]["code_words"], added):
        need += [s for s in ps["motion"]["must_run"] if s not in need]
    return need
