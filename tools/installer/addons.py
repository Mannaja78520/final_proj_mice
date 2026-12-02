"""Which optional add-ons (config/install_optional.json) get installed (user 2026-12-02: the step should ASK).

The person sees a short checklist, the add-ons this PC probably wants are already ticked, Enter takes them,
and after a short wait an unattended install carries on with the same ones. MICE_OPTIONAL / --optional says it
up front: all, none, or ids separated by commas. The answer is remembered, so a re-run does not ask again
(--ask-optional asks again)."""
import json
import re
from pathlib import Path


def loc(value, lang):
    """A string, or {"th": ..., "en": ...}: the person's language, else English, else whatever is there."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return value or ""


class AddonPicker:
    def __init__(self, groups, say, chooser, lang, cameras, gpu_vendor, saved_file, option="", ask_again=False, seconds=30):
        self.groups, self.say, self.chooser, self.lang = groups, say, chooser, lang
        self.cameras, self.gpu_vendor = cameras, gpu_vendor
        self.saved_file, self.option, self.ask_again, self.seconds = Path(saved_file), (option or "").strip().lower(), ask_again, seconds

    # ---- what is recommended -------------------------------------------------------------------------
    def recommended(self, g):
        """recommendWhen: {"camera": regex on a camera name} or {"gpuVendor": "nvidia"}; none means yes (config says "recommended": false to opt out)."""
        when = g.get("recommendWhen")
        if not when:
            return bool(g.get("recommended", True))
        if "camera" in when and any(re.search(when["camera"], c, re.I) for c in self.cameras):
            return True
        return "gpuVendor" in when and when["gpuVendor"] == self.gpu_vendor

    # ---- the answer ----------------------------------------------------------------------------------
    def choose(self):
        ids = [g["id"] for g in self.groups]
        if self.option:
            return self.pick_ids(self.option)
        saved = self.saved()
        if saved is not None and not self.ask_again:
            new = [g["id"] for g in self.groups if g["id"] not in saved["seen"] and self.recommended(g)]
            return [g for g in self.groups if g["id"] in saved["chosen"] or g["id"] in new]
        default = {i for i, g in enumerate(self.groups) if self.recommended(g)}
        if self.chooser is not None and self.chooser.interactive():
            self.show(default)
            default = self.chooser.checklist(len(self.groups), default, self.seconds)
        chosen = [self.groups[i] for i in sorted(default)]
        self.save(ids, [g["id"] for g in chosen])
        return chosen

    def pick_ids(self, text):
        if text == "all":
            return list(self.groups)
        if text in ("none", "no", "0"):
            return []
        want = {w.strip() for w in re.split(r"[,\s;]+", text) if w.strip()}
        return [g for g in self.groups if g["id"].lower() in want]

    def show(self, default):
        say = self.say
        say.say("addon_title")
        for i, g in enumerate(self.groups, 1):
            rec = say.text("addon_rec") if (i - 1) in default else ""
            say.raw("  %d. [%s] %s%s" % (i, "x" if (i - 1) in default else " ", loc(g.get("name", g["id"]), self.lang), rec))
            about = loc(g.get("about"), self.lang)
            if about:
                say.raw("        " + about)
        say.say("addon_how", seconds=self.seconds)

    # ---- remembered ---------------------------------------------------------------------------------
    def saved(self):
        try:
            d = json.loads(self.saved_file.read_text(encoding="utf-8"))
            return {"chosen": list(d["chosen"]), "seen": list(d.get("seen", d["chosen"]))}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def save(self, seen, chosen):
        self.saved_file.parent.mkdir(parents=True, exist_ok=True)
        self.saved_file.write_text(json.dumps({"chosen": chosen, "seen": seen}, indent=1), encoding="utf-8")
