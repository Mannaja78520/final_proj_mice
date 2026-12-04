"""A hub page draws its emoji without waiting for Windows.

User 2026-12-04: a browser that had just started froze every hub page 9-13 s now and then. An Edge trace
(docs/experiments/experiment-records.md) showed one layout waiting for "Segoe UI Emoji", the 13 MB Windows
font. Our emoji now travel in /mice-font.js as bytes (tools/build_page_font.py). Held here:
  * every emoji on our pages is in that file, so a new one does not bring the wait back;
  * every page that uses our look loads it in its head, before there is text;
  * the hub's /mice.css puts our emoji first, and the board's own copy (flash) does not;
  * in a real browser the font is ready BEFORE the page's first text. "Loading" is the same freeze: while a
    web font loads the browser asks Windows for the fallback.
"""
import importlib.util
import re

import browser
import qc as F

AREA = "hub"
TITLE = "a hub page brings its own emoji and never waits for the Windows emoji font"

LINK = re.compile(r'<link[^>]+href="/mice\.css"[^>]*>')


def run(t):
    spec = importlib.util.spec_from_file_location("emoji_font", str(F.CODE / "tools" / "build_page_font.py"))
    B = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(B)
    gone = B.missing()
    t.ok(len(B.have()) > 50 and not gone, "every emoji on our pages is in mice-font.js",
         "run python tools/build_page_font.py; missing " + " ".join("U+%X" % c for c in sorted(gone)))
    t.ok({0x2197, 0x2699, 0x25B6, 0x26A0} <= B.have(), "arrows, gear, play and warning signs ship with the page")

    late = []
    pages = [p for top in ("main_python/web", "apps", "nong/main_python_set_nong/web")
             for p in sorted((F.CODE / top).rglob("*.html"))]
    ours = 0
    for p in pages:
        text = p.read_text(encoding="utf-8", errors="ignore")
        link = LINK.search(text)
        if not link:
            continue
        ours += 1
        if not text[link.end():].lstrip().startswith('<script src="/mice-font.js"></script>'):
            late.append(p.relative_to(F.CODE).as_posix())
    t.ok(ours >= 15 and not late, "every page with our look loads the emoji right after the style, before any text",
         "%d pages; not in: %s" % (ours, ", ".join(late)))

    base, _main = F.start_hub()
    _c, css = F.get(base + "/mice.css")
    board = (F.CODE / "shared/web/mice.css").read_text(encoding="utf-8")
    t.ok('--sans:"MICE Thai","MICE Emoji","MICE Signs","MICE Names",' in css and "MICE Emoji" not in board,
         "the hub's style asks for our emoji first; the board's copy does not know them")
    if not browser.available():
        return
    import fake_serial
    fake_serial.reset()
    browser.raw_page("""<link rel="stylesheet" href="/mice.css"><script src="/mice-font.js"></script><script>
      const early = [...document.fonts].map(f => f.family.replace(/"/g, "") + ":" + f.status).join(",");
      addEventListener("load", async () => {
        await qcWaitFor(() => document.fonts.status === "loaded", 8000);
        qcMark("FONT " + early); qcMark("done");
      });</script><body>\U0001F4F8""", base, seconds=20)
    marks = [str(m) for m in fake_serial.qc_marks]
    t.ok(any("MICE Emoji:loaded" in m.replace("~", " ") for m in marks),
         "the emoji are ready before the page has its first text", str(marks[-3:]))
