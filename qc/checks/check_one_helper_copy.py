"""One copy of each helper inside one app (A60-1, user 2026-12-01).

The user asked whether helpers written again inside the same app were
wasting code and AI tokens. The audit (2026-12-01, jscpd + an AST pass) found
little: under 1.2% copy-paste per app. But the copies that were there were
the same few helpers retyped into file after file - 8 copies of `_mark` in
the Studio checks, 7 free-port finders (5 of them on the OS pool qc.py warns
against), 9 module loaders, a 1,422-line thesis builder kept twice. They
were merged into one copy each (qc/lib/qc.py, qc/lib/browser.py, ...).

This keeps it that way. Two functions in the same app whose bodies are
IDENTICAL (same code, same names, docstrings and comments ignored) and at
least MIN_LINES long fail. Different apps may share code on purpose - the
apps must run alone (user 2026-11-23) - so only same-app copies count.
A pair that has to stay goes in qc/data/helper_copies_allowed.json with why.
Python only: the JS pages build through tools/build_web.py.
"""
import ast
import collections
import fnmatch
import json
import subprocess
import warnings

import qc as F

AREA = "qc"
TITLE = "no helper is written twice inside one app"

MIN_LINES = 4                      # body statements' lines, docstring excluded
SKIP = ["*/patches/*", "*/vendor/*", "main_python/web_gemini/*",
        "main_python/web_ox/*", "docs/experiments/*"]


def app_of(rel):
    """The app a file belongs to: apps/<id>, else the top folder."""
    p = rel.split("/")
    return "/".join(p[:2]) if p[0] == "apps" and len(p) > 2 else p[0]


def _files():
    try:
        out = subprocess.run(["git", "ls-files", "*.py"], cwd=F.CODE,
                             capture_output=True, text=True, timeout=60).stdout
        rels = [r for r in out.splitlines() if r]
    except (OSError, subprocess.SubprocessError):
        rels = []
    if not rels:                    # a staging copy without .git
        rels = [p.relative_to(F.CODE).as_posix() for p in F.CODE.rglob("*.py")]
    return [r for r in rels if not any(fnmatch.fnmatch(r, s) for s in SKIP)
            and (F.CODE / r).is_file()]


def _body(fn):
    body = fn.body
    if body and isinstance(body[0], ast.Expr) and isinstance(
            getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def copies(rels, read):
    """{(app, body dump): ["file:line name", ...]} for every copied body."""
    seen = collections.defaultdict(list)
    for rel in rels:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")      # old "\s" escapes in some checks
                tree = ast.parse(read(rel))
        except (SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body = _body(node)
            if not body or body[-1].end_lineno - body[0].lineno + 1 < MIN_LINES:
                continue
            key = ast.dump(ast.Module(body=body, type_ignores=[]), annotate_fields=False)
            seen[(app_of(rel), key)].append("%s:%d %s" % (rel, node.lineno, node.name))
    return {k: v for k, v in seen.items() if len(v) > 1}


def run(t):
    allowed = json.loads((F.QC / "data" / "helper_copies_allowed.json").read_text(encoding="utf-8"))
    ok_names = {n for grp in allowed["groups"] for n in grp["functions"]}
    rels = _files()
    t.ok(len(rels) > 200, "the project's Python files are found", len(rels))
    found = copies(rels, lambda r: (F.CODE / r).read_text(encoding="utf-8", errors="replace"))
    bad = []
    for (app, _), where in sorted(found.items()):
        names = {w.split(":")[0] + " " + w.split(" ", 1)[1] for w in where}
        if not names <= ok_names:
            bad.append("%s: %s" % (app, " = ".join(where)))
    t.ok(not bad, "no function body is copied inside one app "
         "(use the shared one, or list the pair in qc/data/helper_copies_allowed.json)",
         "; ".join(bad[:6]))

    # The detector itself: a copied helper in one app is caught, the same
    # helper in two different apps is not.
    src = "def a(x):\n    y = x + 1\n    y *= 2\n    y -= 3\n    return y\n"
    fake = {"apps/one/a.py": src, "apps/one/b.py": src.replace("def a", "def b"),
            "apps/two/c.py": src}
    got = copies(list(fake), fake.get)
    t.eq(sorted(len(v) for v in got.values()), [2], "a same-app copy is found, a cross-app one is not")
