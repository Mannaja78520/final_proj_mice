"""Per-app mode registry separates realtime and opt-in offline-quality modes.

Verifies config/app_modes.json and main_python/app_modes.py:
  * realtime is default and non-opt-in; offline-quality is offline and opt-in;
  * partner (friend) apps default to realtime so default behaviour is unchanged;
  * adding a new app or mode is one data entry in config/app_modes.json, never code;
  * invalid configs (unknown mode or partner defaulting to opt-in) are refused.
"""
import json
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "per-app mode registry separates realtime and opt-in offline-quality modes"
SLOW = False

sys.path.insert(0, str(F.CODE / "main_python"))
import app_modes as M  # noqa: E402


def run(t):
    # 1. Shipped config/app_modes.json loads cleanly with realtime vs offline-quality.
    reg = M.AppModesRegistry()
    t.eq(reg.global_default(), "realtime", "global default mode is realtime")
    rt = reg.mode_spec("realtime")
    oq = reg.mode_spec("offline-quality")
    t.ok(rt is not None and not rt.offline and not rt.opt_in,
         "realtime mode is live and non-opt-in", rt)
    t.ok(oq is not None and oq.offline and oq.opt_in,
         "offline-quality mode is offline and opt-in only", oq)

    # 2. Which apps have which modes; partner (friend) defaults unchanged.
    t.eq(reg.supported_modes("faces"), ("realtime", "offline-quality"),
         "faces supports realtime and offline-quality")
    t.eq(reg.supported_modes("voice"), ("realtime",), "voice is realtime only")
    t.eq(reg.supported_modes("gacha"), ("realtime",), "gacha is realtime only")
    t.eq(reg.supported_modes("all-jao"), ("realtime",), "all-jao is realtime only")
    t.ok("faces" in reg.apps_with_mode("offline-quality")
         and "photobooth" in reg.apps_with_mode("offline-quality")
         and "voice" not in reg.apps_with_mode("offline-quality"),
         "apps_with_mode lists offline-quality apps accurately",
         reg.apps_with_mode("offline-quality"))

    for aid, entry in reg.apps().items():
        if entry.partner:
            t.eq(entry.default, "realtime",
                 "partner app %s keeps realtime default" % aid)
            t.eq(entry.preserve_partner_default, True,
                 "partner app %s marks preservePartnerDefault" % aid)

    cfg_path = reg.mode_config_path("faces", "offline-quality")
    t.ok(cfg_path is not None and cfg_path.is_file(),
         "faces offline-quality points to existing config/photo_mode.json", cfg_path)

    # 3. Default resolution preserves unchanged realtime behaviour; opt-in enforced.
    t.eq(reg.resolve("faces"), "realtime", "faces defaults to realtime with no request")
    t.eq(reg.resolve("photobooth"), "realtime", "photobooth defaults to realtime")
    t.eq(reg.resolve("future-unlisted-app"), "realtime",
         "unlisted app safely falls back to global realtime default")

    refused_opt = False
    try:
        reg.resolve("faces", "offline-quality")
    except ValueError:
        refused_opt = True
    t.ok(refused_opt, "resolve() refuses offline-quality without opt_in=True",
         "opt-in must be explicit")
    mode_safe, why_safe = reg.choose("faces", "offline-quality")
    t.eq(mode_safe, "realtime", "choose() falls back to realtime without opt_in")
    t.contains(why_safe, "opt-in", "choose() explains opt-in fallback")

    t.eq(reg.resolve("faces", "offline-quality", opt_in=True), "offline-quality",
         "resolve() grants offline-quality when opt_in=True")
    mode_ok, why_ok = reg.choose("faces", "offline-quality", opt_in=True)
    t.eq((mode_ok, why_ok), ("offline-quality", ""),
         "choose() grants offline-quality cleanly with opt_in=True")

    refused_unsup = False
    try:
        reg.resolve("voice", "offline-quality", opt_in=True)
    except ValueError:
        refused_unsup = True
    t.ok(refused_unsup, "resolve() refuses unsupported mode on realtime-only app",
         "voice must not accept offline-quality")
    mode_v, why_v = reg.choose("voice", "offline-quality", opt_in=True)
    t.eq(mode_v, "realtime", "choose() keeps voice in realtime on unsupported mode")
    t.contains(why_v, "not supported", "choose() explains unsupported mode")

    # 4. Data-driven proof: a new app and mode need one config entry, zero code edits.
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "app_modes.json"
        p.write_text(json.dumps({
            "defaultMode": "realtime",
            "modes": {
                "realtime": {"label": "Live", "offline": False, "optIn": False, "priority": "latency"},
                "batch-high": {"label": "Batch", "offline": True, "optIn": True, "priority": "accuracy"},
            },
            "apps": {
                "drone-scan": {"default": "realtime", "modes": ["realtime", "batch-high"]},
            },
        }), encoding="utf-8")
        custom = M.AppModesRegistry(path=p)
        t.eq(custom.apps_with_mode("batch-high"), ["drone-scan"],
             "new app and mode appear from config alone")
        t.eq(custom.resolve("drone-scan", "batch-high", opt_in=True), "batch-high",
             "new mode resolves with zero code changes")

        # 5. Bad configs are refused: partner defaulting to opt-in mode.
        bad_partner = Path(tmp) / "bad_partner.json"
        bad_partner.write_text(json.dumps({
            "defaultMode": "realtime",
            "modes": {
                "realtime": {"label": "Live", "offline": False, "optIn": False, "priority": "latency"},
                "offline-quality": {"label": "HQ", "offline": True, "optIn": True, "priority": "accuracy"},
            },
            "apps": {
                "faces": {
                    "default": "offline-quality",
                    "modes": ["realtime", "offline-quality"],
                    "partner": "reconize",
                    "preservePartnerDefault": True,
                },
            },
        }), encoding="utf-8")
        rejected_partner = False
        try:
            M.AppModesRegistry(path=bad_partner)
        except ValueError:
            rejected_partner = True
        t.ok(rejected_partner,
             "partner app cannot default to opt-in offline-quality",
             "friend default behaviour must stay unchanged")

        # Unknown mode reference is refused.
        bad_mode = Path(tmp) / "bad_mode.json"
        bad_mode.write_text(json.dumps({
            "defaultMode": "realtime",
            "modes": {
                "realtime": {"label": "Live", "offline": False, "optIn": False, "priority": "latency"},
            },
            "apps": {
                "camera": {"default": "realtime", "modes": ["realtime", "ghost-mode"]},
            },
        }), encoding="utf-8")
        rejected_mode = False
        try:
            M.AppModesRegistry(path=bad_mode)
        except ValueError:
            rejected_mode = True
        t.ok(rejected_mode, "unknown mode name in app entry is refused",
             "config typos must fail loudly")
