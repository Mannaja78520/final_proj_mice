#pragma once
#include <stdint.h>
// The dispenser's counting, with no Arduino in it, so `pio test -e native`
// runs it on the PC (test/test_logic) and the QC fake module counts the
// same way (qc/lib/fake_serial.py).

namespace gachamath {

// Magnet passes per pocket. 4 magnets on 4 pockets = 1 (user 2026-10-22);
// 8 magnets on 4 pockets later = 2. 0 = a layout that cannot work.
inline int passesPerSlot(int magnets, int slots) {
    if (magnets < 1 || slots < 1 || magnets % slots) return 0;
    return magnets / slots;
}

// One hall sensor, debounced. A magnet ARRIVING (inactive -> active, held
// for debounceMs) is one pass. Starting ON a magnet counts nothing: the
// holder rests at the receive position with its magnet over the sensor, and
// leaving it is not an arrival.
struct HallCounter {
    bool stable = false;        // debounced state: true = magnet over the sensor
    bool raw = false;
    uint32_t rawSince = 0;
    bool primed = false;

    // Feed the sensor every loop. Returns true on the tick a pass is counted.
    bool feed(bool active, uint32_t nowMs, uint32_t debounceMs) {
        if (!primed) { primed = true; stable = raw = active; rawSince = nowMs; return false; }
        if (active != raw) { raw = active; rawSince = nowMs; }
        if (raw != stable && nowMs - rawSince >= debounceMs) {
            stable = raw;
            return stable;      // only the arrival counts
        }
        return false;
    }
};

// Speed ramp: `from` at elapsed 0, `to` from durationMs on. Only the hall, so
// every speed change is by time (user 2026-12-24: no more stop-stop-stop).
inline int ramp(uint32_t elapsedMs, uint32_t durationMs, int from, int to) {
    if (!durationMs || elapsedMs >= durationMs) return to;
    return from + (int)((int64_t)(to - from) * elapsedMs / durationMs);
}

// Nonblocking centering clock (GCALIB). The caller supplies debounced Hall and applies
// the requested motor state. A missing sensor must end as a fault, not a
// successful pocket; unsigned elapsed time also works across millis() wrap.
struct CenterMotion {
    enum Result { REST, PULSE, AT_HALL, TIMED_OUT };
    uint32_t started = 0, changed = 0, timeout = 0;
    uint32_t pulseMs = 0, restMs = 0, waitMs = 0;
    uint32_t pulses = 0, maxPulses = 0;
    bool active = false, pulsing = false, first = true;

    void begin(uint32_t now, uint32_t limit, uint32_t pulse,
               uint32_t rest, uint32_t wait, uint32_t budget = 0) {
        started = changed = now;
        timeout = limit; pulseMs = pulse; restMs = rest; waitMs = wait;
        active = true; pulsing = false; first = true;
        pulses = 0; maxPulses = budget;
    }
    void cancel() { active = pulsing = false; }
    Result tick(bool atHall, uint32_t now) {
        if (!active) return REST;
        if (now - started >= timeout) { cancel(); return TIMED_OUT; }
        if (now - started < waitMs) return REST;
        if (atHall) { cancel(); return AT_HALL; }
        const uint32_t interval = pulsing ? pulseMs : (first ? waitMs : restMs);
        if (now - changed >= interval) {
            if (!pulsing && maxPulses && pulses >= maxPulses) { cancel(); return TIMED_OUT; }
            pulsing = !pulsing;
            if (pulsing) ++pulses;
            first = false;
            changed = now;
        }
        return pulsing ? PULSE : REST;
    }
};

// Stock after one dispense. -1 = not counted (never runs out).
inline int stockAfter(int stock) { return stock < 0 ? -1 : (stock > 0 ? stock - 1 : 0); }

// Why a dispense is refused, or nullptr when it may go. FORCE (admin) skips
// "closed" and "empty" - the item still counts - but never "busy".
inline const char* refusal(bool busy, bool open, int stock, bool force) {
    if (busy) return "busy";
    if (force) return nullptr;
    if (!open) return "event closed";
    if (stock == 0) return "empty";
    return nullptr;
}

}  // namespace gachamath
