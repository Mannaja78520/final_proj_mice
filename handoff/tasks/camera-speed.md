# Camera: faster and lighter, a little every free day

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 00:24 +0700
Branch: claude/camera-speed-0101
Last commit: -
Plan: -

## Goal
Owner 2027-01-01, project chat: "ลองสิแล้วไวกว่านี้กินน้อยกว่านี้ได้ไหมหาวิธีเพิ่มเรื่อยๆ ทุกวันหน่อยเอาเข้างานที่จะหาใหม่ดีขึ้นเรื่อยๆ ทุกวันตอนว่างๆ". Standing work: each free day make the camera a bit faster or lighter.

## Requirements and decisions
- 2027-01-01, owner: daily, when free. This task stays open until the owner stops it.
- One experiment per run: hypothesis, fixed inputs, before and after alternated, three runs. No real gain ends that approach, not the task; any real gain is taken, even 1% (user 2027-01-01).
- Made-up pictures and fake cameras only unless the owner allows the real one.

## Doing now
OpenCV one-thread decode (first run). Then take the top item under Next.

## File status
Baseline: origin/main

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/virtual_cam.py` | OpenCV decode, one thread | done | virtual_cam checks, decode timing | this checkpoint |
| `qc/checks/check_virtual_cam.py` | colour order and black bars | done | virtual_cam checks | this checkpoint |
| `docs/experiments/experiment-records.md` | numbers | done | not run | this checkpoint |
| `docs/changelog/entries/2027-01-01-vcam-opencv.md` | entry | done | build ran | this checkpoint |
| `docs/CHANGELOG.md` | built | done | build ran | this checkpoint |

## Facts found
- `apps/camera/virtual_cam.py` FrameDecoder: decode and resize is the main cost while a program reads; UnityCapture takes BGR.

## Done
- 2026-12-31: idle at 2 fps while unread (PR 774).
- 2027-01-01: OpenCV one thread, 1080p decode 24-26 ms to 10-12 ms CPU.

## Next
1. End-to-end run with a reader (fake relay, real driver): CPU of the whole pump before and after.
2. Repeat frames: with a 10 fps source the same picture is sent 30 times a second; measure what `cam.send` costs with a reader and whether the driver accepts fewer.
3. Add `opencv-python-headless` to the virtual-camera add-on (needs `requirements.lock`), so every PC gets the fast path.
4. 1080p to 720p: JPEG reduced decode (PyTurboJPEG scale 3/4 or 2/3) against cv2.
5. `apps/camera/cam_relay.py`: cost of capture and JPEG encode per camera (another task may own it: check the board first).

## Blocked
- nothing
