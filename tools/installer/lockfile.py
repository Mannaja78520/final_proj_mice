"""requirements.lock: the exact package versions we tested, so every PC gets the same ones.

    python tools/install_MICE.py ... installs the pins below (PythonEnv step)
    python tools/installer/lockfile.py freeze [--python <venv python>]   write requirements.lock from a PC that works
    python tools/installer/lockfile.py check  [--python <venv python>]   does THIS PC match the lock? (exit 1 if not)
    python tools/installer/lockfile.py verify                            static: every requirement is pinned (QC)

WHY (user 2026-12-10): requirements.txt only says ">=", so a new PC could get a newer
package than the one we tested and break only there (PyAV 19, 2026-12-03). The lock holds
`name==version` for the packages requirements.txt names (top level; pip still resolves their
dependencies). Upgrade = freeze on a PC where tests pass, commit the new lock.
The lock is a plain list, one `name==version` per line, `#` comments.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent.parent
LOCK = "requirements.lock"
NAME = re.compile(r"[A-Za-z0-9_.\-]+")


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def names(req_text):
    """Package names a requirements file asks for (comments and blanks skipped)."""
    out = []
    for raw in req_text.splitlines():
        m = NAME.match(raw.split("#")[0].strip())
        if m:
            out.append(m.group(0))
    return out


def parse(lock_text):
    """{normalised name: 'name==version'} from the lock."""
    out = {}
    for raw in lock_text.splitlines():
        line = raw.split("#")[0].strip()
        m = re.match(r"([A-Za-z0-9_.\-]+)==(\S+)$", line)
        if m:
            out[norm(m.group(1))] = line
    return out


def apply(lines, lock_text):
    """Replace each requirement line that has a pin with its pin; others stay as they are."""
    pins = parse(lock_text)
    out = []
    for line in lines:
        m = NAME.match(line)
        out.append(pins.get(norm(m.group(0)), line) if m else line)
    return out


def installed(python):
    res = subprocess.run([python, "-m", "pip", "list", "--format=json", "--disable-pip-version-check"],
                         capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {norm(p["name"]): p["version"] for p in json.loads(res.stdout)}


def freeze(python, code=CODE):
    have = installed(python)
    rows, missing = [], []
    for n in names((code / "requirements.txt").read_text(encoding="utf-8")):
        if norm(n) in have:
            rows.append("%s==%s" % (n, have[norm(n)]))
        else:
            missing.append(n)
    head = ("# Exact versions tested together (tools/installer/lockfile.py). Upgrade: freeze on a PC where QC passes.\n")
    (code / LOCK).write_text(head + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    return rows, missing


def check(python, code=CODE):
    """Packages whose installed version differs from the lock (plain sentences)."""
    have = installed(python)
    bad = []
    for key, pin in parse((code / LOCK).read_text(encoding="utf-8")).items():
        want = pin.split("==")[1]
        if key in have and have[key] != want:
            bad.append("%s is %s here, the lock says %s" % (key, have[key], want))
    return bad


def verify(code=CODE):
    """Static: the lock exists, is well formed, and pins every requirement that is not optional-skipped."""
    path = code / LOCK
    if not path.is_file():
        return ["requirements.lock is missing - run: python tools/installer/lockfile.py freeze"]
    pins = parse(path.read_text(encoding="utf-8"))
    cfg = json.loads(re.sub(r"(?m)^\s*//.*$|\s//.*$", "", (code / "config" / "install.json").read_text(encoding="utf-8")))
    skip = {norm(s) for s in cfg["pip"]["skip"]}
    return ["%s is in requirements.txt but not pinned in requirements.lock" % n
            for n in names((code / "requirements.txt").read_text(encoding="utf-8"))
            if norm(n) not in pins and norm(n) not in skip]


def main(argv):
    cmd = argv[0] if argv else ""
    py = argv[argv.index("--python") + 1] if "--python" in argv else sys.executable
    if cmd == "freeze":
        rows, missing = freeze(py)
        print("wrote %d pins to %s%s" % (len(rows), LOCK, "; not installed here: " + ", ".join(missing) if missing else ""))
        return 0
    if cmd == "check":
        bad = check(py)
        print("\n".join(bad) or "this PC matches requirements.lock")
        return 1 if bad else 0
    if cmd == "verify":
        bad = verify()
        print("\n".join(bad) or "requirements.lock pins every requirement")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
