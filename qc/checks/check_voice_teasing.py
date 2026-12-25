"""Prepared teasing lines: small talk only, the playful manner only."""
import sys

import qc as F

AREA = "tools"
TITLE = "teasing lines: small talk only, this voice's words, no repeat"

sys.path.insert(0, str(F.CODE / "apps" / "voice"))
import teasing                                        # noqa: E402
import speaker                                        # noqa: E402
import spoken_form                                    # noqa: E402
sys.path.insert(0, str(F.CODE / "main_python"))
import gestures                                       # noqa: E402
import registry                                       # noqa: E402


def run(t):
    data = teasing.table()
    t.ok(data.get("topics"), "the lines file is readable")
    for q in ("รหัสไวไฟคืออะไร", "หิวจัง ร้านอาหารอยู่ไหน", "ห้องน้ำไปทางไหน", "ช่วยด้วย เจ็บขา",
              "รบกวนถามหน่อย", "นี่หมายความว่าอะไร", "หิว แถวนี้มีอะไรกินบ้าง",
              "ที่นี่มีอะไรเล่นบ้าง", "หิว แนะนำของกินหน่อย",
              "ขอบคุณค่ะ ใครเป็นคนสร้างน้อง", "ขอบคุณ แล้วงานนี้จัดเพื่ออะไร",
              "ขอบคุณนะ เดี๋ยวเล่าเรื่องงานของเราให้ฟังต่อยาวๆ เลยดีกว่า"):
        t.eq(teasing.topic_of(q, data), None, "not small talk: " + q)
    t.eq((teasing.topic_of("น้องมีแฟนหรือยัง", data) or {}).get("id"), "partner", "small talk matches")
    # A misheard question must get "say it again", never a joke.
    src = (F.CODE / "apps" / "voice" / "service.py").read_text(encoding="utf-8")
    t.ok(0 < src.find('cfg.get("faqAskAgain"') < src.find("self.brain.teasing_line("),
         "ask-again is decided before a prepared line")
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
            t.ok(not any(w in line for w in ("หล่อ", "สวย", "อ้วน", "ผอม", "เตี้ย", "แก่", "หน้าตา", "ผิว", "ชุด")),
                 "never about looks", line)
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
    got = Old({"says": "x", "answer": {"wording": "mine"}}).style_choice("playful")[1]["answer"]
    t.ok(got.get("wording") == "mine" and got.get("lines"),
         "an older copy keeps its words and gets the new keys", got)
    moves = F.CODE / "config" / "gestures.json"
    lib = registry.load(moves)
    known = lib.get("gestures") or {}
    for topic in data["topics"]:
        move = str(topic.get("gesture") or "")
        t.ok(move in known, "%s: its gesture exists" % topic["id"], move)
    # the line's own gesture starts the answer, on a stand-in fit of the rig
    keys = [{"t": 400, "pose": [90] * 10}]
    fit = {"restDef": (lib.get("rest") or {}).get("keys"), "rest": {"keys": keys},
           "rig": {"home": [90] * 10}, "defs": {"shrug": known["shrug"].get("keys")},
           "gestures": {"shrug": {"keys": keys}}}
    got = gestures.plan(dict(lib, mirrorChance=0), fit, "อืม", "th", first="shrug", seed=1)
    t.eq([x["id"] for x in got.get("picks") or []][:1], ["shrug"],
         "the named gesture starts the answer")
    t.ok('out["gesture"] = move' in src, "a prepared line carries its gesture to the page")
    t.ok("spoken_form.spoken(" in (F.CODE / "apps" / "voice" / "speaker.py").read_text(encoding="utf-8"),
         "what is spoken goes through the written, said pairs")
    page = (F.CODE / "apps" / "voice" / "app.js").read_text(encoding="utf-8")
    t.ok("a.gesture)" in page and 'gesture: gesture || ""' in page, "the page forwards the gesture")
    t.ok('classList.contains("busy")) return' in page, "a busy try button ignores a second click")
    t.ok("prebuild: true}, q.t)" in page and "IntersectionObserver" in page,
         "samples are made ahead only once seen, and spend no allowance")
    got = Old({"says": "x", "answer": {}}).style_choice("playful")[1]
    t.eq(got.get("answer"), {}, "a character can switch it off")

    # น้อง MICE (2026-12-25): one self-word per voice, the written word said right.
    class Voice(speaker.Speaker):
        def __init__(self, gender):
            self.cfg, self.g = {}, gender

        def styles(self):
            return {"styles": {"playful": {"answer": {"pronounByGender": {"female": "หนู", "male": "ผม"}}}},
                    "default": "playful"}

        def style_choice(self, style=None):
            return "playful", self.styles()["styles"]["playful"]

        def voice_gender(self, lang):
            return self.g

        def answer_cfg(self):
            return {}

        def people(self):
            return {"agree": {"th": {"female": {"particle": "ค่ะ", "pronoun": "ดิฉัน"},
                                     "male": {"particle": "ครับ", "pronoun": "ผม"}}}}

    t.eq(Voice("female").manner_answer("th")[:2], ("ค่ะ", "หนู"), "a girl's voice says หนู")
    t.eq(Voice("male").manner_answer("th")[:2], ("ครับ", "ผม"), "a boy's voice says ผม")
    # English words said whole (user 2026-12-25: ชอบรวบคำที่เป็นภาษาอังกฤษ).
    # ไมซ์ never read back with the s of MICE, มายซ์ did (speech-to-text).
    for written, said in (("ผมน้อง MICE ครับ", "ผมน้องมายซ์ ครับ"), ("หนูชื่อน้อง ไมซ์ ค่ะ", "หนูชื่อน้อง มายซ์ ค่ะ"),
                          ("motor ร้อน", "มอเตอร์ ร้อน"), ("ไป photobooth กัน", "ไป โฟโต้บูธ กัน"),
                          ("ดู Photo Booth นะ", "ดู โฟโต้บูธ นะ"), ("เปิด Hub ค่ะ", "เปิด ฮับ ค่ะ"),
                          ("หุ่นยนต์เอไอ", "หุ่นยนต์ AI"), ("เปิดHubนะ", "เปิดฮับนะ"),
                          ("เครือข่ายเอไอเอส", "เครือข่ายเอไอเอส"), ("ร้านแอคเซสซอรี่", "ร้านแอคเซสซอรี่")):
        t.eq(spoken_form.spoken(written, "th"), said, "said whole: " + written)
    t.eq(spoken_form.spoken("MICEHUB", "th"), "MICEHUB", "a longer word is left alone")
    for topic in data["topics"]:
        t.ok(teasing.gesture_for(topic["match"][0], data), "%s: has a gesture" % topic["id"])
