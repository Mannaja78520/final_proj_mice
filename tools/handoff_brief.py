"""Compact, lossless handoff brief for any task: task state + matched memory + subsystem checks."""
import pathlib
import re

import handoff_lease as L
import memory as M
import systems as S

SECTIONS = (
    "Next",
    "Blocked",
    "Facts found",
    "Tried before",
    "Requirements and decisions",
    "Goal",
    "File status",
    "Doing now",
)


def _sections(text):
    out = {}
    cur = None
    buf = []
    for line in text.splitlines():
        if line.startswith("## "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip()
            cur = line[3:].strip()
            buf = []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip()
    return out


def _extract_paths(text, secs):
    paths = []
    seen = set()
    fs = secs.get("File status", "")
    for line in fs.splitlines():
        if not line.startswith("|") or line.startswith("| File ") or line.startswith("|---"):
            continue
        cell = line.split("|")[1].strip().strip("`")
        if cell and cell.strip("-") and cell not in ("-", "(none)") and cell not in seen:
            seen.add(cell)
            paths.append(cell)
    for m in M.PATHISH.finditer(text):
        p = m.group(0).strip("`'\",.:;()")
        if "/" in p and not p.startswith("http") and "<" not in p and ">" not in p and p not in seen:
            seen.add(p)
            paths.append(p)
    return paths


def _match_memories(text, paths, limit=3):
    words = {w.lower() for w in re.findall(r"[a-zA-Z0-9_-]{4,}", text)}
    path_set = {p.lower() for p in paths}
    scored = []
    for mp in M.files():
        try:
            slug, desc, _kind = M.parse(mp)
            body = mp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        score = 0
        low = body.lower()
        for p in path_set:
            if p in low or pathlib.Path(p).name in low:
                score += 5
        mem_words = {w.lower() for w in re.findall(r"[a-zA-Z0-9_-]{4,}", slug + " " + desc)}
        score += len(words & mem_words)
        if score > 0:
            scored.append((score, slug, desc))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [(slug, desc) for _, slug, desc in scored[:limit]]


def _match_systems(root, paths, limit=3):
    try:
        reg = S.load()
    except Exception:
        return []
    seen = set()
    out = []
    for p in paths:
        sid = S.owner(p, reg)
        if sid and sid not in seen:
            seen.add(sid)
            chk = S.checks_for(sid, root, reg)
            out.append((sid, "docs/systems/%s.md" % sid, chk))
            if len(out) >= limit:
                break
    return out


def worked_advice(root, text):
    """What was tried before on the files and subsystems this task names (tools/worked.py); "" when nothing, or
    when the store cannot be read (advice never stops the command it is shown in)."""
    try:
        import worked
        paths = _extract_paths(text, _sections(text))
        systems = [sid for sid, _hdr, _chk in _match_systems(root, paths)]
        return worked.advice(root, paths, systems=systems)
    except Exception as e:                                                       # noqa: BLE001
        return "worked memory not read: %s" % e


_FACT_STAMP_RE = re.compile(r"^\s*[-*]?\s*(20\d\d-\d\d-\d\d(?:[ T]\d\d:\d\d(?::\d\d)?)?)\b")


def _clip_section(sec, val, budget=450):
    """Sanitize secrets and clip section text; keep the newest bullets of Facts found so resume evidence survives."""
    from limitwatch.activity import SECRET_RE, USER_PATH_RE, redact_text

    cleaned = [redact_text(ln, max_len=360) if any(p.search(ln) for p in (M.SECRET, SECRET_RE, USER_PATH_RE)) else ln
               for ln in val.splitlines()]
    if sec == "File status":
        return "\n".join(cleaned[:10])
    joined = "\n".join(cleaned).strip()
    if len(joined) <= budget:
        return joined
    if sec == "Facts found":
        stamps = [(i, m.group(1)) for i, ln in enumerate(cleaned) if (m := _FACT_STAMP_RE.match(ln))]
        newest_first = (
            stamps[0][1] > stamps[-1][1]
            if len(stamps) >= 2
            else (bool(stamps) and stamps[0][0] == 0 and len(cleaned) > 1)
        )
        kept = []
        used = 0
        for ln in (cleaned if newest_first else reversed(cleaned)):
            cost = len(ln) + (1 if kept else 0)
            if kept and used + cost > budget - 18:
                break
            kept.append(ln[: max(40, budget - 18)])
            used += cost
        if newest_first:
            return "\n".join(kept) + "\n...(earlier facts)"
        kept.reverse()
        return "...(earlier facts)\n" + "\n".join(kept)
    return joined[: budget - 3].rstrip() + "..."


def build_task_brief(root, task_path, max_chars=2400):
    """Build a compact Markdown brief combining task state, matched memories, and subsystem checks."""
    root = pathlib.Path(root)
    task_path = pathlib.Path(task_path)
    text = task_path.read_text(encoding="utf-8", errors="replace")
    fields = L.fields(text)
    secs = _sections(text)
    paths = _extract_paths(text, secs)

    lines = ["# Brief: %s" % task_path.stem]
    title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")
    if title:
        lines.append("Title: %s" % title)
    meta = []
    for k in ("Status", "Branch", "Tier", "After", "Parent", "Queue"):
        v = fields.get(k, "").strip()
        if v and v != "-":
            meta.append("%s=%s" % (k, v))
    if meta:
        lines.append("Meta: " + " | ".join(meta))

    facts_budget = max(450, min(1100, max_chars // 3))
    for sec in SECTIONS:
        val = worked_advice(root, text) if sec == "Tried before" else secs.get(sec, "").strip()
        if not val or val in ("-", "_none_", "(none)"):
            continue
        budget = {"Facts found": facts_budget, "Tried before": 240}.get(sec, 450)
        val = _clip_section(sec, val, budget=budget)
        lines.append("\n## %s\n%s" % (sec, val))

    mems = _match_memories(text, paths)
    if mems:
        lines.append("\n## Relevant memory")
        for slug, desc in mems:
            lines.append("- `%s`: %s" % (slug, desc))

    syss = _match_systems(root, paths)
    if syss:
        lines.append("\n## Subsystems & checks")
        for sid, hdr, chk in syss:
            line = "- `%s` (%s)" % (sid, hdr)
            if chk:
                shown = ", ".join(chk[:5]) + (" (+%d)" % (len(chk) - 5) if len(chk) > 5 else "")
                line += " -> `%s`" % shown
            lines.append(line)

    out = "\n".join(lines).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 15].rstrip() + "\n...(truncated)"
    return out


def write_brief_file(root, task_name, brief_text):
    """Write the brief under .local/ai_watch/briefs/ and return its repo-relative path."""
    rel = pathlib.Path(".local") / "ai_watch" / "briefs" / ("%s.md" % task_name)
    target = pathlib.Path(root) / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(brief_text + "\n", encoding="utf-8")
    return rel.as_posix()
