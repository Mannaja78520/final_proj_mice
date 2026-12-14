"""Per-motion over-acceleration tick in Nong Studio: soft rig vs hard servo limits.

User 2026-12-11: for a motion ticked allow over-acceleration, a real module
asks for confirmation ONLY when speed exceeds the servo spec; speed within spec
needs no confirm, even though servo acceleration is unmeasured. Without the
tick nothing changes (soft limit rejects; hard limits confirm). UI and 4-lang
Help state that servo acceleration is not measured.
"""
import json
import subprocess
from pathlib import Path

NAME = "check_over_accel"

JS_PROBE = r"""
const fs = require("fs");
const path = require("path");
const root = process.argv[1];
const { context, STUDIO } = require(path.join(root, "qc/data/video_group.cjs"));
const { c, run } = context();
function section(file, start, end) {
  const src = fs.readFileSync(path.join(STUDIO, "web/app_parts", file), "utf8").replace(/\r\n/g, "\n");
  const a = src.indexOf(start), b = end ? src.indexOf(end, a + 1) : src.length;
  if (a < 0 || b <= a) throw new Error("missing section in " + file);
  run(src.slice(a, b));
}
section("music_on_a_keyframe.js", "function parseSeqYaml(", "function loadParsedSeq(");
section("project_save_load.js", "function cleanName(", "function setWorkName(");
const tl = fs.readFileSync(path.join(STUDIO, "web/app_parts/timeline.js"), "utf8").replace(/\r\n/g, "\n");
const s0 = tl.indexOf("function buildPlayKeys(");
run(tl.slice(s0, tl.indexOf("\n}\n", s0) + 3));
run("function playKeys(){ return buildPlayKeys(); }");

c.confirmCalls = [];
c.confirmAnswer = false;
c.confirm = msg => { c.confirmCalls.push(String(msg)); return c.confirmAnswer; };

const out = run(`(() => {
  SMOOTH = { on: false, sources: {} };
  const base = RIG.home.slice();
  const fast = RIG.home.slice();
  // 15 deg on R_SH_R (index 5) in 140 ms: cosine peak speed ~168.3 deg/s (44.9% of 375),
  // peak accel ~3777 deg/s^2 (125.9% of soft 3000).
  fast[5] = base[5] + 15;
  keys = [
    { pose: base.slice(), t: 1000, hold: 0 },
    { pose: fast.slice(), t: 140, hold: 0 },
  ];
  $("projName").value = "entaneer_test";
  $("loopChk").checked = false;
  $("speedDps").value = 120;
  $("seqNext").value = "";

  // 1. Default unticked: soft limit rejects in sim and on robot without asking confirm
  const defAllowed = overAccel.allowed();
  const simOff = overAccel.checkSimulation(keys);
  confirmCalls.length = 0;
  const robOff = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robOffConfirms = confirmCalls.length;
  const yamlOff = buildYaml().yaml;

  // 2. Ticked: soft limit allowed in sim, unknown hard accel stated honestly, YAML persists,
  // UI stat mentions servo acceleration is not measured
  overAccel.set(true, { silent: true });
  const chkSeq = $("allowOverAccel").checked;
  const chkVid = $("vidAllowOverAccel").checked;
  const statTicked = $("overAccelStat").textContent;
  const hardAccDefault = overAccel.hardAccel(5);
  const simOn = overAccel.checkSimulation(keys);
  const yamlOn = buildYaml().yaml;
  const parsedOn = parseSeqYaml(yamlOn);

  // 3. Real module when ticked & speed within spec: NO confirm even though accel is unmeasured
  confirmCalls.length = 0; confirmAnswer = false;
  const robWithinSpec = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robWithinSpecConfirms = confirmCalls.length;

  // 4. Raw YAML upload gate when ticked & speed within spec: NO confirm
  confirmCalls.length = 0; confirmAnswer = false;
  const rawWithinSpec = overAccel.confirmRawYaml("UPLOAD it", yamlOn);
  const rawWithinSpecConfirms = confirmCalls.length;

  // 5. Known hard accel spec: between soft (3000) and hard (5000) needs NO confirm;
  // above hard (3200) fails sim, but when ticked & speed within spec still needs NO confirm on robot;
  // unticked above hard still asks confirm
  RIG.servoHardAccel = Array(10).fill(5000);
  confirmCalls.length = 0; confirmAnswer = false;
  const robBetween = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robBetweenConfirms = confirmCalls.length;

  RIG.servoHardAccel = Array(10).fill(3200);
  const simAboveHard = overAccel.checkSimulation(keys);
  confirmCalls.length = 0; confirmAnswer = false;
  const robAboveHardTicked = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robAboveHardTickedConfirms = confirmCalls.length;
  delete RIG.servoHardAccel;

  // 6. Hard speed limit (servoMaxDps = 375): 80 deg in 250 ms -> ~502.7 deg/s > 375
  // Even when ticked, exceeding servo speed spec asks confirm on real module
  const tooFast = RIG.home.slice();
  tooFast[5] = base[5] + 80;
  const speedKeys = [
    { pose: base.slice(), t: 1000, hold: 0 },
    { pose: tooFast.slice(), t: 250, hold: 0 },
  ];
  const simHardSpeed = overAccel.checkSimulation(speedKeys);
  confirmCalls.length = 0; confirmAnswer = false;
  const robHardSpeedDecline = overAccel.confirmForRobot("RUN it on the robot", speedKeys);
  const robHardSpeedConfirms1 = confirmCalls.length;
  confirmAnswer = true;
  const robHardSpeedAccept = overAccel.confirmForRobot("RUN it on the robot", speedKeys);
  const robHardSpeedConfirms2 = confirmCalls.length;

  // Raw YAML upload with speed over spec asks confirm
  keys = speedKeys;
  const yamlSpeed = buildYaml().yaml;
  confirmCalls.length = 0; confirmAnswer = false;
  const rawSpeedDecline = overAccel.confirmRawYaml("UPLOAD it", yamlSpeed);
  const rawSpeedConfirms = confirmCalls.length;

  return {
    defAllowed, simOff, robOff, robOffConfirms,
    yamlOffHasKey: yamlOff.includes("allow_over_accel:"),
    chkSeq, chkVid, statTicked, hardAccDefault, simOn,
    yamlOnHasKey: yamlOn.includes("\\nallow_over_accel: true\\n"),
    parsedAllow: parsedOn.allowOverAccel, parsedSkipped: parsedOn.skipped,
    robWithinSpec, robWithinSpecConfirms,
    rawWithinSpec, rawWithinSpecConfirms,
    robBetween, robBetweenConfirms,
    simAboveHard, robAboveHardTicked, robAboveHardTickedConfirms,
    simHardSpeed, robHardSpeedDecline, robHardSpeedConfirms1,
    robHardSpeedAccept, robHardSpeedConfirms2,
    rawSpeedDecline, rawSpeedConfirms,
  };
})()`);
console.log(JSON.stringify(out));
"""


def run(t):
    root = Path(__file__).resolve().parents[2]
    # 1. Check built Studio HTML and 4-language Help
    studio_html = (root / "nong/main_python_set_nong/web/index.html").read_text(encoding="utf-8")
    t.ok('id="allowOverAccel"' in studio_html, "built Studio Sequence card has allowOverAccel tick")
    t.ok('id="vidAllowOverAccel"' in studio_html, "built Studio Video card has vidAllowOverAccel tick")
    t.ok("servo acceleration is not measured" in studio_html,
         "built Studio Video UI states servo acceleration is not measured")

    help_markers = {
        "apps/studio/help/en.html": ("Allow faster speed-up than rig limit", "servo acceleration is not measured"),
        "apps/studio/help/th.html": ("อนุญาตความเร่งเกินค่าจำกัดริก", "ไม่ได้ถูกวัดไว้"),
        "apps/studio/help/zh.html": ("允许超过骨架加速度限制", "未实际测量"),
        "apps/studio/help/ja.html": ("リグの加速度上限を超える動きを許可", "実測されていません"),
        "main_python/web/help/parts/nong.html": ("allow_over_accel", "Servo acceleration is not measured"),
        "main_python/web/help.html": ("allow_over_accel", "Servo acceleration is not measured"),
    }
    for rel, needles in help_markers.items():
        text = (root / rel).read_text(encoding="utf-8")
        for needle in needles:
            t.ok(needle in text, f"Help documents over-accel & unmeasured accel ({needle}): {rel}")

    # 2. Execute real Studio over_accel.js + yaml_export.js + parseSeqYaml in Node VM
    proc = subprocess.run(
        ["node", "-e", JS_PROBE, str(root)],
        cwd=str(root), capture_output=True, text=True, encoding="utf-8", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )
    t.ok(proc.returncode == 0, "Node VM over_accel probe runs cleanly", proc.stderr.strip())
    if proc.returncode != 0:
        return
    r = json.loads(proc.stdout.strip().splitlines()[-1])

    t.ok(r["defAllowed"] is False, "over-acceleration tick defaults to OFF")
    t.ok(r["simOff"]["ok"] is False and r["simOff"]["reason"] == "soft_accel",
         "unticked motion above soft accel limit is still rejected", r["simOff"])
    t.ok(r["robOff"] is False and r["robOffConfirms"] == 0,
         "unticked over-accel motion is blocked on real module without bypassing gate", r)
    t.ok(r["yamlOffHasKey"] is False, "unticked YAML omits allow_over_accel header")

    t.ok(r["chkSeq"] is True and r["chkVid"] is True,
         "overAccel.set(true) syncs both Sequence and Video checkboxes")
    t.ok("not measured" in r["statTicked"],
         "overAccelStat UI states servo acceleration is not measured", r["statTicked"])
    t.ok(r["hardAccDefault"] is None, "hard servo acceleration spec stays null (unknown), never invented")
    t.ok(r["simOn"]["ok"] is True and r["simOn"]["reason"] == "allowed_soft_over"
         and r["simOn"]["report"]["hardAccelUnknown"] is True,
         "ticked motion above soft accel limit is allowed in simulation and flags unknown hard accel", r["simOn"])
    t.ok(r["yamlOnHasKey"] is True and r["parsedAllow"] is True and r["parsedSkipped"] == 0,
         "allow_over_accel: true survives Studio YAML export -> parse round-trip", r)

    t.ok(r["robWithinSpec"] is True and r["robWithinSpecConfirms"] == 0,
         "ticked motion with speed within servo spec needs NO confirm on real module even though accel is unmeasured", r)
    t.ok(r["rawWithinSpec"] is True and r["rawWithinSpecConfirms"] == 0,
         "ticked raw YAML upload with speed within servo spec needs NO confirm", r)

    t.ok(r["robBetween"] is True and r["robBetweenConfirms"] == 0,
         "between soft limit and a known hard spec needs no confirm when ticked", r)
    t.ok(r["simAboveHard"]["ok"] is False and r["simAboveHard"]["reason"] == "hard_accel",
         "exceeding a known hard accel spec fails simulation gate", r["simAboveHard"])
    t.ok(r["robAboveHardTicked"] is True and r["robAboveHardTickedConfirms"] == 0,
         "when ticked, real module asks confirm ONLY for speed over spec (speed within spec needs no confirm)", r)

    t.ok(r["simHardSpeed"]["ok"] is False and r["simHardSpeed"]["reason"] == "hard_speed",
         "exceeding servo hard speed spec fails simulation gate even when ticked", r["simHardSpeed"])
    t.ok(r["robHardSpeedDecline"] is False and r["robHardSpeedConfirms1"] == 1,
         "exceeding servo hard speed spec requires user-present confirm on real module and blocks on cancel", r)
    t.ok(r["robHardSpeedAccept"] is True and r["robHardSpeedConfirms2"] == 2,
         "exceeding servo hard speed spec proceeds only after user-present confirm", r)
    t.ok(r["rawSpeedDecline"] is False and r["rawSpeedConfirms"] == 1,
         "raw YAML upload with speed over spec also enforces confirm gate", r)
