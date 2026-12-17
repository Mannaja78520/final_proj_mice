/* Export / import buttons for the tables a person edits by hand (out: CSV, .xlsx; in: CSV, TSV, .xlsx, .ods).
   A page puts <div data-mice-table="<table id>"></div> where the buttons belong; this file
   fills it in. The work itself is on the hub: main_python/table_io.py + hub_api_tables.py.
   Nothing is saved until the person has seen what will change and pressed Import these changes.
   Every label is its own text node, so MICE-lang.js translates it by the English text.
   Plain ES2015 on purpose: Chrome 75 (Android TV) loads the voice page. */
(function () {
  "use strict";
  var CSS = [
    ".mtbl{display:flex;flex-direction:column;gap:8px;margin-top:8px;min-width:0}",
    ".mtbl-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".mtbl-row button{font-size:13px}",
    ".mtbl-box{border:1px solid var(--line);border-radius:var(--r-sm);padding:12px;",
    "  display:flex;flex-direction:column;gap:8px;min-width:0;overflow-wrap:anywhere}",
    ".mtbl-box[hidden]{display:none}",
    ".mtbl-list{max-height:260px;overflow:auto;display:flex;flex-direction:column;gap:4px;font-size:13px}",
    ".mtbl-err{color:var(--err)}",
    ".mtbl-old{text-decoration:line-through;color:var(--mut)}",
    ".mtbl-say{font-size:13px;min-height:16px}",
    ".mtbl-say[data-bad]{color:var(--err)}",
    "@media (pointer:coarse){.mtbl-row button{min-height:36px}}"
  ].join("\n");

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function button(text, fn, cls) {
    var b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  }
  function post(path, body) {
    return fetch(path, {method: "POST", cache: "no-store", credentials: "same-origin",
                        headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)})
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          return {ok: r.ok && d.ok !== false, status: r.status, data: d};
        });
      }, function () { return {ok: false, status: 0, data: {}}; });
  }
  function why(a) {
    if (a.status === 0) return "cannot reach the hub - is it still running?";
    if (a.status === 401) return "Log in first, then try again.";
    return a.data.error || "the hub said no (" + a.status + ")";
  }
  function base64(buf) {
    var bytes = new Uint8Array(buf), s = "", i;
    for (i = 0; i < bytes.length; i += 0x8000)
      s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(s);
  }

  function mount(host) {
    var id = host.getAttribute("data-mice-table");
    var root = el("div", "mtbl"), row = el("div", "mtbl-row");
    var say = el("div", "mtbl-say"), box = el("div", "mtbl-box");
    var pick = el("input");
    say.setAttribute("aria-live", "polite");
    box.hidden = true;
    pick.type = "file";
    pick.accept = ".csv,.tsv,.txt,.xlsx,.ods,text/csv,text/tab-separated-values";
    pick.hidden = true;

    function tell(text, bad) {
      say.textContent = text || "";
      if (bad) say.setAttribute("data-bad", ""); else say.removeAttribute("data-bad");
    }
    function save(fmt) {
      tell("Preparing the file...");
      fetch("/api/tables/export?table=" + encodeURIComponent(id) + "&fmt=" + fmt,
            {cache: "no-store", credentials: "same-origin"}).then(function (r) {
        if (!r.ok) {
          return r.json().catch(function () { return {}; }).then(function (d) {
            tell(why({status: r.status, data: d}), true);
          });
        }
        return r.blob().then(function (blob) {
          var a = el("a"), url = URL.createObjectURL(blob);
          a.href = url; a.download = id + "." + fmt;
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(url); }, 5000);
          tell("");
        });
      }, function () { tell(why({status: 0, data: {}}), true); });
    }
    function done(message) {
      try { sessionStorage.setItem("MICE.tables." + id, message); } catch (e) { /* private mode */ }
      location.reload();
    }
    function close() { box.hidden = true; box.textContent = ""; pick.value = ""; }

    function line(label, value) {
      var p = el("div");
      p.appendChild(el("span", "", label));
      p.appendChild(document.createTextNode(" "));
      p.appendChild(el("b", "", value));
      return p;
    }
    function show(file, data, p) {
      var d = p.diff || {}, list = el("div", "mtbl-list"), errors = p.errors || [];
      var added = d.added || [], changed = d.changed || [], removed = d.removed || [];
      box.textContent = "";
      box.appendChild(line("File:", file));
      if (errors.length) {
        box.appendChild(el("div", "mtbl-err", "This file cannot be imported yet. Fix these rows and choose the file again."));
        errors.forEach(function (e) {
          var li = line("Row", e.row ? String(e.row) : "-");
          li.className = "mtbl-err";
          li.appendChild(document.createTextNode(": "));
          li.appendChild(el("span", "", e.error));
          list.appendChild(li);
        });
      } else {
        box.appendChild(line("New rows:", String(added.length)));
        box.appendChild(line("Changed rows:", String(changed.length)));
        box.appendChild(line("Removed rows:", String(removed.length)));
        box.appendChild(line("Unchanged rows:", String(typeof d.same === "number" ? d.same : (d.same || []).length)));
        added.forEach(function (r) { list.appendChild(line("New:", r.name)); });
        removed.forEach(function (r) { list.appendChild(line("Removed:", r.name || r)); });
        changed.forEach(function (r) {
          (r.fields || []).forEach(function (f) {
            var li = line("Changed:", r.name);
            li.appendChild(document.createTextNode(" · " + f.column + ": "));
            li.appendChild(el("span", "mtbl-old", f.old));
            li.appendChild(document.createTextNode(" → "));
            li.appendChild(el("span", "", f["new"]));
            list.appendChild(li);
          });
        });
      }
      (p.notes || []).forEach(function (n) { list.appendChild(el("div", "", n)); });
      if (list.firstChild) box.appendChild(list);
      var acts = el("div", "mtbl-row");
      var nothing = !errors.length && !added.length && !changed.length && !removed.length;
      if (nothing) box.appendChild(el("div", "", "The file is the same as what is saved now."));
      if (!errors.length && !nothing) {
        var go = button("Import these changes", function () {
          go.disabled = true;
          tell("Importing...");
          post("/api/tables/apply", {table: id, file: data, token: p.token}).then(function (a) {
            if (a.ok) return done("Imported. Undo last import brings the old table back.");
            go.disabled = false;
            tell(why(a), true);
          });
        });
        acts.appendChild(go);
      }
      acts.appendChild(button("Cancel", function () { close(); tell(""); }, "secondary"));
      box.appendChild(acts);
      box.hidden = false;
    }

    pick.addEventListener("change", function () {
      var f = pick.files && pick.files[0];
      if (!f) return;
      close();
      tell("Reading the file...");
      var rd = new FileReader();
      rd.onerror = function () { tell("This file could not be read.", true); };
      rd.onload = function () {
        var data = base64(rd.result);
        post("/api/tables/preview", {table: id, file: data}).then(function (a) {
          if (!a.ok && !(a.data.errors || []).length) return tell(why(a), true);
          tell("");
          show(f.name, data, a.data);
        });
      };
      rd.readAsArrayBuffer(f);
    });

    var armed = 0;
    var undo = button("Undo last import", function () {
      if (!armed) {
        armed = setTimeout(function () { armed = 0; tell(""); }, 6000);
        return tell("Press Undo last import again to put the old table back.");
      }
      clearTimeout(armed); armed = 0;
      post("/api/tables/undo", {table: id}).then(function (a) {
        if (a.ok) return done("The old table is back.");
        tell(why(a), true);
      });
    }, "secondary");

    row.appendChild(button("Export CSV", function () { save("csv"); }, "secondary"));
    row.appendChild(button("Export Excel", function () { save("xlsx"); }, "secondary"));
    row.appendChild(button("Import file", function () { pick.click(); }, "secondary"));
    row.appendChild(undo);
    root.appendChild(row); root.appendChild(pick); root.appendChild(box); root.appendChild(say);
    host.textContent = "";
    host.appendChild(root);
    try {
      var note = sessionStorage.getItem("MICE.tables." + id);
      if (note) { sessionStorage.removeItem("MICE.tables." + id); tell(note); }
    } catch (e) { /* private mode */ }
  }

  function start() {
    var style = el("style", "", CSS);
    document.head.appendChild(style);
    Array.prototype.forEach.call(document.querySelectorAll("[data-mice-table]"), mount);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
