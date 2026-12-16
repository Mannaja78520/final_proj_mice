// The "Test my games" tab: one press sets the games up and sends one win from each to a prize machine.
(function () {
  const GAMES = [
    {game: "wheel", icon: "🎡", label: "Lucky wheel"},
    {game: "claw", icon: "🕹️", label: "Claw"},
    {game: "memory", icon: "🃏", label: "Memory cards", result: "won"},
    {game: "quiz", icon: "❓", label: "Quiz", min: "60%"}
  ];
  const WHY = {
    "no machine": "No machine answered. Check that it is on and connected.",
    "out everywhere": "The machine says it is empty. Put prizes in and set its count.",
    "busy": "The machine is still turning. Wait a moment and test again.",
    "event closed": "The event is closed. Open it under Give a prize.",
    "person limit reached": "A rule says this person had enough.",
    "item used up for this event": "A rule says this kind is used up for this event.",
    "no prize for this result": "No row under Games and Voice gives a prize for this game."
  };
  const $ = id => document.getElementById(id);
  const wait = ms => new Promise(go => setTimeout(go, ms));
  const rows = {};
  let S = null, found = [], busy = false, pending = null;

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function say(text) { $("gtStat").textContent = text; }
  function show(game, text, ok, extra) {
    const r = rows[game];
    r.box.className = "gt-row" + (ok ? " ok" : "");
    r.out.replaceChildren(el("span", text));
    if (extra) r.out.append(" ", el("code", extra));
  }
  function lock(on) {
    busy = on;
    document.querySelectorAll('.card[data-tab="gametest"] button, #gtMachine').forEach(b => { b.disabled = on; });
  }
  async function read() {
    const a = await MICE.Api.get("/api/gacha", {timeout: 15000});
    if (!a.ok) throw new Error();
    return (S = a.data);
  }
  function fillMachines() {
    const sel = $("gtMachine"), keep = sel.value, opts = [];
    const add = (value, text) => { const o = el("option", text); o.value = value; opts.push(o); };
    (S.machines || []).forEach(m => add("id:" + m.id, m.label || m.id));
    const taken = (S.machines || []).map(m => String(m.module || m.id).toLowerCase());
    found.filter(n => !taken.includes(n.toLowerCase())).forEach(n => add("new:" + n, n));
    if (!opts.length) add("", "No prize machine found yet");
    sel.replaceChildren(...opts);
    if (opts.some(o => o.value === keep)) sel.value = keep;
  }
  async function find() {
    lock(true);
    say("Looking for prize machines…");
    try {
      await read();
      const a = await MICE.Api.get("/api/modules?force=1", {timeout: 30000});
      found = a.ok ? (a.data.modules || []).filter(m => /gacha/i.test(m.type || "") && m.name).map(m => String(m.name)) : [];
      fillMachines();
      say($("gtMachine").value ? "" : "No prize machine found. Switch it on, plug it in or join the same WiFi, then press Look for machines.");
    } catch (e) { say("The hub did not answer. Check that you are signed in, then try again."); }
    lock(false);
  }
  async function post(path, body) {
    const a = await MICE.Api.post(path, body);
    if (!a.ok || (a.data && a.data.ok === false)) throw new Error();
    return a;
  }
  async function setUp() {
    await read();
    const pick = $("gtMachine").value;
    if (!pick) { say("Choose a prize machine first. Press Look for machines."); return null; }
    const clean = m => { const c = Object.assign({}, m); delete c.live; delete c.at; return c; };
    const machines = (S.machines || []).map(clean);
    const name = pick.slice(pick.indexOf(":") + 1);
    let m = pick.startsWith("id:") ? machines.find(x => x.id === name) : null;
    let changed = false;
    if (!m) { m = {id: name, module: name, label: name, item: ""}; machines.push(m); changed = true; }
    if (!m.item) { m.item = "prize"; changed = true; }
    const items = Object.assign({}, S.items || {});
    const change = {};
    if (!items[m.item]) { items[m.item] = {label: "Prize"}; change.items = items; }
    if (changed) change.machines = machines;
    const games = (S.games || []).slice();
    GAMES.forEach(g => {
      if (games.some(r => String(r.game || "").toLowerCase() === g.game)) return;
      const r = {game: g.game, item: m.item, machine: m.id};
      if (g.min) r.min = g.min;
      games.push(r);
      change.games = games;
    });
    if (Object.keys(change).length) await post("/api/gacha/config", change);
    if (S.event && S.event.open === false) await post("/api/gacha/event", {open: true});
    await read();
    fillMachines();
    $("gtMachine").value = "id:" + m.id;
    if (window.gachaApp) window.gachaApp.load();
    return m;
  }
  function win(g) {
    const rule = (S.games || []).find(r => r.item && (!r.game || String(r.game).toLowerCase() === g.game)) || {};
    const min = String(rule.min || "");
    if (rule.result) return {result: String(rule.result).split("|")[0]};
    if (min.endsWith("%")) return {result: "100", total: 100};
    if (min) return {result: min, total: +min};
    return {result: g.result || "test prize"};
  }
  async function fell(machine, seq) {
    for (let k = 0; k < 30; k++) {
      const a = await MICE.Api.get("/api/gacha/log?limit=40");
      const hit = a.ok && (a.data.rows || []).filter(r => r.machine === machine && String(r.seq) === String(seq) &&
                  ["dispense", "done", "jam"].includes(r.kind)).pop();
      if (hit && hit.kind !== "dispense") return hit.kind;
      await wait(1000);
    }
    return "";
  }
  async function one(g) {
    show(g.game, "Sending a win…");
    const body = Object.assign({game: g.game, person: "test " + g.game + " " + Date.now(),
                                ref: "test-" + Date.now(), play_only: false}, win(g));
    const a = await MICE.Api.post("/api/gacha/game", body, {timeout: 40000});
    const d = a.data || {};
    if (!a.ok || !d.ok || !d.machine) {
      show(g.game, "❌ " + (WHY[d.reason] ? "" : "Nothing came out."), false, WHY[d.reason] ? "" : d.reason);
      if (WHY[d.reason]) rows[g.game].out.replaceChildren(el("span", "❌"), " ", el("span", WHY[d.reason]));
      return false;
    }
    show(g.game, "Command sent. Waiting for the prize to fall…", false, "GDISPENSE → " + (d.label || d.machine));
    const end = await fell(d.machine, d.seq);
    if (end === "done") { show(g.game, "✅ Prize came out", true, d.label || d.machine); return true; }
    show(g.game, end === "jam" ? "❌ The machine says the prize did not fall. Look inside it." : "❌ The command went, but the machine never said the prize fell.", false, d.label || d.machine);
    return false;
  }
  async function run(games, withSetup) {
    lock(true);
    try {
      if (withSetup && !await setUp()) return;
      if (!withSetup) await read();
      let ok = 0;
      for (let i = 0; i < games.length; i++) {
        say("Testing…");
        if (await one(games[i])) ok++;
      }
      say(ok === games.length ? "All tests passed." : "Some tests did not pass. Read the lines below.");
    } catch (e) { say("The hub did not answer. Check that you are signed in, then try again."); }
    finally { lock(false); }
  }
  function ask(games, withSetup) {
    pending = () => run(games, withSetup);
    $("gtAsk").hidden = false;
    $("gtAsk").scrollIntoView({block: "nearest"});
  }
  $("gtList").replaceChildren(...GAMES.map(g => {
    const box = el("div", null, "gt-row"), out = el("span", null, "out"), b = el("button", "Test this game");
    b.onclick = () => ask([g], false);
    box.append(el("span", g.icon), el("b", g.label), b, out);
    rows[g.game] = {box, out};
    return box;
  }));
  $("gtFind").onclick = find;
  $("gtAll").onclick = () => ask(GAMES, true);
  $("gtSetup").onclick = async () => {
    lock(true);
    try { if (await setUp()) say("The games are set up."); }
    catch (e) { say("The hub did not answer. Check that you are signed in, then try again."); }
    lock(false);
  };
  $("gtYes").onclick = () => { $("gtAsk").hidden = true; if (pending && !busy) pending(); };
  $("gtNo").onclick = () => { $("gtAsk").hidden = true; pending = null; };
  fillMachinesSoon();
  function fillMachinesSoon() {
    read().then(fillMachines, () => { S = {}; fillMachines(); });
  }
  document.addEventListener("click", e => {
    if (!busy && e.target.closest && e.target.closest('[data-t="gametest"]')) fillMachinesSoon();
  });
})();
