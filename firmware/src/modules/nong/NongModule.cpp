#include "modules/nong/NongModule.h"
#include "modules/nong/JointRules.h"
#include "modules/nong/NongMath.h"
#include "modules/nong/ServoPresets.h"
#include "core/SDStore.h"
#include "core/Util.h"
#include "core/HwConfig.h"
#include "core/Perf.h"
#include <Preferences.h>

static const char* JOINT_NAMES[NongModule::N] = NONG_JOINT_NAMES;

void NongModule::applySettings(JsonVariant s) {
    if (s.isNull()) return;
    JsonArray a;
    a = s["servo_pins"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) pins_[i++] = v.as<int>(); }
    a = s["joint_min"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) minDeg_[i++] = v.as<float>(); }
    a = s["joint_max"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) maxDeg_[i++] = v.as<float>(); }
    a = s["trim"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) trim_[i++] = v.as<float>(); }
    a = s["invert"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) invert_[i++] = v.as<int>() != 0; }
    a = s["neutral"].as<JsonArray>();
    if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) neutral_[i++] = v.as<float>(); }
    // per-joint arrays (a scalar in the YAML applies to every joint)
    auto arrOrScalarI = [&](const char* key, int* dst) {
        JsonArray a = s[key].as<JsonArray>();
        if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) dst[i++] = v.as<int>(); }
        else if (!s[key].isNull()) { int v = s[key].as<int>(); for (int i = 0; i < N; i++) dst[i] = v; }
    };
    auto arrOrScalarF = [&](const char* key, float* dst) {
        JsonArray a = s[key].as<JsonArray>();
        if (!a.isNull()) { int i = 0; for (JsonVariant v : a) if (i < N) dst[i++] = v.as<float>(); }
        else if (!s[key].isNull()) { float v = s[key].as<float>(); for (int i = 0; i < N; i++) dst[i] = v; }
    };
    arrOrScalarI("gear_pinion", gearPinion_);
    arrOrScalarI("gear_gear", gearGear_);
    arrOrScalarI("pulse_min", pulseMin_);
    arrOrScalarI("pulse_max", pulseMax_);
    arrOrScalarF("max_dps", maxDps_);
    arrOrScalarF("servo_range", servoRange_);   // 180 normal servo, 270 wide
    arrOrScalarI("frame_hz", frameHz_);         // 50 normal, 330 for PDI-1181MG

    speedDps_ = s["speed_dps"] | speedDps_;
    safeDps_  = s["safe_dps"] | safeDps_;
    musicDps_ = s["music_dps"] | musicDps_;
    link_     = (s["link"] | (link_ ? 1 : 0)) != 0;
    peer_     = s["peer"] | peer_;
    if (peer_ < 0 || peer_ > 247) peer_ = 0;
    for (int i = 0; i < N; i++) {
        if (gearPinion_[i] < 1) gearPinion_[i] = 1;
        if (gearGear_[i] < 1) gearGear_[i] = 1;
        if (pulseMin_[i] < 100) pulseMin_[i] = 100;
        if (pulseMax_[i] <= pulseMin_[i] + 100) pulseMax_[i] = pulseMin_[i] + 100;
        if (maxDps_[i] < 30) maxDps_[i] = 30;
        servoRange_[i] = constrain(servoRange_[i], (float)NONG_RANGE_MIN_DEG,
                                                  (float)NONG_RANGE_MAX_DEG);
        frameHz_[i] = constrain(frameHz_[i], NONG_FRAME_HZ_MIN, NONG_FRAME_HZ_MAX);
    }
    if (speedDps_ < 5) speedDps_ = 5;
    if (speedDps_ > slowestMaxDps()) speedDps_ = slowestMaxDps();
    if (!(safeDps_ >= 5)) safeDps_ = 5;               // NaN too
    if (safeDps_ > slowestMaxDps()) safeDps_ = slowestMaxDps();
    if (!(musicDps_ >= 0)) musicDps_ = 0;             // NaN too; 0 = no music cap
    if (musicDps_ > 0 && musicDps_ < 5) musicDps_ = 5;
    if (musicDps_ > slowestMaxDps()) musicDps_ = slowestMaxDps();
    reclamp();
}

// the slowest joint caps the show speed
float NongModule::slowestMaxDps() const {
    float m = maxDps_[0];
    for (int i = 1; i < N; i++) m = min(m, maxDps_[i]);
    return m;
}

void NongModule::reclamp() {
    for (int i = 0; i < N; i++) {
        minDeg_[i] = constrain(minDeg_[i], 0.0f, 180.0f);
        maxDeg_[i] = constrain(maxDeg_[i], minDeg_[i], 180.0f);
        neutral_[i] = clampJoint(i, neutral_[i]);
    }
}

// Persist calibration so it survives a power cycle. Written to the chip's own
// NVS ALWAYS, and additionally to /data/nong_cal.yaml when a card is fitted —
// so a board with no SD card keeps its gear, limits, pulses, travel, rate and
// zero, instead of coming back on the compile-time defaults every time it is
// unplugged.
// Mark the calibration dirty; loop() writes it once the commands stop coming.
// Nong Studio's "update" pushes LIMIT+GEAR+PULSE+RANGE+RATE for all 10 joints
// in one burst — rewriting the whole YAML 50 times made it crawl and wore the
// card for nothing.
void NongModule::saveCalSoon() {
    calDirty_ = true;
    calDirtyAt_ = millis();
}

// ---- the copy that does not need a card -------------------------------
void NongModule::saveCalNvs() {
    CalBlob b{};
    b.magic = CAL_MAGIC;
    b.version = CAL_VERSION;
    b.joints = N;
    for (int i = 0; i < N; i++) {
        b.minDeg[i] = minDeg_[i];   b.maxDeg[i] = maxDeg_[i];
        b.trim[i] = trim_[i];       b.neutral[i] = neutral_[i];
        b.gearPinion[i] = gearPinion_[i]; b.gearGear[i] = gearGear_[i];
        b.pulseMin[i] = pulseMin_[i];     b.pulseMax[i] = pulseMax_[i];
        b.maxDps[i] = maxDps_[i];   b.servoRange[i] = servoRange_[i];
        b.frameHz[i] = frameHz_[i]; b.invert[i] = invert_[i] ? 1 : 0;
    }
    Preferences p;
    if (!p.begin("nongcal", false)) return;
    p.putBytes("cal", &b, sizeof(b));
    p.end();
}

bool NongModule::loadCalNvs() {
    Preferences p;
    if (!p.begin("nongcal", true)) return false;
    CalBlob b{};
    size_t n = p.getBytes("cal", &b, sizeof(b));
    p.end();
    // A blob from a different firmware (more joints, changed layout) is
    // ignored rather than half-applied — better the defaults than a mix.
    if (n != sizeof(b) || b.magic != CAL_MAGIC || b.version != CAL_VERSION) return false;
    int j = b.joints < N ? b.joints : N;
    for (int i = 0; i < j; i++) {
        minDeg_[i] = b.minDeg[i];   maxDeg_[i] = b.maxDeg[i];
        trim_[i] = b.trim[i];       neutral_[i] = b.neutral[i];
        gearPinion_[i] = b.gearPinion[i]; gearGear_[i] = b.gearGear[i];
        pulseMin_[i] = b.pulseMin[i];     pulseMax_[i] = b.pulseMax[i];
        maxDps_[i] = b.maxDps[i];   servoRange_[i] = b.servoRange[i];
        frameHz_[i] = b.frameHz[i]; invert_[i] = b.invert[i] != 0;
    }
    // the same sanity clamps applySettings uses — a corrupt blob must not be
    // able to drive the servos somewhere that damages the mechanism
    for (int i = 0; i < N; i++) {
        if (gearPinion_[i] < 1) gearPinion_[i] = 1;
        if (gearGear_[i] < 1) gearGear_[i] = 1;
        if (pulseMin_[i] < 100) pulseMin_[i] = 100;
        if (pulseMax_[i] <= pulseMin_[i] + 100) pulseMax_[i] = pulseMin_[i] + 100;
        if (maxDps_[i] < 30) maxDps_[i] = 30;
        servoRange_[i] = constrain(servoRange_[i], (float)NONG_RANGE_MIN_DEG,
                                                   (float)NONG_RANGE_MAX_DEG);
        frameHz_[i] = constrain(frameHz_[i], NONG_FRAME_HZ_MIN, NONG_FRAME_HZ_MAX);
    }
    reclamp();
    return true;
}

void NongModule::clearCal() {
    Preferences p;
    if (p.begin("nongcal", false)) { p.clear(); p.end(); }
    if (sd_ && sd_->available()) sd_->remove("/data/nong_cal.yaml");
}

void NongModule::saveCal() {
    saveCalNvs();               // always — this is the one that needs no card
    if (!sd_ || !sd_->available()) return;
    String y = "# nong calibration — written by LIMIT/GEAR/SETZERO (Nong Studio).\n";
    // Every field the table knows, in the order it lists them. This was eleven
    // hand-written blocks, and one of the other serialisers was already
    // missing frame_hz. A field added to the table now appears here without
    // anyone having to remember to come back.
    for (int f = 0; f < fieldCount_; f++) {
        y += String(fields_[f].key) + ": [";
        for (int i = 0; i < N; i++) { if (i) y += ","; y += fieldText(f, i); }
        y += "]\n";
    }
    sd_->saveText("/data/nong_cal.yaml", y);
}

void NongModule::loadCal() {
    if (!sd_ || !sd_->available()) return;
    JsonDocument doc;
    if (sd_->loadYaml("/data/nong_cal.yaml", doc))
        applySettings(doc.as<JsonVariant>()); // reuses the array/gear parsing
}

// The one list of per-joint fields, pointed at this instance's arrays. Built
// once at boot rather than written out as a literal, because the arrays belong
// to the object - see the JointField comment in NongModule.h for why the
// binary blob is left alone.
void NongModule::buildFields() {
    int n = 0;
    fields_[n++] = { "joint_min",   minDeg_,     nullptr, 0 };
    fields_[n++] = { "joint_max",   maxDeg_,     nullptr, 0 };
    fields_[n++] = { "trim",        trim_,       nullptr, 1 };
    fields_[n++] = { "neutral",     neutral_,    nullptr, 0 };
    fields_[n++] = { "gear_pinion", nullptr,     gearPinion_, 0 };
    fields_[n++] = { "gear_gear",   nullptr,     gearGear_,   0 };
    fields_[n++] = { "pulse_min",   nullptr,     pulseMin_,   0 };
    fields_[n++] = { "pulse_max",   nullptr,     pulseMax_,   0 };
    fields_[n++] = { "max_dps",     maxDps_,     nullptr, 0 };
    fields_[n++] = { "servo_range", servoRange_, nullptr, 0 };
    fields_[n++] = { "frame_hz",    nullptr,     frameHz_,    0 };
    fieldCount_ = n;
}

// One field of one joint, written the way every API writes it. Having this in
// one place is the point: the three serialisers used to each choose their own
// number of decimals, so the same trim read 1.5 in one and 2 in another.
String NongModule::fieldText(int f, int joint) const {
    const JointField& d = fields_[f];
    if (d.i) return String(d.i[joint]);
    // (int) on the decimals: Arduino's String has overloads for several
    // integer widths, and a uint8_t matches more than one of them.
    return String(d.f[joint], (int)d.decimals);
}

void NongModule::begin() {
    buildFields();
    // Saved calibration (LIMIT/GEAR/... from Nong Studio) overrides module.yaml.
    // SD first, then NVS: the chip copy is written by every calibration command
    // whether or not a card is fitted, so it is never older than the file — and
    // on a board with no card it is the only copy there is.
    loadCal();
    loadCalNvs();

    // ESP32Servo shares the LEDC timers; claim all four so 10 servos fit
    ESP32PWM::allocateTimer(0);
    ESP32PWM::allocateTimer(1);
    ESP32PWM::allocateTimer(2);
    ESP32PWM::allocateTimer(3);

    for (int i = 0; i < N; i++) {
        cur_[i] = from_[i] = target_[i] = neutral_[i];
        if (pins_[i] < 0) continue;
        servos_[i].setPeriodHertz(frameHz_[i]);   // 50 normal, 330 for PDI-1181MG
        servos_[i].attach(pins_[i], pulseMin_[i], pulseMax_[i]);
    }
    attached_ = true;
    writeServos();
    audio_.begin(sd_);
}

String JointSel::label() const {
    return one < 0 ? String("all") : String(JOINT_NAMES[one]);
}

JointSel NongModule::selectJoints(const String& word) const {
    JointSel s;
    String w = word;
    w.toUpperCase();
    if (w == "ALL") { s.one = -1; s.ok = true; return s; }
    s.one = jointIndex(word);
    s.ok = s.one >= 0;
    return s;
}

int NongModule::jointIndex(const String& token) const {
    for (int i = 0; i < N; i++)
        if (token.equalsIgnoreCase(JOINT_NAMES[i])) return i;
    int v = token.toInt();
    if (v >= 1 && v <= N && token[0] >= '0' && token[0] <= '9') return v - 1;
    return -1;
}

float NongModule::clampJoint(int i, float deg) const {
    return constrain(deg, minDeg_[i], maxDeg_[i]);
}


// A show ending (or the next file starting) ends its PACE MUSIC, here and on
// the partner board, so the fast pace can never outlive the music it was for.
void NongModule::showRunning(bool on) {
    if (on || !musicPace_) return;
    musicPace_ = false;
    paceDps_ = -1.0f;
    forward("PACE NORMAL");
}

// A file may name its own music cap (PACE MUSIC 120, set per sequence in
// Studio); without one the saved music_dps holds. Same bounds as music_dps.
float NongModule::paceCap() const {
    float c = paceDps_ >= 0 ? paceDps_ : musicDps_;
    if (c > 0 && c < 5) c = 5;
    return c > slowestMaxDps() ? slowestMaxDps() : c;
}

uint32_t NongModule::durationFor(const float tgt[N]) const {
    return nongmath::durationFor(cur_, tgt, N, speedDps_, NONG_MIN_MOVE_MS);
}

// physical floor: no servo can move faster than ITS OWN max_dps, so the move
// must be at least as long as the slowest joint needs for its own travel
uint32_t NongModule::minDuration(const float tgt[N]) const {
    // PACE MUSIC holds only until the show that asked for it ends (showRunning)
    return nongmath::moveFloor(cur_, tgt, maxDps_, N, NONG_MIN_MOVE_MS,
                               musicPace_ ? paceCap() : safeDps_);
}

void NongModule::startMove(const float tgt[N], uint32_t ms) {
    // how fast each joint is going now (at the last frame written, where cur_
    // is): a pose that interrupts a move carries on instead of stopping dead
    float speed[N] = {};
    const long ran = (long)(lastTick_ - moveStart_);
    if (moving_ && ran > 0 && (uint32_t)ran < moveDur_)
        for (int i = 0; i < N; i++)
            speed[i] = nongmath::curveSpeed(from_[i], target_[i], v0_[i], v1_[i],
                                            moveDur_ / 1000.0f, (float)ran / moveDur_);
    forgetPass();
    float clamped[N];
    for (int i = 0; i < N; i++) clamped[i] = clampJoint(i, tgt[i]);
    uint32_t minMs = minDuration(clamped);
    for (int i = 0; i < N; i++) {
        from_[i] = cur_[i];
        target_[i] = clamped[i];
    }
    moveStart_ = millis();
    moveDur_ = askedDur_ = max(ms, minMs);
    const float cap = musicPace_ ? paceCap() : safeDps_;
    for (int i = 0; i < N; i++)
        v0_[i] = nongmath::carrySpeed(from_[i], target_[i], speed[i], moveDur_ / 1000.0f,
                                      cap > 0.0f && cap < maxDps_[i] ? cap : maxDps_[i]);
    moving_ = true;
}

void NongModule::forgetPass() {
    passPending_ = queued_ = false;
    for (int i = 0; i < N; i++) v0_[i] = v1_[i] = 0.0f;
}

// A pose that came after PASS (A54-1): played as the planned curve only when
// it really continues the move in front of it - it starts where and when that
// one ends, at the speeds that one ends with - takes exactly the time asked
// (no floor lengthened it) and keeps every joint under its speed limits.
// Anything else returns false and the caller plays the plain cosine from
// rest, exactly the move an old board makes.
bool NongModule::passMove(const float tgt[N], uint32_t ms) {
    passPending_ = false;
    const uint32_t now = millis(), endAt = moveStart_ + moveDur_;
    const long left = (long)(endAt - now);              // > 0: still moving
    if (moving_ ? (queued_ || left > NONG_PASS_LEAD_MS) : -left > NONG_PASS_GRACE_MS)
        return false;
    float clamped[N];
    for (int i = 0; i < N; i++) clamped[i] = clampJoint(i, tgt[i]);
    // v1_: the speeds the move in front ends with (0 for a cosine one)
    if (!nongmath::passStarts(v1_, passFrom_, N, NONG_PASS_TOL_DPS)) return false;
    // measured from where THIS move starts: the end of the one in front
    const float cap = musicPace_ ? paceCap() : safeDps_;
    if (ms < nongmath::moveFloor(target_, clamped, maxDps_, N, NONG_MIN_MOVE_MS, cap)) return false;
    if (!nongmath::passFits(target_, clamped, passFrom_, passTo_, N, ms / 1000.0f, maxDps_, cap))
        return false;
    for (int i = 0; i < N; i++) {
        qTarget_[i] = clamped[i]; qV0_[i] = passFrom_[i]; qV1_[i] = passTo_[i];
    }
    qDur_ = ms;
    queued_ = true;
    askedDur_ = ms;
    // up to GRACE late: it continues from the end time, as if it came on time
    if (!moving_) beginQueued(endAt);
    return true;
}

// the waiting pose starts exactly where and when the move in front ended
void NongModule::beginQueued(uint32_t at) {
    for (int i = 0; i < N; i++) {
        from_[i] = target_[i];
        target_[i] = qTarget_[i];
        v0_[i] = qV0_[i]; v1_[i] = qV1_[i];
    }
    moveStart_ = at;
    moveDur_ = qDur_;
    queued_ = false;
    moving_ = true;
}

void NongModule::writeServos() {
    if (!attached_) return;
    // angles (cur_, limits, POSE/JOINT) are JOINT degrees. Each joint has its
    // OWN reduction gear, its OWN servo pulse range and its OWN servo travel,
    // so a 180 deg MG90S elbow and a 270 deg servo in the shoulder are driven
    // correctly side by side.
    // Both spaces are measured from their CENTRE: joint neutral 90 sits at the
    // middle of the servo's travel (90 for a 180 servo, 135 for a 270), so
    // swapping a 180 servo for a 270 does not move the arm or change a single
    // pose — the servo just turns further per joint degree it is asked for.
    for (int i = 0; i < N; i++) {
        if (pins_[i] < 0) continue;
        // the whole joint -> servo -> microseconds chain lives in NongMath so
        // it can be executed and asserted on a PC (pio test -e native)
        servos_[i].writeMicroseconds(
            nongmath::jointToUs(cur_[i], servoRange_[i], gearPinion_[i],
                                gearGear_[i], trim_[i], pulseMin_[i],
                                pulseMax_[i], invert_[i]));
    }
}

// leader in a multi-ESP humanoid: repeat the command to the partner board.
// peer > 0 addresses exactly that module (other robots on the bus stay
// untouched); peer 0 broadcasts to everyone.
void NongModule::forward(const String& cmdline) {
    if (!link_ || !busSend) return;
    busSend((peer_ > 0 ? "#" + String(peer_) : String("#*")) + " " + cmdline);
}

bool NongModule::busy() {
    return moving_;
}

void NongModule::loop() {
    if (moving_) {
        uint32_t now = millis();
        if (now - lastTick_ >= 20) { // 50 Hz servo update
            // the first frame of a move follows an idle gap, not a late frame
            if (now - moveStart_ >= 20) perf::frame(now - lastTick_);
            lastTick_ = now;
            float t = (float)(now - moveStart_) / (float)moveDur_;
            // a PASS pose waiting behind this move starts on its end time
            if (t >= 1.0f && queued_) {
                beginQueued(moveStart_ + moveDur_);
                t = (float)(now - moveStart_) / (float)moveDur_;
            }
            if (t >= 1.0f) { t = 1.0f; moving_ = false; }
            // The SHAPE OF EVERY MOVE, from the one place that defines it.
            // This was the same cosine written out again - and without the
            // clamp nongmath::ease does at both ends, so a t below zero
            // (a move whose start time is in the future, which a show clock
            // can produce) would have driven the joint backwards past where
            // it started.
            // the cosine, or the PASS curve through its start/end speeds
            const float Tsec = moveDur_ / 1000.0f;
            for (int i = 0; i < N; i++)
                cur_[i] = nongmath::curve(from_[i], target_[i], v0_[i], v1_[i], Tsec, t);
            writeServos();
        }
    }
    // one SD write once the settings stop changing, instead of one per command
    if (calDirty_ && millis() - calDirtyAt_ > 800) {
        calDirty_ = false;
        saveCal();
    }
    audio_.loop();
}

bool NongModule::handleCommand(String argv[], int argc, String& reply) {
    String& cmd = argv[0]; // already uppercased by the router

    if (cmd == "POSE" || cmd == "POSE?") {
        if (cmd == "POSE?" || argc == 1) {
            reply = "";
            for (int i = 0; i < N; i++) {
                if (i) reply += ' ';
                reply += String(cur_[i], 1);
            }
            return true;
        }
        // Value tokens, then an optional trailing "T <ms>". Count them so that
        // an OLD 8-joint pose (from a sequence written before WAIST/SHRUG) still
        // works: the joints it omits keep their target, exactly like '-'.
        int nvals = argc - 1;
        long ms = -1;
        if (argc >= 3) {
            String u = argv[argc - 2]; u.toUpperCase();
            if (u == "T") { ms = argv[argc - 1].toInt(); nvals = argc - 3; }
        }
        if (nvals < 1) { reply = "ERR usage: POSE <a1..a10> [T <ms>] ('-' keeps a joint)"; return true; }
        if (nvals > N) nvals = N;
        float tgt[N];
        for (int i = 0; i < N; i++) tgt[i] = target_[i];
        for (int i = 0; i < nvals; i++) {
            const String& tok = argv[1 + i];
            tgt[i] = (tok == "-" || tok == "~") ? target_[i] : clampJoint(i, tok.toFloat());
        }
        uint32_t dur = ms > 0 ? (uint32_t)ms : durationFor(tgt);
        // after PASS: the curve through the keyframe when it may (passMove)
        if (!(passPending_ && passMove(tgt, dur))) startMove(tgt, dur);
        // forward the RESOLVED full pose so every linked board uses the same
        // values and duration (and gets all N joints even from a short command)
        String fwd = "POSE";
        for (int i = 0; i < N; i++) fwd += " " + String(tgt[i], 1);
        forward(fwd + " T " + String(askedDur_));
        reply = "OK pose T=" + String(askedDur_) + "ms";
        return true;
    }
    if (cmd == "JOINT") {
        if (argc < 3) { reply = "ERR usage: JOINT <1-10|name> <deg> [T <ms>]"; return true; }
        int j = jointIndex(argv[1]);
        if (j < 0) { reply = "ERR joint 1-10 or name (L_SH_P L_SH_R L_EL_P L_EL_R R_SH_P R_SH_R R_EL_P R_EL_R WAIST SHRUG)"; return true; }
        float tgt[N];
        for (int i = 0; i < N; i++) tgt[i] = target_[i];
        tgt[j] = clampJoint(j, argv[2].toFloat());
        long ms = -1;
        if (argc >= 5) {
            String u = argv[3];
            u.toUpperCase();
            if (u == "T") ms = argv[4].toInt();
        }
        startMove(tgt, ms > 0 ? (uint32_t)ms : durationFor(tgt));
        forward("JOINT " + String(j + 1) + " " + String(tgt[j], 1) + " T " + String(askedDur_));
        reply = "OK " + String(JOINT_NAMES[j]) + "=" + String(tgt[j], 1) + " T=" + String(askedDur_) + "ms";
        return true;
    }
    if (cmd == "HOME" || cmd == "ZERO") {  // ZERO = move to the zero position
        long ms = -1;
        if (argc >= 3) {
            String u = argv[1];
            u.toUpperCase();
            if (u == "T") ms = argv[2].toInt();
        }
        startMove(neutral_, ms > 0 ? (uint32_t)ms : durationFor(neutral_));
        forward("HOME T " + String(askedDur_));
        reply = "OK home T=" + String(askedDur_) + "ms";
        return true;
    }
    // NEUTRAL [<1-10|name|ALL> <deg>] | <a1..a10> — the pose the arm goes to on
    // boot and on HOME. Asked for 2026-09-10: *when start make can change
    // position of servo when start not only 90 can select own deg per joint*.
    // It does NOT move the arm: changing where home IS should not send the robot
    // there while somebody is holding it.
    if (cmd == "NEUTRAL" || cmd == "NEUTRAL?") {
        if (cmd == "NEUTRAL?" || argc == 1) {
            reply = "NEUTRAL";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" + String(neutral_[i], 0);
            return true;
        }
        if (argc >= 1 + N) {                       // the whole pose in one line
            for (int i = 0; i < N; i++) {
                const String& tok = argv[1 + i];
                if (tok == "-" || tok == "~") continue;   // keep this one
                neutral_[i] = clampJoint(i, tok.toFloat());
            }
            reclamp();
            saveCalSoon();
            forward("NEUTRAL " + Util::joinFrom(argv, argc, 1));
            reply = "OK neutral set for all 10 joints (press Home to go there)";
            return true;
        }
        if (argc == 2 && argv[1].equalsIgnoreCase("HERE")) {
            // Where the arm IS becomes home: jog it on the module page, press one
            // button. The partner gets the numbers, not HERE - its own pose may lag.
            String line;
            for (int i = 0; i < N; i++) {
                neutral_[i] = clampJoint(i, cur_[i]);
                line += " " + String(neutral_[i], 0);
            }
            reclamp();
            saveCalSoon();
            forward("NEUTRAL" + line);
            reply = "OK neutral =" + line + " (the arm starts here from now on)";
            return true;
        }
        if (argc < 3) { reply = "ERR usage: NEUTRAL <1-10|name|ALL> <deg> | HERE"; return true; }
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const float d = argv[2].toFloat();
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) neutral_[i] = clampJoint(i, d);
        reclamp();
        saveCalSoon();
        forward("NEUTRAL " + argv[1] + " " + argv[2]);
        reply = "OK neutral " + sel.label() + " = " +
                String(neutral_[sel.isAll() ? 0 : sel.one], 0) +
                " deg (press Home to go there)";
        return true;
    }
    // OFFSET [<1-10|name|ALL> <deg>] — correct ONE joint that was assembled a
    // few degrees out. Asked for 2026-09-10: *make can set offset to servo
    // because sometime i set it not exact 0 or 90*. A servo horn only refits in
    // whole teeth (~14 deg of shaft), so "straight" is rarely where the servo
    // thinks it is, and SETZERO — the only writer until now — rewrites all ten
    // joints at once from the current pose.
    //
    // The argument is in JOINT degrees, because that is what a person can see
    // and measure on the arm; trim_ is in SERVO degrees, so it is scaled by this
    // joint's own reduction, exactly as SETZERO does. The arm DOES move: seeing
    // the correction is the point.
    //
    // No invert special case, and that is not an oversight: trim is added before
    // invert (NongMath::jointToServoDeg), so it travels through the mirror the
    // same way the joint term does. +1 deg of offset moves the arm the same way
    // +1 deg of joint angle would, on an inverted joint as much as a plain one.
    // Moving trim after the invert would silently reverse every plus button.
    if (cmd == "OFFSET" || cmd == "OFFSET?") {
        if (cmd == "OFFSET?" || argc == 1) {
            reply = "OFFSET";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" +
                         String(trim_[i] / servoPerJoint(i), 1);
            return true;
        }
        if (argc < 3) { reply = "ERR usage: OFFSET <1-10|name|ALL> <deg>"; return true; }
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const float d = argv[2].toFloat();
        if (!jointrule::offset(d, reply)) return true;
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) trim_[i] = d * servoPerJoint(i);
        writeServos();     // the arm nudges now, which is how you aim it
        saveCalSoon();
        forward("OFFSET " + argv[1] + " " + argv[2]);
        reply = "OK offset " + sel.label() + " = " + String(d, 1) +
                " deg on the arm";
        return true;
    }
    if (cmd == "SETZERO") {
        // Calibrate: "wherever the arms are now, call this the home pose." No
        // position feedback on MG90S, so jog the servos straight first (sliders
        // / ATTACH), then press Set zero. trim absorbs the offset so the arm
        // does NOT move.
        //
        // Trimmed against neutral_[i], not against a literal 90, and neutral_
        // is NOT overwritten. It used to do both, so calibrating threw away the
        // per-joint start angles NEUTRAL exists to set — and silently: the arm
        // does not move, so the loss only showed on the next boot.
        for (int i = 0; i < N; i++) {
            // each joint has its own reduction, so use ITS ratio
            const float sPerJoint = servoPerJoint(i);
            trim_[i] += (cur_[i] - neutral_[i]) * sPerJoint; // pre-invert offset
            cur_[i] = from_[i] = target_[i] = neutral_[i];
        }
        moving_ = false;
        forgetPass();
        writeServos();  // holds the same physical position (trim compensates)
        saveCal();
        forward("SETZERO");
        reply = "OK zero set (this pose is now home — your neutral angles are "
                "unchanged)";
        return true;
    }
    if (cmd == "RELAX") {
        for (int i = 0; i < N; i++) {
            if (pins_[i] < 0) continue;
            if (servos_[i].attached()) servos_[i].detach();
            // Detaching frees the pin back to plain GPIO — it does NOT
            // guarantee the line ends up idle. On a pin with an internal
            // pull-up the line then sits HIGH, and a servo staring at a
            // permanently high signal holds its position instead of going
            // limp. That is exactly what SHRUG did while the other nine
            // relaxed: it is on GPIO 15, a strapping pin (MTDO) that the
            // ESP32 pulls up at reset.
            //
            // So say what we mean: no pulses. Driving the line low is the
            // real "relaxed" state and it is correct on every pin, not just
            // the ones that happened to float low by luck.
            pinMode(pins_[i], OUTPUT);
            digitalWrite(pins_[i], LOW);
        }
        attached_ = false;
        moving_ = false;
        forgetPass();
        forward("RELAX");
        reply = "OK relaxed (servos limp)";
        return true;
    }
    if (cmd == "ATTACH") {
        for (int i = 0; i < N; i++) {
            if (pins_[i] < 0) continue;
            if (!servos_[i].attached()) {
                servos_[i].setPeriodHertz(frameHz_[i]);
                servos_[i].attach(pins_[i], pulseMin_[i], pulseMax_[i]);
            }
        }
        attached_ = true;
        writeServos(); // hold the current pose
        forward("ATTACH");
        reply = "OK attached";
        return true;
    }
    // JCFG <j> <pinion> <gear> <pmin> <pmax> <dps> <range> <hz> <min> <max>
    // One joint's entire setup in ONE line. Nong Studio's "send rig" used to
    // push GEAR+PULSE+RANGE+RATE+LIMIT separately — 5 commands x 10 joints =
    // 50 round trips, about 1.6 s. This makes it 10, and re-attaches the servo
    // once instead of up to twice per joint.
    // The individual commands still work; this is a faster way to say the same
    // thing, and it validates exactly as they do.
    if (cmd == "JCFG") {
        if (argc < 11) {
            reply = "ERR usage: JCFG <1-10|name> <pinion> <gear> <pmin> <pmax> "
                    "<dps> <range> <hz> <min> <max> [neutral]";
            return true;
        }
        int j = jointIndex(argv[1]);
        if (j < 0) { reply = "ERR joint 1-10 or name"; return true; }
        const int pinion = argv[2].toInt(), gear = argv[3].toInt();
        const int pmin = argv[4].toInt(), pmax = argv[5].toInt();
        const float dps = argv[6].toFloat(), rng = argv[7].toFloat();
        const int hz = argv[8].toInt();
        const float lo = argv[9].toFloat(), hi = argv[10].toFloat();
        // The SAME rules the single-field commands enforce, because they are
        // the same rules - see JointRules.h. A batch must never be a way to
        // smuggle in a value GEAR or PULSE would have refused, and the only
        // way to be sure of that is for both to ask the same function.
        if (!jointrule::gear(pinion, gear, reply)) return true;
        if (!jointrule::pulse(pmin, pmax, reply)) return true;
        if (!jointrule::dps(dps, reply)) return true;
        if (!jointrule::travel(rng, reply)) return true;
        if (!jointrule::hz(hz, reply)) return true;
        if (!jointrule::limits(lo, hi, reply)) return true;

        const bool reattachNeeded = (pulseMin_[j] != pmin) || (pulseMax_[j] != pmax) ||
                                    (frameHz_[j] != hz);
        gearPinion_[j] = pinion; gearGear_[j] = gear;
        pulseMin_[j] = pmin;     pulseMax_[j] = pmax;
        maxDps_[j] = dps;        servoRange_[j] = rng;
        frameHz_[j] = hz;
        minDeg_[j] = lo;         maxDeg_[j] = hi;
        // Neutral is APPENDED, never inserted: an older Studio's 11-token line
        // still applies, an older board ignores a 12th token, and QC's
        // positional read of the first nine values stays true.
        if (argc >= 12) neutral_[j] = clampJoint(j, argv[11].toFloat());
        reclamp();
        if (reattachNeeded) reattach(j);   // only this joint, never all ten
        else writeServos();                // the new gear/travel applies at once
        saveCalSoon();
        forward("JCFG " + Util::joinFrom(argv, argc, 1));
        reply = "OK " + String(JOINT_NAMES[j]) + " " + String(pinion) + ":" +
                String(gear) + " " + String(pmin) + "-" + String(pmax) + "us " +
                String(dps, 0) + "dps " + String(rng, 0) + "deg " + String(hz) +
                "Hz limit " + String(lo, 0) + ".." + String(hi, 0);
        return true;
    }

    // CAL [CLEAR] — where the calibration is kept, and how to forget it.
    // Without this a bad calibration on a card-less board would be stuck: the
    // usual fix is to delete /data/nong_cal.yaml, and there is no card.
    if (cmd == "CAL") {
        if (argc >= 2 && argv[1].equalsIgnoreCase("CLEAR")) {
            clearCal();
            reply = "OK calibration cleared from chip";
            if (sd_ && sd_->available()) reply += " + SD";
            reply += " — reboot to load the defaults";
            return true;
        }
        Preferences p;
        bool nvs = false;
        if (p.begin("nongcal", true)) { nvs = p.isKey("cal"); p.end(); }
        reply = String("CAL chip=") + (nvs ? "saved" : "none") +
                " sd=" + ((sd_ && sd_->available()) ? "yes" : "no card") +
                " (chip copy needs no SD; CAL CLEAR forgets both)";
        return true;
    }
    if (cmd == "STOP") {
        // freeze mid-move: current interpolated pose becomes the target
        for (int i = 0; i < N; i++) target_[i] = cur_[i];
        moving_ = false;
        forgetPass();
        musicPace_ = false; paceDps_ = -1.0f; // the panic button also ends a fast music pace
        silence();          // A24-18: still AND quiet
        forward("STOP");    // the partner board stops and goes quiet too
        reply = "OK stopped";
        return true;
    }
    if (cmd == "PASS") {
        // A54-1: the next POSE starts at the first N speeds and ends at the
        // last N (deg/s per joint), passing its keyframe instead of stopping
        // on it. Bare PASS forgets them. A pose that cannot follow the curve
        // safely is played as the ordinary cosine (passMove).
        if (argc == 1) { passPending_ = false; reply = "OK pass off"; forward("PASS"); return true; }
        if (argc != 2 * N + 1) { reply = "ERR usage: PASS <start a1..a10> <end a1..a10> (deg/s)"; return true; }
        String fwd = "PASS";
        for (int i = 0; i < N; i++) {
            passFrom_[i] = argv[1 + i].toFloat();
            passTo_[i] = argv[1 + N + i].toFloat();
        }
        for (int i = 1; i < argc; i++) fwd += " " + argv[i];
        passPending_ = true;
        forward(fwd);
        reply = "OK pass";
        return true;
    }
    if (cmd == "PACE" || cmd == "PACE?") {
        // A show that follows its music must not be slowed by the safety cap
        // (user 2026-10-27), so the FILE says PACE MUSIC and the board drops
        // to music_dps until that show ends, STOP, or a reboot (never saved).
        // Allowed outside a show too: the partner board gets it forwarded.
        if (cmd == "PACE" && argc >= 2) {
            String m = argv[1]; m.toUpperCase();
            if (m != "MUSIC" && m != "NORMAL") { reply = "ERR PACE MUSIC [deg/s]|NORMAL"; return true; }
            musicPace_ = m == "MUSIC";
            paceDps_ = musicPace_ && argc >= 3 ? max(0.0f, argv[2].toFloat()) : -1.0f;
            forward(musicPace_ && argc >= 3 ? "PACE MUSIC " + String(paceDps_, 0) : "PACE " + m);
        }
        const bool music = musicPace_;
        const float cap = paceCap();
        reply = String(cmd == "PACE" && argc >= 2 ? "OK " : "") + "PACE " + (music ? "MUSIC" : "NORMAL") +
                " cap=" + (music ? (cap > 0 ? String(cap, 0) + " deg/s" : String("servo max only"))
                                 : String(safeDps_, 0) + " deg/s");
        return true;
    }
    if (cmd == "SPEED" || cmd == "SPEED?") {
        if (cmd == "SPEED?" || argc < 2) {
            reply = "SPEED " + String(speedDps_, 0) + " deg/s (90 deg in ~" +
                    String(90.0f / speedDps_, 2) + "s)";
            return true;
        }
        float v = argv[1].toFloat();
        if (v < 5 || v > slowestMaxDps()) {
            reply = "ERR range 5-" + String(slowestMaxDps(), 0) + " deg/s (slowest joint's max_dps)";
            return true;
        }
        speedDps_ = v;
        forward("SPEED " + String(v, 0));
        reply = "OK speed=" + String(speedDps_, 0) + " deg/s";
        return true;
    }
    if (cmd == "TIME?" || cmd == "TIME") {
        if (argc >= 1 + N) {
            float tgt[N];
            for (int i = 0; i < N; i++) {
                const String& tok = argv[1 + i];
                tgt[i] = (tok == "-" || tok == "~") ? target_[i] : clampJoint(i, tok.toFloat());
            }
            reply = "EST " + String(durationFor(tgt)) + " ms @ " + String(speedDps_, 0) +
                    " deg/s (min " + String(minDuration(tgt)) + " ms @ max " +
                    String(slowestMaxDps(), 0) + " deg/s)";
        } else {
            reply = "EST " + String((uint32_t)(90.0f / speedDps_ * 1000.0f)) +
                    " ms per 90 deg @ " + String(speedDps_, 0) + " deg/s (min " +
                    String((uint32_t)(90.0f / slowestMaxDps() * 1000.0f)) + " ms)";
        }
        return true;
    }
    if (cmd == "LIMIT" || cmd == "LIMIT?") {
        if (cmd == "LIMIT?" || argc == 1) {
            // JSON so Nong Studio / the hub can read it straight back
            reply = "{\"min\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(minDeg_[i], 0); }
            reply += "],\"max\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(maxDeg_[i], 0); }
            reply += "],\"gear_pinion\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(gearPinion_[i]); }
            reply += "],\"gear_gear\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(gearGear_[i]); }
            reply += "],\"pulse_min\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(pulseMin_[i]); }
            reply += "],\"pulse_max\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(pulseMax_[i]); }
            reply += "],\"max_dps\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(maxDps_[i], 0); }
            reply += "],\"servo_range\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(servoRange_[i], 0); }
            reply += "],\"frame_hz\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(frameHz_[i]); }
            // neutral rides along here because this is the one reply Studio reads
            // before deciding what to send — without it, "send rig" could never
            // tell a start angle that already matched from one that did not.
            reply += "],\"neutral\":[";
            for (int i = 0; i < N; i++) { if (i) reply += ","; reply += String(neutral_[i], 0); }
            // In JOINT degrees, like the OFFSET command and the box on screen —
            // NOT the raw servo-degree trim the YAML stores under `trim`. One
            // number, one unit, wherever a person sees it.
            reply += "],\"offset\":[";
            for (int i = 0; i < N; i++) {
                if (i) reply += ",";
                reply += String(trim_[i] / servoPerJoint(i), 1);
            }
            reply += "]}";
            return true;
        }
        if (argc < 4) { reply = "ERR usage: LIMIT <1-10|name> <min> <max>"; return true; }
        int j = jointIndex(argv[1]);
        if (j < 0) { reply = "ERR joint 1-10 or name"; return true; }
        float lo = argv[2].toFloat(), hi = argv[3].toFloat();
        if (lo < 0 || hi > 180 || lo >= hi) { reply = "ERR need 0<=min<max<=180"; return true; }
        minDeg_[j] = lo;
        maxDeg_[j] = hi;
        reclamp();
        // pull the live pose into the new range
        float tgt[N];
        for (int i = 0; i < N; i++) tgt[i] = clampJoint(i, target_[i]);
        startMove(tgt, NONG_MIN_MOVE_MS);
        saveCalSoon();
        forward("LIMIT " + String(j + 1) + " " + argv[2] + " " + argv[3]);
        reply = "OK " + String(JOINT_NAMES[j]) + " limit " + String(lo, 0) + ".." + String(hi, 0);
        return true;
    }
    // GEAR [<1-10|name|ALL> <pinion> <gear>] — per-joint reduction
    if (cmd == "GEAR") {
        if (argc < 4) {
            reply = "GEAR";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" + String(gearPinion_[i]) +
                         ":" + String(gearGear_[i]);
            return true;
        }
        int p = argv[2].toInt(), g = argv[3].toInt();
        if (!jointrule::gear(p, g, reply)) return true;
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const int j = sel.one;
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) { gearPinion_[i] = p; gearGear_[i] = g; }
        writeServos();   // re-apply the current pose through the new ratio
        saveCalSoon();
        forward("GEAR " + argv[1] + " " + argv[2] + " " + argv[3]);
        reply = "OK gear " + sel.label() + " " +
                String(p) + ":" + String(g) + " (servo = joint x " + String((float)g / p, 3) + ")";
        return true;
    }
    // PULSE [<1-10|name|ALL> <minUs> <maxUs> [maxDps]] — per-joint servo pulse
    if (cmd == "PULSE") {
        if (argc < 4) {
            reply = "PULSE";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" + String(pulseMin_[i]) +
                         "-" + String(pulseMax_[i]) + "us@" + String(maxDps_[i], 0) + "dps";
            return true;
        }
        int lo = argv[2].toInt(), hi = argv[3].toInt();
        if (!jointrule::pulse(lo, hi, reply)) return true;
        float dps = (argc >= 5) ? argv[4].toFloat() : 0;
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const int j = sel.one;
        bool changed = false;    // only re-attach when the pulse REALLY moved
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) {
                if (pulseMin_[i] != lo || pulseMax_[i] != hi) changed = true;
                pulseMin_[i] = lo; pulseMax_[i] = hi;
                if (dps >= 30) maxDps_[i] = dps;
            }
        if (changed) reattach(j); // the pulse range is set when the servo attaches
        saveCalSoon();
        forward("PULSE " + argv[1] + " " + argv[2] + " " + argv[3] +
                (argc >= 5 ? (" " + argv[4]) : ""));
        reply = "OK pulse " + sel.label() + " " +
                String(lo) + "-" + String(hi) + "us";
        return true;
    }
    // RANGE [<1-10|name|ALL> <deg>] — per-joint SERVO travel (180 / 270 / ...)
    // This is how far the SERVO turns end to end, not the joint's limits (those
    // are LIMIT). Fitting a 270 deg servo = set this to 270, nothing else: the
    // joint stays in joint degrees and every saved pose keeps working.
    if (cmd == "RANGE") {
        if (argc < 3) {
            reply = "RANGE";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" + String(servoRange_[i], 0);
            return true;
        }
        float r = argv[2].toFloat();
        if (!jointrule::travel(r, reply)) return true;
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const int j = sel.one;
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) servoRange_[i] = r;
        // trim stays as it is: it is an offset in SERVO degrees and means the
        // same thing at any travel. Neutral (joint 90) sits at the middle of
        // the travel either way, so a joint parked at home does not move; away
        // from home the joint now moves the RIGHT amount instead of the amount
        // a 180 deg servo would have given.
        writeServos();   // re-apply the current pose through the new travel
        saveCalSoon();
        forward("RANGE " + argv[1] + " " + argv[2]);
        reply = "OK servo travel " + sel.label() +
                " = " + String(r, 0) + " deg (home unchanged; check the travel "
                "away from home, then SETZERO if it needs re-trimming)";
        return true;
    }
    // SERVO [<1-10|name|ALL> <type>] — apply a known servo's pulse + speed + travel
    if (cmd == "SERVO") {
        if (argc < 3) {
            // the list comes from the generated table, so it can never name a
            // preset that does not exist (config/servos.json is the source)
            reply = "SERVO types: " + servoPresetNames() +
                    " | usage: SERVO <1-10|name|ALL> <type>";
            return true;
        }
        String t = argv[2];
        const ServoPreset* ps = findServoPreset(t);
        if (!ps) {
            reply = "ERR unknown servo (" + servoPresetNames() + ") — "
                    "or set a custom one with PULSE + RANGE + RATE";
            return true;
        }
        const int lo = ps->pulseMin, hi = ps->pulseMax, hz = ps->frameHz;
        const float dps = ps->maxDps, rng = ps->travelDeg;
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const int j = sel.one;
        bool changed = false;    // only re-attach when pulse/rate REALLY changed
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) {
                if (pulseMin_[i] != lo || pulseMax_[i] != hi || frameHz_[i] != hz)
                    changed = true;
                pulseMin_[i] = lo; pulseMax_[i] = hi; maxDps_[i] = dps;
                servoRange_[i] = rng; frameHz_[i] = hz; // trim unchanged — see RANGE
            }
        if (changed) reattach(j); // applies the new pulse range AND frame rate
        else writeServos();       // travel/speed changed: re-apply the pose
        saveCalSoon();
        forward("SERVO " + argv[1] + " " + argv[2]);
        reply = "OK " + sel.label() + " = " + t +
                " (" + String(lo) + "-" + String(hi) + "us, " + String(dps, 0) +
                " deg/s, " + String(rng, 0) + " deg travel, " + String(hz) + " Hz)";
        return true;
    }
    // RATE [<1-10|name|ALL> <hz>] — per-joint servo FRAME RATE. 50 = normal
    // hobby servo; the PDI-1181MG is a 330 Hz digital servo. A wrong rate can
    // make a digital servo chatter or cut torque ("disable itself").
    if (cmd == "RATE") {
        if (argc < 3) {
            reply = "RATE";
            for (int i = 0; i < N; i++)
                reply += " " + String(JOINT_NAMES[i]) + "=" + String(frameHz_[i]) + "Hz";
            return true;
        }
        int hz = argv[2].toInt();
        if (!jointrule::hz(hz, reply)) return true;
        const JointSel sel = selectJoints(argv[1]);
        if (!sel.ok) { reply = jointSelHelp(); return true; }
        const int j = sel.one;
        bool changed = false;    // only re-attach when the rate REALLY changed
        for (int i = 0; i < N; i++)
            if (sel.covers(i)) {
                if (frameHz_[i] != hz) changed = true;
                frameHz_[i] = hz;
            }
        if (changed) reattach(j); // the frame rate is set when the servo attaches
        saveCalSoon();
        forward("RATE " + argv[1] + " " + argv[2]);
        reply = "OK frame rate " + sel.label() +
                " = " + String(hz) + " Hz";
        return true;
    }
    // The speaker arrived with A7-9: PLAY/VOL share AudioPlayer's parser with
    // lift. There is still no RGB strip on a nong.
    if (cmd == "PLAY") { audio_.playCmd(argv, argc, reply); return true; }
    if (cmd == "VOL")  { audio_.volCmd(argv, argc, reply);  return true; }
    // Which amp is wired is a per-board fact (A24-16), so it is asked and set
    // here, not compiled in — a TPA3110 fed digital I2S plays noise.
    if (cmd == "AMP" || cmd == "AMP?") { audio_.ampCmd(argv, argc, reply); return true; }
    if (cmd == "STREAM" || cmd == "STREAM?") { audio_.streamCmd(argv, argc, reply); return true; }
    return false;
}

// Re-attach so a changed pulse range / frame rate takes effect immediately.
// j < 0 re-attaches every joint; otherwise ONLY joint j. Touching just the
// joint that changed matters: every attach() claims an ESP32 LEDC channel (the
// chip has 16, in 4 timer groups), and re-attaching all 10 servos for a
// one-joint change ran the board out of them and crashed it.
void NongModule::reattach(int j) {
    if (!attached_) return;
    for (int i = 0; i < N; i++) {
        if (j >= 0 && i != j) continue;
        if (pins_[i] < 0) continue;
        if (servos_[i].attached()) servos_[i].detach();
        servos_[i].setPeriodHertz(frameHz_[i]);   // re-apply the per-joint rate
        servos_[i].attach(pins_[i], pulseMin_[i], pulseMax_[i]);
    }
    writeServos();
}

void NongModule::addCapabilities(JsonArray caps) {
    caps.add("joints");       // the arm/pose card
    caps.add("servos");       // per-joint servo type, gear, pulse, travel, rate
    caps.add("calibration");  // SETZERO / CAL
    caps.add("audio");        // the speaker card (A7-9), same as lift
    caps.add("pass");         // PASS: moves pass through keyframes (A54-1)
    if (link_) caps.add("link");
}

void NongModule::status(JsonObject o) {
    JsonArray joints = o["joints"].to<JsonArray>();
    JsonArray tgt = o["target"].to<JsonArray>();
    JsonArray pins = o["pins"].to<JsonArray>();
    JsonArray jmin = o["min"].to<JsonArray>();
    JsonArray jmax = o["max"].to<JsonArray>();
    for (int i = 0; i < N; i++) {
        joints.add(roundf(cur_[i] * 10) / 10);
        tgt.add(roundf(target_[i] * 10) / 10);
        pins.add(pins_[i]);
        jmin.add(minDeg_[i]);
        jmax.add(maxDeg_[i]);
    }
    // Per-joint servo + gear, from the ONE table (see JointField). This was
    // seven hand-declared arrays and a loop that had to name every field
    // again; a field added to the table appears here on its own.
    //
    // joint_min and joint_max are added above under their older names, min and
    // max, which Studio and the hub already read - so they are skipped here
    // rather than sent twice under a second name.
    for (int f = 0; f < fieldCount_; f++) {
        const char* key = fields_[f].key;
        // neutral is NOT skipped: it is a setting somebody chose, so the page
        // and the hub have to be able to show what the board is actually set to.
        if (!strcmp(key, "joint_min") || !strcmp(key, "joint_max") ||
            !strcmp(key, "trim")) continue;
        JsonArray a = o[key].to<JsonArray>();
        for (int i = 0; i < N; i++) {
            if (fields_[f].i) a.add(fields_[f].i[i]);
            else              a.add(fields_[f].f[i]);
        }
    }
    o["moving"] = moving_;
    o["attached"] = attached_;
    o["speed_dps"] = speedDps_;
    o["safe_dps"] = safeDps_;
    o["music_dps"] = musicDps_;
    o["pace"] = musicPace_ ? "music" : "normal";
    o["link"] = link_;
    o["peer"] = peer_;
    // sequence progress for monitor mode: remaining ms of the current move
    o["move_ms"] = moveDur_;
    o["move_left"] = moving_ ? (uint32_t)max(0L, (long)(moveDur_ - (millis() - moveStart_))) : 0;
    JsonObject audio = o["audio"].to<JsonObject>();
    audio["playing"] = audio_.playing();
    audio["file"] = audio_.current();
    audio["vol"] = audio_.volume();
    // Live-stream health: the page and the PC read the same numbers the
    // design is judged on (A24-32) - fill, underruns, longest feed gap.
    audio["stream"] = serialized(audio_.stream().statusJson());
}
