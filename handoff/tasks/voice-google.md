# Voice: optional Google AI Studio voices

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: in progress
Waiting-for:
Updated: 2026-12-25 06:56 +0700
Branch: claude/voice-google-1225
Last commit: 37352a74
Plan: -

## Goal
The owner can easily use a Google AI Studio voice, live or with lines made ahead, on the Voice page.

## Requirements and decisions
- 2026-12-25, project thread: optional only, default voice unchanged; easy setup on the Voice page.
- 2026-12-25: live speaking and sending a registered person's name are admin switches, off by default; a free key gets no names ("คุณพี่"); only text is sent.
- 2026-12-25: never switch voice in the middle of a conversation, also when the network drops.
- 2026-12-25: keys stay on this PC, never in git or logs; the owner creates the key; a stand-in server until a key exists.

## Doing now
QC and pull request, stacked on claude/voice-from-file-1225.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/voice/google_voice.py | new: settings, name removal, lines made ahead | done | check_voice_google 27/0 | 37352a74 |
| apps/voice/speaker.py, providers.py, service.py, answerer.py, face_link.py | use it; request shape per Google docs | done | check_voice_google, check_voice_styles 55/0 | 37352a74 |
| main_python/hub_auth.py | /api/voice/google needs sign-in | done | check_hub_auth passed (changed QC) | 37352a74 |
| apps/voice UI, lang, help, built pages | Google card; page findings fixed | done | web_look 2 rounds, phone view checked | this commit |
| qc/checks/check_voice_google.py, check_voice_styles.py | stand-in test; live switch on in the old test | done | pass | this commit |
| docs/changelog entry, this file | records | done | changed QC | this commit |

## Facts found
- Google speech API (docs read 2026-12-25): POST /v1beta/interactions; Thai only on the newest speech model; free-tier text may be used to improve Google products; API terms forbid apps likely used by people under 18.

## Done
- Code, UI, 4-language help; stand-in test passes.

## Next
Stopped 2026-12-25 09:15 because the owner is shutting the laptop down. Committed locally, not pushed (changed QC is red: 8 failures). After voice-from-file lands: merge it, fix the failures, QC, push, PR.

## Blocked
- A real Google key (owner) for the live proof only.
