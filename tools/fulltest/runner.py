"""The steps of the full test, one after another, each leaving a plain result: ok, failed or skipped (with the reason).

Nothing here talks to the machine directly: commands go through `run`, the graphics chip through the guard, the pack and
the videos through their own classes, so tests can swap them for fakes. Order: hardware, QC, pack, videos, speed tests
(+ faces, if the pack is there), summary."""
import json
import shutil
import time
from pathlib import Path

from fulltest.progress import LogProbe, Progress


class Result(dict):
    def __init__(self, name, status, why="", seconds=0.0, **more):
        super().__init__(name=name, status=status, why=why, seconds=round(seconds, 1), **more)


class FullTest:
    def __init__(self, root, out, cfg, opt, say, run, guard, pack, videos, probe, python, progress=None):
        """root = the MICE_system folder, out = this run's own folder, opt = the options (zip, sha256, qc, videos, label, ...),
        run(cmd, log, env=None, timeout=None) -> exit code, progress = a fulltest.progress.Progress (made here when None), probe() -> {cpu, ramGB, gpus, npu, nvidiaVramGB} (installer's Hardware.probe)."""
        self.root, self.out, self.cfg, self.opt, self.say = Path(root), Path(out), cfg, opt, say
        self.run, self.guard, self.pack, self.videos, self.probe, self.python = run, guard, pack, videos, probe, python
        self.results, self.facetest, self.hw = [], None, {}
        self.progress = progress or self.make_progress()

    # ---- the plan --------------------------------------------------------------------------------
    def make_progress(self):
        """The percent shown while it runs: each step's log is read for how far it is (config/full_test.json progress.probes)."""
        spec, probes = self.cfg["progress"], {}
        for name, p in spec.get("probes", {}).items():
            base = self.root if p.get("root") == "code" else self.out
            probes[name] = LogProbe(base / p["log"], p.get("total"), p.get("tick"), p.get("ratio"))
        return Progress(self.out, spec, self.say, probes=probes, label=getattr(self.opt, "label", ""))

    def go(self):
        self.out.mkdir(parents=True, exist_ok=True)
        pr = self.progress
        if self.opt.qc == "none":
            pr.skip("qc")                                             # known from the start: not part of the total
        if self.opt.no_videos:
            pr.skip("videos")
        pr.update(force_say=True)
        pr.start()
        for name, step in ("hardware", self.hardware), ("qc", self.qc), ("facepack", self.facepack), ("videos", self.event_videos), ("speed", self.speed):
            began = time.time()
            pr.begin(name)
            try:
                res = step()
            except Exception as exc:                                  # one broken step must not hide the others
                res = Result(name, "failed", "%s: %s" % (type(exc).__name__, str(exc)[:200]))
            res["seconds"] = round(time.time() - began, 1)
            self.results.append(res)
            pr.finish(name, res["status"])
            self.say("%-10s %-8s %s" % (res["name"], res["status"].upper(), res["why"]))
        pr.stop()
        self.write_summary()
        return 1 if any(r["status"] == "failed" for r in self.results) else 0

    # ---- steps -----------------------------------------------------------------------------------
    def hardware(self):
        """What this PC is: the processor and the graphics apart (the same rule the installer uses)."""
        import resource_hardware as hw
        info = self.probe()
        adapters = list(info.get("gpus", [])) + ([{"name": "NPU", "vendor": "intel", "kind": "npu"}] if info.get("npu") else [])
        kinds = hw.split_hardware(adapters, info.get("cpu", ""), info.get("nvidiaVramGB", 0.0), hw.load_vendors())
        self.hw = dict(info, kinds=kinds, label=self.opt.label)
        (self.out / "hardware.json").write_text(json.dumps(self.hw, indent=1, ensure_ascii=False), encoding="utf-8")
        return Result("hardware", "ok", "%s | %s GB | processor %s, card %s, built-in graphics %s" % (
            info.get("cpu", "?"), info.get("ramGB", "?"), kinds["cpuVendor"], kinds["dgpu"], kinds["igpu"]))

    def qc(self):
        mode = self.opt.qc
        if mode == "none":
            return Result("qc", "skipped", "left out (--qc none)")
        spec = self.cfg["qc"]
        cmd = [self.python] + [a for a in spec[mode]]
        cmd[1] = str(self.root / cmd[1])
        rc = self.run(cmd, self.out / "qc.log", cwd=self.root, timeout=spec["timeoutSeconds"])
        return Result("qc", "ok" if rc == 0 else "failed", "quality checks %s (log: qc.log)" % ("all passed" if rc == 0 else "exit code %s" % rc))

    def facepack(self):
        """The secret face pack: given as a path (option or env), picked in a window, or left out and said so."""
        path = self.opt.zip
        if not path and self.opt.can_ask:
            path = self.pack.pick_in_window()
        if not path:
            return Result("facepack", "skipped", "no face test zip given (--zip PATH, MICE_FACETEST_ZIP, or choose it in the window): face tests on the real pictures are NOT run")
        got = self.pack.verify(path, self.opt.sha256)
        (self.out / "pack.json").write_text(json.dumps(got, indent=1), encoding="utf-8")
        into = self.pack.unpack(path, self.root / ".local" / "full_test" / "pack")
        self.facetest = self.pack.find_facetest(into)
        if not self.facetest:
            return Result("facepack", "failed", "the zip has no facetest.py (is it the right zip?)")
        return Result("facepack", "ok", "checked (%s, sha256 %s...) and unpacked to .local/full_test/pack" % (got["how"], got["sha256"][:12]))

    def event_videos(self):
        if self.opt.no_videos:
            return Result("videos", "skipped", "left out (--no-videos)")
        cfg = self.cfg["videos"]
        folder = self.root / ".local" / "full_test" / "videos"
        got = self.videos.run(folder)
        if not got["files"]:
            return Result("videos", "failed", "no video could be downloaded: %s" % "; ".join(got["failed"] or ["the folder list was empty"]))
        pictures = self.videos.frames(folder, cfg.get("frameEvery", 10), cfg.get("framesPerVideo", 120))
        (self.out / "videos.json").write_text(json.dumps(dict(got, pictures=pictures), indent=1), encoding="utf-8")
        note = "face scoring of the video pictures is not automated yet (config/full_test.json videos.faceCommand is empty)"
        cmd = [w.format(py=self.python, facetest=self.facetest or "", reconize=self.reconize() or "", frames=folder, out=self.out / "video_faces.json")
               for w in cfg.get("faceCommand", [])]
        if cmd and self.facetest and self.reconize():
            rc = self.run(cmd, self.out / "video_faces.log", timeout=self.cfg["bench"]["timeoutSeconds"])
            note = "face scoring of the video pictures %s" % ("done (video_faces.json)" if rc == 0 else "FAILED (video_faces.log)")
        return Result("videos", "ok" if not got["failed"] else "failed", "%d video(s), %d picture(s) kept for the faces; %s%s" % (
            len(got["files"]), pictures, note, "; could not get: " + "; ".join(got["failed"]) if got["failed"] else ""))

    def speed(self):
        """Every app on every chip (docs/experiments/2026-12-03_nuc/run_all.py), run from a copy so git stays clean."""
        spec = self.cfg["bench"]
        ok, pct = self.guard.check()
        if not ok:
            return Result("speed", "skipped", "another program is using the graphics chip (%.0f %%, limit %s %%): speed tests would measure it. Close it and run again" % (pct, spec["gpuBusyPercent"]))
        work = self.out / "experiments"
        shutil.copytree(self.root / spec["folder"], work, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "run_all_*.log"))
        cmd = [self.python, str(work / spec["script"]), str(self.root), "--label", self.opt.label]
        faces = bool(self.facetest and self.reconize())
        self.progress.set_weight("speed", self.progress.weight["speed"] + (self.cfg["progress"]["facePairsMinutes"] if faces else 0))
        if faces:
            cmd += ["--reconize", str(self.reconize()), "--facetest", str(self.facetest)]
        rc = self.run(cmd, self.out / "speed.log", timeout=spec["timeoutSeconds"])
        report = work / "report.md"
        note = "" if faces else "; face tests NOT run (%s)" % ("Reconize not found next to MICE" if self.facetest else "no face zip")
        if rc != 0 or not report.is_file():
            return Result("speed", "failed", "run_all exit code %s%s (log: speed.log)" % (rc, note))
        return Result("speed", "ok", "report with charts: %s%s" % (report, note))

    # ---- helpers ---------------------------------------------------------------------------------
    def reconize(self):
        """Reconize's backend folder next to MICE_system, or None."""
        f = self.cfg["friend"]
        for name in f["folderNames"]:
            for base in (self.root.parent / name,):
                if (base / f["backend"]).is_dir():
                    return base / f["backend"]
        return None

    def write_summary(self):
        skipped = [r for r in self.results if r["status"] == "skipped"]
        failed = [r for r in self.results if r["status"] == "failed"]
        lines = ["# MICE full test: %s, %s" % (self.opt.label, time.strftime("%Y-%m-%d %H:%M")), "",
                 "Result: %s" % ("FAILED in %d step(s)" % len(failed) if failed else "everything that ran passed" + (", but %d step(s) were left out" % len(skipped) if skipped else "")),
                 "", "| step | result | what happened |", "|---|---|---|"]
        lines += ["| %s | %s | %s |" % (r["name"], r["status"], r["why"].replace("|", "/")) for r in self.results]
        if skipped:
            lines += ["", "## Left out, on purpose or for lack of something", ""] + ["- **%s**: %s" % (r["name"], r["why"]) for r in skipped]
        (self.out / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (self.out / "summary.json").write_text(json.dumps(self.results, indent=1, ensure_ascii=False), encoding="utf-8")
