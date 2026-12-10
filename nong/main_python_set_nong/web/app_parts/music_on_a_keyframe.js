// --- music on a keyframe ---
//
// A move's music is a cue the FILE already carries: `play: song.mp3` before
// the keyframe, `vol: 80` for the level (main.py cue_lines turns them into
// commands). Everything about playing them already works - the editor's job
// is only to make the two clickable, because a value somebody has to type
// into a YAML file is a bug on a screen made for designers.
//
// The track list is read from the ROBOT (its /music folder), so the picker
// can only ever offer files that are really on the card.
let musicList = null;        // null = never read, [] = card has no tracks
let musicNote = "";          // why the list is not usable, in plain words
let musicBusy = false;
function robotLinked() { return haveRobot(); }
const musOpen = new Set();   // which keyframes have the picker open

function keyCue(k, key) {
  const c = (k.cues || []).find(x => x.toLowerCase().startsWith(key + ":"));
  return c ? c.slice(c.indexOf(":") + 1).trim() : "";
}
function setKeyCue(k, key, val) {
  // other cue lines (rgb:, effect:, a step this editor does not know) are
  // kept exactly as they came in - this only ever rewrites the one key
  const rest = (k.cues || []).filter(x => !x.toLowerCase().startsWith(key + ":"));
  k.cues = val === "" ? rest : rest.concat(key + ": " + val);
  if (!k.cues.length) delete k.cues;
  bumpKeys();
}
// A play cue is `play: song.mp3` or `play: song.mp3 LOOP` — the file's own
// words, kept verbatim, so the repeat travels with the sequence and every way of
// running it obeys (the hub, the module's page, Run on robot). These two read the
// halves apart; a track name may contain spaces, so only a trailing LOOP counts.
function cueTrack(k) {
  return keyCue(k, "play").replace(/\s+LOOP$/i, "");
}
function cueLoop(k) {
  return /\s+LOOP$/i.test(keyCue(k, "play"));
}
function setCueTrack(k, track, loop) {
  setKeyCue(k, "play", track ? track + (loop ? " LOOP" : "") : "");
}
async function loadMusicList() {
  if (musicBusy || musicList) return;
  musicBusy = true;
  musicNote = "reading the robot's music folder…";
  try {
    // Any link will do. liveLinked() also needs the live tick, so with it off the
    // picker stayed locked and the volume with it (A26-49).
    if (!robotLinked()) throw new Error("offline");
    const r = await fetch("/api/dev/files?dir=/music&dev="
                          + encodeURIComponent(moduleDev()));
    const list = await r.json();
    musicList = list.map(f => f.n).filter(n => /\.(mp3|wav)$/i.test(n));
    musicNote = musicList.length ? "" :
      "no tracks on the robot's card yet — add one in the hub: " +
      "Modules ▸ Open module ▸ Files ▸ /music";
  } catch (e) {
    musicList = null;
    musicNote = "connect the robot to choose a track — it reads the /music "
              + "folder on its own card. What is already set is kept.";
  }
  musicBusy = false;
  renderTimeline();
}
// Put a track from THIS PC onto the robot's card, then choose it. Music is
// binary, so it cannot go through sdUpload() (that one encodes text) - it
// goes as raw bytes through the hub, which already knows how to reach this
// module over WiFi or down a cable. A browser holding the cable itself
// (Web Serial) has no hub path, and says so rather than failing quietly.
// `pick(name, whyNot)` chooses the track once it is on the card; by default it
// goes on keyframe k. A failed upload calls it with no name and the reason. The Shows tab passes its own, so a show's track comes the same way.
async function pickMusicFile(k, pick) {
  const inp = document.createElement("input");
  inp.type = "file";
  inp.accept = ".mp3,.wav,audio/mpeg,audio/wav";
  inp.onchange = () => {
    const f = inp.files && inp.files[0];
    if (f) uploadMusicFile(k, f, pick);
  };
  inp.click();
}
// The upload itself, given a file: separate from the dialog because a file
// picker cannot be opened by a script, and an upload path no check can reach
// is an upload path nothing guards.
// The robot's card takes a track name of English letters, digits, space, dot,
// _ and - only (the hub's SAFE_NAME, and the firmware's command line). A Thai
// name was refused, so it is renamed here and the new name is said out loud
// (user 2026-09-27, ฟอนลองแมปง.mp3). What is left of the name is kept; a name
// with nothing left becomes track-<month><day>-<hour><minute>.
function robotTrackName(name) {
  const ok = /^[A-Za-z0-9._ -]{1,80}$/;
  if (ok.test(name) && name[0] !== ".") return name;
  const dot = name.lastIndexOf(".");
  const ext = dot > 0 ? name.slice(dot).replace(/[^A-Za-z0-9.]/g, "") : "";
  let base = (dot > 0 ? name.slice(0, dot) : name).replace(/[^A-Za-z0-9._ -]+/g, "")
    .replace(/^[ ._-]+|[ .]+$/g, "");
  if (!/[A-Za-z0-9]/.test(base)) {
    const d = new Date(), two = n => String(n).padStart(2, "0");
    base = "track-" + two(d.getMonth() + 1) + two(d.getDate()) + "-" + two(d.getHours()) + two(d.getMinutes());
  }
  return (base.slice(0, 80 - ext.length) + ext);
}
async function uploadMusicFile(k, f, pick) {
  if (usbDirect()) {
    musicNote = "this browser is holding the cable itself, so the hub cannot "
              + "send the file. Connect through the hub, or add the track on "
              + "the module website: Files ▸ /music.";
    if (pick) pick("", musicNote);
    renderTimeline();
    return;
  }
  const stop = why => { musicNote = why; if (pick) pick("", why); renderTimeline(); };
  // LOGGED OUT BY A HUB RESTART. Sessions live in the hub's memory, so a
  // restarted hub refuses the upload - and a refused body over 4 MB is not
  // read (DRAIN_LIMIT), so the browser only saw "Failed to fetch" instead of
  // the reason (user 2026-09-27, a 4.2 MB mp3). Ask first, say it plainly.
  try {
    const w = await fetch("/api/whoami").then(r => r.json());
    if (!w.authed) {
      currentUser = null;              // the page still thought it was logged in
      showTab("robot");                // which opens the login card
      return stop("log in again first — the hub was restarted or your login ran "
        + "out. Log in on the card that just opened, then add the track again.");
    }
  } catch (e) { /* no answer: let the upload itself say what is wrong */ }
  const name = robotTrackName(f.name);
  const renamed = name !== f.name ? " (saved on the robot as " + name + " — its card "
    + "only takes English letters and numbers in a name)" : "";
  musicNote = "sending " + f.name + " to the robot…";
  if (pick && pick.busy) pick.busy(musicNote);
  renderTimeline();
  try {
    // The HUB sends it, on its own thread (background=1), and this page
    // watches /api/upload/progress. Over a cable a song is tens of thousands
    // of 120-byte commands; one request held open that long does not survive.
    const r = await fetch("/api/dev/upload?background=1&dir=/music&name="
                          + encodeURIComponent(name) + "&dev="
                          + encodeURIComponent(moduleDev()),
                          { method: "POST", body: await f.arrayBuffer() });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.error || j.ok === false)
      throw new Error(j.need_login ? "log in first" : (j.error || "HTTP " + r.status));
    const end = await watchUpload(name);
    if (end.error) throw new Error(end.error);
    musicList = null;                   // the card has one more file on it now
    await loadMusicList();
    if (pick) pick(name, "", renamed); else setKeyCue(k, "play", name);
    musicNote = name + " is on the robot's card — press ▶ to hear it" + renamed;
  } catch (e) {
    musicNote = "the track did not reach the robot: " + Mice.Words.plain(e).says;
    if (pick) pick("", musicNote);
  }
  renderTimeline();
}
// The wheel. A modal <dialog> over the whole page (user 2026-09-27: *show the
// wheel, how many percent, and say nothing else can be done - only send*):
// the robot's line is busy with the file, so anything clicked meanwhile would
// only queue behind it. Cancel is the one way out; the hub then removes the
// half-written file so a cut-off song is never left on the card.
function watchUpload(name) {
  let dlg = $("uploadDlg");
  if (!dlg) {
    dlg = document.createElement("dialog");
    dlg.id = "uploadDlg"; dlg.className = "askdlg updlg";
    dlg.setAttribute("aria-labelledby", "uploadTitle");
    dlg.innerHTML = '<h2 id="uploadTitle">Sending music to the robot</h2>'
      + '<div class="upwheel" id="uploadWheel" role="progressbar" aria-valuemin="0" '
      + 'aria-valuemax="100"><span id="uploadPct">0%</span></div>'
      + '<p class="mini" id="uploadText"></p>'
      + '<p class="mini">Please wait. Nothing else can be done until it is sent — '
      + 'the robot is busy taking the file.</p>'
      + '<div class="row"><button id="uploadCancel">Cancel sending</button></div>';
    document.body.appendChild(dlg);
  }
  const mb = n => (n / 1048576).toFixed(1) + " MB";
  return new Promise(resolve => {
    let done = false;
    const finish = s => { if (done) return; done = true; clearInterval(t); dlg.close(); resolve(s); };
    $("uploadCancel").disabled = false;
    $("uploadCancel").onclick = () => {
      $("uploadCancel").disabled = true;
      $("uploadText").textContent = "cancelling — taking the half-sent file back off the card…";
      fetch("/api/upload/cancel", { method: "POST" }).catch(() => {});
    };
    dlg.oncancel = e => e.preventDefault();          // Escape does not hide it
    const tick = async () => {
      let s;
      try { s = await fetch("/api/upload/progress").then(r => r.json()); }
      catch (e) { return; }                          // one missed poll is not an error
      const pct = s.total ? Math.floor(100 * s.sent / s.total) : 0;
      $("uploadWheel").style.setProperty("--p", pct);
      $("uploadWheel").setAttribute("aria-valuenow", pct);
      $("uploadPct").textContent = pct + "%";
      // time left from the speed so far - only once there is a speed to go on
      const secs = (Date.now() / 1000) - (s.started || 0);
      const left = s.sent > 0 && secs > 2 ? (s.total - s.sent) / (s.sent / secs) : 0;
      if (!$("uploadCancel").disabled)
        $("uploadText").textContent = name + " — " + mb(s.sent) + " of " + mb(s.total)
          + (left ? ", about " + (left >= 90 ? Math.round(left / 60) + " min" : Math.round(left) + " s") + " left" : "");
      if (!s.running) finish(s);
    };
    const t = setInterval(tick, 500);
    dlg.showModal();
    tick();
  });
}

// The picker for one keyframe: a track and a level, or plain words about why
// the list is not there. Shown when the ♪ is pressed, and whenever the move
// already has music - a show's sound must be visible without hunting for it.
function musicRow(k, i) {
  const row = document.createElement("div");
  row.className = "ktime kmusrow";
  const cur = cueTrack(k);
  const sel = document.createElement("select");
  sel.className = "kmustrack";
  sel.setAttribute("aria-label", "music for move " + (i + 1));
  const names = musicList ? musicList.slice() : [];
  if (cur && names.indexOf(cur) < 0) names.push(cur);   // keep what is set
  [["", "no music"]].concat(names.map(n => [n, n])).forEach(([v, label]) => {
    const o = document.createElement("option");
    o.value = v; o.textContent = label;
    if (v === cur) o.selected = true;
    sel.appendChild(o);
  });
  sel.disabled = !musicList && !cur;
  sel.title = musicList ? "the tracks on the robot's card"
                        : "the robot's track list could not be read";
  sel.onchange = () => {
    // keep the repeat when only the track changes, or ticking it then picking a
    // different song would quietly untick it again
    setCueTrack(k, sel.value, cueLoop(k));
    if (!sel.value) setKeyCue(k, "vol", "");   // no track, no level
    renderTimeline();
  };
  const vol = document.createElement("input");
  vol.type = "number"; vol.min = 0; vol.max = 100; vol.step = 5;
  vol.className = "kmusvol";
  vol.value = keyCue(k, "vol");
  vol.placeholder = "vol";
  vol.disabled = !cur;
  vol.title = cur ? "volume for this track, 0-100"
                  : "choose a track first, then set its volume";
  vol.onchange = () => {
    const v = vol.value === "" ? "" : String(Math.max(0, Math.min(100, Math.round(+vol.value || 0))));
    setKeyCue(k, "vol", v);
    renderTimeline();
  };
  // Repeat. Asked for 2026-09-10: *make can loop the music of that sequence
  // when select that sequence to run*. It is written into the sequence FILE, so
  // it holds however the show is started.
  const rep = document.createElement("label");
  rep.className = "kmusloop";
  const repChk = document.createElement("input");
  repChk.type = "checkbox";
  repChk.checked = cueLoop(k);
  repChk.disabled = !cur;
  rep.title = cur ? "Keep playing this track again and again until the show "
                    + "ends or you press Stop. It restarts in a blink, not as a "
                    + "seamless join."
                  : "choose a track first, then it can repeat";
  repChk.onchange = () => { setCueTrack(k, cur, repChk.checked); renderTimeline(); };
  rep.append(repChk, document.createTextNode(" repeat"));
  // Hear it, and add one — both from here, because the two things a person
  // wants while choosing music are to LISTEN to it and to put a new track on
  // the robot, and neither was worth walking to another page for.
  const play = document.createElement("button");
  play.type = "button"; play.className = "kmusbtn"; play.textContent = "▶";
  play.disabled = !cur || !robotLinked();
  play.title = !robotLinked() ? "connect the robot to hear it"
             : cur ? "play " + cur + " on the robot now, once through"
                   : "choose a track first";
  play.onclick = async () => {
    const v = keyCue(k, "vol");
    try {
      if (v !== "") await rawCmd("VOL " + v);
      musicNote = await rawCmd("PLAY " + cur);
    } catch (e) { musicNote = "the robot did not take it: " + Mice.Words.plain(e).says; }
    renderTimeline();
  };
  const stop = document.createElement("button");
  stop.type = "button"; stop.className = "kmusbtn"; stop.textContent = "■";
  stop.disabled = !robotLinked();
  stop.title = "stop the sound";
  stop.onclick = async () => {
    try { musicNote = await rawCmd("PLAY STOP"); } catch (e) { musicNote = Mice.Words.plain(e).says; }
    renderTimeline();
  };
  const add = document.createElement("button");
  add.type = "button"; add.className = "kmusbtn"; add.textContent = "＋";
  add.disabled = !robotLinked();
  add.title = robotLinked() ? "put a track from this PC onto the robot's card"
                           : "connect the robot to add a track";
  add.onclick = () => pickMusicFile(k);
  row.append(document.createTextNode("♪"), sel, vol, rep, play, stop, add);
  if (musicNote) {
    const n = document.createElement("span");
    n.className = "kmusnote";
    n.textContent = musicNote;
    row.appendChild(n);
  }
  return row;
}

function parseSeqYaml(text) {
  const out = { name: "", loop: false, allowOverAccel: false, next: "", speed: 0, keys: [], skipped: 0, cues: 0 };
  let curSpeed = 0;             // the speed in force at this point in the file
  // Non-pose steps (`play:`, `vol:`, `rgb:`) are CUES: kept in the editor's
  // own words and handed back to the file and to the hub, so a show edited
  // here keeps its music instead of losing it on the way through (A24-22).
  let pend = [];
  // buildYaml writes a move's name as an indented comment line above it. It
  // was thrown away with every other comment, so reopening a saved YAML lost
  // every move name. File-level comments (column 0) are not names.
  let pendName = "";
  for (const raw of text.split(/\r?\n/)) {
    const nm = raw.match(/^\s+#\s*(.*?)\s*$/);
    if (nm) { pendName = nm[1]; continue; }
    const line = raw.replace(/#.*$/, "").trimEnd();
    let m;
    if ((m = line.match(/^name:\s*(.+)$/))) out.name = m[1].trim();
    else if ((m = line.match(/^next:\s*(.+)$/))) out.next = m[1].trim();
    else if ((m = line.match(/^loop:\s*(true|false)/))) out.loop = m[1] === "true";
    else if ((m = line.match(/^allow_over_accel:\s*(true|false)/))) out.allowOverAccel = m[1] === "true";
    else if ((m = line.match(/^\s*-\s*pose:\s*"?([\d.\s]+?)(?:\s+T\s+(\d+))?"?\s*$/))) {
      const nums = m[1].trim().split(/\s+/).map(Number);
      // 8 = an OLD arms-only pose (before WAIST/SHRUG) — pad the two body
      // joints with 90 (neutral) so it still loads; 10 = a current pose.
      if ((nums.length === ARMJ || nums.length === NJ) && nums.every(n => !isNaN(n))) {
        while (nums.length < NJ) nums.push(90);
        const k = { pose: nums.map((v,i)=>clampJ(i,v)), t: m[2] ? +m[2] : 0, hold: 0 };
        // A time from the FILE is deliberately NOT pinned. Pinning it was
        // tried on 2026-09-23 and broke the thing every sequence relies on:
        // changing Show speed re-times a loaded sequence, which is what makes
        // a re-edit follow the new pace (check_sequences, "leaves its
        // neighbours alone"). A pin is for a time THIS person typed or pinned
        // in THIS session - that is what was asked for, and no more. Anyone
        // who wants a loaded time held presses the pin on it, once.
        // a speed step before this pose that differs from the sequence speed is
        // that MOVE's own speed, so it survives a round trip through the file
        if (curSpeed && curSpeed !== out.speed) k.dps = curSpeed;
        if (pend.length) { k.cues = pend; out.cues += pend.length; pend = []; }
        if (pendName) k.name = pendName;
        pendName = "";
        out.keys.push(k);
      } else out.skipped++;
    } else if ((m = line.match(/^\s*-\s*wait:\s*(\d+)/))) {
      if (out.keys.length) out.keys[out.keys.length - 1].hold = +m[1];
      else out.skipped++;
    } else if ((m = line.match(/^\s*-\s*speed:\s*([\d.]+)/))) {
      // the FIRST speed step is the sequence's own speed; later ones belong to
      // the move that follows them. Neither is an unsupported step.
      curSpeed = +m[1];
      if (!out.speed) out.speed = curSpeed;
    } else if (/^\s*-\s*pass\s*:/.test(line)) {
      // a `pass:` step is derived from the moves (motion_smooth.js) and is
      // written again on export: carried as a cue it would go stale
    } else if ((m = line.match(/^\s*-\s*([A-Za-z_][\w-]*):\s*"?(.*?)"?\s*$/))) {
      pend.push((m[1].toLowerCase() + ": " + m[2]).trim());
    } else if (/^\s*-\s/.test(line)) out.skipped++;   // not a step we can read
  }
  // cues after the last pose belong to the end of the show
  if (pend.length && out.keys.length) {
    out.keys[out.keys.length - 1].cuesAfter = pend;
    out.cues += pend.length;
  }
  return out;
}
function loadParsedSeq(p, sourceLabel) {
  if (!p.keys.length) {
    $("tlStat").textContent = "no pose steps found in " + sourceLabel;
    return;
  }
  keys = p.keys;
  bumpKeys();
  timelineUndo.reset();
  // The file's own speed comes back with it. Set it BEFORE filling in any
  // missing times (autoTime reads it), and never re-time the keyframes that
  // already carry a T — the times in the file are what the show was built on.
  if (p.speed >= 5) $("speedDps").value = Math.min(p.speed, slowestDps());
  for (let i = 0; i < keys.length; i++)
    if (!keys[i].t) keys[i].t = i ? autoTime(keys[i - 1].pose, keys[i].pose, keyDps(i)) : 1000;
  clampKeyTimes();
  $("loopChk").checked = p.loop;
  if (typeof overAccel !== "undefined") overAccel.set(!!p.allowOverAccel, { silent: true });
  $("seqNext").value = p.next || "";   // keep the chain when re-editing
  if (p.name) $("projName").value = p.name;
  selKey = 0;
  pose = [...keys[0].pose];
  poseChanged(false);
  renderTimeline();
  $("tlStat").textContent = `loaded ${keys.length} keyframes from ${sourceLabel}` +
    (p.speed >= 5 ? ` at its own ${Math.round(p.speed)} °/s` : "") +
    (p.cues ? ` with ${p.cues} music/light step(s), which play with the show and are written back on export` : "") +
    (p.skipped ? ` (${p.skipped} step(s) this editor does not read — kept only in the original file)` : "") +
    " — edit, then Save";
  // Just opened = matches the file. From the robot's SD it is not a file on
  // this PC, so saving it here still asks before replacing one.
  const local = sourceLabel.startsWith("sequences/")
    ? sourceLabel.slice(10).replace(/\.yaml$/, "") : "";
  markSaved(workSig(), local, p.skipped || 0);
}
async function editLocalSeq() {
  const f = $("seqList").value;
  if (!f) return;
  if (!(await askUnsaved("open " + f))) return;
  // A missing file must say so: its 404 body parsed as YAML reported
  // "no pose steps found", which reads like an empty sequence, not a wrong one.
  const r = await fetch("/api/loadseq?name=" + encodeURIComponent(f));
  if (!r.ok) {
    $("tlStat").textContent = "cannot read sequences/" + f + " — the hub answered "
      + r.status + ". Pick it in the list again, or refresh.";
    notice($("tlStat").textContent);
    return;
  }
  loadParsedSeq(parseSeqYaml(await r.text()), "sequences/" + f);
}
async function editSdSeq(fname) {
  if (!(await askUnsaved("open " + fname + " from the robot"))) return;
  try {
    const text = await sdDownload(fname);
    loadParsedSeq(parseSeqYaml(text), "robot SD " + fname);
  } catch (e) { $("tlStat").textContent = "cannot read " + fname + ": " + Mice.Words.plain(e).says; notice($("tlStat").textContent); }
}
// Play a SAVED sequence without first loading it for editing: the same
// loader Edit uses, then the same Play button — so it plays exactly like an
// edited sequence, through whichever clock applies (hub when hub-driven).
async function playSavedSeq(sourceLabel, getText) {
  const stat = $("tlStat");
  stat.textContent = "loading " + sourceLabel + "…";
  let text;
  try { text = await getText(); }
  catch (e) {
    stat.textContent = "cannot read " + sourceLabel + ": " + Mice.Words.plain(e).says;
    notice(stat.textContent);
    return;
  }
  if (!(await askUnsaved("play " + sourceLabel))) { stat.textContent = ""; return; }
  if (playing) togglePlay();          // swap timelines only while stopped
  const before = keys;
  loadParsedSeq(parseSeqYaml(text), sourceLabel);
  if (keys === before) return;        // nothing loaded — its message is shown
  playT = 0;                          // a fresh show starts at the top
  $("scrub").value = 0;
  togglePlay();
}
async function playLocalSeq() {
  const f = $("seqList").value;
  if (!f) { $("tlStat").textContent = "pick a saved sequence in the list first."; return; }
  await playSavedSeq("sequences/" + f, async () => {
    const r = await fetch("/api/loadseq?name=" + encodeURIComponent(f));
    if (!r.ok) throw new Error("the hub answered HTTP " + r.status
      + " — is sequences/" + f + " still there?");
    return r.text();
  });
}
async function playSdSeq(fname) {
  await playSavedSeq("robot SD " + fname, () => sdDownload(fname));
}
// Delete a saved YAML (user 2026-09-17). The hub moves it to
// sequences/.deleted/, so a mis-click can still be undone by hand.
// The picked PC file onto the robot, as it is (A44-3, user 2026-10-19: make
// sending or updating moves on the nong easy). No timeline is opened, so
// nothing unsaved is at risk; the same name on the robot is replaced.
async function putLocalSeqOnRobot() {
  const f = $("seqList").value;
  if (!f) { $("tlStat").textContent = "pick a saved YAML in the list first."; return; }
  if (!haveRobot()) {
    $("tlStat").textContent = "connect to the robot first (Robot tab).";
    notice($("tlStat").textContent);
    return;
  }
  try {
    const r = await fetch("/api/loadseq?name=" + encodeURIComponent(f));
    if (!r.ok) throw new Error("cannot read sequences/" + f + " (the hub answered " + r.status + ")");
    const yamlText = await r.text();
    if (typeof overAccel !== "undefined" && !overAccel.confirmRawYaml("UPLOAD it", yamlText)) return;
    $("tlStat").textContent = "saving " + f + " on the robot…";
    await sdUpload(f, yamlText);
    $("tlStat").textContent = f + " is saved on the robot. It can play it by itself now, "
      + "from the robot's list here or on its own page.";
    refreshSd();
  } catch (e) {
    $("tlStat").textContent = f + " was not saved on the robot: " + Mice.Words.plain(e).says;
    notice($("tlStat").textContent);
  }
}
async function deleteLocalSeq() {
  const f = $("seqList").value;
  if (!f) { $("tlStat").textContent = "pick a saved YAML in the list first."; return; }
  if (!confirm("Delete " + f + "?\n\nIt is moved to sequences/.deleted on this PC, not erased.")) return;
  try {
    const r = await fetch("/api/seqdelete", { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: f }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) throw new Error(j.need_login ? "log in first" : (j.error || "HTTP " + r.status));
    $("tlStat").textContent = f + " deleted (kept in sequences/.deleted).";
    await refreshSeqs();
    seqsChanged();
  } catch (e) {
    $("tlStat").textContent = "could not delete " + f + ": " + Mice.Words.plain(e).says;
    notice($("tlStat").textContent);
  }
}
async function refreshSeqs() {
  const r = await fetch("/api/list?kind=sequences").then(r => r.json());
  const sel = $("seqList");
  sel.innerHTML = "<option value=''>Open saved YAML…</option>";
  (r.files || []).filter(f => f.endsWith(".yaml")).forEach(f => {
    const o = document.createElement("option"); o.value = o.textContent = f; sel.appendChild(o);
  });
}
