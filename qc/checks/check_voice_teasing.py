"""Prepared teasing lines: small talk only, the playful manner only."""
import sys

import qc as F

AREA = "tools"
TITLE = "teasing lines: small talk only, this voice's words, no repeat"

sys.path.insert(0, str(F.CODE / "apps" / "voice"))
import teasing                                        # noqa: E402
import speaker                                        # noqa: E402


def run(t):
    data = teasing.table()
    t.ok(data.get("topics"), "the lines file is readable")
    for q in ("รหัสไวไฟคืออะไร", "หิวจัง ร้านอาหารอยู่ไหน", "ห้องน้ำไปทางไหน", "ช่วยด้วย เจ็บขา",
              "รบกวนถามหน่อย", "นี่หมายความว่าอะไร"):
        t.eq(teasing.topic_of(q, data), None, "not small talk: " + q)
    t.eq((teasing.topic_of("น้องมีแฟนหรือยัง", data) or {}).get("id"), "partner", "small talk matches")
    last = {}
    for topic in data["topics"]:
        for me, end in (("ดิฉัน", "ค่ะ"), ("ผม", "ครับ")):
            before = ""
            for _ in range(8):
                got = teasing.line_for(topic, me, end, last=last)
                t.ok(got and "{" not in got and got != before, "%s: whole and new" % topic["id"], got)
                t.ok(end != "ครับ" or ("ค่ะ" not in got and "คะ" not in got), "a man's voice never says ค่ะ", got)
                before = got
        for line in topic["lines"]:
            t.ok("ครับ" not in line and "ค่ะ" not in line and "หนู" not in line,
                 "endings come from the voice, not the line", line)
    partner = teasing.topic_of("มีแฟนไหม", data)
    named = teasing.line_for(partner, "ดิฉัน", "ค่ะ", name="คุณต้น", choose=lambda x: x[0])
    t.ok("คุณต้น" in named, "a registered name is said", named)
    plain = teasing.line_for(partner, "ดิฉัน", "ค่ะ", choose=lambda x: x[0])
    t.ok("คุณ" not in plain and "  " not in plain, "no name, no gap", plain)

    # A character's copy of the styles made before `answer` existed.
    class Old(speaker.Speaker):
        def __init__(self, entry):
            self.entry = entry

        def styles(self):
            return {"styles": {"playful": self.entry}}

        def _m(self):
            return type("M", (), {"CODE": F.CODE})

    got = Old({"says": "x"}).style_choice("playful")[1]
    t.ok((got.get("answer") or {}).get("lines"), "an old copy still gets the shipped answer block", got)
    got = Old({"says": "x", "answer": {}}).style_choice("playful")[1]
    t.eq(got.get("answer"), {}, "a character can switch it off")
