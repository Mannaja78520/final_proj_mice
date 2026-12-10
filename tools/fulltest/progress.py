"""How far the full test is: percent, step name and time left, on the console and in a small file (user 2026-12-04).

A run takes hours; the person (or Claude, from far away) must see how far it is without disturbing it. Steps are weighted by
the minutes they are expected to take (config/full_test.json "progress"), not counted equally. Inside a step a probe may
report a fraction (QC: checks finished, speed tests: parts finished); without a probe the step counts as 0 until it ends.
Light on purpose: a poll every few seconds reads only the NEW bytes of one log and writes two tiny files."""
import json
import os
import re
import threading
import time
from pathlib import Path


class LogProbe:
    """Reads the new bytes of one log since a given time and returns (fraction or None, short detail).
    `total` = regex whose group(s) sum to the whole; `tick` = regex that counts one finished part per matching line;
    `ratio` = regex with two groups "done/total" (the last such line wins). Each is optional."""

    def __init__(self, path, total=None, tick=None, ratio=None):
        self.path, self.total, self.tick, self.ratio = Path(path), total and re.compile(total), tick and re.compile(tick), ratio and re.compile(ratio)
        self.reset(0)

    def reset(self, since):
        """Forget what was read; a log older than `since` (the step's start) is a leftover of an earlier run and is ignored."""
        self.since, self.pos, self.whole, self.done, self.last = since, 0, 0, 0, None
        self.carry = ""

    def read(self):
        try:
            st = self.path.stat()
        except OSError:
            return None, ""
        if st.st_mtime < self.since:
            return None, ""
        if st.st_size < self.pos:                                          # truncated (a new run wrote it again)
            self.pos, self.whole, self.done, self.last, self.carry = 0, 0, 0, None, ""
        try:
            with open(self.path, "rb") as f:
                f.seek(self.pos)
                data = f.read()
        except OSError:
            return None, ""
        self.pos += len(data)
        lines = (self.carry + data.decode("utf-8", "replace")).split("\n")
        self.carry = lines.pop()                                           # a half line waits for the rest
        for line in lines:
            if self.total and not self.whole:
                m = self.total.search(line)
                if m:
                    self.whole = sum(int(g) for g in m.groups() if g)
            if self.tick and self.tick.search(line):
                self.done += 1
            if self.ratio:
                m = self.ratio.search(line)
                if m:
                    self.last = (int(m.group(1)), int(m.group(2)))
        if self.ratio and self.last and self.last[1] > 0:
            return min(1.0, self.last[0] / self.last[1]), "%d of %d parts" % self.last
        if self.whole > 0:
            return min(1.0, self.done / self.whole), "%d of %d checks" % (min(self.done, self.whole), self.whole)
        return None, ""


class Progress:
    def __init__(self, out, cfg, say, clock=time.time, probes=None, label=""):
        """out = results folder; cfg = config/full_test.json "progress"; say(text) prints a line; probes = {step name: LogProbe}."""
        self.out, self.cfg, self.say, self.clock, self.probes, self.label = Path(out), cfg, say, clock, probes or {}, label
        self.order = list(cfg["weights"])
        self.weight = {k: float(v) for k, v in cfg["weights"].items()}      # expected minutes; 0 = will not run
        self.status = {k: "waiting" for k in self.order}
        self.spent = {}                                                     # seconds each finished step really took
        self.t0, self.current, self.began, self.detail, self.fraction = clock(), None, None, "", 0.0
        self.last_say = 0.0
        self.lock = threading.Lock()
        self.stop_flag, self.thread = threading.Event(), None

    # ---- the plan, changed while it runs ---------------------------------------------------------------------------
    def set_weight(self, name, minutes):
        with self.lock:
            if name in self.weight:
                self.weight[name] = float(minutes)

    def skip(self, name):
        with self.lock:
            self.status[name] = "skipped"
            self.weight[name] = 0.0

    def begin(self, name):
        with self.lock:
            self.current, self.began, self.detail, self.fraction = name, self.clock(), "", 0.0
            self.status[name] = "running"
            probe = self.probes.get(name)
            if probe:
                probe.reset(self.began - 2)
        self.update(force_say=True)

    def finish(self, name, status):
        with self.lock:
            self.spent[name] = self.clock() - (self.began or self.clock())
            self.status[name] = status
            if status == "skipped":
                self.weight[name] = 0.0
            self.current, self.fraction, self.detail = None, 0.0, ""
        self.update(force_say=True)

    # ---- the numbers -----------------------------------------------------------------------------------------------
    def snapshot(self):
        now = self.clock()
        total = sum(self.weight.values()) or 1.0
        finished = sum(self.weight[k] for k in self.order if self.status[k] in ("ok", "failed"))
        cur = self.current
        f = max(0.0, min(1.0, self.fraction)) if cur else 0.0
        done = finished + (self.weight[cur] * f if cur else 0.0)
        ended = cur is None and all(self.status[k] != "running" and self.status[k] != "waiting" for k in self.order)
        pct = 100.0 if ended else min(99.0, 100.0 * done / total)
        # how much slower or faster this PC is than the guessed minutes, from the steps already finished (kept sensible)
        guessed = sum(self.weight[k] * 60 for k in self.spent if self.weight.get(k))
        real = sum(self.spent[k] for k in self.spent if self.weight.get(k))
        lo, hi = self.cfg.get("speedRatioLimits", [0.5, 3.0])
        ratio = max(lo, min(hi, real / guessed)) if guessed > 60 else 1.0
        left = 0.0
        if cur:
            in_step = now - self.began
            expected = self.weight[cur] * 60 * ratio
            if f >= 0.03 and in_step > 30:
                left += in_step * (1 - f) / f
            elif f == 0:
                left += max(expected - in_step, expected * 0.1)             # over the guess: never say "done" while it still runs
            else:
                left += expected * (1 - f)
        left += sum(self.weight[k] * 60 * ratio for k in self.order if self.status[k] == "waiting")
        names = self.cfg.get("names", {})
        return {"percent": round(pct, 1), "stage": cur or ("finished" if ended else "between steps"),
                "stageName": names.get(cur, cur) if cur else "", "stageDetail": self.detail,
                "elapsedSeconds": int(now - self.t0), "etaSeconds": None if ended else int(left),
                "etaAt": None if ended else time.strftime("%Y-%m-%d %H:%M", time.localtime(now + left)),
                "finished": ended, "label": self.label,
                "stages": [{"name": k, "status": self.status[k], "expectedMinutes": self.weight[k]} for k in self.order],
                "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))}

    @staticmethod
    def span(seconds, th=False):
        s = int(seconds or 0)
        if s >= 3600:
            return "%d %s %02d %s" % (s // 3600, "ชม." if th else "h", s % 3600 // 60, "นาที" if th else "min")
        if s >= 60:
            return "%d %s" % (round(s / 60), "นาที" if th else "min")
        return "ไม่ถึง 1 นาที" if th else "under 1 min"

    def line(self, snap):
        if snap["finished"]:
            return "[100%%] finished in %s" % self.span(snap["elapsedSeconds"])
        part = "%s%s" % (snap["stage"], " (%s)" % snap["stageDetail"] if snap["stageDetail"] else "")
        return "[%3d%%] %s | left about %s, done ~%s" % (snap["percent"], part, self.span(snap["etaSeconds"]), snap["etaAt"][11:])

    def line_th(self, snap):
        if snap["finished"]:
            return "ทดสอบเสร็จแล้ว ใช้เวลา %s" % self.span(snap["elapsedSeconds"], True)
        part = "%s%s" % (snap["stageName"] or snap["stage"], " (%s)" % snap["stageDetail"] if snap["stageDetail"] else "")
        return "คืบหน้า %d%% | ตอนนี้: %s | เหลือประมาณ %s จะเสร็จราว %s" % (
            snap["percent"], part, self.span(snap["etaSeconds"], True), snap["etaAt"][11:])

    def update(self, force_say=False):
        """Read the probe of the running step, write the files, and print a line when it is time (a step change, or every few minutes)."""
        with self.lock:
            probe = self.probes.get(self.current)
            if probe:
                got, detail = probe.read()
                if got is not None:
                    self.fraction, self.detail = got, detail
            snap = self.snapshot()
        try:
            self.out.mkdir(parents=True, exist_ok=True)
            tmp = self.out / "progress.json.tmp"
            tmp.write_text(json.dumps(snap, indent=1, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.out / "progress.json")                    # a reader never sees a half file
            tmp = self.out / "PROGRESS.txt.tmp"
            tmp.write_text(self.line(snap) + "\n" + self.line_th(snap) + "\nupdated " + snap["updatedAt"] + "\n", encoding="utf-8")
            os.replace(tmp, self.out / "PROGRESS.txt")
        except OSError:
            pass                                                           # a full disk must never stop the test
        now = self.clock()
        if force_say or now - self.last_say >= self.cfg.get("printSeconds", 300):
            self.last_say = now
            self.say(self.line(snap))
        return snap

    # ---- the background beat ---------------------------------------------------------------------------------------
    def start(self):
        if self.cfg.get("pollSeconds", 15) <= 0 or self.thread:
            return
        self.thread = threading.Thread(target=self._beat, daemon=True, name="full-test-progress")
        self.thread.start()

    def _beat(self):
        while not self.stop_flag.wait(self.cfg.get("pollSeconds", 15)):
            try:
                self.update()
            except Exception:                                              # progress is a help, never a reason to stop the test
                pass

    def stop(self):
        self.stop_flag.set()
        if self.thread:
            self.thread.join(timeout=5)
