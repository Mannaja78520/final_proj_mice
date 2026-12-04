"""Every PC's JSON in this folder -> report.md (+ report_*.png when matplotlib is there).

    python report.py        reads bench_<pc>.json, res_<pc>.json, face_<pc>.json"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLOUR = {"CUDA": "#76b900", "NPU": "#e07b1f", "GPU": "#2f6fdb", "CPU": "#8a8f98", "ORT": "#b7bcc4", "APP": "#b7bcc4", "i": "#2f6fdb"}


def load(prefix):
    return {p.stem[len(prefix):]: json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob(prefix + "*.json"))
            if "run1" not in p.stem}


def sections():
    """[(title, unit, higher_is_better, {pc: [(chip, mean, lowest, highest)]})]"""
    bench, face, res = load("bench_"), load("face_"), load("res_")
    out = []

    def add(title, unit, rows, up=False):
        rows = {pc: r for pc, r in rows.items() if r}
        if rows:
            out.append((title, unit, up, rows))

    def timing(d):
        return [(k, v["mean"], v["min"], v["max"]) for k, v in (d or {}).items() if "mean" in v]

    for model in ("detect 320", "detect 640", "recognise 112"):
        add("Model only: face " + model, "ms", {pc: [(k.split(" | ")[1], v["mean"], v["min"], v["max"])
            for k, v in d.get("face_model_ms", {}).items() if k.startswith(model)] for pc, d in bench.items()})
    add("Model only: detect 320 + recognise", "ms", {pc: timing(d.get("face_step_ms")) for pc, d in bench.items()})
    add("Model only: detect 640 + recognise", "ms", {pc: timing(d.get("face_step640_ms")) for pc, d in bench.items()})
    add("Real pictures: one picture through Reconize's engine", "ms",
        {pc: [(k, v["ms"]["whole"]["mean"], v["ms"]["whole"]["p50"], v["ms"]["whole"]["max"]) for k, v in d.items() if "ms" in v]
         for pc, d in face.items()})
    add("Thai hearing, one clip", "ms", {pc: timing(d.get("stt_ms")) for pc, d in bench.items()})
    add("Answer model, whole answer", "ms",
        {pc: [(k, v["answer_ms"]["mean"], v["answer_ms"]["min"], v["answer_ms"]["max"]) for k, v in d.get("llm", {}).items()]
         for pc, d in bench.items()})
    add("Cameras' share: most face steps a second", "steps/s",
        {pc: [(k, max(v["steps_per_s_by_parallel"].values()), min(v["steps_per_s_by_parallel"].values()),
               max(v["steps_per_s_by_parallel"].values())) for k, v in d.get("capacity", {}).items() if "error" not in v]
         for pc, d in res.items()}, up=True)
    for case, label in (("alone", "alone"), ("gpu_busy", "while speech uses the GPU")):
        add("At 15 steps/s, %s: delay of one step" % label, "ms",
            {pc: [(k, v["step_ms"]["mean"], v["step_ms"]["min"], v["step_ms"]["max"]) for k, v in d.get(case, {}).items()
                  if "step_ms" in v] for pc, d in res.items()})
    for key, title, unit in (("ram_private_mb", "program RAM", "MB"), ("cpu_percent_of_pc", "CPU use", "%")):
        add("At 15 steps/s: " + title, unit,
            {pc: [(k, v[key], v[key], v[key]) for k, v in d.get("alone", {}).items() if key in v] for pc, d in res.items()})
    return out, face


def main():
    parts, face = sections()
    pcs = sorted({pc for _, _, _, rows in parts for pc in rows})
    md = ["# Speed, resources and accuracy: " + ", ".join(pcs), "", "## Best chip for each job", "",
          "| job | " + " | ".join(pcs) + " |", "|---|" + "---|" * len(pcs)]
    for title, unit, up, rows in parts:
        cells = []
        for pc in pcs:
            if pc in rows:
                best = (max if up else min)(rows[pc], key=lambda r: r[1])
                cells.append("%s %.1f %s" % (best[0], best[1], unit))
            else:
                cells.append("not measured")
        md.append("| %s | %s |" % (title, " | ".join(cells)))
    if face:
        md += ["", "## Accuracy on the real pictures (126 people)", "",
               "| PC | pair | registered photos named right | same names as the app's own way | largest score gap |", "|---|---|---|---|---|"]
        md += ["| %s | %s | %s | %s of %s | %s |" % (pc, k, v["registered_right"], v["same_names_as_app"], v["pictures"], v["largest_score_gap"])
               for pc, d in face.items() for k, v in d.items() if "ms" in v]
    for title, unit, up, rows in parts:
        md += ["", "## %s (%s, %s is better)" % (title, unit, "higher" if up else "lower"), "",
               "| PC | chip | average | lowest | highest | spread |", "|---|---|---|---|---|---|"]
        md += ["| %s | %s | %.1f | %.1f | %.1f | %.1f |" % (pc, n, m, lo, hi, hi - lo)
               for pc in rows for n, m, lo, hi in sorted(rows[pc], key=lambda r: -r[1] if up else r[1])]
    (HERE / "report.md").write_bytes(("\n".join(md) + "\n").encode("utf-8"))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("report.md written; no matplotlib here, so no pictures")
        return
    for page, start in enumerate(range(0, len(parts), 4), 1):
        chunk = parts[start:start + 4]
        tall = [max(len(r) for r in rows.values()) for *_, rows in chunk]
        fig, axes = plt.subplots(len(chunk), len(pcs), figsize=(9 * len(pcs), sum(1.2 + .3 * n for n in tall)),
                                 squeeze=False, gridspec_kw={"height_ratios": [1.2 + .3 * n for n in tall]})
        for i, (title, unit, up, rows) in enumerate(chunk):
            top = max(r[3] for rr in rows.values() for r in rr) or 1
            for j, pc in enumerate(pcs):
                ax = axes[i][j]
                rr = sorted(rows.get(pc, []), key=lambda r: -r[1] if up else r[1])
                ax.set_title("%s: %s (%s)" % (pc, title, unit), fontsize=10, fontweight="bold")
                if not rr:
                    ax.axis("off")
                    continue
                colours = [next((c for k, c in COLOUR.items() if n.startswith(k)), "#555") for n, *_ in rr]
                ax.barh(range(len(rr)), [r[1] for r in rr], color=colours, capsize=3,
                        xerr=[[max(0, r[1] - r[2]) for r in rr], [max(0, r[3] - r[1]) for r in rr]])
                ax.set_yticks(range(len(rr)), [r[0] for r in rr], fontsize=8)
                ax.invert_yaxis()
                ax.set_xlim(0, top * 1.25)
                for k, r in enumerate(rr):
                    ax.text(r[3] + top * .01, k, "%.1f" % r[1], va="center", fontsize=8)
        fig.suptitle("bar = average, line = lowest to highest; same scale across PCs", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .98))
        fig.savefig(HERE / ("report_%d.png" % page), dpi=110)
        plt.close(fig)
    print("report.md and pictures written")


if __name__ == "__main__":
    main()
