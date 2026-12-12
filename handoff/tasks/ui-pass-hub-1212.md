# Hub UI: 4-language parity, Help, and reduced-motion design pass

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: normal
Queue: auto
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-12 21:54 +0700
Branch: gemini/ui-queue-batch1-1212
Last commit: -
Plan: -

## Goal
4-language UI (`th`/`en`/`zh`/`ja` static + dynamic + Help 4 languages) and `impeccable`/`animation-performance` design pass on Hub (`main_python/web/`).

## Next
1. Branch from `origin/main` (`git pull --ff-only` first). Read `docs/ai_rules/packs/ui_design.md` and `docs/systems/hub-web.md`; load `web-ui` + `motion` profiles from `config/skills_packs.json`.
2. Edit `main_python/web/parts/` & `help/parts/` (never built files), run `python tools/build_web.py`.
3. Verify 4 languages, `1280x800` & `390x844`, Light & Dark, `prefers-reduced-motion`, console errors=0, before/after shots via `agent-browser` (`docs/experiments/experiment-records.md`).
4. Add changelog entry, run `python qc/run_qc.py --changed --quiet`, open PR with `auto-merge`.

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
