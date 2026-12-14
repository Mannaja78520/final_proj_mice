"""A small piece of the event videos from the public Drive folder (user 2026-12-04: the machine downloads them itself,
only a subset, never through git). Needs the `gdown` package; it is installed into the python that runs the test when missing."""
import subprocess
import sys
from pathlib import Path


class DriveVideos:
    def __init__(self, cfg, lister=None, fetcher=None, installer=None):
        self.cfg = cfg
        self.lister, self.fetcher, self.installer = lister or self.gdown_list, fetcher or self.gdown_fetch, installer or self.pip_gdown

    # ---- choosing --------------------------------------------------------------------------------
    def pick(self, items):
        """items = [(path inside the folder, id)] -> the subset: `perFolder` videos from each folder in cfg["folders"]."""
        exts = tuple(e.lower() for e in self.cfg.get("extensions", [".mkv", ".mp4"]))
        chosen = []
        for folder in self.cfg.get("folders", []):
            rows = sorted((p, i) for p, i in items if p.split("/")[0] == folder and p.lower().endswith(exts))
            chosen += rows[:int(self.cfg.get("perFolder", 2))]
        return chosen

    # ---- the real downloader (gdown), swapped for fakes in the QC check --------------------------
    def gdown_list(self):
        import gdown
        got = gdown.download_folder(self.cfg["folderUrl"], skip_download=True, quiet=True, use_cookies=False)
        return [(f.path.replace("\\", "/"), f.id) for f in got]

    @staticmethod
    def gdown_fetch(file_id, target):
        import gdown
        Path(target).parent.mkdir(parents=True, exist_ok=True)
        return gdown.download(id=file_id, output=str(target), quiet=True, use_cookies=False)

    @staticmethod
    def pip_gdown():
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "gdown"], check=True, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    # ---- the job ---------------------------------------------------------------------------------
    def run(self, folder):
        """Download the subset into `folder`. {"files": [{name, bytes}], "failed": [...]}; raises when the list cannot be read."""
        try:
            import gdown  # noqa: F401
        except ImportError:
            self.installer()
        items = self.lister()
        folder = Path(folder)
        files, failed = [], []
        for path, file_id in self.pick(items):
            target = folder / path
            if not (target.is_file() and target.stat().st_size > 0):
                try:
                    self.fetcher(file_id, target)
                except Exception as exc:                 # one bad file must not stop the others
                    failed.append("%s: %s" % (path, str(exc)[:120]))
                    continue
            if target.is_file() and target.stat().st_size > 0:
                files.append({"name": path, "bytes": target.stat().st_size})
            else:
                failed.append("%s: nothing downloaded" % path)
        return {"files": files, "failed": failed, "listed": len(items)}

    def frames(self, folder, every=10, most=120):
        """Every `every`-th picture of each downloaded video (at most `most` per video), as numbered jpg files next to it.
        Needs opencv; returns the count."""
        try:
            import cv2
        except ImportError:
            return 0
        total = 0
        for video in sorted(Path(folder).rglob("*")):
            if video.suffix.lower() not in (".mkv", ".mp4", ".avi", ".mov"):
                continue
            out = video.with_suffix("")
            out.mkdir(exist_ok=True)
            cap = cv2.VideoCapture(str(video))
            n = kept = 0
            while kept < most:
                ok, img = cap.read()
                if not ok:
                    break
                if n % every == 0:
                    cv2.imwrite(str(out / ("%06d.jpg" % n)), img)
                    total += 1
                    kept += 1
                n += 1
            cap.release()
        return total
