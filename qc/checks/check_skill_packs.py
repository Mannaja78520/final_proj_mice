"""Every skill that a rule or a profile names is really in the repo or says how to get it.

Audit 2026-12-23: the rules demanded `impeccable`, which only existed on one PC, and the web
profile lacked `break-ui` and `animate`, which the rules made mandatory. An AI in a fresh
checkout then either skipped the rule or claimed a skill it never had.
"""
import json
import re
import sys

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import skill_pick  # noqa: E402

AREA = "tools"
TITLE = "skills named by the rules exist and are picked by task"
SLOW = False


def run(t):
    reg = json.loads((F.CODE / "config" / "skills_packs.json").read_text(encoding="utf-8"))
    have = {p.parent.name for p in (F.CODE / ".agents" / "skills").glob("*/SKILL.md")}
    packs = {p["name"]: p for p in reg["packs"]}
    for name, prof in reg["profiles"].items():
        lost = [s for s in prof["skills"] if s not in have
                and "install" not in packs.get(s, {}) and s not in reg["clis"]]
        t.ok(not lost, "profile %s: every skill is in the repo or has an install line" % name, ", ".join(lost))
        extra = [s for s in prof.get("must_run", ()) if s not in prof["skills"]]
        t.ok(not extra, "profile %s: must_run is part of its skills" % name, ", ".join(extra))

    rule = (F.CODE / "docs" / "ai_rules" / "packs" / "ui_design.md").read_text(encoding="utf-8")
    steps = "\n".join(re.findall(r"^  [123]\. .*$", rule, re.M))
    named = set(re.findall(r"`([a-z][a-z-]+)`", steps))
    web, motion = (reg["profiles"][k]["must_run"] for k in ("web-ui", "motion"))
    t.ok(named == set(web) | set(motion), "the web rule and must_run name the same skills",
         "only in one of them: " + ", ".join(sorted(named ^ (set(web) | set(motion)))))

    for rel, system, want, not_want in (
            ("apps/camera/app.js", "app-camera", "break-ui", "mice-debugging"),
            ("main_python/web/hub/parts/a.css", "hub-web", "impeccable", "mice-debugging"),
            ("main_python/hub_api_help.py", "hub-web", "mice-debugging", "impeccable"),
            ("tools/rl_compare/x.py", "rl-compare", "mujoco-playground-rl", "impeccable"),
            ("docs/web_style.md", "docs", None, "impeccable")):
        got = skill_pick.for_file(rel, system)
        t.ok((want is None or want in got) and not_want not in got,
             "%s gets the skills of its own work" % rel, ", ".join(got) or "none")
