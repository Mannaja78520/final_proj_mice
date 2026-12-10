# Security-question password recovery

Owner: claude
Conversation: cse_019omLJi1DYsp8Sk3cUECYD8
Lease-until: 2026-12-11 03:04 +0700
Status: doing
Updated: 2026-12-11 02:19 +0700
Branch: <branch, or main>
Last commit: 8f2ba494
Plan: <plan ids, e.g. A45-11>

## Goal
<the user's ask, in their words if possible>


## Doing now
Open the PR and label auto-merge (GitHub runs full QC).

## File status
Baseline: 6614af0a, merged with origin/main 9289bfe4.

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `main_python/hub_questions.py` | question storage | done | scoped QC (fakes) | this checkpoint |
| `main_python/hub_auth.py` | accounts keep hashed answers | done | scoped QC (fakes) | this checkpoint |
| `main_python/main.py` | /api/recovery/questions, ask, answer; GET list allowed | done | scoped QC (fakes) | this checkpoint |
| `config/security_questions.json` | 8 questions, pick 3 | done | scoped QC (fakes) | this checkpoint |
| `shared/web/mice-password.js` | dialogs | done | scoped QC (fakes) | this checkpoint |
| `shared/web/lang (th, zh, ja + help)` | strings | done | scoped QC (fakes) | this checkpoint |
| `main_python/web/help/parts/accounts.html` | Help | done | scoped QC (fakes) | this checkpoint |
| `qc/checks/check_hub_login.py` | tests; own test account | done | scoped QC (fakes) | this checkpoint |
| `qc/checks/check_hub_login_page.py` | browser flow | done | scoped QC (fakes) | this checkpoint |
| `docs/changelog/entries/2026-12-04-security-questions.md` | change log | done | scoped QC (fakes) | this checkpoint |
| `generated web, docs/systems, API docs` | rebuilt | done | scoped QC (fakes) | this checkpoint |

## Done
- Fixed: GET of the question list was refused (POST only), so the setup box never opened.
- check_hub_login, check_hub_login_page, check_language, check_rc_watchdog pass on the PC.

## Next
1. PR, label auto-merge, watch full-qc.

## Blocked
- nothing
