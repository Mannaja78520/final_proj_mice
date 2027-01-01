# Mix languages per job: measure first, port only real hot spots

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA3XNj7g2ks2rJB9Q4rgZwTKd
Lease-until: 2027-01-01 13:19 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 12:19 +0700
Branch: claude/lang-hotspots-0101
Last commit: -
Plan: -

## Goal
User 2027-01-01: mix programming languages per job. Move slow parts to C/C++, Rust or whatever suits each job best; profile first, port only where a measurement shows a clear gain, one part per PR, behaviour and tests unchanged, install stays one command, record numbers. Our apps only (no friend apps, not the NUC).

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
PR 1: `main_python/stream_audio.py` WAV mix and resample on numpy (C), pure Python fallback, same bytes (`check_stream_audio`). Virtual camera belongs to task camera-speed.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: d6f3aeea

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/stream_audio.py` | resample and mix on numpy, Python fallback | done | check_stream_audio pass | this checkpoint |
| `qc/checks/check_stream_audio.py` | numpy and Python give same bytes | done | pass | this checkpoint |
| `docs/experiments/experiment-records.md` | hot spot measurements | done | check_changelog pass | this checkpoint |
| `docs/changelog/entries/2027-01-01-wav-numpy.md` | change log entry | done | pass | this checkpoint |
| `docs/CHANGELOG.md` | rebuilt | done | pass | this checkpoint |

## Facts found
- apps/camera/cam_relay.py Mender.mend: 1.5 / 3.7 / 9.6 ms at 480p/720p/1080p, mostly JPEG decode
- main_python/motion_smooth.py Smoother.vias: 401 ms for 120 keys x 8 joints; has a JS twin

## Done
- numpy WAV path: 60 s stereo 2611 -> 349 ms; QC --changed 1045 pass, 5 fail (camera checks under load, change log before commit); those three check files alone 77 pass

## Next
1. Merge the PR, then measure the next hot spot (grey_lines byte mask)

## Blocked
nothing
