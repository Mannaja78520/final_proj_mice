// The "Test 100 times" tab: asks the hub for one simulated prize try at a time and draws it.
(function () {
  const KINDS = {
    win: ["🎁", "Won, prize comes out"],
    score_low: ["📉", "Score too low"],
    no_prize: ["🚫", "Landed on no prize"],
    repeat: ["🔁", "Same win sent twice"],
    other_machine: ["↪️", "First machine empty, next one gives"],
    all_empty: ["📭", "Every machine empty"],
    event_closed: ["🔒", "Event is closed"],
    person_limit: ["🙅", "Guest already had theirs"],
    offline: ["🔌", "Machines not connected"],
    jam: ["⚠️", "Machine jammed"]
  };
  const GOT = {
    given: "Prize came out", no_prize: "No prize, nothing sent", repeat: "Given once, second one ignored",
    out: "Out of stock, nothing sent", closed: "Refused, event closed", limit: "Refused, guest at the limit",
    offline: "Refused, no machine answered", jam: "Command sent, machine reported a jam"
  };
  const $ = id => document.getElementById(id);
  let run, seed, n, pass, running = false, busy = false, gen = 0;

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function fresh() {
    gen++; running = false;
    seed = String(Date.now()); run = "run-" + seed; n = 0; pass = 0;
    $("trGrid").replaceChildren(...Array.from({length: 100}, () => el("i")));
    $("trT").tBodies[0].replaceChildren();
    draw();
    $("trStat").textContent = "Press Next try or Run all 100 to start.";
  }
  function draw() {
    $("trDone").textContent = n; $("trPass").textContent = pass; $("trFail").textContent = n - pass;
    $("trPause").hidden = !running;
    $("trStep").disabled = $("trAll").disabled = running || n >= 100;
  }
  function show(r) {
    const k = KINDS[r.kind] || ["?", r.kind], cell = $("trGrid").children[r.i - 1];
    cell.textContent = k[0];
    cell.className = r.pass ? "ok" : "bad";
    cell.title = "#" + r.i;
    const tr = el("tr"), sit = el("td"), cmd = el("td");
    sit.append(el("span", k[0] + " "), el("span", k[1]));
    if (r.sent.length) r.sent.forEach(s => {
      const line = el("div");
      line.append(el("code", "#" + s.machine + "  " + s.command + "  →  " + s.reply));
      cmd.append(line);
    }); else cmd.append(el("span", "nothing sent"));
    tr.append(el("td", r.i), sit, el("td", r.game + " · " + r.result), cmd,
              el("td", GOT[r.got] || r.got), el("td", r.pass ? "✅" : "❌"));
    $("trT").tBodies[0].prepend(tr);
  }
  async function step() {
    if (busy || n >= 100) return false;
    busy = true;
    const mine = gen;
    try {
      const res = await fetch("/api/gacha/trial", {method: "POST",
        headers: {"Content-Type": "application/json"}, body: JSON.stringify({run, seed, i: n})});
      const a = await res.json().catch(() => ({}));
      if (mine !== gen) return false;
      if (!res.ok || !a.ok) throw new Error(res.status);
      n++; if (a.trial.pass) pass++;
      show(a.trial);
      $("trStat").textContent = n >= 100 ? "All 100 tries are done. The results are saved on this computer." : "";
      return true;
    } catch (e) {
      running = false;
      $("trStat").textContent = "That try did not run. Check that you are signed in and the hub is open, then try again.";
      return false;
    } finally { busy = false; draw(); }
  }
  async function all() {
    running = true; draw();
    const mine = gen;
    while (running && mine === gen && n < 100) {
      if (!await step()) break;
      const ms = +$("trSpeed").value;
      if (ms) await new Promise(go => setTimeout(go, ms));
    }
    running = false; draw();
  }
  $("trLegend").replaceChildren(...Object.values(KINDS).map(k => {
    const s = el("span"); s.append(el("span", k[0] + " "), el("span", k[1])); return s;
  }));
  $("trStep").onclick = step;
  $("trAll").onclick = all;
  $("trPause").onclick = () => { running = false; draw(); };
  $("trNew").onclick = fresh;
  fresh();
})();
