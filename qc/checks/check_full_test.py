"""The one-command full test (tools/full_test.py, test.ps1): runs every step, leaves out what it cannot do AND SAYS SO.

User 2026-12-04: one command like the installer that runs QC, every app on every chip, the secret face pack (given as a zip
path or chosen in a window, checked by sha256, unpacked by the tool), and a few event videos; no zip = everything else
still runs; skip the speed tests while another program uses the graphics chip above 20 %.
Runs the real classes against fakes for commands, the graphics reading and Google Drive. What a fake cannot prove (a real
Windows PC, the real 126-person pack, a real Drive download) is listed in docs/FULL_TEST.md."""
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from types import SimpleNamespace

import qc as F

AREA = "tools"
TITLE = "the full test runs every step, checks the face zip, skips for a busy graphics chip, and says what it left out"


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    sys.path.insert(0, str(F.CODE / "main_python"))
    import registry
    from fulltest.guard import BusyGuard
    from fulltest.pack import FacePack, PackError
    from fulltest.runner import FullTest
    from fulltest.videos import DriveVideos
    cfg = registry.load(F.CODE / "config" / "full_test.json")
    box = Path(tempfile.mkdtemp(prefix="qc_fulltest_"))
    try:
        # ---- config: every file it names exists, the Drive folder is the public one --------------------------------
        t.ok((F.CODE / cfg["bench"]["folder"] / cfg["bench"]["script"]).is_file(), "the speed-test script named in config/full_test.json exists")
        t.ok(all((F.CODE / cfg["qc"][k][0]).is_file() for k in ("full", "changed")), "the QC command named in config/full_test.json exists")
        t.ok(cfg["videos"]["folderUrl"].startswith("https://drive.google.com/drive/folders/") and cfg["bench"]["gpuBusyPercent"] == 20,
             "the Drive folder is a public Drive link and the busy limit is 20 %")

        # ---- the face zip -----------------------------------------------------------------------------------------
        def make_zip(name, files):
            p = box / name
            with zipfile.ZipFile(p, "w") as z:
                for n, data in files.items():
                    z.writestr(n, data)
            return p
        good = make_zip("pack.zip", {"mice_nuc_all/facetest/facetest.py": "print(1)", "mice_nuc_all/facetest/db/a.txt": "x"})
        pack = FacePack([{"name": "test pack", "prefix": "ab", "suffix": "cd"}])
        got = pack.verify(good)
        t.ok(got["how"] == "unchecked" and len(got["sha256"]) == 64, "a zip without a given sha256 is verified as whole and reported 'unchecked'", repr(got))
        t.ok(pack.verify(good, got["sha256"][:10])["how"] == "given", "a sha256 (or its start) the person gave is accepted when it matches")
        for bad, why in ((lambda: pack.verify(good, "0000"), "a wrong sha256"), (lambda: pack.verify(box / "no.zip"), "a missing file")):
            try:
                bad()
                t.ok(False, "the zip is refused for " + why)
            except PackError:
                t.ok(True, "the zip is refused for " + why)
        (box / "text.zip").write_text("not a zip")
        try:
            pack.verify(box / "text.zip")
            t.ok(False, "a file that is not a zip is refused")
        except PackError:
            t.ok(True, "a file that is not a zip is refused")
        known = FacePack([{"name": "mine", "prefix": got["sha256"][:4], "suffix": got["sha256"][-4:]}]).verify(good)
        t.ok(known["how"] == "known:mine", "a pack whose sha256 starts and ends like a known one is recognised as that pack", repr(known))
        evil = make_zip("evil.zip", {"../outside.txt": "x"})
        try:
            pack.unpack(evil, box / "evil_out")
            t.ok(False, "a zip with a file outside its folder is refused")
        except PackError:
            t.ok(not (box / "outside.txt").exists(), "a zip with a file outside its folder is refused and nothing is written outside")
        folder = pack.unpack(good, box / "unpacked")
        t.ok(pack.find_facetest(folder) == (box / "unpacked" / "mice_nuc_all" / "facetest").resolve(), "facetest.py is found inside the unpacked zip")

        # ---- the busy graphics chip --------------------------------------------------------------------------------
        t.ok(BusyGuard(20, 0, reader=lambda: 55.0).check() == (False, 55.0), "another program at 55 % on the graphics chip: not ok")
        t.ok(BusyGuard(20, 0, reader=lambda: 20.0).check()[0] and BusyGuard(20, 0, reader=lambda: None).check()[0],
             "exactly the limit, or a PC that cannot say, does not block")
        seq, slept, clock = iter([80.0, 60.0, 5.0]), [], iter(range(0, 1000, 1))
        ok, pct = BusyGuard(20, 100, reader=lambda: next(seq), sleep=slept.append, clock=lambda: next(clock)).check()
        t.ok(ok and pct == 5.0 and len(slept) == 2, "it waits for the chip to calm down and goes on when it does", repr((ok, pct, slept)))

        # ---- the videos from Drive -----------------------------------------------------------------------------------
        listing = [("cam01/cam01_b.mkv", "b1"), ("cam01/cam01_a.mkv", "a1"), ("cam01/cam01_c.mkv", "c1"), ("cam01/cam01_ffmpeg.log", "l1"),
                   ("cam02/cam02_a.mkv", "a2"), ("cam04/cam04_a.mkv", "a4"), ("cam01/live.jpg", "j1")]
        fetched = []

        def fetch(file_id, target):
            fetched.append(file_id)
            if file_id == "a2":
                raise OSError("quota")
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            Path(target).write_bytes(b"v" * 10)
        installs = []
        dv = DriveVideos(cfg["videos"], lister=lambda: listing, fetcher=fetch, installer=lambda: installs.append(1))
        t.eq([p for p, _ in dv.pick(listing)], ["cam01/cam01_a.mkv", "cam01/cam01_b.mkv", "cam02/cam02_a.mkv"],
             "only a small subset: 2 videos from cam01 and from cam02, no logs, pictures or other cameras")
        res = dv.run(box / "videos")
        t.ok([f["name"] for f in res["files"]] == ["cam01/cam01_a.mkv", "cam01/cam01_b.mkv"] and len(res["failed"]) == 1 and "cam02/cam02_a.mkv" in res["failed"][0],
             "one failed download is named and does not stop the others", repr(res))
        fetched.clear()
        dv.run(box / "videos")
        t.ok(fetched == ["a2"], "a video that is already on disk is not downloaded again", repr(fetched))

        # ---- the whole run against fakes ---------------------------------------------------------------------------------
        def tree(name):
            root = box / name / "MICE_system"
            exp = root / cfg["bench"]["folder"]
            exp.mkdir(parents=True)
            (exp / cfg["bench"]["script"]).write_text("# fake run_all")
            (exp / "bench_nuc.json").write_text("{}")
            return root

        def probe():
            return {"cpu": "Intel(R) Core(TM) Ultra 9 275HX", "ramGB": 31.0, "npu": True, "nvidiaVramGB": 12.0,
                    "gpus": [{"name": "Intel Graphics", "vendor": "intel", "integrated": True}, {"name": "RTX", "vendor": "nvidia"}]}

        def attempt(name, zip_path="", qc="full", sha="", busy=20.0, qc_rc=0, ask=False, with_friend=True, videos=False):
            root = tree(name)
            if with_friend:
                (root.parent / "Face_Regonize" / "backend").mkdir(parents=True)
            cmds, said = [], []

            def fake_run(cmd, log, env=None, cwd=None, timeout=None):
                cmds.append([str(c) for c in cmd])
                if "run_all.py" in str(cmd[1]):
                    (Path(cmd[1]).parent / "report.md").write_text("# report")
                    return 0
                return qc_rc
            opt = SimpleNamespace(zip=zip_path, sha256=sha, qc=qc, no_videos=not videos, label="testpc", can_ask=ask)

            class AskPack(FacePack):
                def pick_in_window(self, title=""):
                    return str(good) if ask else None
            vids = DriveVideos(cfg["videos"], lister=lambda: listing, fetcher=fetch, installer=lambda: None)
            ft = FullTest(root, root / ".local" / "out", cfg, opt, said.append, fake_run, BusyGuard(20, 0, reader=lambda: busy), AskPack(cfg["pack"]["known"]),
                          vids, probe, "py")
            code = ft.go()
            return ft, code, cmds, said, (root / ".local" / "out" / "SUMMARY.md").read_text(encoding="utf-8")
        status = lambda ft: {r["name"]: r["status"] for r in ft.results}      # noqa: E731

        ft, code, cmds, said, summary = attempt("no_zip")
        run_all = next(c for c in cmds if "run_all.py" in c[1])
        t.ok(code == 0 and status(ft) == {"hardware": "ok", "qc": "ok", "facepack": "skipped", "videos": "skipped", "speed": "ok"}
             and "--facetest" not in run_all and "--label" in run_all and "testpc" in run_all,
             "without the face zip everything else runs (QC, speed tests) and the face step is skipped", repr(status(ft)))
        t.ok("face tests on the real pictures are NOT run" in summary and "Left out" in summary and "face tests NOT run" in summary,
             "the summary says plainly that the face tests were left out", summary)
        t.ok(any(c[1].endswith("run_qc.py") and "--quiet" in c and "--changed" not in c for c in cmds), "QC runs the full suite by default")
        t.ok(str(F.CODE) not in run_all[1] and ".local" in run_all[1], "the speed tests run from a copy in the results folder, so git stays clean", run_all[1])
        t.ok(ft.hw["kinds"]["cpuVendor"] == "intel" and ft.hw["kinds"]["dgpu"] == "nvidia" and ft.hw["kinds"]["igpu"] == "intel",
             "the hardware step records the processor and the graphics apart")

        ft, code, cmds, said, summary = attempt("with_zip", zip_path=str(good), sha=got["sha256"][:8])
        run_all = next(c for c in cmds if "run_all.py" in c[1])
        t.ok(code == 0 and status(ft)["facepack"] == "ok" and "--facetest" in run_all and "--reconize" in run_all
             and run_all[run_all.index("--facetest") + 1].endswith("facetest") and run_all[run_all.index("--reconize") + 1].endswith("backend"),
             "with the face zip: checked, unpacked, and handed to run_all with Reconize's folder", repr(run_all))
        t.ok(json.loads((box / "with_zip" / "MICE_system" / ".local" / "out" / "pack.json").read_text())["sha256"] == got["sha256"],
             "the zip's sha256 is written into the results")
        ft, code, cmds, said, summary = attempt("with_zip_no_friend", zip_path=str(good), with_friend=False)
        run_all = next(c for c in cmds if "run_all.py" in c[1])
        t.ok("--facetest" not in run_all and "Reconize not found" in summary, "a zip but no Reconize next to MICE: faces left out and the reason given", summary)

        ft, code, cmds, said, summary = attempt("picked", ask=True)
        t.ok(status(ft)["facepack"] == "ok", "with a person there and no path, the file window's choice is used")
        ft, code, cmds, said, summary = attempt("wrong_sha", zip_path=str(good), sha="deadbeef")
        t.ok(code == 1 and status(ft)["facepack"] == "failed" and status(ft)["speed"] == "ok" and "deadbeef" in summary,
             "a zip that is not the one meant fails that step only; the rest still runs", repr(status(ft)))
        ft, code, cmds, said, summary = attempt("busy", zip_path=str(good), busy=64.0)
        t.ok(code == 0 and status(ft)["speed"] == "skipped" and not any("run_all.py" in c[1] for c in cmds) and "64" in summary,
             "another program above 20 % on the graphics chip: the speed tests are skipped, with the percentage said")
        ft, code, cmds, said, summary = attempt("qc_red", qc_rc=1)
        t.ok(code == 1 and status(ft)["qc"] == "failed" and status(ft)["speed"] == "ok", "a failing QC makes the run fail but the other steps still run")
        ft, code, cmds, said, summary = attempt("qc_changed", qc="changed")
        t.ok(any("--changed" in c for c in cmds) and status(attempt("qc_none", qc="none")[0])["qc"] == "skipped", "--qc changed and --qc none are honoured")
        ft, code, cmds, said, summary = attempt("videos", videos=True)
        t.ok(status(ft)["videos"] == "failed" and "cam02/cam02_a.mkv" in summary
             and json.loads((box / "videos" / "MICE_system" / ".local" / "out" / "videos.json").read_text())["files"][0]["name"].startswith("cam01/"),
             "the videos step names the video it could not get and keeps the rest", summary)

        # ---- the one command ------------------------------------------------------------------------------------------
        ps = (F.CODE / "test.ps1").read_bytes()
        t.ok(all(b < 128 for b in ps), "test.ps1 is ASCII only (Thai is \\u escapes) so it survives irm | iex")
        text = ps.decode("ascii")
        t.ok(text.count("{") == text.count("}") and text.count("(") == text.count(")"), "test.ps1 braces and brackets balance")
        cmd = re.search(r"#\s+(irm \S+test\.ps1 \| iex)", text)
        t.ok(bool(cmd), "test.ps1 documents its one command")
        doc = (F.CODE / "docs" / "FULL_TEST.md").read_text(encoding="utf-8")
        t.ok(cmd and cmd.group(1) in doc and "MICE_FACETEST_ZIP" in doc and "python tools/full_test.py" in doc,
             "docs/FULL_TEST.md shows the same command, the zip variable and the local command")
        t.ok("MICE_FACETEST_ZIP" in text and "full_test.py" in text, "test.ps1 hands the zip path and options to tools/full_test.py")
        t.ok("AMD is not tested on real hardware" in doc.replace("\n", " ") or "not tested on real AMD" in doc, "docs/FULL_TEST.md says AMD is not tested on real hardware")

        # ---- the percent while it runs (user 2026-12-04) ---------------------------------------------------------------------
        from fulltest.progress import LogProbe, Progress
        pg = cfg["progress"]
        t.ok(set(pg["weights"]) == {"hardware", "qc", "facepack", "videos", "speed"} and all(k in pg["names"] for k in pg["weights"]),
             "config/full_test.json weights and names every step of the run")
        ft, code, cmds, said, summary = attempt("percent", zip_path=str(good))
        out = box / "percent" / "MICE_system" / ".local" / "out"
        snap = json.loads((out / "progress.json").read_text(encoding="utf-8"))
        t.ok(snap["finished"] and snap["percent"] == 100.0 and (out / "PROGRESS.txt").is_file() and "[100%]" in (out / "PROGRESS.txt").read_text(encoding="utf-8"),
             "the finished run leaves progress.json and PROGRESS.txt at 100 %", repr(snap))
        shown = [x for x in said if x.startswith("[")]
        t.ok(any("quality checks" in x or "] qc" in x for x in shown) and any("speed" in x for x in shown) and shown[-1].startswith("[100%]"),
             "the console shows the percent and the step name at every step, ending at 100 %", repr(shown))
        none_snap = json.loads((box / "qc_none" / "MICE_system" / ".local" / "out" / "progress.json").read_text(encoding="utf-8"))
        t.ok({x["name"]: x["expectedMinutes"] for x in none_snap["stages"]}["qc"] == 0 and none_snap["percent"] == 100.0,
             "--qc none takes QC out of the total from the start", repr(none_snap))
        # the percent is by minutes, not by steps: QC (30 of 94 expected minutes without the face pairs) is a third of the run
        now = [1000.0]
        pr = Progress(box / "pr", pg, lambda x: None, clock=lambda: now[0])
        pr.skip("videos")
        total = sum(pr.weight.values())
        pr.begin("hardware"); now[0] += 60; pr.finish("hardware", "ok")
        pr.begin("qc")
        s1 = pr.snapshot()
        t.ok(abs(s1["percent"] - 100 * pr.weight["hardware"] / total) < 0.2 and s1["stage"] == "qc" and "videos" not in [x["name"] for x in s1["stages"] if x["expectedMinutes"]],
             "steps are weighted by expected minutes and a left-out step is not part of the total", repr(s1))
        pr.finish("qc", "ok")
        t.ok(abs(pr.snapshot()["percent"] - 100 * (pr.weight["hardware"] + pr.weight["qc"]) / total) < 0.2, "a finished step adds its whole weight")
        pr.skip("facepack")
        t.ok(pr.snapshot()["percent"] > 100 * (pr.weight["hardware"] + pr.weight["qc"]) / total, "a step skipped later is taken out of the total at once, the percent goes up")
        pr.begin("speed"); pr.fraction = 0.5; now[0] += 600
        s2 = pr.snapshot()
        t.ok(s2["percent"] < 100 and s2["etaSeconds"] > 0 and s2["etaSeconds"] <= 650 and s2["etaAt"], "inside a step half done after 10 min: about 10 min left, never 100 %", repr(s2))
        # QC log: "running N checks" once, one "[area] title" per finished check, the SAME words QC prints (qc/run_qc.py)
        log = box / "qc_last_run.log"
        probe = LogProbe(log, pg["probes"]["qc"]["total"], pg["probes"]["qc"]["tick"], None)
        t.ok(probe.read() == (None, ""), "no QC log yet: no fraction")
        log.write_text("Fingerprinting QC inputs...\n\x1b[1mrunning 6 checks on 4 workers, 3 browser checks on 2, 1 on their own\x1b[0m\n"
                       "\x1b[1m[tools]\x1b[0m one\n   ok   a\n\x1b[1m[web]\x1b[0m two\n   ok   b\n", encoding="utf-8")
        got_q = probe.read()
        t.ok(got_q[0] == 2 / 10 and got_q[1] == "2 of 10 checks", "the QC log gives checks finished out of the checks started (6 + 3 + 1 = 10)", repr(got_q))
        with open(log, "a", encoding="utf-8") as f:
            f.write("\x1b[1m[web]\x1b[0m thr")           # a half line: not counted until it is whole
        t.ok(probe.read()[0] == 2 / 10, "a half-written line is not counted")
        with open(log, "a", encoding="utf-8") as f:
            f.write("ee\n")
        t.ok(probe.read()[0] == 3 / 10, "...and is counted once complete, reading only the new bytes")
        old = LogProbe(log, pg["probes"]["qc"]["total"], pg["probes"]["qc"]["tick"], None)
        old.reset(log.stat().st_mtime + 100)
        t.ok(old.read() == (None, ""), "a log older than the step's start (an earlier run) is ignored")
        rl = box / "speed.log"
        rl.write_text("10:00:00 PROGRESS 0/19\n10:10:00 finished rc=0\n10:10:01 PROGRESS 4/19\n", encoding="utf-8")
        got_r = LogProbe(rl, None, None, pg["probes"]["speed"]["ratio"]).read()
        t.ok(abs(got_r[0] - 4 / 19) < 1e-9 and got_r[1] == "4 of 19 parts", "run_all's PROGRESS lines give the speed step's part count", repr(got_r))
        ra = (F.CODE / cfg["bench"]["folder"] / cfg["bench"]["script"]).read_text(encoding="utf-8")
        t.ok(ra.count("part(log)") >= 4 and 'say(log, "PROGRESS' in ra, "run_all.py prints the PROGRESS lines the percent reads")
    finally:
        shutil.rmtree(box, ignore_errors=True)
