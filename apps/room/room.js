/* The command room page: draws GET /api/room, again every 10 seconds. */
"use strict";

class CommandRoomPage {
  constructor() {
    this.$ = id => document.getElementById("room-" + id);
    this.status = new MICE.Status("room-status");
    this.drawn = "";
    this.starting = new Set();
    this.timer = 0;
  }

  el(tag, words, className) {
    const element = document.createElement(tag);
    element.textContent = words || "";
    if (className) element.className = className;
    return element;
  }

  link(path, words) {
    const a = this.el("a", words, "btn");
    a.href = path;
    return a;
  }

  card(app) {
    const states = {ready: ["On", "state-ok"], off: ["Off", "state-stale"],
                    starting: ["Starting", "state-warn"], unknown: ["Not known", "state-warn"]};
    const [words, style] = states[app.state] || states.unknown;
    const card = this.el("article", "", "card");
    card.dataset.app = app.id;
    const head = this.el("div", "", "room-head");
    head.append(this.el("h3", app.name), this.el("span", words, "room-state " + style));
    card.appendChild(head);
    if (app.numbers.length) {
      const list = this.el("dl");
      for (const n of app.numbers)
        list.append(this.el("dt", n.label), this.el("dd", String(n.value)));
      card.appendChild(list);
    }
    const acts = this.el("div", "", "room-acts");
    if (app.path) acts.appendChild(this.link(app.path, "Open"));
    if (app.start) {
      const busy = this.starting.has(app.start);
      const button = this.el("button", busy ? "Starting…" : "Start");
      button.disabled = busy;
      button.onclick = () => this.start(app.start);
      acts.appendChild(button);
    }
    if (acts.children.length) card.appendChild(acts);
    return card;
  }

  problem(item) {
    const row = this.el("li");
    const words = this.el("p");
    words.append(this.el("strong", item.name), " — ", this.el("span", item.says));
    row.appendChild(words);
    if (item.path) row.appendChild(this.link(item.path, "Open"));
    return row;
  }

  pair(item) {
    const row = this.el("li");
    const words = this.el("p");
    words.append(this.el("strong", item.a), " + ", this.el("strong", item.b), this.el("br"),
                 this.el("span", item.does));
    row.appendChild(words);
    if (!item.off.length) {
      row.appendChild(this.el("span", "Both are on", "room-state state-ok"));
    } else {
      const need = this.el("span", "", "mini");
      need.append(this.el("span", "Not on yet:"), " ", this.el("span", item.off.join(", ")));
      row.appendChild(need);
    }
    return row;
  }

  // one line of "right now": what happens, then small facts about it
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

  who(name) {
    return this.el("strong", name || "Name not known");
  }

  nowGroups(now) {
    const groups = [
      ["Questions answered", (now.voice || []).map(v => this.row(
        [this.who(v.who), this.el("span", "“" + v.asked + "”", "room-line"),
         this.el("span", "→ " + v.said, "room-line")],
        [["From", v.where || "This PC"], ["At", v.at]]))],
      ["In front of the camera", (now.cameras || []).map(c => this.row(
        [this.who(c.who.join(", "))],
        [["Camera", c.where], ["Faces not known", c.unknown ? String(c.unknown) : ""]]))],
      ["Shows playing", (now.shows || []).map(s => this.row(
        [this.el("strong", s.what || "Show")], [["Module", s.where]]))],
      ["Latest prizes", (now.prizes || []).map(p => this.row(
        [this.who(p.who), this.el("span", p.item, "room-line")],
        [["Machine", p.where], ["At", p.at]]))],
      ["AI at work", (now.ai || []).map(a => this.row(
        [this.el("strong", a.who || "AI"), this.el("span", a.what, "room-line"),
         this.el("span", a.doing, "room-line mini tech")], []))],
    ];
    const nodes = [];
    for (const [title, rows] of groups) {
      if (!rows.length) continue;
      const list = this.el("ul", "", "room-list");
      list.append(...rows);
      const group = this.el("div");
      group.append(this.el("h3", title), list);
      nodes.push(group);
    }
    if (!nodes.length) nodes.push(this.el("p", "Nothing is happening right now.", "mini"));
    return nodes;
  }

  render(data) {
    // redraw only on a change: a button must not move under a finger
    const next = JSON.stringify([data.apps, data.problems, data.pairs, data.now, [...this.starting]]);
    if (next === this.drawn) return;
    this.drawn = next;
    this.$("apps").replaceChildren(...data.apps.map(a => this.card(a)));
    this.$("problems").replaceChildren(...data.problems.map(p => this.problem(p)));
    this.$("now").replaceChildren(...this.nowGroups(data.now || {}));
    this.$("pairs").replaceChildren(...data.pairs.map(p => this.pair(p)));
    this.$("attention").hidden = !data.problems.length;
    this.$("together").hidden = !data.pairs.length;
  }

  async start(pid) {
    this.starting.add(pid);
    this.render(this.data);
    const result = await MICE.Api.post("/api/partners/start?id=" + encodeURIComponent(pid), {}, {timeout: 15000});
    if (!result.ok) {
      this.starting.delete(pid);
      this.render(this.data);
      this.status.warn("Could not start it. Open the app to see why.");
      return;
    }
    // a program can take a minute; after that the button comes back
    window.setTimeout(() => this.starting.delete(pid), 60000);
    this.refresh();
  }

  async refresh() {
    if (this.loading) return;
    this.loading = true;
    window.clearTimeout(this.timer);
    try {
      const who = await MICE.Api.get("/api/whoami", {timeout: 8000});
      if (who.ok && who.data && who.data.authed === false) {
        this.$("loading").hidden = true;
        this.$("login-card").hidden = false;
        this.$("empty").hidden = true;
        this.$("body").hidden = true;
        this.drawn = "";
        this.status.warn("Sign in to view the command room.");
        this.timer = window.setTimeout(() => this.refresh(), 10000);
        return;
      }
      const result = await MICE.Api.get("/api/room", {timeout: 12000});
      const signedOut = result.status === 401;
      this.$("loading").hidden = true;
      this.$("login-card").hidden = !signedOut;
      if (signedOut) {
        this.$("empty").hidden = true;
        this.$("body").hidden = true;
        this.drawn = "";
        this.status.warn("Sign in to view the command room.");
      } else if (!result.ok || !Array.isArray(result.data.apps)) {
        if (!this.drawn) {
          this.$("body").hidden = true;
          this.$("empty").hidden = false;
          this.$("empty-title").textContent = "Could not load the command room";
          this.$("empty-body").textContent = "The Hub did not answer in time. Check that it is running, then try again.";
        }
        this.status.stale(this.drawn ? "Showing the last update. Trying again soon." :
          "Could not load the command room. Trying again soon.");
      } else {
        this.data = result.data;
        for (const app of this.data.apps)
          if (app.state === "ready") this.starting.delete(app.id);
        if (this.data.apps.length) {
          this.$("empty").hidden = true;
          this.$("body").hidden = false;
          this.status.show("ready", "");
          this.render(this.data);
        } else {
          this.$("body").hidden = true;
          this.$("empty").hidden = false;
          this.$("empty-title").textContent = "No apps found yet";
          this.$("empty-body").textContent = "There are no apps installed on this PC right now. Check again after installing an app.";
          this.status.show("empty", "No apps are installed on this PC.");
        }
      }
    } finally {
      this.loading = false;
    }
    this.timer = window.setTimeout(() => this.refresh(), 10000);
  }

  begin() {
    MICELogin.mount(this.$("login"));
    document.addEventListener("mice-login", () => this.refresh());
    document.addEventListener("mice-auth", e => {
      if (e.detail && e.detail.authed && !this.drawn) this.refresh();
    });
    if (this.$("retry")) this.$("retry").onclick = () => this.refresh();
    this.refresh();
  }
}

new CommandRoomPage().begin();
