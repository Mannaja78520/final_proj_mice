/**
 * Anonymous FaceReg signup and private delivery queue. Deploy separately
 * from enroll_backup_script.gs; see apps/faces/README.md for configuration.
 */

var SIGNUP_TAB = 'FaceEnrollQueue';
var SIGNUP_HEADER = ['Receipt', 'Received', 'Request', 'Drive file', 'State', 'Claim', 'Until', 'Result'];
var SIGNUP_MAX_BYTES = 1024 * 1024;
var SIGNUP_LIMITS = { pending: 200, daily: 500, leaseMs: 120000, stagingMs: 600000, photoSide: 960 };
var SIGNUP_FILE_FIELDS = 'ownedByMe,driveId,shared,trashed,parents,mimeType,sha256Checksum';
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

function driveRead_(id, path, allowMissing) {
  var reply = UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(id) + path, {
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, muteHttpExceptions: true
  });
  var code = reply.getResponseCode();
  if (code === 404 && allowMissing) return null;
  if (code !== 200) throw new Error('FaceReg Drive lookup failed (' + code + ')');
  return JSON.parse(reply.getContentText());
}

function driveInfo_(id, allowMissing) {
  return driveRead_(id, '?fields=' + SIGNUP_FILE_FIELDS, allowMissing);
}

function requirePrivateDrive_(id, info) {
  if (!info.ownedByMe || info.driveId || info.shared !== false) throw new Error('FaceReg storage needs one owner');
  var acl = driveRead_(id, '/permissions?fields=nextPageToken,permissions(type,role)');
  var list = acl.permissions;
  if (acl.nextPageToken || !list || list.length !== 1 || list[0].type !== 'user' || list[0].role !== 'owner') {
    throw new Error('FaceReg storage needs one owner');
  }
}

function signupStore_(createIfMissing) {
  var props = PropertiesService.getScriptProperties();
  var sheetId = props.getProperty('SHEET_ID');
  var folderId = props.getProperty('FOLDER_ID');
  if (!sheetId || !folderId || (props.getProperty('SYNC_SECRET') || '').length < 32) {
    throw new Error('FaceReg queue is not configured');
  }
  var folder = driveInfo_(folderId);
  var book = driveInfo_(sheetId);
  if (folder.trashed || folder.mimeType !== 'application/vnd.google-apps.folder'
      || book.trashed || book.mimeType !== 'application/vnd.google-apps.spreadsheet') throw new Error('Invalid FaceReg storage');
  requirePrivateDrive_(folderId, folder);
  requirePrivateDrive_(sheetId, book);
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
  return { sheet: sheet, folderId: folderId };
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
  if (row[4] === 'staging') return { status: 'pendingCheck' };
  return { status: row[4] };
}

// Walk JPEG segments and scan boundaries before Drive accepts any photo.
// FaceReg still decodes the pixels and checks the face when it comes online.
function jpegStructure_(bytes) {
  var size = bytes.length;
  var at = 2;
  var components = 0;
  var quant = false, huffman = false, scanned = false;
  function byte(i) { return bytes[i] & 255; }
  function word(i) { return byte(i) * 256 + byte(i + 1); }
  if (word(0) !== 0xffd8) return false;
  while (at < size) {
    if (byte(at++) !== 255) return false;
    while (at < size && byte(at) === 255) at++;
    var marker = byte(at++);
    if (marker === 0xd9) return scanned && at === size;
    if (at + 2 > size) return false;
    var length = word(at);
    var end = at + length;
    if (length < 2 || end > size) return false;
    if (marker === 0xc0 || marker === 0xc2) {
      if (components || length < 8 || byte(at + 2) !== 8) return false;
      var h = word(at + 3), w = word(at + 5);
      components = byte(at + 7);
      if (w < 1 || h < 1 || Math.max(w, h) > SIGNUP_LIMITS.photoSide
          || (components !== 1 && components !== 3) || length !== 8 + 3 * components) return false;
    } else if (marker === 0xdb && length >= 67) {
      quant = true;
    } else if (marker === 0xc4 && length >= 20) {
      huffman = true;
    } else if (marker === 0xda) {
      var count = byte(at + 2);
      if (!quant || !huffman || count < 1 || count > components || length !== 6 + 2 * count) return false;
      var dataStart = end;
      // Skip byte stuffing and restart markers until the next real marker.
      while (end < size) {
        if (byte(end) !== 255) { end++; continue; }
        var next = byte(end + 1);
        if (end + 1 >= size || (next !== 0 && (next < 0xd0 || next > 0xd7))) break;
        end += 2;
      }
      if (end === dataStart) return false;
      scanned = true;
    } else if (!((marker >= 0xe0 && marker <= 0xef) || marker === 0xfe || (marker === 0xdd && length === 4))) {
      return false;
    }
    at = end;
  }
  return false;
}

function signupPhoto_(photo) {
  var prefix = 'data:image/jpeg;base64,';
  if (typeof photo !== 'string' || photo.indexOf(prefix) !== 0
      || photo.length > prefix.length + 4 * Math.ceil(SIGNUP_MAX_BYTES / 3)) return null;
  var raw = photo.slice(prefix.length);
  if (raw.length % 4 !== 0 || !/^[A-Za-z0-9+/]+={0,2}$/.test(raw)) return null;
  var bytes = Utilities.base64Decode(raw);
  return bytes.length >= 256 && bytes.length <= SIGNUP_MAX_BYTES && jpegStructure_(bytes) ? bytes : null;
}

function photoDigest_(bytes) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes).map(function (b) {
    return (b & 255).toString(16).padStart(2, '0');
  }).join('');
}

function stagedInfo_(store, id) {
  if (!id) return null;
  var info = driveInfo_(id, true);
  // This ID was allocated by this owner for this private My Drive folder.
  // Other Drive failures throw, leaving the receipt intact for a retry.
  if (!info || info.trashed) return null;
  if (!info.ownedByMe || info.driveId || !info.parents || info.parents.length !== 1
      || info.parents[0] !== store.folderId || info.mimeType !== 'image/jpeg') throw new Error('Unexpected FaceReg file');
  return info;
}

function stagedPhoto_(store, id, digest) {
  var info = stagedInfo_(store, id);
  if (!info) return null;
  requirePrivateDrive_(id, info);
  if (digest && info.sha256Checksum !== digest) throw new Error('FaceReg photo has changed');
  return info;
}

function queueStaged_(store, index) {
  store.sheet.getRange(index + 2, 5, 1, 3).setValues([['queued', '', 0]]);
  return { status: 'queued' };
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
    var request = { alias: alias, consent: true, party_mode: payload.party_mode,
      group_size: payload.party_mode === 'group' ? 2 : 1, photoDigest: photoDigest_(bytes) };
    var encoded = JSON.stringify(request);
    return signupLocked_(function (store, rows) {
      var paused = PropertiesService.getScriptProperties().getProperty('INTAKE_PAUSED') === 'true';
      var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
      var old = rows[index];
      var now = Date.now();
      var id;
      if (old) {
        if (['staging', 'queued'].indexOf(old[4]) !== -1 && JSON.parse(old[2]).photoDigest && old[2] !== encoded) {
          return { status: 'pendingCheck' };
        }
        if (old[4] !== 'staging') return signupPublicResult_(old);
        id = old[3];
        if (stagedPhoto_(store, id, request.photoDigest)) return queueStaged_(store, index);
        if (paused) return signupPublicResult_(old);
      } else {
        if (paused) return { status: 'busy' };
        var pending = rows.filter(function (row) { return row[4] === 'queued' || row[4] === 'staging'; }).length;
        var today = rows.filter(function (row) { return now - (Number(row[1]) || 0) < 86400000; }).length;
        if (pending >= SIGNUP_LIMITS.pending || today >= SIGNUP_LIMITS.daily) return { status: 'busy' };
        id = Drive.Files.generateIds({ count: 1, space: 'drive' }).ids[0];
        if (!id) throw new Error('No FaceReg staging ID');
        index = rows.length;
        store.sheet.appendRow([payload.receipt, now, encoded, id, 'staging', '', now + SIGNUP_LIMITS.stagingMs, '']);
      }
      // Make the reservation and the recovery deadline durable before upload.
      store.sheet.getRange(index + 2, 7, 1, 1).setValues([[now + SIGNUP_LIMITS.stagingMs]]);
      SpreadsheetApp.flush();
      var name = payload.receipt + '.jpg';
      Drive.Files.create({ id: id, name: name, parents: [store.folderId], mimeType: 'image/jpeg' },
        Utilities.newBlob(bytes, 'image/jpeg', name), { fields: 'id' });
      if (!stagedPhoto_(store, id, request.photoDigest)) return { status: 'busy' };
      return queueStaged_(store, index);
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
      store.sheet.getRange(index + 2, 4, 1, 5).setValues([['', 'photo', claim, '', '']]);
    }
    return { status: 'dropped' };
  });
}

function purgeSignupPhoto_(store, row, index) {
  try {
    if (stagedInfo_(store, row[3])) DriveApp.getFileById(row[3]).setTrashed(true);
    store.sheet.getRange(index + 2, 4, 1, 1).setValues([['']]);
  } catch (_) {
    // Keep the reference and give other terminal photos a chance on the next poll.
    store.sheet.getRange(index + 2, 7, 1, 1).setValues([[Date.now() + SIGNUP_LIMITS.leaseMs]]);
  }
}

function claimSignup_() {
  var got = signupLocked_(function (store, rows) {
    var now = Date.now();
    var staged = rows.findIndex(function (row) { return row[4] === 'staging' && Number(row[6]) <= now; });
    if (staged >= 0) {
      var reservation = rows[staged];
      try {
        if (stagedPhoto_(store, reservation[3], JSON.parse(reservation[2]).photoDigest)) {
          queueStaged_(store, staged);
          reservation[4] = 'queued';
          reservation[6] = 0;
        } else {
          store.sheet.getRange(staged + 2, 4, 1, 5).setValues([['', 'photo', '', 0, '']]);
          reservation[3] = '';
          reservation[4] = 'photo';
        }
      } catch (_) {
        // A temporary Drive failure must not block other receipts from draining.
        store.sheet.getRange(staged + 2, 7, 1, 1).setValues([[now + SIGNUP_LIMITS.leaseMs]]);
      }
    }
    var cleanup = rows.findIndex(function (row) {
      return row[3] && row[4] !== 'queued' && row[4] !== 'staging' && (Number(row[6]) || 0) <= now;
    });
    if (cleanup >= 0) purgeSignupPhoto_(store, rows[cleanup], cleanup);
    var index = rows.findIndex(function (row) { return row[4] === 'queued' && (Number(row[6]) || 0) <= now; });
    if (index < 0) return { status: 'empty' };
    var row = rows[index];
    var claim = 'l' + Utilities.getUuid().replace(/-/g, '');
    store.sheet.getRange(index + 2, 6, 1, 2).setValues([[claim, now + SIGNUP_LIMITS.leaseMs]]);
    return { status: 'claimed', receipt: row[0], request: JSON.parse(row[2]), fileId: row[3],
      folderId: store.folderId, claim: claim };
  });
  if (got.status !== 'claimed') return got;
  var digest = got.request.photoDigest;
  if (!stagedPhoto_(got, got.fileId, digest)) {
    dropMissingBlob_(got.receipt, got.claim);
    return { status: 'empty' };
  }
  var bytes = DriveApp.getFileById(got.fileId).getBlob().getBytes();
  if (digest && photoDigest_(bytes) !== digest) return { status: 'busy' };
  got.request.photo_b64 = 'data:image/jpeg;base64,' + Utilities.base64Encode(bytes);
  delete got.request.photoDigest;
  delete got.fileId;
  delete got.folderId;
  return got;
}

function finishSignup_(payload) {
  var finalState = payload.state;
  var clean = finalState === 'synced' ? cleanAlias_(payload.alias) : '';
  if (['synced', 'photo', 'alias', 'consent'].indexOf(finalState) === -1
      || !SIGNUP_RECEIPT.test(payload.receipt || '') || !SIGNUP_CLAIM.test(payload.claim || '')
      || (finalState === 'synced' && (!clean || !SIGNUP_ALIAS.test(clean)))) return { status: 'invalid' };
  return signupLocked_(function (store, rows) {
    var index = rows.findIndex(function (row) { return row[0] === payload.receipt; });
    if (index < 0 || rows[index][5] !== payload.claim) return { status: 'stale' };
    var row = rows[index];
    if (row[4] === 'queued') {
      var result = finalState === 'synced' ? JSON.stringify(clean) : '';
      store.sheet.getRange(index + 2, 5, 1, 4).setValues([[finalState, payload.claim, '', result]]);
      // A retry must see the terminal result even if cleanup is interrupted.
      SpreadsheetApp.flush();
    }
    if (row[3]) purgeSignupPhoto_(store, row, index);
    return { status: 'acknowledged' };
  });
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
