"""Local proof and the audit line for every password reset (used by the two reset tools).

A reset to the factory password is allowed only to a person who sits at THIS
computer with administrator rights: there is no network route for it. Every
reset writes one line saying who, where, when and what, never a password.
"""
import ctypes
import datetime
import getpass
import os
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "main_python" / "password_reset_audit.log"   # git-ignored


def is_admin():
    """True when this program has administrator (root) rights on this computer."""
    if os.name == "nt":
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (AttributeError, OSError):
            return False
    return os.geteuid() == 0


def refuse_without_admin(out=print):
    """-> True (and says why) when the reset must not run."""
    if is_admin():
        return False
    out("  Nothing was changed: a password reset needs administrator rights on this computer.")
    out("  Open the launcher again and answer YES to the Windows question, or run this from an")
    out("  administrator PowerShell.")
    return True


def audit(target, result, path=None):
    """Append: when | who | which computer | what | how it ended."""
    path = Path(path or AUDIT)
    line = "%s\tuser=%s\tpc=%s\ttarget=%s\tresult=%s\n" % (
        datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        getpass.getuser(), platform.node(), target, result)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(line)
    except OSError as e:
        print("  (the audit line could not be written: %s)" % e)
