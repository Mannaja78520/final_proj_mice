"""On a PC with no graphics card the spoken answer gets the CPU first.

NUC test 2026-12-01 (docs/experiments/experiment-records.md, PC with the RTX
hidden and 6P+8E cores): with face recognition looking 10 times a second, one
answer took 18-37 s instead of 3 and one hearing 43-48 s instead of 6-8, and
the Voice held ~4.6 GB RAM, part of it a backup model that never answered first.
Two fixes, both harmless on a GPU PC:
  * the hub starts a partner app at its `priority` from config/partners.json
    (Reconize: belowNormal), so the Voice and the hub run first and faces take
    what is left. Windows children inherit the class; elsewhere `nice`.
  * the Voice preloads its own backup model at boot only when it answers first
    or would run on a GPU (local_llm._llm_worth_preloading).
Asserts on the command line / flags handed to Popen and on the preload decision.
Tested against fakes.
"""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import qc as F

AREA = "voice"
TITLE = "no graphics card: Voice gets the CPU before face recognition; no idle backup in RAM"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    import partner_launch as pl
    sys.path.insert(0, str(F.CODE / "tools"))
    from registry import strip_jsonc
    cfg = json.loads(strip_jsonc((F.CODE / "config" / "partners.json").read_text(encoding="utf-8")))
    t.ok(cfg["reconize"].get("priority") == "belowNormal", "Reconize is started below normal priority",
         repr(cfg["reconize"].get("priority")))
    with patch.object(pl.sys, "platform", "win32"):
        flags, line = pl.with_priority("belowNormal", 8, "python -m uvicorn")
    t.ok(flags == 8 | 0x4000 and line == "python -m uvicorn", "Windows: BELOW_NORMAL_PRIORITY_CLASS is added",
         "flags %r line %r" % (flags, line))
    with patch.object(pl.sys, "platform", "linux"):
        t.ok(pl.with_priority("belowNormal", 0, "x")[1] == "nice -n 10 x", "elsewhere: nice", "")
        t.ok(pl.with_priority(None, 0, "x") == (0, "x"), "no priority set: started as before", "")
    seen = []

    class _Proc:
        returncode = None

        def poll(self):
            return None

    def fake_popen(cmd, **kw):
        seen.append(cmd)
        return _Proc()
    with tempfile.TemporaryDirectory() as tmp:
        entry = {"name": "Fake", "folder": tmp, "priority": "belowNormal",
                 "launch": [{"name": "engine", "cwd": "", "run": ["python", "-c", "pass"],
                             "check": "http://127.0.0.1:9/"}]}
        with patch.object(pl.subprocess, "Popen", fake_popen), patch.object(pl.sys, "platform", "linux"), \
                patch.object(pl.children.CHILDREN, "adopt", lambda *a: None):
            pl._procs.clear()
            pl.start("qc-fake-prio", entry)
            pl._procs.clear()
    t.ok(seen and str(seen[0]).startswith("nice -n 10 "), "the partner's start line reaches Popen with its priority",
         repr(seen))

    sys.path.insert(0, str(F.CODE / "apps" / "voice"))
    import local_llm

    class _B(local_llm.LocalLlm):
        def __init__(self, chain, gpu):
            self._c, self._g = chain, gpu

        def chain(self, job):
            return self._c

        def _local_llm_on_gpu(self):
            return self._g
    t.ok(not _B(["ollama", "local"], False)._llm_worth_preloading(),
         "CPU-only PC, Ollama answers first: the backup is not preloaded", "")
    t.ok(_B(["ollama", "local"], True)._llm_worth_preloading(), "backup on a GPU: preloaded as before", "")
    t.ok(_B(["local"], False)._llm_worth_preloading(), "the backup answers first: preloaded as before", "")
