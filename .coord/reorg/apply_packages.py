"""Chuyen 12 thu muc chu de thanh PACKAGE that (bo sys.path cua _layout.py). Chay lai duoc (idempotent).

Dung (tai goc repo):  python .coord/reorg/apply_packages.py [--dry] [--phase init|code|tests|layout|all]
  init   : tao __init__.py moi thu muc chu de
  code   : sua moi tep .py ngoai tests/
  tests  : sua tep .py trong tests/ (chi doi CO HOC ten module/duong dan import, khong dong logic/assert)
  layout : viet lai _layout.py (bo sys.path/PYTHONPATH, giu TOPIC_DIRS + root_py)

Loai sua (nhat ky: .coord/reorg/apply_packages.log, moi dong 1 chinh sua):
  IMPORT   `import x` / `import x as y`  -> `from pkg import x [as y]` (giu ten cuc bo)
  FROM     `from x import a`              -> `from pkg.x import a`
  DYN      __import__("x") / import_module("x") / runpy -> ten co goi pkg
  SYSMOD   sys.modules["x"], .get/.pop, `"x" in sys.modules`, patch.dict(sys.modules,{...})
  PATCH    patch("x.fn") / monkeypatch.setattr("x.fn", ..) -> "pkg.x.fn"
  HELPER   need("x", ..) / prod("x") cua cac harness test (tham so dau la ten module)
  MFLAG    ["-m", "x"] trong danh sach lenh
  STR      `import x` / `from x import` / `-m x` nam trong CHUOI (ma chay bang subprocess -c)
  HEADER   go 3 dong header sys.path cua reorg (giu lai neu tep con dung _layout.root_py)
Mo ho (khong tu sua) -> .coord/reorg/ambiguous.txt
"""
import ast
import json
import os
import re
import sys
import io
import tokenize

DRY = '--dry' in sys.argv
PHASE = sys.argv[sys.argv.index('--phase') + 1] if '--phase' in sys.argv else 'all'
MAP = json.load(open('.coord/reorg/mapping.json', encoding='utf-8'))
FOLDERS = MAP['folders']
MOVE = {m: f for f, spec in FOLDERS.items() for m in spec['files']}
TOPIC = list(FOLDERS)
ALT = '|'.join(sorted(map(re.escape, MOVE), key=len, reverse=True))
SKIP_DIRS = {'.git', '.coord', '.claude', '__pycache__', '.pytest_cache', 'node_modules', 'TrueNestAssistant'}
FILE_EXT = re.compile(r'\.(json|py|txt|db|sqlite|jpg|png|csv|md|html|js|css|ps1|sh)$')
LOG, AMBIG, TOUCHED = [], [], []


def read(p):
    return open(p, 'rb').read().decode('utf-8')


def write(p, t):
    if not DRY:
        open(p, 'wb').write(t.encode('utf-8'))


def log(kind, where, what):
    LOG.append(f'{kind}\t{where}\t{what}')


def walk_py(tests):
    out = []
    for r, d, fs in os.walk('.'):
        d[:] = sorted(x for x in d if x not in SKIP_DIRS)
        for f in sorted(fs):
            if not f.endswith('.py'):
                continue
            p = os.path.join(r, f).replace('\\', '/')[2:]
            if p.startswith('.coord/'):
                continue
            if (p.startswith('tests/')) == tests:
                out.append(p)
    return out


# ------------------------------------------------------------ 1. __init__.py
def do_init():
    for folder, spec in FOLDERS.items():
        p = f'{folder}/__init__.py'
        body = f'"""{spec["why"]}\n\nPackage that: moi module la `{folder}.<ten>`; khong dung sys.path."""\n'
        if not os.path.exists(p) or read(p) != body:
            log('INIT', p, 'tao/ghi __init__.py')
            os.makedirs(folder, exist_ok=True)
            write(p, body)


# ------------------------------------------------------------ 2. header cua reorg
RX_L1 = re.compile(r'^import os as _lo, sys as _ls  # reorg: topic dirs on sys\.path')
RX_L2 = re.compile(r'^_ls\.path\.insert\(0, _lo\.path\.abspath\(')
RX_L3 = re.compile(r'^import _layout\b.*$')
RX_ONE = re.compile(r'^import _layout\b.*reorg: topic dirs')


def strip_header(path, text):
    lines = text.split('\n')
    topic = path.split('/')[0] in TOPIC
    out, i, changed = [], 0, False
    body_uses = None
    while i < len(lines):
        l = lines[i]
        if RX_L1.match(l) and i + 2 < len(lines) and RX_L2.match(lines[i + 1]) and RX_L3.match(lines[i + 2]):
            changed = True
            if body_uses is None:
                rest = '\n'.join(lines[:i] + lines[i + 3:])
                body_uses = bool(re.search(r'(?<![\w"\'])_layout\.', rest))
            keep3 = body_uses
            if not topic:
                out += [re.sub(r'#.*?(\r?)$', r'# repo root on sys.path when run as a script\1', l), lines[i + 1]]
            if keep3:
                out.append(lines[i + 2])
            log('HEADER', path, 'go header sys.path' + (' (giu root, ' if not topic else ' (') + ('giu import _layout)' if keep3 else 'bo import _layout)'))
            i += 3
            continue
        if RX_ONE.match(l):
            changed = True
            rest = '\n'.join(lines[:i] + lines[i + 1:])
            if re.search(r'(?<![\w"\'])_layout\.', rest):
                out.append(l)
                log('HEADER', path, 'giu import _layout (con dung _layout.*)')
            else:
                log('HEADER', path, 'go import _layout')
            i += 1
            continue
        if RX_L1.match(l) and i + 1 < len(lines) and RX_L2.match(lines[i + 1]):
            # header chi con 2 dong (da go import _layout): chi doi chu thich cho dung ban chat
            out.append(re.sub(r'#.*?(\r?)$', r'# repo root on sys.path when run as a script\1', l))
            changed = True
            log('HEADER', path, 'doi chu thich 2 dong root-path')
            i += 1
            continue
        out.append(l)
        i += 1
    return '\n'.join(out), changed


# ------------------------------------------------------------ 3. AST + token edits
class Doc:
    def __init__(self, text):
        self.t = text
        self.ls = [0] + [m.end() for m in re.finditer(r'\n', text)]

    def off(self, lineno, col_bytes):
        s = self.ls[lineno - 1]
        e = self.ls[lineno] if lineno < len(self.ls) else len(self.t)
        line = self.t[s:e]
        return s + len(line.encode('utf-8')[:col_bytes].decode('utf-8', 'ignore'))

    def span(self, node):
        return self.off(node.lineno, node.col_offset), self.off(node.end_lineno, node.end_col_offset)

    def indent_of(self, off):
        ls = self.t.rfind('\n', 0, off) + 1
        pre = self.t[ls:off]
        return (pre, True) if pre.strip() == '' else (pre, False)


def is_sysmod(node):
    return ast.unparse(node) == 'sys.modules'


def fname(call):
    try:
        return ast.unparse(call.func)
    except Exception:
        return ''


def const_str(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def process(path, text):
    """Tra ve van ban moi. Moi chinh sua ghi vao LOG."""
    d = Doc(text)
    tree = ast.parse(text)
    edits = []  # (start, end, new, kind, note)

    def add(s, e, new, kind, note):
        edits.append((s, e, new, kind, note))

    parent = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    handled = set()

    def conv_const(c, kind, how='bare'):
        """Doi hang chuoi 'x' hoac 'x.rest' thanh 'pkg.x...'."""
        v = const_str(c)
        if v is None:
            return False
        m = re.fullmatch(rf'({ALT})((?:\.[\w.]+)?)', v) if how == 'any' else re.fullmatch(rf'({ALT})', v) if how == 'bare' else re.fullmatch(rf'({ALT})(\.[\w.]+)', v)
        if not m:
            return False
        s, e = d.span(c)
        raw = d.t[s:e]
        if raw.lstrip('rbuRBU')[:3] in ('"""', "'''") or ('{' in raw and raw[:1] in 'fF'):
            return False
        q = raw[0] if raw[0] in '"\'' else None
        if q is None or raw[-1] != q or raw.count(v) != 1:
            return False
        new = raw.replace(v, f'{MOVE[m.group(1)]}.{v}')
        add(s, e, new, kind, f'{v!r} -> {MOVE[m.group(1)]}.{v}')
        handled.add(id(c))
        return True

    for node in ast.walk(tree):
        # ---- import statements
        if isinstance(node, ast.Import):
            if not any(a.name.split('.')[0] in MOVE for a in node.names):
                continue
            s, e = d.span(node)
            pre, own_line = d.indent_of(s)
            parts = []
            for a in node.names:
                if a.name in MOVE:
                    parts.append(f'from {MOVE[a.name]} import {a.name}' + (f' as {a.asname}' if a.asname else ''))
                else:
                    assert a.name.split('.')[0] not in MOVE, (path, node.lineno, a.name)
                    parts.append(f'import {a.name}' + (f' as {a.asname}' if a.asname else ''))
            sep = '\n' + pre if own_line else '; '
            eol = '\r' if d.t[s:e].count('\r\n') else ''
            add(s, e, sep.replace('\n', eol + '\n').join(parts) if eol else sep.join(parts), 'IMPORT', d.t[s:e].replace('\n', ' ')[:80] + ' => ' + ' | '.join(parts))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            mod = node.module or ''
            if mod in MOVE:
                s, e = d.span(node)
                seg = d.t[s:e]
                m = re.match(rf'from(\s+|\\\r?\n\s*)({re.escape(mod)})\b', seg)
                assert m, (path, node.lineno, seg[:60])
                a, b = s + m.start(2), s + m.end(2)
                add(a, b, f'{MOVE[mod]}.{mod}', 'FROM', f'from {mod} => from {MOVE[mod]}.{mod}')
            else:
                assert mod.split('.')[0] not in MOVE, (path, node.lineno, mod)
        # ---- calls
        elif isinstance(node, ast.Call):
            fn = fname(node)
            last = fn.split('.')[-1]
            a0 = node.args[0] if node.args else None
            if fn == '__import__' and a0 is not None:
                v = const_str(a0)
                if v in MOVE:
                    s, e = d.span(a0)
                    raw = d.t[s:e]
                    q = raw[0]
                    new = f'{q}{MOVE[v]}.{v}{q}'
                    if len(node.args) == 1 and not node.keywords:
                        new += f', fromlist=[{q}x{q}]'
                    add(s, e, new, 'DYN', f'__import__({v!r}) -> {MOVE[v]}.{v}')
                    handled.add(id(a0))
            elif last in ('import_module', 'run_module', 'find_spec') and a0 is not None:
                if conv_const(a0, 'DYN'):
                    pass
            elif fn in ('sys.modules.get', 'sys.modules.pop', 'sys.modules.setdefault') and a0 is not None:
                conv_const(a0, 'SYSMOD')
            elif last in ('setitem', 'delitem', 'dict') and a0 is not None and is_sysmod(a0):
                for arg in node.args[1:]:
                    if isinstance(arg, ast.Dict):
                        for k in arg.keys:
                            if k is not None:
                                conv_const(k, 'SYSMOD')
                    else:
                        conv_const(arg, 'SYSMOD')
            elif last in ('patch', 'setattr', 'delattr', 'multiple', 'dict') and a0 is not None and const_str(a0) is not None \
                    and (last in ('setattr', 'delattr') or fn.startswith('patch') or fn.endswith('.patch') or fn.endswith('patch.dict')):
                v = const_str(a0)
                if re.match(rf'({ALT})\.[A-Za-z_]', v):
                    conv_const(a0, 'PATCH', how='dotted')
            elif last in ('need', 'prod') and a0 is not None and const_str(a0) in MOVE:
                conv_const(a0, 'HELPER')
        elif isinstance(node, ast.Subscript) and is_sysmod(node.value):
            sl = node.slice
            if const_str(sl) in MOVE:
                conv_const(sl, 'SYSMOD')
        elif isinstance(node, ast.Compare) and len(node.comparators) == 1 and is_sysmod(node.comparators[0]) \
                and isinstance(node.ops[0], (ast.In, ast.NotIn)) and const_str(node.left) in MOVE:
            conv_const(node.left, 'SYSMOD')
        elif isinstance(node, (ast.List, ast.Tuple)):
            els = node.elts
            for i in range(len(els) - 1):
                if const_str(els[i]) == '-m' and const_str(els[i + 1]) in MOVE:
                    conv_const(els[i + 1], 'MFLAG')
            bare = [const_str(x) for x in els]
            if len(els) >= 2 and all(b in MOVE for b in bare):
                AMBIG.append(f'{path}:{node.lineno}\tcontainer\t{bare}')

    # ---- dotted strings left over -> ambiguous
    for node in ast.walk(tree):
        v = const_str(node)
        if v is None or id(node) in handled or len(v) > 200:
            continue
        m = re.match(rf'(?<![\w./])({ALT})\.[A-Za-z_]\w*', v)
        if m and not FILE_EXT.search(v.split('(')[0]) and not re.search(r'\s', v.split('(')[0]):
            AMBIG.append(f'{path}:{node.lineno}\tdotted\t{v[:80]!r}')

    # ---- ma Python nam trong chuoi (-c "import x; ...")
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except Exception as exc:
        toks = []
        AMBIG.append(f'{path}\ttokenize-error\t{exc}')
    rx_from = re.compile(rf'(?<![\w.])from(\s+)({ALT})(?=\s+import\b)')
    ITEM = r'[A-Za-z_]\w*(?:\s+as\s+\w+)?'
    rx_imp = re.compile(rf'(?<![\w.])import\s+({ITEM}(?:\s*,\s*{ITEM})*)(?![\w.])')
    rx_m = re.compile(rf'(?<![\w.])-m(\s+)({ALT})\b(?![.\w])')
    docstr = {d.off(n.lineno, n.col_offset) for n in ast.walk(tree) if isinstance(n, ast.Expr) and const_str(n.value) is not None}
    for tk in toks:
        if tk.type != tokenize.STRING:
            continue
        s = d.ls[tk.start[0] - 1] + tk.start[1]
        e = d.ls[tk.end[0] - 1] + tk.end[1]
        raw = text[s:e]
        if s in docstr or not re.search(rf'\b({ALT})\b', raw):
            continue
        if any(a <= s and e <= b for a, b, *_ in edits):
            continue

        def sub_from(m):
            return f'from{m.group(1)}{MOVE[m.group(2)]}.{m.group(2)}'

        def sub_imp(m):
            if re.search(r'from\s+[\w.]+\s+$', cur[:m.start()]):
                return m.group(0)  # phan sau `from x import ...`
            items = [x.strip() for x in m.group(1).split(',')]
            if not any(x.split()[0] in MOVE for x in items):
                return m.group(0)
            parts = []
            for it in items:
                nm = it.split()[0]
                parts.append(f'from {MOVE[nm]} import {it}' if nm in MOVE else f'import {it}')
            return '; '.join(parts)

        def sub_m(m):
            return f'-m{m.group(1)}{MOVE[m.group(2)]}.{m.group(2)}'
        new = rx_from.sub(sub_from, raw)
        cur = new
        new = rx_imp.sub(sub_imp, cur)
        new = rx_m.sub(sub_m, new)
        if new != raw:
            add(s, e, new, 'STR', raw[:60].replace('\n', ' ') + ' => ' + new[:60].replace('\n', ' '))

    # ---- ap dung
    edits.sort(key=lambda x: (x[0], x[1]))
    for i in range(1, len(edits)):
        assert edits[i][0] >= edits[i - 1][1], (path, 'chong cheo', edits[i - 1], edits[i])
    out = text
    for s, e, new, kind, note in reversed(edits):
        out = out[:s] + new + out[e:]
    for s, e, new, kind, note in edits:
        log(kind, f'{path}:{text.count(chr(10), 0, s) + 1}', note)
    return out


# Sua tay co ly do (ten module nam trong bien/tuple nen khong the doi theo ngu canh AST):
#   (tep, regex, thay, ly do). Chay sau khi sua tu dong; idempotent (neu da sua thi khong con khop).
MANUAL = [
    ('tests/acceptance/clientbot/test_cb1.py',
     r'(for name in \("renter_text", "renter_rules", "demand_ai"\):\s+)prod\(name\)',
     r'\1prod(("ai." if name == "demand_ai" else "renter.") + name)',
     'ten module di qua bien name vao prod() -> importlib.import_module'),
    ('tests/acceptance/clientbot/test_cb1.py',
     r'for name in \("renter_text", "renter_rules", "feat_renter"\):',
     'for name in ("renter.renter_text", "renter.renter_rules", "renter.feat_renter"):',
     'khoa sys.modules[name] phai la ten co goi package'),
    ('tests/acceptance/clientbot/test_cb1.py',
     r'for name in \("renter_rules", "feat_renter"\):',
     'for name in ("renter.renter_rules", "renter.feat_renter"):',
     'khoa sys.modules[name] phai la ten co goi package'),
    ('core/hints.py', r'from hints import should_show_hint', 'from core.hints import should_show_hint', 'vi du dung trong docstring'),
    ('intake/followup.py', r'python3 followup\.py \[--db PATH\]', 'python -m intake.followup [--db PATH]   (tu goc repo)',
     'tep chay truc tiep trong thu muc chu de khong con thay goi core/..., phai chay bang -m tu goc'),
    ('db/settings.py', r'legacy=\("config", ', 'legacy=("core.config", ',
     'sys.modules.get(spec.legacy[0]): khoa sys.modules phai la core.config'),
    ('tests/test_config_imports.py', r'for module in \("db", "config"\):', 'for module in ("db", "core.config"):',
     'f"import {module}" di qua bien'),
]


def do_manual():
    for path, rx, rep, why in MANUAL:
        if not os.path.exists(path):
            continue
        t = read(path)
        n, k = re.subn(rx, rep, t)
        if k:
            write(path, n)
            if path not in TOUCHED:
                TOUCHED.append(path)
            log('MANUAL', path, f'{k} cho: {why}')


def do_files(tests):
    for p in walk_py(tests):
        t = read(p)
        if re.search(r'\r(?!\n)', t):
            AMBIG.append(f'{p}\tlone-CR\tbo qua tep')
            continue
        n, _ = strip_header(p, t)
        n = process(p, n)
        if n != t:
            TOUCHED.append(p)
            write(p, n)


# ------------------------------------------------------------ 4. _layout.py
LAYOUT = '''"""Tien ich bo cuc (KHONG con dung sys.path / PYTHONPATH).

Cac thu muc chu de (xem .coord/reorg/mapping.json) la package that: `from intake import feat_intake`.
File nay chi con giu TOPIC_DIRS + root_py() cho test/script can quet toan bo *.py cua ma nguon
(thay cho `root.glob("*.py")` vi tep da nam trong thu muc chu de).
"""
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent)
TOPIC_DIRS = %r


def root_py(root=None, pattern="*.py"):
    """Thay cho root.glob("*.py"): tep o goc + moi thu muc chu de (cung thu tu on dinh)."""
    base = Path(root) if root is not None else Path(ROOT)
    out = sorted(base.glob(pattern))
    for d in TOPIC_DIRS:
        out.extend(sorted((base / d).glob(pattern)))
    return out
'''


def do_layout():
    body = LAYOUT % (tuple(TOPIC),)
    if read('_layout.py') != body:
        log('LAYOUT', '_layout.py', 'bo _install()/sys.path/PYTHONPATH; giu ROOT, TOPIC_DIRS, root_py')
        write('_layout.py', body)


if __name__ == '__main__':
    if PHASE in ('init', 'all'):
        do_init()
    if PHASE in ('code', 'all'):
        do_files(False)
        do_manual()
    if PHASE in ('tests', 'all'):
        do_files(True)
        do_manual()
    if PHASE in ('layout', 'all'):
        do_layout()
    from collections import Counter
    c = Counter(l.split('\t')[0] for l in LOG)
    print('DRY' if DRY else 'APPLIED', PHASE, dict(c), 'files touched', len(TOUCHED))
    if DRY:
        tmp = os.environ.get('AP_DRY_DIR', 'C:/tmp')
        open(os.path.join(tmp, 'apply_packages_dry.log'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
        open(os.path.join(tmp, 'apply_packages_dry_ambig.txt'), 'w', encoding='utf-8').write('\n'.join(AMBIG) + '\n')
    if not DRY:
        sfx ='' if PHASE == 'all' else '.' + PHASE
        open(f'.coord/reorg/apply_packages{sfx}.log', 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
        if AMBIG:
            open(f'.coord/reorg/ambiguous{sfx}.txt', 'w', encoding='utf-8').write('\n'.join(AMBIG) + '\n')
        if PHASE in ('tests', 'all'):
            prev = set(l.strip() for l in open('.coord/reorg/tests_touched.txt', encoding='utf-8')) if os.path.exists('.coord/reorg/tests_touched.txt') else set()
            open('.coord/reorg/tests_touched.txt', 'w', encoding='utf-8').write('\n'.join(sorted((prev | {t for t in TOUCHED if t.startswith('tests/')}) - {''})) + '\n')
