// The check inserts actual GachaModule methods/command branches below.
// IO is fake; the motion state machine and centering clock are production C++.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <cctype>
#include <cmath>
#include <iostream>
#include <string>
#include <utility>
#include <vector>
#include "esp32_hardware_gacha_module.h"
#include "modules/gacha/GachaMath.h"
struct String : std::string {
    using std::string::string;
    using std::string::operator=;
    String(long value) : std::string(std::to_string(value)) {}
    long toInt() const { return std::strtol(c_str(), nullptr, 10); }
    void toLowerCase() {
        for (char& c : *this) c = (char)std::tolower((unsigned char)c);
    }
    bool equalsIgnoreCase(const char* other) const {
        if (size() != std::strlen(other)) return false;
        for (size_t i = 0; i < size(); ++i)
            if (std::tolower((unsigned char)(*this)[i]) != std::tolower((unsigned char)other[i])) return false;
        return true;
    }
};
constexpr int PWM_Max = 1023;
using std::min;
using std::max;
using std::abs;
uint32_t clockMs = 0;
int delayCalls = 0, removedCfg = 0;
uint32_t millis() { return clockMs; }
void delay(uint32_t ms) { ++delayCalls; clockMs += ms; }
struct Controller {
    int pwm = 0;
    std::vector<int> history;
    void spin(int value) { pwm = value; history.push_back(value); }
};
struct Preferences {
    bool begin(const char*, bool) { return true; }
    void remove(const char*) { ++removedCfg; }
    void end() {}
};
class GachaModule {
public:
    enum State { IDLE, TURNING, HOMING };
    enum Job { JOB_SPIN, JOB_HOME, JOB_DISPENSE, JOB_NUDGE, JOB_CALIB };
    enum SettlePhase { SETTLE_NONE, SETTLE_INTAKE, SETTLE_ROCK_FWD, SETTLE_ROCK_BACK,
                       SETTLE_CENTER, SETTLE_ADVANCE, SETTLE_VERIFY, SETTLE_PAUSE, SETTLE_NUDGE,
                       CALIB_REVERSE, CALIB_REST, CALIB_FIND, CALIB_SPAN, CALIB_BACK, CALIB_VERIFY };
    Controller io;
    Controller* motor_ = &io;
    gachamath::HallCounter hall_;
    bool sensor = false, activeLow_ = true;
    int magnets_ = GACHA_MAGNETS, slots_ = GACHA_SLOTS, drop_ = GACHA_DROP_SLOTS;
    int intakeDwellMs_ = GACHA_INTAKE_DWELL_MS;
    int speed_ = GACHA_SPEED, dir_ = 1, timeoutMs_ = GACHA_SLOT_TIMEOUT_MS;
    int debounceMs_ = GACHA_DEBOUNCE_MS, settleMs_ = GACHA_SETTLE_MS;
    int overshootMs_ = GACHA_OVERSHOOT_MS, overshootSpeed_ = GACHA_OVERSHOOT_SPEED;
    int returnMs_ = GACHA_RETURN_MS, returnSpeed_ = GACHA_RETURN_SPEED;
    int centerSpeed_ = GACHA_CENTER_SPEED, pauseMs_ = GACHA_PAUSE_MS;
    int advanceMs_ = GACHA_CENTER_ADVANCE_MS;
    int fallbackSlotMs_ = GACHA_FALLBACK_SLOT_MS;
    int first_ = GACHA_FIRST_SLOTS, firstSpeed_ = GACHA_FIRST_SPEED;
    int accelMs_ = GACHA_ACCEL_MS, decelMs_ = GACHA_DECEL_MS;
    int brakeAt_ = GACHA_BRAKE_AT_PCT, seekMs_ = GACHA_SEEK_MS;
    uint32_t runStart_ = 0, runTick_ = 0, decelStart_ = 0, area_ = 0, learnedArea_ = 0;
    int cruise_ = 0, pwm_ = 0, decelFrom_ = 0;
    bool fullRun_ = false, primed_ = false, skipNear_ = false, midPocket_ = false, refilled_ = false;
    uint32_t seekStart_ = 0, seekLeg_ = 0, settleStart_ = 0;
    int seekDir_ = -1;
    const char* jamWhy_ = "";
    int stallPwm_ = 0;
    int seekReach_ = 0, seekPulse_ = 0, seekMiss_ = 0, seekSlips_ = 0;
    int32_t seekNet_ = 0;
    bool seekSeen_ = false;
    State state_ = IDLE;
    Job job_ = JOB_SPIN;
    SettlePhase settlePhase_ = SETTLE_NONE;
    int want_ = 0, got_ = 0, sign_ = 1, pos_ = 2, stock_ = 7, given_ = 4;
    bool posKnown_ = true, open_ = true, draining_ = false, lastForced_ = false;
    int drainMax_ = 0, drainCount_ = 0;
    bool testing_ = false;
    int testMax_ = 0, testCount_ = 0;
    uint32_t total_ = 0, seq_ = 0, spanStartMs_ = 0;
    int learnedAdvanceMs_ = 0;
    String lastWho_;
    uint32_t hits_ = 0, lastPassMs_ = 0, phaseUntil_ = 0;
    uint32_t startMs_ = 0, lastMs_ = 0;
    String lastResult_ = "turning";
    String motionResult_ = "idle";
    int saves = 0, countSaves = 0;
    bool hallActive() const { return sensor; }
    int perSlot() const { return gachamath::passesPerSlot(magnets_, slots_); }
    int dispensePasses() const { return (primed_ ? drop_ : first_) * perSlot(); }
    void motorOff() { if (motor_) motor_->spin(0); }
    void saveCfg() { ++saves; }
    void saveCounts() { ++countSaves; }
    void startTurn(Job job, int passes);
    void startNudge(int pwm, uint32_t duration);
    void beginRun(uint32_t now);
    void driveRun(uint32_t now);
    void beginVerify(uint32_t now, uint32_t rest);
    void seekMove(uint32_t now, uint32_t duration);
    void startCalibrate();
    void startSpan(uint32_t now);
    void invalidateReference(bool resetHall);
    void finish(const char* result);
    void resetDefaults();
    void loop();
    bool nudge(String argv[], int argc, String& reply);
    bool calibrate(String& reply);
    bool test(String argv[], int argc, String& reply);
    bool spin(String argv[], int argc, String& reply);
    bool home(String& reply);
    bool drain(String argv[], int argc, String& reply);
    bool stop(String& reply);
    bool config(String argv[], int argc, String& reply);
};

/*__PRODUCTION_METHODS__*/

int failures = 0;
void check(bool condition, const char* label) {
    std::cout << (condition ? "CPP_PASS " : "CPP_FAIL ") << label << '\n';
    if (!condition) ++failures;
}
void tick(GachaModule& m, uint32_t now, bool sensor) {
    clockMs = now; m.sensor = sensor; m.loop();
}
void calibrationScenario(bool verify, uint32_t start) {
    GachaModule m; String reply; clockMs = start; m.timeoutMs_ = 1000;
    const int oldAdvance = m.advanceMs_;
    m.calibrate(reply);
    check(reply == "OK calibrating" && clockMs == start, "calibration starts asynchronously");
    m.calibrate(reply); check(reply == "ERR busy", "calibration cannot replace an active job");
    auto lastPhase = GachaModule::SETTLE_NONE;
    uint32_t phaseAt = start;
    for (uint32_t elapsed = 0; elapsed <= GACHA_CALIB_MAX_MS && m.state_ != GachaModule::IDLE; ++elapsed) {
        const uint32_t now = start + elapsed;
        if (lastPhase != m.settlePhase_) { lastPhase = m.settlePhase_; phaseAt = now; }
        bool sensor = false;
        if (lastPhase == GachaModule::CALIB_FIND) sensor = now - phaseAt >= 70;
        if (lastPhase == GachaModule::CALIB_SPAN) sensor = now - phaseAt < 130;
        if (lastPhase == GachaModule::CALIB_BACK) sensor = true;
        if (lastPhase == GachaModule::CALIB_VERIFY) sensor = verify;
        tick(m, now, sensor);
        if (m.settlePhase_ == GachaModule::CALIB_FIND || m.settlePhase_ == GachaModule::CALIB_SPAN)
            check(m.io.pwm != 0, "calibration turns steadily, without stop-start pulses");
    }
    check(m.state_ == GachaModule::IDLE && m.io.pwm == 0, "calibration terminates with motor off");
    if (verify) {
        check(m.motionResult_ == "done" && m.saves == 1, "only verified Hall calibration is saved");
        check(m.advanceMs_ > 0 && m.advanceMs_ <= GACHA_ADVANCE_MAX_MS,
              "calibration learns a bounded advance for future cycles");
    } else {
        check(m.motionResult_ == "jam" && m.saves == 0 && m.advanceMs_ == oldAdvance,
              "failed calibration verification never reports or saves success");
    }
    check(m.stock_ == 7 && m.given_ == 4 && !m.posKnown_, "calibration does not dispense or claim pocket reference");
}
/*__CONFIG_REFERENCE_CHECKS__*/

struct Wheel {
    double pos = 0, vel = 0;                 // in pockets; a magnet at every whole number
    double gain = 0.004, runTau = 80, stopTau = 30;
    int dead = 180;                          // below this the motor does not turn
    int stick = 0;                           // a holder at rest needs this much to start
    double half = 0.04;                      // half width of the magnet as the Hall sees it
    bool hall() const { return std::fabs(pos - std::round(pos)) < half; }
    bool on(int magnet) const { return hall() && std::llround(pos) == magnet; }
    void step(int pwm) {                     // 1 ms
        const bool stuck = std::fabs(vel) < 0.02 && std::abs(pwm) < stick;
        const int drive = stuck ? 0 : std::abs(pwm) - dead;
        const double target = drive > 0 ? (pwm > 0 ? 1 : -1) * drive * gain : 0;
        vel += (target - vel) / (pwm ? runTau : stopTau);
        pos += vel / 1000.0;
    }
};
struct Run { double moved; int maxPwm, starts, lastPwm; uint32_t ms; };
Run dispenseOnWheel(GachaModule& m, Wheel& w) {
    Run r{0, 0, 0, 0, 0};
    const double from = w.pos;
    const uint32_t begin = clockMs;
    m.io.history.clear(); m.io.pwm = 0;
    m.startTurn(GachaModule::JOB_DISPENSE, m.dispensePasses());
    int previous = 0;
    while (m.state_ != GachaModule::IDLE && clockMs - begin < 40000) {
        tick(m, clockMs + 1, w.hall());
        w.step(m.io.pwm);
        const int pwm = std::abs(m.io.pwm);
        if (pwm > r.maxPwm) r.maxPwm = pwm;
        if (pwm && !previous) ++r.starts;
        if (pwm) r.lastPwm = pwm;
        previous = pwm;
    }
    r.moved = w.pos - from; r.ms = clockMs - begin;
    return r;
}
void wheelScenarios() {
    {
        GachaModule m; Wheel w; clockMs = 1000; m.sensor = true; m.loop();
        dispenseOnWheel(m, w);
        dispenseOnWheel(m, w);
        bool stops = true;
        for (int magnet = 4; magnet < 7; ++magnet) {
            w.pos = magnet - 1 - 0.15;   // slid back past the magnet it stopped on
            for (int i = 0; i < 100; ++i) tick(m, clockMs + 1, w.hall());
            dispenseOnWheel(m, w);
            stops = stops && m.lastResult_ == "done" && w.on(magnet);
        }
        check(stops, "wheel: slid back past the magnet, the next prize still moves to the next pocket");
    }
    {
        GachaModule m; Wheel w; clockMs = 1000; m.sensor = true; m.loop();
        const Run first = dispenseOnWheel(m, w);
        check(m.lastResult_ == "done" && w.on(2),
              "wheel: the first prize turns two pockets and stops on the Hall");
        check(first.maxPwm <= m.firstSpeed_ && first.starts == 1, "wheel: the first turn is slow and never restarts");
        check(m.primed_ && m.learnedArea_ > 0, "wheel: the first turn primes and learns the travel");
        const Run next = dispenseOnWheel(m, w);
        check(m.lastResult_ == "done" && w.on(3),
              "wheel: later prizes turn one pocket and stop on the Hall");
        check(next.maxPwm == m.speed_ && next.starts == 1, "wheel: later turns reach travel speed in one smooth run");
        check(next.lastPwm <= m.centerSpeed_ + 40, "wheel: it arrives at creep speed");
    }
    struct Motor { double gain; int dead; };
    for (const Motor motor : {Motor{0.0025, 180}, Motor{0.006, 180}, Motor{0.003, 80}, Motor{0.005, 220}}) {
        GachaModule m; Wheel w; w.gain = motor.gain; w.dead = motor.dead; clockMs = 1000; m.sensor = true; m.loop();
        dispenseOnWheel(m, w);
        bool stops = true;
        for (int magnet = 3; magnet < 7; ++magnet) {
            dispenseOnWheel(m, w);
            stops = stops && m.lastResult_ == "done" && w.on(magnet);
        }
        check(stops, "wheel: weaker and stronger motors stop on each magnet, turn after turn");
    }
    for (int stick : {290, 310}) {           // bench 2026-12-24: prize 2 jammed off the Hall
        GachaModule m; Wheel w; w.dead = 230; w.stick = stick; w.gain = 0.006;
        clockMs = 1000; m.sensor = true; m.loop();
        bool stops = true;
        for (int magnet = 2; magnet < 8; ++magnet) {
            dispenseOnWheel(m, w);
            stops = stops && m.lastResult_ == "done" && w.on(magnet);
        }
        check(stops, "wheel: a holder that needs a push to start still ends every prize on its magnet");
    }
    // bench 2026-12-24: resting between magnets after a reboot, too weak to start
    {
        GachaModule m; Wheel w; w.stick = 420; w.pos = 0.5;
        clockMs = 1000; m.sensor = false; m.loop();
        m.primed_ = true; m.learnedArea_ = 0;
        const Run r = dispenseOnWheel(m, w);
        check(m.lastResult_ == "done" && w.on(1), "stall: pushes harder until the holder starts, then stops on the magnet");
        check(r.maxPwm <= m.speed_ && std::string(m.jamWhy_).empty() && m.learnedArea_ == 0,
              "stall: never above speed, and a pushed stretch is not learned");
    }
    {
        GachaModule m; Wheel w; w.stick = 1024; w.pos = 0.5;
        clockMs = 1000; m.sensor = false; m.loop();
        m.primed_ = true;
        const Run r = dispenseOnWheel(m, w);
        check(m.lastResult_ == "jam" && std::string(m.jamWhy_) == "no_magnet" && r.maxPwm == m.speed_,
              "stall: a holder that never moves ends as jam / no_magnet");
    }
    struct Narrow { double half, stopTau; int dead; };
    // bench 2026-12-24: the wheel passed the magnet, reversed too far, jammed
    for (const Narrow n : {Narrow{0.008, 40, 180}, Narrow{0.006, 30, 180}, Narrow{0.012, 60, 180}}) {
        GachaModule m; Wheel w; w.half = n.half; w.stopTau = n.stopTau; w.dead = n.dead;
        clockMs = 1000; m.sensor = true; m.loop();
        bool stops = true;
        double furthest = 0;
        for (int magnet = 2; magnet < 8; ++magnet) {
            dispenseOnWheel(m, w);
            stops = stops && m.lastResult_ == "done" && w.on(magnet);
            furthest = std::max(furthest, std::fabs(w.pos - magnet));
        }
        check(stops, "wheel: passing a narrow magnet, it goes back and forth until it rests on it");
        check(furthest < 0.5, "wheel: the search never wanders to the next pocket");
    }
    {
        GachaModule m; Wheel w; w.stopTau = 150; clockMs = 1000; m.sensor = true; m.loop();
        dispenseOnWheel(m, w);
        const bool first = w.on(2);
        dispenseOnWheel(m, w);
        check(first && m.lastResult_ == "done" && w.on(3),
              "wheel: coasting past the Hall comes back to the same magnet");
    }
    {
        GachaModule m; Wheel w; clockMs = 1000; m.sensor = true; m.loop();
        m.startTurn(GachaModule::JOB_DISPENSE, m.dispensePasses());
        for (int i = 0; i < 20000 && m.got_ < 1; ++i) { tick(m, clockMs + 1, w.hall()); w.step(m.io.pwm); }
        m.finish("stopped");
        check(m.got_ == 1 && m.primed_, "stop: after one pocket of the first prize, the next turns only one");
    }
    {
        GachaModule m; Wheel w; clockMs = 1000; m.sensor = true; m.loop();
        dispenseOnWheel(m, w);
        dispenseOnWheel(m, w);
        m.startTurn(GachaModule::JOB_DISPENSE, m.dispensePasses());
        for (int i = 0; i < 20000 && w.pos < 3.65; ++i) { tick(m, clockMs + 1, w.hall()); w.step(m.io.pwm); }
        m.finish("stopped");
        for (int i = 0; i < 300; ++i) { tick(m, clockMs + 1, w.hall()); w.step(m.io.pwm); }
        dispenseOnWheel(m, w);
        check(m.lastResult_ == "done" && w.on(4),
              "stop: well between magnets, the next prize ends at the very next magnet");
    }
    for (const bool jam : {true, false}) {
        GachaModule m; Wheel w; clockMs = 1000; m.sensor = true; m.loop();
        dispenseOnWheel(m, w);
        dispenseOnWheel(m, w);
        for (double at : {3.4, 3.7}) {          // left twice between the same magnets
            m.startTurn(GachaModule::JOB_DISPENSE, m.dispensePasses());
            for (int i = 0; i < 20000 && w.pos < at; ++i) { tick(m, clockMs + 1, w.hall()); w.step(m.io.pwm); }
            m.finish(jam ? "jam" : "stopped");
            for (int i = 0; i < 300; ++i) { tick(m, clockMs + 1, w.hall()); w.step(m.io.pwm); }
        }
        dispenseOnWheel(m, w);
        check(m.lastResult_ == "done" && w.on(4),
              "mid-pocket: after two stops or jams, the next prize ends at the very next magnet");
    }
    for (const int stock : {-1, 7}) {
        GachaModule m; m.stock_ = stock; m.startTurn(GachaModule::JOB_SPIN, 1);
        m.got_ = 1; m.sign_ = stock < 0 ? 1 : -1; m.finish("done");
        check(!m.primed_, "spin: an uncounted wheel or a backward turn does not prime");
    }
    {
        GachaModule m; m.stock_ = 0; m.startTurn(GachaModule::JOB_DISPENSE, 1);
        m.refilled_ = true; m.got_ = 1; m.finish("done");
        check(!m.primed_ && !m.refilled_, "refill: loading during the last prize keeps the next one a first turn");
    }
    {
        GachaModule m; clockMs = 0; m.timeoutMs_ = 200; m.pauseMs_ = 100;
        m.startTurn(GachaModule::JOB_DISPENSE, 1); m.got_ = 1; m.settleStart_ = 0;
        m.beginVerify(0, 0); m.settlePhase_ = GachaModule::SETTLE_PAUSE; m.phaseUntil_ = 100000;
        for (uint32_t now = 1; now <= 310; ++now) tick(m, now, false);
        check(m.state_ == GachaModule::IDLE && m.lastResult_ == "jam",
              "settle: one deadline for all the times it rolls off");
    }
}

int main() {
    wheelScenarios();
    GachaConfigChecks::run();
    {
        GachaModule m; String reply, args[] = {"GTEST"}; m.magnets_ = 8;
        m.test(args, 1, reply);
        check(reply == "OK testing" && m.testMax_ == 1 && m.want_ == m.perSlot(),
              "omitted GTEST count defaults to one pocket, not every configured slot");
        check(m.stock_ == 7 && m.given_ == 4, "default one-pocket GTEST does not dispense");
    }
    {
        GachaModule m; String reply; m.hall_.stable = true; m.motionResult_ = "jam";
        m.home(reply);
        check(reply == "OK already at a magnet" && m.motionResult_ == "done" && m.posKnown_ && m.pos_ == 0,
              "already-at-Hall HOME replaces the previous motion fault truthfully");
        m.state_ = GachaModule::TURNING; m.motionResult_ = "turning"; m.home(reply);
        check(reply == "ERR busy" && m.motionResult_ == "turning", "HOME cannot claim completion while another job runs");
    }
    {
        GachaModule m; clockMs = 0; m.timeoutMs_ = 200;
        m.startTurn(GachaModule::JOB_DISPENSE, 1); m.beginVerify(0, GACHA_CENTER_WAIT_MS);
        for (uint32_t now = 0; now <= 300; ++now) tick(m, now, false);
        check(m.state_ == GachaModule::IDLE && m.io.pwm == 0, "missing Hall stops at deadline");
        check(m.lastResult_ == "jam", "missing Hall is a fault, never success");
        check(m.settlePhase_ == GachaModule::SETTLE_NONE, "fault does not enter success pause");
        check(m.stock_ == 7 && m.given_ == 4, "fault does not invent another dispense");
    }
    {
        GachaModule m; clockMs = 0; m.timeoutMs_ = 200;
        m.startTurn(GachaModule::JOB_HOME, 1); m.beginVerify(0, GACHA_CENTER_WAIT_MS);
        for (uint32_t now = 0; now <= 300; ++now) tick(m, now, false);
        check(m.pos_ == 2 && m.state_ == GachaModule::IDLE, "failed HOME does not claim pocket zero");
        check(m.motionResult_ == "jam", "failed HOME exposes its own fault result");
    }
    {
        GachaModule m; clockMs = 0; m.loop();
        m.startTurn(GachaModule::JOB_DISPENSE, 1); m.beginVerify(0, GACHA_CENTER_WAIT_MS);
        tick(m, 40, false);
        check(m.settlePhase_ == GachaModule::SETTLE_CENTER && m.io.pwm == -m.centerSpeed_,
              "resting off the Hall creeps back to it");
        m.io.history.clear();
        for (uint32_t now = 41; now < 200; ++now) tick(m, now, false);
        check(m.io.history.empty(), "the search drives steadily, without stop-start pulses");
        tick(m, 200, true); tick(m, 201, false);
        check(m.settlePhase_ == GachaModule::SETTLE_VERIFY && m.io.pwm == 0 && m.state_ != GachaModule::IDLE,
              "the first raw Hall sample brakes, one noisy sample cannot finish");
        tick(m, 210, true); tick(m, 215, true);
        tick(m, 320, true);
        check(m.settlePhase_ == GachaModule::SETTLE_PAUSE && m.io.pwm == 0, "Hall verified at rest enters pause");
        tick(m, 320 + GACHA_PAUSE_MS - 1, true);
        check(m.state_ != GachaModule::IDLE && m.io.pwm == 0, "default five-second pause is not shortened");
        tick(m, 320 + GACHA_PAUSE_MS, true);
        check(m.state_ == GachaModule::IDLE && m.lastResult_ == "done", "only confirmed Hall completes after pause");
    }
    {
        GachaModule m; clockMs = 0; m.intakeDwellMs_ = 0; m.overshootMs_ = 180; m.returnMs_ = 250;
        m.loop(); m.startTurn(GachaModule::JOB_DISPENSE, 1);
        tick(m, 10, true); tick(m, 15, true);
        check(m.settlePhase_ == GachaModule::SETTLE_ROCK_FWD && m.io.pwm > 0, "arrival starts forward rock");
        tick(m, 195, true);
        check(m.settlePhase_ == GachaModule::SETTLE_ROCK_BACK && m.io.pwm < 0, "forward deadline starts reverse rock");
        tick(m, 196, false); tick(m, 201, false); tick(m, 475, false);
        check(m.settlePhase_ == GachaModule::SETTLE_VERIFY && m.io.pwm == 0, "reverse deadline brakes and rests");
        tick(m, 575, false);
        check(m.settlePhase_ == GachaModule::SETTLE_CENTER && m.io.pwm > 0, "a miss searches towards the magnet");
        tick(m, 578, true); tick(m, 583, true);
        tick(m, 601, true); tick(m, 636, true);
        check(m.settlePhase_ == GachaModule::SETTLE_PAUSE && m.io.pwm == 0, "full phase chain confirms Hall");
        tick(m, 5636, true);
        check(m.state_ == GachaModule::IDLE && m.lastResult_ == "done", "full phase chain completes after five-second hold");
    }
    for (auto phase : {GachaModule::SETTLE_INTAKE, GachaModule::SETTLE_ROCK_FWD, GachaModule::SETTLE_ROCK_BACK,
                       GachaModule::SETTLE_CENTER, GachaModule::SETTLE_ADVANCE, GachaModule::SETTLE_VERIFY,
                       GachaModule::SETTLE_PAUSE, GachaModule::SETTLE_NUDGE, GachaModule::CALIB_REVERSE,
                       GachaModule::CALIB_REST, GachaModule::CALIB_FIND, GachaModule::CALIB_SPAN,
                       GachaModule::CALIB_BACK, GachaModule::CALIB_VERIFY}) {
        GachaModule m; String reply; clockMs = 0;
        m.startTurn(GachaModule::JOB_DISPENSE, 1); m.settlePhase_ = phase;
        m.io.spin(250);
        m.stop(reply); tick(m, 10000, false);
        check(m.state_ == GachaModule::IDLE && m.settlePhase_ == GachaModule::SETTLE_NONE,
              "STOP cancels active phase and stale timers");
        check(m.io.pwm == 0 && m.lastResult_ == "stopped",
              "STOP cannot restart motor on later loop");
    }
    {
        GachaModule m; clockMs = UINT32_MAX - 30; m.timeoutMs_ = 200;
        const uint32_t start = clockMs; m.startTurn(GachaModule::JOB_DISPENSE, 1); m.beginVerify(start, GACHA_CENTER_WAIT_MS);
        tick(m, start + 40, false); check(m.io.pwm != 0, "center clock handles millis wrap");
        tick(m, start + 240, false);
        check(m.io.pwm == 0 && m.lastResult_ == "jam", "center timeout handles millis wrap");
    }
    for (const auto& values : std::vector<std::pair<String, String>>{
             {"400", "-1"}, {"400", "0"}, {"400", "1001"}, {"400", "abc"},
             {"400", "999999999999999999999999"}, {"0", "20"}, {"1024", "20"},
             {"-1024", "20"}, {"x", "20"}, {"400x", "20"}, {"", "20"}, {"400", ""}}) {
        GachaModule m; String reply, args[] = {"GNUDGE", values.first, values.second};
        const uint32_t before = clockMs; m.nudge(args, 3, reply);
        check(reply.rfind("ERR", 0) == 0 && m.io.history.empty() && clockMs == before,
              "invalid nudge cannot move or block");
    }
    {
        GachaModule m; String reply, args[] = {"GNUDGE", "-250", "20"}; clockMs = UINT32_MAX - 10;
        const uint32_t start = clockMs; m.nudge(args, 3, reply);
        check(reply == "OK nudging" && m.io.pwm == -250 && clockMs == start, "valid nudge returns immediately");
        m.nudge(args, 3, reply);
        check(reply == "ERR busy" && m.io.pwm == -250, "busy nudge is refused without disturbing job");
        tick(m, start + 19, false); check(m.io.pwm == -250, "nudge respects requested duration");
        tick(m, start + 20, false);
        check(m.io.pwm == 0 && m.state_ == GachaModule::IDLE, "nudge deadline works across millis wrap");
        check(m.stock_ == 7 && m.given_ == 4 && m.pos_ == 2, "nudge does not count or claim pocket position");
        check(!m.posKnown_, "manual nudge invalidates pocket reference");
    }
    {
        GachaModule m; String reply, args[] = {"GNUDGE", "250", "20"}; m.motor_ = nullptr;
        m.nudge(args, 3, reply); check(reply.rfind("ERR no motor", 0) == 0, "nudge refuses missing motor");
    }
    {
        GachaModule m; String reply, args[] = {"GCFG", "CLEAR"}; removedCfg = 0;
        m.overshootMs_ = m.overshootSpeed_ = m.returnMs_ = m.returnSpeed_ = 1;
        m.centerSpeed_ = m.pauseMs_ = m.fallbackSlotMs_ = 1;
        m.intakeDwellMs_ = m.advanceMs_ = 1; m.config(args, 2, reply);
        check(m.overshootMs_ == GACHA_OVERSHOOT_MS && m.overshootSpeed_ == GACHA_OVERSHOOT_SPEED,
              "CLEAR restores forward phase defaults");
        check(m.returnMs_ == GACHA_RETURN_MS && m.returnSpeed_ == GACHA_RETURN_SPEED,
              "CLEAR restores reverse phase defaults");
        check(m.centerSpeed_ == GACHA_CENTER_SPEED && m.pauseMs_ == GACHA_PAUSE_MS &&
              m.fallbackSlotMs_ == GACHA_FALLBACK_SLOT_MS, "CLEAR restores center pause and fallback defaults");
        check(m.saves == 1 && m.stock_ == 7 && m.given_ == 4, "CLEAR persists settings without changing stock/counts");
        check(m.intakeDwellMs_ == GACHA_INTAKE_DWELL_MS && m.advanceMs_ == GACHA_CENTER_ADVANCE_MS,
              "CLEAR restores intake and learned advance defaults");
        check(m.countSaves == 1 && m.learnedArea_ == 0, "CLEAR also forgets the stored pocket length");
        String speed[] = {"GCFG", "center_speed", "300"}; m.learnedArea_ = 5000; m.config(speed, 3, reply);
        check(m.learnedArea_ == 0 && m.countSaves == 2, "a new creep speed forgets the learned pocket length");
        m.saves = 1;
        m.state_ = GachaModule::TURNING; m.config(args, 2, reply);
        check(reply == "ERR busy" && removedCfg == 1 && m.saves == 1, "busy CLEAR cannot erase persisted settings");
    }
    {
        GachaModule m; clockMs = 0; m.timeoutMs_ = 200;
        m.startTurn(GachaModule::JOB_DISPENSE, 1);
        tick(m, GACHA_INTAKE_DWELL_MS - 1, false);
        check(m.io.pwm == 0 && m.state_ != GachaModule::IDLE, "intake dwell keeps motor off without premature jam");
        tick(m, GACHA_INTAKE_DWELL_MS, false);
        check(m.io.pwm == m.centerSpeed_ && m.lastPassMs_ == GACHA_INTAKE_DWELL_MS, "intake completion starts slot timeout from motor start");
        tick(m, GACHA_INTAKE_DWELL_MS + GACHA_ACCEL_MS / 2, false);
        check(m.io.pwm > m.centerSpeed_ && m.io.pwm < m.firstSpeed_, "speed ramps up instead of jumping");
    }
    {
        GachaModule m; clockMs = 0; m.timeoutMs_ = 200; m.loop();
        m.startTurn(GachaModule::JOB_SPIN, 1);
        tick(m, 10, true); tick(m, 15, true);
        for (uint32_t now = 16; now < 80; ++now) tick(m, now, false);
        check(m.settlePhase_ == GachaModule::SETTLE_CENTER, "leaving the Hall after arrival searches back");
        for (uint32_t now = 80; now < 500 && m.state_ != GachaModule::IDLE; ++now) tick(m, now, false);
        check(m.motionResult_ == "jam" && m.io.pwm == 0, "leaving Hall after advance fails final verification");
    }
    {
        GachaModule m; String reply, args[] = {"GTEST", "3"}; m.magnets_ = 8; m.slots_ = 4;
        m.test(args, 2, reply);
        check(reply == "OK testing" && m.want_ == 2 && m.testMax_ == 3,
              "GTEST starts one pocket and remembers total pockets");
        m.test(args, 2, reply); check(reply == "ERR busy", "GTEST refuses an active job");
    }
    for (const String value : {"-1", "0", "101", "bad", "999999999999999999999", ""}) {
        GachaModule m; String reply, args[] = {"GTEST", value}; m.test(args, 2, reply);
        check(reply.rfind("ERR", 0) == 0 && m.io.history.empty(), "invalid GTEST cannot become a default movement");
    }
    for (const String value : {"2147483647", "-2147483648", "999999999999999999999", "51", "-51", "2x", ""}) {
        GachaModule m; String reply, args[] = {"GSPIN", value}; m.magnets_ = 8;
        m.spin(args, 2, reply);
        check(reply.rfind("ERR", 0) == 0 && m.io.history.empty(), "GSPIN validates token and bounds before multiplication");
    }
    {
        GachaModule m; String reply, args[] = {"GSPIN", "-50"}; m.magnets_ = 8;
        m.spin(args, 2, reply); check(m.want_ == 100 && m.sign_ == -1, "negative GSPIN boundary remains supported");
    }
    {
        GachaModule m; String reply, args[] = {"GSPIN", "-100", "MAG"}; m.magnets_ = 8;
        m.spin(args, 3, reply); check(m.want_ == 100 && m.sign_ == -1, "GSPIN MAG uses arrivals rather than pockets");
    }
    {
        GachaModule m; String reply, args[] = {"GTEST", "3"}; clockMs = 0; m.loop();
        m.magnets_ = 8; m.overshootMs_ = m.returnMs_ = 0; m.pauseMs_ = 5;
        m.test(args, 2, reply); int changes = 0, previous = 0; bool pauseMotorOff = true;
        for (uint32_t now = 0; now <= 2500 && m.state_ != GachaModule::IDLE; ++now) {
            const bool sensor = m.settlePhase_ != GachaModule::SETTLE_NONE ||
                                (now >= 10 && ((now - 10) / 20) % 2 == 0);
            tick(m, now, sensor);
            if (m.settlePhase_ == GachaModule::SETTLE_PAUSE) pauseMotorOff &= m.io.pwm == 0;
            if (m.testCount_ != previous) { ++changes; previous = m.testCount_; }
        }
        check(m.testCount_ == 3 && changes == 3 && !m.testing_ && m.motionResult_ == "done",
              "actual loop verifies and completes each self-test pocket separately");
        check(pauseMotorOff && m.stock_ == 7 && m.given_ == 4, "per-pocket test pauses without dispensing");
    }
    {
        GachaModule m; clockMs = 0; m.startTurn(GachaModule::JOB_SPIN, 1);
        m.settlePhase_ = GachaModule::SETTLE_PAUSE; m.phaseUntil_ = 100;
        tick(m, 90, false); tick(m, 100, false); tick(m, 101, false);
        check(m.state_ != GachaModule::IDLE && m.settlePhase_ == GachaModule::SETTLE_CENTER,
              "lost Hall during pause goes back for the magnet");
        for (uint32_t now = 102; now <= 102 + GACHA_SLOT_TIMEOUT_MS; ++now) tick(m, now, false);
        check(m.motionResult_ == "jam" && m.io.pwm == 0, "lost Hall during pause cannot finish successfully");
    }
    {
        GachaModule m; String reply, args[] = {"GDRAIN", "2"}; clockMs = 0; m.stock_ = 2;
        m.drain(args, 2, reply);
        check(reply == "OK drain started" && m.stock_ == 1 && m.given_ == 5, "drain reserves one prize at a time");
        m.finish("done"); check(m.draining_ && m.stock_ == 0 && m.given_ == 6, "drain starts exactly one next prize");
        m.finish("done"); check(!m.draining_ && m.state_ == GachaModule::IDLE && m.given_ == 6, "drain stops at stock and request limit");
    }
    {
        GachaModule m; String reply, args[] = {"GDRAIN", "2"}; m.open_ = false;
        m.drain(args, 2, reply);
        check(reply == "ERR event closed" && m.io.history.empty(), "drain cannot bypass closed event");
        m.open_ = true; m.stock_ = -1; m.drain(args, 1, reply);
        check(reply.rfind("ERR", 0) == 0 && m.io.history.empty(), "uncounted stock needs an explicit drain limit");
    }
    {
        GachaModule m; String reply, args[] = {"GDRAIN", "3"}; clockMs = 0; m.drain(args, 2, reply);
        m.stop(reply); tick(m, 10000, false);
        check(!m.draining_ && m.state_ == GachaModule::IDLE && m.given_ == 5, "STOP prevents drain restart");
    }
    for (const String value : {"-1", "0", "1000", "bad", "999999999999999999999", ""}) {
        GachaModule m; String reply, args[] = {"GDRAIN", value}; m.drain(args, 2, reply);
        check(reply.rfind("ERR", 0) == 0 && m.io.history.empty(), "invalid drain never defaults to hundreds of prizes");
    }
    {
        GachaModule m; String reply; clockMs = 0; m.timeoutMs_ = 200; m.calibrate(reply);
        for (uint32_t now = 0; now < 1000 && m.state_ != GachaModule::IDLE; ++now) tick(m, now, false);
        check(m.motionResult_ == "jam" && m.io.pwm == 0 && m.saves == 0, "calibration with missing Hall fails without saving");
    }
    {
        GachaModule m; String reply; clockMs = 0; m.calibrate(reply);
        m.settlePhase_ = GachaModule::CALIB_REST; m.phaseUntil_ = 10000;
        tick(m, GACHA_CALIB_MAX_MS, false);
        check(m.motionResult_ == "jam" && m.io.pwm == 0, "whole calibration has a hard deadline");
    }
    calibrationScenario(true, 0);
    calibrationScenario(false, 0);
    calibrationScenario(true, UINT32_MAX - 400);
    for (int settle : {0, 45}) for (int pause : {0, 60}) for (bool keepHall : {false, true}) {
        GachaModule m; clockMs = 0; m.loop();
        m.overshootMs_ = m.returnMs_ = 0; m.settleMs_ = settle; m.pauseMs_ = pause; m.timeoutMs_ = 150;
        m.startTurn(GachaModule::JOB_HOME, 1);
        tick(m, 10, true); tick(m, 15, true);
        check(m.state_ != GachaModule::IDLE, "no-rock arrival still requires verification, including pause=0");
        for (uint32_t now = 16; now < 500 && m.state_ != GachaModule::IDLE; ++now) tick(m, now, keepHall);
        check(m.motionResult_ == (keepHall ? "done" : "jam") && m.io.pwm == 0,
              "no-rock/settle/pause combinations cannot bypass resting Hall verification");
        check(m.posKnown_ == keepHall, "only verified no-rock HOME establishes pocket reference");
    }
    {
        GachaModule m; clockMs = 0; m.posKnown_ = true; m.fallbackSlotMs_ = 20;
        m.startTurn(GachaModule::JOB_SPIN, 1); tick(m, 20, false);
        check(m.state_ == GachaModule::IDLE && m.io.pwm == 0 && m.motionResult_ == "timed",
              "explicit timed fallback stops and reports estimated completion");
        check(!m.posKnown_, "timed fallback cannot retain a sensor-confirmed position");
    }
    check(delayCalls == 0, "all tested command and loop paths are nonblocking");
    return failures ? 1 : 0;
}
