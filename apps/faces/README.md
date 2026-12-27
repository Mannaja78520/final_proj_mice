# MICE Faces (Reconize Watcher & QR Enrollment)

Watches Face_Regonize (:8000) via WebSocket/history/look, exposes loopback API (:8769), and provides four-language (`th`/`en`/`zh`/`ja`) self-service QR face enrollment with PDPA consent—via a public Google Apps Script web app as primary and local MICE enrollment as fallback.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8769` (`/present`, `/state`, `/presence`, `/rules`, `/enroll`, `/enroll/link`, `/enroll/check`)
- **Via Hub:** `http://127.0.0.1:8642/app/faces/` (`/api/faces/present`, `/api/faces/state`, `/api/faces/rules`, `/api/faces/enroll`, `/api/faces/enroll/link`)

Both Hub-started and standalone watchers run `CloudEnrollment` (`apps/faces/enroll_cloud.py`) on loopback, pulling queued Google sign-ups outbound without exposing any local port to the internet.

## Primary Google Apps Script Enrollment (Setup & Rollback)

Deploy enrollment separately from `apps/faces/enroll_backup_script.gs` so existing Sheet/Drive backup stays untouched:

1. Create a standalone Google Apps Script project (or separate attached project), add `Code.gs` from `apps/faces/enroll_google_script.gs`, and add an HTML file named `enroll.html` (Apps Script name `enroll`) from `apps/faces/enroll.html`.
2. Create a **private** Google Sheet and a **private** Google Drive staging folder (`Restricted` — never `Anyone with the link`).
3. In Apps Script **Project Settings -> Script Properties**, set:
   - `SHEET_ID`: private spreadsheet ID (holds the `FaceEnrollQueue` tab)
   - `FOLDER_ID`: private staging Drive folder ID. The watcher moves staged photos to Drive Trash when a signup reaches a final state and retries cleanup if Drive is temporarily unavailable.
   - `SYNC_SECRET`: random 32–128 character secret shared only with the MICE PC
4. Choose **Deploy -> New deployment -> Web app**, **Execute as: Me**, and **Who has access: Anyone**. The first write creates the `FaceEnrollQueue` tab automatically.
5. On the MICE PC, save `{ "on": true, "url": "https://script.google.com/macros/s/<DEPLOYMENT_ID>/exec", "secret": "<SYNC_SECRET>" }` to `.local/faces_enroll_cloud.json` (gitignored; never commit URLs or secrets).
6. Open `/app/faces/#join` (**Sign up a face**): the primary QR points to the Google web app, while **Local Wi-Fi fallback** retains `/app/faces/enroll.html`.

Google accepts up to 200 pending registrations and 500 new registrations in a rolling 24-hour period. When a nickname is already in use, FaceReg adds a suffix and the Google status page displays the assigned nickname.

The existing optional Google Sheet and Drive copy is best effort. If the watcher stops between recording consent and sending the copy, the FaceReg entry and the Google receipt still survive.

### Rollback

1. Set the enrollment Apps Script property `INTAKE_PAUSED` to `true`. Shared Google links stop taking new signups, and guests can still check existing receipts. Point new guests to **Local Wi-Fi fallback** during the drain.
2. Keep the watcher running until the private `FaceEnrollQueue` tab has no `queued` rows and its `Drive file` column is empty. A remaining file reference means cleanup is still pending.
3. Set `"on": false` in `.local/faces_enroll_cloud.json` (or remove the file). The primary QR reverts to local MICE Wi-Fi enrollment (`/app/faces/enroll.html` or standalone `/enroll`). The optional **Copy to Google Sheet and Drive** deployment is separate.

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `Face_Regonize` (:8000) | Upstream | Identity matching, `/api/look`, `/api/people`, `/api/pdpa/record`, `/api/pdpa/status/{id}` |
| `apps/voice` | Downstream | Reads `/present` & `/state` to greet and address the speaker by alias |
| `apps/gacha` & `apps/all-jao` | Downstream | Resolves `@face` via Hub `/api/faces/present` for player/prize attribution |
| `Kittifirst/APOE` | Downstream | Dual-mode (`auto`/`hub`/`direct`) reads `/present` (alias/id only) |
| `Kittifirst/Photobooth-APOE` | Downstream | Dual-mode Face Gate checks `/present` + links guests to `/enroll` |
| `apps/camera` | Upstream | Shared camera frames via Hub `cam_relay` (`/api/dev/cam.stream`) |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/faces.json`) and machine-private `.local/` files rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
