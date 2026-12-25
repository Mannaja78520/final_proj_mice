"""Who was seen, at which camera, when: folders a person can browse.

    cctv/activity/<camera>/<name(codename)>/2026-12-25_14-03-05.txt  (+ .jpg)

User 2026-12-25: keep a log and open it to check the face app got the right
person. The text is always written. The picture is written only when the
admin ticked "keep pictures" for that camera (Faces page); the caller decides
that, this file never asks. Nothing here leaves this PC and cctv/ is not in git.
"""
import threading
from datetime import datetime
from pathlib import Path

from face_history import local_when

# A person who stays in front of a camera is one entry. A new one is written
# only after they were not seen there for this long.
GAP_SECONDS = 60.0
_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    "%s%d" % (p, n) for p in ("COM", "LPT") for n in range(1, 10)}


def safe_name(text, fallback="unknown"):
    """`text` as one folder name Windows accepts; never a path."""
    out = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in str(text or ""))
    out = out.strip(" .")[:80].rstrip(" .")
    if not out:
        return fallback
    return "_" + out if out.split(".")[0].strip().upper() in _DEVICE_NAMES else out


class SightLog:
    def __init__(self, root, codes=None, gap=GAP_SECONDS):
        self.root = Path(root)
        self.codes = codes or (lambda: {})        # {name: codename}
        self.gap = float(gap)
        self.error = ""
        self._last = {}                           # (camera, who) -> when last seen
        self._lock = threading.Lock()

    def see(self, camera, face, when="", source="", jpeg=None):
        """One face in one picture. -> the text file written, or None."""
        stamp = local_when(when) or datetime.now()
        known = bool(face.get("known"))
        who = str((face.get("who") or face.get("id") or "") if known else "")
        code = str(face.get("codename") or "")
        key = (camera, who or code or "unknown")
        with self._lock:
            before = self._last.get(key)
            self._last[key] = stamp
            if before is not None and abs((stamp - before).total_seconds()) <= self.gap:
                return None
            if len(self._last) > 2000:
                self._last = {key: stamp}
        if who and not code:
            try:
                code = str(self.codes().get(who) or "")
            except Exception:                     # noqa: BLE001 - a name is enough
                code = ""
        label = "%s(%s)" % (who, code) if who and code else who or code or "unknown"
        folder = self.root / safe_name(camera, "camera") / safe_name(label)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            base = stamp.strftime("%Y-%m-%d_%H-%M-%S")
            n, path = 1, folder / (base + ".txt")
            while path.exists():
                n += 1
                path = folder / ("%s_%d.txt" % (base, n))
            if jpeg:
                path.with_suffix(".jpg").write_bytes(jpeg)
            box = face.get("box")
            score = face.get("score")
            path.write_text("".join("%s: %s\n" % row for row in (
                ("time", stamp.isoformat(sep=" ", timespec="seconds")),
                ("camera", camera),
                ("name", who or "-"),
                ("codename", code or "-"),
                ("recognised", "yes" if known else "no"),
                ("score", "-" if score is None else score),
                ("box", "-" if not box else " ".join(str(v) for v in box)),
                ("source", source or "-"),
                ("picture", path.with_suffix(".jpg").name if jpeg else "-"),
            )), encoding="utf-8")
        except OSError as e:                      # a full disk never stops the watcher
            self.error = "could not write the sighting log: %s" % e
            return None
        self.error = ""
        return path
