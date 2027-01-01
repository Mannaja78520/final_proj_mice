# Voice: end the turn sooner on a complete saved question

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here. Part of a bigger task or waiting for one: python tools/handoff.py link <name> --part-of X --after Y -->
Owner: claude
Kind: project
Conversation:
Lease-until: 2027-01-02 03:21 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 02:36 +0700
Branch: claude/voice-speed
Last commit: -
Plan: -

## Goal
User 2027-01-01: "แล้ว voice งานอื่นๆ ส่วน voice การตอบการอะไรต่างๆอีกเพิ่มอีกได้ไหมขอทุกอย่างเพิ่มอีกได้ไหมดูยังช้า" (make the Voice answer faster).

## Requirements and decisions
- 2027-01-02: a saved question heard completely ends the turn after `conversation.completeSilenceMs` (800) instead of `endSilenceMs` (1500). 0 = off. Social replies (wholeQuestion) and a question that starts a longer saved one never end early.

## Objections
Risk: a visitor who pauses 0.8 s right after a complete saved question and then adds words is cut off. Said to the user with the result.

## Doing now
apps/voice/faq.py (complete_question), apps/voice/service.py (transcribe answers `complete`), apps/voice/app.js (shorter wait), config/voice.json, qc/checks/check_voice_early_hear.py.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |

## Next
1. Code, changed QC, change log, experiment record, PR.

## Blocked
- nothing
