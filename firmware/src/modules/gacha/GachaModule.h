#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>
#include <motor.h>
#include <config.h>
#include "modules/Module.h"
#include "modules/gacha/GachaMath.h"

class SDStore;

// Prize dispenser (gachapon). One motor turns a holder with pockets; one hall
// sensor at the RECEIVE position sees a magnet under every pocket. The item
// comes in from the back into the pocket at the sensor and does not fall
// until the holder turns `drop` pockets on (user 2026-10-22).
//
// Motion is counted in magnet ARRIVALS, never in time: turning N pockets is
// N * passesPerSlot arrivals. No arrival within `timeout` = jammed, motor off.
//
// Everything a person sets (pockets, magnets, drop, speed, event, stock, item
// type) is stored in NVS namespace "gacha", so a board keeps its event over a
// reboot. The hub's gacha app is the brain for several machines (types,
// fallback, rules per person); the board only counts, turns and refuses.
// Commands: GSPIN GHOME GDISPENSE STOP G? GSTOCK GEVENT GITEM GCFG GCFG? GCOUNT
// (config/commands.json, firmware/COMMANDS.md).
class GachaModule : public Module {
public:
    explicit GachaModule(SDStore* sd) : sd_(sd) {}
    const char* type() const override { return "gacha"; }

    void begin() override;
    void loop() override;
    bool handleCommand(String argv[], int argc, String& reply) override;
    void addCapabilities(JsonArray caps) override;
    void status(JsonObject o) override;
    bool busy() override { return state_ != IDLE; }

private:
    enum State { IDLE, TURNING, HOMING };
    enum Job { JOB_SPIN, JOB_HOME, JOB_DISPENSE, JOB_NUDGE, JOB_CALIB };

    SDStore* sd_;
    Controller* motor_ = nullptr;
    gachamath::HallCounter hall_;

    // settings (GCFG, NVS)
    int magnets_ = GACHA_MAGNETS, slots_ = GACHA_SLOTS, drop_ = GACHA_DROP_SLOTS;
    int intakeDwellMs_ = GACHA_INTAKE_DWELL_MS;
    int speed_ = GACHA_SPEED, dir_ = 1;
    int timeoutMs_ = GACHA_SLOT_TIMEOUT_MS, debounceMs_ = GACHA_DEBOUNCE_MS;
    int settleMs_ = GACHA_SETTLE_MS;
    int overshootMs_ = GACHA_OVERSHOOT_MS;
    int overshootSpeed_ = GACHA_OVERSHOOT_SPEED;
    int returnMs_ = GACHA_RETURN_MS;
    int returnSpeed_ = GACHA_RETURN_SPEED;
    int centerSpeed_ = GACHA_CENTER_SPEED;
    int advanceMs_ = GACHA_CENTER_ADVANCE_MS;
    int pauseMs_ = GACHA_PAUSE_MS;
    int fallbackSlotMs_ = GACHA_FALLBACK_SLOT_MS;
    int first_ = GACHA_FIRST_SLOTS, firstSpeed_ = GACHA_FIRST_SPEED;
    int accelMs_ = GACHA_ACCEL_MS, decelMs_ = GACHA_DECEL_MS;
    int brakeAt_ = GACHA_BRAKE_AT_PCT, seekMs_ = GACHA_SEEK_MS;
    bool activeLow_ = GACHA_HALL_ACTIVE_LOW;
    String item_;                  // item type this machine holds ("" = not set)

    // event + stock (NVS)
    String event_;
    bool open_ = true;             // a fresh board dispenses: bench tests need no setup
    int stock_ = -1;               // balls left, -1 = not counted
    int loaded_ = 0;               // put in this event (set + every add)
    int given_ = 0, forced_ = 0;   // dispensed this event; forced ones are in given_ too
    uint32_t total_ = 0, hits_ = 0;  // lifetime dispenses / magnet arrivals

    // Motion: rocking, debounced Hall stopping, and an optional stationary pause.
    enum SettlePhase {
        SETTLE_NONE,
        SETTLE_INTAKE,     // 0. Dwell at receive position before turning so gravity drops capsule
        SETTLE_ROCK_FWD,   // 1. Overshoot forward gently past drop lip
        SETTLE_ROCK_BACK,  // 2. Reverse rock past hall to other side (agitating prize)
        SETTLE_CENTER,     // 3. Coasted past: creep back (then forward) until Hall
        SETTLE_ADVANCE, SETTLE_VERIFY,
        SETTLE_PAUSE,      // 4. Hold stationary after Hall is found
        SETTLE_NUDGE,      // manual timed movement; no stock or position claim
        CALIB_REVERSE, CALIB_REST, CALIB_FIND, CALIB_SPAN, CALIB_BACK, CALIB_VERIFY
    };
    State state_ = IDLE;
    Job job_ = JOB_SPIN;
    SettlePhase settlePhase_ = SETTLE_NONE;
    bool draining_ = false;
    int drainMax_ = 0, drainCount_ = 0;
    bool testing_ = false;
    int testMax_ = 0, testCount_ = 0;
    int want_ = 0, got_ = 0, sign_ = 1;
    int pos_ = 0;                  // pocket at the sensor, counted from boot / GHOME
    bool posKnown_ = false;
    uint32_t lastPassMs_ = 0, phaseUntil_ = 0, startMs_ = 0;
    // speed profile: "area" = useful PWM x ms driven since the last magnet. The area of
    // a whole magnet-to-magnet run is learned, so time and duty are enough.
    uint32_t runStart_ = 0, runTick_ = 0, decelStart_ = 0, area_ = 0, learnedArea_ = 0;
    bool midPocket_ = false;      // stopped by hand between magnets (NVS)
    bool refilled_ = false;       // an empty wheel was loaded during this turn
    bool skipNear_ = false;       // started off the Hall: a magnet just ahead is the old one
    int cruise_ = 0, pwm_ = 0, decelFrom_ = 0;
    bool fullRun_ = false;         // this stretch began on a magnet: worth learning
    bool primed_ = false;          // the wheel already holds a ball up to the chute (NVS)
    uint32_t seekStart_ = 0, seekLeg_ = 0, settleStart_ = 0;
    int seekDir_ = -1;
    const char* jamWhy_ = "";
    int stallPwm_ = 0;
    int seekReach_ = 0, seekPulse_ = 0, seekMiss_ = 0, seekSlips_ = 0;
    int32_t seekNet_ = 0;           // ms driven either way since the search began
    bool seekSeen_ = false;
    uint32_t spanStartMs_ = 0;
    int learnedAdvanceMs_ = 0;

    // last dispense, for apps polling G?
    uint32_t seq_ = 0;
    String lastWho_, lastResult_ = "none";
    String motionResult_ = "idle"; // every motion, separate from the last prize's seq/result
    bool lastForced_ = false;
    uint32_t lastMs_ = 0;

    bool hallActive() const;
    int perSlot() const { return gachamath::passesPerSlot(magnets_, slots_); }
    void startTurn(Job job, int passes);
    void startNudge(int pwm, uint32_t duration);
    int dispensePasses() const { return (primed_ ? drop_ : first_) * perSlot(); }
    void beginRun(uint32_t now);
    void driveRun(uint32_t now);
    void beginVerify(uint32_t now, uint32_t rest);
    void seekMove(uint32_t now, uint32_t duration);
    void startCalibrate();
    void startSpan(uint32_t now);
    void invalidateReference(bool resetHall);
    void resetDefaults();
    void finish(const char* result);
    void motorOff();
    void makeMotor();
    void load();
    void saveCfg();
    void saveCounts();
    String cfgJson() const;
    String statusJson();
};
