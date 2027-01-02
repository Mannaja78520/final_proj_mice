# MICE Faces (Reconize Watcher & QR Enrollment)

Watches Face_Regonize (:8000) via WebSocket/history/look, exposes loopback API (:8769), and provides four-language (`th`/`en`/`zh`/`ja`) self-service QR face enrollment with PDPA consent—via a public Google Apps Script web app as primary and local MICE enrollment as fallback.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8769` (`/present`, `/state`, `/presence`, `/rules`, `/enroll`, `/enroll/link`, `/enroll/config`, `/enroll/random`, `/enroll/check`)
- **Via Hub:** `http://127.0.0.1:8642/app/faces/` (`/api/faces/present`, `/api/faces/state`, `/api/faces/rules`, `/api/faces/enroll`, `/api/faces/enroll/link`, `/api/faces/enroll/config`, `/api/faces/enroll/random`, `/api/faces/enroll/check`)

Both Hub-started and standalone watchers run `CloudEnrollment` (`apps/faces/enroll_cloud.py`) on loopback, pulling queued Google sign-ups outbound without exposing any local port to the internet.

## Primary Google Apps Script Enrollment (Setup & Rollback)

**Which one to edit:** one spreadsheet with one bound Apps Script project (open it from **Extensions -> Apps Script**) and one web app. It serves the sign-up page, the MICE queue and the Sheet/Drive backup.

1. Create a Google Sheet and open **Extensions -> Apps Script**. Add `Code.gs` from `apps/faces/enroll_google_script.gs`, `JpegDecoder.gs` from `apps/faces/enroll_jpeg_decoder.gs`, `Backup.gs` from `apps/faces/enroll_backup_script.gs`, and the HTML file `enroll` from `apps/faces/enroll.html`.
2. In the Apps Script editor, add the **Drive API** service (v3) under **Services**. For a standard Google Cloud project, enable the Drive API there too. Create a Google Sheet and a staging folder in the deployment owner's **My Drive**. Check **Share** on each item and its parent folders. Use **Restricted** access with the deployment owner as the only person listed. Keep both items and the staged photos owner-only. The app checks Drive permissions and stops accepting or sending registrations if access is shared.
3. In the editor, run `setupOneScript` once and allow the permissions. It makes the secrets and folders itself and starts with intake paused. The properties it sets:
   - `SHEET_ID`: private spreadsheet ID (holds the `FaceEnrollQueue` tab)
   - `FOLDER_ID`: private staging Drive folder ID. The watcher moves staged photos to Drive Trash when a signup reaches a final state and retries cleanup if Drive is temporarily unavailable.
   - `SYNC_SECRET`: random 32–128 character secret shared only with the MICE PC
4. Choose **Deploy -> New deployment -> Web app**, **Execute as: Me**, and **Who has access: Anyone**. The first write creates the `FaceEnrollQueue` tab automatically.
   - Optional admin customization without editing HTML: add a `FaceEnrollConfig` tab (`Key` in column A, `Value` in column B) with any of `realNameShow`, `realNameRequired`, `aliasShow`, `aliasRequired`, `randomStyle` (`en` default or `lang`), `eventConsentShow`, `eventConsentRequired`, `eventConsentLabel`, `publishConsentShow`, `publishConsentRequired`, `publishConsentLabel`, `footerNote`, `rulesUrl` (`https://` PDF link hosted outside the private photo folder), and `rulesLinkText`.
   - `setupFormTabs()` (also run by `setupOneScript()`) makes three tabs once and never overwrites them: `FaceEnrollConfig` (tick boxes), `FaceEnrollQuestions` (ready-made rows such as email, shirt size or emergency contact, all unticked except food; run `setupFormTabs()` again to add ones missing from an older tab; one row per extra question: tick Show/Required, type `text`, `choice`, `multi` or `multi+text` (tick boxes plus a typing box), wording and `;`-separated choices in th/en/zh/ja) and `FaceEnrollTexts` (page wording per language, blank = built-in). The research consent is the event consent box with its wording in `FaceEnrollTexts`.
   - Answers are written to the private `FaceEnrollAnswers` tab, one row per registration, and are not sent to FaceReg. Food allergy and religion are sensitive data under PDPA: keep them optional. `rulesUrl` may be a Google Drive link shared as "anyone with the link can view". These settings apply to the Google page, not the local Wi-Fi fallback.
   - Biometric consent is required on the registration page. The event consent checkbox is separate and appears when `eventConsentShow` is true and its label is nonempty. `eventConsentRequired` determines whether guests must check it. The private signup record keeps the choice and the exact label shown.
   - Real name (optional by default) is stored in FaceReg `last_name` and the Sheet while public screens use only the alias (`first_name`). PDPA publication consent (`consented` / `declined`) is recorded separately and declining publication never blocks check-in. The watcher syncs existing aliases to `FaceEnrollTaken` so Google checks duplicates and generates cool unique random aliases even offline. `FaceEnrollTaken` holds a keyed hash of each nickname (HMAC-SHA256 with `SYNC_SECRET`), never the name itself, so update both together: the Apps Script first, then restart the watcher so it sends every name again.
5. On the MICE PC, save `{ "on": true, "url": "https://script.google.com/macros/s/<DEPLOYMENT_ID>/exec", "secret": "<SYNC_SECRET>" }` to `.local/faces_enroll_cloud.json` (gitignored; never commit URLs or secrets). Update the Apps Script and the watcher together so the watcher can publish complete aliases in batches.
6. Open `/app/faces/#join` (**Sign up a face**): the primary QR points to the Google web app, while **Local Wi-Fi fallback** retains `/app/faces/enroll.html`.

Intake has no limit by default. To cap it, add `maxPending` (waiting for MICE) or `maxPerDay` (new in 24 hours) to the `FaceEnrollConfig` tab; `0` means no limit. The page is public, so watch Drive space and set `INTAKE_PAUSED` to `true` if someone floods it. The app decodes the JPEG before staging it. After an interrupted upload, **Check registration status** can recover a photo that reached Drive even if MICE is offline. If Google confirms there is no reservation or the ten-minute reservation expires and Drive confirms the photo is missing, the guest can submit it again in the same browser tab under the same receipt. If a queued photo later goes missing, the watcher checks whether FaceReg already created the participant and reconciles consent before allowing a replacement. FaceReg checks for one face, assigns a suffix when the nickname is already in use, and returns the assigned nickname to the status page. On local Wi-Fi, a pending publication choice is retried by the watcher against the existing FaceReg participant, including when Google enrollment is off.

The optional Google Sheet and Drive copy is best effort. If the watcher stops between recording consent and sending the copy, the FaceReg entry and the Google receipt still survive. To update the separate backup web app, run `setupSheetAndFolder()` from its spreadsheet-bound editor to save the Sheet and folder IDs. In **Script Properties**, set `BACKUP_SECRET` to the secret already configured in Faces, and check that the backup Sheet and photo folder are private before deployment.

With an updated FaceReg backend and Apps Script deployment, possible duplicate enrollments from Google and the Wi-Fi form appear in **Reports → Duplicate review** for FaceReg admins. Generate a separate random URL-safe bearer (32–128 characters). Set it as `FACE_DUPLICATE_RELAY_TOKEN` in the FaceReg backend's private environment and as `alertToken` in the MICE PC's private cloud settings from step 5. Restart the FaceReg backend after changing its environment. The bearer grants access only to list and acknowledge opaque alerts. Keep it separate from the enrollment login and `SYNC_SECRET`.

The watcher retries pending alerts while Sheet sync is enabled, even if QR enrollment is paused. Check the Faces watcher log for missing credentials or failed requests. It records one row per alert in **FaceDuplicateAlerts** in the private enrollment Sheet, with the alert ID, UTC time and event type. Verify the guest in person before merging names in FaceReg.

### Rollback

1. Set the enrollment Apps Script property `INTAKE_PAUSED` to `true`. Shared Google links stop taking new signups, and guests can still check existing receipts. Point new guests to **Local Wi-Fi fallback** during the drain.
2. Keep the watcher running until the private `FaceEnrollQueue` tab has no `queued` or `staging` rows and its `Drive file` column is empty. The watcher checks an interrupted upload after its ten-minute reservation expires. A remaining file reference means staging or cleanup is still pending.
3. If the duplicate alert relay is deployed, briefly pause Wi-Fi enrollments at cutover and let any in-progress Wi-Fi submissions finish. Keep the watcher running until the authenticated FaceReg admin request `GET /api/duplicates/sheet-alerts` returns HTTP 200 with an empty list. That confirms alerts from the final signups were acknowledged. A request failure or nonempty list means the relay still needs to run.
4. Set `"on": false` in `.local/faces_enroll_cloud.json` (or remove the file). Resume venue Wi-Fi enrollment at `/app/faces/enroll.html`, now the MICE Hub primary QR. Standalone `/enroll` is for the MICE PC itself. With the relay off, staff review new alerts in **Reports → Duplicate review**. The optional **Copy to Google Sheet and Drive** deployment is separate.

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `Face_Regonize` (:8000) | Upstream | Identity matching, `/api/look`, `/api/people`, `/api/pdpa/record`, `/api/pdpa/status/{id}` |
| `apps/voice` | Downstream | Reads `/present` & `/state` to greet and address the speaker by alias |
| `apps/gacha` & `apps/all-jao` | Downstream | Resolves `@face` via Hub `/api/faces/present` for player/prize attribution |
| `Kittifirst/APOE` | Downstream | Dual-mode (`auto`/`hub`/`direct`) reads `/present` (alias/id only) |
| `Kittifirst/Photobooth-APOE` | Downstream | Dual-mode Face Gate checks `/present` + links guests to `/enroll` |
| `apps/camera` | Upstream | Shared camera frames via Hub `cam_relay` (`/api/dev/cam.stream`) |

## What Face_Regonize has today

Read in their code on 2027-01-01, not run live. MICE uses a route only once their `/openapi.json` lists it.

| Their route | `main` (c847deb) | `feature/visitor-codename` |
| --- | --- | --- |
| `POST /api/look`, `GET /api/node/{id}/present`, `call_as` | yes | yes |
| `POST /api/visitors/identify`, `GET /api/visitors` | no | yes |
| `/api/zones/names`, `/present`, `/players`, `/plays` (camera places, "who is playing") | no | yes |

- A PC that runs their `main` has no codenames, camera places or player picking.
- Their `/api/look` never keeps a picture. The "keep pictures" switch then only keeps MICE's own sighting pictures.

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/faces.json`) and machine-private `.local/` files rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
