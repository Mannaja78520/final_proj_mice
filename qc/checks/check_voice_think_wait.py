"""The Voice waits for a slow model as long as its backup would take on this PC, never less.

NUC test 2026-12-01 (docs/experiments/experiment-records.md): with the CPU busy,
Ollama needed 23-41 s; the think chain gave up after a fixed 20 s and asked the
in-process HF model, which took 105-340 s. Now apps/voice/think_speed.py learns
each service's time per call on this PC and waits for one at least as long as
the next in line is expected to take; a backup on the same PC whose speed is not
known yet counts as slow (it shares the busy CPU), unless it runs on a GPU.

Driven through Brain.generate with a fake OpenAI-shape server (the "ollama" entry,
1.2 s per answer) and a stand-in for the HF model; floor/cap shrunk to 0.3/5 s.
Asserts on which one actually answered (Brain._jobs) and what the book learned.
Tested against fakes.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import qc as F

AREA = "voice"
TITLE = "the Voice never gives up on a model for a slower backup (wait from speed per PC)"
SLOW = False
MODEL_S = 1.2


class _Model(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):                                        # noqa: N802
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        time.sleep(MODEL_S)
        data = json.dumps({"choices": [{"message": {"content": "ห้องน้ำอยู่ชั้นหนึ่งครับ"}}]}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass                                              # the caller already gave up


def unit_part(t, ts):
    tmp = Path(tempfile.mkdtemp(prefix="qc_tw_"))
    try:
        cfg = {"thinkWait": {"floorSeconds": 20, "capSeconds": 180, "margin": 1.5}}
        provs = {"ollama": {"kind": "openai", "base": "http://127.0.0.1:11435/v1"}, "local": {"kind": "local"},
                 "groq": {"kind": "openai", "base": "https://api.groq.com/openai/v1"}}
        book = ts.SpeedBook(tmp / "b.json")
        w = ts.wait_for("think", "ollama", ["local"], book, provs.get, cfg, local_fast=lambda: False)
        t.ok(w == 180, "CPU-only PC, backup's speed unknown: wait up to the cap, not 20 s", "wait %r" % w)
        w = ts.wait_for("think", "ollama", ["local"], book, provs.get, cfg, local_fast=lambda: True)
        t.ok(w == 20, "backup model on a GPU: the old 20 s stays", "wait %r" % w)
        w = ts.wait_for("think", "ollama", ["groq"], book, provs.get, cfg)
        t.ok(w == 20, "a cloud backup (not sharing this PC) keeps 20 s", "wait %r" % w)
        w = ts.wait_for("think", "ollama", [], book, provs.get, cfg)
        t.ok(w == 180, "nothing left to ask: wait up to the cap", "wait %r" % w)
        for s in (100, 120, 140):
            book.record("think", "local", s)
        w = ts.wait_for("think", "ollama", ["local"], book, provs.get, cfg, local_fast=lambda: True)
        t.ok(w == 120, "a measured backup: wait at least its usual time here", "wait %r" % w)
        for s in (30, 31, 32):
            book.record("think", "ollama", s)
        w = ts.wait_for("think", "ollama", ["groq"], book, provs.get, cfg)
        t.ok(w == 48, "a service slow on this PC gets 1.5x its own p95", "wait %r" % w)
        again = ts.SpeedBook(tmp / "b.json")
        t.ok(again.expect("think", "local") == 120, "what was learned survives a restart", repr(again.view()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def brain_part(t, ts):
    spec = importlib.util.spec_from_file_location("mice_voice_service_tw", F.CODE / "apps" / "voice" / "service.py")
    svc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(svc)
    model = ThreadingHTTPServer(("127.0.0.1", 0), _Model)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    tmp = Path(tempfile.mkdtemp(prefix="qc_tw_b_"))
    try:
        cfg = json.loads((F.CODE / "config" / "voice.json").read_text(encoding="utf-8"))
        cfg.update({"faqAskAgain": 0, "presence": {"on": False}, "face": {"on": False},
                    "stt": {"enabled": False}, "scenario": "",
                    "thinkWait": {"floorSeconds": 0.3, "capSeconds": 5, "margin": 1.5}})
        cfg.setdefault("use", {})["think"] = ["ollama", "local"]
        cfg.setdefault("tts", {})["speakFirstSentence"] = False
        (tmp / "voice.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        (tmp / "qa.json").write_text(json.dumps({"faqs": []}), encoding="utf-8")
        b = svc.Brain(str(tmp / "voice.json"), str(tmp / "qa.json"))
        real_service = b.service
        fake = {"says": "fake", "kind": "openai", "base": "http://127.0.0.1:%d/v1" % model.server_address[1],
                "jobs": {"think": {"model": "fake", "maxTokens": 64, "temperature": 0}}}
        b.service = lambda pid: dict(fake) if pid == "ollama" else real_service(pid)
        backup = []
        b._generate_local = lambda *a, **k: (backup.append(1) or "สำรองตอบครับ", None)
        history = [{"role": "user", "content": "ห้องน้ำอยู่ไหน"}]

        def ask(on_gpu, learned=()):
            b._speed_book = ts.SpeedBook(tmp / ("book_%s.json" % time.time()))
            for s in learned:
                b._speed_book.record("think", "local", s)
            b._local_llm_on_gpu = lambda: on_gpu
            b._rest = {}
            backup.clear()
            reply, _why = b.generate(history, lang="th")
            return (b._jobs.get("think") or {}).get("by"), reply

        by, reply = ask(on_gpu=False)
        t.ok(by == "ollama" and not backup and "ห้องน้ำ" in (reply or ""),
             "CPU-only PC: the slow local model is waited for, the backup is not asked",
             "answered by %r, backup asked %d, reply %r" % (by, len(backup), reply))
        t.ok(abs((b._speed_book.expect("think", "ollama") or 0) - MODEL_S) < 0.8,
             "its time per answer is learned", repr(b._speed_book.view()))
        by, _ = ask(on_gpu=True)
        t.ok(by == "local" and backup, "backup on a GPU (fast): gives up at the floor as before",
             "answered by %r" % by)
        by, _ = ask(on_gpu=True, learned=(3, 3, 3))
        t.ok(by == "ollama" and not backup, "a backup measured slower here than the wait: not asked",
             "answered by %r" % by)
    finally:
        model.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "voice"))
    import think_speed as ts
    unit_part(t, ts)
    brain_part(t, ts)
