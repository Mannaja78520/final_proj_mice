"""PR 801 shipped without these: long joint names wrap, and the Help search hint is short and translated."""
import json

import qc as F

AREA = "web"
TITLE = "joint names wrap and the Help search hint fits a phone, in all four languages"
SLOW = False


def run(t):
    def read(p):
        return (F.CODE / p).read_text(encoding="utf-8")

    rule = next(l for l in read("nong/main_python_set_nong/web/style.css").splitlines() if l.startswith(".jrow .jname{"))
    t.ok("overflow-wrap:anywhere" in rule and "nowrap" not in rule, "a long joint name wraps instead of being cut", rule)
    hint = 'Find help, e.g. "music"'
    for page in ("main_python/web/help.html", "main_python/web/help/index.template.html"):
        t.contains(read(page), 'placeholder="Find help, e.g. &quot;music&quot;"', "%s has the short hint" % page)
    for lang in ("th", "ja", "zh"):
        words = json.loads(read("shared/web/lang/help/%s.json" % lang))
        t.ok(hint in json.dumps(words, ensure_ascii=False).replace('\\"', '"'), "%s translates the hint" % lang)
