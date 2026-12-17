#pragma once
// The nong's pure arithmetic, with NO Arduino, servo or storage dependency.
//
// Split out of NongModule so it can be compiled and RUN on a PC
// (`pio test -e native`, see firmware/test/test_logic/). Everything here is a
// free function of its arguments: no globals, no hardware, no time.
//
// This is the maths that decides where a servo is told to go and how long a
// move takes. Getting it wrong does not crash — it quietly drives the arm to
// the wrong angle or finishes a move before the arm arrives, which is exactly
// the class of bug that source-reading cannot catch.
//
// NongModule includes this and calls these; it must never keep a second copy.
#include <math.h>
#include <stdint.h>

namespace nongmath {

// M_PI is a POSIX extension: present on the ESP32 toolchain, absent from a
// standard-conforming host compiler. Define our own so this header builds
// anywhere, which is the whole point of it being separable.
static const float NONG_PI = 3.14159265358979323846f;

// ---- joint angle -> servo pulse ---------------------------------------
// Two different spaces, both measured from their CENTRE:
//   joint degrees  — the physical joint, neutral 90, what poses are written in
//   servo degrees  — how far the servo shaft turns, 0..range
// The gear maps between them, so a 270 deg servo behind a 15:18 reduction and
// a 180 deg servo behind 12:13 are driven correctly side by side, and every
// saved pose keeps working when a servo is swapped.
//
//   servo = range/2 + (joint - 90) * gear/pinion  (+ trim, then invert)
//
// `servoRange` is the SERVO's own travel — NOT the joint's limits.
inline float jointToServoDeg(float jointDeg, float servoRange,
                             int gearPinion, int gearGear, float trim) {
    if (servoRange <= 1.0f) servoRange = 180.0f;
    if (gearPinion < 1) gearPinion = 1;
    if (gearGear < 1) gearGear = 1;
    const float ratio = (float)gearGear / (float)gearPinion;
    return servoRange * 0.5f + (jointDeg - 90.0f) * ratio + trim;
}

inline int servoDegToUs(float servoDeg, float servoRange,
                        int pulseMin, int pulseMax, bool invert) {
    if (servoRange <= 1.0f) servoRange = 180.0f;
    float a = servoDeg;
    if (a < 0.0f) a = 0.0f;
    if (a > servoRange) a = servoRange;
    if (invert) a = servoRange - a;
    return pulseMin + (int)lroundf(a / servoRange * (float)(pulseMax - pulseMin));
}

// the whole chain, as writeServos() performs it
inline int jointToUs(float jointDeg, float servoRange, int gearPinion,
                     int gearGear, float trim, int pulseMin, int pulseMax,
                     bool invert) {
    return servoDegToUs(jointToServoDeg(jointDeg, servoRange, gearPinion, gearGear, trim),
                        servoRange, pulseMin, pulseMax, invert);
}

// ---- how long a move must take ----------------------------------------
// The PHYSICAL floor: no servo may be asked to turn faster than its own
// max deg/s, so the slowest joint on this move sets the time. Asking for less
// would let the interpolation "finish" before the arm has arrived, and the
// next step would start from a pose that was never reached.
inline uint32_t minDuration(const float from[], const float to[],
                            const float maxDps[], int n, uint32_t minMoveMs) {
    float need = 0.0f;                                   // seconds
    for (int i = 0; i < n; i++) {
        const float dps = maxDps[i] > 1.0f ? maxDps[i] : 1.0f;
        const float t = fabsf(to[i] - from[i]) / dps;
        if (t > need) need = t;
    }
    const uint32_t ms = (uint32_t)(need * 1000.0f);
    return ms > minMoveMs ? ms : minMoveMs;
}

inline float maxDelta(const float from[], const float to[], int n) {
    float d = 0.0f;
    for (int i = 0; i < n; i++) {
        const float x = fabsf(to[i] - from[i]);
        if (x > d) d = x;
    }
    return d;
}

// The SHOW speed: biggest joint change / speed. Still floored by minDuration()
// at the call site — this is the requested time, not the achievable one.
inline uint32_t durationFor(const float from[], const float to[], int n,
                            float speedDps, uint32_t minMoveMs) {
    const float sp = speedDps > 1.0f ? speedDps : 1.0f;
    const uint32_t ms = (uint32_t)(maxDelta(from, to, n) / sp * 1000.0f);
    return ms > minMoveMs ? ms : minMoveMs;
}

// The SAFETY floor: the cosine ease peaks at pi/2 x the average speed, so a
// move whose biggest joint change is D needs D * pi/2 / safeDps seconds for no
// joint to pass safeDps at any instant. Measured FROM the arm's real pose.
inline uint32_t safeDuration(const float from[], const float to[], int n,
                             float safeDps, uint32_t minMoveMs) {
    const float sp = safeDps > 1.0f ? safeDps : 1.0f;
    const uint32_t ms = (uint32_t)(maxDelta(from, to, n) * (NONG_PI * 0.5f) / sp * 1000.0f);
    return ms > minMoveMs ? ms : minMoveMs;
}

// The floor a move really gets: the servos' own limit, and the peak-speed cap
// when there is one. capDps <= 0 = no cap (PACE MUSIC with music_dps 0, user
// 2026-10-27): only each servo's max_dps holds the arm then.
inline uint32_t moveFloor(const float from[], const float to[], const float maxDps[],
                          int n, uint32_t minMoveMs, float capDps) {
    const uint32_t phys = minDuration(from, to, maxDps, n, minMoveMs);
    if (capDps <= 0.0f) return phys;
    const uint32_t safe = safeDuration(from, to, n, capDps, minMoveMs);
    return safe > phys ? safe : phys;
}

// ---- cosine ease, the shape of every move -----------------------------
inline float ease(float t) {
    if (t <= 0.0f) return 0.0f;
    if (t >= 1.0f) return 1.0f;
    return 0.5f - 0.5f * cosf(NONG_PI * t);
}

// ---- passing THROUGH a keyframe (PASS, A54-1) ---------------------------
// User 2026-10-29: the moves stutter. ease() starts and STOPS every move, so
// a dance with a key every 167-500 ms stopped at every key. A move that came
// with PASS starts and ends at given speeds (deg/s) instead: a cubic Hermite
// between them. Rest to rest a joint keeps the cosine. The same polynomial is
// main_python/motion_smooth.py curve() and Studio's MotionSmooth.curve
// (check_motion_smooth), so the preview, the sim and the arm agree.
inline float curve(float q0, float q1, float v0, float v1, float Tsec, float s) {
    if (s <= 0.0f) s = 0.0f;
    if (s >= 1.0f) s = 1.0f;
    if (v0 == 0.0f && v1 == 0.0f) return q0 + (q1 - q0) * ease(s);
    const float s2 = s * s, s3 = s2 * s;
    return q0 + (q1 - q0) * (3.0f * s2 - 2.0f * s3) +
           Tsec * (v0 * (s3 - 2.0f * s2 + s) + v1 * (s3 - s2));
}

// the curve's speed (deg/s) at s
inline float curveSpeed(float q0, float q1, float v0, float v1, float Tsec, float s) {
    const float d = q1 - q0;
    if (v0 == 0.0f && v1 == 0.0f) return d * NONG_PI * 0.5f * sinf(NONG_PI * s) / Tsec;
    return d * (6.0f * s - 6.0f * s * s) / Tsec + v0 * (3.0f * s * s - 4.0f * s + 1.0f) +
           v1 * (3.0f * s * s - 2.0f * s);
}

// May this PASS move run as asked? Every joint stays under its own top speed
// and under the cap (capDps <= 0 = none) all the way, checked at 16 points.
// No: the board plays the plain cosine instead (the old move).
inline bool passFits(const float from[], const float to[], const float v0[], const float v1[],
                     int n, float Tsec, const float maxDps[], float capDps) {
    if (!(Tsec > 0.0f)) return false;
    for (int i = 0; i < n; i++) {
        float top = maxDps[i] > 1.0f ? maxDps[i] : 1.0f;
        if (capDps > 0.0f && capDps < top) top = capDps;
        if (fabsf(v0[i]) > top || fabsf(v1[i]) > top) return false;
        for (int k = 1; k < 16; k++)
            if (fabsf(curveSpeed(from[i], to[i], v0[i], v1[i], Tsec, k / 16.0f)) > top * 1.01f)
                return false;
    }
    return true;
}

// Does the arm really move at the speeds this move was planned to start with?
// It does when the move before ended as planned (its PASS end speeds); a move
// the board lengthened, one that came late, or a resumed file starts at rest,
// and then the planned curve would start with a jump: play the cosine.
inline bool passStarts(const float carried[], const float planned[], int n, float tolDps) {
    for (int i = 0; i < n; i++)
        if (fabsf(carried[i] - planned[i]) > tolDps) return false;
    return true;
}

// The speed a joint may keep when a new pose arrives while it is still moving
// (user 2026-12-17: the arm jerks). The new move is curve(q0, q1, v, 0, T): it
// stays between q0 and q1 only while v goes the same way and is at most
// 3 (q1 - q0) / T (Fritsch-Carlson), so anything more is cut and a joint that
// now turns back starts from rest. topDps is the joint's own limit or the cap.
inline float carrySpeed(float q0, float q1, float v, float Tsec, float topDps) {
    const float d = q1 - q0;
    if (!(Tsec > 0.0f) || d == 0.0f || v * d <= 0.0f) return 0.0f;
    float most = 3.0f * fabsf(d) / Tsec;
    if (topDps > 0.0f && topDps < most) most = topDps;
    const float s = fabsf(v) < most ? fabsf(v) : most;
    return d > 0.0f ? s : -s;
}

} // namespace nongmath
