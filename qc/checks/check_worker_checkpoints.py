"""Replay worker stops and resumes against a disposable Git origin."""

import datetime as dt
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from check_ai_completion import NOW, World, _git
from handoff_lease import fields, set_field

AREA = "tools"
TITLE = "Worker checkpoints retain owned work and carry safe evidence into the next attempt"
SLOW = False


def _reads(job, count, unique):
    from limitwatch.activity import ActivityTracker

    tracker = ActivityTracker(fmt="agy_stream", started_at=job["started_at"])
    for index in range(count):
        tracker.feed_obj({"event": "step_update", "step_update": {
            "step_type": "tool", "step_index": index, "state": "DONE", "tool_name": "read_file",
            "tool_info": {"parameters": {"Path": "synthetic/private-%d.py" % (index % unique)}},
        }})
    return tracker.to_public_dict()


def _provider_replay(t, folder):
    from limitwatch.activity import ActivityTracker, classify_command, in_test_grace, judge_read_loop, observe_job
    from limitwatch.jobs import parse_token_usage

    marker = "sensitive-synthetic-marker"
    claude = ActivityTracker("claude_stream", NOW)
    claude.feed_obj({"type": "assistant", "message": {"id": "assistant-1", "content": [
        {"type": "thinking", "thinking": marker},
        {"type": "tool_use", "id": "one", "name": "Read", "input": {"file_path": marker}},
        {"type": "tool_use", "id": "two", "name": "Read", "input": {"file_path": marker}},
        {"type": "tool_use", "id": "qc", "name": "Bash", "input": {"command": "python qc/run_qc.py"}},
    ]}}, ts=NOW)
    claude.feed_obj({"type": "tool_progress", "tool_use_id": "qc"}, ts=NOW + dt.timedelta(minutes=15))
    active = claude.to_public_dict()
    t.ok(active["active_kind"] == "test" and active["counts"]["repeat_reads"] == 1
         and marker not in json.dumps(active), "Claude tools expose counts without reasoning or read paths")
    t.ok(in_test_grace(active, NOW + dt.timedelta(minutes=19), 20)
         and not in_test_grace(active, NOW + dt.timedelta(minutes=21), 20), "tool progress cannot extend test grace")
    t.ok(judge_read_loop({}, active, {"max_reads_without_progress": 2}),
         "read-loop detection still applies during a correlated test")
    claude.feed_obj({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "qc"}]}}, ts=NOW)
    t.ok(claude.to_public_dict()["active_kind"] != "test", "Claude result ends the matching test")

    codex = ActivityTracker("codex_rollout", NOW)
    codex.feed_obj({"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "a",
                   "input": 'text(await tools.exec_command({cmd:"python tools/wait_for.py -- python qc/run_qc.py"}))'}}, ts=NOW)
    t.ok(codex.to_public_dict()["active_kind"] == "test", "Codex identifies the QC command inside exec")
    for call_id, kind, command in (("b", "function_call", "wait"), ("a", "custom_tool_call_output", "")):
        codex.feed_obj({"type": "response_item", "payload": {"type": kind, "name": command, "call_id": call_id}}, ts=NOW)
    item = {"type": "CommandExecution", "id": "item-a", "command": "Get-Content " + marker, "exit_code": 0}
    for _ in range(2):
        codex.feed_obj({"type": "event_msg", "payload": {"type": "item_completed", "item": item}}, ts=NOW)
    public = codex.to_public_dict()
    t.ok(public["active_kind"] != "test" and public["counts"]["reads"] == 1 and marker not in json.dumps(public),
         "unrelated waits earn no grace and repeated completion events count once")

    codex = ActivityTracker("codex_rollout", NOW)

    def codex_event(minute, kind, cid, **payload):
        codex.feed_obj({"type": "response_item", "payload": {"type": kind, "call_id": cid, **payload}},
                       ts=NOW + dt.timedelta(minutes=minute))

    codex_event(0, "custom_tool_call", "qc", name="exec",
                input='text(await tools.exec_command({cmd:"python qc/run_qc.py"}))')
    codex_event(1, "custom_tool_call_output", "qc", output="Script running with cell ID 8")
    codex_event(5, "function_call", "unrelated", name="wait", arguments='{"cell_id":"9"}')
    codex_event(6, "function_call_output", "unrelated", output="Script completed")
    t.ok(in_test_grace(codex.to_public_dict(), NOW + dt.timedelta(minutes=19), 20),
         "a yielded QC cell remains active through an unrelated wait")
    codex_event(19, "function_call", "qc-cell-1", name="wait", arguments='{"cell_id":"8"}')
    codex_event(21, "function_call_output", "qc-cell-1", output="Script running with cell ID 8")
    codex_event(22, "function_call", "qc-cell-2", name="wait", arguments='{"cell_id":"8"}')
    codex_event(23, "function_call_output", "qc-cell-2", output=[
        {"type": "text", "text": "Script completed\nOutput:"},
        {"type": "text", "text": json.dumps({"chunk_id": "c3", "session_id": 42, "output": marker})},
    ])
    active = codex.to_public_dict()
    t.ok(active["active_kind"] == "test" and not in_test_grace(active, NOW + dt.timedelta(minutes=23), 20)
         and marker not in json.dumps(active), "repeated cell yields and the shell session keep the original test deadline")
    codex_event(24, "custom_tool_call", "qc-shell", name="exec",
                input='text(await tools.write_stdin({session_id:42,chars:"",yield_time_ms:60000}))')
    codex_event(25, "custom_tool_call_output", "qc-shell", output=[
        {"type": "text", "text": "Script completed\nOutput:"},
        {"type": "text", "text": json.dumps({"chunk_id": "c4", "exit_code": 0, "output": marker})},
    ])
    t.ok(codex.to_public_dict()["active_kind"] != "test", "final shell result closes the correlated QC call")
    t.ok(classify_command("Get-Content qc/run_qc.py")[0] == "read"
         and classify_command("python tools/wait_for.py --pr 42")[0] == "command",
         "reading test code and waiting for a PR are not test runs")

    log = Path(folder) / "launch.log"
    log.write_text("")
    job = {"task": "startup", "agent": "gemini", "started_at": NOW.isoformat(), "log": str(log)}
    stale = (NOW - dt.timedelta(microseconds=1)).isoformat()
    Path(str(log) + ".activity.json").write_text(json.dumps({"started_at": stale, "counts": {"reads": 65}}))
    Path(str(log) + ".usage.json").write_text(json.dumps({"started_at": stale, "usage": {"input_tokens": 123}}))
    t.ok(observe_job(job, now=NOW)["counts"]["reads"] == 0
         and parse_token_usage("gemini", log_path=log, since=NOW)["status"] == "unreported",
         "an older Gemini attempt cannot supply the new attempt's activity or usage")

    import handoff_brief as HB

    filler = "- " + ("x" * 260)
    chrono = "\n".join(["- 2026-12-28 17:00: old sweep", filler, "- 2026-12-28 18:54: newest appended sk-1234567890abcdef"])
    rev_chrono = "\n".join(["- 2026-12-28 18:54: newest prepended", filler, "- 2026-12-28 17:00: old sweep"])
    c_clip = HB._clip_section("Facts found", chrono, budget=180)
    r_clip = HB._clip_section("Facts found", rev_chrono, budget=180)
    t.ok("newest appended" in c_clip and "sk-1234567890abcdef" not in c_clip
         and "newest prepended" in r_clip and "old sweep" not in r_clip,
         "Facts found brief clipping retains newest dated evidence in both orders and redacts secrets")
    address = "worker" + "@example.org"
    key_header = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
    clipped = HB._clip_section("Facts found", "- Contact " + address + "\n- Key " + key_header)
    t.ok(address not in clipped and key_header not in clipped and clipped.count("[REDACTED]") == 2,
         "resume brief redacts the shared email and private-key patterns")


def _review_replay(t, tmp):
    import handoff_lease as L
    from limitwatch.watcher import Watcher

    w = World(tmp, "review-replay")
    c = w.d.completion
    watcher = Watcher({"providers": {}}, w.repo / ".local/out", str(w.repo), dispatcher=w.d)
    with patch.object(w.d, "discover_tasks", return_value=[]):
        before = watcher.has_active_work(NOW)
        c.request({"task": "demo", "agent": "gemini", "cwd": str(w.repo)})
        t.ok(not before and watcher.has_active_work(NOW),
             "a send request keeps the watcher on even without a lease or a running job")
    (c.inbox() / "requests" / "demo.json").unlink()

    w.task.write_bytes(w.task.read_bytes() + b"\n## File status\n"
                       b"| File | Change | State | Verification | Commit |\n"
                       b"| --- | --- | --- | --- | --- |\n"
                       b"| half.py | Owned edit | pending | not run | uncommitted |\n")
    _git(w.repo, "commit", "-qam", "declare file ownership")
    _git(w.repo, "push", "-q")
    first = w.start("mute", "gemini")
    try:
        job = w.jobs["demo"]
        job["one_shot"] = ["gemini", 600000, 40]
        c.stall_minutes = 10
        activity = {"active_kind": "test", "test_started_at": NOW.isoformat(),
                    "last_event_at": NOW.isoformat(), "counts": {}}
        late = NOW + dt.timedelta(minutes=11)
        with patch("limitwatch.completion.observe_job", return_value=activity), patch.object(c, "_stop", return_value=False) as stop:
            c._check_running("demo", job, first, late, {})
            t.ok(not stop.called, "one-shot quiet tests survive the normal stall deadline during test grace")

        # Simulate the live state reloaded from the older watcher. Its task lease
        # still needs to end even though its source-file ownership is unverified.
        job.pop("conversation")
        job.pop("pre_dirty")
        (w.repo / "half.py").write_text("pending = True\n")
        _git(w.repo, "add", "half.py")
        stale = dict(job, at=(NOW - dt.timedelta(seconds=1)).isoformat())
        close = Mock()
        c.checkpoint(stale, late, "IDLE_END", update_task=close)
        t.ok(not close.called, "a legacy stop cannot update a newer lease from the same provider")

        # Prime the signature with the edit so the reads are all after the last
        # work, just as on an actual watcher's subsequent tick.
        job["work"] = c.work_signature(job)
        activity["counts"] = {"reads": 65, "repeat_reads": 19}
        with patch("limitwatch.completion.observe_job", return_value=activity):
            fired = c._check_running("demo", job, first, late, {})
        published = _git(w.repo, "show", "origin/claude/demo:handoff/tasks/demo.md")
        t.ok(fired and fired[0][0] == "idle_end" and "read-only loop" in published,
             "one-shot read loops stop and publish their reason even during test grace")
        ended = fields(published)
        t.ok(not ended.get("Owner") and not ended.get("Queue") and ended.get("Waiting-for") == "idle run"
             and _git(w.repo, "diff", "--cached", "--name-only").strip() == "half.py"
             and "half.py" not in _git(w.repo, "ls-tree", "--name-only", "origin/claude/demo"),
             "legacy task-state update reaches origin with its staged source kept local")

        # Stop before the Gemini wrapper can truncate these previous-attempt logs.
        log = Path(job["log"])
        err = log.with_suffix(log.suffix + ".err")
        log.write_text("previous attempt stdout")
        err.write_text("previous attempt stderr")
        task = L.Task("demo", w.task.read_text())
        _, attempt = w.d.prepare_launch(task, w.repo, str(log), "gemini", task.branch, late)
        retry = dict(job, **attempt)
        c.start_record(retry, late)
        _, output, _ = c._how_it_ended(retry, 1)
        t.ok(retry["check_size"] == 0 and not output.strip(),
             "Gemini stopped before wrapper startup has no log growth or error from the prior attempt")
    finally:
        w.stop_all()


def run(t):
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        _provider_replay(t, tmp)
        _review_replay(t, tmp)
        w = World(tmp, "checkpoint")
        w.d.now = lambda: NOW
        w.task.write_text(w.task.read_text() + "\n## File status\n"
                          "| File | Change | State | Verification | Commit |\n"
                          "| --- | --- | --- | --- | --- |\n"
                          "| half.py | Implement fix | pending | not run | uncommitted |\n"
                          "| other.py | Investigate overlap | pending | not run | uncommitted |\n"
                          "\n## Facts found\nThe previous sweep already traced the launch boundary.\n")
        _git(w.repo, "commit", "-qam", "describe owned work")
        _git(w.repo, "push", "-q")
        (w.repo / "other.py").write_text("other = 1\n")
        _git(w.repo, "add", "other.py")
        first = w.start("mute", "gemini")
        try:
            job = w.jobs["demo"]
            w.mode.write_text("mute")
            old_cwd = job["cwd"]
            (w.repo / "half.py").write_text("fix = 1\n")
            w.d.check_auto_jobs(NOW + dt.timedelta(minutes=1))
            # Synthetic replay with the incident's 65 reads and 46 unique paths.
            activity = _reads(job, 65, 46)
            Path(job["log"] + ".activity.json").write_text(json.dumps(activity))
            fired = w.d.check_auto_jobs(NOW + dt.timedelta(minutes=2))
            record = w.d.completion.checkpoints.load("demo") or {}
            brief_path = Path(old_cwd) / ".local/ai_watch/briefs/demo.md"
            brief = brief_path.read_text(encoding="utf-8")
            t.ok(first.poll() is not None and fired and record.get("stop_reason") == "READ_LOOP",
                 "FaceReg replay stops a read-heavy worker before the silence deadline", repr(fired))
            t.ok(record.get("checkpoint_state") == "pushed" and "fix = 1" in
                 _git(w.repo, "show", "origin/claude/demo:half.py"), "owned edits reach origin before retry")
            t.ok("other.py" in _git(w.repo, "diff", "--cached", "--name-only") and "other.py" not in
                 _git(w.repo, "ls-tree", "--name-only", "origin/claude/demo"), "pre-launch staged edits stay local")
            t.ok("65" in brief and "19" in brief and "previous sweep already traced" in brief
                 and "synthetic/private-" not in brief and "synthetic/private-" not in json.dumps(record),
                 "retry receives retained findings and counts only")
            t.ok(w.jobs.get("demo", {}).get("conversation") != job["conversation"],
                 "retry is tracked as a fresh attempt")
        finally:
            w.stop_all()

        original_task = w.task.read_bytes()
        published_head = _git(w.repo, "rev-parse", "origin/claude/demo")
        try:
            w.task.write_text(set_field(original_task.decode("utf-8"), "Conversation", "newer-attempt"),
                              encoding="utf-8")
            (w.repo / "half.py").write_text("fix = 2\n")
            t.ok(w.d.completion.save_wip(job) is None
                 and _git(w.repo, "rev-parse", "origin/claude/demo") == published_head
                 and "fix = 2" in (w.repo / "half.py").read_text(),
                 "an old worker cannot publish after the conversation changes")
        finally:
            w.task.write_bytes(original_task)

        w = World(tmp, "silent-checkpoint")
        w.d.now = lambda: NOW
        first = w.start("mute", "gemini")
        try:
            w.d.check_auto_jobs(NOW + dt.timedelta(minutes=9))
            record = w.d.completion.checkpoints.load("demo") or {}
            t.ok(first.poll() is not None and record.get("stop_reason") == "STALL" and record.get("pushed_sha"),
                 "silent startup saves its origin checkpoint before retry")
        finally:
            w.stop_all()

        w = World(tmp, "rejected-checkpoint")
        w.d.now = lambda: NOW
        w.start("mute", "gemini")
        try:
            job = w.jobs["demo"]
            published_head = _git(w.repo, "rev-parse", "origin/claude/demo").strip()
            w.task.write_bytes(w.task.read_bytes() + b"\nUnpublished worker findings.\n")
            git = w.d._default_git

            def reject_push(cmd, *args, **kwargs):
                if cmd == "push":
                    return 1, "", "remote rejected push"
                return git(cmd, *args, **kwargs)

            with patch.object(w.d, "_default_git", side_effect=reject_push):
                w.d.completion.checkpoint(job, NOW, "EXIT")
            record = w.d.completion.checkpoints.load("demo") or {}
            t.ok(record.get("checkpoint_state") == "local_only"
                 and str(record.get("pushed_sha", "")).startswith(published_head[:12])
                 and _git(w.repo, "rev-parse", "HEAD").strip() != published_head
                 and _git(w.repo, "rev-parse", "origin/claude/demo").strip() == published_head,
                 "a rejected push preserves the local commit and keeps the last published SHA")
        finally:
            w.stop_all()
