"""The deploy test on a throw-away Windows of GitHub (.github/workflows/install-test.yml): the same steps, no VirtualBox.

Why (2026-12-24): four full runs in VirtualBox gave no complete result, because Windows froze inside it. GitHub gives a real
Windows PC for up to six hours. It runs the same guest.ps1 phases and the same leftover rules as session.py.

What it does NOT prove, and says so in result.json: the PC is Windows Server and already has Git, Python and more, it is not
restarted ("reboot" and "bootcheck" are skipped), and private friend repos cannot be downloaded.

It installs and REMOVES MICE on the PC it runs on, so it refuses to start anywhere but on GitHub's own machines."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CODE / "tools"))
import registry                                                      # noqa: E402
from deploy_vm.session import diff_state                             # noqa: E402
from installer.system import child_env                               # noqa: E402

QC = Path("C:/qc")
SKIPPED = ("reboot", "bootcheck")


def allowed(env):
    """Only a PC that GitHub throws away afterwards (never a person's PC, never a self-hosted runner)."""
    return env.get("GITHUB_ACTIONS") == "true" and env.get("RUNNER_ENVIRONMENT") == "github-hosted"


def settings(cfg, level, profile, ref, sha):
    """What guest.ps1 reads: the same content session.py gives the VirtualBox PC."""
    lv = cfg["levels"][level]
    raw = "https://raw.githubusercontent.com/%s/%s/" % (cfg["repo"], sha)
    env = {"MICE_ROOT": cfg["root"], "MICE_BRANCH": ref, "MICE_PROFILE": profile, "MICE_ARGS": lv["args"]}
    if lv.get("optional"):
        env["MICE_OPTIONAL"] = lv["optional"]
    return {"root": cfg["root"], "port": cfg["port"], "hubWaitSeconds": 300,
            "installUrl": raw + "install.ps1", "uninstallUrl": raw + "uninstall.ps1", "env": env}


def phase(name_of_phase, name, minutes, qc=QC, run=subprocess.run):
    """One guest.ps1 phase; its answer, or a plain problem when it hangs or writes none."""
    cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(qc / "guest.ps1"), "-Phase", name_of_phase, "-Name", name]
    try:
        # no pipes: the hub the install starts would keep them open for ever. child_env: GitHub starts us from PowerShell 7
        run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=minutes * 60, env=child_env())
    except subprocess.TimeoutExpired:
        return {"ok": False, "problems": ["not finished after %d minutes" % minutes]}
    answer = qc / (name + ".json")
    if not answer.exists():
        return {"ok": False, "problems": ["'%s' gave no answer" % name_of_phase]}
    return json.loads(answer.read_text(encoding="utf-8-sig"))


def leftovers(before, name, noise, ask, sleep=time.sleep):
    """Same rule as session.py: a thing is a leftover when it is still there at the second look."""
    new, gone = [], []
    for look in (1, 2):
        now = ask("state", "%s%d" % (name, look), 10)
        if "state" not in now:
            return {"ok": False, "problems": now.get("problems") or ["the PC could not be read"]}
        new, gone = diff_state(before, now["state"], noise)
        if not new and not gone:
            break
        if look == 1:
            sleep(60)
    return {"ok": not new and not gone, "new": new, "gone": gone,
            "problems": ["left on the PC: " + x for x in new] + ["missing afterwards: " + x for x in gone]}


def steps_here(steps):
    """The steps GitHub can do; two equal ones that end up next to each other (check, restart, check) are one."""
    left = [s for s in steps if s not in SKIPPED]
    return [s for n, s in enumerate(left) if n == 0 or s != left[n - 1]]


def run_level(cfg, level, ask, say=print, sleep=time.sleep, clock=time.time):
    """The steps of one level in order. A failed install stops the run: the later steps need it."""
    lv, t0 = cfg["levels"][level], clock()
    result = {"where": "github", "level": level, "ok": False, "steps": [],
              "notProved": ["a Windows without Git and Python", "a restart of Windows", "private friend repos"],
              "skipped": [s for s in lv["steps"] if s in SKIPPED]}
    before = ask("baseline", "00_baseline", 10)
    result["windows"] = before.get("windows", "")
    if "state" not in before:
        result["problem"] = "the PC could not be read before the install"
        return result
    steps = steps_here(lv["steps"])
    noise = cfg["windowsNoise"] + (cfg["firefoxNoise"] if any("Mozilla Firefox" in x for x in before["state"]) else [])
    for n, step in enumerate(steps, 1):
        say("%d/%d %s ..." % (n, len(steps), step))
        t, name = clock(), "%02d_%s" % (n, step)
        if step == "leftovers":
            r = leftovers(before["state"], name, noise, ask, sleep)
        else:
            r = ask("install" if step == "repeat" else step, name, lv["minutes"])
        r = dict(r, step=step, minutes=round((clock() - t) / 60, 1))
        result["steps"].append(r)
        say("    %s (%.1f min)" % ("ok" if r["ok"] else "PROBLEM", r["minutes"]))
        for p in r.get("problems") or []:
            say("      - " + p)
        for w in r.get("warnings") or []:
            say("      ! " + w)
        if step == "install" and not r["ok"]:
            say("    the later steps need this one, stopping here")
            break
    result["ok"] = len(result["steps"]) == len(steps) and all(r["ok"] for r in result["steps"])
    result["minutes"] = round((clock() - t0) / 60, 1)
    return result


def main(env=os.environ):
    if not allowed(env):
        print("This test installs and removes MICE on the PC it runs on. It only runs on GitHub's own machines. "
              "On this PC use: python tools/deploy_qc.py run")
        return 2
    cfg = registry.load(CODE / "config" / "deploy_qc.json")
    level, ref, sha = env.get("INSTALL_LEVEL") or "quick", env["INSTALL_REF"], env["INSTALL_SHA"]
    if level not in cfg["levels"]:
        print("Unknown level: %s" % level)
        return 2
    QC.mkdir(exist_ok=True)
    shutil.copy(CODE / "tools" / "deploy_vm" / "guest.ps1", QC / "guest.ps1")
    (QC / "settings.json").write_text(json.dumps(settings(cfg, level, env.get("INSTALL_PROFILE") or "auto", ref, sha)), encoding="utf-8")
    result = run_level(cfg, level, phase, say=lambda s: print(time.strftime("%H:%M:%S ") + s, flush=True))
    result.update(ref=ref, commit=sha)
    (QC / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print("%s  install test on GitHub, level %s" % ("PASS" if result["ok"] else "FAIL", level))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
