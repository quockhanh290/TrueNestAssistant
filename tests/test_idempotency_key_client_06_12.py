"""Cong kiem 06/12: moi loi goi api2.js toi route idempotent=True phai gui header Idempotency-Key.

Loi goc: saveContacts goi PUT /api/profile/contacts khong co header -> server tra 400
idempotency_key_required, mini app bao "Yeu cau can ma gui lai an toan".
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "webapp" / "server.py"
API2 = ROOT / "webapp" / "static" / "v2" / "api2.js"


def _norm(path):
    return re.sub(r"\{[^}]*\}", "{}", path.split("?")[0])


def idempotent_routes():
    tree = ast.parse(SERVER.read_text(encoding="utf-8"))
    out = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Route"):
            continue
        if not any(k.arg == "idempotent" and isinstance(k.value, ast.Constant) and k.value.value is True
                   for k in node.keywords):
            continue
        if len(node.args) >= 2 and all(isinstance(a, ast.Constant) for a in node.args[:2]):
            out.add((node.args[0].value, _norm(node.args[1].value)))
    return out


def _call_text(src, start):
    """Tra ve doan tu 'request(' toi dau ngoac dong tuong ung (bo qua ngoac trong chuoi)."""
    depth, i, quote = 0, start, None
    while i < len(src):
        c = src[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "'\"`":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return src[start:i + 1]
        i += 1
    return src[start:]


def js_calls():
    src = API2.read_text(encoding="utf-8")
    calls = []
    for m in re.finditer(r"\brequest\(\s*'([A-Z]+)'\s*,\s*", src):
        text = _call_text(src, m.start() + len("request"))
        rest = text[m.end() - m.start() - len("request") + 0:]
        # bieu thuc duong dan: chuoi ' ... ' noi bang + toi dau phay cap ngoai cung
        parts, i, tmpl = [], 0, ""
        while i < len(rest):
            if rest[i] == "'":
                j = i + 1
                while rest[j] != "'":
                    j += 2 if rest[j] == "\\" else 1
                tmpl += rest[i + 1:j]
                i = j + 1
            elif rest[i] == "+":
                i += 1
            elif rest[i] in " \n\t":
                i += 1
            elif rest[i] == ",":
                break
            else:  # bieu thuc khong phai chuoi: seg(x) / encodeURIComponent(x)...
                depth = 0
                while i < len(rest) and not (depth == 0 and rest[i] in ",+"):
                    depth += rest[i] == "("
                    depth -= rest[i] == ")"
                    i += 1
                tmpl += "{}"
        line = src.count("\n", 0, m.start()) + 1
        calls.append((m.group(1), _norm(tmpl), "Idempotency-Key" in text, line))
    return calls


def test_parser_finds_enough():
    assert len(idempotent_routes()) > 30
    assert len(js_calls()) > 50


def test_idempotent_routes_called_with_key():
    routes = idempotent_routes()
    missing = [f"{m} {p} (api2.js:{ln})" for m, p, has, ln in js_calls() if (m, p) in routes and not has]
    assert not missing, "Loi goi thieu Idempotency-Key: " + "; ".join(missing)


def test_save_contacts_sends_key():
    hits = [c for c in js_calls() if (c[0], c[1]) == ("PUT", "/api/profile/contacts")]
    assert hits and all(c[2] for c in hits)