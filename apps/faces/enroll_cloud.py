"""Pull private Google enrollment work from the loopback Faces watcher."""

import hashlib
import hmac
import http.client
import json
import os
import re
import threading
import time
import urllib.request
import uuid
from pathlib import Path

from apps.faces.enroll import RECEIPT_RE


_URL = re.compile(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec")
_CLAIM = re.compile(r"l[a-f0-9]{32}")
_RESPONSE_LIMIT = 2 * 1024 * 1024
_ALIAS_BATCH_BYTES = 256 * 1024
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

    def sync_taken_aliases(self, url, secret, enroller, force=False):
        now = time.monotonic()
        if not force and now < self._alias_sync_at:
            return False
        names, err = enroller.taken_aliases()
        if names is None or err:
            return False
        self._alias_sync_at = now + 30
        # Google only needs to compare nicknames, so it gets keyed hashes and no names.
        digest = tuple(hmac.new(secret.encode("utf-8"), name.encode("utf-8"), hashlib.sha256).hexdigest()
                       for name in names)
        if digest == self._alias_digest:
            self._alias_sync_at = now + 300
            return False
        snapshot = uuid.uuid4().hex
        total = len(digest)
        offset = 0
        batch = []
        # The largest envelope uses an offset with as many digits as total.
        overhead = len(self._body(secret, "syncAliases", snapshot=snapshot, total=total, offset=total, aliases=[]))
        batch_size = overhead
        for name in digest:
            name_size = len(json.dumps(name, ensure_ascii=False).encode("utf-8"))
            if overhead + name_size > _ALIAS_BATCH_BYTES:
                return False
            if batch_size + name_size + (2 if batch else 0) > _ALIAS_BATCH_BYTES:
                result = self._post(url, secret, "syncAliases", snapshot=snapshot, total=total,
                                    offset=offset, aliases=batch)
                if result.get("status") != "staged":
                    return False
                offset += len(batch)
                batch = []
                batch_size = overhead
            batch_size += name_size + (2 if batch else 0)
            batch.append(name)
        result = self._post(url, secret, "syncAliases", snapshot=snapshot, total=total,
                            offset=offset, aliases=batch)
        if result.get("status") != "synced" or result.get("count") != total:
            return False
        self._alias_digest = digest
        self._alias_sync_at = now + 300
        return True

    @staticmethod
    def _body(secret, action, **fields):
        return json.dumps({"action": action, "secret": secret, **fields}, ensure_ascii=False).encode("utf-8")

    @staticmethod
    def _post(url, secret, action, **fields):
        body = CloudEnrollment._body(secret, action, **fields)
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read(_RESPONSE_LIMIT + 1)
        if len(raw) > _RESPONSE_LIMIT:
            raise ValueError("queue response exceeds limit")
        answer = json.loads(raw)
        if not isinstance(answer, dict):
            raise ValueError("invalid queue response")
        return answer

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
        publication_waiting = False
        while not self.stop.is_set():
            try:
                self.enroller().retry_local_publications()
                publication_waiting = False
            except Exception as error:                       # noqa: BLE001
                if not publication_waiting:
                    print("[faces] Wi-Fi publication retry waiting (%s)" % type(error).__name__)
                publication_waiting = True
            try:
                next_status = self.step()
            except Exception:                               # noqa: BLE001
                next_status = "retry"
            if next_status != status and next_status in ("retry", "busy", "denied"):
                print("[faces] Google signup sync waiting (%s)" % next_status)
            status = next_status
            self.stop.wait(self._wait_seconds(status))
