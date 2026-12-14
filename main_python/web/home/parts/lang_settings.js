// Language card on Settings (user 2026-12-13): the starting language and per-app locks.
// Reads and writes /api/lang/settings (hub_api_peers.py); the rule is main_python/lang_settings.py.
// Option texts are the languages' own names, so they need no translation.
const langSettings = {
  apps: [],
  languages: [],
  option(select, value, text, chosen) {
    const o = document.createElement('option');
    o.value = value; o.textContent = text; o.selected = value === chosen;
    select.appendChild(o);
  },
  async load() {
    const status = $('langStatus');
    const r = await MICE.Api.get('/api/lang/settings');
    if (!r.ok) { status.textContent = 'Could not read the language settings: ' + r.says; return; }
    const s = r.data.settings || {default: 'th', apps: {}};
    this.apps = r.data.apps || []; this.languages = r.data.languages || [];
    const pick = $('langDefault'); pick.textContent = '';
    this.languages.forEach(l => this.option(pick, l.code, l.name, s.default));
    const box = $('langApps'); box.textContent = '';
    this.apps.forEach(a => {
      const row = document.createElement('div'); row.className = 'row';
      const label = document.createElement('label'); label.textContent = a.name + ' ';
      const sel = document.createElement('select'); sel.id = 'langApp_' + a.id; sel.setAttribute('data-app', a.id);
      this.option(sel, '', 'Follows the hub', (s.apps || {})[a.id] || '');
      this.languages.forEach(l => this.option(sel, l.code, l.name, (s.apps || {})[a.id] || ''));
      label.appendChild(sel); row.appendChild(label); box.appendChild(row);
    });
    status.textContent = '';
  },
  async save() {
    const button = $('langSave'), status = $('langStatus');
    const apps = {};
    document.querySelectorAll('#langApps select[data-app]').forEach(sel => { if (sel.value) apps[sel.getAttribute('data-app')] = sel.value; });
    button.disabled = true;
    const r = await MICE.Api.post('/api/lang/settings', {default: $('langDefault').value, apps});
    button.disabled = false;
    status.textContent = r.ok ? 'Saved. Pages opened from now on use it.' : 'Not saved: ' + r.says;
    if (r.ok) this.load();
  },
};

onTab('settings', () => { if (authed) langSettings.load(); });
