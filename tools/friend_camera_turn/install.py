#!/usr/bin/env python3
"""Add (or --remove) the opt-in camera turn to a friend app's web page.

    python tools/friend_camera_turn/install.py [--remove]

Reconize has the choice built in (their 5fbd1ea) and so does the booth's source
(their f1b030d); this is for a booth installed from an older release.
It copies mice-camera-turn.js beside the page and adds one <script> line to its
index.html. The first index.html is kept in <MICE>/.local/backup. The booth's
page is its built copy (their git does not track it), so a rebuild drops the
line: run this again. Nothing turns until someone chooses (?cameraTurn=270).
"""
import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = "mice-camera-turn.js"
LINE = '<script src="/%s"></script>' % SCRIPT
APPS = {   # name: (index.html, folder served at "/"), beside the MICE folder
    "photobooth": ("Photobooth/Main/app/frontend/dist/index.html", "Photobooth/Main/app/frontend/dist"),
}


def one(name, index, public, backup, remove=False):
    if not index.is_file():
        return "not installed here"
    raw = index.read_bytes()
    line = LINE.encode()
    if remove:
        index.write_bytes(raw.replace(b"    " + line + b"\n", b"").replace(b"    " + line + b"\r\n", b""))
        (public / SCRIPT).unlink(missing_ok=True)
        return "removed"
    if line not in raw:
        at = raw.find(b"<head>")
        if at < 0:
            return "page has no <head>, left alone"
        end = raw.index(b"\n", at) + 1
        nl = b"\r\n" if raw[end - 2:end] == b"\r\n" else b"\n"
        backup.mkdir(parents=True, exist_ok=True)
        (backup / (name + "-index.html")).write_bytes(raw)
        index.write_bytes(raw[:end] + b"    " + line + nl + raw[end:])
    public.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / SCRIPT, public / SCRIPT)
    return "ready (off until chosen)"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--parent", default=str(ROOT.parent), help="folder holding the friend apps")
    ap.add_argument("--backup", default=str(ROOT / ".local" / "backup" / "camera_turn"))
    a = ap.parse_args(argv)
    for name, (index, public) in APPS.items():
        print("%-11s %s" % (name, one(name, Path(a.parent) / index, Path(a.parent) / public,
                                      Path(a.backup), a.remove)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
