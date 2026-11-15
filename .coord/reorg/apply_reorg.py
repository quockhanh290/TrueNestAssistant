"""Sap xep ~93 tep .py o goc repo vao thu muc chu de. Chay lai duoc (idempotent).

Cach lam: chi doi thu muc, giu ten tep va ten module. Cac thu muc chu de duoc dua vao sys.path
(sau goc repo, de db/ van che db.py) boi _layout.py, nen `import feat_intake` khong doi.
Viec con lai: (1) _layout.py + dong `import _layout` o diem vao / tep ngoai tests/ goi module da dich,
(2) duong dan theo __file__ trong 8 module, (3) chuoi "mod.py" nguyen van -> "thumuc/mod.py",
(4) quet *.py o goc trong test -> _layout.root_py(ROOT).
Dung: python .coord/reorg/apply_reorg.py [--dry]   (chay tai goc repo)
"""
import ast
import json
import os
import re
import subprocess
import sys

DRY = '--dry' in sys.argv
ROOT = os.path.abspath(os.getcwd())
MAP = json.load(open('.coord/reorg/mapping.json', encoding='utf-8'))
FOLDERS = MAP['folders']
MOVE = {}  # module -> folder
for folder, spec in FOLDERS.items():
    for m in spec['files']:
        MOVE[m] = folder
TOPIC_DIRS = list(FOLDERS)
LOG = []
MANUAL = []
SKIP_DIRS = {'.git', '.coord', '.claude', '__pycache__', '.pytest_cache', 'node_modules', 'TrueNestAssistant'}


def log(kind, where, what=''):
    LOG.append(f'{kind}\t{where}\t{what}')


def read(path):
    return open(path, 'rb').read().decode('utf-8')


def write(path, text):
    if not DRY:
        open(path, 'wb').write(text.encode('utf-8'))


# ------------------------------------------------------------------ 1. git mv
def do_moves():
    for mod, folder in MOVE.items():
        src, dst = f'{mod}.py', f'{folder}/{mod}.py'
        if os.path.exists(src) and not os.path.exists(dst):
            log('MOVE', src, dst)
            if not DRY:
                os.makedirs(folder, exist_ok=True)
                subprocess.run(['git', 'mv', src, dst], check=True)
        elif not os.path.exists(dst):
            log('MISSING', src, 'khong thay o goc cung khong o dich')


# ------------------------------------------------------------------ 2. _layout.py
LAYOUT = '''"""Dua cac thu muc chu de (xem .coord/reorg/mapping.json) vao sys.path.

Cac module van import bang ten cu (`import feat_intake`); chi vi tri tep thay doi.
Thu muc chu de dat SAU goc repo de db/ (package) van che db.py (shim cu) nhu truoc.
Dat them PYTHONPATH de tien trinh con (subprocess) cung thay.
"""
import os
import sys
from pathlib import Path

ROOT = os.path.dirname(os.path.abspath(__file__))
TOPIC_DIRS = %(dirs)r
PATHS = [os.path.join(ROOT, d) for d in TOPIC_DIRS]


def _install():
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    for p in PATHS:
        if p not in sys.path:
            sys.path.append(p)
    env = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    want = [ROOT] + PATHS
    if env[:len(want)] != want:
        os.environ["PYTHONPATH"] = os.pathsep.join(want + [p for p in env if p not in want])


def root_py(root=None, pattern="*.py"):
    """Thay cho root.glob("*.py"): tep o goc + moi thu muc chu de (cung thu tu on dinh)."""
    base = Path(root) if root is not None else Path(ROOT)
    out = sorted(base.glob(pattern))
    for d in TOPIC_DIRS:
        out.extend(sorted((base / d).glob(pattern)))
    return out


_install()
''' % {'dirs': tuple(TOPIC_DIRS)}


def do_layout():
    cur = open('_layout.py', encoding='utf-8').read() if os.path.exists('_layout.py') else None
    if cur != LAYOUT:
        log('WRITE', '_layout.py')
        write('_layout.py', LAYOUT)


# ------------------------------------------------------------------ 3. __file__ patches
FILE_PATCHES = {
    'ai/ai_budget.py': [('os.path.dirname(os.path.abspath(__file__))', 'os.path.dirname(os.path.dirname(os.path.abspath(__file__)))')],
    'geo/locations.py': [('os.path.dirname(os.path.abspath(__file__))', 'os.path.dirname(os.path.dirname(os.path.abspath(__file__)))')],
    'media/photos.py': [('os.path.dirname(os.path.abspath(__file__))', 'os.path.dirname(os.path.dirname(os.path.abspath(__file__)))')],
    'ai/listing_ai.py': [('os.path.dirname(__file__), "data"', 'os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"')],
    'ai/desc_ai.py': [('Path(__file__).with_name("data")', 'Path(__file__).resolve().parent.parent.joinpath("data")')],
    'ai/reply_ai.py': [('Path(__file__).with_name("data")', 'Path(__file__).resolve().parent.parent.joinpath("data")')],
    'listings/listing_codes.py': [('Path(__file__).with_name("data")', 'Path(__file__).resolve().parent.parent.joinpath("data")')],
    'geo/cities.py': [('Path(__file__).resolve().parent / "data"', 'Path(__file__).resolve().parent.parent / "data"')],
    'scripts/dev/pron_check.py': [('PY_DIRS = (Path("."), Path("db"), Path("webapp"))',
                                  'PY_DIRS = (Path("."), *map(Path, __import__("_layout").TOPIC_DIRS), Path("db"), Path("webapp"))')],
    'tests/acceptance/intake2/test_intake2_r3.py': [
        ('for pattern in ("*.py", "db/*.py", "webapp/*.py") for p in REPO.glob(pattern)',
         'for pattern in ("*.py", "db/*.py", "webapp/*.py") for p in (_layout.root_py(REPO) if pattern == "*.py" else REPO.glob(pattern))')],
}


def do_file_patches():
    for path, subs in FILE_PATCHES.items():
        if not os.path.exists(path):
            log('MISSING', path, 'file patch')
            continue
        t = read(path)
        n = t
        for old, new in subs:
            if old in n:
                n = n.replace(old, new)
                log('FILEPATCH', path, f'{old}  ->  {new}')
        if n != t:
            write(path, n)
            if path.startswith('tests/'):
                ensure_test_import(path)


# ------------------------------------------------------------------ 4. header `import _layout`
MARK = 'reorg: topic dirs'


def header_insert_line(src):
    """Chi so dong (0-based) de chen: sau docstring + from __future__ (neu co) + comment dau tep."""
    tree = ast.parse(src)
    end = 0
    for i, node in enumerate(tree.body):
        if i == 0 and isinstance(node, ast.Expr) and isinstance(getattr(node, 'value', None), ast.Constant) \
                and isinstance(node.value.value, str):
            end = node.end_lineno
        elif isinstance(node, ast.ImportFrom) and node.module == '__future__':
            end = node.end_lineno
        else:
            break
    if end == 0:
        lines = src.split('\n')
        while end < len(lines) and (lines[end].startswith('#') or not lines[end].strip()):
            end += 1
    return end


def add_lines(path, new_lines):
    src = read(path)
    if MARK in src:
        return False
    crlf = '\r\n' in src
    lines = src.split('\n')
    at = header_insert_line(src)
    ins = [l + ('\r' if crlf else '') for l in new_lines]
    lines[at:at] = ins
    write(path, '\n'.join(lines))
    return True


def path_header(path):
    depth = path.count('/')
    up = ', '.join(['".."'] * depth)
    return [
        f'import os as _lo, sys as _ls  # {MARK} on sys.path (see _layout.py)',
        f'_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), {up})))',
        'import _layout  # noqa: E402,F401',
    ]


def ensure_test_import(path):
    # tests/conftest.py da dua goc + topic dirs vao sys.path
    if add_lines(path, [f'import _layout  # {MARK} on sys.path']):
        log('HEADER', path, 'import _layout (test)')


def imports_moved(path, src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    dyn = 'import_module' in src or '__import__' in src
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            if any(a.name.split('.')[0] in MOVE for a in n.names):
                return True
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            if n.module.split('.')[0] in MOVE:
                return True
        elif dyn and isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in MOVE:
            return True
    return False


def do_headers():
    for ep in ('bot.py', 'renter_bot.py'):
        if add_lines(ep, [f'import _layout  # noqa: F401  {MARK} on sys.path']):
            log('HEADER', ep, 'import _layout (entry point)')
    if add_lines('tests/conftest.py', path_header('tests/conftest.py')):
        log('HEADER', 'tests/conftest.py', 'sys.path + import _layout')
    for path in walk_py():
        top = path.split('/')[0]
        if '/' not in path or top in ('tests', 'db'):
            continue
        if imports_moved(path, read(path)):
            if add_lines(path, path_header(path)):
                log('HEADER', path, 'sys.path + import _layout')


# ------------------------------------------------------------------ 5. literal "mod.py" -> "folder/mod.py"
def walk_py():
    out = []
    for r, d, fs in os.walk('.'):
        d[:] = sorted(x for x in d if x not in SKIP_DIRS)
        for f in sorted(fs):
            if f.endswith('.py'):
                out.append(os.path.join(r, f).replace('\\', '/')[2:])
    return out


def rewrite_literals(path):
    src = read(path)
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    parents = {}
    for n in ast.walk(tree):
        for ch in ast.iter_child_nodes(n):
            parents[ch] = n
    edits = []  # (lineno, col, end, mod)
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Constant) and isinstance(n.value, str)):
            continue
        v = n.value
        if not (v.endswith('.py') and v[:-3] in MOVE):
            continue
        p = parents.get(n)
        if isinstance(p, (ast.JoinedStr, ast.FormattedValue)):
            continue
        if isinstance(p, ast.Expr):  # docstring
            continue
        if isinstance(p, ast.Compare):
            MANUAL.append(f'{path}:{n.lineno} so sanh voi "{v}" (giu nguyen)')
            continue
        if n.lineno != n.end_lineno:
            MANUAL.append(f'{path}:{n.lineno} chuoi nhieu dong "{v}"')
            continue
        edits.append((n.lineno, n.col_offset, n.end_col_offset, v[:-3]))
    if not edits:
        return
    lines = src.split('\n')
    for lineno, col, end, mod in sorted(edits, key=lambda e: (e[0], -e[1])):
        b = lines[lineno - 1].encode('utf-8')
        seg = b[col:end].decode('utf-8')
        if seg.count(mod + '.py') != 1 or seg[-1] not in '"\'':
            MANUAL.append(f'{path}:{lineno} khong sua duoc doan {seg!r}')
            continue
        new = seg.replace(mod + '.py', f'{MOVE[mod]}/{mod}.py')
        lines[lineno - 1] = (b[:col] + new.encode('utf-8') + b[end:]).decode('utf-8')
        log('LITERAL', f'{path}:{lineno}', f'{seg} -> {new}')
    write(path, '\n'.join(lines))


# ------------------------------------------------------------------ 6. glob("*.py") o goc -> _layout.root_py
RX_GLOB = re.compile(r'\b(ROOT|root|REPO|REPO_ROOT)\.glob\((["\'])([^"\'/]*\.py)\2\)')
RX_GLOBGLOB = re.compile(r'glob\.glob\(os\.path\.join\((ROOT|root|REPO), (["\'])(\*\.py)\2\)\)')


def rewrite_globs(path):
    if not path.startswith(('tests/', 'scripts/')):
        return
    t = read(path)
    n = RX_GLOB.sub(lambda m: f'_layout.root_py({m.group(1)}, {m.group(2)}{m.group(3)}{m.group(2)})', t)
    n = RX_GLOBGLOB.sub(lambda m: f'[str(_p) for _p in _layout.root_py({m.group(1)})]', n)
    if n != t:
        for a, b in zip(t.split('\n'), n.split('\n')):
            if a != b:
                log('GLOB', path, f'{a.strip()}  ->  {b.strip()}')
        write(path, n)
        if path.startswith('tests/'):
            ensure_test_import(path)
        elif path.startswith('scripts/') and MARK not in read(path):
            add_lines(path, path_header(path))


def main():
    do_moves()
    do_layout()
    do_file_patches()
    for path in walk_py():
        if path == '_layout.py':
            continue
        rewrite_literals(path)
        rewrite_globs(path)
    do_headers()
    open('.coord/reorg/apply_log.txt', 'w', encoding='utf-8').write('\n'.join(LOG) + '\n\nMANUAL\n' + '\n'.join(MANUAL) + '\n')
    kinds = {}
    for l in LOG:
        kinds[l.split('\t')[0]] = kinds.get(l.split('\t')[0], 0) + 1
    print(kinds)
    print('MANUAL', len(MANUAL))
    for m in MANUAL:
        print('  ', m)


main()
