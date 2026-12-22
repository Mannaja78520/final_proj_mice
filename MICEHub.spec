# -*- mode: python ; coding: utf-8 -*-
"""MiceHub as ONE file: no folders to copy, no Python to install.

Asked for on 2026-08-19, about the second PC at a venue: *if other pc don't
have python html css node or other thing what should we do*. The answer is that
it should need none of them, and until now the exe was only half of that - the
code was frozen but every page, stylesheet and registry still had to travel
beside it in the right folders.

What is bundled here is exactly what the hub READS and never writes. Anything
written at runtime - the password hash, known hubs, Studio's projects, the
firmware images - is deliberately absent, because PyInstaller unpacks a
one-file build into a temporary folder that is deleted on exit. A saved project
in there would vanish when the app closed, which is a far worse bug than a
missing file.

Build:  python -m PyInstaller --clean MICEHub.spec
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def _kill_running_exe():
    """Terminate running MiceHub.exe instances to prevent PermissionError WinError 5 on dist/MiceHub.exe."""
    if os.name != "nt":
        return
    target = "MiceHub.exe"
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % target],
                           capture_output=True, text=True, check=False)
        if target.lower() in (r.stdout or "").lower():
            print("[MICEHub.spec] %s is currently running." % target)
            print("[MICEHub.spec] Terminating running instances automatically to avoid PermissionError...")
            subprocess.run(["taskkill", "/F", "/T", "/IM", target],
                           capture_output=True, text=True, check=False)
            for _ in range(30):
                time.sleep(0.1)
                chk = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % target],
                                     capture_output=True, text=True, check=False)
                if target.lower() not in (chk.stdout or "").lower():
                    break
            print("[MICEHub.spec] Successfully terminated running %s." % target)
    except Exception as e:
        print("[MICEHub.spec] Warning: could not auto-kill %s: %s" % (target, e))
        print("[MICEHub.spec] If build fails with PermissionError, run: taskkill /F /IM %s" % target)


_kill_running_exe()

ROOT = Path(SPECPATH)                                    # noqa: F821 - code/
sys.path.insert(0, str(ROOT / "main_python"))
import build_stamp                                       # noqa: E402

datas = [
    # Voice/Spark also run in separate Python environments and cannot import
    # modules from this executable's PYZ. Ship these shared policy modules raw.
    *[(str(ROOT / "main_python" / name), "main_python") for name in
      ("resource_policy.py", "resource_hardware.py", "resource_settings.py", "camera_share.py",
       "api_index.json", "hub_login.default.json")],
    (str(ROOT / "main_python" / "web"), "main_python/web"),
    (str(ROOT / "docs" / "shots"), "docs/shots"),
    (str(ROOT / "shared" / "web"), "shared/web"),
    (str(ROOT / "nong" / "main_python_set_nong" / "web"),
     "nong/main_python_set_nong/web"),
    # The registries, and the reader that turns them into lists. A module type
    # or a servo is one entry in these files, so they are not optional extras.
    (str(ROOT / "tools" / "registry.py"), "tools"),
    (str(ROOT / "tools" / "jobsched.py"), "tools"),   # shared priority scheduler (Voice imports it)
    (str(ROOT / "tools" / "lab_noncam.py"), "tools"),
    (str(ROOT / "tools" / "lab_tests"), "tools/lab_tests"),
    (str(ROOT / "firmware" / "config"), "firmware/config"),
    # The hub's OWN config: config/voice.json (where the voice helper answers)
    # and config/page_access.json (which pages work with no login). Missing
    # here, the exe starts perfectly and quietly behaves as if the files said
    # nothing - no gated card is hidden, and no screen says why. Exactly the
    # apps/ mistake below, one folder over.
    (str(ROOT / "config"), "config"),
    # The web apps themselves. Missed on the first build, and the exe started
    # perfectly and served an EMPTY app list - the registry loaded, found no
    # folder, and reported nothing wrong. Only running the exe on its own
    # showed it, which is why check_onefile derives this list from the
    # registry rather than trusting anyone to remember.
    (str(ROOT / "apps"), "apps"),
    # Served to a module's own page when it is reached over WiFi.
    (str(ROOT / "firmware" / "src" / "web" / "WebUI.h"), "firmware/src/web"),
    # The receipt: a sha for every source file that went into this build, so
    # the running exe can say when it is older than the tree beside it. Written
    # here rather than kept by hand - a version number somebody has to bump is
    # a version number that will be wrong on the build that mattered.
    # Written to a temp folder, not into the tree: `--clean` empties the build
    # directory, and a datas entry pointing at a file that was just deleted
    # fails the whole build.
    (str(build_stamp.write(ROOT, Path(tempfile.gettempdir()) / "mice_build")), "."),
]

# The model runtimes belong to Voice / Faces and their own Python environments. On a PC that has them in the user
# site, PyInstaller followed the lazy imports and packed 5 GB, which filled the drive (2026-12-10).
HEAVY = ["torch", "torchvision", "torchaudio", "transformers", "accelerate", "bitsandbytes", "llvmlite", "numba",
         "openvino", "openvino_tokenizers", "onnxruntime", "scipy", "av", "matplotlib", "sympy", "pandas",
         "tensorflow", "jax"]

a = Analysis(                                            # noqa: F821
    [str(ROOT / "main_python" / "main.py")],
    pathex=[str(ROOT / "main_python"), str(ROOT / "apps" / "camera"), str(ROOT / "apps" / "gacha")],
    binaries=[],
    datas=datas,
    hiddenimports=["hub_auth", "discovery", "mdns", "qr"],
    excludes=["tkinter", "unittest", "pydoc_data", *HEAVY],
    noarchive=False,
)
# Local installs and spoken audio live inside apps/ but are made on this PC
# (build_stamp.LOCAL_DIRS): never pack them, or the exe carries a 3.8 GB venv.
a.datas = [d for d in a.datas if not build_stamp.skipped(d[0], names=False)]
pyz = PYZ(a.pure)                                        # noqa: F821

_kill_running_exe()
exe = EXE(                                               # noqa: F821
    pyz, a.scripts, a.binaries, a.datas, [],
    name="MiceHub",
    console=True,
    icon=str(ROOT / "main_python" / "nong.ico"),
    upx=False,
    disable_windowed_traceback=False,
)
