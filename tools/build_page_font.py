"""The hub's own signs: a page never asks Windows for a font that is not already there.

    python tools/build_page_font.py          rebuild shared/web/MICE-font.js (downloads the source fonts once)
    python tools/build_page_font.py --check  which signs on our pages the file does not have yet (QC runs this)

WHY (user 2026-12-04: "make it work and not slow"): a browser that has just started sometimes froze every hub
page 8-13 s (3 of 123 starts). Edge traces show one layout waiting for the browser's own font service while it
looks for a FALLBACK font: "Segoe UI Emoji" once, "Tahoma" (the Thai letters) three times. The main font is
never the one it waits for. So everything Segoe UI does not have - Thai, emoji, arrows, the five signs of the
language names - comes with the page, and there is no fallback left to look for.

A normal web font does not help: while it is loading the browser asks Windows for the fallback anyway (traced:
address, preload and data: address all did). The glyphs therefore travel inside a script that runs before the
page has any text; a FontFace made from bytes is ready at once.

Signs that are plain text by default (arrows, gear, play) are cut from a plain font, not from the emoji one, or
every arrow on a button would turn into a coloured picture. Only signs our pages use are in it.
"""
import argparse
import base64
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "shared" / "web" / "MICE-font.js"
CACHE = ROOT / ".local" / "fonts"
GOOGLE = "https://github.com/google/fonts/raw/ea38d571f5afd617cab890d5e86377c75ced3e99/ofl/"
OFL = "%s, SIL Open Font License 1.1 (openfontlicense.org); only the signs used here are kept."
# file in CACHE: (address, sha256, licence line)
SOURCES = {
    "twemoji.ttf": ("https://github.com/mozilla/twemoji-colr/releases/download/v0.7.0/Twemoji.Mozilla.ttf",
                    "6d90152ee0d29e82fe2a87793af5aa4b7ad13e6538360889e141e81ed299ee8e",
                    "Emoji: Twemoji, Copyright Twitter, Inc and other contributors, CC BY 4.0"
                    " (creativecommons.org/licenses/by/4.0); font by Mozilla (Apache 2.0); only the emoji used here are kept."),
    "thai.ttf": (GOOGLE + "notosansthailooped/NotoSansThaiLooped%5Bwdth,wght%5D.ttf",
                 "a6d220ea215bc2c4bfcd5c5efc4103e20302443f87f6dca7a9ce733a11f2cfbd",
                 OFL % "Thai: Noto Sans Thai Looped, Copyright The Noto Project Authors"),
    "signs.ttf": (GOOGLE + "notosanssymbols2/NotoSansSymbols2-Regular.ttf",
                  "7d5fb73b7ca67a6798101741f5d280a3d016a56a197afcd4199dbb57b4b82a21",
                  OFL % "Signs: Noto Sans Symbols 2, Copyright The Noto Project Authors"),
    "signs2.ttf": (GOOGLE + "notosanssymbols/NotoSansSymbols%5Bwght%5D.ttf",
                   "f7e7e04b4a24b6c78893d50cbfd2b2f6cae49617ab047bfef668d252adb128f7",
                   OFL % "Signs: Noto Sans Symbols, Copyright The Noto Project Authors"),
    "signs3.ttf": (GOOGLE + "notosansmath/NotoSansMath-Regular.ttf",
                   "3f495fe933c06786e4d5f6d86b8ee70b6753a68ee3b9d87528726de0f6e2c47d",
                   OFL % "Arrows: Noto Sans Math, Copyright The Noto Project Authors"),
    "names.otf": ("https://github.com/notofonts/noto-cjk/raw/Sans2.004/Sans/SubsetOTF/SC/NotoSansSC-Regular.otf",
                  "faa6c9df652116dde789d351359f3d7e5d2285a2b2a1f04a2d7244df706d5ea9",
                  OFL % "Language names: Noto Sans SC, Copyright Adobe"),
}
THAI = set(range(0x0E01, 0x0E3B)) | set(range(0x0E3F, 0x0E5C))
NAMES = {0x4E2D, 0x6587, 0x65E5, 0x672C, 0x8A9E, 0xFF0B}     # the language names, and the wide plus on our buttons
# What Windows' Segoe UI does not have, of the signs people put on pages: arrows, technical, shapes, dingbats.
SIGNS = [(0x2197, 0x2197), (0x21A9, 0x21AA), (0x21B0, 0x21FF), (0x2300, 0x23FF), (0x2514, 0x2514), (0x25A0, 0x25FF), (0x2600, 0x27FF),
         (0x2900, 0x2BFF)]
SEGOE_HAS = set(map(ord, "⌂■□▪▫▬▲►▼◄◊○●◘◙◦☺☻☼♀♂♠♣♥♦♪♫")) - {0x2302, 0x266A}
# Where people-facing text lives. Data: add a folder.
PAGES = ("shared/web", "main_python/web", "apps", "nong/main_python_set_nong/web", "config", "main_python", "firmware/config",
         "firmware/src/web")
SUFFIXES = (".html", ".js", ".json", ".css", ".py", ".h")
# Below U+1F000 only the signs Unicode draws as a picture by default (emoji-data.txt, Emoji_Presentation).
PICTURES = {0x231A, 0x231B, 0x23E9, 0x23EA, 0x23EB, 0x23EC, 0x23F0, 0x23F3, 0x2614, 0x2615, 0x267F, 0x2693, 0x26A1, 0x26AA,
            0x26AB, 0x26BD, 0x26BE, 0x26C4, 0x26C5, 0x26CE, 0x26D4, 0x26EA, 0x26F2, 0x26F3, 0x26F5, 0x26FA, 0x26FD, 0x2705,
            0x270A, 0x270B, 0x2728, 0x274C, 0x274E, 0x2753, 0x2754, 0x2755, 0x2757, 0x2795, 0x2796, 0x2797, 0x27B0, 0x27BF,
            0x2B1B, 0x2B1C, 0x2B50, 0x2B55} | set(range(0x2648, 0x2654))


def on_pages():
    got = set()
    for top in PAGES:
        for p in (ROOT / top).rglob("*"):
            if p.suffix in SUFFIXES and p != OUT and not {"vendor", "__pycache__", "reports", "patches"} & set(p.parts):
                got |= set(map(ord, p.read_text(encoding="utf-8", errors="ignore")))
    return got


def wanted():
    """(emoji, plain signs) written on our pages that the main font cannot draw."""
    got = on_pages()
    emoji = {c for c in got if 0x1F000 <= c < 0x1FB00 or c in PICTURES}
    signs = {c for c in got for a, b in SIGNS if a <= c <= b} - emoji - SEGOE_HAS
    return emoji, signs


def listed(word):
    m = re.search(r"^// %s: (.*)$" % word, OUT.read_text(encoding="utf-8"), re.M) if OUT.is_file() else None
    return {int(x, 16) for x in m.group(1).split()} if m else set()


def have():
    return listed("has")


def missing():
    """On a page, not in the file, and not known to be in none of the source fonts."""
    emoji, signs = wanted()
    return (emoji | signs | THAI | NAMES) - have() - listed("in no source font")


def source(name):
    url, sha, _ = SOURCES[name]
    f = CACHE / name
    if not f.is_file():
        f.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:
            f.write_bytes(r.read())
    if hashlib.sha256(f.read_bytes()).hexdigest() != sha:
        raise SystemExit("%s is not the file this was built from (%s)" % (f, url))
    return f


def cut(name, chars):
    """(woff2 bytes, the characters it has): the source font with only these."""
    from fontTools import subset
    from fontTools.varLib import instancer
    o = subset.Options()
    o.flavor, o.hinting, o.name_IDs, o.layout_features = "woff2", False, [], ["*"]
    o.drop_tables += ["FFTM", "MATH"]
    font = subset.load_font(str(source(name)), o)
    if "fvar" in font:          # Thai keeps its weights (400 to 700), nothing else varies
        axes = {a.axisTag for a in font["fvar"].axes}
        keep = {"wght": (400, 700)} if name == "thai.ttf" else {"wght": 400}
        font = instancer.instantiateVariableFont(font, dict({"wdth": 100} if "wdth" in axes else {}, **keep), inplace=True)
    got = set(chars) & set(font.getBestCmap())
    s = subset.Subsetter(o)
    s.populate(unicodes=got)
    s.subset(font)
    tmp = CACHE / (name + ".cut")
    subset.save_font(font, str(tmp), o)
    return tmp.read_bytes(), got


def ranges(chars):
    runs = []
    for c in sorted(chars):
        if runs and c == runs[-1][1] + 1:
            runs[-1][1] = c
        else:
            runs.append([c, c])
    return ",".join("U+%X" % a if a == b else "U+%X-%X" % (a, b) for a, b in runs)


def build():
    emoji, signs = wanted()
    faces, got = [], set()

    def face(family, name, chars, more="{}"):
        data, has = cut(name, chars)
        got.update(has)
        if has:
            faces.append((family, name, ranges(has), more, base64.b64encode(data).decode()))
        return set(chars) - has

    left = face("MICE Emoji", "twemoji.ttf", emoji)
    # Tahoma's line box and size (what Windows drew Thai with), so no button or line changes height.
    metrics = 'ascentOverride: "100%", descentOverride: "21%", lineGapOverride: "0%"'
    left |= face("MICE Thai", "thai.ttf", THAI, '{weight: "400 700", ' + metrics + ', sizeAdjust: "97%"}')
    for name in ("signs.ttf", "signs2.ttf", "signs3.ttf"):
        signs = face("MICE Signs", name, signs, "{" + metrics + "}") if signs else signs
    left |= signs | face("MICE Names", "names.otf", NAMES)
    hexes = " ".join("%X" % c for c in sorted(got))
    js = ["// GENERATED by tools/build_page_font.py - do not edit. Why it exists is written there."]
    js += ["// " + s[2] for s in SOURCES.values()]
    js += ["// has: " + hexes, ("// in no source font: " + " ".join("%X" % c for c in sorted(left))).rstrip(), """(function () {
  var lang = "";
  try { lang = (localStorage.getItem("MICE.lang") || localStorage.getItem("mice.lang")) || ""; } catch (e) { /* private mode */ }
  function add(family, range, more, data) {
    if (family === "MICE Names" && (lang === "zh" || lang === "ja")) return;   // those pages use the whole font anyway
    try {
      var s = atob(data), i = s.length, bytes = new Uint8Array(i);
      while (i--) bytes[i] = s.charCodeAt(i);
      more.unicodeRange = range;
      // From bytes, not from an address: ready before the page has any text to draw.
      document.fonts.add(new FontFace(family, bytes, more));
    } catch (e) { /* the browser's own fonts still draw the page */ }
  }"""]
    js += ['  add("%s", "%s", %s, "%s");' % (f, r, m, d) for f, _n, r, m, d in faces]
    js = "\n".join(js + ["})();", ""])
    OUT.write_bytes(js.encode("utf-8"))
    for f, n, _r, _m, d in faces:
        print("%-11s %-12s %5.1f KB" % (f, n, len(d) / 1024))
    print("wrote %s: %d signs, %d KB" % (OUT.relative_to(ROOT), len(got), len(js) // 1024))
    print("in no source font: " + " ".join("U+%X" % c for c in sorted(left)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    if ap.parse_args(argv).check:
        gone = missing()
        print("not in MICE-font.js: " + " ".join("U+%X" % c for c in sorted(gone)) if gone else "every sign is there")
        return 1 if gone else 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
