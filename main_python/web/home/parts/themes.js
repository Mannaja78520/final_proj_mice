// Themes page: preview cards, Use, Install from a file, Remove, and the theme maker. The list
// comes from /api/themes (built-in packs + installed ones), so a new pack is a file and no code here.
class ThemeGallery {
  constructor(grid, say, fileInput, installBtn) {
    this.grid = grid; this.say = say; this.file = fileInput;
    installBtn.onclick = () => this.file.click();
    this.file.onchange = () => this.install();
    this.list = [];
    if (window.MICETheme) MICETheme.onChange(() => this.paint());
    this.load();
  }
  lang() { try { return (localStorage.getItem('MICE.lang') || localStorage.getItem('mice.lang')) || 'en'; } catch (e) { return 'en'; } }
  noteOf(t) { const n = t.note; return (n && typeof n === 'object') ? (n[this.lang()] || n.en || '') : (n || ''); }
  label(t) { const n = t.name || {}; return n[this.lang()] || n.en || t.id; }
  // Colours of a theme read from its own stylesheet block: the picture on the card is the
  // real thing, for the four built-in CSS themes and for packs alike.
  sheetColors(id) {
    // Every colour of a pack (ThemeBuilder.KEYS), so the theme maker can start from any theme.
    const out = {}, want = ThemeBuilder.KEYS;
    for (const sh of document.styleSheets) {
      let rules; try { rules = sh.cssRules; } catch (e) { continue; }
      for (const r of rules || []) {
        const parts = (r.selectorText || '').split(',').map(s => s.trim().replace(/'/g, '"'));
        if (!parts.includes(':root[data-theme="' + id + '"]')) continue;
        want.forEach(k => { const v = r.style.getPropertyValue('--' + k).trim(); if (v) out[k] = v; });
        out.mode = (r.style.getPropertyValue('--theme-mode') || '').replace(/["'\s]/g, '')
          || (/dark/.test(r.style.getPropertyValue('color-scheme')) ? 'dark' : 'light');
      }
    }
    return out;
  }
  async load() {
    let packs = [];
    try { packs = (await (await fetch('/api/themes')).json()).themes || []; } catch (e) { /* no packs */ }
    const meta = {}; packs.forEach(t => { meta[t.id] = t; });
    this.list = (window.MICETheme ? MICETheme.list() : []).map(t => {
      const c = this.sheetColors(t.id), m = meta[t.id];
      return {id: t.id, name: m ? m.name : {en: t.name}, note: m ? m.note : t.note, mode: c.mode || 'light',
              source: m ? m.source : 'css', colors: c};
    });
    this.paint();
    if (window.themeBuilder) themeBuilder.listChanged();
    if (window.themeSettings) themeSettings.refreshThemes();
  }
  current() { return (window.MICETheme && MICETheme.get()) || document.documentElement.getAttribute('data-theme') || 'indigo'; }
  card(t) {
    const c = t.colors, on = t.id === this.current();
    const d = document.createElement('div');
    d.className = 'themeCard' + (on ? ' on' : '');
    d.setAttribute('data-id', t.id);
    const prev = document.createElement('div');
    prev.className = 'themePrev';
    prev.style.background = c.bg; prev.style.color = c.txt; prev.style.borderColor = c.acc;
    prev.innerHTML = '<span class="pCard"></span><b>Aa</b><span class="pBtn"></span>'
      + '<i class="pDot"></i><i class="pDot"></i><i class="pDot"></i>';
    prev.querySelector('.pCard').style.background = c.card;
    prev.querySelector('.pBtn').style.background = c.acc;
    const dots = prev.querySelectorAll('.pDot');
    [c.ok, c.warn, c.err].forEach((v, i) => { dots[i].style.background = v; });
    const name = document.createElement('div');
    name.className = 'themeName';
    name.textContent = this.label(t);
    const tag = document.createElement('span');
    tag.className = 'badge';
    tag.textContent = t.mode === 'dark' ? 'Dark' : 'Light';
    name.appendChild(tag);
    const note = document.createElement('div');
    note.className = 'mini';
    note.textContent = this.noteOf(t);
    const row = document.createElement('div');
    row.className = 'row';
    const use = document.createElement('button');
    use.type = 'button';
    use.className = on ? 'secondary' : 'primary';
    use.disabled = on;
    use.textContent = on ? 'In use' : 'Use';
    use.onclick = () => { MICETheme.set(t.id); this.paint(); };
    row.appendChild(use);
    if (t.source === 'installed') {
      // Change: open this theme in the theme maker; Save then replaces it (same id).
      const ch = document.createElement('button');
      ch.type = 'button'; ch.className = 'secondary'; ch.textContent = 'Change';
      ch.onclick = () => { if (window.themeBuilder) themeBuilder.edit(t); };
      row.appendChild(ch);
      const rm = document.createElement('button');
      rm.type = 'button'; rm.className = 'danger'; rm.textContent = 'Remove';
      rm.onclick = () => this.remove(t);
      row.appendChild(rm);
    }
    [prev, name, note, row].forEach(x => d.appendChild(x));
    return d;
  }
  paint() {
    this.grid.textContent = '';
    this.list.forEach(t => this.grid.appendChild(this.card(t)));
  }
  // Reload /mice.css (it carries the packs) and resolve once the new sheet is in, so the
  // caller can list or switch to a pack that was just saved instead of guessing a delay.
  refreshCss() {
    const links = Array.prototype.slice.call(document.querySelectorAll('link[href^="/mice.css"]'));
    return Promise.all(links.map(l => new Promise(done => {
      l.onload = l.onerror = () => done();
      setTimeout(done, 4000);
      l.href = '/mice.css?v=' + Date.now();
    })));
  }
  async post(url, body, type) {
    const r = await fetch(url, {method: 'POST', body: body, headers: {'Content-Type': type}});
    let d = {};
    try { d = await r.json(); } catch (e) { /* not JSON */ }
    if (r.status === 401 || d.need_login) throw Error('Log in first to change themes.');
    if (!d.ok) throw Error(d.error || 'That did not work.');
    return d;
  }
  async install() {
    const f = this.file.files[0];
    this.file.value = '';
    if (!f) return;
    this.say.textContent = 'Installing…';
    try {
      const d = await this.post('/api/themes/install', await f.arrayBuffer(), 'application/octet-stream');
      this.refreshCss();
      this.say.textContent = 'Installed. Press Use to switch to it.';
      setTimeout(() => this.load(), 400);
    } catch (e) { this.say.textContent = e.message; }
  }
  async remove(t) {
    try {
      const d = await this.post('/api/themes/remove', JSON.stringify({id: t.id}), 'application/json');
      if (this.current() === t.id) MICETheme.set('indigo');
      this.refreshCss(); setTimeout(() => this.load(), 400);
      this.say.textContent = 'Removed.';
    } catch (e) { this.say.textContent = e.message; }
  }
}

class ThemeSettings {
  constructor(root, gallery) {
    this.root = root; this.gallery = gallery;
    this.$ = id => root.querySelector('#' + id);
    this.state = {default: 'indigo', event: {enabled: true, override: '', schedule: []}, apps: {}};
    this.apps = [];
    this.resolved = null;
    this.$('themeSettingsSave').onclick = () => this.save();
    this.load();
  }
  themeList() {
    if (this.gallery && this.gallery.list && this.gallery.list.length) return this.gallery.list;
    return window.MICETheme ? MICETheme.list().map(t => ({id: t.id, name: {en: t.name}})) : [];
  }
  fillSelect(sel, chosen, emptyLabel) {
    if (!sel) return;
    sel.textContent = '';
    if (emptyLabel !== undefined) {
      const o = document.createElement('option');
      o.value = ''; o.textContent = emptyLabel; o.selected = !chosen;
      sel.appendChild(o);
    }
    this.themeList().forEach(t => {
      const o = document.createElement('option');
      o.value = t.id;
      o.textContent = this.gallery ? this.gallery.label(t) : ((t.name && t.name.en) || t.id);
      o.selected = t.id === chosen;
      sel.appendChild(o);
    });
  }
  refreshThemes() {
    this.fillSelect(this.$('themeDefault'), this.state.default);
    this.fillSelect(this.$('themeEventOverride'), (this.state.event || {}).override || '', 'None (use schedule)');
    this.paintApps();
    this.paintBanner();
  }
  paintBanner() {
    const b = this.$('themeEventBanner');
    const ev = this.resolved && this.resolved.event;
    if (!b) return;
    if (!ev || !ev.theme) { b.hidden = true; b.textContent = ''; return; }
    const lang = this.gallery ? this.gallery.lang() : 'en';
    const evName = (ev.name && (ev.name[lang] || ev.name.en)) || ev.id || ev.theme;
    const thObj = this.themeList().find(t => t.id === ev.theme);
    const thName = thObj && this.gallery ? this.gallery.label(thObj) : ev.theme;
    b.textContent = 'Active event theme: ' + evName + ' (' + thName + ')';
    b.hidden = false;
  }
  paintSchedule() {
    const el = this.$('themeEventSchedule');
    if (!el) return;
    const sched = (this.state.event && this.state.event.schedule) || [];
    if (!sched.length) { el.textContent = ''; return; }
    const lang = this.gallery ? this.gallery.lang() : 'en';
    const parts = sched.map(s => {
      const nm = (s.name && (s.name[lang] || s.name.en)) || s.id;
      const thObj = this.themeList().find(t => t.id === s.theme);
      const thName = thObj && this.gallery ? this.gallery.label(thObj) : s.theme;
      return nm + ' (' + s.start + ' – ' + s.end + ') → ' + thName;
    });
    el.textContent = 'Seasonal schedule: ' + parts.join('; ');
  }
  paintApps() {
    const box = this.$('themeApps');
    if (!box) return;
    box.textContent = '';
    const appCfg = this.state.apps || {};
    this.apps.forEach(a => {
      const entry = appCfg[a.id] || {follow: true, theme: ''};
      const row = document.createElement('div');
      row.className = 'row';
      row.setAttribute('data-theme-app', a.id);
      const name = document.createElement('span');
      name.id = 'themeAppLbl_' + String(a.id || '').replace(/[^a-zA-Z0-9_-]/g, '_');
      name.textContent = a.name;
      name.style.minWidth = '140px';
      const followLbl = document.createElement('label');
      const chk = document.createElement('input');
      chk.type = 'checkbox';
      chk.checked = entry.follow !== false;
      followLbl.appendChild(chk);
      followLbl.appendChild(document.createTextNode(' Follow Hub theme'));
      const sel = document.createElement('select');
      sel.setAttribute('aria-labelledby', name.id);
      this.fillSelect(sel, entry.theme || this.state.default || 'indigo');
      sel.disabled = chk.checked;
      chk.onchange = () => { sel.disabled = chk.checked; };
      row.appendChild(name);
      row.appendChild(followLbl);
      row.appendChild(sel);
      box.appendChild(row);
    });
  }
  async load() {
    const say = this.$('themeSettingsSay');
    try {
      const r = await fetch('/api/themes/settings');
      const d = await r.json();
      if (!d.ok) { if (say) say.textContent = d.error || 'Could not load theme settings.'; return; }
      this.state = d.settings || this.state;
      this.apps = d.apps || [];
      this.resolved = d.resolved || null;
      this.$('themeEventEnabled').checked = (this.state.event || {}).enabled !== false;
      this.refreshThemes();
      this.paintSchedule();
      if (say) say.textContent = '';
    } catch (e) {
      if (say) say.textContent = 'Could not load theme settings.';
    }
  }
  async save() {
    const btn = this.$('themeSettingsSave'), say = this.$('themeSettingsSay');
    const apps = {};
    this.root.querySelectorAll('#themeApps [data-theme-app]').forEach(row => {
      const id = row.getAttribute('data-theme-app');
      const chk = row.querySelector('input[type="checkbox"]');
      const sel = row.querySelector('select');
      apps[id] = {follow: chk.checked, theme: chk.checked ? '' : sel.value};
    });
    const payload = {
      default: this.$('themeDefault').value,
      event: {
        enabled: this.$('themeEventEnabled').checked,
        override: this.$('themeEventOverride').value,
      },
      apps: apps,
    };
    btn.disabled = true;
    say.textContent = 'Saving…';
    const r = await MICE.Api.post('/api/themes/settings', payload, {timeout: 15000});
    btn.disabled = false;
    if (!r.ok) {
      say.textContent = r.needLogin ? 'Log in first to save theme settings.' : (r.says || 'Not saved.');
      return;
    }
    this.state = r.data.settings || this.state;
    this.resolved = r.data.resolved || null;
    this.paintBanner();
    this.paintSchedule();
    if (window.MICETheme) MICETheme.syncFromHub();
    say.textContent = 'Theme settings saved.';
  }
}

// Theme maker (web-design-skills-1210, user 2026-12-10: "admin picks colours in a simple
// screen, previews, saves a named theme"). Simple on top: four colours. Complete underneath:
// every colour of a pack under "More colours". The preview is the real page parts (.card,
// buttons, .badge) wearing the new colours, and the readability lines use the SAME floors as
// main_python/theme_packs.py, which still checks the pack when it is saved (check_theme_packs
// fails if the two drift). Saving is the existing install route with a bare theme.json.
class ThemeBuilder {
  constructor(root, gallery) {
    this.root = root; this.gallery = gallery;
    this.$ = id => root.querySelector('#' + id);
    this.colors = {}; this.touched = {}; this.baseMode = 'light'; this.editId = '';
    this.inputs = {};
    ThemeBuilder.KEYS.forEach(k => this.addRow(k));
    this.$('tbFrom').onchange = () => this.start(this.$('tbFrom').value, false);
    this.$('tbName').oninput = () => this.paintChecks();
    this.$('tbSave').onclick = () => this.save();
    this.$('tbReset').onclick = () => this.start(this.$('tbFrom').value, !!this.editId);
    root.addEventListener('toggle', () => { if (root.open && !this.colors.bg) this.fill(); });
  }
  // The names people see for each colour; the first four are on top, the rest under More colours.
  static get NAMES() {
    return {bg: 'Page background', card: 'Cards', txt: 'Text', acc: 'Buttons and links',
            sunk: 'Boxes inside cards', line: 'Lines and borders', mut: 'Quiet text', 'on-acc': 'Words on buttons',
            btn: 'Plain buttons', ok: 'Good (green)', warn: 'Careful (yellow)', err: 'Problem (red)',
            'ty-nong': 'Nong robots', 'ty-lift': 'Lift robots', 'ty-cam': 'Cameras', 'ty-other': 'Other modules'};
  }
  static get MAIN() { return ['bg', 'card', 'txt', 'acc']; }
  static get KEYS() { return Object.keys(ThemeBuilder.NAMES); }
  // Same numbers as theme_packs.py MIN_TEXT, MIN_MUTED, MIN_ACCENT, MIN_ON_ACC and the 3:1 for states.
  static get FLOORS() { return {text: 7.0, muted: 4.5, accent: 4.5, onAccent: 4.5, state: 3.0}; }
  // Ready-made state colours for when a theme turns from light to dark (or back): the old
  // green on a new dark card is often too faint. Both sets pass 3:1 on white / on #172036.
  static get STATES() {
    return {light: {ok: '#15803d', warn: '#b45309', err: '#b91c1c'},
            dark: {ok: '#4ade80', warn: '#fbbf24', err: '#fb7185'}};
  }
  static hex(v) {
    v = String(v || '').trim().toLowerCase();
    if (/^#[0-9a-f]{3}$/.test(v)) v = '#' + v[1] + v[1] + v[2] + v[2] + v[3] + v[3];
    return /^#[0-9a-f]{6}$/.test(v) ? v : '';
  }
  // WCAG relative luminance and contrast ratio, the formula theme_packs.py uses.
  static lum(h) {
    const c = [1, 3, 5].map(i => parseInt(h.substr(i, 2), 16) / 255)
      .map(v => v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  static ratio(a, b) {
    const x = ThemeBuilder.lum(a), y = ThemeBuilder.lum(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }
  static mix(a, b, w) {        // w of b into a, per channel
    const ch = i => Math.round(parseInt(a.substr(i, 2), 16) * (1 - w) + parseInt(b.substr(i, 2), 16) * w);
    return '#' + [1, 3, 5].map(i => ('0' + ch(i).toString(16)).slice(-2)).join('');
  }
  addRow(k) {
    const main = ThemeBuilder.MAIN.indexOf(k) >= 0;
    const row = document.createElement('label');
    row.className = 'tbColor';
    const pick = document.createElement('input');
    pick.type = 'color';
    const code = document.createElement('input');
    code.type = 'text'; code.className = 'tbHex'; code.maxLength = 7; code.spellcheck = false;
    code.setAttribute('aria-label', 'Colour code');
    const name = document.createElement('span');
    name.textContent = ThemeBuilder.NAMES[k];
    pick.oninput = () => this.set(k, pick.value);
    code.onchange = () => { const v = ThemeBuilder.hex(code.value); if (v) this.set(k, v); else code.value = this.colors[k]; };
    [pick, name, code].forEach(x => row.appendChild(x));
    this.$(main ? 'tbMain' : 'tbMore').appendChild(row);
    this.inputs[k] = {pick: pick, code: code};
  }
  // Fill the "Start from" list and begin from the theme in use.
  options() {
    const sel = this.$('tbFrom');
    sel.textContent = '';
    this.gallery.list.forEach(t => {
      const o = document.createElement('option');
      o.value = t.id; o.textContent = this.gallery.label(t);
      sel.appendChild(o);
    });
    return sel;
  }
  fill() {
    const sel = this.options();
    sel.value = this.gallery.current();
    if (!sel.value && this.gallery.list.length) sel.value = this.gallery.list[0].id;
    this.start(sel.value, false);
  }
  // The theme list changed (loaded late, installed, removed, saved): refresh the Start from
  // list without touching the colours being made. An edited theme that was removed is
  // no longer being changed, so Save makes a new one.
  listChanged() {
    if (!this.colors.bg) { if (this.root.open) this.fill(); return; }
    const keep = this.$('tbFrom').value;
    this.options().value = keep;
    if (this.editId && !this.theme(this.editId)) { this.editId = ''; this.paint(); }
  }
  theme(id) { return this.gallery.list.filter(t => t.id === id)[0]; }
  // Begin from a theme's real colours. keepEdit: still changing that same installed theme.
  start(id, keepEdit) {
    const t = this.theme(id);
    if (!t) return;
    if (!keepEdit) this.editId = '';
    this.colors = {}; this.touched = {};
    ThemeBuilder.KEYS.forEach(k => { this.colors[k] = ThemeBuilder.hex(t.colors[k]) || '#808080'; });
    this.baseMode = t.mode === 'dark' ? 'dark' : 'light';
    if (!this.editId) this.$('tbName').value = '';
    this.paint();
  }
  // From a card's Change button: open the maker on that installed theme.
  edit(t) {
    if (!this.$('tbFrom').options.length) this.fill();
    this.$('tbFrom').value = t.id;
    this.editId = t.id;
    this.start(t.id, true);
    this.$('tbName').value = this.gallery.label(t);
    this.root.open = true;
    this.paint();
    this.root.scrollIntoView({block: 'start', behavior: 'smooth'});
  }
  mode() { return ThemeBuilder.lum(this.colors.bg) < 0.2 ? 'dark' : 'light'; }
  // A person changed one colour. A main colour also re-derives the helper colours the person
  // has not set by hand, so a light theme turned dark does not keep light borders.
  set(k, v) {
    this.colors[k] = v; this.touched[k] = true;
    if (ThemeBuilder.MAIN.indexOf(k) >= 0) this.derive();
    this.paint();
  }
  derive() {
    const c = this.colors, dark = this.mode() === 'dark', put = (k, v) => { if (!this.touched[k]) c[k] = v; };
    put('sunk', ThemeBuilder.mix(c.bg, dark ? '#000000' : c.txt, dark ? 0.3 : 0.06));
    put('line', ThemeBuilder.mix(c.card, c.txt, 0.22));
    put('btn', ThemeBuilder.mix(c.card, c.txt, 0.1));
    let mut = ThemeBuilder.mix(c.txt, c.card, 0.35), w = 0.35;
    const fl = ThemeBuilder.FLOORS.muted;
    while (w > 0 && (ThemeBuilder.ratio(mut, c.bg) < fl || ThemeBuilder.ratio(mut, c.card) < fl)) {
      w -= 0.05; mut = ThemeBuilder.mix(c.txt, c.card, Math.max(w, 0));
    }
    put('mut', mut);
    put('on-acc', ThemeBuilder.ratio('#ffffff', c.acc) >= ThemeBuilder.ratio('#111111', c.acc) ? '#ffffff' : '#111111');
    if (this.mode() !== this.baseMode) {
      const st = ThemeBuilder.STATES[this.mode()];
      Object.keys(st).forEach(k => put(k, st[k]));
    }
  }
  // The readability lines, worded for a person; numbers sit in their own element so the
  // words still translate.
  checks() {
    const c = this.colors, F = ThemeBuilder.FLOORS, r = ThemeBuilder.ratio, min = Math.min;
    return [
      {words: 'Text is easy to read on the page and on cards', got: min(r(c.txt, c.bg), r(c.txt, c.card)), need: F.text},
      {words: 'Quiet text is still readable', got: min(r(c.mut, c.bg), r(c.mut, c.card)), need: F.muted},
      {words: 'Buttons and links stand out from the page', got: r(c.acc, c.bg), need: F.accent},
      {words: 'Words on buttons are readable', got: r(c['on-acc'], c.acc), need: F.onAccent},
      {words: 'Green, yellow and red signs show on cards',
       got: min(r(c.ok, c.card), r(c.warn, c.card), r(c.err, c.card)), need: F.state}
    ];
  }
  paint() {
    const c = this.colors, prev = this.$('tbPrev');
    ThemeBuilder.KEYS.forEach(k => {
      this.inputs[k].pick.value = c[k]; this.inputs[k].code.value = c[k];
      prev.style.setProperty('--' + k, c[k]);
    });
    prev.style.colorScheme = this.mode();
    this.$('tbMode').textContent = this.mode() === 'dark' ? 'Dark theme: pictures use the dark set.'
      : 'Light theme: pictures use the light set.';
    const t = this.theme(this.editId);
    this.$('tbEditing').hidden = !t;
    if (t) this.$('tbEditName').textContent = this.gallery.label(t);
    this.paintChecks();
  }
  paintChecks() {
    const list = this.$('tbChecks'), all = this.checks();
    list.textContent = '';
    all.forEach(x => {
      const ok = x.got >= x.need - 1e-9;
      const li = document.createElement('li');
      li.className = ok ? 'ok' : 'bad';
      const mark = document.createElement('span');
      mark.className = 'tbMark'; mark.setAttribute('aria-hidden', 'true');
      mark.textContent = ok ? '✓' : '✗';
      const words = document.createElement('span');
      words.textContent = x.words;
      li.appendChild(mark); li.appendChild(words);
      if (!ok) {
        const num = document.createElement('span');
        num.className = 'tbNum tech';
        num.textContent = x.got.toFixed(1) + ' : 1 / ' + x.need.toFixed(1) + ' : 1';
        li.appendChild(num);
      }
      list.appendChild(li);
    });
    const bad = all.filter(x => x.got < x.need - 1e-9).length;
    const name = this.$('tbName').value.trim();
    this.$('tbSave').disabled = bad > 0 || !name;
    this.$('tbWhy').textContent = bad ? 'Fix the lines marked ✗ to save.' : (name ? '' : 'Give the theme a name to save it.');
  }
  // Pack id from the name: lowercase latin letters, digits and dashes (theme_packs.ID). A Thai
  // name gives no letters, so it becomes my-theme. Never take the id of a built-in theme or of
  // another installed one: that would replace someone's theme without asking.
  idFor(name) {
    if (this.editId) return this.editId;
    let base = name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 28);
    if (!/^[a-z][a-z0-9-]{1,}$/.test(base)) base = 'my-theme';
    const used = {};
    this.gallery.list.forEach(t => { used[t.id] = true; });
    let id = base, n = 2;
    while (used[id]) id = base + '-' + (n++);
    return id;
  }
  async save() {
    const name = this.$('tbName').value.trim(), say = this.$('tbSay');
    if (!name || this.$('tbSave').disabled) return;
    const lang = this.gallery.lang(), id = this.idFor(name), names = {en: name};
    if (lang && lang !== 'en') names[lang] = name;
    const pack = {id: id, name: names, note: '', mode: this.mode(), author: 'theme maker', version: 1,
                  colors: Object.assign({}, this.colors)};
    this.$('tbSave').disabled = true;
    say.textContent = 'Saving…';
    const a = await MICE.Api.post('/api/themes/install', pack, {timeout: 15000});
    if (!a.ok) {
      say.textContent = a.needLogin ? 'Log in first to save a theme.' : a.says;
      this.paintChecks();
      return;
    }
    await this.gallery.refreshCss();
    await this.gallery.load();
    this.editId = id;
    this.$('tbFrom').value = id;
    if (this.$('tbUse').checked && window.MICETheme) MICETheme.set(id);
    this.gallery.paint();
    this.paint();
    say.textContent = 'Saved. It is in the list above.';
  }
}
document.addEventListener('DOMContentLoaded', function () {
  window.themeGallery = new ThemeGallery(document.getElementById('themeGrid'), document.getElementById('themeSay'),
    document.getElementById('themeFile'), document.getElementById('themeInstall'));
  const prefs = document.getElementById('themePrefs');
  if (prefs) window.themeSettings = new ThemeSettings(prefs, window.themeGallery);
  const maker = document.getElementById('themeMake');
  if (maker) window.themeBuilder = new ThemeBuilder(maker, window.themeGallery);
});
