# Robot voice: OmniVoice as the default voice, tunable on the Voice page

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 14:00 +0700
Branch: claude/voice-omni-provider-1226
Last commit: ecbd0bda
Plan: -

## Goal
The robot's Thai voice sounds natural and answers fast, and the owner can tune it on the Voice page.

## Requirements and decisions
- 2026-12-26, user (project thread, voice notes): the fast samples sound more natural, make them the default and make it faster again.
- 2026-12-26, user: the split between เยี่ยมชม is wrong; make the voice a little less stiff; wants to adjust it without help.
- 2026-12-26, user: the drawn-out spellings come out broken, so they are dropped.
- 2026-12-26, coordinator: add OmniVoice as a voice provider, default, with automatic fallback when the model or free graphics memory is missing, without closing other programs; non-commercial licence (CC BY-NC), the user was told; weights and audio stay out of git.
- Open: how natural it sounds is judged by the user's ear; no person has listened to the new samples yet.

## Doing now
Deliver by PR, then rebuild and restart the Hub and the voice helper, set the voice in the active profile and check it live.
