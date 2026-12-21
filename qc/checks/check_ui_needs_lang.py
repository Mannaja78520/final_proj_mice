"""Require four-locale help/language evidence for a user-facing web change."""
import re
from pathlib import PurePosixPath

import qc as F
from check_web_skills import git, read

AREA = "tools"
TITLE = "visible UI changes update all four languages or Help"
SLOW = False
LANGS = {"en", "th", "ja", "zh"}
HTML = re.compile(r"<(?:button|input|select|option|textarea|label|a|h[1-6]|dialog|summary|form)\b|(?:data-i18n|aria-label|placeholder|title|onclick|onchange)\s*=|>\s*[^<\s][^<]*<", re.I)
JS = re.compile(r"\b(?:innerHTML|outerHTML|textContent|innerText|insertAdjacentHTML|createElement|setAttribute|addEventListener|showModal|alert|confirm|prompt|toast|notify)\b|(?:data-i18n|aria-label)|<\s*(?:button|input|label|dialog|select)\b", re.I)
NOTE = re.compile(r"^UI impact:\s*unchanged\s*-\s*\S.{14,}$", re.M | re.I)


def surface(path):
    parts = PurePosixPath(path).parts
    if path.startswith("apps/") and len(parts) >= 3:
        if parts[2] in {"help", "lang", "tests", "test", "docs"}:
            return None
        return "/".join(parts[:2])
    if "web" in parts and parts[0] in {"main_python", "nong", "shared"} and "help" not in parts and "lang" not in parts:
        return "hub"
    return None


def visible(path, patch):
    """Only meaningful changed HTML/action/text or DOM/event lines trigger the gate."""
    if PurePosixPath(path).suffix not in {".html", ".js"}:
        return False
    pattern = HTML if path.endswith(".html") else JS
    changes = {"+": [], "-": []}
    for line in patch.splitlines():
        if line.startswith(("+++", "---")) or line[:1] not in changes:
            continue
        body = line[1:].strip()
        if body.startswith(("//", "/*", "*", "<!--")):
            continue
        if pattern.search(body) or (path.endswith(".html") and JS.search(body)):
            changes[line[0]].append(body)
    return sorted(changes["+"]) != sorted(changes["-"])


def locales(files, prefixes):
    return {PurePosixPath(f).stem for f in files if f.startswith(prefixes) and str(PurePosixPath(f).parent) + "/" in prefixes and PurePosixPath(f).suffix in {".json", ".html"}}


def missing(files, patch, notes):
    if any(NOTE.search(text) for text in notes):
        return []
    affected = {surface(path) for path in files if surface(path) and visible(path, patch(path))}
    bad = []
    for owner in sorted(affected):
        prefixes = (("shared/web/lang/",), ("shared/web/lang/help/",)) if owner == "hub" else ((owner + "/lang/",), (owner + "/help/",))
        if not any(LANGS <= locales(files, prefix) for prefix in prefixes):
            bad.append(owner)
    return bad


def run(t):
    app = "apps/voice/index.html"
    js = "apps/voice/app.js"
    langs = ["apps/voice/lang/" + language + ".json" for language in LANGS]
    patch = lambda path: "-<button>Send</button>\n+<button>Speak</button>"
    t.eq(missing([app], patch, []), ["apps/voice"], "visible label change needs locale evidence")
    t.eq(missing([app, *langs], patch, []), [], "four app languages pass")
    t.eq(missing([app, *langs[:-1]], patch, []), ["apps/voice"], "three languages fail")
    t.eq(missing([js], lambda path: "+const batchSize = 10;", []), [], "internal JS change is exempt")
    t.eq(missing([js], lambda path: "+button.addEventListener('click', send);", []), ["apps/voice"], "changed UI action needs evidence")
    t.eq(missing([app], patch, ["UI impact: unchanged - label extraction keeps the same visible copy"]), [], "reasoned unchanged behavior is exempt")
    t.eq(missing([app], patch, ["UI impact: unchanged"]), ["apps/voice"], "bare exception fails")
    base = git("merge-base", "origin/main", "HEAD")
    if base:
        files = (git("diff", "--name-only", base, "HEAD") or "").splitlines()
        notes = [read(f) for f in files if f.startswith(("handoff/tasks/", "docs/changelog/entries/"))]
        bad = missing(files, lambda f: git("diff", "--unified=0", base, "HEAD", "--", f) or "", notes)
        t.ok(not bad, "branch visible UI changes keep four-language parity",
             "update all en/th/ja/zh app language or Help files, or document unchanged behavior: " + ", ".join(bad))
