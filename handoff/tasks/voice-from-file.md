# Voice: add a voice from a sound file

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-laptop
Lease-until: -
Status: doing
Waiting-for:
Updated: 2026-12-25 09:30 +0700
Branch: claude/voice-from-file-1225
Last commit: -
Plan: -

## Goal
User 2026-12-25 (thread "Make voice natural and playful"): give a sound file (mp3 or another format) of a voice the person is allowed to use, and use it as a voice on the Voice page.

## Requirements and decisions
- 2026-12-25, project thread: only voices with permission; no copying of Google's voice; the file stays on this PC, never in Git or the cloud; the default voice is not changed.

## Doing now
Plan (file: why; how it is checked):
- `apps/voice/voice_import.py`, `apps/voice/service.py`, `apps/voice/speaker.py`: check, cut and save a voice from a file; consent with owner and date; delete; `check_voice_import`.
- `apps/voice/app.js`, `apps/voice/index.template.html`, `apps/voice/style.css`, built `apps/voice/index.html`, `apps/voice/index.legacy.html`: the section on the Voice page.
- `apps/voice/lang/th.json`, `apps/voice/lang/ja.json`, `apps/voice/lang/zh.json`, `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/ja.html`, `apps/voice/help/zh.html`: four languages and Help.
- `main_python/hub_auth.py`, `main_python/main.py`: signed-in only, through the hub.
- `qc/checks/check_voice_import.py`: the check above.
- `docs/changelog/entries/2026-12-25-voice-from-file.md`, `docs/changelog/looks/voice-from-file-1225.json`, `docs/CHANGELOG.md`, `docs/systems/app-camera.md`, `docs/systems/app-voice.md`, `docs/systems/hub-apps.md`, `docs/systems/hub-auth.md`, `docs/systems/hub-web.md`, `docs/systems/qc.md`, `docs/systems/studio.md`: records and maps.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/voice_import.py` | see plan | done | changed QC | this branch |
| `apps/voice/service.py` | see plan | done | changed QC | this branch |
| `apps/voice/speaker.py` | see plan | done | changed QC | this branch |
| `apps/voice/app.js` | see plan | done | changed QC | this branch |
| `apps/voice/index.template.html` | see plan | done | changed QC | this branch |
| `apps/voice/style.css` | see plan | done | changed QC | this branch |
| `apps/voice/index.html` | see plan | done | changed QC | this branch |
| `apps/voice/index.legacy.html` | see plan | done | changed QC | this branch |
| `apps/voice/lang/th.json` | see plan | done | changed QC | this branch |
| `apps/voice/lang/ja.json` | see plan | done | changed QC | this branch |
| `apps/voice/lang/zh.json` | see plan | done | changed QC | this branch |
| `apps/voice/help/en.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/th.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/ja.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/zh.html` | see plan | done | changed QC | this branch |
| `main_python/hub_auth.py` | see plan | done | changed QC | this branch |
| `main_python/main.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_import.py` | see plan | done | changed QC | this branch |
| `docs/changelog/entries/2026-12-25-voice-from-file.md` | see plan | done | changed QC | this branch |
| `docs/changelog/looks/voice-from-file-1225.json` | see plan | done | changed QC | this branch |
| `docs/CHANGELOG.md` | see plan | done | changed QC | this branch |
| `docs/systems/app-camera.md` | see plan | done | changed QC | this branch |
| `docs/systems/app-voice.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-apps.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-auth.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-web.md` | see plan | done | changed QC | this branch |
| `docs/systems/qc.md` | see plan | done | changed QC | this branch |
| `docs/systems/studio.md` | see plan | done | changed QC | this branch |

## Next
Run changed QC, push, open the PR after the persona PR.

## Blocked
Nothing.

## Plan review
