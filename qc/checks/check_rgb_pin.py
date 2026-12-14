"""Dual 3-wire MOSFET RGB panel pins are chosen on the page, not hardcoded.

Lift drives two independent 3-wire (R, G, B) MOSFET RGB panels via 6 ESP32
LEDC PWM channels (rgb1_r, rgb1_g, rgb1_b, rgb2_r, rgb2_g, rgb2_b). Every pin
is configurable from the Hardware-pins web card and stored in NVS.
"""
import qc as F

AREA = "firmware"
TITLE = "dual MOSFET RGB panel pins are settable from the page, not hardcoded"


def run(t):
    fw = F.FIRMWARE
    strip = (fw / "src/modules/lift/RgbStrip.cpp").read_text(encoding="utf-8",
                                                             errors="replace")
    for field in ("hw.pins.rgb1R", "hw.pins.rgb1G", "hw.pins.rgb1B",
                  "hw.pins.rgb2R", "hw.pins.rgb2G", "hw.pins.rgb2B"):
        t.contains(strip, field, f"RgbStrip reads {field} from HwConfig")
    t.contains(strip, "ledcWrite(", "RgbStrip drives MOSFET channels with LEDC PWM")

    cfg = (fw / "src/core/HwConfig.cpp").read_text(encoding="utf-8", errors="replace")
    for key in ("rgb1_r", "rgb1_g", "rgb1_b", "rgb2_r", "rgb2_g", "rgb2_b"):
        t.contains(cfg, f'{{"{key}"', f"{key} is a settable pin in HwConfig")

    page = (fw / "generated/web/ModuleUI.h").read_text(encoding="utf-8",
                                                       errors="replace")
    t.contains(page, "rgb:'lift'",
               "the page shows the RGB pins under the lift")
    t.contains(page, "rgb:'Light strip'", "with a name a person would use")
