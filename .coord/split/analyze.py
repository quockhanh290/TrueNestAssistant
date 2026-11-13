"""Phan tich tinh (ast) cac tep lon: ham, do thi goi, be mat cong khai, khoa user_data, cum, bo phan luong callback.
Chay: python -I .coord/split/analyze.py   (tu thu muc goc repo). Ghi .coord/split/analysis.json va in tom tat.
Chi doc, khong import code san pham."""
import ast, json, os, re, sys, collections
import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TARGETS = ["feat_intake.py", "parser.py", "feat_clients.py", "bot.py", "db/core.py", "webapp/api.py", "feat_listings.py"]


def universe():
    out = []
    for d in ["", "db", "webapp"]:
        p = os.path.join(ROOT, d)
        for f in sorted(os.listdir(p)):
            if f.endswith(".py"):
                out.append(os.path.join(d, f).replace("\\", "/"))
    return out


def modname(path):
    return path[:-3].replace("/", ".")


def parse(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        src = fh.read()
    return ast.parse(src), src


UD_METHODS = {"get", "pop", "setdefault", "update", "clear"}


def ud_keys(node):
    """Tra ve (doc, ghi) cac khoa user_data trong node."""
    reads, writes = set(), set()
    for n in ast.walk(node):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "user_data":
            k = n.slice
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                (writes if isinstance(n.ctx, (ast.Store, ast.Del)) else reads).add(k.value)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Attribute) \
                and n.func.value.attr == "user_data" and n.func.attr in UD_METHODS and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            (reads if n.func.attr == "get" else writes).add(n.args[0].value)
        elif isinstance(n, ast.Compare) and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str) \
                and any(isinstance(o, (ast.In, ast.NotIn)) for o in n.ops) \
                and any(isinstance(c, ast.Attribute) and c.attr == "user_data" for c in n.comparators):
            reads.add(n.left.value)
    return reads, writes


def analyze_file(path, all_trees):
    tree, src = all_trees[path]
    funcs = {}
    top_vars = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs[n.name] = n
        elif isinstance(n, ast.ClassDef):
            funcs["class " + n.name] = n
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    top_vars.add(t.id)
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            top_vars.add(n.target.id)
    names = set(funcs)
    lookup = {k.replace("class ", ""): k for k in funcs}
    edges = collections.Counter()
    var_use = collections.defaultdict(set)  # var -> funcs
    glob_w = collections.defaultdict(set)
    fi = {}
    for fn, node in funcs.items():
        r, w = ud_keys(node)
        used = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                used.add(n.id)
            if isinstance(n, ast.Global):
                for g in n.names:
                    glob_w[g].add(fn)
        callees = {lookup[u] for u in used if u in lookup and lookup[u] != fn}
        for c in callees:
            edges[(fn, c)] += 1
        for u in used:
            if u in top_vars and not u.isupper():
                var_use[u].add(fn)
        fi[fn] = dict(line=node.lineno, lines=node.end_lineno - node.lineno + 1, reads=sorted(r), writes=sorted(w),
                      callees=sorted(callees))
    return funcs, edges, fi, var_use, glob_w


def external_use(all_trees, targets):
    """target path -> {ten: set(tep goi)} qua import / mod.attr."""
    mods = {modname(p): p for p in all_trees}
    mods["db"] = "db/__init__.py"
    res = {t: collections.defaultdict(set) for t in targets}
    for p, (tree, _) in all_trees.items():
        alias = {}  # alias -> module path
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in mods:
                        alias[a.asname or a.name] = mods[a.name]
            elif isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    pk = os.path.dirname(p).replace("/", ".")
                    base = (pk + "." + base).strip(".") if pk else base
                if base in mods and mods[base] in res:
                    for a in n.names:
                        res[mods[base]][a.name].add(p)
                for a in n.names:  # from db import core  /  from webapp import api
                    full = (base + "." + a.name).strip(".")
                    if full in mods:
                        alias[a.asname or a.name] = mods[full]
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in alias:
                tp = alias[n.value.id]
                if tp == "db/__init__.py" and "db/core.py" in res:
                    res["db/core.py"][n.attr].add(p)
                if tp in res and tp != p:
                    res[tp][n.attr].add(p)
    return res


def cluster(funcs, edges, fi):
    G = nx.Graph()
    G.add_nodes_from(funcs)
    for (a, b), w in edges.items():
        if G.has_edge(a, b):
            G[a][b]["weight"] += w
        else:
            G.add_edge(a, b, weight=w)
    comms = nx.community.louvain_communities(G, seed=7, resolution=1.0)
    comms = sorted(comms, key=lambda c: -sum(fi[f]["lines"] for f in c))
    cid = {f: i for i, c in enumerate(comms) for f in c}
    out = []
    for i, c in enumerate(comms):
        lines = sum(fi[f]["lines"] for f in c)
        out_e = sum(1 for (a, b) in edges if (cid[a] == i) != (cid[b] == i))
        in_e = sum(1 for (a, b) in edges if cid[a] == i and cid[b] == i)
        keys = set()
        for f in c:
            keys |= set(fi[f]["reads"]) | set(fi[f]["writes"])
        out.append(dict(id=i, funcs=sorted(c, key=lambda f: fi[f]["line"]), lines=lines, in_edges=in_e,
                        out_edges=out_e, keys=sorted(keys)))
    for c in out:
        others = set()
        for d in out:
            if d["id"] != c["id"]:
                others |= set(d["keys"])
        c["shared_keys"] = sorted(set(c["keys"]) & others)
    return out, cid


def dispatcher():
    tree, _ = parse("bot.py")
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "on_callback")
    rows = []

    def tests(t):
        pre = []
        for n in ast.walk(t):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "startswith":
                for a in n.args:
                    if isinstance(a, ast.Constant):
                        pre.append(a.value + "*")
                    elif isinstance(a, ast.Tuple):
                        pre += [e.value + "*" for e in a.elts if isinstance(e, ast.Constant)]
            elif isinstance(n, ast.Compare):
                for o, c in zip(n.ops, n.comparators):
                    if isinstance(o, ast.Eq) and isinstance(c, ast.Constant) and isinstance(c.value, str):
                        pre.append(c.value)
                    elif isinstance(o, ast.In) and isinstance(c, (ast.Tuple, ast.List, ast.Set)):
                        pre += [e.value for e in c.elts if isinstance(e, ast.Constant)]
        return pre

    def handlers(body):
        hs = []
        for s in body:
            for n in ast.walk(s):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                        and n.func.value.id.startswith(("feat_", "bot", "hints")):
                    hs.append(n.func.value.id + "." + n.func.attr)
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id not in (
                        "len", "str", "int", "isinstance", "getattr"):
                    hs.append(n.func.id)
        return hs

    def walk(ifnode):
        while True:
            hs = handlers(ifnode.body)
            for p in tests(ifnode.test):
                rows.append(dict(prefix=p, handlers=hs[:3], line=ifnode.lineno))
            if len(ifnode.orelse) == 1 and isinstance(ifnode.orelse[0], ast.If):
                ifnode = ifnode.orelse[0]
            else:
                if ifnode.orelse:
                    rows.append(dict(prefix="<else>", handlers=handlers(ifnode.orelse)[:3], line=ifnode.orelse[0].lineno))
                break

    for s in fn.body:
        if isinstance(s, ast.If):
            walk(s)
    return rows, (fn.lineno, fn.end_lineno)


def main():
    uni = universe()
    all_trees = {p: parse(p) for p in uni}
    ext = external_use(all_trees, TARGETS)
    result = {}
    for t in TARGETS:
        funcs, edges, fi, var_use, glob_w = analyze_file(t, all_trees)
        comms, cid = cluster(funcs, edges, fi)
        deg = collections.Counter()
        for (a, b) in edges:
            deg[a] += 1; deg[b] += 1
        hubs = deg.most_common(8)
        pub = {n: sorted(v) for n, v in ext[t].items() if n in {k.replace("class ", "") for k in funcs}}
        # bien module dung chung giua cum
        shared_vars = {}
        for v, fs in var_use.items():
            cs = {cid[f] for f in fs}
            if len(cs) > 1:
                shared_vars[v] = sorted(cs)
        total_lines = sum(1 for _ in open(os.path.join(ROOT, t), encoding="utf-8"))
        result[t] = dict(total_lines=total_lines, n_funcs=len(funcs), funcs=fi, n_edges=len(edges), clusters=comms,
                         public={k: v for k, v in pub.items()}, shared_module_vars=shared_vars,
                         hubs=hubs, global_writes={g: sorted(f) for g, f in glob_w.items()})
        ud_all = set()
        for f in fi.values():
            ud_all |= set(f["reads"]) | set(f["writes"])
        print("==", t, "lines", total_lines, "funcs", len(funcs), "edges", len(edges), "pub_names", len(pub),
              "ud_keys", len(ud_all), "clusters", len(comms))
    rows, span = dispatcher()
    result["_dispatcher"] = dict(span=span, rows=rows)
    # user_data toan repo (khong test)
    allkeys = collections.defaultdict(set)
    for p, (tree, _) in all_trees.items():
        r, w = ud_keys(tree)
        for k in r | w:
            allkeys[k].add(p)
    result["_user_data_global"] = {k: sorted(v) for k, v in allkeys.items()}
    print("user_data keys repo-wide:", len(allkeys))
    with open(os.path.join(ROOT, ".coord", "split", "analysis.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
