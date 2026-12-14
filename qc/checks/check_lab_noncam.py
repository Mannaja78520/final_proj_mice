"""The non-camera lab tests rehearse cleanly against a pretend lab, and say plainly what is missing.

WHY (user 2026-12-02): in the lab one press starts the test; nothing may break on the day for a
reason a rehearsal could have found. So this runs every test (OTA, RS485, ESP-NOW, gachapon,
dance, TV, net-drop) against tools/lab_tests/fake.py with strict wording (a missing Thai text
key raises), and checks: all pass, the menu entries match the tests, a dry run writes no
experiment record, and a dead hub gives a plain pre-flight answer instead of a traceback.
A pass says nothing about real boards: the fake only proves the script, prompts and
bookkeeping work.
"""
import json
import os
import subprocess
import sys

import qc as F

AREA = "bench"
TITLE = "non-camera lab tests: dry-run all pass, menu in step, plain pre-flight"
SLOW = False


def run(t):
    root = F.CODE
    cfg = json.loads((root / "config" / "lab_noncam.json").read_text(encoding="utf-8"))
    ids = list(cfg["tests"])
    t.ok(len(ids) >= 7, "seven tests are configured", ",".join(ids))
    rec = root / cfg["records"]
    before = rec.read_bytes()
    r = subprocess.run([sys.executable, str(root / "tools" / "lab_noncam.py"), "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, cwd=root, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode == 0, "every test passes in the pretend lab",
         "\n".join(l for l in r.stdout.splitlines() if "FAIL" in l) or r.stderr[-300:])
    for i in ids:
        t.ok("--> %s: PASS" % i in r.stdout, "test %s ran to a verdict" % i)
    t.ok(rec.read_bytes() == before, "a dry run writes no experiment record (it is not a measurement)")
    menu = json.loads((root / "config" / "lab_tests.d" / "noncam.json").read_text(encoding="utf-8"))["tests"]
    t.ok({m["id"] for m in menu} == {"noncam." + i for i in ids}, "menu entries match the tests, one each")
    t.ok(all(m["command"].endswith(m["id"].split(".")[1]) for m in menu), "each entry runs its own test")
    r2 = subprocess.run([sys.executable, str(root / "tools" / "lab_noncam.py"), "rs485", "--hub", "http://127.0.0.1:9"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, cwd=root, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok("Traceback" not in r2.stderr and r2.returncode == 1 and "!!" in r2.stdout,
         "a dead hub is a plain pre-flight answer, not a traceback", r2.stderr[-200:])

    # A Windows console is cp1252; Thai prompts must not crash it (found on the PC 2026-12-02).
    env = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
    r3 = subprocess.run([sys.executable, str(root / "tools" / "lab_noncam.py"), "rs485", "--hub", "http://127.0.0.1:9"],
                        capture_output=True, timeout=120, cwd=root, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(b"Traceback" not in r3.stderr and r3.returncode == 1,
         "Thai text prints on a cp1252 console without a traceback", r3.stderr[-200:].decode("utf-8", "replace"))
