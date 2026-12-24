"""A branch that changes a web screen carries a real, reviewed picture of it (user 2026-12-23, every AI).

check_web_skills proves that the lines were written. This one compares the record that tools/web_look.py wrote with
the files in the branch: a picture on phone and desktop, of the new code, that another AI looked at as a visitor.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import qc as F

sys.path.insert(0, str(F.CODE / "tools"))
import web_look as W  # noqa: E402

AREA = "tools"
TITLE = "a changed web screen has real pictures that another AI looked at"
SLOW = False

PAGE = "main_python/web/hub/parts/a.html"


def record(**over):
    shots = [{"name": f"p1-{v['id']}", "page": "/", "w": v["w"], "sha": v["id"], "overflow": False, "blank": False,
              "errors": []} for v in W.VIEWS]
    rec = {"screens": {PAGE: "aa"}, "shots": shots, "machine": [], "answers": {}}
    rec["look"] = {"by": "gemini", "verdict": "GOOD", "notes": [], "shots": W.shots_id(rec)}
    rec.update(over)
    return rec


class FakeBrowser:
    """Stands in for the browser: opens nothing, remembers what was sent."""
    headers, ok, status = {}, True, 200

    def __init__(self):
        self.sent = []
        self.request = self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def new_context(self, **k):
        return self

    def new_page(self):
        return self

    def goto(self, *a, **k):
        return self

    def post(self, *a, **k):
        self.sent.append(a)

    def evaluate(self, js):
        return 900 if "scrollHeight" in js else {"overflow": False, "text": "hello"}

    def screenshot(self, path, **k):
        Path(path).write_bytes(b"picture")

    def __getattr__(self, name):        # everything else a page can do
        return lambda *a, **k: None


def run(t):
    now = {PAGE: "aa"}
    good = record()
    odd = "p1-phone: the Save button is cut"
    fix = dict(good["look"], verdict="FIX", notes=[odd])
    for label, rec, files, red in (
            ("a change without a picture is refused", {}, now, True),
            ("a reviewed picture of this code passes", good, now, False),
            ("code changed after the picture is refused", good, {PAGE: "bb"}, True),
            ("a second changed file that was not there is refused", good, {PAGE: "aa", "apps/x.css": "cc"}, True),
            ("a desktop picture alone is refused", record(shots=good["shots"][1:]), now, True),
            ("a picture nobody looked at is refused", record(look=None), now, True),
            ("a look at older pictures is refused", record(look=dict(good["look"], shots="old")), now, True),
            ("a finding without an answer is refused", record(look=fix), now, True),
            ("a finding answered with 'ok' is refused", record(look=fix, answers={odd: "ok"}), now, True),
            ("a finding answered with a reason passes", record(look=fix, answers={odd: "The card scrolls inside by design"}), now, False),
            ("a page error without an answer is refused", record(machine=["p1-desk: console: 404"]), now, True),
            ("a branch without a screen change needs nothing", {}, {}, False)):
        said = W.gap(rec, files)
        t.ok(bool(said) == red, label, said)

    # the page has to be the new one
    new, old = "<b>Save the robot now</b>", "<h1>Robot settings page</h1>"
    t.ok(W.loaded([new], [old, new], ["x", old + "\n<b>Save the  robot now</b>"]), "a new line that the browser got is found")
    t.ok(not W.loaded([new, "</div>"], [old, new], [old]), "an old copy of the page is noticed")
    t.ok(not W.loaded(["<h1>Robot settings page</h1>", new], [old, new], [old]),
         "an old copy that already holds one of the new lines is noticed too")
    css = [".gacha-card { color: red }", ".gacha-list { margin: 0 }", ".gacha-foot { top: 0px }", "display: flex;"]
    t.ok(W.loaded([W.PLACEHOLDER[0], new], [old, new], [old + new]), "a line that the build replaces is not missed")
    t.ok(not W.loaded(["display: flex;"], css, ["body { display: flex; }"]), "a common line on another page is not this page")
    t.ok(not W.loaded([], css, ["another page"]) and W.loaded([], css, ["\n".join(css)]),
         "a page that only lost lines has to be opened too")
    t.ok(W.changed_lines("+// note\n- <!-- a -->\n+\n+/* a\n+ * b\n+ */\n") == ([], []), "a comment is not a screen change")
    for line in ("* { display: none; }", "/* fix */ .btn { display: none; }", "<!-- a --><h1>Broken</h1><!-- b -->",
                 "* .card,", "* scale + pad;"):
        t.ok(W.changed_lines("+" + line)[0] == [line], "real code beside a comment counts: " + line)

    t.ok(W.changed_lines("+/* a\n+ * b */ .btn { top: 0 }\n+ .x {}\n")[0] == ["* b */ .btn { top: 0 }", ".x {}"],
         "code after the end of a comment counts")

    # one test run with two branches in it
    one, two = record(), record(screens={"apps/b.html": "bb"})
    both = {PAGE: "aa", "apps/b.html": "bb"}
    t.ok(W.gap_all([one, two], both) == "", "two branches with a record each pass together")
    t.ok(W.gap_all([one, dict(two, look=None)], both) and W.gap_all([one, two], dict(both, **{"apps/c.html": "cc"}))
         and W.gap_all([one], both) and W.gap_all([], both), "and a page that nobody looked at is still refused")
    t.ok(W.gap_all([one, two], dict(both, **{PAGE: "new"})), "with two records a page changed after its picture is refused")
    same = record(screens={PAGE: "cc"})
    t.ok(W.gap_all([one, same], {PAGE: "both"}) == "", "a page that two branches changed passes with a look from each")
    bad = [dict(good["shots"][0], overflow=True, errors=["console: 404"]), dict(good["shots"][1], blank=True)]
    t.ok(len(W.machine_problems(bad, ["a.css"])) == 4, "sideways scroll, empty picture, page error and old copy are problems")

    # the AI has to prove that it saw the pictures
    texts = {"p1-phone": "Welcome to Nong", "p1-desk": "Start the show"}
    yes = "SEEN p1-phone.png: Welcome to Nong\nSEEN p1-desk: Start the show\nVERDICT: FIX\n- p1-phone: small text\n"
    t.ok(W.read_review(yes, texts) == ("FIX", ["p1-phone: small text"], []), "a real look is read")
    t.ok(W.read_review(yes.replace("Start the show", "Nice modern page"), texts)[2] == ["p1-desk"],
         "text that is not in the picture is noticed")
    t.ok(W.read_review(yes.replace("SEEN p1", "SEEN E:\\a\\web_look\\x\\p1"), texts)[2] == [], "a full picture path is understood")
    t.ok(W.read_review("SEEN p1-phone: ตั้งค่า\nVERDICT: GOOD\n", {"p1-phone": "เมนู ตั้งค่า"})[2] == [], "a short Thai word counts")
    t.ok(W.words(F.CODE / "a" / "b").parent == F.CODE / "a", "the page text is not in the folder that the AI gets")
    t.ok(W.read_review("VERDICT: GOOD\n", texts)[2] == list(texts), "a verdict without looking is noticed")
    t.ok(W.read_review(yes.split("- p1")[0], texts)[0] == "", "FIX without saying what is not a verdict")
    t.ok(W.reviewers("gemini")[0] != "gemini" and W.reviewers("gemini")[-1] == "gemini", "another vendor looks first")

    # another repo (user 2026-12-23: the same for Prasan and the friends' apps)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        other = Path(tmp).resolve() / "Friend"
        (other / "web").mkdir(parents=True)
        (other / "tests").mkdir()
        run_git = lambda *a: subprocess.run(["git", "-c", "user.name=qc", "-c", "user.email=qc@example.com", *a],
                                            cwd=other, capture_output=True, check=True)
        (other / "web/app.js").write_text("const name = 'the old page';\n")
        (other / "tests/page.js").write_text("a test, not a page\n")
        run_git("init", "-q", "-b", "main")
        run_git("add", ".")
        run_git("commit", "-qm", "one")
        run_git("update-ref", "refs/remotes/origin/main", "HEAD")
        (other / "web/app.js").write_text("const name = 'the new page';\n")
        (other / "tests/page.js").write_text("a changed test\n")
        keep, W.REPO = W.REPO, other
        try:
            t.eq(list(W.screens()), ["web/app.js"], "a changed page of another repo is found, its tests are not")
            t.ok(not W.record_path().is_relative_to(other), "nothing is written into a repo that keeps no record")
            (other / W.THEIRS).write_text("{}")
            t.ok(W.record_path() == other / W.THEIRS, "a repo that keeps a record gets it there")
            t.eq(W.stale(W.record_path()), ["web/app.js"], "a page that is not in that record is noticed")
            W.save(W.record_path(), {"files": W.whole(other)})
            t.eq(W.stale(W.record_path()), [], "and is fine once the record holds it")
            (other / "web/new.css").write_text(".a { top: 0 }\n")
            t.eq(W.stale(W.record_path()), ["web/new.css"], "a new page that is not in git yet is noticed")
            t.ok("web/new.css" in W.whole(other), "and a new picture record holds it")
            t.ok(not W.is_built(other), "an app with plain pages is not a compiled one")
            (other / "web/a.tsx").write_text("x\n")
            run_git("add", "web/a.tsx")
            t.ok(W.is_built(other), "an app with .tsx pages is")
            t.ok(not W.pictures().is_relative_to(other) and W.pictures().is_relative_to(W.main_folder()),
                 "pictures and records of another repo stay in the main MICE folder, not in a task worktree")
            page = FakeBrowser()
            shooter = W.Shooter(page, "http://x", Path(tmp), "en")
            shooter.is_blank = lambda png: False        # GitHub has no Pillow
            shot, _ = shooter.take(1, "/#secret-key|wait:1", W.VIEWS[0])
            t.eq(shot["page"], "/|wait:1", "a private address after # is not written down")
            t.eq(page.sent, [], "the MICE password is not sent to another app")
            (other / W.THEIRS).unlink()
            places = set()
            for name in ("fix-1.2", "fix-1.3", "a/x", "b/x"):
                run_git("checkout", "-q", "-b", name)
                places.add(W.record_path())
            t.eq(len(places), 4, "branches with a dot or the same last part do not share a record")
            twins = [Path(tmp).resolve() / c / "Friend" for c in ("copy", "copy2")]
            for twin in twins:
                twin.mkdir(parents=True)
            t.ok(W.pictures(twins[0]) != W.pictures(twins[1]),
                 "two copies of one app do not share pictures")
            first = W.git("rev-parse", "HEAD").strip()
            run_git("update-ref", "-d", "refs/remotes/origin/main")
            try:
                said = W.screens()
            except SystemExit as e:
                said = str(e)
            t.ok("--since" in said, "without origin/main it says that it cannot compare", said)
            W.SINCE = first
            t.ok("web/app.js" in W.screens(), "and --since names the commit to compare with")
        finally:
            W.REPO, W.SINCE = keep, ""
    old = {"branch": "one", "answers": {"a": "b"}, "rounds": 2}
    t.ok(W.carried(old, "one", False) == ({"a": "b"}, 2) and W.carried(old, "two", False) == ({}, 0),
         "in a repo with one record, the answers of an earlier branch do not hide a new fault")
    t.ok(W.carried({"answers": {"a": "b"}, "rounds": 1}, "one", True) == ({"a": "b"}, 1), "MICE keeps one record per branch")
    tsx = ["import x from 'some-package'", '<h1 className="text-xl font-bold">Pick a frame</h1>']
    for label, lines, body, want in (
            ("a compiled page is known by its words", tsx, 'e("h1",{className:"text-xl",children:"Pick a frame"})', True),
            ("an old build with the same class names is noticed", tsx,
             'e("h1",{className:"text-xl font-bold",children:"Old title"})', False),
            ("one of two new texts is not enough", tsx + ["<p>Then smile</p>"], '"Pick a frame"', False),
            ("Thai that the build wrote as codes is read", ["<p>\u0e40\u0e25\u0e37\u0e2d\u0e01\u0e01\u0e23\u0e2d\u0e1a</p>"],
             '"' + "".join("\\u%04x" % ord(c) for c in "\u0e40\u0e25\u0e37\u0e2d\u0e01\u0e01\u0e23\u0e2d\u0e1a") + '"', True),
            ("code that only looks like a tag is not text", ["if (a > bcdefg && c < d) go('outline')"], "x", None),
            ("new lines without words are called not checked", ["const a = b + 1;"], "x", None)):
        t.ok(W.loaded_built("web/a.tsx", lines, [body]) is want, label)
    t.ok(W.loaded_built("web/a.module.css", ['.a { content: "Pick a frame" }'], ["x"]) is None,
         "styles of a compiled app are called not checked, not wrong")
    t.ok(W.record_path().is_relative_to(F.CODE / W.LOOKS), "MICE keeps its own records where they were")

    # this branch
    now = {f: d for f, (d, _) in W.screens(head="HEAD").items()}
    if now:
        base = W.git("merge-base", "origin/main", "HEAD").strip()
        files = W.git("diff", "--name-only", "--diff-filter=d", base, "HEAD", "--", W.LOOKS).splitlines()
        said = W.gap_all([W.load(F.CODE / f) for f in files], now)
        t.ok(not said, "this branch's web screens were looked at in real pictures", said)
