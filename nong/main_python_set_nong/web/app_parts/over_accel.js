// --- per-motion over-acceleration policy (soft rig limit vs hard servo spec) ---
// User 2026-12-11: motions that follow a video may exceed the configured/assumed
// soft rig acceleration limit (RIG.servoAccel) when this per-motion tick is ON.
// Hard limits come from the servo's real spec: speed (RIG.servoMaxDps / servos.json)
// is known; angular acceleration is NOT published by hobby-servo datasheets and
// has not been bench-measured, so it stays explicitly unknown (null) unless set.
// Exceeding a hard limit — or exceeding the soft limit while hard acceleration
// is unknown — always requires explicit confirmation with the user present before
// sending or playing on a real robot.
class OverAccelPolicy {
  constructor() { this.enabled = false; }
  allowed() { return !!this.enabled; }
  set(on, opts = {}) {
    const next = !!on;
    const changed = next !== this.enabled;
    this.enabled = next;
    if (typeof motionSmooth !== "undefined" && changed) motionSmooth.forget();
    this.render();
    if (!opts.silent && changed && typeof saveDraft === "function") saveDraft();
  }
  // Soft limit: configured/assumed rig acceleration (deg/s^2).
  softAccel(j) { return (+(RIG.servoAccel && RIG.servoAccel[j]) || 3000); }
  // Hard speed limit: servo real speed spec (deg/s, from servos.json / RIG.servoMaxDps).
  hardSpeed(j) {
    if (typeof jointMaxDps === "function") return jointMaxDps(j);
    return (+(RIG.servoMaxDps && RIG.servoMaxDps[j]) || 400);
  }
  // Hard acceleration limit: real servo spec (deg/s^2), or null if unknown.
  // Never invent a spec value when none is measured or published.
  hardAccel(j) {
    const a = RIG.servoHardAccel && +RIG.servoHardAccel[j];
    return Number.isFinite(a) && a > 0 ? a : null;
  }
  // Limit used by MotionSmooth / VideoMotionSmoother for this motion.
  smoothAccel(j) {
    if (!this.allowed()) return this.softAccel(j);
    const hard = this.hardAccel(j);
    return hard != null ? hard : Infinity;
  }
  // Exact analytic peak |speed| (deg/s) and |accel| (deg/s^2) on one move.
  static movePeak(a, b, va, vb, T) {
    if (!(T > 0)) return { speed: 0, accel: 0 };
    if (va === 0 && vb === 0) {
      const d = Math.abs(b - a);
      return { speed: d * Math.PI / (2 * T), accel: d * Math.PI * Math.PI / (2 * T * T) };
    }
    const h = 2 * (a - b) + T * (va + vb);
    const k = 3 * (b - a) - T * (2 * va + vb);
    const l = T * va;
    let speed = Math.max(Math.abs(va), Math.abs(vb));
    if (Math.abs(h) > 1e-12) {
      const u = -k / (3 * h);
      if (u > 0 && u < 1) speed = Math.max(speed, Math.abs((3 * h * u * u + 2 * k * u + l) / T));
    }
    const accel = Math.max(Math.abs(2 * k), Math.abs(6 * h + 2 * k)) / (T * T);
    return { speed, accel };
  }
  analyze(K, V, allowOverride) {
    const list = K || (typeof playKeys === "function" ? playKeys() : []);
    const allowed = allowOverride == null ? this.allowed() : !!allowOverride;
    const vias = V !== undefined ? V : (typeof motionSmooth !== "undefined" ? motionSmooth.of(list) : null);
    let maxSpeedRatio = 0, maxSoftAccelRatio = 0, maxHardAccelRatio = null;
    const hardSpeedOver = [], softAccelOver = [], hardAccelOver = [];
    let hardAccelUnknown = false;
    for (let i = 1; i < list.length; i++) {
      const T = (+list[i].t || 0) / 1000;
      if (!(T > 0)) continue;
      const prev = list[i - 1].pose, cur = list[i].pose;
      for (let j = 0; j < cur.length; j++) {
        const va = vias && vias[i - 1] ? (+vias[i - 1][j] || 0) : 0;
        const vb = vias && vias[i] ? (+vias[i][j] || 0) : 0;
        const { speed, accel } = OverAccelPolicy.movePeak(prev[j], cur[j], va, vb, T);
        const hs = this.hardSpeed(j), sa = this.softAccel(j), ha = this.hardAccel(j);
        const sr = hs > 0 ? speed / hs : 0;
        const sar = sa > 0 ? accel / sa : 0;
        if (sr > maxSpeedRatio) maxSpeedRatio = sr;
        if (sar > maxSoftAccelRatio) maxSoftAccelRatio = sar;
        if (sr > 1 + 1e-6) hardSpeedOver.push({ move: i, joint: j, speed, limit: hs, ratio: sr });
        if (sar > 1 + 1e-6) {
          softAccelOver.push({ move: i, joint: j, accel, limit: sa, ratio: sar });
          if (ha == null) hardAccelUnknown = true;
        }
        if (ha != null) {
          const har = accel / ha;
          if (maxHardAccelRatio == null || har > maxHardAccelRatio) maxHardAccelRatio = har;
          if (har > 1 + 1e-6) hardAccelOver.push({ move: i, joint: j, accel, limit: ha, ratio: har });
        }
      }
    }
    return {
      allowed, maxSpeedRatio, maxSoftAccelRatio, maxHardAccelRatio,
      hardSpeedOver, softAccelOver, hardAccelOver, hardAccelUnknown,
    };
  }
  checkSimulation(K, V, allowOverride) {
    const report = this.analyze(K, V, allowOverride);
    if (report.hardSpeedOver.length) return { ok: false, reason: "hard_speed", report };
    if (report.hardAccelOver.length) return { ok: false, reason: "hard_accel", report };
    if (report.softAccelOver.length && !report.allowed) return { ok: false, reason: "soft_accel", report };
    return { ok: true, reason: report.softAccelOver.length ? "allowed_soft_over" : "within_limits", report };
  }
  confirmForRobot(action, K, V, allowOverride) {
    const r = this.analyze(K, V, allowOverride);
    const pct = x => Math.round(x * 100) + "%";
    const say = msg => {
      if (typeof $ === "function" && $("tlStat")) $("tlStat").textContent = msg;
      if (typeof notice === "function") notice(msg);
    };
    if (r.softAccelOver.length && !r.allowed) {
      say("Not sent: speed-up reaches " + pct(r.maxSoftAccelRatio) + " of the rig limit ("
        + r.softAccelOver.length + " move(s)). Tick \"Allow faster speed-up than rig limit\" if this motion should follow the video.");
      return false;
    }
    if (r.hardSpeedOver.length || r.hardAccelOver.length) {
      const parts = [];
      if (r.hardSpeedOver.length) parts.push("servo speed spec (" + pct(r.maxSpeedRatio) + ")");
      if (r.hardAccelOver.length) parts.push("servo speed-up spec (" + pct(r.maxHardAccelRatio) + ")");
      const ok = typeof confirm === "function" && confirm(
        "This motion exceeds the servo's hard limit: " + parts.join(" and ") + ".\n\n"
        + "Are you physically present with the robot and sure you want to " + action + "?\n"
        + "OK — I am present, continue\nCancel — keep the robot still");
      if (!ok) say("Cancelled: servo hard limit exceeded (" + parts.join(", ") + ").");
      return !!ok;
    }
    if (r.softAccelOver.length && r.allowed && r.hardAccelUnknown) {
      const ok = typeof confirm === "function" && confirm(
        "This motion is ticked to exceed the rig's soft speed-up limit ("
        + pct(r.maxSoftAccelRatio) + " across " + r.softAccelOver.length + " move(s)).\n"
        + "The servo's real speed-up limit is unknown (not in the servo spec or bench-measured).\n\n"
        + "Are you physically present with the robot and sure you want to " + action + "?\n"
        + "OK — I am present, continue\nCancel — keep the robot still");
      if (!ok) say("Cancelled: motion exceeds soft speed-up limit and real servo speed-up spec is unknown.");
      return !!ok;
    }
    return true;
  }
  confirmRawYaml(action, text) {
    if (typeof parseSeqYaml !== "function") return true;
    const p = parseSeqYaml(text);
    if (!p.keys || p.keys.length < 2) return true;
    const prev = this.enabled;
    this.enabled = !!p.allowOverAccel;
    try {
      const V = typeof motionSmooth !== "undefined" ? motionSmooth.of(p.keys) : null;
      return this.confirmForRobot(action, p.keys, V, !!p.allowOverAccel);
    } finally {
      this.enabled = prev;
    }
  }
  render() {
    if (typeof $ !== "function") return;
    if ($("allowOverAccel")) $("allowOverAccel").checked = this.enabled;
    if ($("vidAllowOverAccel")) $("vidAllowOverAccel").checked = this.enabled;
    const st = $("overAccelStat");
    if (!st) return;
    const K = typeof playKeys === "function" ? playKeys() : [];
    if (K.length < 2) {
      st.textContent = this.enabled
        ? "Faster speed-up allowed for this motion (above the rig's soft limit). Real servo speed-up spec is unknown; playing on a real robot will ask to confirm."
        : "Using the rig's soft speed-up limit. Real servo speed-up spec is unknown.";
      return;
    }
    const r = this.analyze(K);
    const pct = Math.round(r.maxSoftAccelRatio * 100);
    if (r.hardSpeedOver.length) {
      st.textContent = `Peak speed reaches ${Math.round(r.maxSpeedRatio * 100)}% of the servo speed spec — real robot play requires confirmation.`;
    } else if (r.softAccelOver.length) {
      st.textContent = this.enabled
        ? `Peak speed-up ${pct}% of rig soft limit (${r.softAccelOver.length} move(s)) — allowed for preview/export. `
          + (r.hardAccelUnknown ? "Real servo speed-up spec is unknown; playing on a real robot asks to confirm." : "Within known servo hard limit.")
        : `Peak speed-up ${pct}% of rig soft limit (${r.softAccelOver.length} move(s)) — tick to allow following the video.`;
    } else {
      st.textContent = this.enabled
        ? `Allowed for this motion (peak speed-up ${pct}% of rig soft limit).`
        : "";
    }
  }
}
const overAccel = new OverAccelPolicy();
