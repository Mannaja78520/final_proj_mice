"""Camera viewer details: relay tracking, identification, UI, and 4-lang parity.

Checks the non-hardware parts of showing who is using each camera when a user
clicks "In use right now: <N>" on the Cameras page.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

AREA = "camera"
TITLE = "camera viewer details track named viewers and expose clickable UI"

ROOT = Path(__file__).resolve().parents[2]
CAM_DIR = ROOT / "apps" / "camera"

REQUIRED_STRINGS = (
    "Cameras page live view",
    "Separate window",
    "Face recognition",
    "Virtual camera",
    "Photobooth camera view",
    "Taking a picture",
    "Web browser",
    "Other program",
    "Other viewer",
    "Nobody is watching right now.",
    "Active right now:",
    "Could not refresh who is using this camera.",
)

VIEWER_SCRIPT = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
global.window = {};
global.document = {
  addEventListener() {},
  createElement() {
    return {textContent: '', get innerHTML() {
      return this.textContent.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
    }};
  },
};
new Function(fs.readFileSync(process.argv[1], 'utf8'))();

const requests = [];
global.fetch = url => new Promise(resolve => requests.push({url, resolve}));
const response = (...cameras) => ({ok: true, json: async () => ({cameras})});
const node = () => ({
  attrs: {}, listeners: {},
  setAttribute(name, value) { this.attrs[name] = value; },
  addEventListener(name, fn) { this.listeners[name] = fn; },
  focus() { this.focused = true; },
});
const toggle = node(), panel = node(), count = node();
panel.hidden = true;
const controls = {
  'img.shot': {}, '.ph': {}, '.say': {}, '.shotbtn': {}, '[data-live]': {}, '.face': {},
  '.viewer-toggle': toggle, '.viewer-panel': panel, '.viewer-count': count,
};
const card = {querySelector: key => controls[key] || null, querySelectorAll: () => []};
const camera = {dev: 'pc:QC', viewers: 1, viewerList: [{kind: 'browser', detail: '192.0.2.10'}]};
window.cameraApp.bind(card, camera, true, false);

(async () => {
  const older = toggle.onclick();
  assert.equal(panel.hidden, false, 'opening the viewer toggle shows the panel');
  assert.equal(toggle.attrs['aria-expanded'], 'true');
  assert.match(panel.innerHTML, /class="viewer-detail pending"[^>]*>\(192\.0\.2\.10\)/,
    'the cached address is pending while refresh is in flight');
  await toggle.onclick();
  assert.equal(panel.hidden, true, 'clicking again closes the panel');
  assert.equal(toggle.attrs['aria-expanded'], 'false');
  const newer = toggle.onclick();
  assert.deepEqual(requests.map(r => r.url), ['/api/cameras', '/api/cameras'],
    'each opening refreshes the roster, while closing sends no request');

  const detail = '<b>Viewer & name</b>';
  const latest = [{kind: 'browser', detail}, {kind: 'faces'}];
  requests[1].resolve(response({dev: 'pc:another', viewers: 0},
    {dev: camera.dev, viewers: 2, viewerList: latest}));
  await newer;
  assert.equal(count.textContent, '2', 'a valid refresh updates the viewer count');
  assert.match(panel.innerHTML, /Face recognition/, 'the matching camera roster is rendered');
  assert.match(panel.innerHTML, /class="viewer-detail"[^>]*>\(&lt;b&gt;Viewer &amp; name&lt;\/b&gt;\)/,
    'the fresh detail is visible as escaped text');
  assert.ok(!panel.innerHTML.includes(detail), 'the raw detail is never emitted as HTML');
  const latestHTML = panel.innerHTML;

  requests[0].resolve(response({dev: camera.dev, viewers: 1, viewerList: [{kind: 'live'}]}));
  await older;
  assert.equal(panel.innerHTML, latestHTML, 'an older response cannot overwrite the visible roster');
  assert.equal(count.textContent, '2', 'an older response cannot overwrite the count');
  assert.deepEqual(camera.viewerList, latest, 'an older response cannot overwrite cached viewers');

  await toggle.onclick();
  const denied = toggle.onclick();
  assert.match(panel.innerHTML, /class="viewer-detail pending"[^>]*>\(&lt;b&gt;Viewer/,
    'reopening hides the last successful detail while authorization is rechecked');
  assert.equal(requests[2].url, '/api/cameras');
  requests[2].resolve({ok: false, status: 401});
  await denied;
  assert.match(panel.innerHTML, /Could not refresh who is using this camera\./);
  assert.doesNotMatch(panel.innerHTML, /viewer-detail|Viewer &amp; name/,
    'a failed refresh leaves no address in the page');
  assert.ok(camera.viewerList.every(v => !v.detail), 'and none in the cached list');
  panel.listeners.keydown({key: 'Escape'});
  assert.equal(panel.hidden, true, 'Escape closes the panel');
  assert.equal(toggle.attrs['aria-expanded'], 'false');
  assert.equal(toggle.focused, true, 'Escape returns focus to the viewer toggle');

  camera.viewerList = [{kind: 'browser', detail: '192.0.2.10'}];
  const shut = toggle.onclick();
  await toggle.onclick();
  requests[3].resolve({ok: false, status: 401});
  await shut;
  assert.ok(camera.viewerList.every(v => !v.detail), 'a failure after closing still forgets addresses');
  assert.doesNotMatch(panel.innerHTML, /192\.0\.2\.10/);

  const early = toggle.onclick();
  window.cameraApp.authGen = 1;   // what the logout handler does
  requests[4].resolve(response({dev: camera.dev, viewers: 1,
    viewerList: [{kind: 'browser', detail: '192.0.2.10'}]}));
  await early;
  assert.doesNotMatch(panel.innerHTML, /192\.0\.2\.10/, 'an answer asked before logout is dropped');
  assert.ok(camera.viewerList.every(v => !v.detail));
  await toggle.onclick();
  console.log('viewer panel checked');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def _check_viewer_panel(t):
    node = shutil.which("node")
    if not node:
        t.ok(True, "node not installed: camera viewer panel behavior not run", "")
        return
    result = subprocess.run([node, "-e", VIEWER_SCRIPT, str(CAM_DIR / "app.js")],
                            capture_output=True, text=True, encoding="utf-8", timeout=60,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(result.returncode == 0 and result.stdout.strip() == "viewer panel checked",
         "CameraApp refreshes viewer details safely and closes on Escape",
         result.stderr.strip()[:1500] or "Node exited before completing the viewer checks")


def _fake_handler(referer="", ua="", host="127.0.0.1"):
    headers = {}
    if referer:
        headers["Referer"] = referer
    if ua:
        headers["User-Agent"] = ua
    return SimpleNamespace(headers=headers, client_address=(host, 12345))


def run(t):
    import sys

    if str(CAM_DIR) not in sys.path:
        sys.path.insert(0, str(CAM_DIR))

    for extra in (ROOT / "main_python", ROOT / "apps" / "faces"):
        if str(extra) not in sys.path:
            sys.path.append(str(extra))

    import cam_relay
    import cam_stream
    import cam_web

    # 1. CamRelay tracks named viewers and supports zero-arg join()/leave().
    relay = cam_relay.CamRelay("127.0.0.1:0")
    # Prevent spawning a background puller thread against a dummy address.
    class _DummyThread:
        def is_alive(self):
            return True

    relay.thread = _DummyThread()
    tok1 = relay.join(who="live")
    tok2 = relay.join(who="program", detail="Python")
    relay.join()  # zero-arg backward compatibility
    listed = relay.viewer_list()
    t.ok(relay.viewers == 3 and len(listed) == 3, "relay tracks 3 viewers", str(listed))
    kinds = [e["kind"] for e in listed]
    t.ok("live" in kinds and "program" in kinds and "other" in kinds, "relay keeps viewer kinds", str(kinds))
    t.ok(any(e["detail"] == "Python" for e in listed), "relay keeps viewer detail", str(listed))

    relay.leave(tok2)
    t.ok(relay.viewers == 2 and all(e["kind"] != "program" for e in relay.viewer_list()),
         "leave(token) removes exact entry", str(relay.viewer_list()))
    relay.leave(tok2)
    t.ok(relay.viewers == 2 and len(relay.viewer_list()) == 2,
         "leaving twice does not remove another viewer", str(relay.viewer_list()))
    relay.leave(tok1)
    relay.leave()
    t.ok(relay.viewers == 0 and relay.viewer_list() == [], "relay clears entries at zero", str(relay.viewer_list()))

    # 2. FaceStreamChannel merges into PcCamRelay.viewer_list().
    pc = cam_relay.PcCamRelay("pc:Test", run=[], face_stream="face")
    pc.thread = _DummyThread()
    pc_tok = pc.join(who="virtual")
    face_tok = pc.face_channel.join(who="faces")
    merged = pc.viewer_list()
    t.ok(pc.total_viewers() == 2 and {e["kind"] for e in merged} == {"virtual", "faces"},
         "PcCamRelay merges face_channel viewers", str(merged))
    pc.face_channel.leave(face_tok)
    pc.leave(pc_tok)
    t.ok(pc.total_viewers() == 0 and pc.viewer_list() == [], "PcCamRelay clears both channels", str(pc.viewer_list()))

    # 3. WebCamRelay tracks named viewers without spawning a thread.
    w = cam_web.WebCamRelay("abc123", "Desk")
    wtok = w.join(who="window")
    t.ok(w.viewers == 1 and w.viewer_list() and w.viewer_list()[0]["kind"] == "window",
         "WebCamRelay tracks viewer", str(w.viewer_list()))
    w.leave(wtok)
    t.ok(w.viewers == 0 and w.viewer_list() == [], "WebCamRelay clears viewer", str(w.viewer_list()))

    # 4. identify_viewer() classifies query params, referers, user agents, and remote IPs.
    cases = [
        (_fake_handler(), {"who": ["live"]}, False, ("live", "")),
        (_fake_handler(), {"who": ["window"]}, False, ("window", "")),
        (_fake_handler(), {"stream": ["face"]}, False, ("faces", "")),
        (_fake_handler(), {}, True, ("snapshot", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/camera/watch.html?dev=pc:A"), {}, False, ("window", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/camera/index.html"), {}, False, ("live", "")),
        (_fake_handler(referer="http://127.0.0.1:8080/app/faces/index.html"), {}, False, ("faces", "")),
        (_fake_handler(referer="http://127.0.0.1:8121/"), {}, False, ("photobooth", "")),
        (_fake_handler(referer="http://127.0.0.1:8131/"), {}, False, ("photobooth", "")),
        (_fake_handler(ua="Python-urllib/3.12"), {}, False, ("program", "Python")),
        (_fake_handler(ua="Lavf/60.3.100"), {}, False, ("program", "FFmpeg")),
        (_fake_handler(ua="Mozilla/5.0 Chrome/120.0", host="192.168.1.25"), {}, False, ("browser", "192.168.1.25")),
    ]
    for handler, q, snap, expected in cases:
        got = cam_stream.identify_viewer(handler, q, snapshot=snap)
        t.ok(got == expected, "identify_viewer %s -> %s" % (q or handler.headers, expected), str(got))

    # 4b. The viewer's address is only for this PC or a logged-in person.
    import hub_api_cameras
    row = {"dev": "pc:A", "viewerList": [{"kind": "browser", "detail": "192.168.1.25"}]}
    real = hub_api_cameras._hub, hub_api_cameras.cameras
    try:
        hub_api_cameras.cameras = lambda: [json.loads(json.dumps(row))]
        for local, login, seen in ((False, False, ""), (False, True, "192.168.1.25"),
                                   (True, False, "192.168.1.25")):
            hub_api_cameras._hub = SimpleNamespace(is_self=lambda ip: local)
            sent = []
            handler = hub_api_cameras.CamerasRoutes()
            handler.client_address, handler.logged_in = ("10.0.0.9", 1), lambda: login
            handler.send_json = sent.append
            handler.api_cameras("GET", "/api/cameras", {})
            got = sent[0]["cameras"][0]["viewerList"][0]["detail"] if sent else None
            t.eq(got, seen, "GET /api/cameras address, this PC=%s login=%s" % (local, login))
    finally:
        hub_api_cameras._hub, hub_api_cameras.cameras = real

    # 4d. The face watcher names itself, also with its own face stream off.
    import look
    path = look.watcher_path(look.stream_path("pc:A"))
    from urllib.parse import parse_qs, urlparse
    got = cam_stream.identify_viewer(_fake_handler(ua="Python-urllib/3.12"),
                                     parse_qs(urlparse(path).query))
    t.eq(got, ("faces", ""), "the face watcher is listed as face recognition")

    # 4c. A caller without a token removes an unnamed viewer, not a named one.
    named = cam_relay.FaceStreamChannel.__new__(cam_relay.FaceStreamChannel)
    named.viewers, named._viewer_entries = 1, {1: {"kind": "live"}, 2: {"kind": "other"}}
    cam_relay.CamRelay._remove_viewer_locked(named)
    t.ok(list(named._viewer_entries) == [1], "tokenless leave keeps the named viewer",
         str(named._viewer_entries))

    # 5. Frontend markup, viewer interactions and who= params.
    app_js = (CAM_DIR / "app.js").read_text(encoding="utf-8")
    t.ok('class="viewer-toggle"' in app_js and 'aria-expanded="false"' in app_js,
         "app.js has clickable viewer toggle")
    t.ok('class="viewer-panel' in app_js and "_renderViewerPanel" in app_js,
         "app.js has viewer details panel")
    t.ok("who=live" in app_js and "who=snapshot" in app_js,
         "app.js tags live and snapshot")

    watch_html = (CAM_DIR / "watch.html").read_text(encoding="utf-8")
    t.ok("who=window" in watch_html, "watch.html tags window")

    t.ok("img.hidden = true" in watch_html and "else { img.hidden = true; pageLink(" in watch_html,
         "watch.html shows no broken picture and links back when no camera is chosen or answering")
    help_th = (CAM_DIR / "help" / "th.html").read_text(encoding="utf-8")
    t.ok(not any(w in help_th for w in ("Add a camera", "Look again", "Settings")),
         "the Thai camera guide names the buttons as the Thai page shows them")

    style_css = (CAM_DIR / "style.css").read_text(encoding="utf-8")
    t.ok(".viewer-toggle" in style_css and ".viewer-panel" in style_css,
         "style.css styles viewer toggle and panel")
    t.ok(bool(re.search(r"\.viewer-detail\.pending\s*\{[^}]*\bvisibility:\s*hidden\s*[;}]", style_css)),
         "style.css hides pending viewer details")
    _check_viewer_panel(t)

    # 6. Camera translations are layered over the shared language pack.
    for lang in ("th", "ja", "zh"):
        filename = f"{lang}.json"
        shared = json.loads((ROOT / "shared" / "web" / "lang" / filename).read_text(encoding="utf-8"))
        camera = json.loads((CAM_DIR / "lang" / filename).read_text(encoding="utf-8"))
        strings = {**(shared.get("strings") or {}), **(camera.get("strings") or {})}
        missing = [s for s in REQUIRED_STRINGS if not strings.get(s)]
        t.ok(not missing, f"effective {lang} language pack has all viewer strings", str(missing))
