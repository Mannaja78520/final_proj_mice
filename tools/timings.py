"""What was slow and what broke lately, from .local/timings (main_python/timelog.py).

    python tools/timings.py [--days 7] [--json]

The repo's worktrees and the built exe (dist/) write beside themselves; all of them are read.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOW_MS = 1000.0
MIN_N = 5          # one slow start is not a pattern


def folders(root):
    main = root.parents[1] if root.parent.name.startswith(".staging") else root
    found = [main / ".local" / "timings", main / "dist" / ".local" / "timings"]
    return [f for f in dict.fromkeys(found + [root / ".local" / "timings"]) if f.is_dir()]


def rows(dirs, days, today=None):
    first = ((today or dt.date.today()) - dt.timedelta(days=days - 1)).isoformat()
    for d in dirs:
        for f in sorted(d.glob("*.jsonl")):
            if f.stem < first:
                continue
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    r = json.loads(line)
                    yield r["app"], r["what"], r.get("ms"), r.get("ok", True), r.get("error")
                except (ValueError, KeyError, TypeError):
                    continue


def summary(all_rows):
    groups = {}
    for app, what, ms, ok, error in all_rows:
        g = groups.setdefault((app, what), {"app": app, "what": what, "n": 0, "errors": 0, "error": "", "ms": []})
        g["n"] += 1
        if not ok:
            g["errors"] += 1
            g["error"] = error or g["error"]
        if ms is not None:
            g["ms"].append(ms)
    for g in groups.values():
        ms = sorted(g.pop("ms"))
        g["p50"] = ms[len(ms) // 2] if ms else None
        g["p95"] = ms[min(len(ms) - 1, int(len(ms) * 0.95))] if ms else None
    return sorted(groups.values(), key=lambda g: (-g["errors"], -(g["p95"] or 0)))


def problems(out):
    """What is worth a fix: it failed twice, or it is usually slow."""
    return [g for g in out if g["errors"] >= 2 or (g["n"] >= MIN_N and (g["p50"] or 0) >= SLOW_MS)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out = summary(rows(folders(ROOT), a.days))
    if a.json:
        print(json.dumps(out))
        return
    if not out:
        print("nothing recorded yet")
        return
    print("%-10s %-44s %6s %5s %9s %9s  %s" % ("app", "what", "n", "bad", "mid ms", "p95 ms", "last error"))
    for g in out[:60]:
        print("%-10s %-44s %6d %5d %9s %9s  %s" % (g["app"], g["what"][:44], g["n"], g["errors"],
                                                 g["p50"], g["p95"], g["error"]))


if __name__ == "__main__":
    main()
