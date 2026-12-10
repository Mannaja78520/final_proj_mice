"""A test that deletes or moves data never touches the real folders (user 2026-12-10).

Idea from the friends' Face_Regonize rules: tests of "delete a registered face" or "migrate to the
new version" build a temporary store on their own port and remove it when done, so a broken test
cannot delete a real person or the data of an app that is running. Our QC already does this (free
ports, tempfile folders); this holds it: no check deletes or moves a path built from the repo
folder (F.CODE), `.local`, `results` or `config` directly. Use a tempfile folder instead.
A scratch root made inside a temp folder (a `ctx.root`/`tmp` variable) is fine and not matched.
"""
import re
from pathlib import Path

import qc as F

AREA = "tooling"
TITLE = "tests that delete or move data use temporary folders, never the real ones"

DESTROY = re.compile(r"(?:rmtree|unlink|os\.remove|os\.rename|shutil\.move|\.rename)\(([^)\n]*)")
REAL = re.compile(r"\bF\.CODE\b|\bCODE\s*/|[\"']\.local[\"']|[\"']results[\"']|[\"']config[\"']")
SCRATCH = re.compile(r"ctx\.root|\btmp\b|\bscratch\b")     # a root made inside a temp folder


def offenders(text, name):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        m = DESTROY.search(line)
        if m and REAL.search(m.group(1)) and not SCRATCH.search(m.group(1)):
            out.append("%s:%d %s" % (name, n, line.strip()[:90]))
    return out


def run(t):
    bad = []
    for sub in ("checks", "lib"):
        for p in sorted((F.CODE / "qc" / sub).glob("*.py")):
            if p.name == Path(__file__).name:
                continue
            bad += offenders(p.read_text(encoding="utf-8", errors="replace"), "qc/%s/%s" % (sub, p.name))
    t.ok(not bad, "no check deletes or moves a real folder", "; ".join(bad[:5]))

    t.eq(len(offenders('shutil.rmtree(F.CODE / "results")', "x")), 1, "the scan catches a delete under the repo folder")
    t.eq(len(offenders('p.unlink(missing_ok=True)', "x")), 0, "and leaves a delete of a temp path alone")
