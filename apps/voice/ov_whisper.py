"""Thai hearing on an Intel built-in GPU / NPU through OpenVINO, only where it measured as good.

Why (NUC test 2026-12-01/02, docs/experiments/experiment-records.md): with no NVIDIA card
the Voice heard Thai with faster-whisper int8 on the CPU, ~8 s per clip on a 155H and
slower beside face recognition. The same model on the laptop's iGPU through OpenVINO:
2.99 s per clip, text as good (0.754 vs 0.741). Not every chip wins (the NPU fell below),
so tools/stt_ov_bench.py measures each PC once and saves the verdict in
.local/voice/stt_openvino.json; the Voice uses it only when that verdict names a device.
Data: config/stt_openvino.json. Any failure here = the CPU path, as before.
"""
import json
import os
import subprocess
import sys
import threading
import time
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "stt_openvino.json"
LOG = ROOT / ".local" / "voice" / "stt_openvino.log"
sys.path.insert(0, str(ROOT / "main_python"))
from resource_hardware import driver_identity, load_profiles, openvino_devices as devices


def load_config(path=CONFIG):
    sys.path.insert(0, str(ROOT / "tools"))
    from registry import strip_jsonc
    from ai_jobs import load_jobs, openvino_stt_candidates

    cfg = json.loads(strip_jsonc(Path(path).read_text(encoding="utf-8")))
    job = load_jobs(ROOT)["jobs"]["stt"]
    cfg.update(candidates=openvino_stt_candidates(load_profiles()), **job["tolerance"])
    return cfg


def folder(cfg, mid):
    """Where this model's OpenVINO export lives (per PC)."""
    return ROOT / cfg["folder"] / (mid.replace("/", "--") + "-" + cfg.get("weightFormat", "fp16"))


def cache_dir(cfg):
    return ROOT / cfg["folder"] / "cache"


def usable(cfg, dev, name):
    """OpenVINO's GPU plugin also lists an NVIDIA card (GPU.1 on the PC, 2026-12-02) and then
    cannot build for it: only devices whose name has a `deviceNameMust` part are candidates."""
    must = [m.lower() for m in cfg.get("deviceNameMust") or []]
    return dev.split(".")[0] not in ("GPU",) or not must or any(m in str(name).lower() for m in must)


def key(cfg, mid, version, devs):
    """A new chip, driver set, OpenVINO version, model revision or pass rule measures again."""
    row = cfg["models"].get(mid) or {}
    rule = json.dumps([cfg.get("candidates"), cfg.get("exactSlack", 0), cfg.get("deviceNameMust"),
                       driver_identity(int(time.monotonic() // 60))], sort_keys=True)
    return "|".join([mid, row.get("revision", ""), cfg.get("weightFormat", ""), version or "",
                     ",".join("%s=%s" % d for d in sorted(devs)), "rule=%08x" % (zlib.crc32(rule.encode()) & 0xffffffff)])


def log(text, path=LOG):
    line = "%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text)
    sys.stderr.write(line)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


class Verdicts:
    """The saved measurement per model: {mid: {key, choice: {device, beams} | None, why, ...}}."""

    def __init__(self, path=None):
        from ai_jobs import load_jobs

        self.path = Path(path) if path is not None else ROOT / load_jobs(ROOT)["jobs"]["stt"]["verdict"]

    def read(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def get(self, mid):
        return self.read().get(mid)

    def put(self, mid, row):
        """Write the row; a finished measurement it replaces stays in "earlier" (never thrown away)."""
        got = self.read()
        old = dict(got.get(mid) or {})
        earlier = old.pop("earlier", []) + ([old] if "choice" in old else [])
        got[mid] = dict(row, earlier=earlier) if earlier else row
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=self.path.parent, delete=False, encoding="utf-8") as stream:
            temp = Path(stream.name)
            json.dump(got, stream, indent=1, ensure_ascii=False)
        try:
            temp.replace(self.path)
        finally:
            temp.unlink(missing_ok=True)


def choice(mid, cfg=None, verdicts=None, probe=devices):
    """{device, beams} to hear `mid` with on this PC, or None (= the CPU path).

    None unless config lists the model, its export is on disk, and a saved measurement
    for exactly this PC/OpenVINO/model says a candidate passed.
    """
    try:
        cfg = cfg or load_config()
    except (OSError, ValueError):
        return None
    if mid not in cfg.get("models", {}):
        return None
    row = (verdicts or Verdicts()).get(mid) or {}
    if not row.get("choice") or not (folder(cfg, mid) / "openvino_encoder_model.xml").is_file():
        return None
    version, devs = probe()
    if row.get("key") != key(cfg, mid, version, devs):
        return None
    return row["choice"]


def low_priority_kwargs():
    """Popen options for a background job that must not slow the user's apps (user 2026-11-26)."""
    if os.name == "nt":
        return {"creationflags": 0x00004000 | getattr(subprocess, "CREATE_NO_WINDOW", 0)}   # BELOW_NORMAL
    return {"start_new_session": True, "preexec_fn": lambda: os.nice(10)}


def maybe_measure(mid, cfg=None, verdicts=None, probe=devices, popen=subprocess.Popen, now=time.time):
    """Start the one-time measurement in the background when this PC has none yet.

    Returns why (for the log). Never waits; the CPU path hears meanwhile.
    """
    if os.environ.get("MICE_AI_JOBS_MANAGED") == "1":
        return "managed by hub supervisor"
    try:
        cfg = cfg or load_config()
    except (OSError, ValueError):
        return "no config"
    if mid not in cfg.get("models", {}):
        return "model not listed"
    version, devs = probe()
    wanted = {c["device"] for c in cfg.get("candidates", [])}
    if not version or not any(d.split(".")[0] in wanted and usable(cfg, d, n) for d, n in devs):
        return "no OpenVINO GPU/NPU on this PC"
    verdicts = verdicts or Verdicts()
    row = verdicts.get(mid) or {}
    k = key(cfg, mid, version, devs)
    if row.get("key") == k and "choice" in row:
        return "measured already"
    if row.get("key") == k and now() - float(row.get("startedAt") or 0) < float(cfg.get("retryHours", 6)) * 3600:
        return "measuring"
    verdicts.put(mid, {"key": k, "startedAt": now()})
    from ai_jobs import command, load_jobs

    popen(command(ROOT, load_jobs(ROOT)["jobs"]["stt"], mid), cwd=str(ROOT), stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL, **low_priority_kwargs())
    log("stt %s: measuring OpenVINO (%s) in the background" % (mid, ", ".join(n for _d, n in devs)))
    return "started"


class _Segment:
    no_speech_prob = 0.0

    def __init__(self, text):
        self.text = text


class _Info:
    language_probability = 1.0

    def __init__(self, language):
        self.language = language


def speech_only(audio):
    """The voiced parts only, as faster-whisper's vad_filter gives the CPU path; whole clip if VAD fails."""
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        import numpy as np
        stamps = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=500, threshold=0.6))
        if not stamps:
            return audio
        return np.concatenate([audio[s["start"]:s["end"]] for s in stamps])
    except Exception:                                           # noqa: BLE001
        return audio


class OvWhisper:
    """Looks like a faster-whisper model to listener._transcribe: .transcribe(path, ...) -> (segments, info)."""

    batched = False                    # no BatchedInferencePipeline around it

    def __init__(self, mid, device, beams=5, cfg=None, pipeline=None):
        self.cfg = cfg or load_config()
        self.mid, self.device, self.beams = mid, device, int(beams)
        if pipeline is None:
            import openvino_genai as og
            cache_dir(self.cfg).mkdir(parents=True, exist_ok=True)
            pipeline = og.WhisperPipeline(str(folder(self.cfg, mid)), device, CACHE_DIR=str(cache_dir(self.cfg)))
        self._pipe = pipeline
        self._mu = threading.Lock()            # one generate at a time per compiled pipeline

    def transcribe(self, path, language=None, initial_prompt=None, **_ignored):
        from faster_whisper import decode_audio
        lang = language or (self.cfg["models"].get(self.mid) or {}).get("language")
        audio = speech_only(decode_audio(path))
        gen = self._pipe.get_generation_config()
        for k, v in (self.cfg.get("generation") or {}).items():
            setattr(gen, k, v)
        gen.num_beams = self.beams
        if lang:
            gen.language = "<|%s|>" % lang
        if self.cfg.get("usePrompt") and initial_prompt:
            gen.initial_prompt = initial_prompt
        try:
            with self._mu:
                got = self._pipe.generate(audio.tolist() if hasattr(audio, "tolist") else list(audio), gen)
        except Exception as e:                                  # noqa: BLE001
            # "openvino" in the text: listener.hear reloads the CPU model and hears again.
            raise RuntimeError("openvino %s: %s" % (self.device, e)) from e
        texts = getattr(got, "texts", None)
        text = "".join(texts) if texts else str(got)
        return [_Segment(text.strip())], _Info(lang)
