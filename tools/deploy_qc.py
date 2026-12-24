#!/usr/bin/env python3
"""The deploy test: install MICE on a brand-new Windows in a VirtualBox PC, check it, remove it, look for leftovers.

ONLY when somebody asks for it (user 2026-12-03). Nothing else calls it; run_qc.py never does.

    python tools/deploy_qc.py                         what can be chosen, and whether this PC is ready
    python tools/deploy_qc.py run                     quick test of the main version, kind of PC picked by itself
    python tools/deploy_qc.py run --level full        everything: AI models, friend apps, a restart, a second run
    python tools/deploy_qc.py run --profile intel-nuc the packages of that kind of PC (nvidia, amd, intel-nuc, cpu, all)
    python tools/deploy_qc.py run --ref my-branch     a version that is pushed but not merged yet
    python tools/deploy_qc.py run --steps install,check --keep    only these steps, and keep the test PC to look at
    python tools/deploy_qc.py clean                   delete test PCs an interrupted run left behind
    python tools/deploy_qc.py last                    the last result again

Each run works in its own copy of a clean Windows and deletes it afterwards. The VM has no graphics card: --profile
nvidia or amd proves that those packages install, not that the card is used. Results: _out/deploy_qc/<time>/.
Design: docs/deploy_test.md. Settings and the steps of each level: config/deploy_qc.json."""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "tools"))
import registry                                                      # noqa: E402
from deploy_vm.session import DeployTest                             # noqa: E402
from deploy_vm.vbox import Problem, VBox                             # noqa: E402

OUT = CODE / "_out" / "deploy_qc"


def profiles():
    return [p["id"] for p in registry.load(CODE / "config" / "install_profiles.json")["profiles"]]


def show(cfg, vbox):
    print("Levels (--level):")
    for k, v in cfg["levels"].items():
        print("  %-6s %s\n         steps: %s" % (k, v["about"], ", ".join(v["steps"])))
    print("Kinds of PC (--profile): auto, %s, all" % ", ".join(profiles()))
    try:
        for level in cfg["levels"]:
            _, _, mb = DeployTest(cfg, CODE, OUT, vbox).ready(level)
            print("Ready for '%s' (the test PC would get %.1f GB memory)." % (level, mb / 1024))
        left = vbox.clones()
        if left:
            print("Test PCs from before: %s (python tools/deploy_qc.py clean)" % ", ".join(left))
        return 0
    except Problem as e:
        print("NOT READY: %s" % e)
        return 1


def wait_for_turn(say, room=lambda: "", sleep=time.sleep):
    """A normal QC run on this PC measures times: never start a second Windows beside it."""
    sys.path.insert(0, str(CODE / "qc" / "lib"))
    import runlock
    said = ""
    while True:
        h = runlock.holder()
        why = "A normal QC run is going on (pid %s)." % h.get("pid") if h and runlock.pid_alive(h.get("pid")) else room()
        if not why:
            return
        if why.split("(")[0][:20] != said:
            say(why + " The deploy test starts by itself when that is over.")
            said = why.split("(")[0][:20]
        sleep(30)


def summary(r):
    lines = ["", "%s  deploy test %s / %s / %s  (%.0f min)" % ("PASS" if r["ok"] else "FAIL", r["level"], r["profile"], r["ref"], r["minutes"])]
    for s in r["steps"]:
        lines.append("  %-10s %-8s %5.1f min" % (s["step"], "ok" if s["ok"] else "PROBLEM", s["minutes"]))
        lines += ["      - " + p for p in s["problems"][:20]]
        lines += ["      ! " + w for w in s.get("warnings", [])[:10]]
    if r.get("problem"):
        lines.append("  " + r["problem"])
    return "\n".join(lines)


def run(cfg, vbox, a):
    kinds = profiles() if a.profile == "all" else a.profile.split(",")
    unknown = [k for k in kinds if k != "auto" and k not in profiles()]
    if unknown:
        raise Problem("Unknown kind of PC: %s. Use auto, %s or all." % (", ".join(unknown), ", ".join(profiles())))
    steps = [s for s in (a.steps or "").split(",") if s] or None
    known = {s for v in cfg["levels"].values() for s in v["steps"]}
    if steps and set(steps) - known:
        raise Problem("Unknown step: %s. Use %s." % (", ".join(sorted(set(steps) - known)), ", ".join(sorted(known))))
    if sys.platform == "win32":                               # this PC slept in the middle of the first long run (2026-12-03)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    ok = True
    for kind in kinds:
        if not a.now:
            def room():
                try:
                    DeployTest(cfg, CODE, OUT, vbox).ready(a.level, a.memory)
                    return ""
                except Problem as e:
                    return str(e) if "memory" in str(e) else ""      # only memory comes back by waiting
            wait_for_turn(print, room if a.wait else lambda: "")
        out = OUT / (datetime.now().strftime("%Y%m%d-%H%M%S") + "_%s_%s" % (a.level, kind))
        r = DeployTest(cfg, CODE, out, vbox, say=lambda s: print(datetime.now().strftime("%H:%M:%S ") + s, flush=True), beat_thread=True).run(
            level=a.level, profile=kind, ref=a.ref, steps=steps, memory=a.memory, cpus=a.cpus, keep=a.keep, show=a.show)
        print(summary(r))
        print("  files: %s" % out, flush=True)
        ok = ok and r["ok"]
    return 0 if ok else 1


def clean(vbox):
    left = vbox.clones()
    for name in left:
        vbox.delete(name)
        print("deleted %s" % name)
    if not left:
        print("No test PCs to delete.")
    return 0


def last():
    files = sorted(OUT.glob("*/result.json"))
    if not files:
        print("No deploy test was run from this folder yet.")
        return 1
    print(summary(json.loads(files[-1].read_text(encoding="utf-8"))))
    print("  files: %s" % files[-1].parent)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cfg = registry.load(CODE / "config" / "deploy_qc.json")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="show", choices=("show", "run", "clean", "last"))
    ap.add_argument("--level", default="quick", choices=tuple(cfg["levels"]))
    ap.add_argument("--profile", default="auto", help="auto, all, or kinds of PC separated by commas")
    ap.add_argument("--ref", default="main", help="branch on GitHub to install")
    ap.add_argument("--steps", default="", help="only these steps, separated by commas")
    ap.add_argument("--memory", type=int, default=0, help="MB for the test PC")
    ap.add_argument("--cpus", type=int, default=0)
    ap.add_argument("--keep", action="store_true", help="do not delete the test PC afterwards")
    ap.add_argument("--show", action="store_true", help="show the test PC's screen while it works")
    ap.add_argument("--wait", action="store_true", help="wait until this PC has the memory, instead of stopping")
    ap.add_argument("--now", action="store_true", help="do not wait for a normal QC run to finish")
    a = ap.parse_args(argv)
    vbox = VBox(cfg)
    try:
        return {"show": lambda: show(cfg, vbox), "run": lambda: run(cfg, vbox, a), "clean": lambda: clean(vbox), "last": last}[a.action]()
    except Problem as e:
        print("PROBLEM: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
