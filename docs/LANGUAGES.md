# Adding a language to the hub pages

The pages (Home, Tools, Studio, Voice, Prize machines, Help, ...) have a language
picker beside "Show technical details". Thai is the default; English and any
other pack appear in the picker by themselves. **Adding a language = adding one
file.** No code change, no rebuild of the pages.

1. `python tools/lang.py new fr "Français"` creates `shared/web/lang/fr.json`
   with every text the pages carry, each empty.
2. Fill in the values (or hand `python tools/lang.py missing fr` to a translator).
   An empty or missing entry just keeps the page's own text, so a half-finished
   pack never breaks a page; texts that are not in the pack stay as written.
3. `python tools/lang.py list` shows how complete each pack is;
   `python tools/lang.py check` validates them (QC runs the same checks).
4. Reload the hub page: the new language is in the picker. One pick is shared by the hub
   and every app on the PC (`/api/lang`, user 2026-12-10).

## Starting language and locked apps (user 2026-12-13)

The Hub's **Settings** tab has a **Language** card (log in to change it):

- **Starting language**: what a browser that never picked starts in. Shipped default in
  `config/lang.json` (`th`); a change is kept on this PC in `DATA/.local/lang_settings.json`
  (`MICE_LANG_CONFIG` moves it). `MICE_LANG=<code>` (environment) still wins
  (`off` shows the pages exactly as written, used by QC).
- **One line per app**: "Follows the hub" (the shared pick) or one language. A locked app
  always shows that language and its picker is greyed out; every other app keeps following
  the shared pick. Only apps with their own `lang/` folder are listed (Photobooth is not).

`GET /api/lang/settings` reads it (open), `POST` changes it (login).
`/lang/index.json?page=<address>` answers `locked` for a page of a locked app.
Code: `main_python/lang_settings.py`; check: `check_lang_lock`.

## One file per language per app

`shared/web/lang/<code>.json` holds the hub pages (Home, Tools, Settings, Help) and shared
parts. Every app keeps its own texts next to it, so an app folder carries its translations:
`apps/<id>/lang/<code>.json` (`{"strings": {...}}`, no `name`). A page asks for
`/lang/<code>.json?page=<its address>`; the hub lays that app's file over the shared one
(`main_python/lang_packs.py`). A text used by two apps or by the hub stays in the shared pack.
Photobooth is not split. The Help pages of each app are already per app (`apps/<id>/help`).

- `python tools/lang.py list` shows every pack (shared and per app);
  `python tools/lang.py missing ja gacha` lists one app's gaps (leave the app off for all).
- `python tools/lang.py new fr "Français"` starts the shared pack and every app's pack, empty.
- For a translator who prefers a spreadsheet: `python tools/lang.py export gacha` writes `gacha-translations.csv`
  (one row per text, a column per language, opens in Excel); after editing, `python tools/lang.py import gacha gacha-translations.csv`
  puts it back (empty cells change nothing). Reload the page to see it; no rebuild.
- `python tools/lang_batch.py batch.json --app gacha` adds translations to one app's packs.

Keys are the page's own text, exactly (spacing does not matter). The Thai
texts pages carry are keys of `en.json`, so every pack can turn them too.
Not covered: the friend's apps (Reconize, Photobooth, All-Jao), which have their own text.
A new page text is a new key; add it to `th.json` (and `en.json` if it is Thai).
