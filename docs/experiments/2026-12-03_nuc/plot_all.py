"""bench_nuc.json -> nuc_summary.png (bar = average, line = lowest to highest) and nuc_summary.md."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
d = json.loads((HERE / "bench_nuc.json").read_text(encoding="utf-8"))
COL = {"CPU": "#8a8f98", "GPU": "#2f6fdb", "iGPU": "#2f6fdb", "NPU": "#e07b1f", "laptop": "#2a9d63"}
# laptop p50 from the 2026-12-02 records (275HX); only what was measured there
LAPTOP = {"detect 320": {"CPU onnxruntime": 17.7, "CPU": 17.2, "GPU": 4.8, "NPU": 29.4},
          "detect 640": {"CPU onnxruntime": 52.7, "CPU": 59.6, "GPU": 13.7, "NPU": 116},
          "recognise 112": {"CPU onnxruntime": 50.2, "CPU": 33.9, "GPU": 8.2, "NPU": 4.7}}
panels, tables = [], []


def colour(name):
    return next((c for k, c in COL.items() if name.startswith(k)), "#555555")


def panel(title, rows, unit):
    """rows = [(label, mean, lowest, highest)]"""
    panels.append((title, rows, unit))
    best = min(r[1] for r in rows)
    t = ["", "### " + title, "", "| chip | average | lowest | highest | spread | vs fastest |", "|---|---|---|---|---|---|"]
    t += ["| %s | %.1f | %.1f | %.1f | %.1f | %s |" % (n, m, lo, hi, hi - lo, "fastest" if m == best else
          "+%.0f %%" % ((m / best - 1) * 100)) for n, m, lo, hi in rows]
    tables.extend(t)


face = d.get("face_model_ms", {})
for model in ("detect 320", "detect 640", "recognise 112"):
    rows = [(k.split(" | ")[1], v["mean"], v["min"], v["max"]) for k, v in face.items() if k.startswith(model)]
    if rows:
        panel("Face %s (ms)" % model, rows, "ms")
pairs = d.get("face_step_ms", {})
if pairs:
    rows = sorted(((k, v["mean"], v["min"], v["max"]) for k, v in pairs.items()), key=lambda r: r[1])
    panel("Face one step: detect + recognise (ms)", rows, "ms")
stt = d.get("stt_ms", {})
if stt:
    panel("Thai hearing, one clip (ms)", [(k, v["mean"], v["min"], v["max"]) for k, v in stt.items() if "mean" in v], "ms")
llm = d.get("llm", {})
if llm:
    for key, title in (("answer_ms", "Answer model, whole answer (ms)"), ("prompt_ms", "Answer model, reading the question (ms)"),
                       ("write_tok_s", "Answer model, writing (tokens per second, higher is better)")):
        panels.append((title, [(k, v[key]["mean"], v[key]["min"], v[key]["max"]) for k, v in llm.items()], ""))
        tables.extend(["", "### " + title, "", "| chip | average | lowest | highest |", "|---|---|---|---|"] +
                      ["| %s | %.1f | %.1f | %.1f |" % (k, v[key]["mean"], v[key]["min"], v[key]["max"]) for k, v in llm.items()])

n = len(panels)
fig, axes = plt.subplots((n + 1) // 2, 2, figsize=(16, 3.6 * ((n + 1) // 2)))
for ax in axes.flat[n:]:
    ax.axis("off")
for ax, (title, rows, unit) in zip(axes.flat, panels):
    y = range(len(rows))
    mean = [r[1] for r in rows]
    ax.barh(y, mean, color=[colour(r[0]) for r in rows],
            xerr=[[r[1] - r[2] for r in rows], [r[3] - r[1] for r in rows]], capsize=4)
    ax.set_yticks(list(y), [r[0] for r in rows], fontsize=9)
    ax.invert_yaxis()
    ax.set_title(title, fontsize=11, fontweight="bold")
    top = max(r[3] for r in rows)
    ax.set_xlim(0, top * 1.35)
    for i, r in enumerate(rows):
        ax.text(r[3] + top * 0.02, i, "%.1f  (%.1f-%.1f)" % (r[1], r[2], r[3]), va="center", fontsize=8)
    lap = next((v for k, v in LAPTOP.items() if title.startswith("Face " + k)), None)
    if lap:
        ax.plot([lap[r[0]] for r in rows], list(y), "D", color=COL["laptop"], label="laptop median")
        ax.legend(fontsize=8)
fig.suptitle("NUC Core Ultra 7 155H: bar = average, line = lowest to highest", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.98))
fig.savefig(HERE / "nuc_summary.png", dpi=130)
(HERE / "nuc_summary.md").write_text("\n".join(["# NUC speed summary"] + tables) + "\n", encoding="utf-8")
print("ok", n, "panels")
