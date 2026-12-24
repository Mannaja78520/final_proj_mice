"""Worked memory: what was tried on which files, whether it worked, what it cost; shown before work repeats.

    python tools/worked.py record --task T --agent A --way "..." --outcome worked|failed --why "..." --evidence PR#/sha/check
                                  [--files a b ...] [--error "..."] [--units N]
    python tools/worked.py for [files ...] [--error "..."]   advice for these files (none: the files changed on this branch)
    python tools/worked.py list [--task T]                   every record, one line each

WHY (user 2026-12-23): every AI (Claude, Codex, Gemini) should see, before it starts on some files or an error, what
was already tried there, what came of it and what it cost, so nobody repeats a failed way without a reason.
Matched by file, subsystem and error text; trust moves with later outcomes; a lesson whose files changed since says
"may be old". Advice, never a ban. The repo is public: records live in .local/worked/ of the MAIN checkout, never in git.
Standard library only. Every function takes the caller's `root`, so checks never write into the real store.
"""
import argparse
import contextlib
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STORE = pathlib.Path(".local") / "worked" / "records.jsonl"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MAX_ERROR = 400
OUTCOMES = ("worked", "failed")
# Nearly every pull request touches these, so they say nothing about what a lesson was about.
SHARED = re.compile(r"^(handoff/|docs/CHANGELOG\.md$|docs/changelog/|docs/systems(/|\.json$))", re.I)
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def store_path(root=None):
    """records.jsonl of the main checkout, so every worktree on this PC shares one store."""
    import memory
    return memory.main_root(pathlib.Path(root or ROOT)) / STORE


def _git(root, *args):
    try:
        r = subprocess.run(["git"] + list(args), cwd=str(root), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    except OSError:
        return ""
    return r.stdout if r.returncode == 0 else ""


def _norm_path(p):
    p = str(p).replace("\\", "/").strip().strip("`")
    return p[2:] if p.startswith("./") else p


def own_files(files):
    """The files a lesson is about: paths in one form, without those that nearly every change touches."""
    return sorted({p for p in (_norm_path(f) for f in files if f) if p and not SHARED.match(p)})


def blobs(root, files, rev="HEAD"):
    """{file: git blob hash at `rev`}; a file not in `rev` (or no git) gets None."""
    files = [_norm_path(f) for f in files if f]
    out = dict.fromkeys(files)
    if not files or not (pathlib.Path(root) / ".git").exists():
        return out
    for row in _git(root, "ls-tree", "-z", rev, "--", *files).split("\0"):
        meta, _, path = row.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob" and path in out:
            out[path] = parts[2]
    return out


def _base(root):
    """The commit this branch started from (its merge base with origin/main), HEAD when there is none."""
    return _git(root, "merge-base", "origin/main", "HEAD").strip() or "HEAD"


def systems_for(root, files):
    """Subsystem ids that own these files (docs/systems.json of `root`); [] when it cannot be read."""
    try:
        import systems as S
        reg = S.load(pathlib.Path(root))
        return sorted({s for s in (S.owner(_norm_path(f), reg) for f in files) if s})
    except Exception:
        return []


def error_key(text):
    """The fault without what changes between runs: paths, hex, numbers, times, quoted values."""
    s = (text or "").lower()[:4000]
    s = re.sub(r"\"[^\"\n]*\"|'[^'\n]*'", "<q>", s)
    s = re.sub(r"(?:[a-z]:)?[\\/]?(?:[\w.~-]+[\\/])+[\w.~-]*", "<path>", s)
    s = re.sub(r"\d{4}-\d{2}-\d{2}[t ]?", "<date>", s)
    s = re.sub(r"\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?", "<time>", s)
    s = re.sub(r"\b0x[0-9a-f]+\b|\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,}\b", "<hex>", s)
    s = re.sub(r"\d+(?:\.\d+)?", "<n>", s)
    return re.sub(r"\s+", " ", s).strip()[:MAX_ERROR]


def _secret(text):
    import memory
    return memory.SECRET.search(text)


@contextlib.contextmanager
def _locked(path):
    """One writer at a time across processes (a single write() is not atomic between processes on Windows)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with (path.parent / "records.lock").open("a+b") as lock:
        deadline = time.time() + 30
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() > deadline:
                    raise
                time.sleep(0.02)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def record(root=None, *, task, agent, way, outcome, why, evidence, files=(), error="", units=None, at=None):
    """Append one record; ValueError when it has no evidence, a bad outcome or a secret. Returns the record."""
    root = pathlib.Path(root or ROOT)
    if not str(evidence or "").strip():
        raise ValueError("no evidence: give a PR, commit or check name")
    if outcome not in OUTCOMES:
        raise ValueError("outcome must be worked or failed")
    if not str(way or "").strip():
        raise ValueError("no way: say in one sentence what was tried")
    files = own_files(files)
    raw_error = str(error or "")
    # A failed try is not merged. Other branches hold the versions it started from, so those are what can change.
    rev = _base(root) if outcome == "failed" else "HEAD"
    rec = {"at": at or datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "task": str(task or ""), "agent": str(agent or ""), "way": str(way).strip(), "outcome": outcome,
           "why": str(why or "").strip(), "evidence": str(evidence).strip(), "files": files,
           "systems": systems_for(root, files), "error": raw_error[:MAX_ERROR],
           "error_key": error_key(raw_error) if raw_error else "",
           "units": int(units) if units not in (None, "") else None, "blobs": blobs(root, files, rev)}
    if _secret(" ".join(str(v) for v in rec.values())):
        raise ValueError("refused: the record looks like it holds a secret or an e-mail address")
    path = store_path(root)
    line = json.dumps(rec, ensure_ascii=False) + "\n"
    same = lambda r: all(r.get(k) == rec[k] for k in ("task", "way", "outcome", "evidence"))   # noqa: E731
    with _locked(path):
        if any(same(r) for r in load(root)):        # a second release --done of the same commit is not a second success
            return rec
        with path.open("a", encoding="utf-8") as f:
            f.write(line)
    return rec


def load(root=None):
    """Every readable record; unreadable lines are skipped, never deleted."""
    path = store_path(root)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("outcome") in OUTCOMES and rec.get("way"):
            out.append(rec)
    return out


def confirm(root, task, units, at):
    """The newest success of `task` without a cost was merged at `at`. release --done records it while the round still
    runs: a repair may change more files after it. So the time, the files, their versions and the cost (when known, all
    tokens up to `at`) become those of the merge. True when written."""
    path = store_path(root)
    with _locked(path):
        lines = path.read_text(encoding="utf-8", errors="surrogateescape").splitlines() if path.exists() else []
        for i in range(len(lines) - 1, -1, -1):
            try:
                rec = json.loads(lines[i])
            except ValueError:
                continue
            if not isinstance(rec, dict) or (rec.get("task"), rec.get("outcome"), rec.get("units")) != (task, "worked", None):
                continue
            files = sorted(set(rec.get("files") or []) | set(branch_files(root)))
            new_rec = dict(rec, at=at, files=files, systems=systems_for(root, files), blobs=blobs(root, files))
            if units:
                new_rec.update(units=int(units), counted=at)
            lines[i] = json.dumps(new_rec, ensure_ascii=False)
            new = path.with_suffix(".tmp")
            new.write_text("\n".join(lines) + "\n", encoding="utf-8", errors="surrogateescape")
            os.replace(new, path)
            return True
    return False


def _way_key(way):
    return " ".join(re.findall(r"(?:[^\W_]|[\u0e00-\u0e7f])+", way.lower()))


def group(records):
    """Records with the same way (normalised words) that share a file (or name none) are one lesson, oldest first."""
    lessons = []
    for r in sorted(records, key=lambda r: r.get("at", "")):
        way, files = _way_key(r["way"]), own_files(r.get("files") or [])
        low = {f.lower() for f in files}
        ls = next((x for x in lessons if x["key"] == way and (
            low & {f.lower() for f in x["files"]} or not (low or x["files"]))), None)
        if ls is None:
            ls = {"key": way, "worked": 0, "failed": 0, "files": [], "systems": set(), "errors": set(),
                  "evidence": [], "units": None, "why": "", "blobs": {}}
            lessons.append(ls)
        ls[r["outcome"]] += 1
        ls.update(way=r["way"], files=sorted(set(ls["files"]) | set(files)), last=r["outcome"], at=r.get("at", ""))
        ls["blobs"].update({f: h for f, h in (r.get("blobs") or {}).items() if f in files})
        ls["systems"].update(r.get("systems") or [])
        ek = r.get("error_key") or (error_key(r["error"]) if r.get("error") else "")
        if ek:
            ls["errors"].add(ek)
        if r.get("evidence") and r["evidence"] not in ls["evidence"]:
            ls["evidence"].append(r["evidence"])
        if r["outcome"] == "failed" and r.get("why"):
            ls["why"] = r["why"]
        if isinstance(r.get("units"), int):
            ls["units"] = (ls["units"] or 0) + r["units"]
    for ls in lessons:
        ls["trust"] = (ls["worked"] + 1) / (ls["worked"] + ls["failed"] + 2)
    return lessons


def changed(root, lesson, now_blobs=None):
    """The first recorded file that has another blob hash now, or is gone from HEAD; None when nothing changed.
    A file that was not in git when recorded cannot be judged, so it never marks the lesson old."""
    now_blobs = now_blobs if now_blobs is not None else blobs(root, lesson["files"])
    for f, h in sorted((lesson.get("blobs") or {}).items()):
        if h and now_blobs.get(f) != h:
            return f
    return None


def match(root=None, files=(), error="", systems=None, limit=3, records=None):
    """Best lessons for these files / error / subsystems: [(score, lesson)], old ones last."""
    root = pathlib.Path(root or ROOT)
    files = own_files(files)
    systems = set(systems if systems is not None else systems_for(root, files))
    files = {f.lower() for f in files}
    key = error_key(error) if error else ""
    found = []
    for ls in group(records if records is not None else load(root)):
        score = 5 if key and key in ls["errors"] else 0
        score += min(6, 3 * len(files & {f.lower() for f in ls["files"]}))
        score += 1 if systems & ls["systems"] else 0
        if score >= 3:
            found.append((score, ls))
    if not found:
        return []
    now_blobs = blobs(root, sorted({f for _, ls in found for f in ls["files"]}))
    for _, ls in found:
        ls["old"] = changed(root, ls, now_blobs)
    found.sort(key=lambda x: (bool(x[1]["old"]), -x[0], -abs(x[1]["trust"] - 0.5), _neg(x[1]["at"])))
    return found[:limit]


def _neg(at):
    return [-ord(c) for c in at]


def _times(n):
    return "%d time%s" % (n, "" if n == 1 else "s")


def wording(ls):
    """One lesson as text; the wording follows the counts, never one flag."""
    ev = ", ".join(ls["evidence"][-2:])
    if ls["worked"] and ls["failed"]:
        text = "Mixed (%d worked, %d failed, trust %d%%), last time it %s: %s." % (
            ls["worked"], ls["failed"], round(ls["trust"] * 100), ls["last"], ls["way"].rstrip("."))
    elif ls["failed"]:
        text = "Tried before and failed (%s, %s): %s. Why: %s. Not a ban: do it again only with a new reason." % (
            _times(ls["failed"]), ev, ls["way"].rstrip("."), ls["why"] or "not written")
    else:
        text = "Worked before (%s): %s." % (ev, ls["way"].rstrip("."))
    if ls["units"]:
        text += " Cost: %d tokens." % ls["units"]
    if ls.get("old"):
        text += " (may be old: %s changed since)" % ls["old"]
    return text


def advice(root=None, files=(), error="", systems=None, limit=3, max_chars=900, records=None):
    """At most `limit` lessons and `max_chars` characters; "" when nothing matches."""
    found = match(root, files, error, systems, limit, records)
    if not found:
        return ""
    out = "Tried before (tools/worked.py, advice not a ban):"
    for _, ls in found:
        line = "\n- " + wording(ls)
        room = max_chars - len(out)
        if room < 40:
            break
        out += line if len(line) <= room else line[:room - 3] + "..."
    return out[:max_chars]


def branch_files(root):
    """Files changed on this branch (against origin/main), committed or not, without the shared ones (SHARED)."""
    names = _git(root, "diff", "--name-only", _base(root))
    return own_files(names.splitlines())


def main(argv=None, root=None):
    root = pathlib.Path(root or ROOT)
    ap = argparse.ArgumentParser(prog="worked.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    for name in ("--task", "--agent", "--way", "--why", "--evidence"):
        r.add_argument(name, required=True)
    r.add_argument("--outcome", choices=OUTCOMES, required=True)
    r.add_argument("--files", nargs="*", default=[])
    r.add_argument("--error", default="")
    r.add_argument("--units", type=int)
    f = sub.add_parser("for")
    f.add_argument("files", nargs="*")
    f.add_argument("--error", default="")
    li = sub.add_parser("list")
    li.add_argument("--task", default="")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.cmd == "record":
        try:
            rec = record(root, task=a.task, agent=a.agent, way=a.way, outcome=a.outcome, why=a.why,
                         evidence=a.evidence, files=a.files, error=a.error, units=a.units)
        except ValueError as e:
            sys.exit("not recorded: %s" % e)
        print("recorded %s: %s" % (rec["outcome"], rec["way"]))
    elif a.cmd == "for":
        print(advice(root, a.files or branch_files(root), a.error) or "nothing tried before on these files")
    else:
        for rec in load(root):
            if not a.task or rec.get("task") == a.task:
                print("%s | %s | %s | %s | %s | %s" % (rec.get("at", "")[:16], rec.get("task", ""), rec["outcome"],
                                                       rec["way"], rec.get("evidence", ""), ", ".join(rec.get("files") or [])))


if __name__ == "__main__":
    main()
