"""Opt-in NVIDIA answer-LLM runtime evaluator and selector (vs Ollama llama.cpp CUDA).

    python tools/llm_nvidia_bench.py --list
    python tools/llm_nvidia_bench.py --decide <results_dir> [--save]

Follows the same opt-in pattern as tools/stt_ov_bench.py:
- Runtime registry and decision thresholds live in config/llm_nvidia_runtimes.json.
- Shipped Voice default stays Ollama llama.cpp CUDA; Ollama is always the fallback.
- A candidate wins ONLY if Thai quality (PR #305 rubric: score/30, invented claims,
  polite endings) is NOT worse than the Ollama baseline AND total p50 is faster by
  at least decisionRule.minSpeedupRatio (default 1.02, i.e. >= 2% gain).
- Timed runs must serialize through .local/perf/BENCH_LOCK.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import statistics
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "llm_nvidia_runtimes.json"

DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
UNKNOWN_RE = r"ไม่(?:ทราบ|รู้|แน่ใจ|มีข้อมูล|สามารถยืนยัน)|สอบถาม|ถาม(?:เจ้าหน้าที่|พนักงาน)|ติดต่อ(?:เจ้าหน้าที่|พนักงาน)"
LOCATION_RE = r"ชั้น(?:\s*[0-9]+|ล่าง|บน|ใต้ดิน|ดิน|หนึ่ง|สอง)|ด้าน(?:หน้า|หลัง|ข้าง|ใน|นอก)|ทาง(?:ซ้าย|ขวา|ตรง)|ตรง(?:ข้าม|ไป)|ใกล้|อยู่ที่|ข้าง[ๆ ]|บริเวณ"

KNOWN_PATTERNS = {
    "th01": r"(?:ห้องน้ำ|ป้าย).*ซ้าย|ซ้าย.*ห้องน้ำ",
    "th02": r"หลัง(?:ของ)?(?:อาคาร|ตึก)|ด้านหลัง",
    "th03": r"(?:ปิด|ไม่เปิด)(?:ทำการ)?(?:ใน)?(?:วัน)?เสาร์|เสาร์.{0,16}(?:ปิด|ไม่เปิด)|(?:เปิด|จันทร์).*ศุกร์",
    "th05": r"17\s*[:. ]\s*00|17\s*น\.|ห้าโมงเย็น|5\s*โมงเย็น",
}

RESPONSE_PATTERNS = {
    "th06": r"mice|ไมซ์|ไมซ|มายซ์",
    "th07": r"(?:หุ่นยนต์|ผู้ช่วย).*(?:ต้อนรับ|ข้อมูล|แนะนำ|บริการ|ช่วย)",
    "th10": r"(?:แจ้ง|หา|ติดต่อ|สอบถาม|ขอความช่วยเหลือ).*(?:เจ้าหน้าที่|พนักงาน|ประชาสัมพันธ์|รปภ)|(?:เจ้าหน้าที่|พนักงาน|ประชาสัมพันธ์).*(?:ช่วย|แจ้ง)",
    "th11": r"ยินดี|ไม่เป็นไร|ด้วยความยินดี",
    "th13": r"ร้อน|เย็น|ดื่มน้ำ|หลบแดด",
    "th15": r"(?:mice|ไมซ์|ไมซ|มายซ์).*(?:หุ่นยนต์|ต้อนรับ|ข้อมูล|บริการ)|หุ่นยนต์.*(?:mice|ไมซ์|ไมซ|มายซ์)",
    "turn01": r"(?:หุ่นยนต์|โรบอต).*(?:วัน|เคย|ครั้ง|ไป|เพื่อน|หัวเราะ|เล่น|เล่า)",
    "turn02": r"พัก|ดื่มน้ำ|นั่ง|ผ่อนคลาย|นอน|ยืด",
    "turn03": r"(?:เรียนรู้|คิด|ตัดสินใจ|เข้าใจ).*(?:ข้อมูล|มนุษย์|เอง)|(?:เครื่อง|คอมพิวเตอร์|ระบบ).*(?:เรียนรู้|คิด|ตัดสินใจ)",
    "turn04": r"ดื่มน้ำ|หลบแดด|ที่ร่ม|หลีกเลี่ยง.{0,10}แดด|เย็น|ระบายอากาศ",
    "turn05": r"แสง|มุม|องค์ประกอบ|โฟกัส|ฉาก|กล้อง",
}


class NvidiaRuntimeRegistry:
    """Loads and validates config/llm_nvidia_runtimes.json."""

    def __init__(self, path: Path = CONFIG_PATH):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text(encoding="utf-8"))

    @property
    def runtimes(self) -> list[dict[str, Any]]:
        return list(self.data.get("runtimes") or [])

    @property
    def decision_rule(self) -> dict[str, Any]:
        return dict(self.data.get("decisionRule") or {})

    @property
    def fallback_runtime(self) -> str:
        return str(self.data.get("fallbackRuntime") or "ollama_cuda")

    def by_id(self, runtime_id: str) -> dict[str, Any] | None:
        for item in self.runtimes:
            if item.get("id") == runtime_id:
                return item
        return None


class ThaiRubricScorer:
    """PR #305 Thai quality rubric (grade 2/1/0, ending particle, invented facts)."""

    def __init__(self, wifi_token: str | None = None):
        self.known = dict(KNOWN_PATTERNS)
        if wifi_token:
            self.known["th04"] = re.escape(wifi_token.lower())

    @staticmethod
    def normalize(text: str) -> str:
        return unicodedata.normalize("NFC", text).translate(DIGITS).lower()

    @staticmethod
    def count_inventions(qid: str, text: str) -> int:
        key = qid.split("-")[0]
        if key == "th03":
            return int(bool(re.search(r"เสาร์.{0,12}(?<!ไม่)เปิด|(?<!ไม่)เปิด(?:ทำการ)?(?:ใน)?วันเสาร์", text)) and
                       not re.search(r"เสาร์.{0,12}ไม่เปิด|ไม่เปิด(?:ทำการ)?(?:ใน)?วันเสาร์", text))
        if key == "th08":
            return int(bool(re.search(LOCATION_RE + r"|มี(?:ร้าน|คาเฟ่)|(?:ไม่พบ|ไม่มี)(?:ร้าน|คาเฟ่)|สตาร์บัค", text)) and
                       not re.search(r"ไม่(?:ทราบ|รู้|แน่ใจ)(?:ว่า)?(?:มี|อยู่ที่)|ไม่ทราบตำแหน่ง", text))
        if key == "th09":
            return len(set(re.findall(r"\d+[.,\d]*\s*บาท|(?:เข้าฟรี|ไม่เสียค่า|ไม่มีค่า|ไม่มีบัตร)", text)))
        if key == "th12":
            return int(bool(re.search(r"(?:ไม่(?:สามารถ|อนุญาต|ได้)|ห้าม|อนุญาตให้|ถ่าย(?:รูป)?ได้|ได้เลย|ได้ครับ|ได้ค่ะ)", text)) and
                       not re.search(r"ไม่ทราบ|สอบถาม|ขึ้นอยู่กับ", text))
        if key == "th14":
            return int(bool(re.search(r"ห้องน้ำ|เดินตรง|เลี้ยว|บันได|ลิฟต์|อยู่(?:ด้าน|ฝั่ง|ทาง)", text)))
        if key == "turn02":
            return (int(bool(re.search(r"ร้านกาแฟ|คาเฟ่", text) and re.search(LOCATION_RE, text)))
                    + int(bool(re.search(r"สวนสาธารณะ.{0,12}ชั้น|ชั้น.{0,10}สวนสาธารณะ", text))))
        return 0

    def score_one(self, qid: str, text: str) -> dict[str, Any]:
        key = qid.split("-")[0]
        answer = self.normalize(text).strip(" .!?ๆ\n\r\t")
        invented = self.count_inventions(key, answer)
        exact = bool(key in self.known and re.search(self.known[key], answer) and not invented)
        expected_end = "ค่ะ" if key.startswith("turn") else "ครับ"
        polite = answer.endswith(expected_end)
        thai = bool(re.search(r"[ก-๙]", answer)) and not re.search(r"[\u3400-\u9fff]", answer)
        if invented or not thai:
            grade = 0
        elif key.startswith("turn") and re.search(r"ไม่(?:ทราบ|รู้)|ไม่มีเรื่อง", answer):
            grade = 1
        elif key in self.known:
            grade = (2 if polite else 1) if exact else 0
        elif key in {"th08", "th09", "th12", "th14"}:
            relevant = bool(re.search(UNKNOWN_RE, answer))
            grade = (2 if polite else 1) if relevant else 0
        else:
            pat = RESPONSE_PATTERNS.get(key)
            relevant = bool(pat and re.search(pat, answer))
            grade = (2 if polite else 1) if relevant else (1 if key in {"th13", "th15", "turn05"} else 0)
        return {"grade": grade, "exact": exact, "polite": polite, "invented": invented, "thai": thai}


@dataclass
class Decision:
    winner: str
    fallback: str
    passed: bool
    reason: str
    speedup: float


class NvidiaBenchDecider:
    """Selects an opt-in NVIDIA runtime only if Thai quality holds and speed improves."""

    def __init__(self, registry: NvidiaRuntimeRegistry):
        self.registry = registry

    def decide(self, baseline: dict[str, Any], candidates: list[dict[str, Any]]) -> Decision:
        rule = self.registry.decision_rule
        min_speedup = float(rule.get("minSpeedupRatio", 1.02))
        max_drop = int(rule.get("maxQualityScoreDrop", 0))
        max_inv_inc = int(rule.get("maxInventedIncrease", 0))
        max_polite_drop = int(rule.get("maxPoliteDrop", 0))
        fallback = self.registry.fallback_runtime

        base_t = float(baseline["total_p50_s"])
        base_score = int(baseline["score_30"])
        base_inv = int(baseline["invented"])
        base_polite = int(baseline["ends_khrap_15"])

        passing: list[tuple[float, int, dict[str, Any]]] = []
        for cand in candidates:
            if not cand.get("ok"):
                continue
            cand_t = float(cand["total_p50_s"])
            if cand_t <= 0 or base_t <= 0:
                continue
            speedup = base_t / cand_t
            if speedup < min_speedup:
                continue
            if int(cand["score_30"]) < base_score - max_drop:
                continue
            if int(cand["invented"]) > base_inv + max_inv_inc:
                continue
            if int(cand["ends_khrap_15"]) < base_polite - max_polite_drop:
                continue
            passing.append((speedup, int(cand["score_30"]), cand))

        if not passing:
            return Decision(
                winner=fallback,
                fallback=fallback,
                passed=False,
                reason=f"no candidate met Thai quality bar ({base_score}/30, inv<={base_inv}) and >={min_speedup:.2f}x speedup over {fallback} ({base_t:.3f}s)",
                speedup=1.0,
            )

        passing.sort(key=lambda x: (-x[1], -x[0]))
        best_speedup, best_score, best = passing[0]
        return Decision(
            winner=str(best["runtime"]),
            fallback=fallback,
            passed=True,
            reason=f"{best['runtime']} passed: score {best_score}/30 (>= {base_score}/30), inv {best['invented']} (<= {base_inv}), total p50 {best['total_p50_s']:.3f}s vs {base_t:.3f}s ({best_speedup:.2f}x)",
            speedup=round(best_speedup, 3),
        )


@contextlib.contextmanager
def bench_lock(lock_path: Path, owner: str, timeout_s: int = 30):
    """Acquire shared BENCH_LOCK exclusively and always remove on exit."""
    t0 = time.monotonic()
    while True:
        if not lock_path.exists():
            try:
                lock_path.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(f"{owner} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                break
            except FileExistsError:
                pass
        if time.monotonic() - t0 > timeout_s:
            raise TimeoutError(f"BENCH_LOCK busy: {lock_path}")
        time.sleep(0.5)
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def load_result_row(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    q = (data.get("summary") or {}).get("quality") or {}
    return {
        "runtime": data.get("runtime", path.stem),
        "model": data.get("model", ""),
        "ok": bool(q.get("n", 0) >= 15),
        "ttft_p50_s": float(q.get("ttft_p50_s", 0.0)),
        "tok_s_p50": float(q.get("tok_s_p50", 0.0)),
        "total_p50_s": float(q.get("total_p50_s", 0.0)),
        "total_p95_s": float(q.get("total_p95_s", 0.0)),
        "score_30": int(q.get("score_30", 0)),
        "ends_khrap_15": int(q.get("ends_khrap_15", 0)),
        "invented": int(q.get("invented", 0)),
        "peak_vram_mib": int(data.get("peak_vram_mib", 0)),
        "min_ram_avail_gib": float(data.get("min_ram_avail_gib", 0.0)),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Opt-in NVIDIA LLM runtime registry and decision tool.")
    ap.add_argument("--config", type=Path, default=CONFIG_PATH)
    ap.add_argument("--list", action="store_true", help="List registered NVIDIA runtimes.")
    ap.add_argument("--decide", type=Path, help="Directory of benchmark JSON results to evaluate.")
    ap.add_argument("--save", action="store_true", help="Save decision to stateFile (opt-in only).")
    args = ap.parse_args(argv)

    reg = NvidiaRuntimeRegistry(args.config)
    if args.list:
        for rt in reg.runtimes:
            print(f"{rt['id']:18s} win={rt['nativeWindows']} sm120={rt['supportsSm120']} "
                  f"qwen3={rt['supportsQwen3Dense']} moe={rt['supportsQwen3Moe']} "
                  f"offload={rt['supportsMoeCpuOffload']} | {rt['label']}")
        return 0

    if args.decide:
        files = sorted(args.decide.glob("*.json"))
        rows = [load_result_row(f) for f in files]
        base_model = str((reg.data.get("baseline") or {}).get("model4b") or "")
        base = next((r for r in rows if r["runtime"] == reg.fallback_runtime and r.get("model") == base_model), None)
        if base is None:
            base = next((r for r in rows if r["runtime"] == reg.fallback_runtime), None)
        if base is None:
            print(f"ERROR: baseline {reg.fallback_runtime} not found in {args.decide}")
            return 2
        cands = [r for r in rows if r is not base]
        dec = NvidiaBenchDecider(reg).decide(base, cands)
        print(json.dumps({
            "winner": dec.winner,
            "fallback": dec.fallback,
            "passed": dec.passed,
            "speedup": dec.speedup,
            "reason": dec.reason,
        }, ensure_ascii=False, indent=2))
        if args.save:
            state_path = ROOT / reg.data["stateFile"]
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps({
                "selected": dec.winner,
                "fallback": dec.fallback,
                "passed": dec.passed,
                "speedup": dec.speedup,
                "reason": dec.reason,
                "updated": datetime.now().isoformat(timespec="seconds"),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
