# Look at a changed web page the way a customer does

Status: doing
Tier: hard
Kind: project
Branch: claude/web-look-1223
Owner: claude
Updated: 2026-12-24 00:39 +0700
Last commit: 94450eec
Plan:

## Requirements and decisions
- man, 2026-12-23 23:50: every AI, not only Claude, must look at the web page or app after changing it. It may not crash and still look odd to a real customer.
- Measured since 2026-12-13, chats that changed a web page / opened a browser after the last edit / looked at a picture after it: Claude 49/26/18, Gemini 8/3/1, Codex 6/2/0. The old check reads only what the AI wrote.

## Plan
1. A tool takes phone and desktop pictures of the page and proves that the new lines reached the browser. A machine does this, so no AI can claim it without doing it.
2. An AI of another vendor looks as a first-time visitor and must quote text from each picture.
3. Each finding is fixed or answered with a reason. Two rounds, then stop.
4. A QC check compares the record with the branch, on the PC and on GitHub.
5. Prove it with a page that was made ugly on purpose.

Could go wrong: no AI is free to look (the author's own vendor in a fresh chat is the last choice); a merge of main asks for new pictures (only the branch's own lines count); an AI writes the record by hand (possible, the rule forbids it, and the picture codes make it visible).

## Not in this task
- Prasan and the friend apps have their own repos. The tool can take pictures of any address, but the check does not run there yet.

## Acceptance
- [x] An old copy of the page is refused (live: the template was changed but not built)
- [x] Overlapping buttons and unreadable text are found by the other AI (live, Gemini, and Claude three times out of three)
- [x] Independent review: Gemini, round 3 APPROVE (rounds 1 and 2 found gaps, all closed with a test)
- [x] `run_qc.py --changed`: 703 passed, 0 failed (2026-12-24)
- [ ] Merged

## Facts found
- `tools/ai_advisor.py` ran Gemini through cmd.exe, which ends the command at the first new line. Gemini got only line 1 of every question with more lines. Fixed here.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `tools/web_look.py` | new tool | done | live run, `web_look` check | this branch |
| `qc/checks/check_web_look.py` | new check | done | runs | this branch |
| `tools/ai_advisor.py` | no shell | done | live run | this branch |
| `qc/checks/check_ai_model_tiers.py` | test for no shell | done | runs | this branch |
| `docs/ai_rules/packs/ui_design.md` | step 5 | done | read | this branch |
| `docs/systems.json`, `docs/systems/` | new files listed | done | `systems` check | this branch |
