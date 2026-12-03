"""Adapt the verified APOE checkout for a separate Mice installation."""
import json
from pathlib import Path


class ApoeAdapter:
    """Apply only known, idempotent edits; keep existing account data intact."""

    CHANGES = {
        "backend/src/photobooth/core/instance_guard.py": [(b'PortPair(kiosk=8121, delivery=8123, ui=None)', b'PortPair(kiosk=8131, delivery=8133, ui=None)')],
        "scripts/start-studio.ps1": [(b"http://127.0.0.1:8121", b"http://127.0.0.1:8131"), (b"foreach ($port in 8121, 8123)", b"foreach ($port in 8131, 8133)")],
        "START-WEB-APP.cmd": [(b"http://127.0.0.1:8121/", b"http://127.0.0.1:8131/")],
    }

    def __init__(self, root):
        self.root = Path(root)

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
        env = self.root / ".local/Main/config/photobooth.env"
        if env.exists():
            data = env.read_text(encoding="utf-8-sig")
            if "PHOTOBOOTH_KIOSK_PORT=8131" not in data or "PHOTOBOOTH_DELIVERY_PORT=8133" not in data:
                raise ValueError("Existing APOE settings use different ports; left unchanged")
        manifest = self.root / "mice-app.json"
        identity = {"id": "photobooth-apoe", "name": "Photobooth APOE", "kind": "partner"}
        if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8")) != identity:
            raise ValueError("Existing APOE manifest belongs to another app")
        for path, content in updates:
            path.write_bytes(content)
        manifest.write_text(json.dumps(identity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        password = self.root / ".local/Main/config/admin-password.txt"
        password.parent.mkdir(parents=True, exist_ok=True)
        try:
            with password.open("x", encoding="utf-8") as f:
                f.write("admin123\n")
        except FileExistsError:
            pass


def configure_apoe(root):
    ApoeAdapter(root).apply()
