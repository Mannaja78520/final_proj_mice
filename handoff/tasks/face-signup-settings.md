# face-signup-settings - organizer sets sign-up questions, wording and consents in the Sheet

Owner: claude:enroll-cloud
Conversation: session_019omLJhadCx2Cprq5EwqPJu
Lease-until:
Status: doing
Waiting-for: ci
Updated: 2027-01-02 05:41 +0700
Branch: claude/enroll-page-themes
Last commit: f240049e
Plan:

## Requirements and decisions
- User (2027-01-01, thread "Find Google Sheet sign-up script"): extra questions an organizer ticks in the Sheet without a redeploy; wording per language; research and publication consent, each required or optional; link to the full terms on Drive.
- User (2027-01-02): food is required, three ticks (no allergy, vegetarian, Islamic) plus a typing box for everyone.

## Objections
- Religion and food allergy are sensitive data under PDPA: religion is off by default and both stay optional apart from the food question the user made required (`apps/faces/enroll_google_script.gs`). Told the user in the thread.
- The face consent stays required on top of the two new consents: without it nothing may be stored (`apps/faces/enroll.html`).
- The local Wi-Fi fallback does not show the new questions (`apps/faces/enroll.py`); these settings are for the Google page.

## Goal
The one live sign-up script has those settings and its three tabs exist in the one Sheet.

## Doing now
- What: settings, questions and wording tabs; answers tab.
- Files: apps/faces/enroll.html, apps/faces/enroll_google_script.gs, apps/faces/README.md, apps/faces/help/th.html, apps/faces/help/en.html, apps/faces/help/zh.html, apps/faces/help/ja.html (the friend Help copy too), qc/checks/check_face_enroll.py.
- How checked: check_face_enroll, browser pictures, then the live page after deploy.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/faces/enroll_google_script.gs | tabs, answers, consent labels | done | check_face_enroll | this branch |
| apps/faces/enroll.html | question fields, wording | done | check_face_enroll, browser | this branch |
| apps/faces/README.md, help/*.html | explain the tabs | done | changed QC | this branch |
| qc/checks/check_face_enroll.py | organizer question test | done | itself | this branch |
| docs/changelog/looks/enroll-page-themes.json | look review of the new fields (2 rounds, all answered) | done | web_look status complete | this checkpoint |

## Facts found
- `apps/faces/enroll_google_script.gs` `setupFormTabs` makes the three tabs and never overwrites one.

## Done
- Live web app version 5 deployed and the three tabs created (2027-01-02 05:38); page opened and seen, no real submission.

## Next
1. web_look record on the laptop, then PR 819 ready with label auto-merge.

## Blocked
- nothing
