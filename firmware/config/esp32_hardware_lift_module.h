#ifndef ESP32_HARDWARE_LIFT_MODULE_H
#define ESP32_HARDWARE_LIFT_MODULE_H

    // ================= LIFT hardware module =================
    // Everything specific to the "lift" module type: motor driver, encoder,
    // limit switches, rack & pinion geometry, motion defaults, AND the
    // lift-only peripherals — dual 3-wire MOSFET RGB panels and the I2S speaker (AMP).
    // Lift has no microSD card (SD pins disabled on mice_lift, freeing GPIO 18, 19, 23).
    // Pins here are the compile-time DEFAULTS — each board overrides them at
    // runtime from its own NVS pin map (Hardware pins on the website /
    // PIN command). Included by esp32_hardware.h (one binary, all types).

    // Dual 3-wire (R, G, B) MOSFET RGB panels (6 LEDC PWM outputs)
    #define RGB1_R_PIN       13
    #define RGB1_G_PIN       25
    #define RGB1_B_PIN       26
    #define RGB2_R_PIN       18
    #define RGB2_G_PIN       19
    #define RGB2_B_PIN       23
    #define RGB_DEFAULT_LEDS 30

    // Speaker pins. GPIO2 also drives the onboard LED on most boards.
    // An analog amp uses DOUT alone; BCLK/LRC stay driven but unconnected.
    #define I2S_BCLK_PIN 27
    #define I2S_LRC_PIN  14
    #define I2S_DOUT_PIN 2
    // Which amplifier a fresh lift assumes — one id from config/amps.json.
    // The user's real chain, said 2026-09-08 (A24-41): I2S into a PCM5102A
    // DAC, its line out into a TPA3118 30W amp, then the 12V speaker. The chip
    // only ever sees the DAC, so this is the i2s entry that names both boards.
    // Each board overrides it from its Hardware-pins page (NVS), no reflash.
    #define LIFT_AUDIO_AMP_DEFAULT "pcm5102a_tpa3118"

    //define your robot' specs here
    #define MOTOR_RPM 100.0f                                            // motor's max RPM
    #define MAX_RPM_RATIO 0.85f                                             // max RPM allowed for each MAX_RPM_ALLOWED = MOTOR_MAX_RPM * MAX_RPM_RATIO
    #define MOTOR_MAX_RPM  MOTOR_RPM * MAX_RPM_RATIO
    #define MOTOR_OPERATING_VOLTAGE 12                                      // motor's operating voltage (used to calculate max RPM)
    #define MOTOR_POWER_MAX_VOLTAGE 12                                      // max voltage of the motor's power source (used to calculate max RPM)
    #define MOTOR_POWER_MEASURED_VOLTAGE 12                                 // current voltage reading of the power connected to the motor (used for calibration)
    #define ENCODER_PULSES_PER_REVOLUTION 11                                // encoder 1 pulse

    #define ENCODER_TICKS 4                                                 // encoder ticks
    #define COUNTS_PER_REV ENCODER_PULSES_PER_REVOLUTION * ENCODER_TICKS  // wheel1 encoder's no of ticks per rev

    // INVERT MOTOR DIRECTIONS
    #define MOTOR_INV false

    // INVERT ENCODER DIRECTIONS
    #define MOTOR_ENCODER_INV false

    //  Motor Brake
    #define MOTOR_BRAKE true

    // Motor 1 Parameters (default pins; override in the Hardware pins web card)
    #define MOTOR_PWM  -1
    #define MOTOR_IN_A 33
    #define MOTOR_IN_B 32

    // Encoder 1 Parameter
    // Set LIFT_HAS_ENCODER 0 for a lift without an encoder: only UP/DOWN to
    // the limit switches, GOTO limited to bottom/top stage, stage known only
    // at the limits. (Also settable per-board: "encoder: 0" in module.yaml
    // on the SD card, or "CFG encoder 0".)
    // 0 since 2026-10-22: the user says the built lift has no encoder (A47-12);
    // a lift that gets one later sets "CFG encoder 1" (pins below).
    #define LIFT_HAS_ENCODER 0
    #define MOTOR_ENCODER_INCRIMENT -1
    #define MOTOR_ENCODER_PIN_A 25
    #define MOTOR_ENCODER_PIN_B 26
    #define MOTOR_ENCODER_RATIO 1.0f

    // Limit switch top (active LOW, internal pullup)
    #define LIMIT_TOP  22

    // Limit switch bottom (active LOW, internal pullup)
    #define LIMIT_DOWN 21

    // ===== Lift mechanics: rack & pinion =====
    // Rack module 2, pinion 25 teeth -> pitch dia 50 mm -> 157.08 mm per rev
    #define RACK_MODULE       2.0f
    #define PINION_TEETH      25
    #define PINION_MM_PER_REV (PI * RACK_MODULE * PINION_TEETH)   // mm of rack per pinion rev
    #define GEAR_RATIO        1.0f    // motor(encoder) revs per pinion rev (gearbox)
    #define PINION_MAX_RPM    MOTOR_RPM // pinion RPM at full PWM — calibrate for m/s accuracy
    #define LIFT_STAGE_MM     500.0f  // rack travel between stages (mm)

    // Lift motion defaults (overridable via /data/module.yaml or CFG command)
    #define LIFT_DEFAULT_SPEED 900    // travel PWM (used when speed_mms is 0)
    #define LIFT_SLOW_SPEED    350    // PWM used near target / while homing
    #define LIFT_DEFAULT_STAGES 4
    // Independent phase deadlines. Tune for the mechanism before physical use.
    #define LIFT_TRAVEL_TIMEOUT_MS 30000UL
    #define LIFT_HOME_TIMEOUT_MS   30000UL
    #define LIFT_TIMEOUT_MIN_MS    1UL
    #define LIFT_TIMEOUT_MAX_MS    600000UL
    #define LIFT_TOL_MM        2.0f   // "arrived" tolerance (mm)
    #define LIFT_SLOW_MM       40.0f  // distance from target where we slow down (mm)
    
#endif
