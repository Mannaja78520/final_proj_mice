"""Task-file format written by the program, not by an AI: header fields and the File status table (user 2026-12-11).

Why: AIs rewrote generated lines or added fields by hand, and the next AI misread them. The allowed header fields,
status values and table columns live in config/handoff_fields.json. The AI writes free text only: the sections,
and the Change / Verification cells. `python tools/handoff.py sync <name>` writes the rest from git;
qc/checks/check_handoff_fields.py rejects a bad header in task files the branch changed.
"""
import json
import pathlib
import re
import subprocess
import sys

import handoff_lease as L

CODE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "qc" / "lib"))
from scope import branch_changed  # noqa: E402

CONFIG = CODE / "config" / "handoff_fields.json"
SECTION = "## File status"
MARK = "<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->"
CELL = re.compile(r"(?<!\\)\|")


def load():
    schema = json.loads(CONFIG.read_text(encoding="utf-8"))
    for rule in schema["header"].values():            # a list kept in another config file: read, not copied
        if "values_from" in rule:
            file, key = rule["values_from"].split(":")
            rule["values"] = list(json.loads((CODE / file).read_text(encoding="utf-8"))[key])
    return schema


def _good(value, rule):
    if value == "" or (value == "-" and "values" not in rule):         # "-" is the written form of "none"
        return True
    if "values" in rule:
        return value in rule["values"]
    if rule.get("format") == "stamp":
        return L.parse_stamp(value) is not None
    if rule.get("format") == "eta":
        sys.path.append(str(CODE / "main_python"))
        import ai_status
        return value == "unknown" or ai_status.eta_end(value) is not None
    if rule.get("format") == "sha":
        return re.fullmatch(r"[0-9a-f]{7,40}", value) is not None
    return True


def problems(text, schema=None):
    """What is wrong with the header of one task file (everything before the first '## ')."""
    schema = schema or load()
    allowed, seen, out = schema["header"], set(), []
    head = re.sub(r"<!--.*?-->", "", text.split("\n## ", 1)[0], flags=re.S)
    for line in head.splitlines():
        if not line.strip() or line.startswith("# "):
            continue
        m = L.FIELD.match(line.rstrip("\r"))
        if not m:
            out.append("malformed header line %r (free text goes under a '## ' section)" % line[:60])
            continue
        name, value = m.group(1), m.group(2).strip()
        if name not in allowed:
            out.append("unknown header field %r" % name)
        elif name in seen:
            out.append("duplicated header field %r" % name)
        elif not _good(value, allowed[name]):
            want = " | ".join(allowed[name].get("values", [])) or allowed[name].get("format")
            out.append("bad %s value %r (want %s)" % (name, value[:60], want))
        seen.add(name)
    return out


def _git(root, *args):
    r = subprocess.run(["git", "-c", "core.quotepath=off"] + list(args), cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout if r.returncode == 0 else ""


def current_branch(root):
    return _git(root, "symbolic-ref", "--quiet", "--short", "HEAD").strip()


def file_rows(root, own, schema):
    """(baseline sha, {path: (state, commit)}) for what this branch changed against origin/main."""
    base = _git(root, "merge-base", "origin/main", "HEAD").strip()
    paths = branch_changed(root) or []
    skip = tuple(schema["files"]["exclude"]) + (own,)
    paths = [p for p in paths if not p.startswith(skip)]
    before = set(_git(root, "ls-tree", "-r", "--name-only", base).splitlines()) if base else set()
    dirty = {l[3:] for l in _git(root, "status", "--porcelain", "--no-renames", "-uall").splitlines()}
    last, sha = {}, ""
    for line in _git(root, "log", "--abbrev=8", "--no-renames", "--format=@%h", "--name-only", base + "..HEAD" if base else "HEAD").splitlines():
        if line.startswith("@"):
            sha = line[1:]
        elif line:
            last.setdefault(line, sha)                                   # newest commit comes first
    rows = {}
    for p in paths:
        state = "deleted" if not (pathlib.Path(root) / p).exists() else "modified" if p in before else "added"
        rows[p] = (state, "uncommitted" if p in dirty else last.get(p, "uncommitted"))
    return base[:8], rows


def _written(old):
    """{path: (change, verification)} the AI typed in the old table; template placeholders count as empty."""
    out = {}
    for line in old.splitlines():
        cells = [c.strip() for c in CELL.split(line.strip())[1:-1]]
        if len(cells) == 5 and cells[0] not in ("File", "---"):
            out[cells[0].strip("`")] = tuple("" if re.fullmatch(r"<.*>|-", c) else c for c in (cells[1], cells[3]))
    return out


def with_table(text, baseline, rows, schema):
    """The task text with its File status section rebuilt; other lines the AI wrote in it are kept below the table."""
    m = re.search(r"^%s[ \t]*\n(.*?)(?=^## |\Z)" % SECTION, text, re.M | re.S)
    old = m.group(1) if m else ""
    typed = _written(old)
    notes = [l for l in old.splitlines() if l.strip() and not l.startswith(("|", "Baseline:", "<!--"))]
    cols = schema["files"]["columns"]
    out = [SECTION, MARK, "Baseline: %s" % baseline, "", "| %s |" % " | ".join(cols), "|%s" % (" --- |" * len(cols))]
    for p in sorted(rows):
        change, proof = typed.get(p, ("", ""))
        out.append("| `%s` | %s | %s | %s | %s |" % (p, change or "-", rows[p][0], proof or "not run", rows[p][1]))
    if notes:
        out += [""] + notes
    block = "\n".join(out) + "\n\n"
    if m:
        return text[:m.start()] + block + text[m.end():]
    at = re.search(r"^## (Facts found|Done|Next|Blocked)", text, re.M)
    at = at.start() if at else len(text)
    return text[:at].rstrip("\n") + "\n\n" + block + text[at:]


def sync(root, path, now, schema=None):
    """(new text, rows no longer in git that had free text). Raises ValueError on the wrong checkout."""
    schema = schema or load()
    path = pathlib.Path(path)
    text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    f = L.fields(text)
    branch, named = current_branch(root), f.get("Branch", "")
    unset = named in ("", "-", "main") or named.startswith("<")
    if not unset and branch != named:
        raise ValueError("this task is on branch %s, this checkout is on %s" % (named, branch or "no branch"))
    for name in schema["always"]:                                        # missing lines are added, template hints cleared
        if name not in f or f[name].startswith("<"):
            text = L.set_field(text, name, {"Status": "doing", "Last commit": "-"}.get(name, ""))
    text = L.set_field(text, "Updated", L.stamp(now))
    gone = []
    if branch and branch != "main":
        text = L.set_field(text, "Branch", branch)
        own = path.resolve().relative_to(pathlib.Path(root).resolve()).as_posix()
        baseline, rows = file_rows(root, own, schema)
        text = L.set_field(text, "Last commit", _git(root, "rev-parse", "--short=8", "HEAD").strip() or "-")
        if rows:                                                         # nothing changed (merged): keep the record
            gone = sorted(p for p, v in _written(text.split(SECTION, 1)[-1].split("\n## ", 1)[0]).items()
                          if p not in rows and any(v) and not p.startswith("<"))
            text = with_table(text, baseline, rows, schema)
    return text, gone


def branch_problems(root, schema=None):
    """['file: problem'] for task files this branch added or changed; None when there is no branch to compare."""
    paths = branch_changed(root)
    if paths is None:
        return None
    out = []
    for p in paths:
        f = pathlib.Path(root) / p
        if p.startswith("handoff/tasks/") and p.endswith(".md") and f.is_file():
            out += ["%s: %s" % (f.name, why) for why in problems(f.read_text(encoding="utf-8"), schema)]
    return out
