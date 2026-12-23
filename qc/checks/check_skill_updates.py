"""tools/skill_updates.py reports behind, up to date, not checked, unknown folder and cache expiry."""
import datetime
import json
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import skill_updates  # noqa: E402

AREA = "tools"
TITLE = "skill_updates checks upstream skill folders with fake gh and offline cache"
SLOW = False


def _make_root(tmp, sources):
    root = Path(tmp)
    cfg = root / "config" / "skills_packs.json"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps({"sources": sources}), encoding="utf-8")
    for info in sources.values():
        for name in (info.get("skills") or {}):
            sd = root / ".agents" / "skills" / name
            sd.mkdir(parents=True, exist_ok=True)
            (sd / "SKILL.md").write_text("# " + name + "\n", encoding="utf-8")
    local_dir = root / ".agents" / "skills" / "mice-local"
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / "SKILL.md").write_text("# local\n", encoding="utf-8")
    return root


def _commit_json(sha, date="2026-12-20T00:00:00Z"):
    return json.dumps([{"sha": sha, "commit": {"committer": {"date": date}}}])


def run(t):
    now = datetime.datetime(2026, 12, 23, 12, 0, 0, tzinfo=datetime.timezone.utc)
    sources = {
        "org/repo": {
            "commit": "1111111111111111111111111111111111111111",
            "skills": {
                "behind-skill": "skills/behind",
                "equal-skill": "skills/equal",
                "missing-folder": "skills/missing",
                "down-skill": "skills/down",
            },
        }
    }

    with tempfile.TemporaryDirectory() as tmp:
        root = _make_root(tmp, sources)
        calls = []

        def fake_gh(args):
            calls.append(list(args))
            arg = args[1] if len(args) > 1 else ""
            if "/compare/" in arg:
                if arg.endswith("...2222222222222222222222222222222222222222"):
                    return 0, json.dumps({"status": "ahead"}), ""
                return 0, json.dumps({"status": "behind"}), ""
            if "skills%2Fbehind" in arg:
                return 0, _commit_json("2222222222222222222222222222222222222222"), ""
            if "skills%2Fequal" in arg:
                return 0, _commit_json("1111111111111111111111111111111111111111"), ""
            if "skills%2Fmissing" in arg:
                return 0, "[]", ""
            return 1, "", "network unreachable"

        report = skill_updates.check(root=root, now=now, runner=fake_gh)
        by_name = {r["skill"]: r for r in report["skills"]}
        t.ok(by_name["behind-skill"]["status"] == "behind", "behind folder detected", str(by_name["behind-skill"]))
        t.ok(by_name["equal-skill"]["status"] == "up to date", "equal folder detected", str(by_name["equal-skill"]))
        t.ok(by_name["missing-folder"]["status"] == "unknown folder", "empty commit list is unknown folder", str(by_name["missing-folder"]))
        t.ok(by_name["down-skill"]["status"] == "not checked", "network error is not checked", str(by_name["down-skill"]))
        t.ok(by_name["mice-local"]["status"] == "local", "local skill has no source", str(by_name["mice-local"]))
        t.ok(len(calls) == 5, "first run queries 4 folders plus 1 compare", str(len(calls)))

        table = skill_updates.format_table(report)
        t.ok("not checked" in table and "behind" in table and "unknown folder" in table,
             "table prints all statuses", table)

        line = skill_updates.board_line(root)
        t.ok("SKILLS 1 behind" in line and "behind-skill" in line and "\n" not in line,
             "board_line returns one line when behind", line)

        # Fresh cache: must not call gh again.
        calls.clear()
        later = now + datetime.timedelta(hours=1)
        cached = skill_updates.check(root=root, now=later, runner=fake_gh)
        t.ok(cached["from_cache"] and len(calls) == 0, "fresh cache skips gh", str(len(calls)))

        # Stale cache (> 24h): must refresh from gh.
        stale_now = now + datetime.timedelta(hours=25)
        skill_updates.save_cache(root, {
            "checked_at": (now - datetime.timedelta(hours=25)).isoformat().replace("+00:00", "Z"),
            "items": {
                "org/repo:skills/behind": {"status": "ok", "latest": "1111111111111111111111111111111111111111", "date": "2026-12-20T00:00:00Z", "error": ""}
            },
        })
        t.ok(skill_updates.board_line(root) == "", "board_line empty when nothing behind", skill_updates.board_line(root))
        refreshed = skill_updates.check(root=root, now=stale_now, runner=fake_gh)
        t.ok((not refreshed["from_cache"]) and len(calls) == 5, "stale cache triggers gh refresh", str(len(calls)))

        # Older folder commit already contained in ours (compare status == behind) is up to date.
        older_root = _make_root(Path(tmp) / "older", {
            "org/repo": {
                "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "skills": {"older-skill": "skills/older"},
            }
        })
        def older_gh(args):
            arg = args[1] if len(args) > 1 else ""
            if "/compare/" in arg:
                return 0, json.dumps({"status": "behind"}), ""
            return 0, _commit_json("9999999999999999999999999999999999999999"), ""
        older_report = skill_updates.check(root=older_root, now=now, runner=older_gh)
        older_row = {r["skill"]: r for r in older_report["skills"]}["older-skill"]
        t.ok(older_row["status"] == "up to date",
             "folder commit older than copied commit is up to date", str(older_row))
        t.ok(skill_updates.board_line(older_root) == "",
             "board_line empty when folder commit is older than ours", skill_updates.board_line(older_root))
