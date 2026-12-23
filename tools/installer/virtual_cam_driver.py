"""Optional virtual-camera driver installer and uninstaller (downloaded at install time).

Downloads the UnityCapture DirectShow filter DLL from upstream GitHub at
install time (never bundled in the public repo), prompts for consent, registers
it with Windows admin permission (normal UAC elevation prompt),
and records the DLL in the install manifest (kind="com_dll") so uninstall.ps1
unregisters and removes exactly what we added.
"""
import argparse
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def load_config(config_path=None):
    tools_dir = ROOT / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    import registry

    p = Path(config_path) if config_path else (ROOT / "config" / "virtual_camera.json")
    return registry.load(p) or {}


def driver_spec(cfg=None):
    cfg = cfg if cfg is not None else load_config()
    return ((cfg.get("windowsDrivers") or {}).get("unitycapture") or {})


def clsid_registered(clsid):
    """True only when the registered driver file exists: the key outlives an uninstall."""
    if not clsid or os.name != "nt":
        return False
    try:
        import winreg
        for hive in (winreg.HKEY_CLASSES_ROOT, winreg.HKEY_LOCAL_MACHINE):
            sub = ("CLSID\\" + clsid) if hive == winreg.HKEY_CLASSES_ROOT else ("SOFTWARE\\Classes\\CLSID\\" + clsid)
            try:
                with winreg.OpenKey(hive, sub + "\\InprocServer32") as key:
                    dll = str(winreg.QueryValueEx(key, "")[0])
            except OSError:
                continue
            return os.path.isfile(os.path.expandvars(dll.strip().strip('"')))
    except Exception:                                      # noqa: BLE001
        return False
    return False


def download_dll(url, dest_path, timeout=60):
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest_path.with_suffix(".dll.part")
    req = urllib.request.Request(url, headers={"User-Agent": "MICE-Installer/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    if len(data) < 4096 or not data.startswith(b"MZ"):
        raise ValueError("downloaded virtual camera driver is not a valid Windows DLL")
    tmp.write_bytes(data)
    os.replace(tmp, dest_path)
    return dest_path


def regsvr32_command(dll_path, unregister=False, elevated=True):
    flag = "/u /s" if unregister else "/s"
    quoted = str(dll_path).replace("'", "''")
    if not elevated:
        args = ["regsvr32.exe"]
        if unregister:
            args.append("/u")
        args += ["/s", str(dll_path)]
        return args
    ps_args = "'/u', '/s', '%s'" % quoted if unregister else "'/s', '%s'" % quoted
    ps = "$p = Start-Process -FilePath 'regsvr32.exe' -ArgumentList @(%s) -Verb RunAs -WindowStyle Hidden -Wait -PassThru; exit $p.ExitCode" % ps_args
    return ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps]


def _is_admin():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:                                      # noqa: BLE001
        return False


DECLINED = "cancelled by user"


def install(install_root, cfg=None, manifest=None, ask=None, lang="en",
            runner=None, downloader=None):
    """Download and register the Windows virtual camera driver.

    `ask(question)` must return True before anything is downloaded; None = the person already agreed (MICE_OPTIONAL)."""
    if os.name != "nt":
        return False, "Windows virtual camera driver is Windows-only; on Linux install v4l2loopback."
    spec = driver_spec(cfg)
    url = spec.get("url", "")
    dll_name = spec.get("dllName") or "UnityCaptureFilter64.dll"
    clsid = spec.get("clsid", "")
    subdir = spec.get("installSubdir") or ".local/virtual_camera"
    if not url:
        return False, "virtual camera driver URL is missing in config/virtual_camera.json"

    dest = Path(install_root) / subdir / dll_name
    if clsid_registered(clsid) and dest.is_file():
        if manifest is not None:
            manifest.add("com_dll", path=str(dest), clsid=clsid, name=spec.get("label", dll_name))
        return True, "already installed"

    if ask is not None:
        consent = (spec.get("consent") or {}).get(lang) or (spec.get("consent") or {}).get("en") or (
            "Download and register virtual camera driver with Windows admin permission?"
        )
        if not ask(consent):
            return False, DECLINED

    dl = downloader or download_dll
    dl(url, dest)

    cmd = regsvr32_command(dest, unregister=False, elevated=not _is_admin())
    if runner is not None:
        ok = bool(runner(cmd))
    else:
        r = subprocess.run(cmd, check=False)
        ok = r.returncode == 0
    if not ok:
        return False, "regsvr32 registration failed or admin prompt was declined"

    if manifest is not None:
        manifest.add("com_dll", path=str(dest), clsid=clsid, name=spec.get("label", dll_name))
    return True, str(dest)


def uninstall(install_root, cfg=None, runner=None):
    """Unregister and remove the Windows virtual camera driver DLL we installed."""
    if os.name != "nt":
        return True, "nothing to uninstall on non-Windows"
    spec = driver_spec(cfg)
    dll_name = spec.get("dllName") or "UnityCaptureFilter64.dll"
    subdir = spec.get("installSubdir") or ".local/virtual_camera"
    dest = Path(install_root) / subdir / dll_name
    if not dest.is_file():
        return True, "driver DLL not present"

    cmd = regsvr32_command(dest, unregister=True, elevated=not _is_admin())
    if runner is not None:
        ok = bool(runner(cmd))
    else:
        r = subprocess.run(cmd, check=False)
        ok = r.returncode == 0
    if not ok:
        return False, "regsvr32 unregister failed"
    try:
        dest.unlink()
    except OSError as e:
        return False, "unregistered but could not delete DLL: " + str(e)
    return True, "removed"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install or uninstall the optional MICE virtual camera driver.")
    ap.add_argument("action", choices=("install", "uninstall", "status"))
    ap.add_argument("--root", default=str(ROOT), help="MICE install folder (default: repo root)")
    ap.add_argument("--yes", action="store_true", help="skip interactive consent prompt")
    ap.add_argument("--lang", default="en")
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.action == "status":
        spec = driver_spec(cfg)
        ok = clsid_registered(spec.get("clsid", ""))
        print("installed" if ok else "missing")
        return 0 if ok else 1
    if args.action == "install":
        ask = None
        if not args.yes:
            try:
                from .system import Chooser
            except ImportError:                            # run as a file, not as part of the package
                from installer.system import Chooser
            ask = lambda question: Chooser().confirm(question, 30)
        ok, msg = install(args.root, cfg=cfg, ask=ask, lang=args.lang)
    else:
        ok, msg = uninstall(args.root, cfg=cfg)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
