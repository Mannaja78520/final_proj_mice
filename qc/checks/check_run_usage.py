"""Verify per-round token usage parsing (claude/codex/agy/unreported) and JSONL recording."""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "Per-round token usage parser and structured JSONL recorder"
SLOW = False

sys.path.insert(0, str(F.CODE / "tools"))
UTC = dt.timezone.utc


def run(t):
    from limitwatch.jobs import codex_rollout, parse_token_usage, record_run_usage

    with tempfile.TemporaryDirectory(prefix="qc_usage_") as d:
        tmp = Path(d)

        # 1. Claude stream-json result line
        claude_log = tmp / "claude.log"
        claude_log.write_text(
            json.dumps({"type": "assistant", "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 5}}}) + "\n"
            + json.dumps({"type": "result", "usage": {"input_tokens": 120, "cache_read_input_tokens": 300, "cache_creation_input_tokens": 50, "output_tokens": 45}}) + "\n",
            encoding="utf-8",
        )
        cu = parse_token_usage("claude", log_path=claude_log)
        t.eq(cu["status"], "reported", "claude stream-json reports tokens")
        t.eq(cu["source"], "claude_stream_json", "claude source")
        t.eq(cu["input_tokens"], 120, "claude input tokens")
        t.eq(cu["cached_input_tokens"], 350, "claude cached input tokens")
        t.eq(cu["cache_write_tokens"], 50, "claude text written to the cache has its own number")
        t.eq(cu["output_tokens"], 45, "claude output tokens")

        # a round that still runs or was cut off has no result line: the same number comes from its messages
        cut = tmp / "cut.log"
        part = {"input_tokens": 1, "cache_read_input_tokens": 30, "cache_creation_input_tokens": 7, "output_tokens": 2}
        cut.write_text("".join(json.dumps({"type": "assistant", "message": {"id": i, "usage": part}}) + "\n" for i in ("m1", "m1", "m2")), encoding="utf-8")
        t.eq(parse_token_usage("claude", log_path=cut).get("cache_write_tokens"), 14, "a cut off claude round tells what it wrote to the cache")

        # 2. Codex exec --json turn.completed
        codex_json_log = tmp / "codex_exec.log"
        codex_json_log.write_text(
            json.dumps({"type": "thread.started", "thread_id": "t1"}) + "\n"
            + json.dumps({"type": "turn.completed", "usage": {"input_tokens": 19075, "cached_input_tokens": 11264, "output_tokens": 5}}) + "\n",
            encoding="utf-8",
        )
        xu = parse_token_usage("codex", log_path=codex_json_log)
        t.eq(xu["status"], "reported", "codex --json reports tokens")
        t.eq(xu["source"], "codex_exec_json", "codex --json source")
        t.eq(xu["input_tokens"], 19075, "codex --json input tokens")
        t.eq(xu["cached_input_tokens"], 11264, "codex --json cached tokens")
        t.eq(xu["output_tokens"], 5, "codex --json output tokens")

        # 3. Codex rollout jsonl fallback
        rollout = tmp / "rollout.jsonl"
        rollout.write_text(
            json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 21123, "cached_input_tokens": 20992, "output_tokens": 100}}}}) + "\n",
            encoding="utf-8",
        )
        ru = parse_token_usage("codex", log_path=tmp / "plain_codex.log", rollout_path=rollout)
        t.eq(ru["status"], "reported", "codex rollout reports tokens")
        t.eq(ru["source"], "codex_rollout", "codex rollout source")
        t.eq(ru["input_tokens"], 21123, "codex rollout input tokens")
        t.eq(ru["cached_input_tokens"], 20992, "codex rollout cached tokens")
        t.eq(ru["output_tokens"], 100, "codex rollout output tokens")

        # 4. agy / gemini --output-format json
        agy_log = tmp / "agy.log"
        agy_log.write_text(
            json.dumps({"conversation_id": "c1", "status": "SUCCESS", "usage": {"input_tokens": 16733, "output_tokens": 13, "cache_read_tokens": 0, "total_tokens": 16746}}) + "\n",
            encoding="utf-8",
        )
        gu = parse_token_usage("gemini", log_path=agy_log)
        t.eq(gu["status"], "reported", "agy json reports tokens")
        t.eq(gu["source"], "agy_json", "agy json source")
        t.eq(gu["input_tokens"], 16733, "agy input tokens")
        t.eq(gu["cached_input_tokens"], 0, "agy cached tokens")
        t.eq(gu["output_tokens"], 13, "agy output tokens")

        # 4b. The model the CLI itself reported, next to the tokens (rule-clarity-1223)
        t.eq([r["actual_model"] for r in (cu, xu, ru, gu)], ["unreported"] * 4, "a CLI that names no model stays unreported")
        claude_log.write_text(
            json.dumps({"type": "assistant", "message": {"id": "m1", "model": "main-model", "usage": {"input_tokens": 1}}}) + "\n"
            + json.dumps({"type": "assistant", "parent_tool_use_id": "x", "message": {"id": "m2", "model": "helper-model", "usage": {}}}) + "\n"
            + json.dumps({"type": "assistant", "message": {"id": "m3", "model": "<synthetic>", "usage": {}}}) + "\n",
            encoding="utf-8")
        t.eq(parse_token_usage("claude", log_path=claude_log)["actual_model"], "main-model",
             "claude model is the main worker's, not a helper's")

        def turn(stamp, model, effort, total):
            return (json.dumps({"timestamp": stamp, "type": "turn_context", "payload": {"model": model, "effort": effort}}) + "\n"
                    + json.dumps({"timestamp": stamp, "type": "event_msg", "payload": {"type": "token_count", "info": {
                        "total_token_usage": {"input_tokens": total, "cached_input_tokens": total // 2, "output_tokens": total // 10}}}}) + "\n")

        sid = "01234567-89ab-cdef-0123-456789abcdef"
        day = tmp / "sessions" / "2026" / "12" / "14"
        day.mkdir(parents=True)
        session = day / ("rollout-2026-12-14T10-00-00-%s.jsonl" % sid)
        session.write_text(turn("2026-12-14T10:00:00Z", "old-model", "low", 1000)
                           + turn("2026-12-14T12:00:00Z", "new-model", "high", 1600), encoding="utf-8")
        plain_codex = tmp / "resumed.log"
        plain_codex.write_text("answer\n", encoding="utf-8")
        Path("%s.err" % plain_codex).write_text("session id: %s\n" % sid, encoding="utf-8")
        t.eq(codex_rollout(plain_codex, tmp / "sessions"), session, "codex session file found by the id in the log")
        t.eq(codex_rollout(tmp / "missing.log", tmp / "sessions"), None, "no session id means no session file")
        su = parse_token_usage("codex", log_path=plain_codex, rollout_path=session, since="2026-12-14T11:00:00+00:00")
        t.eq((su["input_tokens"], su["cached_input_tokens"], su["output_tokens"]), (600, 300, 60),
             "a resumed codex session counts only this round")
        t.eq((su["actual_model"], su["actual_effort"]), ("new-model", "high"), "codex reports the model and effort it ran")
        early = parse_token_usage("codex", log_path=plain_codex, rollout_path=session, since="2026-12-14T13:00:00+00:00")
        t.eq((early["actual_model"], early["input_tokens"]), ("unreported", "unreported"),
             "a resumed round that ended before its own turn does not borrow the last round's model")
        Path("%s.usage.json" % agy_log).write_text(
            json.dumps({"model": "agy-model", "usage": {"input_tokens": 7, "output_tokens": 2}}) + "\n", encoding="utf-8")
        au = parse_token_usage("gemini", log_path=agy_log)
        t.eq((au["actual_model"], au["input_tokens"], au["output_tokens"]), ("agy-model", 7, 2),
             "gemini model and tokens come from the dispatcher's usage file")

        # 5. Plain text CLI output with no token counts -> unreported (never guessed)
        plain_log = tmp / "plain.log"
        plain_log.write_text("ok\n", encoding="utf-8")
        uu = parse_token_usage("gemini", log_path=plain_log)
        t.eq(uu["status"], "unreported", "plain output marks unreported")
        t.eq(uu["input_tokens"], "unreported", "plain input tokens unreported")
        t.eq(uu["cached_input_tokens"], "unreported", "plain cached tokens unreported")
        t.eq(uu["output_tokens"], "unreported", "plain output tokens unreported")

        # 6. Structured JSONL record writer
        rec_file = tmp / "token_usage.jsonl"
        now = dt.datetime(2026, 12, 14, 15, 0, tzinfo=UTC)
        record_run_usage(rec_file, {"task": "demo-review", "agent": "codex", "tier": "normal", "rc": 0,
                                    "requested_model": "chosen-model", "requested_effort": "high",
                                    "started_at": "2026-12-14T14:59:48.500000+00:00"}, xu, now=now)
        record_run_usage(rec_file, {"task": "demo-plain", "agent": "gemini", "tier": "simple", "rc": 0}, uu, now=now)
        rows = [json.loads(line) for line in rec_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        t.eq(len(rows), 2, "two structured usage rows written")
        t.eq(rows[0]["usage"]["input_tokens"], 19075, "first row preserves reported tokens")
        t.eq(rows[1]["usage"]["status"], "unreported", "second row preserves unreported status")

        t.eq(rows[0]["requested_model"], "chosen-model", "requested model stored without guessing observed model")
        t.eq(rows[0]["requested_effort"], "high", "configured effort recorded exactly")
        t.eq(rows[0]["elapsed_seconds"], 11.5, "elapsed time measured from round start")
        t.eq(rows[1]["requested_model"], None, "legacy job does not guess a model")
        t.eq(rows[1]["requested_effort"], None, "legacy job does not guess effort")
        t.eq(rows[1]["elapsed_seconds"], None, "legacy job without timestamp does not guess time")
        future = record_run_usage(rec_file, {"started_at": "2026-12-14T16:00:00+00:00"}, uu, now=now)
        t.eq(future["elapsed_seconds"], None, "future start timestamp is not an elapsed duration")
