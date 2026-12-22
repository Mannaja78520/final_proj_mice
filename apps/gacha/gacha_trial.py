"""100 trial prizes on simulated machines: the real prize rules, no real board, stock or log.

Each trial builds its own Gacha brain in a temporary folder with two pretend
machines, sends it one game win (or two, for the repeat case) and compares the
GDISPENSE commands that went out with what should have gone out. The raw row
of every trial is appended to <data>/trials/<run>.jsonl and never removed.
"""
import json
import random
import re
import sys
import tempfile
import time
from pathlib import Path

_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

import gacha as gm

KINDS = ["win", "score_low", "no_prize", "repeat", "other_machine",
         "all_empty", "event_closed", "person_limit", "offline", "jam"]
EXPECT = {"win": "given", "score_low": "no_prize", "no_prize": "no_prize", "repeat": "repeat",
          "other_machine": "given", "all_empty": "out", "event_closed": "closed",
          "person_limit": "limit", "offline": "offline", "jam": "jam"}
WINS = [("wheel", "teddy"), ("claw", "teddy"), ("memory", "won"), ("quiz", "5")]
REASONS = {"no prize for this result": "no_prize", "out everywhere": "out",
           "event closed": "closed", "person limit reached": "limit", "no machine": "offline"}


def plan(seed, count=100):
    """The kinds of one run: every kind equally often, in an order the seed fixes."""
    kinds = (KINDS * (count // len(KINDS) + 1))[:count]
    random.Random(str(seed)).shuffle(kinds)
    return kinds


class Board:
    """A pretend gachapon board that answers G? and GDISPENSE."""

    def __init__(self, stock, online=True, result="done"):
        self.stock, self.online, self.result = stock, online, result
        self.last = {}

    def cmd(self, text):
        if not self.online:
            raise ConnectionError("no answer")
        if text == "G?":
            return json.dumps({"state": "idle", "stock": self.stock, "last": self.last})
        if text.startswith("GDISPENSE"):
            if self.stock <= 0:
                return "ERR empty"
            if self.result == "done":
                self.stock -= 1
            self.last = {"seq": 1, "result": self.result}
            return "OK dispensing seq=1 stock=%d" % self.stock
        return "ERR unknown"


class Brain(gm.Gacha):
    def wait_done(self, m, seq):
        return ""           # no background poll: the trial reads the board itself


def one(kind, i):
    game, result = WINS[i % len(WINS)]
    if kind == "score_low":
        game, result = "quiz", "1"
    elif kind == "no_prize":
        game, result = "wheel", "try again"
    person = "guest%03d" % (i + 1)
    a, b = Board(5), Board(5)
    if kind == "other_machine":
        a.stock = 0
    elif kind == "all_empty":
        a.stock = b.stock = 0
    elif kind == "offline":
        a.online = b.online = False
    elif kind == "jam":
        a.result = "jam"
    boards = {"sim:1": a, "sim:2": b}
    sent = []

    def send(dev, text):
        try:
            reply = boards[dev].cmd(text)
        except ConnectionError:
            if text.startswith("GDISPENSE"):
                sent.append({"machine": dev[-1], "command": text, "reply": "no answer"})
            raise
        if text.startswith("GDISPENSE"):
            sent.append({"machine": dev[-1], "command": text, "reply": reply})
        return reply

    with tempfile.TemporaryDirectory(prefix="mice_trial_") as tmp:
        cfg = Path(tmp) / "gacha.json"
        cfg.write_text(json.dumps({
            "machines": [{"id": "1", "dev": "sim:1", "item": "toy"},
                         {"id": "2", "dev": "sim:2", "item": "toy"}],
            "items": {"toy": {"label": "toy"}},
            "event": {"name": "trial", "open": kind != "event_closed"},
            "games": [{"game": "wheel", "result": "teddy", "item": "toy"},
                      {"game": "claw", "result": "teddy", "item": "toy"},
                      {"game": "memory", "result": "won", "item": "toy"},
                      {"game": "quiz", "min": 4, "item": "toy"}]}), encoding="utf-8")
        g = Brain(cfg, tmp, send=send, find_dev=lambda name: None, sleep=lambda s: None)
        if kind == "person_limit":
            g.save_rules({"items": [{"item": "toy", "per_person": "1"}], "people": []})
            g.log_event({"kind": "dispense", "item": "toy", "person": person, "event": "trial"})
        ref = "trial-%d" % i
        ans = g.game_event(game, result, person=person, ref=ref)
        if kind == "repeat":
            ans = g.game_event(game, result, person=person, ref=ref)

    last = ""
    ok_sent = [s for s in sent if s["reply"].startswith("OK")]
    if ok_sent:
        last = boards["sim:" + ok_sent[-1]["machine"]].last.get("result", "")
    if ans.get("repeat"):
        got = "repeat" if len(ok_sent) == 1 else "given_twice"
    elif ans.get("ok"):
        got = "given" if last == "done" else last or "unknown"
    else:
        got = REASONS.get(ans.get("reason"), str(ans.get("reason")))
    should_send = {"given": 1, "jam": 1, "repeat": 1}.get(EXPECT[kind], 0)
    return {"i": i + 1, "kind": kind, "game": game, "result": result, "person": person,
            "expect": EXPECT[kind], "got": got, "sent": sent,
            "stock": [a.stock, b.stock], "simulated": True,
            "pass": got == EXPECT[kind] and len(ok_sent) == should_send}


def run_one(data_dir, run, seed, i):
    """Trial `i` (from 0) of `run`: do it, append the raw row, return the row."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(run or "")):
        raise ValueError("bad run id")
    kinds = plan(seed)
    if not 0 <= i < len(kinds):
        raise ValueError("trial number out of range")
    row = dict(one(kinds[i], i), run=run, seed=str(seed), t=time.strftime("%Y-%m-%d %H:%M:%S"))
    folder = Path(data_dir) / "trials"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / (run + ".jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row
