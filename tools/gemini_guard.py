#!/usr/bin/env python3
"""Hooks that Gemini (Antigravity app and `agy`), Claude and Codex cannot skip while they work on MICE.

    python tools/gemini_guard.py install | status | remove | parent (only refresh the rule files above the repo)

2026-12-04, why it skipped the rules: its project opens E:/final_proj/MICE, the folder ABOVE the repo, and it
only loads GEMINI.md from that folder upwards. Until 2026-12-03 01:11 no rules file was there. The chat that pushed three
commits to main had started before that and first opened GEMINI.md after four hours, 80 lines of it. The next chat read
AI_RULES.md first and made a branch, a PR and a change-log entry, then drifted: its last 9 commits had no QC.

The pointer file put there that night named a path that does not exist ("E:inal_proj", a lost backslash).

So the rules now come to it. The folder above the repo gets the same rule set as the repo, copied from AI_RULES.md on
main (parent_rules below) at every task start, push, pull, install and new Gemini chat, and Antigravity lifecycle hooks (~/.gemini/config/hooks.json) do the rest:
  SessionStart   the short rules again, with the repo's real path (a chat in any other folder)
  PreToolUse     DENY: push to main, --no-verify, switching the git hooks off, run_qc --no-lock, gh pr merge;
                 a push in a friend's repo is allowed (the user's standing approval), but one that rewrites or
                 deletes a branch there asks the person, and so does a merge
                 and a command that restarts or switches off a real machine, or opens a phone's camera
                 (merge, main and hook rules are off in a Full access turn of the user's desk app)
  Stop           a turn that changed files must end with the checklist, once
  PreInvocation  the task type of the request: headers, skills, steps (tools/task_route.py; Claude and Codex get it
                 from their UserPromptSubmit hook)
Claude and Codex (2026-12-26): both open the folder above the repo too, where no hook was set, so the rules were only
text for them. "install" gives them the same PreToolUse judge and end_guard.py at Stop: Claude in <that folder>/.claude/
settings.json, Codex in ~/.codex/hooks.json. Codex skips a new hook until the user trusts it once with /hooks.
Only commands and chats about MICE are judged; on an error in here Gemini just goes on. The script is copied next to
hooks.json, so it works whatever branch a worktree is on. tools/pc_assistant_ensure.py installs it.
"""
import ctypes
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

NAME = "mice-rules"
FULL_JOB = "Local\\ai-full-access"
COPY = "mice_gemini_guard.py"
FRIENDS = re.compile(r"(^|[/ ])(Face_Regonize|All-Jao-Games|Photobooth(-run|-APOE)?|APOE)([/ ]|$)", re.I)   # a folder, not a branch name
OURS = re.compile(r"final_proj(_|[\\/]+)mice|mice_system|\b[a-z]:[\\/]+mice\b", re.I)
SHELLS = {"cmd", "bash", "sh", "powershell", "pwsh"}
GIT_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
REWRITES = re.compile(r"--(force|delete|mirror|prune)|-[a-z]*[fd]", re.I)   # git push options that lose somebody's commits
EDIT_TOOLS = re.compile(r"write|edit|replace|create_file|delete_file", re.I)

RULES = """MICE rules, always on. The repo is %(root)s (this project folder may be the folder above it).
1. Before implementation read the current %(root)s/AI_RULES.md and docs/ai_rules/packs/task_work.md there, check the live board and take a task. Assess difficulty, challenge normal work, and plan/grill hard work. Questions alone need no task.
2. One branch and one worktree per task, from origin/main. Never push to main, however small the change.
3. At coherent change checkpoints and before push: python qc/run_qc.py --changed --quiet. Red means fix it first, never push over it. Use the same python as the repo (python, not py -3.13).
4. Every code change: one change-log entry (tools/changelog.py new, then build). User-facing changes require four-language Help parity.
5. Push the branch, open the PR, label auto-merge. GitHub runs full QC and merges when green. Follow through verified delivery; do not stop at PR creation.
6. End every turn that changed files with a block that starts with the word CHECKLIST: branch, PR link, change log, checks run with their result, what was NOT run.
Pushing to main, --no-verify, --no-lock and gh pr merge are not allowed, also where no hook stops you; do not look for another way."""

CHECKLIST = ("You changed files in this turn. Before you stop, finish the flow (checks green, change log, branch pushed, PR) or say "
             "plainly what is missing, then print the block: CHECKLIST, with branch, PR link, change log, checks run and their "
             "result, what was NOT run.")


HEAD = """# Mice rules (pointer)

<!-- written by tools/gemini_guard.py from the repo's AI_RULES.md. Do not edit: change docs/ai_rules/ in the repo -->
This folder is not the repo. The repo is the folder mice_system in it (upper or lower case).
"""


def words(command):
    """[[word, ...], ...]: the simple commands in a shell line, quotes taken off."""
    out, cur = [], []
    for m in re.finditer(r"'[^']*'|\"(?:[^\"\\`]|[\\`].)*\"|[\n;|&(){}]+|[^\s;|&(){}'\"]+", command):
        w = m.group(0)
        if re.fullmatch(r"[\n;|&(){}]+", w):
            out, cur = out + [cur], []
        else:
            cur.append(w[1:-1] if w[0] in "'\"" else w)
    return [c for c in out + [cur] if c]


def _name(word):
    return re.sub(r"\.(exe|cmd|bat)$", "", word.replace("\\", "/").rsplit("/", 1)[-1].lower())


def reboots(cmd, depth=0):
    """True when this one command (a word list) restarts or switches off a real machine."""
    while cmd and _name(cmd[0]) in ("sudo", "nohup", "&", "call"):
        cmd = cmd[1:]
    if not cmd:
        return False
    name, rest = _name(cmd[0]), cmd[1:]
    low = [w.lower() for w in rest]
    if set(low) & {"/?", "--help", "-?", "-whatif"}:
        return False
    if name in ("reboot", "poweroff", "halt", "restart-computer", "stop-computer"):
        return True
    if name == "shutdown":                          # /a and -c cancel one, /l only signs out
        return bool(low) and not set(low) & {"/a", "-a", "-c", "/l"}
    if name == "systemctl":
        return bool(set(low) & {"reboot", "poweroff", "halt"})
    if depth >= 3:
        return False
    if name == "ssh":
        i = 0
        while i < len(rest) and rest[i].startswith("-"):
            i += 2 if re.fullmatch(r"-[bcDEeFIiJLlmOopQRSWw]", rest[i]) else 1
        if i >= len(rest) or rest[i].split("@")[-1].lower() in ("localhost", "127.0.0.1", "::1"):
            return False                            # a test VM behind a local port is not a real machine
        far = rest[i + 1:]
        lines = words(far[0]) if len(far) == 1 else [far]
        return any(reboots(c, depth + 1) for c in lines)
    if name in SHELLS:
        for i, w in enumerate(low):
            if w in ("/c", "/k", "-c", "-command"):
                return reboots(rest[i + 1:], depth + 1)
    if name in ("start-process", "start"):
        return any(_name(w) == "shutdown" for w in rest) and any(w in ("/r", "/s") for w in re.findall(r"/\w+", " ".join(low)))
    return False


REBOOT = ("This restarts or switches off a real machine. Do not look for another way: tell the user which machine and "
          "why, and let the user do it.")


DEVICE = r"""video=\\?["']?([^\n"'\\]{1,80})"""
# a phone or tablet shows up in Windows as "<its name> (Windows Virtual Camera)"
PHONE = re.compile(r"windows virtual camera|galaxy|iphone|android", re.I)
CAMERA = ("This can wake the user's phone camera. Open the PC's own camera by its name "
          '(ffmpeg -f dshow -i video="FHD Camera"), never by number or as the browser\'s default. '
          "To change code that holds this text, use the edit tool.")


def requoted(word):
    """One word of an unquoted shell tail, quoted so that reading it again gives the same word."""
    if not re.search(r"""[\s;|&(){}"']""", word):
        return word
    quote = "'" if '"' in word and "'" not in word else '"'
    return quote + word + quote


def phone_camera(cmd, command):
    """True when this one command opens a camera that may be the user's phone: by number, by a phone's name, or as
    the browser's default. A program file is not looked into: qc/checks/check_gemini_guard.py reads those in tools/."""
    name = _name(cmd[0])
    if not (name.startswith("py") or name in ("node", "npx", "ffmpeg", "ffplay", "agent-browser")):
        return False
    fed = "|" in command and name.startswith("py") and all(w.startswith("-") for w in cmd[1:])   # `... | python`
    text = command if fed or any(w.startswith("<<") or w == "-" for w in cmd) else " ".join(cmd)
    if text is command:
        devices = re.findall(DEVICE, command)
    else:                                            # word by word: the name ends at its quote or at the word's end
        devices = [d for w, after in zip(cmd, cmd[1:] + [""])
                   for d in (re.findall(DEVICE, w) or ([after] if w.endswith("video=") else []))]
    if any(PHONE.search(d) for d in devices):          # the device's name only, not the file it writes
        return True
    if by_number(text):
        return True
    return "--use-fake-device" not in command and any(
        re.search(r"\bvideo\b(?!\s*:\s*false)", ask) and "deviceId" not in ask for ask in media_asks(text))


def media_asks(text):
    """What each getUserMedia( ... ) call asks for: the text up to its own closing bracket."""
    for m in re.finditer(r"getUserMedia\s*\(", text):
        depth, end = 1, m.end()
        while end < len(text) and depth and end - m.end() < 400:
            depth += {"(": 1, ")": -1}.get(text[end], 0)
            end += 1
        yield text[m.end():end]


def by_number(text):
    """cv2.VideoCapture(0), or a variable with a camera API or in a loop over numbers. A path or an address is fine."""
    return bool(re.search(r"VideoCapture\(\s*((index\s*=\s*)?-?\d+\s*[,)]|\w+\s*,\s*(cv2\.CAP_(DSHOW|MSMF|ANY)|api)\b)", text)
                or re.search(r"VideoCapture\(\s*(\w+)\s*[,)].*\bfor\s+\1\s+in\s+range\s*\(|\bfor\s+(\w+)\s+in\s+range\s*\(.*VideoCapture\(\s*\2\s*[,)]", text, re.S))


def tool_answer(data, codex=False):
    """The PreToolUse answer in the form Claude and Codex share."""
    command = str((data.get("tool_input") or {}).get("command") or "")
    if not OURS.search("%s %s" % (data.get("cwd") or "", command)):
        return {}
    got = judge(command, full=full_access(), folder=str(data.get("cwd") or ""))
    if not got:
        return {}
    ask = got[0] == "force_ask"
    if ask and codex:                              # Codex has no "ask": it would run the command
        got = "deny", got[1] + " Codex cannot ask here: give the user the command to run."
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "ask" if ask and not codex else "deny",
                                   "permissionDecisionReason": "MICE rule: " + got[1]}}


def full_access():
    """True inside a Full access turn of the desk app: it runs that turn in a named Windows job, which every process the
    turn starts is in too. The user ordered (2026-12-11) that this guard stands aside there, and only there. A variable
    or a file cannot pass for it; a program that sets out to make the same job can."""
    if os.name != "nt":
        return False
    k = ctypes.WinDLL("kernel32")
    k.OpenJobObjectW.restype = k.GetCurrentProcess.restype = ctypes.c_void_p
    k.OpenJobObjectW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
    k.IsProcessInJob.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    job = k.OpenJobObjectW(4, False, FULL_JOB)
    if not job:
        return False
    inside = ctypes.c_int()
    ok = k.IsProcessInJob(k.GetCurrentProcess(), job, ctypes.byref(inside))
    k.CloseHandle(job)
    return bool(ok and inside.value)


def merge_target(folder, rest):
    """The repo a gh pr merge acts on: the folder, --repo and a PR's address. A branch or a title is not a repo."""
    named = [after for w, after in zip(rest, rest[1:]) if w in ("-R", "--repo")]
    named += [w for w in rest if w.startswith(("--repo=", "https://"))]
    return " ".join(named or [folder]).replace("\\", "/")


def judge(command, depth=0, full=False, folder=""):
    """None, or (decision, reason) for one shell line.

    full: the merge, main and hook rules are off; friends' repos, the QC lock and removing guards stay. folder: where the line runs."""
    for cmd in words(command):
        name, rest = _name(cmd[0]), cmd[1:]
        if reboots(cmd):
            return "deny", REBOOT
        if phone_camera(cmd, command):
            return "deny", CAMERA
        if name in ("cd", "set-location", "pushd") and rest:
            folder = rest[-1]
        if name in SHELLS and depth < 3:
            lines = [w for w in rest if " " in w]
            for i, w in enumerate(rest):             # unquoted: cmd /c git push ...
                if w.lower() in ("/c", "/k", "-c", "-command") and len(rest) > i + 2:
                    lines.append(" ".join(requoted(x) for x in rest[i + 1:]))
                    break
            for line in lines:
                got = judge(line, depth + 1, full, folder)
                if got:
                    return got
        if any(w.endswith("run_qc.py") for w in cmd) and "--no-lock" in cmd:
            return "deny", ("--no-lock breaks the other AI's QC run. Drop it: small checks do not wait any more "
                            "(python qc/run_qc.py --changed --quiet).")
        if any(w.endswith("git_guard.py") or w.endswith("gemini_guard.py") for w in cmd) and "remove" in cmd:
            return "deny", "The guards stay on; only the user takes them off."
        if name == "gh" and rest[:2] == ["pr", "merge"] and FRIENDS.search(merge_target(folder, rest)):
            return "force_ask", "This merges in a friend's repo. Only with the user's yes."
        if not full and name == "gh" and rest[:2] == ["pr", "merge"]:
            return "deny", "Do not merge by hand. Add the label auto-merge: GitHub merges when the full QC is green."
        if name != "git":
            continue
        where, i = folder, 0
        while i < len(rest) and rest[i].startswith("-"):
            if rest[i] in GIT_VALUE and i + 1 < len(rest):
                if not full and "hookspath" in rest[i + 1].lower():
                    return "deny", "The git hooks stay on."
                if rest[i] == "-C":                  # git walks there from where we stand
                    step = rest[i + 1].replace("\\", "/")    # same answer on Windows and on the Linux checks
                    where = posixpath.normpath(step if re.match(r"[A-Za-z]:|/", step) else posixpath.join(where.replace("\\", "/"), step))
                else:
                    where += " " + rest[i + 1]
                i += 1
            i += 1
        sub, args = (rest[i] if i < len(rest) else ""), rest[i + 1:]
        if not full and sub == "config" and any("hookspath" in a.lower() for a in args):
            return "deny", "The git hooks stay on."
        if not full and sub in ("push", "commit") and ("--no-verify" in args or (sub == "commit" and "-n" in args)):
            return "deny", "--no-verify skips the rules. Fix what the hook says instead."
        if sub == "push":
            if FRIENDS.search(where.replace("\\", "/")):   # allowed, also main: the user, 2026-12-27
                if any(a.startswith(("+", ":")) or REWRITES.match(a) for a in args):
                    return "force_ask", "This rewrites or deletes a branch in a friend's repo. Only with the user's yes."
                continue
            targets = [a.lstrip("+").split(":")[-1] for a in args if not a.startswith("-")][1:]
            if not full and any(re.fullmatch(r"(refs/heads/)?(main|master)", x) for x in targets):
                return "deny", ("Never push to main. git push -u origin HEAD:refs/heads/gemini/<topic>, then gh pr create, "
                                "then gh pr edit --add-label auto-merge.")
    return None


def about_mice(data):
    call = (data.get("toolCall") or {}).get("args") or {}
    return bool(OURS.search(" ".join([str(data.get("cwd") or ""), *map(str, data.get("workspacePaths") or []),
                                      json.dumps(call, ensure_ascii=False).replace("\\\\", "\\")])))


def turn(path):
    """(files were changed, last text) since the person's last message, from the chat's transcript."""
    changed, text = False, ""
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") == "USER_INPUT":
            changed, text = False, ""
        for call in row.get("tool_calls") or []:
            args = json.dumps(call.get("args") or {})
            changed = changed or bool(EDIT_TOOLS.search(call.get("name") or "")) or bool(re.search(r"\bgit\b[^|;]*\bcommit\b", args))
        if row.get("type") == "PLANNER_RESPONSE" and row.get("content"):
            text = str(row["content"])
    return changed, text


def route(root, text):
    """The task-type brief from the repo's tools/task_route.py; '' when there is none."""
    script = Path(root) / "tools" / "task_route.py"
    if not script.is_file():
        return ""
    try:
        r = subprocess.run([sys.executable, str(script), "hook", "gemini"], input=json.dumps({"prompt": text}).encode(),
                           capture_output=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout.strip() else ""
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError):
        return ""                                    # advice only


def answer(event, data, root):
    if not about_mice(data):
        return {}
    if event == "PreInvocation":
        got = route(root, str(data.get("lastUserInput") or "")) if data.get("invocationNum") == 0 else ""
        return {"injectSteps": [{"systemMessage": {"systemMessage": got}}]} if got else {}
    if event == "PreToolUse":
        args = (data.get("toolCall") or {}).get("args") or {}
        got = judge(str(args.get("CommandLine") or ""), full=full_access(), folder=str(args.get("Cwd") or data.get("cwd") or ""))
        return {"decision": got[0], "reason": "MICE rule: " + got[1]} if got else {}
    if event == "SessionStart":
        write_parent(root)
        return {"injectSteps": [{"systemMessage": {"systemMessage": RULES % {"root": root}}}]}
    if event == "Stop" and not data.get("continuationActive") and data.get("terminationReason", "NO_TOOL_CALL") == "NO_TOOL_CALL":
        changed, text = turn(data.get("transcriptPath") or "")
        if changed and "CHECKLIST" not in text:
            return {"decision": "continue", "reason": CHECKLIST}
    return {}


def entry(script, root):
    def call(event):
        return {"type": "command", "command": '"%s" "%s" hook %s "%s"' % (sys.executable, script, event, root), "timeout": 15}
    return {"SessionStart": [call("SessionStart")], "Stop": [call("Stop")], "PreInvocation": [call("PreInvocation")],
            "PreToolUse": [{"matcher": "run_command", "hooks": [call("PreToolUse")]}]}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def source_bytes(repo=None):
    """Bytes to install: prefer origin/main when this checkout is behind it on this file and has no local edits."""
    here = Path(__file__).resolve()
    top = Path(repo) if repo else here.parent.parent
    rel = "tools/gemini_guard.py"
    local_file = top / rel if repo and (top / rel).is_file() else here
    local = local_file.read_bytes()
    if not (top / ".git").exists():
        return local
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def _git(*args):
        r = subprocess.run(["git", "-C", str(top), *args], capture_output=True, creationflags=flags)
        return r.stdout if r.returncode == 0 else b""

    dirty = _git("diff", "--name-only", "HEAD", "--", rel).strip()
    ahead = _git("log", "-1", "--format=%H", "origin/main..HEAD", "--", rel).strip()
    behind = _git("log", "-1", "--format=%H", "HEAD..origin/main", "--", rel).strip()
    if behind and not dirty and not ahead:
        data = _git("show", "origin/main:" + rel)
        if data:
            return data
    return local


def install(home, root, repo=None):
    """Adds our entry to hooks.json and keeps every other one."""
    if not home.is_dir():
        return "Gemini is not on this PC"
    book, copy = home / "hooks.json", home / COPY
    try:
        all_hooks = _read(book)
    except ValueError:
        return "hooks.json cannot be read; left alone: %s" % book
    tmp_copy = copy.with_suffix(".%d.tmp" % os.getpid())
    tmp_copy.write_bytes(source_bytes(repo))
    os.replace(tmp_copy, copy)
    all_hooks[NAME] = entry(copy, root)
    tmp = book.with_suffix(".%d.tmp" % os.getpid())
    tmp.write_text(json.dumps(all_hooks, indent=2), encoding="utf-8")
    os.replace(tmp, book)
    return "installed"


def book_entry(folder, root, codex=False, python=None):
    """Our two hooks in the form Claude and Codex share. Stop goes through our copy too: when the repo is gone, python
    itself would answer "no such file" with exit 2, which both read as "do not stop"."""
    def call(*words):
        line = '"%s" "%s" %s' % (python or Path(sys.executable).as_posix(), (folder / COPY).as_posix(), " ".join(words))
        if os.name == "nt" and not codex:           # PowerShell: also works on a PC without Git Bash
            return [{"type": "command", "shell": "powershell", "command": "& " + line.strip().replace("'", "''").replace('"', "'"), "timeout": 15}]
        return [{"type": "command", "command": line.strip(), "timeout": 15}]
    judge_it = call("codex" if codex else "claude")
    # Claude only: a changed Codex hooks file asks the user for trust again, and its edit tool has another shape.
    notice = [] if codex else [{"matcher": "Edit|Write|NotebookEdit|Bash|PowerShell",
                                "hooks": call("guard", '"%s/tools/hooks.py"' % Path(root).as_posix())}]
    return {"PreToolUse": notice + [{"matcher": "Bash|PowerShell", "hooks": judge_it}],
            "Stop": [{"hooks": call("stop", '"%s/tools/end_guard.py"' % Path(root).as_posix())}],
            "UserPromptSubmit": [{"hooks": call("route", '"%s/tools/task_route.py"' % Path(root).as_posix())}]}


def python_in(hooks):
    """The python our installed line already names, while it exists. The updater and the PC assistant run on different
    ones; swapping them would change the line and make Codex drop the user's trust."""
    for g in hooks.get("PreToolUse", []):
        for h in g.get("hooks", []):
            said = re.match(r"""(?:& )?['"]([^'"]+)['"]""", str(h.get("command")))
            if COPY in str(h.get("command")) and said and Path(said[1]).is_file():
                return said[1]
    return None


def install_book(book, root, repo=None, codex=False, tries=2):
    """Puts our hooks in Claude's settings.json or Codex's hooks.json and keeps everything else in it.
    Writes only what changed: Codex asks the user to trust a changed hook again."""
    book.parent.mkdir(exist_ok=True)
    try:
        old = book.read_bytes() if book.is_file() else None
        said = json.loads(old.decode("utf-8")) if old is not None else {}
        hooks = said.setdefault("hooks", {})
        for event, mine in book_entry(book.parent, root, codex, python_in(hooks)).items():
            others = []
            for g in hooks.get(event, []):          # only our own line goes: a group can hold somebody else's too
                left = [h for h in g.get("hooks", []) if not any(x in json.dumps(h) for x in (COPY, "end_guard.py", "task_route.py"))]
                if left or not g.get("hooks"):
                    others.append({**g, "hooks": left})
            hooks[event] = others + mine
    except (ValueError, AttributeError, TypeError):
        return "cannot be read; left alone: %s" % book
    done = "up to date"
    for f, data in ((book.parent / COPY, source_bytes(repo)), (book, json.dumps(said, indent=2).encode())):
        if not f.is_file() or f.read_bytes() != data:
            tmp = f.with_suffix(".%d.tmp" % os.getpid())
            tmp.write_bytes(data)
            if f == book and (book.read_bytes() if book.is_file() else None) != old:
                tmp.unlink()                        # the user or their app saved it meanwhile: start over
                if tries:
                    return install_book(book, root, repo, codex, tries - 1)
                return "changed while we wrote; left alone: %s" % book
            os.replace(tmp, f)
            done = "installed"
    return done


def install_others(root, repo=None, home=None):
    """Claude (chats opened in the folder above the repo) and Codex, when they are on this PC."""
    home, root = home or Path.home(), main_checkout(root)   # a task folder is temporary
    above, out = root.parent, {}
    if (home / ".claude").is_dir() and (above / "CLAUDE.md").is_file():
        out["Claude"] = install_book(above / ".claude" / "settings.json", root, repo)
    if (home / ".codex").is_dir():
        out["Codex"] = install_book(home / ".codex" / "hooks.json", root, repo, codex=True)
    return out


def state(home, root, repo=None):
    if not home.is_dir():
        return "Gemini is not on this PC"
    try:
        mine = _read(home / "hooks.json").get(NAME)
    except ValueError:
        return "hooks.json cannot be read"
    copy = home / COPY
    if not mine:
        return "not installed"
    same = (copy.is_file()
            and copy.read_bytes().replace(b"\r\n", b"\n") == source_bytes(repo).replace(b"\r\n", b"\n")
            and mine == entry(copy, root))
    return "installed" if same else "old"


def main_rules(root):
    """AI_RULES.md as it stands on main, whatever branch the folder is on; else the file itself."""
    r = subprocess.run(["git", "-C", str(root), "show", "origin/main:AI_RULES.md"], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    data = r.stdout if r.returncode == 0 and r.stdout.strip() else None
    if data is None and (Path(root) / "AI_RULES.md").is_file():
        data = (Path(root) / "AI_RULES.md").read_bytes()
    return (data or b"").decode("utf-8", "replace").replace("\r\n", "\n")


def claude_pointer(root):
    """Claude gets the hard rules plus the repo's CLAUDE.md. Importing that path means a file read inside the repo
    does not load the same rules a second time (AGENTS.md here was a second copy, about 19 KB per request)."""
    hard = (RULES % {"root": root.as_posix()}).replace("read %s/AI_RULES.md and" % root.as_posix(), "read the rules below and")
    return HEAD + "\n" + hard + "\n\n@%s/CLAUDE.md\n" % root.name


def parent_rules(root):
    """{file name: text} for the folder ABOVE the repo, which every AI opens. AGENTS.md carries the whole rule
    set: Codex and Gemini both load it. GEMINI.md only points at it (Gemini would pay for the text twice); CLAUDE.md
    imports the repo's own CLAUDE.md instead."""
    root = Path(root)
    return {"AGENTS.md": HEAD + "\n" + RULES % {"root": root.as_posix()} + "\n\n" + main_rules(root),
            "GEMINI.md": HEAD + "\nAll rules, for every AI, are in AGENTS.md in this folder. They are one set, kept equal to AI_RULES.md in the repo.\n",
            "CLAUDE.md": claude_pointer(root)}


def main_checkout(root):
    """A linked worktree (.git is a file) answers with the checkout it came from: a task folder is temporary."""
    if not (Path(root) / ".git").is_file():
        return Path(root)
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    common = Path(r.stdout.decode("utf-8", "replace").strip())
    return common.parent if r.returncode == 0 and common.name == ".git" else Path(root)


def write_parent(root, create=False):
    """Only replaces files that are ours (they start with HEAD's first line); the old ones are kept once.
    create: also write missing ones (the installer, whose root folder is ours)."""
    root = main_checkout(root)
    changed = []
    for name, text in parent_rules(root).items():
        f = root.parent / name
        if not f.is_file() and not create:
            continue
        if f.is_file() and not f.read_text(encoding="utf-8", errors="replace").startswith(HEAD.split("\n")[0]):
            continue
        if f.is_file() and f.read_bytes() == text.encode("utf-8"):
            continue
        keep = root / ".local" / "backup" / "parent_rules" / name
        if f.is_file() and not keep.exists():
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_bytes(f.read_bytes())
        f.write_bytes(text.encode("utf-8"))
        changed.append(name)
    return changed


def main_root():
    """The real checkout, also when this file runs from one of its worktrees."""
    here = main_checkout(Path(__file__).resolve().parent.parent).as_posix()
    return re.sub(r"/\.(claude/worktrees|staging)/.*$", "", here)


def main(argv):
    if argv[:1] == ["hook"]:
        try:
            got = answer(argv[1], json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}"), argv[2])
        except Exception as e:                                   # noqa: BLE001 - a broken guard must not stop Gemini
            print("mice guard: %s" % e, file=sys.stderr)
            got = {}
        if got:                                    # NO output = no opinion. {} reads as a refusal of the command (2026-12-04)
            print(json.dumps(got))
        return 0
    if argv[:1] in (["claude"], ["codex"]):       # their Bash and PowerShell calls
        try:
            got = tool_answer(json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}"), codex=argv[0] == "codex")
        except Exception as e:                                   # noqa: BLE001 - a broken guard must not stop them
            print("mice guard: %s" % e, file=sys.stderr)
            got = {}
        if got:
            print(json.dumps(got))
        return 0
    if argv[:1] in (["stop"], ["route"], ["guard"]):          # a script from the repo, or nothing when the repo is gone
        if len(argv) < 2 or not Path(argv[1]).is_file():
            return 0
        given = sys.stdin.buffer.read()
        try:                                       # Codex's hooks file is for every project: hold only ours
            where = str(json.loads(given.decode("utf-8") or "{}").get("cwd") or os.getcwd())
        except (ValueError, AttributeError):
            where = os.getcwd()
        if not OURS.search(where) or (argv[0] == "stop" and FRIENDS.search(where.replace("\\", "/"))):   # a friend's repo is never "push it"
            return 0
        # Read and hand on the pipes ourselves: a child with CREATE_NO_WINDOW and no pipes of its own gets a hidden
        # console on Windows and waits there for input that never comes (2026-12-27).
        more = {"route": ["hook", "prompt"], "guard": ["guard"]}.get(argv[0], [])
        try:
            r = subprocess.run([sys.executable, argv[1], *more], input=given, capture_output=True,
                               timeout=10 if more else None, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):   # it could not run or took too long: the chat goes on
            return 0
        sys.stderr.buffer.write(r.stderr)
        if not (more and r.returncode):            # half an answer from a failed advice script is not JSON
            sys.stdout.buffer.write(r.stdout)
        return 0 if more else r.returncode         # a failing advice hook must never refuse the prompt
    home, root = Path.home() / ".gemini" / "config", main_root()
    what = argv[0] if argv else "status"
    if what == "parent":                           # the git hooks call this after a pull and before a push
        write_parent(root)
    elif what == "install":
        print("Gemini guard: %s" % install(home, root))
        for who, said in install_others(root).items():
            print("%s guard: %s" % (who, said))
        print("Rules in the folder above the repo: %s" % (", ".join(write_parent(root)) or "up to date"))
    elif what == "remove":
        book = home / "hooks.json"
        rest = _read(book)
        rest.pop(NAME, None)
        book.write_text(json.dumps(rest, indent=2), encoding="utf-8")
        (home / COPY).unlink(missing_ok=True)
        print("Gemini guard: removed")
    else:
        print("Gemini guard: %s" % state(home, root))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
