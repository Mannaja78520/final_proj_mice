"""Real pictures of a changed web page, looked at by another AI the way a visitor would.

User 2026-12-23: every AI has to look at a page after changing it. Logs since 13 Dec showed a real look after the
last edit in 18 of 49 Claude chats, 1 of 8 Gemini and 0 of 6 Codex; a written "Web proof" line cannot tell.

    python tools/web_look.py shoot --page "/" --page "/help|click:#more"   (own demo hub; or --base http://127.0.0.1:8000)
    python tools/web_look.py review --author claude --about "what the page is for and what changed"
    python tools/web_look.py answer 2 "why this finding is right as it is"
    python tools/web_look.py status
    python tools/web_look.py --repo <folder> shoot --base http://127.0.0.1:5000 --page "/"   (Prasan, a friend's app)

`shoot` also proves that the page loaded the NEW lines, not an old copy. Pictures stay on this PC (.local/web_look);
the record goes to docs/changelog/looks/<branch>.json and check_web_look compares it with the files in the branch.
With --repo the record goes to tests/web_look.json of that repo when it already keeps one (Prasan, whose own test
reads it), else it stays on this PC: nothing is written into a friend's repo.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_pick  # noqa: E402

CODE = Path(__file__).resolve().parent.parent
REPO = CODE                   # the repo whose pages are looked at; --repo changes it
SINCE = ""                    # --since: compare with this commit, for a repo without origin/main
LOOKS = "docs/changelog/looks/"
THEIRS = "tests/web_look.json"
SCREEN = re.compile(r"\.(html?|css|js|jsx|ts|tsx|vue)$")      # other repos: we do not know their folders
NOT_SCREEN = re.compile(r"(^|/)(tests?|docs|tools|scripts|node_modules|dist|build|\.[^/]+)/|\.(test|spec|config|d)\.\w+$")
COMPILED = re.compile(r"\.(tsx?|jsx|vue)$")   # the browser gets what the build made of these, not their own lines
# one picture in the dark theme and one in the light theme, so two pictures cover both
VIEWS = ({"id": "phone", "w": 390, "h": 844, "mode": "dark", "theme": "midnight"},
         {"id": "desk", "w": 1280, "h": 800, "mode": "light", "theme": "daylight"})
PHONE, DESK = 430, 1200
TALLEST = 4000                # px: a longer picture is scaled down so far that nobody can read it
REASON = 20                   # letters: "ok" is not an answer
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# only a line that is a comment from start to end: `/* a */ .btn {...}` and `* { display: none }` are real code
COMMENT = re.compile(r"^\s*(//.*|/\*((?!\*/).)*(\*/)?|\*/|<!--((?!-->).)*(-->)?|)\s*$")
BUILT = re.compile(r"\.legacy\.\w+$")       # made from the real page for Chrome before 80; a new browser never asks for it
ASK = """You are a visitor who sees this page for the first time. You are not a programmer and nobody explains it to you.
Open each of these pictures with your file viewing tool and nothing else. Shell commands are blocked here: one try ends
your answer with nothing. You do not need to list the folder, these are all the files:
{names}
phone = 390 px wide, desk = 1280 px wide.
What the page is for and what was changed: {about}
Look for what a real customer would find odd: text that is cut, overlaps or is hard to read, wrong or mixed language,
buttons that are unclear or too small, things not lined up, big empty holes, broken images, missing data shown as normal.
Demo data and a missing robot are expected here. Report only what you see in a picture, never a guess about code.
Answer in exactly this form, in English, and nothing else:
SEEN <picture name>: <copy one piece of text of 8 or more letters that you can read in that picture>
(one SEEN line for each picture)
VERDICT: GOOD or VERDICT: FIX
- <picture name>: <what is odd and where> (one line for each problem, most important first, at most 8)
Do not run shell commands and do not edit files."""


# ---- the branch -------------------------------------------------------------
def git(*args, code=None):
    code = code or REPO
    r = subprocess.run(["git", *args], cwd=str(code), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=NO_WINDOW)
    return r.stdout if r.returncode == 0 else ""


def digest(data):
    """Line ends do not count: Windows and GitHub check the same file out differently."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


def changed_lines(diff):
    """(added, removed) lines that are more than a comment."""
    out, inside = ([], []), [False, False]      # inside = in the middle of a /* ... */ or <!-- ... -->
    for x in diff.splitlines():
        if x.startswith("@@"):
            inside = [False, False]
        if x[:1] not in "+-" or not x or x[:3] in ("+++", "---"):
            continue
        side, line = x[0] == "-", x[1:].strip()
        if inside[side]:
            end = re.search(r"\*/|-->", line)
            inside[side] = not end
            if not end or not line[end.end():].strip():
                continue
        elif COMMENT.match(line):               # `* .card,` without an open comment is real code
            inside[side] = bool(re.match(r"/\*(?!.*\*/)|<!--(?!.*-->)", line))
            continue
        out[side].append(line)
    return out


def is_screen(rel, code):
    if code == CODE:
        return skill_pick.is_screen(rel, code) and not BUILT.search(rel)
    return bool(SCREEN.search(rel)) and not NOT_SCREEN.search(rel)


def whole(code):
    """{file: digest} of every screen file of the repo, so its own test can compare without git or MICE.

    Files that are not in git yet count: that test reads the folder and sees them too."""
    listed = git("ls-files", "--cached", "--others", "--exclude-standard", code=code)
    return {f: digest((code / f).read_bytes()) for f in sorted(set(listed.splitlines()))
            if is_screen(f, code) and (code / f).is_file()}


def stale(path):
    """Screen files that differ from the record a repo keeps for its own test; [] when it keeps none."""
    if path != REPO / THEIRS:
        return []
    then, now = load(path).get("files", {}), whole(REPO)
    return sorted(f for f in {*then, *now} if then.get(f) != now.get(f))


def screens(code=None, head=None):
    """{file: (digest, added lines)} of the changed screen files. `head` = committed state, None = files on disk."""
    code = code or REPO
    base = git("merge-base", SINCE or "origin/main", "HEAD", code=code).strip()
    if not base:
        if code != CODE:        # an empty answer would read as "no page changed, all is well"
            raise SystemExit(f"{code} has no {SINCE or 'origin/main'} to compare with: "
                             "give --since <the commit before your change>")
        return {}
    span = [base, head] if head else [base]
    fresh = [] if head else git("ls-files", "--others", "--exclude-standard", code=code).splitlines()
    out = {}
    for rel in git("diff", "--name-only", "--diff-filter=d", *span, code=code).splitlines() + fresh:
        if not is_screen(rel, code):
            continue
        if rel in fresh:        # a new file that is not in git yet is new from its first line to its last
            diff = "\n".join("+" + x for x in (code / rel).read_text(encoding="utf-8", errors="replace").splitlines())
        else:
            diff = git("diff", "-U0", *span, "--", rel, code=code)
        added, removed = changed_lines(diff)
        if added or removed:
            # the branch's own lines, not the whole file: merging main must not ask for new pictures
            out[rel] = (digest("\n".join(["+", *added, "-", *removed]).encode()), added)
    return out


def branch_name(code):
    name = git("branch", "--show-current", code=code).strip().split("/")[-1] or "detached"
    return re.sub(r"[^\w.-]", "-", name)


def record_path(code=None):
    code = code or REPO
    if code == CODE:
        return code / LOOKS / (branch_name(code) + ".json")
    if (code / THEIRS).is_file():
        return code / THEIRS
    folder = pictures(code)
    return folder.parent / (folder.name + ".record.json")      # with_suffix would cut a name like fix-1.2


def main_folder():
    """The main MICE checkout: a record of another repo must outlive the task worktree that made it."""
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir", code=CODE).strip()
    return Path(common).parent if Path(common).name == ".git" else CODE


def pictures(code=None):
    """The folder for the pictures, always on the MICE side and never in git."""
    code = code or REPO
    if code == CODE:
        return CODE / ".local" / "web_look" / branch_name(code)
    # two copies of one app (Dummy/app, Main/app) or branches a/x and b/x must not share a record
    whose = str(code.resolve()).lower() + "|" + git("branch", "--show-current", code=code).strip()
    return main_folder() / ".local" / "web_look" / f"{code.name}-{branch_name(code)}-{digest(whose.encode())[:8]}"


# ---- the verdict (pure: the QC check uses the same functions) -----------------
def shots_id(rec):
    return digest("".join(s["sha"] for s in rec.get("shots", [])).encode())


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


# the build puts the style sheet and the script in place of these two lines, so no browser ever gets them
PLACEHOLDER = ('<link rel="stylesheet" href="style.css">', '<script src="app.js"></script>')


def loaded(added, whole, bodies):
    """True if one answer that the browser received is this file and holds all of its new lines.

    `whole` = the file's lines. Half of them must be in that answer: `display: flex;` is in every style sheet.
    """
    mine = [x for x in map(flat, whole) if len(x) >= 12]
    added = [x for x in map(flat, added) if x and x not in PLACEHOLDER]
    new = [x for x in added if len(x) >= 12] or added
    for body in map(flat, bodies):
        if sum(x in body for x in mine) * 2 >= len(mine) and (not new or all(x in body for x in new)):
            return True
    return False


def is_built(code):
    """True for an app whose pages are compiled (.tsx, .vue): the browser gets no source file word for word."""
    return code != CODE and any(COMPILED.search(f) and is_screen(f, code) for f in git("ls-files", code=code).splitlines())


def shown_words(added):
    """The words a visitor can read inside new lines of a compiled page: the part of the source that the build keeps.

    Class names are left out, an old copy has the same ones. A string counts only when it reads like text."""
    text = "\n".join(x for x in added if not re.match(r"\s*(import|export .* from)\b", x))
    text = re.sub(r"\bclass(Name)?=(\"[^\"]*\"|'[^']*'|\{[^}]*\})", "", text)
    tags = re.findall(r"(?<!=)>([^<>{}&;=()|\n]{6,})<", text)
    strings = [a or b for a, b in re.findall(r"\"([^\"\\\n]{6,})\"|'([^'\\\n]{6,})'", text)]
    found = tags + [x for x in strings if re.search(r"[^\W\d_] +[^\W\d_]|[^\x00-\x7f]", x) and "&" not in x]
    return [x for x in map(flat, found) if len(x) >= 6]


def loaded_built(rel, added, bodies):
    """The same question for a compiled app: True, False, or None when it cannot be told (styles, or no words)."""
    words_ = [] if rel.endswith(".css") else shown_words(added)
    if not words_:
        return None
    # some builds write Thai as \\u0e01
    everything = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), flat("\n".join(bodies)))
    return all(x in everything for x in words_)


def carried(old, branch, own_file):
    """(answers, rounds) that still count. A repo with one record for all branches starts again on a new branch."""
    if not own_file and old.get("branch") != branch:
        return {}, 0
    return old.get("answers", {}), old.get("rounds", 0)


def machine_problems(shots, unseen):
    out = [f"{f}: no picture shows its new lines (old copy, or a page that does not use it)" for f in unseen]
    for s in shots:
        if s["w"] <= PHONE and s["overflow"]:
            out.append(f"{s['name']}: the page scrolls sideways on a phone")
        if s["blank"]:
            out.append(f"{s['name']}: the picture is empty")
        out += [f"{s['name']}: {e}" for e in s["errors"]]
    return list(dict.fromkeys(out))


def read_review(answer, texts):
    """-> (verdict or '', findings, pictures the AI did not prove it saw)."""
    def letters(x):         # Thai vowels and tone marks are marks (M), not letters
        return "".join(c for c in unicodedata.normalize("NFKC", x) if unicodedata.category(c)[0] in "LNM").lower()

    seen = {}
    for line in re.findall(r"^\W*SEEN\b(.+)$", answer, re.M):
        for name in texts:      # the AI may write the full path of the picture
            said = re.search(r"(?<!\w)" + re.escape(name) + r"(?:\.png)?\W*?:\s*(.+)$", line)
            if said:
                seen.setdefault(name, []).append(letters(said.group(1)))
    blind = [n for n, text in texts.items() if not any(len(x) >= 6 and x in letters(text) for x in seen.get(n, []))]
    v = re.findall(r"^\W*VERDICT\W+(GOOD|FIX)\b", answer, re.M)
    notes = []
    if v:
        tail = answer[answer.rindex("VERDICT"):]
        notes = [x.strip() for x in re.findall(r"^\s*[-*]\s+(.+)$", tail, re.M)][:8]
    if v and v[-1] == "FIX" and not notes:
        v = []
    return (v[-1] if v else ""), notes, blind


def problems(rec):
    return rec.get("machine", []) + (rec.get("look") or {}).get("notes", [])


def gap(rec, now):
    """What is still missing for these screen files ({file: digest}); '' when the look is complete."""
    if not now:
        return ""
    if not rec:
        return "nobody took a picture of the changed page: python tools/web_look.py shoot --page \"/<page>\""
    old = sorted(f for f, d in now.items() if (rec.get("screens") or {}).get(f) != d)
    if old:
        return "changed after the picture was taken, shoot and review again: " + ", ".join(old[:4])
    return look_gap(rec)


def look_gap(rec):
    """What the pictures and the look in this record still miss."""
    pages = {}
    for s in rec.get("shots", []):
        pages.setdefault(s["page"], []).append(s["w"])
    if not pages or any(min(w) > PHONE or max(w) < DESK for w in pages.values()):
        return "every page needs a phone and a desktop picture"
    look = rec.get("look") or {}
    if look.get("verdict") not in ("GOOD", "FIX") or look.get("shots") != shots_id(rec):
        return "no other AI looked at these pictures: python tools/web_look.py review --author <you> --about \"...\""
    said = rec.get("answers", {})
    left = [f"{i}. {p}" for i, p in enumerate(problems(rec), 1) if len(said.get(p, "").strip()) < REASON]
    if left:
        return "fix these and shoot again, or `web_look.py answer <n> \"<reason>\"`: " + " | ".join(left)
    return ""


def gap_all(recs, now):
    """The same for several records: one test run can hold the pages of several branches, each with its own record."""
    left, said = dict(now), ""
    # only a file that several branches changed has lines of its own that match no single record
    shared = {f for f in now if sum(f in (r.get("screens") or {}) for r in recs) > 1}
    for rec in recs:
        seen = rec.get("screens") or {}
        part = {f: d for f, d in now.items() if seen.get(f) == d or f in shared & set(seen)}
        said = gap(rec, {f: seen[f] for f in part}) if part else ""
        if said:
            return said
        left = {f: d for f, d in left.items() if f not in part}
    if not left:
        return ""
    return gap(recs[0] if len(recs) == 1 else {}, left)


# ---- taking the pictures ----------------------------------------------------
def steps(spec):
    """'/help|click:#more|wait:500' -> ('/help', [('click', '#more'), ('wait', '500')])"""
    # Git Bash turns "/apps" into "C:/Program Files/Git/apps"
    url, *rest = re.sub(r"^[A-Za-z]:/(?:[^|]*?/)?Git/", "/", spec).split("|")
    out = [tuple(x.split(":", 1)) for x in rest]
    if any(len(x) != 2 or x[0] not in ("click", "wait", "eval") for x in out):
        raise SystemExit("a step is click:<selector>, wait:<ms> or eval:<js>: " + spec)
    return url, out


class Shooter:
    def __init__(self, browser, base, out, lang):
        self.browser, self.base, self.out, self.lang, self.received = browser, base, out, lang, []
        self.probe = ("(function(){" + (CODE / "tools/visual/probe.js").read_text(encoding="utf-8") +
                      "; var r = visualProbe(document), typed = Array.from(document.querySelectorAll('input,textarea,select'),"
                      " function(e){ return e.placeholder + ' ' + (e.type === 'password' ? '' : e.value); });"
                      " return {overflow: r.overflowX, text: [document.body.innerText].concat(typed).join('\\n')}; })()")

    def _keep(self, resp):
        kind = resp.headers.get("content-type", "")
        if re.search(r"html|javascript|css|json|text/plain", kind):    # the hub sends an app's Help as plain text
            try:
                self.received.append(resp.text())
            except Exception:       # a redirect or a closed page has no body
                pass

    @staticmethod
    def is_blank(png):
        """One flat colour: the page never drew itself."""
        from PIL import Image
        with Image.open(png) as im:
            low, high = im.convert("L").resize((64, 64)).getextrema()
        return high - low < 8

    def take(self, number, spec, view):
        url, todo = steps(spec)
        name = f"p{number}-{view['id']}"
        errors = []
        with self.browser.new_context(viewport={"width": view["w"], "height": view["h"]}, color_scheme=view["mode"],
                                      service_workers="block") as ctx:
            if REPO == CODE:
                try:
                    ctx.request.post(self.base + "/api/login", data={"password": os.environ.get("HUB_PW", "qc-test-password")})
                except Exception:       # an app without the hub's login
                    pass
            ctx.add_init_script(f"try{{for(var k of ['MICE.lang','prasan-lang'])localStorage.setItem(k,{json.dumps(self.lang)});"
                                f"localStorage.setItem('MICE_theme',{json.dumps(view['theme'])})}}catch(e){{}}")
            page = ctx.new_page()
            page.set_default_timeout(10000)
            page.on("pageerror", lambda e: errors.append("script error: " + str(e)[:140]))
            page.on("console", lambda m: errors.append("console: " + m.text[:140]) if m.type == "error" else None)
            page.on("response", self._keep)
            resp = page.goto(url if "://" in url else self.base + url, wait_until="load", timeout=30000)
            if not resp or not resp.ok:
                raise SystemExit(f"{url} did not open ({resp.status if resp else 'no answer'})")
            page.wait_for_timeout(1500)
            for what, arg in todo:
                page.click(arg) if what == "click" else page.evaluate(arg) if what == "eval" else page.wait_for_timeout(int(arg))
                page.wait_for_timeout(400)
            info = page.evaluate(self.probe)
            tall = page.evaluate("document.documentElement.scrollHeight")
            png = self.out / (name + ".png")
            page.screenshot(path=str(png), full_page=tall <= TALLEST)
        return {"name": name, "page": "|".join([url if REPO == CODE else url.split("#")[0]] + [f"{a}:{b}" for a, b in todo]), "w": view["w"], "sha": hashlib.sha256(png.read_bytes()).hexdigest()[:16],
                "overflow": bool(info["overflow"]), "blank": self.is_blank(png),
                "errors": list(dict.fromkeys(errors))[:6]}, info["text"]


def demo_hub():
    p = subprocess.Popen([sys.executable, str(CODE / "tools/visual/serve_hub.py")], cwd=str(CODE), text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    for line in p.stdout:
        found = re.search(r"http://[\w.:-]+", line)
        if found:
            return p, found.group(0)
    raise SystemExit("the demo hub did not start: run tools/visual/serve_hub.py to see why")


def words(folder):
    """The text of the pages. Outside the picture folder: the AI that looks gets that folder and must not find the answer."""
    return folder.parent / (folder.name + ".texts.json")


def shoot(pages, base, lang):
    from playwright.sync_api import sync_playwright
    now = screens()
    path = record_path()
    if not now and not stale(path):
        raise SystemExit("this branch changes no web screen: nothing to look at")
    out = pictures()
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("p*.png"):
        f.unlink()
    hub = None
    if not base and REPO != CODE:
        raise SystemExit("start that app first, with test data, and give its address: --base http://127.0.0.1:<port>")
    if not base:
        hub, base = demo_hub()
    try:
        with sync_playwright() as pw:
            # Edge is on every Windows PC; Playwright's own browser is only on some
            browser = pw.chromium.launch(channel="msedge") if os.name == "nt" else pw.chromium.launch()
            sh = Shooter(browser, base.rstrip("/"), out, lang)
            taken = [sh.take(i, p, v) for i, p in enumerate(pages, 1) for v in VIEWS]
            browser.close()
    finally:
        if hub:
            subprocess.run(["taskkill", "/PID", str(hub.pid), "/T", "/F"], capture_output=True,
                           creationflags=NO_WINDOW) if os.name == "nt" else hub.kill()
    shots = [s for s, _ in taken]
    unseen, built = [], is_built(REPO)
    for f, (_, added) in now.items():
        if built and not f.endswith(".html"):
            seen = loaded_built(f, added, sh.received)
            if seen is None:
                print(f"{f}: not checked if the pictures show its new lines (a compiled app, and they hold no words to look for)")
        else:
            seen = loaded(added, (REPO / f).read_text(encoding="utf-8", errors="replace").splitlines(), sh.received)
        if seen is False:
            unseen.append(f)
    branch = branch_name(REPO)
    answers, rounds = carried(load(path), branch, path != REPO / THEIRS)
    rec = {"taken": datetime.now().astimezone().isoformat(timespec="seconds"),
           "screens": {f: d for f, (d, _) in now.items()}, "shots": shots, "machine": machine_problems(shots, unseen),
           "answers": answers, "look": None, "rounds": rounds}
    if path == REPO / THEIRS:
        rec["branch"] = branch
        rec["files"] = whole(REPO)
    words(out).write_text(json.dumps({s["name"]: t for s, t in taken}, ensure_ascii=False), encoding="utf-8")
    save(path, rec)
    print(f"{len(shots)} pictures in {out}")


# ---- the other AI ------------------------------------------------------------
def reviewers(author):
    """Another vendor first; the author's own vendor in a fresh chat only when nobody else answers."""
    import handoff_lease as L
    av = L.vendor(author)
    pool = ("gemini", "codex", "claude_agy", "claude")
    others = [a for a in pool if L.vendor(a) != av]
    same = [a for a in pool if L.vendor(a) == av and a != author]
    return others + same + ([author] if author else [])


def ask(agent, prompt, folder):
    r = subprocess.run([sys.executable, str(CODE / "tools/ai_advisor.py"), "--provider", agent, "--raw",
                        "--cwd", str(folder), "--ask", prompt], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900, creationflags=NO_WINDOW)
    return r.stdout if r.returncode == 0 else ""


def review(author, about, ask=ask):
    path = record_path()
    rec = load(path)
    folder = pictures()
    if not rec.get("shots") or not words(folder).is_file():
        raise SystemExit("take the pictures first: web_look.py shoot")
    texts = json.loads(words(folder).read_text(encoding="utf-8"))
    prompt = ASK.format(names="\n".join(str(folder / (n + ".png")) for n in texts), about=" ".join(about.split()))
    for agent in reviewers(author):
        try:
            verdict, notes, blind = read_review(ask(agent, prompt, folder), texts)
        except subprocess.TimeoutExpired:
            verdict, notes, blind = "", [], []
        if verdict and not blind:
            rec["look"] = {"by": agent, "author": author, "verdict": verdict, "notes": notes, "shots": shots_id(rec),
                           "at": datetime.now().astimezone().isoformat(timespec="seconds")}
            rec["rounds"] = rec.get("rounds", 0) + 1
            save(path, rec)
            return rec
        print(f"{agent}: no usable look" + (f" (did not prove it saw {', '.join(blind)})" if blind else ""))
        time.sleep(1)
    raise SystemExit("no AI could look at the pictures now; try again later, do not write the record by hand")


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def save(path, rec):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def status():
    rec = load(record_path())
    for i, p in enumerate(problems(rec), 1):
        print(f"{i}. {p}" + (f"\n   answer: {rec['answers'][p]}" if p in rec.get("answers", {}) else ""))
    path = record_path()
    said = gap(rec, {f: d for f, (d, _) in screens().items()})
    if not said and path == REPO / THEIRS:      # its own test asks for a look at the pages as they are now
        old = stale(path)
        said = "changed after the picture was taken, shoot and review again: " + ", ".join(old[:4]) if old else look_gap(rec)
    done = "complete, commit " + path.relative_to(REPO).as_posix() if path.is_relative_to(REPO) and ".local" not in path.parts \
        else "complete"
    print("LOOK: " + (said or done))
    if said and rec.get("rounds", 0) >= 2:
        print("Two rounds are done: fix what a customer would really notice, answer the rest with a reason, and stop.")
    return 1 if said else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default="", help="another repo to look at, for example the Prasan folder")
    ap.add_argument("--since", default="", help="the commit before your change, for a repo without origin/main")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shoot")
    s.add_argument("--page", action="append", required=True)
    s.add_argument("--base", default="")
    s.add_argument("--lang", default="th", choices=("th", "en", "zh", "ja"))
    r = sub.add_parser("review")
    r.add_argument("--author", required=True, choices=("claude", "claude_agy", "codex", "gemini"))
    r.add_argument("--about", required=True)
    w = sub.add_parser("answer")
    w.add_argument("number", type=int)
    w.add_argument("reason")
    sub.add_parser("status")
    a = ap.parse_args()
    global REPO, SINCE
    SINCE = a.since
    if a.repo:
        REPO = Path(a.repo).resolve()
        if not (REPO / ".git").exists():
            raise SystemExit(f"{REPO} is not the top folder of a git repo")
    if a.cmd == "shoot":
        shoot(a.page, a.base, a.lang)
    elif a.cmd == "review":
        review(a.author, a.about)
    elif a.cmd == "answer":
        rec = load(record_path())
        found = problems(rec)
        if not 1 <= a.number <= len(found) or len(a.reason.strip()) < REASON:
            raise SystemExit(f"use a number from 1 to {len(found)} and a reason of at least {REASON} letters")
        rec["answers"][found[a.number - 1]] = a.reason.strip()
        save(record_path(), rec)
    return status()


if __name__ == "__main__":
    raise SystemExit(main())
