"""The opt-in camera turn for friend pages (user 2026-12-04: sideways camera).

Installs into throwaway copies: one script line and one file, the first page
kept as a backup, a second run adds nothing, --remove gives the bytes back.
"""
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "the friend pages' camera turn installs once and removes cleanly"
SOLO = False


def run(t):
    sys.path.insert(0, str(F.CODE / "tools" / "friend_camera_turn"))
    import install as I
    tmp = Path(tempfile.mkdtemp(prefix="mice_turn_"))
    page = b"<html>\r\n  <head>\r\n    <title>x</title>\r\n  </head>\r\n</html>\r\n"
    for index, public in I.APPS.values():
        (tmp / index).parent.mkdir(parents=True, exist_ok=True)
        (tmp / index).write_bytes(page)
    args = ["--parent", str(tmp), "--backup", str(tmp / "backup")]
    I.main(args)
    I.main(args)
    for name, (index, public) in I.APPS.items():
        got = (tmp / index).read_bytes()
        t.ok(got.count(I.LINE.encode()) == 1 and (tmp / public / I.SCRIPT).is_file()
             and (tmp / "backup" / (name + "-index.html")).read_bytes() == page,
             name + ": one line, the script beside the page, the first page backed up", got)
    I.main(args + ["--remove"])
    t.ok(all((tmp / i).read_bytes() == page and not (tmp / p / I.SCRIPT).exists()
             for i, p in I.APPS.values()), "remove gives both pages back unchanged")
    js = (F.CODE / "tools" / "friend_camera_turn" / I.SCRIPT).read_text(encoding="utf-8")
    t.contains(js, "[90, 180, 270].indexOf(deg) < 0", "nothing changes until a turn is chosen")
