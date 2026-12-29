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
    and keeps the selected camera resolution in the shared output;
  * data-driven: editing camera_profiles.json changes mode choice without
    changing Python;
  * hub relay: config/faces.json + cam_relay.build_pc_run / pc_relay inject
    mode args before -i and keep one shared relay owner per camera.
"""
import copy
import sys
import tempfile
import time
from pathlib import Path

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
    for extra in (F.CODE / "main_python", F.CODE / "apps" / "camera"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    import cam_caps
    import cam_relay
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
    t.ok({"zoom", "pan", "backlight", "exposure", "fov"}.issubset(set(brio_face.uvc_controls)),
         "BRIO applies reported UVC + FOV + HDR controls", sorted(brio_face.uvc_controls))

    # 3b. The REAL BRIO -list_options text (2026-12-02, qc/data/brio_real_list_options.txt). It also lists
    # 4096x2160 (DCI 4K, not 16:9): the face job must still pick 3840x2160, and fps like 90.0001 must be
    # written as -framerate 90 (dshow refuses 90.0001).
    real_text = (F.CODE / "qc" / "data" / "brio_real_list_options.txt").read_text(encoding="utf-8")
    real_caps = cam_caps.CamCaps(runner=lambda cmd, timeout: real_text)
    real_brio = cam_caps.CameraDevice(name="Logitech BRIO", usb_id="046d:085e")
    t.ok(any(m.width == 4096 for m in real_caps.probe(real_brio)), "real BRIO text lists the 4096x2160 mode", "")
    t.eq(real_caps.plan(real_brio, job="realtime_face").mode.size_str, "3840x2160",
         "real BRIO realtime_face picks 3840x2160, not 4096x2160")
    t.eq(real_caps.plan(real_brio, job="realtime_face_90").ffmpeg_input_args,
         ("-vcodec", "mjpeg", "-video_size", "1280x720", "-framerate", "90"),
         "real BRIO 720p90 writes -framerate 90")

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
    t.ok(brio_run[i_idx - 6:i_idx] == ["-vcodec", "mjpeg", "-video_size", "3840x2160", "-framerate", "15"],
         "pcCamera run injects chosen mode args right before -i", brio_run)
    t.eq(caps.plan(laptop, job="shared_capture").mode.size_str, "1920x1080",
         "the measured laptop camera (exemptUsbIds) shares raw 1080p")
    other = cam_caps.CameraDevice(name="FHD Camera", usb_id="1111:2222")
    t.eq(caps.plan(other, job="shared_capture", modes=caps.probe(laptop)).mode.size_str, "1280x720",
         "shared 4K profile falls back on other webcams without higher-resolution MJPEG")
    vf_idx = brio_run.index("-vf")
    t.eq(brio_run[vf_idx + 1], "fps=10",
         "a 4K mode keeps the lower rate from pcCamera.largeModeFps")
    lap_run, _ = cam_relay.build_pc_run(pc_cfg, laptop, caps=caps)
    t.eq(lap_run[lap_run.index("-vf") + 1], "fps=30",
         "the laptop webcam is still shared at 30 frames a second")

    broken = cam_caps.CameraDevice(name="Broken Cam", usb_id="0000:0000")
    fb_run, fb_plan = cam_relay.build_pc_run(pc_cfg, broken, caps=caps)
    t.ok(fb_plan.fallback_used, "broken probe triggers fallback", fb_plan)
    expected_baseline = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow",
        "-i", "video=Broken Cam", "-vf", "fps=30",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "3", "-",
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

    # 9. Two-output face stream: default OFF in config/faces.json, opt-in builds single-ffmpeg dual output
    faces_dir = str(F.CODE / "apps" / "faces")
    if faces_dir not in sys.path:
        sys.path.insert(0, faces_dir)
    import look as faces_look

    t.eq(cam_caps.DualOutputBuilder.is_enabled(pc_cfg), False,
         "pcCamera.faceStream is OFF by default in config/faces.json")
    t.eq(faces_look.face_stream_name(faces_cfg), "",
         "faces look path does not request face stream when config is default off")
    t.eq(faces_look.hub_frames("http://127.0.0.1:8642", "pc:").path,
         "/api/dev/cam.stream?dev=pc:",
         "default off look URL stays unchanged")

    opt_cfg = copy.deepcopy(faces_cfg)
    opt_cfg["pcCamera"]["faceStream"]["enabled"] = True
    t.eq(faces_cfg["pcCamera"]["faceStream"]["profileJob"], "face_stream",
         "shipped faceStream uses the face_stream job (1080p30 MJPEG, else <= 720p)")
    fs_real = cam_caps.CamCaps(runner=lambda cmd, timeout: (F.CODE / "qc" / "data" / "brio_real_list_options.txt").read_text(encoding="utf-8"))
    fs_dev = cam_caps.CameraDevice(name="Logitech BRIO", usb_id="046d:085e")
    t.eq((fs_real.plan(fs_dev, job="face_stream").mode.size_str, fs_real.plan(fs_dev, job="face_stream").mode.codec),
         ("1920x1080", "mjpeg"), "real BRIO face_stream = 1080p MJPEG")
    t.eq(fs_real.plan(fs_dev, job="shared_capture").mode.size_str, "3840x2160",
         "recorded BRIO 4K capability is selected by the shared capture profile")
    t.eq(fs_real.plan(fs_dev, job="face_stream").ffmpeg_input_args,
         ("-vcodec", "mjpeg", "-video_size", "1920x1080", "-framerate", "30"), "real BRIO face_stream is 1080p at 30 fps")
    t.eq(caps.plan(laptop, job="face_stream").mode.size_str, "1280x720",
         "laptop (raw yuyv only) face_stream stays at 1280x720: 1080p is taken only as MJPEG")
    # The tests below exercise the high-resolution ROI path, so they select that job explicitly.
    opt_cfg["pcCamera"]["faceStream"]["profileJob"] = "realtime_face"
    opt_pc = opt_cfg["pcCamera"]
    t.eq(faces_look.face_stream_name(opt_cfg), "face",
         "faces look opts into face stream when pcCamera.faceStream.enabled is true")
    t.eq(faces_look.stream_path("pc:", "face"), "/api/dev/cam.stream?dev=pc:&stream=face",
         "PC camera look path requests &stream=face when opted in")
    t.eq(faces_look.stream_path("wifi:192.168.4.2", "face"), "/api/dev/cam.stream?dev=wifi:192.168.4.2",
         "ESP32 board camera never appends &stream=face")

    # 9a. Laptop opt-in: ONE -i at 1080p30 realtime_face, full-size primary output at 30 fps and face output at job fps
    lap_dual, lap_dual_plan = cam_relay.build_pc_run(opt_pc, laptop, caps=caps)
    t.eq(lap_dual_plan.job, "realtime_face", "opt-in faceStream uses realtime_face profile job")
    t.eq(lap_dual.count("-i"), 1, "laptop dual output opens camera only once (-i count == 1)")
    t.ok("-video_size" in lap_dual and lap_dual[lap_dual.index("-video_size") + 1] == "1920x1080",
         "laptop dual output captures at 1080p realtime_face mode", lap_dual)
    t.ok("fps=30" in lap_dual and "-" in lap_dual,
         "laptop dual output preserves the full-size primary output at 30 fps output on stdout", lap_dual)
    t.ok("fps=30" in lap_dual and "tcp://127.0.0.1:{face_port}" in lap_dual,
         "laptop dual output adds full-res face stream at job fps on loopback sink", lap_dual)

    # 9b. BRIO 4K opt-in: ONE -i at 4K30, ROI filter_complex with preview + 4 crop tiles
    brio_dual, brio_dual_plan = cam_relay.build_pc_run(opt_pc, brio, caps=caps)
    t.eq(brio_dual.count("-i"), 1, "BRIO dual output opens camera only once (-i count == 1)")
    t.ok("-filter_complex" in brio_dual, "BRIO 4K dual output uses filter_complex for ROI tiles", brio_dual)
    fc = brio_dual[brio_dual.index("-filter_complex") + 1]
    t.ok("fps=10[prev]" in fc and fc.count("crop=") == 4 and "interleave=nb_inputs=4[face]" in fc,
         "BRIO filter_complex splits the full-size primary output and 2x2 ROI tiles", fc)
    t.ok(brio_dual.count("-map") == 2 and "-" in brio_dual and "tcp://127.0.0.1:{face_port}" in brio_dual,
         "BRIO dual output maps preview to stdout and ROI tiles to face sink", brio_dual)

    # 9c. BRIO 4K with useRoiTiles=False: full-res face stream (no crop)
    opt_no_roi = copy.deepcopy(opt_pc)
    opt_no_roi["faceStream"]["useRoiTiles"] = False
    brio_full, _ = cam_relay.build_pc_run(opt_no_roi, brio, caps=caps)
    t.ok("-filter_complex" not in brio_full and "fps=30" in brio_full,
         "disabling useRoiTiles emits full-res face stream instead of ROI crops", brio_full)

    # 10. Live dual-output PcCamRelay: ONE fake ffmpeg serves both preview and face_channel + calls UVC
    tmp = Path(tempfile.mkdtemp(prefix="mice_dual_"))
    fake_script = tmp / "dual_fake.py"
    open_log = tmp / "opens.log"
    fake_script.write_text(
        "import socket, sys, time\n"
        "log_path, sink = sys.argv[1], sys.argv[2]\n"
        "with open(log_path, 'a') as f:\n"
        "    f.write('open\\n')\n"
        "port = int(sink.rsplit(':', 1)[1])\n"
        "s = socket.create_connection(('127.0.0.1', port), timeout=5)\n"
        "out = sys.stdout.buffer\n"
        "for i in range(1, 200):\n"
        "    out.write(b'\\xff\\xd8PREV-' + str(i).encode() + b'\\xff\\xd9')\n"
        "    out.flush()\n"
        "    s.sendall(b'\\xff\\xd8FACE-' + str(i).encode() + b'\\xff\\xd9')\n"
        "    time.sleep(0.02)\n",
        encoding="utf-8",
    )

    applied_uvc = []

    class _SpyUvc:
        def probe_supported(self, dev):
            return {"exposure", "backlight"}

        def apply_plan(self, plan):
            applied_uvc.append((plan.device.name, dict(plan.uvc_controls)))
            return {}

    dual_cfg = {
        "run": [sys.executable, str(fake_script), str(open_log)],
        "probe": ["fake-probe", "video={device}"],
        "faceStream": {
            "enabled": True,
            "profileJob": "realtime_face",
            "streamName": "face",
            "useRoiTiles": False,
            "output": ["{face_sink}"],
        },
    }
    cam_name = "QC_DualTest"
    with cam_relay.CamRelay._all_lock:
        cam_relay.CamRelay._all.pop("pc:" + cam_name, None)
    try:
        spy_uvc = _SpyUvc()
        prev_rel, why1 = cam_relay.pc_relay(dual_cfg, cam_name, caps=caps, stream="", uvc=spy_uvc)
        face_ch, why2 = cam_relay.pc_relay(dual_cfg, cam_name, caps=caps, stream="face", uvc=spy_uvc)
        t.ok(prev_rel is not None and face_ch is not None and why1 == "" and why2 == "",
             "pc_relay returns preview relay and secondary face channel", (why1, why2))
        t.ok(getattr(face_ch, "parent", None) is prev_rel,
             "face stream channel shares the exact same PcCamRelay owner")

        prev_rel.join()
        face_ch.join()
        try:
            _, p_jpg = prev_rel.next_frame(0, timeout=5.0)
            _, f_jpg = face_ch.next_frame(0, timeout=5.0)
        finally:
            prev_rel.leave()
            face_ch.leave()
        t.ok(bool(p_jpg) and b"PREV-" in p_jpg, "preview channel receives preview JPEG from stdout", p_jpg)
        t.ok(bool(f_jpg) and b"FACE-" in f_jpg, "face channel receives face JPEG from secondary sink", f_jpg)
        opens = open_log.read_text(encoding="utf-8").splitlines() if open_log.is_file() else []
        t.eq(len(opens), 1, "dual-output relay starts ONE ffmpeg process for preview + face viewers")
        t.ok(len(applied_uvc) >= 1 and applied_uvc[0][0] == cam_name and "exposure" in applied_uvc[0][1],
             "PcCamRelay applies planned UvcControls when opening camera", applied_uvc)
        # Let reader wind down briefly so temp dir isn't left holding handles.
        until = time.time() + cam_relay.IDLE_CLOSE + 3
        while time.time() < until and prev_rel.thread is not None:
            time.sleep(0.1)
    finally:
        with cam_relay.CamRelay._all_lock:
            cam_relay.CamRelay._all.pop("pc:" + cam_name, None)

