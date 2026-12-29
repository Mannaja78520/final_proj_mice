"""Every nong the hub can see answers PIN? with its servo pins SET.

    python tools/bench_nongpins.py [hub-url]

A24-7. Asks each module of type nong for its pin map and names every joint
that would stay silent (arm pins unset = a servo nobody drives). Exit 0 only
when every reachable nong's arm is fully mapped, so a flash flow can call it
as a gate.

Runs against the LIVE hub — this is the bench half; the law itself lives in
qc/lib/nongpins.py and is unit-checked by check_bench_nongpins.
"""
import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qc" / "lib"))
import nongpins                                            # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_login                                         # noqa: E402

HUB = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8642"


try:
    session = board_login.login(HUB, hub=True)
except board_login.LoginProblem as e:
    print(e)
    sys.exit(1)


def ask(dev: str, c: str) -> str:
    status, text = session.get("/api/dev/cmd?dev=%s&c=%s" % (urllib.parse.quote(dev), urllib.parse.quote(c)), timeout=30)
    return text if status == 200 else ""


mods = json.loads(session.get("/api/modules/all", timeout=30)[1]).get("modules") or []
nongs = [m for m in mods if m.get("type") == "nong"]
if not nongs:
    print("no nong module is visible to the hub - nothing to audit")
    sys.exit(1)

bad = 0
for m in nongs:
    routes = m.get("routes") or []
    dev = routes[0].get("dev", "") if routes else ""
    label = "%-4s %-12s %s" % (m.get("id"), m.get("name"), dev or "?")
    if not dev:
        print("%s  NO WAY IN" % label)
        bad += 1
        continue
    raw = ask(dev, "PIN?")
    try:
        arm, body = nongpins.missing(json.loads(raw))
    except ValueError:
        print("%s  no PIN? reply (%r...)" % (label, raw[:40]))
        bad += 1
        continue
    if arm:
        print("%s  SILENT ARM JOINTS: %s"
              % (label, ", ".join("%s=%s" % kv for kv in arm)))
        bad += 1
    else:
        note = ("  (body unset: %s)" % ", ".join(p for p, _ in body)) \
            if body else ""
        print("%s  ok%s" % (label, note))

sys.exit(1 if bad else 0)
