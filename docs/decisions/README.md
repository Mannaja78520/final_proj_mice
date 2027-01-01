# Decision records (ADR)

One file per big decision that stays true for a long time. Each is at most half a page:
Status, Context, Decision, Consequences. Numbered `0001-short-name.md`.

- Small or easy-to-undo choices stay in the task file.
- A record is not rewritten when the decision changes: add a new one and mark the old
  one `Superseded by NNNN`.
- This repo is public: no passwords, addresses of real devices or private data.

| No. | Decision |
| --- | --- |
| [0001](0001-friend-programs.md) | MICE links to friends' programs from outside, over HTTP |
| [0002](0002-continue-from-the-folder.md) | Any account or PC continues from the project folder |
| [0003](0003-alone-and-together.md) | Every app works alone and together, from one code base |
| [0004](0004-board-identity-is-the-chip.md) | A board is known by its chip; the bus id is only an address |
| [0005](0005-settings-live-in-config-files.md) | Settings, lists and choices live in config files |
