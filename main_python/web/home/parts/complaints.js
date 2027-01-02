// An automatic freeze report is "STUDIO FREEZE {json}" - numbers, not words
// (a newcomer saw the raw JSON, 2026-11-21). The list says it plainly; the detail
// view still holds the full text.
function plainReport(text){
  var m = /^STUDIO FREEZE\s*(\{.*\})\s*$/s.exec(text);
  if(!m) return text;
  try{
    var d = JSON.parse(m[1]);
    var sec = Math.round((d.gapMs || 0) / 100) / 10;
    return window.MICELang && window.MICELang.current() === 'th'
      ? 'Studio ไม่ตอบสนอง ' + sec + ' วินาที (ส่งอัตโนมัติ)'
      : 'Studio stopped answering for ' + sec + ' s (sent automatically)';
  }catch(e){ return 'Studio stopped answering for a moment (sent automatically)'; }
}
// ---- complaints screen --------------------------------------------------
// Loads /api/reports, renders newest first. One line per report, click for full.
// Shows English translation (text_en) in the list, original + translation in detail.
// Fixed / Not-a-problem closes it (updates status, file stays).
async function loadComplaints(){
  var el = document.getElementById('complaintsList');
  if(!el) return;
  el.textContent = 'loading…';
  try{
    const res = await fetch('/api/reports');
    const r = await res.json().catch(() => ({}));
    if (!res.ok || r.ok === false) throw new Error((r && r.error) || ('HTTP ' + res.status));
    var list = r.reports || [];
    if(!list.length){
      el.innerHTML = '<div class="mini">No reports yet.</div>';
      return;
    }
    el.innerHTML = '';
    // 93 rows drawn at once on 2026-11-23 (most are automatic "stopped answering"
    // notes), a page a phone has to scroll for a minute: show a screenful, ask for more.
    var PAGE = 40, shown = 0;
    function drawMore(){
      var old = el.querySelector('.more-reports');
      if(old) old.remove();
      list.slice(shown, shown + PAGE).forEach(drawRow);
      shown = Math.min(list.length, shown + PAGE);
      if(shown < list.length){
        var more = document.createElement('button');
        more.className = 'secondary more-reports';
        more.textContent = 'Show older reports';
        more.onclick = drawMore;
        el.appendChild(more);
      }
    }
    function drawRow(rep){
      var row = document.createElement('div');
      row.className = 'mod';
      row.style.cursor = 'pointer';
      row.style.borderLeftColor = rep.status === 'fixed' ? 'var(--ok)' :
                                    rep.status === 'not-a-problem' ? 'var(--mut)' : 'var(--warn)';
      // Use English translation for the preview
      var displayText = plainReport(rep.text_en || rep.text || '');
      var short = displayText.slice(0, 120);
      if(displayText.length > 120) short += '…';
      var pic = rep.images ? ' 🖼' + (rep.images > 1 ? rep.images : '') : '';
      row.innerHTML =
        '<span class="nm">' + esc(rep.time ? rep.time.replace('T', ' ').slice(0, 19) : '?') + '</span>' +
        '<span class="ip tech">' + esc(rep.module || 'no module') + '</span>' +
        '<span class="mini" style="flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' +
          esc(short) + esc(pic) + '</span>';
      row.onclick = function(){ openComplaintDetail(rep); };
      // The whole row answers a click, so it must say where the keyboard does
      // the same job: a real button inside it, named by data-keyboard.
      row.dataset.keyboard = 'button';
      var open = document.createElement('button');
      open.className = 'linky';
      open.textContent = 'Open';
      open.title = 'Read the full report and reply';
      open.onclick = function(){ openComplaintDetail(rep); };
      row.appendChild(open);
      el.appendChild(row);
    }
    drawMore();
  }catch(e){
    el.textContent = 'Failed to load: ' + MICE.Words.plain(e).says;
  }
}

function openComplaintDetail(rep){
  var m = document.getElementById('reportModal');
  if(!m) return;
  document.getElementById('reportTitle').textContent = '📋 Complaint detail';
  var t = document.getElementById('reportText');
  // Show both original and English translation
  var original = rep.text || '';
  var translated = rep.text_en || '';
  if (translated && translated !== original && translated !== "(translation unavailable)") {
    t.value = 'Original:\n' + original + '\n\nEnglish:\n' + translated;
  } else {
    t.value = original;
  }
  t.readOnly = true;
  var chk = document.getElementById('reportAttachDiag');
  chk.hidden = true;
  var busy = document.getElementById('reportBusy');
  if(busy) busy.classList.remove('show');
  var send = document.getElementById('reportSend');
  if(send){ send.hidden = true; }
  // Add status buttons
  var actions = m.querySelector('.report-actions');
  if(actions){
    var old = actions.querySelector('.status-btns');
    if(old) old.remove();
    var btns = document.createElement('div');
    btns.className = 'status-btns';
    btns.style.display = 'flex';
    btns.style.gap = '8px';
    btns.style.marginTop = '8px';
    var st = rep.status || 'open';
    ['fixed', 'not-a-problem', 'open'].forEach(function(s){
      var b = document.createElement('button');
      b.className = (st === s ? 'primary' : 'secondary');
      b.style.flex = '1';
      b.textContent = s === 'fixed' ? '✓ Fixed' : s === 'not-a-problem' ? '⦻ Not a problem' : '↺ Reopen';
      b.onclick = function(){ setComplaintStatus(rep.id, s); };
      btns.appendChild(b);
    });
    actions.insertBefore(btns, actions.firstChild);
    offerAiFix(rep, actions, btns);
  }
  // Pictures sent with the report (one tap opens it full size in a new tab)
  var bar = document.getElementById('reportPicBar');
  var hint = document.getElementById('reportPicHint');
  if(bar) bar.hidden = true;
  if(hint) hint.hidden = true;
  var pics = document.getElementById('reportPics');
  if(pics){
    pics.innerHTML = '';
    pics.className = 'report-pics big';
    for(var i = 0; i < (rep.images || 0); i++){
      var url = '/api/report/image?id=' + encodeURIComponent(rep.id) + '&n=' + i;
      var a = document.createElement('a');
      a.className = 'report-pic'; a.href = url; a.target = '_blank'; a.rel = 'noopener';
      var im = document.createElement('img');
      im.src = url; im.alt = 'Picture ' + (i + 1) + ' of this report';
      a.appendChild(im); pics.appendChild(a);
    }
  }
  m.hidden = false;
}

// "Send to AI to fix" (user 2026-12-24): shown only when the hub says so (signed in, on a PC that has
// Prasan). The first tap only opens the words for editing; they go to a public repository.
async function offerAiFix(rep, actions, box){
  var old = actions.querySelector('.ai-fix');
  if(old) old.remove();
  var wrap = document.createElement('div');
  wrap.className = 'ai-fix';
  var mine = rep.id;
  actions.dataset.report = mine;
  var show = false;
  try{ show = (await (await fetch('/api/report/fix')).json()).show === true; }catch(e){ return; }
  // Another report may have been opened while the hub answered.
  if(!show || actions.dataset.report !== mine || !box.isConnected) return;
  var said = document.createElement('div');
  said.className = 'mini';
  said.setAttribute('role', 'status');
  if(rep.sent){
    said.textContent = 'Sent to AI. A person merges its draft pull request.';
    var name = document.createElement('div');
    name.className = 'mini tech';
    name.textContent = rep.sent;
    wrap.appendChild(said);
    wrap.appendChild(name);
    actions.insertBefore(wrap, box.nextSibling);
    return;
  }
  var go = document.createElement('button');
  go.className = 'secondary';
  go.textContent = '🤖 Send to AI to fix';
  var armed = false;
  go.onclick = async function(){
    var t = document.getElementById('reportText');
    if(!armed){
      armed = true;
      t.value = rep.text_en && rep.text_en !== '(translation unavailable)' ? rep.text_en : (rep.text || '');
      t.readOnly = false;
      said.textContent = 'These words go to GitHub, which everyone can read. Remove names and private details, then send.';
      go.textContent = 'Send these words to AI';
      go.className = 'primary';
      t.focus();
      return;
    }
    go.disabled = true;
    said.textContent = 'Sending…';
    try{
      var r = await fetch('/api/report/fix', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({id: mine, text: t.value})});
      var back = await r.json().catch(function(){ return {}; });
      if(r.ok && back.ok){
        rep.sent = back.name;
        // Another report may be open by now: leave its box alone.
        if(actions.dataset.report !== mine || !box.isConnected) return;
        t.readOnly = true;
        offerAiFix(rep, actions, box);
        return;
      }
      said.textContent = back.need_login ? 'log in first — the button at the top right — then set it again'
        : (back.error || 'the hub would not change it');
    }catch(e){
      said.textContent = 'the hub is not answering. Check it is still running, then try again.';
    }
    go.disabled = false;
  };
  wrap.appendChild(go);
  wrap.appendChild(said);
  actions.insertBefore(wrap, box.nextSibling);
}

async function setComplaintStatus(id, status){
  // The ANSWER decides, not the fact that a request was sent. This closed the
  // box and reloaded the list whatever came back, so a refusal (not logged in,
  // hub busy) read as saved (panel finding, verified 2026-09-08).
  const el = document.getElementById('reportSaid');
  try{
    const r = await fetch('/api/reports', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({id: id, status: status})
    });
    const said = await r.json().catch(() => ({}));
    if (!r.ok || said.ok === false){
      const why = said.need_login
        ? 'log in first — the button at the top right — then set it again'
        : (said.error || 'the hub would not change it');
      if (el) el.textContent = why; else alert(why);
      return;
    }
    closeReport();
    loadComplaints();
  }catch(e){
    const why = 'the hub is not answering. Check it is still running, then try again.';
    if (el) el.textContent = why; else alert(why);
  }
}

// Report modal — anyone can send, no login, stored machine-local, never promoted.
// Lost with a duplicate-closeReport cleanup on 2026-08-25 and restored from
// patch 0003: closeReport() first so a complaint's retitled heading never
// leaks onto a fresh report.
var reportOpener = null;   // who opened it, so closing hands the keyboard back there
function openReport(){
  var from = document.activeElement;
  closeReport();
  reportOpener = from && from !== document.body ? from : null;
  var m = document.getElementById('reportModal');
  if(!m) return;
  m.hidden = false;
  var t = document.getElementById('reportText');
  if(t){ t.focus(); }
}
function closeReport(){
  var m = document.getElementById('reportModal');
  var wasOpen = m && !m.hidden;
  if(m) m.hidden = true;
  if(wasOpen && reportOpener && reportOpener.focus) reportOpener.focus();
  reportOpener = null;
  // complaint detail retitles the modal - without this reset the next
  // report opens under yesterday's heading
  var title = document.getElementById('reportTitle');
  if(title) title.textContent = '🐛 Report a problem';
  var t = document.getElementById('reportText');
  if(t){ t.value = ''; t.readOnly = false; }
  var chk = document.getElementById('reportAttachDiag');
  if(chk){ chk.hidden = false; chk.checked = true; }
  var pbar = document.getElementById('reportPicBar');
  var phint = document.getElementById('reportPicHint');
  var pbox = document.getElementById('reportPics');
  if(pbar) pbar.hidden = false;
  if(phint) phint.hidden = false;
  if(pbox) pbox.className = 'report-pics';
  clearReportPictures();
  var busy = document.getElementById('reportBusy');
  if(busy) busy.classList.remove('show');
  var send = document.getElementById('reportSend');
  if(send){ send.hidden = false; send.disabled = false; send.textContent = 'Send report'; }
  var actions = m && m.querySelector('.report-actions');
  if(actions){
    var btns = actions.querySelector('.status-btns');
    if(btns) btns.remove();
    var fix = actions.querySelector('.ai-fix');
    if(fix) fix.remove();
    delete actions.dataset.report;
  }
}
onTab('complaints', loadComplaints);
