"use strict";

// Every camera on one page (user 2026-11-23). The list comes from the hub
// (GET /api/cameras: boards, this PC's webcams, cameras people added); a camera
// is watched through /api/dev/cam.stream?dev=<dev>, the same URL for all of
// them, so the face app and the watch window read exactly what this page reads.
class CameraApp extends (window.MICE && window.MICE.App ? window.MICE.App : Object) {
  constructor() {
    super("camera");
    this.$ = id => document.getElementById(id);
    this.esc = s => {
      const d = document.createElement('div');
      d.textContent = s == null ? '' : String(s);
      return d.innerHTML;
    };
    this.cams = [];
    this.kinds = [];
    this.seen = new Set();
    this.vcam = {available: false, active: false, dev: '', device: '', missing_reason: ''};
    this.KIND_WORDS = {esp32: 'Camera board', usb: 'USB camera on this PC',
                       link: 'Network camera', demo: 'Demo camera', web: 'Another device'};
    this.VIEWER_WORDS = {live: 'Cameras page live view', window: 'Separate window',
                         faces: 'Face recognition', virtual: 'Virtual camera',
                         photobooth: 'Photobooth camera view', snapshot: 'Taking a picture',
                         browser: 'Web browser', program: 'Other program',
                         other: 'Other viewer'};
  }

  init() {
    this.load(false);
    this.loadKinds();
    if (window.MICELogin) {
      window.MICELogin.mount(this.$('loginHere'));
    }
    fetch('/api/cameras/web').then(r => r.json()).then(d => {
      // the words are there from the start and the address has its own line, so
      // nothing below moves when it arrives; a hub without HTTPS takes them away
      if (!d.url) this.$('otherDevice').hidden = true;
      else this.$('otherLink').textContent = this.$('otherLink').href = d.url;
    }).catch(() => { this.$('otherDevice').hidden = true; });
    const gone = e => {
      if (e.detail && e.detail.authed) document.querySelectorAll('.need-login').forEach(n => n.remove());
      else if (e.detail) {   // logged out: no viewer address stays in this tab
        this.authGen = (this.authGen || 0) + 1;   // drop answers asked before this
        (this.cams || []).forEach(c => (c.viewerList || []).forEach(v => { delete v.detail; }));
        document.querySelectorAll('.viewer-detail').forEach(n => n.remove());
      }
    };
    document.addEventListener('mice-auth', gone);
    document.addEventListener('mice-login', gone);
    this.$('addKind').onchange = () => this.showKind();
  }

  // Which kinds can be added comes from config/cameras.json, through the hub.
  async loadKinds() {
    try {
      const data = await (await fetch('/api/cameras/kinds')).json();
      this.kinds = data.kinds || [];
    } catch (_) { this.kinds = []; }
    const sel = this.$('addKind');
    sel.innerHTML = this.kinds.map(k =>
      `<option value="${this.esc(k.kind)}">${this.esc(k.label)}</option>`).join('');
    this.showKind();
  }

  showKind() {
    const k = this.kinds.find(x => x.kind === this.$('addKind').value) || {};
    this.$('addLinkRow').hidden = k.needs !== 'value';
    this.$('addHint').textContent = k.hint || '';
  }

  toggleAdd() {
    const box = this.$('addBox');
    box.hidden = !box.hidden;
  }

  async add() {
    const say = this.$('addSay');
    const body = {kind: this.$('addKind').value, name: this.$('addName').value,
                  value: this.$('addLink').value};
    say.textContent = 'adding…';
    try {
      const r = await fetch('/api/cameras/add', {method: 'POST', body: JSON.stringify(body)});
      const d = await r.json().catch(() => ({}));
      if (r.status === 401) { say.textContent = 'Log in first (the box at the top), then add the camera'; return; }
      if (!r.ok || d.ok === false) { say.textContent = d.error || 'the camera could not be added'; return; }
      say.textContent = 'added';
      this.$('addName').value = '';
      this.$('addLink').value = '';
      this.load(false);
    } catch (_) { say.textContent = 'the hub did not answer'; }
  }

  // Say "log in first" right where the person clicked: the card's status line
  // is far from the tick and the login box is off the screen (user 2026-12-24).
  needLogin(at, words) {
    const card = at.closest('.cam') || at.parentNode;
    card.querySelectorAll('.need-login').forEach(n => n.remove());
    const box = document.createElement('div');
    box.className = 'need-login';
    box.setAttribute('role', 'alert');
    const text = document.createElement('span');
    text.textContent = words;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = 'Log in';
    btn.onclick = () => {
      const login = this.$('loginHere');
      login.classList.remove('mlfold');
      login.scrollIntoView({block: 'center'});
      const focus = () => { const f = login.querySelector('.mlUser') || login.querySelector('.mlPass'); if (f) f.focus(); };
      const fresh = window.MICELogin && window.MICELogin.refresh();
      if (fresh) fresh.then(focus); else focus();
    };
    // The session can end while the page still says "logged in": ask again,
    // so the box at the top shows its fields.
    if (window.MICELogin) window.MICELogin.refresh();
    box.append(text, btn);
    (at.closest('label') || at).after(box);
  }

  async load(force) {
    const generation = this.loadGeneration = (this.loadGeneration || 0) + 1;
    this.$('stat').textContent = 'looking…';
    const gen = this.authGen;
    let data = null;
    try {
      if (force) await fetch('/api/scan?force=1');
      const [r, vr] = await Promise.all([
        fetch('/api/cameras'),
        fetch('/api/cameras/virtual').catch(() => null),
      ]);
      data = await r.json();
      if (!r.ok || data.ok === false || !Array.isArray(data.cameras)) data = null;
      if (vr && vr.ok) {
        const vd = await vr.json().catch(() => null);
        if (vd && vd.ok !== false) this.vcam = vd;
      }
    } catch (_) { data = null; }
    if (generation !== this.loadGeneration) return;
    this.$('looking').hidden = true;     // the first answer, good or bad, ends the waiting message
    if (data) {
      if (gen !== this.authGen) {   // logged out while asking: keep no viewer address
        data.cameras.forEach(c => (c.viewerList || []).forEach(v => { delete v.detail; }));
      }
      this.cams = data.cameras;
      this.render();
      this.showPeople();
      if (!this.peopleTimer) this.peopleTimer = setInterval(() => this.showPeople(), 5000);
    } else {
      this.$('none').hidden = true;
      this.$('stat').textContent = 'Could not look for cameras. What is shown may be old. Press Look again to try again.';
    }
  }

  render() {
    const box = this.$('cams');
    // A camera that is being watched keeps its card: redrawing it would cut its picture.
    const live = new Set();
    box.querySelectorAll('input[type=checkbox][data-live]:checked').forEach(c => live.add(c.dataset.dev));
    box.innerHTML = '';
    this.$('none').hidden = this.cams.length > 0;
    this.$('stat').innerHTML = this.cams.length ? ('<span>Cameras found:</span> ' + this.cams.length) : '';
    // Live view starts by itself for a camera left on (user 2026-12-23); after
    // that the tick on screen decides until the page is closed.
    this.cams.forEach(c => box.appendChild(this.createCard(c,
      live.has(c.dev) || (c.keepLive && !this.seen.has(c.dev)))));
    this.cams.forEach(c => this.seen.add(c.dev));
  }

  createCard(c, wasLive) {
    const d = document.createElement('div');
    d.className = 'card cam';
    const live = c.live !== false;
    const dev = c.dev, enc = encodeURIComponent(dev);
    const kind = this.KIND_WORDS[c.kind] || c.kind;
    const streamUrl = location.origin + '/api/dev/cam.stream?dev=' + enc;
    const watching = c.viewers ? c.viewers + ' watching' : '';
    d.innerHTML =
      `<h2><span data-user-text>${this.esc(c.name)}</span> <span class="kind">${this.esc(kind)}</span></h2>` +
      `<div class="shotbox"><img class="shot" hidden alt="the view from ${this.esc(c.name)}">` +
      `<div class="ph shot">No picture yet. Tick “live view” or press “Take a picture”.</div></div>` +
      `<div class="row" style="margin-top:var(--sp-2)">` +
        `<label><input type="checkbox" data-live="1" data-dev="${this.esc(dev)}"> live view</label>` +
        `<button class="shotbtn">📷 Take a picture</button>` +
        `<a href="watch.html?dev=${enc}&name=${encodeURIComponent(c.name)}" target="_blank" rel="noopener">🪟 Open in its own window</a>` +
      `</div>` +
      `<div class="row">` +
        `<label><input type="checkbox" class="face"> Recognise faces with this camera</label>` +
        (live ? `<label class="vcam-lbl"><input type="checkbox" class="vcam"> Share as virtual camera (Discord / Zoom / Teams / OBS)</label>` : '') +
        (c.kind === 'esp32' ? `<a href="/mod?dev=${enc}">settings</a>` : '') +
        (c.kind !== 'esp32' && c.kind !== 'web' ? `<label>How is it mounted? <select class="turn">` +
          `<option value="0">Straight</option><option value="90">On its side (turn the picture right)</option>` +
          `<option value="270">On its side (turn the picture left)</option><option value="180">Upside down</option></select></label>` +
          `<label><input type="checkbox" class="mirror"> Mirror the picture (left and right swapped)</label>` : '') +
        (c.removable ? `<button class="secondary rm">Remove</button>` : '') +
        // last in the row, so the list opens right under its button
        `<button type="button" class="viewer-toggle" aria-expanded="false"><span>In use right now:</span> <b class="viewer-count">${c.viewers || 0}</b></button>` +
      `</div>` +
      `<div class="viewer-panel mini" hidden aria-live="polite"></div>` +
      (live ? `<div class="mini vcam-status" aria-live="polite"></div>` : '') +
      (c.previous && c.previous.length ?
        `<div class="row old"><span class="mini">New on this USB port. Same camera as before?</span>` +
        c.previous.map(p => `<button class="secondary use-old" data-from="${this.esc(p.key)}">` +
          `<span>Use the settings of</span> <span data-user-text>${this.esc(p.name)}</span></button>`).join('') +
        `</div>` : '') +
      `<div class="mini say"></div>` +
      (live ? `<div class="mini people" aria-live="polite"></div>` : '') +
      (c.kind === 'usb' || c.kind === 'esp32' ? `<div class="mini">Use this camera for faces only through the switch above. Do not also pick the same camera inside Face_Regonize: a USB camera can be held by one program only, and a camera board allows one connection.</div>` : '') +
      (live ? '' : `<div class="mini">Reachable only on a cable. Pictures need WiFi — a JPEG does not fit down a command line. Put this camera on the network to see it here; its settings still work over the cable.</div>`) +
      `<div class="mini tech">${this.esc(dev)} · ${this.esc(c.where || '')}${watching ? ' · ' + this.esc(watching) : ''}<br>Link for other programs: <code>${this.esc(streamUrl)}</code></div>`;
    this.bind(d, c, live, wasLive);
    return d;
  }

  bind(card, c, live, wasLive) {
    const img = card.querySelector('img.shot'), ph = card.querySelector('.ph'), say = card.querySelector('.say');
    const url = p => '/api/dev/' + p + '?dev=' + encodeURIComponent(c.dev);
    // Another device's camera answers 401 to a visitor who is not logged in:
    // say that, not "is it plugged in?".
    const failed = (at, words) => {
      say.textContent = words;
      if (c.kind === 'web') fetch(url('cam.jpg')).then(r => {
        if (r.status !== 401) return;
        say.textContent = '';
        this.needLogin(at, 'Log in to see this camera.');
      }).catch(() => {});
    };
    const shot = card.querySelector('.shotbtn'), box = card.querySelector('[data-live]');
    shot.disabled = box.disabled = !live;
    if (!live) shot.title = 'this camera is only on a cable — pictures need WiFi';

    let video = null;                  // rtc.js: a slow screen gets video instead
    const stopVideo = () => { if (video) video.stop(); video = null; };

    shot.onclick = () => {
      stopVideo();
      say.textContent = 'taking…';
      img.onerror = () => { failed(shot, 'no picture — is the camera plugged in?'); img.hidden = true; ph.hidden = false; };
      img.onload = () => { say.textContent = ''; img.hidden = false; ph.hidden = true; };
      img.src = url('cam.jpg') + '&who=snapshot&t=' + Date.now();
    };

    const start = () => {
      say.textContent = 'live';
      img.onload = () => { img.hidden = false; ph.hidden = true; };
      img.onerror = () => {
        failed(box, 'the live view stopped — the camera stopped answering');
        box.checked = false;
        img.hidden = true; ph.hidden = false;
      };
      stopVideo();
      video = window.MiceVideo ? window.MiceVideo(img, c.dev, start) : null;
      img.src = url('cam.stream') + '&who=live&fit=auto&t=' + Date.now() + (video ? '&v=' + video.id : '');
    };
    box.onchange = async () => {
      const on = box.checked;
      if (on) start();
      else {
        stopVideo();
        img.removeAttribute('src');      // dropping the src closes the connection
        img.hidden = true; ph.hidden = false;
        say.textContent = '';
      }
      c.keepLive = on;
      // The picture works without a login; remembering the tick needs one.
      try {
        const r = await fetch('/api/cameras/live',
          {method: 'POST', body: JSON.stringify({dev: c.dev, on})});
        if (r.status === 401) this.needLogin(box, 'Not saved. Log in first, then try again.');
      } catch (_) { say.textContent = 'the hub did not answer'; }
    };
    if (wasLive && live) { box.checked = true; start(); }

    const face = card.querySelector('.face');
    face.checked = !!c.face;
    face.onchange = async () => {
      try {
        const r = await fetch('/api/cameras/face',
          {method: 'POST', body: JSON.stringify({dev: c.dev, on: face.checked})});
        if (r.status === 401) {
          face.checked = !face.checked;
          this.needLogin(face, 'Not saved. Log in first, then try again.');
        } else {
          say.textContent = face.checked
            ? 'The face app now looks through this camera (within a few seconds).'
            : 'The face app no longer uses this camera.';
        }
      } catch (_) { face.checked = !face.checked; say.textContent = 'the hub did not answer'; }
    };

    const vcam = card.querySelector('.vcam');
    const vcamStatus = card.querySelector('.vcam-status');
    if (vcam && vcamStatus) {
      this._syncVcamCard(vcam, vcamStatus, c.dev);
      vcam.onchange = async () => {
        const want = vcam.checked;
        vcam.disabled = true;
        try {
          const r = await fetch('/api/cameras/virtual',
            {method: 'POST', body: JSON.stringify({dev: c.dev, on: want})});
          const d = await r.json().catch(() => ({}));
          if (r.status === 401) {
            vcam.checked = !want;
            this.needLogin(vcam, 'Not shared. Log in first, then tick it again.');
          } else if (!r.ok || d.ok === false) {
            vcam.checked = !want;
            say.textContent = d.error || 'Virtual camera could not start.';
          } else {
            this.vcam = d;
            this._syncAllVcamCards();
            say.textContent = want
              ? 'Virtual camera is on. Pick it in Discord, Zoom, Teams, or OBS.'
              : 'Virtual camera is off.';
          }
        } catch (_) {
          vcam.checked = !want;
          say.textContent = 'the hub did not answer';
        } finally {
          vcam.disabled = !this.vcam.available;
        }
      };
    }

    const turn = card.querySelector('.turn');
    if (turn) turn.value = String(c.turn || 0);
    if (turn) turn.onchange = async () => {
      const deg = Number(turn.value);
      try {
        const r = await fetch('/api/cameras/turn', {method: 'POST', body: JSON.stringify({dev: c.dev, deg})});
        if (r.ok) { c.turn = deg; say.textContent = 'Saved. The picture follows in a few seconds.'; return; }
        if (r.status === 401) this.needLogin(turn, 'Not saved. Log in first, then try again.');
        else say.textContent = 'That was not saved';
      } catch (_) { say.textContent = 'the hub did not answer'; }
      turn.value = String(c.turn || 0);
    };

    // The hub flips the picture at the camera, so every view and the face app get it.
    const mirror = card.querySelector('.mirror');
    if (mirror) mirror.checked = !!c.mirror;
    if (mirror) mirror.onchange = async () => {
      const on = mirror.checked;
      try {
        const r = await fetch('/api/cameras/mirror', {method: 'POST', body: JSON.stringify({dev: c.dev, on})});
        if (r.ok) { c.mirror = on; say.textContent = 'Saved. The picture follows in a few seconds.'; return; }
        if (r.status === 401) this.needLogin(mirror, 'Not saved. Log in first, then try again.');
        else say.textContent = 'That was not saved';
      } catch (_) { say.textContent = 'the hub did not answer'; }
      mirror.checked = !on;
    };

    card.querySelectorAll('.use-old').forEach(btn => {
      btn.onclick = async () => {
        const r = await fetch('/api/cameras/use-old',
          {method: 'POST', body: JSON.stringify({dev: c.dev, from: btn.dataset.from})});
        if (r.status === 401) { this.needLogin(btn, 'Not saved. Log in first, then try again.'); return; }
        this.seen.delete(c.dev);
        this.load(false);
      };
    });

    const viewerBtn = card.querySelector('.viewer-toggle');
    const viewerCount = card.querySelector('.viewer-count');
    const viewerPanel = card.querySelector('.viewer-panel');
    if (viewerBtn && viewerPanel && viewerBtn.addEventListener) {
      let timer = 0;   // an open list keeps itself up to date
      const closeViewers = () => {
        clearTimeout(timer);
        viewerPanel.hidden = true;
        viewerBtn.setAttribute('aria-expanded', 'false');
      };
      let asked = 0;   // only the newest answer is shown
      viewerBtn.onclick = async () => {
        const opening = viewerPanel.hidden;
        if (!opening) { closeViewers(); return; }
        viewerPanel.hidden = false;
        viewerBtn.setAttribute('aria-expanded', 'true');
        // until the hub answers, show no address: the login may have ended.
        // The hidden text keeps its place, so the list does not grow on the answer.
        const kept = () => (c.viewerList || []).map(v => ({...v, pending: true}));
        this._renderViewerPanel(viewerPanel, kept(), c.viewers || 0, false);
        await poll();
      };
      // one request at a time: the next one waits for the answer
      const poll = async () => {
        clearTimeout(timer);
        const turn = await ask();
        // closed, redrawn, or reopened: the newer request keeps the list going
        if (turn !== asked || viewerPanel.hidden || viewerPanel.isConnected === false) return;
        clearTimeout(timer);
        timer = setTimeout(poll, 3000);
      };
      const ask = async () => {
        const turn = ++asked;
        const gen = this.authGen;
        const stale = () => turn !== asked || gen !== this.authGen;
        const abort = new AbortController();
        const limit = setTimeout(() => abort.abort(), 8000);   // a hung hub counts as failed
        try {
          const r = await fetch('/api/cameras', {signal: abort.signal});
          if (!r.ok) throw new Error('bad status');
          const d = await r.json();
          const row = Array.isArray(d.cameras) ? d.cameras.find(x => x.dev === c.dev) : null;
          if (!row) throw new Error('missing camera');
          if (stale()) return turn;
          c.viewers = Number(row.viewers) || 0;
          c.viewerList = Array.isArray(row.viewerList) ? row.viewerList : [];
          if (viewerCount) viewerCount.textContent = String(c.viewers);
          // also when closed meanwhile, so no old address stays in the hidden list
          this._renderViewerPanel(viewerPanel, c.viewerList, c.viewers, false);
        } catch (_) {
          if (!stale()) {   // also when the list was closed meanwhile
            // the login may have ended: forget the addresses, do not just hide them
            c.viewerList = (c.viewerList || []).map(({detail, ...v}) => v);
            this._renderViewerPanel(viewerPanel, c.viewerList, c.viewers || 0, true);
          }
        } finally {
          clearTimeout(limit);
        }
        return turn;
      };
      const onKey = e => {
        if (e.key === 'Escape' && !viewerPanel.hidden) {
          closeViewers();
          viewerBtn.focus();
        }
      };
      viewerBtn.addEventListener('keydown', onKey);
      viewerPanel.addEventListener('keydown', onKey);
    }

    const rm = card.querySelector('.rm');
    if (rm) rm.onclick = async () => {
      stopVideo();
      img.removeAttribute('src');
      const r = await fetch('/api/cameras/remove', {method: 'POST', body: JSON.stringify({id: c.id})});
      if (r.status === 401) { this.needLogin(rm, 'Not saved. Log in first, then try again.'); return; }
      this.load(false);
    };
  }

  _syncVcamCard(box, statusEl, dev) {
    const v = this.vcam || {};
    const activeHere = !!(v.active && v.dev === dev);
    box.checked = activeHere;
    box.disabled = !v.available && !activeHere;
    if (activeHere) {
      statusEl.className = 'mini vcam-status vcam-on';
      statusEl.textContent = 'Virtual camera active: ' + (v.device || v.backend || 'Virtual Camera');
    } else if (!v.available) {
      statusEl.className = 'mini vcam-status vcam-missing';
      statusEl.textContent = v.missing_reason || 'Virtual camera driver is not installed. Run the MICE installer add-ons picker to install it.';
    } else {
      statusEl.className = 'mini vcam-status';
      statusEl.textContent = '';
    }
  }

  // The face app's own result, shown on the card: nothing is scanned here.
  async showPeople() {
    if (document.hidden) return;
    const cards = [...this.$('cams').querySelectorAll('.card.cam')];
    await Promise.all(cards.map(async (card, i) => {
      const c = this.cams[i], box = card.querySelector('.people');
      if (!c || !box) return;
      let d = null;
      try {
        const r = await fetch('/api/cameras/people?dev=' + encodeURIComponent(c.dev) +
          '&name=' + encodeURIComponent(c.name));
        if (r.ok) d = await r.json();
      } catch (_) { d = null; }
      const html = this.peopleHtml(d, card.querySelector('.face'));
      if (box.dataset.shown !== html) { box.dataset.shown = html; box.innerHTML = html; }
    }));
  }

  peopleHtml(d, face) {
    if (!d || !d.watching) {
      return face && face.checked
        ? '<span>Face recognition is not running, so nobody is counted.</span>' : '';
    }
    const count = '<span>People now:</span> <b>' + (Number(d.known) + Number(d.unknown)) + '</b> · ' +
      '<span>Registered:</span> <b>' + Number(d.known) + '</b> · ' +
      '<span>Not registered:</span> <b>' + Number(d.unknown) + '</b>';
    const names = (d.people || []).map(p => this.esc(
      p.name && p.codename ? p.name + ' (' + p.codename + ')' : p.name || p.codename));
    if (names.length) return count + '<br><span data-user-text>' + names.join(', ') + '</span>';
    const hidden = !d.named && (d.known || d.unknown);
    return count + (hidden ? '<br><span>Names and codenames show after you log in.</span>' : '');
  }

  _formatAge(sec) {
    const n = Math.max(0, Math.floor(Number(sec) || 0));
    // numbers only, so this is safe as HTML; each unit is its own span to be translated
    const part = (v, unit) => v + ' <span>' + unit + '</span>';
    if (n < 60) return part(n, 'sec');
    const m = Math.floor(n / 60);
    if (m < 60) return part(m, 'min');
    return part(Math.floor(m / 60), 'hr') + ' ' + part(m % 60, 'min');
  }

  _renderViewerPanel(panel, list, count, failed) {
    const items = Array.isArray(list) ? list : [];
    const parts = [];
    if (failed) {
      parts.push('<div class="viewer-note"><span>Could not refresh who is using this camera.</span></div>');
    }
    if (!items.length) {
      if (Number(count) > 0) {
        parts.push('<div class="viewer-empty"><span>Active right now:</span> <b class="viewer-count">' +
          this.esc(count) + '</b></div>');
      } else if (!failed) {
        parts.push('<div class="viewer-empty"><span>Nobody is watching right now.</span></div>');
      }
    } else {
      parts.push('<ul class="viewer-list">' + items.map(v => {
        const label = this.VIEWER_WORDS[v && v.kind] || this.VIEWER_WORDS.other;
        const detail = v && v.detail
          ? ' <span class="viewer-detail' + (v.pending ? ' pending' : '') + '" data-user-text>(' + this.esc(v.detail) + ')</span>'
          : '';
        const age = '<span class="viewer-age">' + this._formatAge(v && v.seconds) + '</span>';
        return '<li><span class="viewer-kind"><span>' + this.esc(label) + '</span>' + detail + '</span>' + age + '</li>';
      }).join('') + '</ul>');
    }
    panel.innerHTML = parts.join('');
  }

  _syncAllVcamCards() {
    const cards = this.$('cams').querySelectorAll('.card.cam');
    cards.forEach((card, i) => {
      const c = this.cams[i];
      const box = card.querySelector('.vcam');
      const statusEl = card.querySelector('.vcam-status');
      if (c && box && statusEl) this._syncVcamCard(box, statusEl, c.dev);
    });
  }
}

// Initialize application on load
window.cameraApp = new CameraApp();

document.addEventListener("DOMContentLoaded", () => {
  window.cameraApp.init();
});

// Expose legacy global functions for inline HTML event handlers
window.load = (force) => window.cameraApp.load(force);
