"""Trích chuỗi từ JavaScript (mini app, landing, cầu Zalo) bằng một bộ phân tích từ vựng (lexer), không dùng regex thuần.

Lexer xử lý: chú thích // và /* */, chuỗi '..' ".." có ký tự thoát, template literal `..${expr}..` lồng nhau, regex literal
(đoán theo token đứng trước như mọi lexer JS), số, toán tử. Mỗi chuỗi có chữ tiếng Việt thành một bản ghi kèm ngữ cảnh:
hàm được gọi (T, emptyState, route...), khoá thuộc tính (label:, placeholder:), biến được gán, có bị so sánh không.
Chuỗi bọc trong T()/esc()/addressText() lấy ngữ cảnh của chỗ dùng kết quả (ghi cả chuỗi hàm bọc trong sink_chain).
Cũng dùng được cho JSON (JSON là biểu thức JS hợp lệ).
"""
from __future__ import annotations

import re

from .textutil import has_vi, is_texty, scrub

PUNCT3 = ("===", "!==", "**=", "...", "<<=", ">>=", ">>>", "&&=", "||=", "??=")
PUNCT2 = ("=>", "==", "!=", "<=", ">=", "&&", "||", "??", "?.", "++", "--", "+=", "-=", "*=", "/=", "%=", "&=", "|=",
          "^=", "**", "<<", ">>")
REGEX_AFTER_WORD = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw", "instanceof", "yield", "await"}
_ESC = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


class Tok:
    __slots__ = ("t", "v", "s", "e", "line", "cooked", "parts")

    def __init__(self, t, v, s, e, line, cooked=None, parts=None):
        self.t, self.v, self.s, self.e, self.line, self.cooked, self.parts = t, v, s, e, line, cooked, parts

    def __repr__(self):
        return "Tok(%s,%r,%d)" % (self.t, self.v[:20], self.line)


def _cook(raw: str) -> str:
    out, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c != "\\" or i + 1 >= len(raw):
            out.append(c)
            i += 1
            continue
        n = raw[i + 1]
        if n in _ESC:
            out.append(_ESC[n])
            i += 2
        elif n == "u" and raw[i + 2:i + 3] == "{":
            j = raw.find("}", i)
            out.append(chr(int(raw[i + 3:j], 16)))
            i = j + 1
        elif n == "u":
            out.append(chr(int(raw[i + 2:i + 6], 16)))
            i += 6
        elif n == "x":
            out.append(chr(int(raw[i + 2:i + 4], 16)))
            i += 4
        elif n == "\n":
            i += 2
        else:
            out.append(n)
            i += 2
    s = "".join(out)
    # cặp surrogate viết bằng hai lần \u (emoji) -> một ký tự thật
    return s.encode("utf-16", "surrogatepass").decode("utf-16", "replace")


class LexError(Exception):
    pass


class Lexer:
    def __init__(self, src: str):
        self.src = src
        self.n = len(src)
        self.starts = [0] + [m.end() for m in re.finditer("\n", src)]

    def line_of(self, off: int) -> int:
        lo, hi = 0, len(self.starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    def col_of(self, off: int) -> int:
        return off - self.starts[self.line_of(off) - 1]

    def lex(self, pos=0, stop_at_brace=False, nested=None):
        """Trả (tokens, pos_end, nested_tokens). nested_tokens gom token của các ${} bên trong template (mọi tầng)."""
        src, n, toks = self.src, self.n, []
        nested = nested if nested is not None else []
        depth = 0
        while pos < n:
            c = src[pos]
            if c in " \t\r\n﻿ ":
                pos += 1
                continue
            if src.startswith("//", pos):
                j = src.find("\n", pos)
                pos = n if j < 0 else j
                continue
            if src.startswith("/*", pos):
                j = src.find("*/", pos + 2)
                if j < 0:
                    raise LexError("chú thích /* không đóng ở dòng %d" % self.line_of(pos))
                pos = j + 2
                continue
            if c in "'\"":
                j = pos + 1
                while j < n and src[j] != c:
                    if src[j] == "\\":
                        j += 2
                        continue
                    if src[j] == "\n":
                        raise LexError("chuỗi không đóng ở dòng %d" % self.line_of(pos))
                    j += 1
                raw = src[pos + 1:j]
                toks.append(Tok("str", raw, pos, j + 1, self.line_of(pos), cooked=_cook(raw)))
                pos = j + 1
                continue
            if c == "`":
                tok, pos = self._template(pos, nested)
                toks.append(tok)
                continue
            if c == "/" and self._regex_ok(toks):
                j, cls = pos + 1, False
                while j < n:
                    ch = src[j]
                    if ch == "\\":
                        j += 2
                        continue
                    if ch == "\n":
                        raise LexError("regex không đóng ở dòng %d" % self.line_of(pos))
                    if ch == "[":
                        cls = True
                    elif ch == "]":
                        cls = False
                    elif ch == "/" and not cls:
                        break
                    j += 1
                j += 1
                while j < n and src[j].isalpha():
                    j += 1
                toks.append(Tok("re", src[pos:j], pos, j, self.line_of(pos)))
                pos = j
                continue
            if c.isalpha() or c in "_$" or ord(c) > 127:
                j = pos + 1
                while j < n and (src[j].isalnum() or src[j] in "_$" or ord(src[j]) > 127):
                    j += 1
                toks.append(Tok("id", src[pos:j], pos, j, self.line_of(pos)))
                pos = j
                continue
            if c.isdigit() or (c == "." and pos + 1 < n and src[pos + 1].isdigit()):
                j = pos + 1
                while j < n and (src[j].isalnum() or src[j] in "._"):
                    j += 1
                toks.append(Tok("num", src[pos:j], pos, j, self.line_of(pos)))
                pos = j
                continue
            if stop_at_brace:
                if c == "{":
                    depth += 1
                elif c == "}":
                    if depth == 0:
                        return toks, pos, nested
                    depth -= 1
            for p in PUNCT3 + PUNCT2:
                if src.startswith(p, pos):
                    toks.append(Tok("p", p, pos, pos + len(p), self.line_of(pos)))
                    pos += len(p)
                    break
            else:
                toks.append(Tok("p", c, pos, pos + 1, self.line_of(pos)))
                pos += 1
        if stop_at_brace:
            raise LexError("${ không đóng")
        return toks, pos, nested

    @staticmethod
    def _regex_ok(toks):
        if not toks:
            return True
        last = toks[-1]
        if last.t in ("num", "str", "tpl", "re"):
            return False
        if last.t == "id":
            return last.v in REGEX_AFTER_WORD
        return last.v not in (")", "]")

    def _template(self, pos, nested):
        src, n = self.src, self.n
        j = pos + 1
        parts, buf_start = [], j
        while j < n:
            ch = src[j]
            if ch == "\\":
                j += 2
                continue
            if ch == "`":
                parts.append(("s", src[buf_start:j], buf_start))
                tok = Tok("tpl", src[pos:j + 1], pos, j + 1, self.line_of(pos), parts=parts)
                tok.cooked = "".join(_cook(p[1]) if p[0] == "s" else "${" + p[1].strip() + "}" for p in parts)
                return tok, j + 1
            if ch == "$" and src.startswith("${", j):
                parts.append(("s", src[buf_start:j], buf_start))
                inner, end, _ = self.lex(j + 2, stop_at_brace=True, nested=nested)
                nested.append(inner)
                parts.append(("e", src[j + 2:end], j + 2))
                j = end + 1
                buf_start = j
                continue
            j += 1
        raise LexError("template literal không đóng ở dòng %d" % self.line_of(pos))


COMPARE = {"===", "==", "!==", "!="}
MATCH_CALLS = {"indexOf", "includes", "startsWith", "endsWith", "test", "match", "replace", "replaceAll", "split",
               "search", "querySelector", "querySelectorAll", "getAttribute", "setAttribute", "hasAttribute", "closest",
               "matches", "getItem", "setItem", "removeItem", "addEventListener", "getElementById", "has", "get", "set",
               "delete", "lastIndexOf"}
LOG_CALLS = {"log", "warn", "error", "info", "debug", "trace"}
TOAST_CALLS = {"toast", "showToast", "showAlert", "showConfirm", "showPopup", "alert", "confirm", "notify", "snack"}
TEXT_PROPS = {"textContent", "innerText", "innerHTML", "title", "placeholder", "value", "label", "alt", "ariaLabel"}
WRAPPERS = {"T", "t", "tr", "_t", "esc", "escape", "escHtml", "addressText", "String", "trim", "toUpperCase"}


def _callee(toks, k):
    """Tên hàm ứng với dấu '(' ở chỉ số k (UI.emptyState -> 'UI.emptyState')."""
    if k <= 0:
        return None
    t = toks[k - 1]
    if t.t != "id":
        return None
    name = t.v
    if k >= 3 and toks[k - 2].v in (".", "?.") and toks[k - 3].t == "id":
        return toks[k - 3].v + "." + name
    return name


def _context(toks, i):
    """(usage, callee, arg_index, prop_key, assign_target, ternary) cho chuỗi ở toks[i] qua quét lùi có đếm ngoặc."""
    prev = toks[i - 1] if i > 0 else None
    nxt = toks[i + 1] if i + 1 < len(toks) else None
    usage = None
    if (prev is not None and (prev.v in COMPARE or prev.v == "case")) or (nxt is not None and nxt.v in COMPARE):
        usage = "compare"
    if nxt is not None and nxt.v == ":" and prev is not None and prev.v in ("{", ","):
        return "dict_key", None, None, None, None, False
    if prev is not None and prev.v == "[" and nxt is not None and nxt.v == "]" and i >= 2 and (toks[i - 2].t == "id" or toks[i - 2].v in (")", "]")):
        usage = usage or "key"
    if (prev is not None and prev.v == "in") or (nxt is not None and nxt.v == "in"):
        usage = "key"
    depth, commas, j = 0, 0, i - 1
    prop = target = None
    ternary = False
    while j >= 0:
        t = toks[j]
        v = t.v if t.t == "p" else None
        if v in (")", "]", "}"):
            depth += 1
        elif v in ("(", "[", "{"):
            if depth == 0:
                if v == "(":
                    name = _callee(toks, j)
                    if name:
                        base = name.split(".")[-1]
                        if base in LOG_CALLS and name.split(".")[0] == "console":
                            return "log", name, commas, prop, target, ternary
                        if base in MATCH_CALLS:
                            return usage or "match", name, commas, prop, target, ternary
                        if base in TOAST_CALLS:
                            return usage or "toast", name, commas, prop, target, ternary
                        return usage or "display", name, commas, prop, target, ternary
                    if j > 0 and toks[j - 1].t == "id" and toks[j - 1].v in ("if", "while", "switch"):
                        return usage or "compare", None, None, prop, target, ternary
                break
            depth -= 1
        elif depth == 0 and t.t == "p":
            if v == ",":
                commas += 1
            elif v == ":" and prop is None and commas == 0:
                kt = toks[j - 1] if j > 0 else None
                if kt is not None and kt.t in ("id", "str"):
                    if any(x.v == "?" for x in toks[max(0, j - 30):j] if x.t == "p"):
                        ternary = True
                    else:
                        prop = kt.v if kt.t == "id" else kt.cooked
            elif v in ("=", "+=") and target is None and commas == 0:
                tt = toks[j - 1] if j > 0 else None
                if tt is not None and tt.t == "id":
                    target = tt.v
                break
            elif v == "?":
                ternary = True
            elif v == ";":
                break
        elif depth == 0 and t.t == "id" and t.v == "return" and commas == 0:
            target = target or "return"
            break
        j -= 1
    if prop in TEXT_PROPS or target in TEXT_PROPS:
        return usage or "display", None, None, prop, target, ternary
    return usage or "prepared", None, None, prop, target, ternary


def _enclosing_paren(toks, i):
    depth, j = 0, i - 1
    while j >= 0:
        v = toks[j].v if toks[j].t == "p" else None
        if v in (")", "]", "}"):
            depth += 1
        elif v in ("(", "[", "{"):
            if depth == 0:
                return j if v == "(" else None
            depth -= 1
        elif depth == 0 and v == ";":
            return None
        j -= 1
    return None


def _outer(toks, i, usage, callee, argi, prop, target, ternary):
    """Chuỗi bọc trong T()/esc()/addressText(): ngữ cảnh thật là chỗ dùng kết quả của hàm bọc."""
    chain = [callee]
    hops = 0
    while callee and callee.split(".")[-1] in WRAPPERS and hops < 4:
        k = _enclosing_paren(toks, i)
        if k is None:
            break
        start = k - 3 if k >= 3 and toks[k - 2].v in (".", "?.") else k - 1
        u2, c2, a2, p2, t2, te2 = _context(toks, start)
        if u2 in ("compare", "match", "key", "dict_key", "log"):
            usage = u2
        callee, argi, i = c2, a2, start
        prop, target, ternary = prop or p2, target or t2, ternary or te2
        chain.append(c2)
        hops += 1
    return usage, callee, argi, prop, target, ternary, [c for c in chain if c]


def _fn_names(toks):
    """Tên hàm bao quanh mỗi token (function name / name: function / var name = function)."""
    names = [None] * len(toks)
    stack = []
    depth = 0
    pending = None
    paren = 0
    wait_body = False
    for idx, t in enumerate(toks):
        if t.t == "id" and t.v == "function":
            nm = None
            if idx + 1 < len(toks) and toks[idx + 1].t == "id":
                nm = toks[idx + 1].v
            elif idx >= 2 and toks[idx - 1].v in ("=", ":") and toks[idx - 2].t in ("id", "str"):
                nm = toks[idx - 2].v if toks[idx - 2].t == "id" else toks[idx - 2].cooked
            pending = nm or "<anon>"
            wait_body, paren = True, 0
        elif t.t == "p" and t.v == "=>":
            pending, wait_body, paren = pending or "<arrow>", True, 0
        elif t.t == "p":
            if t.v == "(" and wait_body:
                paren += 1
            elif t.v == ")" and wait_body:
                paren -= 1
            elif t.v == "{":
                if wait_body and paren <= 0:
                    stack.append((pending, depth))
                    wait_body, pending = False, None
                depth += 1
            elif t.v == "}":
                depth -= 1
                while stack and stack[-1][1] >= depth:
                    stack.pop()
            elif wait_body and paren <= 0 and t.v in (";", ",", ")"):
                wait_body, pending = False, None
        names[idx] = ".".join(n for n, _ in stack if n not in (None, "<anon>", "<arrow>")) or None
    return names


def _routes(toks):
    """Gợi ý màn: chuỗi đầu của App.route('/path', ...) gần nhất phía trước."""
    out, cur = [None] * len(toks), None
    for i, t in enumerate(toks):
        if t.t == "str" and i >= 4 and toks[i - 1].v == "(" and toks[i - 2].v == "route" and toks[i - 3].v == ".":
            cur = t.cooked
        out[i] = cur
    return out


def extract(rel: str, src: str, base_line: int = 0, base_off: int = 0, lang: str = "js"):
    occ, exc = [], []
    lx = Lexer(src)
    try:
        top, _, nested = lx.lex(0)
    except LexError as e:
        return [], [{"path": rel, "line": base_line + 1, "kind": "lex_error", "detail": str(e)}]
    except (ValueError, IndexError) as e:
        return [], [{"path": rel, "line": base_line + 1, "kind": "lex_error", "detail": "escape lỗi: %s" % e}]
    lines = src.splitlines()
    for seq in [top] + nested:
        fns = _fn_names(seq)
        routes = _routes(seq)
        for i, t in enumerate(seq):
            if t.t not in ("str", "tpl"):
                continue
            text = t.cooked
            if not has_vi(text):
                continue
            usage, callee, argi, prop, target, ternary = _context(seq, i)
            usage, callee, argi, prop, target, ternary, chain = _outer(seq, i, usage, callee, argi, prop, target, ternary)
            if usage == "prepared" and chain and chain[0].split(".")[-1] in ("T", "t", "tr", "_t"):
                usage = "display"
            ls = lx.line_of(t.s)
            le = lx.line_of(t.e - 1)
            dyn = [p[1].strip() for p in (t.parts or []) if p[0] == "e"]
            symbol = (prop and "prop:%s" % prop) or (target and ("return" if target == "return" else "var:%s" % target)) or None
            r = {
                "path": rel, "lang": lang, "node_kind": "js_template" if t.t == "tpl" else "js_string",
                "line_start": base_line + ls, "line_end": base_line + le,
                "col_start": lx.col_of(t.s), "col_end": lx.col_of(t.e - 1) + 1, "offset_start": base_off + t.s,
                "offset_end": base_off + t.e,
                "display_text": text, "source_expression": src[max(0, t.s - 80):min(len(src), t.e + 60)].strip()[:600],
                "dynamic_variables": dyn, "usage": usage, "sink": callee, "sink_arg": None if argi is None else "arg%d" % argi,
                "symbol_name": symbol, "parent_symbol": fns[i] or "<file>", "conditions": ["ternary branch"] if ternary else [],
                "route_hint": routes[i], "doc_hint": None, "sink_chain": chain,
                "context_before": scrub("\n".join(x[:160] for x in lines[max(0, ls - 3):ls - 1])),
                "context_after": scrub("\n".join(x[:160] for x in lines[le:le + 2])),
                "patchable": True,
            }
            if t.t == "tpl" and any(p[0] == "e" and ("`" in p[1] or "'" in p[1] or '"' in p[1]) for p in t.parts):
                exc.append({"path": rel, "line": base_line + ls, "kind": "template_nested_strings",
                            "detail": "template literal có chuỗi lồng trong ${}; chuỗi lồng ghi riêng, cần đọc cả hai khi biên tập"})
            occ.append(r)
    return occ, exc


def json_extract(rel: str, src: str):
    """Chuỗi tiếng Việt trong JSON, kèm đường dẫn khoá (a.b[2].vi) làm symbol_name/locale_key."""
    occ = []
    lx = Lexer(src)
    try:
        toks, _, _ = lx.lex(0)
    except LexError as e:
        return [], [{"path": rel, "line": 1, "kind": "lex_error", "detail": str(e)}]
    path, idx_stack = [], []
    pending_key = None
    for i, t in enumerate(toks):
        if t.t == "p" and t.v in ("{", "["):
            if pending_key is not None:
                path.append(pending_key)
            elif idx_stack and idx_stack[-1] is not None:
                path.append("[%d]" % idx_stack[-1])
            else:
                path.append("")
            idx_stack.append(0 if t.v == "[" else None)
            pending_key = None
        elif t.t == "p" and t.v in ("}", "]"):
            if idx_stack:
                idx_stack.pop()
            if path:
                path.pop()
        elif t.t == "p" and t.v == ",":
            if idx_stack and idx_stack[-1] is not None:
                idx_stack[-1] += 1
            pending_key = None
        elif t.t == "str" and i + 1 < len(toks) and toks[i + 1].v == ":":
            pending_key = t.cooked
        elif t.t == "str":
            key = pending_key if pending_key is not None else ("[%d]" % idx_stack[-1] if idx_stack and idx_stack[-1] is not None else "")
            full = ".".join(p for p in path + [key] if p).replace(".[", "[")
            pending_key = None
            if not has_vi(t.cooked):
                continue
            ls = lx.line_of(t.s)
            occ.append({
                "path": rel, "lang": "json", "node_kind": "json_value", "line_start": ls, "line_end": lx.line_of(t.e - 1),
                "col_start": lx.col_of(t.s), "col_end": lx.col_of(t.e - 1) + 1, "offset_start": t.s, "offset_end": t.e,
                "display_text": t.cooked, "source_expression": src[t.s:t.e][:600], "dynamic_variables": [],
                "usage": "prepared", "sink": None, "sink_arg": None, "symbol_name": full, "locale_key": full,
                "parent_symbol": ".".join(p for p in path if p) or "<root>", "conditions": [], "doc_hint": None,
                "context_before": "", "context_after": "", "patchable": True,
            })
    return occ, []


def string_tokens(src: str):
    """Mọi chuỗi (đã giải mã) trong một tệp JS/JSON, dùng cho bảng phụ thuộc."""
    try:
        toks, _, nested = Lexer(src).lex(0)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for seq in [toks] + nested:
        for i, t in enumerate(seq):
            if t.t in ("str", "tpl"):
                out.append((t, seq, i))
    return out


def is_ui_text(s: str) -> bool:
    return is_texty(s)
