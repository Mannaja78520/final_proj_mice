"""Compare the Gemini model ids in our config with what `agy models` offers now, and write a short report.

Why (user 2026-12-19): Google adds and removes models without notice (Argon was removed 2026-12-11, Helium
appeared 2026-12-18). Nobody noticed until a job broke. This check runs once a day and tells us early.

  python tools/check_models.py            check now, print the report, write .local/model_check.md
  python tools/check_models.py --quiet    print only when something is wrong (for the daily task)
  python tools/check_models.py --list FILE   read the model list from FILE instead of running agy (tests)

Exit code: 0 = every configured id is still offered; 1 = a configured id is gone; 2 = agy could not be read.
  python tools/check_models.py --update   also pick newer models (user 2026-12-22), for every AI in ai_agents.json

It never edits config/. --update asks each AI that is ON for its models (the agent's `discover` entry), takes a
newer version of the same family (a tier's `follow` names another family), runs one small task with it and only
on a right answer writes it to the per-PC choice file (tools/limitwatch/model_choice.py). The config id stays
the fallback. A failed model is tried again after RETRY_DAYS. Changes are logged in model_changes.log.
Standard library only.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = ("config/ai_model_tiers.json", "config/ai_agents.json")
REPORT = ROOT / ".local" / "model_check.md"
KNOWN = ROOT / ".local" / "model_check_known.json"
ID_RE = re.compile(r"^(gemini-[a-z0-9.\-]+|claude-[a-z0-9.\-]+)$")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from limitwatch import model_choice  # noqa: E402
from limitwatch.agents import AgentRegistry  # noqa: E402
from limitwatch.worktrees import main_worktree  # noqa: E402

NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
RETRY_DAYS = 7
# Small real task: find the bug, then give the fixed result. No double quote (agy cuts the prompt there).
TEST_PROMPT = ("Do not run tools. This Python function should add every number but has a bug: "
               "def total(xs): return sum(xs[1:]) . Reply with only the number the FIXED function returns "
               "for [17, 25, 9].")
TEST_ANSWER = re.compile(r"(?<!\d)51(?!\d)")


def split_id(model):
    """('gemini-4-neon-medium') -> (('gemini', 'neon', 'medium'), (4,)): family and version."""
    family, version = [], []
    for part in model.split("-"):
        if re.fullmatch(r"\d{8}", part):
            continue  # snapshot date, not a version
        if re.fullmatch(r"\d+(\.\d+)*", part):
            version += [int(n) for n in part.split(".")]
        else:
            family.append(part)
    return tuple(family), tuple(version)


def newest(current, offered, follow=None):
    """Newer offered ids of the wanted family, best first (none = keep current)."""
    family, version = split_id(current)
    wanted = split_id(follow)[0] if follow else family
    found = [(split_id(i)[1], i) for i in offered if split_id(i)[0] == wanted]
    if wanted == family:
        found = [f for f in found if f[0] > version]
    return [i for _, i in sorted(found, reverse=True) if i != current]


def run_cli(argv, timeout=180):
    exe = shutil.which(argv[0])
    if not exe:
        return 127, ""
    env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE="true")
    try:
        out = subprocess.run([exe] + argv[1:], capture_output=True, text=True, encoding="utf-8", env=env,
                             errors="replace", timeout=timeout, stdin=subprocess.DEVNULL,
                             creationflags=NO_WINDOW, cwd=os.path.expanduser("~"))
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return out.returncode, out.stdout


def test_model(spec, model):
    """The agent's own ping command, with the candidate model and the small task."""
    argv = [a.replace("{cheap_model}", model).replace("{prompt}", TEST_PROMPT) for a in spec["ping"]["argv"]]
    code, out = run_cli(argv)
    return code == 0 and bool(TEST_ANSWER.search(out))


def claude_resolve(model):
    """The full id the Claude CLI really used for an alias or id, or None when it is not available."""
    code, out = run_cli(["claude", "-p", "--model", model, "--output-format", "json",
                         "--no-session-persistence", "--safe-mode", "--strict-mcp-config", "--tools", "",
                         "--system-prompt", "Reply: ok", "Reply: ok"])
    try:
        data = json.loads(out[out.index("{"):])
    except ValueError:
        return None
    used = list(data.get("modelUsage") or {})
    return used[0] if code == 0 and not data.get("is_error") and len(used) == 1 else None


def claude_candidates(alias, current):
    """Claude has no model list, and its aliases can lag: ask for the next versions by name."""
    resolved = claude_resolve(alias)
    if not resolved:
        return [], None
    base = max([resolved, current], key=lambda i: split_id(i)[1])
    version = split_id(base)[1]
    major, minor = version[0], version[1] if len(version) > 1 else 0
    stem = "claude-%s-" % alias
    names = [stem + "%d-%d" % (major, minor + n) for n in (1, 2)] + [stem + "%d" % (major + 1),
                                                                     stem + "%d-%d" % (major + 1, 5)]
    found = []
    for name in names:
        got = claude_resolve(name)
        if got and (got == name or got.startswith(name + "-")):  # a dated id also counts
            found.append(got)
    if base != current:
        found.append(base)
    return sorted(found, key=lambda i: split_id(i)[1], reverse=True), resolved


def list_models(discover):
    """Ids an AI offers now; raises when the list cannot be read."""
    if discover["kind"] == "codex_cache":
        data = json.loads(Path(os.path.expanduser(discover["file"])).read_text(encoding="utf-8"))
        ids = [m["slug"] for m in data["models"] if m.get("visibility") == "list"]
    else:
        code, out = run_cli(discover["argv"], timeout=60)
        ids = [line.split()[0] for line in out.splitlines() if line.strip()] if code == 0 else []
    ids = [i for i in ids if i.startswith(discover.get("prefix", ""))]
    if not ids:
        raise RuntimeError("no model ids")
    return ids


def configured_models(spec, tiers):
    """{config id: family to follow or None} for one AI."""
    found = {m: None for m in (spec.get("models") or {}).values()}
    if not tiers:
        found.update({m: None for m in (spec.get("tier_models") or {}).values()})
    entries = list((tiers.get("tiers") or {}).values()) + [tiers.get(k) or {} for k in ("advisor", "planner")]
    for entry in entries:
        for key in ("model", "alt_model"):
            if entry.get(key):
                found[entry[key]] = found.get(entry[key]) or (entry.get("follow") if key == "model" else None)
    return found


def update(now=None, choice_path=None, agents=None, tiers=None, control_dir=None):
    """Pick newer tested models for every AI that is ON. Returns report lines."""
    now = now or datetime.now()
    choice_path = Path(choice_path) if choice_path else model_choice.path(ROOT)
    agents = agents or json.loads((ROOT / CONFIGS[1]).read_text(encoding="utf-8"))
    tiers = tiers or json.loads((ROOT / CONFIGS[0]).read_text(encoding="utf-8"))
    control_dir = Path(control_dir) if control_dir else main_worktree(ROOT) / "_out" / "ai_watch" / "provider_disabled"
    registry = AgentRegistry(agents, tiers, control_dir)

    def read(path):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    choice = read(choice_path)
    failed_path = choice_path.with_name("model_failed.json")
    failed = read(failed_path)
    lines, changes = [], []
    for aid in registry.ids():
        spec = registry.agents[aid]
        discover = spec.get("discover")
        if not discover or not registry.enabled(aid):
            lines.append("- %s: skipped (%s)" % (aid, "OFF" if discover else "no discover entry"))
            continue
        chosen = dict(choice.get(aid) or {})
        offered = None
        if discover["kind"] != "claude_probe":
            try:
                offered = list_models(discover)
            except (OSError, ValueError, KeyError, RuntimeError) as e:
                lines.append("- %s: model list unreadable (%s), nothing changed" % (aid, e))
                continue
        results = {}
        for base, follow in sorted(configured_models(spec, tiers.get(aid) or {}).items()):
            current = chosen.get(base, base)
            if offered is None:
                if base not in discover["aliases"]:
                    continue
                if current != base and claude_resolve(current) is None:
                    chosen.pop(base)
                    changes.append("%s: `%s` is gone, back to `%s`" % (aid, current, base))
                    current = base
                candidates, resolved = claude_candidates(base, current)
                if resolved is None:
                    lines.append("- %s: `%s` could not be checked" % (aid, base))
                    continue
                current = chosen.get(base, resolved)
                candidates = [c for c in candidates if split_id(c)[1] > split_id(current)[1]]
            else:
                if current != base and current not in offered:
                    chosen.pop(base)
                    changes.append("%s: `%s` is gone, back to `%s`" % (aid, current, base))
                    current = base
                candidates = newest(current, offered, follow)
            for model in candidates:
                last = failed.get(model)
                if last and now - datetime.fromisoformat(last) < timedelta(days=RETRY_DAYS):
                    continue
                if model not in results:
                    results[model] = test_model(spec, model)
                if results[model]:
                    chosen[base] = model
                    changes.append("%s: `%s` -> `%s` (test passed, config fallback `%s`)" % (aid, current, model, base))
                    break
                failed[model] = now.isoformat(timespec="seconds")
                lines.append("- %s: `%s` failed the test, keeping `%s`" % (aid, model, current))
        choice[aid] = chosen
        lines.append("- %s: %s" % (aid, ", ".join("%s=%s" % kv for kv in sorted(chosen.items())) or "config models"))
    choice_path.parent.mkdir(parents=True, exist_ok=True)
    choice_path.write_text(json.dumps(choice, indent=1), encoding="utf-8")
    failed_path.write_text(json.dumps(failed, indent=1), encoding="utf-8")
    if changes:
        with open(choice_path.with_name("model_changes.log"), "a", encoding="utf-8") as log:
            log.writelines("%s %s\n" % (now.isoformat(timespec="seconds"), c) for c in changes)
    return ["CHANGED " + c for c in changes] + lines


def agy_models(list_file=None):
    """Return {id: display name} from `agy models` (or from a saved listing)."""
    if list_file:
        text = Path(list_file).read_text(encoding="utf-8", errors="replace")
    else:
        exe = shutil.which("agy")
        if not exe:
            raise RuntimeError("agy not found on PATH")
        flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW: no popup
        out = subprocess.run([exe, "models"], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=60, stdin=subprocess.DEVNULL, creationflags=flags)
        if out.returncode != 0:
            raise RuntimeError("agy models failed: " + (out.stderr or out.stdout).strip()[:200])
        text = out.stdout
    found = {}
    for line in text.splitlines():
        parts = line.strip().split(None, 1)
        if parts and ID_RE.match(parts[0]):
            found[parts[0]] = parts[1].strip() if len(parts) > 1 else ""
    if not found:
        raise RuntimeError("agy models printed no model ids")
    return found


def configured_ids():
    """Every gemini-*/claude-* string value in the config files, with the file it came from."""
    ids = {}

    def walk(node, name):
        if isinstance(node, dict):
            for v in node.values():
                walk(v, name)
        elif isinstance(node, list):
            for v in node:
                walk(v, name)
        elif isinstance(node, str) and node.startswith("gemini-") and ID_RE.match(node):
            ids.setdefault(node, set()).add(name)

    for rel in CONFIGS:
        path = ROOT / rel
        if path.exists():
            walk(json.loads(path.read_text(encoding="utf-8")), rel)
    return ids


def build_report(offered, configured, known_before):
    missing = sorted(i for i in configured if i not in offered)
    new = sorted(i for i in offered if i not in known_before) if known_before is not None else []
    lines = ["# Model check %s" % datetime.now().strftime("%Y-%m-%d %H:%M"), ""]
    lines.append("Offered by `agy models`: %d. Used in config: %d." % (len(offered), len(configured)))
    if missing:
        lines += ["", "## MISSING - configured but no longer offered (fix config now)"]
        lines += ["- `%s` used in %s" % (i, ", ".join(sorted(configured[i]))) for i in missing]
    if new:
        lines += ["", "## NEW since last check"]
        lines += ["- `%s` - %s" % (i, offered[i]) for i in new]
    if not missing and not new:
        lines += ["", "OK: every configured id is offered, nothing new."]
    return "\n".join(lines) + "\n", missing, new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quiet", action="store_true", help="print only when something is wrong or new")
    ap.add_argument("--list", dest="list_file", help="read the model list from this file instead of agy")
    ap.add_argument("--state", help="path of the known-models file (tests use a temp file)")
    ap.add_argument("--report", help="path of the report file (tests use a temp file)")
    ap.add_argument("--update", action="store_true", help="pick newer models that pass a small test")
    args = ap.parse_args(argv)
    if args.update:
        picked = update()
        if not args.quiet or any(line.startswith("CHANGED") for line in picked):
            print("\n".join(picked))
    known_path = Path(args.state) if args.state else KNOWN
    report_path = Path(args.report) if args.report else REPORT
    try:
        offered = agy_models(args.list_file)
    except Exception as e:  # agy missing, signed out, offline
        print("model check could not read agy: %s" % e)
        return 2
    known_before = None
    if known_path.exists():
        try:
            known_before = set(json.loads(known_path.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            known_before = None
    text, missing, new = build_report(offered, configured_ids(), known_before)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text, encoding="utf-8")
    known_path.parent.mkdir(parents=True, exist_ok=True)
    known_path.write_text(json.dumps(sorted(offered)), encoding="utf-8")
    if missing or new or not args.quiet:
        print(text)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
