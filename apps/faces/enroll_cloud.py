"""Pull private Google enrollment work from the loopback Faces watcher."""

import json
import os
import re
import threading
import urllib.request
from pathlib import Path

from apps.faces.enroll import RECEIPT_RE


_URL = re.compile(r"https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec")
_CLAIM = re.compile(r"l[a-f0-9]{32}")
_RESPONSE_LIMIT = 2 * 1024 * 1024
POLL_SECS = 15


def cloud_settings():
    """The operator's URL and sync secret never enter the public app settings."""
    cfg = os.environ.get("MICE_FACES_CONFIG")
    path = (Path(cfg).parent / "faces_enroll_cloud.local.json" if cfg else
            Path(__file__).resolve().parents[2] / ".local" / "faces_enroll_cloud.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        url, secret = data["url"], data["secret"]
        if _URL.fullmatch(url) and isinstance(secret, str) and 32 <= len(secret) <= 128:
            return url, secret
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return "", ""


class CloudEnrollment:
    """Only the watcher has sync credentials. Google keeps the durable queue."""

    def __init__(self, enroller, settings=cloud_settings):
        self.enroller = enroller
        self.settings = settings
        self.stop = threading.Event()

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

    def step(self):
        url, secret = self.settings()
        if not url:
            return "disabled"
        enroller = self.enroller()
        if not enroller.config.enabled:
            return "disabled"
        got = self._post(url, secret, "claim")
        if got.get("status") != "claimed":
            return got.get("status") or "retry"
        receipt, claim = got.get("receipt"), got.get("claim")
        if not (isinstance(receipt, str) and RECEIPT_RE.fullmatch(receipt)
                and isinstance(claim, str) and _CLAIM.fullmatch(claim)):
            return "retry"
        state, alias = enroller.enroll_queued(receipt, got.get("request"))
        if state == "retry":
            return state
        result = self._post(url, secret, "finish", receipt=receipt, claim=claim,
                            state=state, alias=alias)
        return "delivered" if result.get("status") == "acknowledged" else "retry"

    def run(self):
        status = None
        while not self.stop.is_set():
            try:
                next_status = self.step()
            except (OSError, ValueError):
                next_status = "retry"
            if next_status != status and next_status in ("retry", "busy", "denied"):
                print("[faces] Google signup sync waiting (%s)" % next_status)
            status = next_status
            self.stop.wait(1 if status == "delivered" else POLL_SECS)
