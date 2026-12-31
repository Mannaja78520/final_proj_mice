"""The task-type table points at real things and each example still reaches its row (tools/task_route.py)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import task_route  # noqa: E402

AREA = "tools"
TITLE = "a request gets its task type, headers and skills"
SLOW = False


def run(t):
    # This check may itself run inside a worker, where the hook is silent on purpose.
    held = {k: os.environ.pop(k) for k in ("MICE_DISPATCH_TASK", "MICE_ADVISOR") if k in os.environ}
    try:
        _run(t)
    finally:
        os.environ.update(held)


def _run(t):
    spec = task_route.table()
    config = json.loads((F.CODE / "config" / "skills_packs.json").read_text(encoding="utf-8"))
    packs = config["profiles"]
    ours = {p.name for p in (F.CODE / ".agents" / "skills").iterdir() if (p / "SKILL.md").is_file()}
    fetched = {p["name"] for p in config["packs"] if p.get("install")}     # installed per PC, not kept in the repo
    routed = set(spec["not_routed"])
    for row in spec["types"]:
        name = row["id"]
        t.ok(not row.get("profile") or row["profile"] in packs, "%s: its profile exists" % name, row.get("profile"))
        lost = [s for s in row["systems"] if not (F.CODE / "docs" / "systems" / (s + ".md")).is_file()]
        t.ok(not lost, "%s: its subsystem headers exist" % name, lost)
        first, more = task_route.skills_of(row)
        used = first + more + row.get("new_look", [])
        routed |= set(used)
        lost = [s for s in used if s not in ours | fetched]
        t.ok(not lost, "%s: its skills exist" % name, lost)
        for said in row["examples"]:
            t.ok(name in [r["id"] for r in task_route.classify(said)], "%s: example still matches" % name, said)
    t.eq(sorted(ours - routed), [], "every skill in .agents/skills is in a row or in not_routed")
    web = task_route.brief("ปรับหน้าเว็บ")
    t.ok(all(s in web for s in packs["web-ui"]["must_run"]), "a web request names every skill QC demands", web)
    t.eq(task_route.brief("ขอบคุณครับ"), "", "small talk gets nothing")
    t.ok('"' not in web, "no double quotes: the text travels on command lines")
    t.ok("หน้าเว็บ" not in task_route.for_task("# Fix the thing\n## Goal\nfirmware flash\n## Done\nหน้าเว็บ\n")
         and "docs/systems/fw-core.md" in task_route.for_task("# x\n## Goal\nfirmware flash\n"), "a task file is read by title and Goal")

    def hook(raw):
        return subprocess.run([sys.executable, str(F.CODE / "tools" / "task_route.py"), "hook", "claude"], input=raw,
                              capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    r = hook(json.dumps({"prompt": "แก้กล้อง"}, ensure_ascii=False).encode("utf-8"))
    got = json.loads(r.stdout)["hookSpecificOutput"]
    t.ok(got["hookEventName"] == "UserPromptSubmit" and "app-camera" in got["additionalContext"], "the hook answers", got)
    r = hook(b"not json")
    t.eq((r.returncode, r.stdout), (0, b""), "input it cannot read does not stop the chat")

    import gemini_guard
    ask = {"invocationNum": 0, "lastUserInput": "แก้กล้อง", "cwd": str(F.CODE), "workspacePaths": [str(F.CODE)]}
    got = gemini_guard.answer("PreInvocation", ask, str(F.CODE))
    t.ok("app-camera" in json.dumps(got), "Gemini gets the brief at the first call of a turn", got)
    t.eq(gemini_guard.answer("PreInvocation", dict(ask, invocationNum=1), str(F.CODE)), {}, "and not at every call")
    t.ok("PreInvocation" in gemini_guard.entry("x.py", str(F.CODE)), "the Gemini installer registers it")
    t.ok("task_route.py" in json.dumps(gemini_guard.book_entry(F.CODE, str(F.CODE), True, "python")["UserPromptSubmit"]),
         "the Claude and Codex installer registers it")

    def once(pairs):
        keys = [k for k, _v in pairs]
        assert len(keys) == len(set(keys)), "a key is there twice: %s" % keys
        return dict(pairs)
    repo = json.loads((F.CODE / ".claude" / "settings.json").read_text(encoding="utf-8"), object_pairs_hook=once)
    t.ok("task_route.py" in json.dumps(repo["hooks"]["UserPromptSubmit"]), "chats in the repo run the hook")

    r = subprocess.run([sys.executable, str(F.CODE / "tools" / "gemini_guard.py"), "route", str(F.CODE / "tools" / "task_route.py")],
                       input=json.dumps({"prompt": "แก้กล้อง", "cwd": str(F.CODE)}).encode(), capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode == 0 and b"app-camera" in r.stdout, "the installed Claude and Codex hook reaches it", r)

    for name in ("MICE_DISPATCH_TASK", "MICE_ADVISOR"):
        os.environ[name] = "1"
        r = hook(json.dumps({"prompt": "firmware flash"}).encode())
        del os.environ[name]
        t.eq((r.returncode, r.stdout), (0, b""), "%s: a worker or advisor is not routed again" % name)
    t.eq(task_route.hook_answer({"prompt": "MICE task route: firmware flash"}), {}, "nor a prompt that has the brief")
    t.contains(task_route.for_task("# x\r\n## Goal\r\nfirmware flash\r\n"), "fw-core", "a CRLF task file is read")

    def installed(script, where):
        return subprocess.run([sys.executable, str(F.CODE / "tools" / "gemini_guard.py"), "route", str(script)],
                              input=json.dumps({"prompt": "firmware flash", "cwd": where}).encode(), capture_output=True,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    ours_script = F.CODE / "tools" / "task_route.py"
    t.ok(b"fw-core" in installed(ours_script, "E:/mice_system/APOE").stdout, "a friend's repo gets the advice too")
    t.eq(installed(ours_script, "D:/other").stdout, b"", "a project outside MICE does not")
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "bad.py"
        bad.write_text("print('half an answer')\nraise SystemExit(2)\n", encoding="utf-8")
        r = installed(bad, str(F.CODE))
        t.eq((r.returncode, r.stdout), (0, b""), "a failing advice script never refuses the prompt")
    mine = {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "keep-me"}]}]}
    with tempfile.TemporaryDirectory() as tmp:
        book = Path(tmp) / "settings.json"
        book.write_text(json.dumps({"hooks": mine}), encoding="utf-8")
        gemini_guard.install_book(book, str(F.CODE))
        said = json.dumps(json.loads(book.read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"])
        t.ok("keep-me" in said and "task_route.py" in said, "installing keeps the hooks already there", said)

    from types import SimpleNamespace as NS
    from limitwatch.lease_dispatch import LeaseDispatcher
    worker = NS(roles=NS(add_to=lambda p, row: p), registry=NS(prompt=lambda key, **v: "GO"))
    row = NS(text="# x\n## Goal\nfirmware flash\n", f={}, name="x", branch="claude/x")
    t.contains(LeaseDispatcher.task_prompt(worker, "fresh_resume", row), "docs/systems/fw-core.md", "a worker's prompt has the brief")
    t.ok("fw-core" not in LeaseDispatcher.task_prompt(worker, "status_check", row), "a status question does not")
    row.f = {"Role": "reviewer"}
    t.ok("fw-core" not in LeaseDispatcher.task_prompt(worker, "fresh_resume", row), "a reviewer gets no edit steps")

