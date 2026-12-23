"""A branch that changes a web screen carries a real, reviewed picture of it (user 2026-12-23, every AI).

check_web_skills proves that the lines were written. This one compares the record that tools/web_look.py wrote with
the files in the branch: a picture on phone and desktop, of the new code, that another AI looked at as a visitor.
"""
import sys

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
    t.ok(W.loaded(["<b>Save the robot now</b>"], "x <b>Save the  robot now</b> y"), "a new line that the browser got is found")
    t.ok(not W.loaded(["<b>Save the robot now</b>", "</div>"], "<div>old page</div>"), "an old copy of the page is noticed")
    t.ok(W.changed_lines("+// note\n- <!-- a -->\n+\n") == ([], []), "a comment is not a screen change")
    bad = [dict(good["shots"][0], overflow=True, errors=["console: 404"]), dict(good["shots"][1], blank=True)]
    t.ok(len(W.machine_problems(bad, ["a.css"])) == 4, "sideways scroll, empty picture, page error and old copy are problems")

    # the AI has to prove that it saw the pictures
    texts = {"p1-phone": "Welcome to Nong", "p1-desk": "Start the show"}
    yes = "SEEN p1-phone.png: Welcome to Nong\nSEEN p1-desk: Start the show\nVERDICT: FIX\n- p1-phone: small text\n"
    t.ok(W.read_review(yes, texts) == ("FIX", ["p1-phone: small text"], []), "a real look is read")
    t.ok(W.read_review(yes.replace("Start the show", "Nice modern page"), texts)[2] == ["p1-desk"],
         "text that is not in the picture is noticed")
    t.ok(W.read_review("VERDICT: GOOD\n", texts)[2] == list(texts), "a verdict without looking is noticed")
    t.ok(W.read_review(yes.split("- p1")[0], texts)[0] == "", "FIX without saying what is not a verdict")
    t.ok(W.reviewers("gemini")[0] != "gemini" and W.reviewers("gemini")[-1] == "gemini", "another vendor looks first")

    # this branch
    now = {f: d for f, (d, _) in W.screens(head="HEAD").items()}
    if now:
        base = W.git("merge-base", "origin/main", "HEAD").strip()
        files = W.git("diff", "--name-only", "--diff-filter=d", base, "HEAD", "--", W.LOOKS).splitlines()
        said = [W.gap(W.load(F.CODE / f), now) for f in files] or [W.gap({}, now)]
        t.ok("" in said, "this branch's web screens were looked at in real pictures", said[0])
