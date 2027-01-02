/* The technician page: draws GET /api/tech-room, again every 10 seconds. */
"use strict";

class TechRoomPage {
  constructor() {
    this.$ = id => document.getElementById("tech-" + id);
    this.status = new MICE.Status("tech-status");
    this.drawn = "";
    this.timer = 0;
    this.busy = false;
  }

  el(tag, words, className) {
    const element = document.createElement(tag);
    element.textContent = words || "";
    if (className) element.className = className;
    return element;
  }

  row(main, facts) {
    const row = this.el("li");
    const words = this.el("p");
    words.append(...main);
    const small = this.el("span", "", "mini room-facts");
    for (const [label, value] of facts) {
      if (!value) continue;
      const fact = this.el("span");
      fact.append(this.el("span", label), " ", this.el("span", value));
      small.appendChild(fact);
    }
    if (small.children.length) words.append(small);
    row.appendChild(words);
    return row;
  }

  list(id, rows, empty) {
    this.$(id).replaceChildren(...(rows.length ? rows : [this.row([this.el("span", empty, "mini")], [])]));
  }

  board(b) {
    const hows = {wifi: "WiFi", cable: "Cable", bus: "Bus on"};
    const facts = b.routes.map(r => [hows[r.how] || r.how, r.at]);
    if (b.routes.some(r => r.stale)) facts.push(["WiFi", "answering late"]);
    facts.push(["Module", b.type], ["Firmware", b.fw]);
    return this.row([this.el("strong", b.name || "Name not known")], facts);
  }

  port(p) {
    const states = {free: "Free", open: "Held by the Hub", busy: "In use now", writing: "Writing firmware"};
    return this.row([this.el("strong", p.port), " ",
                     this.el("span", states[p.state] || p.state, "room-state")], []);
  }

  render(data) {
    const never = data.searched === null || data.searched === undefined;
    const next = JSON.stringify([never, data.boards, data.ports, data.cameras, data.reports, data.log]);
    this.$("searched").textContent = never ?
      "No search has run yet." :
      data.searched < 60 ? "Searched less than a minute ago." : "This list is old. Press Search again.";
    if (!this.$("search").disabled) this.$("search").textContent = never ? "Search" : "Search again";
    if (next === this.drawn) return;
    this.drawn = next;
    if (never && !data.boards.length) this.$("boards").replaceChildren();
    else this.list("boards", data.boards.map(b => this.board(b)), "No board found.");
    this.list("ports", data.ports.map(p => this.port(p)), "No USB port on this PC.");
    this.list("cameras", data.cameras.map(c => this.row(
      [this.el("strong", c.camera)], [["Held by the app on port", String(c.port)]])), "No app is holding a camera.");
    this.list("reports", data.reports.map(r => this.row(
      [this.el("span", r.text)], [["Page", r.page], ["At", r.at]])), "No open report.");
    this.$("logbox").hidden = data.log === null;
    this.list("log", (data.log || []).map(line => this.row([this.el("span", line, "raw")], [])), "No error in the log.");
  }

  async search() {
    const button = this.$("search");
    button.disabled = true;
    button.textContent = "Searching…";
    const result = await MICE.Api.get("/api/modules?force=1", {timeout: 30000});
    button.disabled = false;
    if (document.activeElement === document.body) button.focus();
    button.textContent = "Search again";
    await this.refresh();
    if (!result.ok) this.status.warn("The search did not finish. Try again.");
  }

  async refresh() {
    if (this.busy) return;
    this.busy = true;
    window.clearTimeout(this.timer);
    try {
      const who = await MICE.Api.get("/api/whoami", {timeout: 8000});
      if (who.ok && who.data && who.data.authed === false) {
        this.$("login-card").hidden = false;
        this.$("empty").hidden = true;
        this.$("body").hidden = true;
        this.drawn = "";
        this.status.warn("Sign in to view the technician page.");
        return;
      }
      const result = await MICE.Api.get("/api/tech-room", {timeout: 12000});
      const signedOut = result.status === 401;
      this.$("login-card").hidden = !signedOut;
      if (signedOut) {
        this.$("empty").hidden = true;
        this.$("body").hidden = true;
        this.drawn = "";
        this.status.warn("Sign in to view the technician page.");
      } else if (!result.ok || !Array.isArray(result.data.boards)) {
        this.$("empty").hidden = !!this.drawn;
        if (!this.drawn) this.$("body").hidden = true;
        this.status.stale(this.drawn ? "Showing the last update. Trying again soon." :
          "Could not load the technician page. Trying again soon.");
      } else {
        this.$("empty").hidden = true;
        this.$("body").hidden = false;
        this.status.show("ready", "");
        this.render(result.data);
        if (result.data.failed.length) this.status.warn("Some parts could not be read.");
      }
    } finally {
      this.busy = false;
      this.timer = window.setTimeout(() => this.refresh(), 10000);
    }
  }

  begin() {
    MICELogin.mount(this.$("login"));
    document.addEventListener("mice-login", () => this.refresh());
    document.addEventListener("mice-auth", e => {
      if (e.detail && e.detail.authed && !this.drawn) this.refresh();
    });
    this.$("search").onclick = () => this.search();
    this.$("retry").onclick = () => this.refresh();
    this.refresh();
  }
}

new TechRoomPage().begin();
