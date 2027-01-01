"""QC checks for tools/codex_dispatch.py and tools/gemini_dispatch.py in isolated temp dirs."""
import importlib.util
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

import qc as F

AREA = "tools"
TITLE = "codex_dispatch and gemini_dispatch isolate DB flips, backups, and CLI args"


def _load_mod(name, rel_path):
    path = F.CODE / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _init_fake_codex_db(codex_dir, target_cwd, other_cwd, rollout_target, rollout_other):
    codex_dir.mkdir(parents=True, exist_ok=True)
    db_path = codex_dir / "state_5.sqlite"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE threads ("
        "id TEXT PRIMARY KEY, cwd TEXT, source TEXT, thread_source TEXT, "
        "originator TEXT, created_at INTEGER, rollout_path TEXT, title TEXT)"
    )
    now = int(time.time())
    conn.execute(
        "INSERT INTO threads VALUES (?, ?, 'exec', 'user', 'codex_cli_rs', ?, ?, ?)",
        ("other-tid-1", str(other_cwd), now, str(rollout_other), "Other task"),
    )
    conn.execute(
        "INSERT INTO threads VALUES (?, ?, 'vscode', 'user', 'codex_work_desktop', ?, ?, ?)",
        ("existing-vscode-1", str(target_cwd), now - 100, str(rollout_other), "Existing"),
    )
    conn.commit()
    conn.close()

    rollout_line = json.dumps({"payload": {"source": "exec", "originator": "codex_cli_rs"}})
    rollout_target.write_text(rollout_line + "\n{\"msg\":\"hi\"}\n", encoding="utf-8")
    rollout_other.write_text(rollout_line + "\n", encoding="utf-8")
    (codex_dir / "session_index.jsonl").write_text("", encoding="utf-8")
    return db_path


def _check_codex_dispatch(t):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tmp_home = root / "home"
        codex_dir = tmp_home / ".codex"
        target_cwd = root / "work_target"
        other_cwd = root / "work_other"
        target_cwd.mkdir()
        other_cwd.mkdir()
        # The test temp directory can live within a real task worktree.
        subprocess.run(["git", "init", "-q", "-b", "qc-dispatch", str(target_cwd)], check=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        rollout_target = root / "rollout_target.jsonl"
        rollout_other = root / "rollout_other.jsonl"
        log_path = root / "logs" / "codex.log"

        db_path = _init_fake_codex_db(codex_dir, target_cwd, other_cwd, rollout_target, rollout_other)

        fake_codex = root / "fake_codex.py"
        fake_codex.write_text(
            "import sqlite3, sys, time\n"
            "db, cwd, rollout = sys.argv[1], sys.argv[2], sys.argv[3]\n"
            "open(db + '.args', 'w', encoding='utf-8').write(chr(10).join(sys.argv[4:]))\n"
            "conn = sqlite3.connect(db)\n"
            "conn.execute(\"INSERT INTO threads VALUES (?, ?, 'exec', 'user', 'codex_cli_rs', ?, ?, ?)\",\n"
            "             ('target-tid-1', cwd, int(time.time()), rollout, 'Target task'))\n"
            "conn.commit()\n"
            "conn.close()\n"
            "print('fake codex ran')\n",
            encoding="utf-8",
        )

        driver = root / "run_codex_dispatch.py"
        driver.write_text(
            "import subprocess, sys\n"
            "from unittest import mock\n"
            "args = list(sys.argv)\n"
            "sys.path.insert(0, args[1])\n"
            "import codex_dispatch\n"
            "real_popen = subprocess.Popen\n"
            "def fake_popen(cmd, **kw):\n"
            "    if 'fake.js' not in cmd:\n"            # git calls of the owner gate stay real
            "        return real_popen(cmd, **kw)\n"
            "    return real_popen([sys.executable, args[2], args[3], args[4], args[5], *cmd[2:]],\n"
            "                      stdout=kw.get('stdout'), stderr=kw.get('stderr'))\n"
            "with mock.patch.object(codex_dispatch, 'codex_js', return_value='fake.js'), \\\n"
            "     mock.patch.object(codex_dispatch, 'managed_provider_enabled', return_value=True), \\\n"
            "     mock.patch.object(codex_dispatch.subprocess, 'Popen', side_effect=fake_popen), \\\n"
            "     mock.patch.object(sys, 'argv', ['codex_dispatch.py', '--cwd', args[4], '--log', args[6], 'do task']):\n"
            "    raise SystemExit(codex_dispatch.main())\n",
            encoding="utf-8",
        )

        env = dict(os.environ, HOME=str(tmp_home), USERPROFILE=str(tmp_home))
        res = subprocess.run(
            [
                sys.executable, str(driver),
                str(F.CODE / "tools"), str(fake_codex), str(db_path),
                str(target_cwd), str(rollout_target), str(log_path),
            ],
            env=env, capture_output=True, text=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        t.ok(res.returncode == 0, "codex_dispatch exits 0 with fake SQLite and temp HOME", res.stderr)

        sent = Path(str(db_path) + ".args").read_text(encoding="utf-8")
        t.ok("model_auto_compact_token_limit=120000" in sent and "background_terminal_max_timeout=900000" in sent,
             "codex_dispatch sends the session settings to Codex", sent[:600])
        t.ok("yield_time_ms" in sent, "a writing job is told to wait for long commands in one call", sent[-600:])

        backups = list((codex_dir / "backups_visible").glob("state_5.*.sqlite"))
        t.ok(len(backups) == 1, "codex_dispatch creates a SQLite backup in ~/.codex/backups_visible", str(backups))

        conn = sqlite3.connect(str(db_path))
        rows = dict((r[0], (r[1], r[2])) for r in conn.execute("SELECT id, source, originator FROM threads").fetchall())
        conn.close()

        t.eq(rows.get("target-tid-1"), ("vscode", "codex_work_desktop"),
             "target task row is flipped to vscode/codex_work_desktop")
        t.eq(rows.get("other-tid-1"), ("exec", "codex_cli_rs"),
             "unrelated task row in state_5.sqlite is untouched")
        t.eq(rows.get("existing-vscode-1"), ("vscode", "codex_work_desktop"),
             "already-visible row remains unchanged")

        idx_text = (codex_dir / "session_index.jsonl").read_text(encoding="utf-8")
        t.ok("target-tid-1" in idx_text and "other-tid-1" not in idx_text,
             "session_index.jsonl records only the target thread")

        patched = json.loads(rollout_target.read_text(encoding="utf-8").splitlines()[0])
        t.eq(patched["payload"]["source"], "vscode", "rollout file source is patched to vscode")
        t.ok((root / "rollout_target.jsonl.bak").is_file(), "rollout file backup .bak is created")
        other_rollout = json.loads(rollout_other.read_text(encoding="utf-8").splitlines()[0])
        t.eq(other_rollout["payload"]["source"], "exec", "unrelated rollout file is untouched")


def _check_heavy_slot(t):
    cd = _load_mod("mice_codex_heavy_qc", "tools/codex_dispatch.py")
    with tempfile.TemporaryDirectory() as tmp:
        cd.HOME = tmp
        with cd.heavy_slot(tmp, "hard", False) as first:
            with cd.heavy_slot(tmp, "architect", False) as second:
                t.eq((first, second), (True, False), "a second heavy Codex job is refused")
            with cd.heavy_slot(tmp, "normal", False) as normal, cd.heavy_slot(tmp, "hard", True) as review:
                t.eq((normal, review), (True, True), "normal work and a read-only review are not held back")
        with cd.heavy_slot(tmp, "hard", False) as again:
            t.ok(again, "the next heavy job starts after the first ends")


    # AI Watch counts the same rule, so it waits instead of starting a job that would be refused.
    sys.path.insert(0, str(F.CODE / "tools"))
    from types import SimpleNamespace as NS
    from limitwatch import lease_dispatch as LD
    stub = NS(state={"auto_jobs": {"a": {"agent": "codex", "tier": "hard"}}}, _procs={}, _capacity_entries=[], late=NS(running_on=lambda agent: []),
              completion=NS(incoming_jobs=dict, procs=NS(alive=lambda job, proc: True)),
              registry=NS(quota_parallel=lambda *a: 3, tier_weight=lambda tier: 1, max_parallel=lambda agent: 3))
    cls = next(v for v in vars(LD).values() if isinstance(v, type) and "has_capacity" in vars(v))
    stub.capacity_usage = cls.capacity_usage.__get__(stub)
    got = [cls.has_capacity(stub, agent, None, tier=tier, check_round=False)
           for agent, tier in (("codex", "architect"), ("codex", "normal"), ("claude", "hard"))]
    t.eq(got, [False, True, True], "one heavy Codex job holds back only another heavy Codex job")

    # Contention between a direct heavy start and AI Watch: BUSY_CODE defers without a failure count.
    from limitwatch import completion as CMP, direct_gate as DG
    with tempfile.TemporaryDirectory() as tmp:
        cd.HOME = tmp
        with cd.heavy_slot(tmp, None, False, model="gpt-6.2-sol") as held:
            t.ok(held, "direct heavy start with --model only holds the slot")
            with cd.heavy_slot(tmp, "hard", False) as blocked:
                t.ok(not blocked, "a second heavy job is blocked by a --model-only heavy start")
            t.eq([DG.heavy_busy("codex", "hard", Path(tmp) / "mice_heavy"),
                  DG.heavy_busy("codex", "normal", Path(tmp) / "mice_heavy"),
                  DG.heavy_busy("claude", "hard", Path(tmp) / "mice_heavy")],
                 [True, False, False], "heavy_busy sees only a held heavy Codex slot")
        # has_capacity checks heavy_busy even when auto_jobs/active is empty.
        empty_stub = NS(state={"auto_jobs": {}}, _procs={}, _capacity_entries=[], late=NS(running_on=lambda agent: []),
                        completion=NS(incoming_jobs=dict, procs=NS(alive=lambda job, proc: False)),
                        registry=NS(quota_parallel=lambda *a: 3, tier_weight=lambda tier: 1, max_parallel=lambda agent: 3))
        empty_stub.capacity_usage = cls.capacity_usage.__get__(empty_stub)
        orig_busy = LD.heavy_busy
        LD.heavy_busy = lambda agent, tier: agent == "codex" and tier in ("hard", "architect")
        try:
            t.eq([cls.has_capacity(empty_stub, "codex", None, tier="hard", check_round=False),
                  cls.has_capacity(empty_stub, "codex", None, tier="normal", check_round=False)],
                 [False, True], "empty active map still waits when heavy_busy is True")
        finally:
            LD.heavy_busy = orig_busy
        events, requeued, failed = [], [], []
        d_stub = NS(repo_root=tmp, _procs={"t1": object()}, state={"auto_jobs": {"t1": {"agent": "codex", "tier": "hard", "cwd": tmp, "log": str(Path(tmp) / "job.log")}}},
                    failover=NS(record_outcome=lambda *a, **k: failed.append(a)),
                    _requeue_task=lambda path, ag, why, now, tier=None: requeued.append((ag, why, tier)),
                    event=events.append)
        tracker = object.__new__(CMP.CompletionTracker)
        tracker.d = d_stub
        out = tracker._check_ended("t1", d_stub.state["auto_jobs"]["t1"], DG.BUSY_CODE, None, {})
        t.eq((out, "t1" in d_stub.state["auto_jobs"], failed, requeued),
             ([], False, [], [("codex", "waiting for heavy Codex slot", "hard")]),
             "BUSY_CODE requeues the task without recording a failure or keeping a live job")
        # Inbox-adopted / reloaded job: rc is None, marker is in log.err.
        d_stub.state["auto_jobs"]["t2"] = {"agent": "codex", "tier": "hard", "cwd": tmp, "log": str(Path(tmp) / "job2.log")}
        (Path(tmp) / "job2.log.err").write_text(DG.BUSY_MSG + "\n", encoding="utf-8")
        out2 = tracker._check_ended("t2", d_stub.state["auto_jobs"]["t2"], None, None, {})
        t.eq((out2, "t2" in d_stub.state["auto_jobs"], failed, len(requeued)),
             ([], False, [], 2), "rc=None with BUSY_MSG in log.err also defers without recording a failure")
        t.ok(any("AUTO_DEFER" in e for e in events), "BUSY_CODE logs AUTO_DEFER", str(events))


def _check_gemini_dispatch(t):
    gemini = _load_mod("mice_gemini_dispatch_qc", "tools/gemini_dispatch.py")
    gemini.managed_provider_enabled = lambda repo, provider: True  # fake worker uses isolated files
    gemini.enter = lambda repo, cwd, agent, tier=None, read_only=False, model=None: tier  # check_direct_gate tests the gate

    try:
        gemini.resolve_model_effort(tier="nonexistent")
        t.ok(False, "resolve_model_effort rejects unknown tier")
    except ValueError:
        t.ok(True, "resolve_model_effort rejects unknown tier")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cwd = root / "wt"
        cwd.mkdir()
        bin_dir = root / "bin"
        bin_dir.mkdir()
        fake_agy = root / "fake_agy.py"
        fake_agy.write_text(
            "import sys\n"
            "mode = sys.argv[1] if len(sys.argv) > 1 else 'ok'\n"
            "if mode == 'fail':\n"
            "    raise SystemExit(3)\n"
            "sys.stdout.write('ok output\\n')\n"
            "sys.stderr.write('warn stderr\\n')\n",
            encoding="utf-8",
        )
        agy_sh = bin_dir / "agy"
        agy_sh.write_text(f"#!/bin/sh\nexec {sys.executable} {fake_agy} ok \"$@\"\n", encoding="utf-8")
        try:
            agy_sh.chmod(0o755)
        except OSError:
            pass
        (bin_dir / "agy.cmd").write_text(f"@echo off\r\n\"{sys.executable}\" \"{fake_agy}\" ok %*\r\n", encoding="utf-8")

        log_file = root / "gem.log"

        captured_cmds = []
        real_popen, real_run = subprocess.Popen, subprocess.run

        def fake_run_ok(cmd, **kw):
            if cmd[0] == "git":          # the worktree lookup, not the worker
                return real_run(cmd, **kw)
            captured_cmds.append(list(cmd))
            if kw.get("stdout"):
                kw["stdout"].write("ok output\n")
                kw["stdout"].close()
            if kw.get("stderr"):
                kw["stderr"].write("warn stderr\n")
                kw["stderr"].close()
            return subprocess.CompletedProcess(cmd, 0)

        def fake_popen_ok(cmd, **kw):
            if cmd[0] == "git":          # the worktree lookup, not the worker
                return real_popen(cmd, **kw)
            captured_cmds.append(list(cmd))
            pop_kw = {k: kw[k] for k in ("cwd", "stdin", "stdout", "stderr", "text", "encoding", "errors", "bufsize") if k in kw}
            return real_popen([sys.executable, str(fake_agy), "ok"], **pop_kw)

        env_path = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
        with mock.patch.dict(os.environ, {"PATH": env_path}), \
             mock.patch.object(gemini.subprocess, "run", side_effect=fake_run_ok), \
             mock.patch.object(gemini.subprocess, "Popen", side_effect=fake_popen_ok), \
             mock.patch.object(gemini.sys, "argv", [
                 "gemini_dispatch.py", "--cwd", str(cwd), "--log", str(log_file),
                 "--tier", "simple", 'Say "hello"',
             ]):
            try:
                gemini.main()
                rc = 0
            except SystemExit as e:
                rc = e.code

        t.eq(rc, 0, "gemini_dispatch exits 0 when agy succeeds")
        t.eq(log_file.read_text(encoding="utf-8"), "ok output\n", "gemini_dispatch writes stdout to --log")
        t.eq((root / "gem.log.err").read_text(encoding="utf-8"), "warn stderr\n",
             "gemini_dispatch writes stderr to --log.err")
        t.ok(len(captured_cmds) == 1 and '"' not in captured_cmds[0][-1] and "'hello'" in captured_cmds[0][-1],
             "gemini_dispatch replaces double quotes with single quotes in prompt")
        t.ok("--dangerously-skip-permissions" not in captured_cmds[0],
             "gemini_dispatch keeps permission bypass opt-in")

        with mock.patch.dict(os.environ, {"PATH": env_path}), \
             mock.patch.object(gemini.subprocess, "run", side_effect=fake_run_ok), \
             mock.patch.object(gemini.subprocess, "Popen", side_effect=fake_popen_ok), \
             mock.patch.object(gemini.sys, "argv", [
                 "gemini_dispatch.py", "--cwd", str(cwd), "--skip-permissions", "--log", str(log_file),
                 "--tier", "simple", "managed job",
             ]):
            try:
                gemini.main()
                rc_skip = 0
            except SystemExit as e:
                rc_skip = e.code
        t.eq(rc_skip, 0, "gemini_dispatch accepts --skip-permissions")
        t.ok("--dangerously-skip-permissions" in captured_cmds[-1],
             "gemini_dispatch maps opt-in to agy permission flag")

        settings_file = root / "settings.json"
        settings_file.write_text("{}", encoding="utf-8")
        with mock.patch.dict(os.environ, {"PATH": env_path, "MICE_GEMINI_SETTINGS": str(settings_file)}), \
             mock.patch.object(gemini.subprocess, "run", side_effect=fake_run_ok), \
             mock.patch.object(gemini.subprocess, "Popen", side_effect=fake_popen_ok), \
             mock.patch.object(gemini.sys, "argv", [
                 "gemini_dispatch.py", "--cwd", str(cwd), "--skip-permissions", "settings job",
             ]):
            try:
                gemini.main()
                rc_settings = 0
            except SystemExit as e:
                rc_settings = e.code
        t.eq(rc_settings, 0, "gemini settings remain accepted with permission bypass")
        settings_index = captured_cmds[-1].index("--settings")
        t.eq(captured_cmds[-1][settings_index + 1], str(settings_file),
             "explicit settings path is retained")

        def fake_run_fail(cmd, **kw):
            if cmd[0] == "git":          # the worktree lookup, not the worker
                return real_run(cmd, **kw)
            captured_cmds.append(list(cmd))
            return subprocess.CompletedProcess(cmd, 3)

        def fake_popen_fail(cmd, **kw):
            if cmd[0] == "git":          # the worktree lookup, not the worker
                return real_popen(cmd, **kw)
            captured_cmds.append(list(cmd))
            pop_kw = {k: kw[k] for k in ("cwd", "stdin", "stdout", "stderr", "text", "encoding", "errors", "bufsize") if k in kw}
            return real_popen([sys.executable, str(fake_agy), "fail"], **pop_kw)

        fake_stdin = mock.MagicMock()
        fake_stdin.buffer = io.BytesIO(b"line one\n  line two\n")
        commands_before_stdin = len(captured_cmds)
        with mock.patch.dict(os.environ, {"PATH": env_path}), \
             mock.patch.object(gemini.subprocess, "run", side_effect=fake_run_fail), \
             mock.patch.object(gemini.subprocess, "Popen", side_effect=fake_popen_fail), \
             mock.patch.object(gemini.sys, "stdin", fake_stdin), \
             mock.patch.object(gemini.sys, "argv", [
                 "gemini_dispatch.py", "--cwd", str(cwd), "-",
             ]):
            try:
                gemini.main()
                rc_fail = 0
            except SystemExit as e:
                rc_fail = e.code
        t.eq(rc_fail, 3, "gemini_dispatch propagates non-zero exit code from agy")
        t.ok(len(captured_cmds) == commands_before_stdin + 1 and "line one line two" in captured_cmds[-1][-1],
             "stdin prompt mode reads and normalizes whitespace")


def _check_gemini_stream(t):
    """agy's event stream becomes a plain log, a usage file and an honest exit code."""
    gemini = _load_mod("mice_gemini_stream_qc", "tools/gemini_dispatch.py")
    real_popen = subprocess.Popen

    def step(i, text):
        return {"event": "step_update", "step_update": {"step_type": "agent_response", "step_index": i, "text_delta": text}}

    def result(**kw):
        return {"event": "result", "result": dict({"status": "SUCCESS", "usage": {"input_tokens": 9, "output_tokens": 3}}, **kw)}

    init = {"event": "init", "init": {"model": "agy-model"}}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        events, usage = root / "events.jsonl", root / "log.usage.json"

        def play(rows, read_only=False, stray=""):
            events.write_text(stray + "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            usage.unlink(missing_ok=True)
            out, err = io.StringIO(), io.StringIO()
            code = "import sys; sys.stdout.write(open(sys.argv[1], encoding='utf-8').read())"
            with mock.patch.object(gemini.subprocess, "Popen", side_effect=lambda cmd, **kw: real_popen(
                    [sys.executable, "-c", code, str(events)], **kw)):
                rc = gemini.run_agy(["agy"], str(root), out, err, usage_path=usage, read_only=read_only)
            return rc, out.getvalue(), err.getvalue()

        rc, out, _ = play([init, step(1, "one "), step(1, "two"), step(2, "three"), result(response="ignored")])
        t.eq((rc, out), (0, "one two\nthree\n"), "the log holds only the answer text")
        t.eq(json.loads(usage.read_text(encoding="utf-8")),
             {"model": "agy-model", "usage": {"input_tokens": 9, "output_tokens": 3}}, "reported model and tokens are saved")
        t.eq(play([init, result(response="short")])[:2], (0, "short\n"), "an answer that was not streamed still reaches the log")
        rc, _, err = play([init, step(1, "x"), result(status="ERROR", error="quota")])
        t.ok(rc == 1 and "quota" in err, "an agy error is a failed run with its reason", "%s %s" % (rc, err))
        refused = [init, step(1, "x"), result(denied_actions=["run_command"])]
        t.eq(play(refused)[0], 1, "a refused action fails a run that must change files")
        t.eq(play(refused, read_only=True)[0], 0, "a read-only question that was answered passes")
        t.eq(play([init, result(denied_actions=["run_command"])], read_only=True)[0], 1,
             "a read-only question with a refusal and no answer fails")
        t.eq(play([init, result(response="short")], stray="update ready\n")[1], "update ready\nshort\n",
             "a stray agy line does not hide the answer")
        t.eq(play([init, result(denied_actions=["run_command"])], read_only=True, stray="update ready\n")[0], 1,
             "a stray agy line is not an answer")
        play([result(usage=None)])
        t.ok(not usage.exists(), "nothing reported leaves no usage file")


def _check_provider_off(t):
    from limitwatch.agents import managed_provider_enabled
    with tempfile.TemporaryDirectory() as tmp:
        disabled = Path(tmp) / "_out" / "ai_watch" / "provider_disabled"
        disabled.mkdir(parents=True)
        for provider in ("codex", "gemini"):
            (disabled / provider).touch()
            module = _load_mod("off_" + provider, "tools/" + provider + "_dispatch.py")
            with mock.patch("limitwatch.worktrees.main_worktree", return_value=Path(tmp)), \
                 mock.patch.object(module.subprocess, "Popen") as launch, \
                 mock.patch.object(sys, "argv", [provider + "_dispatch.py", "--cwd", tmp, "--log",
                                                str(Path(tmp) / "job.log"), "test"]):
                t.ok(not managed_provider_enabled(F.CODE, provider), provider + " marker read by direct wrapper")
                try:
                    module.main()
                    t.ok(False, provider + " OFF must refuse direct dispatch")
                except SystemExit as exc:
                    t.ok("disabled by the user" in str(exc) and not launch.called,
                         provider + " OFF refuses before starting CLI")


def run(t):
    _check_provider_off(t)
    _check_codex_dispatch(t)
    _check_heavy_slot(t)
    _check_gemini_dispatch(t)
    _check_gemini_stream(t)
    agents = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    for action in ("dispatch", "tier_dispatch"):
        argv = agents["agents"]["gemini"][action]["argv"]
        t.ok("--skip-permissions" in argv, f"Gemini managed {action} enables authorized bypass", repr(argv))
