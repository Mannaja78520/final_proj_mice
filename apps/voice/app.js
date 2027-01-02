"use strict";
// The page's sections, in the side list (MICE.Tabs). A new section is one
// entry here and one element with data-pane="<id>" in index.template.html.
const VOICE_TABS = [
  {id: "talk", label: "Talk", icon: "🎤"}, {id: "answers", label: "Answers", icon: "📝"},
  {id: "voice", label: "Voice", icon: "🔊"}, {id: "listen", label: "Listening", icon: "👂"},
  {id: "services", label: "Who does it", icon: "🧩"}, {id: "who", label: "Personality", icon: "🙂"},
  {id: "faces", label: "Faces", icon: "👤"}, {id: "questions", label: "Questions", icon: "📊"},
  {id: "adv", label: "Advanced", icon: "⚙", tech: true}];

// one text node per word: the language pack looks up each node by itself
const addText = (el, ...words) => words.forEach(w => el.appendChild(document.createTextNode(w)));

class VoiceApp extends (typeof MICE !== 'undefined' && MICE.App ? MICE.App : Object) {
  constructor() {
    // The bundle is loaded in <head>; create Status lazily after the DOM exists.
    super('voice');
    this.$ = id => document.getElementById(id);
    this.rec = null;
    this.ch = null;
    this.convActive = false;
    this.faqs = null;
    this.cfg = null;
    this.convAnalyser = null;
    this.convSession = 0;
    this.convAbort = null;
    this.convHistory = [];
    this.mvTimer = null;
    this.mvBtn = null;
    this.editAt = -1;
    this.seqs = [];
    this.robots = [];
    this.pollTimer = null;
    this.initialized = false;
    this.askLang = "";                    // "" = any language; else the one held to
    this.sheet = [];                      // the answers sheet: [{item, dirty}]
    this.voicesByLang = {};               // every voice per language, from the helper
    this.moveEnabled = true;
    this.globalRobot = "";
    this.currentPerson = "";
    this._faceInterval = null;
    this.CAM_KEY = "mice_voice_camera";   // this browser's own camera choice
    this.camStream = null;
    this.camLoop = null;
    this.camDefaultLabel = "";            // what the face app already saved
    this.camSeconds = 5;                  // config/voice.json face.autoSeconds
    this.camStations = [];                // cameras the face app already watches
    this.camStation = "";                 // the one being read, if any
    this.lookRefused = null;              // {why, detail}: the face app would keep a frame
    this.helperReady = false;             // true only after /api/voice/health returns ok
    this.authed = null;                   // null = unknown, false = signed out, true = signed in
  }


  // The head's one status line (MICE.Status, MICE-ui.js); plain text where the
  // shared parts are not loaded (a check runs this class in node).
  say(msg, kind = "ready", tech = ""){
    const M = globalThis.MICE;
    if (M && M.Status) {
      const status = this.status || this._status || (this._status = new M.Status("stat"));
      return (status[kind] || status.ready).call(status, msg, tech);
    }
    this.$("stat").textContent = msg;
  }

  // Any language, or the one every question is held to (the Language box).
  get autoDetect(){ return !this.askLang; }

  // One look at a time: a slow answer must not pile up behind the timer.
  async pollFace(){
    if (this.facePolling || !this.helperReady || !this.facesOn()) return;
    this.facePolling = true;
    try {
      // With a station picked, ask who THAT camera sees - the face app is
      // already watching it, so Voice reads the result instead of opening
      // a second camera on the same lens.
      const q = this.camStation ? "?camera=" + encodeURIComponent(this.camStation) : "";
      const r = await fetch("/api/voice/face" + q).then(res => res.json()).catch(() => null);
      if (r && r.ok) {
        if (r.off) return this.showFaces(false);  // switched off elsewhere
        this.updateFace(r.person || "");
        if (r.watcher === false) this.startWatcher();
      }
    } catch(e) {
    } finally {
      this.facePolling = false;
    }
  }

  // Use faces (user 2026-10-15: *let me choose to use faces or not*). Off:
  // no camera, no name, no watcher, nothing waited on - the helper answers
  // the plain way. Saved at once as face.on, alone (the helper merges it).
  facesOn(){
    const box = this.$("faceOn");
    return !box || box.checked !== false;
  }

  showFaces(on){
    const box = this.$("faceOn");
    if (box) box.checked = on;
    const tools = this.$("faceTools");
    if (tools) tools.hidden = !on;
    if (on) return;
    if (this.camLoop) { clearInterval(this.camLoop); this.camLoop = null; }
    ["autoFace", "camShow"].forEach(id => { const b = this.$(id); if (b) b.checked = false; });
    this.stopImg();
    this.closeCam();
    this.updateFace("");
  }

  async toggleFaces(){
    const on = this.facesOn();
    this.showFaces(on);
    if (this.cfg) (this.cfg.face = this.cfg.face || {}).on = on;
    let r = null;
    try {
      r = await fetch("/api/voice/config", {method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({config: {face: {on}}, revision: this.profileRevision})});
    } catch (e) { r = null; }
    if (r && r.ok) {
      this.profileRevision = (await r.json()).revision || this.profileRevision;
      this.say(on ? "Faces on: people it knows are greeted by name."
                  : "Faces off: no camera and no names — answers come at once.");
      if (on) { this.loadCamera(); this.pollFace(); }
      return;
    }
    this.say(r && r.status === 401 ? "Turning faces on or off needs a login — log in at the top."
                                   : "That did not save — try again.", "warn");
  }

  // Why Voice was slow (user 2026-10-15 *voice checks who it is very slowly,
  // the app does it fast*): with our face watcher not running, each look
  // read the face app's history - 2.5 s a call - instead of its live feed.
  // So the page starts the watcher itself (only ours, never the face app),
  // once per page, and names then arrive as fast as the face app sees them.
  async startWatcher(){
    if (this.watcherAsked) return;
    this.watcherAsked = true;
    let r = null;
    try {
      r = await fetch("/api/faces/start?only=watcher", {method: "POST", cache: "no-store"})
            .then(res => res.json());
    } catch (e) { r = null; }
    if (r && r.ok) return this.say("Names now come straight from the face app's live camera.");
    this.say("Names may show slowly: the face watcher could not be started.", "warn",
             (r && (r.watcherError || r.error || r.detail)) || "no answer");
  }

  updateFace(person){
    this.currentPerson = (person || "").trim();
    const badge = this.$("faceBadge");
    const nameEl = this.$("faceName");
    if (!badge || !nameEl) return;
    badge.classList.toggle("on", !!this.currentPerson);
    nameEl.textContent = this.currentPerson || "nobody I know";
    badge.title = this.currentPerson ? "The face app sees " + this.currentPerson
                                     : "Nobody the face app knows was seen lately";
  }

  // ---- the camera on THIS device -----------------------------------------
  // One frame at a time, sent to /api/voice/identify, which passes it on only
  // to a face app that promises to keep none of it (user 2026-09-18: *do not
  // save the picture of it because it took my rom*); otherwise nothing is sent
  // and the page stops looking. The camera is let go in every exit - a page
  // that leaves the light on looks like it is recording.
  //
  // Which camera is NOT a new setting: the face app already stores an
  // app-wide default as the device LABEL, and this page asks the helper for
  // it (/api/voice/camera). A choice made here is this browser's own
  // override, kept in localStorage, which is how their kiosk does it too.
  // Nothing picked yet: the PC camera the hub shares (config/faces.json
  // "pc:"), so this page never takes the webcam from the face app.
  camPicked(){
    let v = "";
    try { v = localStorage.getItem(this.CAM_KEY) || ""; } catch(e) {}
    if (v) return v;
    const pc = (this.camStations || []).find(s => String(s.dev || "").startsWith("pc:"));
    return pc ? "station:" + pc.id : "";
  }

  async fillCameras(){
    const sel = this.$("camPick");
    // globalThis, not a bare navigator: this class is also loaded outside a
    // browser by a check, where a bare navigator throws on sight.
    const media = globalThis.navigator && globalThis.navigator.mediaDevices;
    if (!sel) return;
    // The picker is ALWAYS there (user 2026-10-15). A phone on plain http
    // has no camera of its own to offer, but the face app's cameras still are.
    let cams = [];
    try {
      if (media && media.enumerateDevices)
        cams = (await media.enumerateDevices()).filter(d => d.kind === "videoinput");
    } catch (e) { cams = []; }
    const want = this.camPicked();
    sel.innerHTML = "";
    const add = (value, text, into) => {
      const o = document.createElement("option");
      o.value = value;
      o.textContent = text;
      if (value === want) o.selected = true;
      (into || sel).appendChild(o);
      return o;
    };
    add("", this.camDefaultLabel
        ? "From the face app: " + this.camDefaultLabel : "Let the computer choose");
    // The cameras the face app is ALREADY watching. Picking one of these
    // opens nothing here: Voice reads what that camera sees, so one camera
    // serves both apps (user 2026-09-18).
    if (this.camStations.length) {
      const g = document.createElement("optgroup");
      g.label = "Cameras the face app watches";
      this.camStations.forEach(s => add("station:" + s.id,
                                        s.name + (s.online ? "" : " (offline)"), g));
      sel.appendChild(g);
    }
    if (cams.length) {
      const g = document.createElement("optgroup");
      g.label = "This device";
      // Labels stay blank until the camera has been allowed once.
      cams.forEach((d, i) => add(d.deviceId, d.label || ("Camera " + (i + 1)), g));
      sel.appendChild(g);
    } else if (!media || !media.getUserMedia) {
      const o = add("", "(this browser can use a camera only on the PC itself)");
      o.disabled = true;
    }
  }

  pickCamera(){
    const sel = this.$("camPick");
    const value = sel ? sel.value : "";
    try { localStorage.setItem(this.CAM_KEY, value); } catch(e) {}
    this.camStation = value.startsWith("station:") ? value.slice(8) : "";
    const auto = this.$("autoFace");
    if (this.camStation) {
      // Nothing to switch on: that camera is already being watched, and the
      // answer arrives through the face badge on its own.
      this.closeCam();
      if (auto) { auto.checked = false; auto.disabled = true; }
      const s = this.camStations.find(x => x.id === this.camStation);
      this.say("Reading " + ((s && s.name) || this.camStation) +
               " — the face app is watching it, so no camera is opened here.");
      this.pollFace();
      if (this.viewOn()) this.showView();
      return;
    }
    if (auto) auto.disabled = false;
    this.stopImg();
    const was = !!this.camStream;              // swap the camera under a watch
    if (was) this.closeCam();
    if (was && auto && auto.checked) this.openCam().catch(() => {});
    else if (this.viewOn()) this.showView();
  }

  // The live picture (A42-2, user 2026-10-15 *voice does not show the
  // camera*). This device: its own camera, shown here and sent nowhere. A
  // rig camera: the hub's live view of that board, the stream the watcher
  // reads. A face-app station has no address we can show: the line says
  // where its picture is. Hidden tab = nothing streams.
  viewOn(){
    const box = this.$("camShow");
    return !!(box && box.checked);
  }

  async toggleView(){
    const on = this.viewOn();
    try { localStorage.setItem(this.CAM_KEY + "_show", on ? "1" : ""); } catch(e) {}
    return on ? this.showView() : this.hideView();
  }

  async showView(){
    if (!this.viewOn() || document.hidden) return;
    const vid = this.$("camVid"), img = this.$("camImg"), box = this.$("camBox");
    if (this.camStation) {
      const s = this.camStations.find(x => x.id === this.camStation) || {};
      if (vid) vid.hidden = true;
      if (box) box.hidden = false;
      if (!s.dev) {
        this.stopImg();
        return this.sayCam("This camera belongs to the face app, so its picture shows there — use Open Reconize.");
      }
      this.sayCam("");
      if (!img) return;
      // The PC's own webcam fails for one reason in practice: another app
      // or browser tab holds it (PC, 2026-10-15). A board: the WiFi.
      const pc = String(s.dev).startsWith("pc:"), station = this.camStation;
      img.onerror = () => {
        this.sayCam(pc
          ? "this PC's camera is in use by another app — close the other app or tab using it, and the picture starts by itself"
          : "the picture from this camera did not arrive — is its board on the WiFi?", s.dev);
        // Try again while it is still wanted; the hub spaces its own tries.
        if (pc) setTimeout(() => {
          if (this.viewOn() && this.camStation === station && !document.hidden) this.showView();
        }, 10000);
      };
      img.hidden = false;
      img.src = "/api/dev/cam.stream?dev=" + encodeURIComponent(s.dev);
      return;
    }
    this.stopImg();
    try {
      await this.openCam();
      if (vid) vid.hidden = false;             // already open for Check by itself
      this.sayCam("");
    } catch (e) {
      if (box) box.hidden = false;
      if (vid) vid.hidden = true;              // an empty frame reads as "broken"
      this.sayCam("the camera could not be shown: " + MICE.Words.plain(e).says);
    }
  }

  // Off: the board's stream ends (no src = the hub lets the board go) and
  // this device's camera too, unless Check by itself still needs it.
  hideView(){
    this.stopImg();
    if (this.autoFaceOn() && this.camStream) {   // still looking, just not shown
      const vid = this.$("camVid");
      if (vid) vid.hidden = true;
      return;
    }
    this.closeCam();
  }

  stopImg(){
    const img = this.$("camImg");
    if (!img) return;
    img.onerror = null;
    if (typeof img.removeAttribute === "function") img.removeAttribute("src");
    img.hidden = true;
  }

  // Opens the chosen camera, or the one the face app names, or any camera.
  async openCam(){
    if (this.camStream) return this.camStream;
    if (this.camStation)                       // that camera belongs to the face app
      throw new Error("this camera is watched by the face app — its answers arrive on their own");
    const media = globalThis.navigator && globalThis.navigator.mediaDevices;
    if (!media || !media.getUserMedia)
      throw new Error("this browser only allows a camera over https, or on the PC itself");
    let want = this.camPicked();
    if (!want && this.camDefaultLabel) {
      const cams = (await navigator.mediaDevices.enumerateDevices())
                     .filter(d => d.kind === "videoinput");
      const hit = cams.find(d => d.label === this.camDefaultLabel);
      if (hit) want = hit.deviceId;
    }
    // exact: a chosen camera that is unplugged must fail out loud, not open
    // a different one and answer with the wrong room's faces.
    const video = want ? {deviceId: {exact: want}} : {width: 640, height: 480};
    this.camStream = await navigator.mediaDevices.getUserMedia({video});
    const vid = this.$("camVid");
    // The picture shows only with Show the camera ticked (user 2026-10-15:
    // *unticked, why does it still show?*). Check by itself still reads it
    // hidden; the box stays for the line under it.
    this.$("camBox").hidden = false;
    vid.hidden = !this.viewOn();
    vid.srcObject = this.camStream;
    await vid.play();
    await this.fillCameras();                  // labels exist now permission does
    return this.camStream;
  }

  closeCam(){
    if (this.camStream) this.camStream.getTracks().forEach(t => t.stop());
    this.camStream = null;
    const vid = this.$("camVid");
    if (vid) vid.srcObject = null;
    if (this.$("camBox")) this.$("camBox").hidden = true;
  }

  // Grabs one frame and asks who it is. Returns the answer, and never throws.
  async lookOnce(){
    const vid = this.$("camVid");
    const line = this.$("camSay");
    if (!vid || !vid.videoWidth) return {ok: false, error: "the camera is not ready yet"};
    const c = document.createElement("canvas");
    c.width = vid.videoWidth;
    c.height = vid.videoHeight;
    c.getContext("2d").drawImage(vid, 0, 0, c.width, c.height);
    const blob = await new Promise(res => c.toBlob(res, "image/jpeg", 0.9));
    let r;
    try {
      const response = await fetch("/api/voice/identify", {method: "POST", body: blob});
      r = await response.json();
      // A refused look is no observation. Keep the badge until a real look
      // confirms nobody known is there (429 used to make the name blink).
      if (!response.ok) r = {...r, ok: false, noLook: true};
    } catch (e) {
      r = {ok: false, noLook: true, error: "the voice helper stopped answering"};
    }
    if (r.wouldKeep) this.refuseLooks(r.error, r.detail);
    if (r.ok && r.person) {
      this.updateFace(r.person);
      if (line) this.sayCam("");
    } else {
      // The badge must agree with the look that just happened: it used to
      // keep showing the last name while this line said the frame was empty.
      // A face app too busy to look saw nothing either way: the name stays.
      if (!r.noLook) this.updateFace("");
      this.sayCam(r.error || "nobody I know is in front of the camera",
                  r.detail, r.canStart);
    }
    return r;
  }

  // The face app would store every frame, so no frame is taken at all: the
  // looping stops and the camera is let go until the page is opened again.
  refuseLooks(why, detail){
    this.lookRefused = {why: why || "the face app would keep the picture", detail: detail || ""};
    if (this.camLoop) { clearInterval(this.camLoop); this.camLoop = null; }
    const auto = this.$("autoFace");
    if (auto) auto.checked = false;
    // A picture only SHOWN here goes nowhere, so a view asked for stays.
    if (!this.viewOn()) this.closeCam();
  }

  // The one line under the camera. Plain words on the surface; the address or
  // the WinError behind the technical switch, which is the rule every page
  // here follows. A face app that is merely SILENT gets a button, because
  // starting it is the fix and nobody should have to find a folder for it.
  sayCam(text, detail, canStart){
    const line = this.$("camSay");
    if (!line) return;
    line.textContent = text || "";
    if (detail) {
      const t = document.createElement("span");
      t.className = "tech";
      t.textContent = " (" + detail + ")";
      line.appendChild(t);
    }
    if (!canStart) return;
    const b = document.createElement("button");
    b.className = "secondary mini";
    b.id = "btnStartFace";
    b.style.cssText = "margin-left:8px;padding:2px 8px;font-size:12px";
    b.textContent = "Start the face app";
    b.onclick = () => this.startFaceApp();
    line.appendChild(b);
  }

  // Starts the face app in the background and looks again when it answers.
  // No tab is opened: the person asked who they are, not to be sent to
  // another app (openReconize is the button for that).
  async startFaceApp(){
    const b = this.$("btnStartFace");
    if (b) b.disabled = true;
    const until = Date.now() + 120000;         // a cold face model is slow
    try {
      while (true) {
        const got = await fetch("/api/partners/start?id=reconize",
                                {method: "POST", cache: "no-store"}).then(r => r.json());
        if (got.need_login) throw new Error("the face app starts only on this PC, or after signing in");
        if (!got.ok) throw new Error(got.error || "the face app could not be started");
        if (got.ready) break;
        this.sayCam("Starting the face app… about fifteen seconds");
        if (Date.now() > until) throw new Error("the face app is taking too long to start");
        await new Promise(res => setTimeout(res, 2000));
      }
      this.sayCam("Looking…");
      const r = await this.lookOnce();
      if (r.ok && r.person) this.say("Hello " + r.person);
    } catch (e) {
      this.sayCam(MICE.Words.plain(e).says);
    }
  }

  // The button: look once, say hello, put the camera away again.
  async whoAmI(){
    const btn = this.$("btnWhoAmI");
    const line = this.$("camSay");
    if (btn) btn.disabled = true;
    try {
      if (this.camStation) {                  // that camera is already watched
        await this.pollFace();
        this.say(this.currentPerson
                 ? "Hello " + this.currentPerson
                 : "that camera has not seen anyone it knows in the last two minutes");
        return;
      }
      if (this.lookRefused) {                 // it would only be kept - do not open
        // Ask what the face app's OWN camera sees instead: that answer is
        // live with the watcher up, and sends no picture (A42-4).
        await this.pollFace();
        if (this.currentPerson) return this.say("Hello " + this.currentPerson);
        this.say(this.lookRefused.why, "warn", this.lookRefused.detail);
        return this.sayCam(this.lookRefused.why, this.lookRefused.detail);
      }
      const fresh = !this.camStream;
      await this.openCam();
      if (line) line.textContent = "Look at the camera…";
      // A frame grabbed the instant a camera opens is dark, and a dark frame
      // holds no face. Only a camera that was just opened needs this wait.
      if (fresh) await new Promise(res => setTimeout(res, 1000));
      if (line) line.textContent = "Looking…";
      const r = await this.lookOnce();
      if (r.ok && r.person) this.say("Hello " + r.person);
    } catch (e) {
      if (line) MICE.fail(line, "the camera could not be used", e);
    } finally {
      if (!this.autoFaceOn() && !this.viewOn()) this.closeCam();
      if (btn) btn.disabled = false;
    }
  }

  autoFaceOn(){
    const box = this.$("autoFace");
    return !!(box && box.checked);
  }

  // Keeps looking by itself, every `seconds` from config/voice.json. It stops
  // while the tab is hidden: a camera running behind another window is both a
  // surprise and a flat battery.
  async toggleAutoFace(){
    const on = this.autoFaceOn();
    try { localStorage.setItem(this.CAM_KEY + "_auto", on ? "1" : ""); } catch(e) {}
    if (this.camLoop) { clearInterval(this.camLoop); this.camLoop = null; }
    if (!on) return this.viewOn() ? this.showView() : this.closeCam();
    if (this.lookRefused) {
      this.$("autoFace").checked = false;
      return this.sayCam(this.lookRefused.why, this.lookRefused.detail);
    }
    try {
      await this.openCam();
    } catch (e) {
      const line = this.$("camSay");
      if (line) MICE.fail(line, "the camera could not be used", e);
      this.$("autoFace").checked = false;
      return;
    }
    await new Promise(res => setTimeout(res, 1000));
    await this.lookOnce();
    const every = Math.max(2, Number(this.camSeconds || 5)) * 1000;
    this.camLoop = setInterval(() => {
      if (document.hidden || !this.camStream) return;
      this.lookOnce();
    }, every);
  }

  // What the helper says about the camera: the face app's default, and how
  // often to look. Both are data - neither is written into this page.
  async loadCamera(){
    try {
      const r = await fetch("/api/voice/camera").then(res => res.json());
      if (!r || !r.ok) return;
      if (r.on === false) return this.showFaces(false);   // no camera restored
      this.camDefaultLabel = r.label || "";
      this.camSeconds = r.seconds || 5;
      this.camStations = r.stations || [];
      if (r.look && r.look.ok === false) this.refuseLooks(r.look.why, r.look.detail);
      const picked = this.camPicked();
      this.camStation = picked.startsWith("station:") ? picked.slice(8) : "";
      const box = this.$("autoFace");
      if (this.camStation && box) box.disabled = true;
      let want = "";
      try { want = localStorage.getItem(this.CAM_KEY + "_auto") || ""; } catch(e) {}
      if (box && want && !box.checked) { box.checked = true; this.toggleAutoFace(); }
      let show = "";
      try { show = localStorage.getItem(this.CAM_KEY + "_show") || ""; } catch(e) {}
      const view = this.$("camShow");
      if (view && show && !view.checked) { view.checked = true; this.showView(); }
      this.fillCameras();
    } catch (e) {}
  }

  // Starts Reconize if silent, then opens its camera page so a face reaches
  // the badge above. Addresses come from config/partners.json, never this file.
  // The tab opens inside the click: one opened after the wait is a blocked pop-up.
  async openReconize(){
    const btn = this.$("btnOpenReconize");
    const tab = window.open("about:blank", "_blank");
    if (btn) btn.disabled = true;
    try {
      const all = await fetch("/api/partners", {cache: "no-store"}).then(r => r.json());
      const links = (all.partners || {}).reconize;
      if (!links) throw new Error("config/partners.json has no reconize entry");
      let got = null;
      const until = Date.now() + 120000;          // a cold face model is slow
      while (true) {
        got = await fetch("/api/partners/start?id=reconize", {method: "POST", cache: "no-store"}).then(r => r.json());
        if (got.need_login) throw new Error("Reconize starts only from this PC, or after signing in on the hub");
        if (!got.ok) throw new Error(got.error || "Reconize could not be started");
        if (got.ready) break;
        this.say("Starting face recognition… about fifteen seconds");
        if (Date.now() > until) throw new Error("Reconize is taking too long to start");
        await new Promise(res => setTimeout(res, 2000));
      }
      const url = new URL((got.open || links.open) + (links.camera || ""));
      // From a phone, "localhost" is the phone itself: use the hub's host.
      if (["localhost", "127.0.0.1"].includes(url.hostname) && !["localhost", "127.0.0.1", "[::1]"].includes(location.hostname))
        url.hostname = location.hostname;
      if (tab && !tab.closed) tab.location.href = url.href;
      else window.open(url.href, "_blank");
      this.say("Face recognition is open. Turn on the camera there and look at it.");
      this.pollFace();
    } catch (e) {
      if (tab && !tab.closed) tab.close();
      this.say("Could not open face recognition: " + MICE.Words.plain(e).says);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  detectLang(text){
    for (const ch of text || "") {
      const cp = ch.codePointAt(0);
      if (cp >= 0x0E00 && cp <= 0x0E7F) return "th";
      if ((cp >= 0x3040 && cp <= 0x309F) || (cp >= 0x30A0 && cp <= 0x30FF)) return "ja";
      if (cp >= 0x4E00 && cp <= 0x9FFF) return "zh";
    }
    for (const ch of text || "") {
      if ((ch >= "a" && ch <= "z") || (ch >= "A" && ch <= "Z")) return "en";
    }
    return "th";
  }

  async load(){
  this.helperReady = false;
  const authSeq = this._authSeq || 0;
  this.$("retry").hidden = true;
  this.$("down").hidden = true;
  this.$("ready").hidden = true;
  const tabbed = this.$("voiceTabbed");
  const loading = this.$("voiceLoading");
  if (this.authed === false) {
    this.stopHealthPolling();
    if (loading) loading.hidden = true;
    if (tabbed) tabbed.hidden = true;
    const gate = this.$("voiceSignedOut");
    if (gate) gate.hidden = false;
    this.say("sign in to use Voice", "warn");
    return;
  }
  const gate = this.$("voiceSignedOut");
  if (gate) gate.hidden = true;
  if (loading) loading.hidden = false;
  this.say("checking the voice helper…", "loading");
  let r;
  try {
    r = await fetch("/api/voice/health").then(r => r.json());
  } catch(e) {
    if (authSeq !== (this._authSeq || 0) || this.authed === false) return;
    return this.down("The hub did not answer.");
  }
  if (authSeq !== (this._authSeq || 0) || this.authed === false) return;
  if (!r.ok) {
    this.down(this.human(r.error));
    // The hub started it for us (A55-1): wait with a clock, not a dead end.
    if (r.starting) return this.waitForHelper();
    return;
  }
  this.helperReady = true;
  if (loading) loading.hidden = true;
  if (tabbed) tabbed.hidden = false;
  this.$("down").hidden = true;
  this.$("talkOff").hidden = true;
  this.$("ready").hidden = false;
  this.$("settings").hidden = false;        // settings exist only while helper runs
  if (this.cfg === null) this.loadStores();
  this.loadCamera();
  this.pollFace();
  this.fillCameras();
  const p = r.parts || {};
  this.updateParts(p);
  this.showVoice(r.voice);

  // If LLM is configured but not yet loaded, auto-trigger background preload
  if (p.llm && p.llm.includes("first needed") && p.llm !== "off in config/voice.json") {
    fetch("/api/voice/preload", {method: "POST"}).catch(() => {});
    p.llm = "loading in background…";
    this.updateParts(p);
  }

  // Poll status while loading
  if ((p.llm && p.llm.includes("loading")) || (p.stt && p.stt.includes("loading"))) {
    this.startHealthPolling();
  } else {
    this.stopHealthPolling();
  }

  // Conversation mode needs STT; show it when speech-in is loaded or loading.
  const sttOk = p.stt && p.stt !== "off in config/voice.json"
                && !p.stt.startsWith("could not");
  this.$("convStart").hidden = !sttOk;
  this.say("ready — ask a question");
}

  // The line that says the PC's flat voice is speaking instead of the
  // natural one, and why. Hidden while the natural voice speaks.
  showVoice(v){
  const line = this.$("voiceWarn");
  if (!line) return;
  if (!v || v.natural !== false) { line.hidden = true; return; }
  line.hidden = false;
  line.textContent = "⚠ Speaking with this PC's backup voice, which sounds flat: "
                   + (v.why || "the natural voice did not answer") + ".";
  if (v.tech) {
    const t = document.createElement("span");
    t.className = "tech";
    t.textContent = " (" + v.tech + ")";
    line.appendChild(t);
  }
}

  async checkVoice(){
  try {
    const r = await fetch("/api/voice/health").then(res => res.json());
    this.showVoice(r && r.voice);
  } catch (e) {}
}

  updateParts(p){
  window._parts = p;
  const partsEl = this.$("parts");
  if (partsEl) {
    // Plain words on the surface; the helper's own lines behind the switch.
    const word = s => !s ? "?" : /^off/.test(s) ? "off" : /loading/.test(s) ? "loading…"
                     : /could not|no voice/.test(s) ? "has a problem"
                     : /loaded|speaking/.test(s) ? "ready" : "waits for the first question";
    // separate text nodes, so every word is translated by itself
    const faq = p.faq || "?";
    partsEl.textContent = "";
    addText(partsEl, window.MICELang ? MICELang.say(faq) : faq, " · ", "listening", " ", word(p.stt),
                   " · ", "speaking", " ", word(p.tts), " · ", "AI", " ", word(p.llm));
    const t = document.createElement("span");
    t.className = "tech";
    t.textContent = " (listening: " + (p.stt || "?") + "; speaking: " + (p.tts || "?")
                  + "; AI: " + (p.llm || "?") + ")";
    partsEl.appendChild(t);
  }
  const btnLoad = this.$("btnLoadModel");
  const btnUnload = this.$("btnUnloadModel");
  const isLoaded = p.llm === "loaded";
  const isLoading = (p.llm && p.llm.includes("loading")) || (p.stt && p.stt.includes("loading"));
  if (btnLoad && btnUnload) {
    btnLoad.style.display = "";
    btnUnload.style.display = "";
    if (isLoading) {
      btnLoad.disabled = true;
      btnLoad.textContent = "Loading…";
      btnUnload.disabled = true;
      btnUnload.textContent = "Unload the AI";
    } else if (isLoaded) {
      btnLoad.disabled = true;
      btnLoad.textContent = "AI loaded";
      btnUnload.disabled = false;
      btnUnload.textContent = "Unload the AI";
    } else {
      btnLoad.disabled = false;
      btnLoad.textContent = "Load the AI";
      btnUnload.disabled = true;
      btnUnload.textContent = "Unload the AI";
    }
  }
}

  // Start the helper and WAIT for it with a visible clock (A55-1, user
  // 2026-10-29: the Voice app hung). The hub owns the process: it reports
  // starting / running / stopped, and a helper that died says why (its last
  // printed lines, behind the technical switch). Before, this waited 10 s and
  // then showed "connecting…" forever.
  async startVoiceService(){
    const btn = this.$("btnStartVoice");
    if (btn) btn.disabled = true;
    this.downStat("starting the voice helper…");
    try {
      const r = await MICE.Api.post("/api/voice/start", {});
      if (!r.ok) return this.downStat(r.says || "the voice helper could not start", "");
      await this.waitForHelper();
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async waitForHelper(){
    if (this.helperWait || this.authed === false) return this.helperWait;
    const authSeq = this._authSeq || 0;
    this.helperWait = (async () => {
      const t0 = Date.now();
      let misses = 0;
      for (;;) {
        if (this.authed === false || authSeq !== (this._authSeq || 0)) return;
        const r = await MICE.Api.get("/api/voice/helper");
        if (this.authed === false || authSeq !== (this._authSeq || 0)) return;
        const st = r.ok ? r.data : {};
        if (!r.ok && ++misses > 5) return this.downStat(r.says, r.tech);
        if (st.running) { this.downStat(""); return this.load(); }
        const secs = Math.round((Date.now() - t0) / 1000);
        if (r.ok && !st.starting) {
          return this.downStat("The voice helper did not start: " + (st.why || "it stopped")
                               + ". Press Start again.", st.tail || "");
        }
        this.downStat("starting the voice helper… " + secs + " s");
        await new Promise(res => setTimeout(res, 1000));
      }
    })();
    try { return await this.helperWait; } finally { this.helperWait = null; }
  }

  downStat(text, tech){
    const stat = this.$("downStat");
    if (!stat) return;
    stat.textContent = text || "";
    if (tech) {
      const t = document.createElement("pre");
      t.className = "tech mini";
      t.textContent = tech;
      stat.appendChild(t);
    }
  }

  modelFailure(detail) {
    this.stopHealthPolling();
    for (const [id, label] of [["btnLoadModel", "Load the AI"], ["btnUnloadModel", "Unload the AI"]]) {
      const button = this.$(id);
      if (button) { button.disabled = false; button.textContent = label; }
    }
    this.say("อ่านหรือเปลี่ยนสถานะ AI ไม่สำเร็จ ลองอีกครั้ง", "err", detail);
  }

  startHealthPolling() {
    if (this.pollTimer || this.authed === false) return;
    const authSeq = this._authSeq || 0;
    this.pollTimer = setInterval(async () => {
      if (this.authed === false || authSeq !== (this._authSeq || 0)) return;
      const result = await MICE.Api.get("/api/voice/health");
      if (this.authed === false || authSeq !== (this._authSeq || 0)) return;
      if (!result.ok || !result.data.parts) return this.modelFailure(result.says);
      const parts = result.data.parts;
      this.updateParts(parts);
      if (![parts.llm, parts.stt].some(value => value && value.includes("loading"))) this.stopHealthPolling();
    }, 1500);
  }

  stopHealthPolling() {
    if (this.pollTimer) { clearInterval(this.pollTimer); this.pollTimer = null; }
  }

  async changeModel(unload) {
    this.stopHealthPolling();
    const button = this.$(unload ? "btnUnloadModel" : "btnLoadModel");
    if (button) { button.disabled = true; button.textContent = unload ? "Unloading…" : "Loading…"; }
    const result = await MICE.Api.post("/api/voice/" + (unload ? "unload" : "preload"), {});
    if (!result.ok) return this.modelFailure(result.says);
    const health = await MICE.Api.get("/api/voice/health");
    if (!health.ok || !health.data.parts) return this.modelFailure(health.says);
    this.updateParts(health.data.parts);
    if (!unload) this.startHealthPolling();
  }

  async loadModel() { return this.changeModel(false); }
  async unloadModel() { return this.changeModel(true); }

  down(why){
  this.helperReady = false;
  const loading = this.$("voiceLoading");
  if (loading) loading.hidden = true;
  const tabbed = this.$("voiceTabbed");
  if (tabbed) tabbed.hidden = true;
  this.say("the voice helper is off", "warn");
  this.$("down").hidden = false;
  this.$("talkOff").hidden = false;     // the Talk tab was blank while the helper is off
  this.$("retry").hidden = false;
  if (!this.$("down").querySelector(".why")) {
    const w = document.createElement("p");
    w.className = "why mini";
    this.$("down").prepend(w);
  }
  this.$("down").querySelector(".why").textContent = why || "";
}

// The helper's errors arrive in plain words already — show them as they are,
// only falling back when something answered without one.
  human(err){
  if (!err) return "";
  if (/not running|helper/.test(err)) return "";   // the down-card says it better
  return err;
}

  addMessageToLog(role, text, meta = {}){
  const logDiv = this.$("convLog");
  if (!logDiv) return null;
  const bubble = document.createElement("div");
  if (role === "user") {
    bubble.className = "bubble-user";
    const lbl = document.createElement("div");
    lbl.className = "role";
    const speaker = (meta.person || this.currentPerson || "").trim();
    lbl.textContent = speaker ? `${speaker} asked:` : "Person asked:";
    const body = document.createElement("div");
    body.className = "text";
    body.textContent = text;
    bubble.appendChild(lbl);
    bubble.appendChild(body);
  } else {
    bubble.className = "bubble-ai";
    const hdr = document.createElement("div");
    hdr.className = "hdr";
    const lbl = document.createElement("span");
    lbl.className = "role";
    lbl.textContent = "Rig / MICE:";
    hdr.appendChild(lbl);
    if (meta.source || meta.flag) {
      const badge = document.createElement("span");
      badge.className = "badge";
      const srcText = meta.source === "faq"
        ? "from saved answers · instant"
        : (meta.source === "lines" ? "prepared line" : meta.source === "error" ? "error" : "from local model");
      badge.textContent = (meta.flag ? meta.flag + " · " : "") + srcText;
      hdr.appendChild(badge);
    }
    const body = document.createElement("div");
    body.className = "text";
    body.textContent = text;
    bubble.appendChild(hdr);
    bubble.appendChild(body);
  }
  logDiv.appendChild(bubble);
  return bubble;
}

  scrollConv(target){
  const logDiv = this.$("convLog");
  if (!logDiv) return;
  if (target && typeof target.scrollIntoView === "function") {
    try {
      target.scrollIntoView({behavior: "smooth", block: "nearest"});
      return;
    } catch(e) {}
  }
  if (typeof logDiv.scrollHeight === "number") {
    logDiv.scrollTop = logDiv.scrollHeight;
  }
}

  async talk(){
  if(this.rec && this.rec.state==="recording") return this.rec.stop();
  this.$("wait").textContent = "opening the microphone…";   // the press is acknowledged at once, even if the browser asks first
  try {
    const s = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
    });
    this.rec = new MediaRecorder(s);
    this.ch = [];
    this.rec.ondataavailable = e => this.ch.push(e.data);
    this.rec.onstop = async () => {
      this.$("talk").textContent = "🎙 Press to talk";
      this.$("wait").textContent = "sending…";
      s.getTracks().forEach(t => t.stop());
      try {
        const langParam = this.autoDetect ? "auto" : this.askLang;
        const r = await fetch("/api/voice/transcribe?lang=" + encodeURIComponent(langParam), {
          method: "POST",
          body: new Blob(this.ch)
        }).then(r => r.json());
        if(r.ok) { 
          this.$("q").value = r.text; 
          this.$("wait").textContent = "";
          this.ask(r.language);
        }
        else this.$("wait").textContent = r.error || "That did not work.";
      } catch(e) { this.$("wait").textContent = "The voice helper stopped answering."; }
    };
    this.rec.start();
    this.$("talk").textContent = "■ Stop recording";
    this.$("wait").textContent = "listening…";
  } catch(e) { this.$("wait").textContent = "The microphone is not available. Allow it in the browser, or type the question instead."; }
}

// ---- Conversation mode (A26-11) ----------------------------------------
// listen -> transcribe -> ask -> speak -> listen again, until the visitor
// stops it. Reuses the same endpoints as push-to-talk; the service itself
// never sees "conversation" - it stays stateless.



// Silence detection: reads time-domain samples from the analyser, centers
// them (silence is ~128, not 0), and returns true when rms is below 1%.
  convRms(analyser = this.convAnalyser){
  if (!analyser) return false;
  const buf = new Uint8Array(analyser.frequencyBinCount);
  analyser.getByteTimeDomainData(buf);
  let sum = 0;
  for (const sample of buf) sum += ((sample / 128) - 1) ** 2;
  return Math.sqrt(sum / buf.length) < 0.01;
}

// The safety cap starts with speech, not with the microphone opening.
  async convRecord(stream, ctx, analyser, durationMs = 30000){
  const rec = new MediaRecorder(stream);
  const chunks = [];
  const session = this.convSession;
  let firstSpeech = null, lastSpeech = null, timer, settled = false;
  const opened = performance.now();
  let resolve, reject;
  const result = new Promise((ok, fail) => { resolve = ok; reject = fail; });
  const capture = {cancel: () => finish(true)};
  this.convCapture = capture;
  const tracks = stream.getTracks();
  const ended = () => finish(true);
  const clean = () => {
    clearTimeout(timer);
    tracks.forEach(track => track.removeEventListener?.("ended", ended));
    if (this.convCapture === capture) this.convCapture = null;
  };
  let discarded = false;
  const finish = (discard = false) => {
    discarded ||= discard;
    clearTimeout(timer);
    if (rec.state === "recording") rec.stop();
  };
  // HEAR EARLY (2026-12-01): the end of a question is only known after
  // endSilenceMs of quiet, and hearing used to start after that. Now the
  // words so far go to the helper once the quiet reaches earlyHearMs; if the
  // visitor speaks again that guess is thrown away, so only a clip that ends
  // in the same silence is ever used. conversation.earlyHearMs 0 = off.
  const conv = (this.cfg && this.cfg.conversation) || {};
  const endMs = Number(conv.endSilenceMs) > 0 ? Number(conv.endSilenceMs) : 1500;
  const earlyMs = conv.earlyHearMs === undefined ? 500 : Number(conv.earlyHearMs) || 0;
  // A whole saved question needs less quiet (the helper says so). 0 = off.
  const doneMs = conv.completeSilenceMs === undefined ? 800 : Number(conv.completeSilenceMs) || 0;
  let early = null, wantEarly = null;     // wantEarly = the last speech it was asked after
  const dropEarly = () => { if (early) { early.stop.abort(); early = null; } };
  rec.ondataavailable = e => {
    if (e.data.size) chunks.push(e.data);
    if (wantEarly === null) return;
    const asked = wantEarly;
    wantEarly = null;
    // Spoken again since it was asked: these chunks miss words, never send them.
    if (settled || asked !== lastSpeech || !chunks.length) return;
    const stop = new AbortController();
    const guess = early = {speech: asked, stop, heard: this.hearClip(new Blob(chunks.slice()), stop.signal)};
    guess.heard.then(r => { guess.complete = !!(r && r.ok && r.complete); }, () => {});
  };
  rec.onstop = () => {
    if (settled) return;
    settled = true; clean();
    const keep = !(discarded || firstSpeech === null);
    if (keep && early) this.convEarly = early;     // the tick drops any guess spoken over
    else dropEarly();
    resolve(new Blob(keep ? chunks : []));
  };
  rec.onerror = e => {
    if (settled) return;
    settled = true; clean();
    reject(e.error || new Error("Microphone recording stopped."));
  };
  tracks.forEach(track => track.addEventListener?.("ended", ended, {once: true}));
  try { rec.start(); } catch (e) { clean(); throw e; }
  const tick = () => {
    if (settled || rec.state !== "recording") return;
    if (!this.convActive || this.convSession !== session) return finish(true);
    const now = performance.now();
    if (!this.convRms(analyser)) {
      if (firstSpeech === null) firstSpeech = now;
      lastSpeech = now;
      if (early && early.speech !== lastSpeech) dropEarly();   // they went on talking
    }
    if (firstSpeech === null ? now - opened >= 10000
        : now - firstSpeech >= durationMs || now - lastSpeech >= (early && early.complete && doneMs > 0 ? Math.min(doneMs, endMs) : endMs)) return finish();
    if (earlyMs > 0 && lastSpeech !== null && !early && wantEarly === null && rec.requestData
        && now - lastSpeech >= earlyMs) {
      wantEarly = lastSpeech;
      try { rec.requestData(); } catch (e) { wantEarly = null; }
    }
    timer = setTimeout(tick, 100);
  };
  tick();
  return result;
}

// One clip to the helper: its answer as JSON. Used for the early hearing,
// which may be thrown away, so it never shows anything itself.
  hearClip(blob, signal){
  const langParam = this.autoDetect ? "auto" : this.askLang;
  return fetch("/api/voice/transcribe?lang=" + encodeURIComponent(langParam),
               {method: "POST", body: blob, signal}).then(r => r.json());
}

// Round 3 (2026-12-01): /ask, plus a wait on /first for the answer's first
// sentence, which the helper gives while its model still writes the rest
// (apps/voice/first_part.py). -> {answer, first}: promises of the /ask JSON
// and of {text, lang} or null. tts.speakFirstSentence false = /ask alone.
  askEarly(payload, signal){
  const body = (o) => ({method: "POST", headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(o), signal});
  const on = this.cfg?.tts?.speakFirstSentence && this.$("sound").checked;
  if (on) payload = Object.assign({}, payload, {early: "a" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8)});
  const answer = fetch("/api/voice/ask", body(payload)).then(r => r.json());
  const first = on
    ? fetch("/api/voice/first", body({id: payload.early, wait: 30})).then(r => r.json())
        .then(f => (f && f.ok && f.text) ? f : null).catch(() => null)
    : Promise.resolve(null);
  return {answer, first};
}

  async convListenOnce(){
  let stream, ctx, analyser, source;
  const mySession = this.convSession;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
    });
    if (this.convSession !== mySession || !this.convActive) return null;
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    analyser = ctx.createAnalyser();
    analyser.fftSize = 512;
    source = ctx.createMediaStreamSource(stream);
    source.connect(analyser);
    this.convAnalyser = analyser;
    const blob = await this.convRecord(stream, ctx, analyser);
    if (this.convSession !== mySession || !this.convActive) return null;
    return blob;
  } finally {
    if (this.convAnalyser === analyser) this.convAnalyser = null;
    if (stream) stream.getTracks().forEach(t => t.stop());
    if (source) source.disconnect();
    if (ctx) await ctx.close();
  }
}

  async startConv(){
  if (this.convActive) return;
  const mySession = this.convSession;
  this.convActive = true;
  this.convSession++;                       // fresh session: invalidates stale loops
  if (this.convSession !== mySession + 1) return this.convActive = false;
  if (this.convAbort) this.convAbort.abort();
  this.convAbort = new AbortController();
  const signal = this.convAbort.signal;
  this.$("convStart").hidden = true;
  this.$("convStop").hidden = false;
  this.$("talk").hidden = true;
  this.say("conversation on — speak");
  this.convHistory = [];

  try {
  while (this.convActive) {
    await this.rigQuiet(signal);
    if (!this.convActive || this.convSession !== mySession + 1) break;
    const heardFrom = Date.now();
    const blob = await this.convListenOnce();
    if (!blob || !this.convActive || this.convSession !== mySession + 1) break;
    if (!blob.size) continue;
    if (await this.rigSpokeWithin(Date.now() - heardFrom + 500, signal)) {
      this.say("the robot was talking - listening again");
      continue;
    }

    // 1. Transcribe (or take the early hearing of the same words, if it held)
    this.$("wait").textContent = "listening…";
    let r;
    const early = this.convEarly;
    this.convEarly = null;
    if (early) {
      const stopEarly = () => early.stop.abort();
      signal.addEventListener("abort", stopEarly, {once: true});
      r = await early.heard.catch(() => null);
      signal.removeEventListener("abort", stopEarly);
      if (signal.aborted) break;
      if (r && !r.ok) r = null;            // a failed guess: hear the whole clip
    }
    try {
      if (!r) r = await this.hearClip(blob, signal);
    } catch(e) {
      if (e.name === "AbortError") break;
      this.say("The voice helper stopped answering.");
      this.stopConv(); break;
    }
    if (!this.convActive || this.convSession !== mySession + 1) break; // Stop during transcription

    if (!r.ok) {
      if (r.error) this.say(r.error);
      continue;
    }
    const text = r.text;
    if (!text) { this.say("no words heard — try again"); continue; }
    const detectedLang = (r.language && ["th", "en", "ja", "zh"].includes(r.language))
      ? r.language
      : this.detectLang(text);

    // 2. Show the question
    this.$("q").value = text;
    
    this.$("answerCard").hidden = false;
    let uBubble = this.addMessageToLog("user", text);
    this.scrollConv(uBubble);

    // 3. Ask (and say the answer's first sentence while the model writes the rest)
    this.$("wait").textContent = "thinking…";
    let a, firstSaid = "", firstPlay = null, firstVoice = null;
    this.firstPart = "";                   // the part of this answer said early, for gestures
    const live = () => this.convActive && this.convSession === mySession + 1 && !signal.aborted;
    const speakLangOf = (l) => this.autoDetect ? (l || detectedLang) : this.askLang;
    try {
      const payload = {text: text, history: this.convHistory};
      if (this.currentPerson) {
        payload.person = this.currentPerson;
      }
      if (!this.autoDetect) {
        payload.autoDetect = false;
        payload.lang = this.askLang;
      } else if (detectedLang) {
        payload.lang = detectedLang;
      }
      const asked = this.askEarly(payload, signal);
      const got = await Promise.race([asked.answer.then(x => ({a: x})), asked.first.then(f => ({f}))]);
      if (got.f && live() && !this.deviceVoice(got.f.text, speakLangOf(got.f.lang), got.f.voice)) {
        firstSaid = this.firstPart = got.f.text;
        firstVoice = got.f.voice ? {voice: got.f.voice} : null;
        this.$("answerCard").hidden = false;
        this.$("answer").textContent = firstSaid + " …";
        firstPlay = this.speakAndWait(firstSaid, speakLangOf(got.f.lang), signal, firstVoice);
      }
      a = got.a || await asked.answer;
    } catch(e) {
      if (e.name === "AbortError") break;
      this.say("The voice helper stopped answering.");
      this.stopConv(); break;
    }
    if (!this.convActive || this.convSession !== mySession + 1) break; // Stop during answer

    if (!a.ok) {
      if (firstPlay) await firstPlay;
      if (a.error) this.say(a.error);
      continue;
    }

    if (a.person) {
      this.updateFace(a.person);
    }

    // 4. Show answer
    this.$("answerCard").hidden = false;
    this.$("answer").textContent = a.answer;
    const langFlags = {th: "TH", en: "EN", ja: "JA", zh: "ZH"};
    const flag = langFlags[a.lang || ""] || "";
    this.$("source").textContent = (a.source === "faq"
      ? "from the saved answers · instant"
      : a.source === "lines" ? "prepared line" : "from the local model") + (flag ? " · " + flag : "");

    // 5. Speak and move concurrently (do not wait for speech to finish before moving)
    const tasks = [];
    const aHasMove = (a.move && a.module) || (Array.isArray(a.moves) && a.moves.length);
    if (aHasMove && (!this.$("moveOn") || this.$("moveOn").checked)) {
      const aBot = a.module || (a.moves && a.moves[0] && a.moves[0].module);
      if (aBot) {
        this.findRobot(aBot).then(bot => {
          if (bot && bot.dev && !signal.aborted && this.convSession === mySession + 1) {
            fetch("/api/stream/voice", {
              signal,
              method: "POST",
              headers: {"Content-Type": "application/json"},
              body: JSON.stringify({text: a.answer, dev: bot.dev, clip: a.audio, profile: a.profile})
            }).catch(e => console.log(e));
          }
        }).catch(() => {});
      }
      tasks.push(this.doMove(a, signal));
    } else {
      // not awaited: the next question never waits for an arm (it rests itself)
      this.doGestures(a.answer, a.lang || detectedLang, signal, a.gesture).catch(() => {});
    }
    if (this.$("sound").checked) {
      const convSpeakLang = speakLangOf(a.lang);
      // The answer came before its first sentence was said: still say it in
      // two parts, because the helper made the sound of those two parts.
      if (!firstPlay && a.early && !a.audio && !this.deviceVoice(a.early, convSpeakLang, a.earlyVoice)) {
        firstSaid = this.firstPart = a.early;
        firstVoice = a.earlyVoice ? {voice: a.earlyVoice} : null;
        firstPlay = this.speakAndWait(firstSaid, convSpeakLang, signal, firstVoice);
      }
      if (!firstPlay) {
        tasks.push(this.speakAndWait(a.answer, convSpeakLang, signal, a.audio ? {clip: a.audio, profile: a.profile} : null));
      } else {
        // The rest follows the first sentence, in its voice. If the answer ever
        // does not start with what was said, the whole answer is said after it.
        const same = a.answer.startsWith(firstSaid);
        const rest = same ? a.answer.slice(firstSaid.length).trim() : a.answer;
        tasks.push(firstPlay.then(() => (rest && live())
          ? this.speakAndWait(rest, convSpeakLang, signal, same ? firstVoice : null) : null));
      }
    }
    if (tasks.length) await Promise.all(tasks);
    if (!this.convActive || this.convSession !== mySession + 1) break;

    if (this.$("sound").checked) {
      // Cooldown: let the speaker finish and the room quiet down before
      // listening again. This prevents the assistant's own voice from being
      // captured as a new question. Abortable on Stop.
      await new Promise(r => {
        if (!this.convActive || this.convSession !== mySession + 1) return r();
        const t = setTimeout(r, 800);
        if (signal) signal.addEventListener("abort", () => { clearTimeout(t); r(); }, {once: true});
      });
      if (!this.convActive || this.convSession !== mySession + 1) break;
    }

    // 6. Track history for context (keep last 16 messages)
    this.convHistory.push({role:"user", content:text});
    this.convHistory.push({role:"assistant", content:a.answer});
    if (this.convHistory.length > 16) this.convHistory = this.convHistory.slice(-16);

    // Update conversation log UI
    this.addMessageToLog("assistant", a.answer, {source: a.source, flag: flag});
    this.scrollConv(uBubble);

    if (this.convActive) this.say("conversation — keep talking");
  }

  } catch (e) {
    if (!signal.aborted) this.say("The microphone stopped. Check its permission and try again.");
  } finally {
  // A retired loop must not change the next session.
  if (this.convSession !== mySession + 1) return;
  this.convActive = false;
  const p = window._parts || {};
  const sttOk = p.stt && p.stt !== "off in config/voice.json"
                && !p.stt.startsWith("could not");
  this.$("convStart").hidden = !sttOk;
  this.$("convStop").hidden = true;
  this.$("talk").hidden = false;
  }
}

  stopConv(){
  this.convCapture?.cancel();
  this.convActive = false;
  this.convSession++;                       // invalidate any in-flight loop
  if (this.convAbort) { this.convAbort.abort(); this.convAbort = null; }
  const p = window._parts || {};
  const sttOk = p.stt && p.stt !== "off in config/voice.json"
                && !p.stt.startsWith("could not");
  this.$("convStart").hidden = !sttOk;
  this.$("convStop").hidden = true;
  this.$("talk").hidden = false;
  this.say("conversation off");
}

  async ask(explicitLang = ""){
  const text = this.$("q").value.trim();
  if (!text) { this.$("q").focus(); return; }
  const detectedLang = explicitLang || this.detectLang(text);
  this.$("answerCard").hidden = false;
  const uBubble = this.addMessageToLog("user", text);
  this.scrollConv(uBubble);
  this.$("q").value = "";

  const isLlmLoaded = window._parts && window._parts.llm === "loaded";
  const isLlmLoading = window._parts && window._parts.llm && window._parts.llm.includes("loading");
  this.$("wait").textContent = isLlmLoading
    ? "waiting for model to finish loading…"
    : (isLlmLoaded ? "thinking…" : "thinking — loading model…");
  try {
    const payload = {text: text, history: this.convHistory};
    if (this.currentPerson) {
      payload.person = this.currentPerson;
    }
    if (!this.autoDetect) {
      payload.autoDetect = false;
      payload.lang = this.askLang;
    } else if (explicitLang) {
      payload.lang = explicitLang;
    }
    const r = await fetch("/api/voice/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload),
    }).then(r => r.json());
    if (!r.ok) {
      this.$("answerCard").hidden = false;
      const errMsg = r.error || "That did not work — try again.";
      this.$("answer").textContent = errMsg;
      this.$("source").textContent = "";
      this.addMessageToLog("assistant", errMsg, {source: "error"});
      this.scrollConv(uBubble);
    } else {
      if (r.person) {
        this.updateFace(r.person);
      }
      this.$("answerCard").hidden = false;
      this.$("answer").textContent = r.answer;
      const langFlags = {th: "TH", en: "EN", ja: "JA", zh: "ZH"};
      const flag = langFlags[r.lang || ""] || "";
      this.$("source").textContent = (r.source === "faq"
        ? "from the saved answers · instant"
        : r.source === "lines" ? "prepared line" : "from the local model") + (flag ? " · " + flag : "");

      // Update conversation history
      this.convHistory.push({role:"user", content:text});
      this.convHistory.push({role:"assistant", content:r.answer});
      if (this.convHistory.length > 16) this.convHistory = this.convHistory.slice(-16);

      this.addMessageToLog("assistant", r.answer, {source: r.source, flag: flag});
      this.scrollConv(uBubble);

      // Speak and move concurrently (do not wait for speech to finish before moving)
      const tasks = [];
      const hasMove = (r.move && r.module) || (Array.isArray(r.moves) && r.moves.length);
      if (hasMove && (!this.$("moveOn") || this.$("moveOn").checked)) {
        const primaryBot = r.module || (r.moves && r.moves[0] && r.moves[0].module);
        if (primaryBot) {
          this.findRobot(primaryBot).then(bot => {
            if (bot && bot.dev) {
              fetch("/api/stream/voice", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({text: r.answer, dev: bot.dev, clip: r.audio, profile: r.profile})
              }).catch(e => console.log(e));
            }
          }).catch(() => {});
        }
        tasks.push(this.doMove(r));
      } else {
        this.doGestures(r.answer, r.lang || explicitLang || detectedLang, undefined, r.gesture).catch(() => {});
      }
      if (this.$("sound").checked) {
        const speakLang = this.autoDetect ? (r.lang || explicitLang || detectedLang) : this.askLang;
        tasks.push(this.speak(r.answer, speakLang, r.audio ? {clip: r.audio, profile: r.profile} : null));
      }
      if (tasks.length) await Promise.all(tasks);
    }
  } catch(e) {
    this.$("answerCard").hidden = false;
    const errMsg = "The voice helper stopped answering. Is it still running?";
    this.$("answer").textContent = errMsg;
    this.$("source").textContent = "";
    this.addMessageToLog("assistant", errMsg, {source: "error"});
    this.scrollConv(uBubble);
  }
  this.$("wait").textContent = "";
}

// The rig speaks the answer out loud (A20-9). The helper returns sound
// bytes; the checkbox remembers itself, because a visitor who muted it once
// should not have to again.
// THE HELPER PICKS THE VOICE (A42-1): the page used to send the language's
// own voice with every answer, which skipped the scenario's voice, the
// one-voice-for-everything and the voice for a two-language line. Only Try
// sends `try_` = {voice, speed, pitch}: a choice heard before it is saved.
  async speak(text, lang, try_ = null){
  // ONE VOICE AT A TIME (user 2026-11-22: sound bugs). Pressing Try twice, or
  // an answer arriving while one still plays, used to layer two voices; the
  // older one is stopped first. A helper that never answers used to leave
  // "saying…" for ever, so the request gives up after 60 s. AbortController,
  // not the newer timeout helper: the TV's Chrome 75 has no such thing.
  this.stopOwnVoice();
  const own = {};
  this.sayNow = own;
  this.$("wait").textContent = "saying…";
  this.$("speakingText").textContent = text;
  this.$("speakingNow").hidden = false;
  const giveUp = new AbortController();
  const giveUpTimer = setTimeout(() => giveUp.abort(), 60000);
  try {
    const r = await fetch("/api/voice/say", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(Object.assign({text: text, lang: lang || ""}, try_ || {})),
      signal: giveUp.signal,
    });
    clearTimeout(giveUpTimer);
    if (this.sayNow !== own) return;           // a newer line took over
    if (!r.ok) { this.$("wait").textContent = (await r.json()).error; this.$("speakingNow").hidden = true; return; }
    // MP3 = the natural voice spoke; a WAV = the PC's flat stand-in, and
    // the helper says why (A42-2).
    const kind = (r.headers && r.headers.get && r.headers.get("Content-Type")) || "";
    if (kind.includes("mpeg")) this.showVoice({natural: true});
    else if (kind.includes("wav")) this.checkVoice();
    const blob = await r.blob();
    if (this.sayNow !== own) return;
    const url = URL.createObjectURL(blob);
    const player = new Audio(url);
    own.player = player;
    player.onerror = () => { this.$("wait").textContent = "The sound could not play."; this.$("speakingNow").hidden = true; };
    player.onplaying = () => this.spoke(text, player.duration);   // A46-1: gestures start now
    player.onended = () => { this.$("wait").textContent = ""; this.$("speakingNow").hidden = true; };
    // Revoked by listeners, not by onended: the blocked-sound path below
    // replaces onended, and a failed play() never ends - each of those kept
    // the whole answer's audio in memory for the life of the tab (found
    // 2026-11-21, leak hunt).
    const freeUrl = () => URL.revokeObjectURL(url);
    player.addEventListener("ended", freeUrl);
    player.addEventListener("error", freeUrl);
    try {
      await player.play();
    } catch(e) {
      // The browser allows sound only shortly after a click, and a long
      // model answer can outlive it. Offer the click instead of muting.
      this.$("wait").textContent = "";
      const again = document.createElement("button");
      again.textContent = "▶ Play the answer";
      again.onclick = () => { again.remove(); player.play()
                                .catch(() => { this.$("wait").textContent =
                                  "The sound could not play."; this.$("speakingNow").hidden = true; }); };
      player.onended = () => { again.remove(); this.$("wait").textContent = ""; this.$("speakingNow").hidden = true; };
      this.$("wait").appendChild(again);
    }
  } catch(e) {
    clearTimeout(giveUpTimer);
    if (this.sayNow !== own) return;
    this.$("wait").textContent = giveUp.signal.aborted
      ? "The voice helper did not answer. Try again in a moment." : "The sound could not play.";
    this.$("speakingNow").hidden = true;
  }
}

// Stops the answer this page is playing, if any (the next line, Stop, leaving).
  stopOwnVoice(){
  const old = this.sayNow;
  this.sayNow = null;
  if (old && old.player) { try { old.player.pause(); } catch(e) {} old.player.dispatchEvent(new Event("ended")); }
}

// What the rig's ONE speaking queue is doing (hub_speak.py, A4-4): a greeting
// or this page's own answer through a robot plays there, not in this browser,
// so the page cannot hear it end. null = unknown (not logged in, older hub).
  async rigSpeech(signal, timeoutMs = 1200){
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) return null;
  signal?.addEventListener("abort", abort, {once: true});
  const timer = setTimeout(abort, timeoutMs);
  try {
    const r = await fetch("/api/speak", {cache: "no-store", signal: controller.signal});
    return r.ok ? await r.json() : null;
  } catch (e) { return null; }
  finally { clearTimeout(timer); signal?.removeEventListener("abort", abort); }
}

  async rigQuiet(signal, maxMs = 30000){
  const until = Date.now() + maxMs;
  while (Date.now() < until && !signal?.aborted) {
    const st = await this.rigSpeech(signal, Math.min(1200, until - Date.now()));
    if (!st || !st.speaking) return;
    this.$("wait").textContent = "waiting for the robot to finish…";
    await new Promise(resolve => {
      const done = () => { clearTimeout(timer); signal?.removeEventListener("abort", done); resolve(); };
      const timer = setTimeout(done, 300);
      signal?.addEventListener("abort", done, {once: true});
      if (signal?.aborted) done();
    });
  }
}

  async rigSpokeWithin(ms, signal){
  const st = await this.rigSpeech(signal);
  return !!st && (st.speaking || (st.quietFor !== null && st.quietFor * 1000 < ms));
}

// Like this.speak(), but resolves only when playback finishes (onended).
// Used in the conversation loop so we don't listen again until the
// answer has fully played - prevents the assistant's voice being
// captured as a new question.
  deviceVoice(text, lang, explicitVoice){
  const t = this.cfg?.tts || {};
  const chain = this.svc?.use?.speak || this.cfg?.use?.speak || [];
  if (chain[0] === "gemini") return null;          // one talk, one voice (Google)
  const scenario = this.scenarioList().find(s => s.name === this.cfg?.scenario);
  if (t.fastDeviceVoice === false || t.enabled === false || explicitVoice || t.oneVoice || t.mixedVoice
      || t.style || this.styleNow || scenario?.style   // A45-25: it would drop the manner (default too)
      || scenario?.voice || scenario?.rate || scenario?.pitch || (t.pitch && !["+0Hz", "0Hz"].includes(t.pitch))
      || !chain.includes("local") || !window.speechSynthesis || !window.SpeechSynthesisUtterance) return null;
  const scripts = {th: /[\p{Script=Thai}\p{Script=Latin}]/u, en: /\p{Script=Latin}/u,
                   ja: /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Latin}]/u,
                   zh: /[\p{Script=Han}\p{Script=Latin}]/u};
  if (!scripts[lang] || [...text].some(c => /\p{L}/u.test(c) && !scripts[lang].test(c))) return null;
  return speechSynthesis.getVoices().find(v => v.localService && v.lang.toLowerCase().split("-")[0] === lang) || null;
}

  async speakAndWait(text, langOrSignal, maybeSignal, maybeVoice){
  const legacy = langOrSignal && typeof langOrSignal === "object" && "aborted" in langOrSignal;
  const lang = legacy ? this.detectLang(text) : (langOrSignal || this.detectLang(text));
  const signal = legacy ? langOrSignal : maybeSignal;
  if (signal?.aborted) return;
  const owner = {};
  this.replyOwner?.cancel();
  this.replyOwner = owner;
  const request = new AbortController();
  let player, url, utterance, timer, watchdog, requestTimer, finished = false;
  const own = () => this.replyOwner === owner;
  const cancelNative = () => {
    if (utterance && this.nativeReply === utterance) {
      this.nativeReply = null;
      speechSynthesis.cancel();
    }
  };
  let resolveAbort;
  const aborted = new Promise(resolve => { resolveAbort = resolve; });
  owner.cancel = () => {
    request.abort(); player?.pause(); cancelNative();
    resolveAbort({kind: "abort"});
  };
  signal?.addEventListener("abort", owner.cancel, {once: true});
  this.$("wait").textContent = "saying…";
  this.$("speakingText").textContent = text;
  this.$("speakingNow").hidden = false;
  // Prime a browser whose voice list arrives after the first lookup.
  window.speechSynthesis?.getVoices();
  const remote = (async () => {
    requestTimer = setTimeout(() => request.abort(), 15000);
    try {
      const r = await fetch("/api/voice/say", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(Object.assign({text, lang}, typeof maybeVoice === "object" ? maybeVoice : (maybeVoice ? {voice: maybeVoice} : {}))),
        signal: request.signal,
      });
      const kind = r.headers?.get?.("Content-Type") || "";
      if (!r.ok || kind.includes("json")) throw new Error("The voice could not answer.");
      const blob = await r.blob();
      if (!blob.size) throw new Error("The voice returned no sound.");
      return {kind: "audio", blob};
    } catch (error) { return {kind: "error", error}; }
    finally { clearTimeout(requestTimer); }
  })();
  const native = new Promise(resolve => {
    timer = setTimeout(() => {
      const voice = this.deviceVoice(text, lang, maybeVoice);
      if (!voice || !own() || signal?.aborted || speechSynthesis.speaking || speechSynthesis.pending) {
        resolve({kind: "nativeUnavailable"}); return;
      }
      utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = voice; utterance.lang = voice.lang;
      const rate = Number.parseFloat(this.cfg?.tts?.rate || "0");
      utterance.rate = Math.max(0.1, Math.min(3, 1 + (Number.isFinite(rate) ? rate : 0) / 100));
      this.nativeReply = utterance;
      let started = false, end;
      const done = new Promise(r => { end = r; });
      utterance.onstart = () => {
        if (!own() || signal?.aborted || finished) return cancelNative();
        started = true; clearTimeout(watchdog);
        this.spoke(text, NaN);                                  // A46-1: length unknown
        watchdog = setTimeout(() => { cancelNative(); end({ok: false}); },
          Math.max(15000, Math.min(120000, text.length * 180 / utterance.rate + 5000)));
        resolve({kind: "native", done});
      };
      utterance.onend = () => { end({ok: true}); };
      utterance.onerror = () => {
        end({ok: false});
        if (!started) resolve({kind: "nativeError"});
      };
      watchdog = setTimeout(() => { cancelNative(); resolve({kind: "nativeError"}); }, 2000);
      try { speechSynthesis.speak(utterance); }
      catch (e) { cancelNative(); resolve({kind: "nativeError"}); }
    }, 650);
  });
  try {
    let winner = await Promise.race([remote, native, aborted]);
    if (winner.kind === "error") {
      const backup = await Promise.race([native, aborted]);
      if (backup.kind !== "native" && backup.kind !== "abort") throw winner.error;
      winner = backup;
    }
    if (["nativeError", "nativeUnavailable"].includes(winner.kind)) winner = await Promise.race([remote, aborted]);
    if (winner.kind === "abort" || !own() || signal?.aborted) return;
    clearTimeout(timer);
    if (winner.kind === "native") {
      this.showVoice({natural: false, why: "using an installed voice on this device for a quicker reply"});
      const ended = await Promise.race([winner.done, aborted]);
      if (ended.kind !== "abort" && !ended.ok && own()) this.say("The sound stopped before it finished.");
      return;
    }
    clearTimeout(watchdog); cancelNative();
    if (winner.kind === "error") throw winner.error;
    url = URL.createObjectURL(winner.blob);
    player = new Audio(url);
    player.onplaying = () => this.spoke(text, player.duration);   // A46-1: gestures start now
    const playback = new Promise((resolve, reject) => {
      player.onended = () => resolve({ok: true});
      player.onerror = () => reject(new Error("The sound could not play."));
      watchdog = setTimeout(() => reject(new Error("Playback stopped answering.")),
        Math.max(15000, Math.min(120000, text.length * 180 + 5000)));
      Promise.resolve(player.play()).catch(reject);
    });
    await Promise.race([playback, aborted]);
  } catch (e) {
    if (own() && !signal?.aborted) this.say("The sound could not play. Check sound permission and try again.");
  } finally {
    finished = true;
    request.abort();
    clearTimeout(timer); clearTimeout(watchdog); clearTimeout(requestTimer);
    signal?.removeEventListener("abort", owner.cancel);
    player?.pause();
    if (url) URL.revokeObjectURL(url);
    if (utterance && this.nativeReply === utterance) this.nativeReply = null;
    if (own()) {
      this.replyOwner = null;
      this.$("speakingNow").hidden = true;
      this.$("wait").textContent = "";
    }
  }
}

// An answer may name a saved sequence and a module (one line in
// qa_data.json). THIS page drives the show clock, because this page is
// what holds the login - the voice helper never touches it. The move
// starts by itself; Stop sits beside it until the show ends.

// One move on screen at a time: a fresh answer must retire the previous
// Stop and its polling, or intervals stack and two buttons fight.
  mvClear(){
  if (this.mvTimer) { clearInterval(this.mvTimer); this.mvTimer = null; }
  if (this.mvBtn) { this.mvBtn.remove(); this.mvBtn = null; }
}
// A saved answer names its robot by NAME ("Nong"), not by which PC or cable
// it hangs off - so the robot can be moved between PCs without editing
// qa_data.json. This page asks the hub for every robot it can see, right
// now, and matches names case-insensitively.
  async findRobot(name){
  const all = await fetch("/api/modules/all").then(x => x.json()).catch(() => null);
  const mods = (all && all.modules) || [];
  const want = String(name).trim().toLowerCase();
  const bot = mods.find(m => String(m.name || "").trim().toLowerCase() === want) || null;
  // A module row lists every way in (routes); a LIVE one must carry the
  // show - a stale-only row is as good as absent, so the visitor hears
  // "not found" instead of a dead end.
  if (bot) {
    const live = (bot.routes || []).find(rt => !rt.stale) || null;
    bot.dev = live && live.dev;
  }
  return bot;
}

// ---- Moves while talking (A46-1, user 2026-10-22) -------------------------
// An answer that names no move of its own gets arm gestures that fit its
// words. The HUB picks and times them (config/gestures.json, fitted to the
// robot's size and kept clear of its body by Nong Studio); this page only says
// WHEN: as the sound starts, with how long it lasts, so the moves land on
// their words. Stop ends them with the answer.
  spoke(text, sec){
  this.lastSpoke = {text, sec, at: Date.now()};
  const w = this.speechWait;
  if (w && w.text === text) { this.speechWait = null; w.done(sec); }
  else if (w && text && text === this.firstPart && w.text.startsWith(text)) {
    this.speechWait = null; w.done(this.wholeSec(w.text, text, sec));
  }
}

// An answer said in two parts (round 3) starts when its first part does; its
// length is guessed from that part's, in proportion to the letters.
  wholeSec(whole, part, sec){
  return Number.isFinite(sec) ? sec * whole.length / Math.max(1, part.length) : NaN;
}
  async gestureRobot(){
  const all = await fetch("/api/modules/all").then(x => x.json()).catch(() => null);
  const mods = (all && all.modules) || [];
  const live = m => (m.routes || []).find(rt => !rt.stale);
  const want = (this.$("globalRobot") ? this.$("globalRobot").value : "").trim().toLowerCase();
  const bot = want && want !== "__all__"
    ? mods.find(m => String(m.name || "").trim().toLowerCase() === want)
    : (mods.find(m => String(m.type || "").toLowerCase() === "nong" && live(m)) || mods.find(live));
  const rt = bot && live(bot);
  return rt ? {name: bot.name, dev: rt.dev} : null;
}
  async doGestures(text, lang, signal, gesture){
  if (!text || !this.$("gestOn") || !this.$("gestOn").checked) return;
  let started = null;
  const ls = this.lastSpoke, fp = this.firstPart;
  if (this.$("sound") && this.$("sound").checked && fp && ls && ls.text === fp && text !== fp
      && text.startsWith(fp) && Date.now() - ls.at < 60000) {
    started = Promise.resolve(this.wholeSec(text, ls.text, ls.sec));   // its first part already plays
  } else if (this.$("sound") && this.$("sound").checked) {
    // wait for THIS answer's sound; registered before it is asked for
    started = new Promise(done => {
      this.speechWait = {text, done};
      const t = setTimeout(() => done(null), 20000);
      signal?.addEventListener("abort", () => { clearTimeout(t); done(null); }, {once: true});
    });
  }
  const bot = await this.gestureRobot();
  const sec = started ? await started : NaN;
  if (!bot || signal?.aborted || sec === null) return;
  const sc = this.scenarioNow();
  const manner = (sc && sc.style) || this.cfg?.tts?.style || this.styleNow || "";
  const p = await fetch("/api/gestures/play", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({dev: bot.dev, text, lang: lang || "", manner, event: this.cfg?.scenario || "",
                          ms: Number.isFinite(sec) ? Math.round(sec * 1000) : 0, gesture: gesture || ""}),
  }).then(x => x.json()).catch(() => null);
  const box = this.$("gestOn").parentElement || {};
  box.title = p && p.ok ? "Moving with: " + p.picks.map(x => x.label).join(", ")
    : "Move the robot's arms with the words while it answers" + (p && p.why ? " (" + p.why + ")" : "");
  if (p && p.ok && signal) {
    signal.addEventListener("abort", async () => {
      const st = await fetch("/api/play").then(x => x.json()).catch(() => null);
      if (st && st.running && st.name === "gestures") fetch("/api/play/stop", {method: "POST"}).catch(() => {});
    }, {once: true});
  }
}

  async doMove(r, signal){
  if (this.movePending) await this.movePending.catch(() => {});
  if (signal?.aborted) return;
  const moveOwner = {};
  this.moveOwner = moveOwner;
  if (this.$("moveOn") && !this.$("moveOn").checked) return;
  this.mvClear();

  // Determine which robot(s) and move(s) to execute
  const rawMoves = (Array.isArray(r.moves) && r.moves.length > 0)
    ? r.moves.filter(m => m && m.move)
    : ((r.move) ? [{module: r.module, move: r.move}] : []);

  if (!rawMoves.length && !(r.move && r.module)) return;

  const globalRob = this.$("globalRobot") ? this.$("globalRobot").value : "";
  let targetMoves = [];

  if (globalRob === "__all__") {
    // All robots override: run all available robots
    const robotsToRun = (this.robots && this.robots.length > 0) ? this.robots : (r.module ? [r.module] : []);
    targetMoves = robotsToRun.map(botName => {
      const match = rawMoves.find(m => m.module === botName);
      return {module: botName, move: match ? match.move : (r.move || (rawMoves[0] && rawMoves[0].move))};
    }).filter(m => m.move);
  } else if (globalRob) {
    // Single robot override
    const match = rawMoves.find(m => m.module === globalRob);
    const chosenMove = match ? match.move : (r.move || (rawMoves[0] && rawMoves[0].move));
    if (chosenMove) {
      targetMoves = [{module: globalRob, move: chosenMove}];
    }
  } else {
    // Per-answer
    targetMoves = rawMoves;
  }

  if (!targetMoves.length) return;

  let stopped = false, started = false, stopRequest;
  const halt = () => {
    stopped = true;
    if (started && this.moveOwner === moveOwner) {
      stopRequest ||= fetch("/api/play/stop", {method: "POST"}).catch(() => {});
    }
  };
  signal?.addEventListener("abort", halt, {once: true});
  this.mvBtn = document.createElement("button");
  this.mvBtn.textContent = "■ Stop the move";
  const button = this.mvBtn;
  this.mvBtn.onclick = () => {
    halt();
    this.mvClear();
  };
  this.$("wait").textContent = "";
  this.$("wait").appendChild(this.mvBtn);

  try {
  for (let idx = 0; idx < targetMoves.length; idx++) {
    if (stopped) break;
    const item = targetMoves[idx];
    const modName = item.module || r.module;
    const moveName = item.move || r.move;
    if (!moveName) continue;

    const labelPrefix = targetMoves.length > 1 ? `[${idx + 1}/${targetMoves.length}] ` : "";
    this.$("wait").textContent = labelPrefix + "looking for " + modName + "…";
    this.$("wait").appendChild(this.mvBtn);

    try {
      const bot = await this.findRobot(modName);
      if (stopped) break;
      if (!bot || !bot.dev) {
        const all = await fetch("/api/modules/all").then(x => x.json()).catch(() => null);
        const here = (((all && all.modules) || [])
                      .map(m => m.name).filter(Boolean).join(", ")) || "none";
        this.$("wait").textContent = labelPrefix + "No robot named " + modName
                              + " answered just now. Here now: " + here + ".";
        this.$("wait").appendChild(this.mvBtn);
        await new Promise(res => setTimeout(res, 1500));
        continue;
      }

      if (stopped) break;
      const st = await fetch("/api/play", {signal}).then(x => x.json()).catch(() => null);
      if (stopped) break;
      if (st && st.running && st.dev === bot.dev) {
        this.$("wait").textContent = labelPrefix + bot.name + " is already moving - ask again once it stops.";
        this.$("wait").appendChild(this.mvBtn);
        await new Promise(res => setTimeout(res, 1500));
        continue;
      }

      this.$("wait").textContent = labelPrefix + "getting the moves…";
      this.$("wait").appendChild(this.mvBtn);
      let s;
      if (moveName.startsWith("@profile/")) {
        const query = new URLSearchParams({kind: "motions", name: moveName.slice(9),
          profile: r.profile || this.profileInfo?.active || ""});
        const file = await fetch("/api/voice/profiles?" + query, {signal}).then(x => x.json());
        s = file.ok ? await fetch("/api/seqsteps", {method: "POST", signal,
          headers: {"Content-Type": "application/json"}, body: JSON.stringify({text: file.text})}).then(x => x.json()) : file;
      } else {
        s = await fetch("/api/seqsteps?name=" + encodeURIComponent(moveName), {signal}).then(x => x.json());
      }
      if (stopped) break;
      if (!s.ok) {
        this.$("wait").textContent = labelPrefix + (s.error || "cannot read that move.");
        this.$("wait").appendChild(this.mvBtn);
        await new Promise(res => setTimeout(res, 1500));
        continue;
      }

      if (stopped) break;
      started = true;
      const dispatch = (async () => {
      const p = await fetch("/api/play", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({dev: bot.dev, steps: s.steps,
                              loop: s.loop, name: moveName}),
      }).then(x => x.json());
      if (stopped) {
        await stopRequest;
        await fetch("/api/play/stop", {method: "POST"}).catch(() => {});
      }
      return p;
      })();
      this.movePending = dispatch;
      let p;
      try { p = await dispatch; }
      finally { if (this.movePending === dispatch) this.movePending = null; }
      if (stopped) break;
      if (p.error) {
        this.$("wait").textContent = labelPrefix + p.error;
        this.$("wait").appendChild(this.mvBtn);
        await new Promise(res => setTimeout(res, 1500));
        continue;
      }

      await new Promise(res => {
        const checkInterval = setInterval(async () => {
          if (stopped) {
            clearInterval(checkInterval);
            res();
            return;
          }
          const playSt = await fetch("/api/play").then(x => x.json()).catch(() => null);
          if (!playSt || !playSt.running) {
            clearInterval(checkInterval);
            res();
          }
        }, 500);
      });
    } catch(e) {
      if (stopped || signal?.aborted) break;
      this.$("wait").textContent = labelPrefix + "The robot did not take that move — log in first?";
      this.$("wait").appendChild(this.mvBtn);
      await new Promise(res => setTimeout(res, 1500));
    }
  }
  } finally {
    signal?.removeEventListener("abort", halt);
    if (this.mvBtn === button) this.mvClear();
  }
}

// ---- Settings (A20-12; tabs and the answers sheet A42-1). The stores live
// on the brain PC; this page reads them through the hub and saves through the
// same gated doors as everything else that can change the rig. The helper
// picks edits up with no restart.

static MODEL_WORDS = [["base", "Fast"], ["small", "Balanced"],
                     ["medium", "Most accurate"]];

// The languages an answer is written in: [language, the key it is saved
// under]. The store's own shape - service.py reads qa_data.json the same way.
static ANSWER_KEYS = [["th", "answer"], ["en", "answer_en"],
                      ["ja", "answer_ja"], ["zh", "answer_zh"]];

// Which language column a way of asking belongs in, by its letters - the
// helper's own detect_lang (service.py), so the page and the matcher agree.
// The store keeps ONE `questions` list (every reader matches against all of
// it); the sheet only splits it per language (A42-2, user 2026-10-15).
static askLang(text){
  // Same ranges and order as service.py scripts_in / detect_lang.
  const R = [
    ["th", [[0x0E00, 0x0E7F]]],
    ["ko", [[0xAC00, 0xD7AF], [0x1100, 0x11FF], [0x3130, 0x318F], [0xA960, 0xA97F], [0xD7B0, 0xD7FF], [0xFFA0, 0xFFDC]]],
    ["ja", [[0x3040, 0x309F], [0x30A0, 0x30FF], [0x31F0, 0x31FF], [0xFF66, 0xFF9F]]],
    ["zh", [[0x4E00, 0x9FFF], [0x3400, 0x4DBF], [0xF900, 0xFAFF], [0x20000, 0x3134F]]],
    ["ru", [[0x0400, 0x052F], [0x2DE0, 0x2DFF], [0xA640, 0xA69F]]],
    ["ar", [[0x0600, 0x06FF], [0x0750, 0x077F], [0x08A0, 0x08FF], [0xFB50, 0xFDFF], [0xFE70, 0xFEFF]]],
    ["hi", [[0x0900, 0x097F], [0xA8E0, 0xA8FF]]],
    ["en", [[0x41, 0x5A], [0x61, 0x7A], [0x00C0, 0x024F], [0x1E00, 0x1EFF], [0xFF21, 0xFF3A], [0xFF41, 0xFF5A]]],
  ];
  const found = new Set();
  for (const ch of String(text || "")) {
    const cp = ch.codePointAt(0);
    if (cp === 0xD7 || cp === 0xF7) continue;
    const hit = R.find(([, spans]) => spans.some(([lo, hi]) => cp >= lo && cp <= hi));
    if (hit) found.add(hit[0]);
  }
  return R.map(([l]) => l).find(l => found.has(l)) || "th";
}

// A language in its own words ("th" -> "ไทย"), from the browser, so a fifth
// language needs no table of names here.
static langName(code){
  // named in the page's own language: "Thai" on an English page, not "ไทย"
  const ui = window.MICELang && MICELang.current();
  try { return new Intl.DisplayNames([ui && ui !== "off" ? ui : "en"], {type: "language"}).of(code) || code; }
  catch (e) { return code; }
}

  // Every language the store speaks: its voice map first, then the answers'.
  langs(){
  // A key becomes a column (answer_<code>): "ko-KR"/"KO" are ko, and a key
  // that is not a language code (" ", "../x", "answer") is skipped - the same
  // rule as service.py Brain.supported_langs.
  const code = k => String(k).trim().replace(/_/g, "-").split("-")[0].toLowerCase();
  const ok = c => /^[a-z]{2,3}$/.test(c);
  const keys = v => Array.isArray(v) ? v : Object.keys(v || {});
  const out = [];
  const add = k => { const c = code(k); if (ok(c) && !out.includes(c)) out.push(c); };
  keys(((this.cfg || {}).tts || {}).voices).forEach(add);
  keys(((this.cfg || {}).stt || {}).languages).forEach(add);
  VoiceApp.ANSWER_KEYS.forEach(([l]) => add(l));
  return out;
}

  answerKeys(){
  const out = VoiceApp.ANSWER_KEYS.map(([l, k]) => [l, k]);
  this.langs().forEach(l => {
    if (!out.some(([x]) => x === l)) out.push([l, l === "th" ? "answer" : "answer_" + l]);
  });
  return out;
}

  // Voice ▸ Questions (A47-3): bars per topic, source, language, prize and
  // the most asked; a 24-column histogram per hour. Drawn from /api/questions.
  async loadQuestions(){
  const day = this.$("qDay") ? this.$("qDay").value : "";
  const a = await MICE.Api.get("/api/questions" + (day ? "?day=" + encodeURIComponent(day) : ""));
  if (!a.ok) { if (this.$("qTotal")) this.$("qTotal").textContent = a.says || "could not read the questions"; return; }
  const st = a.data.stats, esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const sel = this.$("qDay");
  if (sel && sel.options.length !== st.days.length + 1) {
    sel.innerHTML = '<option value="">every day</option>' + st.days.slice().reverse().map(d => '<option>' + esc(d) + '</option>').join("");
    sel.value = day;
  }
  this.$("qTotal").textContent = st.total + " questions";
  const bars = (id, obj) => {
    const e = Object.entries(obj || {}).sort((x, y) => y[1] - x[1]);
    const top = e.length ? e[0][1] : 1;
    this.$(id).innerHTML = e.length ? e.map(([n, c]) => '<div><span class="qn">' + esc(n) + '</span><b style="width:' +
      Math.max(3, 100 * c / top) + '%"></b><span>' + c + '</span></div>').join("") : '<p class="mini">none yet</p>';
  };
  bars("qTopic", st.topic); bars("qSource", st.source); bars("qLang", st.lang); bars("qPrize", st.prize); bars("qTop", st.question);
  const un = Object.entries(st.unsaved || {});
  if (!this.$("qUnsaved")) return;
  this.$("qUnsaved").innerHTML = un.length ? un.map(([n, c], i) => '<div class="row"><span style="flex:1">' + esc(n) +
    ' <span class="mini">(' + c + ')</span></span><button data-i="' + i + '">Make an answer</button></div>').join("") :
    '<p class="mini">none: every question had a saved answer</p>';
  this.$("qUnsaved").querySelectorAll("button[data-i]").forEach(b => { b.onclick = () => this.answerFrom(un[+b.dataset.i][0]); });
  if (!this.topicsLoaded) this.loadTopics();
  const hours = Object.keys(st.hour).map(Number).sort((x, y) => x - y), max = Math.max(1, ...Object.values(st.hour));
  this.$("qHour").innerHTML = hours.map(h => '<div title="' + h + ':00 · ' + st.hour[h] + '"><b style="height:' +
    (100 * st.hour[h] / max) + '%"></b><span>' + (h % 3 ? "" : h) + '</span></div>').join("");
}

  // A question people keep asking becomes a saved answer (A47-8): open the
  // Answers tab with a new row that already holds the question.
  answerFrom(question){
  this.showTab("answers");
  this.addAnswerRow([question]);
}

  // Voice ▸ Questions ▸ Topics (A47-8): config/voice_topics.json on the page.
  async loadTopics(){
  const a = await MICE.Api.get("/api/questions/topics");
  if (!a.ok) return;
  this.topicsLoaded = true;
  this.topicsFallback = a.data.fallback;
  this.$("qTopicsT").tBodies[0].innerHTML = "";
  (a.data.topics || []).forEach(t => this.topicRow(t));
}

  topicRow(t){
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const tr = document.createElement("tr");
  tr.innerHTML = '<td><input data-k="id" value="' + esc(t.id) + '" size="10"></td>' +
    '<td><input data-k="label" value="' + esc(t.label) + '"></td>' +
    '<td><textarea data-k="patterns" rows="2" style="width:100%">' + esc((t.patterns || []).join("\n")) + '</textarea></td>' +
    '<td><button>remove</button></td>';
  tr.querySelector("button").onclick = () => tr.remove();
  this.$("qTopicsT").tBodies[0].appendChild(tr);
}

  async saveTopics(){
  const topics = [...this.$("qTopicsT").tBodies[0].rows].map(r => {
    const g = k => r.querySelector('[data-k="' + k + '"]').value;
    return {id: g("id").trim(), label: g("label").trim(), patterns: g("patterns").split("\n").map(x => x.trim()).filter(Boolean)};
  }).filter(t => t.id || t.patterns.length);
  const a = await MICE.Api.post("/api/questions/topics", {topics, fallback: this.topicsFallback});
  this.$("qTopicsStat").textContent = a.ok && a.data.ok !== false ? "Topics saved. New questions use them."
    : (a.says || (a.data && a.data.error) || "could not save");
}

  showTab(name){
  if (this.tabs) this.tabs.show(name);
}

  async loadStores(){
  const profiles = await fetch("/api/voice/profiles").then(r => r.json()).catch(() => null);
  if (profiles?.ok && Array.isArray(profiles.names)) this.showProfiles(profiles);
  const [c, f, ls] = await Promise.all([
    fetch("/api/voice/config").then(x => x.json()).catch(() => null),
    fetch("/api/voice/faq").then(x => x.json()).catch(() => null),
    fetch("/api/list?kind=sequences").then(x => x.json()).catch(() => null),
  ]);
  if (!c || !c.ok) return;                 // the down-card already explains
  this.resetImport();                      // added voices belong to one character
  this.sayTyped = false; this.sayDrafts = {};   // so do words typed and not saved
  const snapshot = profiles?.config ? profiles : c;
  this.cfg = snapshot.config;
  if (this.$("gestOn") && this.cfg.gestures) this.$("gestOn").checked = this.cfg.gestures.on !== false;
  this.profileRevision = snapshot.revision;
  this.faqs = profiles?.faqs || ((f && f.ok && Array.isArray(f.faqs)) ? f.faqs : []);
  this.seqs = [...((ls && ls.files) || []), ...((this.profileInfo?.assets?.motions || []).map(n => "@profile/" + n))];
  this.fillAnswers(); this.fillVoice(); this.fillWords(); this.fillScenario(); this.fillThai(); this.fillFaces(); this.fillAdvanced();
  this.fillAskLangs();
  this.loadServices();
  // Finding every robot on every PC took 10 s the first time (measured
  // 2026-10-15) and EVERY settings box stayed empty until it came back - the
  // page looked broken. The boxes fill now; the robot lists catch up.
  this.loadRobots();
  clearTimeout(this.gvTimer);      // the Google box shows this character's choices
  this.$("gvStat").textContent = "";
  this.loadGoogle();
  this.profileDirty = false;
}

  showProfiles(info){
    this.profileInfo = info;
    if (this.$("profileFolder")) this.$("profileFolder").textContent = info.folder || "";
    const pick = this.$("profilePick");
    if (!pick) return;
    this.fillPick(pick, "Choose a character", info.names, info.active);
    this.$("profileStat").textContent = info.readOnly
      ? "Default is kept safe. Make a named copy to save changes."
      : "Using “" + info.active + "”. Saves affect only this character.";
  }

  async profileAction(action, extra = {}){
    const stat = this.$("profileStat");
    if ((action === "select" || action === "create") &&
        (this.profileDirty || this.unsavedSay() || this.sheet.some(row => row.dirty) || this.removedRows)) {
      stat.textContent = "Save your edits first, or reload the saved character."; return false;
    }
    if (this.convActive || this.mvBtn || this.$("speakingNow")?.hidden === false) {
      stat.textContent = "Finish or stop speaking and moving before changing characters."; return false;
    }
    const name = action === "create" ? this.$("profileName").value.trim() : this.$("profilePick").value;
    stat.textContent = "Saving…";
    try {
      const response = await fetch("/api/voice/profiles", {method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({action, name, revision: this.profileRevision, ...extra})});
      const result = await response.json();
      if (!response.ok || !result.ok) {
        stat.textContent = response.status === 401 ? MICELogin.required("Log in to save a character.")
          : result.error || "That did not save.";
        return false;
      }
      this.profileRevision = result.revision;
      this.showProfiles(result);
      this.convHistory = [];
      if (action !== "upload") await this.loadStores();
      else {
        this.seqs = this.seqs.filter(n => !n.startsWith("@profile/")).concat(result.assets.motions.map(n => "@profile/" + n));
        this.sheet.forEach(row => row.mvs?.forEach(m => this.fillPick(m.s, "(no move)", this.seqs, m.s.value)));
        this.sheet.forEach(row => { if (row.audioPick) this.fillPick(row.audioPick, "Speak the answer", result.assets.audio, row.item.audio || ""); });
      }
      return true;
    } catch (error) { stat.textContent = "The voice helper is not answering. Nothing was changed here."; return false; }
  }

  async reloadProfile(){
    if ((this.profileDirty || this.unsavedSay() || this.sheet.some(row => row.dirty) || this.removedRows) &&
        !confirm("Reload saved values and discard the edits on this page?")) return;
    await this.loadStores();
  }

  async uploadProfileAsset(){
    const file = this.$("profileFile").files[0];
    if (!file || file.size > 2097152) {
      this.$("profileStat").textContent = "Choose a sound or move file up to 2 MB."; return;
    }
    const data = await new Promise((resolve, reject) => {
      const reader = new FileReader(); reader.onload = () => resolve(String(reader.result).split(",")[1]);
      reader.onerror = reject; reader.readAsDataURL(file);
    }).catch(() => null);
    if (data && await this.profileAction("upload", {kind: this.$("profileKind").value, name: file.name, data}))
      this.$("profileFile").value = "";
  }

  async loadRobots(){
  const ms = await fetch("/api/modules/all").then(x => x.json()).catch(() => null);
  this.robots = (((ms || {}).modules) || []).map(m => m.name).filter(Boolean);
  const grSel = this.$("globalRobot");
  if (grSel) {
    const cur = this.globalRobot || grSel.value || "";
    grSel.textContent = "";
    const opt = (v, t) => {
      const o = document.createElement("option");
      o.value = v; o.textContent = t;
      grSel.appendChild(o);
    };
    opt("", "the answer's own");
    opt("__all__", "all robots");
    this.robots.forEach(name => opt(name, name));
    if (cur && cur !== "__all__" && !this.robots.includes(cur)) opt(cur, "(missing) " + cur);
    grSel.value = cur;
  }
  // The sheet's robot boxes, in place: redrawing would drop a cell being typed in.
  this.sheet.forEach(row => (row.mvs || []).forEach(m =>
    this.fillPick(m.r, "(no robot)", this.robots, m.r.value)));
}

  // Every save writes the whole store, so each tab's Save keeps the others.
  async postConfig(statId){
  this.$(statId).textContent = "saving…";
  this.collectWords(); this.collectVoice(); this.collectScenario(); this.collectThai(); this.collectFaces(); this.collectAdvanced();
  this.collectServices();
  let r;
  try {
    r = await fetch("/api/voice/config", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({config: this.cfg, revision: this.profileRevision})});
  } catch(e) {
    this.$(statId).textContent = "The voice helper is not answering."; return false;
  }
  if (r.status === 401) {
    this.$(statId).textContent = MICELogin.required(
      "Saving needs a login — log in at the top of this page, then press Save again.");
    return false;
  }
  if (!r.ok) {
    this.$(statId).textContent = ((await r.json().catch(() => ({}))).error)
                          || "That did not save — try again.";
    return false;
  }
  this.profileRevision = (await r.json()).revision || this.profileRevision;
  this.profileDirty = false;
  this.$(statId).textContent = "Saved in " + (this.profileInfo?.active || "this PC") + ".";
  this.fillAskLangs();
  this.loadServices();
  const h = await fetch("/api/voice/health").then(x => x.json()).catch(() => null);
  if (h && h.parts) this.updateParts(h.parts);
  return true;
}

  // Saves the answers. Its word goes beside the Save button; the edits on
  // screen are kept whatever happens, so nothing typed is lost to a refusal.
  async postFaqs(faqs = this.faqs){
  const stat = this.$("ansStat");
  let r;
  try {
    r = await fetch("/api/voice/faq", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({faqs, revision: this.profileRevision})});
  } catch(e) {
    stat.textContent = "The voice helper is not answering — nothing was saved."; return false;
  }
  if (r.status === 401) {
    stat.textContent = MICELogin.required(
      "Saving needs a login — log in at the top of this page, then press Save again.");
    return false;
  }
  if (!r.ok) {
    stat.textContent = ((await r.json().catch(() => ({}))).error)
                       || "That did not save — try again.";
    return false;
  }
  this.profileRevision = (await r.json()).revision || this.profileRevision;
  return true;
}

// ---- Answers: a sheet (A42-1) ------------------------------------------
// User 2026-10-15: *like Excel would be easier; pressing Edit scrolled to
// the bottom and I could not tell where to change it*. Every cell is a box
// typed into where it stands; changed rows are marked; ONE Save sends them
// all. Undo puts back what is saved.
  fillAnswers(){
  this.removedRows = 0;
  this.sheet = (this.faqs || []).map(item => ({item: JSON.parse(JSON.stringify(item)), dirty: false}));
  this.drawSheet();
}

  
  setLangFilter(lang) {
    this.currentLangFilter = lang;
    const table = this.$("ansTable");
    if (!table) return;
    table.classList.remove("view-all", "view-th", "view-en", "view-ja", "view-zh");
    if (lang !== "all") {
      table.classList.add("view-" + lang);
    }
    document.querySelectorAll(".lang-pill").forEach(b => {
      b.classList.toggle("active", b.getAttribute("onclick") && b.getAttribute("onclick").includes("'" + lang + "'"));
    });
  }

  drawSheet(){
  const head = this.$("ansHead"), body = this.$("ansRows");
  head.textContent = "";
  const th = t => { const e = document.createElement("th"); e.textContent = t; head.appendChild(e); };
  ["#"].forEach(th);
  this.answerKeys().forEach(([l]) => {
    const e = document.createElement("th");
    e.textContent = VoiceApp.langName(l);
    e.dataset.lang = l;
    head.appendChild(e);
  });
  ["Robot move", ""].forEach(th);
  body.textContent = "";
  this.sheet.forEach((row, i) => body.appendChild(this.sheetRow(row, i)));
  this.$("ansEmpty").hidden = this.sheet.length > 0;
  this.findAnswers();
  this.markDirty();
}

  // One answer as one row of boxes.
  sheetRow(row, i){
  const tr = document.createElement("tr");
  row.tr = tr;
  const td = () => { const c = document.createElement("td"); tr.appendChild(c); return c; };
  const changed = () => { row.dirty = true; tr.classList.remove("bad"); this.markDirty(); };
  const button = (text, title, fn) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = text; b.title = title; b.onclick = fn;
    return b;
  };
  td().textContent = String(i + 1);

  // Each language is one column: how people ask it on top, what the rig
  // says under it. The asks are ONE list in the store, joined back here.
  row.asks = {};
  row.says = {};
  const aKeys = this.answerKeys();
  const joinAsks = () => {
    row.item.questions = aKeys
      .flatMap(([l]) => row.asks[l].value.split("\n"))
      .map(s => s.trim()).filter(Boolean);
    changed();
  };
  aKeys.forEach(([lang, key]) => {
    const c = td();
    c.dataset.lang = lang;
    const ask = this.cell(this.asksIn(row.item.questions, lang).join("\n"),
                          "people ask… (one per line)", joinAsks);
    ask.classList.add("ask");
    row.asks[lang] = ask;
    c.appendChild(ask);
    const box = this.cell(row.item[key], "it says…",
                          v => { row.item[key] = v.trim(); changed(); });
    row.says[lang] = box;
    const bar = document.createElement("div");
    bar.className = "cellbar";
    bar.appendChild(button("▶", "Hear it", () => this.hear(box.value.trim(), lang)));
    c.appendChild(box);
    c.appendChild(bar);
  });

  // Moves: a robot and one of its saved sequences, as many pairs as wanted.
  const mc = td();
  mc.className = "moves";
  row.mvs = [];
  const list = document.createElement("div");
  const syncMoves = () => {
    row.item.moves = row.mvs.filter(m => !m.gone)
                     .map(m => ({module: m.r.value, move: m.s.value}))
                     .filter(m => m.module || m.move);
    changed();
  };
  const addMove = (m) => {
    const d = document.createElement("div");
    d.className = "mv";
    const r = document.createElement("select");
    this.fillPick(r, "(no robot)", this.robots, m.module || "");
    const s = document.createElement("select");
    this.fillPick(s, "(no move)", this.seqs, m.move || "");
    const one = {r, s, gone: false};
    r.onchange = s.onchange = syncMoves;
    d.appendChild(r); d.appendChild(s);
    d.appendChild(button("✕", "Take this move off", () => { one.gone = true; d.remove(); syncMoves(); }));
    list.appendChild(d);
    row.mvs.push(one);
  };
  this.answerMoves(row.item).forEach(addMove);
  mc.appendChild(list);
  mc.appendChild(button("＋ move", "Add a robot move", () => addMove({})));

  const ac = td();
  const acts = document.createElement("div");
  acts.className = "acts";
  const complete = document.createElement("label");
  complete.className = "pick";
  const only = document.createElement("input");
  only.type = "checkbox"; only.checked = !!row.item.wholeQuestion;
  only.onchange = () => { row.item.wholeQuestion = only.checked; changed(); };
  complete.appendChild(only);
  complete.appendChild(document.createTextNode("Match only a short, complete question"));
  acts.appendChild(complete);
  acts.appendChild(button("🌐 Translate", "Fill the empty languages, and add the ways of asking in each language",
                          () => this.translateRow(row, true)));
  acts.appendChild(button("✕ Delete", "Delete this answer (Undo changes brings it back until you save)",
                          () => this.deleteRow(row)));
  if (this.profileInfo) {
    const label = document.createElement("label");
    label.textContent = "Recorded sound ";
    const audio = document.createElement("select");
    audio.setAttribute("aria-label", "Recorded sound for this answer");
    this.fillPick(audio, "Speak the answer", this.profileInfo.assets.audio || [], row.item.audio || "");
    audio.onchange = () => { row.item.audio = audio.value; changed(); };
    row.audioPick = audio;
    label.appendChild(audio); acts.appendChild(label);
  }
  ac.appendChild(acts);
  return tr;
}

  // A cell: a box that grows with what is typed, like a spreadsheet row.
  asksIn(questions, lang){
  return (questions || []).filter(q => VoiceApp.askLang(q) === lang);
}

  // The box to type in first: the first language with a way of asking, else
  // the first language.
  firstAsk(row){
  if (!row || !row.asks) return null;
  const ls = this.answerKeys().map(([l]) => l);
  return row.asks[ls.find(l => row.asks[l] && row.asks[l].value.trim()) || ls[0]];
}

  cell(value, hint, onInput){
  const ta = document.createElement("textarea");
  ta.rows = 1;
  ta.value = value || "";
  ta.placeholder = hint || "";
  ta.addEventListener("input", () => { this.grow(ta); onInput(ta.value); });
  setTimeout(() => this.grow(ta), 0);
  return ta;
}

  grow(ta){
  if (!ta.style || typeof ta.scrollHeight !== "number") return;
  ta.style.height = "auto";
  ta.style.height = ta.scrollHeight + "px";
}

  fillPick(select, none_, items, chosen){
  select.textContent = "";
  const o = document.createElement("option");
  o.value = ""; o.textContent = none_;
  select.appendChild(o);
  items.forEach(v => {
    const e = document.createElement("option");
    e.value = v; e.textContent = v;
    select.appendChild(e);
  });
  // A saved value that is not on offer any more (a deleted sequence, a
  // robot that went away) stays VISIBLE as missing - silently resetting it
  // to none would quietly strip the answer's move on the next save.
  if (chosen && !items.includes(chosen)) {
    const m = document.createElement("option");
    m.value = chosen; m.textContent = "(missing) " + chosen;
    select.appendChild(m);
  }
  select.value = chosen || "";
}

  answerMoves(item){
  if (Array.isArray(item.moves) && item.moves.length) return item.moves;
  return (item.move || item.module) ? [{module: item.module || "", move: item.move || ""}] : [];
}

  markDirty(){
  const n = this.sheet.filter(r => r.dirty).length + (this.removedRows || 0);
  this.sheet.forEach(r => r.tr && r.tr.classList.toggle("dirty", r.dirty));
  const save = this.$("ansSave"), undo = this.$("ansUndo");
  save.disabled = undo.disabled = !n;
  save.textContent = n ? "Save answers (" + n + " changed)" : "Save answers";
  return n;
}

  findAnswers(){
  const want = (this.$("ansFind").value || "").trim().toLowerCase();
  this.sheet.forEach(row => {
    if (!row.tr) return;
    const text = [(row.item.questions || []).join(" ")]
      .concat(this.answerKeys().map(([, k]) => row.item[k] || "")).join(" ").toLowerCase();
    row.tr.hidden = !!want && !row.dirty && !text.includes(want);
  });
}

  // A new row goes on TOP, where it can be seen, with its first box ready.
  addAnswerRow(questions){
  this.$("ansFind").value = "";
  this.sheet.unshift({item: {questions: Array.isArray(questions) ? questions : [], answer: ""}, dirty: true, fresh: true});
  this.drawSheet();
  const first = this.firstAsk(this.sheet[0]);
  if (first) { first.focus(); if (first.scrollIntoView) first.scrollIntoView({block: "center"}); }
}

  deleteRow(row){
  this.sheet = this.sheet.filter(r => r !== row);
  if (!row.fresh) this.removedRows = (this.removedRows || 0) + 1;
  this.drawSheet();
  this.$("ansStat").textContent = "Deleted — press Save answers to keep it that way, or Undo changes.";
}

  undoAnswers(){
  this.fillAnswers();
  this.$("ansStat").textContent = "Back to what is saved.";
}

  // Fills a row's empty languages from the first one written. With `questions`
  // (the row's 🌐 button) the ways of asking gain each language too.
  async translateRow(row, questions){
  const stat = this.$("ansStat");
  const aKeys = this.answerKeys();
  const src = aKeys.map(([, k]) => (row.item[k] || "").trim()).find(Boolean);
  const qs = row.item.questions || [];
  if (!src && !qs.length) { stat.textContent = "Type a way of asking or a reply first."; return false; }
  if (questions) stat.textContent = "translating…";
  const post = body => fetch("/api/voice/translate", {method: "POST",
    headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)})
    .then(r => r.json()).catch(() => null);
  let ok = false;
  if (src) {
    const res = await post({text: src, all: true});
    if (res && res.ok && res.translations) {
      ok = true;
      aKeys.forEach(([lang, key]) => {
        const t = (res.translations[lang] || "").trim();
        if (t && !(row.item[key] || "").trim()) {
          row.item[key] = t;
          if (row.says && row.says[lang]) { row.says[lang].value = t; this.grow(row.says[lang]); }
        }
      });
    }
  }
  if (questions && qs.length) {
    const res = await post({texts: qs, all: true});
    if (res && res.ok && Array.isArray(res.results)) {
      ok = true;
      const all = new Set(qs);
      res.results.forEach(t => t && Object.values(t).forEach(q => { if (q && String(q).trim()) all.add(String(q).trim()); }));
      row.item.questions = [...all];
      if (row.asks) aKeys.forEach(([l]) => {
        row.asks[l].value = this.asksIn(row.item.questions, l).join("\n");
        this.grow(row.asks[l]);
      });
    }
  }
  row.dirty = true;
  this.markDirty();
  if (questions) stat.textContent = ok ? "Translated — check it, then Save answers."
                                       : "Translation did not answer (this PC may be offline). Type them in, or save as is.";
  return ok;
}

  // What is saved: the moves as a list, and the first one also in the old
  // single move/module fields that older readers still use.
  cleanItem(item){
  const out = Object.assign({}, item);
  out.questions = (item.questions || []).map(s => String(s).trim()).filter(Boolean);
  this.answerKeys().forEach(([, k]) => {
    const v = String(item[k] || "").trim();
    if (v) out[k] = v; else delete out[k];
  });
  const moves = this.answerMoves(item).filter(m => m.module || m.move);
  delete out.moves; delete out.move; delete out.module;
  if (moves.length) {
    out.moves = moves;
    if (moves[0].move) out.move = moves[0].move;
    if (moves[0].module) out.module = moves[0].module;
  }
  return out;
}

  async saveAnswers(){
  const stat = this.$("ansStat");
  const aKeys = this.answerKeys();
  const blank = it => !(it.questions || []).length
                      && !aKeys.some(([, k]) => (it[k] || "").trim());
  const before = this.sheet.length;
  this.sheet = this.sheet.filter(r => !blank(r.item));   // an untouched new row is no answer
  if (this.sheet.length !== before) this.drawSheet();
  const bad = this.sheet.filter(r => !(r.item.questions || []).length
                                     || !aKeys.some(([, k]) => (r.item[k] || "").trim()));
  if (bad.length) {
    bad.forEach(r => { r.tr.classList.add("bad"); r.tr.hidden = false; });
    stat.textContent = "Row " + (this.sheet.indexOf(bad[0]) + 1)
                     + " needs a way of asking and a reply. Nothing was saved yet.";
    const ask = this.firstAsk(bad[0]);
    if (ask) ask.focus();
    return false;
  }
  const btn = this.$("ansSave");
  btn.disabled = true;
  // An empty language is translated before saving, so the rig has it ready
  // (the helper would translate it at the first question, and make someone wait).
  const todo = this.sheet.filter(r => r.dirty && aKeys.some(([, k]) => !(r.item[k] || "").trim()));
  for (let i = 0; i < todo.length; i++) {
    stat.textContent = "translating " + (i + 1) + " of " + todo.length + "…";
    await this.translateRow(todo[i], false);
  }
  stat.textContent = "saving…";
  const faqs = this.sheet.map(r => this.cleanItem(r.item));
  if (!(await this.postFaqs(faqs))) { this.markDirty(); return false; }
  this.faqs = faqs;
  this.fillAnswers();
  stat.textContent = "Saved — " + faqs.length + " answers.";
  return true;
}

  async hear(text, lang = ""){
  if (text) await this.speak(text, lang);
}

  // The Language box above the question: any, or one every question is held to.
  fillAskLangs(){
  const sel = this.$("askLang");
  if (!sel || !this.cfg) return;
  sel.textContent = "";
  // several parts = several text nodes, so each is translated by itself
  const add = (v, ...parts) => {
    const o = document.createElement("option");
    o.value = v; addText(o, ...parts);
    sel.appendChild(o);
  };
  add("", "any (it can tell)");
  const langs = this.langs();
  langs.forEach(l => add(l, "only ", VoiceApp.langName(l)));
  if (this.askLang && !langs.includes(this.askLang)) add(this.askLang, this.askLang);
  sel.value = this.askLang;
}

  pickAskLang(){
  this.askLang = this.$("askLang").value || "";
  try { localStorage.setItem("voice_ask_lang", this.askLang); } catch(e) {}
}

// ---- Voice: how it sounds -------------------------------------------
static SAMPLES = {
  th: "สวัสดีครับ ผมชื่อน้อง MICE ครับ ยินดีที่ได้เจอนะครับ",
  en: "Hello, I am the MICE robot",
  ja: "こんにちは、MICE ロボットです",
  zh: "你好，我是 MICE 机器人"
};

  fillVoice(){
  const t = this.cfg.tts || {}, s = this.cfg.stt || {};
  this.$("speakOn").checked = t.enabled !== false;
  this.$("fastDeviceVoice").checked = t.fastDeviceVoice !== false;
  this.loadStyles();
  this.$("listenOn").checked = s.enabled !== false;
  const ml = this.$("mainLang");
  ml.textContent = "";
  const langs = this.langs();
  langs.forEach(l => {
    const o = document.createElement("option");
    o.value = l; o.textContent = VoiceApp.langName(l);
    ml.appendChild(o);
  });
  ml.value = t.language || langs[0] || "";
  this.fillSteps(this.$("ttsRate"), "rate", t.rate);
  this.fillSteps(this.$("ttsPitch"), "pitch", t.pitch);
  this.fillOneVoice();
  const row = this.$("modelRow");
  row.textContent = "";
  let known = false;
  const radio = (id, word) => {
    const l = document.createElement("label");
    l.className = "mini pick";
    const r = document.createElement("input");
    r.type = "radio"; r.name = "sttModel"; r.value = id;
    r.checked = s.model === id;
    if (r.checked) known = true;
    l.appendChild(r);
    l.appendChild(document.createTextNode(word));
    row.appendChild(l);
  };
  VoiceApp.MODEL_WORDS.forEach(([id, word]) => radio(id, word));
  if (!known && s.model) radio(s.model, s.model);   // a model the words do not cover: say so
}

  // Speed and pitch as words with the step beside them, in the speech
  // service's own shapes ("+10%", "-5Hz"). A saved value off the list stays
  // visible rather than being quietly reset. `first` is the "same as" choice.
  fillSteps(sel, kind, chosen, first){
  if (!sel) return;
  sel.textContent = "";
  const add = (v, txt) => {
    const o = document.createElement("option");
    o.value = v; o.textContent = txt;
    sel.appendChild(o);
    return o;
  };
  if (first) add("", first);
  const rate = kind === "rate";
  const unit = rate ? "%" : "Hz", step = rate ? 10 : 5, far = rate ? 40 : 20;
  const words = rate ? ["slower", "faster"] : ["lower", "higher"];
  const have = [];
  for (let v = -far; v <= far; v += step) {
    const val = (v < 0 ? "" : "+") + v + unit;
    have.push(val);
    add(val, v === 0 ? "normal" : (Math.abs(v) > far / 2 ? "much " : "a bit ")
             + words[v < 0 ? 0 : 1] + " (" + val + ")");
  }
  const want = String(chosen || "").trim();
  if (want && !have.includes(want)) add(want, want);
  sel.value = want || (first ? "" : "+0" + unit);
}

  // "th-TH-PremwadeeNeural" -> "Premwadee", for a voice the list does not hold.
  voiceShort(name){
  return String(name).replace(/^[a-z]{2,3}-[A-Z]{2,4}-/, "").replace(/Neural$/, "") || name;
}

  voiceWords(v){
  const g = {Female: "woman", Male: "man"}[v.gender] || v.gender || "";
  return g ? [v.says || v.name, " · ", g] : [v.says || v.name];
}

  // The voices come from the helper, which asks the speech service itself -
  // no list of names lives in this page.
  async fillOneVoice(){
  const sel = this.$("oneVoice");
  if (!sel) return;
  const want = ((this.cfg.tts || {}).oneVoice || "");
  if (!this.voicesLoaded) {
    try {
      const r = await fetch("/api/voice/voices").then(res => res.json());
      if (r && r.ok) {
        this.allVoices = r.voices || [];
        this.voicesByLang = r.byLang || {};
        this.voicesLoaded = true;
      } else {
        this.allVoices = this.allVoices || [];
        this.voicesByLang = this.voicesByLang || {};
      }
    } catch(e) {
      this.allVoices = this.allVoices || [];
      this.voicesByLang = this.voicesByLang || {};
    }
  }
  sel.textContent = "";
  const add = (value, ...parts) => {
    const o = document.createElement("option");
    o.value = value; addText(o, ...parts);
    sel.appendChild(o);
    return o;
  };
  add("", "each language its own native voice (below) — recommended");
  this.allVoices.forEach(v => add(v.name, ...this.voiceWords(v), " · ", "one voice for every language (an accent in the others)"));
  if (want && !this.allVoices.some(v => v.name === want)) add(want, want);
  if (!this.allVoices.length) {
    // Offline, or the speech service refused: say so rather than showing
    // an empty box that looks broken.
    add("-", "(no voice list — this PC may be offline; the saved voices still speak)").disabled = true;
  }
  sel.value = want;
  this.fillLangVoices();
  this.voicesReady = true;                  // collectVoice may read the boxes now
  this.pickOneVoice();
  this.fillScenarioVoices();
  this.fillQuick();
}

// ---- Quick choices on the Voice tab (A45-29) ----------------------------
// User 2026-10-22: *โทนแบบเลือกได้ คลิกเป็น default ได้ซัก 3 โทน ... ขอมีแบบเร็ว
// ... เลือกเสียงได้ทั้งชายและหญิง*. One click = chosen AND saved. The tones and
// speeds are config/voice_styles.json (`featured`, `speeds`); the voices are
// the helper's list, this PC's saved voices first. Nothing listed here.
  quickTile(box, o){
  const t = document.createElement("div");
  t.className = "tile" + (o.on ? " on" : "");
  const b = document.createElement("button");
  b.type = "button"; b.className = "pick-it";
  b.setAttribute("role", "radio"); b.setAttribute("aria-checked", o.on ? "true" : "false");
  const name = document.createElement("span");
  name.textContent = o.label;
  b.appendChild(name);
  if (o.small) { const s = document.createElement("small"); s.textContent = o.small; b.appendChild(s); }
  if (o.on) { const n = document.createElement("span"); n.className = "now"; n.textContent = "✓ in use"; b.appendChild(n); }
  b.onclick = () => { t.classList.add("busy"); o.pick(); };
  t.appendChild(b);
  if (o.tryIt) {
    const p = document.createElement("button");
    p.type = "button"; p.className = "try-it"; p.textContent = "▶";
    p.title = "Play " + o.label;
    p.setAttribute("aria-label", "Play " + o.label);
    // Pressed at once: a first-time sound takes seconds to make, and a button
    // that shows nothing gets clicked again (user 2026-12-25).
    p.onclick = () => {
      // a second click would end the first and show ▶ while still making
      if (p.classList.contains("busy")) return;
      p.classList.add("busy"); p.textContent = "…"; p.setAttribute("aria-busy", "true");
      const done = () => { p.classList.remove("busy"); p.textContent = "▶"; p.setAttribute("aria-busy", "false"); };
      Promise.resolve(o.tryIt()).then(done, done);
    };
    t.appendChild(p);
  }
  box.appendChild(t);
}

  quickNote(box, text){
  box.textContent = "";
  const p = document.createElement("p");
  p.className = "mini"; p.textContent = text;
  box.appendChild(p);
}

  // Plays the Thai sample as a quick choice would sound, before it is saved.
  quickTry(over){
  const q = this.quickBody(over);
  return this.speak(q.text, q.lang, q.t);
}

  quickBody(over){
  const lang = over.lang || "th";
  const own = ((this.langVoice || {})[lang] || {}).sel;
  // agree: the helper says the sample with THAT voice's ending (ครับ / ค่ะ).
  const t = {speed: over.rate || (this.$("ttsRate") || {}).value || "+0%",
             pitch: (this.$("ttsPitch") || {}).value || "+0Hz", agree: true};
  const voice = over.voice || (own ? own.value : "");
  if (voice && voice !== "-") t.voice = voice;
  const style = over.style != null ? over.style : ((this.$("ttsStyle") || {}).value || "");
  if (style || this.styleNow) t.style = style;
  return {text: VoiceApp.SAMPLES[lang] || VoiceApp.SAMPLES.en, lang, t};
}

  // Makes the samples before anybody presses ▶, one at a time and silently: the
  // helper keeps each sound, so the press then plays at once.
  warmQuick(overs){
  this.warmed = this.warmed || {};
  // Only once the tiles are really on screen: a page opened to talk must not
  // make samples (and start the feeling voice on the GPU) nobody will press.
  const box = this.$("toneTiles");
  if (box && window.IntersectionObserver && !this.seenTiles) {
    (this.warmPending = this.warmPending || []).push(...overs);
    if (!this.warmWatch) {
      this.warmWatch = new IntersectionObserver(seen => {
        if (!seen.some(e => e.isIntersecting)) return;
        this.seenTiles = true;
        this.warmWatch.disconnect();
        this.warmQuick(this.warmPending.splice(0));
      });
      this.warmWatch.observe(box);
    }
    return;
  }
  overs.forEach(over => {
    // this PC's own voices are warmed only while their program is running:
    // making a sample must not start it on the GPU
    if (over.voice && !Object.values(this.styleUp || {}).some(Boolean)) return;
    const q = this.quickBody(over);
    // prebuild: a sample made ahead never spends a small daily allowance
    const body = JSON.stringify(Object.assign({text: q.text, lang: q.lang, prebuild: true}, q.t));
    if (this.warmed[body]) return;
    this.warmed[body] = true;
    this.warming = (this.warming || Promise.resolve()).then(() => !this.warmOff && fetch("/api/voice/say", {
      method: "POST", headers: {"Content-Type": "application/json"}, body,
    }).then(r => { if (r.status === 401) this.warmOff = true;   // not logged in: ask no more
                  if (!r.ok) delete this.warmed[body]; return r.blob(); })
      .catch(() => { delete this.warmed[body]; }));
  });
}

  async quickSave(said){
  const ok = await this.postConfig("quickStat");
  if (ok) this.$("quickStat").textContent = said + " - saved.";
  this.fillQuick();
}

  // Puts a value into a select, adding it when the list does not have it.
  quickSet(sel, value){
  if (!sel) return;
  if (![...sel.options].some(o => o.value === value)) {
    const o = document.createElement("option");
    o.value = o.textContent = value;
    sel.appendChild(o);
  }
  sel.value = value;
}

  // ---- a voice added from a file (voice_import.py) ----
  resetImport(){
    this.voicesLoaded = false;
    this.importId = null;
    if (!this.$("addVoice")) return;
    this.$("importReview").hidden = true;
    this.$("importStat").textContent = "";
    this.listImports();
  }

  importWhy(code, said){
    return ({
      login: "Sign in first.", unreadable: "This file could not be read as sound.",
      too_big: "Choose a file smaller than 64 MB.", too_short: "There is not enough clear speech. Use at least 10 seconds.",
      no_speech: "No clear voice was found in this file.", no_ffmpeg: "This PC needs ffmpeg to read sound files.",
      no_character: "Choose a character first.", not_installed: "The voice made on this PC is not installed here.",
      make_failed: "The voice could not be made. The file is still here; try Save again.",
      no_consent: "Tick the box first.", need_names: "Write a name for the voice and whose voice it is.",
      need_gender: "Choose how its words end.", not_found: "That file is gone. Check it again.",
      this_pc_only: "This works only through the hub on this PC.",
      default_character: "Default is kept safe. Choose another character first.",
    })[code] || said || "That did not work.";
  }

  async importCall(url, options){
    try {
      const res = await fetch(url, options);
      const data = await res.json();
      if (!data.ok && (res.status === 401 || res.status === 403) && !data.code) data.code = "login";
      return data;
    } catch(e) {
      return {ok: false};
    }
  }

  async checkImport(){
    const file = this.$("voiceFile").files[0], stat = this.$("importStat");
    this.$("importReview").hidden = true;
    if (!file) { stat.textContent = "Choose a sound file first."; return; }
    if (file.size > 64 * 1048576) { stat.textContent = this.importWhy("too_big"); return; }
    stat.textContent = "Listening to the file…";
    const r = await this.importCall("/api/voice/import?step=check", {method: "POST", body: file,
                                    headers: {"Content-Type": "application/octet-stream"}});
    if (!r.ok) { stat.textContent = this.importWhy(r.code, r.error); return; }
    this.importId = r.id;
    stat.textContent = "";
    this.$("importPreview").src = "/api/voice/import/preview?id=" + encodeURIComponent(r.id);
    const list = this.$("importWarn");
    list.textContent = "";
    const notes = {two_voices: "There may be more than one person. Only the voice heard most was kept.",
                   noisy: "There may be music or noise behind the voice."};
    (r.warnings || []).forEach(w => {
      const li = document.createElement("li");
      li.textContent = notes[w] || w;
      list.appendChild(li);
    });
    this.$("importConsent").checked = false;      // never ticked for anyone
    this.$("importName").value = this.$("importOwner").value = this.$("importGender").value = "";
    this.$("importReview").hidden = false;
    this.importReady();
  }

  importReady(){ this.$("importSave").disabled = !this.$("importConsent").checked; }

  async saveImport(){
    const stat = this.$("importStat"), button = this.$("importSave");
    button.disabled = true;
    stat.textContent = "Making the voice. This can take a minute…";
    const r = await this.importCall("/api/voice/import?step=save", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({id: this.importId, name: this.$("importName").value,
                            owner: this.$("importOwner").value, gender: this.$("importGender").value,
                            consent: this.$("importConsent").checked})});
    this.importReady();
    if (!r.ok) { stat.textContent = this.importWhy(r.code, r.error); return; }
    stat.textContent = "Saved. The new voice is in the list above.";
    this.$("importReview").hidden = true;
    this.$("voiceFile").value = "";
    this.voicesChanged();
  }

  async listImports(){
    const list = this.$("importList");
    if (!this.$("addVoice").open) return;
    const r = await this.importCall("/api/voice/import");
    list.textContent = "";
    const line = text => {
      const li = document.createElement("li");
      li.className = "mini";
      li.textContent = text;
      list.appendChild(li);
      return li;
    };
    if (!r.ok) { line(this.importWhy(r.code, r.error)); return; }
    if (!r.voices.length) line("No voice has been added yet.");
    r.voices.forEach(v => {
      const li = line("");
      const name = document.createElement("span");
      name.textContent = v.says + " · " + v.owner + " · " + v.date;
      const del = document.createElement("button");
      del.textContent = "Delete";
      del.onclick = () => this.deleteImport(v);
      li.append(name, del);
    });
  }

  async deleteImport(voice){
    if (!confirm("Delete this voice and its sound from this PC?")) return;
    const r = await this.importCall("/api/voice/import?step=delete", {method: "POST",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify({id: voice.id})});
    if (!r.ok) this.$("importStat").textContent = this.importWhy(r.code, r.error);
    this.voicesChanged();
  }

  voicesChanged(){
    this.voicesLoaded = false;
    this.listImports();
    this.fillOneVoice().then(() => this.fillQuick());
  }

  fillQuick(){
  const tones = this.$("toneTiles"), speeds = this.$("speedTiles"), voices = this.$("voiceTiles");
  if (!tones) return;
  const q = this.styleQuick || null;
  const warm = [];
  if (!q) {
    this.quickNote(tones, "The tones could not be read - the voice helper may be off.");
    this.quickNote(speeds, "");
  } else {
    tones.textContent = "";
    const now = (this.$("ttsStyle") || {}).value || "";
    (q.featured || []).forEach(key => {
      const s = (this.styleInfo || {})[key] || {};
      this.quickTile(tones, {label: s.says || key, on: now === key,
        small: key === q.recommended ? "recommended" : "",
        pick: () => { this.$("ttsStyle").value = key; this.showStyleNote(); this.quickSave("Tone: " + (s.says || key)); },
        tryIt: () => this.quickTry({style: key})});
      warm.push({style: key});
    });
    if (!tones.children.length) this.quickNote(tones, "No tones are picked for here yet (featured in voice_styles.json).");
    speeds.textContent = "";
    const rate = (this.$("ttsRate") || {}).value || "+0%";
    Object.entries(q.speeds || {}).forEach(([key, sp]) => {
      this.quickTile(speeds, {label: sp.says || key, on: rate === sp.rate,
        pick: () => { this.quickSet(this.$("ttsRate"), sp.rate); this.quickSave("Speed: " + (sp.says || key)); },
        tryIt: () => this.quickTry({rate: sp.rate})});
      warm.push({rate: sp.rate});
    });
    const sc = this.scenarioNow && this.scenarioNow();
    if (sc && sc.style) this.$("quickStat").textContent = "The event “" + sc.name
      + "” has a tone of its own, so that one is used there. Change it on Personality.";
  }
  this.fillQuality();
  this.fillSayWords();
  if (this.voicesReady) this.warmQuick(warm);
  if (!voices) return;
  if (!this.voicesReady) return;                 // still reading: keep "Reading the voices…"
  // Every language the store speaks (user 2026-10-22: *เอาภาษาอื่นด้วย*).
  const langSel = this.$("quickLang");
  const langs = this.langs();
  if (langSel && !(langSel.options && langSel.options.length)) {
    langs.forEach(l => { const o = document.createElement("option"); o.value = l; o.textContent = VoiceApp.langName(l); langSel.appendChild(o); });
    langSel.onchange = () => this.fillQuick();
  }
  const lang = (langSel && langSel.value) || langs[0] || "th";
  const list = (this.voicesByLang || {})[lang];
  if (!list || !list.length) { this.quickNote(voices, "No voice list - this PC may be offline; the saved voice still speaks."); return; }
  voices.textContent = "";
  const sel = ((this.langVoice || {})[lang] || {}).sel;
  const one = (this.$("oneVoice") || {}).value || "";
  // English alone has dozens of voices: show the chosen voice's country
  // (en-US, en-GB...) - the full list stays in the box below.
  const cur = list.find(v => sel && v.name === sel.value);
  // A voice of this PC carries only "th": it names no country, so it hides none.
  const near = v => v.own || !cur || !/-/.test(cur.locale || "") || v.locale === cur.locale;
  [["Female", "Women"], ["Male", "Men"]].forEach(([g, head]) => {
    const mine = list.filter(v => v.gender === g && near(v)).sort((a, b) => (b.own ? 1 : 0) - (a.own ? 1 : 0));
    if (!mine.length) return;
    const h = document.createElement("p");
    h.className = "voice-group"; h.textContent = head;
    voices.appendChild(h);
    const box = document.createElement("div");
    box.className = "tiles";
    box.setAttribute("role", "radiogroup"); box.setAttribute("aria-label", head + " voices");
    voices.appendChild(box);
    this.warmQuick(mine.filter(v => v.own).map(v => ({voice: v.name, lang})));
    mine.forEach(v => this.quickTile(box, {label: v.says || v.name,
      small: v.own ? "This PC" + (v.note ? " · " + v.note : "") : "Microsoft online · " + (v.locale || ""),
      on: !one && sel && sel.value === v.name,
      pick: () => {
        if (this.$("oneVoice")) { this.$("oneVoice").value = ""; this.pickOneVoice(); }
        this.quickSet(sel, v.name);
        this.quickSave(VoiceApp.langName(lang) + " voice: " + (v.says || v.name));
      },
      tryIt: () => this.quickTry({voice: v.name, lang})}));
  });
}


  // OmniVoice only: how many passes make one sentence (tts.omniSteps).
  fillQuality(){
  const box = this.$("omniQuality"), tiles = this.$("stepTiles");
  if (!box || !tiles) return;
  const one = (this.$("oneVoice") || {}).value || "";
  const mine = Object.values(this.voicesByLang || {}).flat();
  const chosen = one ? [one]
    : Object.values(this.langVoice || {}).map(v => v.sel && v.sel.value);
  box.hidden = !mine.some(v => v.engine === "omni" && chosen.includes(v.name));
  tiles.textContent = "";
  if (box.hidden) return;
  const now = Number((this.cfg.tts || {}).omniSteps) || 12;
  [[12, "Quick"], [20, "More care"]].forEach(([steps, label]) => this.quickTile(tiles, {
    label, on: now === steps,
    pick: () => { this.cfg.tts = Object.assign(this.cfg.tts || {}, {omniSteps: steps}); this.quickSave("Sound quality saved"); }}));
}

  // The character's own "say it like this" pairs (voice.json say.<language>),
  // used before the shipped list in config/voice_say.json.
  sayLang(){ return (this.$("quickLang") || {}).value || "th"; }

  fillSayWords(){
  const rows = this.$("sayRows");
  if (!rows) return;
  const lang = this.sayLang();
  // A redraw of the tiles must not throw away words still being typed.
  if (rows.dataset.lang === lang && this.sayTyped) return;
  // Words typed but not saved wait here while another language is shown.
  this.sayDrafts = this.sayDrafts || {};
  if (this.sayTyped) this.sayDrafts[rows.dataset.lang] = this.sayRowPairs();
  const draft = this.sayDrafts[lang];
  rows.dataset.lang = lang;
  this.sayTyped = !!draft;
  rows.textContent = "";
  (draft || ((this.cfg.say || {})[lang]) || []).forEach(pair => this.addSayWord(pair));
}

  unsavedSay(){ return this.sayTyped || Object.keys(this.sayDrafts || {}).length > 0; }

  sayRowPairs(){
  return [...this.$("sayRows").children].map(row =>
    [...row.querySelectorAll("input")].map(i => i.value.trim()));
}

  addSayWord(pair){
  const rows = this.$("sayRows");
  const row = document.createElement("div");
  row.className = "say-row";
  const inputs = ["Written", "Said as"].map((label, i) => {
    const input = document.createElement("input");
    input.type = "text"; input.maxLength = 80;
    input.placeholder = label; input.setAttribute("aria-label", label);
    input.value = pair ? pair[i] : "";
    input.oninput = () => { this.sayTyped = true; };
    const field = document.createElement("label");
    const name = document.createElement("span");
    name.className = "mini"; name.textContent = label;
    field.append(name, input);
    row.appendChild(field);
    return input;
  });
  const button = (text, label, run) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = text; b.title = label;
    b.setAttribute("aria-label", label);
    b.onclick = run;
    row.appendChild(b);
  };
  button("▶", "Play it", () => {
    const said = inputs[1].value.trim() || inputs[0].value.trim();
    if (!said) return;
    const q = this.quickBody({lang: this.sayLang()});
    this.speak(said, q.lang, Object.assign(q.t, {agree: false}));
  });
  button("×", "Remove this word", () => { this.sayTyped = true; row.remove(); });
  rows.appendChild(row);
  if (!pair){ this.sayTyped = true; inputs[0].focus(); }
}

  async saveSayWords(){
  // Words typed for another language are saved too.
  const typed = Object.assign({}, this.sayDrafts, {[this.sayLang()]: this.sayRowPairs()});
  const say = Object.assign({}, this.cfg.say);
  Object.keys(typed).forEach(lang => { say[lang] = typed[lang].filter(p => p[0] && p[1]); });
  this.cfg.say = say;
  if (await this.postConfig("sayStat")) {
    this.sayTyped = false;
    this.sayDrafts = {};
    this.$("sayStat").textContent = "Saved.";
  }
}

  // One row per language: its own voice, used when no one voice is chosen.
  fillLangVoices(){
  const box = this.$("langVoices");
  if (!box) return;
  box.textContent = "";
  const V = (this.cfg.tts && this.cfg.tts.voices) || {};
  this.langVoice = {};
  this.langs().forEach(lang => {
    const f = document.createElement("div");
    f.className = "field";
    const lab = document.createElement("span");
    lab.textContent = VoiceApp.langName(lang);
    const sel = document.createElement("select");
    const list = this.voicesByLang[lang] || [];
    this.fillPick(sel, "(this PC's own voice)", list.map(v => v.name), V[lang] || "");
    [...(sel.options || [])].forEach(o => {
      const v = list.find(x => x.name === o.value);
      // No list (offline): the saved voice is not "missing", just unlisted.
      if (v || (!list.length && o.value)) { o.textContent = ""; addText(o, ...(v ? this.voiceWords(v) : [this.voiceShort(o.value)])); }
    });
    const b = document.createElement("button");
    b.type = "button"; b.textContent = "▶ Try";
    b.onclick = () => this.tryVoice(lang, sel.value || "");
    sel.onchange = () => this.fillQuality();
    f.appendChild(lab); f.appendChild(sel); f.appendChild(b);
    box.appendChild(f);
    this.langVoice[lang] = {sel, f, b};
  });
}

  pickOneVoice(){
  const sel = this.$("oneVoice");
  const on = !!(sel && sel.value);
  Object.values(this.langVoice || {}).forEach(({sel: s, f, b}) => {
    s.disabled = b.disabled = on;
    f.classList.toggle("off", on);
  });
  this.fillQuality();
  // A scenario with a voice of its own wins over this tab: say so here, or
  // a change on this tab seems to do nothing.
  const note = this.$("voiceNote");
  const sc = this.scenarioList().find(x => (x.name || "") === (this.cfg.scenario || ""));
  if (note) {
    note.hidden = !(sc && sc.voice);
    note.textContent = sc && sc.voice
      ? "The scenario “" + sc.name + "” has a voice of its own, so that one speaks. Change it on Personality." : "";
  }
}

  // Try plays the voice AS CHOSEN on screen, before anything is saved: its
  // language's sample at this tab's speed and pitch.
  tryVoice(lang = "", voice = ""){
  lang = lang || (this.$("mainLang") && this.$("mainLang").value) || "th";
  const one = this.$("oneVoice") ? this.$("oneVoice").value : "";
  const own = ((this.langVoice || {})[lang] || {}).sel;
  voice = voice || one || (own ? own.value : "");
  const t = {speed: this.$("ttsRate").value || "+0%", pitch: this.$("ttsPitch").value || "+0Hz"};
  if (voice && voice !== "-") t.voice = voice;
  // The picked manner; "" is sent only to Try "as now" over a SAVED manner.
  const style = (this.$("ttsStyle") && this.styleInfo) ? this.$("ttsStyle").value : "";
  if (style || (this.cfg.tts || {}).style) t.style = style;
  this.speak(VoiceApp.SAMPLES[lang] || VoiceApp.SAMPLES.en, lang, t);
}

// Speaking manner (A45-25): the list and what each speaking service can
// really do come from the helper (config/voice_styles.json + the registry).
  async loadStyles(){
  const sel = this.$("ttsStyle"), note = this.$("styleNote");
  if (!sel) return;
  const keep = (this.cfg.tts || {}).style || "";
  let got = null;
  try { got = await fetch("/api/voice/styles").then(r => r.json()); } catch(e) { got = null; }
  if (!got || !got.ok) {
    note.textContent = "The list of manners could not be read - the voice helper may be off.";
    return;
  }
  this.styleInfo = got.styles || {};
  this.styleUp = got.up || {};
  this.styleNow = got.chosen || "";
  sel.textContent = "";
  const none = document.createElement("option");
  none.value = ""; none.textContent = "As now (no manner)";
  sel.appendChild(none);
  Object.entries(this.styleInfo).forEach(([key, s]) => {
    const o = document.createElement("option");
    o.value = key; addText(o, s.says || key); if (key === got.recommended) addText(o, " ", "- recommended");
    sel.appendChild(o);
  });
  const now = got.chosen != null ? got.chosen : keep;    // the helper's answer: it knows the default
  sel.value = this.styleInfo[now] ? now : "";
  this.showStyleNote();
  this.fillScenarioStyle();
  this.styleQuick = got;
  this.fillQuick();
}
  showStyleNote(){
  const sel = this.$("ttsStyle"), note = this.$("styleNote");
  if (!sel || !note) return;
  const s = (this.styleInfo || {})[sel.value];
  if (!s) { note.textContent = "Speaks the way it does now."; return; }
  const svc = (this.svc && this.svc.providers) || {};
  const up = this.styleUp || {};
  // The first service that can really do it: a feeling voice only counts when it is running.
  const first = Object.entries(s.by || {}).find(([pid, how]) => how !== "emotion" || up[pid]);
  const name = first ? ((svc[first[0]] || {}).says || first[0]) : "";
  const how = first ? first[1] : "none";
  const asleep = Object.entries(s.by || {}).some(([pid, h]) => h === "emotion" && !up[pid]);
  note.textContent = how === "emotion"
    ? name + " says this with a real feeling (" + s.emotion + ")" + (s.emotionNote ? ": " + s.emotionNote : "") + "."
    : (asleep ? "The Thai voice with feeling is not running yet, so for now: " : "") + (how === "instruct"
    ? name + " is told this manner in words, so the voice itself changes."
    : how === "prosody"
      ? (window.MICELang ? MICELang.say : t => t)(name + " can change only speed and pitch for this, not real feeling")
        + (s.prosodyNote ? " (" + s.prosodyNote + ")" : "") + ". "
        + (window.MICELang ? MICELang.say : t => t)("A service that takes a manner in words does more.")
      : "The chosen voice cannot speak in a manner; it speaks as now.");
}

  collectVoice(){
  const t = this.cfg.tts = this.cfg.tts || {};
  t.enabled = this.$("speakOn").checked;
  t.fastDeviceVoice = this.$("fastDeviceVoice").checked;
  if (this.$("ttsStyle") && this.styleInfo) t.style = this.$("ttsStyle").value;
  const ml = this.$("mainLang").value;
  if (ml) t.language = ml;
  // The main language is also what the listener falls back to when it
  // cannot tell what was said (user 2026-10-19: Thai first, changeable).
  const fb = ((this.cfg.stt || {}).fallback);
  if (ml && fb) fb.language = ml;
  t.rate = this.$("ttsRate").value || "+0%";
  t.pitch = this.$("ttsPitch").value || "+0Hz";
  // Only once the voice boxes are drawn: an empty box read before the list
  // arrived would wipe the saved voices.
  if (this.voicesReady) {
    t.voices = t.voices || {};
    Object.entries(this.langVoice || {}).forEach(([l, {sel}]) => { t.voices[l] = sel.value; });
    // Empty means the per-language voices. Anything else speaks everything.
    t.oneVoice = this.$("oneVoice").value === "-" ? "" : this.$("oneVoice").value;
  }
  this.cfg.stt = this.cfg.stt || {};
  this.cfg.stt.enabled = this.$("listenOn").checked;
  const pick = document.querySelector('input[name="sttModel"]:checked');
  if (pick) this.cfg.stt.model = pick.value;
}

// ---- Words it gets wrong ---------------------------------------------
  fillWords(){
  const box = this.$("biasRows");
  box.textContent = "";
  this.biasInputs = {};
  if (!this.cfg.stt) this.cfg.stt = {};
  if (!this.cfg.stt.languages) this.cfg.stt.languages = {};
  const langs = this.langs();
  Object.keys(this.cfg.stt.languages).forEach(l => { if (!langs.includes(l)) langs.push(l); });
  langs.forEach(lang => {
    if (!this.cfg.stt.languages[lang]) this.cfg.stt.languages[lang] = {bias: ""};
    const wrap = document.createElement("div");
    wrap.className = "field";
    const name = document.createElement("span");
    name.textContent = VoiceApp.langName(lang);
    const chips = document.createElement("div");
    chips.className = "row";
    const draw = () => {
      chips.textContent = "";
      const words = (this.cfg.stt.languages[lang].bias || "").split(/\s+/).filter(Boolean);
      if (!words.length) {
        const m = document.createElement("span");
        m.className = "mini";
        m.textContent = "none yet";
        chips.appendChild(m);
      }
      words.forEach(w => {
        const c = document.createElement("button");
        c.type = "button";
        c.className = "mini";
        c.title = "Take this word off";
        c.textContent = w + " ✕";
        c.onclick = () => {
          this.cfg.stt.languages[lang].bias = (this.cfg.stt.languages[lang].bias || "")
            .split(/\s+/).filter(x => x && x !== w).join(" ");
          draw();
        };
        chips.appendChild(c);
      });
    };
    draw();
    const input = document.createElement("input");
    this.biasInputs[lang] = input;
    input.placeholder = "add a word";
    const add = document.createElement("button");
    add.type = "button";
    add.textContent = "Add";
    add.onclick = () => {
      const w = String(input.value || "").trim();
      if (!w) return;
      const have = (this.cfg.stt.languages[lang].bias || "").split(/\s+/).filter(Boolean);
      w.split(/\s+/).forEach(part => { if (part && !have.includes(part)) have.push(part); });
      this.cfg.stt.languages[lang].bias = have.join(" ");
      input.value = "";
      draw();
    };
    input.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); add.click(); } });
    wrap.appendChild(name);
    wrap.appendChild(chips);
    wrap.appendChild(input);
    wrap.appendChild(add);
    box.appendChild(wrap);
  });
}

  // A word typed but not yet Added still counts when Save is pressed.
  collectWords(){
  if (!this.cfg.stt || !this.cfg.stt.languages || !this.biasInputs) return;
  let any = false;
  Object.keys(this.biasInputs).forEach(lang => {
    const val = String(this.biasInputs[lang].value || "").trim();
    if (!val) return;
    const have = (this.cfg.stt.languages[lang].bias || "").split(/\s+/).filter(Boolean);
    val.split(/\s+/).forEach(w => { if (w && !have.includes(w)) have.push(w); });
    this.cfg.stt.languages[lang].bias = have.join(" ");
    any = true;
  });
  if (any) this.fillWords();
}

// ---- Scenario ---------------------------------------------------------
// What the rig is being, and how it sounds while being it. A scenario is one
// entry in cfg.scenarios; cfg.scenario names the one in use. Plain text in
// cfg.scenario still works and is shown as "(just these words)", so a store
// written before scenarios existed opens unchanged.
  scenarioList(){
  return Array.isArray((this.cfg || {}).scenarios) ? this.cfg.scenarios : [];
}

  scenarioNow(){
  const want = (this.cfg.scenario || "").trim();
  return this.scenarioList().find(s => (s.name || "").trim() === want && want) || null;
}

  fillScenario(){
  const sel = this.$("scenPick");
  if (!sel) return;
  const named = this.scenarioNow();
  sel.textContent = "";
  const add = (v, txt) => {
    const o = document.createElement("option");
    o.value = v; o.textContent = txt;
    sel.appendChild(o);
  };
  add("", "(just these words)");
  this.scenarioList().forEach(s => add(s.name || "", s.name || "(no name)"));
  sel.value = named ? named.name : "";
  this.showScenario(named || {prompt: (this.cfg.scenario || "").trim()});
}

  showScenario(s){
  this.$("scenPrompt").value = s.prompt || "";
  const sl = this.$("scenLang");
  if (sl) {
    sl.textContent = "";
    [["", "same as the Voice tab"]].concat(this.langs().map(l => [l, VoiceApp.langName(l)]))
      .forEach(([v, txt]) => {
        const o = document.createElement("option");
        o.value = v; o.textContent = txt;
        sl.appendChild(o);
      });
    sl.value = s.language || "";
  }
  this.fillSteps(this.$("scenRate"), "rate", s.rate, "same as the Voice tab");
  this.fillSteps(this.$("scenPitch"), "pitch", s.pitch, "same as the Voice tab");
  this.scenVoiceWant = s.voice || "";
  this.fillScenarioVoices();
  this.scenStyleWant = s.style || "";
  this.fillScenarioStyle();
}

  // User 2026-10-22: *ตั้งได้ว่างานแต่ละงานจะเป็นโทนไหน* - each event (scenario)
  // picks its own manner; the list is config/voice_styles.json via the helper.
  fillScenarioStyle(){
  const sel = this.$("scenStyle");
  if (!sel) return;
  const want = this.scenStyleWant || "";
  sel.textContent = "";
  const add = (v, txt) => {
    const o = document.createElement("option");
    o.value = v; o.textContent = txt;
    sel.appendChild(o);
  };
  add("", "same as the Voice tab");
  Object.entries(this.styleInfo || {}).forEach(([key, s]) => add(key, s.says || key));
  if (want && !(this.styleInfo || {})[want]) add(want, want);   // kept, even if the list is not read yet
  sel.value = want;
}

  // Every voice offered, one voice for every language first; "same as the
  // Voice tab" keeps that tab's choice.
  fillScenarioVoices(){
  const vs = this.$("scenVoice");
  if (!vs) return;
  const want = this.scenVoiceWant || "";
  vs.textContent = "";
  const add = (v, ...parts) => {
    const o = document.createElement("option");
    o.value = v; addText(o, ...parts);
    vs.appendChild(o);
  };
  add("", "same as the Voice tab");
  const names = [];
  (this.allVoices || []).forEach(v => { names.push(v.name); add(v.name, ...this.voiceWords(v), " · ", "speaks every language"); });
  Object.entries(this.voicesByLang || {}).forEach(([l, list]) => list.forEach(v => {
    if (!names.includes(v.name)) { names.push(v.name); add(v.name, ...this.voiceWords(v)); }
  }));
  if (want && !names.includes(want)) add(want, want);
  vs.value = want;
}

  pickScenario(){
  const name = this.$("scenPick").value;
  const s = this.scenarioList().find(x => (x.name || "") === name);
  this.showScenario(s || {prompt: ""});
}

  addScenario(){
  const name = (prompt("Name this scenario") || "").trim();
  if (!name) return;
  this.cfg.scenarios = this.scenarioList();
  if (!this.cfg.scenarios.some(s => (s.name || "") === name))
    this.cfg.scenarios.push({name, prompt: this.$("scenPrompt").value.trim(),
                             voice: this.$("scenVoice").value,
                             rate: this.$("scenRate").value,
                             pitch: this.$("scenPitch").value,
                             style: (this.$("scenStyle") || {}).value || "",
                             language: (this.$("scenLang") || {}).value || ""});
  this.cfg.scenario = name;
  this.fillScenario();
  this.$("sStat").textContent = "Added — press Save personality to keep it.";
}

  // Plays the scenario as it would sound: its own voice, speed and pitch, or
  // the Voice tab's where it says "same".
  tryScenario(){
  const lang = (this.$("scenLang") && this.$("scenLang").value)
    || (this.$("mainLang") && this.$("mainLang").value) || "th";
  const own = ((this.langVoice || {})[lang] || {}).sel;
  const voice = this.$("scenVoice").value || this.$("oneVoice").value || (own ? own.value : "");
  const t = {speed: this.$("scenRate").value || this.$("ttsRate").value || "+0%",
             pitch: this.$("scenPitch").value || this.$("ttsPitch").value || "+0Hz"};
  if (voice && voice !== "-") t.voice = voice;
  const style = ((this.$("scenStyle") || {}).value) || ((this.$("ttsStyle") || {}).value) || "";
  if (style || this.styleNow) t.style = style;
  this.speak(VoiceApp.SAMPLES[lang] || VoiceApp.SAMPLES.en, lang, t);
}

  collectScenario(){
  const sel = this.$("scenPick");
  if (!sel) return;
  const name = sel.value;
  const body = {prompt: this.$("scenPrompt").value.trim(),
                voice: this.$("scenVoice").value,
                rate: this.$("scenRate").value,
                pitch: this.$("scenPitch").value,
                style: (this.$("scenStyle") || {}).value || "",
                language: (this.$("scenLang") || {}).value || ""};
  if (!name) {                                // no scenario: the words alone
    this.cfg.scenario = body.prompt;
    return;
  }
  this.cfg.scenarios = this.scenarioList();
  const at = this.cfg.scenarios.findIndex(s => (s.name || "") === name);
  if (at < 0) this.cfg.scenarios.push(Object.assign({name}, body));
  else this.cfg.scenarios[at] = Object.assign({}, this.cfg.scenarios[at], body);
  this.cfg.scenario = name;
  this.pickOneVoice();                        // the Voice tab's note follows
}

// ---- How it speaks Thai ------------------------------------------------
// A26-69, user 2026-09-18: the local model *mixes ครับ and ค่ะ, cuts replies
// off, and sometimes answers in the wrong language*. The particle, the Thai
// room and the apology were all inside the code; they are settings now, and
// the LIST of particles comes from the store, so the next one costs no code.
  fillThai(){
  const a = this.cfg.answer || {};
  // Both lists come from the STORE, so a third particle or another pronoun is
  // an entry in config/voice.json and no page code.
  const pick = (id, list, chosen) => {
    const sel = this.$(id);
    if (!sel) return;
    sel.textContent = "";
    (list || []).forEach(p => {
      const o = document.createElement("option");
      o.value = o.textContent = p;
      sel.appendChild(o);
    });
    sel.value = chosen || (list || [])[0] || "";
  };
  pick("ansParticle", a.politeParticles || ["ครับ", "ค่ะ"], a.politeParticle);
  pick("ansPronoun", a.politePronouns || ["ผม", "ฉัน"], a.politePronoun);
  const flat = (this.cfg.llm || {}).maxTokens || 32;
  this.$("ansThai").value = (a.maxTokensByLang || {}).th ?? flat;
  this.$("ansSorry").value = (a.cannotAnswer || {}).th || "";
}
  collectThai(){
  const a = this.cfg.answer = this.cfg.answer || {};
  const sel = this.$("ansParticle");
  if (sel && sel.value) a.politeParticle = sel.value;
  const who = this.$("ansPronoun");
  if (who && who.value) a.politePronoun = who.value;
  const v = parseInt(this.$("ansThai").value, 10);
  if (Number.isFinite(v) && v > 0) {
    a.maxTokensByLang = a.maxTokensByLang || {};
    a.maxTokensByLang.th = v;
  }
  const sorry = (this.$("ansSorry").value || "").trim();
  // An empty box keeps the sentence it had: a blank apology would leave the
  // rig silent at the one moment it has to say something.
  if (sorry) {
    a.cannotAnswer = a.cannotAnswer || {};
    a.cannotAnswer.th = sorry;
  }
}

// ---- Faces ------------------------------------------------------------
// How long a name stays after the person is gone, and how often the camera
// looks. Both were numbers in the code until the user asked for them:
// *make can setting by my self in setting to setting the time out time*.
  fillFaces(){
  const f = this.cfg.face || {};
  this.showFaces(f.on !== false);
  this.$("faceForget").value = f.rememberSeconds ?? 120;
  this.$("faceEvery").value = f.autoSeconds ?? 5;
}
  collectFaces(){
  const num = (id, fallback) => {
    const v = parseFloat(this.$(id).value);
    return Number.isFinite(v) ? v : fallback;
  };
  const f = this.cfg.face = this.cfg.face || {};
  f.on = this.facesOn();
  f.rememberSeconds = num("faceForget", f.rememberSeconds ?? 120);
  f.autoSeconds = num("faceEvery", f.autoSeconds ?? 5);
  this.camSeconds = f.autoSeconds;
}

// ---- Who does it (A45-1) ---------------------------------------------
// Each job (hearing, answering, speaking) picks a first choice and a backup
// from /api/voice/services, which names every service, what it can do and
// whether its key is saved - never the key itself.
  async loadServices(){
  const got = await fetch("/api/voice/services").then(x => x.json()).catch(() => null);
  if (!got || !got.ok) return;
  this.svc = got;
  this.fillServices();
}
// ---- Google AI Studio voice (optional) --------------------------------
  async googleCall(body){
  const r = await fetch("/api/voice/google", body ? {method: "POST",
    headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {})
    .catch(() => null);
  if (!r) return {ok: false, code: "no_helper"};
  if (r.status === 401) return {ok: false, code: "login"};
  if (r.status === 503) return {ok: false, code: "no_helper"};
  if (r.status === 503) return {ok: false, code: "no_helper"};
  if (r.ok && (r.headers.get("Content-Type") || "").indexOf("audio") === 0)
    return {ok: true, sound: await r.blob()};
  return await r.json().catch(() => ({ok: false, code: "bad"}));
}
  googleWhy(got){
  if (got.code === "login") return MICELogin.required("This needs a login — log in at the top of this page.");
  if (got.code === "no_helper") return "The voice helper is not answering.";
  if (got.code === "no_key") return "Save a Gemini key under Keys first.";
  if (got.code === "already_running") return "The lines are already being made.";
  if (got.code === "refused") return got.why || "That did not save — try again.";
  if (got.code === "google_said_no") return "Google did not make the sound: " + (got.why || "");
  return "That did not work — try again.";
}
  async loadGoogle(){
  if (!this.$("gvoice").open) return;
  const got = await this.googleCall();
  // No list means nothing to choose: the buttons would only fail.
  this.$("gvoice").querySelectorAll("select, input, button").forEach(x => x.disabled = !got.ok);
  if (!got.ok) {
    this.$("gvStat").textContent = got.code === "no_helper"
      ? "No voice list: the voice helper is not answering." : this.googleWhy(got);
    return;
  }
  this.showGoogle(got, true);
}
  showGoogle(got, fill){
  const s = got.settings, p = got.progress || {};
  if (fill) {
    const pick = this.$("gvVoice");
    pick.textContent = "";
    got.voices.forEach(([name, how]) => {
      const o = document.createElement("option");
      o.value = name;
      addText(o, name + " — " + how);
      pick.appendChild(o);
    });
    pick.value = s.voice;
    this.$("gvGender").value = s.gender;
    this.$("gvStyle").value = s.style;
    this.$("gvLive").checked = s.live;
    this.$("gvNames").checked = s.names;
    this.$("gvPaid").checked = s.paid;
    this.$("gvHow").textContent = got.chosen ? ""
      : "To use it, pick Google for speaking above and press Save choices.";
  }
  this.$("gvStop").hidden = !p.running;
  if (p.total) this.$("gvStat").textContent = (p.running ? "Making lines: " : "Lines made: ")
    + p.done + " / " + p.total + (p.failed ? " — " + p.why : "");
  clearTimeout(this.gvTimer);
  if (p.running) this.gvTimer = setTimeout(async () => {
    const next = await this.googleCall();
    if (next.ok) this.showGoogle(next, false);
  }, 3000);
}
  googleSettings(){
  return {voice: this.$("gvVoice").value, gender: this.$("gvGender").value,
    style: this.$("gvStyle").value.trim(), live: this.$("gvLive").checked,
    names: this.$("gvNames").checked, paid: this.$("gvPaid").checked};
}
  async googleDo(action){
  const stat = this.$("gvStat");
  // Listening and making use what is on screen, so save that first.
  if (action !== "stop") {
    stat.textContent = "saving…";
    const saved = await this.googleCall({action: "save", settings: this.googleSettings(),
      revision: this.profileRevision});
    if (!saved.ok) { stat.textContent = this.googleWhy(saved); return; }
    this.cfg.google = saved.settings;      // so another Save keeps it
    this.profileRevision = saved.revision || this.profileRevision;
    stat.textContent = "Saved.";
    if (action === "save") return;
  }
  if (action === "try") stat.textContent = "Asking Google…";
  const got = await this.googleCall({action});
  if (!got.ok) { stat.textContent = this.googleWhy(got); return; }
  if (got.sound) {
    stat.textContent = "";
    const url = URL.createObjectURL(got.sound);
    const player = new Audio(url);
    const freeUrl = () => URL.revokeObjectURL(url);
    player.addEventListener("ended", freeUrl);
    player.addEventListener("error", freeUrl);
    try { await player.play(); }
    catch (e) { freeUrl(); stat.textContent = "The sound could not play."; }
    return;
  }
  this.showGoogle(got, false);
}
  fillServices(){
  const g = this.svc;
  const box = this.$("svcJobs");
  if (!g || !g.providers || !box) return;
  box.textContent = "";
  this.svcPick = {};
  Object.entries(g.jobs || {}).forEach(([job, j]) => {
    // "omni" speaks only its own saved voice: it is picked as a voice, not as the speaker.
    const can = Object.entries(g.providers).filter(([, p]) => job in (p.jobs || {}) && p.kind !== "omni");
    const use = (g.use || {})[job] || [];
    const row = document.createElement("div");
    row.className = "field";
    const name = document.createElement("span");
    name.textContent = j.says;
    name.title = j.about || "";
    row.appendChild(name);
    const pick = (chosen, none) => {
      const sel = document.createElement("select");
      if (none) {
        const o = document.createElement("option");
        o.value = ""; o.textContent = none;
        sel.appendChild(o);
      }
      can.forEach(([id, p]) => {
        const o = document.createElement("option");
        o.value = id;
        addText(o, p.says); if (!p.hasKey) addText(o, " ", "(no key yet)");
        sel.appendChild(o);
      });
      sel.value = chosen || "";
      return sel;
    };
    const first = pick(use[0]);
    const backup = pick(use[1], "no backup");
    const or = document.createElement("span");
    or.className = "mini";
    or.textContent = "if it fails";
    row.appendChild(first); row.appendChild(or); row.appendChild(backup);
    box.appendChild(row);
    const last = ((g.last || {})[job]) || {};
    if (last.by) {
      const p = document.createElement("p");
      p.className = "mini";
      p.textContent = "Last time: " + (last.says || last.by) + ", "
        + (last.ms / 1000).toFixed(1) + " s"
        + ((last.tried || []).length ? " (" + last.tried.map(t => t.by).join(", ") + " did not)" : "");
      box.appendChild(p);
    }
    this.svcPick[job] = [first, backup];
  });
  const keys = this.$("svcKeys");
  keys.textContent = "";
  Object.entries(g.providers).filter(([, p]) => p.needsKey).forEach(([id, p]) => {
    const card = document.createElement("div");
    card.className = "field";
    const name = document.createElement("span");
    name.textContent = p.says + (p.hasKey ? " ✓" : "");
    card.appendChild(name);
    const box2 = document.createElement("input");
    box2.type = "password"; box2.autocomplete = "off";
    box2.placeholder = p.hasKey ? "a key is saved - type to replace it" : "paste its key";
    card.appendChild(box2);
    const save = document.createElement("button");
    save.textContent = "Save key";
    save.onclick = () => this.saveKey(id, box2.value, box2);
    card.appendChild(save);
    if (p.hasKey) {
      const drop = document.createElement("button");
      drop.textContent = "Remove";
      drop.onclick = () => this.saveKey(id, "", box2);
      card.appendChild(drop);
    }
    if (p.getKey) {
      const a = document.createElement("a");
      a.href = p.getKey; a.target = "_blank"; a.rel = "noopener";
      a.textContent = "Get a free key";
      card.appendChild(a);
    }
    keys.appendChild(card);
    const free = document.createElement("p");
    free.className = "mini";
    free.textContent = p.free;
    keys.appendChild(free);
  });
}
  collectServices(){
  if (!this.svcPick) return;
  this.cfg.use = this.cfg.use || {};
  Object.entries(this.svcPick).forEach(([job, [first, backup]]) => {
    const list = [first.value];
    if (backup.value && backup.value !== first.value) list.push(backup.value);
    this.cfg.use[job] = list.filter(Boolean);
  });
}
  async saveKey(id, key, box){
  const stat = this.$("keyStat");
  if (key !== "" && !key.trim()) { stat.textContent = "Paste the key first."; return; }
  stat.textContent = "saving…";
  const r = await fetch("/api/voice/keys", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({keys: {[id]: key.trim()}})}).catch(() => null);
  if (!r) { stat.textContent = "The voice helper is not answering."; return; }
  if (r.status === 401) {
    stat.textContent = MICELogin.required("Saving a key needs a login — log in at the top of this page.");
    return;
  }
  const got = await r.json().catch(() => ({}));
  if (!r.ok || !got.ok) { stat.textContent = got.error || "That did not save — try again."; return; }
  if (box) box.value = "";
  this.svc = Object.assign({ok: true}, got);
  this.fillServices();
  stat.textContent = key ? "Key saved." : "Key removed.";
}

// ---- Advanced ---------------------------------------------------------
  fillAdvanced(){
  this.$("svcUrl").value = this.cfg.service || "";
  this.$("faqTh").value = this.cfg.faqThreshold ?? 0.75;
  this.$("askAgain").value = this.cfg.faqAskAgain ?? 0.65;
  const l = this.cfg.llm || {};
  this.$("llmModel").value = l.model || "";
  this.$("llmMax").value = l.maxTokens || 512;
}
  collectAdvanced(){
  // An empty box keeps the value it had - a NaN here would reach the
  // helper as null and stop the answering brain from reading its own
  // threshold.
  const num = (id, fallback) => {
    const v = parseFloat(this.$(id).value);
    return Number.isFinite(v) ? v : fallback;
  };
  this.cfg.service = this.$("svcUrl").value.trim() || this.cfg.service;
  this.cfg.faqThreshold = num("faqTh", this.cfg.faqThreshold ?? 0.75);
  this.cfg.faqAskAgain = num("askAgain", this.cfg.faqAskAgain ?? 0.65);
  this.cfg.llm = this.cfg.llm || {};
  this.cfg.llm.model = this.$("llmModel").value.trim() || this.cfg.llm.model || "Qwen/Qwen3.5-4B";
  this.cfg.llm.maxTokens = num("llmMax", this.cfg.llm.maxTokens || 512);
}

// The login is a shared component, mounted where the page can see it. One
// session across every page: log in here and the hub knows, and the other way
// round (A25-5).
  async init(){
    if (this.initialized) return;
    this.initialized = true;
    document.addEventListener("input", event => {
      const pane = event.target.closest?.("[data-pane]");
      if (event.target.closest?.("#addVoice, #gvoice")) return;   // saved by their own buttons
      if (pane && pane.dataset.pane !== "answers" && !event.target.id?.startsWith("profile")) this.profileDirty = true;
    });
    const keep = (key, fallback) => {
      try { const v = localStorage.getItem(key); return v === null ? fallback : v; }
      catch(e) { return fallback; }
    };
    const save = (key, v) => { try { localStorage.setItem(key, v); } catch(e) {} };

    // Sound here is ON unless this browser switched it off: off by default,
    // a first visitor heard nothing and took the voice for broken.
    this.$("sound").checked = keep("sound", "true") === "true";
    this.$("sound").addEventListener("change", () => save("sound", String(this.$("sound").checked)));

    this.moveEnabled = keep("voice_move_enabled", "1") === "1";
    this.$("moveOn").checked = this.moveEnabled;
    this.$("moveOn").addEventListener("change", () => {
      this.moveEnabled = !!this.$("moveOn").checked;
      save("voice_move_enabled", this.moveEnabled ? "1" : "0");
    });

    this.$("gestOn").checked = keep("voice_gestures", "1") === "1";
    this.$("gestOn").addEventListener("change", () => save("voice_gestures", this.$("gestOn").checked ? "1" : "0"));
    this.$("gestOn").addEventListener("change", async () => {
      if (!this.cfg || !this.profileInfo) return;
      const on = this.$("gestOn").checked;
      const response = await fetch("/api/voice/config", {method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({config:{gestures:{on}}, revision:this.profileRevision})}).catch(() => null);
      const result = response && await response.json().catch(() => null);
      if (result?.ok) { this.cfg.gestures = {on}; this.profileRevision = result.revision; }
      else {
        this.$("gestOn").checked = this.cfg.gestures?.on !== false;
        this.$("profileStat").textContent = result?.error || "Log in to save the moves switch.";
      }
    });

    this.globalRobot = keep("voice_global_robot", "");
    this.$("globalRobot").value = this.globalRobot;
    this.$("globalRobot").addEventListener("change", () => {
      this.globalRobot = this.$("globalRobot").value;
      save("voice_global_robot", this.globalRobot);
    });

    this.askLang = keep("voice_ask_lang", "");

    // The open tab is remembered; Advanced is not, since it hides with the
    // technical switch and would leave an empty settings area.
    // The side list (MICE.Tabs, user 2026-10-23): one section at a time, the
    // open one in the address (#answers) so a reload lands on it.
    const tab = keep("voice_tab", "talk");
    if (window.MICE && MICE.Tabs && this.$("setTabs") && this.$("setTabs").classList)
      this.tabs = new MICE.Tabs("setTabs", VOICE_TABS.map(t => Object.assign({}, t,
        t.id === "questions" ? {load: () => this.loadQuestions()} : {})), {
        attr: "pane", start: tab === "adv" ? "talk" : tab,
        onShow: id => { try { localStorage.setItem("voice_tab", id); } catch(e) {} }});

    // Unsaved answers are not lost to a closed tab.
    if (typeof window.addEventListener === "function")
      window.addEventListener("beforeunload", e => {
        if (this.sheet.some(r => r.dirty) || this.removedRows) { e.preventDefault(); e.returnValue = ""; }
      });

    // A voice does not keep talking from a page that is gone.
    if (typeof window.addEventListener === "function")
      window.addEventListener("pagehide", () => this.stopOwnVoice());

    // A shown camera stops with the tab hidden and comes back with it: a
    // board streaming to a tab nobody sees holds the hub's one relay open.
    document.addEventListener("visibilitychange", () => {
      if (!this.viewOn()) return;
      if (!document.hidden) return this.showView();
      this.stopImg();
      if (!this.autoFaceOn()) this.closeCam();
    });

    // Logged out, show the sign-in card instead of empty tabs or a hidden
    // "Start the voice helper" button.
    const applyAuth = authed => {
      const was = this.authed;
      this.authed = !!authed;
      if (was !== this.authed) this._authSeq = (this._authSeq || 0) + 1;
      const gate = this.$("voiceSignedOut");
      if (gate) gate.hidden = this.authed;
      if (!this.authed) {
        this.stopHealthPolling();
        const loading = this.$("voiceLoading");
        if (loading) loading.hidden = true;
      }
      ["down", "ready", "answerCard", "settings", "voiceTabbed"].forEach(id => {
        const el = this.$(id);
        if (el && el.classList) el.classList.toggle("mg-off", !this.authed);
      });
      if (!this.authed) {
        this.helperReady = false;
        this.say("sign in to use Voice", "warn");
      } else if (was === false) {
        this.load();
      }
    };
    document.addEventListener("mice-auth", e => {
      applyAuth(e.detail && e.detail.authed);
    });

    MICELogin.mount(this.$("loginHere"));
    const who = (window.MICE && MICE.Api)
      ? await MICE.Api.get("/api/whoami", {timeout: 8000})
      : {ok: false};
    if (who.ok && who.data && who.data.authed === false) {
      applyAuth(false);
    } else {
      this.authed = who.ok && who.data ? !!who.data.authed : true;
      this.load();
    }
    if (!this._faceInterval) {
      // Every second while the page is seen: with the watcher up an answer
      // is a local read, and a slower timer was half of the delay (A42-4).
      this._faceInterval = setInterval(() => {
        if (!document.hidden && this.helperReady) this.pollFace();
      }, 1000);
    }
  }

}
window.voiceApp = new VoiceApp();
// The page's buttons call these by name (onclick="...").
window.load = (...args) => window.voiceApp.load(...args);
window.talk = (...args) => window.voiceApp.talk(...args);
window.startConv = (...args) => window.voiceApp.startConv(...args);
window.stopConv = (...args) => window.voiceApp.stopConv(...args);
window.ask = (...args) => window.voiceApp.ask(...args);
window.speak = (...args) => window.voiceApp.speak(...args);
window.speakAndWait = (...args) => window.voiceApp.speakAndWait(...args);
window.doMove = (...args) => window.voiceApp.doMove(...args);
window.loadStores = (...args) => window.voiceApp.loadStores(...args);
window.postConfig = (...args) => window.voiceApp.postConfig(...args);
window.postFaqs = (...args) => window.voiceApp.postFaqs(...args);
window.fillAnswers = (...args) => window.voiceApp.fillAnswers(...args);
window.showTab = (...args) => window.voiceApp.showTab(...args);
window.saveKey = (...args) => window.voiceApp.saveKey(...args);
window.findAnswers = (...args) => window.voiceApp.findAnswers(...args);
window.addAnswerRow = (...args) => window.voiceApp.addAnswerRow(...args);
window.saveAnswers = (...args) => window.voiceApp.saveAnswers(...args);
window.undoAnswers = (...args) => window.voiceApp.undoAnswers(...args);
window.pickAskLang = (...args) => window.voiceApp.pickAskLang(...args);
window.tryVoice = (...args) => window.voiceApp.tryVoice(...args);
window.showStyleNote = () => window.voiceApp.showStyleNote();
window.pickOneVoice = (...args) => window.voiceApp.pickOneVoice(...args);
window.pickScenario = (...args) => window.voiceApp.pickScenario(...args);
window.addScenario = (...args) => window.voiceApp.addScenario(...args);
window.tryScenario = (...args) => window.voiceApp.tryScenario(...args);
window.loadModel = (...args) => window.voiceApp.loadModel(...args);
window.unloadModel = (...args) => window.voiceApp.unloadModel(...args);
window.startVoiceService = (...args) => window.voiceApp.startVoiceService(...args);
window.openReconize = (...args) => window.voiceApp.openReconize(...args);
window.whoAmI = (...args) => window.voiceApp.whoAmI(...args);
window.pickCamera = (...args) => window.voiceApp.pickCamera(...args);
window.toggleAutoFace = (...args) => window.voiceApp.toggleAutoFace(...args);
window.toggleView = (...args) => window.voiceApp.toggleView(...args);
window.toggleFaces = (...args) => window.voiceApp.toggleFaces(...args);
window.convRecord = (...args) => window.voiceApp.convRecord(...args);
window.convRms = (...args) => window.voiceApp.convRms(...args);
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => window.voiceApp.init(), {once: true});
} else {
  window.voiceApp.init();
}
