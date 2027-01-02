/* The system map page: draws apps/room/map.json (built by tools/system_map.py). */
"use strict";

class SystemMapPage {
  constructor() {
    this.$ = id => document.getElementById("map-" + id);
    this.status = new MICE.Status("map-status");
    this.data = null;
  }

  el(tag, words, className) {
    const element = document.createElement(tag);
    element.textContent = words || "";
    if (className) element.className = className;
    return element;
  }

  svg(tag, attrs, words) {
    const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const key in attrs) element.setAttribute(key, attrs[key]);
    if (words) element.textContent = words;
    return element;
  }

  node(id) { return this.data.nodes.find(n => n.id === id); }

  // the Hub sits in the middle, everything else on a ring around it
  places() {
    const ring = this.data.nodes.filter(n => n.id !== "hub");
    const at = {hub: [450, 300]};
    ring.forEach((n, i) => {
      const turn = 2 * Math.PI * i / ring.length - Math.PI / 2;
      at[n.id] = [450 + 370 * Math.cos(turn), 300 + 245 * Math.sin(turn)];
    });
    return at;
  }

  draw(chosen) {
    const at = this.places();
    const near = new Set([chosen]);
    const lines = this.data.links.map(l => {
      const on = l.from === chosen || l.to === chosen;
      if (on) near.add(l.from).add(l.to);
      return this.svg("line", {x1: at[l.from][0], y1: at[l.from][1], x2: at[l.to][0], y2: at[l.to][1],
                               class: on ? "on" : ""});
    });
    const dots = this.data.nodes.map(n => {
      const [x, y] = at[n.id];
      const a = this.svg("a", {href: "#" + n.id,
                               class: n.id === chosen ? "chosen" : chosen && !near.has(n.id) ? "far" : ""});
      a.append(this.svg("circle", {cx: x, cy: y, r: 24}),
               this.svg("text", {x: x, y: y + 7, class: "icon", "aria-hidden": "true"}, n.icon || "•"),
               this.svg("text", {x: x, y: y + 44}, n.name.length > 22 ? n.name.slice(0, 21) + "…" : n.name),
               this.svg("title", {}, n.name));
      return a;
    });
    // redrawing removes the focused link: give the keyboard its place back
    const ring = this.$("ring"), held = ring.contains(document.activeElement) && document.activeElement.getAttribute("href");
    ring.replaceChildren(...lines, ...dots);
    const kept = held && ring.querySelector('a[href="' + held + '"]');
    if (kept) kept.focus();
  }

  list(title, rows, className) {
    const box = this.el("div", "", className);
    if (!rows.length) return box;
    box.append(this.el("h3", title));
    const ul = this.el("ul", "", "room-list");
    for (const row of rows) {
      const li = this.el("li");
      li.append(...row);
      ul.append(li);
    }
    box.append(ul);
    return box;
  }

  goto(id) {
    const a = this.el("a", this.node(id).name, "btn");
    a.href = "#" + id;
    return a;
  }

  // keep translated prose as spans (MICE-lang skips <code>) and reserve <code> for commands/paths
  openRow(text) {
    const p = this.el("p");
    for (const part of String(text).split(/(`[^`]+`)/)) {
      if (!part) continue;
      if (part.startsWith("`") && part.endsWith("`")) {
        p.append(this.el("code", part.slice(1, -1)));
      } else {
        const m = part.match(/^(\s*)([\s\S]*?)(\s*)$/);
        if (m[1]) p.append(m[1]);
        if (m[2]) p.append(this.el("span", m[2]));
        if (m[3]) p.append(m[3]);
      }
    }
    return [p];
  }

  detail(n) {
    const box = this.$("one");
    const inDetail = box.contains(document.activeElement);
    const together = new Map(), uses = [], usedBy = [];
    for (const l of this.data.links) {
      if (l.from !== n.id && l.to !== n.id) continue;
      const other = l.from === n.id ? l.to : l.from;
      // two parts can be linked both ways: one row, with what they do together
      together.set(other, together.get(other) || l.does);
      // a pair from config/room.json alone says nothing about who calls whom
      if (l.apis.length || !l.does)
        (l.from === n.id ? uses : usedBy).push([this.goto(other), this.el("code", l.apis.join("  "))]);
    }
    const heading = this.el("h2", n.name);
    heading.tabIndex = -1;
    box.replaceChildren(heading, this.el("p", n.says),
                        this.list("Works with", [...together].map(([id, does]) => [this.goto(id), this.el("span", does)])),
                        this.list("It calls", uses, "tech"),
                        this.list("A change here can affect", usedBy, "tech"),
                        this.list("If it does not open, check", n.open.map(w => this.openRow(w)), "tech"));
    if (n.folder) {
      const where = this.el("p", "", "tech mini");
      where.append(this.el("span", "Folder:"), " ", this.el("code", n.folder));
      box.append(where);
    }
    box.hidden = false;
    if (inDetail) heading.focus();
  }

  show() {
    const chosen = this.node(location.hash.slice(1));
    this.draw(chosen ? chosen.id : "");
    for (const a of this.$("parts").children)
      a.toggleAttribute("aria-current", !!chosen && a.hash === "#" + chosen.id);
    if (chosen) this.detail(chosen);
    else this.$("one").hidden = true;
  }

  async start() {
    this.status.loading("Loading the map…");
    try {
      const answer = await fetch("/app/room/map.json", {cache: "no-store"});
      if (!answer.ok) throw new Error("HTTP " + answer.status);
      this.data = await answer.json();
    } catch (e) {
      this.status.error("The map could not be loaded. Reload the page to try again.", e.message);
      return;
    }
    if (!this.data.nodes.length) {
      this.status.empty("The map has no parts yet.");
      return;
    }
    // the same line turns into the hint, so nothing under it jumps
    this.status.ready("Choose a part to see what it does and what it works with.");
    this.$("parts").replaceChildren(...this.data.nodes.map(n => {
      const a = this.goto(n.id);
      a.prepend((n.icon || "•") + " ");
      return a;
    }));
    window.addEventListener("hashchange", () => this.show());
    this.show();
  }
}

new SystemMapPage().start();
