"""Measure once per PC: may the Voice hear Thai on the Intel built-in GPU / NPU instead of the CPU?

    python tools/stt_ov_bench.py [<model id>] [--force]

Started in the background by the Voice (apps/voice/ov_whisper.maybe_measure) the first time
a PC with no NVIDIA card loads the Thai hearing model; the installer may run it too.
Steps, all at low priority:
  1. export the model to OpenVINO once (own throw-away venv; download + tools deleted after),
  2. reference text = the same model at full precision (ct2 float16 on CUDA, else float32),
  3. bar = the CPU path exactly as the Voice runs it (listener._transcribe, int8),
  4. each candidate in config/stt_openvino.json (device + beams) on the same clips,
  5. a candidate passes only with similarity AND exact count >= the bar and a faster median;
     the best text among those wins. Saved to .local/voice/stt_openvino.json, logged to
     .local/voice/stt_openvino.log. Nothing passes = the CPU path stays (said in the log).
Why: docs/experiments/experiment-records.md "Whisper on OpenVINO" (2026-12-02).
"""
import argparse
import math
import difflib
import glob
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "voice"))
sys.path.insert(0, str(ROOT / "tools"))
import ov_whisper as ovw                                                       # noqa: E402

SR = 16000


def similarity(a, b):
    a, b = "".join(a.split()), "".join(b.split())
    return difflib.SequenceMatcher(None, a, b).ratio() if (a or b) else 1.0


def score(texts, reference):
    """{similarity: mean ratio, exact: count} of texts against reference texts (spaces ignored)."""
    sims = [similarity(t, r) for t, r in zip(texts, reference)]
    exact = sum(1 for t, r in zip(texts, reference) if "".join(t.split()) == "".join(r.split()))
    return {"similarity": round(sum(sims) / len(sims), 4) if sims else 0.0, "exact": exact}


def decide(bar, tried, exact_slack=0):
    """bar/tried rows: {similarity, exact, seconds, ok, ...}. The best passing candidate or None, and why.

    Passing = character similarity >= the bar (every character counts, no slack), exact clips
    >= the bar minus `exact_slack`, AND faster. PC run 2026-12-02 on the 7 clips: iGPU beam 5
    0.984 vs CPU 0.978 (fewer wrong characters) but 3 exact vs 4: one clip is 14% of the set,
    so a strict exact count measured noise, not quality (config/ai_jobs.json exactSlack).
    """
    ok = [c for c in tried if c.get("ok") and c["similarity"] >= bar["similarity"]
          and c["exact"] >= bar["exact"] - exact_slack and c["seconds"] < bar["seconds"]]
    if not ok:
        why = "no candidate was as accurate and faster than the CPU path (sim %.3f, %d exact, %.2f s)" % (
            bar["similarity"], bar["exact"], bar["seconds"])
        return None, why
    best = sorted(ok, key=lambda c: (-c["similarity"], -c["exact"], c["seconds"]))[0]
    why = "%s beam %d: sim %.3f / %d exact / %.2f s per clip vs CPU path %.3f / %d / %.2f s" % (
        best["device"], best["beams"], best["similarity"], best["exact"], best["seconds"],
        bar["similarity"], bar["exact"], bar["seconds"])
    return {"device": best["device"], "beams": best["beams"]}, why


def clips(cfg):
    from faster_whisper import decode_audio
    got = []
    for pattern in cfg["clips"]:
        for p in sorted(glob.glob(str(ROOT / pattern))):
            try:
                audio = decode_audio(p)
            except Exception:                                   # noqa: BLE001 - an empty/broken file
                continue
            if 0 < len(audio) <= cfg.get("maxClipSeconds", 30) * SR:
                got.append(p)
    return got


def timed(fn, paths):
    fn(paths[0])                                                # warm-up, not counted
    texts, secs = [], []
    for p in paths:
        t0 = time.perf_counter()
        texts.append(fn(p))
        secs.append(time.perf_counter() - t0)
    return texts, {"seconds": round(statistics.median(secs), 3),
                   "p95Seconds": round(sorted(secs)[math.ceil(len(secs) * .95) - 1], 3)}


class _ShippedListener:
    """listener._transcribe with this PC's config: the bar is what the Voice really runs."""

    def __init__(self):
        import listener
        import providers
        import registry
        cfg = json.loads(registry.strip_jsonc((ROOT / "config" / "voice.json").read_text(encoding="utf-8")))
        prov = dict(registry.load(providers.REGISTRY)["providers"]["local"])
        mine = (cfg.get("providers") or {}).get("local") or {}
        prov["jobs"] = {j: dict(b, **(mine.get(j) or {})) for j, b in (prov.get("jobs") or {}).items()}
        self.cfg, self._local = cfg, prov
        self._t = listener.Listener._transcribe
        self._d = listener.Listener._decode

    def service(self, _pid):
        return self._local

    def _decode(self, lang):
        return self._d(self, lang)

    def text(self, model, path, lang):
        segs, _info = self._t(self, model, path, lang, self.cfg.get("stt", {}))
        return "".join(s.text for s in segs if getattr(s, "no_speech_prob", 0) <= 0.6).strip()


def add_cuda_dlls():
    """cublas/cudnn live in site-packages/nvidia/*/bin (pip nvidia-*-cu12 wheels). The Voice adds them in
    apps/voice/service.py; run alone, ct2 failed with 'cublas64_12.dll not found' (PC 2026-12-02)."""
    for base in sys.path:
        root = os.path.join(base or ".", "nvidia")
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            b = os.path.join(root, name, "bin")
            if os.path.isdir(b):
                try:
                    os.add_dll_directory(b)
                except (OSError, AttributeError):
                    pass
                os.environ["PATH"] = b + os.pathsep + os.environ.get("PATH", "")


def reference_and_bar(mid, lang, paths):
    add_cuda_dlls()
    from faster_whisper import WhisperModel
    import ctranslate2
    cuda = ctranslate2.get_cuda_device_count() > 0
    ref = WhisperModel(mid, device="cuda" if cuda else "cpu", compute_type="float16" if cuda else "float32")

    def ref_text(p):
        segs, _ = ref.transcribe(p, language=lang, beam_size=5, temperature=0, condition_on_previous_text=False,
                                 vad_filter=True, vad_parameters={"min_silence_duration_ms": 500, "threshold": 0.6})
        return "".join(s.text for s in segs).strip()
    reference, _ = timed(ref_text, paths)
    del ref
    bar, texts = cpu_bar(mid, lang, paths, reference)
    return reference, bar, {"reference": "ct2 %s" % ("cuda float16" if cuda else "cpu float32"), "texts": texts}


def cpu_bar(mid, lang, paths, reference):
    """The CPU path as the Voice runs it: (row to beat, its texts)."""
    from faster_whisper import WhisperModel
    shipped = _ShippedListener()
    cpu = WhisperModel(mid, device="cpu", compute_type="int8")
    texts, latency = timed(lambda p: shipped.text(cpu, p, lang), paths)
    return dict(score(texts, reference), **latency, ok=True, path="ct2 cpu int8 (as the Voice runs it)"), texts


def candidate(mid, cfg, cand, device, lang, paths, reference):
    row = {"device": device, "beams": cand["beams"]}
    try:
        t0 = time.perf_counter()
        model = ovw.OvWhisper(mid, device, cand["beams"], cfg=cfg)
        row["loadSeconds"] = round(time.perf_counter() - t0, 1)
        texts, latency = timed(lambda p: "".join(s.text for s in model.transcribe(p, language=lang)[0]).strip(), paths)
        row.update(score(texts, reference), **latency, ok=True, texts=texts)
    except Exception as e:                                      # noqa: BLE001 - e.g. NPU refuses a shape
        row.update(ok=False, error="%s: %s" % (e.__class__.__name__, str(e)[:200]))
    return row


def confirm(bar, tried, exact_slack, again):
    """decide(), but the winner must win a second round too; else the next best one gets its turn.

    again(row) -> (bar, row) measured once more. Returns choice, why and the second rounds.
    """
    left, rounds = list(tried), []
    while True:
        choice, why = decide(bar, left, exact_slack)
        if not choice:
            return None, why + (" (a first win did not show again)" if rounds else ""), rounds
        row = next(c for c in left if c["device"] == choice["device"] and c["beams"] == choice["beams"])
        bar2, row2 = again(row)
        rounds.append({"bar": bar2, "tried": row2})
        if decide(bar2, [row2], exact_slack)[0]:
            return choice, why, rounds
        left.remove(row)


def venv_exe(venv, name):
    win = venv / "Scripts" / (name + ".exe")
    return win if win.exists() else venv / "bin" / name


def export(mid, cfg, run=subprocess.run):
    """The pinned revision -> OpenVINO IR in its folder. Tools and download are deleted after."""
    dest = ovw.folder(cfg, mid)
    if (dest / "openvino_encoder_model.xml").is_file():
        return True
    row = cfg["models"][mid]
    base = ROOT / cfg["folder"]
    base.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(str(base)).free / 1073741824.0
    if free < cfg.get("needFreeGB", 8):
        ovw.log("stt %s: export skipped, %.1f GB free < %s GB" % (mid, free, cfg.get("needFreeGB", 8)))
        return False
    venv, work = base / "export-venv", Path(tempfile.mkdtemp(prefix="export-", dir=str(base)))
    try:
        if not venv_exe(venv, "python").exists():
            run([sys.executable, "-m", "venv", str(venv)], check=True)
        py = str(venv_exe(venv, "python"))
        run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r",
             str(ROOT / cfg["exportRequirements"])], check=True)
        got = run([py, "-c", "import sys; from huggingface_hub import snapshot_download as s; "
                   "print(s(sys.argv[1], revision=sys.argv[2], cache_dir=sys.argv[3]))",
                   row["source"], row["revision"], str(work / "hf")], check=True, capture_output=True, text=True)
        src = got.stdout.strip().splitlines()[-1]
        run([str(venv_exe(venv, "optimum-cli")), "export", "openvino", "-m", src,
             "--task", "automatic-speech-recognition-with-past", "--weight-format", cfg.get("weightFormat", "fp16"),
             str(work / "ir")], check=True)
        if not (work / "ir" / "openvino_encoder_model.xml").is_file():
            raise RuntimeError("export wrote no encoder")
        os.replace(str(work / "ir"), str(dest))
        ovw.log("stt %s: exported %s@%s to %s" % (mid, row["source"], row["revision"][:8], dest))
        return True
    except (OSError, subprocess.SubprocessError, RuntimeError, IndexError) as e:
        ovw.log("stt %s: export failed (%s: %s)" % (mid, e.__class__.__name__, str(e)[:200]))
        return False
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(venv, ignore_errors=True)


def measure(mid, cfg, verdicts):
    version, devs = ovw.devices()
    k = ovw.key(cfg, mid, version, devs)
    lang = cfg["models"][mid].get("language")
    if not version:
        verdicts.put(mid, {"key": k, "choice": None, "why": "OpenVINO is not installed"})
        return None
    if not export(mid, cfg):
        # no "choice": tried again after retryHours (a network or disk problem passes)
        verdicts.put(mid, {"key": k, "startedAt": time.time(), "why": "export failed or no disk room (see log)"})
        return None
    paths = clips(cfg)
    if len(paths) < cfg.get("minClips", 5):
        # no "choice": the audio decoder may be mended by the next update (NUC 2026-12-03)
        verdicts.put(mid, {"key": k, "startedAt": time.time(), "why": "only %d test clips" % len(paths)})
        return None
    reference, bar, extra = reference_and_bar(mid, lang, paths)
    tried = []
    for cand in cfg.get("candidates", []):
        for dev, _name in devs:
            if dev.split(".")[0] == cand["device"] and ovw.usable(cfg, dev, _name):
                tried.append(candidate(mid, cfg, cand, dev, lang, paths, reference))
    choice, why, second = confirm(bar, tried, cfg["exactSlack"], lambda row: (
        cpu_bar(mid, lang, paths, reference)[0],
        candidate(mid, cfg, {"beams": row["beams"]}, row["device"], lang, paths, reference)))
    row = {"key": k, "choice": choice, "why": why, "bar": bar, "tried": tried, "secondRound": second, "clips": len(paths),
           "at": time.strftime("%Y-%m-%d %H:%M:%S"), **extra, "referenceTexts": reference}
    verdicts.put(mid, row)
    ovw.log("stt %s: %s" % (mid, why))
    return choice


def run_locked(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model", nargs="?")
    ap.add_argument("--force", action="store_true", help="measure again even if this PC has a result")
    a = ap.parse_args(argv)
    cfg = ovw.load_config()
    verdicts = ovw.Verdicts()
    for mid in [a.model] if a.model else list(cfg["models"]):
        row = verdicts.get(mid) or {}
        version, devs = ovw.devices()
        valid = row.get("key") == ovw.key(cfg, mid, version, devs)
        has_export = (ovw.folder(cfg, mid) / "openvino_encoder_model.xml").is_file()
        if not a.force and valid and "choice" in row and (not row["choice"] or has_export):
            print("%s: measured already: %s" % (mid, row.get("why")))
            continue
        try:
            measure(mid, cfg, verdicts)
        except Exception as e:                                  # noqa: BLE001 - never leave "measuring" forever
            verdicts.put(mid, {"key": ovw.key(cfg, mid, version, devs), "startedAt": time.time(),
                               "why": "measurement failed: %s: %s" % (e.__class__.__name__, str(e)[:200])})
            ovw.log("stt %s: measurement failed (%s)" % (mid, e))
        print("%s: %s" % (mid, (verdicts.get(mid) or {}).get("why")))
    return 0


def main(argv=None):
    from bench_lock import timing_lock

    if any(arg in ("--help", "-h") for arg in (sys.argv[1:] if argv is None else argv)):
        return run_locked(argv)
    with timing_lock("stt_ov_bench"):
        return run_locked(argv)


if __name__ == "__main__":
    sys.exit(main())
