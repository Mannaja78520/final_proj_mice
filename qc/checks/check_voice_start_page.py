"""The Voice page waits for the helper, and a slow or failed start still answers.

startVoiceService() (apps/voice/app.js) disables #btnStartVoice while it
waits, and waitForHelper() polls /api/voice/helper: 'starting' for two
seconds, then stopped with a why text. Pressing Start twice must not start
the helper twice, and a second try that runs must clear the message.

No real helper may start here: MICE.Api.post and MICE.Api.get for
/api/voice/start and /api/voice/helper are replaced in the page with a
stand-in that reports starting, then stopped, then running.
"""
import browser
import fake_serial
import qc as F

AREA = "voice"
TITLE = "the Voice page starts the helper once, shows it starting, says why it stopped, and clears the message on a running retry"
SLOW = True

DRIVER = r"""<!doctype html><meta charset="utf-8">
<iframe id="v" src="/app/voice/"></iframe>
<script>
const mark = (k, v) => qcMark('VOICE~' + k + '=' + v);
window.addEventListener('load', async () => {
  try {
    const fr = document.getElementById('v');
    if (!await qcWaitFor(() => fr.contentWindow && fr.contentWindow.voiceApp
        && fr.contentDocument.getElementById('btnStartVoice')
        && fr.contentDocument.getElementById('downStat'), 15000))
      throw new Error('voice page did not load');
    const w = fr.contentWindow, d = fr.contentDocument;
    const btn = d.getElementById('btnStartVoice');
    const downStat = d.getElementById('downStat');
    const WHY = 'helper died: python missing';
    let startCalls = 0, getCalls = 0;
    w.MICE.Api = {
      post: async (path) => {
        if (path === '/api/voice/start') { startCalls++; return {ok: true, data: {}}; }
        return {ok: true, data: {}};
      },
      get: async (path) => {
        if (path === '/api/voice/helper') {
          getCalls++;
          if (startCalls >= 2) return {ok: true, data: {running: true}};
          if (getCalls <= 2) return {ok: true, data: {starting: true}};
          return {ok: true, data: {starting: false, why: WHY, tail: 'last helper line'}};
        }
        return {ok: true, data: {}};
      }
    };
    // First try: two presses, but only one start may reach the stand-in.
    btn.click(); btn.click();
    const disabledWhile = btn.disabled;
    await mark('disabled_while', disabledWhile ? 'true' : 'false');
    if (!await qcWaitFor(() => downStat.textContent.includes('starting the voice helper'), 5000))
      throw new Error('page did not show starting');
    await mark('starting_shown', 'true');
    if (!await qcWaitFor(() => downStat.textContent.includes(WHY) && !btn.disabled, 10000))
      throw new Error('failure did not show the why text or re-enable the button');
    await mark('why_shown', 'true');
    await mark('re_enabled', !btn.disabled ? 'true' : 'false');
    await mark('start_calls', String(startCalls));
    // Second try: the helper now runs, so the message must clear.
    btn.click();
    if (!await qcWaitFor(() => downStat.textContent === '' && !btn.disabled, 10000))
      throw new Error('running retry did not clear the message');
    await mark('second_clears', 'true');
    await mark('second_start_calls', String(startCalls));
  } catch (e) { await qcMark('VOICE~error=' + String(e)); }
  await qcMark('done');
});
</script>"""

def run(t):
    if not browser.available():
        t.give_up("headless Edge not found - install Edge or run --quick")
        return
    fake_serial.reset()
    base, _main = F.start_hub()
    browser.raw_page(DRIVER, base, seconds=30)

    got = {}
    for m in fake_serial.qc_marks:
        if m.startswith("VOICE~") and "=" in m:
            k, _, v = m[len("VOICE~"):].partition("=")
            got[k] = v
    if not t.ok(got, "the voice page reported back", repr(fake_serial.qc_marks[-3:])):
        return
    t.ok("error" not in got, "the voice page start journey completes", str(got))
    t.eq(got.get("disabled_while"), "true", "the Start button is disabled while it starts")
    t.eq(got.get("starting_shown"), "true", "the page shows that it is starting")
    t.eq(got.get("start_calls"), "1", "pressing the button twice starts the helper only once")
    t.eq(got.get("why_shown"), "true", "after the failure the page shows the why text")
    t.eq(got.get("re_enabled"), "true", "after the failure the button can be pressed again")
    t.eq(got.get("second_clears"), "true", "a second try that runs clears the message")
    t.eq(got.get("second_start_calls"), "2", "the second try starts the helper once more")
