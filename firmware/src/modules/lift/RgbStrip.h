#pragma once
#include <Arduino.h>
#include <config.h>

// Dual 3-wire (R, G, B) MOSFET RGB panels driven by 6 ESP32 LEDC PWM channels.
// Supports both synced (same color on both panels) and independent per-panel colors.
// Effects: solid | rainbow | chase | breathe | off
class RgbStrip {
public:
    void begin(uint16_t count = RGB_DEFAULT_LEDS);
    void loop();

    // Sets both panels to the same color and enables sync.
    void setColor(uint8_t r, uint8_t g, uint8_t b);
    // Sets panel 1 or 2 independently and disables sync.
    void setPanelColor(uint8_t panel, uint8_t r, uint8_t g, uint8_t b);
    // Enables/disables sync; enabling sync copies panel 1's color to panel 2.
    void setSync(bool on);
    void setBrightness(uint8_t b);
    bool setEffect(const String& name);
    void setCount(uint16_t c);

    uint8_t r() const { return r1_; }
    uint8_t g() const { return g1_; }
    uint8_t b() const { return b1_; }
    uint8_t r2() const { return r2_; }
    uint8_t g2() const { return g2_; }
    uint8_t b2() const { return b2_; }
    bool sync() const { return sync_; }
    uint8_t brightness() const { return bright_; }
    const String& effect() const { return effect_; }
    uint16_t count() const { return count_; }

private:
    uint8_t r1_ = 0, g1_ = 0, b1_ = 80;
    uint8_t r2_ = 0, g2_ = 0, b2_ = 80;
    bool sync_ = true;
    uint8_t bright_ = 128;
    String effect_ = "solid";
    uint16_t count_ = RGB_DEFAULT_LEDS;
    uint32_t lastFrame_ = 0;
    uint8_t phase_ = 0;
    int ch_[6] = {-1, -1, -1, -1, -1, -1};

    void render();
    void writePanels(uint8_t r1, uint8_t g1, uint8_t b1,
                     uint8_t r2, uint8_t g2, uint8_t b2);
};
