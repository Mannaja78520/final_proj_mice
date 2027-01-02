"""The system map: which app links to which, what a change touches, why an app will not open.

    python tools/system_map.py               the whole map, short (read before editing)
    python tools/system_map.py app <id>      one app: links, APIs, what it needs to open
    python tools/system_map.py impact <file>...   what a change of these files can affect
    python tools/system_map.py build         rewrite apps/room/map.json (the Hub page)

User 2027-01-01. Everything comes from the code and configs; config/system_map.json
holds only what code cannot say. check_system_map fails when map.json is stale.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import strip_jsonc  # noqa: E402

CODE = Path(__file__).resolve().parent.parent
OUT = "apps/room/map.json"
API = re.compile(r"""["'`](/api/[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-]+)*)""")
SRC = (".py", ".js", ".html")


def _json(code, rel):
    p = Path(code) / rel
    return json.loads(strip_jsonc(p.read_text(encoding="utf-8"))) if p.is_file() else {}


def _text(p):
    return p.read_text(encoding="utf-8", errors="replace")


def _sources(folder):
    for p in sorted(folder.rglob("*")):
        parts = p.relative_to(folder).parts
        # skip temporary _qc* driver pages written beside Studio by parallel browser checks
        if p.suffix in SRC and not p.name.startswith("_qc") and not {"help", "lang", "__pycache__", "bench"} & set(parts):
            yield p


def _apis(paths):
    return {m for p in paths for m in API.findall(_text(p))}


def build(code=CODE):
    code = Path(code)
    cfg = _json(code, "config/system_map.json")
    says, names, owners = cfg.get("says", {}), cfg.get("names", {}), cfg.get("api", {})
    partners = _json(code, "config/partners.json")
    nodes, calls = {}, {}

    def node(nid, kind, **more):
        nodes[nid] = dict(id=nid, kind=kind, name=more.pop("name", names.get(nid, nid)),
                          says=says.get(nid, ""), icon=more.pop("icon", ""), needs=[], **more)

    node("hub", "core", icon="🏠", open=["MiceHub.exe (or python main_python/main.py), port 8642"])
    calls["hub"] = _apis(_sources(code / "main_python/web/home"))
    node("boards", "hardware", icon="🤖", open=["board powered and on the same WiFi, or on a USB cable"])

    # programs the code calls that have no manifest of their own (a local AI)
    for oid, o in cfg.get("outside", {}).items():
        node(oid, "friend", icon="🧠", open=o["open"])

    for manifest in sorted(code.glob("apps/*/app.json")):
        app = _json(code, manifest.relative_to(code).as_posix())
        aid = manifest.parent.name
        folder = code / app["root"] if app.get("root") and aid != "help" else manifest.parent
        why = ["MICE Hub running, then open %s" % (app.get("url") or "/app/%s/" % aid)]
        if app.get("alonePort"):
            why.append("without the Hub: MiceHub.exe --alone %s, port %s" % (aid, app["alonePort"]))
        if (manifest.parent / "service.py").is_file():
            why.append("its own helper program must run: apps/%s/service.py" % aid)
        node(aid, "app", name=names.get(aid, app.get("name", aid)), icon=app.get("icon") or "🧩", open=why,
             folder=folder.relative_to(code).as_posix())
        # "help" serves the Hub's web folder; it calls nothing of its own
        calls[aid] = _apis(_sources(folder)) if aid != "help" else set()
        if app.get("needs"):
            nodes[aid]["needs"].append(app["needs"])

    for pid, p in sorted(partners.items()):
        why = ["installed in folder %s" % p.get("folder", "?")]
        why += ["started by: %s (in %s)" % (" ".join(x["run"]), x.get("cwd") or "its folder")
                for x in p.get("launch", [])]
        if p.get("api"):
            why.append("answers at %s%s" % (p["api"], p.get("health", "")))
        # a partner with an app of the same name is that app's outside program
        if pid in nodes:
            nodes[pid]["needs"] = [x for x in nodes[pid]["needs"] if x != pid]
            nodes[pid]["open"] += why
        else:
            node(pid, "friend", name=names.get(pid, p.get("name", pid)), icon="🧩", open=why)

    for wid, w in sorted(_json(code, "config/web_apps.json").get("apps", {}).items()):
        node("web:" + wid, "online", name=names.get("web:" + wid, w.get("name", wid)), icon=w.get("icon", ""),
             open=["internet, then %s" % w.get("url")])

    links, lost = {}, []

    def link(a, b):
        return links.setdefault((a, b), {"from": a, "to": b, "apis": [], "does": ""})

    # what the Hub itself answers: a call to anything else goes to the caller's outside program
    # the route index, plus the Hub's own python (the index does not list every route)
    served = {e["path"].split("/")[2] for e in _json(code, "main_python/api_index.json").get("endpoints", [])}
    served |= {a.split("/")[2] for a in _apis(sorted((code / "main_python").glob("*.py")))}
    for src, used in calls.items():
        friends = [x for x in nodes[src]["needs"] + cfg.get("talks", {}).get(src, [])
                   if x in nodes and nodes[x]["kind"] == "friend"]
        for api in sorted(used):
            group = api.split("/")[2]
            dst = owners.get(group) or ("hub" if group in served else friends[0] if len(friends) == 1 else None)
            if dst not in nodes:
                lost.append("%s %s" % (src, api))
            elif dst != src:
                link(src, dst)["apis"].append(api)
    for aid, n in nodes.items():
        for need in n["needs"]:
            if need in nodes:
                link(aid, need)
                if nodes[need]["kind"] == "friend":
                    n["open"].append("%s must be installed and running" % nodes[need]["name"])
    # what code cannot show: a call the Hub turns into work for another part
    for extra in cfg.get("calls", []):
        if extra["from"] in nodes and extra["to"] in nodes:
            link(extra["from"], extra["to"])["apis"] += extra["apis"]
        else:
            lost.append("config calls: %s -> %s" % (extra["from"], extra["to"]))
    for nid, more in cfg.get("open", {}).items():
        if nid in nodes:
            nodes[nid]["open"] += more
    for pair in _json(code, "config/room.json").get("pairs", []):
        a, b = pair["a"], pair["b"]
        if a in nodes and b in nodes:
            one = links.get((b, a)) if (a, b) not in links else None
            (one or link(a, b))["does"] = pair["does"]
    for n in nodes.values():
        n.pop("needs")
    return {"lost": lost, "nodes": [nodes[k] for k in sorted(nodes)],
            "links": [links[k] for k in sorted(links)]}


def dumps(data):
    # one node or link per line: a change shows as one line, and merges stay small
    rows = lambda key: ",\n".join(json.dumps(x, ensure_ascii=False, sort_keys=True) for x in data[key])
    return '{"nodes": [\n%s\n],\n"links": [\n%s\n]}\n' % (rows("nodes"), rows("links"))


def _importers(code, rel, sources):
    """Files that load rel: by import for Python, by file name for anything else."""
    p = Path(rel)
    if p.suffix == ".py":
        pat = re.compile(r"^\s*(?:from\s+%s\s+import|import\s+(?:[\w.]+,\s*)*%s\b)" % (p.stem, p.stem), re.M)
    else:
        pat = re.compile(re.escape(p.name))
    return [f for f, text in sources.items() if f != rel and pat.search(text)]


def impact(rel, code=CODE, data=None):
    code = Path(code)
    data = data or build(code)
    owners = _json(code, "config/system_map.json").get("api", {})
    sources = {p.relative_to(code).as_posix(): _text(p)
               for top in ("main_python", "apps", "tools", "nong/main_python_set_nong/web/app_parts")
               if (code / top).is_dir() for p in _sources(code / top)}
    seen, todo, near = {rel}, [rel], []
    for _hop in range(2):                      # the file, who loads it, who loads those
        # main.py loads everything: going past it would name the whole system
        todo = [f for x in todo if x != "main_python/main.py"
                for f in _importers(code, x, sources) if f not in seen]
        seen.update(todo)
        near = near or todo
    folders = {n["folder"]: n["id"] for n in data["nodes"] if n.get("folder")}
    apps = {aid for f in seen for d, aid in folders.items() if f.startswith(d + "/")}
    # main.py holds routes itself: the Hub, and (below) whoever calls them
    if "main_python/main.py" == rel or any(f.startswith("main_python/web/home/") for f in seen):
        apps.add("hub")
    # The routes the file answers (or, when it answers none, its direct loaders),
    # and so the part that owns them and every part that calls them.
    own = [f for f in ([rel] if API.search(sources.get(rel, "")) else near)
           if f.startswith("main_python/") and (f != "main_python/main.py" or rel == f)]
    ids = {n["id"] for n in data["nodes"]}
    for group in {a.split("/")[2] for f in own for a in API.findall(sources.get(f, ""))}:
        owner = owners.get(group, "hub")
        apps.update({owner} & ids)
        apps.update(l["from"] for l in data["links"]
                    if any(a.split("/")[2] == group for a in l["apis"]))
    if rel.startswith("shared/"):
        apps.update(n["id"] for n in data["nodes"] if n["kind"] in ("core", "app"))
    if rel.startswith("firmware/"):
        apps.update(["boards"] + [l["from"] for l in data["links"] if l["to"] == "boards"])
    return {"files": sorted(seen - {rel}), "apps": sorted(apps)}


def describe(data, only=None):
    out = []
    for n in data["nodes"]:
        if only and n["id"] != only:
            continue
        uses = ["%s%s" % (l["to"], " [%s]" % " ".join(l["apis"]) if only and l["apis"] else "")
                for l in data["links"] if l["from"] == n["id"]]
        used = [l["from"] for l in data["links"] if l["to"] == n["id"]]
        out.append("%s (%s)%s%s" % (n["id"], n["kind"],
                                    "  uses: " + ", ".join(uses) if uses else "",
                                    "  used by: " + ", ".join(used) if used else ""))
        if only:
            out += ["  to open: " + w for w in n["open"]]
    return "\n".join(out)


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if argv[:1] == ["build"]:
        (CODE / OUT).write_text(dumps(build()), encoding="utf-8", newline="\n")
        print(OUT + " rebuilt")
    elif argv[:1] == ["app"] and len(argv) == 2:
        text = describe(build(), argv[1])
        print(text or "no such app: " + argv[1])
        return 0 if text else 1
    elif argv[:1] == ["impact"] and len(argv) > 1:
        data = build()
        for f in argv[1:]:
            got = impact(f.replace("\\", "/"), data=data)
            print("%s\n  apps: %s\n  loaded by: %s" % (f, ", ".join(got["apps"]) or "none found",
                                                    ", ".join(got["files"][:12]) or "none found"))
    elif not argv:
        print(describe(build()))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
