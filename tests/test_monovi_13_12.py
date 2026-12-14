"""MONOVI 13/12 (Khanh: «ra xem font Mono trong app hien thi loi tieng Viet thi sua luon»). Mono chi danh cho so mono nho / ma ASCII:
(1) moi khai bao @font-face 'JetBrains Mono' co du tep (vietnamese + latin), co unicode-range, tep ton tai, chi weight 500;
(2) khong quy tac nao dung mono voi weight khac 500 (khong to dam gia);
(3) tren cac man chinh khong phan tu nao co chu Viet co dau ma duoc ve bang mono (computed style, 390px, ban sang)."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
from pathlib import Path

import pytest

import test_emptycode_13_12 as ec
from test_emptycode_13_12 import world, _open  # noqa: F401  (fixture world)

STATIC = Path(__file__).resolve().parents[1] / "webapp" / "static"
FACE = re.compile(r"@font-face\s*\{([^}]*JetBrains Mono[^}]*)\}", re.S)
VI_START = "U+0102"
MONO_DECL = re.compile(r"font:\s*(\d{3})\s+[^;}]*?(?:var\(--(?:f-mono|s3-mono)[^)]*\)|JetBrains Mono)")


def _css_files():
    return sorted(p for p in STATIC.rglob("*.css"))


def _faces():
    out = []
    for p in _css_files():
        text = p.read_text(encoding="utf-8")
        for m in FACE.finditer(text):
            out.append((p, m.group(1)))
    return out


def test_every_mono_declaration_has_vietnamese_and_latin_files_with_ranges():
    by_file = {}
    for p, body in _faces():
        by_file.setdefault(p, []).append(body)
    assert len(by_file) >= 5, sorted(str(x.relative_to(STATIC)) for x in by_file)   # v2/tokens, v3/v3, v3/share3, kho, landing
    for p, bodies in by_file.items():
        name = str(p.relative_to(STATIC))
        srcs = [re.search(r"url\(([^)]+)\)", b).group(1) for b in bodies]
        assert any("500-vietnamese" in s for s in srcs), (name, "thieu tep vietnamese -> chu Viet roi ve phong he thong")
        assert any("500-latin" in s for s in srcs), (name, "thieu tep latin")
        for b, s in zip(bodies, srcs):
            assert "unicode-range" in b, (name, s, "khong co unicode-range: mat sau thang mat truoc, chu Viet mat glyph")
            assert re.search(r"font-weight:\s*500\b", b), (name, s, "mono chi co weight 500")
            f = STATIC / s.strip("'\"").replace("/static/", "", 1)
            assert f.is_file(), (name, "tep khong ton tai", s)


def test_vietnamese_face_covers_vietnamese_range_and_latin_covers_latin1():
    for p, body in _faces():
        src = re.search(r"url\(([^)]+)\)", body).group(1)
        rng = re.search(r"unicode-range:\s*([^;}]*)", body).group(1)
        if "vietnamese" in src:
            assert "U+1EA0-1EF9" in rng and "U+0102-0103" in rng and "U+0110-0111" in rng, (p.name, rng)
        else:
            assert "U+0000-00FF" in rng, (p.name, rng)


def test_no_rule_uses_mono_with_a_weight_other_than_500():
    bad = []
    seen = 0
    for p in _css_files():
        text = p.read_text(encoding="utf-8")
        for m in MONO_DECL.finditer(text):
            seen += 1
            if m.group(1) != "500":
                bad.append((p.name, m.group(0)[:80]))
    assert seen >= 10, seen        # khong pass rong
    assert not bad, bad


SCREENS = ["/settings/post", "/profile/upgrade", "/profile", "/admin", "/help/all", "/dashboard", "/listings/1/post",
           "/clients", "/me", "/shares", "/viewings", "/settings/kho", "/market", "/admin/ops", "/admin/pilot"]
SCAN = """() => { const re = /[ăâđêôơưàáạảãấầẩẫậắằẳẵặèéẹẻẽếềểễệìíịỉĩòóọỏõốồổỗộớờởỡợùúụủũứừửữựỳýỵỷỹ]/i; const out = []; let mono = 0;
 for (const e of document.querySelectorAll('body *')) {
  const cs = getComputedStyle(e); const first = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim();
  if (!(first === 'JetBrains Mono' || first === 'monospace' || first === 'ui-monospace')) continue;
  const own = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  if (!own || e.getClientRects().length === 0) continue;
  mono++;
  if (re.test(own)) out.push({c: e.tagName + '.' + (typeof e.className === 'string' ? e.className : ''), t: own.slice(0, 40), kind: 'vi'});
  if (cs.fontWeight !== '500') out.push({c: e.tagName + '.' + (typeof e.className === 'string' ? e.className : ''), t: own.slice(0, 40), kind: 'weight ' + cs.fontWeight});
 } return {bad: out, mono: mono}; }"""


def test_no_vietnamese_text_is_rendered_in_mono_on_main_screens(world):
    problems, total_mono, pages = [], 0, 0
    for r in SCREENS:
        ctx, page = _open(world, "/v3" + r, ec.FULL, {}, wait="body")
        page.wait_for_timeout(700)
        res = page.evaluate(SCAN)
        ctx.close()
        pages += 1
        total_mono += res["mono"]
        problems += [(r, x) for x in res["bad"]]
    assert pages == len(SCREENS)
    assert total_mono >= 1, "quet khong thay phan tu mono nao: bo quet hong"   # /help/all co lenh mono
    assert not problems, problems


def test_scanner_can_go_red(world):
    """Dat mono len mot nhan tieng Viet bang style tiem vao: bo quet phai bat duoc (chung minh test co kha nang do)."""
    ctx, page = _open(world, "/v3/dashboard", ec.FULL, {}, wait="body")
    page.add_style_tag(content="h1,.v3-h1,.tn-sec{font-family:'JetBrains Mono',monospace !important;font-weight:700 !important}")
    page.evaluate("() => { const h = document.createElement('p'); h.className = 'zz'; h.textContent = 'Xem thử bài đăng'; document.body.appendChild(h); }")
    page.add_style_tag(content=".zz{font-family:'JetBrains Mono',monospace}")
    res = page.evaluate(SCAN)
    ctx.close()
    assert any(x["kind"] == "vi" for x in res["bad"]), res
