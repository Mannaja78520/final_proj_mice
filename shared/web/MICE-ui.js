/* MICE-ui.js - the parts every hub page is built from.
 *
 * Asked 2026-10-14: *each web page in main goes its own way, hard to read and
 * hard to use - make it simple, the same everywhere, and OOP so a later change
 * is easy and costs fewer tokens*. Measured that day: five app pages, four
 * ways back to the hub, three status lines, and three copies of "is the
 * outside program running" that each probed 127.0.0.1 from the BROWSER - so a
 * phone (the hub shows a QR for it) always heard "not running".
 *
 * A page now ASSEMBLES these instead of writing them again:
 *   MICE.Api      every call to the hub: timeout, JSON, words a person reads
 *   MICE.Status   one status line, five states, the technical part hidden
 *   MICE.TopBar   the same head on every page (auto-mounted, see below)
 *   MICE.Partner  an outside program: is it up, start it, open it
 *   MICE.Tabs     one section on screen at a time, picked from a side list
 *
 * Served by the hub only (not compiled into a board's flash: the board site
 * has no room - mice_nong is near its OTA slot). How to build a page with
 * these: docs/web_style.md. Plain script, no build step, no framework.
 */
/* An old browser (2026-11-20, an Android TV with Chrome 75 in a VM: Studio and
 * Home did not start at all). Two things, both small and both here because
 * every hub page loads this file first:
 *   1. the few newer browser features the pages use, filled in when missing
 *      (the newer SYNTAX is lowered at build time: tools/downlevel.js);
 *   2. if a page still cannot start, one plain sentence instead of a blank
 *      screen. */
(function () {
  var E = window.Element && Element.prototype;
  if (E && !E.replaceChildren) E.replaceChildren = function () {
    while (this.firstChild) this.removeChild(this.firstChild);
    this.append.apply(this, arguments);
  };
  function def(obj, name, fn) {
    if (obj && !obj[name]) Object.defineProperty(obj, name, {value: fn, writable: true, configurable: true});
  }
  function at(i) { i = Math.trunc(i) || 0; if (i < 0) i += this.length; return this[i]; }
  def(Array.prototype, "at", at);
  def(String.prototype, "at", at);
  def(String.prototype, "replaceAll", function (a, b) {
    return typeof a === "string" ? this.split(a).join(b) : this.replace(a, b);
  });
  if (!Promise.allSettled) Promise.allSettled = function (list) {
    return Promise.all(Array.from(list, function (p) {
      return Promise.resolve(p).then(function (value) { return {status: "fulfilled", value: value}; },
                                     function (reason) { return {status: "rejected", reason: reason}; });
    }));
  };
  if (window.AbortSignal && !AbortSignal.timeout) AbortSignal.timeout = function (ms) {
    var c = new AbortController(); setTimeout(function () { c.abort(); }, ms); return c.signal;
  };
  window.addEventListener("error", function (e) {
    if (!/SyntaxError|Unexpected token|Unexpected identifier/i.test(String(e.message || ""))) return;
    if (document.getElementById("miceOldBrowser") || !document.body) return;
    var b = document.createElement("div");
    b.id = "miceOldBrowser";
    b.setAttribute("role", "alert");
    b.style.cssText = "position:fixed;left:0;right:0;top:0;z-index:99999;padding:16px 20px;background:#b3261e;color:#fff;font:18px/1.4 sans-serif";
    b.textContent = "This browser is too old to show this page. Update Chrome (or Android System WebView), or open the hub on a computer or a newer phone.";
    document.body.appendChild(b);
  });
})();

(function () {
  "use strict";

  // The machine this page was opened on is not always the hub's PC. A link
  // the hub wrote as 127.0.0.1 means "the hub's PC", which from a phone is
  // the hub's own address (what the page was loaded from).
  const LOOPBACK = ["localhost", "127.0.0.1", "[::1]"];
  function here(url) {
    try {
      const u = new URL(url, location.href);
      if (LOOPBACK.includes(u.hostname) && !LOOPBACK.includes(location.hostname))
        u.hostname = location.hostname;
      return u.href;
    } catch (e) { return url; }
  }

  // A tab opened inside a click, before its address is known: it says what is
  // coming in this page's language and colours instead of standing white.
  function handoff(tab, says) {
    try {
      const d = tab.document, look = getComputedStyle(document.body);
      const bg = [look, getComputedStyle(document.documentElement)].map(s => s.backgroundColor)
        .find(c => c && c !== "transparent" && !/^rgba\(.*,\s*0\)$/.test(c)) || "Canvas";
      says = window.MICELang ? MICELang.say(says) : says;
      d.title = says;
      d.documentElement.lang = document.documentElement.lang;
      d.body.style.cssText = "margin:0;min-height:100vh;display:grid;place-items:center;font:16px/1.5 " +
        look.fontFamily + ";background:" + bg + ";color:" + look.color;
      d.body.textContent = says;
    } catch (e) { /* a tab the page may not write to still opens the app */ }
    return tab;
  }

  /* ---------------------------------------------------------------- Api */
  // Never throws. Every answer is {ok, data, status, says, tech}: `says` is
  // for the person, `tech` for the technical switch. A page that forgot a
  // catch used to leave a status line on "checking..." forever.
  class Api {
    static async call(path, opts) {
      opts = opts || {};
      const ctl = new AbortController();
      // A page that was FROZEN (Windows took 9-12 s to hand over the emoji font, laptop
      // 2026-12-04) wakes up with the timeout and the hub's answer both waiting, and
      // the timeout came first: "could not load" over an answer that was there. A timer
      // that fires late means the page slept, not the hub: look at the answer first.
      const limit = opts.timeout || 8000, began = Date.now();
      let timer = setTimeout(() => {
        if (Date.now() - began < limit + 1000) return ctl.abort();
        timer = setTimeout(() => ctl.abort(), 3000);
      }, limit);
      const init = {method: opts.method || "GET", cache: "no-store", signal: ctl.signal};
      if (opts.body !== undefined) {
        init.headers = {"Content-Type": "application/json"};
        init.body = JSON.stringify(opts.body);
      }
      try {
        const r = await fetch(path, init);
        let data = {};
        try { data = opts.text ? {reply: await r.text()} : await r.json(); } catch (e) { /* not JSON: keep {} */ }
        const ok = r.ok && data.ok !== false;
        return {ok, data, status: r.status,
                needLogin: r.status === 401 || !!data.need_login,
                says: ok ? "" : (data.error || "the hub said no (" + r.status + ")"),
                tech: data.detail || (r.ok ? "" : "HTTP " + r.status + " " + path)};
      } catch (e) {
        return {ok: false, data: {}, status: 0, needLogin: false,
                says: "cannot reach the hub - is it still running?",
                tech: String(e.name === "AbortError" ? "timed out: " + path : e.message || e)};
      } finally {
        clearTimeout(timer);
      }
    }
    static get(path, opts) { return Api.call(path, opts); }
    static post(path, body, opts) {
      return Api.call(path, Object.assign({method: "POST", body: body}, opts));
    }
  }

  /* -------------------------------------------------------------- Words */
  // What a page says when a call FAILS (user 2026-11-20: the people using this
  // are business and art staff, not engineers). A catch used to print the
  // browser's own text - "Failed to fetch", "Unexpected token < in JSON" -
  // straight onto the screen, 40+ places. Now one table turns it into a
  // sentence that says what to do; the raw text goes behind the technical
  // switch. A new case is a new row here, no page changes.
  const WORDS = [
    [/abort|timed? ?out/i,                "took too long to answer - wait a moment and try again"],
    [/failed to fetch|networkerror|load failed|network request|err_connection|refused/i,
                                          "the hub did not answer - check it is still running and this device is on the same network"],
    [/json|unexpected token|unexpected end|not valid/i,
                                          "the hub sent something this page could not read - reload the page"],
    [/401|log ?in|unauthori[sz]ed/i,      "this needs a login - log in at the top, then try again"],
    [/403|forbidden|permission/i,         "this account is not allowed to do that"],
  ];
  const ENGINE = /undefined|\bnull\b|\bNaN\b|is not a function|is not defined|cannot read|cannot set|TypeError|ReferenceError|SyntaxError|exception|traceback/i;
  const WORDS_DEFAULT = "something went wrong - try again, and tell the team if it keeps happening";
  class Words {
    // {says, tech} for anything a catch received: Error, string, Api answer.
    static plain(e) {
      const raw = e && e.says ? (e.tech || e.says)
                : e && (e.message || e.error) ? String(e.message || e.error)
                : String(e == null ? "" : e);
      if (e && e.says) return {says: e.says, tech: e.tech || ""};
      for (const [re, words] of WORDS) if (re.test(raw)) return {says: words, tech: raw};
      // A reply the robot or hub wrote for a person ("the arm is not
      // powered") is kept as it is; only the browser's own wording is not.
      if (!ENGINE.test(raw) && /^[^{}<>]{4,160}$/.test(raw) && /\s/.test(raw)) return {says: raw, tech: ""};
      return {says: WORDS_DEFAULT, tech: raw};
    }
    // "<what failed>: <what to do>", the raw text in a .tech span; returns the
    // plain sentence (for a toast: a toast never shows the technical part).
    static fail(el, doing, e) {
      const w = Words.plain(e);
      const says = (doing ? doing + ": " : "") + w.says;
      if (el) {
        el.textContent = says;
        if (w.tech) {
          const t = document.createElement("span");
          t.className = "tech mini";
          t.textContent = " (" + w.tech + ")";
          el.appendChild(t);
        }
      }
      return says;
    }
  }

  /* ------------------------------------------------------------- Status */
  // The five states every list and line has (loading, empty, error, stale,
  // ready), as the classes mice.css already styles. The technical detail is
  // a .tech span, so it shows only behind "Show technical details".
  const KIND = {loading: "state-load", empty: "state-empty", error: "state-err",
                stale: "state-stale", ready: "state-ok", warn: "state-warn"};
  class Status {
    constructor(el) {
      this.el = typeof el === "string" ? document.getElementById(el) : el;
      this.base = this.el.className.replace(/\bstate-\w+/g, "").trim();
      this.el.setAttribute("role", "status");
      this.el.setAttribute("aria-live", "polite");
    }
    show(kind, says, tech) {
      this.el.className = (this.base + " " + (KIND[kind] || "")).trim();
      this.el.textContent = says || "";
      if (tech) {
        const t = document.createElement("span");
        t.className = "tech mini";
        t.textContent = " " + tech;
        this.el.appendChild(t);
      }
      return this;
    }
    loading(says, tech) { return this.show("loading", says || "checking…", tech); }
    empty(says, tech) { return this.show("empty", says, tech); }
    error(says, tech) { return this.show("error", says, tech); }
    stale(says, tech) { return this.show("stale", says, tech); }
    warn(says, tech) { return this.show("warn", says, tech); }
    ready(says, tech) { return this.show("ready", says, tech); }
    // An Api answer, worded: the error words, or `good` when it went through.
    from(ans, good) {
      return ans.ok ? this.ready(good, ans.tech) : this.error(ans.says, ans.tech);
    }
  }

  // Kept here and not in mice.css: that file is compiled into every board, whose
  // flash is nearly full, and no board has a play screen.
  const VISITOR_LOOK = `
    /* A visitor from the play screen (MICE.Visitor): a way back big enough for a TV, no staff controls. */
    .visitor .topbar-home{min-height:48px;padding:0 var(--sp-6);border-radius:var(--r-pill);font-size:17px;
                          font-weight:700;background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
    .visitor .staff,.staged .card,.staged .topbar .sub{display:none}
    /* A visitor sees only a small way back (user 2026-12-04: the full head covered the app).
       The rest of the head opens with the reveal key or the small dots, and closes the same way. */
    .visitor:not(.head-open) header.topbar{margin:0;padding:var(--sp-1) var(--sp-2);gap:var(--sp-2);min-height:0;border:0;background:transparent;box-shadow:none}
    .visitor:not(.head-open) header.topbar>*:not(.topbar-home):not(.topbar-peek){display:none!important}
    .visitor:not(.head-open) .topbar-home{min-height:32px;padding:0 var(--sp-3);font-size:14px;opacity:.85}
    body.visitor.framed:not(.head-open),body.visitor.staged:not(.head-open){max-width:none;padding:0}
    .topbar-peek{display:none;min-height:32px;min-width:32px;padding:0;border-radius:var(--r-pill);opacity:.45}
    .topbar-peek:hover,.topbar-peek:focus{opacity:1}
    .visitor .topbar-peek{display:inline-flex;align-items:center;justify-content:center}
    [data-guest-theme] body.visitor header.topbar{background:var(--bg);color:var(--txt)}
    [data-guest-theme] .visitor .topbar-peek{background:var(--card);color:var(--txt);opacity:1}
    /* Another program under our head (MICE.Stage sets top). */
    #mice-stage{position:fixed;left:0;width:100%;border:0;background:var(--bg)}
    #mice-stage-say{margin:12vh auto 0;max-width:34ch;text-align:center;font-size:clamp(18px,2.4vw,28px)}
    #mice-stage-say button{min-height:56px;padding:0 var(--sp-6);font-size:20px}
    .staged #mice-stage-say{display:none}
    body.staged{overflow:hidden;max-width:none;padding:var(--sp-2) var(--sp-4)}
    .staged .topbar{margin-bottom:0;padding-bottom:var(--sp-2)}
    body.visitor[data-app-toolbar] header.topbar{background:var(--app-toolbar-bg,var(--bg));color:var(--app-toolbar-ink,var(--txt))}
    body.visitor[data-app-toolbar] header.topbar{background-image:var(--app-toolbar-image,none);background-repeat:no-repeat;background-size:100% auto;background-position:center top}
    body.visitor[data-app-toolbar] .topbar-home{background:var(--app-toolbar-accent,var(--acc));border-color:var(--app-toolbar-accent,var(--acc));color:var(--app-toolbar-on-accent,var(--on-acc));opacity:1}
    body.visitor[data-app-toolbar] .topbar-peek{background:var(--app-toolbar-bg,var(--card));color:var(--app-toolbar-ink,var(--txt));border-color:currentColor;opacity:1}
  `;

  // Only pages that draw the app menu load its look.
  const APPS_LOOK = `
    /* The menu to every other app (TopBar.apps). */
    .topbar-apps{position:relative;z-index:30;order:1}
    /* Only the mark, before the bar's end group: a wide button after the Hub link pushed
       the title onto a new row while the page was loading. */
    .topbar-apps summary::before{content:"";width:18px;height:18px;
                                  background:radial-gradient(circle,currentColor 1.6px,transparent 2.1px) 0 0/6px 6px}
    .topbar-apps summary{display:inline-flex;align-items:center;gap:var(--sp-2);min-height:34px;padding:0 var(--sp-3);
                         border:1px solid var(--line);border-radius:var(--r-sm);background:var(--btn);
                         color:var(--txt);font-size:14px;cursor:pointer;list-style:none}
    .topbar-apps summary::-webkit-details-marker{display:none}
    /* On a wide screen the mark must not add a row: tighter gaps, and the status line
       takes what is left and wraps in place. */
    @media (min-width:900px){.topbar:has(.topbar-apps){column-gap:var(--sp-2)}
                             .topbar:has(.topbar-apps)>.statline{flex:1 1 90px;min-width:0;max-width:260px}}
    .topbar-apps summary span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
    .topbar-apps summary{justify-content:center;min-width:36px;padding:0 var(--sp-2)}
    .topbar-apps summary:hover,.topbar-apps[open] summary{border-color:var(--acc);background:var(--acc-soft)}
    .topbar-apps nav{position:absolute;right:0;top:calc(100% + var(--sp-1));width:220px;max-height:70vh;overflow:auto;
                     padding:var(--sp-1);border:1px solid var(--line);border-radius:var(--r-sm);
                     background:var(--card);color:var(--txt);font-size:14px}
    @media (max-width:480px){.topbar-apps nav{position:fixed;top:auto;left:var(--sp-2);right:var(--sp-2);width:auto}}
    .topbar-apps nav a{display:flex;align-items:center;min-height:36px;overflow-wrap:anywhere;padding:0 var(--sp-3);
                       border-radius:var(--r-sm);color:var(--txt);text-decoration:none}
    .topbar-apps nav a:hover{background:var(--acc-soft)}
    .topbar-apps nav a[aria-current]{font-weight:700;background:var(--acc-soft)}
    .topbar-apps nav a.tech{display:none}
    body.adv .topbar-apps nav a.tech{display:flex}
    @media (pointer:coarse){.topbar-apps summary,.topbar-apps nav a{min-height:44px}}
  `;

  /* ------------------------------------------------------------ Visitor */
  // Did this person come from the play screen (/guest/)? Then the way back is
  // that screen, and staff buttons are not shown. The mark is ?from=guest on
  // the first page; it lives on in this tab through links, reloads and the
  // back button. An address typed by hand is the app on its own again
  // (user 2026-12-03: the button only when the app was opened from there).
  class Visitor {
    static on() {
      if (Visitor._on === undefined) Visitor._on = Visitor._read();
      return Visitor._on;
    }
    static _read() {
      const key = "MICE.visitor";
      const scope = path => {
        const parts = path.split("/").filter(Boolean);
        return (["app", "play"].includes(parts[0]) ? parts.slice(0, 2) : parts.slice(0, 1)).join("/");
      };
      const here = scope(location.pathname);
      let kept = "";
      try { kept = sessionStorage.getItem(key) || ""; } catch (e) { /* private mode */ }
      let on = new URLSearchParams(location.search || "").get("from") === "guest";
      if (!on && here && kept === here) {
        const nav = (window.performance && performance.getEntriesByType &&
                     performance.getEntriesByType("navigation")[0]) || {};
        const staff = ["/", "/hub", "/admin"].includes(location.pathname);
        const ref = document.referrer ? new URL(document.referrer) : null;
        const inside = ref && ref.origin === location.origin && scope(ref.pathname) === here;
        on = !staff && (inside || nav.type === "reload" || nav.type === "back_forward");
      }
      try { on ? sessionStorage.setItem(key, here) : sessionStorage.removeItem(key); } catch (e) { /* as above */ }
      return on;
    }
  }

  /* -------------------------------------------------------------- Stage */
  // Another program filling the screen UNDER our head, so the way back is
  // always on top of it. One frame per page.
  class Stage {
    static show(url, title) {
      let f = document.getElementById("mice-stage");
      if (!f) {
        f = document.createElement("iframe");
        f.id = "mice-stage";
        // Their page gets the camera only because the person chose that app.
        f.allow = "camera *; microphone *; fullscreen *; autoplay *; clipboard-write *";
        document.body.appendChild(f);
        window.addEventListener("resize", Stage.fit);
        const bar = document.querySelector("header.topbar");
        if (bar && typeof ResizeObserver === "function") {
          Stage._barObserver = new ResizeObserver(Stage.fit);
          Stage._barObserver.observe(bar, {box: "border-box"});
        }
      }
      f.title = title || "";
      if (Visitor.on()) Stage.matchToolbar(f, url);
      f.src = url;
      document.body.classList.add("staged");
      Stage.fit();
    }
    static matchToolbar(frame, url) {
      if (Stage._stopTheme) Stage._stopTheme();
      const origin = new URL(url, location.href).origin;
      const bar = document.querySelector("header.topbar");
      if (!bar) return;
      const names = ["bg", "ink", "accent", "on-accent"];
      const apply = (colors, image) => {
        names.forEach((name, index) => {
          const value = colors[index];
          if (typeof value === "string" && value.length < 48 &&
              /^(#([0-9a-f]{3,8})|rgba?\([\d.,% /]+\))$/i.test(value) &&
              value !== "rgba(0, 0, 0, 0)") {
            bar.style.setProperty("--app-toolbar-" + name, value);
          } else {
            bar.style.removeProperty("--app-toolbar-" + name);
          }
        });
        bar.style.removeProperty("--app-toolbar-image");
        if (typeof image === "string" && image.length < 2048) {
          try {
            const background = new URL(image, origin);
            if (background.origin === origin && /^https?:$/.test(background.protocol)) {
              bar.style.setProperty("--app-toolbar-image", "url(" + JSON.stringify(background.href) + ")");
            }
          } catch (_) { /* an app can provide colors without an image */ }
        }
        document.body.dataset.appToolbar = "";
      };
      let observer;
      const refresh = () => {
        const doc = frame.contentDocument;
        if (!doc || !doc.body || doc.URL === "about:blank") return;
        const read = (node) => doc.defaultView.getComputedStyle(node);
        const surface = doc.querySelector("[data-event-theme], main") || doc.body;
        const style = read(surface), body = read(doc.body), root = read(doc.documentElement);
        const primary = doc.querySelector("main .primary, main .btn-primary, main [data-primary]");
        const button = primary ? read(primary) : null;
        const color = (keys, fallback) => keys.map(key => style.getPropertyValue(key).trim()).find(Boolean) || fallback;
        const visible = (values) => values.find(value => value !== "rgba(0, 0, 0, 0)");
        const image = [style, body, root].map(part => /^url\("([^"]+)"\)$/.exec(part.backgroundImage)).find(Boolean);
        apply([
          color(["--ev-background", "--bg"], visible([style.backgroundColor, body.backgroundColor, root.backgroundColor])),
          color(["--ev-body", "--txt"], style.color),
          color(["--ev-primary-bg", "--acc"], button && button.backgroundColor),
          color(["--ev-primary-text", "--on-acc"], button && button.color),
        ], image && image[1]);
      };
      const loaded = () => {
        if (observer) observer.disconnect();
        refresh();
        const doc = frame.contentDocument;
        if (doc && doc.documentElement) {
          let pending = false;
          observer = new MutationObserver(() => {
            if (pending) return;
            pending = true;
            requestAnimationFrame(() => {
              pending = false;
              if (frame.contentDocument === doc) refresh();
            });
          });
          observer.observe(doc.documentElement, {
            subtree: true, childList: true, attributes: true,
            attributeFilter: ["class", "style", "data-theme", "data-season"],
          });
        }
        frame.contentWindow.postMessage({type: "mice:toolbar-theme-request"}, origin);
      };
      const message = (event) => {
        if (event.source !== frame.contentWindow || event.origin !== origin ||
            !event.data || event.data.type !== "mice:toolbar-theme" || !Array.isArray(event.data.colors)) return;
        apply(event.data.colors, event.data.image);
      };
      frame.addEventListener("load", loaded);
      window.addEventListener("message", message);
      Stage._stopTheme = () => {
        frame.removeEventListener("load", loaded);
        window.removeEventListener("message", message);
        if (observer) observer.disconnect();
        names.forEach(name => bar.style.removeProperty("--app-toolbar-" + name));
        bar.style.removeProperty("--app-toolbar-image");
        delete document.body.dataset.appToolbar;
      };
    }
    // The big centred place a visitor reads while the program is not on the screen yet.
    static box() {
      let box = document.getElementById("mice-stage-say");
      if (!box) {
        box = document.createElement("div");
        box.id = "mice-stage-say";
        box.setAttribute("role", "status");
        document.body.appendChild(box);
      }
      return box;
    }
    static say(words, again) {
      const box = Stage.box();
      box.setAttribute("role", "status");         // a Wait inside took it off
      const p = document.createElement("p");
      p.textContent = words;
      box.replaceChildren(p);
      if (!again) return;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "primary";
      b.textContent = "Try again";
      b.onclick = again;
      box.appendChild(b);
    }
    static fit() {
      const f = document.getElementById("mice-stage"), bar = document.querySelector("header.topbar");
      if (!f) return;
      const top = bar ? Math.ceil(bar.getBoundingClientRect().bottom) : 0;
      f.style.top = top + "px";
      f.style.height = Math.max(0, innerHeight - top) + "px";
    }
  }

  /* ------------------------------------------------------------- TopBar */
  // One head on every page: the way back to the hub always first, then what
  // the page wrote inside <header class="topbar"> (title, status, its own
  // buttons), then the technical switch always last. The page writes only
  // what is its own; the frame around it is this.
  class TopBar {
    constructor(el) {
      this.el = el;
      if (el.dataset.mounted) return;
      el.dataset.mounted = "1";
      const visitor = Visitor.on();
      if (visitor) {
        document.body.classList.add("visitor");
        const applyGuestTheme = theme => {
          if (["christmas", "night", "light"].includes(theme)) {
            document.documentElement.dataset.guestTheme = theme;
          }
        };
        applyGuestTheme(new URLSearchParams(location.search).get("guestTheme") || "night");
        Api.get("/api/apps?view=guest").then(result => {
          if (result.ok && result.data) applyGuestTheme(result.data.guestTheme);
        });
        const look = document.createElement("style");
        look.textContent = VISITOR_LOOK;
        document.head.appendChild(look);
        TopBar.reveal(el);
      }
      const alone = window.MICE_ALONE;      // this app runs by itself (alone.py): back only while a hub runs
      if (el.dataset.home !== "none" && !(alone && !alone.home)) {
        const home = document.createElement("a");
        home.className = "topbar-home";
        home.href = visitor ? "/guest/" : alone ? here(alone.home) : (el.dataset.home || "/");
        home.textContent = visitor ? "← Back to activities" : "← Hub";
        home.title = visitor ? "back to the page where you pick something to play"
                             : "back to the hub's Home page";
        el.insertBefore(home, el.firstChild);
        if (!visitor && !alone) TopBar.apps(el);
      }
      // One switch per page: a page that already carries its own keeps it.
      // Visitors from the play screen get the language picker but never the technical switch.
      if (!document.getElementById("advOn")) {
        // The right-hand corner of every page: language picker (added by MICE-lang.js) and the
        // technical switch together, so the language is in the same place on every app
        // (user 2026-11-22: it sat after the buttons and looked lost).
        const end = document.createElement("span");
        end.className = "topbar-end";
        el.appendChild(end);
        if (visitor) return;
        // The language pill arrives later (MICE-lang.js asks the server for the languages).
        // Its place is kept from the first paint, or the whole page jumps down when it lands.
        const hold = document.createElement("span");
        hold.className = "lang-pick lang-hold";
        hold.setAttribute("aria-hidden", "true");
        end.appendChild(hold);
        setTimeout(() => hold.remove(), 6000);
        const lab = document.createElement("label");
        lab.className = "topbar-adv mini";
        lab.innerHTML = '<input type="checkbox" id="advOn"> Show technical details';
        end.appendChild(lab);
        const box = lab.firstChild;
        box.checked = !!(window.MICEAdv && window.MICEAdv.on());
        box.onchange = () => window.MICEAdv && window.MICEAdv.set(box.checked);
      }
    }
    // Every app reaches every other app from its own head (user 2026-12-23: every
    // pair). The list is the hub's own /api/apps, read when the menu is first
    // opened. A visitor and an app running alone get no menu.
    static apps(bar) {
      const box = document.createElement("details");
      box.className = "topbar-apps";
      const sum = document.createElement("summary");
      sum.title = "Apps";
      sum.appendChild(document.createElement("span")).textContent = "Apps";
      const list = document.createElement("nav");
      list.setAttribute("aria-label", "Apps");
      box.append(sum, list);
      bar.appendChild(box);
      const look = document.createElement("style");
      look.textContent = APPS_LOOK;
      document.head.appendChild(look);
      const link = (path, name, tech) => {
        const a = document.createElement("a");
        a.href = here(path);
        a.textContent = name;
        if (tech) a.className = "tech";
        if (location.pathname === path) a.setAttribute("aria-current", "page");
        list.appendChild(a);
      };
      // Open toward the side with room: a menu under a button near the left edge
      // must not hang over the page's side tabs. The phone layout places itself.
      box.addEventListener("toggle", () => {
        const fits = window.innerWidth > 480 &&
                     box.getBoundingClientRect().left + 220 <= window.innerWidth - 8;
        list.style.left = fits ? "0" : "";
        list.style.right = fits ? "auto" : "";
      });
      let filled = false;
      const fill = async () => {
        if (filled) return;
        filled = true;
        list.textContent = "Loading…";
        const ans = await Api.get("/api/apps");
        list.textContent = "";
        if (!ans.ok || !Array.isArray(ans.data.apps)) {
          filled = false;                      // the next opening asks again
          list.textContent = "Could not load the list. Close and open it again.";
          return;
        }
        for (const app of ans.data.apps)
          if (app && typeof app.path === "string" && app.path.startsWith("/"))
            link(app.path, app.name || app.id, app.tech);
        link("/help", "Help");
      };
      box.addEventListener("toggle", () => { if (box.open) fill(); });
      document.addEventListener("keydown", e => {
        if (e.key === "Escape" && box.open) { box.open = false; sum.focus(); }
      });
      document.addEventListener("click", e => { if (box.open && !box.contains(e.target)) box.open = false; });
    }
    // The visitor's head is only the way back. The rest comes with the reveal key
    // (page_access.json guestHeader.revealKey, e.g. "Ctrl+Shift+H") or the small dots.
    static reveal(el) {
      const flip = () => {
        document.body.classList.toggle("head-open");
        window.dispatchEvent(new Event("resize"));     // a page under the head refits itself
      };
      const peek = document.createElement("button");
      peek.type = "button";
      peek.className = "topbar-peek";
      peek.textContent = "⋯";
      peek.title = "show or hide the rest of the top bar";
      peek.setAttribute("aria-label", peek.title);
      peek.onclick = flip;
      el.appendChild(peek);
      let key = "Ctrl+Shift+H";
      Api.get("/api/access").then(a => {
        const k = a.ok && a.data && a.data.guestHeader && a.data.guestHeader.revealKey;
        if (k) key = String(k);
      });
      document.addEventListener("keydown", e => {
        const want = key.toLowerCase().split("+");
        const k = want[want.length - 1];
        if (e.ctrlKey === want.includes("ctrl") && e.shiftKey === want.includes("shift") &&
            e.altKey === want.includes("alt") && (e.key || "").toLowerCase() === k) {
          e.preventDefault();
          flip();
        }
      });
    }
    static mountAll() {
      document.querySelectorAll("header.topbar").forEach(el => new TopBar(el));
    }
  }

  /* --------------------------------------------------------------- Wait */
  // One "please wait" for anything that takes more than a moment (user
  // 2026-12-28: a press that changes nothing for half a minute looks broken).
  // It names what is happening, keeps three small dots moving, counts the
  // seconds, shows real progress only when the caller can measure it, and
  // offers the way on when it is slow or fails. The page under it stays.
  //   const w = new MICE.Wait(afterEl);  w.run("Starting Photobooth…", began)
  //   w.slow(says, actions) · w.fail(says, tech, actions) · w.offer(says, actions) · w.openNow(says, open, status) · w.hide()
  //   actions: [{text, run?, href?, primary?}]
  // Kept out of mice.css for the same reason as VISITOR_LOOK (board flash).
  const WAIT_LOOK = `
    .mice-wait{display:flex;flex-wrap:wrap;align-items:center;gap:var(--sp-2) var(--sp-3);margin:var(--sp-3) 0;
               padding:var(--sp-3) var(--sp-4);border:1px solid var(--line);border-radius:var(--r-md);
               background:var(--card);color:var(--txt)}
    .mice-wait[hidden]{display:none}
    .mice-wait-dots{display:inline-flex;gap:6px;align-items:flex-end;height:20px;flex:0 0 auto}
    .mice-wait-dots i{width:8px;height:8px;border-radius:50%;background:var(--acc);
                      animation:mice-wait-hop 1.2s cubic-bezier(0.77,0,0.175,1) infinite}
    .mice-wait-dots i:nth-child(2){animation-delay:.15s}
    .mice-wait-dots i:nth-child(3){animation-delay:.3s}
    @keyframes mice-wait-hop{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-8px)}}
    /* Done or failed: the dots stop and fade in place (taking them away moved the words). */
    .mice-wait:not([data-state=loading]):not([data-state=slow]) .mice-wait-dots i{animation:none;opacity:.4}
    .mice-wait[data-state=error] .mice-wait-dots i{background:var(--err)}
    .mice-wait-text{display:flex;flex-direction:column;gap:var(--sp-1);flex:1 1 180px;min-width:0}
    .mice-wait-says{margin:0;font-size:15px;overflow-wrap:anywhere}
    .mice-wait[data-state=error] .mice-wait-says{color:var(--err)}
    .mice-wait[data-state=slow] .mice-wait-says{color:var(--warn)}
    .mice-wait progress{width:100%;height:6px;accent-color:var(--acc)}
    .mice-wait:is([data-state=loading],[data-state=slow]) progress[hidden]{display:block;visibility:hidden}
    .mice-wait-do{display:flex;flex-wrap:wrap;gap:var(--sp-2)}
    .mice-wait-do:empty{display:none}
    .mice-wait-do a.btn{text-decoration:none}
    @media (pointer:coarse){.mice-wait-do button,.mice-wait-do a.btn{min-height:44px}}
    /* Reduced motion: the dots stand still and the seconds still count. */
    @media (prefers-reduced-motion:reduce){.mice-wait-dots i{animation:none}}
    /* A visitor's big centred place: no card, the big words of the stage. */
    #mice-stage-say .mice-wait{flex-direction:column;justify-content:center;border:0;background:none;padding:0}
    #mice-stage-say .mice-wait-text{flex:0 0 auto;align-items:center}
    #mice-stage-say .mice-wait-says{font-size:inherit;color:var(--txt)}
    #mice-stage-say .mice-wait-do{justify-content:center}
    #mice-stage-say .mice-wait-do button:not(.primary){background:var(--card)}
    #mice-stage-say .mice-wait-do a.btn{display:inline-flex;align-items:center;min-height:56px;padding:0 var(--sp-6);font-size:20px}
  `;
  class Wait {
    // after: the element the box goes right after (it is made on first use).
    // inside: put the box in `after` instead (a visitor's big centred place).
    constructor(after, inside) {
      this.after = after;
      this.inside = !!inside;
      this.box = null;
      this.timer = 0;
      this.began = 0;
    }
    _make() {
      if (this.box) return this._place(this.box);
      if (!document.getElementById("mice-wait-look")) {
        const look = document.createElement("style");
        look.id = "mice-wait-look";
        look.textContent = WAIT_LOOK;
        document.head.appendChild(look);
      }
      const box = document.createElement("div");
      box.className = "mice-wait";
      box.hidden = true;
      const dots = document.createElement("span");
      dots.className = "mice-wait-dots";
      dots.setAttribute("aria-hidden", "true");
      dots.append(document.createElement("i"), document.createElement("i"), document.createElement("i"));
      const text = document.createElement("div");
      text.className = "mice-wait-text";
      this.says = document.createElement("p");
      this.says.className = "mice-wait-says";
      // Read out when the words change, never on each second.
      this.says.setAttribute("role", "status");
      this.says.setAttribute("aria-live", "polite");
      const timing = document.createElement("span");
      timing.className = "statline mini";
      timing.setAttribute("aria-hidden", "true");
      this.time = document.createElement("span");
      this.count = document.createElement("span");
      this.count.className = "mice-wait-count";
      timing.append(this.time, this.count);
      this.bar = document.createElement("progress");
      this.bar.max = 1;
      this.bar.hidden = true;
      text.append(this.says, timing, this.bar);
      this.actions = document.createElement("div");
      this.actions.className = "mice-wait-do";
      box.append(dots, text, this.actions);
      this.box = box;
      return this._place(box);
    }
    // Put back in place when the page replaced it (Stage.say clears its place).
    _place(box) {
      if (box.isConnected) return box;
      const after = typeof this.after === "string" ? document.getElementById(this.after) : this.after;
      if (after && this.inside) {
        after.removeAttribute("role");             // one live region: the words inside
        after.replaceChildren(box);
      } else if (after && after.parentNode) after.parentNode.insertBefore(box, after.nextSibling);
      else document.body.appendChild(box);
      return box;
    }
    _state(kind, says, actions) {
      const box = this._make();
      box.dataset.state = kind;
      box.hidden = false;
      this.says.textContent = says || "";
      this.actions.replaceChildren(...(actions || []).map(a => {
        const el = document.createElement(a.href ? "a" : "button");
        if (a.href) { el.href = a.href; el.className = "btn" + (a.primary ? " primary" : ""); }
        else { el.type = "button"; if (a.primary) el.className = "primary"; }
        el.textContent = a.text;
        if (a.run) el.addEventListener("click", a.run);
        return el;
      }));
      return this;
    }
    _tick() {
      const s = Math.max(0, Math.round((Date.now() - this.began) / 1000));
      this.time.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");   // m:ss reads in every language
    }
    // began: when the wait really started, so a second press keeps the count.
    run(says, began) {
      this.began = began || Date.now();
      this._state("loading", says);
      this.progress(null);
      this._tick();
      clearInterval(this.timer);
      this.timer = setInterval(() => this._tick(), 1000);
      return this;
    }
    progress(up, starting) {
      const total = Array.isArray(up) && Array.isArray(starting) ? up.length + starting.length : 0;
      const count = total ? up.length + "/" + total : "";
      this.count.textContent = count ? " · " + count : "";
      this.bar.hidden = !total;
      if (total) {
        this.bar.value = up.length / total;
        this.bar.setAttribute("aria-label", this.says.textContent + " " + count);
      }
      return this;
    }
    // Still waiting, but longer than usual: the dots and seconds go on.
    // Waiting on stays the main way, so no action is drawn as the primary one.
    slow(says, actions) {
      return this._state("slow", says, (actions || []).map(a => Object.assign({}, a, {primary: false})));
    }
    fail(says, tech, actions) {
      clearInterval(this.timer);
      this._make();
      this.time.textContent = "";
      this.progress(null);
      this._state("error", says, actions);
      if (tech) {
        const t = document.createElement("span");
        t.className = "tech mini";
        t.textContent = " " + tech;
        this.says.appendChild(t);
      }
      return this;
    }
    // Ready, and one press is needed (a browser opens a tab only right after a click).
    offer(says, actions) {
      clearInterval(this.timer);
      this._make();
      this.time.textContent = "";
      this.progress(null);
      return this._state("ready", says, actions);
    }
    // The one Open now press. open() returns false when the browser blocked the
    // tab even after the press (a strict pop-up setting): then the wait says how
    // to allow it and keeps Open now and the way back, never a dead button.
    openNow(says, open, status, home = Wait.home()) {
      const blocked = "The browser blocked the tab. Allow pop-ups for this page, then press Open now again.";
      const draw = words => this.offer(words, [{text: "Open now ↗", primary: true, run: () => {
        if (open() !== false) return;
        if (status) status.error(blocked);
        draw(blocked).focus();
      }}, home]);
      return draw(says);
    }
    hide() {
      clearInterval(this.timer);
      if (this.box) this.box.hidden = true;
      return this;
    }
    focus() {
      const first = this.box && !this.box.hidden && this.box.querySelector("button,a");
      if (first) first.focus();
    }
    // Where "Back to the hub" goes: the page head's own way back.
    static home(cancel) {
      const a = document.querySelector("header.topbar .topbar-home");
      const run = cancel && (e => {
        if (!e.defaultPrevented && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) cancel();
      });
      if (a && run) a.onclick = run;
      return {href: a ? a.getAttribute("href") : "/",
              text: Visitor.on() ? "← Back to activities" : "← Hub",
              run};
    }
  }

  /* ------------------------------------------------------------ Partner */
  // An outside program from config/partners.json (Reconize, Photobooth,
  // All-Jao). The hub checks it and starts it - the browser never probes
  // 127.0.0.1 itself, which is the PHONE's own machine when the page was
  // opened from the hub's QR. One class, so the next program is an entry in
  // partners.json and a page that says `new MICE.Partner("its-id", ...)`.
  class Partner {
    // opts: {status: Status, name, startPath, startWait}
    constructor(id, opts) {
      this.id = id;
      this.opts = opts || {};
      this.status = this.opts.status;
      this.links = null;
      this.starting = null;
      this.round = 0;
      window.addEventListener("pagehide", () => this.cancel());
    }
    get name() { return this.opts.name || (this.links && this.links.name) || this.id; }

    async load() {
      const round = this.round;
      const a = await Api.get("/api/partners");
      if (round !== this.round) return null;
      if (!a.ok) { this.status.error("the list of outside apps could not be read.", a.says); return null; }
      this.links = (a.data.partners || {})[this.id] || null;
      if (!this.links)
        this.status.error("This app is not set up yet.",
                          "config/partners.json has no entry called " + this.id);
      return this.links;
    }
    url(which) { return this.links && this.links[which] ? here(this.links[which]) : ""; }

    // Asks the HUB whether it answers. {up, says}
    async check() {
      this.status.loading();
      const a = await Api.get("/api/partners/health?id=" + encodeURIComponent(this.id));
      if (!a.ok) { this.status.error(a.says, a.tech); return false; }
      if (a.data.up) this.status.ready(this.name + " is running.", a.data.checked);
      else this.status.warn(this.name + " is not running. Press Open and it starts by itself.",
                            a.data.checked);
      return !!a.data.up;
    }

    // Starts it through the hub when silent, waits until it answers.
    // Resolves to where it answered; rejects with [words, detail].
    ensure(guest = false) {
      if (!this.starting) {
        const mine = this._start(guest, this.round).finally(() => {
          if (this.starting === mine) this.starting = null;
        });
        this.starting = mine;
      }
      return this.starting;
    }
    // A deliberate Try again: the wait in progress is dropped (its answer is
    // ignored) and a new one begins. The hub never starts a program twice.
    restart(guest = false) {
      this.round++;
      this.starting = null;
      return this.ensure(guest);
    }
    cancel() {
      this.round++;
      this.starting = null;
      this.dropOpen();
      if (this.wait) this.wait.hide();
    }
    dropOpen() {
      const run = this.going;
      if (!run || run.done) return;
      run.done = true;
      if (run.tab && !run.tab.closed) run.tab.close();
    }
    async _start(guest, round) {
      const until = Date.now() + (this.opts.startWait || 120000);
      const old = () => round !== this.round;
      // try: this attempt, so a Stop from the Stop list ends it instead of the
      // next poll starting the app again.
      const own = this.opts.startPath, attempt = "try=" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2);
      const path = own ? own + (own.includes("?") ? "&" : "?") + attempt
                       : "/api/partners/start?id=" + encodeURIComponent(this.id) + (guest ? "&view=guest" : "") + "&" + attempt;
      let log = "";
      do {
        if (old()) return "";
        const a = await Api.post(path);
        if (old()) return "";
        const got = a.data || {};
        log = [].concat(got.log || []).join(" ");
        // Already running: a phone may open it, only STARTING it needs the PC or a login.
        if (a.needLogin) {
          const up = await this._answers();
          if (old()) return "";
          if (up) return this._where({});
          throw [this.name + " can only be started from the PC that runs MICE, or after signing in on the hub page."];
        }
        if (!a.ok) throw [a.says || this.name + " could not be started.", log || a.tech];
        if (this.wait && this.wait.box && !this.wait.box.hidden) this.wait.progress(got.up, got.starting);
        if (got.ready || got.already_running) return this._where(got);
        // A starter that only launches (no `ready` in its answer): ask the
        // hub until it answers, and never press start twice.
        if (!("ready" in got)) {
          while (Date.now() < until) {
            this.status.loading("Starting " + this.name + "…", got.message || "");
            await new Promise(res => setTimeout(res, 1000));
            if (old()) return "";
            const up = await this._answers();
            if (old()) return "";
            if (up) return this._where(got);
          }
          throw [this.name + " is taking too long to start.", got.message || ""];
        }
        this.status.loading("Starting " + this.name + "… this can take about twenty seconds", log);
        const left = until - Date.now();
        if (left > 0) await new Promise(res => setTimeout(res, Math.min(left, 2000)));
      } while (Date.now() < until);
      if (old()) return "";
      throw [this.name + " is taking too long to start.", log];
    }
    // The address this browser can really use. An app that only lets paired
    // browsers in (`pair` in partners.json: the photo booths) is entered
    // through the hub, which pairs this browser on the way (partner_enter.py).
    async door(which, where, current = () => true) {
      if (!this.links || !this.links.pair)
        return which && which !== "open" ? this.url(which) : where;
      const a = await Api.post("/api/partners/enter?id=" + encodeURIComponent(this.id) +
                               "&to=" + encodeURIComponent(which || "open"));
      if (!current()) return "";
      const got = a.data || {};
      if (a.ok && got.open) { this.home = got.home || ""; this.screenUp = !!got.screen_up; return got.open; }
      if (got.only_here && got.screen && (!which || which === "open" || which === "guest")) return here(got.screen);
      if (got.only_here)
        throw [this.name + " opens on the PC that has its camera. Use that PC's screen."];
      throw [a.says || this.name + " could not be opened.", a.tech];
    }
    _where(got) { return here(got.open || (this.links && this.links.open) || ""); }
    running() { return this._answers(); }
    async _answers() {
      const a = await Api.get("/api/partners/health?id=" + encodeURIComponent(this.id));
      return a.ok && !!a.data.up;
    }

    // The page that was pressed stays on screen until the app answers (user
    // 2026-12-28). It used to open an empty tab at once and fill it after the
    // start: 16 to 150 s of a white tab that a reload did not help (measured
    // 2026-12-29). Now a MICE.Wait shows the name, the dots and the seconds; a
    // second press is the same wait and the same count; Try again begins anew.
    // `which` is a key in its partners.json entry. Resolves to the address
    // that answered (what Faces frames), or "" when it failed or was dropped.
    open(which, btn) {
      if (!this.links) return Promise.resolve(this.status.error("The address has not loaded yet - try again in a moment.") && "");
      const now = this.going;
      if (now && now.which === which && !now.done) { this.wait.focus(); return now.result; }
      this.dropOpen();
      return this._go(which, btn, null);
    }
    waitBox(btn) {
      if (!this.wait) this.wait = new Wait((btn && btn.closest && btn.closest(".row")) ||
                                           document.querySelector("header.topbar"));
      return this.wait;
    }
    _go(which, btn, retry) {
      const run = {which, began: Date.now(), done: false};
      this.going = run;
      const wait = this.waitBox(btn);
      const home = Wait.home(() => this.cancel());
      const ways = () => [{text: "Try again", primary: true, run: () => this._again(run, btn)},
                          home];
      this.status.loading("Opening " + this.name + "…");   // the head says the same as the wait
      wait.run("Opening " + this.name + "…", run.began);
      const slow = setTimeout(() => {
        if (!run.done) wait.slow(this.name + " is taking longer than usual. You can keep waiting.", ways());
      }, this.opts.slowAfter || 30000);
      run.result = (async () => {
        try {
          const where = await (retry ? this.restart() : this.ensure());
          if (run.done || !where) return "";
          const answer = this.links.pair ? where : await this.door(which, where);
          // A browser lets a page open a tab only just after a click.
          const sent = await this._send(which, where, run);
          if (sent === null) return "";                    // dropped, or it said why
          // Open now opens its tab inside the click, before the door answers,
          // so a slow door cannot use up the click (user activation lasts ~5 s).
          // The tab shows "Opening …" in the page's colours meanwhile, never
          // white, and a second press goes to that tab instead of a new one.
          if (!sent) wait.openNow(this.name + " is ready.", () => {
            if (run.done) return;
            if (run.tab && !run.tab.closed) return run.tab.focus();
            const tab = window.open("about:blank", "_blank");
            if (!tab) return false;
            run.tab = handoff(tab, "Opening " + this.name + "…");
            this._send(which, where, run, tab);
          }, this.status, home);
          this.status.ready(this.name + " is running.", answer);
          return answer;
        } catch (err) {
          if (run.done) return "";
          const [words, detail] = Array.isArray(err) ? err : [this.name + " could not be started.", String(err)];
          this.status.error(words, detail);
          wait.fail(words, detail, ways());
          return "";
        } finally {
          clearTimeout(slow);
          if (this.going === run && wait.box && wait.box.dataset.state !== "ready") run.done = true;
        }
      })();
      return run.result;
    }
    _again(run, btn) {
      this.dropOpen();
      return this._go(run.which, btn, true);
    }
    // A tab straight at the app, never a blank one. A paired app's door is
    // asked for now, not earlier: its one-time address lasts a minute and the
    // person may click later. Resolves true when the tab opened, false when the
    // browser blocked it, null when a newer press took over or it said why.
    // tab: one an Open now press already opened.
    async _send(which, where, run, tab) {
      const old = () => run.done || this.going !== run;
      if (old()) return null;
      try {
        const target = await this.door(which, where, () => !old());
        if (old()) { if (tab && !tab.closed) tab.close(); return null; }
        if (tab) { if (!tab.closed) tab.location.href = target; }
        else if (!window.open(target, "_blank")) return false;
        run.done = true;
        this.wait.hide();
        this.status.ready(this.name + " is running.", target);   // not still "blocked" after Open now
        return true;
      } catch (err) {
        if (tab && !tab.closed) tab.close();
        if (old()) return null;
        const [words, detail] = Array.isArray(err) ? err : [this.name + " could not be opened.", String(err)];
        this.status.error(words, detail);
        this.wait.fail(words, detail, [{text: "Try again", primary: true, run: () => this._again(run)},
                                       Wait.home(() => this.cancel())]);
        return null;
      }
    }
  }

  /* -------------------------------------------------------- PartnerPage */
  // The whole page of a partner that is only started and opened (the photo
  // booths). Staff get the buttons; a visitor from the play screen gets the
  // app itself under the way back, started by itself when it is not running.
  class PartnerPage {
    constructor(id, statusId) {
      this.partner = new Partner(id, {status: new Status(statusId || "stat")});
    }
    async start() {
      const p = this.partner, links = await p.load();
      if (!links) return;
      const where = document.getElementById("where");
      if (where) where.textContent = "booth " + p.url("open") + " · admin " + p.url("admin") +
                                     " · folder " + (links.folder || "");
      if (Visitor.on()) return this.visit();
      if (new URLSearchParams(location.search).get("enter") === "admin") return this.admin(false);
      await p.check();
    }
    // Admin by its bookmarked address: this page waits, then becomes Admin.
    // again: a Try again press, which drops the wait in progress. The page's
    // own buttons share its attempt (`going`), so pressing one drops this wait.
    async admin(again) {
      const p = this.partner, wait = p.waitBox(), home = Wait.home(() => p.cancel());
      p.dropOpen();
      const run = p.going = {which: "admin page", began: Date.now(), done: false};
      const old = () => run.done || p.going !== run;
      const ways = () => [{text: "Try again", primary: true, run: () => this.admin(true)},
                          home];
      p.status.loading("Opening admin…");
      wait.run("Opening admin…");
      const slow = setTimeout(() => {
        if (!old()) wait.slow(p.name + " is taking longer than usual. You can keep waiting.", ways());
      }, 30000);
      try {
        // A hidden card can still have a running booth and a bookmarked Admin URL.
        const up = !again && await p.running();
        if (old()) return;
        const where = up ? p.url("open") : await (again ? p.restart() : p.ensure());
        if (old() || !where) return;
        const admin = await p.door("admin", where, () => !old());
        if (!old()) location.replace(admin);
      } catch (err) {
        if (old()) return;
        const [words, detail] = Array.isArray(err) ? err : ["Admin could not be opened.", String(err)];
        p.status.error(words, detail);
        wait.fail(words, detail, ways());
      } finally {
        clearTimeout(slow);
      }
    }
    // A visitor sees the same wait, big, where the app is about to appear.
    // again: a Try again press, which drops the wait in progress.
    async visit(again) {
      const p = this.partner;
      p.dropOpen();
      const run = p.going = {};
      if (!p.wait) p.wait = new Wait(Stage.box(), true);
      const wait = p.wait, home = Wait.home(() => p.cancel());
      const ways = () => [{text: "Try again", primary: true, run: () => this.visit(true)},
                          home];
      wait.run("Getting it ready. This can take a minute the first time.");
      const slow = setTimeout(() => {
        if (!run.done) wait.slow("This is taking longer than usual. You can keep waiting.", ways());
      }, 30000);
      try {
        const where = await (again ? p.restart(true) : p.ensure(true));
        if (run.done || !where) return;
        const url = await p.door("guest", where, () => !run.done);
        if (run.done) return;
        // Their cookie belongs to 127.0.0.1: a page on this PC opened by any
        // other name cannot hold their screen, so it moves there first.
        if (p.home && p.home !== location.origin)
          return location.replace(p.home + location.pathname + "?from=guest");
        // The NUC's own Guest screen uses the booth's TV listener too. It renews the
        // Guest credentials at entry, including when the browser has lost its device key.
        const localScreen = p.home === location.origin && p.screenUp && p.links.screen;
        const destination = localScreen || url;
        const screen = new URL(destination, location.href);
        if (!p.home && screen.pathname === "/tv" && screen.hostname !== location.hostname) {
          // A TV listener uses the Hub's IPv4 address. Keep the iframe same-site
          // so its browser can save the guest session even when entry used mDNS.
          const hub = new URL(location.href);
          hub.hostname = screen.hostname;
          return location.replace(hub.href);
        }
        p.status.ready(p.name + " is running.", destination);
        wait.hide();
        Stage.show(destination, p.name);
      } catch (err) {
        if (run.done) return;
        const [words, detail] = Array.isArray(err) ? err : [p.name + " could not be started.", String(err)];
        p.status.error(words, detail);
        wait.fail(words, detail, ways());
      } finally {
        clearTimeout(slow);
      }
    }
  }

  /* --------------------------------------------------------------- Tabs */
  // One section on screen at a time, picked from a list down the side (a
  // wrapping row on a phone): the friend's Reconize app's layout, asked
  // 2026-10-23 ("ทำ tab ... ให้ใช้งานง่ายแบบตัวของ facereg") so a setting is
  // a click away instead of a long scroll. Markup:
  //   <div class="tabbed"><nav id="tabs"></nav><div> cards with data-tab="id" </div></div>
  //   new MICE.Tabs("tabs", [{id, label, icon?, load?}], {onShow?, hash?, attr?})
  // The open tab is kept in the address (#id) so a reload or a shared link
  // lands on it; `load` runs each time its tab opens (fresh data, no polling).
  class Tabs {
    constructor(nav, tabs, opts = {}) {
      this.nav = typeof nav === "string" ? document.getElementById(nav) : nav;
      this.tabs = tabs;
      this.opts = opts;
      this.attr = opts.attr || "tab";
      this.nav.classList.add("tabs");
      this.nav.setAttribute("role", "tablist");
      this.nav.innerHTML = "";
      tabs.forEach(t => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "tab" + (t.tech ? " tech" : "");
        b.setAttribute("role", "tab");
        b.dataset.t = t.id;
        b.textContent = (t.icon ? t.icon + " " : "") + t.label;
        b.onclick = () => this.show(t.id);
        this.nav.appendChild(b);
      });
      if (opts.hash !== false)
        window.addEventListener("hashchange", () => this.show(location.hash.slice(1), true));
      this.show(opts.hash !== false ? location.hash.slice(1) : opts.start);
    }
    has(id) { return this.tabs.some(t => t.id === id); }
    show(id, fromHash) {
      if (!this.has(id)) {
        if (fromHash) return;               // a hash that is not ours (an in-page link)
        id = this.opts.start && this.has(this.opts.start) ? this.opts.start : this.tabs[0].id;
      }
      this.current = id;
      document.querySelectorAll("[data-" + this.attr + "]").forEach(c => {
        c.hidden = c.dataset[this.attr] !== id;
      });
      this.nav.querySelectorAll(".tab").forEach(b => {
        const on = b.dataset.t === id;
        b.classList.toggle("on", on);
        b.setAttribute("aria-selected", on);
      });
      if (this.opts.hash !== false && location.hash !== "#" + id)
        history.replaceState(null, "", "#" + id);
      const t = this.tabs.find(x => x.id === id);
      if (t.load) t.load();
      if (this.opts.onShow) this.opts.onShow(id);
    }
  }

    /* ---------------------------------------------------------------- App */
  // Base class for all MICE applications providing unified DOM access,
  // lifecycle management, status reporting, and event handling.
  class App {
    constructor(name, opts = {}) {
      this.name = name || "app";
      this.opts = opts;
      this.$ = id => document.getElementById(id);
      this._status = opts.statusId ? new Status(opts.statusId) : null;
      this._events = new Map();
    }
    get status() { return this._status; }
    esc(s) {
      return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
    }
    on(event, handler) {
      if (!this._events.has(event)) this._events.set(event, new Set());
      this._events.get(event).add(handler);
      return () => this.off(event, handler);
    }
    off(event, handler) {
      if (this._events.has(event)) this._events.get(event).delete(handler);
    }
    emit(event, data) {
      if (this._events.has(event)) {
        this._events.get(event).forEach(fn => {
          try { fn(data); } catch(e) { console.error(`[${this.name}] Event ${event} error:`, e); }
        });
      }
    }
    init() {}
  }

  window.MICE = {Api, Words, fail: Words.fail, Status, Wait, Visitor, Stage, TopBar, Partner, PartnerPage, Tabs, App, here};
  if (window.MICETheme) window.MICE.theme = window.MICETheme;
  if (window.MICEThemeManager) window.MICE.ThemeManager = window.MICEThemeManager;

  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", TopBar.mountAll);
  else TopBar.mountAll();

  // The language switch (MICE-lang.js) loads beside every page that loads this one.
  // Guarded: the QC fixtures run this file against a bare stub of `document`.
  try {
    if (document.head && document.querySelector &&
        !document.querySelector('script[src="/MICE-lang.js"]')) {
      const l = document.createElement("script");
      l.src = "/MICE-lang.js";
      document.head.appendChild(l);
    }
  } catch (e) { /* no language switch, the page still works */ }
  // Choose-your-own-password, recovery code and Forgot password (hub pages only).
  try {
    if (document.head && document.querySelector &&
        !document.querySelector('script[src="/MICE-password.js"]')) {
      const p = document.createElement("script");
      p.src = "/MICE-password.js";
      document.head.appendChild(p);
    }
  } catch (e) { /* the login box works without it */ }
  // Pictures that follow the theme (dark twins, theme-pack pictures).
  try {
    if (document.head && document.querySelector &&
        !document.querySelector('script[src="/mice-theme-art.js"]')) {
      const t = document.createElement("script");
      t.src = "/mice-theme-art.js";
      document.head.appendChild(t);
    }
  } catch (e) { /* the pictures simply stay */ }
})();
// Old names (before 2026-12-10, MICE rename) stay as aliases: cached pages, board pages
// and friend pages still call them. Remove only after every flashed board is updated.
if (window.MICE && !window.Mice) window.Mice = window.MICE;
