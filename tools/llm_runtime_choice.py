"""Choose an Intel answer runtime from one PC's reviewed Thai benchmark report.

    python tools/llm_runtime_choice.py --machine
    python tools/llm_runtime_choice.py report.json

The report includes machine, protocol, mask, model and a runs object keyed by
runtime. Each run has alone and loaded objects with samples, totalP50Seconds,
and quality {score, exactFacts, inventedFacts, politeTurns}. Supply quality
only after scoring all 15 quality and five turn answers with the PR #305
rubric. Use full-PC runs here. Keep NUC mask and projected timings in the
experiment report. The verdict is local and the Voice launcher stays independent.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/llm_runtime_choice.json"
OUTPUT = ROOT / ".local/voice/llm_runtime_choice.json"
MODES = ("alone", "loaded")


def machine_id():
    parts = (platform.node(), platform.machine(), platform.processor())
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


class RuntimeChoice:
    def __init__(self, policy):
        self.policy = policy
        self.samples = policy["qualityQuestions"] + policy["turnQuestions"]

    def _measurement(self, run):
        if not isinstance(run, dict):
            return None
        result = {}
        for mode in MODES:
            row = run.get(mode)
            if not isinstance(row, dict) or row.get("samples") != self.samples:
                return None
            seconds = row.get("totalP50Seconds")
            quality = row.get("quality")
            if type(seconds) not in (int, float) or not 0 < seconds < math.inf:
                return None
            if not isinstance(quality, dict):
                return None
            measures = (
                quality.get("score"), quality.get("exactFacts"),
                quality.get("politeTurns"), quality.get("inventedFacts"),
            )
            bounds = (2 * self.policy["qualityQuestions"], self.policy["exactFactQuestions"],
                      self.policy["turnQuestions"], math.inf)
            if any(type(value) is not int or not 0 <= value <= limit
                   for value, limit in zip(measures, bounds)):
                return None
            score, exact, polite, invented = measures
            result[mode] = (seconds, (score, exact, polite, -invented))
        return result

    @staticmethod
    def _quality_at_least(candidate, baseline):
        return all(new >= old for mode in MODES
                   for new, old in zip(candidate[mode][1], baseline[mode][1]))

    @staticmethod
    def _worst_ratio(candidate, baseline):
        return max(candidate[mode][0] / baseline[mode][0] for mode in MODES)

    def choose(self, report, current_machine):
        if (not isinstance(report, dict) or report.get("machine") != current_machine
                or report.get("protocol") != self.policy["protocol"]
                or report.get("mask") != self.policy["mask"]
                or not isinstance(report.get("model"), str) or not report["model"].strip()
                or not isinstance(report.get("runs"), dict)):
            raise ValueError("report must match this PC, the full-PC benchmark protocol, and one named model")
        runs = {name: self._measurement(run) for name, run in report["runs"].items()}
        fallback = self.policy["fallback"]
        reference = runs.get(fallback)
        if reference is None:
            return self._verdict(report, fallback, fallback, "incomplete Ollama CPU evidence")

        max_ratio = 1 - self.policy["minimumGain"]
        ollama = fallback
        for name in self.policy["ollamaRuntimes"]:
            run = runs.get(name)
            if (run and self._quality_at_least(run, reference)
                    and self._worst_ratio(run, runs[ollama]) <= max_ratio):
                ollama = name

        baseline = runs[ollama]
        qualified = []
        for name in self.policy["candidates"]:
            run = runs.get(name)
            if run and self._quality_at_least(run, reference) and self._quality_at_least(run, baseline):
                ratio = self._worst_ratio(run, baseline)
                if ratio <= max_ratio:
                    qualified.append((ratio, name))
        if qualified:
            ratio, winner = min(qualified)
            return self._verdict(report, winner, ollama, f"at least {1 - ratio:.1%} faster with equal or better Thai scores")
        return self._verdict(report, ollama, ollama, "no alternative met both quality and speed thresholds")

    @staticmethod
    def _verdict(report, runtime, fallback, reason):
        return {key: report[key] for key in ("machine", "protocol", "mask", "model")} | {
            "runtime": runtime, "fallback": fallback, "reason": reason,
        }


def save_verdict(path, verdict):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8")
    temporary = Path(handle.name)
    try:
        with handle:
            json.dump(verdict, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", nargs="?", type=Path)
    parser.add_argument("--machine", action="store_true", help="print this PC's report ID")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    if args.machine:
        print(machine_id())
        return
    if not args.report:
        parser.error("a scored report is required")
    policy = json.loads(CONFIG.read_text(encoding="utf-8"))
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        verdict = RuntimeChoice(policy).choose(report, machine_id())
        save_verdict(args.out, verdict)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(verdict, ensure_ascii=False))


if __name__ == "__main__":
    main()
