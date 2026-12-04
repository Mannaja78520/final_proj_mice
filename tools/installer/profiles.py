"""The kinds of PC the installer knows (config/install_profiles.json) and the choice of one.

A profile says what a kind of machine needs; the steps read it instead of looking at the GPU
themselves, so a new kind of PC is data, not code. The hardware thread's
config/hardware_profiles.json (same ids) is merged over ours when it exists."""
import json
from pathlib import Path

import registry

# keys the hardware file may override (it owns what the hardware needs; we own the packaging).
# NOT "match": its tiers (any, integrated, none) are the hardware thread's words; the installer's
# detection tiers (gpu, gpu-other, igpu, cpu) decide the suggestion, and mixing them made every PC suggest cpu.
SHARED_KEYS = ("runtimes", "pipExtras", "drivers", "approxGB")


class Profiles:
    def __init__(self, code, saved_file):
        data = registry.load(Path(code) / "config" / "install_profiles.json")
        self.ask_seconds = int(data.get("askSeconds", 60))
        self.items = {p["id"]: dict(p) for p in data["profiles"]}
        self.layers = list(data.get("layers", []))
        self.order = [p["id"] for p in data["profiles"]]
        self.saved_file = Path(saved_file)
        self.merge_hardware_file(Path(code) / "config" / "hardware_profiles.json")

    def merge_hardware_file(self, path):
        """Best effort: a missing or odd file changes nothing."""
        if not path.exists():
            return
        try:
            raw = registry.load(path)
        except (OSError, ValueError):
            return
        rows = raw.get("profiles", raw) if isinstance(raw, dict) else raw
        rows = rows.values() if isinstance(rows, dict) else rows
        for row in rows or []:
            mine = self.items.get(row.get("id")) if isinstance(row, dict) else None
            if mine:
                for key in SHARED_KEYS:
                    if key in row:
                        mine[key] = row[key]

    # ---- reading ---------------------------------------------------------------------------------
    def get(self, pid):
        return self.items.get(pid)

    def ids(self):
        return list(self.order)

    def suggest(self, vendor, tier):
        """The profile that fits what was detected (vendor and tier as the hardware step worked them out)."""
        for pid in self.order:
            m = self.items[pid].get("match", {})
            if m.get("vendor") == vendor and m.get("tier") == tier:
                return pid
        return self.order[-1]                                # the last one is the safe fallback (cpu)

    def fits(self, pid, vendor):
        """False when the person picked a kind whose graphics this PC does not show (a warning, not a stop).
        `vendor` is one vendor word or a list of them (the card's and the built-in graphics')."""
        want = self.items[pid].get("match", {}).get("vendor")
        have = [vendor] if isinstance(vendor, str) else list(vendor)
        return want in (None, "none") or want in have

    @staticmethod
    def detect(info, vram_gb=0.0):
        """The processor and the graphics, apart, from the hardware probe (see resource_hardware.split_hardware)."""
        import resource_hardware as hw
        adapters = list(info.get("gpus", []))
        if info.get("npu"):
            adapters.append({"name": "NPU", "vendor": "intel", "kind": "npu"})
        return hw.split_hardware(adapters, info.get("cpu", ""), vram_gb, hw.load_vendors())

    # ---- what the processor adds on top of the graphics' profile ---------------------------------
    def layered(self, profile, kinds):
        """The profile plus every layer whose `when` fits the detected processor/graphics (kinds from
        resource_hardware.split_hardware). The profile's own dict is not changed; the layer's `like` profile
        supplies runtimes, pipExtras and approxGB, so those numbers live in one place."""
        out = dict(profile)
        out["layers"] = []
        for layer in self.layers:
            like = self.items.get(layer.get("like"))
            if not like or profile["id"] in layer.get("unlessProfile", []) or not self.layer_fits(layer.get("when", {}), kinds or {}):
                continue
            for key in ("runtimes", "pipExtras"):
                out[key] = list(out.get(key, [])) + [x for x in like.get(key, []) if x not in out.get(key, [])]
            out["approxGB"] = out.get("approxGB", 0) + like.get("approxGB", 0)
            out["layers"].append(layer["id"])
        return out

    @staticmethod
    def layer_fits(when, kinds):
        if "cpuVendor" in when and kinds.get("cpuVendor") != when["cpuVendor"]:
            return False
        any_of = when.get("anyOf")
        return not any_of or any(kinds.get(k) not in (None, False, "none") for k in any_of)

    # ---- the choice made last time ---------------------------------------------------------------
    def saved(self):
        try:
            pid = json.loads(self.saved_file.read_text(encoding="utf-8")).get("id")
        except (OSError, ValueError):
            return None
        return pid if pid in self.items else None

    def save(self, pid, how):
        self.saved_file.parent.mkdir(parents=True, exist_ok=True)
        self.saved_file.write_text(json.dumps({"id": pid, "how": how}, indent=1), encoding="utf-8")
