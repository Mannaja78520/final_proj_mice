"""No background program start may open a cmd / PowerShell window on the user's screen.

User 2026-12-17: console windows kept popping up while the helpers ran. Three ways it happens on Windows, both checked
here on the source of every tracked Python file of the product and its tools:
  * a program is started with its output captured but without creationflags: from a parent that has no console
    (pythonw, the exe, a Scheduled Task) Windows gives the child a new visible console;
  * a program is started with CREATE_NEW_CONSOLE: that asks for a visible window;
  * a program is started with DETACHED_PROCESS: Windows then ignores CREATE_NO_WINDOW, the child has no console at
    all, and every console program IT starts opens its own window. Use CREATE_NO_WINDOW alone.
A fourth way ignores the parent's flags completely, so it is checked in the QC sources too (caught on screen
2026-12-18, opened by check_polite): PowerShell's Start-Process gives the program a new visible console unless the
command says -WindowStyle Hidden or -NoNewWindow.
"""
import ast
import subprocess

import qc as F

AREA = "tooling"
TITLE = "background programs start without a cmd / PowerShell window"

ROOTS = ("main_python/", "apps/", "tools/", "nong/", "promote.py")
CALLS = ("run", "Popen", "check_output", "call", "check_call")


def scan(source, name):
    """['file:line why', ...] for one Python source."""
    bad = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Attribute) and n.attr == "DETACHED_PROCESS":
            bad.append("%s:%d DETACHED_PROCESS" % (name, n.lineno))
        elif (isinstance(n, ast.Attribute) and n.attr == "CREATE_NEW_CONSOLE") \
                or (isinstance(n, ast.Constant) and n.value == "CREATE_NEW_CONSOLE"):
            bad.append("%s:%d CREATE_NEW_CONSOLE" % (name, n.lineno))
        elif isinstance(n, ast.Constant) and type(n.value) is int and n.value == 0x00000008 \
                and (ast.get_source_segment(source, n) or "").lower() == "0x00000008":
            bad.append("%s:%d DETACHED_PROCESS (0x00000008)" % (name, n.lineno))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                and getattr(n.func.value, "id", "") == "subprocess" and n.func.attr in CALLS:
            kw = {k.arg for k in n.keywords}
            captured = n.func.attr == "check_output" or kw & {"capture_output", "stdout"}
            if captured and not kw & {"creationflags", "startupinfo", None}:
                bad.append("%s:%d no creationflags" % (name, n.lineno))
    return bad


def scan_start_process(source, name):
    """['file:line why', ...] for PowerShell Start-Process commands written inside a Python source."""
    bad = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "Start-Process " + "-" in n.value \
                and "-NoNewWindow" not in n.value and "-WindowStyle Hidden" not in n.value:
            bad.append("%s:%d Start-Process without -WindowStyle Hidden or -NoNewWindow" % (name, n.lineno))
    return bad


def run(t):
    sp = "Start-" + "Process -FilePath x"
    t.ok(scan_start_process("c = %r" % sp, "x"), "Start-Process that would open a console is caught")
    t.ok(not scan_start_process("c = %r" % (sp + " -WindowStyle Hidden"), "x"), "a hidden Start-Process passes")
    t.ok(scan("import subprocess\nsubprocess.run(['git'], capture_output=True)", "x"), "a captured start without flags is caught")
    t.ok(scan("f = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS", "x"), "DETACHED_PROCESS is caught")
    t.ok(scan("f = 0x00000008 | 0x08000000", "x"), "the DETACHED_PROCESS number is caught")
    t.ok(scan("f = getattr(subprocess, 'CREATE_NEW_CONSOLE', 0)", "x"), "CREATE_NEW_CONSOLE is caught")
    t.ok(not scan("import subprocess\nsubprocess.run(['git'], capture_output=True, creationflags=0x08000000)", "x"),
         "a hidden start passes")
    files = subprocess.run(["git", "ls-files", "*.py"], cwd=str(F.CODE), capture_output=True, text=True, check=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split()
    bad = []
    for rel in files:
        path = F.CODE / rel
        if rel.startswith(ROOTS) and path.is_file():
            bad += scan(path.read_text(encoding="utf-8-sig"), rel)
    t.ok(not bad, "no start in the product or its tools can open a console window", "; ".join(bad[:10]))
    bad = []
    for rel in files:
        path = F.CODE / rel
        if rel.startswith(ROOTS + ("qc/",)) and path.is_file():
            bad += scan_start_process(path.read_text(encoding="utf-8-sig"), rel)
    t.ok(not bad, "no PowerShell Start-Process in the product, its tools or QC opens a console window", "; ".join(bad[:10]))
    for rel in ['tools/limitwatch/quota.py', 'tools/gemini_dispatch.py', 'tools/ai_panel.py', 'tools/ai_advisor.py', 'qc/lib/qc.py']:
        t.ok('"AGY_CLI_DISABLE_AUTO_UPDATE", "true"' in (F.CODE / rel).read_text(encoding="utf-8-sig"),
             "%s starts agy with its window-opening auto-updater off" % rel)
    import json
    argv = json.loads((F.CODE / "config" / "ai_agents.json").read_text(encoding="utf-8"))
    argv = argv.get("agents", argv)["claude"]["usage"]["argv"]
    t.ok('{"disableAllHooks": true}' in argv,
         "the Claude usage probe runs without the project's hooks (a hook opened a window)", repr(argv))
    wd = (F.CODE / "tools" / "rc_watchdog.ps1").read_text(encoding="utf-8")
    t.ok("start --if-work" in wd, "the watchdog starts the AI watcher only when there is work")
