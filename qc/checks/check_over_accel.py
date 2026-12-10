"""Per-motion over-acceleration tick in Nong Studio: soft rig vs hard servo limits.

User 2026-12-11: motions following a video may exceed the configured soft rig
acceleration limit (RIG.servoAccel) when a per-motion tick is enabled, without
extra confirmation in preview/export. Unticked motions still reject. Hard limits
from the servo's real spec (speed known from servos.json/RIG.servoMaxDps; real
acceleration currently unknown and never invented) stay gated on a real module
and require explicit confirmation with the user physically present.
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

  // 2. Ticked: soft limit allowed in sim, unknown hard accel stated honestly, YAML persists
  overAccel.set(true, { silent: true });
  const chkSeq = $("allowOverAccel").checked;
  const chkVid = $("vidAllowOverAccel").checked;
  const hardAccDefault = overAccel.hardAccel(5);
  const simOn = overAccel.checkSimulation(keys);
  const yamlOn = buildYaml().yaml;
  const parsedOn = parseSeqYaml(yamlOn);

  // 3. Real module with unknown hard accel: asks confirm each time, blocks if cancelled
  confirmCalls.length = 0; confirmAnswer = false;
  const robUnknownDecline = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robUnknownConfirms1 = confirmCalls.length;
  confirmAnswer = true;
  const robUnknownAccept = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robUnknownConfirms2 = confirmCalls.length;

  // 4. Raw YAML upload gate
  confirmCalls.length = 0; confirmAnswer = false;
  const rawDecline = overAccel.confirmRawYaml("UPLOAD it", yamlOn);
  const rawConfirms = confirmCalls.length;

  // 5. Known hard accel spec: between soft (3000) and hard (5000) needs NO extra confirm;
  // above hard (3200) STILL requires confirm and fails sim
  RIG.servoHardAccel = Array(10).fill(5000);
  confirmCalls.length = 0; confirmAnswer = false;
  const robBetween = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robBetweenConfirms = confirmCalls.length;

  RIG.servoHardAccel = Array(10).fill(3200);
  const simAboveHard = overAccel.checkSimulation(keys);
  confirmCalls.length = 0; confirmAnswer = false;
  const robAboveHardDecline = overAccel.confirmForRobot("RUN it on the robot", keys);
  const robAboveHardConfirms = confirmCalls.length;
  delete RIG.servoHardAccel;

  // 6. Hard speed limit (servoMaxDps = 375): 80 deg in 250 ms -> ~502.7 deg/s > 375
  const tooFast = RIG.home.slice();
  tooFast[5] = base[5] + 80;
  const speedKeys = [
    { pose: base.slice(), t: 1000, hold: 0 },
    { pose: tooFast.slice(), t: 250, hold: 0 },
  ];
  const simHardSpeed = overAccel.checkSimulation(speedKeys);
  confirmCalls.length = 0; confirmAnswer = false;
  const robHardSpeedDecline = overAccel.confirmForRobot("RUN it on the robot", speedKeys);
  const robHardSpeedConfirms = confirmCalls.length;

  return {
    defAllowed, simOff, robOff, robOffConfirms,
    yamlOffHasKey: yamlOff.includes("allow_over_accel:"),
    chkSeq, chkVid, hardAccDefault, simOn,
    yamlOnHasKey: yamlOn.includes("\\nallow_over_accel: true\\n"),
    parsedAllow: parsedOn.allowOverAccel, parsedSkipped: parsedOn.skipped,
    robUnknownDecline, robUnknownConfirms1, robUnknownAccept, robUnknownConfirms2,
    rawDecline, rawConfirms,
    robBetween, robBetweenConfirms,
    simAboveHard, robAboveHardDecline, robAboveHardConfirms,
    simHardSpeed, robHardSpeedDecline, robHardSpeedConfirms,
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

    help_markers = {
        "apps/studio/help/en.html": "Allow faster speed-up than rig limit",
        "apps/studio/help/th.html": "อนุญาตความเร่งเกินค่าจำกัดริก",
        "apps/studio/help/zh.html": "允许超过骨架加速度限制",
        "apps/studio/help/ja.html": "リグの加速度上限を超える動きを許可",
        "main_python/web/help/parts/nong.html": "allow_over_accel",
        "main_python/web/help.html": "allow_over_accel",
    }
    for rel, needle in help_markers.items():
        text = (root / rel).read_text(encoding="utf-8")
        t.ok(needle in text, f"Help documents over-accel tick: {rel}")

    # 2. Execute real Studio over_accel.js + yaml_export.js + parseSeqYaml in Node VM
    proc = subprocess.run(
        ["node", "-e", JS_PROBE, str(root)],
        cwd=str(root), capture_output=True, text=True, encoding="utf-8", timeout=30,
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
    t.ok(r["hardAccDefault"] is None, "hard servo acceleration spec stays null (unknown), never invented")
    t.ok(r["simOn"]["ok"] is True and r["simOn"]["reason"] == "allowed_soft_over"
         and r["simOn"]["report"]["hardAccelUnknown"] is True,
         "ticked motion above soft accel limit is allowed in simulation and flags unknown hard accel", r["simOn"])
    t.ok(r["yamlOnHasKey"] is True and r["parsedAllow"] is True and r["parsedSkipped"] == 0,
         "allow_over_accel: true survives Studio YAML export -> parse round-trip", r)

    t.ok(r["robUnknownDecline"] is False and r["robUnknownConfirms1"] == 1,
         "real module asks user-present confirm when hard accel spec is unknown and blocks on cancel", r)
    t.ok(r["robUnknownAccept"] is True and r["robUnknownConfirms2"] == 2,
         "real module proceeds only after explicit user-present confirm", r)
    t.ok(r["rawDecline"] is False and r["rawConfirms"] == 1,
         "raw YAML upload to robot also enforces confirm gate", r)

    t.ok(r["robBetween"] is True and r["robBetweenConfirms"] == 0,
         "between soft limit and a known hard spec needs no extra confirm when ticked", r)
    t.ok(r["simAboveHard"]["ok"] is False and r["simAboveHard"]["reason"] == "hard_accel",
         "exceeding a known hard accel spec fails simulation gate", r["simAboveHard"])
    t.ok(r["robAboveHardDecline"] is False and r["robAboveHardConfirms"] == 1,
         "exceeding a known hard accel spec requires user-present confirm on real module", r)

    t.ok(r["simHardSpeed"]["ok"] is False and r["simHardSpeed"]["reason"] == "hard_speed",
         "exceeding servo hard speed spec fails simulation gate even when ticked", r["simHardSpeed"])
    t.ok(r["robHardSpeedDecline"] is False and r["robHardSpeedConfirms"] == 1,
         "exceeding servo hard speed spec requires user-present confirm on real module", r)
