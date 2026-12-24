"""This repo's own QC (small on purpose): `python qc/run_qc.py`. Exit 1 = something failed.

Checks: mice-app.json is valid; the core lock names a commit; every lang pack parses with a strings table; Help has the 4 languages; no secrets/emails; no protected data or model files; generated rule files match RULES source;
CODE_MAP.md lists every code file. App-specific checks go in qc/checks/check_*.py (run() -> list of errors).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ("th", "en", "zh", "ja")
SECRET = re.compile(r"(api[_-]?key|secret|password|token)\s*[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_+/=-]{12,}[\"']|[\w.+-]+@[\w-]+\.[\w.]+|AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}", re.I)
CODE = (".py", ".js", ".mjs")


def files():
    # .agents/skills/ is a copy of the shared skills MICE sends: example emails and scripts, not this app's code
    skip = (".git/", ".core/", "node_modules/", "__pycache__/", ".agents/skills/")
    return [p for p in ROOT.rglob("*") if p.is_file() and not any(s in p.relative_to(ROOT).as_posix() + "/" for s in skip)]


def manifest():
    m = json.loads((ROOT / "mice-app.json").read_text(encoding="utf-8"))
    return [] if all(m.get(k) for k in ("id", "name", "kind", "entry")) else ["mice-app.json needs id, name, kind, entry"]


def lock():
    d = json.loads((ROOT / "mice-core.lock.json").read_text(encoding="utf-8"))
    return [] if re.fullmatch(r"[0-9a-f]{40}", d.get("ref", "")) else ["mice-core.lock.json ref must be a 40-char commit"]


def lang():
    """Every pack parses and has a strings table. Keys differ per pack on purpose (th keys are the
    English page texts, en keys the Thai ones: docs/LANGUAGES.md), so only the shape is held."""
    errs = []
    for code in LANGS:
        f = ROOT / "lang" / (code + ".json")
        if f.exists() and not isinstance(json.loads(f.read_text(encoding="utf-8")).get("strings"), dict):
            errs.append("lang/%s.json needs a strings table" % code)
    return errs


def help_pages():
    h = ROOT / "help"
    return [] if not h.exists() else ["help/%s.html missing" % c for c in LANGS if not (h / (c + ".html")).exists()]


def secrets():
    out = []
    for p in files():
        if p.suffix in (".json", ".md", ".py", ".js", ".html", ".txt") and p.name != "run_qc.py":
            m = SECRET.search(p.read_text(encoding="utf-8", errors="ignore"))
            if m:
                out.append("possible secret/email in %s: %r" % (p.relative_to(ROOT), m.group(0)[:20]))
    return out


PROTECTED = (".db", ".sqlite", ".sqlite3", ".npy", ".npz", ".pt", ".pth", ".onnx", ".bin", ".gguf", ".safetensors",
             ".wav", ".mp3", ".mp4", ".env", ".pem", ".key", ".p12")


def protected():
    """Real user data and model files never go in a public repo (rule 9)."""
    return ["protected file in repo: %s" % p.relative_to(ROOT) for p in files()
            if p.suffix.lower() in PROTECTED or p.name.endswith(".local.json")]


def code_map():
    text = (ROOT / "CODE_MAP.md").read_text(encoding="utf-8")
    return ["CODE_MAP.md lacks %s (re-run the code map)" % p.name for p in files()
            if p.suffix in CODE and "qc/" not in p.relative_to(ROOT).as_posix() and "`%s`" % p.name not in text]


def local_checks():
    errs = []
    for f in sorted((ROOT / "qc" / "checks").glob("check_*.py")) if (ROOT / "qc" / "checks").exists() else []:
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        errs += ["%s: %s" % (f.stem, e) for e in mod.run()]
    return errs


def main():
    bad = 0
    for fn in (manifest, lock, lang, help_pages, secrets, protected, code_map, local_checks):
        errs = fn()
        print(("FAIL " if errs else "ok   ") + fn.__name__)
        for e in errs:
            print("   -", e)
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
