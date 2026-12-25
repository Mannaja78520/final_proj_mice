# Who was seen tab, face picture fix, and fewer wrong sighting records

Owner:
Status: doing
Branch: claude/faces-sightings-view

## Goal
The user could not see the saved sightings in the app, the face pictures were broken, and the sighting log
held records that were only the back of a head (user 2026-12-25).

## Requirements and decisions
- Face features (boxes, names, engaged tag, saved pictures) belong in the face app (user, 24-25 Dec).

## Doing now
apps/faces/sight_log.py and service.py and main_python/hub_api_faces.py: serve the newest sightings and their
pictures (hub sign-in only). apps/faces/index.html and apps/faces/lang: the Who was seen tab and the same-host
frame. apps/faces/friend_api.py and config/partners.json: drop an unnamed face under 0.65 detector confidence;
sight_log.py: no "unknown" record on the spot a name was just written. apps/faces/help/ and apps/faces/lang/ (all four languages),
docs/friend/reconize_help_package/help/: say so. Check: qc/checks/check_faces_sight_log.py.

## Next
1. QC green, PR, auto-merge.
2. Mirror toggle per camera at the source picture; camera watch page delay (own branches).
