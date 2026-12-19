"""Compare the Gemini model ids in our config with what `agy models` offers now, and write a short report.

Why (user 2026-12-19): Google adds and removes models without notice (Argon was removed 2026-12-11, Helium
appeared 2026-12-18). Nobody noticed until a job broke. This check runs once a day and tells us early.

  python tools/check_models.py            check now, print the report, write .local/model_check.md
  python tools/check_models.py --quiet    print only when something is wrong (for the daily task)
  python tools/check_models.py --list FILE   read the model list from FILE instead of running agy (tests)

Exit code: 0 = every configured id is still offered; 1 = a configured id is gone; 2 = agy could not be read.
Read-only: it never edits config/ai_model_tiers.json or config/ai_agents.json. A person decides what to switch.
Standard library only.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = ("config/ai_model_tiers.json", "config/ai_agents.json")
REPORT = ROOT / ".local" / "model_check.md"
KNOWN = ROOT / ".local" / "model_check_known.json"
ID_RE = re.compile(r"^(gemini-[a-z0-9.\-]+|claude-[a-z0-9.\-]+)$")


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
        elif isinstance(node, str) and node.startswith("gemini-"):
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
    args = ap.parse_args(argv)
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
