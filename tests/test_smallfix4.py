"""SMALLFIX4 acceptance (round 0, written by Claude Opus; Codex/Sonnet must not edit it).

Spec: .coord/smallfix4/spec.md.  Four small items:

1. English client message prints "Đường X" and accented place names
   (db/send_message._listing_brief, shared by bot Gửi khách and web compose).
2. COPYLINK refusal toast wraps to 3 lines at 390 px (root cause: .toast is
   position:fixed with left:50%, so shrink-to-fit width is capped at half the
   viewport, app2.css .toast).
3. COPYLINK fallback sheet: link sits in an unstyled one-line <input class="tn-input">
   (no CSS rule exists for .tn-input), the link is cut.
4. Street/alley catalog names with broken spelling (data/danang_locations.json).

Items 2-3 run the real single page app in headless Chromium (390 x 844) against
the real webapp/server.py through the harness of tests/acceptance/multi (as UIFIX).
Tests check behaviour and geometry, not whole sentences (owner picks the wording).
"""
import json
import os
import pathlib
import re
import sys
import tempfile
import unicodedata

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="sf4_"), "t.db"))

import pytest  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CATALOG = ROOT / "data" / "danang_locations.json"


def _vietnamese_marked(text):
    """Characters that only Vietnamese spelling produces (đ or a combining tone/hat)."""
    out = []
    for ch in text:
        if ch in "đĐ":
            out.append(ch)
            continue
        if ord(ch) < 0x2000 and any(unicodedata.combining(c) for c in unicodedata.normalize("NFD", ch)):
            out.append(ch)
    return out


# =========================================================== 1. English street name
LISTING = {"id": 1, "parsed": {
    "street": "Đường An Dương Vương", "district": "Ngũ Hành Sơn",
    "building_name": "Tòa Mường Thanh", "bedrooms": 2.0, "property_type": "apartment",
    "price_vnd": 12_000_000.0, "area_m2": 60.0}}


def _brief(listing, lang):
    from db import send_message
    return send_message._listing_brief(listing, lang)


def test_en_listing_line_drops_duong_prefix():
    """Lỗi: bản en in nguyên 'Đường An Dương Vương' (5/10 căn trong DB có street lưu kèm
    'Đường' vì tên danh mục có tiền tố đó).  Luật (bài đăng ngoại ngữ 30/10, đã có trong
    post_template qua fold_place_name(street=True)): bỏ tiền tố 'Đường'."""
    out = _brief(LISTING, "en")
    assert not re.search(r"(?i)\bđường\b|\bduong\s+an\b", out), out
    assert "An Duong Vuong" in out, out


def test_en_listing_line_lowercase_duong_prefix_also_dropped():
    """Lỗi: tiền tố viết thường 'đường ...' (parser/AI có thể lưu thế) cũng phải bỏ."""
    listing = {"id": 2, "parsed": dict(LISTING["parsed"], street="đường Hồ Nghinh",
                                        building_name=None)}
    out = _brief(listing, "en")
    assert "Ho Nghinh" in out and not re.search(r"(?i)\b(đường|duong)\b", out), out


def test_en_listing_line_has_no_vietnamese_marks():
    """Lỗi: quận/tòa/đường in có dấu trong tin tiếng Anh.  Luật TPLEN mục 2 + bài đăng
    30/10: địa danh bỏ dấu (fold_place_name) — 'Ngu Hanh Son', 'Toa Muong Thanh'."""
    out = _brief(LISTING, "en")
    assert not _vietnamese_marked(out), (out, _vietnamese_marked(out))
    assert "Ngu Hanh Son" in out and "Muong Thanh" in out, out


def test_en_full_message_has_no_duong():
    """Cả tin gửi khách bản en (đường dùng chung bot = web) không còn 'Đường'."""
    from db import send_message
    client = {"name": "John", "gender": None, "language": "en"}
    msg = send_message.build_client_message(client, [LISTING], "", "en")
    assert "Đường" not in msg and "đường" not in msg, msg
    assert "An Duong Vuong" in msg, msg


@pytest.mark.parametrize("vnd,want", [(12_000_000.0, "VND 12M/month"),
                                      (12_500_000.0, "VND 12.5M/month"),
                                      (800_000.0, "VND 800k/month")])
def test_en_listing_price_matches_tplen_form(vnd, want):
    """Chủ dự án 09/11: giá tin Gửi khách bản en theo dạng TPLEN 'VND 12M/month'
    (hiện '12M ₫/month').  Cùng làm tròn money.format_vnd như TPLEN mục 2."""
    listing = {"id": 3, "parsed": dict(LISTING["parsed"], price_vnd=vnd)}
    out = _brief(listing, "en")
    assert want in out and "₫" not in out, out
    from listings import templates_core
    assert templates_core._english_price(vnd) + "/month" == want, "one English price rule"


def test_vi_listing_line_unchanged():
    """Chốt hồi quy (xanh): bản vi giữ nguyên tên đường có dấu như đã lưu."""
    out = _brief(LISTING, "vi")
    assert "Đường An Dương Vương" in out and "Ngũ Hành Sơn" in out, out


def test_bot_and_web_use_the_same_message_builder():
    """Bot = web (xanh): bot Gửi khách và web compose cùng gọi một hàm, sửa một chỗ là đủ."""
    from db import send_message, send_rules
    from broker_clients import feat_sendclient
    assert feat_sendclient._build_client_message is send_message.build_client_message
    assert feat_sendclient._listing_brief is send_message._listing_brief
    assert send_rules.build_client_message is send_message.build_client_message


# =========================================================== 4. catalog names
def _catalog_names():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    out = []
    for sec in ("streets", "alleys"):
        for e in data[sec]:
            if not e.get("name"):
                continue
            out.append((sec, "name", e["name"], e))
            for a in e.get("aliases") or []:
                if a and a != e["name"]:
                    out.append((sec, "alias", a, e))
    return data, out


def _bad(rule):
    _, names = _catalog_names()
    return sorted({n for _sec, _kind, n, _e in names if rule(n)})


def test_catalog_names_single_spaced_and_prefix_not_glued():
    """Lỗi: 'Đường  B1', 'Đường  B2' (hai dấu cách), 'ĐườngNguyễn  Gia Thiều' (dính chữ)."""
    bad = _bad(lambda n: "  " in n or n != n.strip() or re.match(r"(?i)^đường(?=[^\s\d])", n))
    assert not bad, bad


def test_catalog_names_not_all_caps():
    """Lỗi: 'ĐƯỜNG AN HẢl 9', 'HẺM 141 HÙNG VƯƠNG' viết hoa cả tên."""
    def caps(n):
        letters = [c for c in n if c.isalpha()]
        return len(letters) >= 4 and sum(c.isupper() for c in letters) >= len(letters) - 1
    bad = _bad(caps)
    assert not bad, bad


def test_catalog_words_have_no_broken_case():
    """Lỗi: chữ hoa/thường lẫn trong một từ: 'HẢl' (l thường thay I), 'KIệt'."""
    def broken(n):
        for w in re.split(r"[\s\-’'/().]+", n):
            if not w or w.isupper() or not any(c.isalpha() for c in w) or any(c.isdigit() for c in w):
                continue
            letters = [c for c in w if c.isalpha()]
            if any(a.islower() and b.isupper() for a, b in zip(letters, letters[1:])):
                return True
            if len(letters) >= 3 and letters[0].isupper() and letters[1].isupper() and \
                    any(c.islower() for c in letters[2:]):
                return True
        return False
    bad = _bad(broken)
    assert not bad, bad


def test_catalog_names_start_capital_and_no_trailing_period():
    """Lỗi: 'hẻm 36 lê thánh tông', 'hẻm Trần Phú', 'cầu Đảo Xanh' (chữ đầu thường);
    tên rác 'đường bê tông', 'đường đến cà phê bao long', 'Đường minor unclass.',
    'Cầu Bản Btct.' (xóa hẳn, chủ dự án 09/11)."""
    bad = _bad(lambda n: n[:1].islower() or n.rstrip().endswith("."))
    assert not bad, bad


JUNK = ("đường bê tông", "đường đến cà phê bao long", "Đường minor unclass.", "Cầu Bản Btct.")
JUNK_WAYS = ("way/559948608", "way/559948757", "way/559949652", "way/1444672168",
             "way/596649587", "way/471879748")


def test_catalog_junk_names_deleted():
    """Chủ dự án quyết 09/11: bốn tên rác XOÁ HẲN (cả mục, cả way, cả khoá street_spread)."""
    data, names = _catalog_names()
    left = sorted({n for _s, _k, n, _e in names if n in JUNK})
    ways = sorted({w for sec in ("streets", "alleys") for e in data[sec]
                   for w in (e.get("osm_ids") or []) if w in JUNK_WAYS})
    spread = json.loads((ROOT / "data" / "street_spread.json").read_text(encoding="utf-8"))
    keys = sorted(k for k in spread.get("entries", {}) if k in JUNK)
    assert not left and not ways and not keys, (left, ways, keys)


def test_catalog_street_names_stay_unique():
    """Danh mục hiện không có hai đường cùng tên (gộp nhiều way vào osm_ids).  Ngoại lệ đã
    đo (spec mục 4, 09/11): 'Đường Nguyễn Gia Thiều' ở Hội An và ở Điện Bàn Đông cách ~16 km
    là hai đường khác nhau, được giữ hai mục.  Không tên nào khác được trùng."""
    data, _ = _catalog_names()
    seen, dup = set(), []
    for e in data["streets"]:
        if not e.get("name"):
            continue
        key = re.sub(r"\s+", " ", e["name"]).strip()
        (dup.append(key) if key in seen else seen.add(key))
    assert not [d for d in dup if d != "Đường Nguyễn Gia Thiều"], dup
    assert dup.count("Đường Nguyễn Gia Thiều") <= 1, dup


def test_nguyen_gia_thieu_kept_as_two_places():
    """Đo 09/11: mục cũ (15.823, 108.339) gần phường Hội An; mục lỗi (15.962, 108.259) gần
    Điện Bàn Đông, cách ~16 km -> khác nơi, chỉ sửa chữ, giữ riêng toạ độ và way."""
    data, _ = _catalog_names()
    rows = [e for e in data["streets"] if e.get("name") == "Đường Nguyễn Gia Thiều"]
    by_way = {w: e for e in rows for w in e.get("osm_ids") or []}
    assert {"way/118575973", "way/585686709", "way/373366639"} <= set(by_way), \
        [(e["name"], e.get("osm_ids")) for e in rows]
    old, fixed = by_way["way/118575973"], by_way["way/373366639"]
    assert old is not fixed, "different places must stay two entries"
    assert abs(fixed["lat"] - 15.9618052) < 1e-6 and abs(old["lat"] - 15.8229579) < 1e-6


FIXED = {  # osm way -> name it must belong to after the fix (spec mục 4, bảng sửa)
    "way/829050571": "Đường An Hải 9",
    "way/658014831": "Đường B1",
    "way/658014832": "Đường B2",
    "way/373366639": "Đường Nguyễn Gia Thiều",
    "way/594131265": "Hẻm 141 Hùng Vương",
    "way/206842155": "Kiệt 93 Nguyễn Duy Hiệu",
    "way/830580315": "Hẻm 36 Lê Thánh Tông",
    "way/199241736": "Hẻm Trần Phú",
    "way/642417282": "Cầu Đảo Xanh",
}


@pytest.mark.parametrize("way,name", sorted(FIXED.items()))
def test_catalog_fixed_entry_keeps_its_osm_way(way, name):
    """Sửa tên không được làm mất đường: way OSM vẫn nằm trong danh mục, dưới tên đã sửa,
    và tên sửa nằm trong aliases của mục đó."""
    data, _ = _catalog_names()
    owners = [e for sec in ("streets", "alleys") for e in data[sec] if way in (e.get("osm_ids") or [])]
    assert len(owners) == 1, (way, [o.get("name") for o in owners])
    assert owners[0]["name"] == name, (way, owners[0]["name"])
    assert name in (owners[0].get("aliases") or []), owners[0].get("aliases")


def test_catalog_keeps_duong_prefix_convention():
    """Chốt (xanh): lượt này KHÔNG bỏ tiền tố 'Đường' của ~2878 tên danh mục (quy ước
    nguồn OSM; bản en bỏ tiền tố lúc in, mục 1)."""
    data, _ = _catalog_names()
    n = sum(1 for e in data["streets"] if (e.get("name") or "").startswith("Đường "))
    assert n >= 2870, n


# =========================================================== 2-3. mini app (Chromium 390 px)
pw = pytest.importorskip("playwright.sync_api")
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
from mt_harness import Harness, Mini  # noqa: E402

FAIL_CLIPBOARD = r"""
(() => {
  Object.defineProperty(navigator, 'clipboard', { configurable: true,
    value: { writeText() { return Promise.reject(new Error('denied')); } } });
  document.execCommand = function () { return false; };
})();
"""


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, **kw):
        m = Mini(h, broker, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def test_en_send_bot_equals_web_street_and_price(h):
    """Bot = web (chủ dự án 09/11): cùng căn có street 'Đường An Dương Vương', tin en của bot
    (Gửi khách -> Sao chép) và của web (POST /api/share) có cùng dòng căn: không 'Đường',
    bỏ dấu, giá 'VND 12M/month'."""
    import db as _db
    me = h.broker(9406)
    lid = _db.create_listing(
        me, status="submitted", photo_file_ids=["ph-sf4en"],
        raw_text="Cho thue can ho, lien he 0905123456",
        parsed={"street": "Đường An Dương Vương", "district": "Ngũ Hành Sơn", "bedrooms": 2.0,
                "property_type": "apartment", "price_vnd": 12_000_000.0, "area_m2": 60.0,
                "primary_phone": "0905123456"}, missing_fields=[])
    cid = h.client(me)
    h.compose(me, cid, [lid], "en")
    bot_msg, _ = h.copy(me)
    status, body = h.web_send(me, cid, [lid], lang="en")
    assert status == 200 and bot_msg, (status, body, bot_msg)
    web_msg = body.get("message") or ""

    def line(msg):
        rows = [r.strip() for r in re.sub(r"<[^>]+>", "", msg).splitlines() if r.strip().startswith("1.")]
        assert rows, msg
        return rows[0]
    assert line(bot_msg) == line(web_msg), (line(bot_msg), line(web_msg))
    got = line(web_msg)
    assert "An Duong Vuong" in got and "VND 12M/month" in got, got
    assert not re.search(r"(?i)\bđường\b", got) and not _vietnamese_marked(got), got


def _open_detail(m, lid):
    m.open(f"/listings/{lid}")
    m.wait("[data-copy-link]", "copy-link row on listing detail")


def _toast_box(m):
    m.page.wait_for_selector("#toast:not([hidden])", state="visible", timeout=4000)
    return m.page.evaluate("""() => {
      const t = document.getElementById('toast'), cs = getComputedStyle(t), r = t.getBoundingClientRect();
      const lh = parseFloat(cs.lineHeight), pad = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom);
      return {text: t.textContent, w: r.width, h: r.height, left: r.left, right: r.right,
              lines: Math.round((r.height - pad) / lh), vw: innerWidth};
    }""")


REFUSALS = [  # (case, listing kwargs, status) — every COPYLINK refusal a broker can hit
    ("no_price", {"price": None}, None),
    ("no_photo", {"photos": False}, None),
    ("draft", {"price": None}, "draft"),
    ("pending_info", {}, "pending_info"),
    ("deposited", {}, "deposited"),
    ("rented", {}, "rented"),
    ("expired", {}, "expired"),
]


APPROVED = {"no_price": "Căn chưa có giá, điền giá để chép link.",
            "no_photo": "Căn chưa có ảnh, thêm ảnh để chép link."}


@pytest.mark.parametrize("case,kw,status", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_copylink_refusal_toast_fits_two_lines_at_390(h, mini, case, kw, status):
    """Lỗi tái hiện: toast lý do (thiếu giá/nháp...) xuống 3 dòng ở 390 px.  Gốc: .toast
    position:fixed; left:50% nên bề rộng co theo nội dung bị chặn ở nửa màn hình (~195 px).
    Luật: mọi toast lý do của Sao chép link ≤ 2 dòng ở 390 px."""
    me = h.broker(9401)
    lid = h.listing(me, "SF4" + case.upper(), **kw)
    if status:
        h.set_status(lid, status)
    m = mini(me)
    _open_detail(m, lid)
    m.page.locator(".view:not([hidden]) [data-copy-link]").first.click()
    t = _toast_box(m)
    assert t["text"].strip(), t
    assert t["lines"] <= 2, t
    # Chủ dự án 09/11: câu ngắn.  Hai câu duyệt nguyên văn; các lý do khác cùng kiểu
    # (đề xuất trong spec mục 2): ngắn, nói việc chép link.
    if case in APPROVED:
        assert t["text"].strip() == APPROVED[case], t
    else:
        assert len(t["text"].strip()) <= 50 and "chép link" in t["text"], t
    assert t["left"] >= 0 and t["right"] <= t["vw"], t


def test_long_toast_uses_the_screen_width(h, mini):
    """Gốc lỗi (đo cơ chế, không đo câu chữ): toast có chữ dài phải được rộng gần hết
    khung (≥ 300 px ở 390 px), không bị chặn ở nửa màn hình."""
    me = h.broker(9402)
    lid = h.listing(me, "SF4WIDE")
    m = mini(me)
    _open_detail(m, lid)
    assert m.page.evaluate("() => !!(window.TrueNestUI && TrueNestUI.toast)"), "UI.toast not reachable"
    m.page.evaluate("() => TrueNestUI.toast('Căn đang ở trạng thái nháp. Điền đủ thông tin "
                    "trước khi sao chép link.')")
    t = _toast_box(m)
    assert t["w"] >= 300, t


def _fallback_link(h, mini, uid, tag):
    me = h.broker(uid)
    lid = h.listing(me, tag)
    m = mini(me)
    m.page.add_init_script(FAIL_CLIPBOARD)
    _open_detail(m, lid)
    m.page.locator(".view:not([hidden]) [data-copy-link]").first.click()
    m.page.wait_for_selector("body .sheet [data-copy-link-url]", state="visible", timeout=4000)
    m.settle(200)
    return m


def test_fallback_sheet_shows_the_whole_link(h, mini):
    """Lỗi tái hiện: khi không chép được, sheet hiện link trong <input class="tn-input">
    một dòng không có CSS (lớp tn-input không tồn tại), link bị cắt.  Luật: link hiện đủ
    (xuống dòng, không phần nào bị ẩn), nằm trong khung 390 px."""
    m = _fallback_link(h, mini, 9403, "SF4FALL")
    g = m.page.evaluate("""() => {
      const el = document.querySelector('.sheet [data-copy-link-url]');
      const text = ('value' in el && el.tagName !== 'DIV') ? el.value : el.textContent;
      const r = el.getBoundingClientRect();
      return {text, sw: el.scrollWidth, cw: el.clientWidth, sh: el.scrollHeight, ch: el.clientHeight,
              left: r.left, right: r.right, vw: innerWidth};
    }""")
    assert "/s/" in g["text"] and len(g["text"]) > 40, g
    assert g["sw"] <= g["cw"] + 1, ("link cut horizontally", g)
    assert g["sh"] <= g["ch"] + 1, ("link cut vertically", g)
    assert g["left"] >= 0 and g["right"] <= g["vw"], g


def test_fallback_link_is_selected_whole_and_selectable(h, mini):
    """Luật: chọn được cả chuỗi (đang chọn sẵn toàn bộ, user-select không bị tắt)."""
    m = _fallback_link(h, mini, 9404, "SF4SEL")
    s = m.page.evaluate("""() => {
      const el = document.querySelector('.sheet [data-copy-link-url]');
      const cs = getComputedStyle(el);
      const isField = el.tagName === 'INPUT' || el.tagName === 'TEXTAREA';
      const text = isField ? el.value : el.textContent;
      const sel = isField ? el.value.substring(el.selectionStart, el.selectionEnd)
                          : String(window.getSelection());
      return {text, sel, us: cs.userSelect || cs.webkitUserSelect};
    }""")
    assert s["us"] != "none", s
    assert s["sel"].strip() == s["text"].strip(), s


def test_fallback_link_uses_token_font_and_colour(h, mini):
    """Lỗi: ô link không có CSS nên dùng phông/màu mặc định của trình duyệt.  Luật: phông
    của app (Be Vietnam Pro hoặc JetBrains Mono) và màu chữ = token --c-text."""
    m = _fallback_link(h, mini, 9405, "SF4TOK")
    s = m.page.evaluate("""() => {
      const el = document.querySelector('.sheet [data-copy-link-url]');
      const probe = document.createElement('span'); probe.style.color = 'var(--c-text)';
      el.parentNode.appendChild(probe);
      const want = getComputedStyle(probe).color; probe.remove();
      const cs = getComputedStyle(el);
      return {font: cs.fontFamily, color: cs.color, want};
    }""")
    assert re.search(r"Be Vietnam Pro|JetBrains Mono", s["font"]), s
    assert s["color"] == s["want"], s
