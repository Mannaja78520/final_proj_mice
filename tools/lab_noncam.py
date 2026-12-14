#!/usr/bin/env python3
"""Press-and-go lab tests that are not about a camera.

    python tools/lab_noncam.py                 menu (or `all`)
    python tools/lab_noncam.py ota rs485       these tests in this order
    python tools/lab_noncam.py --ready         pre-flight only: which tests could start right now
    python tools/lab_noncam.py all --dry-run   rehearse against a pretend lab (no hardware, no record)
    options: --lang th|en  --board <id>  --hub <url>

Tests and every number/word live in config/lab_noncam.json; a new test = a class in
tools/lab_tests/ + one entry there. Real runs append their numbers to
docs/experiments/experiment-records.md and keep raw JSON in .local/lab_runs/.
"""
import argparse
import datetime
import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.lab_tests.core import ROOT, Hub, Session, load_cfg      # noqa: E402


def load_test(s, tid):
    mod, cls = s.cfg["tests"][tid]["class"].split(":")
    return getattr(importlib.import_module(mod), cls)(s)


def start_hub(cfg):
    """Pre-flight fix: start the hub the way the PC does, then wait for it."""
    for c in cfg["hubStart"]:
        p = ROOT / c["path"]
        if p.exists():
            subprocess.Popen(c["cmd"].format(path=p), shell=True, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True
    return False


def preflight(s, test):
    """Run needs, fix what can be fixed, print plain words. -> list of unmet blocking needs."""
    unmet = []
    for n in test.needs():
        ok, why = n.check()
        if not ok and n.fix:
            s.out("  ... %s: %s" % (s.t("pre.fixing"), n.label))
            fixed = False
            try:
                fixed = n.fix()
            except Exception as e:                                  # noqa: BLE001
                s.out("      (%s)" % e)
            if fixed and n.label == s.t("need.hub"):
                s.hub_wait()
            ok, why = n.check()
        s.out("  [%s] %s%s" % ("OK" if ok else "!!", n.label, "" if ok else " - " + str(why)))
        if not ok and n.blocking:
            unmet.append(n.label)
    return unmet


def record(s, test, took):
    """Raw JSON always; the markdown record only for a real run (a dry run is not a measurement)."""
    day = datetime.date.today().isoformat()
    runs = ROOT / ".local" / "lab_runs"
    runs.mkdir(parents=True, exist_ok=True)
    raw = {"test": test.id, "date": day, "dry_run": s.dry, "meta": s.meta, "rows": s.rows, "seconds": round(took, 1)}
    (runs / ("%s_%s_%s.json" % (day, time.strftime("%H%M%S"), test.id))).write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    if s.dry:
        return
    lines = ["", "## %s lab: %s (press-and-go, tools/lab_noncam.py)" % (day, s.cfg["tests"][test.id]["names"]["en"]), "",
             "### Setup"] + ["- %s: %s" % (k, v) for k, v in s.meta.items()] + \
            ["- hardware run through the hub, %.0f s" % took, "", "| What | Value | Verdict |", "| --- | --- | --- |"]
    lines += ["| %s | %s | %s |" % (r["label"], r["value"].replace("|", "/").replace("\n", " "), r["verdict"]) for r in s.rows]
    lines += ["", "Verdict: %s" % ("FAIL (%d)" % len(s.failed()) if s.failed() else "all checks passed"), ""]
    rec = ROOT / s.cfg["records"]
    with open(rec, "a", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) if b"\r\n" in rec.read_bytes()[:4000] else "\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tests", nargs="*")
    ap.add_argument("--lang", default="th")
    ap.add_argument("--board")
    ap.add_argument("--hub")
    ap.add_argument("--ready", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    # Thai prompts crash a cp1252 Windows console (found 2026-12-02 on the PC).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cfg = load_cfg()
    if a.dry_run:
        from tools.lab_tests import fake
        world = fake.FakeWorld()
        hub, clock = fake.FakeHub(world), world.clock
        s = Session(hub, cfg, a.lang, responder=fake.responder(world), dry=True, clock=clock, board=a.board, strict=True)
    else:
        hub = Hub(a.hub or os.environ.get("MICE_HUB") or cfg["hub"])
        s = Session(hub, cfg, a.lang, board=a.board)
        s.fix_hub = None if (a.hub or os.environ.get("MICE_HUB")) else (lambda: start_hub(cfg))   # a named hub is not ours to start
        s.hub_wait = lambda: s.wait_for(lambda: hub.get("/api/modules?force=0", 5)[0] == 200, cfg["hubWaitS"], 2.0)
    s.hub_wait = getattr(s, "hub_wait", lambda: None)
    ids = list(cfg["tests"])
    if a.ready:
        a.tests = ids
    picked = ids if a.tests in (["all"], []) and (a.tests or a.ready or a.dry_run) else a.tests
    if not a.tests and not a.ready and not a.dry_run:
        for i, t in enumerate(ids, 1):
            s.out("%d) %s  [%s]" % (i, cfg["tests"][t]["names"][a.lang], t))
        raw = input(s.t("menu.pick") + " ").strip()
        picked = ids if raw in ("", "all") else [ids[int(x) - 1] if x.isdigit() else x for x in raw.split()]
    bad = 0
    for tid in picked:
        s.rows, s.meta = [], {}
        test = load_test(s, tid)
        s.out("\n=== %s ===" % test.name)
        unmet = preflight(s, test)
        if unmet:
            s.out(s.t("pre.blocked") + " " + ", ".join(unmet))
            bad += 1
            continue
        if a.ready:
            continue
        t0 = s.clock.now()
        try:
            test.run()
        except KeyboardInterrupt:
            s.out(s.t("run.stopped"))
            s.check("finished", False, "stopped by the user")
        took = s.clock.now() - t0
        record(s, test, took)
        s.out("--> %s: %s" % (test.id, "FAIL %d" % len(s.failed()) if s.failed() else "PASS"))
        bad += bool(s.failed())
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
