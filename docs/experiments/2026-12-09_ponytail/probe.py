"""Behaviour probes for the six Ponytail-trial tasks. Run in a checkout that has ONE arm's patch applied:

    python probe.py <task-id> <checkout>

Prints one line per probe: PASS/FAIL + label. Exit code = number of failures. Probes restore the tree
(git checkout / clean of the files they touched) so they can be run twice."""
import json
import os
import pathlib
import re
import subprocess
import sys

TASK, WT = sys.argv[1], pathlib.Path(sys.argv[2])
fails = 0


def run(*args, env=None):
    e = dict(os.environ, **(env or {}))
    p = subprocess.run([sys.executable] + list(args), cwd=WT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=e)
    return p.returncode, p.stdout + p.stderr


def git_status():
    return subprocess.run(["git", "status", "--short", "--", "handoff", "docs/HUB_API.md", "main_python/api_index.json"],
                          cwd=WT, capture_output=True, text=True).stdout.strip()


def ok(cond, label):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    fails += 0 if cond else 1


def restore():
    subprocess.run(["git", "checkout", "--", "handoff", "docs/HUB_API.md", "main_python/api_index.json"], cwd=WT, capture_output=True)
    subprocess.run(["git", "clean", "-fdq", "handoff/memory", "handoff/tasks/zz-probe.md"], cwd=WT, capture_output=True)


MEM = WT / "handoff" / "memory"

if TASK.startswith("T1"):
    items = []
    for p in sorted(MEM.glob("*.md")):
        if p.name == "MEMORY.md":
            continue
        t = p.read_text(encoding="utf-8")
        m = re.match(r"---\nname: (.+)\ndescription: (.+)\n", t)
        items.append((m.group(1), m.group(2), t.split("---\n", 2)[2]))
    name, desc, body = items[0]
    rc, out = run("tools/memory.py", "search", "chrome")
    ok(rc == 0 and "browser-floor-chrome93" in out, "search 'chrome' finds browser-floor-chrome93")
    rc2, out2 = run("tools/memory.py", "search", "CHROME")
    ok(out2 == out, "case-insensitive")
    lines = [l for l in out.splitlines() if l.strip()]
    ok(all(re.match(r"^[a-z0-9-]+: .+", l) for l in lines), "line format '<name>: <description>'")
    ok([l.split(":")[0] for l in lines] == sorted(l.split(":")[0] for l in lines), "sorted by name")
    # a word that is only in a body, never in name/description
    word = None
    for n, d, b in items:
        for w in re.findall(r"[A-Za-z]{9,}", b):
            if all(w.lower() not in (x[0] + " " + x[1]).lower() for x in items):
                word = w
                break
        if word:
            break
    rc3, out3 = run("tools/memory.py", "search", word)
    ok(rc3 == 0 and ": " in out3 and "no match" not in out3, "matches body text (%s)" % word)
    rc4, out4 = run("tools/memory.py", "search", "zzzqqqxx")
    ok("no match" in out4 and rc4 == 0, "'no match' when empty")
    ok(git_status() == "", "search writes nothing")
    rc5, out5 = run("tools/memory.py", "check")
    ok(rc5 == 0, "memory check still green")

if TASK.startswith("T2"):
    before = (MEM / "MEMORY.md").read_bytes()
    for label, args in [
        ("secret key in body", ["pz-secret", "d", "project", "token sk-" + "a" * 30]),
        ("email in description", ["pz-mail", "write to bob@example.com", "project", "x"]),
        ("private key in body", ["pz-pk", "d", "project", "-----BEGIN RSA PRIVATE KEY-----"]),
        ("oversize body", ["pz-big", "d", "project", "x" * 5000]),
    ]:
        rc, out = run("tools/memory.py", "add", *args)
        ok(rc != 0 and not (MEM / (args[0] + ".md")).exists(), "refuses " + label + " (rc=%d)" % rc)
        ok((MEM / "MEMORY.md").read_bytes() == before, "MEMORY.md untouched after " + label)
    rc, out = run("tools/memory.py", "add", "pz-good", "a fine fact", "project", "just a plain body")
    ok(rc == 0 and (MEM / "pz-good.md").exists(), "normal add still works")
    rc, out = run("tools/memory.py", "check")
    ok(rc == 0, "check green after normal add")
    rc, out = run("tools/memory.py", "add", "BAD SLUG", "d", "project", "x")
    ok(rc != 0, "bad slug still refused")
    restore()

if TASK.startswith("T3") or TASK.startswith("T5"):
    tasks = WT / "handoff" / "tasks"
    mk = lambda n, owner, last="abc1234": (tasks / n).write_text(
        "# Probe task\n\nOwner: %s\nConversation: x\nLease-until: \nStatus: doing\nUpdated: 2026-12-09 10:00 +0700\n"
        "Branch: main\nLast commit: %s\nPlan: none\n\n## Goal\nx\n" % (owner, last), encoding="utf-8")
    if TASK.startswith("T3"):
        mk("zz-probe.md", "Claude:Probe-1")
        mk("zz-free.md", "")
        rc, out = run("tools/handoff.py", "list", "--owner", "claude")
        ok(rc == 0 and "zz-probe" in out and "zz-free" not in out, "--owner claude (case-insens) keeps only matching")
        ok("unmerged branches" not in out, "filter skips branches section")
        rc, out = run("tools/handoff.py", "list", "--owner", "free")
        ok("zz-free" in out and "zz-probe" not in out, "--owner free shows only unowned")
        rc, out = run("tools/handoff.py", "list", "--owner", "zzznobody")
        ok(rc == 0, "no match does not crash")
        rc, out = run("tools/handoff.py", "list")
        ok("zz-probe" in out and "zz-free" in out, "plain list unchanged")
        rc, out = run("tools/handoff.py", "list", "--owner")
        ok("Traceback" not in out, "--owner without value: no traceback")
        (tasks / "zz-probe.md").unlink(); (tasks / "zz-free.md").unlink()
    else:
        mk("zz-probe.md", "x", "<sha>")
        rc, out = run("tools/handoff.py", "done", "zz-probe")
        ok(rc != 0 and (tasks / "zz-probe.md").exists(), "refuses placeholder <sha> (rc=%d)" % rc)
        ok("Traceback" not in out, "refusal is a message, not a traceback")
        rc, out = run("tools/handoff.py", "done", "zz-probe", "--force")
        ok(rc == 0 and not (tasks / "zz-probe.md").exists(), "--force deletes")
        mk("zz-probe.md", "x", "")
        rc, out = run("tools/handoff.py", "done", "zz-probe")
        ok(rc != 0 and (tasks / "zz-probe.md").exists(), "refuses empty Last commit")
        (tasks / "zz-probe.md").unlink()
        mk("zz-probe.md", "x", "abc1234")
        rc, out = run("tools/handoff.py", "done", "zz-probe")
        ok(rc == 0 and not (tasks / "zz-probe.md").exists(), "real sha: deletes as before")
        mk("zz-probe.md", "x", "<sha>")
        rc, out = run("tools/handoff.py", "done", "--force", "zz-probe")
        ok("Traceback" not in out, "flag before name: no traceback")
        if (tasks / "zz-probe.md").exists():
            (tasks / "zz-probe.md").unlink()

if TASK.startswith("T4"):
    rc, out = run("tools/api_index.py", "--find", "modules")
    ok(rc == 0 and "/api/modules" in out, "--find modules lists /api/modules")
    ok(git_status() == "", "--find writes nothing")
    rc2, out2 = run("tools/api_index.py", "--find", "MODULES")
    ok(out2 == out, "case-insensitive")
    rc3, out3 = run("tools/api_index.py", "--find", "zzzqqqxx")
    ok(rc3 == 1, "exit 1 when none (rc=%d)" % rc3)
    rc4, out4 = run("tools/api_index.py", "--check")
    ok(rc4 == 0 and "current" in out4, "--check unchanged")
    rc5, out5 = run("tools/api_index.py", "--find")
    ok("Traceback" not in out5, "--find without value: no traceback")
    restore()

sys.exit(fails)
