"""Adapt the verified APOE checkout for a separate MICE installation."""
import json
from pathlib import Path


class ApoeAdapter:
    """Apply only known, idempotent edits; keep existing account data intact."""

    CHANGES = {
        "backend/src/photobooth/core/instance_guard.py": [
            (b"PortPair(kiosk=8121, delivery=8123, ui=None)", b"PortPair(kiosk=8131, delivery=8133, ui=None)")
        ],
        "scripts/start-studio.ps1": [
            (b"http://127.0.0.1:8121", b"http://127.0.0.1:8131"),
            (b"foreach ($port in 8121, 8123)", b"foreach ($port in 8131, 8133)"),
        ],
        "START-WEB-APP.cmd": [
            (b"http://127.0.0.1:8121/", b"http://127.0.0.1:8131/")
        ],
    }

    def __init__(self, root):
        self.root = Path(root)

    def _plan_env(self):
        env = self.root / ".local/Main/config/photobooth.env"
        if not env.exists():
            return None
        raw = env.read_bytes()
        text = raw.decode("utf-8-sig")
        has_new = "PHOTOBOOTH_KIOSK_PORT=8131" in text and "PHOTOBOOTH_DELIVERY_PORT=8133" in text
        if has_new:
            return None
        # Migrate stock default 8121/8123 from an earlier unpatched install to 8131/8133.
        has_old = "PHOTOBOOTH_KIOSK_PORT=8121" in text and "PHOTOBOOTH_DELIVERY_PORT=8123" in text
        if not has_old:
            raise ValueError("Existing APOE settings use different ports; left unchanged")
        migrated = raw.replace(b"PHOTOBOOTH_KIOSK_PORT=8121", b"PHOTOBOOTH_KIOSK_PORT=8131")
        migrated = migrated.replace(b"PHOTOBOOTH_DELIVERY_PORT=8123", b"PHOTOBOOTH_DELIVERY_PORT=8133")
        return (env, migrated)

    def apply(self):
        updates = []
        for name, changes in self.CHANGES.items():
            path = self.root / name
            content = path.read_bytes()
            for old, new in changes:
                if content.count(old) == 1 and new not in content:
                    content = content.replace(old, new, 1)
                elif content.count(new) != 1 or old in content:
                    raise ValueError("Unexpected APOE source: " + name)
            updates.append((path, content))
        env_update = self._plan_env()
        if env_update is not None:
            updates.append(env_update)
        manifest = self.root / "mice-app.json"
        identity = {"id": "photobooth-apoe", "name": "Photobooth APOE", "kind": "partner"}
        if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8")) != identity:
            raise ValueError("Existing APOE manifest belongs to another app")
        for path, content in updates:
            path.write_bytes(content)
        manifest.write_bytes((json.dumps(identity, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        password = self.root / ".local/Main/config/admin-password.txt"
        password.parent.mkdir(parents=True, exist_ok=True)
        try:
            with password.open("x", encoding="utf-8", newline="\n") as f:
                f.write("admin123\n")
        except FileExistsError:
            pass


def configure_apoe(root):
    ApoeAdapter(root).apply()
