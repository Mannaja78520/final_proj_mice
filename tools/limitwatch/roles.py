"""Task roles (config/ai_roles.json): the tier and the short extra prompt of a task that has a Role: line."""
import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "config" / "ai_roles.json"


class Roles:
    def __init__(self, path=CONFIG):
        try:
            self.roles = json.loads(Path(path).read_text(encoding="utf-8")).get("roles", {})
        except (OSError, ValueError):       # a broken role file must not stop hand-overs
            self.roles = {}

    def of(self, task):
        return self.roles.get((task.f.get("Role") or "").strip().lower(), {})

    def tier(self, task):
        return self.of(task).get("tier", "")

    def full_effort(self, task):
        return bool(self.of(task).get("full_effort"))

    def add_to(self, prompt, task):
        extra = self.of(task).get("prompt")
        return "%s %s" % (prompt, extra) if extra else prompt
