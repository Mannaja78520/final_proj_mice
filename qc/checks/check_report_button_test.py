"""Hub problem report 403e7fcc2281: docs/report-button-test.md holds one expected line."""
import qc as F

AREA = "docs"
TITLE = "docs/report-button-test.md exists and says the send button works"
SLOW = False

TARGET = F.CODE / "docs" / "report-button-test.md"
EXPECTED = "the send button works."


def run(t):
    if not t.ok(TARGET.is_file(), "docs/report-button-test.md exists", str(TARGET)):
        return
    lines = TARGET.read_text(encoding="utf-8").splitlines()
    t.eq(lines, [EXPECTED], "docs/report-button-test.md holds the single expected line")
