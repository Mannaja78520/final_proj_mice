# face-signup-settings - organizer sets sign-up questions, wording and consents in the Sheet

Kind: project
Tier: normal
Status: doing

## Requirements and decisions
- User (2027-01-01, thread "Find Google Sheet sign-up script"): extra questions an organizer ticks in the Sheet without a redeploy; wording per language; research and publication consent, each required or optional; link to the full terms on Drive.
- User (2027-01-02): food is required, three ticks (no allergy, vegetarian, Islamic) plus a typing box for everyone.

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
