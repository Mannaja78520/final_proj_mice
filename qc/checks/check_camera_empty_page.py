"""The Cameras page when no camera answers: waiting, failure, then one camera.

Load() asks for the camera list at GET /api/cameras. The driver replaces the
iframe's window.fetch for that address only (other addresses go on as before),
so no real camera is opened: the first answer is delayed 1.5 seconds and has an
empty list, the next answer fails with HTTP 500, and the next has one camera.
"""
import browser
import fake_serial
import qc as F

AREA = "camera"
TITLE = "camera page shows waiting, empty, failure and one camera states"

DRIVER = r"""<!doctype html><meta charset="utf-8">
<script>
const mark = (k, v) => qcMark('CAMEMPTY~' + k + '=' + Boolean(v));
window.addEventListener('load', async () => {
  try {
    const f = document.createElement('iframe');
    document.body.appendChild(f);
    f.src = '/app/camera/';
    if (!await qcWaitFor(() => f.contentWindow && f.contentWindow.cameraApp
        && f.contentWindow.cameraApp.loadGeneration, 10000))
      throw new Error('camera app did not start');
    const w = f.contentWindow;
    const orig = w.fetch.bind(w);
    // load() asks for the camera list at '/api/cameras'; stand in for that
    // address only, and let every other address go on as before. Every search
    // gets the current answer, so an extra search by the page changes nothing.
    const answers = [
      async () => { await new Promise(r => setTimeout(r, 1500));
        return {ok: true, status: 200, json: async () => ({cameras: []})} },
      async () => ({ok: false, status: 500, json: async () => ({})}),
      async () => ({ok: true, status: 200, json: async () => ({
        cameras: [{dev: 'pc:QC', name: 'Test Cam', kind: 'usb', viewers: 0, viewerList: []}]})}),
    ];
    w.fetch = async (url, opts) => {
      if (String(url) === '/api/cameras') {
        return answers[0]();
      }
      if (String(url) === '/api/cameras/virtual')
        return {ok: true, status: 200, json: async () => ({})};
      return orig(url, opts);
    };
    w.cameraApp.load(false);
    const d = f.contentDocument;
    const looking = d.getElementById('looking');
    const none = d.getElementById('none');
    const stat = d.getElementById('stat');
    const cams = d.getElementById('cams');
    const lookAgain = () => {
      const btn = [...d.querySelectorAll('button')].find(b => b.textContent.includes('Look again'));
      if (!btn) throw new Error('Look again button not found');
      btn.click();
    };
    // 1. First answer delayed 1.5s with an empty list.
    if (!await qcWaitFor(() => !looking.hidden && none.hidden, 5000))
      throw new Error('waiting state not shown');
    await mark('while_waiting', !looking.hidden && none.hidden);
    if (!await qcWaitFor(() => looking.hidden && !none.hidden, 10000))
      throw new Error('empty state not shown');
    await mark('empty_done', looking.hidden && !none.hidden);
    // 2. Next answer fails (HTTP 500).
    answers.shift();
    lookAgain();
    if (!await qcWaitFor(() => stat.textContent.includes('Could not look for cameras')
        && stat.textContent.includes('Press Look again') && none.hidden, 10000))
      throw new Error('failure state not shown');
    await mark('failure_shown', stat.textContent.includes('Could not look for cameras')
        && stat.textContent.includes('Press Look again') && none.hidden);
    // 3. Next answer has one camera.
    answers.shift();
    lookAgain();
    if (!await qcWaitFor(() => cams.children.length === 1 && none.hidden
        && stat.textContent.includes('1'), 10000))
      throw new Error('one camera state not shown');
    await mark('one_camera', cams.children.length === 1 && none.hidden
        && stat.textContent.includes('1'));
  } catch (e) {
    await qcMark('CAMEMPTY~error=' + String(e));
  }
  await qcMark('done');
});
</script>"""


def run(t):
    if not browser.available():
        t.give_up("headless browser not found")
        return
    fake_serial.reset()
    base, _main = F.start_hub()
    try:
        browser.raw_page(DRIVER, base, seconds=30)
        got = {}
        for mark_ in fake_serial.qc_marks:
            if mark_.startswith("CAMEMPTY~") and "=" in mark_:
                key, value = mark_[len("CAMEMPTY~"):].split("=", 1)
                got[key] = value
        t.ok("error" not in got, "camera empty page driver completes", str(got))
        for key in ("while_waiting", "empty_done", "failure_shown", "one_camera"):
            t.eq(got.get(key), "true", "real browser: " + key)
    finally:
        browser.kill()
