"""Full QC on GitHub's machines runs every check, each on exactly one machine.

User 2026-12-04: make QC faster still. .github/workflows/full-qc.yml cuts the suite into Linux shards
plus one Windows machine, so a pull request does not wait for the PC. The danger is a check that no machine
runs. So, on the real list of checks and the real workflow:
 * the shards and the Windows list together hold every check once;
 * the checks that read the firmware build sit together in shard 1, the only one with PlatformIO;
 * the workflow runs as many shards as it cuts, and its last job goes red when any machine does;
 * the cut does not depend on this machine's own last timings.
"""
import re

import qc as F

AREA = "tools"
TITLE = "full QC on GitHub: every check runs on exactly one machine"
SLOW = False


def run(t):
    import run_qc as R
    stems = [f.stem for f in sorted((F.QC / "checks").glob("check_*.py"))]
    flow = (F.CODE / ".github" / "workflows" / "full-qc.yml").read_text(encoding="utf-8")
    ks = [int(x) for x in re.search(r"k: \[([\d, ]+)\]", flow).group(1).split(",")]
    n = int(re.search(r"--shard \$\{\{ matrix\.k \}\}/(\d+)", flow).group(1))
    t.eq(ks, list(range(1, n + 1)), "the workflow starts exactly the shards it cuts")

    win = R.SPEED["windowsOnly"]
    t.ok(set(win) <= set(stems), "the Windows list names real checks", sorted(set(win) - set(stems)))
    times = {**R._durations_in(R.TIMING_SEED), **R._durations_in(R.CI_TIMING)}
    group = R.SPEED["shardTogether"]
    cuts = [R.shard([s for s in stems if s not in win], k, n, times, group) for k in ks]
    ran = sorted(win) + [s for c in cuts for s in c]
    t.eq(sorted(ran), sorted(stems), "shards + Windows list = every check, once")
    t.ok(set(group[0]) <= cuts[0], "the checks that read the firmware build are all in shard 1", sorted(set(group[0]) - cuts[0]))
    t.ok(re.search(r"if: matrix\.k == 1\s+run: python -m pip install -q platformio", flow), "and shard 1 has PlatformIO")
    loads = [sum(times.get(s, 5.0) for s in c) for c in cuts]
    t.ok(max(loads[1:]) < 1.5 * min(loads[1:]), "the other shards carry about the same work", [round(x) for x in loads])
    t.ok("--windows-only" in flow and "fail-fast: false" in flow, "the Windows machine runs its list; one red shard does not hide the rest")
    last = flow[flow.index("\n  full-qc:"):]
    t.ok("if: always()" in last and "needs.linux.result" in last and "needs.windows.result" in last,
         "the job named full-qc is red when any machine is")
    src = (F.QC / "run_qc.py").read_text(encoding="utf-8")
    cut = src[src.index("        mine = shard("):]
    t.ok("load_durations()" not in cut[:300], "every machine cuts the same way: no local timings")
    t.eq(R._shard_of(["--quiet", "--shard", "2/8"]), (2, 8), "--shard 2/8 is understood")
    t.eq(R._patterns(["--quiet", "--shard", "2/8"]), [], "and 2/8 is not taken for a check name")
