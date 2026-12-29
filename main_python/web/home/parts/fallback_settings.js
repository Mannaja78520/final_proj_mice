/* Hub Settings: customizable 404 / app-unavailable screen editor and live preview. */
(function () {
  var loaded = false;
  var dirty = false;
  var state = {
    text: '',
    color: '#ffffff',
    bg_color: '#111827',
    bg_transparent: false,
    border_color: '',
    text_outline: '',
    size: 28,
    width_pct: 0,
    scroll: false
  };

  function el(id) { return document.getElementById(id); }

  function renderPreview() {
    var boxWrap = el('fallbackBox');
    var stage = el('fbPrevStage');
    var box = el('fbPrevBox');
    if (!stage || !box) return;
    if (boxWrap && !boxWrap.open) {
      box.textContent = '';
      return;
    }
    var text = (state.text || '').trim() || 'ขณะนี้ไม่สามารถใช้งานได้กรุณาติดต่อ staff ของงาน';
    stage.style.background = state.bg_transparent ? '#0f172a' : state.bg_color;
    box.style.color = state.color;
    box.style.background = state.bg_transparent ? 'transparent' : state.bg_color;
    box.style.border = state.border_color ? ('2px solid ' + state.border_color) : 'none';
    box.style.webkitTextStroke = state.text_outline ? ('0.08em ' + state.text_outline) : '';
    box.style.paintOrder = state.text_outline ? 'stroke fill' : '';
    box.style.fontSize = Math.max(12, Math.round(state.size * 0.7)) + 'px';
    box.style.width = state.width_pct > 0 ? (state.width_pct + '%') : (state.scroll ? '100%' : 'auto');
    box.textContent = '';
    if (state.scroll) {
      var line = text.replace(/\s*\n+\s*/g, '  •  ');
      var mq = document.createElement('div');
      mq.className = 'fbMarquee';
      var tr = document.createElement('div');
      tr.className = 'fbTrack';
      tr.style.animationDuration = Math.max(8, Math.round(line.length * 0.16)) + 's';
      var s1 = document.createElement('span');
      s1.className = 'fbItem';
      s1.textContent = line;
      var s2 = document.createElement('span');
      s2.className = 'fbItem fbDup';
      s2.setAttribute('aria-hidden', 'true');
      s2.textContent = line;
      tr.appendChild(s1);
      tr.appendChild(s2);
      mq.appendChild(tr);
      box.appendChild(mq);
    } else {
      var p = document.createElement('p');
      p.className = 'fbMsg';
      p.textContent = text;
      box.appendChild(p);
    }
  }

  function syncForm() {
    if (!el('fbText')) return;
    el('fbText').value = state.text || '';
    el('fbCount').textContent = String((state.text || '').length);
    el('fbColor').value = state.color || '#ffffff';
    el('fbBg').value = state.bg_color || '#111827';
    el('fbBgTrans').checked = !!state.bg_transparent;
    el('fbBorderOn').checked = !!state.border_color;
    el('fbBorderWrap').hidden = !state.border_color;
    if (state.border_color) el('fbBorder').value = state.border_color;
    el('fbOutlineOn').checked = !!state.text_outline;
    el('fbOutlineWrap').hidden = !state.text_outline;
    if (state.text_outline) el('fbOutline').value = state.text_outline;
    el('fbScroll').checked = !!state.scroll;
    el('fbSize').value = String(state.size || 28);
    el('fbSizeVal').textContent = String(state.size || 28);
    el('fbWidth').value = String(state.width_pct || 0);
    el('fbWidthVal').textContent = (state.width_pct || 0) + '%';
    renderPreview();
  }

  function readForm() {
    dirty = true;
    var w = parseInt(el('fbWidth').value, 10) || 0;
    state = {
      text: el('fbText').value,
      color: el('fbColor').value,
      bg_color: el('fbBg').value,
      bg_transparent: !!el('fbBgTrans').checked,
      border_color: el('fbBorderOn').checked ? el('fbBorder').value : '',
      text_outline: el('fbOutlineOn').checked ? el('fbOutline').value : '',
      size: parseInt(el('fbSize').value, 10) || 28,
      width_pct: w < 10 ? 0 : w,
      scroll: !!el('fbScroll').checked
    };
    el('fbCount').textContent = String(state.text.length);
    el('fbBorderWrap').hidden = !el('fbBorderOn').checked;
    el('fbOutlineWrap').hidden = !el('fbOutlineOn').checked;
    el('fbSizeVal').textContent = String(state.size);
    el('fbWidthVal').textContent = (state.width_pct || 0) + '%';
    renderPreview();
  }

  function loadFallback() {
    fetch('/api/fallback').then(function (r) { return r.json(); }).then(function (d) {
      if (!dirty && d && d.ok && d.fallback) {
        state = d.fallback;
        syncForm();
      }
    }).catch(function () {});
  }

  function bindFallback() {
    if (loaded || !el('fbText')) return;
    loaded = true;
    var boxWrap = el('fallbackBox');
    if (boxWrap) boxWrap.addEventListener('toggle', renderPreview);
    ['fbText', 'fbColor', 'fbBg', 'fbBgTrans', 'fbBorderOn', 'fbBorder',
      'fbOutlineOn', 'fbOutline', 'fbScroll', 'fbSize', 'fbWidth'].forEach(function (id) {
      var node = el(id);
      if (node) {
        node.addEventListener('input', readForm);
        node.addEventListener('change', readForm);
      }
    });
    el('fbSave').addEventListener('click', function () {
      readForm();
      var say = el('fbSay');
      say.textContent = 'Saving…';
      fetch('/api/fallback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(state)
      }).then(function (r) { return r.json(); }).then(function (d) {
        if (d && d.ok && d.fallback) {
          dirty = false;
          state = d.fallback;
          syncForm();
          say.textContent = 'Saved.';
        } else {
          say.textContent = (d && d.error) || 'Could not save.';
        }
      }).catch(function () { say.textContent = 'Could not save.'; });
    });
    el('fbReset').addEventListener('click', function () {
      var say = el('fbSay');
      fetch('/api/fallback/reset', { method: 'POST' })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (d && d.ok && d.fallback) {
            dirty = false;
            state = d.fallback;
            syncForm();
            say.textContent = 'Reset to default.';
          } else {
            say.textContent = (d && d.error) || 'Could not reset.';
          }
        }).catch(function () { say.textContent = 'Could not reset.'; });
    });
  }

  if (typeof onTab === 'function') {
    onTab('settings', function () {
      bindFallback();
      loadFallback();
    });
  }
})();
