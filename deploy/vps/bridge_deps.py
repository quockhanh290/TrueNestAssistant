#!/usr/bin/env python3
"""BRIDGEKEEP 06/12: tep nao cau Zalo / WhatsApp thuc su nap, va tep nao doi giua hai release.

deploy.sh goi:  python bridge_deps.py changed <release dang chay> <release moi> <zalo|wa>
  -> in moi tep doi (duong dan tuong doi, moi dong mot tep); khong in gi = cau giu nguyen duoc.
Them:           python bridge_deps.py files <release> <zalo|wa>   (liet ke tap tep, de kiem tay)

Tap tep (thua hon thieu: thua chi lam cau khoi dong lai nhu truoc, thieu moi nguy):
  - tep khoi dong + moi tep Python ma no import, bac cau, tim trong thu muc cau truoc roi goc repo, lay MOI ung vien.
    BRIDGEFIX 09/12: import o muc module (chay luc nap) duoc theo o MOI tep; import trong ham (ca __import__("x"),
    importlib.import_module("x") voi chuoi hang) CHI duoc theo o tep cua chinh cau (BRIDGE_OWN) — vi cau goi ham do;
    o tep khac (vd intake/pending_ask.py: `from intake import feat_intake` trong ham handler Telegram) cau khong goi
    nen khong nap. Truoc do theo ca hai o moi tep -> tap 357 tep ~ ca bot (bot.py, webapp/server.py...), moi lan deploy
    deu doi tap nay -> cau khoi dong lai 93/90 lan trong 7 ngay (do 09/12), BRIDGEKEEP khong giu duoc lan nao;
  - zalo: moi zalo_bridge/*.js tru test_*.js, package.json, package-lock.json (node_modules cai theo lock);
  - requirements.txt (venv dung chung: doi goi la doi ma cau dang chay);
  - db/migrate.py (deploy migrate DB trong luc cau duoc giu van chay; doi cach migrate thi cho cau chay ma moi);
  - unit systemd cua cau (deploy-staging.ps1 cai unit truoc deploy; doi unit phai restart moi co hieu luc).
Tap tep tinh tren CA hai release (hop lai), so sanh theo noi dung byte.
Chi dung thu vien chuan; khong import gi tu repo.
"""
from __future__ import annotations

import ast
import os
import sys

BRIDGES = {
    "zalo": {
        "dir": "zalo_bridge",
        "py_entries": ["zalo_bridge/save_cli.py", "zalo_bridge/db_cli.py"],
        "extra": ["zalo_bridge/package.json", "zalo_bridge/package-lock.json",
                  "requirements.txt", "db/migrate.py", "deploy/vps/truenest-zalo@.service"],
        "js": True,
    },
    "wa": {
        "dir": "whatsapp_bridge",
        "py_entries": ["whatsapp_bridge/bridge.py"],
        "extra": ["requirements.txt", "db/migrate.py", "deploy/vps/truenest-wa@.service"],
        "js": False,
    },
}


# Tep cua chinh cau (tuong doi so voi goc repo): ham trong do duoc cau goi that -> import trong ham cung phai theo.
BRIDGE_OWN_DIRS = ("whatsapp_bridge/", "zalo_bridge/")
BRIDGE_OWN_FILES = ("bridge_save.py", "bridge_numbers.py")


def _is_bridge_own(rel: str) -> bool:
    return rel.startswith(BRIDGE_OWN_DIRS) or rel in BRIDGE_OWN_FILES


_FUNC = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def _walk(node: ast.AST, in_func: bool):
    """(node, in_func): in_func = nam trong than ham (chi chay khi ham duoc goi)."""
    for child in ast.iter_child_nodes(node):
        inside = in_func or isinstance(child, _FUNC)
        yield child, inside
        yield from _walk(child, inside)


def _imported_names(path: str, include_nested: bool = True) -> list[tuple[str, int, list[str]]]:
    """(ten module, muc tuong doi, cac ten sau 'import') cho moi lenh import trong tep.
    include_nested=False: bo import nam trong than ham (chi lay cac import chay luc nap module)."""
    try:
        with open(path, "rb") as f:
            tree = ast.parse(f.read(), filename=path)
    except (OSError, SyntaxError, ValueError):
        return []
    out = []
    for node, nested in _walk(tree, False):
        if nested and not include_nested:
            continue
        if isinstance(node, ast.Import):
            for a in node.names:
                out.append((a.name, 0, []))
        elif isinstance(node, ast.ImportFrom):
            out.append((node.module or "", node.level or 0, [a.name for a in node.names]))
        elif isinstance(node, ast.Call) and node.args:
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            arg = node.args[0]
            if name in ("__import__", "import_module") and isinstance(arg, ast.Constant) \
                    and isinstance(arg.value, str) and arg.value and not arg.value.startswith("."):
                out.append((arg.value, 0, []))
    return out


def _candidates(base: str, dotted: str) -> list[str]:
    parts = [p for p in dotted.split(".") if p]
    if not parts:
        return []
    stem = os.path.join(base, *parts)
    return [p for p in (stem + ".py", os.path.join(stem, "__init__.py")) if os.path.isfile(p)]


def py_closure(root: str, entries: list[str], bridge_dir: str) -> set[str]:
    root = os.path.abspath(root)
    search = [os.path.join(root, bridge_dir), root]
    todo = [os.path.join(root, e) for e in entries if os.path.isfile(os.path.join(root, e))]
    seen: set[str] = set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        here = os.path.dirname(f)
        rel_f = os.path.relpath(f, root).replace(os.sep, "/")
        for mod, level, names in _imported_names(f, include_nested=_is_bridge_own(rel_f)):
            found: list[str] = []
            if level:
                base = here
                for _ in range(level - 1):
                    base = os.path.dirname(base)
                bases = [base]
            else:
                # thu muc cua chinh tep (goi ngang hang) + duong tim cua tien trinh
                bases = search + ([here] if here not in search else [])
            for b in bases:
                if mod:
                    pieces = mod.split(".")
                    for i in range(1, len(pieces) + 1):
                        found += _candidates(b, ".".join(pieces[:i]))
                    full = mod
                else:
                    full = ""
                if level and not mod and os.path.isfile(os.path.join(b, "__init__.py")):
                    found.append(os.path.join(b, "__init__.py"))
                for n in names:
                    if n != "*":
                        found += _candidates(b, f"{full}.{n}" if full else n)
            todo += [p for p in found if p not in seen]
    return {os.path.relpath(p, root).replace(os.sep, "/") for p in seen}


def files(root: str, bridge: str) -> set[str]:
    spec = BRIDGES[bridge]
    out = py_closure(root, spec["py_entries"], spec["dir"])
    out |= set(spec["extra"])
    d = os.path.join(root, spec["dir"])
    if spec["js"] and os.path.isdir(d):
        out |= {f"{spec['dir']}/{n}" for n in os.listdir(d)
                if n.endswith(".js") and not n.startswith("test_")}
    return out


def _read(path: str) -> bytes | None:
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def changed(old_root: str, new_root: str, bridge: str) -> list[str]:
    rels = files(old_root, bridge) | files(new_root, bridge)
    return sorted(r for r in rels
                  if _read(os.path.join(old_root, r)) != _read(os.path.join(new_root, r)))


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[0] == "changed" and argv[3] in BRIDGES:
        if not (os.path.isdir(argv[1]) and os.path.isdir(argv[2])):
            print("(thieu thu muc release)")
            return 0
        for r in changed(argv[1], argv[2], argv[3]):
            print(r)
        return 0
    if len(argv) == 3 and argv[0] == "files" and argv[2] in BRIDGES:
        for r in sorted(files(argv[1], argv[2])):
            print(r)
        return 0
    print("dung: bridge_deps.py changed <old> <new> <zalo|wa> | files <root> <zalo|wa>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
