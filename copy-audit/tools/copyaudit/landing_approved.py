"""Tách câu landing: đã duyệt (A01–A11, B01–B10, C01 trong standards/approved-content-other.md) / lời thoại demo
(C02–C03: tài liệu duyệt ghi «Không sửa … lời thoại demo») / còn lại (chưa duyệt, được biên tập)."""
from __future__ import annotations

import html
import re
from pathlib import Path

from .textutil import norm

DEMO_FILES = ("webapp/static/landing/demo.js", "webapp/static/landing/demos.json", "landing/src/js/home-1.js",
              "landing/src/js/home-2.js", "landing/src/js/home-3.js", "landing/src/js/home-4.js")
_CODE = re.compile(r"^(?:[A-C]\d{2}(?:\.\d+)*[a-z]?\s*[:—-]\s*)")


def _clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\*\*|__|`", "", s)
    return norm(s).strip(" .:;,·—-→")


def load(root: Path):
    p = root / "standards" / "approved-content-other.md"
    if not p.exists():
        return {}
    pieces, cur = {}, None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Phạm vi chưa duyệt"):
            break
        m = re.match(r"^#{3,4}\s+([A-C]\d{2}(?:\.\d+)?)", line)
        if m:
            cur = m.group(1)
            continue
        if not cur or not line.strip() or line.startswith("#"):
            continue
        t = re.sub(r"^\s*[-*]\s+", "", line)
        cells = [c for c in t.split("|") if c.strip() and not set(c.strip()) <= set("-: ")] if "|" in t else [t]
        for c in cells:
            c = _CODE.sub("", c.strip())
            for v in {c, c.split(": ", 1)[-1]}:
                v = _clean(v)
                if len(v) >= 2:
                    pieces.setdefault(v.lower(), cur)
    return pieces


def match(r, pieces):
    """Trả mã mục duyệt nếu câu (bỏ thẻ HTML) bằng một mảnh duyệt, hoặc là đoạn con của một mảnh duyệt (≥ 4 ký tự)."""
    t = _clean(r["display_text"]).lower()
    if not t:
        return None
    if t in pieces:
        return pieces[t]
    if len(t) >= 4:
        for k, v in pieces.items():
            if t in k:
                return v
    return None
