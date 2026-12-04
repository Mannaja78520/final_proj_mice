"""Every test of this folder, one after another, then the report. Safe to start again: finished parts are skipped.

    <MICE venv python> run_all.py <MICE folder> --label laptop [--reconize <Face_Regonize/backend>] [--facetest <folder with facetest.py>]
Needs nobody watching. Progress: run_all_<label>.log beside this file. --again runs finished parts again.
Face pairs run on the real pictures; only counts and times are kept here (face_<label>.json), never names or pictures."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def say(log, text):
    line = time.strftime("%H:%M:%S ") + text
    print(line, flush=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(log, cmd, env=None, timeout=7200):
    with log.open("a", encoding="utf-8") as f:
        try:
            rc = subprocess.run(cmd, stdout=f, stderr=f, env=dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {})),
                                timeout=timeout).returncode
        except (OSError, subprocess.SubprocessError) as e:
            f.write(str(e) + "\n")
            rc = -1
    say(log, "finished rc=%s: %s" % (rc, " ".join(str(c) for c in cmd[1:3])))
    return rc


PARTS = {"done": 0, "total": 0}


def part(log):
    """One part finished (or skipped as already done): `PROGRESS done/total`, read by tools/fulltest/progress.py for the percent."""
    PARTS["done"] += 1
    say(log, "PROGRESS %d/%d" % (PARTS["done"], PARTS["total"]))


def chips():
    """The chips a face pair can use: APP (what Reconize does by itself) and every CPU, GPU, NPU OpenVINO sees."""
    try:
        import openvino as ov
        found = ov.Core().available_devices
    except ImportError:
        found = []
    return ["APP"] + [c for c in ("CPU", "GPU", "NPU") if any(d == c or d.startswith(c + ".") for d in found)]


def faces(a, log):
    """The same pictures through every detect x recognise chip pair. APP = what Reconize does by itself."""
    py = Path(a.reconize) / ".venv" / "Scripts" / "python.exe"
    test = Path(a.facetest) / "facetest.py"
    results = Path(a.facetest).resolve() / "results"
    results.mkdir(exist_ok=True)
    chips_found = chips()
    got, base = {}, None
    for det in chips_found:
        for rec in chips_found:
            name = "pair_%s_%s" % (det.replace("APP", "ORT"), rec.replace("APP", "ORT"))
            out = results / (name + ".json")
            if a.again or not out.is_file():
                force = ",".join("%s=%s" % (k, v) for k, v in (("det", det), ("rec", rec)) if v != "APP")
                env = {"PC_LABEL": name, "PYTHONDONTWRITEBYTECODE": "1", "MICE_FACE_OV": "", "FACE_OV_FORCE": force}
                if force:
                    env["MICE_FACE_OV"] = str(Path(a.mice).resolve() / "apps" / "faces")
                # absolute paths: facetest changes into the backend folder
                run(log, [str(py), str(test.resolve()), "run", str(Path(a.reconize).resolve()), str(out)], env, 3000)
            part(log)
            if not out.is_file():
                got["%s+%s" % (det, rec)] = {"error": "no result, see the log"}
                continue
            r = json.loads(out.read_text(encoding="utf-8"))
            base = base or r                                    # APP+APP comes first
            same = sum([f["who"] for f in v["faces"]] == [f["who"] for f in base["pictures"].get(n, {}).get("faces", [])]
                       for n, v in r["pictures"].items())
            gap = max([abs(x["score"] - y["score"]) for n, v in r["pictures"].items()
                       for x, y in zip(v["faces"], base["pictures"].get(n, {}).get("faces", [])) if x["who"] == y["who"]] or [0])
            got["%s+%s" % (det, rec)] = {"ms": r["ms"], "registered_right": r["registered_named_right"], "provider": r.get("provider"),
                                         "people": r["people"], "pictures": len(r["pictures"]), "same_names_as_app": same,
                                         "largest_score_gap": round(gap, 4)}
            (HERE / ("face_%s.json" % a.label)).write_bytes(json.dumps(got, indent=1).encode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mice")
    ap.add_argument("--label", required=True)
    ap.add_argument("--reconize", default="")
    ap.add_argument("--facetest", default="")
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    log = HERE / ("run_all_%s.log" % a.label)
    env = {"BENCH_LABEL": a.label}
    with_faces = bool(a.reconize and a.facetest)
    PARTS["total"] = 2 + (len(chips()) ** 2 if with_faces else 0) + 1
    say(log, "PROGRESS 0/%d" % PARTS["total"])
    for script, out, args in (("bench_all.py", "bench_%s.json", ["face", "stt", "llm"]), ("bench_res.py", "res_%s.json", [])):
        if a.again or not (HERE / (out % a.label)).is_file():
            say(log, "start " + script)
            run(log, [sys.executable, str(HERE / script), a.mice, *args], env)
        part(log)
    if with_faces:
        say(log, "start face pairs")
        faces(a, log)
    run(log, [sys.executable, str(HERE / "report.py")])
    part(log)
    say(log, "ALL DONE")


if __name__ == "__main__":
    main()
