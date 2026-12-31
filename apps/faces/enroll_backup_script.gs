/**
 * MICE QR Face Enrollment — Google Sheet & Drive Backup Web App
 *
 * Setup (once):
 * 1. Create a Google Sheet -> Extensions -> Apps Script -> paste this file.
 * 2. Run setupSheetAndFolder() from the editor to save the private Sheet and folder IDs.
 *    In Project Settings, set BACKUP_SECRET to the same secret used by the Faces page.
 * 3. Deploy -> New deployment -> Web app -> Execute as: Me, Who has access: Anyone.
 * 4. Faces page -> Copy to Google Sheet and Drive: paste the /exec URL and the secret, tick the
 *    box and save. They stay in .local/ on that PC; never write them in config/ (public repo).
 */

var SHEET_NAME = 'FaceEnrollLog';
var FOLDER_NAME = 'MICE_Face_Enroll_Photos';
var BACKUP_HEADER = [
  'Timestamp', 'Participant ID', 'Person ID', 'Alias', 'Consent', 'Party Mode',
  'Group Size', 'Drive Photo URL', 'Real Name', 'Publish Consent', 'Event Consent', 'Event Consent Label'
];

function setupSheetAndFolder() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss) throw new Error('Run setup in the spreadsheet’s bound script editor');
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('BACKUP_FOLDER_ID');
  var folder = id ? DriveApp.getFolderById(id) : getOrCreateFolder_();
  backupSheet_(ss);
  props.setProperties({ BACKUP_SHEET_ID: ss.getId(), BACKUP_FOLDER_ID: folder.getId() });
}

function backupSheet_(ss) {
  var sheet = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(BACKUP_HEADER);
  } else if (sheet.getLastColumn() < BACKUP_HEADER.length) {
    var prior = sheet.getLastColumn();
    sheet.getRange(1, prior + 1, 1, BACKUP_HEADER.length - prior).setValues([BACKUP_HEADER.slice(prior)]);
  }
  return sheet;
}

function getOrCreateFolder_() {
  var it = DriveApp.getFoldersByName(FOLDER_NAME);
  return it.hasNext() ? it.next() : DriveApp.createFolder(FOLDER_NAME);
}

function doPost(e) {
  try {
    var payload = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    var props = PropertiesService.getScriptProperties();
    var secret = props.getProperty('BACKUP_SECRET');
    if (!secret || !payload || payload.secret !== secret) {
      return jsonOut_({ ok: false, error: 'unauthorized' });
    }
    var sheetId = props.getProperty('BACKUP_SHEET_ID');
    var folderId = props.getProperty('BACKUP_FOLDER_ID');
    if (!sheetId || !folderId) return jsonOut_({ ok: false, error: 'backup is not configured' });
    var ss = SpreadsheetApp.openById(sheetId);
    var folder = DriveApp.getFolderById(folderId);
    var sheet = backupSheet_(ss);
    var photoUrl = '';
    if (payload.photo_b64) {
      var raw = String(payload.photo_b64);
      var idx = raw.indexOf(',');
      if (idx !== -1) raw = raw.slice(idx + 1);
      var bytes = Utilities.base64Decode(raw);
      var safeName = (payload.participant_id || 'guest') + '_' + (payload.alias || 'face') + '.jpg';
      var blob = Utilities.newBlob(bytes, 'image/jpeg', safeName);
      var file = folder.createFile(blob);
      photoUrl = file.getUrl();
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
      payload.publish_consent || 'declined',
      typeof payload.event_consent === 'boolean' ? payload.event_consent : '',
      payload.event_consent_label || ''
    ].map(function (value) {
      return typeof value === 'string' && /^\s*[=+\-@]/.test(value) ? "'" + value : value;
    }));
    return jsonOut_({ ok: true, photo_url: photoUrl });
  } catch (_) {
    return jsonOut_({ ok: false, error: 'backup failed' });
  }
}

function jsonOut_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
