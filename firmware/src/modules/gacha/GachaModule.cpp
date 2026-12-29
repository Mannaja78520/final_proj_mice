#include "modules/gacha/GachaModule.h"
#include "core/HwConfig.h"
#include "core/Util.h"
#include <Preferences.h>
#include <stdlib.h>

// Text the person types (event name, item type, who) is stored and echoed in
// JSON: keep it short so an NVS slot and a status push stay small.
static const int TEXT_MAX = 40;

static String clip(const String& s) {
    String t = s;
    t.trim();
    return t.length() > TEXT_MAX ? t.substring(0, TEXT_MAX) : t;
}

void GachaModule::begin() {
    load();
    // GPIO33 has an internal pull-up; 34-39 do not, and need one on the board.
    if (hw.pins.hall >= 0) pinMode(hw.pins.hall, INPUT_PULLUP);
    makeMotor();
    hall_ = gachamath::HallCounter();
}

void GachaModule::makeMotor() {
    if (hw.pins.motorA < 0 || hw.pins.motorB < 0) return;   // no driver wired yet
    const Controller::driver kind = hw.pins.motorPwm >= 0 ? Controller::Drive3pin
                                                          : Controller::Drive2pin;
    motor_ = new Controller(kind, PWM_FREQUENCY, PWM_BITS, false, true,
                            hw.pins.motorPwm, hw.pins.motorA, hw.pins.motorB);
    motor_->spin(0);
}

bool GachaModule::hallActive() const {
    if (hw.pins.hall < 0) return false;
    const bool low = digitalRead(hw.pins.hall) == LOW;
    return activeLow_ ? low : !low;
}

void GachaModule::motorOff() {
    if (motor_) motor_->spin(0);
}

void GachaModule::seekMove(uint32_t now, uint32_t duration) {
    settlePhase_ = SETTLE_CENTER;
    seekSeen_ = false;
    seekLeg_ = duration;
    phaseUntil_ = now + duration;
    if (motor_) motor_->spin(seekDir_ * sign_ * dir_ * centerSpeed_);
}

void GachaModule::startTurn(Job job, int passes) {
    job_ = job;
    if (job == JOB_HOME) posKnown_ = false;
    motionResult_ = "turning";
    want_ = passes < 0 ? -passes : passes;
    sign_ = passes < 0 ? -1 : 1;
    got_ = 0;
    stallPwm_ = 0;
    jamWhy_ = "";
    settlePhase_ = SETTLE_NONE;
    phaseUntil_ = 0;
    startMs_ = lastPassMs_ = millis();
    state_ = job == JOB_HOME ? HOMING : TURNING;
    if (job == JOB_DISPENSE && intakeDwellMs_ > 0) {
        // Give capsule from upper chute time to settle completely into Slot 2 before turning
        settlePhase_ = SETTLE_INTAKE;
        phaseUntil_ = millis() + (uint32_t)intakeDwellMs_;
        motorOff();
    } else {
        beginRun(millis());
    }
}

void GachaModule::startNudge(int pwm, uint32_t duration) {
    job_ = JOB_NUDGE;
    posKnown_ = false;
    motionResult_ = "turning";
    want_ = got_ = 0;
    startMs_ = millis();
    phaseUntil_ = startMs_ + duration;
    state_ = TURNING;
    settlePhase_ = SETTLE_NUDGE;
    if (motor_) motor_->spin(dir_ * pwm);
}

// Travel: ramp up from the creep speed, hold, and ramp down before the last
// magnet. The motor never stops between magnets.
void GachaModule::beginRun(uint32_t now) {
    settlePhase_ = SETTLE_NONE;
    runStart_ = runTick_ = lastPassMs_ = now;
    decelStart_ = area_ = 0;
    fullRun_ = hall_.stable;
    // Starting off the Hall, the holder may have slid back past the magnet it
    // stopped on: that magnet must not count as the next pocket.
    skipNear_ = job_ != JOB_HOME && !hall_.stable && learnedArea_ > 0 && !midPocket_;
    cruise_ = speed_;
    if (job_ == JOB_HOME || !learnedArea_ || (job_ == JOB_DISPENSE && !primed_)) {
        cruise_ = min(speed_, firstSpeed_);
    }
    pwm_ = gachamath::ramp(0, accelMs_, min(centerSpeed_, cruise_), cruise_);
    if (motor_) motor_->spin(sign_ * dir_ * pwm_);
}

void GachaModule::driveRun(uint32_t now) {
    // Count only the duty that turns the holder. A geared motor barely moves
    // below about 2/3 of creep, so plain duty x time would call a slow stretch
    // longer than a fast one and slow down too late on the next fast run.
    const int dead = centerSpeed_ * 2 / 3;
    if (pwm_ > dead) area_ += (uint32_t)(pwm_ - dead) * (now - runTick_);
    runTick_ = now;
    const int creep = min(centerSpeed_, cruise_);
    int pwm = gachamath::ramp(now - runStart_, accelMs_, creep, cruise_);
    if (!decelStart_ && got_ == want_ - 1 && learnedArea_ &&
        (uint64_t)area_ * 100 >= (uint64_t)learnedArea_ * brakeAt_) {
        decelStart_ = now;
        decelFrom_ = pwm;
    }
    if (decelStart_) pwm = gachamath::ramp(now - decelStart_, decelMs_, decelFrom_, creep);
    // A holder resting between magnets may not start at the slow speed.
    const uint32_t quiet = now - lastPassMs_;
    if (quiet >= GACHA_STALL_MS) {
        const int push = min(speed_, cruise_ +
            (int)((quiet - GACHA_STALL_MS) / GACHA_STALL_STEP_MS + 1) * GACHA_STALL_STEP_PWM);
        if (push > pwm) {
            pwm = stallPwm_ = push;
            fullRun_ = false;          // a pushed stretch must not become the learned travel
        }
    }
    if (pwm != pwm_) {
        pwm_ = pwm;
        if (motor_) motor_->spin(sign_ * dir_ * pwm_);
    }
}

// Brake once, let the holder rest, then look at the hall.
void GachaModule::beginVerify(uint32_t now, uint32_t rest) {
    motorOff();
    settlePhase_ = SETTLE_VERIFY;
    phaseUntil_ = now + rest;
}

void GachaModule::startCalibrate() {
    job_ = JOB_CALIB;
    posKnown_ = false;
    motionResult_ = "turning";
    want_ = got_ = 0;
    startMs_ = millis();
    state_ = TURNING;
    settlePhase_ = CALIB_REVERSE;
    phaseUntil_ = startMs_ + GACHA_CALIB_REVERSE_MS;
    if (motor_) motor_->spin(-dir_ * GACHA_CALIB_REVERSE_PWM);
}

void GachaModule::startSpan(uint32_t now) {
    settlePhase_ = CALIB_SPAN;
    spanStartMs_ = now;
    // Wider than twice the largest advance we accept = not a magnet: give up.
    phaseUntil_ = now + 2 * GACHA_ADVANCE_MAX_MS + (uint32_t)debounceMs_;
    if (motor_) motor_->spin(dir_ * centerSpeed_);
}

// Every motion ends here, whatever ended it: the motor is off and a dispense
// leaves a record an app can read back with G? (seq, result, who).
void GachaModule::finish(const char* result) {
    const bool travelling = state_ != IDLE && settlePhase_ == SETTLE_NONE && got_ < want_;
    // Stopped or jammed after leaving its magnet: going forward, the next one is
    // a new pocket. Still looking for the old one (skipNear_): only travel says so.
    if (travelling && !hall_.stable && (!strcmp(result, "stopped") || !strcmp(result, "jam"))) {
        if (sign_ < 0) midPocket_ = false;
        else if (!skipNear_ || (!stallPwm_ && learnedArea_ && (uint64_t)area_ * 2 >= learnedArea_))
            midPocket_ = true;
    }
    if (testing_ && !strcmp(result, "done") && !hall_.stable) result = "jam";
    jamWhy_ = strcmp(result, "jam") || job_ == JOB_CALIB ? ""
            : settlePhase_ != SETTLE_NONE || got_ >= want_ ? "off_magnet"
            : got_ ? "lost_magnet" : "no_magnet";
    motorOff();
    motionResult_ = result;
    settlePhase_ = SETTLE_NONE;
    phaseUntil_ = 0;
    const bool wasDispense = state_ != IDLE && job_ == JOB_DISPENSE;
    const bool moved = state_ != IDLE && (job_ == JOB_DISPENSE || (job_ == JOB_SPIN && sign_ > 0 && stock_ > 0));
    // A stop or jam after the balls already advanced must not turn `first` again.
    if (moved && got_ > 0 && got_ >= (first_ - drop_) * perSlot()) primed_ = true;
    state_ = IDLE;
    if (strcmp(result, "done") != 0) posKnown_ = false;
    if (job_ == JOB_HOME && !strcmp(result, "done")) { pos_ = 0; posKnown_ = hall_.stable; }
    if (wasDispense) {
        lastResult_ = result;
        if (!strcmp(result, "done") || !strcmp(result, "timed")) primed_ = true;
        lastMs_ = millis() - startMs_;
    }
    if (refilled_) primed_ = refilled_ = false;    // refilled while this turn ran
    saveCounts();                             // magnet count + the dispense record

    if (testing_) {
        if (strcmp(result, "done") != 0) testing_ = false;
        else {
            ++testCount_;
            const int ps = perSlot();
            if (testCount_ < testMax_ && ps > 0 && motor_) startTurn(JOB_SPIN, ps);
            else testing_ = false;
        }
    }

    if (draining_) {
        drainCount_++;
        if (strcmp(result, "done") != 0 || !open_ || stock_ == 0 || drainCount_ >= drainMax_) {
            draining_ = false;
        } else {
            const int ps = perSlot();
            if (ps > 0 && motor_) {
                seq_++;
                given_++;
                total_++;
                stock_ = gachamath::stockAfter(stock_);
                lastWho_ = "drain";
                lastForced_ = false;
                lastResult_ = "turning";
                saveCounts();
                startTurn(JOB_DISPENSE, dispensePasses());
            } else {
                draining_ = false;
            }
        }
    }
}

void GachaModule::loop() {
    const uint32_t now = millis();
    const bool arrived = hall_.feed(hallActive(), now, (uint32_t)debounceMs_);
    if (state_ == IDLE) return;
    if (job_ == JOB_CALIB && now - startMs_ >= GACHA_CALIB_MAX_MS) {
        finish("jam"); return;
    }

    if (settlePhase_ != SETTLE_NONE) {
        // One deadline for the whole search, however often it rolls off again:
        // an app stops waiting (wait_s 20) long before 12 slips would end.
        if (want_ > 0 && got_ >= want_ && !hall_.stable &&
            (settlePhase_ == SETTLE_VERIFY || settlePhase_ == SETTLE_CENTER || settlePhase_ == SETTLE_PAUSE) &&
            now - settleStart_ >= (uint32_t)timeoutMs_ + (uint32_t)pauseMs_) {
            finish("jam"); return;
        }
        if (settlePhase_ == CALIB_REVERSE) {
            if ((int32_t)(now - phaseUntil_) >= 0) {
                motorOff(); settlePhase_ = CALIB_REST;
                phaseUntil_ = now + GACHA_CALIB_REST_MS;
            }
            return;
        }
        if (settlePhase_ == CALIB_REST) {
            if ((int32_t)(now - phaseUntil_) >= 0) {
                settlePhase_ = CALIB_FIND;
                phaseUntil_ = now + (uint32_t)timeoutMs_;
                if (motor_) motor_->spin(dir_ * centerSpeed_);
            }
            return;
        }
        // Both phases turn steadily: find the magnet, then time the way across it.
        if (settlePhase_ == CALIB_FIND || settlePhase_ == CALIB_SPAN) {
            const bool spanning = settlePhase_ == CALIB_SPAN;
            if (spanning != (bool)hall_.stable) {
                if (!spanning) { startSpan(now); return; }
                motorOff();
                const uint32_t half = (now - spanStartMs_ + 1) / 2;
                if (!half || half > GACHA_ADVANCE_MAX_MS) { finish("jam"); return; }
                learnedAdvanceMs_ = (int)half;
                settlePhase_ = CALIB_BACK;
                // the magnet was seen to leave one debounce late
                phaseUntil_ = now + half + (uint32_t)debounceMs_;
                if (motor_) motor_->spin(-dir_ * centerSpeed_);
            } else if ((int32_t)(now - phaseUntil_) >= 0) {
                finish("jam");
            }
            return;
        }
        if (settlePhase_ == CALIB_BACK) {
            if ((int32_t)(now - phaseUntil_) >= 0) {
                motorOff(); settlePhase_ = CALIB_VERIFY;
                phaseUntil_ = now + GACHA_CALIB_REST_MS;
            }
            return;
        }
        if (settlePhase_ == CALIB_VERIFY) {
            if ((int32_t)(now - phaseUntil_) >= 0) {
                if (!hall_.stable) finish("jam");
                else { advanceMs_ = learnedAdvanceMs_; saveCfg(); finish("done"); }
            }
            return;
        }
        if (settlePhase_ == SETTLE_NUDGE) {
            if ((int32_t)(now - phaseUntil_) >= 0) finish("done");
            return;
        }
        if (settlePhase_ == SETTLE_INTAKE) {
            // Intake dwell: wait for gravity feed to drop capsule cleanly into Slot 2 before turning
            if ((int32_t)(now - phaseUntil_) >= 0) {
                beginRun(now);
            }
            return;
        }

        if (settlePhase_ == SETTLE_ROCK_FWD) {
            // Phase 1: Forward overshoot past drop lip (slowly)
            if ((int32_t)(now - phaseUntil_) >= 0) {
                if (returnMs_ > 0) {
                    settlePhase_ = SETTLE_ROCK_BACK;
                    phaseUntil_ = now + (uint32_t)returnMs_;
                    const int rSpeed = returnSpeed_ > 0 ? returnSpeed_ : 360;
                    if (motor_) motor_->spin(-sign_ * dir_ * rSpeed); // reverse rock past magnet to other side
                } else {
                    seekDir_ = -1;
                    beginVerify(now, GACHA_CENTER_WAIT_MS);
                }
            }
            return;
        }

        if (settlePhase_ == SETTLE_ROCK_BACK) {
            // Phase 2: Reverse rock past magnet to the other side to agitate prize
            if ((int32_t)(now - phaseUntil_) >= 0) {
                seekDir_ = returnMs_ > overshootMs_ ? 1 : -1;   // which side the magnet is now
                beginVerify(now, GACHA_CENTER_WAIT_MS + GACHA_REVERSE_REST_MS);
            }
            return;
        }

        if (settlePhase_ == SETTLE_CENTER) {
            // Stop on the first raw sample: waiting for the debounce carries
            // a fast holder past a narrow magnet (bench 2026-12-24).
            if (hall_.raw) {
                seekNet_ += seekDir_ * (int32_t)(now - (phaseUntil_ - seekLeg_));
                seekSeen_ = true;
                beginVerify(now, seekPulse_ ? GACHA_SEEK_REST_MS : GACHA_CENTER_WAIT_MS);
            } else if (now - seekStart_ >= (uint32_t)timeoutMs_) {
                finish("jam");
            } else if ((int32_t)(now - phaseUntil_) >= 0) {
                seekNet_ += seekDir_ * (int32_t)seekLeg_;
                if (seekPulse_) {
                    beginVerify(now, GACHA_SEEK_REST_MS);
                } else {             // not seen: the other side, a step further
                    seekDir_ = -seekDir_;
                    seekReach_ = min(seekMs_, seekReach_ + (seekMs_ + 3) / 4);
                    seekMove(now, (uint32_t)abs(seekDir_ * seekReach_ - (int)seekNet_));
                }
            }
            return;
        }

        if (settlePhase_ == SETTLE_ADVANCE) {
            if ((int32_t)(now - phaseUntil_) >= 0) beginVerify(now, GACHA_CENTER_WAIT_MS);
            return;
        }
        if (settlePhase_ == SETTLE_VERIFY) {
            if ((int32_t)(now - phaseUntil_) >= 0) {
                if (!hall_.stable) {
                    if (!seekStart_) {
                        seekStart_ = now;
                        seekNet_ = 0; seekPulse_ = 0; seekMiss_ = 0;
                        seekReach_ = (seekMs_ + 3) / 4;
                        seekMove(now, (uint32_t)seekReach_);
                        return;
                    }
                    if (now - seekStart_ >= (uint32_t)timeoutMs_) { finish("jam"); return; }
                    if (seekSeen_) {            // ran past it: come back in shorter pulses
                        ++seekSlips_;
                        seekPulse_ = seekPulse_ ? max(GACHA_SEEK_PULSE_MIN_MS, seekPulse_ / 2)
                                                : GACHA_SEEK_PULSE_MS;
                        seekDir_ = -seekDir_;
                        seekMiss_ = 0;
                    } else if (seekPulse_) {
                        // too short to move it: longer. Never wander to the next pocket.
                        if (++seekMiss_ % 4 == 0)
                            seekPulse_ = min(GACHA_SEEK_PULSE_MAX_MS, seekPulse_ + seekPulse_ / 2);
                        if (seekDir_ * seekNet_ >= seekMs_) seekDir_ = -seekDir_;
                    }
                    seekMove(now, seekPulse_ ? (uint32_t)seekPulse_ : (uint32_t)seekReach_);
                } else if (pauseMs_ > 0) {
                    settlePhase_ = SETTLE_PAUSE;
                    phaseUntil_ = now + (uint32_t)pauseMs_;
                } else finish("done");
            }
            return;
        }
        if (settlePhase_ == SETTLE_PAUSE) {
            // Stationary hold after debounced Hall was verified at rest.
            motorOff();
            if (!hall_.stable && seekSlips_ < GACHA_SEEK_MAX_SLIPS) {
                // Rolled off the magnet after the check: go and get it again.
                ++seekSlips_;
                seekStart_ = 0; seekSeen_ = false;
                seekDir_ = -1;
                beginVerify(now, 0);
            } else if (!hall_.stable) {
                finish("jam");
            } else if ((int32_t)(now - phaseUntil_) >= 0) {
                settlePhase_ = SETTLE_NONE;
                finish("done");
            }
            return;
        }
    }

    if (arrived && skipNear_) {
        skipNear_ = false;
        // Less than half a pocket of travel: this is the old magnet again.
        if ((uint64_t)area_ * 2 < learnedArea_) {
            area_ = decelStart_ = 0;
            fullRun_ = true;
            lastPassMs_ = now;
            return;
        }
    }
    if (arrived) {
        hits_++;
        got_++;
        lastPassMs_ = now;
        const int ps = perSlot();
        if (ps > 0 && got_ % ps == 0) pos_ = ((pos_ + sign_) % slots_ + slots_) % slots_;
        if (fullRun_ && area_) learnedArea_ = area_;
        fullRun_ = true;
        area_ = 0;
        midPocket_ = false;
        if (got_ >= want_) {
            settleStart_ = now;
            seekStart_ = 0;
            seekSlips_ = 0;
            seekDir_ = -1;
            const uint32_t hold = (uint32_t)settleMs_ + (uint32_t)advanceMs_;
            if (overshootMs_ > 0) {             // optional shake, off by default
                settlePhase_ = SETTLE_ROCK_FWD;
                phaseUntil_ = now + (uint32_t)overshootMs_;
                if (motor_) motor_->spin(sign_ * dir_ * overshootSpeed_);
            } else if (returnMs_ > 0) {
                settlePhase_ = SETTLE_ROCK_BACK;
                phaseUntil_ = now + (uint32_t)returnMs_;
                if (motor_) motor_->spin(-sign_ * dir_ * returnSpeed_);
            } else if (hold) {
                settlePhase_ = SETTLE_ADVANCE;
                phaseUntil_ = now + hold;
                if (motor_) motor_->spin(sign_ * dir_ * min(centerSpeed_, cruise_));
            } else {
                beginVerify(now, GACHA_CENTER_WAIT_MS);
            }
            return;
        }
    }

    // Timed slot fallback if hall sensor is disconnected / broken
    if (fallbackSlotMs_ > 0 && (now - lastPassMs_ >= (uint32_t)fallbackSlotMs_)) {
        hits_++;
        got_++;
        lastPassMs_ = now;
        const int ps = perSlot();
        if (ps > 0 && got_ % ps == 0) pos_ = ((pos_ + sign_) % slots_ + slots_) % slots_;
        if (got_ >= want_) {
            motorOff();
            finish("timed"); // estimated travel, never a sensor-confirmed position
            return;
        }
    }

    if (now - lastPassMs_ > (uint32_t)timeoutMs_) finish("jam");
    else driveRun(now);
}

void GachaModule::invalidateReference(bool resetHall) {
    pos_ = 0;
    posKnown_ = false;
    if (resetHall) hall_ = gachamath::HallCounter();
}

void GachaModule::resetDefaults() {
    magnets_ = GACHA_MAGNETS; slots_ = GACHA_SLOTS; drop_ = GACHA_DROP_SLOTS;
    intakeDwellMs_ = GACHA_INTAKE_DWELL_MS;
    speed_ = GACHA_SPEED; dir_ = 1; timeoutMs_ = GACHA_SLOT_TIMEOUT_MS;
    debounceMs_ = GACHA_DEBOUNCE_MS; settleMs_ = GACHA_SETTLE_MS;
    overshootMs_ = GACHA_OVERSHOOT_MS; overshootSpeed_ = GACHA_OVERSHOOT_SPEED;
    returnMs_ = GACHA_RETURN_MS; returnSpeed_ = GACHA_RETURN_SPEED;
    centerSpeed_ = GACHA_CENTER_SPEED; pauseMs_ = GACHA_PAUSE_MS;
    advanceMs_ = GACHA_CENTER_ADVANCE_MS;
    first_ = GACHA_FIRST_SLOTS; firstSpeed_ = GACHA_FIRST_SPEED;
    accelMs_ = GACHA_ACCEL_MS; decelMs_ = GACHA_DECEL_MS;
    brakeAt_ = GACHA_BRAKE_AT_PCT; seekMs_ = GACHA_SEEK_MS;
    learnedArea_ = 0;
    fallbackSlotMs_ = GACHA_FALLBACK_SLOT_MS; activeLow_ = GACHA_HALL_ACTIVE_LOW;
    invalidateReference(true);
}

bool GachaModule::handleCommand(String argv[], int argc, String& reply) {
    String& cmd = argv[0];   // already uppercased by the router

    if (cmd == "G?") { reply = statusJson(); return true; }
    if (cmd == "GCFG?") { reply = cfgJson(); return true; }

    if (cmd == "GNUDGE") {
        if (argc < 3) { reply = "ERR GNUDGE <pwm> <ms>"; return true; }
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        if (!motor_) { reply = "ERR no motor pins (PIN motor_a / motor_b)"; return true; }
        if (!argv[1].length() || !argv[2].length()) { reply = "ERR GNUDGE <pwm> <ms>"; return true; }
        char *pwmEnd, *msEnd;
        const long pwm = strtol(argv[1].c_str(), &pwmEnd, 10);
        const long ms = strtol(argv[2].c_str(), &msEnd, 10);
        if (pwmEnd == argv[1].c_str() || *pwmEnd || pwm == 0 || pwm < -PWM_Max || pwm > PWM_Max) {
            reply = "ERR pwm nonzero within motor range"; return true;
        }
        if (msEnd == argv[2].c_str() || *msEnd || ms < 1 || ms > GACHA_NUDGE_MAX_MS) {
            reply = "ERR ms outside nudge limit"; return true;
        }
        startNudge((int)pwm, (uint32_t)ms);
        reply = "OK nudging";  // poll G?; never hold the router lock while moving
        return true;
    }

    // GCALIB: bounded Hall-span estimate; no claim to measure capsule mass.
    if (cmd == "GCALIB") {
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        if (!motor_) { reply = "ERR no motor pins"; return true; }
        startCalibrate();
        reply = "OK calibrating";
        return true;
    }

    // GTEST counts pockets like GSPIN; completion alone is not physical alignment proof.
    if (cmd == "GTEST") {
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        if (!motor_) { reply = "ERR no motor pins"; return true; }
        const int ps = perSlot();
        if (ps == 0) { reply = "ERR invalid magnet/pocket layout"; return true; }
        long count = 1;
        if (argc > 1) {
            if (!argv[1].length()) { reply = "ERR pocket count"; return true; }
            char* end;
            count = strtol(argv[1].c_str(), &end, 10);
            if (end == argv[1].c_str() || *end) { reply = "ERR pocket count"; return true; }
        }
        if (count < 1 || count > GACHA_MAX_PASSES / ps) { reply = "ERR pocket count outside test limit"; return true; }
        draining_ = false;
        testing_ = true; testMax_ = (int)count; testCount_ = 0;
        startTurn(JOB_SPIN, ps);
        reply = "OK testing";
        return true;
    }

    // GDRAIN [<max>]: Continuously dispense prizes until empty, max reached, or STOP
    if (cmd == "GDRAIN") {
        const char* no = gachamath::refusal(state_ != IDLE, open_, stock_, false);
        if (no) { reply = String("ERR ") + no; return true; }
        if (!motor_) { reply = "ERR no motor pins"; return true; }
        long maxCount = stock_;
        if (argc > 1) {
            if (!argv[1].length()) { reply = "ERR drain limit"; return true; }
            char* end;
            maxCount = strtol(argv[1].c_str(), &end, 10);
            if (end == argv[1].c_str() || *end) { reply = "ERR drain limit"; return true; }
        } else if (stock_ < 0) { reply = "ERR set stock or give an explicit drain limit"; return true; }
        if (maxCount < 1 || maxCount > GACHA_DRAIN_MAX) { reply = "ERR drain limit outside range"; return true; }
        const int ps = perSlot();
        if (ps == 0) { reply = "ERR magnets must be a multiple of pockets"; return true; }
        draining_ = true;
        testing_ = false;
        drainMax_ = (int)maxCount;
        drainCount_ = 0;
        seq_++; given_++; total_++;
        stock_ = gachamath::stockAfter(stock_);
        lastWho_ = "drain"; lastForced_ = false; lastResult_ = "turning";
        saveCounts();
        startTurn(JOB_DISPENSE, dispensePasses());
        reply = "OK drain started";
        return true;
    }

    if (cmd == "STOP") {
        draining_ = false;
        testing_ = false;
        const bool moving = state_ != IDLE;
        if (moving) finish("stopped");
        else motorOff();
        reply = moving ? "OK stopped" : "OK already stopped";
        return true;
    }

    // GSPIN <n> [MAG]: n pockets (or n magnets with MAG), negative = backwards.
    // A test tool: it never touches stock or the dispense count.
    if (cmd == "GSPIN") {
        if (argc < 2) { reply = "ERR GSPIN <pockets> [MAG]"; return true; }
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        if (!argv[1].length()) { reply = "ERR spin count"; return true; }
        char* end;
        const long n = strtol(argv[1].c_str(), &end, 10);
        if (end == argv[1].c_str() || *end) { reply = "ERR spin count"; return true; }
        const bool mag = argc >= 3 && argv[2].equalsIgnoreCase("MAG");
        const int ps = perSlot();
        if (!mag && ps == 0) { reply = "ERR magnets must be a multiple of pockets"; return true; }
        const int unit = mag ? 1 : ps;
        if (n == 0 || n > GACHA_MAX_PASSES / unit || n < -GACHA_MAX_PASSES / unit) { reply = "ERR 1-100 either way"; return true; }
        const int passes = (int)n * unit;
        if (!motor_) { reply = "ERR no motor pins (PIN motor_a / motor_b)"; return true; }
        testing_ = draining_ = false;
        startTurn(JOB_SPIN, passes);
        reply = "OK turning " + String(passes) + " magnet(s)";
        return true;
    }

    // GHOME: turn to the next magnet so a pocket sits at the receive position.
    if (cmd == "GHOME") {
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        if (hall_.stable) {
            job_ = JOB_HOME; motionResult_ = "done";
            pos_ = 0; posKnown_ = true; reply = "OK already at a magnet"; return true;
        }
        if (!motor_) { reply = "ERR no motor pins (PIN motor_a / motor_b)"; return true; }
        startTurn(JOB_HOME, 1);
        reply = "OK finding the next magnet";
        return true;
    }

    // GDISPENSE [FORCE] [who...]: the prize falls. FORCE is the admin's extra
    // item (event closed or stock says empty) and is still counted.
    if (cmd == "GDISPENSE") {
        int at = 1;
        const bool force = argc > 1 && argv[1].equalsIgnoreCase("FORCE");
        if (force) at = 2;
        const char* no = gachamath::refusal(state_ != IDLE, open_, stock_, force);
        if (no) { reply = String("ERR ") + no; return true; }
        const int ps = perSlot();
        if (ps == 0) { reply = "ERR magnets must be a multiple of pockets"; return true; }
        if (!motor_) { reply = "ERR no motor pins (PIN motor_a / motor_b)"; return true; }
        seq_++;
        given_++;
        total_++;
        if (force) forced_++;
        stock_ = gachamath::stockAfter(stock_);
        lastWho_ = at < argc ? clip(Util::joinFrom(argv, argc, at)) : String("");
        lastForced_ = force;
        lastResult_ = "turning";
        saveCounts();
        startTurn(JOB_DISPENSE, dispensePasses());
        reply = "OK dispensing seq=" + String(seq_) + " stock=" + String(stock_);
        return true;
    }

    if (cmd == "GSTOCK") {
        if (argc < 2) { reply = "ERR GSTOCK <n>|ADD <n>|OFF"; return true; }
        if (argv[1].equalsIgnoreCase("OFF")) { stock_ = -1; saveCounts(); reply = "OK stock not counted"; return true; }
        const bool add = argv[1].equalsIgnoreCase("ADD");
        if (add && argc < 3) { reply = "ERR GSTOCK ADD <n>"; return true; }
        const int n = (add ? argv[2] : argv[1]).toInt();
        if (n < 0 || n > 9999) { reply = "ERR 0-9999"; return true; }
        const bool wasEmpty = stock_ == 0;
        if (add) { stock_ = (stock_ < 0 ? 0 : stock_) + n; loaded_ += n; }
        else { stock_ = n; loaded_ = n; }
        if (wasEmpty || stock_ == 0) {             // the wheel holds no ball on the way
            primed_ = false;
            refilled_ = state_ != IDLE;
        }
        saveCounts();
        reply = "OK stock=" + String(stock_);
        return true;
    }

    if (cmd == "GEVENT") {
        if (argc < 2) { reply = "ERR GEVENT NAME <text>|OPEN|CLOSE|RESET"; return true; }
        String a = argv[1];
        a.toUpperCase();
        if (a == "NAME") {
            event_ = argc > 2 ? clip(Util::joinFrom(argv, argc, 2)) : String("");
            saveCfg();
            reply = "OK event \"" + event_ + "\"";
        } else if (a == "OPEN" || a == "CLOSE") {
            open_ = a == "OPEN";
            saveCfg();
            reply = open_ ? "OK event open" : "OK event closed";
        } else if (a == "RESET") {      // a new event: this event's counts start over
            given_ = forced_ = loaded_ = 0;
            seq_ = 0;
            lastResult_ = "none";
            lastWho_ = "";
            saveCounts();      // the wheel stays loaded: GPRIME RESET empties it
            reply = "OK event counts cleared";
        } else reply = "ERR GEVENT NAME <text>|OPEN|CLOSE|RESET";
        return true;
    }

    if (cmd == "GITEM") {
        item_ = argc > 1 ? clip(Util::joinFrom(argv, argc, 1)) : String("");
        saveCfg();
        reply = "OK item \"" + item_ + "\"";
        return true;
    }

    // GPRIME RESET: the wheel is empty again, so the next dispense is a first one.
    if (cmd == "GPRIME") {
        if (argc < 2 || !argv[1].equalsIgnoreCase("RESET")) { reply = "ERR GPRIME RESET"; return true; }
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        primed_ = false;
        saveCounts();
        reply = "OK next dispense is the first one";
        return true;
    }

    if (cmd == "GCOUNT") {
        if (argc < 2 || !argv[1].equalsIgnoreCase("RESET")) { reply = "ERR GCOUNT RESET"; return true; }
        hits_ = total_ = 0;
        saveCounts();
        reply = "OK lifetime counts cleared";
        return true;
    }

    if (cmd == "GCFG") {
        if (argc == 2 && argv[1].equalsIgnoreCase("CLEAR")) {
            if (state_ != IDLE) { reply = "ERR busy"; return true; }
            Preferences p;
            if (p.begin("gacha", false)) { p.remove("cfg"); p.end(); }
            resetDefaults();
            saveCfg();
            saveCounts();   // the learned pocket length lives with the counts
            reply = "OK settings back to defaults";
            return true;
        }
        if (argc < 3) { reply = "ERR GCFG <key> <value>|CLEAR"; return true; }
        if (state_ != IDLE) { reply = "ERR busy"; return true; }
        String k = argv[1];
        k.toLowerCase();
        const int v = argv[2].toInt();
        // [key, field, min, max]: one table, so a new setting is one line.
        struct Num { const char* key; int* field; int lo, hi; };
        int low = activeLow_ ? 1 : 0;
        const Num nums[] = {
            {"magnets", &magnets_, 1, 64}, {"slots", &slots_, 1, 64}, {"drop", &drop_, 1, 64},
            {"intake", &intakeDwellMs_, 0, 5000},
            {"speed", &speed_, 50, PWM_Max}, {"dir", &dir_, -1, 1},
            {"timeout", &timeoutMs_, 200, 60000}, {"debounce", &debounceMs_, 0, 200},
            {"settle", &settleMs_, 0, 2000}, {"active_low", &low, 0, 1},
            {"overshoot", &overshootMs_, 0, 3000}, {"overshoot_speed", &overshootSpeed_, 50, PWM_Max},
            {"return", &returnMs_, 0, 3000}, {"return_speed", &returnSpeed_, 50, PWM_Max},
            {"center_speed", &centerSpeed_, 50, PWM_Max},
            {"advance", &advanceMs_, 0, GACHA_ADVANCE_MAX_MS},
            {"first", &first_, 1, 64}, {"first_speed", &firstSpeed_, 50, PWM_Max},
            {"accel", &accelMs_, 0, 3000}, {"decel", &decelMs_, 0, 3000},
            {"brake_at", &brakeAt_, 0, 100}, {"seek", &seekMs_, 50, 5000},
            {"pause", &pauseMs_, 0, 30000}, {"fallback", &fallbackSlotMs_, 0, 5000},
        };
        for (const Num& n : nums) {
            if (k != n.key) continue;
            if (v < n.lo || v > n.hi || (k == "dir" && v == 0)) {
                reply = "ERR " + k + " " + String(n.lo) + "-" + String(n.hi);
                return true;
            }
            const int old = *n.field;
            *n.field = v;
            if (perSlot() == 0) {           // 6 magnets on 4 pockets cannot be counted
                *n.field = old;
                reply = "ERR magnets must be a multiple of pockets";
                return true;
            }
            const bool referenceChanged = old != v &&
                (k == "magnets" || k == "slots" || k == "dir" || k == "active_low");
            const bool polarityChanged = activeLow_ != (low != 0);
            activeLow_ = low != 0;
            if (referenceChanged) invalidateReference(polarityChanged);
            // The pocket length is measured in duty above the dead zone: a new
            // wheel or creep speed makes the old measure wrong.
            if (referenceChanged || (old != v && k == "center_speed")) {
                learnedArea_ = 0;
                saveCounts();
            }
            saveCfg();
            reply = "OK " + k + "=" + String(v);
            return true;
        }
        reply = "ERR key magnets slots drop intake speed dir timeout debounce settle active_low overshoot overshoot_speed return return_speed center_speed advance first first_speed accel decel brake_at seek pause fallback";
        return true;
    }
    return false;
}

String GachaModule::cfgJson() const {
    JsonDocument d;
    d["magnets"] = magnets_; d["slots"] = slots_; d["drop"] = drop_;
    d["intake"] = intakeDwellMs_;
    d["speed"] = speed_; d["dir"] = dir_; d["timeout"] = timeoutMs_;
    d["debounce"] = debounceMs_; d["settle"] = settleMs_; d["active_low"] = activeLow_ ? 1 : 0;
    d["overshoot"] = overshootMs_; d["overshoot_speed"] = overshootSpeed_;
    d["return"] = returnMs_; d["return_speed"] = returnSpeed_;
    d["center_speed"] = centerSpeed_; d["pause"] = pauseMs_;
    d["advance"] = advanceMs_;
    d["fallback"] = fallbackSlotMs_;
    d["first"] = first_; d["first_speed"] = firstSpeed_;
    d["accel"] = accelMs_; d["decel"] = decelMs_;
    d["brake_at"] = brakeAt_; d["seek"] = seekMs_;
    d["per_slot"] = perSlot();
    String out;
    serializeJson(d, out);
    return out;
}

String GachaModule::statusJson() {
    JsonDocument d;
    status(d.to<JsonObject>());
    String out;
    serializeJson(d, out);
    return out;
}

void GachaModule::status(JsonObject o) {
    o["state"] = state_ == IDLE ? "idle" : (state_ == HOMING ? "homing" : (job_ == JOB_DISPENSE ? "dispensing" : "turning"));
    o["motion_result"] = motionResult_;
    o["at_hall"] = hall_.stable;
    o["hall_raw"] = hallActive();
    o["hits"] = hits_;
    o["jam_why"] = jamWhy_;         // "" | no_magnet | lost_magnet | off_magnet
    o["stall_pwm"] = stallPwm_;     // highest push this turn, 0 = none was needed
    o["seek_slips"] = seekSlips_;   // times the last search ran past the magnet
    o["pos"] = pos_;
    o["pos_known"] = posKnown_;
    o["primed"] = primed_;          // false = the next dispense is the slow first one
    o["item"] = item_;
    o["event"] = event_;
    o["open"] = open_;
    o["stock"] = stock_;
    o["empty"] = stock_ == 0;
    o["loaded"] = loaded_;
    o["given"] = given_;
    o["forced"] = forced_;
    o["total"] = total_;
    o["draining"] = draining_;
    o["testing"] = testing_;
    o["test_done"] = testCount_;
    o["test_total"] = testMax_;
    JsonObject last = o["last"].to<JsonObject>();
    last["seq"] = seq_;
    last["result"] = lastResult_;
    last["who"] = lastWho_;
    last["forced"] = lastForced_;
    last["ms"] = lastMs_;
    if (state_ != IDLE) {
        const uint32_t now = millis();
        o["phase_ms_left"] = (int32_t)(phaseUntil_ - now) > 0 ? phaseUntil_ - now : 0;
        o["want"] = want_;
        o["got"] = got_;
        if (settlePhase_ == SETTLE_INTAKE) o["phase"] = "intake";
        else if (settlePhase_ == SETTLE_ROCK_FWD) o["phase"] = "rock_fwd";
        else if (settlePhase_ == SETTLE_ROCK_BACK) o["phase"] = "rock_back";
        else if (settlePhase_ == SETTLE_CENTER) o["phase"] = "center";
        else if (settlePhase_ == SETTLE_ADVANCE) o["phase"] = "advance";
        else if (settlePhase_ == SETTLE_VERIFY) o["phase"] = "verify";
        else if (settlePhase_ == SETTLE_PAUSE) o["phase"] = "pause";
        else if (settlePhase_ == SETTLE_NUDGE) o["phase"] = "nudge";
        else if (job_ == JOB_CALIB) o["phase"] = "calibrating";
        else o["phase"] = "turning";
    }
    JsonDocument cfg;
    deserializeJson(cfg, cfgJson());
    o["cfg"] = cfg.as<JsonObject>();
    o["motor"] = motor_ != nullptr;
}

void GachaModule::addCapabilities(JsonArray caps) {
    caps.add("dispense");   // the prize dispenser card
}

void GachaModule::saveCfg() {
    Preferences p;
    if (!p.begin("gacha", false)) return;
    JsonDocument d;
    deserializeJson(d, cfgJson());
    d.remove("per_slot");
    d["item"] = item_;
    d["event"] = event_;
    d["open"] = open_;
    String s;
    serializeJson(d, s);
    p.putString("cfg", s);
    p.end();
}

// Counts change on every dispense: their own small key, so a busy event
// rewrites a few bytes and not the settings.
void GachaModule::saveCounts() {
    Preferences p;
    if (!p.begin("gacha", false)) return;
    p.putInt("stock", stock_);
    p.putInt("loaded", loaded_);
    p.putInt("given", given_);
    p.putInt("forced", forced_);
    p.putUInt("total", total_);
    p.putUInt("hits", hits_);
    p.putUInt("seq", seq_);
    p.putBool("primed", primed_);
    p.putBool("mid", midPocket_);
    p.putUInt("area", learnedArea_);
    p.end();
}

void GachaModule::load() {
    Preferences p;
    if (!p.begin("gacha", true)) return;
    JsonDocument d;
    if (!deserializeJson(d, p.getString("cfg", "{}"))) {
        magnets_ = d["magnets"] | magnets_;
        slots_ = d["slots"] | slots_;
        drop_ = d["drop"] | drop_;
        intakeDwellMs_ = d["intake"] | intakeDwellMs_;
        speed_ = d["speed"] | speed_;
        dir_ = (d["dir"] | dir_) < 0 ? -1 : 1;
        timeoutMs_ = d["timeout"] | timeoutMs_;
        debounceMs_ = d["debounce"] | debounceMs_;
        settleMs_ = d["settle"] | settleMs_;
        overshootMs_ = d["overshoot"] | overshootMs_;
        overshootSpeed_ = d["overshoot_speed"] | overshootSpeed_;
        returnMs_ = d["return"] | returnMs_;
        returnSpeed_ = d["return_speed"] | returnSpeed_;
        centerSpeed_ = d["center_speed"] | centerSpeed_;
        advanceMs_ = d["advance"] | advanceMs_;
        if (advanceMs_ < 0 || advanceMs_ > GACHA_ADVANCE_MAX_MS) advanceMs_ = GACHA_CENTER_ADVANCE_MS;
        pauseMs_ = d["pause"] | pauseMs_;
        fallbackSlotMs_ = d["fallback"] | fallbackSlotMs_;
        first_ = d["first"] | first_;
        firstSpeed_ = d["first_speed"] | firstSpeed_;
        accelMs_ = d["accel"] | accelMs_;
        decelMs_ = d["decel"] | decelMs_;
        brakeAt_ = d["brake_at"] | brakeAt_;
        seekMs_ = d["seek"] | seekMs_;
        activeLow_ = (d["active_low"] | (activeLow_ ? 1 : 0)) != 0;
        item_ = (const char*)(d["item"] | "");
        event_ = (const char*)(d["event"] | "");
        open_ = d["open"] | open_;
        if (perSlot() == 0) { magnets_ = GACHA_MAGNETS; slots_ = GACHA_SLOTS; }
    }
    stock_ = p.getInt("stock", -1);
    loaded_ = p.getInt("loaded", 0);
    given_ = p.getInt("given", 0);
    forced_ = p.getInt("forced", 0);
    total_ = p.getUInt("total", 0);
    hits_ = p.getUInt("hits", 0);
    seq_ = p.getUInt("seq", 0);
    // Firmware before "primed": a machine that has given prizes is still loaded.
    primed_ = p.getBool("primed", total_ > 0 && stock_ != 0);
    midPocket_ = p.getBool("mid", false);
    learnedArea_ = p.getUInt("area", 0);
    p.end();
}
