#ifndef ESP32_HARDWARE_GACHA_MODULE_H
#define ESP32_HARDWARE_GACHA_MODULE_H

    // ================= GACHA module (prize dispenser) =================
    // A holder with GACHA_SLOTS pockets turns on one motor. One hall sensor
    // sits at the RECEIVE position (the item comes in from the back there and
    // does not fall yet); a magnet under every pocket passes it. Turning
    // GACHA_DROP_SLOTS pockets on from the receive position lets the item fall.
    // Everything below is a power-on default only: GCFG changes it from the
    // module page and stores it in the board's NVS (user 2026-10-22: 4 magnets
    // = all 4 pockets today, more pockets later).
    // No SD card on this module (user 2026-10-22); the core still runs without one.

    // Motor driver: 2-pin H-bridge (IN_A/IN_B, PWM on both) by default.
    // GPIO33 is the hall, so the lift's motor pins (33/32) cannot be reused.
    #define GACHA_MOTOR_IN_A       25
    #define GACHA_MOTOR_IN_B       26
    #define GACHA_MOTOR_PWM        -1     // 3-pin drivers (EN + IN1/IN2) set this
    #define GACHA_HALL_PIN         33     // user 2026-10-22; ADC1 pin with an internal pull-up
    #define GACHA_HALL_ACTIVE_LOW  1      // A3144/US1881 pull LOW when a magnet is over them

    #define GACHA_MAGNETS          4      // magnets around the holder (one turn)
    #define GACHA_SLOTS            4      // pockets; magnets must be a multiple of this
    #define GACHA_DROP_SLOTS       1      // pockets per dispense once the wheel is primed
    #define GACHA_FIRST_SLOTS      2      // pockets for the FIRST dispense: the ball is not at the chute yet
    #define GACHA_FIRST_SPEED      320    // slow, so the empty pocket can take the ball; also used until a run is learned
    #define GACHA_ACCEL_MS         300    // ramp from creep speed up to travel speed
    #define GACHA_DECEL_MS         250    // ramp back down before the last magnet
    #define GACHA_BRAKE_AT_PCT     70     // start slowing at this % of the learned travel between magnets
    #define GACHA_STALL_MS        2500    // no magnet this long while travelling: push harder, never above speed
    #define GACHA_STALL_STEP_MS    300
    #define GACHA_STALL_STEP_PWM    45
    #define GACHA_SEEK_MS          800    // furthest the search goes to each side of where it stopped
    #define GACHA_SEEK_PULSE_MS     60    // after running past the magnet: first pulse, halved each time again
    #define GACHA_SEEK_PULSE_MIN_MS 15
    #define GACHA_SEEK_PULSE_MAX_MS 150   // it grows to this when a pulse does not reach the magnet
    #define GACHA_SEEK_REST_MS     100    // stand still between pulses
    #define GACHA_SEEK_MAX_SLIPS    12    // rolled off the magnet this often = give up
    #define GACHA_INTAKE_DWELL_MS  300    // dwell time at receive position before rotating to let gravity feed capsule (ms)
    #define GACHA_SPEED            500    // travel speed between pockets (0-1023)
    #define GACHA_SLOT_TIMEOUT_MS  5000   // no magnet for this long while turning = jammed
    #define GACHA_DEBOUNCE_MS      5      // hall must read the same this long to count
    #define GACHA_SETTLE_MS        0      // keep turning this long after a magnet, to centre the pocket
    #define GACHA_OVERSHOOT_MS     0      // optional shake: forward past the hall (ms, 0 = off)
    #define GACHA_OVERSHOOT_SPEED  380    // gentle forward overshoot speed (0-1023)
    #define GACHA_RETURN_MS        0      // optional shake: back again (ms, 0 = off)
    #define GACHA_RETURN_SPEED     360    // gentle reverse rock speed (0-1023)
    #define GACHA_CENTER_SPEED     260    // creep speed into the hall (0-1023)
    #define GACHA_CENTER_WAIT_MS    40    // settle before accepting debounced Hall
    #define GACHA_REVERSE_REST_MS   60    // additional nonblocking rest after reversing
    #define GACHA_CENTER_ADVANCE_MS 18    // estimate into Hall band; GCALIB may update it
    #define GACHA_ADVANCE_MAX_MS    100   // cap learned/manual advance
    #define GACHA_NUDGE_MAX_MS      1000  // maximum duration of one manual GNUDGE
    #define GACHA_MAX_PASSES        100   // maximum arrivals in one GSPIN/GTEST
    #define GACHA_DRAIN_MAX         999   // cap on one drain request
    #define GACHA_CALIB_MAX_MS      5000  // deadline for the entire calibration
    #define GACHA_CALIB_REVERSE_MS  260
    #define GACHA_CALIB_REVERSE_PWM 320
    #define GACHA_CALIB_REST_MS     100
    #define GACHA_PAUSE_MS         5000   // 4. stationary pause after Hall found (ms, user requested 5s)
    #define GACHA_FALLBACK_SLOT_MS 0      // timed slot backup if sensor fails (0 = disable, ms per slot)
    // Hardware note: Motor has anti-back-EMF Schottky diode (drop ~0.187V). Future INA219 sensor on I2C.
#endif
