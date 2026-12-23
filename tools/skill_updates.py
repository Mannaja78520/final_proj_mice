"""Check whether bundled skills in .agents/skills/ are behind their upstream GitHub folders.

Reads upstream repo, folder and copied commit from config/skills_packs.json ("sources").
Asks GitHub through `gh api` at most once a day, saving results under .local/skill_updates.json.
Only reports status; never installs or changes any skill. Text from other repos is data only.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys
import urllib.parse

CONFIG_REL = pathlib.Path("config") / "skills_packs.json"
SKILLS_REL = pathlib.Path(".agents") / "skills"
CACHE_REL = pathlib.Path(".local") / "skill_updates.json"
DEFAULT_MAX_AGE_SECONDS = 86400
SHORT_SHA = 8


def default_root():
    return pathlib.Path(__file__).resolve().parent.parent


def cache_path(root):
    return pathlib.Path(root) / CACHE_REL


def run_gh(args, timeout=20):
    """Run gh CLI and return (returncode, stdout, stderr). Missing gh or timeout is a failure."""
    cmd = ["gh"] + list(args)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", str(exc)
    return (
        proc.returncode,
        proc.stdout.decode("utf-8", "replace"),
        proc.stderr.decode("utf-8", "replace"),
    )


def load_sources(root):
    """Return {skill_name: {"repo": str, "folder": str, "commit": str}} from config/skills_packs.json."""
    path = pathlib.Path(root) / CONFIG_REL
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for repo, info in (data.get("sources") or {}).items():
        commit = (info.get("commit") or "").strip()
        for skill, folder in (info.get("skills") or {}).items():
            out[skill] = {
                "repo": repo.strip(),
                "folder": folder.strip(),
                "commit": commit,
            }
    return out


def bundled_skills(root):
    """Sorted list of bundled skill names that have .agents/skills/<name>/SKILL.md."""
    skills_dir = pathlib.Path(root) / SKILLS_REL
    if not skills_dir.is_dir():
        return []
    return sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md"))


def load_cache(root):
    path = cache_path(root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_cache(root, payload):
    path = cache_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _parse_iso(text):
    if not text:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def _short_sha(sha):
    return (sha or "")[:SHORT_SHA] or "-"


def _short_date(iso):
    return str(iso)[:10] if iso and len(str(iso)) >= 10 else "-"


def _same_commit(ours, latest):
    a = (ours or "").strip().lower()
    b = (latest or "").strip().lower()
    if not a or not b:
        return False
    return a == b or b.startswith(a) or a.startswith(b)


def _compare_commits(repo, ours, latest, runner):
    """Return 'behind' (latest is newer than ours), 'up to date' (latest in ours), or 'not checked'."""
    if _same_commit(ours, latest):
        return "up to date", ""
    rc, out, err = runner(["api", "repos/%s/compare/%s...%s" % (repo, ours, latest)])
    if rc != 0:
        msg = (err or out or "gh api compare failed").strip().splitlines()[0][:120]
        return "not checked", msg
    try:
        payload = json.loads(out)
    except ValueError:
        return "not checked", "invalid compare json"
    status = (payload.get("status") or "").strip().lower() if isinstance(payload, dict) else ""
    if status in ("identical", "behind"):
        return "up to date", ""
    if status in ("ahead", "diverged"):
        return "behind", ""
    return "not checked", "unexpected compare status: %s" % (status or "empty")


def _query_folder(repo, folder, runner):
    """Return {"status": ..., "latest": ..., "date": ..., "error": ...} for one GitHub folder."""
    qs = urllib.parse.urlencode({"path": folder, "per_page": "1"})
    rc, out, err = runner(["api", "repos/%s/commits?%s" % (repo, qs)])
    if rc != 0:
        msg = (err or out or "gh api failed").strip().splitlines()[0][:120]
        return {"status": "not checked", "latest": "", "date": "", "error": msg}
    try:
        payload = json.loads(out)
    except ValueError:
        return {"status": "not checked", "latest": "", "date": "", "error": "invalid json"}
    if not isinstance(payload, list):
        return {"status": "not checked", "latest": "", "date": "", "error": "unexpected response"}
    if not payload:
        return {"status": "unknown folder", "latest": "", "date": "", "error": "no commits for folder"}
    top = payload[0] if isinstance(payload[0], dict) else {}
    sha = (top.get("sha") or "").strip()
    commit_info = top.get("commit") if isinstance(top.get("commit"), dict) else {}
    committer = commit_info.get("committer") if isinstance(commit_info.get("committer"), dict) else {}
    author = commit_info.get("author") if isinstance(commit_info.get("author"), dict) else {}
    date = (committer.get("date") or author.get("date") or "").strip()
    if not sha:
        return {"status": "not checked", "latest": "", "date": "", "error": "missing commit sha"}
    return {"status": "ok", "latest": sha, "date": date, "error": ""}


def _cache_fresh(cache, now, max_age_seconds):
    checked_at = _parse_iso(cache.get("checked_at"))
    if not checked_at:
        return False
    return (now - checked_at).total_seconds() < max_age_seconds


def check(root=None, now=None, runner=None, refresh=False, cache_only=False,
          max_age_seconds=DEFAULT_MAX_AGE_SECONDS):
    """Build status report for every bundled skill. Saves fresh GitHub checks under .local/."""
    root = pathlib.Path(root) if root is not None else default_root()
    now = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    runner = runner if runner is not None else run_gh

    sources = load_sources(root)
    names = bundled_skills(root)
    for name in sources:
        if name not in names:
            names.append(name)
    names.sort()

    cache = load_cache(root)
    cached_items = cache.get("items") if isinstance(cache.get("items"), dict) else {}
    use_cache = cache_only or (not refresh and _cache_fresh(cache, now, max_age_seconds))

    new_items = dict(cached_items)
    fetched_any = False
    compare_memo = {}
    rows = []

    for name in names:
        src = sources.get(name)
        if not src:
            rows.append({
                "skill": name,
                "source": "-",
                "repo": "",
                "folder": "",
                "ours": "",
                "latest": "",
                "date": "",
                "status": "local",
                "error": "",
            })
            continue

        repo = src["repo"]
        folder = src["folder"]
        ours = src["commit"]
        key = "%s:%s" % (repo, folder)

        if use_cache:
            entry = cached_items.get(key)
            if not isinstance(entry, dict):
                entry = {"status": "not checked", "latest": "", "date": "", "error": "not cached"}
        else:
            entry = _query_folder(repo, folder, runner)
            new_items[key] = entry
            fetched_any = True

        raw_status = entry.get("status") or "not checked"
        latest = (entry.get("latest") or "").strip()
        date = (entry.get("date") or "").strip()
        error = (entry.get("error") or "").strip()

        if raw_status == "ok" and latest:
            if _same_commit(ours, latest):
                status = "up to date"
            elif entry.get("cmp_ours") == ours and entry.get("cmp_latest") == latest and entry.get("cmp_status"):
                status = entry["cmp_status"]
                if status == "not checked" and not error:
                    error = entry.get("cmp_error") or ""
            elif use_cache:
                status = "not checked"
                error = "compare not cached"
            else:
                ckey = (repo, ours, latest)
                if ckey not in compare_memo:
                    compare_memo[ckey] = _compare_commits(repo, ours, latest, runner)
                status, cmp_err = compare_memo[ckey]
                entry = dict(entry)
                entry["cmp_ours"] = ours
                entry["cmp_latest"] = latest
                entry["cmp_status"] = status
                entry["cmp_error"] = cmp_err
                new_items[key] = entry
                if cmp_err:
                    error = cmp_err
        elif raw_status == "unknown folder":
            status = "unknown folder"
        else:
            status = "not checked"

        rows.append({
            "skill": name,
            "source": key,
            "repo": repo,
            "folder": folder,
            "ours": ours,
            "latest": latest,
            "date": date,
            "status": status,
            "error": error,
        })

    if fetched_any:
        checked_at = now.isoformat().replace("+00:00", "Z")
        save_cache(root, {"checked_at": checked_at, "items": new_items})
    else:
        checked_at = cache.get("checked_at") or ""

    return {
        "checked_at": checked_at,
        "from_cache": bool(use_cache),
        "skills": rows,
        "behind": [r["skill"] for r in rows if r["status"] == "behind"],
        "not_checked": [r["skill"] for r in rows if r["status"] == "not checked"],
        "unknown_folder": [r["skill"] for r in rows if r["status"] == "unknown folder"],
    }


def board_line(root):
    """One-line summary from the saved cache only; never hits the network. Empty if none behind."""
    cache = load_cache(root)
    items = cache.get("items")
    if not isinstance(items, dict) or not items:
        return ""
    sources = load_sources(root)
    behind = []
    for name in sorted(sources):
        src = sources[name]
        key = "%s:%s" % (src["repo"], src["folder"])
        entry = items.get(key)
        if not isinstance(entry, dict):
            continue
        if entry.get("status") == "ok" and entry.get("latest"):
            if _same_commit(src["commit"], entry["latest"]):
                continue
            if entry.get("cmp_ours") == src["commit"] and entry.get("cmp_latest") == entry["latest"]:
                if entry.get("cmp_status") == "behind":
                    behind.append(name)
            else:
                behind.append(name)
    if not behind:
        return ""
    shown = ", ".join(behind[:5])
    if len(behind) > 5:
        shown += " +%d more" % (len(behind) - 5)
    checked = _short_date(cache.get("checked_at"))
    return "SKILLS %d behind (%s) [checked %s]: python tools/skill_updates.py" % (
        len(behind), shown, checked
    )


def format_table(report):
    rows = report.get("skills") or []
    headers = ("SKILL", "SOURCE", "OURS", "NEWEST", "DATE", "STATUS")
    data = [
        (
            r["skill"],
            r["source"],
            _short_sha(r["ours"]),
            _short_sha(r["latest"]) if r["latest"] else ("-" if r["status"] == "local" else r["status"]),
            _short_date(r["date"]),
            r["status"],
        )
        for r in rows
    ]
    widths = [
        max(len(headers[i]), max((len(row[i]) for row in data), default=0))
        for i in range(len(headers))
    ]
    fmt = "  ".join("%%-%ds" % w for w in widths)
    lines = [fmt % headers, fmt % tuple("-" * w for w in widths)]
    lines.extend(fmt % row for row in data)
    behind = len(report.get("behind") or [])
    not_checked = len(report.get("not_checked") or [])
    unknown = len(report.get("unknown_folder") or [])
    checked = report.get("checked_at") or "never"
    src_note = "cache" if report.get("from_cache") else "github"
    lines.append("")
    lines.append(
        "Summary: %d skill(s), %d behind, %d not checked, %d unknown folder (checked %s, %s)"
        % (len(rows), behind, not_checked, unknown, checked, src_note)
    )
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check bundled skills against upstream GitHub folders.")
    parser.add_argument("--refresh", action="store_true", help="Ignore daily cache and ask GitHub now.")
    parser.add_argument("--cache-only", action="store_true", help="Read saved cache only; do not run gh.")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of a table.")
    parser.add_argument("--max-age-hours", type=float, default=24.0, help="Cache lifetime in hours (default 24).")
    args = parser.parse_args(argv)

    report = check(
        refresh=args.refresh,
        cache_only=args.cache_only,
        max_age_seconds=max(0.0, args.max_age_hours * 3600.0),
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_table(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
