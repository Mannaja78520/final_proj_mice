// ---- logging in -------------------------------------------------------
// hub.html had no element helper — every other line spells getElementById out.
// One here, used only by the login code, so nothing existing changes meaning.
function $(id){ return document.getElementById(id); }

// The gate is on the hub, not here: this only decides what the page SAYS.
// Hiding a button would be a lie anyway — the route is what is protected.
var authed = false;

// ONE place that knows whether somebody is signed in. Four places used to set
// `authed` and each had to remember every consequence itself; when the sign-in
// box was added three of them forgot it, so signing out left every card on
// screen unlocked. Adding the next consequence is one line, here.
function setAuthed(v){
  authed = !!v;
  $('loginCard').hidden = authed;
  try { localStorage.setItem('mice.hub.authed', authed ? '1' : '0'); } catch (e) { /* private mode */ }
  $('logoutBtn').hidden = !authed;
  if (!authed) {
    if ($('loginUser') && document.activeElement !== $('loginUser')) $('loginUser').value = '';
    if ($('loginPass') && document.activeElement !== $('loginPass')) $('loginPass').value = '';
  }
  // Cards marked data-needs-login show a sign-in box instead of themselves.
  // This page keeps its own login card rather than mounting MICELogin, because
  // it carries the first-run and locked-out banners no other page has.
  if (window.MICEGate) MICEGate.apply(authed);
}

// ---- the Guest switch, and the page a refused visitor asked for --------
var guestOn = false;

function paintGuestMode(on){
  guestOn = !!on;
  $('guestMode').classList.toggle('on', guestOn);
  $('guestModeState').textContent = guestOn ? 'โหมด Guest: เปิดอยู่' : 'โหมด Guest: ปิดอยู่';
  $('guestModeWhat').textContent = guestOn
    ? 'คนที่ไม่ได้เข้าสู่ระบบเปิดได้เฉพาะหน้า Guest และแอปที่เลือกให้ Guest'
    : 'ปุ่มแอปเปิดแอปได้ตามปกติ หน้า Guest เข้าได้จากปุ่ม ลิงก์ หรือ QR code';
  $('guestModeBtn').textContent = guestOn ? 'ปิดโหมด Guest' : 'เปิดโหมด Guest';
  $('guestModeBtn').disabled = false;
}

async function toggleGuestMode(){
  $('guestModeBtn').disabled = true;
  const a = await MICE.Api.post('/api/extensions/show', {on: !guestOn});
  if (a.ok) return paintGuestMode(!guestOn);
  paintGuestMode(guestOn);
  // 401: the wrapper below has already brought up the sign-in card
  if (!a.needLogin) $('guestModeWhat').textContent = a.says;
}

// /admin?next=/app/faces/ - show_mode.py sends a refused visitor here. Only a
// page of this hub: the whole address is returned, so "//other.host" cannot leave.
function nextPage(){
  const want = new URLSearchParams(location.search).get('next') || '';
  if (want[0] !== '/') return '';
  let u;
  try { u = new URL(want, location.origin); } catch (e) { return ''; }   // ?next=//[
  return u.origin === location.origin && u.pathname !== '/admin' ? u.href : '';
}

// The notice names the app a person pressed. Its path means nothing to them;
// it stays only when the hub's app list has no name for it.
async function nameNextPage(path){
  const ans = await MICE.Api.get('/api/apps');
  // app paths end in /; a refused page may lack it, or be a page inside the app
  const app = ans.ok && (ans.data.apps || []).find(x => x.path && (path + '/').startsWith(x.path.replace(/\/?$/, '/')));
  $('loginNextPage').textContent = app ? app.name || app.id : path;
}

// Calls to the hub go through MICE.Api (shared/web/MICE-ui.js): it never
// throws, so there is no empty catch, and its `says` is already in words.
async function refreshAuth(){
  const a = await MICE.Api.get('/api/whoami');
  if (!a.ok) return;          // unreachable: the module list says so already
  setAuthed(a.data.authed);
  paintGuestMode(a.data.showMode);
  const next = nextPage();
  if (next && (a.data.authed || !a.data.showMode)) return location.replace(next);
  $('loginNext').hidden = !next;
  if (next) nameNextPage(new URL(next).pathname);
  // The hub says so only to a browser on the hub PC itself, and only while a
  // shipped login still works: a stranger on the WiFi is never told it exists.
  const first = !!(a.data.shippedHint && !a.data.authed), fr = $('loginFirstRun');
  fr.style.visibility = '';        // top.html may have kept its room invisible until now
  fr.hidden = !first;
  try { localStorage.setItem('mice.hub.firstrun', first ? '1' : '0'); } catch (e) { /* private mode */ }
  if (a.data.locked_for > 0) showLock(a.data.locked_for);
}

function showLock(secs){
  const el = $('loginLock');
  el.hidden = false;
  $('loginErr').hidden = true;
  // The number comes from the hub. A page that counts down its own guess is
  // telling the operator something untrue while they are already annoyed.
  const tick = () => {
    if (secs <= 0){ el.hidden = true; return; }
    el.textContent = '⏳ Too many tries. Wait ' + secs + 's before trying again.';
    secs--; setTimeout(tick, 1000);
  };
  tick();
}

async function doLogin(ev){
  ev.preventDefault();
  const pass = $('loginPass').value;
  $('loginBusy').hidden = false;
  $('loginBtn').disabled = true;
  $('loginErr').hidden = true;
  // The user field is optional: a hub upgraded from the single-password
  // version has one account, and leaving it blank logs into that one.
  const who = $('loginUser') ? $('loginUser').value.trim() : '';
  const a = await MICE.Api.post('/api/login', {user: who, password: pass},
                                {timeout: 20000});
  $('loginBusy').hidden = true;
  $('loginBtn').disabled = false;
  if (a.ok){
    $('loginPass').value = '';
    setAuthed(true);                  // remembered before any page change
    const next = nextPage();
    if (next){
      // the shipped password asks for your own first; the page opens after that box
      if (!(window.MICEPassword && await MICEPassword.check())) return location.assign(next);
      openAfterPasswordBox(next);
    }
    // lets MICE-password.js offer "choose your own password" on the shipped one
    document.dispatchEvent(new CustomEvent('mice-login', {detail: {user: who}}));
    scan(true);                       // the page can do more now — show it
    pairPaint();                      // ...including pairing this PC
  } else if (a.data.locked_for > 0){
    showLock(a.data.locked_for);
  } else {
    $('loginErr').hidden = false;
    // A refusal carries the hub's own reason; no answer at all says so.
    $('loginErr').textContent = '⚠ ' + (a.status ? (a.data.error || 'that did not work') : a.says);
  }
}

function openAfterPasswordBox(next){
  const box = () => document.querySelector('[data-mice-password]');
  new MutationObserver((_, seen) => {
    // one box closes and the next opens a moment later: wait before leaving
    if (!box()) setTimeout(() => { if (!box()){ seen.disconnect(); location.assign(next); } }, 800);
  }).observe(document.body, {childList: true});
}

async function doLogout(){
  await MICE.Api.post('/api/logout');
  setAuthed(false);
  $('pairBox').hidden = true;           // its every button would now 401
}

// Any refused action reveals the card and says why, rather than failing
// silently or blaming the network. One wrapper, so a new call cannot forget.
(function(){
  const of = window.fetch.bind(window);
  window.fetch = async function(u, o){
    const r = await of(u, o);
    if (r.status === 401){
      setAuthed(false);
      $('loginErr').hidden = false;
      $('loginErr').textContent = '⚠ log in first — that action changes something';
      $('loginCard').scrollIntoView({block:'nearest'});
    }
    return r;
  };
})();
refreshAuth();

