# Camera UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: codex
Tier: simple
Queue: auto
Conversation: auto-202612121515
Lease-until: 2026-12-12 23:00 +0700
Status: doing
Waiting-for:
Updated: 2026-12-12 22:15 +0700
Branch: gemini/ui-queue-batch1-1212
Last commit: -
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + `en.json` parity + Help 4 languages) and `impeccable`/`animation-performance` design pass on `apps/camera/`.

## Next
1. Branch from `origin/main` (`git pull --ff-only` first). Read `docs/ai_rules/packs/ui_design.md` and `docs/systems/app-camera.md`; load `web-ui` + `motion` profiles from `config/skills_packs.json`.
2. Check all static/dynamic strings in `apps/camera/` across `en`/`th`/`zh`/`ja` + Help 4 languages; fix missing translations and responsive/motion issues using `themes.css` tokens.
3. Verify `1280x800` & `390x844`, Light & Dark, `prefers-reduced-motion`, console errors=0, before/after shots via `agent-browser` (`docs/experiments/experiment-records.md`).
4. Add changelog entry, run `python qc/run_qc.py --changed --quiet`, open PR with `auto-merge`.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
