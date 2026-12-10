// The picker fills itself from the stylesheet - see shared/web/mice.js. The
// page does not know which themes exist, and must not: that is the whole point
// of keeping them in one file. The technical switch is the shared one in the
// head (MICEAdv + MICE.TopBar), the same on every page.
// The theme gallery is themes.js; the shared picker on other pages still reads the stylesheet.
function paintSettings(){
  loadUsers();
  if (authed) resourceView.load();
  $('setWho').textContent = authed
    ? ('Logged in on ' + (MY_PC || 'this PC') + ' — you can move, flash and delete.')
    : ('Not logged in' + (MY_PC ? ' on ' + MY_PC : '') + ' — you can look at '
       + 'everything, but changing anything needs the hub password.');
}

onTab('settings', paintSettings);

class ResourceSettingsView {
  constructor() {
    this.revision = null; this.loading = false;
    window.addEventListener('mice-resource-change', () => {
      const select = document.getElementById('resourceDisplay');
      if (select && window.MICEResources) select.value = window.MICEResources.mode;
    });
  }
  async request(options) {
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 6000);
    try {
      const response = await fetch('/api/resources', Object.assign({signal: controller.signal}, options));
      const data = await response.json();
      if (!response.ok || data.ok === false) throw Error(data.error || 'อ่านหรือบันทึกค่าไม่ได้');
      return data;
    } finally { clearTimeout(timer); }
  }
  select(id, choices, value) {
    const box = document.getElementById(id); box.textContent = '';
    choices.forEach(p => { const option = document.createElement('option'); option.value = p.id; option.textContent = p.label; box.appendChild(option); });
    box.value = value;
  }
  async load() {
    if (this.loading) return; this.loading = true;
    try {
      const data = await this.request(); this.revision = data.revision;
      this.select('resourceMode', [{id:'auto',label:'อัตโนมัติ'}].concat(data.choices.profiles), data.settings.mode);
      this.select('resourceDevice', data.choices.devices, data.settings.device);
      const advanced = document.getElementById('resourceAdvanced'); advanced.textContent = '';
      const labels = {cpuThreads:'จำนวนเธรด (0 = อัตโนมัติ)', workers:'งานแปลพร้อมกัน / งานฟังต่อโมเดล (0 = อัตโนมัติ)', ramReserveMiB:'RAM ที่เว้นไว้ (MiB)', vramReserveMiB:'VRAM ที่เว้นไว้เพิ่ม (MiB, 0 = อัตโนมัติตามการ์ด)'};
      Object.keys(data.choices.limits).forEach(key => {
        const label = document.createElement('label'), input = document.createElement('input');
        label.textContent = labels[key] || key; input.type = 'number'; input.id = 'resource_' + key;
        input.min = data.choices.limits[key][0]; input.max = data.choices.limits[key][1]; input.step = '1';
        input.value = data.settings[key]; label.appendChild(input); advanced.appendChild(label);
      });
      this.settings = data.settings;
      this.showAiDevices(data.aiJobs);
      // Built from separate pieces, each its own text node: the language packs translate whole
      // texts, so one string made of Thai + values stayed Thai in English (found 2026-11-23).
      const sum = document.getElementById('resourceSummary'), eff = data.effective;
      sum.textContent = '';
      ['ค่าที่จะใช้กับการโหลดใหม่:', eff.label, ' · ' + eff.device.toUpperCase() + ' · ' + eff.cpuThreads, 'เธรด', ' · ' + eff.workers, 'งานแปล / งานฟังต่อโมเดล']
        .forEach(txt => { const sp = document.createElement('span'); sp.textContent = txt; sum.appendChild(sp); sum.appendChild(document.createTextNode(' ')); });
      document.getElementById('resourceNotice').textContent = data.notice;
      document.getElementById('resourceStatus').textContent = data.effective.warning || 'พร้อมใช้กับการโหลดงานครั้งถัดไป';
      const client = window.MICEResources;
      if (client) {
        this.select('resourceDisplay', [{id:'auto',label:'อัตโนมัติ'}].concat(client.registry.profiles || []), client.mode);
        document.getElementById('resourceDisplay').onchange = event => client.setMode(event.target.value);
      }
    } catch (error) { document.getElementById('resourceStatus').textContent = 'อ่านค่าไม่ได้ ลองโหลดค่าปัจจุบันอีกครั้ง: ' + error.message; }
    finally { this.loading = false; }
  }
  showAiDevices(report) {
    const status = document.getElementById('aiDeviceStatus');
    const details = document.getElementById('aiDeviceDetails');
    status.textContent = ''; details.textContent = '';
    status.hidden = details.hidden = !report || !report.jobs;
    if (status.hidden) return;
    const labels = {
      stt: 'Speech recognition', face: 'Face recognition', llm: 'Local answers',
      cpu: 'Processor', cuda: 'NVIDIA graphics', gpu: 'Graphics chip', npu: 'AI chip',
      default: 'App default', hardware: 'matched to this computer', fallback: 'default choice',
      pending: 'checking in the background', measured: 'based on a local check',
      partner: 'chosen by the face app', unavailable: 'device check unavailable'
    };
    const add = (host, text) => {
      const span = document.createElement('span');
      span.textContent = text; host.appendChild(span);
    };
    Object.entries(report.jobs).forEach(([job, row], index) => {
      if (index) add(status, ' \u00b7 ');
      const device = String(row.device).split(/[.+]/)[0].toLowerCase();
      add(status, labels[job] || job);
      add(status, ': ');
      add(status, labels[device] || labels.default);
      add(status, ' (');
      add(status, labels[row.reason] || labels.fallback);
      add(status, ')');
    });
    const technical = (report.adapters || []).map(a => [a.name, a.driver].filter(Boolean).join(' / '));
    Object.entries(report.jobs).forEach(([job, row]) => {
      const info = [row.device, row.version, ...((row.openvino || []).map(d => d.join(' / '))), row.detail]
        .filter(Boolean).join(' / ');
      technical.push(job + ': ' + info);
    });
    details.textContent = technical.join(' \u00b7 ');
  }
  async save() {
    if (!this.settings || !this.revision || this.saving) return;
    this.saving = true; document.getElementById('resourceSave').disabled = true;
    try {
      const settings = Object.assign({}, this.settings, {mode: document.getElementById('resourceMode').value, device: document.getElementById('resourceDevice').value});
      Object.keys(settings).filter(k => k !== 'mode' && k !== 'device').forEach(k => { settings[k] = Number(document.getElementById('resource_' + k).value); });
      await this.request({method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({settings,revision:this.revision})});
      await this.load();
      document.getElementById('resourceStatus').textContent += ' · บันทึกแล้ว งานที่เปิดอยู่ยังใช้ค่าเดิม';
    } catch (error) { document.getElementById('resourceStatus').textContent = 'ยังไม่ได้บันทึก ค่าที่กรอกยังอยู่: ' + error.message; }
    finally { this.saving = false; document.getElementById('resourceSave').disabled = false; }
  }
}
const resourceView = new ResourceSettingsView();
