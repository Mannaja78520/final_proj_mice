/**
 * MICE QR Face Enrollment — Google Sheet & Drive Backup Web App
 *
 * Setup (once):
 * 1. Create a Google Sheet -> Extensions -> Apps Script -> paste this file.
 * 2. Run setupSheetAndFolder() once to create the header row & Drive photo folder.
 * 3. Deploy -> New deployment -> Web app -> Execute as: Me, Who has access: Anyone.
 * 4. Faces page -> Copy to Google Sheet and Drive: paste the /exec URL and the secret, tick the
 *    box and save. They stay in .local/ on that PC; never write them in config/ (public repo).
 */

var SHEET_NAME = 'FaceEnrollLog';
var FOLDER_NAME = 'MICE_Face_Enroll_Photos';
var SHARED_SECRET = ''; // Set a long random one and type the same on the Faces page; never commit it

function setupSheetAndFolder() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  if (sheet.getLastRow() === 0) {
    sheet.appendRow([
      'Timestamp',
      'Participant ID',
      'Person ID',
      'Alias',
      'Consent',
      'Party Mode',
      'Group Size',
      'Drive Photo URL',
      'Real Name',
      'Publish Consent'
    ]);
  }
  getOrCreateFolder_();
}

function getOrCreateFolder_() {
  var it = DriveApp.getFoldersByName(FOLDER_NAME);
  return it.hasNext() ? it.next() : DriveApp.createFolder(FOLDER_NAME);
}

function doPost(e) {
  try {
    var payload = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (SHARED_SECRET && payload.secret !== SHARED_SECRET) {
      return jsonOut_({ ok: false, error: 'unauthorized' });
    }
    var photoUrl = '';
    if (payload.photo_b64) {
      var raw = String(payload.photo_b64);
      var idx = raw.indexOf(',');
      if (idx !== -1) raw = raw.slice(idx + 1);
      var bytes = Utilities.base64Decode(raw);
      var safeName = (payload.participant_id || 'guest') + '_' + (payload.alias || 'face') + '.jpg';
      var blob = Utilities.newBlob(bytes, 'image/jpeg', safeName);
      var file = getOrCreateFolder_().createFile(blob);
      photoUrl = file.getUrl();
    }
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
    if (sheet.getLastRow() === 0) setupSheetAndFolder();
    else if (sheet.getLastColumn() < 10) {
      sheet.getRange(1, 9, 1, 2).setValues([['Real Name', 'Publish Consent']]);
    }
    sheet.appendRow([
      payload.timestamp || new Date().toISOString(),
      payload.participant_id || '',
      payload.person_id || '',
      payload.alias || '',
      payload.consent || 'consented',
      payload.party_mode || '',
      payload.group_size || '',
      photoUrl,
      payload.real_name || '',
      payload.publish_consent || 'declined'
    ]);
    return jsonOut_({ ok: true, photo_url: photoUrl });
  } catch (err) {
    return jsonOut_({ ok: false, error: String(err) });
  }
}

function jsonOut_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
