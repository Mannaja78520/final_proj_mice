"""Turn one app of this repo into a standalone repo tree: `python tools/split_app.py <app-id> <out-dir>`.

User 2026-12-10: every app in its own repo that has everything (AI rules, code map, lang, Help, lock
file, QC) and still works alone and through the hub. The list of apps and their folders is DATA in
config/split_apps.json; the file templates are in tools/split_template/. The tree is written to
<out-dir> (must be empty or new) - creating the GitHub repo and pushing it is a separate step.

    python tools/split_app.py ai-status _out/split/mice-app-ai-status
    python tools/split_app.py --list           apps, repos, waves

What lands in the new repo: the app's files at the root, mice-app.json (the hub's own file name for
an app folder: main_python/extensions.py), mice-core.lock.json (pinned runtime commit), run_alone.py,
CLAUDE.md/AGENTS.md/GEMINI.md (the app's rules on top, this repo's full shared rule file of the same name
below: user 2026-12-10, PR #1 of each split repo) + AI_RULES.md, CODE_MAP.md (tools/code_map_for.py),
qc/run_qc.py, README, CHANGELOG, and .mice-split.json (every file this build wrote + its sha256, so
tools/publish_split.py --update can tell the repo's OWN files from ours and never deletes them).
History is not copied (fresh repo); `git log -- apps/<id>` here keeps the old history.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
sys.path.insert(0, str(HERE))
import code_map_for  # noqa: E402

TEMPLATE = HERE / "split_template"
RULE_FILES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")
SHARED_RULES = ("AI_RULES.md", "docs/ai_rules/packs/task_work.md")     # the shared rule files, copied as they are
RULE_SPLIT = "\n\n---\n\n"           # app rules above, this repo's shared rule file of the same name below
SHARED_RECORD = ".agents/mice-shared.json"  # what tools/share_rules.py wrote there
SPLIT_MANIFEST = ".mice-split.json"  # what the build wrote; read by publish_split.update()


def load_json(path):
    """Our config files allow // comment lines."""
    text = "\n".join(l for l in Path(path).read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("//"))
    return json.loads(text)


def tracked(prefix):
    out = subprocess.run(["git", "-C", str(CODE), "ls-files", "-co", "--exclude-standard", prefix], capture_output=True, text=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    return out.splitlines()


def core_ref():
    """The commit the new repo's runtime is pinned to: this repo's origin/main (it must exist on GitHub)."""
    subprocess.run(["git", "-C", str(CODE), "fetch", "-q", "origin", "main"], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    r = subprocess.run(["git", "-C", str(CODE), "rev-parse", "origin/main"], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.strip() if r.returncode == 0 else subprocess.check_output(["git", "-C", str(CODE), "rev-parse", "HEAD"], text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).strip()


def copy_sources(entry, out):
    """App folder content goes to the root; other paths (nong/, config files) keep their path."""
    for src in entry["from"]:
        for f in tracked(src):
            rel = f[len(src):] if src.startswith("apps/") and src.endswith("/") else f
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CODE / f, dst)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def manifest(app_id, out):
    """mice-app.json from the app's own app.json (same fields, plus id/kind/entry)."""
    f = out / "app.json"
    meta = load_json(f) if f.exists() else {}
    meta = {"id": app_id, "kind": "app", "entry": "index.html", **meta}
    meta.setdefault("name", app_id)
    write(out / "mice-app.json", json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    if f.exists():
        f.unlink()
    return meta


def app_rules(app_id, name):
    """The hand-written half of this app's system header (rules, traps, `Do not change without the user`):
    the generated file list below its marker is dropped because its paths are not this repo's."""
    import systems
    owner = next((s["id"] for s in systems.load()["systems"] if any(f.startswith("apps/%s/" % app_id) for f in s["files"])), None)
    page = CODE / "docs" / "systems" / ("%s.md" % owner) if owner else None
    text = page.read_text(encoding="utf-8").split(systems.MARK)[0].rstrip() if page and page.exists() else "# %s" % name
    if "Do not change without the user" not in text:
        text += "\n\n## Do not change without the user\n\n- (nothing locked yet - everything is editable; the user will say what to lock)"
    return text + "\n"


def rule_file(name, app_id, app_name, core_repo, split_on, template, shared):
    """The text of one rule file (CLAUDE.md, AGENTS.md or GEMINI.md) of a split repo. Used by build() and by
    tools/share_rules.py, so a new repo and a later update write the same bytes."""
    return ("<!-- generated by MICE tools/split_app.py from tools/split_template/RULES.md + MICE %s; "
            "edit docs/ai_rules/local.md for this repo's own rules -->\n" % name
            + template.format(name=app_name, id=app_id, core_repo=core_repo, date=split_on)
            + (RULE_SPLIT + shared.strip() + "\n" if shared else ""))


def build(app_id, out):
    cfg = load_json(CODE / "config" / "split_apps.json")
    entry = cfg["apps"].get(app_id)
    if not entry:
        raise SystemExit("no app %r in config/split_apps.json" % app_id)
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("%s is not empty" % out)
    out.mkdir(parents=True, exist_ok=True)
    copy_sources(entry, out)
    meta = manifest(app_id, out)
    if entry["from"][0].startswith("apps/") and not all((out / "help" / (l + ".html")).exists() for l in ("th", "en", "zh", "ja")):
        raise SystemExit("%s has no own Help in 4 languages (apps/%s/help): write it first - every repo carries its own Help" % (app_id, app_id))
    core = {"repo": cfg["core"]["repo"], "ref": core_ref(), "paths": cfg["core"]["paths"]}
    write(out / "mice-core.lock.json", json.dumps(core, indent=2) + "\n")
    split_on = entry.get("split_on") or date.today().isoformat()     # the day it left this repo, not today: a rebuild must match
    template = (TEMPLATE / "RULES.md").read_text(encoding="utf-8")
    for name in RULE_FILES:
        shared = CODE / name
        write(out / name, rule_file(name, app_id, meta["name"], core["repo"], split_on, template,
                                    shared.read_text(encoding="utf-8") if shared.exists() else ""))
    for name in SHARED_RULES:
        write(out / name, (CODE / name).read_text(encoding="utf-8"))
    write(out / "docs" / "APP_RULES.md", app_rules(app_id, meta["name"]))
    shutil.copyfile(TEMPLATE / "run_alone.py", out / "run_alone.py")
    write(out / "qc" / "run_qc.py", (TEMPLATE / "run_qc.py").read_text(encoding="utf-8"))
    for wf in ("qc.yml", "auto-merge.yml"):
        write(out / ".github" / "workflows" / wf, (TEMPLATE / ".github" / "workflows" / wf).read_text(encoding="utf-8"))
    write(out / ".gitignore", ".core/\n__pycache__/\n*.local.json\n*.pyc\n*.db\n*.sqlite*\n*.npy\n*.onnx\n*.bin\n*.env\n")
    write(out / "CHANGELOG.md", "# Changelog\n\n- %s: split from %s (apps/%s) with its history in that repo.\n" % (date.today().isoformat(), core["repo"], app_id))
    write(out / "README.md", "# %s\n\n%s\n\nRun alone: `python run_alone.py` (fetches the pinned runtime once). Through the hub: the MICE installer clones this repo and the hub serves it.\nQC: `python qc/run_qc.py`. Rules for AIs: `CLAUDE.md`. Where things are: `CODE_MAP.md`.\n" % (meta["name"], meta.get("blurb", "")))
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=out, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    subprocess.run(["git", "add", "-A"], cwd=out, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    code_map_for.build(out, meta["name"])
    subprocess.run(["git", "add", "CODE_MAP.md"], cwd=out, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))     # written from the staged list, so staged after
    write_manifest(out, app_id, core)
    subprocess.run(["git", "add", SPLIT_MANIFEST], cwd=out, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return out


def sha(path):
    """SHA-256 of a file; text files normalise CRLF->LF so Windows and Linux syncs hash the same."""
    data = Path(path).read_bytes()
    if b"\x00" not in data:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def built_files(out):
    """Every file of a built tree, as repo paths (the manifest itself and .git left out)."""
    out = Path(out)
    return sorted(p.relative_to(out).as_posix() for p in out.rglob("*")
                  if p.is_file() and ".git" not in p.relative_to(out).parts and p.name != SPLIT_MANIFEST)


def write_manifest(out, app_id, core):
    files = {f: sha(Path(out) / f) for f in built_files(out)}
    write(Path(out) / SPLIT_MANIFEST, json.dumps({"app": app_id, "from": core["repo"], "core_ref": core["ref"],
                                                  "files": files}, indent=1, sort_keys=True) + "\n")


def main(argv):
    if argv[:1] == ["--list"]:
        for k, v in sorted(load_json(CODE / "config" / "split_apps.json")["apps"].items(), key=lambda kv: kv[1]["wave"]):
            print("wave %d  %-10s -> %s%s" % (v["wave"], k, v["repo"], "  TODO: " + v["todo"] if v.get("todo") else ""))
        return 0
    if len(argv) != 2:
        raise SystemExit(__doc__)
    print("wrote", build(*argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
