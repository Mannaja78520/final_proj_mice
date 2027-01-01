# 0001. MICE links to friends' programs from outside, over HTTP

**Status:** Accepted. In force since September 2026, written down on 2027-01-01.

## Context

MICE must work together with programs that friends own and keep developing: Reconize
(face recognition), All-Jao Games and Photobooth. More may come. Their updates can wipe
local edits (Reconize runs `git checkout --detach`), and a local patch made here was
already lost that way. Reading Reconize's database for long would block its own writes.

## Decision

- Each program is one entry in `config/partners.json`. It starts from its own folder.
- MICE talks to it over HTTP. MICE never opens its database and does not patch its code.
- A feature we asked a friend to build is used only after their `/openapi.json` lists it.
- A game page is served through the hub (`/play/<id>/`), which adds our reporting script
  on the way. Their files stay as they are.

## Consequences

- Friends update freely, and MICE keeps working as long as their HTTP routes stay.
- A new program is mostly one new entry. A new kind of link still needs code.
- MICE cannot do what their program does not offer. We ask them, and wait.
- A renamed route or field on their side breaks the link until the entry is edited.
- One exception, run by hand and removable: `tools/friend_camera_turn/` adds one script
  line to the built page of an installed booth that is too old to turn its camera.
