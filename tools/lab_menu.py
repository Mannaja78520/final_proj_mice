#!/usr/bin/env python3
"""Generic MICE lab test launcher menu (Thai / English, config-driven).

    python tools/lab_menu.py                     # interactive menu (opened by MICE Lab Test.bat)
    python tools/lab_menu.py --list              # print configured lab tests
    python tools/lab_menu.py --run cam_lab       # run one test by id
    python tools/lab_menu.py --install-shortcut  # create Desktop shortcut from config/install_optional.json

All test entries live in config/lab_tests.json so other threads add a test by
adding one JSON object without touching Python code.
"""
from dataclasses import dataclass
import argparse
import importlib
import os
import shlex
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
for _sub in ("tools", "main_python"):
    _p = str(ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_CONFIG = ROOT / "config" / "lab_tests.json"
DEFAULT_OPT_CONFIG = ROOT / "config" / "install_optional.json"
_NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _load_jsonc(path):
    import registry
    return registry.load(Path(path), {})


def _command_tokens(command):
    """A command list as-is; a drop-in may give one string ("python tools/x.py a"),
    split like a shell would, and a leading bare "python" becomes {python} so it
    runs with the same interpreter as the menu (the PC has several Pythons)."""
    if isinstance(command, str):
        parts = shlex.split(command, posix=True)
        if parts and parts[0].lower() in ("python", "python3", "py"):
            parts[0] = "{python}"
        return tuple(parts)
    return tuple(command or ())


@dataclass(frozen=True)
class LabTestEntry:
    """One test item defined in config/lab_tests.json."""

    id: str
    names: dict
    description: dict
    command: tuple
    needs: tuple

    def name_for(self, lang="th"):
        return str(self.names.get(lang) or self.names.get("en") or self.id)

    def desc_for(self, lang="th"):
        return str(self.description.get(lang) or self.description.get("en") or "")

    def resolved_command(self, python_exe=None, root=ROOT, extra_args=()):
        py = str(python_exe or sys.executable)
        root_str = str(Path(root))
        out = []
        for token in self.command:
            s = str(token).replace("{python}", py).replace("{root}", root_str)
            out.append(s)
        out.extend(str(a) for a in extra_args)
        return out


class LabMenuCatalog:
    """Loads test entries and localized prompts from config/lab_tests.json."""

    def __init__(self, data, root=ROOT):
        self.root = Path(root)
        self.raw = dict(data or {})
        self.default_lang = str(self.raw.get("defaultLang", "th"))
        self.title = dict(self.raw.get("title", {}))
        self.prompts = dict(self.raw.get("prompts", {}))
        self.tests = [
            LabTestEntry(
                id=str(item["id"]),
                names=dict(item.get("names", {})),
                description=dict(item.get("description", {})),
                command=_command_tokens(item.get("command")),
                needs=tuple(item.get("needs", [])),
            )
            for item in self.raw.get("tests", [])
            if isinstance(item, dict) and item.get("id") and item.get("command")
        ]

    @classmethod
    def load(cls, path=DEFAULT_CONFIG, root=ROOT):
        """The main file plus every drop-in <name>.d/*.json beside it, in file-name
        order: another thread adds its lab tests as its own file (PR #330 wrote
        config/lab_tests.d/noncam.json) and never edits ours. A drop-in id that
        is already listed is skipped, so the main file wins."""
        data = dict(_load_jsonc(path) or {})
        tests = list(data.get("tests") or [])
        seen = {t.get("id") for t in tests if isinstance(t, dict)}
        drop_dir = Path(path).with_suffix(".d")
        for extra in sorted(drop_dir.glob("*.json")) if drop_dir.is_dir() else ():
            for item in (_load_jsonc(extra) or {}).get("tests") or []:
                if isinstance(item, dict) and item.get("id") and item["id"] not in seen:
                    seen.add(item["id"])
                    tests.append(item)
        data["tests"] = tests
        return cls(data, root=root)

    def by_id(self, test_id):
        for t in self.tests:
            if t.id == test_id:
                return t
        return None

    def title_for(self, lang="th"):
        return str(self.title.get(lang) or self.title.get("en") or "MICE Lab Test Menu")

    def prompt(self, lang, key, **kwargs):
        bucket = self.prompts.get(lang) or self.prompts.get(self.default_lang) or self.prompts.get("en") or {}
        tpl = str(bucket.get(key, key))
        try:
            return tpl.format(**kwargs)
        except Exception:                                    # noqa: BLE001
            return tpl


class NeedsChecker:
    """Checks lightweight prerequisites declared in entry.needs[]."""

    def __init__(self, root=ROOT, importer=None, camera_check=None):
        self.root = Path(root)
        self._importer = importer or importlib.import_module
        self._camera_check = camera_check or self._default_camera_check

    @staticmethod
    def _default_camera_check():
        try:
            import cam_caps
            res = subprocess.run(
                ["ffmpeg", "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=6.0, creationflags=_NO_WIN,
            )
            devs = cam_caps.DShowParser.parse_devices((res.stdout or "") + "\n" + (res.stderr or ""))
            return any("virtual camera" not in str(getattr(d, "name", "")).lower() for d in devs)
        except Exception:                                    # noqa: BLE001
            return False

    def missing(self, needs):
        """Return list of unsatisfied need strings."""
        out = []
        for raw in needs or ():
            need = str(raw).strip()
            if not need:
                continue
            if need == "camera":
                if not self._camera_check():
                    out.append(need)
            elif need.startswith("python:"):
                mod = need.split(":", 1)[1].strip()
                try:
                    self._importer(mod)
                except Exception:                            # noqa: BLE001
                    out.append(need)
            elif need.startswith("file:"):
                rel = need.split(":", 1)[1].strip()
                p = Path(rel)
                target = p if p.is_absolute() else (self.root / p)
                if not target.exists():
                    out.append(need)
        return out


class LabMenuRunner:
    """Interactive and direct runner for LabMenuCatalog."""

    def __init__(self, catalog, needs_checker=None, lang="th",
                 input_fn=None, print_fn=None, exec_fn=None):
        self.catalog = catalog
        self.checker = needs_checker or NeedsChecker(root=catalog.root)
        self.lang = lang
        self._input = input_fn if input_fn is not None else input
        self._print = print_fn if print_fn is not None else print
        self._exec = exec_fn or self._default_exec

    def _default_exec(self, cmd):
        res = subprocess.run(cmd, cwd=str(self.catalog.root))
        return int(res.returncode)

    def render_list(self):
        lines = [self.catalog.title_for(self.lang)]
        if not self.catalog.tests:
            lines.append("  " + self.catalog.prompt(self.lang, "noTests"))
            return "\n".join(lines)
        for idx, t in enumerate(self.catalog.tests, 1):
            lines.append(f"  [{idx}] {t.name_for(self.lang)}  ({t.id})")
            desc = t.desc_for(self.lang)
            if desc:
                lines.append(f"      {desc}")
        return "\n".join(lines)

    def run_entry(self, entry, extra_args=(), skip_confirm=False):
        missing = self.checker.missing(entry.needs)
        if missing and not skip_confirm:
            ans = self._input(
                self.catalog.prompt(self.lang, "missingNeeds", items=", ".join(missing))
            ).strip().lower()
            if ans in ("n", "no", "q"):
                return 1
        cmd = entry.resolved_command(root=self.catalog.root, extra_args=extra_args)
        self._print(self.catalog.prompt(self.lang, "running", name=entry.name_for(self.lang)))
        code = int(self._exec(cmd))
        self._print(self.catalog.prompt(self.lang, "finished", name=entry.name_for(self.lang), code=code))
        return code

    def interactive(self):
        while True:
            self._print("")
            self._print(self.render_list())
            if not self.catalog.tests:
                return 0
            try:
                raw = self._input(self.catalog.prompt(self.lang, "choose")).strip()
            except (EOFError, KeyboardInterrupt):
                self._print(self.catalog.prompt(self.lang, "bye"))
                return 0
            if raw in ("0", "q", "Q", "exit"):
                self._print(self.catalog.prompt(self.lang, "bye"))
                return 0
            if raw.isdigit():
                idx = int(raw)
                if 1 <= idx <= len(self.catalog.tests):
                    self.run_entry(self.catalog.tests[idx - 1])
                    continue
            by_id = self.catalog.by_id(raw)
            if by_id is not None:
                self.run_entry(by_id)
                continue
            self._print(self.catalog.prompt(self.lang, "invalid"))


def optional_shortcut_items(ours_root=ROOT, opt_path=DEFAULT_OPT_CONFIG, is_windows=None):
    """Build (name, target, args, workdir) tuples from config/install_optional.json shortcuts."""
    win = (os.name == "nt") if is_windows is None else bool(is_windows)
    data = _load_jsonc(opt_path) or {}
    items = []
    ours = Path(ours_root)
    for sc in data.get("shortcuts", []):
        if not isinstance(sc, dict):
            continue
        if sc.get("windowsOnly") and not win:
            continue
        name = str(sc.get("name", "")).strip()
        launcher = str(sc.get("launcher", "")).strip()
        if not name or not launcher:
            continue
        target = (ours / launcher).resolve()
        items.append((name, str(target), str(sc.get("args", "")), str(target.parent)))
    return items


def install_optional_shortcuts(ours_root=ROOT, opt_path=DEFAULT_OPT_CONFIG):
    """Create Desktop .lnk shortcuts defined in config/install_optional.json (Windows)."""
    if os.name != "nt":
        return []
    from installer.steps import Launchers
    items = optional_shortcut_items(ours_root=ours_root, opt_path=opt_path, is_windows=True)
    if not items:
        return []
    icon = str(Path(ours_root) / "main_python" / "nong.ico")
    ps_code = Launchers.ps_script(items, icon)
    tmp_ps = Path(ours_root) / ".local" / "tmp" / "make_lab_shortcuts.ps1"
    tmp_ps.parent.mkdir(parents=True, exist_ok=True)
    tmp_ps.write_text(ps_code, encoding="utf-8-sig")
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tmp_ps)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=_NO_WIN,
    )
    if res.returncode != 0:
        raise RuntimeError((res.stderr or res.stdout or "shortcut failed").strip())
    return [it[0] for it in items]


def main(argv=None):
    ap = argparse.ArgumentParser(description="MICE Lab Test Menu")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--lang", choices=("th", "en"), default=None)
    ap.add_argument("--list", action="store_true", help="List configured lab tests and exit")
    ap.add_argument("--run", default=None, help="Run a single test by id")
    ap.add_argument("--install-shortcut", action="store_true", help="Create Desktop shortcut(s) from install_optional.json")
    ap.add_argument("extra", nargs="*", help="Extra arguments passed to --run test")
    args = ap.parse_args(argv)

    try:
        if args.install_shortcut:
            made = install_optional_shortcuts(ours_root=ROOT)
            print("Installed shortcuts:", ", ".join(made) if made else "(none)")
            return 0
        cat = LabMenuCatalog.load(args.config, root=ROOT)
        lang = args.lang or cat.default_lang
        runner = LabMenuRunner(cat, lang=lang)
        if args.list:
            print(runner.render_list())
            return 0
        if args.run:
            entry = cat.by_id(args.run)
            if entry is None:
                print(f"Unknown lab test id: {args.run}")
                return 1
            return runner.run_entry(entry, extra_args=args.extra, skip_confirm=True)
        return runner.interactive()
    except Exception as exc:                                 # noqa: BLE001
        print(f"Lab menu error ({type(exc).__name__}): {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
