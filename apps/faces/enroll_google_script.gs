/**
 * Anonymous FaceReg signup and private delivery queue. Deploy separately
 * from enroll_backup_script.gs; see apps/faces/README.md for configuration.
 */

var SIGNUP_TAB = 'FaceEnrollQueue';
var SIGNUP_HEADER = ['Receipt', 'Received', 'Request', 'Drive file', 'State', 'Claim', 'Until', 'Result'];
var SIGNUP_MAX_BYTES = 1024 * 1024;
var SIGNUP_LIMITS = { pending: 200, daily: 500, leaseMs: 120000 };
var SIGNUP_RECEIPT = /^r[a-f0-9]{32}$/;
var SIGNUP_CLAIM = /^l[a-f0-9]{32}$/;
var SIGNUP_ALIAS = /^[\p{L}\p{N}_\-\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF ]{1,40}$/u;

function doGet() {
  return HtmlService.createHtmlOutputFromFile('enroll')
    .setTitle('Face Check-in — MICE')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function cleanAlias_(value) {
  if (typeof value !== 'string') return null;
  var text = value.normalize ? value.normalize('NFC').trim() : value.trim();
  return text;
}

function sameSecret_(provided, expected) {
  if (typeof provided !== 'string' || typeof expected !== 'string' || expected.length < 32) return false;
  var diff = provided.length ^ expected.length;
  var len = Math.max(provided.length, expected.length);
  for (var i = 0; i < len; i++) {
    diff |= (provided.charCodeAt(i) || 0) ^ (expected.charCodeAt(i) || 0);
  }
  return diff === 0;
}

function signupStore_(createIfMissing) {
  var props = PropertiesService.getScriptProperties();
  var sheetId = props.getProperty('SHEET_ID');
  var folderId = props.getProperty('FOLDER_ID');
  if (!sheetId || !folderId || (props.getProperty('SYNC_SECRET') || '').length < 32) {
    throw new Error('FaceReg queue is not configured');
  }
  var folder = DriveApp.getFolderById(folderId);
  if (folder.getSharingAccess() !== DriveApp.Access.PRIVATE
      || DriveApp.getFileById(sheetId).getSharingAccess() !== DriveApp.Access.PRIVATE) {
    throw new Error('FaceReg queue storage must be private');
  }
  var ss = SpreadsheetApp.openById(sheetId);
  var sheet = ss.getSheetByName(SIGNUP_TAB);
  if (!sheet && createIfMissing) {
    sheet = ss.insertSheet(SIGNUP_TAB);
    sheet.appendRow(SIGNUP_HEADER);
    sheet.setFrozenRows(1);
  }
  if (sheet && sheet.getLastRow() === 0 && createIfMissing) {
    sheet.appendRow(SIGNUP_HEADER);
    sheet.setFrozenRows(1);
  }
  return { sheet: sheet, folder: folder };
}

// Run from the editor before deploying (also self-initializes under lock on first write).
function setupEnrollment_() {
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    signupStore_(true);
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
}

function signupLocked_(work) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(8000)) return { status: 'busy' };
  try {
    var store = signupStore_(true);
    var values = store.sheet.getDataRange().getValues();
    var rows = values.length > 1 ? values.slice(1) : [];
    var result = work(store, rows);
    SpreadsheetApp.flush();
    return result;
  } finally {
    lock.releaseLock();
  }
}

function signupPublicResult_(row) {
  if (row[4] === 'synced') return { status: 'synced', alias: JSON.parse(row[7]) };
  if (row[4] === 'queued') return { status: 'queued' };
  return { status: row[4] };
}

function signupPhoto_(photo) {
  var prefix = 'data:image/jpeg;base64,';
  if (typeof photo !== 'string' || photo.indexOf(prefix) !== 0
      || photo.length > prefix.length + 4 * Math.ceil(SIGNUP_MAX_BYTES / 3)) return null;
  var raw = photo.slice(prefix.length);
  if (raw.length % 4 !== 0 || !/^[A-Za-z0-9+/]+={0,2}$/.test(raw)) return null;
  var bytes = Utilities.base64Decode(raw);
  if (bytes.length < 256 || bytes.length > SIGNUP_MAX_BYTES
      || (bytes[0] & 255) !== 255 || (bytes[1] & 255) !== 216 || (bytes[2] & 255) !== 255
      || (bytes[bytes.length - 2] & 255) !== 255 || (bytes[bytes.length - 1] & 255) !== 217) return null;
  return bytes;
}

function submitSignup(payload) {
  if (!payload || typeof payload.receipt !== 'string' || !SIGNUP_RECEIPT.test(payload.receipt)) return { status: 'invalid' };
  if (payload.consent !== true) return { status: 'consent' };
  var alias = cleanAlias_(payload.alias);
  if (alias === null || (alias && !SIGNUP_ALIAS.test(alias))) return { status: 'alias' };
  if (payload.party_mode !== 'solo' && payload.party_mode !== 'group') return { status: 'invalid' };
  try {
    var bytes = signupPhoto_(payload.photo_b64);
    if (!bytes) return { status: 'photo' };
    return signupLocked_(function (store, rows) {
      var old = rows.find(function (row) { return row[0] === payload.receipt; });
      if (old) return signupPublicResult_(old);
      var now = Date.now();
      var pending = rows.filter(function (row) { return row[4] === 'queued'; }).length;
      var today = rows.filter(function (row) { return now - (Number(row[1]) || 0) < 86400000; }).length;
      if (pending >= SIGNUP_LIMITS.pending || today >= SIGNUP_LIMITS.daily) return { status: 'busy' };

      // A lost Sheet write must not make a second Drive copy on retry.
      var name = payload.receipt + '.jpg';
      var candidates = store.folder.getFilesByName(name);
      var file = candidates.hasNext() ? candidates.next()
        : store.folder.createFile(Utilities.newBlob(bytes, 'image/jpeg', name));
      if (file.getSharingAccess() !== DriveApp.Access.PRIVATE) {
        try { file.setTrashed(true); } catch (_) {}
        return { status: 'busy' };
      }
      var request = { alias: alias, consent: true, party_mode: payload.party_mode,
        group_size: payload.party_mode === 'group' ? 2 : 1 };
      store.sheet.appendRow([payload.receipt, now, JSON.stringify(request), file.getId(), 'queued', '', 0, '']);
      return { status: 'queued' };
    });
  } catch (_) {
    return { status: 'busy' };
  }
}

function signupStatus(receipt) {
  if (typeof receipt !== 'string' || !SIGNUP_RECEIPT.test(receipt)) return { status: 'missing' };
  try {
    var sheet = signupStore_(false).sheet;
    if (!sheet || sheet.getLastRow() < 2) return { status: 'missing' };
    var match = sheet.getRange(2, 1, sheet.getLastRow() - 1, 1)
      .createTextFinder(receipt).matchEntireCell(true).findNext();
    return match ? signupPublicResult_(sheet.getRange(match.getRow(), 1, 1, SIGNUP_HEADER.length).getValues()[0])
      : { status: 'missing' };
  } catch (_) {
    return { status: 'busy' };
  }
}

function dropMissingBlob_(receipt, claim) {
  signupLocked_(function (store, rows) {
    var index = rows.findIndex(function (row) { return row[0] === receipt; });
    if (index >= 0 && rows[index][4] === 'queued' && rows[index][5] === claim) {
      store.sheet.getRange(index + 2, 5, 1, 4).setValues([['photo', claim, '', '']]);
    }
    return { status: 'dropped' };
  });
}

function claimSignup_() {
  var got = signupLocked_(function (store, rows) {
    var now = Date.now();
    var index = rows.findIndex(function (row) { return row[4] === 'queued' && (Number(row[6]) || 0) <= now; });
    if (index < 0) return { status: 'empty' };
    var row = rows[index];
    var claim = 'l' + Utilities.getUuid().replace(/-/g, '');
    store.sheet.getRange(index + 2, 6, 1, 2).setValues([[claim, now + SIGNUP_LIMITS.leaseMs]]);
    return { status: 'claimed', receipt: row[0], request: JSON.parse(row[2]), fileId: row[3], claim: claim };
  });
  if (got.status !== 'claimed') return got;
  var file;
  try {
    file = DriveApp.getFileById(got.fileId);
    if (file.isTrashed()) file = null;
  } catch (_) {
    file = null;
  }
  if (!file) {
    dropMissingBlob_(got.receipt, got.claim);
    return { status: 'empty' };
  }
  if (file.getSharingAccess() !== DriveApp.Access.PRIVATE) return { status: 'busy' };
  got.request.photo_b64 = 'data:image/jpeg;base64,' + Utilities.base64Encode(file.getBlob().getBytes());
  delete got.fileId;
  return got;
}

function finishSignup_(payload) {
  var finalState = payload.state;
  var clean = finalState === 'synced' ? cleanAlias_(payload.alias) : '';
  if (['synced', 'photo', 'alias', 'consent'].indexOf(finalState) === -1
      || !SIGNUP_RECEIPT.test(payload.receipt || '') || !SIGNUP_CLAIM.test(payload.claim || '')
      || (finalState === 'synced' && (!clean || !SIGNUP_ALIAS.test(clean)))) return { status: 'invalid' };
  var got = signupLocked_(function (store, rows) {
    var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
    if (index < 0 || rows[index][5] !== payload.claim) return { status: 'stale' };
    var row = rows[index];
    if (row[4] === 'queued') {
      var result = finalState === 'synced' ? JSON.stringify(clean) : '';
      store.sheet.getRange(index + 2, 5, 1, 4).setValues([[finalState, payload.claim, '', result]]);
    }
    return { status: 'acknowledged', fileId: row[3] };
  });
  if (got.status === 'acknowledged' && got.fileId) {
    try {
      var file = DriveApp.getFileById(got.fileId);
      if (!file.isTrashed()) file.setTrashed(true);
    } catch (_) {
      // Already removed: acknowledgement still stands.
    }
  }
  return { status: got.status };
}

function doPost(e) {
  try {
    var raw = e && e.postData && e.postData.contents;
    if (typeof raw !== 'string' || raw.length > 1024) return signupJson_({ status: 'invalid' });
    var payload = JSON.parse(raw);
    var secret = PropertiesService.getScriptProperties().getProperty('SYNC_SECRET') || '';
    if (!sameSecret_(payload && payload.secret, secret)) return signupJson_({ status: 'denied' });
    if (payload.action === 'claim') return signupJson_(claimSignup_());
    if (payload.action === 'finish') return signupJson_(finishSignup_(payload));
    return signupJson_({ status: 'invalid' });
  } catch (_) {
    return signupJson_({ status: 'busy' });
  }
}

function signupJson_(body) {
  return ContentService.createTextOutput(JSON.stringify(body)).setMimeType(ContentService.MimeType.JSON);
}
