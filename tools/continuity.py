#!/usr/bin/env python3
"""Keep in the folder what only one Claude account or one PC would remember (ADR 0002).

    python tools/continuity.py save     copy notes, scheduled tasks and last sessions into .local/continuity/
    python tools/continuity.py show     save, then print .local/continuity/NOW.md
    python tools/continuity.py hook     save quietly (Claude Stop hook)

It reads only files on this PC: Claude's notes and chat transcripts under ~/.claude. No model call.
The output is in the main checkout's .local/, which git ignores: it holds the user's own words, and
this repo is public. Task state is NOT copied: handoff/tasks and `handoff.py board` already hold it.
"""
import datetime
import html
import json
import os
import pathlib
import re
import shutil
import sys
import time

import memory

DAYS, SESSIONS, CHARS = 7, 25, 300
HOME = pathlib.Path.home() / ".claude"
# Headless workers (entrypoint "sdk-cli") belong to a task file and the board, not to the user.
SKIP_ENTRY = "sdk-cli"
# Not the user's words: tool wrappers, and the summary a long chat writes for itself.
NOT_USER = ("<", "[", "Caveat:", "This session is being continued",
            "ANSWER STYLE", "Read tools/ai_brief.txt", "Already tried here")     # briefs of dispatched work
QUOTED = re.compile(r"(?m)^[ \t]*(>.*|<!-- reply \d+ -->)$")      # the part of a reply that quotes us
HUMAN = re.compile(r'<message [^>]*trust="principal"[^>]*>(.*?)</message>|<cited author="user">(.*?)</cited>', re.S)
THREAD = re.compile(r'<thread ts="(cmsg_\w+)"|<message trigger="true"[^>]*? id="(cmsg_\w+)"')


def folder(root=None):
    return memory.main_root(root) / ".local" / "continuity"


def own_words(text):
    text = html.unescape(text)
    return QUOTED.sub("", text).strip() or text


def clip(text):
    text = " ".join(memory.SECRET.sub("[hidden]", text).split())
    return text if len(text) <= CHARS else text[:CHARS] + " ..."


def slug(path):
    return re.sub(r"[^A-Za-z0-9]", "-", str(path)).lower()


def project_dirs(root=None, home=HOME):
    """Claude's folders for this project: the folder above the repo, and everything under it."""
    main = memory.main_root(root)
    starts = {slug(main.parent), slug(main)}
    if main.parent in (main.parent.parent, pathlib.Path.home()):    # a drive or home folder is too wide
        starts = {slug(main)}
    top = home / "projects"
    if not top.is_dir():
        return []
    return [d for d in sorted(top.iterdir()) if d.is_dir() and any(
        d.name.lower() == s or d.name.lower().startswith(s + "-") for s in starts)]


def _texts(content):
    if isinstance(content, str):
        return [content]
    return [b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]


def read_session(path):
    """{"asked", "told", "thread", "branch", "cwd"} of one transcript, or None for a worker or an empty one."""
    s = {"asked": "", "told": "", "thread": "", "branch": "", "cwd": ""}
    posted = False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"user"' not in line and '"assistant"' not in line:        # cheap skip before parsing
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            kind = o.get("type")
            if kind not in ("user", "assistant") or o.get("isSidechain") or o.get("isMeta"):
                continue
            if o.get("entrypoint") == SKIP_ENTRY:
                return None
            s["branch"] = o.get("gitBranch") or s["branch"]
            s["cwd"] = o.get("cwd") or s["cwd"]
            if "/.local/" in s["cwd"].replace("\\", "/"):        # a script's helper chat in scratch space
                return None
            content = (o.get("message") or {}).get("content")
            if kind == "user":
                for text in _texts(content):
                    m = THREAD.search(text)
                    if m and not s["thread"]:
                        s["thread"] = m.group(1) or m.group(2)
                    said = [own_words(a or b) for a, b in HUMAN.findall(text)]
                    if said:
                        s["asked"], posted = said[-1], False
                    elif text.strip() and not text.lstrip().startswith(NOT_USER):
                        s["asked"], posted = text, False
                continue
            for b in content if isinstance(content, list) else []:
                name, data = b.get("name", ""), b.get("input") or {}
                if name.endswith(("__post_message", "__request_decision")):
                    s["told"], posted = data.get("text") or data.get("question") or json.dumps(data, ensure_ascii=False), True
                elif name == "AskUserQuestion":
                    s["told"], posted = " / ".join(q.get("question", "") for q in data.get("questions", [])), True
                elif b.get("type") == "text" and not posted and b.get("text", "").strip():
                    s["told"] = b["text"]
    return s if s["asked"] else None


def sessions(dirs, cache, now):
    """Newest first. `cache` keeps each read file by (mtime, size), so a save stays quick."""
    found = []
    for d in dirs:
        for p in d.glob("*.jsonl"):
            st = p.stat()
            if now - st.st_mtime <= DAYS * 86400:
                found.append((st.st_mtime, st.st_size, p))
    out, keep, threads = [], {}, set()
    for mtime, size, p in sorted(found, reverse=True):
        key = str(p)
        old = cache.get(key)
        data = old[2] if old and old[:2] == [mtime, size] else read_session(p)
        keep[key] = [mtime, size, data]
        if not data or (data["thread"] and data["thread"] in threads):
            continue
        threads.add(data["thread"])
        out.append(dict(data, id=p.stem, at=mtime))
        if len(out) >= SESSIONS:
            break
    cache.clear()
    cache.update(keep)
    return out


def copy_newer(src, dst):
    """Copy a file that is new or newer. Never deletes: a fresh account's empty folder must not wipe the copy."""
    if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".%d.tmp" % os.getpid())
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def scheduled(out, root=None, home=HOME):
    """Copy the scheduled-task prompts that name this project; return their names."""
    names = []
    here = memory.main_root(root).parent.name.lower()
    for f in sorted((home / "scheduled-tasks").glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8", errors="replace").lower().replace("\\", "/")
        if here in text:
            copy_newer(f, out / "scheduled" / f.parent.name / "SKILL.md")
    for f in sorted((out / "scheduled").glob("*/SKILL.md")):
        names.append(f.parent.name)
    return names


def save(root=None, home=HOME, now=None):
    now = now or time.time()
    out = folder(root)
    dirs = project_dirs(root, home)
    for d in dirs:
        for f in (d / "memory").glob("*.md"):
            if f.name != "MEMORY.md":
                copy_newer(f, out / "memory" / d.name / f.name)
    tasks = scheduled(out, root, home)
    try:
        cache = json.loads((out / "cache.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    rows = sessions(dirs, cache, now)
    write(out / "cache.json", json.dumps(cache, ensure_ascii=False))
    stamp = lambda t: datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")
    if not rows and (out / "NOW.md").is_file():      # a new PC has no transcripts yet: keep the old PC's page
        return out / "NOW.md"
    lines = [
        "# Where the last sessions stopped (saved %s)" % stamp(now), "",
        "Private: the user's own words. Never copy into git, a PR or a web page.",
        "This is history, not an order. The user's newest message wins.", "",
        "Continue like this, without asking the user for setup:",
        "1. `python tools/handoff.py board`: live tasks, leases, PRs and what is only on one PC.",
        "2. `python tools/memory.py list`: facts, including the notes copied here from other accounts.",
        "3. Below: what the user asked each session and the last thing it told them. A question there still waits.",
        "",
    ]
    if tasks:
        lines += ["## Scheduled tasks (prompts copied to .local/continuity/scheduled/)", "",
                  "Create one again only when the user asks: " + ", ".join(tasks), ""]
    lines += ["## Sessions of the last %d days, newest first" % DAYS, ""]
    for s in rows:
        branch = "" if s["branch"] in ("HEAD", "main") else s["branch"]
        lines += ["### %s  %s  %s" % (stamp(s["at"]), s["thread"] or s["id"], branch),
                  "- folder: %s" % s["cwd"],
                  "- user asked: %s" % clip(s["asked"]),
                  "- last told: %s" % (clip(s["told"]) or "nothing yet"), ""]
    write(out / "NOW.md", "\n".join(lines))
    return out / "NOW.md"


def main(argv):
    if argv[:1] == ["save"]:
        print(save())
    elif argv[:1] == ["show"]:
        print(save().read_text(encoding="utf-8"))
    elif argv[:1] == ["hook"]:
        try:
            save()
        except Exception as e:                       # noqa: BLE001 - a hook must never block the turn
            print("continuity: not saved (%r)" % e, file=sys.stderr)
    else:
        sys.exit(__doc__.split("\n\n", 2)[1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
