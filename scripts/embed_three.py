"""Make an offline copy of a Three.js page by embedding the library in its importmap.

Usage:
  python -I embed_three.py MASTER.html LIBDIR OUT.html [--fetch] [--version 0.170.0]

MASTER.html keeps a CDN importmap (small, easy to edit, works as a claude.ai artifact).
OUT.html gets every bare 'three' / 'three/addons/...' import the page uses rewritten to a
data: URL, so it opens from file:// with no network (also in the built-in browser pane).
--fetch downloads missing files from cdn.jsdelivr.net into LIBDIR first (ask the user before
using it: it is a download).
"""
import base64, json, pathlib, re, sys, urllib.request

argv, version = sys.argv[1:], '0.170.0'
if '--version' in argv:
    i = argv.index('--version'); version = argv[i + 1]; del argv[i:i + 2]
fetch = '--fetch' in argv
argv = [a for a in argv if a != '--fetch']
if len(argv) != 3:
    sys.exit(__doc__)
master, libdir, out = (pathlib.Path(a) for a in argv)

html = master.read_text(encoding='utf-8')
specs = sorted(set(re.findall(r"""from\s+['"](three(?:/addons/[^'"]+)?)['"]""", html)))
assert 'three' in specs, "no `import ... from 'three'` found in the page"

def remote(spec):
    base = f'https://cdn.jsdelivr.net/npm/three@{version}/'
    return base + ('build/three.module.min.js' if spec == 'three' else 'examples/jsm/' + spec[len('three/addons/'):])

def local(spec):
    return libdir / ('three.module.min.js' if spec == 'three' else spec.rsplit('/', 1)[1])

libdir.mkdir(parents=True, exist_ok=True)
imports = {}
for spec in specs:
    f = local(spec)
    if not f.exists():
        if not fetch:
            sys.exit(f'missing {f}; run again with --fetch (download from {remote(spec)})')
        print('download', remote(spec))
        f.write_bytes(urllib.request.urlopen(remote(spec), timeout=60).read())
    code = f.read_text(encoding='utf-8')
    # shortcut: an addon that imports a sibling by relative path ('../utils/x.js') cannot load from a data: URL;
    # embed that sibling under its own bare specifier and rewrite the import if you ever need one.
    rel = re.findall(r"""from\s+['"](\.{1,2}/[^'"]+)['"]""", code)
    assert not rel, f'{f.name} has relative imports {rel}; see the shortcut note in embed_three.py'
    imports[spec] = 'data:text/javascript;base64,' + base64.b64encode(code.encode('utf-8')).decode()

new = '<script type="importmap">\n' + json.dumps({'imports': imports}) + '\n</script>'
html, n = re.subn(r'<script type="importmap">.*?</script>', lambda m: new, html, count=1, flags=re.S)
assert n == 1, 'no <script type="importmap"> block in the page'
out.write_text(html, encoding='utf-8')
print('ok', out, len(html) // 1024, 'KB,', len(imports), 'modules embedded')
