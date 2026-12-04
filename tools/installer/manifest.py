"""The list of everything the installer put on this PC, so uninstall.ps1 can take exactly that away again.

One text file, one JSON line per thing, only ever added to: the PowerShell bootstrap and these steps write the same
file, and an install that was cut off keeps what it wrote. It lives OUTSIDE the install folder
(%LOCALAPPDATA%\\MICE\\install_manifest.jsonl), so it is still there when somebody deletes C:\\MICE by hand.
Every line carries "root": two installs on one PC never remove each other's things.

A thing is written only when the installer MADE it (a folder that was not there before, a program Windows did not
list before), never because it exists. The first line wins: a second run must not write "before" again.

Kinds (uninstall.ps1 has one branch for each):
    folder   path
    file     path
    cache    path, keepIf (a pattern: the folder stays while anything inside matches)
    power    setting, sub, item, before, set (seconds on mains power)
    program  key (Windows' own uninstall entry), name      removed only when the person asks for it
    legacy   this root was installed before the list existed: the known folders count as ours
"""
import json
import os
import re
from pathlib import Path

UNINSTALL_KEYS = (("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
                  ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                  ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"))


def default_path():
    """MICE_MANIFEST (tests), else this Windows user's own folder."""
    if os.environ.get("MICE_MANIFEST"):
        return Path(os.environ["MICE_MANIFEST"])
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "MICE" / "install_manifest.jsonl"


def installed_programs():
    """{"HKLM\\...\\key": "name"} of what Windows shows under Installed apps; {} on another system."""
    if os.name != "nt":
        return {}
    import winreg
    hives = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE}
    out = {}
    for hive, path in UNINSTALL_KEYS:
        try:
            top = winreg.OpenKey(hives[hive], path)
        except OSError:
            continue
        with top:
            for i in range(winreg.QueryInfoKey(top)[0]):
                try:
                    sub = winreg.EnumKey(top, i)
                    with winreg.OpenKey(top, sub) as k:
                        name = winreg.QueryValueEx(k, "DisplayName")[0]
                        try:
                            if winreg.QueryValueEx(k, "SystemComponent")[0]:      # hidden parts of a bundle
                                continue
                        except OSError:
                            pass
                except OSError:
                    continue
                out["%s\\%s\\%s" % (hive, path, sub)] = str(name)
    return out


class Manifest:
    def __init__(self, path, root):
        self.path, self.root = Path(path), str(root)

    @staticmethod
    def _same(a, b):
        return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(os.path.normpath(str(b)))

    def rows(self):
        """This root's lines; a half-written last line (power cut) is ignored."""
        try:
            lines = self.path.read_text(encoding="utf-8-sig").splitlines()
        except OSError:
            return []
        out = []
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and self._same(row.get("root", ""), self.root):
                out.append(row)
        return out

    def add(self, kind, **what):
        """Write it down once. Never stops an install: an unwritable list only means uninstall has to look by itself."""
        ident = {k: what[k] for k in ("path", "key", "setting") if k in what}
        for row in self.rows():
            if row.get("kind") == kind and all(str(row.get(k, "")).lower() == str(v).lower() for k, v in ident.items()):
                return False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8", newline="") as f:
                f.write(json.dumps({"root": self.root, "kind": kind, **what}, ensure_ascii=True) + "\n")
            return True
        except OSError:
            return False

    def programs(self, names):
        """with manifest.programs("Python"): install ...   writes down the matching programs that are new afterwards."""
        return _NewPrograms(self, names)


class _NewPrograms:
    def __init__(self, manifest, names):
        self.manifest, self.names = manifest, names

    def __enter__(self):
        self.before = installed_programs()
        return self

    def __exit__(self, *exc):
        for key, name in installed_programs().items():
            if key not in self.before and re.search(self.names, name, re.I):
                self.manifest.add("program", key=key, name=name)
        return False
