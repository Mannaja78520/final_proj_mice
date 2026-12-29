"""Pull private Google enrollment work from the loopback Faces watcher."""

import http.client
import json
import os
import re
import threading
import time
import urllib.request
from pathlib import Path

from apps.faces.enroll import RECEIPT_RE


_URL = re.compile(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec")
_CLAIM = re.compile(r"l[a-f0-9]{32}")
_DUPLICATE_ID = re.compile(r"[a-f0-9]{32}")
_UTC_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{6})?\+00:00")
_DUPLICATE_OUTBOX = "/api/duplicates/sheet-alerts"
_RESPONSE_LIMIT = 2 * 1024 * 1024
ACTIVE_POLL_SECS = 5
POLL_SECS = 10
ACTIVE_WINDOW_SECS = 120


def _settings_path(root=None):
    cfg = os.environ.get("MICE_FACES_CONFIG")
    if cfg:
        return Path(cfg).parent / "faces_enroll_cloud.local.json"
    base = Path(root) if root else Path(__file__).resolve().parents[2]
    return base / ".local" / "faces_enroll_cloud.json"


def cloud_settings(root=None):
    """The operator's URL and sync secret never enter the public app settings."""
    try:
        data = json.loads(_settings_path(root).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("on") is False:
            return "", ""
        url = str(data.get("url") or "").strip()
        secret = data.get("secret")
        if _URL.fullmatch(url) and isinstance(secret, str) and 32 <= len(secret) <= 128:
            return url, secret
    except (OSError, ValueError, TypeError):
        pass
    return "", ""


def public_enroll_url(root=None):
    """Primary Google web app link when configured, without exposing the secret."""
    return cloud_settings(root)[0]


class CloudEnrollment:
    """Only the watcher has sync credentials. Google keeps the durable queue."""

    def __init__(self, enroller, settings=cloud_settings):
        self.enroller = enroller
        self.settings = settings
        self.stop = threading.Event()
        self._active_until = 0.0
        self._alias_sync_at = 0.0
        self._alias_digest = None

    def start(self):
        threading.Thread(target=self.run, name="face-enroll-cloud", daemon=True).start()
        threading.Thread(target=self._run_duplicate_alerts, name="face-duplicate-alerts", daemon=True).start()

    def sync_taken_aliases(self, url, secret, enroller, force=False):
        now = time.monotonic()
        if not force and now < self._alias_sync_at:
            return False
        names, err = enroller.taken_aliases()
        if names is None or err:
            return False
        self._alias_sync_at = now + 300
        digest = tuple(names[:5000])
        if digest == self._alias_digest:
            return False
        result = self._post(url, secret, "syncAliases", aliases=list(digest))
        if result.get("status") == "synced":
            self._alias_digest = digest
            return True
        return False

    @staticmethod
    def _post(url, secret, action, **fields):
        body = json.dumps({"action": action, "secret": secret, **fields}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read(_RESPONSE_LIMIT + 1)
        if len(raw) > _RESPONSE_LIMIT:
            raise ValueError("queue response exceeds limit")
        answer = json.loads(raw)
        if not isinstance(answer, dict):
            raise ValueError("invalid queue response")
        return answer

    def sync_duplicate_alerts(self, url, secret, enroller):
        """Forward only opaque event IDs and UTC dates to the private Sheet."""
        rows, code = enroller._req_json("GET", _DUPLICATE_OUTBOX, timeout=3.0)
        if code != 200 or not isinstance(rows, list):
            return
        alerts = {}
        for row in rows[:20]:
            if not isinstance(row, dict):
                continue
            alert_id, created_at = row.get("id"), row.get("created_at")
            if (isinstance(alert_id, str) and _DUPLICATE_ID.fullmatch(alert_id)
                    and isinstance(created_at, str) and _UTC_TIMESTAMP.fullmatch(created_at)):
                alerts[alert_id] = {"id": alert_id, "created_at": created_at}
        if not alerts:
            return
        result = self._post(url, secret, "duplicateAlerts", alerts=list(alerts.values()))
        delivered = result.get("ids")
        if result.get("status") == "saved" and isinstance(delivered, list):
            confirmed = [item for item in alerts if item in delivered]
            if confirmed:
                enroller._req_json("POST", _DUPLICATE_OUTBOX + "/delivered", {"ids": confirmed}, timeout=3.0)

    def _run_duplicate_alerts(self):
        while not self.stop.is_set():
            try:
                url, secret = self.settings()
                if url:
                    enroller = self.enroller()
                    if enroller.config.enabled:
                        self.sync_duplicate_alerts(url, secret, enroller)
            except (OSError, ValueError, http.client.HTTPException):
                pass  # Unacknowledged alerts remain in the FaceReg outbox.
            self.stop.wait(POLL_SECS)

    def step(self):
        url, secret = self.settings()
        if not url:
            return "disabled"
        enroller = self.enroller()
        if not enroller.config.enabled:
            return "disabled"
        try:
            self.sync_taken_aliases(url, secret, enroller)
        except (OSError, ValueError, http.client.HTTPException):
            pass
        got = self._post(url, secret, "claim")
        if got.get("status") != "claimed":
            return got.get("status") or "retry"
        self._active_until = time.monotonic() + ACTIVE_WINDOW_SECS
        receipt, claim = got.get("receipt"), got.get("claim")
        if not (isinstance(receipt, str) and RECEIPT_RE.fullmatch(receipt)
                and isinstance(claim, str) and _CLAIM.fullmatch(claim)):
            return "retry"
        state, alias = enroller.enroll_queued(receipt, got.get("request"))
        if state == "retry":
            return state
        for attempt in range(2):
            try:
                result = self._post(url, secret, "finish", receipt=receipt, claim=claim,
                                    state=state, alias=alias)
                if result.get("status") == "acknowledged":
                    try:
                        self.sync_taken_aliases(url, secret, enroller, force=True)
                    except (OSError, ValueError, http.client.HTTPException):
                        pass
                    return "delivered"
                return "retry"
            except (OSError, ValueError, http.client.HTTPException):
                if attempt == 0 and not self.stop.wait(1):
                    continue
                raise
        return "retry"

    def _wait_seconds(self, status):
        if status == "delivered":
            return 1
        if time.monotonic() < self._active_until:
            return ACTIVE_POLL_SECS
        return POLL_SECS

    def run(self):
        status = None
        while not self.stop.is_set():
            try:
                next_status = self.step()
            except Exception:                               # noqa: BLE001
                next_status = "retry"
            if next_status != status and next_status in ("retry", "busy", "denied"):
                print("[faces] Google signup sync waiting (%s)" % next_status)
            status = next_status
            self.stop.wait(self._wait_seconds(status))
