"""Trích chữ từ HTML (trang, partial, mẫu), Markdown pháp lý và tệp prompt văn bản."""
from __future__ import annotations

import re
from html.parser import HTMLParser

from . import js_extract
from .textutil import has_vi, scrub

ATTRS = {"placeholder", "title", "aria-label", "alt", "value", "content", "label", "data-tip", "data-title", "aria-description"}
SKIP_TAGS = {"style"}


class _H(HTMLParser):
    def __init__(self, rel, src):
        super().__init__(convert_charrefs=True)
        self.rel, self.src = rel, src
        self.starts = [0] + [m.end() for m in re.finditer("\n", src)]
        self.stack, self.occ, self.exc = [], [], []
        self.script_start = None

    def _off(self):
        ln, col = self.getpos()
        return self.starts[ln - 1] + col

    def _where(self):
        parts = []
        for tag, attrs in self.stack[-4:]:
            a = dict(attrs)
            sel = tag + ("#" + a["id"] if a.get("id") else "") + ("." + a["class"].split()[0] if a.get("class") else "")
            parts.append(sel)
        return " > ".join(parts) or "<root>"

    def handle_starttag(self, tag, attrs):
        if tag not in ("br", "img", "input", "meta", "link", "hr", "source", "wbr"):
            self.stack.append((tag, attrs))
        if tag == "script":
            self.script_start = None
        ln, _ = self.getpos()
        for k, v in attrs:
            if v and k in ATTRS and has_vi(v):
                self.occ.append(self._rec("html_attr", v, ln, ln, "attr:%s" % k, tag, raw_ok=False))
            elif v and has_vi(v) and k.startswith("data-"):
                self.occ.append(self._rec("html_attr", v, ln, ln, "attr:%s" % k, tag, raw_ok=False))
        if tag == "script":
            self.script_start = self.starts[ln - 1] + self.getpos()[1] + len(self.get_starttag_text() or "")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag == "script" and self.script_start is not None:
            end = self._off()
            body = self.src[self.script_start:end]
            base_line = self.src.count("\n", 0, self.script_start)
            o, e = js_extract.extract(self.rel, body, base_line=base_line, base_off=self.script_start)
            for r in o:
                r["lang"] = "html_script"
            self.occ += o
            self.exc += e
            self.script_start = None
        while self.stack:
            t, _ = self.stack.pop()
            if t == tag:
                break

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] in SKIP_TAGS | {"script"}:
            return
        if not data.strip() or not has_vi(data):
            return
        ln, col = self.getpos()
        off = self.starts[ln - 1] + col
        raw_ok = self.src[off:off + len(data)] == data
        lead = len(data) - len(data.lstrip())
        text = data.strip()
        r = self._rec("html_text", text, ln + data[:lead].count("\n"), ln + data.rstrip().count("\n"), "text", self.stack[-1][0] if self.stack else None, raw_ok)
        if raw_ok:
            s0 = off + lead
            r["offset_start"], r["offset_end"] = s0, s0 + len(text)
        else:
            self.exc.append({"path": self.rel, "line": ln, "kind": "html_entity_text",
                             "detail": "đoạn chữ có ký tự thực thể (&...;), bộ vá không tự sửa"})
        self.occ.append(r)

    def _rec(self, kind, text, ls, le, symbol, tag, raw_ok):
        lines = self.src.splitlines()
        return {
            "path": self.rel, "lang": "html", "node_kind": kind, "line_start": ls, "line_end": le, "col_start": None,
            "col_end": None, "display_text": text, "source_expression": scrub((lines[ls - 1] if ls - 1 < len(lines) else "")[:600]),
            "dynamic_variables": re.findall(r"\{\{[^}]*\}\}|<!--n:[^>]*-->", text), "usage": "display", "sink": tag,
            "sink_arg": None, "symbol_name": symbol, "parent_symbol": self._where(), "conditions": [], "doc_hint": None,
            "context_before": scrub("\n".join(x.strip()[:160] for x in lines[max(0, ls - 3):ls - 1])),
            "context_after": scrub("\n".join(x.strip()[:160] for x in lines[le:le + 2])),
            "patchable": raw_ok and kind == "html_text",
        }


def html_extract(rel: str, src: str):
    h = _H(rel, src)
    try:
        h.feed(src)
        h.close()
    except Exception as e:  # noqa: BLE001
        return h.occ, h.exc + [{"path": rel, "line": h.getpos()[0], "kind": "html_parse_error", "detail": str(e)[:200]}]
    return h.occ, h.exc


def block_extract(rel: str, src: str, lang: str):
    """Markdown/văn bản: mỗi khối (cách nhau bằng dòng trống) có chữ tiếng Việt là một bản ghi. symbol = tiêu đề gần nhất."""
    occ = []
    lines = src.splitlines()
    heading = "<đầu tệp>"
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].strip():
            j += 1
        block = "\n".join(lines[i:j])
        if block.lstrip().startswith("#"):
            heading = block.lstrip("# ").split("\n")[0][:120]
        if has_vi(block):
            occ.append({
                "path": rel, "lang": lang, "node_kind": "%s_block" % lang, "line_start": i + 1, "line_end": j,
                "col_start": None, "col_end": None, "display_text": block, "source_expression": "",
                "dynamic_variables": re.findall(r"\{[^{}]+\}|<<\w+>>|__[A-Z_]+__", block), "usage": "prepared",
                "sink": None, "sink_arg": None, "symbol_name": "section:%s" % heading, "parent_symbol": heading,
                "conditions": [], "doc_hint": None, "context_before": "", "context_after": "", "patchable": False,
            })
        i = j
    return occ, []
