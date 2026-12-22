#include "modules/lift/RgbStrip.h"
#include "core/HwConfig.h"
#include "sim/MICESim.h"

namespace {
constexpr int kLedcBaseChan = 8;      // low-speed channels 8..13
constexpr int kPwmFreqHz = 5000;
constexpr int kPwmBits = 8;

void hsvToRgb(uint8_t h, uint8_t s, uint8_t v, uint8_t& r, uint8_t& g, uint8_t& b) {
    if (s == 0) { r = g = b = v; return; }
    uint8_t region = h / 43;
    uint8_t rem = (h - (region * 43)) * 6;
    uint8_t p = (uint16_t)v * (255 - s) >> 8;
    uint8_t q = (uint16_t)v * (255 - ((uint16_t)s * rem >> 8)) >> 8;
    uint8_t t = (uint16_t)v * (255 - ((uint16_t)s * (255 - rem) >> 8)) >> 8;
    switch (region) {
        case 0:  r = v; g = t; b = p; break;
        case 1:  r = q; g = v; b = p; break;
        case 2:  r = p; g = v; b = t; break;
        case 3:  r = p; g = q; b = v; break;
        case 4:  r = t; g = p; b = v; break;
        default: r = v; g = p; b = q; break;
    }
}

uint8_t triWave8(uint8_t x) {
    return (x < 128) ? (x * 2) : ((255 - x) * 2);
}

inline uint8_t scale8(uint8_t val, uint8_t scale) {
    return (uint16_t)val * scale / 255;
}
} // namespace

void RgbStrip::begin(uint16_t count) {
    setCount(count);
    const int pins[6] = {
        hw.pins.rgb1R, hw.pins.rgb1G, hw.pins.rgb1B,
        hw.pins.rgb2R, hw.pins.rgb2G, hw.pins.rgb2B
    };
    for (int i = 0; i < 6; i++) {
        if (pins[i] >= 0 && HwConfig::pinUsable(pins[i], true)) {
            ch_[i] = kLedcBaseChan + i;
#ifndef MICE_SIM
            ledcSetup(ch_[i], kPwmFreqHz, kPwmBits);
            ledcAttachPin(pins[i], ch_[i]);
#endif
        } else {
            ch_[i] = -1;
        }
    }
    writePanels(0, 0, 0, 0, 0, 0);
}

void RgbStrip::setCount(uint16_t c) {
    if (c < 1) c = 1;
    count_ = c;
}

void RgbStrip::setColor(uint8_t r, uint8_t g, uint8_t b) {
    r1_ = r2_ = r;
    g1_ = g2_ = g;
    b1_ = b2_ = b;
    sync_ = true;
    if (effect_ == "off") effect_ = "solid";
    render();
}

void RgbStrip::setPanelColor(uint8_t panel, uint8_t r, uint8_t g, uint8_t b) {
    if (panel == 2) {
        r2_ = r; g2_ = g; b2_ = b;
    } else {
        r1_ = r; g1_ = g; b1_ = b;
    }
    sync_ = false;
    if (effect_ == "off") effect_ = "solid";
    render();
}

void RgbStrip::setSync(bool on) {
    sync_ = on;
    if (sync_) {
        r2_ = r1_; g2_ = g1_; b2_ = b1_;
    }
    render();
}

void RgbStrip::setBrightness(uint8_t b) {
    bright_ = b;
    render();
}

bool RgbStrip::setEffect(const String& name) {
    String n = name;
    n.toLowerCase();
    if (n != "solid" && n != "rainbow" && n != "chase" && n != "breathe" && n != "off") return false;
    effect_ = n;
    render();
    return true;
}

void RgbStrip::loop() {
    uint32_t now = millis();
    if (now - lastFrame_ < 25) return; // ~40 fps
    lastFrame_ = now;
    phase_++;
    render();
}

void RgbStrip::writePanels(uint8_t r1, uint8_t g1, uint8_t b1,
                           uint8_t r2, uint8_t g2, uint8_t b2) {
    const uint8_t vals[6] = {
        scale8(r1, bright_), scale8(g1, bright_), scale8(b1, bright_),
        scale8(r2, bright_), scale8(g2, bright_), scale8(b2, bright_)
    };
    for (int i = 0; i < 6; i++) {
        if (ch_[i] >= 0) ledcWrite(ch_[i], vals[i]);
    }
#ifdef MICE_SIM
    MICEsim::rgbShown();
#endif
}

void RgbStrip::render() {
    uint8_t o1r = 0, o1g = 0, o1b = 0;
    uint8_t o2r = 0, o2g = 0, o2b = 0;

    if (effect_ == "solid") {
        o1r = r1_; o1g = g1_; o1b = b1_;
        o2r = sync_ ? r1_ : r2_;
        o2g = sync_ ? g1_ : g2_;
        o2b = sync_ ? b1_ : b2_;
    } else if (effect_ == "rainbow") {
        hsvToRgb(phase_, 255, 255, o1r, o1g, o1b);
        if (sync_) {
            o2r = o1r; o2g = o1g; o2b = o1b;
        } else {
            hsvToRgb((uint8_t)(phase_ + 128), 255, 255, o2r, o2g, o2b);
        }
    } else if (effect_ == "chase") {
        uint8_t w1 = triWave8(phase_ * 2);
        uint8_t w2 = sync_ ? w1 : triWave8((uint8_t)(phase_ * 2 + 128));
        uint8_t p2r = sync_ ? r1_ : r2_;
        uint8_t p2g = sync_ ? g1_ : g2_;
        uint8_t p2b = sync_ ? b1_ : b2_;
        o1r = scale8(r1_, w1); o1g = scale8(g1_, w1); o1b = scale8(b1_, w1);
        o2r = scale8(p2r, w2); o2g = scale8(p2g, w2); o2b = scale8(p2b, w2);
    } else if (effect_ == "breathe") {
        uint8_t w = 16 + scale8(triWave8(phase_), 239);
        uint8_t p2r = sync_ ? r1_ : r2_;
        uint8_t p2g = sync_ ? g1_ : g2_;
        uint8_t p2b = sync_ ? b1_ : b2_;
        o1r = scale8(r1_, w); o1g = scale8(g1_, w); o1b = scale8(b1_, w);
        o2r = scale8(p2r, w); o2g = scale8(p2g, w); o2b = scale8(p2b, w);
    }
    writePanels(o1r, o1g, o1b, o2r, o2g, o2b);
}
