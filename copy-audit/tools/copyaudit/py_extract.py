"""Trích chuỗi từ mã Python bằng AST.

Mở rộng bộ quét cũ ui/bot-texts-2026-12-14/build.py (commit 399cda9d, gốc của baseline 5.645 mục):
- không bỏ chuỗi nào có chữ tiếng Việt: chuỗi trong log/print/raise/regex/SQL/so sánh vẫn ghi lại, chỉ gắn cách dùng
  (usage) để lớp phân loại đưa vào nhóm kỹ thuật thay vì biên tập;
- ghi vị trí chính xác (dòng/cột đầu–cuối) để bộ vá dry-run thay đúng chỗ;
- ghi phạm vi (hàm/lớp), biến/khoá nhận chuỗi, hàm gửi, điều kiện if bao quanh, biểu thức nguồn.
"""
from __future__ import annotations

import ast
import io
import tokenize

from .textutil import has_vi, is_texty, scrub

SEND = {"reply_text", "edit_message_text", "send_message", "reply_html", "reply_markdown", "edit_text",
        "edit_message_caption", "reply_photo", "send_photo", "reply_document", "send_document", "reply_media_group",
        "send_media_group", "reply_video", "send_video", "copy_message", "reply_animation", "send_animation",
        "send_message_safe", "safe_send", "safe_reply", "send", "reply", "notify", "edit"}
TOAST = {"answer", "answer_callback_query", "show_alert"}
BUTTON = {"InlineKeyboardButton", "KeyboardButton", "button", "btn", "kb_button"}
LOG = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log", "print", "write", "echo"}
MATCH = {"compile", "search", "match", "fullmatch", "findall", "finditer", "sub", "subn", "split", "startswith",
         "endswith", "replace", "strip", "lstrip", "rstrip", "find", "index", "count", "rfind", "partition",
         "rpartition", "removeprefix", "removesuffix"}
SQL = {"execute", "executemany", "executescript", "fetch", "fetchone", "fetchall", "query"}
SQL_START = ("SELECT", "INSERT", "UPDATE", "CREATE", "DELETE", "ALTER", "DROP", "WITH", "PRAGMA", "REPLACE")
TEXT_KW = {"text", "caption", "message", "title", "label", "placeholder", "hint", "alert", "body", "description", "sub",
           "subtitle", "note", "prompt", "question", "summary", "header", "footer", "empty", "error", "button"}


def callname(call: ast.Call) -> str:
    f = call.func
    if isinstance(f, ast.Attribute):
        return f.attr
    if isinstance(f, ast.Name):
        return f.id
    return ""


def _is_str_root(node) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return True
    if isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return _text(node) is not None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format" \
            and isinstance(node.func.value, (ast.Constant, ast.JoinedStr)) and _text(node.func.value) is not None:
        return True
    return False


def _fv(v: ast.FormattedValue) -> str:
    s = ast.unparse(v.value)
    if v.conversion and v.conversion > 0:
        s += "!" + chr(v.conversion)
    if v.format_spec is not None:
        spec = "".join(str(x.value) if isinstance(x, ast.Constant) else "{%s}" % ast.unparse(x.value)
                       for x in v.format_spec.values)
        s += ":" + spec
    return "{" + s + "}"


def _text(node):
    """(display_text, variables, kind) của một biểu thức chuỗi, hoặc None nếu không phải chuỗi."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value, [], "const"
    if isinstance(node, ast.JoinedStr):
        out, var = [], []
        for v in node.values:
            if isinstance(v, ast.Constant):
                out.append(str(v.value))
            elif isinstance(v, ast.FormattedValue):
                p = _fv(v)
                out.append(p)
                var.append(ast.unparse(v.value))
        return "".join(out), var, "fstring"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _text(node.left), _text(node.right)
        if a is None and b is None:
            return None
        ta, va = a[:2] if a else ("{" + ast.unparse(node.left) + "}", [ast.unparse(node.left)])
        tb, vb = b[:2] if b else ("{" + ast.unparse(node.right) + "}", [ast.unparse(node.right)])
        return ta + tb, va + vb, "concat"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        a = _text(node.left)
        if a is None:
            return None
        return a[0], a[1] + [ast.unparse(node.right)], "percent"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        a = _text(node.func.value)
        if a is None:
            return None
        var = [ast.unparse(x) for x in node.args] + ["%s=%s" % (k.arg, ast.unparse(k.value)) for k in node.keywords]
        return a[0], a[1] + var, "format"
    return None


class _Parents(ast.NodeVisitor):
    def generic_visit(self, node):
        for ch in ast.iter_child_nodes(node):
            ch._p = node  # noqa: SLF001
        super().generic_visit(node)


def _docstring_ids(tree) -> set:
    ids = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            b = n.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
                ids.add(id(b[0].value))
    return ids


def _scope(node) -> str:
    names = []
    p = getattr(node, "_p", None)
    while p is not None:
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(p.name)
        p = getattr(p, "_p", None)
    return ".".join(reversed(names)) or "<module>"


def _doc_hint(node):
    """Dòng đầu docstring của hàm bao quanh: mô tả nghiệp vụ do người viết code ghi, rất có ích cho biên tập."""
    p = getattr(node, "_p", None)
    while p is not None:
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d = ast.get_docstring(p)
            return (d or "").strip().split("\n\n")[0].replace("\n", " ")[:300] or None
        p = getattr(p, "_p", None)
    return None


def _conditions(node) -> list[str]:
    conds, ch, p = [], node, getattr(node, "_p", None)
    while p is not None and not isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
        try:
            if isinstance(p, (ast.If, ast.While)) and ch is not p.test:
                t = ast.unparse(p.test)
                conds.append(("not (%s)" % t) if ch in p.orelse else t)
            elif isinstance(p, ast.IfExp) and ch is not p.test:
                t = ast.unparse(p.test)
                conds.append(("not (%s)" % t) if ch is p.orelse else t)
            elif isinstance(p, ast.BoolOp) and ch is not p.values[0]:
                conds.append("%s fallback of %s" % ("or" if isinstance(p.op, ast.Or) else "and", ast.unparse(p.values[0])[:80]))
            elif isinstance(p, ast.ExceptHandler):
                conds.append("except %s" % (ast.unparse(p.type) if p.type is not None else ""))
            elif isinstance(p, ast.match_case):
                conds.append("case %s" % ast.unparse(p.pattern))
        except Exception:  # noqa: BLE001
            pass
        ch, p = p, getattr(p, "_p", None)
    return [c[:200] for c in conds[:4]]


def _context(node):
    """(usage, sink, sink_arg, symbol) theo cha gần nhất. usage ∈ display|toast|button|prepared|compare|match|dict_key|
    log|exception|sql|regex|docstring|bare|key|ai_prompt."""
    ch, p = node, getattr(node, "_p", None)
    symbol = None
    sink, sink_arg = None, None
    hops = 0
    while p is not None and hops < 12:
        hops += 1
        if isinstance(p, ast.Compare):
            return "compare", None, None, symbol
        if isinstance(p, ast.arguments):
            return "prepared", None, None, symbol or "default-arg"
        if isinstance(p, (ast.Raise, ast.Assert)):
            return "exception", None, None, symbol
        if isinstance(p, ast.Subscript) and ch is p.slice:
            return "key", None, None, symbol
        if isinstance(p, ast.Dict):
            if ch in p.keys:
                return "dict_key", None, None, symbol
            i = p.values.index(ch) if ch in p.values else -1
            if i >= 0 and symbol is None:
                k = p.keys[i]
                symbol = ("dict[%r]" % k.value) if isinstance(k, ast.Constant) else ("dict[%s]" % ast.unparse(k)[:60] if k is not None else "dict[**]")
        if isinstance(p, ast.keyword):
            if symbol is None:
                symbol = "kw:%s" % p.arg
            if sink_arg is None:
                sink_arg = p.arg
        if isinstance(p, ast.Call):
            name = callname(p)
            if ch is p.func:
                ch, p = p, getattr(p, "_p", None)
                continue
            if sink_arg is None and ch in p.args:
                sink_arg = "arg%d" % p.args.index(ch)
            if name in LOG:
                return "log", name, sink_arg, symbol
            if name in MATCH:
                return ("regex" if name in {"compile", "search", "match", "fullmatch", "findall", "finditer", "sub", "subn"} else "match"), name, sink_arg, symbol
            if name in SQL:
                return "sql", name, sink_arg, symbol
            if name in BUTTON and sink_arg in ("arg0", "text"):
                return "button", name, sink_arg, symbol
            if name in TOAST and sink_arg in ("arg0", "text"):
                return "toast", name, sink_arg, symbol
            if name in SEND and sink_arg in ("arg0", "arg1", "text", "caption"):
                return "display", name, sink_arg, symbol
            if sink is None:
                sink = name
            if name in {"isinstance", "hasattr", "getattr", "setattr", "get", "pop", "setdefault"} and sink_arg in ("arg0", "arg1") and ch is (p.args[1] if len(p.args) > 1 else None):
                return "key", name, sink_arg, symbol
        if isinstance(p, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            tg = p.targets if isinstance(p, ast.Assign) else [p.target]
            if symbol is None:
                symbol = ", ".join(ast.unparse(t) for t in tg)[:80]
            break
        if isinstance(p, ast.Return):
            symbol = symbol or "return"
            break
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module, ast.stmt)):
            break
        ch, p = p, getattr(p, "_p", None)
    return "prepared", sink, sink_arg, symbol


def extract(rel: str, src: str):
    """Trả (occurrences, exceptions). occurrence là dict thô; snapshot gắn thêm thành phần, định danh, băm."""
    occ, exc = [], []
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [], [{"path": rel, "line": e.lineno, "kind": "syntax_error", "detail": str(e)[:200]}]
    _Parents().visit(tree)
    lines = src.splitlines()
    docs = _docstring_ids(tree)
    seen_inside = set()
    for node in ast.walk(tree):
        if id(node) in seen_inside or not _is_str_root(node):
            continue
        par = getattr(node, "_p", None)
        if par is not None and _is_str_root(par) and not (isinstance(par, ast.Call)):
            continue  # phần của một chuỗi nối lớn hơn: chuỗi gốc đã ghi
        if isinstance(par, ast.FormattedValue) or isinstance(par, ast.JoinedStr):
            continue
        for sub in ast.walk(node):
            if sub is not node:
                seen_inside.add(id(sub))
        t = _text(node)
        if t is None:
            continue
        text, variables, kind = t
        vi = has_vi(text)
        if id(node) in docs:
            if vi:
                occ.append(_mk(rel, node, lines, text, variables, kind, "docstring", None, None, None, src))
            continue
        usage, sink, sink_arg, symbol = _context(node)
        if isinstance(par, ast.Expr) and usage == "prepared":
            usage = "bare"
        if not vi:
            # chỉ giữ chuỗi không dấu khi chắc chắn hiện cho người dùng (nút/tin/thông báo nổi) và có chữ
            if usage not in ("display", "button", "toast") or not text.strip():
                continue
        if usage == "prepared" and text.lstrip().upper().startswith(SQL_START) and not vi:
            usage = "sql"
        r = _mk(rel, node, lines, text, variables, kind, usage, sink, sink_arg, symbol, src)
        occ.append(r)
        # chuỗi lồng trong biểu thức f-string/nối (ví dụ f"{'Có' if x else 'Không'}") là bản ghi riêng
        for sub in ast.walk(node):
            if sub is node or not _is_str_root(sub):
                continue
            sp = getattr(sub, "_p", None)
            if sp is not None and _is_str_root(sp) and not isinstance(sp, ast.Call):
                continue
            st = _text(sub)
            if st and has_vi(st[0]) and isinstance(sp, (ast.IfExp, ast.Call, ast.BoolOp, ast.Subscript, ast.Dict, ast.List, ast.Tuple)):
                rr = _mk(rel, sub, lines, st[0], st[1], st[2], "fragment", None, None, None, src)
                rr["fragment_of_line"] = node.lineno
                occ.append(rr)
                exc.append({"path": rel, "line": sub.lineno, "kind": "nested_fragment",
                            "detail": "chuỗi tiếng Việt lồng trong biểu thức của chuỗi khác (dòng %d); ghi riêng, bộ vá không tự sửa" % node.lineno})
        if kind in ("percent", "format") and any("**" in v or "*" == v[:1] for v in variables):
            exc.append({"path": rel, "line": node.lineno, "kind": "dynamic_format_args", "detail": "đối số format không tĩnh: " + ", ".join(variables)[:160]})
    return occ, exc


def _mk(rel, node, lines, text, variables, kind, usage, sink, sink_arg, symbol, src):
    ls, le = node.lineno, getattr(node, "end_lineno", node.lineno)
    cs, ce = node.col_offset, getattr(node, "end_col_offset", None)
    seg = _segment(lines, ls, le, cs, ce)
    patchable = kind in ("const", "fstring") and _is_one_literal(seg)
    return {
        "path": rel, "lang": "py", "node_kind": kind, "line_start": ls, "line_end": le, "col_start": cs, "col_end": ce,
        "display_text": text, "source_expression": seg[:600], "dynamic_variables": variables,
        "usage": usage, "sink": sink, "sink_arg": sink_arg, "symbol_name": symbol, "parent_symbol": _scope(node),
        "conditions": _conditions(node), "doc_hint": _doc_hint(node),
        "context_before": scrub("\n".join(x[:160] for x in lines[max(0, ls - 4):ls - 1])),
        "context_after": scrub("\n".join(x[:160] for x in lines[le:le + 3])),
        "patchable": patchable,
    }


def _segment(lines, ls, le, cs, ce):
    """Đoạn nguồn của nút AST. Cột của ast là offset BYTE UTF-8 (không phải ký tự): cắt trên bytes rồi giải mã."""
    if ce is None or ls < 1 or le > len(lines):
        return ""
    if ls == le:
        return lines[ls - 1].encode("utf-8")[cs:ce].decode("utf-8", "replace")
    first = lines[ls - 1].encode("utf-8")[cs:].decode("utf-8", "replace")
    last = lines[le - 1].encode("utf-8")[:ce].decode("utf-8", "replace")
    return "\n".join([first] + lines[ls:le - 1] + [last])


def _is_one_literal(seg: str) -> bool:
    """Đoạn nguồn là đúng MỘT literal (không phải nối ngầm nhiều literal) — điều kiện để bộ vá dry-run thay an toàn."""
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(seg).readline)
                if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.COMMENT)]
    except Exception:  # noqa: BLE001
        return False
    if len(toks) == 1 and toks[0].type == tokenize.STRING:
        return True
    fs = getattr(tokenize, "FSTRING_START", None)
    if fs is not None and toks and toks[0].type == fs:
        return sum(1 for t in toks if t.type == fs) == 1 and toks[-1].type == getattr(tokenize, "FSTRING_END", -1)
    return False
