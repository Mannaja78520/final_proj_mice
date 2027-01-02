"""QR face enrollment: PDPA consent, Google offline queue & lease recovery, standalone & Hub routes."""
import base64
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from apps.faces.enroll import BackupSettings, EnrollConfig, FaceEnroller, PublicationJournal, SheetBackup
from apps.faces.enroll_cloud import POLL_SECS, CloudEnrollment, cloud_alert_settings, cloud_settings, public_enroll_url

AREA = "faces"
TITLE = "QR face enrollment enforces PDPA consent, syncs Google queue idempotently, and preserves local fallback"
_RELAY_BEARER = "test-relay-" * 4
_ALERT_OUTBOX = "/api/duplicates/sheet-alerts"


def _multipart_field(text, field):
    marker = 'name="%s"\r\n\r\n' % field
    if marker not in text:
        return ""
    return text.split(marker, 1)[1].split("\r\n", 1)[0].strip()


class _FakeReconize(BaseHTTPRequestHandler):
    people = []
    consents = []
    backups = []
    fail_pdpa_once = False
    fail_create_once = False
    lose_pdpa_reply_once = False
    fail_people_code = 0
    outbox = []
    alert_acknowledgements = []
    alert_delivered = threading.Event()
    fail_ack_once = False

    def _send(self, obj, code=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):                                        # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == _ALERT_OUTBOX:
            if self.headers.get("Authorization") != "Bearer " + _RELAY_BEARER:
                return self._send({}, 403)
            return self._send(self.outbox)
        if parsed.path == "/api/people/next-id":
            return self._send({"next_id": "P%03d" % (len(self.people) + 1)})
        if parsed.path == "/api/people":
            qs = urllib.parse.parse_qs(parsed.query)
            q = (qs.get("q") or [""])[0].strip().lower()
            items = list(self.people)
            if q:
                items = [
                    p for p in items
                    if q in str(p.get("first_name") or "").lower()
                    or q in str(p.get("participant_id") or "").lower()
                ]
            page = int(qs.get("page", [1])[0])
            page_size = int(qs.get("page_size", [50])[0])
            offset = (page - 1) * page_size
            return self._send({"items": items[offset:offset + page_size], "total": len(items),
                               "page": page, "page_size": page_size})
        if parsed.path.startswith("/api/pdpa/status/"):
            pid = urllib.parse.unquote(parsed.path.rsplit("/", 1)[-1])
            history = [rec for rec in reversed(self.consents) if pid in rec.get("person_ids", [])]
            current = history[0] if history else {}
            return self._send({"person_id": pid, "status": current.get("choice", "pending"),
                               "source": current.get("source"), "history": history})
        return self._send({"detail": "not found"}, 404)

    def do_POST(self):                                       # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n)
        if self.path == _ALERT_OUTBOX + "/delivered":
            if self.headers.get("Authorization") != "Bearer " + _RELAY_BEARER:
                return self._send({}, 403)
            if _FakeReconize.fail_ack_once:
                _FakeReconize.fail_ack_once = False
                return self._send({}, 503)
            ids = json.loads(raw)["ids"]
            self.alert_acknowledgements.extend(ids)
            self.outbox[:] = [row for row in self.outbox if row["id"] not in ids]
            self._send({"ok": True})
            self.alert_delivered.set()
            return
        if self.path == "/api/people":
            if _FakeReconize.fail_people_code:
                code = _FakeReconize.fail_people_code
                _FakeReconize.fail_people_code = 0
                return self._send({"detail": "simulated %d" % code}, code)
            if _FakeReconize.fail_create_once:
                _FakeReconize.fail_create_once = False
                return self._send({"detail": "simulated create outage"}, 500)
            text = raw.decode("utf-8", errors="ignore")
            pid = _multipart_field(text, "participant_id") or ("P%03d" % (len(self.people) + 1))
            if any(p.get("participant_id") == pid for p in self.people):
                return self._send({"detail": "Participant ID '%s' already exists." % pid}, 409)
            alias = _multipart_field(text, "first_name") or "Guest"
            row = {"id": "id-%d" % (len(self.people) + 1), "participant_id": pid, "first_name": alias}
            self.people.append(row)
            return self._send(row, 200)
        if self.path == "/api/pdpa/record":
            if _FakeReconize.fail_pdpa_once:
                _FakeReconize.fail_pdpa_once = False
                return self._send({"detail": "pdpa temporary error"}, 503)
            body = json.loads(raw.decode("utf-8") or "{}")
            self.consents.append(body)
            if _FakeReconize.lose_pdpa_reply_once:
                _FakeReconize.lose_pdpa_reply_once = False
                self.close_connection = True
                return
            return self._send({"recorded": len(body.get("person_ids") or [])}, 200)
        if self.path == "/sheet-backup":
            self.backups.append(json.loads(raw.decode("utf-8") or "{}"))
            return self._send({"ok": True}, 200)
        return self._send({"detail": "not found"}, 404)

    def log_message(self, *a):
        pass


def _backup_switch(t):
    with tempfile.TemporaryDirectory() as tmp:
        store = BackupSettings(Path(tmp) / "faces_backup.json")
        plain = EnrollConfig({"enroll": {}})
        url = "https://script.google.com/macros/s/fake/exec"
        got, code = store.save({"on": True}, plain)
        t.ok(code == 400, "backup cannot be switched on with no address", got)
        got, code = store.save({"on": True, "url": "https://example.com/x"}, plain)
        t.ok(code == 400, "only a Google web app address is accepted", got)
        got, code = store.save({"on": True, "url": url, "secret": "s1"}, plain)
        t.ok(code == 200 and got["on"] and got["secretSet"], "address and secret save", got)
        t.ok(url not in json.dumps(got) and "s1" not in json.dumps(got),
             "the answer never carries the address or secret", got)
        used = store.apply(EnrollConfig({"enroll": {}}))
        t.ok(used.sheet_backup_url == url and used.sheet_backup_secret == "s1",
             "the saved choice reaches the enroller", used.sheet_backup_url)
        store.save({"on": False}, plain)
        used = store.apply(EnrollConfig({"enroll": {"sheetBackupUrl": url}}))
        t.ok(used.sheet_backup_url == "", "off beats the address in config", used.sheet_backup_url)
        got, code = store.save({"on": True}, plain)
        t.ok(code == 200 and got["on"], "switching on again keeps the address", got)
        got, _ = store.save({"on": True, "url": url + "2"}, plain)
        t.ok(not got["secretSet"], "a new address drops the old secret", got)


def _cloud_link_and_settings(t):
    g_url = "https://script.google.com/macros/s/AKfycbTestPrimaryDeploy123/exec"
    secret = "s" * 40
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env_prev = os.environ.pop("MICE_FACES_CONFIG", None)
        try:
            t.eq(cloud_settings(root), ("", ""), "missing cloud config defaults to local mode")
            t.eq(public_enroll_url(root), "", "no public Google URL when unconfigured")
            cfg_path = root / ".local" / "faces_enroll_cloud.json"
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(json.dumps({"url": g_url, "secret": "short"}), encoding="utf-8")
            t.eq(cloud_settings(root), ("", ""), "secrets shorter than 32 chars are rejected")
            cfg_path.write_text(json.dumps({"url": "https://evil.example/exec", "secret": secret}), encoding="utf-8")
            t.eq(cloud_settings(root), ("", ""), "non-Google script URLs are rejected")
            cfg_path.write_text(json.dumps({"on": True, "url": g_url, "secret": secret}), encoding="utf-8")
            t.eq(cloud_settings(root), (g_url, secret), "valid Google queue config loads")
            t.eq(cloud_alert_settings(root), (g_url, secret, ""), "signup config does not implicitly grant relay access")
            cfg_path.write_text(json.dumps({"url": g_url, "secret": secret, "alertToken": _RELAY_BEARER}), encoding="utf-8")
            t.eq(cloud_alert_settings(root), (g_url, secret, _RELAY_BEARER), "private config loads relay bearer")
            t.eq(public_enroll_url(root), g_url, "public_enroll_url returns only the /exec link")
            cfg_path.write_text(json.dumps({"on": False, "url": g_url, "secret": secret,
                                           "alertToken": _RELAY_BEARER}), encoding="utf-8")
            t.eq(public_enroll_url(root), "", "on: false rolls back to local fallback")
            t.eq(cloud_alert_settings(root), ("", "", ""), "on: false stops the drained alert relay")
        finally:
            if env_prev is not None:
                os.environ["MICE_FACES_CONFIG"] = env_prev


def _as_the_hub_runs_it(t):
    """The watcher as a program sees it: only apps/faces on the path, no
    MICE_FACES_CONFIG, started from another folder (#595 crashed exactly here)."""
    code = (
        "import sys, threading, json, urllib.request\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import service\n"
        "from http.server import ThreadingHTTPServer\n"
        "service.Handler.state = service.State('reconize')\n"
        "service.Handler.state.enroller()\n"
        "w = ThreadingHTTPServer(('127.0.0.1', 0), service.Handler)\n"
        "threading.Thread(target=w.serve_forever, daemon=True).start()\n"
        "base = 'http://127.0.0.1:%d' % w.server_address[1]\n"
        "for path, head in (('/backup', {}), ('/enroll/link', {}), ('/presence', {'Origin': 'http://example.invalid'})):\n"
        "    with urllib.request.urlopen(urllib.request.Request(base + path, headers=head), timeout=10) as r:\n"
        "        print('ANSWER', path, r.status)\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "MICE_FACES_CONFIG"}
    with tempfile.TemporaryDirectory() as away:
        got = subprocess.run([sys.executable, "-c", code, str(Path(_ROOT) / "apps" / "faces")],
                             cwd=away, env=env, capture_output=True, text=True, timeout=60)
    for path in ("/backup", "/enroll/link", "/presence"):
        t.ok("ANSWER %s 200" % path in got.stdout,
             "the watcher run as a program answers " + path, got.stderr[-600:])


_NODE_GS_HARNESS = r"""
const fs = require('fs');
const http = require('http');
const vm = require('vm');
const crypto = require('crypto');

const gsPath = process.argv[2];
const htmlPath = process.argv[3];
const secret = process.argv[4];
const backupPath = process.argv[5];
const gsCode = fs.readFileSync(gsPath, 'utf8');
const htmlCode = fs.readFileSync(htmlPath, 'utf8');

let nowMs = 1700000000000;
let sheetAccess = 'PRIVATE';
let folderAccess = 'PRIVATE';
const props = { SHEET_ID: 'sheet-1', FOLDER_ID: 'folder-1', SYNC_SECRET: secret };
const sheets = {};
const files = {};
let fileSeq = 0;
let driveFetchCalls = 0;
let driveServiceReads = 0;

function driveMetadata(id) {
  const file = files[id];
  const folder = id === 'folder-1';
  const book = id === 'sheet-1';
  if (!file && !folder && !book) return null;
  const access = file ? file.access : folder ? folderAccess : sheetAccess;
  return { ownedByMe: true, shared: access === 'ANYONE_WITH_LINK',
    mimeType: file ? 'image/jpeg' : 'application/vnd.google-apps.' + (folder ? 'folder' : 'spreadsheet'),
    trashed: file ? file.trashed : false, parents: file ? file.parents : [],
    sha256Checksum: file ? digest(file.blob.bytes) : undefined };
}

function makeRange(rows, r0, c0, nr, nc) {
  return {
    getValues() {
      const out = [];
      for (let r = 0; r < nr; r++) {
        const src = rows[r0 + r] || [];
        const line = [];
        for (let c = 0; c < nc; c++) line.push(src[c0 + c] !== undefined ? src[c0 + c] : '');
        out.push(line);
      }
      return out;
    },
    setValues(vals) {
      if (contendAfterWrite && rows === sheets.FaceDuplicateAlerts?.rows) {
        contendedMs = contendAfterWrite;
        contendAfterWrite = 0;
      }
      if (duringAlertWrite && rows === sheets.FaceDuplicateAlerts?.rows) {
        const alert = duringAlertWrite;
        duringAlertWrite = null;
        const claim = scriptPost({ action: 'claim' });
        const finish = scriptPost({ action: 'finish', receipt: claim.receipt, claim: claim.claim,
                                    state: 'synced', alias: 'DuringAlert' });
        const competing = scriptPost({ action: 'duplicateAlerts', alerts: [alert] });
        duringAlertResult = [claim.status, finish.status, competing.status];
      }
      if (failQueueWrite && c0 === 4 && vals[0][0] === 'queued') {
        failQueueWrite = false;
        throw new Error('queue promotion did not commit');
      }
      for (let r = 0; r < nr; r++) {
        while (rows.length <= r0 + r) rows.push([]);
        for (let c = 0; c < nc; c++) {
          const v = vals[r][c];
          const plain = rows.textCols && rows.textCols.has(c0 + c);
          // Like Sheets: digits typed into an unformatted cell become a number.
          rows[r0 + r][c0 + c] = !plain && typeof v === 'string' && /^0\d+$/.test(v) ? Number(v) : v;
        }
      }
    },
    clearContent() {
      for (let r = 0; r < nr; r++) {
        if (rows[r0 + r]) {
          for (let c = 0; c < nc; c++) rows[r0 + r][c0 + c] = '';
        }
      }
      while (rows.length && rows[rows.length - 1].every((v) => v === '' || v === undefined)) rows.pop();
    },
    copyTo(target) { target.setValues(this.getValues()); },
    setNumberFormat(format) {
      if (format !== '@') return this;
      rows.textCols = rows.textCols || new Set();
      for (let c = 0; c < nc; c++) rows.textCols.add(c0 + c);
      return this;
    },
    createTextFinder(needle) {
      let entire = false;
      return {
        matchEntireCell(v) { entire = !!v; return this; },
        findNext() {
          for (let r = 0; r < nr; r++) {
            const cell = String((rows[r0 + r] || [])[c0] || '');
            if (entire ? cell === needle : cell.includes(needle)) {
              const foundRow = r0 + r + 1;
              return { getRow: () => foundRow };
            }
          }
          return null;
        }
      };
    }
  };
}

function makeSheet() {
  const rows = [];
  return {
    rows,
    getLastRow: () => rows.length,
    getLastColumn: () => Math.max(0, ...rows.map((r) => r.length)),
    getMaxRows: () => Math.max(1000, rows.length),
    insertRowsAfter: () => {},
    setFrozenRows: () => {},
    clearContents() { rows.length = 0; },
    appendRow(row) { rows.push(row.slice()); },
    getDataRange() {
      const nr = Math.max(1, rows.length);
      const nc = rows.reduce((m, r) => Math.max(m, r.length), 8);
      return makeRange(rows, 0, 0, rows.length, nc);
    },
    getRange(r, c, nr = 1, nc = 1) { return makeRange(rows, r - 1, c - 1, nr, nc); }
  };
}

const owner = { type: 'user', role: 'owner' };
const digest = (bytes) => crypto.createHash('sha256').update(Buffer.from(bytes)).digest('hex');
const ctx = {
  Date: Object.assign(function (ms) { return new Date(ms); }, { now: () => nowMs }),
  JSON, Math, Number, String, Array, Object, Error, RegExp,
  PropertiesService: { getScriptProperties: () => ({
    getProperty: (k) => props[k] || null,
    setProperty: (k, v) => { props[k] = v; },
    deleteProperty: (k) => { delete props[k]; }
  }) },
  LockService: { getScriptLock: () => ({
    tryLock(ms) {
      // contendedMs: how long another execution still holds the lock
      if (lockBusy || lockHeld || ms < contendedMs) return false;
      lockHeld = true;
      return true;
    },
    releaseLock() { lockHeld = false; }
  }) },
  HtmlService: {
    createHtmlOutputFromFile(name) {
      if (name !== 'enroll') throw new Error('missing html ' + name);
      return {
        html: htmlCode, title: '', metas: [],
        setTitle(t) { this.title = t; return this; },
        addMetaTag(n, c) { this.metas.push([n, c]); return this; }
      };
    }
  },
  ContentService: {
    MimeType: { JSON: 'application/json' },
    createTextOutput(txt) {
      return { text: txt, setMimeType() { return this; }, getContent() { return this.text; } };
    }
  },
  Utilities: {
    DigestAlgorithm: { SHA_256: 'SHA_256' },
    getUuid: () => crypto.randomUUID(),
    Charset: { UTF_8: 'utf8' },
    computeHmacSha256Signature(value, key, charset) {
      if (charset !== 'utf8') throw new Error('UTF-8 must be named');
      return Array.from(crypto.createHmac('sha256', key).update(value, 'utf8').digest(), (b) => (b > 127 ? b - 256 : b));
    },
    computeDigest(algorithm, bytes) {
      if (algorithm !== 'SHA_256') throw new Error('unexpected digest');
      return Array.from(Buffer.from(digest(bytes), 'hex'));
    },
    base64Decode(b64) {
      const buf = Buffer.from(b64, 'base64');
      return Array.from(buf, (b) => (b > 127 ? b - 256 : b));
    },
    base64Encode(bytes) {
      const u8 = Uint8Array.from(bytes, (b) => b & 255);
      return Buffer.from(u8).toString('base64');
    },
    newBlob(bytes, mime, name) {
      return { bytes: bytes.slice(), mime, name, getBytes() { return this.bytes; } };
    }
  },
  SpreadsheetApp: {
    CopyPasteType: { PASTE_VALUES: 'PASTE_VALUES' },
    flush() {
      if (failAlertFlush) {
        failAlertFlush = false;
        throw new Error('alert flush did not confirm');
      }
      if (failReservationFlush) {
        failReservationFlush = false;
        sheets.FaceEnrollQueue.rows.pop();
        throw new Error('reservation did not commit');
      }
    },
    openById(id) {
      if (id !== 'sheet-1') throw new Error('bad sheet');
      return {
        getSheetByName: (n) => sheets[n] || null,
        insertSheet(n) { sheets[n] = makeSheet(); return sheets[n]; }
      };
    }
  },
  ScriptApp: { getOAuthToken: () => 'fixture-oauth' },
  UrlFetchApp: {
    fetch(url, options) {
      driveFetchCalls++;
      const route = new URL(url);
      if (route.origin !== 'https://www.googleapis.com' || !options.muteHttpExceptions
          || options.headers.Authorization !== 'Bearer fixture-oauth') throw new Error('bad Drive request');
      const [, drive, version, resource, id, action] = route.pathname.split('/');
      if (drive !== 'drive' || version !== 'v3' || resource !== 'files' || action) throw new Error('bad Drive route');
      const reply = (code, value) => ({ getResponseCode: () => code, getContentText: () => JSON.stringify(value) });
      if (files[id] && failDriveRead) {
        failDriveRead = false;
        return reply(503, {});
      }
      const info = driveMetadata(id);
      return info ? reply(200, info) : reply(404, {});
    }
  },
  Drive: {
    Permissions: {
      list(id) {
        driveServiceReads++;
        const access = files[id] ? files[id].access : id === 'folder-1' ? folderAccess : sheetAccess;
        const extra = {
          ANYONE_WITH_LINK: { type: 'anyone', role: 'reader' },
          COMMENTER: { type: 'user', role: 'commenter' },
          GROUP: { type: 'group', role: 'writer' }
        }[access];
        return { permissions: extra ? [owner, extra] : [owner] };
      }
    },
    Files: {
    get(id) {
      driveServiceReads++;
      const info = driveMetadata(id);
      if (!info) throw new Error('missing Drive metadata');
      return info;
    },
    generateIds: () => ({ ids: ['file-' + (++fileSeq)] }),
    create(meta, blob) {
      if (lockHeld) createdUnderLock += 1;
      const { id, name, parents } = meta;
      if (files[id]) throw new Error('duplicate file ID');
      if (failCreateBeforeCommit) {
        failCreateBeforeCommit = false;
        throw new Error('upload did not commit');
      }
      const f = { id, name, parents, blob, trashed: false, access: createdFileAccess,
        getBlob: () => f.blob,
        setTrashed(v) {
          if (failTrash) {
            failTrash = false;
            throw new Error('transient Drive trash error');
          }
          f.trashed = !!v;
        }
      };
      files[id] = f;
      if (failCreateReply) {
        failCreateReply = false;
        throw new Error('upload committed but reply was lost');
      }
      return { id };
    },
  } },
  DriveApp: {
    getFileById(id) {
      const f = files[id];
      if (!f) throw new Error('missing file ' + id);
      return f;
    }
  }
};

vm.createContext(ctx);
vm.runInContext(fs.readFileSync(require('path').join(require('path').dirname(gsPath), 'enroll_jpeg_decoder.gs'), 'utf8'), ctx);
vm.runInContext(gsCode, ctx);

let lockBusy = false;
let lockHeld = false;
let createdUnderLock = 0;
let contendedMs = 0;
let contendAfterWrite = 0;
let duringAlertWrite = null;
let duringAlertResult = null;
let failAlertFlush = false;
let failDriveRead = false;
let failTrash = false;
let truncateReply = false;
let failReservationFlush = false;
let failCreateBeforeCommit = false;
let failCreateReply = false;
let failQueueWrite = false;
let createdFileAccess = 'PRIVATE';

const backupProps = { BACKUP_SECRET: secret, BACKUP_SHEET_ID: 'backup-sheet', BACKUP_FOLDER_ID: 'backup-folder' };
const backupTab = makeSheet();
backupTab.appendRow(['Timestamp', 'Participant ID', 'Person ID', 'Alias', 'Consent', 'Party Mode',
  'Group Size', 'Drive Photo URL']);
let backupFiles = 0;
const backupContext = vm.createContext({
  PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => backupProps[k] || null }) },
  ContentService: ctx.ContentService,
  Utilities: ctx.Utilities,
  SpreadsheetApp: {
    getActiveSpreadsheet() { throw new Error('no active spreadsheet in a web app'); },
    openById(id) {
      if (id !== 'backup-sheet') throw new Error('bad backup spreadsheet');
      return { getSheetByName: (n) => n === 'FaceEnrollLog' ? backupTab : null };
    }
  },
  DriveApp: {
    getFolderById(id) {
      if (id !== 'backup-folder') throw new Error('bad backup folder');
      return { createFile() { backupFiles++; return { getUrl: () => 'fixture-photo' }; } };
    }
  }
});
vm.runInContext(fs.readFileSync(backupPath, 'utf8'), backupContext);
// One Apps Script project: the sign-up doPost hands backup copies to the backup file.
const oneProject = vm.createContext(backupContext);
vm.runInContext(gsCode, oneProject);
function scriptPost(action) {
  return JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify({ secret, ...action }) } }).getContent());
}

const srv = http.createServer((req, res) => {
  let body = '';
  req.setEncoding('utf8');
  req.on('data', (chunk) => { body += chunk; });
  req.on('end', () => {
    const reply = (obj, code = 200) => {
      const raw = JSON.stringify(obj);
      res.writeHead(code, { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(raw) });
      res.end(raw);
    };
    try {
      if (req.url === '/exec') {
        if (req.method === 'GET') {
          const out = ctx.doGet();
          return reply({ title: out.title, metas: out.metas, len: out.html.length });
        }
        if (truncateReply) {
          truncateReply = false;
          res.writeHead(200, { 'Transfer-Encoding': 'chunked' });
          res.write('{"status":');
          res.socket.end();
          return;
        }
        const out = ctx.doPost({ postData: { contents: body } });
        return reply(JSON.parse(out.getContent()));
      }
      const msg = body ? JSON.parse(body) : {};
      if (req.url === '/rpc/submit') return reply(ctx.submitSignup(msg.payload));
      if (req.url === '/rpc/status') return reply(ctx.signupStatus(msg.receipt));
      if (req.url === '/rpc/config') return reply(ctx.enrollConfig());
      if (req.url === '/rpc/check-alias') return reply(ctx.checkAlias(msg.alias));
      if (req.url === '/rpc/random-alias') return reply(ctx.suggestRandomAlias(msg.style, msg.lang));
      if (req.url === '/backup') {
        if (msg.sheetId !== undefined) backupProps.BACKUP_SHEET_ID = msg.sheetId;
        const out = oneProject.doPost({ postData: { contents: JSON.stringify(msg.payload) } });
        return reply({ result: JSON.parse(out.getContent()), photos: backupFiles, rows: backupTab.rows });
      }
      if (req.url === '/admin/idle-day') {
        const counts = [driveFetchCalls, driveServiceReads];
        const start = nowMs;
        const request = { postData: { contents: JSON.stringify({ secret, action: 'claim' }) } };
        let empty = 0;
        for (let i = 0; i < msg.polls; i++) {
          if (JSON.parse(ctx.doPost(request).getContent()).status === 'empty') empty++;
          nowMs += msg.intervalMs;
        }
        nowMs = start;
        return reply({ empty, urlFetch: driveFetchCalls - counts[0], drive: driveServiceReads - counts[1] });
      }
      if (req.url === '/admin/control') {
        if (msg.advanceMs) nowMs += msg.advanceMs;
        if (msg.sheetAccess) sheetAccess = msg.sheetAccess;
        if (msg.folderAccess) folderAccess = msg.folderAccess;
        if (msg.trashFileId) files[msg.trashFileId].setTrashed(true);
        if (msg.deleteFileId) delete files[msg.deleteFileId];
        if (msg.fileAccess) files[msg.fileAccess.id].access = msg.fileAccess.access;
        if (msg.createdFileAccess) createdFileAccess = msg.createdFileAccess;
        if (msg.failReservationFlush) failReservationFlush = true;
        if (msg.failCreateBeforeCommit) failCreateBeforeCommit = true;
        if (msg.failCreateReply) failCreateReply = true;
        if (msg.failQueueWrite) failQueueWrite = true;
        if (msg.configRows !== undefined) {
          sheets.FaceEnrollConfig = makeSheet();
          for (const pair of msg.configRows) sheets.FaceEnrollConfig.appendRow(pair);
        }
        for (const [name, tabRows] of Object.entries(msg.tabs || {})) {
          if (!tabRows) { delete sheets[name]; continue; }
          sheets[name] = makeSheet();
          for (const row of tabRows) sheets[name].appendRow(row);
        }
        if ('lockBusy' in msg) lockBusy = msg.lockBusy;
        if (msg.duringAlertWrite) duringAlertWrite = msg.duringAlertWrite;
        if ('contendedMs' in msg) contendedMs = msg.contendedMs;
        if (msg.contendAfterWrite) contendAfterWrite = msg.contendAfterWrite;
        if (msg.failAlertFlush) failAlertFlush = true;
        if (msg.failDriveRead) failDriveRead = true;
        if (msg.failTrash) failTrash = true;
        if ('pauseIntake' in msg) props.INTAKE_PAUSED = String(msg.pauseIntake);
        if (msg.truncateReply) truncateReply = true;
        const tab = sheets.FaceEnrollQueue;
        if (msg.seed) {
          tab.rows.splice(1);
          for (let i = 0; i < msg.seed.count; i += 1) {
            tab.appendRow(['fixture-' + i, nowMs, '', '', msg.seed.state, '', 0, '']);
          }
        }
        return reply({
          driveFetchCalls,
          driveServiceReads,
          createdUnderLock,
          rows: tab ? tab.rows.length : 0,
          duplicateAlerts: sheets.FaceDuplicateAlerts ? sheets.FaceDuplicateAlerts.rows.slice(1) : [],
          duringAlertResult,
          answerRows: sheets.FaceEnrollAnswers ? sheets.FaceEnrollAnswers.rows : [],
          receipts: tab ? tab.rows.slice(1).map((r) => ({
            id: r[0], fileId: r[3], state: r[4], request: JSON.parse(r[2] || '{}')
          })) : [],
          pendingCleanup: tab ? tab.rows.slice(1).filter((r) => r[3] && !['queued', 'staging'].includes(r[4])).length : 0,
          files: Object.values(files).map((f) => ({ id: f.id, name: f.name, trashed: f.trashed }))
        });
      }
      reply({ error: 'unknown route' }, 404);
    } catch (err) {
      reply({ error: String(err) }, 500);
    }
  });
});
srv.listen(0, '127.0.0.1', () => {
  process.stdout.write(JSON.stringify({ port: srv.address().port }) + '\n');
});
"""


def _post_json(url, obj):
    raw = json.dumps(obj).encode("utf-8")
    req = urllib.request.Request(url, data=raw, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


# 64×64 JPEG made from a synthetic grayscale gradient. No camera or image dependency in CI.
_TEST_JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIs"
    "IxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCABAAEABAREA/8QAGAABAQEBAQAAAAAAAAAAAAAABgcIAAX/xAAt"
    "EAACAgECAwYGAwEAAAAAAAABBAAxERITAgMFBgcIFCEnFTJBdYSzMza0w//aAAgBAQAAPwCHJiogTFRAmKiBMVEC"
    "YqIExUQJiogTFTEKYqIExUQJiogTFRCmKiBMVECYqeh1HqXwTs91Lq2zveRU5rO1q069HAeLTnBxnGM4MximKiBM"
    "VECYqIExUQJiogTFRAmKndrx7edpftTX6uKZCTFRAmKiBMVECYqIExUQJiogTFQ/3wj2g65+P/o5czCmKiBMVECY"
    "qIExUQpiogTFRAmKg/vy6l5Duu5y2zufEG+Stq1Y28E83VjHr/FjHp82fpg5xTFRAmKiBMVECYqIExUQJiogTFSf"
    "+IMe3nTvuvL/AFc2QJMVECYqIExUQJiogTFRAmKiBMVI/wCI8f1X8v8A4yQpiogTFRAmKiFMVECYqIExUQJipDvE"
    "T1Ld7Q9C6Ts48spxs7ur5t3j06cY9MbOc59dX0x6/wD/2Q=="
)


def _jpeg_url(data):
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")


def _duplicate_alert_delivery(t, exec_url, control_url, secret, recon_base):
    alert_id = "01" * 16
    created_at = "2026-12-28T07:30:00.123456+00:00"
    alert = {"id": alert_id, "created_at": created_at}
    request = {"action": "duplicateAlerts", "alerts": [alert]}
    t.eq(_post_json(exec_url, {**request, "secret": "wrong"}), {"status": "denied"},
         "public duplicate-alert request is denied")
    _post_json(control_url, {"sheetAccess": "ANYONE_WITH_LINK"})
    t.eq(_post_json(exec_url, {**request, "secret": secret}), {"status": "busy"},
         "shared sheet rejects the duplicate alert")
    _post_json(control_url, {"sheetAccess": "PRIVATE"})
    t.eq(_post_json(exec_url, {**request, "secret": secret, "alerts": [{"id": "=1+1", "created_at": created_at}]}),
         {"status": "invalid"}, "duplicate alert rejects unsafe cell inputs")
    _post_json(control_url, {"lockBusy": True})
    try:
        t.eq(_post_json(exec_url, {**request, "secret": secret}), {"status": "busy"},
             "duplicate alert retries when the signup script lock is busy")
    finally:
        _post_json(control_url, {"lockBusy": False})

    _FakeReconize.outbox[:] = [{**alert, "photo": "private", "alias": "private"}]
    _FakeReconize.alert_acknowledgements.clear()
    _FakeReconize.alert_delivered.clear()
    enrollment_logins = []

    def enrollment_login():
        enrollment_logins.append(True)
        return "robot-hub-token"

    enroller = FaceEnroller(recon_base, enrollment_login, config=EnrollConfig({"enroll": {"enabled": False}}))
    worker = CloudEnrollment(lambda: enroller, settings=lambda: (exec_url, secret),
                             alert_settings=lambda: (exec_url, secret, _RELAY_BEARER))
    post = worker._post

    def lost_reply(*args, **kwargs):
        post(*args, **kwargs)
        raise OSError("test: lost response after Sheet write")

    with patch.object(worker, "_post", side_effect=lost_reply):
        t.eq(worker.sync_duplicate_alerts(exec_url, secret, enroller, "robot-hub-token"), "FaceReg outbox HTTP 403",
             "relay reports an unauthorized FaceReg credential before contacting the Sheet")
        try:
            worker.sync_duplicate_alerts(exec_url, secret, enroller, _RELAY_BEARER)
        except OSError:
            pass
    t.eq(_FakeReconize.alert_acknowledgements, [], "lost Sheet response leaves FaceReg alert pending")
    _FakeReconize.fail_ack_once = True
    t.eq(worker.sync_duplicate_alerts(exec_url, secret, enroller, _RELAY_BEARER), "FaceReg acknowledgement HTTP 503",
         "relay reports failed acknowledgement and keeps the alert pending")
    try:
        t.eq(worker.step(), "disabled", "Google signup claims remain disabled with QR enrollment off")
        worker.start()
        t.ok(_FakeReconize.alert_delivered.wait(5), "running watcher drains alerts with QR enrollment disabled")
    finally:
        worker.stop.set()
    t.eq(_FakeReconize.alert_acknowledgements, [alert_id], "watcher acknowledges the exact saved ID")
    t.eq(enrollment_logins, [], "relay never uses the signup login")
    t.eq(_post_json(control_url, {})["duplicateAlerts"], [[alert_id, created_at, "Possible duplicate enrollment"]],
         "retry writes one private alert row with only ID, UTC time and type")


def _signup_while_alert_waits(t):
    alert_started = threading.Event()
    release_alert = threading.Event()
    signup_finished = threading.Event()
    alert = {"id": "02" * 16, "created_at": "2026-12-28T07:30:00+00:00"}
    receipt, claim = "r" + "03" * 16, "l" + "04" * 16
    enroller = SimpleNamespace(
        config=SimpleNamespace(enabled=True),
        _req_json=lambda *args, **kwargs: ([alert], 200),
        taken_aliases=lambda: ([], None),
        enroll_queued=lambda *args: ("synced", "Guest"),
    )
    worker = CloudEnrollment(lambda: enroller, settings=lambda: ("fake", "secret"),
                             alert_settings=lambda: ("fake", "secret", _RELAY_BEARER))

    def post(_url, _secret, action, **fields):
        if action == "duplicateAlerts":
            alert_started.set()
            release_alert.wait(10)
            return {"status": "busy"}
        if action == "claim" and alert_started.wait(5):
            return {"status": "claimed", "receipt": receipt, "claim": claim, "request": {}}
        if action == "finish" and fields == {"receipt": receipt, "claim": claim, "state": "synced", "alias": "Guest"}:
            signup_finished.set()
            return {"status": "acknowledged"}
        return {"status": "synced"}

    worker._post = post
    try:
        worker.start()
        t.ok(signup_finished.wait(5) and not release_alert.is_set(),
             "watcher claims and finishes a signup while alert delivery waits")
    finally:
        worker.stop.set()
        release_alert.set()


def _organizer_questions(t, g_base, photo):
    """Questions, wording and the research consent come from Sheet tabs, with no redeploy."""
    control = g_base + "/admin/control"
    _post_json(control, {"pauseIntake": False, "configRows": [["eventConsentRequired", False]], "tabs": {
        "FaceEnrollQuestions": [
            ["Key"], ["food", True, True, "multi+text", "อาหาร", "Food", "", "", "มังสวิรัติ;ฮาลาล", "Vegetarian;Halal", "", ""],
            ["note", True, False, "text", "หมายเหตุ", "Note", "", "", "", "", "", ""],
            ["religion", False, False, "text", "ศาสนา", "Religion", "", "", "", "", "", ""]],
        "FaceEnrollTexts": [["Key"], ["title", "", "My event", "", ""],
                            ["eventConsent", "เพื่องานวิจัย", "For research", "", ""]]}})
    form = _post_json(g_base + "/rpc/config", {})["form"]
    t.eq(([q["key"] for q in form["questions"]], form["texts"]["en"].get("title")), (["food", "note"], "My event"),
         "only ticked questions reach the page, with per-language wording")
    receipt = "r" + "9f" * 16
    body = {"receipt": receipt, "alias": "AskedGuest", "consent": True, "publish_consent": "declined",
            "photo_b64": photo, "event_consent": False, "event_consent_label": "For research"}
    for answers in ({}, {"food": "Pork"}, {"food__other": "  "}):
        got = _post_json(g_base + "/rpc/submit", {"payload": dict(body, answers=answers)})
        t.ok(got.get("status") == "question", "a missing or made-up answer is refused: %r" % (answers,), got)
    got = _post_json(g_base + "/rpc/submit", {"payload": dict(body, answers={
        "food": ["Halal"], "food__other": "peanut", "note": "=HYPERLINK(1)", "religion": "x", "extra": "x"})})
    rows = _post_json(control, {})["answerRows"]
    t.ok(got.get("status") == "queued", "an unticked optional research consent still registers", got)
    line = dict(zip(rows[0], rows[-1])) if rows else {}
    t.eq((line.get("Nickname"), line.get("food"), line.get("note"), line.get("Research consent"), "religion" in line),
         ("AskedGuest", "ฮาลาล; peanut", "=HYPERLINK(1)", "no", False),
         "the Answers tab keeps one readable row, choices in one wording, only shown questions")
    typed = _post_json(g_base + "/rpc/submit", {"payload": dict(
        body, receipt="r" + "8e" * 16, alias="TypedOnly", answers={"food__other": "nuts"})})
    t.ok(typed.get("status") == "queued", "typing alone answers a required tick question", typed)
    _post_json(control, {"configRows": [], "tabs": {
        "FaceEnrollQuestions": None, "FaceEnrollTexts": None, "FaceEnrollAnswers": None}})


def _google_queue_and_recovery(t, recon_base):
    node = shutil.which("node")
    if not t.ok(bool(node), "node is available to execute enroll_google_script.gs"):
        return
    gs_file = Path(_ROOT) / "apps" / "faces" / "enroll_google_script.gs"
    backup_file = gs_file.with_name("enroll_backup_script.gs")
    html_file = Path(_ROOT) / "apps" / "faces" / "enroll.html"
    html_text = html_file.read_text(encoding="utf-8")
    for lang_key in ("th:", "en:", "zh:", "ja:"):
        t.contains(html_text, lang_key, "enroll.html defines %s translations" % lang_key.rstrip(":"))

    js = (
        "const vm=require('vm'),fs=require('fs');const p={SHARED_SECRET:'kept'};let n=0,made=0;"
        "const c=vm.createContext({PropertiesService:{getScriptProperties:()=>({getProperty:k=>p[k]||null,"
        "setProperty:(k,v)=>{p[k]=v},setProperties:o=>Object.assign(p,o)})},"
        "Utilities:{getUuid:()=>'0000000'+(++n)+'-1111-2222-3333-444444444444'},"
        "SpreadsheetApp:{openById:()=>({getSheetByName:()=>({getLastRow:()=>1,getDataRange:()=>({getValues:()=>[]}),getRange:()=>({setValues(){},insertCheckboxes(){}})})}),getActiveSpreadsheet:()=>({getId:()=>'sheet',getSheetByName:()=>({getLastRow:()=>1,getLastColumn:()=>12})})},"
        "DriveApp:{getFolderById:()=>({getId:()=>'photos'}),getFoldersByName:()=>({hasNext:()=>true,next:()=>({getId:()=>'photos'})}),createFolder:()=>(made++,{getId:()=>'queue'})}});"
        "for(const f of process.argv.slice(1))vm.runInContext(fs.readFileSync(f,'utf8'),c);"
        "c.setupOneScript();const a=JSON.stringify(p);c.setupOneScript();const same=a===JSON.stringify(p);"
        "const kept=p.BACKUP_SECRET;delete p.SHARED_SECRET;delete p.BACKUP_SECRET;c.setupOneScript();"
        "const fresh=p.BACKUP_SECRET;p.BACKUP_SECRET=kept;"
        "console.log(JSON.stringify({p,same,made:made,fresh}))")
    ran = subprocess.run([node, "-e", js, str(backup_file), str(gs_file)], capture_output=True, text=True,
                         timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    got = json.loads(ran.stdout or "{}")
    made = got.get("p", {})
    t.eq((made.get("BACKUP_SECRET"), made.get("SHEET_ID"), made.get("FOLDER_ID"), made.get("INTAKE_PAUSED")),
         ("kept", "sheet", "queue", "true"), "one-time setup keeps the old backup secret and starts paused")
    t.ok(len(got.get("fresh") or "") >= 32 and got.get("fresh") != made.get("SYNC_SECRET"),
         "a sheet with no old backup secret gets its own")
    t.ok(len(made.get("SYNC_SECRET", "")) >= 32 and got.get("same") and got.get("made") == 1,
         "one-time setup makes the sync secret itself and can run again", ran.stderr[-300:])

    tabs_js = (
        "const vm=require('vm'),fs=require('fs'),tabs={},ticks=[];"
        "const book={getSheetByName:n=>tabs[n]||null,insertSheet:n=>{const rows=[];return tabs[n]={"
        "getLastRow:()=>rows.length,getDataRange:()=>({getValues:()=>rows}),setFrozenRows(){},autoResizeColumns(){},"
        "getRange:(r,c,h,w)=>({setValues:v=>rows.push(...v),insertCheckboxes:()=>ticks.push([n,r,c,h,w])})}}};"
        "const c=vm.createContext({SpreadsheetApp:{openById:()=>book},"
        "PropertiesService:{getScriptProperties:()=>({getProperty:()=>'sheet'})}});"
        "vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),c);c.setupFormTabs();c.setupFormTabs();"
        "const first={cfg:c.readEnrollConfig_({book}),ticks:ticks.length};"
        "const q=tabs.FaceEnrollQuestions,all=q.getDataRange().getValues(),total=all.length;"
        "all.splice(2);all[1][1]=false;all[1][4]='mine';c.setupFormTabs();"
        "console.log(JSON.stringify({...first,total,after:all.length,kept:[all[1][1],all[1][4]],"
        "on:all.slice(2).filter(r=>r[1]||r[2]).length}))")
    ran = subprocess.run([node, "-e", tabs_js, str(gs_file)], capture_output=True, text=True, encoding="utf-8",
                         timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    made = json.loads(ran.stdout or "{}")
    cfg = made.get("cfg", {})
    food = (cfg.get("questions") or [{}])[0]
    t.ok([q.get("key") for q in cfg.get("questions", [])] == ["food"] and food.get("required")
         and food.get("type") == "multi+text" and len(food.get("choices", {}).get("th", [])) == 3,
         "new tabs start with only the food question: three ticks plus typing, required", ran.stderr[-300:])
    t.ok(cfg.get("eventConsentShow") and not cfg.get("eventConsentRequired")
         and cfg["texts"]["en"].get("eventConsent") and made.get("ticks") == 2,
         "new tabs offer an optional research consent with tick boxes, and a second run changes nothing", made)
    t.ok(made.get("total") == 20 and made.get("after") == 20 and made.get("kept") == [False, "mine"]
         and made.get("on") == 0,
         "an older questions tab gets the missing ready-made rows unticked and keeps its own row", made)

    secret = "S" * 48
    with tempfile.TemporaryDirectory() as tmp:
        harness = Path(tmp) / "gs_harness.js"
        harness.write_text(_NODE_GS_HARNESS, encoding="utf-8")
        proc = subprocess.Popen(
            [node, str(harness), str(gs_file), str(html_file), secret, str(backup_file)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            first_line = proc.stdout.readline().strip()
            port = json.loads(first_line)["port"]
            g_base = "http://127.0.0.1:%d" % port
            exec_url = g_base + "/exec"
            _duplicate_alert_delivery(t, exec_url, g_base + "/admin/control", secret, recon_base)
            _signup_while_alert_waits(t)

            # 1. doGet renders enroll.html with viewport meta (and no solo/group party mode)
            with urllib.request.urlopen(exec_url, timeout=10) as r:
                doget = json.loads(r.read().decode("utf-8"))
            t.ok(doget.get("len", 0) > 4000 and ["viewport", "width=device-width, initial-scale=1"] in doget.get("metas", []),
                 "Apps Script doGet serves enroll.html with responsive viewport", doget)
            enroll_src = (Path(_ROOT) / "apps" / "faces" / "enroll.html").read_text(encoding="utf-8")
            t.ok("soloBtn" not in enroll_src and "groupBtn" not in enroll_src,
                 "solo/group buttons removed from enroll.html")

            # 1b. Admin sheet config + XSS URL sanitization + cool unique random aliases
            _post_json(g_base + "/admin/control", {"configRows": [
                ["realNameShow", "true"],
                ["realNameRequired", "false"],
                ["aliasRequired", "true"],
                ["footerNote", "Event rules summary"],
                ["rulesUrl", "javascript:alert(1)"],
                ["rulesLinkText", "Open PDF"],
                ["randomStyle", "en"],
            ]})
            cfg_bad_url = _post_json(g_base + "/rpc/config", {})
            t.ok(cfg_bad_url.get("ok") and cfg_bad_url["form"]["footerNote"] == "Event rules summary"
                 and cfg_bad_url["form"]["rulesUrl"] == "",
                 "Admin config loads from Sheet and strips unsafe javascript: rulesUrl", cfg_bad_url)
            _post_json(g_base + "/admin/control", {"configRows": [
                ["footerNote", "Event rules summary"],
                ["rulesUrl", "https://example.com/rules.pdf"],
                ["rulesLinkText", "Open PDF"],
            ]})
            cfg_ok = _post_json(g_base + "/rpc/config", {})
            t.eq(cfg_ok["form"]["rulesUrl"], "https://example.com/rules.pdf",
                 "Admin config allows https:// PDF rulesUrl")
            rnd_en = _post_json(g_base + "/rpc/random-alias", {"style": "en", "lang": "th"})
            rnd_th = _post_json(g_base + "/rpc/random-alias", {"style": "lang", "lang": "th"})
            t.ok(rnd_en.get("ok") and not rnd_en["alias"].startswith("Guest-")
                 and rnd_th.get("ok") and any("\u0E00" <= ch <= "\u0E7F" for ch in rnd_th["alias"]),
                 "Google random alias generates cool EN default and Thai style on request", (rnd_en, rnd_th))

            valid_jpg = _jpeg_url(_TEST_JPEG)
            r1 = "r" + "a1" * 16

            # 2. Negative tests: non-private storage, missing consent, bad photo, oversized photo, bad alias, wrong secret
            _post_json(g_base + "/admin/control", {"sheetAccess": "ANYONE_WITH_LINK"})
            pub_sheet = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": True, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            t.eq(pub_sheet.get("status"), "busy", "publicly shared Sheet is refused fail-closed")
            _post_json(g_base + "/admin/control", {"sheetAccess": "PRIVATE", "folderAccess": "ANYONE_WITH_LINK"})
            pub_folder = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": True, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            t.eq(pub_folder.get("status"), "busy", "publicly shared Drive folder is refused fail-closed")
            _post_json(g_base + "/admin/control", {"folderAccess": "PRIVATE"})

            request = {"receipt": r1, "alias": "GuestA", "consent": True,
                       "publish_consent": "declined", "photo_b64": valid_jpg}
            for field, collaborator in (("sheetAccess", "COMMENTER"), ("folderAccess", "GROUP")):
                _post_json(g_base + "/admin/control", {field: collaborator})
                t.eq(_post_json(g_base + "/rpc/submit", {"payload": request}), {"status": "busy"},
                     "%s rejects explicit collaborators even when link sharing is private" % field)
                _post_json(g_base + "/admin/control", {field: "PRIVATE"})

            no_consent = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": False, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            t.eq(no_consent.get("status"), "consent", "missing consent is rejected on Google intake")

            no_pub = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": True, "photo_b64": valid_jpg,
            }})
            t.eq(no_pub.get("status"), "publishConsent", "missing PDPA publish choice is rejected when required")

            bad_magic = "data:image/jpeg;base64," + base64.b64encode(b"NOT_A_JPEG" * 40).decode("ascii")
            bad_photo = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": True, "publish_consent": "declined", "photo_b64": bad_magic,
            }})
            t.eq(bad_photo.get("status"), "photo", "non-JPEG bytes are rejected on Google intake")

            corrupt_jpg = _jpeg_url(b"\xff\xd8\xff\xe0JFIF\x00" + b"x" * 512 + b"\xff\xd9")
            t.eq(_post_json(g_base + "/rpc/submit", {"payload": {**request, "photo_b64": corrupt_jpg}}),
                 {"status": "photo", "input": True}, "a malformed JPEG with valid start and end markers is rejected offline")
            t.eq(_post_json(g_base + "/admin/control", {})["files"], [], "rejected photos never reach Drive")

            dqt = _TEST_JPEG.index(b"\xff\xdb")
            zero_quant = bytearray(_TEST_JPEG)
            zero_quant[dqt + 5] = 0
            sos = _TEST_JPEG.index(b"\xff\xda")
            scan = sos + 2 + int.from_bytes(_TEST_JPEG[sos + 2:sos + 4], "big")
            for invalid, label in (
                (zero_quant, "zero quantization coefficient"),
                (_TEST_JPEG[:scan + 1] + b"\xff\xd9", "incomplete entropy scan with valid JPEG markers"),
            ):
                got = _post_json(g_base + "/rpc/submit", {"payload": {**request, "photo_b64": _jpeg_url(invalid)}})
                t.eq(got.get("status"), "photo", "Google rejects " + label)
            t.eq(_post_json(g_base + "/admin/control", {})["files"], [], "corrupt JPEGs never reach Drive")

            oversized = "data:image/jpeg;base64," + base64.b64encode(
                b"\xff\xd8\xff\xe0" + b"x" * (1024 * 1024 + 32) + b"\xff\xd9"
            ).decode("ascii")
            big_photo = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "GuestA", "consent": True, "publish_consent": "declined", "photo_b64": oversized,
            }})
            t.eq(big_photo.get("status"), "photo", "oversized >1 MiB photo is rejected on Google intake")

            bad_alias = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "<script>bad</script>", "consent": True, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            t.eq(bad_alias.get("status"), "alias", "HTML/script alias is rejected on Google intake")

            denied = _post_json(exec_url, {"action": "claim", "secret": "wrong-" + "0" * 40})
            t.eq(denied.get("status"), "denied", "doPost refuses mismatched sync secret")

            # 3. Offline queueing while MICE is unavailable + idempotent submit retry + real name + declined publish consent
            queued1 = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "Cloudไทย", "real_name": "Somchai Test",
                "consent": True, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            queued1_dup = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r1, "alias": "Cloudไทย", "real_name": "Somchai Test",
                "consent": True, "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            # Another guest trying the same queued alias gets aliasDup immediately!
            dup_queued = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": "r" + "99" * 16, "alias": "Cloudไทย", "consent": True,
                "publish_consent": "consented", "photo_b64": valid_jpg,
            }})
            t.ok(dup_queued.get("status") == "aliasDup" and dup_queued.get("suggested") == "Cloudไทย-2",
                 "duplicate alias against queued Google signup returns aliasDup + suggestion", dup_queued)
            chk_dup = _post_json(g_base + "/rpc/check-alias", {"alias": "Cloudไทย"})
            t.ok(chk_dup.get("ok") and not chk_dup.get("available") and chk_dup.get("suggested") == "Cloudไทย-2",
                 "Google real-time checkAlias detects queued duplicate", chk_dup)
            st_before = _post_json(g_base + "/rpc/status", {"receipt": r1})
            ctrl_before = _post_json(g_base + "/admin/control", {})
            t.ok(queued1.get("status") == "queued" and queued1_dup.get("status") == "queued"
                 and st_before == {"status": "queued"} and len(ctrl_before["files"]) == 1,
                 "offline Google signup queues once without claiming synced early or duplicating Drive blobs",
                 (queued1, st_before, ctrl_before))

            # 4. Fault recovery: person created in FaceReg, PDPA record fails 503 -> lease expires -> resumes without duplicate person!
            backup = SheetBackup(recon_base + "/sheet-backup", secret="sec1", timeout=5.0)
            enr = FaceEnroller(recon_base, lambda: "tok-1", config=EnrollConfig({"enroll": {}}), backup=backup)
            worker = CloudEnrollment(lambda: enr, settings=lambda: (exec_url, secret))

            _FakeReconize.fail_pdpa_once = True
            step1 = worker.step()
            st_mid = _post_json(g_base + "/rpc/status", {"receipt": r1})
            t.ok(step1 == "retry" and st_mid == {"status": "queued"},
                 "transient PDPA failure keeps queue item pending and never ACKs early", (step1, st_mid))

            # While lease is active, a second poll sees empty (locked by lease)
            t.eq(worker.step(), "empty", "active claim lease prevents concurrent double-processing")

            # Advance clock past 120s lease; retry recovers existing participant_id, records PDPA, ACKs, and trashes blob!
            _post_json(g_base + "/admin/control", {"advanceMs": 125000})
            step2 = worker.step()
            st_after = _post_json(g_base + "/rpc/status", {"receipt": r1})
            ctrl_after = _post_json(g_base + "/admin/control", {})
            expected_pid = "QR-G-" + r1[1:]
            matching_people = [p for p in _FakeReconize.people if p.get("participant_id") == expected_pid]
            t.ok(step2 == "delivered" and st_after == {"status": "synced", "alias": "Cloudไทย"}
                 and len(matching_people) == 1 and ctrl_after["files"][0]["trashed"] is True,
                 "expired lease recovers existing FaceReg person once, verifies PDPA, ACKs, and trashes Drive photo",
                 (step2, st_after, matching_people, ctrl_after))
            t.eq(_FakeReconize.consents[-1]["choice"], "declined",
                 "a Google publication refusal reaches FaceReg without preventing sync")

            count_before = _post_json(g_base + "/admin/control", {})
            unknown = _post_json(g_base + "/rpc/status", {"receipt": "r" + "09" * 16})
            count_after = _post_json(g_base + "/admin/control", {})
            t.eq(unknown, {"status": "missing"}, "unknown guest status returns missing")
            t.eq(count_after["driveServiceReads"], count_before["driveServiceReads"],
                 "unknown guest receipt does not consume Drive quota")
            polls = 86400 // POLL_SECS
            idle = _post_json(g_base + "/admin/idle-day", {"polls": polls, "intervalMs": POLL_SECS * 1000})
            t.eq(idle, {"empty": polls, "urlFetch": 0, "drive": 0},
                 "a full day of idle watcher polls uses zero Drive or URL Fetch calls")

            lost_after_person = "r" + "56" * 16
            _post_json(g_base + "/rpc/submit", {"payload": {**request, "receipt": lost_after_person,
                                                          "alias": "RecoverConsent"}})
            _FakeReconize.fail_pdpa_once = True
            t.eq(worker.step(), "retry", "consent write can fail after creating the FaceReg person")
            lost_file = _post_json(g_base + "/admin/control", {})["receipts"][-1]["fileId"]
            _post_json(g_base + "/admin/control", {"deleteFileId": lost_file, "advanceMs": 125000})
            t.eq(worker.step(), "delivered", "existing FaceReg person gets consent even after the photo is lost")
            recovered = [p for p in _FakeReconize.people if p["participant_id"] == "QR-G-" + lost_after_person[1:]]
            t.eq(len(recovered), 1, "lost photo recovery leaves exactly one FaceReg participant")
            consent_count = sum(recovered[0]["id"] in item["person_ids"] and item["choice"] == "declined"
                                for item in _FakeReconize.consents) if recovered else 0
            t.eq(consent_count,
                 1, "the recovered person has one consent record")
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": lost_after_person}),
                 {"status": "synced", "alias": "RecoverConsent"}, "guest receives synced instead of a replacement request")

            refusal = {"consent": True, "publish_consent": "declined", "photo_missing": True}
            for receipt, source in (("r" + "63" * 16, "kiosk"), ("r" + "76" * 16, "admin")):
                legacy_id = "id-" + receipt
                _FakeReconize.people.append({"id": legacy_id, "participant_id": "QR-G-" + receipt[1:],
                                             "first_name": "ConsentRetry" + source})
                previous = {"person_ids": [legacy_id], "choice": "consented", "source": source}
                _FakeReconize.consents.append(previous)
                t.eq(enr.enroll_queued(receipt, refusal)[0], "synced", "publication repair never blocks enrollment")
                expected = "declined" if source == "kiosk" else "consented"
                t.eq(_FakeReconize.consents[-1]["choice"], expected,
                     "publication retry repairs the old kiosk default and honors admin decisions")
                if source == "kiosk":
                    _FakeReconize.consents.append(previous)
                    t.eq(enr.enroll_queued(receipt, refusal)[0], "synced", "the receipt remains valid after a new decision")
                    t.eq(_FakeReconize.consents[-1], previous, "the retry preserves a later kiosk decision")

            # The running worker must consume a second reply after a broken HTTP frame.
            _post_json(g_base + "/admin/control", {"truncateReply": True})
            with (patch.object(worker.stop, "is_set", side_effect=[False, False, True]),
                  patch.object(worker.stop, "wait") as wait):
                try:
                    worker.run()
                except http.client.IncompleteRead:
                    pass
                t.eq(wait.call_count, 2, "sync worker stays alive after a truncated Google reply")

            # Synced FaceReg names are rejected immediately on Google; offline-only collisions still resolve on sync.
            synced_dup = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": "r" + "b1" * 16, "alias": "MiceFan", "consent": True,
                "publish_consent": "consented", "photo_b64": valid_jpg,
            }})
            t.ok(synced_dup.get("status") == "aliasDup" and synced_dup.get("suggested") == "MiceFan-2",
                 "synced FaceReg alias is rejected immediately on Google intake", synced_dup)

            long_alias = "A" * 40
            for r_dup, alias, final_alias, pid_tag in (
                ("r" + "b2" * 16, "OfflineDup", "OfflineDup-2", "P-OFF"),
                ("r" + "f6" * 16, long_alias, "A" * 38 + "-2", "P-LONG"),
            ):
                _FakeReconize.people.append({"id": "existing-" + pid_tag, "participant_id": pid_tag, "first_name": alias})
                _post_json(g_base + "/rpc/submit", {"payload": {
                    "receipt": r_dup, "alias": alias, "consent": True,
                    "publish_consent": "consented", "photo_b64": valid_jpg,
                }})
                t.eq(worker.step(), "delivered", "Google signup with a colliding nickname is delivered")
                t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_dup}),
                     {"status": "synced", "alias": final_alias}, "guest status shows the valid suffixed nickname")
                people = [p["first_name"] for p in _FakeReconize.people if p["participant_id"] == "QR-G-" + r_dup[1:]]
                t.eq(people, [final_alias], "FaceReg has one person with the reported suffixed nickname")

            # A bad-face photo still needs to be retaken.
            r_bad_face = "r" + "c3" * 16
            _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r_bad_face, "alias": "NoFaceGuest", "consent": True,
                "publish_consent": "consented", "photo_b64": valid_jpg,
            }})
            _FakeReconize.fail_people_code = 422
            t.eq(worker.step(), "delivered", "FaceReg 422 bad-face photo is terminally classified")
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_bad_face}), {"status": "photo"},
                 "guest status reports photo issue for retry")

            # A confirmed trashed photo does not block the next signup.
            r_missing = "r" + "d4" * 16
            r_after = "r" + "e5" * 16
            _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r_missing, "alias": "LostBlob", "consent": True,
                "publish_consent": "consented", "photo_b64": valid_jpg,
            }})
            ctrl_m = _post_json(g_base + "/admin/control", {})
            lost_id = next(f["id"] for f in ctrl_m["files"] if f["name"] == r_missing + ".jpg")
            _post_json(g_base + "/admin/control", {"trashFileId": lost_id})
            _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": r_after, "alias": "Next日本", "consent": True,
                "publish_consent": "declined", "photo_b64": valid_jpg,
            }})
            t.eq(worker.step(), "delivered", "confirmed trashed Drive photo is reconciled with FaceReg")
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_missing}), {"status": "retryUpload"},
                 "missing photo with no FaceReg participant asks for replacement on the same receipt")
            _post_json(g_base + "/admin/control", {"failDriveRead": True})
            worker.step()
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_after}), {"status": "queued"},
                 "temporary Drive read failure keeps the signup queued")
            _post_json(g_base + "/admin/control", {"advanceMs": 125000})
            t.eq(worker.step(), "delivered", "the next signup syncs after Drive recovers")
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_after}), {"status": "synced", "alias": "Next日本"},
                 "Japanese alias syncs end-to-end after queue recovery")

            for n in range(500):
                _FakeReconize.people.append({"id": "page-%d" % n, "participant_id": "PAGE-%d" % n})
            _FakeReconize.people.append({"id": "second-page", "participant_id": "PAGE-LAST", "call_as": "CallOnly"})
            r_pause = "r" + "fa" * 16
            pause_payload = {"receipt": r_pause, "alias": "CallOnly", "consent": True,
                             "publish_consent": "consented", "photo_b64": valid_jpg}
            t.eq(_post_json(g_base + "/rpc/submit", {"payload": pause_payload}), {"status": "queued"},
                 "signup can queue before operator pauses admission")
            _post_json(g_base + "/admin/control", {"pauseIntake": True, "failTrash": True})
            t.eq(_post_json(g_base + "/rpc/submit", {"payload": pause_payload}), {"status": "queued"},
                 "admission pause preserves the receipt on submit retry")
            t.eq(_post_json(g_base + "/rpc/submit", {"payload": {**pause_payload, "receipt": "r" + "87" * 16}}),
                 {"status": "closed", "input": True}, "admission pause refuses new receipts")

            _FakeReconize.lose_pdpa_reply_once = True
            first = worker.step()
            t.eq(first, "delivered", "a dropped consent reply recovers via status without leaving the signup pending")
            if first != "delivered":  # Let the remaining assertions report independent failures.
                _post_json(g_base + "/admin/control", {"advanceMs": 125000})
                worker.step()
            t.eq(_post_json(g_base + "/rpc/status", {"receipt": r_pause}),
                 {"status": "synced", "alias": "CallOnly-2"},
                 "queued signup drains during rollback and checks call_as on later FaceReg pages")
            t.eq(_post_json(g_base + "/admin/control", {})["pendingCleanup"], 1,
                 "a failed Drive trash keeps a durable reference after FaceReg confirms")
            _post_json(g_base + "/admin/control", {"advanceMs": 125000})
            t.eq(worker.step(), "empty", "watcher can drain photo cleanup with no signup left")
            cleanup = _post_json(g_base + "/admin/control", {"pauseIntake": False})
            t.ok(cleanup["pendingCleanup"] == 0
                 and any(f["name"] == r_pause + ".jpg" and f["trashed"] for f in cleanup["files"]),
                 "a later watcher poll trashes the staged photo and clears its reference", cleanup)

            person_id = "QR-G-" + r_pause[1:]
            with patch.object(backup, "send_async") as send:
                t.ok(enr.enroll_queued(r_pause, pause_payload)[0] == "synced" and not send.called,
                     "a retry of a retained receipt reports synced without dispatching another backup")
            deadline = time.monotonic() + 1.0
            copies = []
            while time.monotonic() < deadline:
                copies = [b for b in _FakeReconize.backups if b.get("participant_id") == person_id]
                if copies:
                    break
                time.sleep(0.02)
            t.eq([b["alias"] for b in copies], ["CallOnly-2"],
                 "a committed consent with a dropped reply dispatches the legacy backup once")

            def submit(receipt, **changes):
                payload = {**request, "receipt": receipt, "alias": "Guest" + receipt[-4:]}
                payload.update(changes)
                return _post_json(g_base + "/rpc/submit", {"payload": payload})

            def status(receipt):
                return _post_json(g_base + "/rpc/status", {"receipt": receipt})

            def control(**changes):
                return _post_json(g_base + "/admin/control", changes)

            def row(receipt):
                return next((item for item in control()["receipts"] if item["id"] == receipt), {})

            interrupted = "r" + "51" * 16
            control(failReservationFlush=True)
            t.eq(submit(interrupted), {"status": "busy"}, "failed reservation flush refuses the upload")
            t.ok(not row(interrupted) and all(f["name"] != interrupted + ".jpg" for f in control()["files"]),
                 "no receipt and no orphaned selfie after the failed reservation")

            control(failQueueWrite=True)
            t.eq(submit(interrupted), {"status": "busy"}, "an interrupted promotion does not report queued")
            staged = row(interrupted)
            t.ok(staged.get("state") == "staging" and any(f["id"] == staged.get("fileId") for f in control()["files"]),
                 "interrupted promotion leaves a receipt and its staged file ID")
            replacement = _jpeg_url(_TEST_JPEG[:2] + b"\xff\xfe\x00\x05new" + _TEST_JPEG[2:])
            t.eq(submit(interrupted, photo_b64=replacement), {"status": "pendingCheck"},
                 "a replaced photo cannot reuse an interrupted receipt")
            t.eq(submit(interrupted, alias="ChangedDetails"), {"status": "pendingCheck"},
                 "a replacement request cannot reuse the same receipt either")
            t.ok(submit(interrupted) == {"status": "queued"} and row(interrupted)["fileId"] == staged.get("fileId")
                 and sum(f["name"] == interrupted + ".jpg" for f in control()["files"]) == 1,
                 "the exact retry promotes the original file without a second upload")
            t.eq(worker.step(), "delivered", "reconciled receipt reaches FaceReg")

            lost_reply = "r" + "52" * 16
            control(failCreateReply=True)
            t.eq(submit(lost_reply), {"status": "busy"}, "lost Drive create reply leaves upload unresolved")
            t.eq(status(lost_reply), {"status": "queued"}, "public status promotes the existing photo with MICE offline")
            control(pauseIntake=True, advanceMs=601000)
            t.eq(worker.step(), "delivered", "watcher recovers a committed upload after timeout during rollback")
            t.ok(status(lost_reply)["status"] == "synced" and not row(lost_reply).get("fileId"),
                 "recovered upload syncs and clears its storage reference")

            abandoned = "r" + "53" * 16
            control(pauseIntake=False, failCreateBeforeCommit=True)
            t.eq(submit(abandoned), {"status": "busy"}, "uncommitted upload leaves a timed reservation")
            t.eq(worker.step(), "empty", "watcher respects the staging deadline")
            t.eq(status(abandoned), {"status": "pendingCheck"}, "the guest can still retry the original receipt")
            control(lockBusy=True)
            t.ok(not status(abandoned).get("input"), "a busy status poll never tells the guest to send again")
            control(lockBusy=False)
            control(advanceMs=601000)
            t.ok(status(abandoned) == {"status": "retryUpload"} and not row(abandoned).get("fileId"),
                 "public status unlocks the same receipt after the absent upload expires with MICE offline")
            t.eq(submit(abandoned, photo_b64=replacement), {"status": "queued"},
                 "replacement photo queues against the original receipt without the watcher")
            t.eq(sum(item["id"] == abandoned for item in control()["receipts"]), 1,
                 "reloading and replacing never inserts a duplicate receipt")
            t.eq(worker.step(), "delivered", "the restarted watcher delivers the replacement exactly once")

            deleted = "r" + "54" * 16
            control(pauseIntake=False)
            t.eq(submit(deleted), {"status": "queued"}, "deletion test starts from a queued photo")
            control(pauseIntake=True, deleteFileId=row(deleted).get("fileId"))
            t.eq(worker.step(), "delivered", "a permanently deleted queued photo does not block rollback")
            t.ok(status(deleted) == {"status": "retryUpload"} and not row(deleted).get("fileId"),
                 "Drive 404 closes the receipt with a re-upload result and clears its file ID")

            shared = "r" + "55" * 16
            control(pauseIntake=False, createdFileAccess="COMMENTER")
            t.eq(submit(shared), {"status": "busy"}, "a staged photo with an explicit collaborator cannot queue")
            file_id = row(shared).get("fileId")
            control(fileAccess={"id": file_id, "access": "PRIVATE"}, createdFileAccess="PRIVATE")
            t.eq(submit(shared), {"status": "queued"}, "restoring owner-only access allows the exact upload to queue")
            control(fileAccess={"id": file_id, "access": "GROUP"})
            t.eq(worker.step(), "busy", "a photo shared later cannot be read by the sync worker")
            control(fileAccess={"id": file_id, "access": "PRIVATE"}, advanceMs=125000, failTrash=True)
            t.eq(worker.step(), "delivered", "the same lease recovers after owner-only access is restored")
            control(deleteFileId=file_id, advanceMs=125000)
            t.eq(worker.step(), "empty", "a terminal receipt with a permanently deleted photo drains")
            t.ok(control()["pendingCleanup"] == 0 and not row(shared).get("fileId"),
                 "permanent deletion during cleanup clears the file reference")

            event_receipt = "r" + "bf" + "ba" * 15
            terms = "I agree to the event rules"
            control(pauseIntake=False, configRows=[["eventConsentLabel", terms]])
            t.eq(submit(event_receipt, consent=False, event_consent=True, event_consent_label=terms),
                 {"status": "consent", "input": True}, "event acceptance cannot substitute for biometric consent")
            t.eq(submit(event_receipt, event_consent=False, event_consent_label=terms),
                 {"status": "eventConsent", "input": True}, "a required event consent rejects an unchecked box")
            control(configRows=[["eventConsentLabel", terms], ["eventConsentRequired", False]])
            t.eq(submit(event_receipt, event_consent=True, event_consent_label="Old rules"),
                 {"status": "eventConsent", "input": True}, "a stale event consent label cannot be recorded")
            t.eq(submit(event_receipt, event_consent=False, event_consent_label=terms), {"status": "queued"},
                 "optional event consent can be declined")
            t.eq((row(event_receipt)["request"]["event_consent"], row(event_receipt)["request"]["event_consent_label"]),
                 (False, terms), "the private Google queue keeps the choice with its exact terms")
            t.eq(worker.step(), "delivered", "an optional event refusal still reaches FaceReg")
            control(configRows=[["eventConsentLabel", terms], ["eventConsentShow", False]])
            hidden = "r" + "bf" + "bb" * 15
            t.eq(submit(hidden), {"status": "queued"}, "hidden event consent is not required")
            t.ok("event_consent" not in row(hidden)["request"], "hidden consent is absent from the private queue")
            t.eq(worker.step(), "delivered", "a hidden event choice leaves normal enrollment working")
            control(configRows=[])

            aliases = ["\u6708\u5149" * 17 + str(i) for i in range(5300)]
            real_post = worker._post
            batches = []

            sent = []

            def track_batch(url, sync_secret, action, **fields):
                sent.extend(fields.get("aliases", []))
                batches.append(len(worker._body(sync_secret, action, **fields)))
                return real_post(url, sync_secret, action, **fields)

            def available(alias):
                return _post_json(g_base + "/rpc/check-alias", {"alias": alias})["available"]

            with patch.object(enr, "taken_aliases", return_value=(aliases, "")), patch.object(worker, "_post", side_effect=track_batch):
                t.ok(worker.sync_taken_aliases(exec_url, secret, enr, force=True), "a complete CJK alias snapshot publishes")
            t.ok(sent and all(len(v) == 64 and set(v) <= set("0123456789abcdef") for v in sent),
                 "Google receives keyed hashes, never FaceReg nicknames", sent[:2])
            t.ok(len(batches) > 1 and max(batches) <= 262144, "all alias requests fit the byte cap", batches)
            t.ok(not available(aliases[-1]), "Google detects an occupied CJK alias past the former 5,000 cap")
            partial = {"action": "syncAliases", "secret": secret, "snapshot": "f" * 32,
                       "offset": 0, "total": 2, "aliases": ["Uncommitted"]}
            t.eq(_post_json(exec_url, partial), {"status": "staged"}, "interrupted alias snapshot stages a batch")
            t.ok(not available(aliases[-1]) and available("Uncommitted"),
                 "interrupted staging leaves the previously published alias snapshot visible")
            with patch.object(enr, "taken_aliases", return_value=([], "")):
                t.ok(worker.sync_taken_aliases(exec_url, secret, enr, force=True), "a fresh empty alias snapshot publishes")
            t.ok(available(aliases[-1]), "publishing a shorter snapshot clears its stale tail")
            with patch.object(enr, "taken_aliases", return_value=(["007"], "")):
                t.ok(worker.sync_taken_aliases(exec_url, secret, enr, force=True), "a numeric alias publishes")
            t.ok(not available("007"), "a numeric alias with a leading zero stays taken in the Sheet")

            backup_data = {"secret": secret, "alias": "BackupGuest", "photo_b64": valid_jpg,
                           "event_consent": False, "event_consent_label": terms}
            denied = _post_json(g_base + "/backup", {"payload": {**backup_data, "secret": "incorrect"}})
            t.ok(not denied["result"]["ok"] and denied["photos"] == 0, "backup rejects the wrong secret before a write")
            unconfigured = _post_json(g_base + "/backup", {"payload": backup_data, "sheetId": ""})
            t.ok(not unconfigured["result"]["ok"] and unconfigured["photos"] == 0,
                 "unconfigured backup fails before creating a photo")
            copied = _post_json(g_base + "/backup", {"payload": backup_data, "sheetId": "backup-sheet"})
            t.ok(copied["result"]["ok"] and copied["photos"] == 1 and copied["rows"][1][-2:] == [False, terms]
                 and copied["rows"][0][-4:] == ["Real Name", "Publish Consent", "Event Consent", "Event Consent Label"],
                 "backup web app opens the configured sheet, extends older headers, and stores the photo and choice")

            import io
            from PIL import Image
            square = io.BytesIO()
            Image.new("RGB", (960, 960), (90, 120, 150)).save(square, "JPEG", quality=88, subsampling=0)
            _post_json(g_base + "/admin/control", {"configRows": [["realNameShow", "false"], ["realNameRequired", "false"]]})
            hidden = "r" + "4a" * 16
            got = _post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": hidden, "alias": "SquareSelfie", "real_name": "Not Collected", "consent": True,
                "publish_consent": "declined", "photo_b64": _jpeg_url(square.getvalue())}})
            t.eq(got, {"status": "queued"}, "a full-size 4:4:4 square selfie is accepted")
            saved = next((r for r in _post_json(g_base + "/admin/control", {})["receipts"] if r["id"] == hidden), {})
            t.eq(saved.get("request", {}).get("real_name"), "", "a hidden real-name field is not stored")
            _post_json(g_base + "/admin/control", {"configRows": []})

            cap_receipt = "r" + "17" * 16
            cap_payload = {"payload": {"receipt": cap_receipt, "alias": "LimitGuest", "consent": True,
                                       "publish_consent": "declined", "photo_b64": valid_jpg}}
            _post_json(g_base + "/admin/control", {"lockBusy": True})
            t.eq(_post_json(g_base + "/rpc/submit", cap_payload), {"status": "busy", "input": True},
                 "Apps Script rejects admission when its script lock is busy")
            _post_json(g_base + "/admin/control", {"lockBusy": False})
            _post_json(g_base + "/admin/control", {"seed": {"state": "queued", "count": 600}})
            free = {"payload": {**cap_payload["payload"], "receipt": "r" + "46" * 16, "alias": "NoLimit"}}
            t.eq(_post_json(g_base + "/rpc/submit", free), {"status": "queued"},
                 "with no cap set, a long queue still accepts signups")
            _organizer_questions(t, g_base, valid_jpg)
            _post_json(g_base + "/admin/control", {"configRows": [["maxPending", 200], ["maxPerDay", "500"]]})
            for state, limit in (("queued", 200), ("synced", 500)):
                _post_json(g_base + "/admin/control", {"seed": {"state": state, "count": limit - 1}})
                cap_payload["payload"]["alias"] = "LimitGuest-" + state
                t.eq(_post_json(g_base + "/rpc/submit", cap_payload), {"status": "queued"},
                     "%s admission accepts the last available slot" % state)
                cap_payload["payload"]["receipt"] = "r" + ("28" if state == "queued" else "39") * 16
                cap_payload["payload"]["alias"] = "LimitOver-" + state
                t.eq(_post_json(g_base + "/rpc/submit", cap_payload), {"status": "closed", "input": True},
                     "%s admission rejects when at capacity" % state)
            t.eq(_post_json(g_base + "/admin/control", {})["createdUnderLock"], 0,
                 "no selfie is uploaded while the script lock is held")

            # Start with an empty signup queue, then interleave three calls inside the alert's setValues.
            control(seed={"state": "queued", "count": 0})
            t.eq(_post_json(g_base + "/rpc/submit", {"payload": {
                "receipt": "r" + "86" * 16, "alias": "DuringAlert", "consent": True,
                "publish_consent": "declined", "photo_b64": valid_jpg,
            }}), {"status": "queued"}, "queue a signup for the Sheet-write stall")
            alert = {"id": "85" * 16, "created_at": "2026-12-28T07:30:00+00:00"}
            post_alert = {"secret": secret, "action": "duplicateAlerts", "alerts": [alert]}
            control(duringAlertWrite=alert)
            t.eq(_post_json(exec_url, post_alert).get("status"), "saved", "stalled alert eventually saves")
            t.eq(control()["duringAlertResult"], ["claimed", "acknowledged", "busy"],
                 "signup claim and finish succeed during Sheet write while a competing alert waits")
            t.eq(_post_json(exec_url, post_alert).get("status"), "saved", "competing retry sees the saved row")
            t.eq(sum(row[0] == alert["id"] for row in control()["duplicateAlerts"]), 1,
                 "overlapping alert and retry store the ID only once")

            # A signup holds the lock for a few seconds when the alert writer gives its lease back.
            alert["id"] = "89" * 16
            control(seed={"state": "queued", "count": 0}, contendedMs=5000)
            t.eq(_post_json(exec_url, post_alert).get("status"), "busy", "a contended lock delays a new alert")
            control(contendedMs=0)
            control(contendAfterWrite=5000)
            t.eq(_post_json(exec_url, post_alert).get("status"), "saved", "alert saves before the contention")
            control(contendedMs=0)
            alert["id"] = "8a" * 16
            t.eq(_post_json(exec_url, post_alert).get("status"), "saved",
                 "lease release waited for the contended lock, so the next alert is not stuck")

            alert["id"] = "87" * 16
            control(failAlertFlush=True)
            t.eq(_post_json(exec_url, post_alert).get("status"), "busy", "uncertain Sheet flush is unconfirmed")
            t.eq(_post_json(exec_url, post_alert).get("status"), "busy", "uncertain flush retains the writer lease")
            control(advanceMs=31 * 60 * 1000 + 1)
            t.eq(_post_json(exec_url, post_alert).get("status"), "saved", "expired alert lease allows retry")
            t.eq(sum(row[0] == alert["id"] for row in control()["duplicateAlerts"]), 1,
                 "retry deduplicates the row if the first flush committed")
        finally:
            proc.kill()
            proc.wait(timeout=5)


def run(t):
    _as_the_hub_runs_it(t)
    _backup_switch(t)
    _cloud_link_and_settings(t)
    _FakeReconize.people = [{"id": "id-0", "participant_id": "P000", "first_name": "MiceFan"}]
    _FakeReconize.consents = []
    _FakeReconize.backups = []
    _FakeReconize.fail_pdpa_once = False
    _FakeReconize.fail_people_code = 0
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeReconize)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    journal_dir = tempfile.TemporaryDirectory()
    try:
        base = "http://127.0.0.1:%d" % port
        backup = SheetBackup(base + "/sheet-backup", secret="sec1", timeout=5.0)
        journal = PublicationJournal(Path(journal_dir.name) / "publication.sqlite3")
        enr = FaceEnroller(base, lambda: "tok-1", config=EnrollConfig({"enroll": {}}), backup=backup, journal=journal)

        # 1. Real-time alias availability + duplicate suggestion
        got, code = enr.check_alias("MiceFan")
        t.ok(code == 200 and not got["available"] and got["suggested"] == "MiceFan-2",
             "duplicate alias is detected and suggests MiceFan-2", (code, got))
        got2, code2 = enr.check_alias("NewPlayer")
        t.ok(code2 == 200 and got2["available"], "unused alias is available", (code2, got2))

        # 2. PDPA consent & publish choice validation
        fake_jpg = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 400 + b"\xff\xd9").decode("ascii")
        no_c, no_code = enr.enroll({"alias": "NewPlayer", "consent": False, "publish_consent": "declined", "photo_b64": fake_jpg})
        t.ok(no_code == 400 and not no_c["ok"], "enrollment without PDPA consent is refused", (no_code, no_c))

        # 2b. Cool unique random alias (EN default + TH style)
        rnd_en, rcode1 = enr.random_alias(style="en", lang="th")
        rnd_th, rcode2 = enr.random_alias(style="lang", lang="th")
        t.ok(rcode1 == 200 and not rnd_en["alias"].startswith("Guest-")
             and rcode2 == 200 and any("\u0E00" <= ch <= "\u0E7F" for ch in rnd_th["alias"]),
             "local random_alias produces cool EN default and Thai style", (rnd_en, rnd_th))

        # 3. Duplicate alias refused on POST with suggestion
        dup_r, dup_code = enr.enroll({"alias": "MiceFan", "consent": True, "publish_consent": "declined", "photo_b64": fake_jpg})
        t.ok(dup_code == 409 and dup_r.get("duplicate") and dup_r.get("suggested") == "MiceFan-2",
             "duplicate alias on submit returns 409 + suggestion", (dup_code, dup_r))

        # 4. Successful local enrollment creates person with real_name + declined publish_consent, records PDPA consent, queues Sheet backup
        ok_r, ok_code = enr.enroll({
            "alias": "NewPlayer",
            "real_name": "Nong MICE",
            "consent": True,
            "publish_consent": "declined",
            "photo_b64": "data:image/jpeg;base64," + fake_jpg,
        })
        t.ok(ok_code == 200 and ok_r.get("ok") and ok_r.get("consent_recorded")
             and ok_r.get("real_name") == "Nong MICE" and ok_r.get("publish_consent") == "declined",
             "valid enrollment succeeds with optional real name and declined publish consent", (ok_code, ok_r))
        t.ok(len(_FakeReconize.consents) == 1 and _FakeReconize.consents[0].get("choice") == "declined",
             "Wi-Fi publication refusal reaches FaceReg without blocking enrollment", _FakeReconize.consents)

        for _ in range(20):
            if _FakeReconize.backups:
                break
            time.sleep(0.05)
        t.ok(len(_FakeReconize.backups) == 1 and _FakeReconize.backups[0].get("secret") == "sec1"
             and _FakeReconize.backups[0].get("alias") == "NewPlayer"
             and _FakeReconize.backups[0].get("real_name") == "Nong MICE"
             and _FakeReconize.backups[0].get("publish_consent") == "declined",
             "async Google Sheet/Drive backup receives real_name and publish_consent", _FakeReconize.backups)

        params = {"alias": "WifiRecovery", "consent": True, "publish_consent": "declined", "photo_b64": fake_jpg}
        _FakeReconize.fail_pdpa_once = True
        pending, code = enr.enroll(params)
        t.ok(code == 202 and pending.get("publication_pending") is True and not pending.get("ok"),
             "Wi-Fi reports pending when FaceReg creates the person but cannot record publication refusal")
        recovered = FaceEnroller(base, lambda: "tok-1", journal=PublicationJournal(journal.path))
        with patch("apps.faces.enroll.time.time", return_value=time.time() + 75):
            recovered.retry_local_publications()
            recovered.retry_local_publications()
            t.eq(journal.pending(base), [], "the restarted watcher clears the journal once FaceReg confirms")
        t.eq(sum(p["first_name"] == "WifiRecovery" for p in _FakeReconize.people), 1,
             "Wi-Fi publication retry never recreates the participant or resends the photo")
        t.eq([c["choice"] for c in _FakeReconize.consents if c["person_ids"] == [pending.get("person_id")]],
             ["declined"], "the restarted watcher records the original Wi-Fi refusal exactly once")

        _FakeReconize.fail_create_once = True
        refused, code = enr.enroll({**params, "alias": "WifiOutage"})
        t.ok(code == 503 and not refused.get("publication_pending"),
             "a create that saved nobody asks the guest to send again", (code, refused))

        real_urlopen = urllib.request.urlopen

        def lose_create(req, *args, _error=None, _lost=None, **kwargs):
            # FaceReg is gone from the create on, so no later read answers either.
            if _lost or getattr(req, "method", "") == "POST" or getattr(req, "data", None):
                _lost.append(1)
                raise _error
            return real_urlopen(req, *args, **kwargs)

        for alias, error, want in (("WifiSlow", TimeoutError("timed out"), 202),
                                   ("WifiDown", urllib.error.URLError(ConnectionRefusedError()), 503)):
            with patch("apps.faces.enroll.urllib.request.urlopen",
                       lambda req, *a, _e=error, _l=[], **k: lose_create(req, *a, _error=_e, _lost=_l, **k)):
                answer, code = enr.enroll({**params, "alias": alias})
            t.ok(code == want and bool(answer.get("retry")) == (want == 503),
                 "%s: only a create that never arrived asks to send again" % alias, (code, answer))

        later = FaceEnroller(base, lambda: "tok-1", journal=PublicationJournal(Path(journal_dir.name) / "later.sqlite3"))
        for latest, choice, writes in (("declined", "consented", 0), ("consented", "consented", 0),
                                       ("consented", "declined", 1), ("pending", "consented", 1)):
            later.journal.reserve(base, "QR-L-later-%s-%s" % (latest, choice), choice, {})
            with patch.object(later, "_find_by_participant_id", return_value=({"id": "id-x"}, True)), \
                    patch.object(later, "_req_json", return_value=({"status": latest, "history": []}, 200)), \
                    patch.object(later, "_confirm_publication", return_value=True) as confirm, \
                    patch("apps.faces.enroll.time.time", return_value=time.time() + 75):
                later.retry_local_publications()
                left = later.journal.pending(base)
            t.eq((confirm.call_count, left), (writes, []),
                 "retry of %s over a later %s writes %d time(s)" % (choice, latest, writes))

        journal.reserve(base, "QR-L-never-created", "declined", {})
        for after, left, label in ((75, 1, "is kept while the upload may still land"),
                                   (3700, 0, "is dropped once FaceReg confirms nobody was created")):
            with patch("apps.faces.enroll.time.time", return_value=time.time() + after):
                recovered.retry_local_publications()
            with closing(sqlite3.connect(journal.path)) as db:
                rows = db.execute("SELECT COUNT(*) FROM signup WHERE pid = 'QR-L-never-created'").fetchone()[0]
            t.eq(rows, left, "a Wi-Fi signup with no participant " + label)

        terms = "I agree to the event rules"
        optional = EnrollConfig({"enroll": {"form": {"eventConsentLabel": terms, "eventConsentRequired": False}}})
        configured = FaceEnroller(base, lambda: "tok-1", config=optional, journal=journal)
        event = {**params, "alias": "WifiEvent", "event_consent_label": terms, "event_consent": False}
        t.eq(configured.enroll({**event, "consent": False})[1], 400, "Wi-Fi event consent never waives biometric consent")
        t.eq(configured.enroll({**event, "event_consent_label": "Old rules"})[1], 400,
             "Wi-Fi rejects consent to an outdated event label")
        t.eq(configured.enroll(event)[1], 200, "Wi-Fi accepts optional event refusal")

        # 5. End-to-end Google Apps Script V8 intake, offline queue, fault recovery, and Drive cleanup
        _google_queue_and_recovery(t, base)
    finally:
        srv.shutdown()
        srv.server_close()
        journal_dir.cleanup()
