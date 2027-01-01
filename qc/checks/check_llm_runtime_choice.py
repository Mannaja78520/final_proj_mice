"""An Intel runtime needs complete local timing and Thai quality evidence."""

import copy
import json
import sys

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
from llm_runtime_choice import RuntimeChoice

AREA = "voice"
TITLE = "Opt-in Intel answer runtime choice"
SLOW = False


def run(t):
    policy = json.loads((F.CODE / "config/llm_runtime_choice.json").read_text(encoding="utf-8"))
    choice = RuntimeChoice(policy)
    quality = {"score": 22, "exactFacts": 5, "inventedFacts": 2, "politeTurns": 5}
    baseline = {mode: {"samples": 20, "totalP50Seconds": 10, "quality": dict(quality)}
                for mode in ("alone", "loaded")}
    faster = copy.deepcopy(baseline)
    for row in faster.values():
        row["totalP50Seconds"] = 8
    report = {"machine": "pc", "protocol": policy["protocol"], "mask": "all", "model": "typhoon25-4b",
              "runs": {"ollama-cpu": baseline, "ov-gpu": faster}}

    def selected(data=report):
        return choice.choose(data, "pc")["runtime"]

    t.eq(selected(), "ov-gpu", "same Thai quality and faster in both modes")
    t.eq(choice.choose(report, "pc")["fallback"], "ollama-cpu", "Ollama is the fallback")
    for key, bad in {"score": 21, "exactFacts": 4, "inventedFacts": 3, "politeTurns": 4}.items():
        changed = copy.deepcopy(report)
        changed["runs"]["ov-gpu"]["loaded"]["quality"][key] = bad
        t.eq(selected(changed), "ollama-cpu", f"worse {key} blocks the candidate")

    for field, bad in [("totalP50Seconds", 10), ("totalP50Seconds", float("nan")),
                       ("samples", 19), ("quality", None)]:
        changed = copy.deepcopy(report)
        changed["runs"]["ov-gpu"]["loaded"][field] = bad
        t.eq(selected(changed), "ollama-cpu", f"unqualified loaded {field} blocks the candidate")
    changed = copy.deepcopy(report)
    changed["runs"]["ov-gpu"]["loaded"]["totalP50Seconds"] = 9.9
    t.eq(selected(changed), "ov-gpu", "a 1% gain with the same quality is taken")
    changed = copy.deepcopy(report)
    del changed["runs"]["ollama-cpu"]
    t.eq(selected(changed), "ollama-cpu", "a candidate needs a complete Ollama baseline")
    changed["runs"]["ollama-cpu"] = baseline
    changed["runs"]["ollama-vulkan"] = faster
    t.eq(selected(changed), "ollama-vulkan", "an alternative must beat the faster qualified Ollama path")
    for data, pc, description in [
            (report, "another-pc", "another PC's report is rejected"),
            (dict(report, mask="nuc"), "pc", "NUC mask measurements do not choose a desktop runtime"),
    ]:
        try:
            choice.choose(data, pc)
        except ValueError:
            t.ok(True, description, "")
        else:
            t.ok(False, description, "")
