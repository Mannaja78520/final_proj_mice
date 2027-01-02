"use strict";

class AiWorkPage {
  constructor() {
    this.list = document.getElementById("task-list");
    this.status = new MICE.Status("task-status");
    this.loadingBox = document.getElementById("task-loading");
    this.signIn = document.getElementById("task-login");
    this.signInTitle = document.getElementById("task-login-title");
    this.signInBody = document.getElementById("task-login-body");
    this.emptyBox = document.getElementById("task-empty");
    this.emptyTitle = document.getElementById("task-empty-title");
    this.emptyBody = document.getElementById("task-empty-body");
    this.retryBtn = document.getElementById("task-retry");
    this.tasks = [];
    this.revision = "";
  }

  text(tag, words, className) {
    const element = document.createElement(tag);
    element.textContent = words;
    if (className) element.className = className;
    return element;
  }

  age(seconds, format) {
    const minutes = Math.max(0, Math.floor((Date.now() / 1000 - seconds) / 60));
    if (minutes < 1) return "Just now";
    if (minutes < 60) return format.format(-minutes, "minute");
    if (minutes < 1440) return format.format(-Math.floor(minutes / 60), "hour");
    return format.format(-Math.floor(minutes / 1440), "day");
  }

  card(task, age) {
    const labels = {working: "In progress", done: "Finished", blocked: "Waiting", stale: "No recent update"};
    const styles = {working: "state-ok", done: "state-ok", blocked: "state-warn", stale: "state-stale"};
    const card = this.text("article", "", "card");
    if (card.dataset) card.dataset.state = task.state;
    const heading = this.text("div", "", "task-line");
    heading.append(this.text("h2", task.name || "Untitled task"),
                   this.text("span", labels[task.state], styles[task.state]));
    const detail = this.text("p", "", "task-line mini");
    detail.append(this.text("span", task.agent || "AI not recorded"), this.text("span", age));
    if (task.model) detail.appendChild(this.text("span", task.model, "tech"));
    card.append(heading, detail, this.text("p", task.activity || "No activity recorded."));
    if (task.branch || task.commit) {
      const source = this.text("p", "", "tech mini");
      if (task.branch) source.append(this.text("span", "Branch"), " ", this.text("code", task.branch));
      if (task.branch && task.commit) source.append(" · ");
      if (task.commit) source.append(this.text("span", "Last commit"), " ", this.text("code", task.commit));
      card.appendChild(source);
    }
    return card;
  }

  render() {
    // MICE-lang.js may load after the first list: the person's pick is already stored
    let selected = "th";
    try { selected = window.MICELang ? window.MICELang.current() : (localStorage.getItem("MICE.lang") || localStorage.getItem("mice.lang")) || "th"; } catch (e) { /* private mode */ }
    const ageFormat = new Intl.RelativeTimeFormat(selected === "off" ? "en" : selected);
    const ages = this.tasks.map(task => this.age(task.updated, ageFormat));
    const revision = JSON.stringify([this.tasks, ages]);
    if (revision === this.revision) return;
    this.revision = revision;
    this.list.replaceChildren(...this.tasks.map((task, i) => this.card(task, ages[i])));
  }

  showGate(title, body, statusWords) {
    this.tasks = [];
    if (this.loadingBox) this.loadingBox.hidden = true;
    this.signIn.hidden = false;
    if (this.emptyBox) this.emptyBox.hidden = true;
    if (this.signInTitle) this.signInTitle.textContent = title;
    if (this.signInBody) this.signInBody.textContent = body;
    this.status.warn(statusWords);
  }

  showEmpty(title, body, statusWords) {
    if (this.loadingBox) this.loadingBox.hidden = true;
    if (this.emptyBox) this.emptyBox.hidden = false;
    if (this.emptyTitle) this.emptyTitle.textContent = title;
    if (this.emptyBody) this.emptyBody.textContent = body;
    this.status.show("empty", statusWords);
  }

  async refresh() {
    const who = await MICE.Api.get("/api/whoami", {timeout: 8000});
    if (who.ok && who.data && who.data.authed === false) {
      this.showGate(
        "Sign in to see AI work",
        "This page shows what the AI assistants are working on right now and what they finished. Sign in on the Hub to open it.",
        "Sign in to view AI work."
      );
      this.render();
      return;
    }
    const result = await MICE.Api.get("/api/ai-status", {timeout: 12000});
    const signedOut = result.status === 401;
    const forbidden = result.status === 403;
    if (signedOut || forbidden) {
      this.showGate(
        signedOut ? "Sign in to see AI work" : "Administrator access needed",
        signedOut
          ? "This page shows what the AI assistants are working on right now and what they finished. Sign in on the Hub to open it."
          : "Only Hub administrators can view AI work right now. Ask an administrator if you need access.",
        signedOut ? "Sign in to view AI work." : "Ask a Hub administrator to view AI work."
      );
    } else if (!result.ok || !Array.isArray(result.data.tasks)) {
      this.signIn.hidden = true;
      if (this.emptyBox && !this.tasks.length) {
        this.showEmpty(
          "Could not load AI work",
          "The Hub did not send the AI task list. Check that the Hub is running, then try again.",
          "Could not load AI work. Trying again soon."
        );
      } else {
        this.status.stale(this.tasks.length ? "Showing the last update. Trying again soon." :
          "Could not load AI work. Trying again soon.");
      }
    } else {
      this.signIn.hidden = true;
      this.tasks = result.data.tasks;
      if (this.tasks.length) {
        if (this.loadingBox) this.loadingBox.hidden = true;
        if (this.emptyBox) this.emptyBox.hidden = true;
        this.status.show("ready", "");
      } else if (result.data.available) {
        this.showEmpty(
          "No AI tasks yet",
          "There are no active or recent AI tasks to show here yet. Check again after work starts.",
          "There are no AI tasks yet."
        );
      } else {
        this.showEmpty(
          "Task files are unavailable",
          "This Hub does not have AI task files set up yet. Open the Hub or check again later.",
          "Task files are unavailable on this Hub."
        );
      }
    }
    this.render();
  }

  async start() {
    if (this.retryBtn && !this.retryBound) {
      this.retryBound = true;
      this.retryBtn.onclick = () => this.refresh();
    }
    try {
      await this.refresh();
    } finally {
      window.setTimeout(() => this.start(), 15000);
    }
  }
}

new AiWorkPage().start();
