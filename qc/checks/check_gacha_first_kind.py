"""Adding the first prize kind from the empty Prize machines page saves it to the hub config and shows it in #gItem without a reload, and again after one."""
import json
import os
import tempfile
from pathlib import Path

import browser
import fake_serial
import qc as F

AREA = "hub"
TITLE = "Prize machines: first kind added on the empty page is saved and appears in #gItem without a reload, and after a reload"
SLOW = False

DRIVER = r"""
<iframe id="app" src="/app/gacha/" style="width:1280px;height:850px"></iframe>
<script>
function mark(k, v){ return qcMark('GFK~' + k + '=' + v); }
function sleep(ms){ return new Promise(r => setTimeout(r, ms)); }
window.addEventListener('load', async () => {
  try {
    const f = document.getElementById('app');
    const D = () => f.contentDocument;
    const findBtn = (text) => [...D().querySelectorAll('button')].find(b => b.textContent.trim() === text);
    if (!await qcWaitFor(() => {
      const d = D();
      const el = d && d.getElementById('gItem');
      return el && el.options.length > 0 && d.querySelector('#iTable tbody');
    }, 15000)) throw Error('gacha page did not draw');
    const gItem = () => D().getElementById('gItem');
    const opt = () => [...gItem().options].find(o => o.value === 'first-kind');
    const firstText = gItem().options[0] && gItem().options[0].textContent;
    if (!firstText.includes('no prize kinds yet')) throw Error('empty page did not say there are no prize kinds yet: ' + firstText);
    await mark('empty', firstText);
    findBtn('+ Kind').click();
    if (!await qcWaitFor(() => D().querySelectorAll('#iTable tbody tr').length > 0, 5000)) throw Error('no new kind row appeared after + Kind');
    const rows = D().querySelectorAll('#iTable tbody tr');
    const row = rows[rows.length - 1];
    row.querySelector('[data-k="id"]').value = 'first-kind';
    row.querySelector('[data-k="label"]').value = 'First Prize';
    findBtn('Save kinds').click();
    if (!await qcWaitFor(() => opt() && opt().textContent === 'First Prize', 15000)) throw Error('first kind did not appear in #gItem after Save kinds');
    await mark('added_without_reload', opt().value + '~' + opt().textContent);
    const reloaded = new Promise((res, rej) => {
      const timer = setTimeout(() => rej(Error('gacha iframe did not reload')), 15000);
      f.addEventListener('load', () => { clearTimeout(timer); res(); }, {once: true});
    });
    f.contentWindow.location.reload();
    await reloaded;
    if (!await qcWaitFor(() => opt() && opt().textContent === 'First Prize', 15000)) throw Error('first kind did not survive a reload in #gItem');
    await mark('persisted_after_reload', opt().value + '~' + opt().textContent);
  } catch (e) { await mark('error', String(e.message || e)); }
  await qcMark('done');
});
</script>
"""


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found")
    fake_serial.reset()
    with tempfile.TemporaryDirectory(prefix="mice_gacha_first_kind_") as folder:
        cfg = Path(folder) / "gacha.json"
        # Empty config: no prize kinds yet (one fake machine only so the page has
        # something to draw; the kinds list itself starts empty).
        cfg.write_text(json.dumps({"machines": [{"id": "g1", "dev": "usb:COM99:70", "label": "QC", "item": "first-kind"}],
                                   "items": {}, "event": {"open": True}}), encoding="utf-8")
        old = {k: os.environ.get(k) for k in ("MICE_GACHA_CONFIG", "MICE_GACHA_DATA")}
        os.environ["MICE_GACHA_CONFIG"] = str(cfg)
        os.environ["MICE_GACHA_DATA"] = str(Path(folder) / "data")
        try:
            base, _main = F.start_hub()
            browser.raw_page(DRIVER, base, seconds=60)
        finally:
            browser.kill()
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        got = dict(m[4:].split("=", 1) for m in fake_serial.qc_marks if m.startswith("GFK~") and "=" in m)
        t.ok("error" not in got and bool(got), "actual Gacha page runs", got)
        t.ok("no prize kinds yet" in got.get("empty", ""), "empty config shows #gItem saying there are no prize kinds yet", got)
        t.ok(got.get("added_without_reload") == "first-kind~First Prize",
             "new kind is a choice in #gItem without a reload of the page", got)
        t.ok(got.get("persisted_after_reload") == "first-kind~First Prize",
             "new kind is still a choice in #gItem after a reload", got)
        saved = json.loads(cfg.read_text(encoding="utf-8"))
        t.ok(saved.get("items", {}).get("first-kind", {}).get("label") == "First Prize",
             "the hub's config holds the first kind added on the page", saved.get("items"))
