"""The Hub's bundled Thai and emoji are usable before its first text."""
import browser
import fake_serial
import qc as F

AREA = "hub"
TITLE = "Hub home loads its bundled fonts before drawing text"


def run(t):
    base, _ = F.start_hub()
    code, html = F.get(base + "/")
    script = '<script src="/MICE-font.js"></script>'
    t.ok(code == 200 and script in html.split("</head>", 1)[0],
         "Hub home loads the bundled font in its head")
    if script not in html or not browser.available():
        return
    fake_serial.reset()
    probe = """<body class="page"><script>
    const stack = getComputedStyle(document.body).fontFamily;
    const expected = ["MICE Thai", "MICE Emoji", "MICE Signs"];
    const ready = expected.every(name => Array.from(document.fonts).some(
      font => font.family.replace(/"/g, "") === name && font.status === "loaded"));
    qcMark("FONTS " + (ready && expected.every(name => stack.includes(name)))); qcMark("done");
    </script>"""
    head = html.split("</head>", 1)[0]
    browser.raw_page(head + "</head>" + probe, base, seconds=15)
    t.ok("FONTS true" in browser.marks(fake_serial),
         "Thai, emoji and signs are loaded before first text", browser.marks(fake_serial))
