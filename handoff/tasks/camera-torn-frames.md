# PC camera grey bars are painted over

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: architect
Left: service switch test, then fix and long test
ETA-why: waits for one click and for the bars to come
Late: missed 2026-12-29 20:00-23:30: needs one administrator start by the user, and the fault comes at random (clean gaps up to 50 minutes)
ETA: unknown
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3LpmQykk7zmLRPF59Bz6PLx
Lease-until: 2027-01-01 23:47 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 23:02 +0700
Branch: claude/cam-grey-frames-1226
Last commit: -
Plan: -

## Goal
"แถบเทาที่มาเป็นช่วงๆนั้นมาทุกที่ทุกรอบ" (user 2026-12-26): no grey bars in the PC camera picture.

## Requirements and decisions
- Fix the grey bars and verify on the laptop FHD camera only, never a phone camera (user 2026-12-26, project thread).

## Doing now
Finding the source of the bars (branch claude/cam-grey-root-1227). The loss is located (raw camera stream); the trigger is not. See the 2026-12-31 section at the end.

## File status
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/cam_relay.py` | grey_lines + Mender fill passing grey bars from the last shown picture | done, not tried inside the Hub | check_camera_hub | e7ccb363 |
| `qc/checks/check_camera_hub.py` | checks for the mending | done | check_camera_hub | e7ccb363 |
| `docs/changelog/entries/2026-12-26-torn-frames.md` | entry | done | changelog build | e7ccb363 |
| `docs/CHANGELOG.md` | generated | done | changelog build | e7ccb363 |
| `docs/changelog/entries/2026-12-27-grey-bars-source.md` | entry | done | changelog build | this branch |
| `docs/experiments/experiment-records.md` | raw stream against decoded path, all numbers | done | qc --changed | this branch |

## Facts found
- The bars are already in the frames from Windows' own Media Foundation capture (no Hub, no ffmpeg): 1080p 96/300 and 122/300, 720p 70/300, 640x480 13/300, 640x360 28/300 (smaller sizes not checked by eye).
- GPU-surface and CPU capture paths both have them; ffmpeg dshow yuyv422 and nv12 both have them. No software setting removed them. Camera/USB or Windows decoder: not separable without other hardware.
- Bar lines are exactly Y=U=V=128 in 8 px rows. A wider range (126..130) wrongly marks still wall rows.
- Not checked: Windows Camera app, phone camera bars, PC reboot (uptime since 2026-12-25 09:25).

- 2026-12-27, same laptop (boot 2026-12-25 09:25), FHD Camera by name: 1920x1080 180 s gave 5401 frames, 0 with bars, mender 3.2 ms per frame; 1280x720 30 s gave 900 frames, 0 bad, 1.6 ms. The fault is intermittent: it did not happen in this run, the cause is not proven. The mender stays as a safe fallback (no false marks).

- 2026-12-27 13:10-13:41, FHD Camera, its raw MJPG read straight from usbvideo.sys (no Hub, no ffmpeg, no Frame Server, no Windows decoder): the bars are lost data in the camera's own stream. In bad frames restart markers are missing, about 0.3-2.5 KB lost each time (about one USB packet). So the loss is in the camera, its cable or USB transfer, before any Windows decoding and before our code. Which of those is not proven.
- The fault comes in periods. 13:18-13:31: 1-15 bad per 197-566 raw frames in almost every run, load on or off, also at 720p and 480p. Before 13:16 and after 13:32: 0 bad.
- In the bad period the camera also sent much smaller files (170-300 KB, normal 515-537 KB); it steps its own JPEG quality, so it probably saw a worse link (a guess).
- Tested one by one after 13:32 with 0 bad: 8 CPU + 2 RAM burners (100 C), iGPU + NPU, Windows' decoded path, 100 Mbit/s Wi-Fi send, disk scan, Bluetooth search, sharpness/contrast/exposure. CPU load looked like the trigger at first; load off in the bad period was also bad, load on in the good period was clean.
- The bad period fell when a person was at the laptop (last key or mouse input 13:27:49). Only a coincidence so far.
- Tools (outside the repo): E:/final_proj/MICE/_out/cam-root, kscap.exe, mon.py (12 s per line to mon.csv, keeps no pictures).

- 2026-12-27 watch 13:39-14:24, raw 1080p, 10 s runs: 0 bad in every run until 14:22, then 1-2 bad per 197 frames. At 14:21 the camera's quality step (sum of its quantization table) went from 152 to 354-468 and files from about 505 to 300 KB; it then moved between steps on a still scene.
- 14:29-14:30, sizes in turn, 7 s each (about 137 frames): 1080p 7, 17, 11 bad; 640x480 11, 5, 2; 1280x720 11, 18, 2. The small sizes stayed on the best quality step (152) at 1.9 and 5.2 MB/s, and the loss falls anywhere in the picture. So a too big or too detailed picture is not needed for the loss.
- Fast motion (idea of the user, 2026-12-27): 640x480, 14:30-14:33, 97 bad of 2508. Motion = mean grey difference between the two frames before. Still (under 0.5): 61/1777 = 3.4%. Moving (1.0 and up): 32/571 = 5.6%. Bars come on a still scene too, so motion is not needed; a planned test with strong motion is still to do.
- The camera sends video over an isochronous USB endpoint (0x81, up to 3 x 980 bytes each 125 us). That kind of transfer has no retry, so one damaged packet is lost for good. That fits 0.3-2.5 KB per tear, but does not say what damages it.
- Lower contrast (8 against 32) and sharpness (0 against 3): 0/580 against 0/696, and 0/408 against 2/408. No conclusion, the fault was weak then.
- 2026-12-27 14:39-14:45 guided test: waving 5.8% bad, still 6.8%, phone far 5.8%, phone near 3.1%. Motion and the phone are not the trigger. Screen test (tog.py) was invalid, do it again.
- The Windows USB and camera driver files were replaced 2026-12-09 06:37; oldest record of bars is 2026-12-24. Driver is a suspect (idea of the user), not proven. Test that decides: same camera under Linux from a USB stick. Do not remove a Windows update without the user.
- The user looked in the Windows Camera app on 2026-12-27 (told 15:33): it shows grey bars too. So the fault does not need our programs. No clip was recorded.
- Linux test for the user: E:/camtest/cam.py (`sudo python3 cam.py`, 20 minutes, 1080p and 640x480 in turn, first minute saved as video). It counts missing markers, driver error flags and skipped picture numbers. Checked against a pretend camera only, not yet on the real one. Results come in E:/camtest/camtest-*/result.json, or in the Ubuntu home if the drive is read-only.
- After the user is back in Windows and allows the camera: measure Windows with the same sizes at once, then compare. A clean Linux run alone proves little, because the fault comes in periods.
- Ubuntu result (15:54-16:14, 20 one-minute blocks): 0 bad of 23901, 0 USB errors. Points to Windows, not proof (Windows had 50 clean minutes too, and there was a restart between). The same blocks in Windows after the 16:49 boot: abw.py in the scratch folder, abw.csv.
- Windows after the restart (16:54-17:14): 297 bad of 23900, from about 16:58 to 17:11. A restart does not clear it. The clean Ubuntu run is weak evidence (Windows was also clean for 50 minutes that day); a longer Ubuntu run is needed to separate Windows from the camera. Running: catch.py, which switches a suspect as soon as the fault is there. Next: live.py logs the PC state beside the stream; when the fault is there, switch suspects (screen refresh, Wi-Fi, vendor services, power settings) and see it go and come back.

## Done
- Mender written; 20 s recording: 80 bad pictures of 600 before, 1 after, 14.9 ms per picture (two streams are mended).

## Next
1. Read mon.csv from the watch. If bad lines came back, compare them with input, power, Wi-Fi and quality step, then switch that suspect off and on. If none came back, watch again while the user uses the laptop normally.
2. If bars come back, record a clip and check the mender inside the Hub.
3. Separate asks still open: face boxes scattered and lagging on the station, detection size by camera resolution, crowd mode (1280), tracking walking people. Face_Regonize PR 15 is a draft waiting for a real-camera test.

4. User asked 2026-12-26 about blur: virtual camera outputs 1280x720 (apps/camera/virtual_cam.py) and the station asks max 1280x720 (Face_Regonize CameraNode.tsx), camera gives 1920x1080. Try 1080p for both and measure sharpness and CPU. Not measured yet.

## Blocked
- nothing

## Handoff 2026-12-27 18:25 (Claude weekly quota about 1%, back 2026-12-29 20:00)

- Running without an AI until about 18:55: `E:/final_proj/MICE/_out/cam-root/catch.py`. It writes `catch_out.txt` (a FAULT line and the switch result under it) and `tog_log.txt` (every run). It opens only the FHD camera and keeps numbers only.
- Next, first step: read both files. `spin` = 4 low-priority busy loops against none, `hz` = 60 against 240 Hz, `bri` = brightness. A suspect counts only if the bad pictures go and come back with it in several blocks.
- Then: a much longer Ubuntu run (`E:/camtest/cam.py`, hours, needs the user) to separate Windows from the camera.
- Needs the user's yes first: any change to drivers, Windows updates, services, Defender or usbipd.
- Not proven: the cause. No product code changed. PR 747 is a draft with records only; full checks for it not run.
- Result 18:19-18:24, fault active, 8 s blocks: busy loops on 48 bad of 960, off 22 of 960, so deep processor idle is not needed for the fault. Screen 240 Hz 36 of 799 (31 in the first block), 60 Hz 9 of 882: bad at both rates, so the refresh rate is not the only cause. Copy these to experiment-records.md with the later runs.
- catch.py ended 18:56, screen back at 240 Hz and brightness 31, no camera program left. All results are in experiment-records.md. Brightness is also bad in both states. Next: the long Ubuntu run (needs the user), then the suspects that need the user's yes.

## 2026-12-31 picked up again (user said go on, 18:41)

- New deciding test, prepared and not run yet: record what Windows' USB layer reports for every camera packet (Microsoft-Windows-USB-UCX event 31: start frame, error count, length and status per packet; headers only, no picture data) while the raw stream is checked for bad pictures. Needs one administrator start by the user: `E:/final_proj/MICE/_out/cam-root/usbtrace.ps1`. `rawlog.py` in the same folder writes the wall time of every bad picture.
- How to read it: packet errors at the bad times = the signal (cable, port, camera electronics); gaps in the start frame or packets not accessed = Windows or the controller read late; every packet fine but data missing = the camera itself left data out.
- The Hub reads the camera now as yuyv422 1080p30 (ffmpeg lists only yuyv422 and nv12 for it while the Hub has it open; the MJPG modes were not listed). Not known yet whether that is normal while the camera is shared.
- rawlog.py needs the camera free, so nobody may view it on the Hub at that time. The trace itself also works while the Hub uses the camera.

### 2026-12-31 19:00 first packet recording
- Windows, Hub reading 1920x1080, 86 s: 40,378 of 692,224 isochronous packets came back 0xC0030000 (5.8 %), steady the whole time, in runs of 1 to 11 microframes with a fixed pattern inside the 1 ms frame. StartFrame never skipped, so Windows queued every transfer in time. Whether the pictures were bad in that window is not known.
- Ubuntu 2026-12-27, 1920x1080: uvcvideo counted 0 errors in 479,660 packets.
- Windows changes: KB5135566 on 2026-12-09 replaced usbvideo, usbxhci, usbhub3, ucx01000 (10.0.26100.10248); Intel, Killer and NVIDIA drivers the same day; VirtualBox 7.2.22 USB driver on 2026-12-12.
- Running now: usbtrace.ps1 + raw picture check (run_trace.py in _out/cam-root, up to 1.2 h). It pauses the Hub's virtual camera share and switches it back on at the end. Next: etl.py / cor.py, compare packet errors in clean and bad pictures. Not proven yet: the driver.

## 2026-12-31 USB packet record (branch claude/cam-grey-root-1227)

- Requirement (user 18:50 and 18:52): settle whether it is the driver; Ubuntu never shows the bars.
- Found: failed USB packets make the bars. 0 bad of 4262 pictures without a failed packet, 28.6% bad when 8 in a row fail. They repeat every 2.0142 ms. Numbers: docs/experiments/experiment-records.md, 2026-12-31 section.
- Challenged by an AI of another vendor: host side leads, the exact part is not proven.
- Done 19:40, packets not recorded because of a script mistake: `E:/final_proj/MICE/_out/cam-root/run_ab.py` shows a window on the laptop and waits for the user's click. It switches busy CPU itself, then asks for charger and keyboard/mouse out and in, twice each. Output `ab_log.txt` and a new trace in `usb/`.
- Switch test 19:47-19:52: USB power saving, usbipd and VBoxUSBMon are not needed for the fault.
- Heat and load test 19:58-20:34: a busy or hot processor alone does not start the fault.
- Service test 20:37-23:37 ended with 0 bad pictures of about 210,000 and 0 failed packets: the bars never came, so no service was switched. The same `run_svc.py` can be used again (one click and Yes by the user) when bars are seen. The clean 20-minute Ubuntu run no longer counts as evidence for the driver.
- Challenged by Gemini (Codex was at its limit), its answers are guesses until tested: a 20-minute clean Ubuntu run proves little; stopping services is a weaker test than a second USB camera on the same controller while the bars are there (only the inside camera fails = camera, cable or electrical noise; both fail = USB chip or Windows).
- Checked: the Windows xHCI event provider gives completion codes only for commands (events 33 and 34), not for camera packets, so it cannot show the raw error code.
- PAUSED by the user 2027-01-01 01:39 (all work, another priority). The watch `pw.py` is stopped; its counts are kept in `pw_log.txt` (scratch folder). The bars came back at 00:45 and were still there at 01:39. Do not resume before the user says so. Next then: compare 00:45 and 00:54 with Windows events, and while bars last run `run_svc.py` (user's click) or a second USB camera. A suspect counts only if the failures go and come back with it.
- Resumed 2027-01-01 12:11 through the coordinator. The 12-hour camera watch was NOT restarted: auto mode blocked it, it needs the user's own yes. Event logs around 00:45 and 00:54 show no clear trigger (see the records).
- The user allowed the watch at 12:18 and asked to check the driver first. `pw.py 12` runs since 12:19 until about 00:20 (`pw_log.txt`, stop with `pw_stop.txt`). Driver check done (see the records): drivers healthy, but BIOS .113 came through Windows Update on 2026-12-09, the same morning as the USB drivers. New suspect. Going back with the BIOS or the update needs the user's own yes. Next: overnight Ubuntu run on the same BIOS (user boots it), service switch when bars show.
- Service test done 13:22 (see the records): vendor services ruled out, bars also on battery and after a restart. PC went down about 14:38, watch restarted 19:21 until 00:20 (`svc_watch.py`). Live camera through the Hub repair: 87 bars in, 0 out. Cause still open. Next, user only: overnight Ubuntu run on the same BIOS, or a second USB camera while bars show.
- User goes to Ubuntu for 2 hours: `sudo python3 cam.py --minutes 120 --no-video`, writes `E:/camtest/camtest-*/result.json` each minute. When they are back: read it and start `svc_watch.py` (set END) at once to see whether Windows still shows bars. Clean Ubuntu and bars after = offer removal of the Windows update (restore point, restart, user yes).
- Since 12:52 `svc_watch.py` (scratch folder) replaces `pw.py`: shared reader next to the Hub until 00:20, same `pw_log.txt`, stop with `pw_stop.txt`. The administrator part `svc.ps1` waits until about 15:38; the watcher makes `go.txt` at 5 bad pictures and the service switching starts. Steps in `svc_log.txt`, packets in `usb/usb-0101-123831.etl` (newest 250 MB). Older big recordings moved to `D:/mice_cam_recordings` with `sha256.txt`, because E: was nearly full.
- After that, each needs the user's yes: KB5135566 removed, an older Intel chipset driver, or a 3-hour Ubuntu run (`E:/camtest/cam.py`). Then a long run after the fix.

| File (this branch) | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/experiments/experiment-records.md` | 2026-12-31 section | done | qc --changed | this commit |
| `docs/changelog/entries/2026-12-27-grey-bars-source.md` | what was found | done | changelog build | this commit |
| `docs/CHANGELOG.md` | generated | done | changelog build | this commit |

- 2027-01-01 23:45: second Ubuntu run done, controller misses its time slot (3,896 against 72 transaction errors), see the records. Next: `svc_watch.py` counts in Windows until 2027-01-02 09:00; when bars show, fans full/normal test, then a second USB audio device on the same controller. BIOS reflash or MSI service only with the user's yes.

## Tried
- Tried 2026-12-31 20:37:17 claude (normal): usbipd, VBoxUSBMon and USB power saving off and on - failed: failed packets did not follow the switches
- Tried 2026-12-31 20:37:18 claude (hard): CPU heat and load as the trigger - failed: 7 minutes of full load and 97 C with 0 bad pictures

## 2027-01-02 cause found: cooling
- Reading both SSDs hard brings the bars; Cooler Boost removes them (3 rounds), Auto brings them back. Numbers: experiment-records.md, section 2027-01-02.
- Not the MSI AI Engine mode, not processor load, not the Windows driver. Own fan curve at 100% and 125% is not enough under this load.
- Open: which part overheats and why. Advice given to the user: MSI service if under warranty, Cooler Boost before camera use until then.
- MSI Center is back on AI Engine with fan Auto (the original). Logs: D:/MICE_USB_fault_log (private).
- Next: user decides on service; after a repair run burst_hold.py + io_load.py (copies in that folder) for 30 minutes on Auto. Then finish PR 747.
