// This PC's apps as extensions (A51-2, user 2026-10-27): add by folder,
// remove (hide, never delete), bring back, update. The hub decides what a
// folder is (main_python/extensions.py); this part only asks and draws.
class MICEAppsManager {
  constructor() {
    this.say = new MICE.Status('apps-say');
    document.getElementById('apps-add').onclick = () => this.add(document.getElementById('apps-folder').value);
    document.getElementById('apps-pick').onclick = () => this.pick();
    document.getElementById('apps-check').onclick = () => this.check();
    document.getElementById('apps-toggle').onclick = () => this.toggleAdd();
    const guestAll = document.getElementById('guest-all');
    if (guestAll) guestAll.onclick = () => this.saveGuest(((this.lastList || {}).apps || []).filter(x => x.shown && !x.tech).map(x => x.id), 'แสดงทุกแอปที่เปิดอยู่บนหน้ากิจกรรม แล้ว');
    const show = document.getElementById('show-mode');
    if (show) show.onchange = () => this.setShowMode(show.checked);
    const guestTheme = document.getElementById('guest-theme');
    if (guestTheme) guestTheme.onchange = async () => {
      const theme = guestTheme.value;
      guestTheme.disabled = true;
      const answer = await this.ask('/api/extensions/guest-theme', {theme}, 'บันทึกธีมหน้า Guest แล้ว');
      if (!answer.ok) guestTheme.value = (this.lastList || {}).guestTheme || 'night';
      guestTheme.disabled = false;
    };
    const guestUrl = document.getElementById('guest-url');
    if (guestUrl) guestUrl.textContent = location.origin + '/guest/';
    this.updates = null;   // null until "เช็กอัปเดต" is pressed: no Update button before
    this.lastList = null;
  }
  button(text, fn, cls) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = text;
    if (cls) b.className = cls;
    b.onclick = fn;
    return b;
  }
  row(title, sub, tech, buttons) {
    const row = document.createElement('div');
    row.className = 'mod';
    const nm = document.createElement('span');
    nm.className = 'nm';
    nm.textContent = title;
    const ip = document.createElement('span');
    ip.className = 'ip';
    ip.textContent = sub;
    if (tech) {
      const t = document.createElement('span');
      t.className = 'tech mini';
      t.textContent = ' ' + tech;
      ip.appendChild(t);
    }
    row.append(nm, ip, ...buttons);
    return row;
  }
  async ask(path, body, good, opts) {
    const ans = await MICE.Api.post(path, body, opts);
    if (ans.needLogin) { this.say.error('เข้าสู่ระบบก่อน แล้วลองอีกครั้ง', ans.tech); return ans; }
    this.say.from(ans, good);
    if (ans.ok) {
      this.draw(ans.data.list);
      if (path !== '/api/extensions/guest' && window.MICETools) window.MICETools.load();
    }
    return ans;
  }
  add(folder) {
    if (!String(folder || '').trim()) { this.say.warn('ใส่โฟลเดอร์ของแอป หรือกด "เลือกโฟลเดอร์…"'); return; }
    return this.ask('/api/extensions/add', {folder: folder.trim()}, 'เพิ่มแอปแล้ว');
  }
  async pick() {
    const ans = await MICE.Api.post('/api/extensions/pick', {}, {timeout: 600000});
    if (ans.ok && ans.data.folder) document.getElementById('apps-folder').value = ans.data.folder;
    else this.say.warn('เปิดหน้าต่างเลือกโฟลเดอร์ไม่ได้ พิมพ์โฟลเดอร์แทนได้', ans.says);
  }
  toggleAdd() {
    const box = document.getElementById('apps-addbox');
    const open = box.hidden;
    box.hidden = !open;
    document.getElementById('apps-toggle').setAttribute('aria-expanded', String(open));
    if (open) this.load(true);  // opening it is the scan for apps not added yet
  }
  async check() {
    this.say.loading('กำลังเช็กอัปเดต…');
    const ans = await MICE.Api.post('/api/extensions/check', {}, {timeout: 330000});
    if (ans.needLogin) { this.say.error('เข้าสู่ระบบก่อน แล้วลองอีกครั้ง', ans.tech); return; }
    if (!ans.ok) { this.say.from(ans, ''); return; }
    this.updates = ans.data.results || {};
    const n = Object.values(this.updates).filter(r => r.state === 'new').length;
    const unsure = Object.values(this.updates).filter(r => r.state === 'unknown' || r.state === 'error').length;
    this.say.ready(n ? 'มี ' + n + ' แอปที่อัปเดตได้' : unsure
      ? 'แอปที่เช็กได้เป็นรุ่นล่าสุดแล้ว อีก ' + unsure + ' แอปเช็กอัตโนมัติไม่ได้'
      : 'ทุกแอปเป็นรุ่นล่าสุดแล้ว');
    await this.load();
  }
  async setShowMode(on) {
    const ans = await this.ask('/api/extensions/show', {on},
      on ? 'เปิดโหมดโชว์ลูกค้าแล้ว แอดมินเข้าทาง /admin' : 'ปิดโหมดโชว์ลูกค้าแล้ว');
    if (!ans.ok) document.getElementById('show-mode').checked = !on;
  }
  saveGuest(ids, msg) {
    return this.ask('/api/extensions/guest', {ids}, msg || 'อัปเดตหน้ากิจกรรม แล้ว');
  }
  toggleGuest(appId, on) {
    const d = this.lastList || {};
    const current = new Set((d.apps || []).filter(x => x.guest).map(x => x.id));
    if (on) current.add(appId);
    else current.delete(appId);
    return this.saveGuest(Array.from(current));
  }
  draw(d) {
    if (!d) return;
    this.lastList = d;
    const guestTheme = document.getElementById('guest-theme');
    if (guestTheme) {
      guestTheme.value = d.guestTheme || 'night';
      guestTheme.disabled = false;
    }
    const show = document.getElementById('show-mode');
    if (show) show.checked = !!d.showMode;
    const found = document.getElementById('apps-found');
    found.replaceChildren(...(d.found || []).map(f =>
      this.row(f.name, 'พร้อมเพิ่ม', f.folder, [this.button('เพิ่ม', () => this.add(f.folder), 'primary')])));
    if (!(d.found || []).length) found.textContent = 'ไม่เจอแอปใหม่ ใส่โฟลเดอร์เองด้านบนได้';
    const partners = {};
    (d.partners || []).forEach(p => { partners[p.id] = p; });
    const list = document.getElementById('apps-list');
    list.replaceChildren(...(d.apps || []).map(a => {
      const p = a.needs ? partners[a.needs] : null;
      const hidden = (d.hidden || []).includes(a.id);
      let sub = a.shown ? 'แสดงใน Hub' : hidden ? 'ซ่อนจาก Hub แล้ว' : 'ไม่ได้ติดตั้งในเครื่องนี้';
      if (a.tech) sub += ' · แสดงเมื่อเปิดรายละเอียดทางเทคนิค';
      else if (a.shown && a.guest) sub += ' · หน้ากิจกรรม';
      const btns = [];
      if (a.shown && !a.tech) {
        const lbl = document.createElement('label');
        lbl.className = 'mini';
        lbl.style.cssText = 'display:inline-flex;align-items:center;gap:6px;cursor:pointer;margin-right:8px;white-space:nowrap';
        const cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.checked = !!a.guest;
        cb.setAttribute('aria-label', 'แสดง ' + (a.name || a.id) + ' บนหน้ากิจกรรม');
        cb.onchange = () => this.toggleGuest(a.id, cb.checked);
        lbl.append(cb, document.createTextNode('หน้ากิจกรรม'));
        btns.push(lbl);
      }
      if (hidden) btns.push(this.button('ใส่กลับ', () => this.ask('/api/extensions/restore', {id: a.id}, 'ใส่กลับแล้ว')));
      else btns.push(this.button('ซ่อน', () => this.ask('/api/extensions/remove', {id: a.id}, 'ซ่อนแล้ว')));
      const upId = p ? p.id : (a.added ? a.id : '');
      const up = this.updates && upId ? this.updates[upId] : null;
      if (up && !hidden) {
        if (up.state === 'current') sub += ' · รุ่นล่าสุดแล้ว';
        else if (up.state === 'error') sub += ' · เช็กอัปเดตไม่สำเร็จ';
        else if (up.state === 'unknown') sub += ' · เช็กอัตโนมัติไม่ได้';
        if (up.state === 'new' || up.state === 'unknown') {
          const label = up.state === 'new' ? 'มีอัปเดต · อัปเดต' : 'อัปเดต';
          btns.push(this.button(label, async () => {
            const ans = await this.ask('/api/extensions/update', {id: upId}, 'อัปเดตแล้ว', {timeout: 330000});
            if (ans && ans.ok && ans.data.ok) { this.updates[upId] = {state: 'current'}; this.load(); }
          }, up.state === 'new' ? 'primary' : ''));
        }
      }
      return this.row((a.icon ? a.icon + ' ' : '') + (a.name || a.id), sub, p ? p.folder : '', btns);
    }));
  }
  // Without this the card kept its first words 'กำลังโหลด…' for ever when the hub said no
  // (user 2026-11-23: stuck 'Loading…' on a real PC). Say what is wrong and offer a retry.
  drawFailed(needLogin) {
    const msg = needLogin ? 'ล็อกอินที่ด้านบนของหน้านี้เพื่อดูแอปในเครื่องนี้' : 'ยังโหลดรายการแอปไม่ได้';
    const box = document.getElementById('apps-list');
    const retry = this.button('ลองอีกครั้ง', () => this.load());
    box.className = 'js-apps-list';
    box.replaceChildren(this.row(msg, '', '', needLogin ? [] : [retry]));
    document.getElementById('apps-found').replaceChildren();
  }
  async load(scanFound) {
    const url = scanFound ? '/api/extensions?found=1' : '/api/extensions';
    const ans = await MICE.Api.get(url, {timeout: 30000});
    if (!ans.ok) {
      this.say.error('โหลดรายการแอปไม่ได้', ans.tech || ans.says);
      this.drawFailed(ans.status === 401 || ans.status === 403);
      return;
    }
    this.draw(ans.data);
  }
}
window.MICEApps = new MICEAppsManager();
onTab('tools', () => window.MICEApps.load());
