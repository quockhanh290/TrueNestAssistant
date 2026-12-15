"""Bảng phụ thuộc kỹ thuật: sửa câu này thì cái gì vỡ.

- Bảng dịch EN của bot (core/bot_text_en_data.json) và của mini app (webapp/broker_text.py -> i18n-en.js) dùng CHÍNH câu
  tiếng Việt làm khoá. Sửa câu Việt mà không sửa khoá: môi giới dùng tiếng Anh thấy lại tiếng Việt (lặng lẽ, không lỗi).
- Test khẳng định nguyên văn (== hoặc «in»): sửa câu thì test đỏ.
- Cùng câu đó bị code so khớp ở nơi khác (==, in, startswith, regex, khoá dict): sửa câu là đổi logic.
- Hằng dùng ở nhiều nơi: một bản ghi, nhiều vị trí sử dụng.
"""
from __future__ import annotations

import ast
import io
import json
import re
import tokenize
from bisect import bisect_right
from collections import defaultdict

from . import js_extract
from .textutil import has_vi, norm, strip_placeholders

TECH = {"compare", "match", "regex", "key", "dict_key"}
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _bot_en_keys(raw):
    try:
        pairs = json.loads(raw)
    except Exception:  # noqa: BLE001
        return set(), set()
    keys = {norm(p[0]) for p in pairs if isinstance(p, list) and p and isinstance(p[0], str)}
    lines = {norm(l) for k in keys for l in k.split("\n") if len(norm(l)) >= 4}
    return keys, lines


def _app_en_keys(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    keys = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "EN" for t in n.targets) and isinstance(n.value, ast.Dict):
            for k in n.value.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    keys.add(norm(k.value.split("|")[0]))
    return keys


def _test_literals(path, src):
    out = []
    if path.endswith(".py"):
        try:
            tree = ast.parse(src)
        except SyntaxError:
            return out
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and has_vi(n.value):
                out.append(n.value)
            elif isinstance(n, ast.JoinedStr):
                for v in n.values:
                    if isinstance(v, ast.Constant) and has_vi(str(v.value)):
                        out.append(str(v.value))
    else:
        for t, _, _ in js_extract.string_tokens(src):
            if has_vi(t.cooked or ""):
                for seg in re.split(r"\$\{[^}]*\}", t.cooked):
                    out.append(seg)
    return [norm(x) for x in out if len(norm(x)) >= 6]


def _name_refs(py_sources):
    """identifier -> [(path, line)] cho mọi NAME token trong mã Python được quét."""
    idx = defaultdict(list)
    for path, src in py_sources.items():
        try:
            for t in tokenize.generate_tokens(io.StringIO(src).readline):
                if t.type == tokenize.NAME:
                    idx[t.string].append((path, t.start[0]))
        except Exception:  # noqa: BLE001
            continue
    return idx


def annotate(records, tree, blobs, cfg):
    dt_cfg = cfg.get("dependency_tables", {})
    roots = tuple(r.rstrip("/") + "/" for r in dt_cfg.get("test_roots", ["tests"]))
    test_paths = [p for p in tree.paths if (p.startswith(roots) and (p.endswith(".py") or p.endswith(".js")))
                  and ("/test_" in p or p.startswith("tests/") or "conftest" in p)]
    extra = [dt_cfg.get("bot_en_pairs"), dt_cfg.get("broker_en")]
    more = tree.read_many([p for p in extra if p and p in tree.paths] + test_paths)
    bot_keys, bot_lines = _bot_en_keys(more.get(dt_cfg.get("bot_en_pairs"), b"[]").decode("utf-8", "replace"))
    app_keys = _app_en_keys(more.get(dt_cfg.get("broker_en"), b"").decode("utf-8", "replace"))

    # 1. test khẳng định nguyên văn: tìm mỗi literal test trong một chuỗi lớn ghép mọi câu (tìm bằng str.find, tốc độ C)
    big, starts = [], []
    pos = 0
    for r in records:
        segs = [norm(s) for s in strip_placeholders(r["display_text"]).split("\x00")]
        t = "\x01".join(segs)
        starts.append(pos)
        big.append(t)
        pos += len(t) + 1
    hay = "\x02".join(big)
    test_hits = defaultdict(set)
    test_lits = defaultdict(set)
    lit_files = defaultdict(set)
    for p in test_paths:
        src = more.get(p)
        if src is None:
            continue
        for lit in _test_literals(p, src.decode("utf-8", "replace")):
            lit_files[lit].add(p)
    for lit, files in lit_files.items():
        i = hay.find(lit)
        while i >= 0:
            k = bisect_right(starts, i) - 1
            # chỉ tính khi mảnh trong test đủ dài (≥ 15 ký tự) hoặc trùng NGUYÊN một đoạn tĩnh của câu;
            # mảnh ngắn kiểu «Anh/chị» xuất hiện khắp nơi và không chứng minh test khẳng định câu này
            whole = (i == 0 or hay[i - 1] in "\x01\x02") and (i + len(lit) >= len(hay) or hay[i + len(lit)] in "\x01\x02")
            if len(lit) >= 15 or whole:
                test_hits[k] |= files
                test_lits[k].add(lit)
            i = hay.find(lit, starts[k + 1] if k + 1 < len(starts) else len(hay))

    # 2. cùng câu bị so khớp ở chỗ khác
    tables = set(dt_cfg.get("translation_table_files", []))
    tech_by_text = defaultdict(list)
    tr_by_text = defaultdict(list)
    for r in records:
        if r["usage"] in TECH:
            (tr_by_text if r["file_path"] in tables else tech_by_text)[norm(r["display_text"])].append(r["copy_id"])

    # 3. hằng dùng ở nhiều nơi
    py_src = {p: blobs[p].decode("utf-8", "replace") for p in blobs if p.endswith(".py")}
    refs = _name_refs(py_src)

    for i, r in enumerate(records):
        risk, dep = [], {}
        t = norm(r["display_text"])
        if r["usage"] in TECH:
            risk.append("used_as_" + r["usage"])
        if r.get("protected"):
            risk.append("protected:" + r["protected"])
        if r["lang"] == "py" and r["language"] == "vi" and r["audience_effective"] not in ("technical",):
            if t in bot_keys:
                risk.append("en_bot_key_exact")
                dep["en_bot"] = "exact"
            elif any(norm(l) in bot_lines for l in t.split("\n") if len(norm(l)) >= 4):
                risk.append("en_bot_key_line")
                dep["en_bot"] = "line"
        if r["lang"] in ("js", "html_script") and t.split("|")[0] in app_keys:
            risk.append("en_app_key")
            dep["en_app"] = True
        if i in test_hits:
            files = sorted(test_hits[i])
            risk.append("asserted_by_tests:%d" % len(files))
            dep["tests"] = files[:12]
            dep["test_literals"] = sorted(test_lits[i], key=len, reverse=True)[:3]
        others = [c for c in tech_by_text.get(t, []) if c != r["copy_id"]]
        if others and r["usage"] not in TECH:
            risk.append("same_text_matched_in_code")
            dep["matched_elsewhere"] = others[:6]
        tr = [c for c in tr_by_text.get(t, []) if c != r["copy_id"]]
        if tr and r["usage"] not in TECH:
            risk.append("translation_table_key")
            dep["translation_tables"] = tr[:6]
        if r["node_kind"] in ("percent", "format", "concat"):
            risk.append("dynamic_" + r["node_kind"])
        if r["usage"] == "fragment":
            risk.append("nested_fragment")
        if not r["patchable"]:
            risk.append("not_auto_patchable")
        sym = r.get("symbol_name") or ""
        if r["lang"] == "py" and r["parent_symbol"] == "<module>" and _IDENT.match(sym):
            uses = [(p, ln) for p, ln in refs.get(sym, []) if not (p == r["file_path"] and r["line_start"] - 2 <= ln <= r["line_start"])]
            r["usage_references"] = ["%s:%d" % u for u in uses[:40]]
            if len(uses) > 40:
                r["usage_references"].append("… +%d" % (len(uses) - 40))
        r["technical_risk"] = risk
        r["dependencies"] = dep
