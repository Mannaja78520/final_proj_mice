"""How long each answering service takes on THIS machine, and how long to wait for one.

Why (NUC no-GPU test, 2026-12-01): the think chain waited a fixed 20 s for the
local Ollama, then switched to the in-process HF model. On a CPU-only box the
switch is the slow way: Ollama would have answered in 23-41 s, the HF model took
105-340 s. Rule now: give up on a service only after waiting at least as long as
the next one in line is expected to take on this machine; a service on this
machine whose speed is not known yet is not assumed faster (it shares the busy CPU).

Learned from answers that succeeded (seconds per call, last `keep`), saved to
`.local/voice/think_speed.json` so a restart keeps it. Settings: config/voice.json
`thinkWait` (floorSeconds, capSeconds, margin, keep).
"""
import json
import threading
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / ".local" / "voice" / "think_speed.json"
DEFAULTS = {"floorSeconds": 20, "capSeconds": 180, "margin": 1.5, "keep": 20}
LOOPBACK = ("127.0.0.1", "localhost", "::1", "0.0.0.0")


def settings(cfg):
    got = dict(DEFAULTS)
    got.update({k: v for k, v in ((cfg or {}).get("thinkWait") or {}).items() if k in DEFAULTS})
    return got


def on_this_machine(prov):
    """True for the in-process model and for a service on a loopback address (e.g. Ollama)."""
    if (prov or {}).get("kind") == "local":
        return True
    host = urlparse(str((prov or {}).get("base") or "")).hostname or ""
    return host in LOOPBACK


def quantile(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


class SpeedBook:
    """Seconds per successful call, per (job, service). Thread safe; file is best effort."""

    def __init__(self, path=FILE, keep=20):
        self.path, self.keep = Path(path), int(keep)
        self._lock = threading.Lock()
        try:
            self._seen = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._seen = {}

    def record(self, job, pid, seconds):
        key = "%s:%s" % (job, pid)
        with self._lock:
            xs = (self._seen.get(key) or []) + [round(float(seconds), 3)]
            self._seen[key] = xs[-self.keep:]
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(self._seen), encoding="utf-8")
            except OSError:
                pass                                   # a read-only folder must not stop an answer

    def expect(self, job, pid, q=0.5):
        with self._lock:
            return quantile(self._seen.get("%s:%s" % (job, pid)) or [], q)

    def view(self):
        with self._lock:
            return {k: {"n": len(v), "p50": quantile(v, .5), "p95": quantile(v, .95)}
                    for k, v in self._seen.items()}


def wait_for(job, pid, rest, book, service, cfg, local_fast=None):
    """Seconds to wait for `pid` before the next service in `rest` gets the question.

    floor <= wait <= cap. At least margin x this service's own p95 here, and at least
    what the fastest of `rest` is expected to take. Unknown speed: a service on this
    machine counts as `cap` (not assumed faster), a remote one as `floor`. The
    in-process model counts as `floor` when `local_fast()` says it runs on a GPU.
    Nothing left to try: wait `cap`.
    """
    s = settings(cfg)
    floor, cap = float(s["floorSeconds"]), float(s["capSeconds"])
    own = book.expect(job, pid, .95)
    want = max(floor, own * float(s["margin"]) if own else 0.0)
    nxt = []
    for other in rest:
        e = book.expect(job, other)
        if e is None:
            prov = service(other)
            if prov.get("kind") == "local" and local_fast and local_fast():
                e = floor
            else:
                e = cap if on_this_machine(prov) else floor
        nxt.append(e)
    want = max(want, min(nxt) if nxt else cap)
    return min(cap, want)

