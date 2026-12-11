function esc(t){ return String(t==null?'':t).replace(/[&<>"]/g,function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }

// Both launchers use the registry's order and metadata; no second app catalog.
class MICEToolsManager {
  constructor() { this.revision = 0; this.lastKey = ''; }
  boxes() { return Array.from(document.querySelectorAll('.js-tools')); }
  destination(app) {
    if (!app || typeof app.path !== 'string' || !app.path.trim())
      throw new Error('app path is missing');
    const url = new URL(app.path, location.href);
    if (!['http:', 'https:'].includes(url.protocol))
      throw new Error('unsupported app destination');
    return url.href;
  }
  createToolRow(app) {
    const row = document.createElement('div');
    row.className = 'mod tool-tile' + (app.tech ? ' tech' : '');
    const name = document.createElement('span');
    name.className = 'nm';
    // A drawn icon when the app has one (app.json "image"), the emoji otherwise.
    // Only a path on this hub: never another address or a script URL.
    // No drawn icon (an app added on this PC): the shared cartoon one, so every tile is the same set
    // and size (user 2026-11-23: cartoon for all, no small folder emoji).
    const image = (typeof app.image === 'string' && app.image) ? app.image : '/img/apps/default.svg';
    if (/^\/[A-Za-z0-9_\/.-]+$/.test(image)) {
      const pic = document.createElement('img');
      pic.className = 'tool-pic';
      pic.src = image; pic.alt = ''; pic.width = 56; pic.height = 56;
      pic.setAttribute('loading', 'lazy');
      name.appendChild(pic);
      const label = document.createElement('span');
      label.textContent = app.name || app.id || 'เครื่องมือ';
      name.appendChild(label);
    } else {
      name.textContent = (app.icon ? app.icon + ' ' : '') + (app.name || app.id || 'เครื่องมือ');
    }
    const description = document.createElement('span');
    description.className = 'ip';
    description.textContent = app.blurb || '';
    const open = document.createElement('a');
    open.className = 'btn tool-open';
    open.href = this.destination(app);
    open.target = '_blank';
    open.rel = 'noopener';
    open.textContent = 'เปิด ↗';
    open.setAttribute('aria-label', 'เปิด ' + (app.name || app.id || 'เครื่องมือ') + ' (แท็บใหม่)');
    open.title = open.getAttribute('aria-label');
    row.append(name, description, open);
    if (app.web) this.webState(app, description);
    return row;
  }
  // An online app (config/web_apps.json, user 2026-12-01): the tile says whether it can open
  // NOW, in words a guest understands, before anybody presses it. The hub checks, not the browser.
  async webState(app, line) {
    const words = {ready: 'พร้อมเปิด', local: 'ไม่มีเน็ต ใช้สำเนาในร้าน', 'no-internet': 'ตอนนี้ไม่มีอินเทอร์เน็ต',
                   'site-down': 'เว็บของแอปไม่ตอบ', 'not-running': 'แอปไม่ตอบ'};
    const chip = document.createElement('span');
    chip.className = 'web-state';
    chip.textContent = app.needs_internet ? 'ใช้อินเทอร์เน็ต' : '';
    if (line.textContent) line.append(document.createTextNode(' · '));
    line.append(chip);
    const ans = await MICE.Api.get('/api/web-apps/check?id=' + encodeURIComponent(app.id), {timeout: 15000});
    const state = ans.ok && ans.data ? ans.data.state : '';
    if (words[state]) chip.textContent = words[state];
    chip.dataset.state = state;
  }
  render(box, apps) {
    box.replaceChildren(...apps.map(app => this.createToolRow(app)));
    box.setAttribute('aria-busy', 'false');
  }
  state(kind, text, detail) {
    this.boxes().forEach(box => {
      const state = document.createElement('div');
      state.className = 'tool-state empty-state';
      state.dataset.state = kind;
      const message = document.createElement('span');
      message.setAttribute('role', 'status');
      message.textContent = text;
      state.appendChild(message);
      if (kind !== 'loading') {
        const retry = document.createElement('button');
        retry.textContent = 'ลองอีกครั้ง';
        retry.onclick = () => this.load(box);
        state.appendChild(retry);
      }
      if (detail) {
        const tech = document.createElement('span');
        tech.className = 'tech';
        tech.textContent = detail;
        state.appendChild(tech);
      }
      box.replaceChildren(state);
      box.setAttribute('aria-busy', String(kind === 'loading'));
    });
  }
  async load(focusBox) {
    const revision = ++this.revision;
    const keepFocus = focusBox && focusBox.contains(document.activeElement);
    // Only show the loading placeholder on initial empty paint; never wipe rendered cards on refresh (prevents flicker/CLS).
    if (!this.lastKey) this.state('loading', 'กำลังโหลดเครื่องมือ…');
    try {
      const result = await MICE.Api.get('/api/apps');
      if (revision !== this.revision) return;
      const data = result.data;
      if (!result.ok || !data || data.error || !Array.isArray(data.apps))
        throw new Error(result.says || (data && data.error) || 'invalid app registry response');
      // Validate every destination before drawing either list. Malformed is not empty.
      data.apps.forEach(app => this.destination(app));
      const key = JSON.stringify(data.apps.map(a => [a.id, a.name, a.blurb, a.path, a.image, !!a.tech, !!a.web]));
      if (key === this.lastKey) return;
      this.lastKey = key;
      if (!data.apps.length)
        this.state('empty', 'ยังไม่มีเครื่องมือในรายการ เพิ่มเครื่องมือแล้วลองอีกครั้ง');
      else this.boxes().forEach(box => this.render(box, data.apps));
    } catch (error) {
      if (revision !== this.revision) return;
      this.lastKey = '';
      this.state('error', 'โหลดรายการเครื่องมือไม่ได้ ตรวจว่า Hub ยังทำงานอยู่ แล้วลองอีกครั้ง',
        String(error.message || error) + (window.HUB_BUILT ? ' — hub build ' + window.HUB_BUILT : ''));
    }
    // A retry replaces its button. Move focus to the new result instead of losing it.
    if (keepFocus && focusBox.isConnected) {
      const target = focusBox.querySelector('a, button');
      if (target) target.focus();
    }
  }
}
window.MICEToolsManager = MICEToolsManager;
window.MICETools = new MICEToolsManager();
function toolBoxes(){ return window.MICETools.boxes(); }
function toolRow(app){ return window.MICETools.createToolRow(app); }
async function loadApps(){ return window.MICETools.load(); }
loadApps();
