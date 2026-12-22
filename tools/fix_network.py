"""Fix MICE network: puts the Windows Firewall rule for every MICE port back (asks Windows admin permission once).

Run by the "Fix MICE network" shortcut (pythonw: no console window) or `python tools/fix_network.py`. Safe to repeat:
nothing is asked when the rule is already right. Shows one small message with the result. Same code as the installer step.
"""
import ctypes
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import registry                                  # noqa: E402
from installer import firewall                    # noqa: E402
from installer.context import Messenger           # noqa: E402

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, creationflags=NO_WINDOW)
    return type("R", (), {"ok": p.returncode == 0, "code": p.returncode})()


def main(quiet=False):
    ours = HERE.parent
    config = registry.load(ours / "config" / "install.json")
    ports = firewall.collect_ports(config, ours, config.get("hubPort"))
    got = firewall.ensure(_run, ours / ".local" / "tmp", ports)
    key = {"have": "firewall_ok", "done": "firewall_ok", "declined": "firewall_declined"}.get(got, "firewall_failed")
    say = Messenger("th")
    text = "\n\n".join(say.text(key, lang=l, ports=",".join(map(str, ports))) for l in ("th", "en"))
    if not quiet:
        try:
            ctypes.windll.user32.MessageBoxW(0, text, "MICE", 0x40 if got in ("have", "done") else 0x30)
        except (AttributeError, OSError):
            print(text)
    return 0 if got in ("have", "done") else 1


if __name__ == "__main__":
    sys.exit(main(quiet="--quiet" in sys.argv))
