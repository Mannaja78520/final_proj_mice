"""Camera capability probe, profile selection, and pcCamera relay integration.

Proves against three fake ffmpeg DirectShow outputs (no real webcam needed):
  * BRIO-like: mjpeg 3840x2160@30, 1920x1080@60, 1280x720@90, yuyv lower ->
    picks 4K30 / 1080p60 / 720p90 by job, prefers mjpeg at high res, enables
    ROI tiling for far faces at 4K, applies only reported UVC controls;
  * laptop-like: yuyv422 + nv12 only (1080p@30, 720p@30, etc.) -> picks
    1080p@30 for realtime_face and 720p@30 for preview, skips missing BRIO
    features (zoom/pan/HDR/ROI tiling), applies reported exposure/backlight;
  * cheap-cam-like: 640x480 yuyv422 only -> picks 640x480@30, skips all BRIO
    features silently;
  * cache keyed by device name + USB id: probes once per camera, separates
    identical names with different USB ids;
  * fallback: probe failure or unmet targetFps falls back to today's command
    and keeps scale=640:-2,fps=10 preview output unchanged;
  * data-driven: editing camera_profiles.json changes mode choice without
    changing Python;
  * hub relay: config/faces.json + cam_relay.build_pc_run / pc_relay inject
    mode args before -i and keep one shared relay owner per camera.
"""
import copy
import sys

import qc as F

AREA = "hub"
TITLE = "camera capabilities probe once, pick best mode from config, and fall back safely"
SOLO = False

DEVICES_SAMPLE = "\n".join([
    '[in#0 @ 0x1] "Logitech BRIO" (video)',
    '[in#0 @ 0x1]   Alternative name "@device_pnp_\\\\?\\usb#vid_046d&pid_085e&mi_00#7&1#global"',
    '[in#0 @ 0x1] "FHD Camera" (video)',
    '[in#0 @ 0x1]   Alternative name "@device_pnp_\\\\?\\usb#vid_5986&pid_1193&mi_00#6&1#global"',
    '[in#0 @ 0x1] "NoAlt Cam" (video)',
    '[in#0 @ 0x1] "Mic Array" (audio)',
    '[in#0 @ 0x1]   Alternative name "@device_cm_\\\\?\\usb#vid_9999&pid_0001#audio"',
])

BRIO_OPTIONS = "\n".join([
    '[dshow @ 0x1] DirectShow video device options (from video devices)',
    '[dshow @ 0x1]  Pin "Capture" (alternative pin name "Capture")',
    '[dshow @ 0x1]   vcodec=mjpeg  min s=3840x2160 fps=5 max s=3840x2160 fps=30',
    '[dshow @ 0x1]   vcodec=mjpeg  min s=1920x1080 fps=5 max s=1920x1080 fps=60',
    '[dshow @ 0x1]   vcodec=mjpeg  min s=1280x720 fps=5 max s=1280x720 fps=90',
    '[dshow @ 0x1]   pixel_format=yuyv422  min s=1920x1080 fps=5 max s=1920x1080 fps=5',
    '[dshow @ 0x1]   pixel_format=yuyv422  min s=1280x720 fps=5 max s=1280x720 fps=30',
    '[dshow @ 0x1]   pixel_format=yuyv422  min s=640x480 fps=5 max s=640x480 fps=30',
])

LAPTOP_OPTIONS = "\n".join([
    '[in#0 @ 0x1] DirectShow video device options (from video devices)',
    '[in#0 @ 0x1]  Pin "Capture" (alternative pin name "Capture")',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=1920x1080 fps=30 max s=1920x1080 fps=30',
    '[in#0 @ 0x1]   pixel_format=nv12  min s=1920x1080 fps=30 max s=1920x1080 fps=30',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=1280x720 fps=30 max s=1280x720 fps=30',
    '[in#0 @ 0x1]   pixel_format=nv12  min s=1280x720 fps=30 max s=1280x720 fps=30',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=960x540 fps=15 max s=960x540 fps=30',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=848x480 fps=15 max s=848x480 fps=30',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=640x480 fps=30 max s=640x480 fps=30',
    '[in#0 @ 0x1]   pixel_format=yuyv422  min s=640x360 fps=30 max s=640x360 fps=30',
])

CHEAP_OPTIONS = "\n".join([
    '[dshow @ 0x1] DirectShow video device options (from video devices)',
    '[dshow @ 0x1]  Pin "Capture" (alternative pin name "Capture")',
    '[dshow @ 0x1]   pixel_format=yuyv422  min s=640x480 fps=30 max s=640x480 fps=30',
])


def run(t):
    if str(F.CODE) not in sys.path:
        sys.path.insert(0, str(F.CODE))
    from main_python import cam_caps, cam_relay
    from tools import registry

    # 1. Device parsing + USB id extraction (and audio alt-name isolation)
    devs = cam_caps.DShowParser.parse_devices(DEVICES_SAMPLE)
    t.eq([d.name for d in devs], ["Logitech BRIO", "FHD Camera", "NoAlt Cam"],
         "video devices parsed in order without audio devices")
    t.eq(devs[0].usb_id, "046d:085e", "BRIO USB vid:pid extracted")
    t.eq(devs[1].usb_id, "5986:1193", "laptop USB vid:pid extracted")
    t.eq(devs[2].usb_id, "", "audio device alt name never attaches to prior video device")

    # 2. Fake ffmpeg runner counting probe invocations
    by_name = {
        "video=Logitech BRIO": BRIO_OPTIONS,
        "video=FHD Camera": LAPTOP_OPTIONS,
        "video=Cheap Cam": CHEAP_OPTIONS,
    }
    probe_calls = []

    def fake_runner(cmd, timeout):
        probe_calls.append(list(cmd))
        target = cmd[-1]
        if target == "video=Broken Cam":
            raise OSError("ffmpeg failed")
        return by_name.get(target, "")

    caps = cam_caps.CamCaps(runner=fake_runner)
    brio = devs[0]
    laptop = devs[1]
    cheap = cam_caps.CameraDevice(name="Cheap Cam", usb_id="0c45:6340")

    # 3. BRIO-like camera: 4K30 / 1080p60 / 720p90 + mjpeg high-res preference + ROI + UVC
    brio_face = caps.plan(
        brio, job="realtime_face",
        uvc_supported={"zoom", "pan", "hdr", "backlight", "exposure"},
    )
    t.eq(brio_face.mode.size_str, "3840x2160", "BRIO realtime_face picks 4K")
    t.eq(brio_face.mode.codec, "mjpeg", "BRIO realtime_face picks mjpeg")
    t.eq(brio_face.ffmpeg_input_args, ("-vcodec", "mjpeg", "-video_size", "3840x2160", "-framerate", "30"),
         "BRIO 4K30 ffmpeg input args")
    t.eq(brio_face.mode_choices, ("4k30", "1080p60", "720p90"),
         "BRIO exposes 4k30/1080p60/720p90 mode choices")
    t.ok(all(m.max_fps >= 30 for m in brio_face.preferred_modes),
         "BRIO preferred list excludes 5 fps yuyv mode",
         [m.to_dict() for m in brio_face.preferred_modes])
    t.eq(len(brio_face.roi_tiles), 4, "BRIO 4K enables 2x2 ROI tiling for far faces")
    t.ok({"zoom", "pan", "hdr", "backlight", "exposure", "fov"}.issubset(set(brio_face.uvc_controls)),
         "BRIO applies reported UVC + FOV + HDR controls", sorted(brio_face.uvc_controls))

    brio_60 = caps.plan(brio, job="realtime_face_60")
    t.eq((brio_60.mode.size_str, brio_60.mode.codec, brio_60.fps),
         ("1920x1080", "mjpeg", 60.0), "BRIO realtime_face_60 picks 1080p60 mjpeg")

    brio_90 = caps.plan(brio, job="realtime_face_90")
    t.eq((brio_90.mode.size_str, brio_90.mode.codec, brio_90.fps),
         ("1280x720", "mjpeg", 90.0), "BRIO realtime_face_90 picks 720p90 mjpeg")

    brio_prev = caps.plan(brio, job="preview")
    t.eq(brio_prev.ffmpeg_input_args, ("-vcodec", "mjpeg", "-video_size", "1280x720", "-framerate", "30"),
         "BRIO preview prefers mjpeg over yuyv at 720p and caps preview fps to 30")

    # 4. Cache keyed by device name + USB id (BRIO probed once across 4 plans)
    t.eq(len(probe_calls), 1, "BRIO probed only once across multiple jobs")
    brio_other_usb = cam_caps.CameraDevice(name="Logitech BRIO", usb_id="046d:085f")
    caps.probe(brio_other_usb)
    t.eq(len(probe_calls), 2, "same name with different USB id uses a distinct cache key")

    # 5. Laptop-like camera: yuyv422 + nv12 only, partial UVC, missing BRIO features skipped silently
    lap_face = caps.plan(
        laptop, job="realtime_face",
        uvc_supported={"exposure", "backlight", "wb", "brightness", "contrast", "sharpness"},
    )
    t.eq(lap_face.ffmpeg_input_args, ("-pixel_format", "yuyv422", "-video_size", "1920x1080", "-framerate", "30"),
         "laptop realtime_face picks 1080p@30 yuyv422")
    t.eq(lap_face.roi_tiles, (), "laptop skips 4K ROI tiling silently")
    t.eq(lap_face.mode_choices, (), "laptop skips unsupported BRIO presets silently")
    t.eq(sorted(lap_face.uvc_controls.keys()), ["backlight", "exposure"],
         "laptop applies only reported UVC controls (no zoom/pan/hdr)")

    lap_prev = caps.plan(laptop, job="preview")
    t.eq(lap_prev.ffmpeg_input_args, ("-pixel_format", "yuyv422", "-video_size", "1280x720", "-framerate", "30"),
         "laptop preview picks 720p@30 yuyv422")

    lap_60 = caps.plan(laptop, job="realtime_face_60")
    t.ok(lap_60.fallback_used and lap_60.ffmpeg_input_args == (),
         "laptop falls back cleanly when targetFps=60 is unavailable", lap_60)

    # 6. Cheap-cam-like: 640x480 yuyv422 only, no UVC
    cheap_face = caps.plan(cheap, job="realtime_face", uvc_supported=set())
    t.eq(cheap_face.ffmpeg_input_args, ("-pixel_format", "yuyv422", "-video_size", "640x480", "-framerate", "30"),
         "cheap camera picks 640x480@30 yuyv422")
    t.eq(cheap_face.roi_tiles, (), "cheap camera skips ROI tiling")
    t.eq(cheap_face.uvc_controls, {}, "cheap camera applies no UVC controls")

    # 7. Hub pcCamera config/faces.json + cam_relay.build_pc_run + fallback + shared owner
    faces_cfg = registry.load(F.CODE / "config" / "faces.json") or {}
    pc_cfg = faces_cfg.get("pcCamera") or {}
    t.ok(bool(pc_cfg.get("probe")), "config/faces.json defines pcCamera.probe", pc_cfg)

    brio_run, _ = cam_relay.build_pc_run(pc_cfg, brio, caps=caps)
    i_idx = brio_run.index("-i")
    t.ok(brio_run[i_idx - 6:i_idx] == ["-vcodec", "mjpeg", "-video_size", "1280x720", "-framerate", "30"],
         "pcCamera run injects chosen mode args right before -i", brio_run)
    vf_idx = brio_run.index("-vf")
    t.eq(brio_run[vf_idx + 1], "scale=640:-2,fps=10",
         "pcCamera keeps scale=640:-2,fps=10 preview output unchanged")

    broken = cam_caps.CameraDevice(name="Broken Cam", usb_id="0000:0000")
    fb_run, fb_plan = cam_relay.build_pc_run(pc_cfg, broken, caps=caps)
    t.ok(fb_plan.fallback_used, "broken probe triggers fallback", fb_plan)
    expected_baseline = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow",
        "-i", "video=Broken Cam", "-vf", "scale=640:-2,fps=10",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "6", "-",
    ]
    t.eq(fb_run, expected_baseline, "probe failure falls back to exact baseline command")

    # Single camera owner (PcCamRelay.get returns the same relay instance)
    r1 = cam_relay.PcCamRelay.get("pc:QC_CapTest", run=brio_run)
    r2 = cam_relay.PcCamRelay.get("pc:QC_CapTest", run=brio_run)
    t.ok(r1 is r2, "one shared PcCamRelay owner per camera", (id(r1), id(r2)))
    with cam_relay.CamRelay._all_lock:
        cam_relay.CamRelay._all.pop("pc:QC_CapTest", None)

    # 8. Data-driven profile test: changing config data changes chosen codec with no Python edit
    raw_profiles = registry.load(F.CODE / "config" / "camera_profiles.json") or {}
    swapped = copy.deepcopy(raw_profiles)
    swapped["codecPreference"]["highRes"] = ["nv12", "yuyv422", "mjpeg"]
    swapped_caps = cam_caps.CamCaps(profiles=swapped, runner=fake_runner)
    lap_swapped = swapped_caps.plan(laptop, job="realtime_face")
    t.eq(lap_swapped.mode.codec, "nv12", "codec preference comes from config data, not hardcoded Python")
