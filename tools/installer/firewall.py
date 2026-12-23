"""Windows Firewall inbound rule for every MICE port: built, checked, applied (asks Windows admin permission once), removed.

User 2026-12-19: a phone could not open Photobooth on the NUC until someone typed New-NetFirewallRule by hand; every PC now
gets the rule at install time (one UAC "Allow" popup). One rule named MICE-LAN, TCP, Profile Any (Wi-Fi is often "Public"),
by PORT not by program path (the "Allow Python?" rules follow one python.exe and break when it changes). The ports are DATA:
config/install.json "firewall" + the "local" address of every hub web app in config/web_apps.json + the hub's own port.
"""
import ctypes
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

NAME = "MICE-LAN"


def collect_ports(config, ours, hub_port=None):
    """Sorted unique ports: install.json firewall.ports, web_apps.json `local` addresses, the hub's own port."""
    found = set(int(p) for p in (config.get("firewall") or {}).get("ports", []))
    if hub_port:
        found.add(int(hub_port))
    try:
        text = Path(ours, "config", "web_apps.json").read_text(encoding="utf-8")
        apps = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M)).get("apps", {})
        for a in apps.values():
            u = urlparse(str(a.get("local") or ""))
            if u.port:
                found.add(u.port)
    except (OSError, ValueError):
        pass
    return sorted(p for p in found if 0 < p < 65536)


def _ports_arg(ports):
    return ",".join(str(p) for p in ports)


def check_script(ports):
    """Runs without admin: exit 0 = the rule is there, enabled, allows exactly these ports on every profile."""
    return "\r\n".join([
        "$r = Get-NetFirewallRule -Name '%s' -ErrorAction SilentlyContinue" % NAME,
        "if (-not $r -or $r.Enabled -ne 'True' -or $r.Action -ne 'Allow' -or $r.Direction -ne 'Inbound' -or $r.Profile -ne 'Any') { exit 1 }",
        "$have = @(($r | Get-NetFirewallPortFilter).LocalPort | ForEach-Object { $_ } | Sort-Object { [int]$_ }) -join ','",
        "if ($have -eq '%s') { exit 0 } else { exit 1 }" % _ports_arg(ports),
    ]) + "\r\n"


def apply_script(ports):
    """Needs admin. Replaces our one rule so a port added later is picked up."""
    return "\r\n".join([
        "$ErrorActionPreference = 'Stop'",
        "Get-NetFirewallRule -Name '%s' -ErrorAction SilentlyContinue | Remove-NetFirewallRule" % NAME,
        "New-NetFirewallRule -Name '%s' -DisplayName 'MICE LAN (%s)' -Group 'MICE' -Direction Inbound -Action Allow "
        "-Protocol TCP -LocalPort %s -Profile Any | Out-Null" % (NAME, _ports_arg(ports), _ports_arg(ports)),
    ]) + "\r\n"


def remove_script():
    return "Get-NetFirewallRule -Name '%s' -ErrorAction SilentlyContinue | Remove-NetFirewallRule\r\n" % NAME


def elevate_command(script_path):
    """Hidden window; Windows shows its own Allow popup. Exit code 9 = the person said No (or no permission)."""
    p = str(script_path).replace("'", "''")                  # Start-Process joins the arguments with spaces and
                                                             # quotes none, so the path carries its own quotes
    return ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-Command",
            "try { $p = Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList "
            "'-NoProfile','-ExecutionPolicy','Bypass','-File','\"%s\"'; exit $p.ExitCode } catch { exit 9 }" % p]


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def ensure(run, tmp, ports, admin=None):
    """-> 'have' (nothing to do), 'done', 'declined' or 'failed'. run(cmd) returns an object with .ok and .code."""
    tmp = Path(tmp)
    tmp.mkdir(parents=True, exist_ok=True)

    def ps(name, body):
        (tmp / name).write_text(body, encoding="utf-8-sig")
        return tmp / name

    base = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    if run(base + [str(ps("fw_check.ps1", check_script(ports)))]).ok:
        return "have"
    apply_ps = ps("fw_apply.ps1", apply_script(ports))
    res = run(base + [str(apply_ps)]) if (is_admin() if admin is None else admin) else run(elevate_command(apply_ps))
    if res.ok and run(base + [str(ps("fw_check.ps1", check_script(ports)))]).ok:
        return "done"
    return "declined" if res.code == 9 else "failed"
