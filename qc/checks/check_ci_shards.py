"""Full QC on GitHub's machines runs every check, each on exactly one machine.

User 2026-12-04: make QC faster still. .github/workflows/full-qc.yml cuts the suite into Linux shards
plus one Windows machine, so a pull request does not wait for the PC. The danger is a check that no machine
runs. So, on the real list of checks and the real workflow:
 * the shards and the Windows list together hold every check once;
 * the checks that read the firmware build sit together in shard 1, the only one with PlatformIO;
 * the workflow runs as many shards as it cuts, and its last job goes red when any machine does;
 * the cut does not depend on this machine's own last timings.
"""
import json
import re
import sys

import qc as F

AREA = "tools"
TITLE = "full QC on GitHub: every check runs on exactly one machine"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import run_qc as R
    stems = [f.stem for f in sorted((F.QC / "checks").glob("check_*.py"))]
    flow = (F.CODE / ".github" / "workflows" / "full-qc.yml").read_text(encoding="utf-8")
    # 2026-12-11: auto-merged commits start no push run, so main had no full QC since 2026-12-04.
    t.ok("runs-on: ubuntu-24.04" in flow, "the Linux shards run on a pinned image, so a new one cannot break every PR")
    t.ok("schedule:" in flow.split("permissions:")[0], "main gets a full QC every day even when only Auto-merge writes it")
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
    for i, tool in ((1, "platformio"), (2, "qc-requirements-vision")):
        t.ok(set(group[i - 1]) <= cuts[i - 1], "group %d of shardTogether is all in shard %d" % (i, i),
             sorted(set(group[i - 1]) - cuts[i - 1]))
        t.ok(re.search(r"if: matrix\.k == %d\n\s+run:[^#]*?%s" % (i, tool), flow), "and shard %d installs %s" % (i, tool))
    vision = flow.split("if: matrix.k == 2", 1)[1].split("- run: npm ci", 1)[0]
    t.ok(re.search(r"for i in.*?apt-get update -q &&\s+sudo .*?apt-get install .*?libegl1", vision, re.S),
         "vision setup refreshes package indexes inside each retry before installing Mesa")
    t.ok('if [ "$i" -eq 3 ]; then exit 1; fi' in vision,
         "vision setup fails at dependency installation when retries are exhausted")
    loose = [s for s in stems if s not in group[1] and re.search(
        r"^\s*(import|from) (torch|mujoco|cv2)\b", (F.QC / "checks" / (s + ".py")).read_text(encoding="utf-8"), re.M)]
    t.ok(not loose, "every check that imports torch, mujoco or cv2 is in group 2", loose)
    t.ok(set(R.SPEED["pcOnly"]) <= set(stems), "the PC list names real checks")
    merge = (F.CODE / ".github" / "workflows" / "auto-merge.yml").read_text(encoding="utf-8")
    t.ok("REQUIRED = ['quick-qc', 'full-qc']" in merge and "workflows: [CI, Full QC]" in merge,
         "nothing is merged by itself before the full suite is green")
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

    # tools/ci_qc.py: what GitHub says is the verdict, and no answer is never green
    import ci_qc
    sha = "a" * 40

    def ask(states, log="", push=0):
        """verdict() against a played GitHub: `states` = what each question about the run gets."""
        seen, clock, queue = [], [0.0], list(states)

        def sh(*cmd):
            seen.append(" ".join(cmd))
            if cmd[:2] == ("git", "rev-parse"):
                return 0, sha + "\n"
            if cmd[0] == "git":
                return push, ""
            if cmd[2] == "view":
                return 0, log
            now = queue.pop(0) if len(queue) > 1 else queue[0]
            return (1, "") if now is None else (0, json.dumps(
                [{"databaseId": 7, "headSha": now[2] if len(now) > 2 else sha, "status": now[0], "conclusion": now[1]}]))

        def sleep(s):
            clock[0] += s
        return ci_qc.RemoteQc(sh=sh, sleep=sleep, clock=lambda: clock[0], say=lambda m: seen.append(m)).verdict(), seen

    red = "linux (3)\tQC\t2026-12-04T01:02:03.4Z what regressed:\nlinux (3)\tQC\t2026-12-04T01:02:03.5Z   - a / b\n"
    got, seen = ask([("queued", ""), None, ("completed", "success")])
    t.ok(got is True and any(":refs/heads/batch/" in x and "HEAD" not in x for x in seen),
         "green run: PASS, one failed question on the way does not matter, and the batch branch is removed", seen)
    got, seen = ask([("completed", "failure")], red)
    t.ok(got is False and "- a / b" in seen, "red run: FAIL, and only the failing line is shown", seen)
    t.eq(ask([("completed", "failure")], "pip: no network")[0], None, "a machine that broke before QC is no verdict")
    t.eq(ask([("completed", "cancelled")], red)[0], None, "a cancelled run is no verdict")
    t.eq(ask([("completed", "success", "b" * 40)])[0], None, "a green run of another commit is no verdict")
    t.eq(ask([None])[0], None, "no answer at all is no verdict")
    t.eq(ask([("completed", "success")], push=1)[0], None, "a refused push is no verdict")
