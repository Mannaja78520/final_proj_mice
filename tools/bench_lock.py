"""Cross-process timing lock shared by benchmark entry points."""
import os
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PC_ROOT = next((p.parent for p in ROOT.parents if p.name == ".claude"), ROOT)


@contextmanager
def timing_lock(name, path=None, delay=10, sleep=time.sleep):
    path = Path(path or os.environ.get("MICE_BENCH_LOCK") or PC_ROOT / ".local/perf/BENCH_LOCK")
    path.parent.mkdir(parents=True, exist_ok=True)
    owner = f"{name} pid={os.getpid()} {datetime.now().astimezone().isoformat()}\n"
    while True:
        try:
            stream = path.open("x", encoding="utf-8", newline="")
        except FileExistsError:
            sleep(delay)
        else:
            break
    try:
        with stream:
            stream.write(owner)
        yield
    finally:
        try:
            if path.read_text(encoding="utf-8") == owner:
                path.unlink()
        except FileNotFoundError:
            pass
