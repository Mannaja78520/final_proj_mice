"""Start a worker command in the background and tell whether it still runs.

Every job writes stdout+stderr to its own log under _out/ai_watch/logs, named
<provider>-<job id>.log, which is also what the text_log source watches. The
child is detached from the watcher, so a watcher restart never kills a worker.
"""
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

from .pinger import _resolve_exe
from drive_root_guard import managed_env

NO_WINDOW = 0x08000000 | 0x00000200 if os.name == "nt" else 0  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP


class Launcher:
    def __init__(self, logs_dir):
        self.logs = logs_dir
        self.procs = {}  # job id -> Popen, while this watcher process lives

    def log_path(self, job):
        return str(self.logs / ("%s-%s.log" % (job["provider"], job["id"])))

    def start(self, job):
        self.logs.mkdir(parents=True, exist_ok=True)
        argv = list(job["argv"])
        exe = _resolve_exe(argv[0])
        if not exe:
            raise FileNotFoundError("%s is not on PATH" % argv[0])
        argv[0] = exe
        job["log"] = self.log_path(job)
        log = open(job["log"], "ab")
        stdin = job.get("stdin")
        p = subprocess.Popen(argv, cwd=job.get("cwd") or None, stdout=log,
                             stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                             creationflags=NO_WINDOW, env=managed_env(job.get("cwd")))
        if stdin:
            p.stdin.write(stdin.encode("utf-8"))
            p.stdin.close()
        log.close()
        self.procs[job["id"]] = p
        job["pid"] = p.pid
        return p.pid

    def running(self, job):
        """True / False, plus the exit code when this process started it."""
        p = self.procs.get(job["id"])
        if p is not None:
            rc = p.poll()
            return rc is None, rc
        return pid_alive(job.get("pid")), None


def pid_alive(pid):
    if not pid:
        return False
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except ImportError:
        if os.name != "nt":
            try:
                os.kill(int(pid), 0)
                return True
            except ProcessLookupError:
                return False
            except PermissionError:
                return True
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % int(pid), "/NH"],
                             capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return str(pid) in out


def session_running(session):
    """A worker already resumed this session (someone else did it by hand)."""
    if not session:
        return False
    try:
        import psutil
    except ImportError:
        return False
    for p in psutil.process_iter(["cmdline"]):
        try:
            if session in " ".join(p.info["cmdline"] or []):
                return True
        except Exception:
            continue
    return False


def _read_text(path):
    if not path:
        return ""
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _usage_row(provider, source, inp, cached, out):
    return {
        "provider": provider,
        "status": "reported",
        "source": source,
        "input_tokens": int(inp),
        "cached_input_tokens": int(cached),
        "output_tokens": int(out),
    }


def _unreported_usage(provider):
    return {
        "provider": provider,
        "status": "unreported",
        "source": "unreported",
        "input_tokens": "unreported",
        "cached_input_tokens": "unreported",
        "output_tokens": "unreported",
    }


def _json_rows(raw):
    """Every line that is one JSON object; other CLI output is skipped."""
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def _parse_claude_usage(provider, raw):
    seen = {}
    for row in _json_rows(raw):
        if row.get("type") == "result" and isinstance(row.get("usage"), dict):
            u = row["usage"]
            cached = int(u.get("cache_read_input_tokens", 0) or 0) + int(u.get("cache_creation_input_tokens", 0) or 0)
            return dict(_usage_row(provider, "claude_stream_json",
                                   u.get("input_tokens", 0) or 0, cached, u.get("output_tokens", 0) or 0),
                        cache_write_tokens=int(u.get("cache_creation_input_tokens", 0) or 0))
        msg = row.get("message") if row.get("type") == "assistant" else None
        if isinstance(msg, dict) and msg.get("id") and isinstance(msg.get("usage"), dict):
            seen[msg["id"]] = msg["usage"]
    if seen:
        inp = sum(int(u.get("input_tokens", 0) or 0) for u in seen.values())
        cached = sum(int(u.get("cache_read_input_tokens", 0) or 0) + int(u.get("cache_creation_input_tokens", 0) or 0)
                     for u in seen.values())
        out = sum(int(u.get("output_tokens", 0) or 0) for u in seen.values())
        # cached = read + written; the written part is text the AI sees for the first time (token_budget.split)
        return dict(_usage_row(provider, "claude_stream_json", inp, cached, out),
                    cache_write_tokens=sum(int(u.get("cache_creation_input_tokens", 0) or 0) for u in seen.values()))
    return None


def _read_from(path, offset=0):
    if not path:
        return ""
    try:
        p = Path(path)
        if not p.is_file():
            return ""
        start = max(0, int(offset or 0))
        with p.open("rb") as fh:
            if start:
                size = p.stat().st_size
                fh.seek(min(start, size))
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def codex_rollout(log_path, sessions=None, log_offset=0, err_offset=0, since=None):
    """The Codex session file of this run, by the last `session id:` printed in this attempt; None when unknown."""
    if not log_path:
        return None
    chunk = _read_from(log_path, log_offset) + "\n" + _read_from("%s.err" % log_path, err_offset)
    ids = re.findall(r"(?m)^(?:session id:|visible:)\s*([0-9a-fA-F-]{36})\s*$", chunk)
    if not ids:
        return None
    root = Path(sessions) if sessions else Path.home() / ".codex" / "sessions"
    cand = next(iter(root.glob("**/rollout-*%s.jsonl" % ids[-1])), None)
    if cand and since and (log_offset == 0 and err_offset == 0):
        # Guard an appended log whose caller had no byte offsets: reject a session ended before `since`.
        start = _stamp(since)
        try:
            if start and cand.stat().st_mtime < start.timestamp() - 5.0:
                return None
        except OSError:
            return None
    return cand


def _stamp(value):
    try:
        got = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return got if got.tzinfo else None


def _parse_codex_usage(provider, raw, rollout_path=None, since=None):
    inp = cached = out = 0
    found = False
    for row in _json_rows(raw):
        if row.get("type") == "turn.completed" and isinstance(row.get("usage"), dict):
            u = row["usage"]
            inp += int(u.get("input_tokens", 0) or 0)
            cached += int(u.get("cached_input_tokens", 0) or 0)
            out += int(u.get("output_tokens", 0) or 0)
            found = True
    if found:
        return _usage_row(provider, "codex_exec_json", inp, cached, out)
    # The totals in a session file cover the whole session: a resumed one starts from the total before this round.
    before, last, start = {}, None, _stamp(since)
    for row in _json_rows(_read_text(rollout_path)):
        payload = row.get("payload") or {}
        if row.get("type") == "event_msg" and payload.get("type") == "token_count":
            total = (payload.get("info") or {}).get("total_token_usage")
            if isinstance(total, dict):
                at = _stamp(row.get("timestamp"))
                if start and at and at < start:
                    before = total
                else:
                    last = total
    if last:
        return _usage_row(provider, "codex_rollout", *(
            max(0, int(last.get(k, 0) or 0) - int(before.get(k, 0) or 0))
            for k in ("input_tokens", "cached_input_tokens", "output_tokens")))
    return None


def _parse_agy_usage(provider, raw):
    for candidate in ([raw.strip()] + raw.splitlines()):
        s = candidate.strip()
        if not s.startswith("{"):
            continue
        try:
            row = json.loads(s)
        except ValueError:
            continue
        u = row.get("usage") if isinstance(row, dict) else None
        if isinstance(u, dict) and ("input_tokens" in u or "output_tokens" in u):
            cached = u.get("cache_read_tokens", u.get("cached_input_tokens", 0)) or 0
            return _usage_row(provider, "agy_json",
                              u.get("input_tokens", 0) or 0, cached, u.get("output_tokens", 0) or 0)
    return None


def _actual_model(provider, raw, rollout_path=None, since=None):
    """(model, effort) the CLI itself reported for the main worker; None for what it did not say."""
    model = effort = None
    if provider == "claude":
        for row in _json_rows(raw):
            msg = row.get("message") if row.get("type") == "assistant" and not row.get("parent_tool_use_id") else None
            if isinstance(msg, dict) and msg.get("model") and msg["model"] != "<synthetic>":
                model = msg["model"]
    elif provider in ("codex", "gpt"):
        start = _stamp(since)
        for row in _json_rows(_read_text(rollout_path)):
            at = _stamp(row.get("timestamp"))
            if row.get("type") == "turn_context" and not (start and at and at < start):   # an earlier round's turn
                payload = row.get("payload") or {}
                model, effort = payload.get("model"), payload.get("effort")
    elif provider in ("gemini", "agy", "claude_agy"):
        for row in _json_rows(raw):
            if "usage" in row and row.get("model"):
                model = row["model"]
    return model, effort


def parse_token_usage(provider, log_path=None, rollout_path=None, text=None, since=None, log_offset=0, err_offset=0):
    """Extract the round's token counts, model and effort from CLI output when reported; never guess."""
    raw = text if text is not None else _read_from(log_path, log_offset)
    p = (provider or "").strip().lower()
    parsed = None
    if p in ("claude",):
        parsed = _parse_claude_usage(provider, raw)
    elif p in ("codex", "gpt"):
        rollout_path = rollout_path or codex_rollout(log_path, log_offset=log_offset, err_offset=err_offset, since=since)
        parsed = _parse_codex_usage(provider, raw, rollout_path=rollout_path, since=since)
    elif p in ("gemini", "agy", "claude_agy"):
        if log_path and text is None:
            from .activity import sidecar_matches_attempt
            sidecar = Path("%s.usage.json" % log_path)
            sidecar_raw = _read_text(sidecar) if sidecar.is_file() else ""
            if sidecar_raw:
                try:
                    sidecar_obj = json.loads(sidecar_raw)
                except ValueError:
                    sidecar_obj = None
                if sidecar_matches_attempt(sidecar, sidecar_obj, since):
                    raw = sidecar_raw
                else:
                    raw = ""
        parsed = _parse_agy_usage(provider, raw)
    row = parsed or _unreported_usage(provider)
    model, effort = _actual_model(p, raw, rollout_path, since)
    row.update(actual_model=model or "unreported", actual_effort=effort or "unreported")
    return row


def record_run_usage(record_path, job, usage, now=None):
    """Append one structured per-round token usage record as JSONL."""
    ended = now or dt.datetime.now(dt.timezone.utc)
    elapsed = None
    try:
        started = dt.datetime.fromisoformat(job["started_at"])
        if started.tzinfo is not None and ended.tzinfo is not None:
            seconds = (ended - started).total_seconds()
            if seconds >= 0:
                elapsed = seconds
    except (KeyError, TypeError, ValueError, OverflowError):
        pass
    ts = ended.isoformat()
    entry = {
        "ts": ts,
        "task": job.get("task", ""),
        "agent": job.get("agent", ""),
        "tier": job.get("tier", ""),
        "requested_model": job.get("requested_model") or None,
        "requested_effort": job.get("requested_effort") or None,
        "elapsed_seconds": elapsed,
        "rc": job.get("rc"),
        "usage": usage,
    }
    p = Path(record_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
