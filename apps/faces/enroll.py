"""Self-service QR face enrollment with PDPA consent and optional Sheet/Drive backup.

Runs behind both the face watcher (`apps/faces/service.py` :8769, standalone mode)
and MICE Hub (`main_python/hub_api_faces.py` :8642, integrated mode). Guests scan a
QR code on their phone without a Google login, capture a selfie, accept PDPA consent,
check alias availability in real time, and enroll directly into Face_Regonize.
"""
import base64
import json
import os
import random
import re
import sqlite3
import string
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, urlencode

from apps.faces import friend_api

MAX_PHOTO_BYTES = 4 * 1024 * 1024
MAX_ALIAS_LENGTH = 40
MAX_REAL_NAME_LENGTH = 80
ALIAS_RE = re.compile(rf"^[\w\-\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF ]{{1,{MAX_ALIAS_LENGTH}}}$")
REAL_NAME_RE = re.compile(rf"^[\w\.\-\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF ]{{1,{MAX_REAL_NAME_LENGTH}}}$")
NOT_SAVED = {"ok": False, "retry": True,
             "error": "Registration did not reach the face server. Please send it again."}
SAFE_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
RECEIPT_RE = re.compile(r"r[a-f0-9]{32}")

COOL_ALIAS_WORDS = {
    "en": (
        ("Neon", "Cyber", "Star", "Luna", "Nova", "Pixel", "Solar", "Astro",
         "Hyper", "Turbo", "Cosmo", "Frost", "Blaze", "Echo", "Orbit", "Prism",
         "Spark", "Swift", "Aero", "Zen", "Vibe", "Pulse", "Volt", "Cloud"),
        ("Fox", "Cat", "Wolf", "Panda", "Tiger", "Owl", "Hawk", "Lynx",
         "Bear", "Otter", "Koala", "Falcon", "Dragon", "Phoenix", "Raven", "Shiba",
         "Mochi", "Comet", "Kitsune", "Puma", "Corgi", "Orca", "Viper", "Fenix"),
    ),
    "th": (
        ("แมว", "หมาป่า", "จิ้งจอก", "แพนด้า", "เสือ", "นกฮูก", "มังกร", "นาก",
         "คอร์กี้", "ชิบะ", "เหยี่ยว", "หมี", "ฟีนิกซ์", "โลมา", "กระต่าย", "สิงโต"),
        ("อวกาศ", "สายฟ้า", "นีออน", "ดารา", "เมฆา", "จันทรา", "พายุ", "แสงดาว",
         "ไซเบอร์", "พิกเซล", "ตะวัน", "ลมหนาว", "ประกาย", "สุริยา", "เรืองแสง", "ทะยาน"),
    ),
    "zh": (
        ("霓虹", "星际", "赛博", "月光", "极光", "像素", "微风", "闪电"),
        ("狐", "猫", "狼", "熊猫", "虎", "鹰", "龙", "柴犬"),
    ),
    "ja": (
        ("ネオン", "ホシ", "サイバー", "ルナ", "ノヴァ", "ピクセル", "ソラ", "カゼ"),
        ("キツネ", "ネコ", "オオカミ", "パンダ", "トラ", "フクロウ", "ドラゴン", "シバ"),
    ),
}

FORM_DEFAULTS = {
    "realNameShow": True,
    "realNameRequired": False,
    "aliasShow": True,
    "aliasRequired": True,
    "randomStyle": "en",
    "eventConsentShow": True,
    "eventConsentRequired": True,
    "eventConsentLabel": "",
    "publishConsentShow": True,
    "publishConsentRequired": True,
    "publishConsentLabel": "",
    "footerNote": "",
    "rulesUrl": "",
    "rulesLinkText": "",
}


def _safe_url(value):
    text = str(value or "").strip()
    return text if SAFE_URL_RE.fullmatch(text) else ""


def _publication_choice(payload):
    return "consented" if str(payload.get("publish_consent") or "").strip().lower() == "consented" else "declined"


def _event_consent(payload, form):
    label = form["eventConsentLabel"]
    if not form["eventConsentShow"] or not label:
        return {}, True
    choice = payload.get("event_consent")
    if payload.get("event_consent_label") != label or not isinstance(choice, bool):
        return {}, False
    return {"event_consent": choice, "event_consent_label": label}, choice or not form["eventConsentRequired"]


def _parse_form_config(raw):
    d = raw if isinstance(raw, dict) else {}
    out = dict(FORM_DEFAULTS)
    for k in ("realNameShow", "realNameRequired", "aliasShow", "aliasRequired",
              "eventConsentShow", "eventConsentRequired",
              "publishConsentShow", "publishConsentRequired"):
        if k in d:
            out[k] = bool(d[k])
    style = str(d.get("randomStyle") or "en").strip().lower()
    out["randomStyle"] = style if style in ("en", "lang") else "en"
    for k in ("eventConsentLabel", "publishConsentLabel", "footerNote", "rulesLinkText"):
        if k in d:
            out[k] = str(d.get(k) or "").strip()[:400]
    if "rulesUrl" in d:
        out["rulesUrl"] = _safe_url(d.get("rulesUrl"))
    return out


class EnrollConfig:
    """Configuration slice under `enroll` in config/faces.json."""

    def __init__(self, raw=None):
        d = (raw or {}).get("enroll") if isinstance(raw, dict) else {}
        if not isinstance(d, dict):
            d = {}
        self.enabled = bool(d.get("enabled", True))
        self.require_consent = bool(d.get("requireConsent", True))
        self.alias_prefix = str(d.get("aliasPrefix") or "Guest").strip() or "Guest"
        self.max_photo_bytes = int(d.get("maxPhotoBytes") or MAX_PHOTO_BYTES)
        self.sheet_backup_url = str(d.get("sheetBackupUrl") or "").strip()
        self.sheet_backup_secret = str(d.get("sheetBackupSecret") or "").strip()
        self.form = _parse_form_config(d.get("form"))

    def form_config(self):
        return dict(self.form)


class BackupSettings:
    """This PC's Sheet/Drive backup switch, set on the faces page.

    config/faces.json is in a public repo, so the address and secret a person
    types are kept in a file that is never committed (.local/). With no such
    file the values in config/faces.json apply, as before.
    """

    HOST = "https://script.google.com/"

    def __init__(self, path=None):
        cfg = os.environ.get("MICE_FACES_CONFIG")
        self.path = Path(path) if path else (
            Path(cfg).parent / "faces_backup.local.json" if cfg else
            Path(__file__).resolve().parents[2] / ".local" / "faces_backup.json")

    def load(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return d if isinstance(d, dict) else None

    def apply(self, config):
        """Put this PC's choice over an EnrollConfig. Returns it."""
        d = self.load()
        if d is None:
            return config
        url = str(d.get("url") or "") or config.sheet_backup_url
        if d.get("url"):
            config.sheet_backup_secret = str(d.get("secret") or "")
        config.sheet_backup_url = url if d.get("on") else ""
        return config

    def view(self, config):
        """What the page may know: never the address, never the secret."""
        d = self.load() or {}
        url = str(d.get("url") or "") or config.sheet_backup_url
        secret = str(d.get("secret") or "") if d.get("url") else config.sheet_backup_secret
        on = bool(d.get("on")) if d else bool(url)
        return {"ok": True, "on": on and bool(url), "urlSet": bool(url), "secretSet": bool(secret)}

    def save(self, body, config):
        """(answer, code). An empty address or secret keeps the saved one."""
        if not isinstance(body, dict) or not isinstance(body.get("on"), bool):
            return {"ok": False, "error": "send on: true or false"}, 400
        url = str(body.get("url") or "").strip()
        secret = str(body.get("secret") or "").strip()
        if url and not url.startswith(self.HOST):
            return {"ok": False, "error": "the address must start with " + self.HOST}, 400
        d = self.load() or {}
        if url and url != d.get("url"):
            d = {"url": url}                 # an old secret never goes to a new address
        if secret:
            d["url"] = d.get("url") or config.sheet_backup_url
            d["secret"] = secret
        d["on"] = body["on"]
        if d["on"] and not (d.get("url") or config.sheet_backup_url):
            return {"ok": False, "error": "add the web app address first"}, 400
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(d), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError as e:
            return {"ok": False, "error": "could not save the setting: %s" % e}, 500
        return self.view(config), 200


class SheetBackup:
    """Non-blocking backup writer to a Google Apps Script Web App (Sheet + Drive)."""

    def __init__(self, url, secret="", timeout=15.0):
        self.url = (url or "").strip()
        self.secret = (secret or "").strip()
        self.timeout = float(timeout)

    def send_async(self, payload):
        if not self.url:
            return False
        t = threading.Thread(target=self._send_once, args=(dict(payload),), daemon=True)
        t.start()
        return True

    def _send_once(self, payload):
        if self.secret:
            payload["secret"] = self.secret
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=body,
            method="POST",
            headers={"Content-Type": "text/plain;charset=utf-8"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout):
                return True
        except Exception:                                    # noqa: BLE001
            return False


# A Wi-Fi upload times out after 20 s, so an hour is far past any late create by FaceReg.
PUBLICATION_ABSENT_AFTER = 3600


class PublicationJournal:
    """Keep Wi-Fi consent recoverable across crashes without retaining the photo."""

    def __init__(self, path=None):
        cfg = os.environ.get("MICE_FACES_CONFIG")
        directory = Path(cfg).parent if cfg else Path(__file__).resolve().parents[2] / ".local"
        self.path = Path(path) if path else directory / "faces_publication.sqlite3"

    def reserve(self, api, pid, choice, event):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        now = time.time()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS signup (
                    api TEXT, pid TEXT, choice TEXT, event_choice INTEGER, event_label TEXT,
                    received REAL, retry_at REAL, PRIMARY KEY (api, pid)
                )
            """)
            db.execute("INSERT INTO signup VALUES (?, ?, ?, ?, ?, ?, ?)", (
                api, pid, choice, event.get("event_consent"), event.get("event_consent_label"),
                now, now + 60,
            ))

    def pending(self, api):
        if not self.path.is_file():
            return []
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT pid, choice, received FROM signup WHERE api = ? AND retry_at <= ? ORDER BY retry_at LIMIT 10",
                (api, time.time()),
            ).fetchall()

    def defer(self, api, pid):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE signup SET retry_at = ? WHERE api = ? AND pid = ?", (time.time() + 60, api, pid))

    def close(self, api, pid, *, discard=False):
        with closing(sqlite3.connect(self.path)) as db, db:
            if discard:
                db.execute("DELETE FROM signup WHERE api = ? AND pid = ?", (api, pid))
            else:
                db.execute("DELETE FROM signup WHERE api = ? AND pid = ? AND event_label IS NULL", (api, pid))
                db.execute("UPDATE signup SET retry_at = NULL WHERE api = ? AND pid = ?", (api, pid))


class FaceEnroller:
    """Validates guest input, checks duplicates, enrolls into Face_Regonize, records PDPA."""

    _publication_lock = threading.Lock()

    def __init__(self, api_base, get_token, config=None, backup=None, journal=None):
        self.api_base = str(api_base or "").rstrip("/")
        self.get_token = get_token
        self.config = config if isinstance(config, EnrollConfig) else EnrollConfig(config)
        self.backup = backup if backup is not None else SheetBackup(
            self.config.sheet_backup_url, self.config.sheet_backup_secret
        )
        self.journal = journal if journal is not None else PublicationJournal()

    def _headers(self, extra=None):
        h = {}
        tok = self.get_token() if callable(self.get_token) else ""
        if tok:
            h["Authorization"] = "Bearer %s" % tok
        if extra:
            h.update(extra)
        return h

    def _req_json(self, method, path, body=None, timeout=10.0, *, bearer=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        if bearer is None:
            headers = self._headers(headers)
        req = urllib.request.Request(self.api_base + path, data=data, method=method, headers=headers)
        if bearer:
            req.add_unredirected_header("Authorization", "Bearer %s" % bearer)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8") or "{}"), r.getcode()
        except urllib.error.HTTPError as e:
            try:
                return json.loads(e.read().decode("utf-8") or "{}"), e.code
            except Exception:                                # noqa: BLE001
                return {"detail": "HTTP %s" % e.code}, e.code
        except Exception as e:                               # noqa: BLE001
            return {"detail": str(e)}, 503

    def _existing_names(self, query="", *, all_pages=False, aliases_only=False):
        params = {"page": 1, "page_size": 500}
        got, code = self._req_json("GET", "/api/people?" + urlencode(params))
        if code != 200:
            return None, got.get("detail") or ("HTTP %s" % code)
        items = list((got.get("items") if isinstance(got, dict) else got) or [])
        clean_q = unicodedata.normalize("NFC", str(query or "")).strip()
        total = got.get("total") if isinstance(got, dict) else None
        if all_pages:
            # FaceReg's search omits call_as. Walk the paginated people list.
            if not isinstance(total, int):
                return None, "missing FaceReg people count"
            while len(items) < total:
                params["page"] += 1
                next_page, code = self._req_json("GET", "/api/people?" + urlencode(params))
                extra = next_page.get("items") if isinstance(next_page, dict) else None
                if code != 200 or not isinstance(extra, list) or not extra:
                    return None, "incomplete FaceReg people list"
                items.extend(extra)
        elif clean_q and isinstance(total, int) and total > len(items):
            q_got, q_code = self._req_json("GET", "/api/people?" + urlencode({"q": clean_q, "page": 1, "page_size": 500}))
            if q_code == 200:
                extra = q_got.get("items") if isinstance(q_got, dict) else q_got
                if isinstance(extra, list):
                    items.extend(extra)
        names = set()
        keys = ("first_name", "call_as") if aliases_only else ("first_name", "participant_id", "call_as")
        for row in items:
            if not isinstance(row, dict):
                continue
            for k in keys:
                v = unicodedata.normalize("NFC", str(row.get(k) or "")).strip().lower()
                if v:
                    names.add(v)
        return names, ""

    def suggest_alias(self, base, taken):
        clean = unicodedata.normalize("NFC", str(base or "")).strip() or self.config.alias_prefix
        if clean.lower() not in taken:
            return clean
        for n in range(2, 999):
            suffix = "-%d" % n
            cand = clean[:MAX_ALIAS_LENGTH - len(suffix)].rstrip() + suffix
            if cand.lower() not in taken:
                return cand
        suffix = "-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
        return clean[:MAX_ALIAS_LENGTH - len(suffix)].rstrip() + suffix

    def check_alias(self, alias):
        clean = unicodedata.normalize("NFC", str(alias or "")).strip()
        if not clean:
            return {"ok": True, "available": True, "alias": "", "suggested": self._random_alias(set())}, 200
        if not ALIAS_RE.match(clean):
            return {"ok": False, "available": False, "error": "alias has unsupported characters"}, 400
        taken, err = self._existing_names(clean, all_pages=True)
        if taken is None:
            return {"ok": False, "available": False, "error": "face server unavailable: %s" % err}, 503
        avail = clean.lower() not in taken
        return {
            "ok": True,
            "available": avail,
            "alias": clean,
            "suggested": clean if avail else self.suggest_alias(clean, taken),
        }, 200

    def _random_alias(self, taken, style=None, lang="th"):
        use_style = style if style in ("en", "lang") else self.config.form.get("randomStyle", "en")
        bucket = lang if (use_style == "lang" and lang in COOL_ALIAS_WORDS) else "en"
        firsts, seconds = COOL_ALIAS_WORDS[bucket]
        for _ in range(40):
            cand = "%s%s" % (random.choice(firsts), random.choice(seconds))
            if cand.lower() not in taken:
                return cand
        for _ in range(40):
            cand = "%s%s%d" % (random.choice(firsts), random.choice(seconds), random.randint(10, 99))
            if cand.lower() not in taken:
                return cand
        return "%s%d" % (random.choice(firsts), int(time.time()) % 10000)

    def random_alias(self, style="", lang="th"):
        use_style = style if style in ("en", "lang") else self.config.form.get("randomStyle", "en")
        use_lang = lang if lang in COOL_ALIAS_WORDS else "th"
        taken, _ = self._existing_names("", all_pages=True)
        cand = self._random_alias(taken or set(), style=use_style, lang=use_lang)
        return {"ok": True, "alias": cand, "style": use_style, "lang": use_lang}, 200

    def taken_aliases(self):
        taken, err = self._existing_names("", all_pages=True, aliases_only=True)
        if taken is None:
            return None, err
        return sorted(taken), ""

    def _decode_photo(self, photo_b64):
        raw = str(photo_b64 or "").strip()
        if not raw:
            return None, "photo is required"
        if "," in raw and raw.startswith("data:"):
            raw = raw.split(",", 1)[1]
        try:
            data = base64.b64decode(raw, validate=True)
        except Exception:                                    # noqa: BLE001
            return None, "photo is not valid base64"
        if len(data) < 256:
            return None, "photo is too small"
        if len(data) > self.config.max_photo_bytes:
            return None, "photo exceeds max size (%d bytes)" % self.config.max_photo_bytes
        return data, ""

    def _find_by_participant_id(self, pid):
        got, code = self._req_json("GET", "/api/people?" + urlencode({"q": pid, "page": 1, "page_size": 100}))
        items = got.get("items") if isinstance(got, dict) else None
        if code != 200 or not isinstance(items, list):
            return None, False
        person = next((item for item in items if isinstance(item, dict)
                       and item.get("participant_id") == pid), None)
        return person, True

    def enroll_queued(self, receipt, payload):
        """Resume a cloud receipt across lost FaceReg replies and watcher restarts."""
        if not isinstance(receipt, str) or not RECEIPT_RE.fullmatch(receipt):
            return "photo", ""
        if not self.config.enabled:
            return "retry", ""
        if not isinstance(payload, dict) or payload.get("consent") is not True:
            return "consent", ""
        pid = "QR-G-" + receipt[1:]
        person, ok = self._find_by_participant_id(pid)
        if not ok:
            return "retry", ""
        if person is not None:
            return self._finish_queued(person, pid=pid, payload=payload)
        if payload.get("photo_missing") is True:
            return "retryUpload", ""
        result, code = self._enroll(payload, participant_id=pid)
        if result.get("ok"):
            return self._finish_queued({"id": result["person_id"], "first_name": result["alias"]},
                                       newly_created=True, pid=pid, payload=payload)
        if result.get("alias_invalid"):
            return "alias", ""
        if code == 409:
            person, ok = self._find_by_participant_id(pid)
            if ok and person is not None:
                return self._finish_queued(person, pid=pid, payload=payload)
            return "retry", ""
        if code in (400, 413, 415, 422):
            return "photo", ""
        return "retry", ""

    def _finish_queued(self, person, *, pid, payload, newly_created=False):
        person_id = person.get("id")
        alias = unicodedata.normalize("NFC", str(person.get("first_name") or "")).strip()
        if not person_id or not ALIAS_RE.fullmatch(alias):
            return "retry", ""
        status_url = "/api/pdpa/status/" + quote(str(person_id), safe="")
        publish_consent = _publication_choice(payload)
        repairing_consent = False
        if not newly_created:
            status, code = self._req_json("GET", status_url)
            if code != 200 or not isinstance(status, dict):
                return "retry", ""
            latest = status.get("status")
            if latest in ("consented", "declined"):
                # Older enrollments wrote kiosk consent even when publication was declined.
                # Once a refusal has been recorded, keep any subsequent decision.
                repairing_consent = (
                    publish_consent == "declined" and latest == "consented"
                    and status.get("source") == "kiosk"
                    and not any(record.get("choice") == "declined" for record in status.get("history", []))
                )
                if not repairing_consent:
                    return "synced", alias
            elif latest != "pending":
                return "retry", ""
        if not self._confirm_publication(person_id, publish_consent):
            return "retry", ""
        if repairing_consent or payload.get("photo_missing") is True:
            return "synced", alias
        real_name = unicodedata.normalize("NFC", str(payload.get("real_name") or "")).strip()
        self.backup.send_async({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "participant_id": person.get("participant_id") or pid,
            "person_id": str(person_id),
            "alias": alias,
            "real_name": real_name,
            "consent": "consented" if payload.get("consent", True) else "declined",
            "publish_consent": publish_consent,
            "photo_b64": str(payload.get("photo_b64") or ""),
            **{key: payload[key] for key in ("event_consent", "event_consent_label") if key in payload},
        })
        return "synced", alias

    def _record_consent(self, person_id, choice):
        return self._req_json("POST", "/api/pdpa/record",
                              {"person_ids": [person_id], "choice": choice, "source": "kiosk"})

    def _confirm_publication(self, person_id, choice):
        recorded, code = self._record_consent(person_id, choice)
        if code == 200 and isinstance(recorded, dict) and recorded.get("recorded") == 1:
            return True
        # The POST may have committed before the response was lost.
        status, code = self._req_json("GET", "/api/pdpa/status/" + quote(str(person_id), safe=""))
        return code == 200 and isinstance(status, dict) and status.get("status") == choice

    def retry_local_publications(self):
        """Complete locally journaled publication choices even when Google is disabled."""
        if not self._publication_lock.acquire(blocking=False):
            return
        try:
            for pid, choice, received in self.journal.pending(self.api_base):
                self.journal.defer(self.api_base, pid)
                person, ok = self._find_by_participant_id(pid)
                if ok and person is None and time.time() - received > PUBLICATION_ABSENT_AFTER:
                    # The upload never created anyone and the photo is not kept, so no retry can.
                    print("faces: dropped Wi-Fi signup %s, FaceReg never created it" % pid)
                    self.journal.close(self.api_base, pid, discard=True)
                    continue
                person_id = person.get("id") if ok and person else None
                if not person_id:
                    continue
                status, code = self._req_json("GET", "/api/pdpa/status/" + quote(str(person_id), safe=""))
                if code != 200 or not isinstance(status, dict):
                    continue
                latest = status.get("status")
                recorded = latest == choice or any(
                    item.get("choice") == choice for item in status.get("history", [])
                )
                # Only an unanswered person, or a refusal that a consent would hide, is written.
                # A later decision by the guest or staff stands.
                write = status.get("source") != "admin" and (
                    latest == "pending" or (choice == "declined" and latest == "consented"))
                if latest not in ("pending", "consented", "declined") and status.get("source") != "admin":
                    continue
                if recorded or not write or self._confirm_publication(person_id, choice):
                    self.journal.close(self.api_base, pid)
        finally:
            self._publication_lock.release()

    def _unconfirmed_signup(self, pid):
        """Answer a Wi-Fi create that FaceReg failed with an error."""
        person, ok = self._find_by_participant_id(pid)
        if ok and person is None:
            # The journal row stays, so a late create still gets its publication choice.
            return NOT_SAVED, 503
        return {"ok": False, "publication_pending": True}, 202

    def enroll(self, payload):
        return self._enroll(payload)

    def _enroll(self, payload, *, participant_id=""):
        if not self.config.enabled:
            return {"ok": False, "error": "QR enrollment is disabled"}, 403
        if not isinstance(payload, dict):
            return {"ok": False, "error": "invalid request body"}, 400
        form = self.config.form
        consent = payload.get("consent") is True
        if self.config.require_consent and not consent:
            return {"ok": False, "error": "PDPA consent is required before enrollment"}, 400

        event = {}
        if not participant_id:
            event, allowed = _event_consent(payload, form)
            if not allowed:
                return {"ok": False, "event_consent_required": True, "error": "Check the event consent field"}, 400

        publish_consent = _publication_choice(payload)

        real_name = unicodedata.normalize("NFC", str(payload.get("real_name") or "")).strip()
        if not participant_id and not form.get("realNameShow", True):
            real_name = ""
        if not participant_id and form.get("realNameShow", True) and form.get("realNameRequired", False) and not real_name:
            return {"ok": False, "error": "real name is required"}, 400
        if real_name and not REAL_NAME_RE.fullmatch(real_name):
            return {"ok": False, "error": "real name has unsupported characters"}, 400

        photo_bytes, photo_err = self._decode_photo(payload.get("photo_b64"))
        if photo_err:
            return {"ok": False, "error": photo_err}, 400

        alias = unicodedata.normalize("NFC", str(payload.get("alias") or "")).strip()
        taken, err = self._existing_names(alias, all_pages=True)
        if taken is None:
            return {"ok": False, "error": "face server unavailable: %s" % err}, 503

        if alias:
            if not ALIAS_RE.fullmatch(alias):
                error = {"ok": False, "error": "alias has unsupported characters"}
                if participant_id:
                    error["alias_invalid"] = True
                return error, 400
            if alias.lower() in taken:
                suggested = self.suggest_alias(alias, taken)
                if not participant_id:
                    return {
                        "ok": False,
                        "duplicate": True,
                        "suggested": suggested,
                        "error": "alias is already taken",
                    }, 409
                alias = suggested
        else:
            alias = self._random_alias(taken)

        # FaceReg's next-ID endpoint is a preview, so reserve our own unique ID.
        pid = participant_id or "QR-L-" + uuid.uuid4().hex

        tag_parts = ["qr"]
        if publish_consent == "consented":
            tag_parts.append("pub_ok")
        elif publish_consent == "declined":
            tag_parts.append("pub_no")
        tags = ",".join(tag_parts)
        body, ctype = friend_api.multipart(
            {"participant_id": pid, "first_name": alias, "last_name": real_name, "tags": tags},
            "photo",
            photo_bytes,
        )
        req = urllib.request.Request(
            self.api_base + "/api/people",
            data=body,
            method="POST",
            headers=self._headers({"Content-Type": ctype}),
        )
        if not participant_id:
            try:
                self.journal.reserve(self.api_base, pid, publish_consent, event)
            except (OSError, sqlite3.Error):
                return {"ok": False, "error": "Registration storage is unavailable"}, 503
        try:
            with urllib.request.urlopen(req, timeout=20.0) as r:
                person = json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                err_body = json.loads(e.read().decode("utf-8") or "{}")
                msg = err_body.get("detail") or ("HTTP %s" % e.code)
            except Exception:                                # noqa: BLE001
                msg = "HTTP %s" % e.code
            if not participant_id:
                if e.code in (500, 503):
                    return self._unconfirmed_signup(pid)
                if e.code not in (400, 401, 403, 404, 409, 413, 415, 422):
                    return {"ok": False, "publication_pending": True}, 202
                try:
                    self.journal.close(self.api_base, pid, discard=True)
                except (OSError, sqlite3.Error):
                    pass  # The journal can only retry against this exact participant ID.
            return {"ok": False, "error": str(msg)}, e.code
        except Exception as e:                               # noqa: BLE001
            if not participant_id:
                # A timeout or lost reply can still be followed by a save. A refused
                # connection sent nothing, so it is safe to send again.
                if isinstance(getattr(e, "reason", None), ConnectionRefusedError):
                    return NOT_SAVED, 503
                return {"ok": False, "publication_pending": True}, 202
            return {"ok": False, "error": "could not reach face server: %s" % e}, 503

        person_id = str(person.get("id") or "")
        if participant_id:
            return {"ok": bool(person_id), "person_id": person_id, "alias": alias}, 200
        with self._publication_lock:
            consent_ok = bool(person_id) and self._confirm_publication(person_id, publish_consent)
            if consent_ok:
                try:
                    self.journal.close(self.api_base, pid)
                except (OSError, sqlite3.Error):
                    pass  # The confirmed choice survives and the watcher can close the row.
        if not person_id:
            return {"ok": False, "publication_pending": True}, 202

        backed_up = self.backup.send_async({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "participant_id": person.get("participant_id") or pid,
            "person_id": person_id,
            "alias": alias,
            "real_name": real_name,
            "consent": "consented" if consent else "declined",
            "publish_consent": publish_consent or "declined",
            "photo_b64": str(payload.get("photo_b64") or ""),
            **event,
        })

        return {
            "ok": consent_ok,
            "publication_pending": not consent_ok,
            "person_id": person_id,
            "participant_id": person.get("participant_id") or pid,
            "alias": alias,
            "real_name": real_name,
            "publish_consent": publish_consent or "declined",
            "consent_recorded": consent_ok,
            "backup_queued": backed_up,
        }, 200 if consent_ok else 202
