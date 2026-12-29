"""Safe observable worker activity, progress/read-loop/test classification, and compact checkpoints.

Why (user 2026-12-28): FaceReg retries spent 804k new + 8.77M cached tokens across 222 reads with
invisible tool activity and repeated file sweeps. This module observes Gemini (`agy`), Claude, and
Codex event streams, exposes ONLY allowlisted telemetry (phase enums, timestamps, elapsed seconds,
integer counts; never prompts, reasoning, raw tool arguments, paths, hashes, or secrets), separates
live activity from real `work_signature` progress and quiet test grace, and writes validated
post-claim worktree checkpoint briefs so retries start from prior evidence and change action.
"""
import datetime as dt
import hashlib
import math
import json
import os
import re
import subprocess
from pathlib import Path

from memory import SECRET as MEMORY_SECRET

UTC = dt.timezone.utc
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PHASES = ("starting", "thinking", "read", "search", "edit", "test", "command", "wait", "responding", "done", "error")
ACTIVE_KINDS = ("", "read", "search", "edit", "test", "command", "wait")
FORMATS = ("unknown", "agy_stream", "claude_stream", "codex_rollout", "codex_json")
COUNT_KEYS = ("turns", "reads", "unique_files", "repeat_reads", "searches", "edits", "commands", "tests", "errors")

DEFAULT_JUDGE = {
    "max_reads_without_progress": 55,
    "max_repeat_reads": 12,
    "min_loop_reads": 20,
    "test_grace_minutes": 45.0,
}

SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,}|github_pat_[A-Za-z0-9_]{12,}|"
    r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|"
    r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|"
    r"(?i:" r"\b(?:api[_-]?key|secret|password|passwd|token|authorization|bearer|cookie)\b\s*[:=]\s*\S+)|"
    r"(?i:" r"\bbearer\s+[A-Za-z0-9._~+/=-]{8,})|"
    r"https?://[^\s/@]+:[^\s/@]+@[^\s]+)"
)
USER_PATH_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]+Users[/\\]+[^\s\"'`|<>]+|/(?:Users|home)/[^\s\"'`|<>]+|\\\\[^\s\"'`|<>]+)",
    re.I,
)

_CMD_TOKEN_RE = re.compile(r'''"([^"]*)"|'([^']*)'|([^\s"';|&]+)''')
_PYTHON_TESTS = {"run_qc.py", "sabotage.py", "full_test.py", "deploy_qc.py", "pytest", "unittest", "pyinstaller"}
_SHELL_TESTS = {("pio", "run"), ("platformio", "run"), ("npm", "test"), ("cargo", "test"), ("go", "test")}
_JS_COMMAND_RE = re.compile(r'\btools\.exec_command\s*\(\s*\{\s*cmd\s*:\s*("(?:\\.|[^"\\])*")')
_JS_STDIN_RE = re.compile(r"\btools\.write_stdin\s*\(\s*\{\s*session_id\s*:\s*(\d+)")
_CODEX_CELL_RE = re.compile(r"^Script running with cell ID ([\w-]+)")
_CODEX_SHELL_RE = re.compile(r"(?:^|\n)Process running with session ID (\d+)")
_EDIT_CMD_RE = re.compile(r"\b(?:apply_patch|Set-Content|Add-Content|Out-File)\b", re.I)
_SEARCH_CMD_RE = re.compile(
    r"\b(?:rg|grep|Select-String|Get-ChildItem|findstr|systems\.py\s+(?:find|which)|"
    r"git\s+(?:status|log|diff|branch|rev-parse|rev-list))\b",
    re.I,
)
_READ_CMD_RE = re.compile(
    r'''^\s*(?:(?:Get-Content|gc|cat|type|head|tail)\s+(?:-(?:Literal)?Path\s+)?|'''
    r'''git\s+show\s+[^\s:]+:)("[^"]+"|'[^']+'|[^\s;|>&]+)''',
    re.I,
)


def parse_ts(value):
    if isinstance(value, dt.datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    if not value:
        return None
    try:
        got = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return got.astimezone(UTC) if got.tzinfo else got.replace(tzinfo=UTC)


def iso_utc(value):
    ts = parse_ts(value)
    return ts.isoformat() if ts else None


def redact_text(text, max_len=240):
    """Strip credentials, tokens, contact addresses, and personal OS paths from diagnostic text."""
    s = " ".join(str(text or "").split())
    if not s:
        return ""
    s = SECRET_RE.sub("[REDACTED]", s)
    s = MEMORY_SECRET.sub("[REDACTED]", s)
    s = USER_PATH_RE.sub("[USER_PATH]", s)
    return s[:max_len]


def empty_counts():
    return {k: 0 for k in COUNT_KEYS}


def sanitize_telemetry(raw, now=None):
    """Allowlist telemetry to fixed phase/kind enums, ISO timestamps, elapsed seconds, and integer counts."""
    data = raw if isinstance(raw, dict) else {}
    fmt = str(data.get("format") or "unknown")
    phase = str(data.get("phase") or "starting")
    active_kind = str(data.get("active_kind") or "")
    started = parse_ts(data.get("started_at"))
    last_ev = parse_ts(data.get("last_event_at"))
    ref_now = parse_ts(now) or last_ev or started
    elapsed = data.get("elapsed_seconds")
    if started and ref_now and ref_now >= started:
        elapsed = (ref_now - started).total_seconds()
    try:
        elapsed_val = round(max(0.0, float(elapsed or 0.0)), 3)
        if not math.isfinite(elapsed_val):
            elapsed_val = 0.0
    except (TypeError, ValueError, OverflowError):
        elapsed_val = 0.0
    src_counts = data.get("counts") if isinstance(data.get("counts"), dict) else {}
    counts = {}
    for key in COUNT_KEYS:
        try:
            counts[key] = max(0, int(src_counts.get(key) or 0))
        except (TypeError, ValueError, OverflowError):
            counts[key] = 0
    return {
        "format": fmt if fmt in FORMATS else "unknown",
        "started_at": started.isoformat() if started else None,
        "last_event_at": last_ev.isoformat() if last_ev else None,
        "phase": phase if phase in PHASES else "starting",
        "active_kind": active_kind if active_kind in ACTIVE_KINDS else "",
        "active_since": iso_utc(data.get("active_since")) if active_kind in ACTIVE_KINDS and active_kind else None,
        "test_started_at": iso_utc(data.get("test_started_at")) if active_kind == "test" else None,
        "elapsed_seconds": elapsed_val,
        "counts": counts,
    }


def write_atomic_json(path, payload):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp.%d" % os.getpid())
    tmp.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _norm_target(target):
    s = str(target or "").strip().strip("\"'`")
    if not s:
        return ""
    return s.replace("\\", "/").lower()


def classify_command(cmd_text):
    """Classify a shell command in memory only; never persist `cmd_text` or extracted target."""
    if isinstance(cmd_text, list):
        argv = [str(arg) for arg in cmd_text]
        executable = argv[0].lower().replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".exe") if argv else ""
        if executable in ("powershell", "pwsh", "cmd") and len(argv) >= 3:
            return classify_command(argv[-1])
        return classify_command(" ".join(argv))
    s = str(cmd_text or "").strip()
    if not s:
        return "command", ""
    if isinstance(cmd_text, dict):
        s = str(cmd_text.get("cmd") or cmd_text.get("command") or cmd_text.get("CommandLine") or "")
    elif s.startswith("{"):
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                s = str(obj.get("cmd") or obj.get("command") or obj.get("CommandLine") or s)
        except ValueError:
            pass
    tokens = [next(part for part in match.groups() if part is not None) for match in _CMD_TOKEN_RE.finditer(s)]
    if _is_test_invocation(tokens):
        return "test", ""
    if _EDIT_CMD_RE.search(s):
        return "edit", ""
    m = _READ_CMD_RE.search(s)
    if m:
        return "read", m.group(1)
    if _SEARCH_CMD_RE.match(s):
        return "search", ""
    return "command", ""


def _is_test_invocation(tokens):
    words = [word.replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe") for word in tokens]
    if not words:
        return False
    command, *args = words
    if command in ("python", "python3", "py"):
        if not args:
            return False
        module = next((i for i, word in enumerate(args) if not word.startswith("-")), len(args))
        if module == len(args):
            return False
        if args[module] == "wait_for.py" and "--" in args:
            return _is_test_invocation(tokens[2 + args.index("--"):])
        return args[module] in _PYTHON_TESTS
    if command in ("pwsh", "powershell"):
        for flag in ("-command", "-c"):
            if flag in args:
                return classify_command(" ".join(tokens[2 + args.index(flag):]))[0] == "test"
    return command in ("pytest", "pyinstaller") or tuple(words[:2]) in _SHELL_TESTS


def _overlap_repeat(intervals, start, end):
    """True when (start, end) repeats >=50% of already-read lines of the same file."""
    if not intervals:
        return False
    if start is None and end is None:
        return True
    s = max(1, int(start or 1))
    e = max(s, int(end if end is not None else s + 800))
    span = max(1, e - s + 1)
    covered = 0
    next_line = s
    for a, b in sorted(intervals):
        lo, hi = max(next_line, a), min(e, b)
        if hi >= lo:
            covered += hi - lo + 1
            next_line = hi + 1
    return covered * 2 >= span


class ActivityTracker:
    """In-memory classifier for Gemini (`agy`), Claude, and Codex CLI event streams."""

    def __init__(self, fmt="unknown", started_at=None, clock=None):
        self.clock = clock or (lambda: dt.datetime.now(UTC))
        self.fmt = fmt if fmt in FORMATS else "unknown"
        self.started_at = parse_ts(started_at)
        self.last_event_at = None
        self.phase = "starting"
        self.counts = empty_counts()
        self._seen = set()
        self._file_intervals = {}  # sha256(norm_path)[:16] -> [(start, end), ...] in RAM only
        self._active = {}          # call_key -> (kind, started_dt)
        self._codex_calls = {}     # in-flight call ID -> (active key, allowed result envelopes)

    def _now(self, ts=None):
        parsed = parse_ts(ts)
        if parsed:
            return parsed
        return parse_ts(self.clock())

    def _before_attempt(self, ts):
        ev = parse_ts(ts)
        if self.started_at and ev and ev < self.started_at - dt.timedelta(seconds=2):
            return True
        return False

    def _record_read(self, target="", start=None, end=None):
        self.counts["reads"] += 1
        norm = _norm_target(target)
        if not norm:
            return
        digest = hashlib.sha256(norm.encode("utf-8", "replace")).hexdigest()[:16]
        try:
            s_val = int(start) if start is not None else None
        except (TypeError, ValueError):
            s_val = None
        try:
            e_val = int(end) if end is not None else None
        except (TypeError, ValueError):
            e_val = None
        prev = self._file_intervals.get(digest)
        if prev is None:
            self._file_intervals[digest] = []
            self.counts["unique_files"] = len(self._file_intervals)
            prev = self._file_intervals[digest]
        elif _overlap_repeat(prev, s_val, e_val):
            self.counts["repeat_reads"] += 1
        lo = max(1, s_val) if s_val is not None else 1
        hi = max(lo, e_val) if e_val is not None else (10**9 if s_val is None else lo + 800)
        prev.append((lo, hi))

    def _record_kind(self, kind, target="", start=None, end=None):
        if kind == "read":
            self._record_read(target, start, end)
        elif kind == "search":
            self.counts["searches"] += 1
        elif kind == "edit":
            self.counts["edits"] += 1
        elif kind == "test":
            self.counts["tests"] += 1
        elif kind in ("command", "wait"):
            self.counts["commands"] += 1

    def _start_active(self, key, kind, when):
        if key not in self._active:
            self._active[key] = (kind, when)

    def _end_active(self, key):
        self._active.pop(key, None)

    def _clear_active(self):
        self._active.clear()
        self._codex_calls.clear()

    def _active_summary(self):
        if not self._active:
            return "", None, None
        # Prefer an in-flight test if one is active; keep its original fixed start timestamp.
        tests = [(k, t) for k, t in self._active.values() if k == "test"]
        if tests:
            oldest_test = min(t for _, t in tests)
            return "test", oldest_test, oldest_test
        last_kind, last_when = next(reversed(list(self._active.values())))
        return last_kind, last_when, None

    def feed_line(self, line, ts=None):
        s = (line or "").lstrip()
        if not s.startswith("{"):
            return False
        try:
            row = json.loads(s)
        except ValueError:
            return False
        if not isinstance(row, dict):
            return False
        return self.feed_obj(row, ts=ts)

    def feed_obj(self, row, ts=None):
        if not isinstance(row, dict):
            return False
        ev = row.get("event")
        if isinstance(ev, str) and isinstance(row.get(ev), dict):
            return self._feed_agy_stream(ev, row[ev], ts)
        rtype = row.get("type")
        if rtype in ("system", "assistant", "user", "tool_progress", "result", "rate_limit_event") and "payload" not in row:
            return self._feed_claude_stream(row, ts)
        if rtype in ("session_meta", "turn_context", "response_item", "event_msg", "token_usage_record", "compacted"):
            return self._feed_codex_rollout(row, ts)
        if rtype in ("thread.started", "turn.started", "item.started", "item.completed", "turn.completed", "turn.failed", "error"):
            return self._feed_codex_json(row, ts)
        return False

    def _feed_agy_stream(self, kind, body, ts=None):
        self.fmt = "agy_stream"
        when = self._now(ts)
        if self.started_at is None:
            self.started_at = when
        self.last_event_at = when
        if kind == "init":
            self.phase = "starting"
            return True
        if kind == "step_update":
            idx = body.get("step_index")
            stype = body.get("step_type")
            state = str(body.get("state") or "").upper()
            if stype == "agent_response":
                if body.get("text_delta"):
                    self.phase = "responding"
                elif state == "ACTIVE":
                    self.phase = self._active_summary()[0] or "thinking"
                if (state == "DONE" or isinstance(body.get("usage"), dict)) and ("agy_turn", idx) not in self._seen:
                    self._seen.add(("agy_turn", idx))
                    self.counts["turns"] += 1
                return True
            if stype == "tool":
                tname = str(body.get("tool_name") or "")
                ti = body.get("tool_info") if isinstance(body.get("tool_info"), dict) else {}
                params = ti.get("parameters") if isinstance(ti.get("parameters"), dict) else {}
                tkind, target, s_line, e_line = self._classify_agy_tool(tname, params)
                if ("agy_tool", idx) not in self._seen:
                    self._seen.add(("agy_tool", idx))
                    self._record_kind(tkind, target, s_line, e_line)
                akey = "agy:%s" % idx
                if state == "ACTIVE":
                    self._start_active(akey, tkind, when)
                    self.phase = tkind
                elif state in ("DONE", "ERROR", "FAILED", "CANCELLED"):
                    self._end_active(akey)
                    if state in ("ERROR", "FAILED"):
                        self.counts["errors"] += 1
                    self.phase = self._active_summary()[0] or tkind
                else:
                    self.phase = tkind
                return True
            return True
        if kind == "result":
            self._clear_active()
            status = str(body.get("status") or "").upper()
            if status == "ERROR" or body.get("error"):
                self.counts["errors"] += 1
                self.phase = "error"
            else:
                self.phase = "done"
            return True
        return True

    @staticmethod
    def _classify_agy_tool(tname, params):
        if tname in ("read_file", "view_file", "view_file_outline", "view_code_item"):
            target = params.get("Path") or params.get("AbsolutePath") or params.get("File") or ""
            return "read", target, params.get("StartLine"), params.get("EndLine")
        if tname in ("grep_search", "find_by_name", "list_dir", "search_web"):
            return "search", "", None, None
        if tname in ("edit_file", "write_file", "replace_file_content", "multi_replace_file_content"):
            return "edit", "", None, None
        if tname == "manage_task":
            return "wait", "", None, None
        if tname == "run_command":
            ckind, ctarget = classify_command(params.get("CommandLine", ""))
            return ckind, ctarget, None, None
        return "command", "", None, None

    def _feed_claude_stream(self, row, ts=None):
        raw_ts = row.get("timestamp") or row.get("written_at") or ts
        if self._before_attempt(raw_ts):
            return True
        self.fmt = "claude_stream"
        when = self._now(raw_ts)
        if self.started_at is None:
            self.started_at = when
        self.last_event_at = when
        rtype = row.get("type")
        sub = str(row.get("subtype") or "")
        if rtype == "system":
            if sub == "init":
                self.phase = "starting"
            elif sub == "thinking_tokens":
                self.phase = self._active_summary()[0] or "thinking"
            elif sub == "task_notification":
                tid = row.get("tool_use_id")
                if tid:
                    self._end_active("cl:%s" % tid)
                if str(row.get("status") or "").lower() in ("failed", "error"):
                    self.counts["errors"] += 1
                self.phase = self._active_summary()[0] or self.phase
            return True
        if rtype == "assistant":
            msg = row.get("message") if isinstance(row.get("message"), dict) else {}
            if msg.get("model") == "<synthetic>":
                return True
            mid = msg.get("id")
            if mid and ("cl_turn", mid) not in self._seen:
                self._seen.add(("cl_turn", mid))
                self.counts["turns"] += 1
            content = msg.get("content") if isinstance(msg.get("content"), list) else []
            for idx, blk in enumerate(content):
                if not isinstance(blk, dict):
                    continue
                btype = blk.get("type")
                if btype == "thinking":
                    self.phase = self._active_summary()[0] or "thinking"
                elif btype == "text" and str(blk.get("text") or "").strip():
                    self.phase = self._active_summary()[0] or "responding"
                elif btype == "tool_use":
                    tid = blk.get("id") or ("%s:%d" % (mid or "m", idx))
                    if ("cl_tool", tid) in self._seen:
                        continue
                    self._seen.add(("cl_tool", tid))
                    tname = str(blk.get("name") or "")
                    inp = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                    tkind, target, s_line, e_line = self._classify_claude_tool(tname, inp)
                    self._record_kind(tkind, target, s_line, e_line)
                    self._start_active("cl:%s" % tid, tkind, when)
                    self.phase = tkind
            return True
        if rtype == "tool_progress":
            # Keep active tool's original start time; only refresh liveness timestamp.
            ak = self._active_summary()[0]
            if ak:
                self.phase = ak
            return True
        if rtype == "user":
            msg = row.get("message") if isinstance(row.get("message"), dict) else {}
            content = msg.get("content") if isinstance(msg.get("content"), list) else []
            for blk in content:
                if isinstance(blk, dict) and blk.get("type") == "tool_result":
                    tid = blk.get("tool_use_id")
                    if tid:
                        self._end_active("cl:%s" % tid)
                    if blk.get("is_error"):
                        self.counts["errors"] += 1
            self.phase = self._active_summary()[0] or "thinking"
            return True
        if rtype == "result":
            self._clear_active()
            if row.get("is_error") or sub == "error":
                self.counts["errors"] += 1
                self.phase = "error"
            else:
                self.phase = "done"
            return True
        return True

    @staticmethod
    def _classify_claude_tool(tname, inp):
        if tname == "Read":
            target = inp.get("file_path") or inp.get("path") or ""
            off = inp.get("offset")
            lim = inp.get("limit")
            end = None
            try:
                if off is not None and lim is not None:
                    end = int(off) + int(lim)
                elif lim is not None:
                    end = int(lim)
            except (TypeError, ValueError):
                end = None
            return "read", target, off, end
        if tname in ("Grep", "Glob", "ToolSearch", "WebSearch", "WebFetch"):
            return "search", "", None, None
        if tname in ("Edit", "Write", "NotebookEdit"):
            return "edit", "", None, None
        if tname in ("Bash", "PowerShell", "Monitor"):
            ckind, ctarget = classify_command(inp.get("command", ""))
            return ckind, ctarget, None, None
        return "command", "", None, None

    def _feed_codex_rollout(self, row, ts=None):
        raw_ts = row.get("timestamp") or ts
        if self._before_attempt(raw_ts):
            return True
        self.fmt = "codex_rollout"
        when = self._now(raw_ts)
        if self.started_at is None:
            self.started_at = when
        self.last_event_at = when
        rtype = row.get("type")
        pl = row.get("payload") if isinstance(row.get("payload"), dict) else {}
        if rtype == "token_usage_record":
            rid = row.get("response_id") or pl.get("response_id")
            if rid and ("cx_turn", rid) not in self._seen:
                self._seen.add(("cx_turn", rid))
                self.counts["turns"] += 1
            return True
        if rtype == "response_item":
            pt = pl.get("type")
            if pt == "reasoning":
                self.phase = self._active_summary()[0] or "thinking"
            elif pt == "message" and pl.get("role") == "assistant":
                self.phase = self._active_summary()[0] or "responding"
            elif pt in ("custom_tool_call", "function_call"):
                cid = pl.get("call_id") or pl.get("id") or ("cx:%d" % len(self._seen))
                if ("cx_call", cid) not in self._seen:
                    self._seen.add(("cx_call", cid))
                    name = str(pl.get("name") or "")
                    raw_in = pl.get("input") if "input" in pl else pl.get("arguments")
                    tkind, target = self._classify_codex_call(name, raw_in)
                    # The native completion item accounts for shell commands and file changes.
                    if name in ("read_file", "view_file"):
                        self._record_kind(tkind, target)
                    self._start_codex_call(cid, name, raw_in, tkind, when)
                    self.phase = self._active_summary()[0] or tkind
            elif pt in ("custom_tool_call_output", "function_call_output"):
                cid = pl.get("call_id") or pl.get("id")
                if cid:
                    self._finish_codex_call(cid, pl.get("output"))
                self.phase = self._active_summary()[0] or "thinking"
            return True
        if rtype == "event_msg":
            pt = pl.get("type")
            if pt == "task_started":
                self.phase = "starting"
            elif pt == "item_completed":
                it = pl.get("item") if isinstance(pl.get("item"), dict) else {}
                ik = it.get("type")
                iid = it.get("id") or ("it:%d" % len(self._seen))
                if ik == "FileChange" and ("cx_item", iid) not in self._seen:
                    self._seen.add(("cx_item", iid))
                    self.counts["edits"] += 1
                    self.phase = self._active_summary()[0] or "edit"
                elif ik == "CommandExecution" and ("cx_item", iid) not in self._seen:
                    self._seen.add(("cx_item", iid))
                    if it.get("exit_code") not in (None, 0):
                        self.counts["errors"] += 1
                    self._end_active("cx:%s" % iid)
                    self._record_codex_cmd_item(it)
                elif ik == "AgentMessage":
                    if ("cx_msg_turn", iid) not in self._seen and not any(k[0] == "cx_turn" for k in self._seen):
                        self._seen.add(("cx_msg_turn", iid))
                        self.counts["turns"] += 1
                    self.phase = self._active_summary()[0] or "responding"
            elif pt == "task_complete":
                self._clear_active()
                self.phase = "done"
            elif pt in ("error", "turn_aborted"):
                self._clear_active()
                self.counts["errors"] += 1
                self.phase = "error"
            return True
        return True

    def _start_codex_call(self, cid, name, raw_in, kind, when):
        key = "cx:%s" % cid
        args = raw_in
        if name in ("wait", "write_stdin") and isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {}
        wait_key = None
        envelopes = ()
        if name == "wait" and isinstance(args, dict) and args.get("cell_id") is not None:
            wait_key = "cell:%s" % args["cell_id"]
            envelopes = ("cell", "nested")
        elif name == "write_stdin" and isinstance(args, dict) and args.get("session_id") is not None:
            wait_key = "shell:%s" % args["session_id"]
            envelopes = ("shell",)
        elif name == "exec" and isinstance(raw_in, str):
            stdin = _JS_STDIN_RE.findall(raw_in)
            commands = _JS_COMMAND_RE.findall(raw_in)
            if len(stdin) == 1 and not commands:
                wait_key = "shell:%s" % stdin[0]
            envelopes = ("cell", "nested") if len(stdin) + len(commands) == 1 else ("cell",)
        elif name == "exec_command":
            envelopes = ("shell",)
        if wait_key in self._active:
            self._codex_calls[cid] = (wait_key, envelopes)
        else:
            self._start_active(key, kind, when)
            if kind == "test":
                self._codex_calls[cid] = (key, envelopes)

    def _finish_codex_call(self, cid, output):
        key, envelopes = self._codex_calls.pop(cid, ("cx:%s" % cid, ()))
        active = self._active.pop(key, None)
        if not active or active[0] != "test":
            return
        if isinstance(output, list):
            items = [item["text"] for item in output if isinstance(item, dict) and isinstance(item.get("text"), str)]
        else:
            items = [output] if isinstance(output, str) else []
        if not items:
            return
        header = items[0]
        cell = _CODEX_CELL_RE.match(header) if "cell" in envelopes else None
        # The shell tool announces its session before the command's output.
        shell = _CODEX_SHELL_RE.search(header.split("\nOutput:", 1)[0]) if "shell" in envelopes else None
        if cell:
            self._active["cell:%s" % cell[1]] = active
        elif shell:
            self._active["shell:%s" % shell[1]] = active
        elif "nested" in envelopes and header.startswith("Script completed"):
            tail = header.partition("\nOutput:\n")[2]
            results = items[1:] or [tail]
            if len(results) == 1:
                try:
                    result = json.loads(results[0])
                except ValueError:
                    return
                if (isinstance(result, dict) and "chunk_id" in result
                        and type(result.get("session_id")) is int and result.get("exit_code") is None):
                    self._active["shell:%s" % result["session_id"]] = active

    def _record_codex_cmd_item(self, item):
        parsed = item.get("parsed_cmd") if isinstance(item.get("parsed_cmd"), list) else []
        handled = False
        for pc in parsed:
            if not isinstance(pc, dict):
                continue
            ptype = pc.get("type")
            if ptype == "read":
                self._record_read(pc.get("path") or pc.get("name") or "")
                self.phase = "read"
                handled = True
            elif ptype in ("search", "list_files"):
                self.counts["searches"] += 1
                self.phase = "search"
                handled = True
        if not handled:
            ckind, ctarget = classify_command(item.get("command", ""))
            self._record_kind(ckind, ctarget)
            self.phase = ckind

    @staticmethod
    def _classify_codex_call(name, raw_in):
        if name in ("wait", "wait_agent"):
            return "wait", ""
        if name == "apply_patch" or "*** Begin Patch" in str(raw_in or ""):
            return "edit", ""
        if name in ("read_file", "view_file") and isinstance(raw_in, dict):
            return "read", raw_in.get("file_path") or raw_in.get("path") or ""
        if name == "exec" and isinstance(raw_in, str) and "tools.exec_command" in raw_in:
            first = ("command", "")
            for cmd in _JS_COMMAND_RE.findall(raw_in):
                try:
                    kind, target = classify_command(json.loads(cmd))
                except ValueError:
                    continue
                if kind == "test":
                    return kind, target
                if first[0] == "command":
                    first = kind, target
            return first
        if name in ("exec", "exec_command", "shell_command", "shell", "local_shell", "container.exec"):
            return classify_command(raw_in)
        return "command", ""

    def _feed_codex_json(self, row, ts=None):
        raw_ts = row.get("timestamp") or ts
        if self._before_attempt(raw_ts):
            return True
        self.fmt = "codex_json"
        when = self._now(raw_ts)
        if self.started_at is None:
            self.started_at = when
        self.last_event_at = when
        rtype = row.get("type")
        if rtype in ("thread.started", "turn.started"):
            self.phase = "starting"
            return True
        if rtype in ("item.started", "item.completed"):
            it = row.get("item") if isinstance(row.get("item"), dict) else {}
            ik = str(it.get("type") or "").lower()
            iid = str(it.get("id") or len(self._seen))
            if "reasoning" in ik:
                self.phase = self._active_summary()[0] or "thinking"
            elif "file" in ik and "change" in ik:
                if ("cxj_edit", iid) not in self._seen:
                    self._seen.add(("cxj_edit", iid))
                    self.counts["edits"] += 1
                self.phase = "edit"
            elif "command" in ik:
                ckind, ctarget = classify_command(it.get("command", ""))
                if ("cxj_cmd", iid) not in self._seen:
                    self._seen.add(("cxj_cmd", iid))
                    self._record_kind(ckind, ctarget)
                if rtype == "item.started":
                    self._start_active("cxj:%s" % iid, ckind, when)
                    self.phase = ckind
                else:
                    self._end_active("cxj:%s" % iid)
                    if it.get("exit_code") not in (None, 0):
                        self.counts["errors"] += 1
                    self.phase = self._active_summary()[0] or ckind
            elif "message" in ik:
                self.phase = self._active_summary()[0] or "responding"
            return True
        if rtype == "turn.completed":
            self._clear_active()
            self.counts["turns"] += 1
            self.phase = "done"
            return True
        if rtype in ("turn.failed", "error"):
            self._clear_active()
            self.counts["errors"] += 1
            self.phase = "error"
            return True
        return True

    def to_public_dict(self, now=None):
        ak, asince, tstart = self._active_summary()
        raw = {
            "format": self.fmt,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_event_at": self.last_event_at.isoformat() if self.last_event_at else None,
            "phase": ak or self.phase,
            "active_kind": ak,
            "active_since": asince.isoformat() if asince else None,
            "test_started_at": tstart.isoformat() if tstart else None,
            "counts": dict(self.counts),
        }
        return sanitize_telemetry(raw, now=now)


# ---- Incremental per-attempt observer cache (RAM only, never persisted) ------
_LIVE_CACHE = {}  # (task, started_at, source_path) -> [byte_offset, ActivityTracker]


def _scan_stream_file(cache_key, path, start_offset, fmt, started_at, now):
    p = Path(path) if path else None
    entry = _LIVE_CACHE.get(cache_key)
    if entry is None:
        tracker = ActivityTracker(fmt=fmt, started_at=started_at, clock=lambda: now)
        entry = [max(0, int(start_offset or 0)), tracker]
        _LIVE_CACHE[cache_key] = entry
    offset, tracker = entry
    if p and p.is_file():
        try:
            size = p.stat().st_size
            if size < offset:
                offset = max(0, int(start_offset or 0))
                tracker = ActivityTracker(fmt=fmt, started_at=started_at, clock=lambda: now)
                entry[0], entry[1] = offset, tracker
            if size > offset:
                with p.open("rb") as fh:
                    fh.seek(offset)
                    chunk = fh.read()
                end = chunk.rfind(b"\n") + 1
                if end > 0:
                    for raw_line in chunk[:end].decode("utf-8", "replace").splitlines():
                        tracker.feed_line(raw_line, ts=now)
                    entry[0] = offset + end
        except OSError:
            pass
    if len(_LIVE_CACHE) > 128:
        for old_key in list(_LIVE_CACHE)[:64]:
            if old_key != cache_key:
                _LIVE_CACHE.pop(old_key, None)
    return tracker.to_public_dict(now=now)


def drop_cached_job(job):
    prefix = (job.get("task", ""), str(job.get("started_at") or ""))
    for k in [k for k in _LIVE_CACHE if k[:2] == prefix]:
        _LIVE_CACHE.pop(k, None)


def sidecar_matches_attempt(data, since):
    """Reject a Gemini `.activity.json` / `.usage.json` written by an earlier attempt."""
    start_ts = parse_ts(since)
    if not start_ts:
        return True
    stamped = parse_ts((data or {}).get("started_at")) if isinstance(data, dict) else None
    return stamped == start_ts


def observe_job(job, now=None, sessions_dir=None):
    """Return allowlisted live activity telemetry for a tracked managed job."""
    now_dt = parse_ts(now) or dt.datetime.now(UTC)
    agent = str(job.get("agent") or "").strip().lower()
    log_path = job.get("log") or ""
    started = job.get("started_at") or job.get("at")
    log_off = int(job.get("log_offset") or 0)
    err_off = int(job.get("err_offset") or 0)
    task = job.get("task") or ""

    if agent in ("gemini", "agy", "claude_agy"):
        act_file = Path(log_path + ".activity.json") if log_path else None
        if act_file and act_file.is_file():
            try:
                raw = json.loads(act_file.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                raw = None
            if isinstance(raw, dict) and sidecar_matches_attempt(raw, started):
                return sanitize_telemetry(raw, now=now_dt)
        return _scan_stream_file((task, str(started), str(log_path)), log_path, log_off, "agy_stream", started, now_dt)

    if agent == "claude":
        return _scan_stream_file((task, str(started), str(log_path)), log_path, log_off, "claude_stream", started, now_dt)

    if agent in ("codex", "gpt"):
        from .jobs import codex_rollout
        rollout = job.get("rollout_path") or codex_rollout(
            log_path, sessions=sessions_dir, log_offset=log_off, err_offset=err_off, since=started
        )
        if rollout and Path(rollout).is_file():
            return _scan_stream_file((task, str(started), str(rollout)), rollout, 0, "codex_rollout", started, now_dt)
        return _scan_stream_file((task, str(started), str(log_path)), log_path, log_off, "codex_json", started, now_dt)

    return sanitize_telemetry({"started_at": started, "phase": "starting"}, now=now_dt)


# ---- Progress, Read-Loop, and Quiet-Test Classification ----------------------
def judge_settings(cfg):
    merged = dict(DEFAULT_JUDGE)
    for k, default in DEFAULT_JUDGE.items():
        if isinstance(cfg, dict) and cfg.get(k) is not None:
            merged[k] = type(default)(cfg[k])
    return merged


def judge_read_loop(job, telemetry, cfg=None):
    """Reason string when worker is stuck in a read-only loop with no work progress, else ''."""
    s = judge_settings(cfg)
    counts = (telemetry or {}).get("counts") or {}
    reads_delta = int(counts.get("reads") or 0) - int(job.get("reads_at_work") or 0)
    repeats_delta = int(counts.get("repeat_reads") or 0) - int(job.get("repeats_at_work") or 0)
    if reads_delta >= s["max_reads_without_progress"]:
        return "read-only loop (%d reads, %d repeated, 0 edits since last checkpoint)" % (reads_delta, repeats_delta)
    if reads_delta >= s["min_loop_reads"] and repeats_delta >= s["max_repeat_reads"]:
        return "repeated-read loop (%d repeated reads across %d reads, 0 edits)" % (repeats_delta, reads_delta)
    return ""


def in_test_grace(telemetry, now, grace_minutes):
    """True only while a correlated `test` tool call is in-flight within its fixed start deadline."""
    if not telemetry or telemetry.get("active_kind") != "test" or float(grace_minutes or 0) <= 0:
        return False
    tstart = parse_ts(telemetry.get("test_started_at"))
    now_dt = parse_ts(now)
    if not tstart or not now_dt or now_dt < tstart:
        return False
    return (now_dt - tstart) < dt.timedelta(minutes=float(grace_minutes))


def format_status_line(name, job, now=None):
    """Format one safe human-readable status row for `ai_watch.py status`."""
    act = sanitize_telemetry(job.get("activity") or observe_job(job, now=now), now=now)
    c = act["counts"]
    state = "waiting" if job.get("waiting") else ("merge-wait" if job.get("awaiting_merge") else act["phase"])
    ak = ("/%s" % act["active_kind"]) if act["active_kind"] and act["active_kind"] != state else ""
    mins, secs = divmod(int(round(act["elapsed_seconds"])), 60)
    dur = "%dm%02ds" % (mins, secs) if mins else "%ds" % secs
    model = str(job.get("requested_model") or "-")[:28]
    return (
        "worker %-24s %-10s %-22s phase=%s%s elapsed=%s turns=%d reads=%d (uniq=%d repeat=%d) "
        "searches=%d edits=%d cmds=%d tests=%d errs=%d"
        % (
            str(name)[:24],
            str(job.get("agent") or "?")[:10],
            model,
            state,
            ak,
            dur,
            c["turns"],
            c["reads"],
            c["unique_files"],
            c["repeat_reads"],
            c["searches"],
            c["edits"],
            c["commands"],
            c["tests"],
            c["errors"],
        )
    )


# ---- Pre-launch Dirty Baseline & Validated Checkpoint Briefs -----------------
def _git(cwd, *args):
    try:
        p = subprocess.run(
            ["git", "-c", "core.quotepath=off"] + list(args),
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=NO_WINDOW,
        )
        return p.returncode, p.stdout, p.stderr
    except OSError as exc:
        return 1, "", str(exc)


def capture_pre_dirty(cwd):
    """Snapshot dirty/staged paths before launching a worker so `save_wip` never publishes others' edits."""
    root = Path(cwd) if cwd else None
    if not root or not (root / ".git").exists():
        return []
    changed = set()
    for args in (("diff", "--no-renames", "--name-only", "-z"),
                 ("diff", "--cached", "--no-renames", "--name-only", "-z"),
                 ("ls-files", "--others", "--exclude-standard", "-z")):
        rc, output, _ = _git(root, *args)
        if rc:
            raise OSError("could not capture pre-launch Git changes")
        changed.update(filter(None, output.split("\0")))
    return sorted(changed)


def capture_pre_launch(cwd, log_path, now=None):
    """Unlink stale Gemini sidecars and snapshot existing log offsets + pre-existing dirty files before Popen."""
    if log_path:
        for suffix in (".usage.json", ".activity.json"):
            try:
                Path(str(log_path) + suffix).unlink(missing_ok=True)
            except OSError:
                pass
    log_off = err_off = 0
    if log_path:
        try:
            log_off = Path(log_path).stat().st_size
        except OSError:
            log_off = 0
        try:
            err_off = Path(str(log_path) + ".err").stat().st_size
        except OSError:
            err_off = 0
    stamp = iso_utc(now or dt.datetime.now(UTC))
    return {
        "started_at": stamp,
        "log_offset": log_off,
        "err_offset": err_off,
        "pre_dirty": capture_pre_dirty(cwd),
    }


class CheckpointStore:
    """Persist validated git checkpoint metadata under main `repo_root` and write worker briefs in `job_cwd`."""

    def __init__(self, repo_root):
        self.repo_root = Path(repo_root)
        self.dir = self.repo_root / ".local" / "ai_watch" / "checkpoints"

    def path_for(self, task_name):
        return self.dir / ("%s.json" % task_name)

    def load(self, task_name):
        p = self.path_for(task_name)
        if not p.is_file():
            return None
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    @staticmethod
    def _branch_files(cwd, base_ref="origin/main"):
        rc, out, _ = _git(cwd, "diff", "--name-only", "%s...HEAD" % base_ref)
        if rc != 0:
            return []
        return [ln.strip() for ln in out.splitlines() if ln.strip() and not ln.startswith(".local/")][:40]

    def save(self, task_name, job, now, reason, wip_info=None):
        cwd = Path(job.get("cwd") or self.repo_root)
        branch = str(job.get("branch") or "").strip()
        has_git = (cwd / ".git").exists()
        head_sha = ""
        pushed_sha = ""
        ckpt_state = "no_git"
        branch_files = []
        if has_git:
            rc_h, out_h, _ = _git(cwd, "rev-parse", "--short=12", "HEAD")
            head_sha = out_h.strip() if rc_h == 0 else ""
            branch_files = self._branch_files(cwd)
            if wip_info and wip_info.get("pushed_sha"):
                pushed_sha = wip_info["pushed_sha"]
                ckpt_state = wip_info.get("state") or "pushed"
            elif head_sha and branch:
                rc_anc, _, _ = _git(cwd, "merge-base", "--is-ancestor", "HEAD", "origin/" + branch)
                if rc_anc == 0:
                    pushed_sha = head_sha
                    ckpt_state = "pushed"
                else:
                    rc_o, out_o, _ = _git(cwd, "rev-parse", "--short=12", "origin/" + branch)
                    pushed_sha = out_o.strip() if rc_o == 0 else ""
                    ckpt_state = "local_only"
            if wip_info and wip_info.get("state") == "local_only":
                ckpt_state = "local_only"
        prev = self.load(task_name) or {}
        act = sanitize_telemetry(job.get("activity") or observe_job(job, now=now), now=now)
        rec = {
            "task": str(task_name),
            "updated_at": iso_utc(now or dt.datetime.now(UTC)),
            "attempt": int(prev.get("attempt") or 0) + 1,
            "branch": branch,
            "checkpoint_state": ckpt_state,
            "pushed_sha": pushed_sha or None,
            "local_sha": head_sha or None,
            "branch_files": branch_files,
            "last_agent": str(job.get("agent") or ""),
            "last_tier": str(job.get("tier") or ""),
            "stop_reason": redact_text(reason, max_len=140),
            "activity": act,
        }
        write_atomic_json(self.path_for(task_name), rec)
        return rec

    def prepare_worktree_brief(self, task_name, task_path, job_cwd, branch="", max_chars=3000):
        """Build the retry brief against the checked out branch after claiming it."""
        import handoff_brief as HB

        wt = Path(job_cwd)
        current = _git(wt, "branch", "--show-current")[1].strip()
        head = _git(wt, "rev-parse", "--short=12", "HEAD")[1].strip()
        checkpoint = self.load(task_name) or {}
        ref = checkpoint.get("local_sha") or checkpoint.get("pushed_sha")
        valid = bool(ref and head and current and current == branch == checkpoint.get("branch")
                     and _git(wt, "merge-base", "--is-ancestor", ref, "HEAD")[0] == 0)
        extra = ["## Checkpoint state"]
        if current and head:
            extra.append("- Branch `%s` at `%s`." % (current, head))
        if valid:
            counts = sanitize_telemetry(checkpoint.get("activity"))["counts"]
            extra.append("- %s stopped (%s) after %d reads (%d repeated), %d edits and %d tests." % (
                checkpoint.get("last_agent") or "Worker", checkpoint.get("stop_reason") or "exit",
                counts["reads"], counts["repeat_reads"], counts["edits"], counts["tests"]))
            if checkpoint.get("pushed_sha"):
                extra.append("- Published checkpoint `%s`." % checkpoint["pushed_sha"])
            if checkpoint.get("checkpoint_state") == "local_only":
                extra.append("- Local-only work remains. Check the worktree for unpublished edits.")
            rc, output, _ = _git(wt, "diff", "--name-only", "-z", ref, "HEAD", "--", ".", ":!handoff/tasks/")
            if rc == 0 and output:
                paths = [redact_text(path, 80) for path in output.split("\0") if path]
                extra.append("- Recheck files changed since that attempt: " + ", ".join(paths[:5]))
            extra.append("- Reuse retained findings for unchanged files and take a different next action.")
        state = "\n".join(extra) + "\n\n" if len(extra) > 1 else ""
        brief = HB.build_task_brief(wt, task_path, max_chars=max_chars - len(state))
        brief_rel = HB.write_brief_file(wt, task_name, state + brief)
        note = "Read `%s` after the lease check." % brief_rel
        return brief_rel, note
