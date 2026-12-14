"""Build web assets from checked, ordered sources without modifying templates."""
import argparse
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import web_compat


def _read(path):
    return path.read_text(encoding='utf-8').replace('\r\n', '\n')


def _inside(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Build path leaves its tree: ' + name)
    return path


def _place(html, parts, label, extra=()):
    """Put each `<!-- part: x.html -->` line's file from `parts` in its place.
    Every .html/.js in `parts` is used exactly once (the placed ones plus
    `extra`), so a part nobody placed cannot silently fall out of the page."""
    have = {p.name for p in parts.iterdir() if p.suffix in ('.html', '.js')}
    placed = re.findall(r'^<!-- part: ([\w.-]+\.html) -->$', html, re.M)
    used = placed + list(extra)
    if len(used) != len(set(used)) or set(used) != have:
        raise ValueError(label + ': part mismatch; missing=' + str(sorted(set(used) - have))
                         + ', unused=' + str(sorted(have - set(used)))
                         + ', twice=' + str(sorted(n for n in set(used) if used.count(n) > 1)))
    for name in placed:
        html = html.replace('<!-- part: %s -->\n' % name, _read(_inside(parts, name)))
    return html


def _page(tree, spec):
    """A page cut into parts (Home, A41-3): the template places each
    `<!-- part: x.html -->`, style.css is inlined, and the listed .js parts,
    in order, become its one script. Every file in parts/ is used exactly once,
    so a part nobody listed cannot silently fall out of the page."""
    page = _inside(tree, spec['path'])
    parts = page / 'parts'
    js = spec['js']
    html = _place(_read(page / 'index.template.html'), parts, spec['path'], js)
    source = '\n'.join(_read(_inside(parts, name)).rstrip('\n') + '\n' for name in js)
    for tag, text, wrap in (
            ('<link rel="stylesheet" href="style.css">', _read(page / 'style.css').strip(),
             '<style>\n%s\n</style>'),
            ('<script src="app.js"></script>', source.rstrip('\n'), '<script>\n%s\n</script>')):
        if html.count(tag) != 1:
            raise ValueError(spec['path'] + '/index.template.html: expected exactly one ' + tag)
        html = html.replace(tag, wrap % text)
    return _inside(tree, spec['out']), html, source


def build(tree):
    tree = Path(tree).resolve()
    manifest = json.loads(_read(tree / 'tools/web_build.json'))
    target = manifest.get('oldest_browser', 'chrome70')
    outputs = {}
    scripts = []
    for spec in manifest['inline_apps']:
        app = _inside(tree, spec)
        template = _read(app / 'index.template.html')
        for filename, tag, replacement in (
            ('style.css', '<link rel="stylesheet" href="style.css">', '<style>\n%s\n</style>'),
            ('app.js', '<script src="app.js"></script>', '<script>\n%s\n</script>'),
        ):
            source = _read(app / filename).strip()
            if template.count(tag) != 1:
                raise ValueError(f'{app}/index.template.html: expected exactly one {tag}')
            template = template.replace(tag, replacement % source)
            if filename.endswith('.js'):
                scripts.append((str(app / filename), source))
        outputs[app / 'index.html'] = template
        # The same page for old browsers (Chrome < 80, hub_legacy.py serves it
        # to them): its script lowered. The modern file stays the one the
        # checks and people read. Written only when lowering changed something.
        old = web_compat.lower(source, target)
        if old != source:
            outputs[app / 'index.legacy.html'] = template.replace(source, old.strip())
    studio = manifest['studio']
    app = _inside(tree, studio['path'])
    parts = studio['parts']
    actual = {p.name for p in (app / 'app_parts').glob('*.js')}
    if len(parts) != len(set(parts)) or set(parts) != actual:
        raise ValueError('Studio part manifest mismatch; missing=' + str(sorted(set(parts) - actual))
                         + ', unlisted=' + str(sorted(actual - set(parts))))
    source = '\n'.join(_read(_inside(app / 'app_parts', name)).rstrip() for name in parts) + '\n'
    outputs[app / 'app.js'] = source
    old = web_compat.lower(source, target)       # for Chrome < 80 (hub_legacy.py)
    if old != source:
        outputs[app / 'app.legacy.js'] = old
    # Studio's page is cut the same way (A41-4): index.template.html is the
    # map, html_parts/ one area each; app.js and style.css stay files of
    # their own, which save_patch.py snapshots and the hub serves.
    outputs[app / 'index.html'] = _place(_read(app / 'index.template.html'),
                                         app / 'html_parts', studio['path'])
    scripts.append((str(app / 'app.js'), source))
    for spec in manifest.get('pages', []):
        out, html, js = _page(tree, spec)
        outputs[out] = html
        scripts.append((str(out), js))
    node = shutil.which('node')
    if node:
        for name, source in scripts:
            check = subprocess.run([node, '--check'], input=source, text=True,
                                   encoding='utf-8', capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if check.returncode:
                raise ValueError(name + ': JavaScript syntax check failed\n' + check.stderr)
    # Validate everything before writing any output. Identical builds keep mtimes.
    changed = []
    for path, source in outputs.items():
        data = source.encode('utf-8')
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
            changed.append(path.relative_to(tree).as_posix())
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', nargs='?', type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args(argv)
    try:
        changed = build(args.tree)
    except (OSError, ValueError, KeyError) as exc:
        print('WEB BUILD FAILED: ' + str(exc), file=sys.stderr)
        return 1
    print('Web build ready: %d output(s) updated' % len(changed), flush=True)
    return 0


if __name__ == '__main__':
    import polite  # our background tools run at low priority (tools/polite.py)
    polite.apply("build_web")
    sys.exit(main())
