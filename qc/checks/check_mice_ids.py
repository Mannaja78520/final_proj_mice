"""Code names use MICE in capitals; the old lowercase names live only in alias lines.

User 2026-12-10: every identifier is renamed to MICE (window.MICE, MICETheme,
MICEToolsManager ...). Pages cached in a browser, board pages (firmware WebUI.h
calls miceAdv.set) and friend pages still use the old names, so the shared
scripts keep one alias line per old name. This check fails when an old code
name comes back anywhere else in live code, and when an alias line is lost.
History (patches, change log, handoff, bridge archive, reports) and firmware
(phase 2 of the rename) are not scanned.
"""

from pathlib import Path
import re
import subprocess

import qc as F

AREA = "hub"
TITLE = "Code names use MICE; old mice names only as aliases"
SLOW = False

NAMES = ("ThemeManager|Theme|Link|Adv|Login|Gate|Password|Lang|ToolsManager|Tools|"
         "AppsManager|Apps|HelpNavigator|Help|Resources|ResourceClient|ResourceRegistry")
OLD = re.compile(r"\b[Mm]ice(?:%s)\b|window\.Mice\b|typeof Mice\b|(?<![\w$-])Mice\.(?:App|Api|Words|Tabs|Status)\b|globalThis\.Mice\b" % NAMES)
ALIAS = re.compile(r"^if \(window\.MICE\w* && !window\.(\w+)\) window\.\1 = window\.MICE\w*;$")
SKIP = ("firmware/", "handoff/", "reports/", "docs/changelog/", "docs/bridge_archive/",
        "docs/CHANGELOG.md", "docs/PLAN.html", "docs/plan_state.js", "qc/checks/check_mice_ids.py")
ALIASES = {
    "shared/web/MICE.js": ("MiceThemeManager", "miceTheme", "miceLink", "miceAdv", "miceLogin", "miceGate"),
    "shared/web/MICE-ui.js": ("Mice",),
    "shared/web/MICE-password.js": ("micePassword",),
    "shared/web/MICE-lang.js": ("MiceLang",),
    "shared/web/resources.js": ("MiceResources", "MiceResourceClient"),
}


def run(t):
    root = Path(F.CODE)
    files = subprocess.run(["git", "ls-files", "*.js", "*.mjs", "*.html", "*.py", "*.json", "*.css"],
                           cwd=root, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split("\n")
    stale = []
    for name in files:
        if not name or name.startswith(SKIP) or "/patches/" in name:
            continue
        for n, line in enumerate((root / name).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if OLD.search(line) and not ALIAS.match(line.strip()):
                stale.append("%s:%d" % (name, n))
    t.ok(not stale, "no old mice code names outside the alias lines", ", ".join(stale[:5]))
    # Firmware and stream names (phase 2): C++ namespaces and the camera stream boundary.
    # Every stream reader (ours and the friends') finds frames by Content-Length or the
    # JPEG markers, never by the boundary text, so changing it breaks no reader.
    fw_old = re.compile(r"\bmice::|namespace mice\b|\bmicesim\b|\bMiceSim\b|boundary=mice\b")
    fw = subprocess.run(["git", "ls-files", "firmware/src", "main_python/*.py", "qc/lib"],
                        cwd=root, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split("\n")
    fw_stale = ["%s:%d" % (name, n) for name in fw if name.endswith((".cpp", ".h", ".py"))
                for n, line in enumerate((root / name).read_text(encoding="utf-8", errors="replace").splitlines(), 1)
                if fw_old.search(line)]
    t.ok(not fw_stale, "firmware namespaces and the stream boundary use MICE", ", ".join(fw_stale[:5]))
    for name, olds in ALIASES.items():
        text = (root / name).read_text(encoding="utf-8")
        for old in olds:
            line = "if (window.MICE%s && !window.%s) window.%s = window.MICE%s;" % (old[4:], old, old, old[4:])
            t.contains(text, line, "%s keeps the old name %s as an alias" % (name, old))
