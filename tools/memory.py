"""Shared memory for every AI (Claude, Codex/GPT, Gemini): handoff/memory/.

    python tools/memory.py list                       the index (read this first)
    python tools/memory.py add <slug> "<one line>" <type> "<body>"   write or replace one fact
    python tools/memory.py add --pc <slug> "<one line>" <type> "<body>"   same, but kept on this PC only
    python tools/memory.py index                      rebuild MEMORY.md from the files
    python tools/memory.py check                      validate (QC runs this)
    python tools/memory.py stale                      paths a memory names that no longer exist

WHY (user 2026-11-20): each AI had its own memory (Claude's lives in the cloud,
GPT and Gemini had none), so a fact told to one was lost to the others. The
post the user shared (Thai Type Coding, 2026) says the same: turn the tool's
auto memory off, write the memory yourself as plain files and keep it tidy.
Plain Markdown in the repo is the one format all three read.
The repo is PUBLIC: no keys, passwords, personal data, friend code (check refuses
the obvious ones). One fact per file, under 4 KB, so a recall never truncates.
A fact with private data (addresses, device ids, personal paths) goes on this PC only: `add --pc`
writes it under .local/ of the main checkout, which git ignores. `list` shows those too, and the
notes Claude saved by itself, so every AI on this PC reads the same facts (user 2026-12-23).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEM = ROOT / "handoff" / "memory"
INDEX = MEM / "MEMORY.md"
PC_NOTES = pathlib.Path(".local") / "shared_memory"
CLAUDE_NOTES = pathlib.Path.home() / ".claude" / "projects"
TYPES = ("user", "feedback", "project", "reference")
MAX_BYTES = 4096
HEAD = re.compile(r"\A---\nname: (.+)\ndescription: (.+)\nmetadata:\n  type: (\w+)\n---\n", re.M)
# Shapes of secrets that must never reach a public repo (the list is data: add a line).
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY|[\w.+-]+@[\w-]+\.(com|net|org)\b)")


def files(folder=None):
    return sorted(p for p in (folder or MEM).glob("*.md") if p.name != "MEMORY.md")


def main_root(root=None):
    """The main checkout, so that every worktree on this PC shares one folder of PC notes."""
    root = root or ROOT
    if not (root / ".git").exists():
        return root
    from limitwatch.worktrees import main_worktree
    return main_worktree(root)


def pc_folders(root=None):
    """Folders on this PC with notes that never go to git: the shared one, then Claude's own."""
    main = main_root(root)
    names = [re.sub(r"[^A-Za-z0-9]", "-", str(p)) for p in (main.parent, main)]
    # The last ones are copies made by tools/continuity.py: they travel with the folder (ADR 0002).
    copies = sorted((main / ".local" / "continuity" / "memory").glob("*"))
    return [d for d in [main / PC_NOTES] + [CLAUDE_NOTES / n / "memory" for n in names] + copies
            if d.is_dir() and files(d)]


def pc_notes(root=None):
    """(folder, notes) of this PC, each note name once: a live folder wins over its copy."""
    seen, out = set(), []
    for folder in pc_folders(root):
        new = [p for p in files(folder) if p.name not in seen]
        seen.update(p.name for p in new)
        if new:
            out.append((folder, new))
    return out


def pc_index(root=None):
    """The PC-only notes as index lines, folder by folder; "" when this PC has none."""
    rows = []
    for folder, notes in pc_notes(root):
        rows += ["", "In %s :" % folder]
        for p in notes:
            text = p.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"(?m)^description: *(.+)$", text)
            rows.append("- %s: %s" % (p.name, m.group(1).strip().strip('"') if m else "(no description)"))
    if not rows:
        return ""
    return "\n".join(["## On this PC only", "", "Never copy these into git, a PR or a web page."] + rows) + "\n"


def parse(path):
    m = HEAD.match(path.read_text(encoding="utf-8"))
    return (m.group(1), m.group(2), m.group(3)) if m else None


def write(path, text):
    path.write_bytes(text.encode("utf-8"))   # LF on Windows too (CLAUDE.md)


def build_index():
    rows = ["# Shared memory (Claude, GPT, Gemini)", "",
            "Read this index, open only the files that match your task. Add a fact with",
            "`python tools/memory.py add ...`. Public repo: no secrets or personal data.", ""]
    for kind in TYPES:
        items = [(p, parse(p)) for p in files()]
        items = [(p, h) for p, h in items if h and h[2] == kind]
        if items:
            rows += ["## " + kind, ""]
            rows += ["- [%s](%s): %s" % (h[0], p.name, h[1]) for p, h in items]
            rows.append("")
    return "\n".join(rows)


def cmd_index():
    write(INDEX, build_index())
    print("wrote", INDEX.name)


def cmd_add(slug, desc, kind, body, pc=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug) or kind not in TYPES:
        sys.exit("slug: kebab-case; type: " + "|".join(TYPES))
    text = "---\nname: %s\ndescription: %s\nmetadata:\n  type: %s\n---\n\n%s\n" % (slug, desc, kind, body)
    if pc:
        folder = main_root() / PC_NOTES
        folder.mkdir(parents=True, exist_ok=True)
        write(folder / (slug + ".md"), text)
        return print("wrote", slug, "on this PC only")
    MEM.mkdir(parents=True, exist_ok=True)
    write(MEM / (slug + ".md"), text)
    cmd_index()


def problems():
    out = []
    for p in files():
        raw = p.read_bytes()
        h = parse(p)
        if not h:
            out.append("%s: missing name/description/type header" % p.name)
            continue
        if h[0] != p.stem:
            out.append("%s: name '%s' must equal the file name" % (p.name, h[0]))
        if h[2] not in TYPES:
            out.append("%s: type '%s' not in %s" % (p.name, h[2], TYPES))
        if len(raw) > MAX_BYTES:
            out.append("%s: %d bytes, split it (max %d)" % (p.name, len(raw), MAX_BYTES))
        if SECRET.search(raw.decode("utf-8", "replace")):
            out.append("%s: looks like a key or an e-mail; the repo is public" % p.name)
    if not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != build_index():
        out.append("MEMORY.md is stale: run python tools/memory.py index")
    return out


PATHISH = re.compile(r"`((?:[\w.-]+/)*[\w.-]+(?:\.[a-z]{1,5}|/))`")


def stale():
    """Repo paths named in backticks that are gone: the memory is probably out of date.
    Report only (user 2026-11-20: a person or the AI decides what to prune)."""
    out = []
    for p in files():
        for ref in sorted(set(PATHISH.findall(p.read_text(encoding="utf-8")))):
            if "*" in ref or ref.startswith(("python", "http")):
                continue
            if not (ROOT / ref).exists():
                out.append("%s names %s, which does not exist" % (p.name, ref))
    return out


def main(argv):
    if argv[:1] == ["list"]:
        print(INDEX.read_text(encoding="utf-8") if INDEX.is_file() else "no memory yet")
        try:                        # every AI runs `list` first, in any folder: keep the copy fresh here
            import continuity
            page = continuity.save()
            print(pc_index())
            print("Where the last sessions stopped, and how to continue them: %s" % page)
        except Exception as e:      # noqa: BLE001 - the list must still print
            print(pc_index())
            print("continuity: not saved (%r)" % e)
    elif argv[:1] == ["index"]:
        cmd_index()
    elif argv[:2] == ["add", "--pc"] and len(argv) == 6:
        cmd_add(*argv[2:], pc=True)
    elif argv[:1] == ["add"] and len(argv) == 5:
        cmd_add(*argv[1:])
    elif argv[:1] == ["check"]:
        bad = problems()
        print("\n".join(bad) or "memory ok")
        sys.exit(1 if bad else 0)
    elif argv[:1] == ["stale"]:
        gone = stale()
        print("\n".join(gone) or "no stale paths")
        sys.exit(1 if gone else 0)
    else:
        sys.exit(__doc__.split("\n\n", 2)[1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
