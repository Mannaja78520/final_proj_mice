"""A fix that failed moves the task to a stronger AI, and that is written down and checked.

    python tools/handoff.py fail <task> --agent <you> --way "<what was tried>" --why "<why it failed>"
    python tools/handoff.py stronger <task> --agent <you> --by <the other AI> --how "<what it found>"

WHY (user 2026-12-21, asked again 2026-12-27 "is it in there or not"): "diagnose failures, change strategy or
escalate capability/effort" was only text. A chat that failed kept the same model, and nothing counted.
Every failed try is one line under `## Tried` in the task file, and it raises the task's Tier. The start of a
job, `queue` and `send` never go below that Tier again. With LIMIT tries open and no `Stronger` line after
them, `done`, `release --done` and QC (qc/checks/check_escalate.py) say no.
"""
import re
import subprocess
from collections import Counter
from pathlib import Path

import handoff_lease as L

ROOT = Path(__file__).resolve().parent.parent
SELF = "tools/escalate.py"
TASKS = "handoff/tasks/"
ENTRIES = "docs/changelog/entries/"
TIERS = ("simple", "normal", "hard", "architect")
LIMIT = 2                      # open failed tries before the work must change hands or strength
LEAST = 15                     # characters: "asked codex" says nothing about what is stronger now
LINE = re.compile(r"^- (Tried|Stronger) (\d{4}-\d\d-\d\d \d\d:\d\d(?::\d\d)?) (\S+) \((\w+)\): (.+)$", re.M)
FIX = ('python tools/handoff.py stronger <task> --agent <you> --by <the other AI> --how "<what it found>", after '
       'another AI really looked at it. python tools/ai_advisor.py writes it by itself')


def rank(tier):
    return TIERS.index(tier) if tier in TIERS else -1


def higher(a, b):
    return a if rank(a) >= rank(b) else b


def lines(text):
    """The (kind, time, ai, tier, words) lines of `## Tried`, in the order they were written."""
    m = re.search(r"^## Tried[ \t]*\n(.*?)(?=^## |\Z)", (text or "").replace("\r\n", "\n"), re.M | re.S)
    return [x.groups() for x in LINE.finditer(m.group(1))] if m else []


def still_open(found):
    """The failed tries after the last move to something stronger."""
    last = max((i for i, x in enumerate(found) if x[0] == "Stronger"), default=-1)
    return [x for x in found[last + 1:] if x[0] == "Tried"]


def open_tries(text):
    return still_open(lines(text))


def ever_failed(text):
    """Any failed try at all, also one a Stronger line closed: the next start keeps the higher effort."""
    return any(x[0] == "Tried" for x in lines(text))


def _add(text, line):
    eol = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    m = re.search(r"^## Tried[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if m:
        body = m.group(0).rstrip("\n") + "\n" + line + "\n"
        text = text[:m.start()] + body + ("\n" if text[m.end():] else "") + text[m.end():]
    else:
        text = text.rstrip("\n") + "\n\n## Tried\n" + line + "\n"
    return text.replace("\n", eol)


def _line(kind, now, ai, tier, words):
    return "- %s %s %s (%s): %s" % (kind, now.astimezone().strftime("%Y-%m-%d %H:%M:%S"), (ai or "ai").split()[0],
                                    tier if tier in TIERS else "normal", " ".join(words.split()))


def tier_of(text, default="normal"):
    tier = (L.fields(text).get("Tier") or "").strip().lower()
    return tier if tier in TIERS else default


def fail(text, ai, way, why, now, tier=""):
    """The task text with one more failed try, and a Tier above the one that failed."""
    was = tier if tier in TIERS else tier_of(text)
    text = _add(text, _line("Tried", now, ai, was, "%s - failed: %s" % (way, why)))
    up = TIERS[min(rank(was) + 1, len(TIERS) - 1)]
    if len(open_tries(text)) >= LIMIT:
        up = higher(up, "hard")
    return L.set_field(text, "Tier", higher(up, tier_of(text, "")))


def told(text, ai, way):
    """Is this very try the last open line already? `fail` and then `yield --failed-way` tell one failure twice."""
    tries, way = open_tries(text), " ".join(way.split())
    return bool(tries and tries[-1][2] == ai.split()[0] and tries[-1][4].startswith(way + " - failed: "))


def stronger(text, ai, how, now, tier=""):
    if len(" ".join(how.split())) < LEAST:
        raise ValueError("say who or what is stronger now, in %d characters or more" % LEAST)
    return _add(text, _line("Stronger", now, ai, tier if tier in TIERS else tier_of(text), how))


def keep_tier(text, tier):
    """The tier to start with: with a failed try open, never below the Tier that try raised."""
    return higher(tier, tier_of(text, "")) if open_tries(text) else tier


def better(text, ai, tier, registry, own=True):
    """Would `ai` at `tier` be another or a stronger mind than the one that failed last? True when nothing is open.
    `own`: the program picks the model by tier. In a chat a person opened, a Tier in a file changes no model, so
    there only another vendor counts."""
    found = lines(text)
    tries = still_open(found)
    if not tries:
        return True
    failed_ai, failed_tier = tries[-1][2], tries[-1][3]
    if not registry.same_vendor(failed_ai, ai):            # another vendor sees other things; hard is enough for that
        return bool(registry.resolve(ai)) and rank(tier) >= min(rank(failed_tier), rank("hard"))
    now_id, was_id = registry.resolve(ai), registry.resolve(failed_ai)
    # shortcut: a Tried line has no effort; the only Tried line ever is taken as a first try (first-try effort)
    was_first = sum(x[0] == "Tried" for x in found) == 1
    was = (registry.resolve_tier(was_id, failed_tier)[0], registry.launch_effort(was_id, failed_tier, not was_first))
    now = (registry.resolve_tier(now_id, tier)[0], registry.launch_effort(now_id, tier, True))
    return bool(own and rank(tier) >= rank(failed_tier) and was != now)   # same tier counts when the effort rose


def order(text, agents, tier, registry):
    """`agents` with those that count as stronger first; the others stay, so work runs when nothing else is free."""
    return sorted(agents, key=lambda ai: not better(text, ai, tier, registry))


def start_id(how, now):
    """The conversation id of a job the program starts. In local time, as the Tried lines: credit() compares the two."""
    return "%s-%s" % (how, now.astimezone().strftime("%Y%m%d%H%M%S"))


def credit(text, ai, registry, now):
    """The text with a Stronger line when the AI that holds the lease and works now is a stronger one. Called by its
    own `renew` / `release`: a process that only started may leave as "busy" before any model ran."""
    tries = open_tries(text)
    if not tries:
        return text
    tier = tier_of(text)
    own = re.match(r"(?:auto|send|resume)-(\d{12,14})", L.fields(text).get("Conversation") or "")
    if own and own.group(1).ljust(14, "0") < re.sub(r"\D", "", tries[-1][1]).ljust(14, "9"):
        return text                                        # started before the failure: still the one that failed
    if not better(text, ai, tier, registry, own):
        return text
    model, effort = (registry.resolve_tier(registry.resolve(ai), tier)[0], registry.launch_effort(registry.resolve(ai), tier, True)) if own else (None, None)
    how = "%s works on it now, model %s, effort %s" % (ai, model or "of its own chat", effort or "of its own chat")
    return stronger(text, ai, how, now, tier)


def blocked(text):
    """Why this task may not be called done; '' when it may."""
    tries = open_tries(text)
    return "" if len(tries) < LIMIT else (
        "%d tries failed and nothing stronger took over (last: %s). Then write it down: %s" % (len(tries), tries[-1][4][:120], FIX))


def task_of(branch, root=ROOT):
    """The one task file that names this branch, or None."""
    found = [p for p in sorted((Path(root) / TASKS).glob("*.md"))
             if branch and L.fields(p.read_text(encoding="utf-8", errors="replace")).get("Branch") == branch]
    return found[0] if len(found) == 1 else None


def _git(root, *args):
    p = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off"] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p.stdout if p.returncode == 0 else None


def branch_gap(root=ROOT, main="origin/main"):
    """Why this branch may not land: its failed tries, from every commit and the files on disk, so that deleting
    a line or the task file does not hide one. '' when fine or when the branch is older than this check."""
    import changelog
    root = Path(root)
    base = (_git(root, "merge-base", main, "HEAD") or "").strip()
    if not base:
        return ""
    if re.search(r"^batch: #\d", _git(root, "log", "--first-parent", "--merges", "--format=%s", base + "..HEAD") or "", re.M):
        return ""              # built by tools/batch_land.py; each pull request was judged alone
    commits = (_git(root, "rev-list", "--reverse", "--topo-order", "--parents", base + "..HEAD") or "").splitlines()
    if _git(root, "cat-file", "-e", (commits[0].split()[0] + "^" if commits else base) + ":" + SELF) is None:
        return ""
    new = []                   # (task file, line) this branch wrote, oldest first. One branch is one task: a renamed
                               # task file keeps its tries, and tries that main has already are not new in it
    old = [x.groups() for x in LINE.finditer(_git(root, "grep", "--no-line-number", "--no-column", "--no-color", "-h", "-E", r"^- (Tried|Stronger) ", base, "--", TASKS) or "")]

    def at(sha, name):
        return lines(_git(root, "show", "%s:%s" % (sha, name)) or "")

    def take(name, found, parents=()):
        known = Counter(old + [x for _, x in new])
        for sha in parents:                                # a merge: what main or the other side wrote is not new here
            known |= Counter(at(sha, name))
        for x in found:                                    # the same words twice in one second are still two tries
            if known[x]:
                known[x] -= 1
            else:
                new.append((name, x))

    for sha, *parents in map(str.split, commits):          # -c: of a merge only the files that differ from every parent
        for name in (_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-c", sha, "--", TASKS) or "").splitlines():
            take(name, at(sha, name), parents if len(parents) > 1 else ())
    dirty = (_git(root, "diff", "--name-only", "HEAD", "--", TASKS) or "") + (
        _git(root, "ls-files", "--others", "--exclude-standard", "--", TASKS) or "")
    for name in dirty.splitlines():
        if (root / name).is_file():
            take(name, lines((root / name).read_text(encoding="utf-8", errors="replace")))
    tries = still_open([x for _, x in new])
    if len(tries) >= LIMIT:
        return "%s: %d tries failed and nothing stronger took over (last: %s). %s" % (new[-1][0], len(tries), tries[-1][4][:120], FIX)
    entries = (_git(root, "diff", "--name-only", "--diff-filter=A", base, "--", ENTRIES) or "") + (
        _git(root, "ls-files", "--others", "--exclude-standard", "--", ENTRIES) or "")
    before = set()
    for name in entries.splitlines():
        if (root / name).is_file():
            before |= set(changelog.fixed_before((root / name).read_text(encoding="utf-8", errors="replace"))[0])
    told = set(re.findall(r"#(\d+)", " ".join(x[4] for _, x in new if x[0] == "Tried")))
    missing = sorted(before - told, key=int)
    if missing:                # one count: an earlier fix that did not hold is a failed try of this task too
        return ("the change log says #%s did not hold, but no failed try says so. Write each one down: python tools/handoff.py "
                'fail <task> --agent <you> --way "#%s <what it did>" --why "<what still went wrong>"' % (", #".join(missing), missing[0]))
    return ""
