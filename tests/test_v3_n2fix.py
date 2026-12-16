"""UI v3 N2-fix (Khanh duyệt 23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

So với mẫu ui/mock-v3-broker-2026-11-23/ 02 (danh sách), 03 (chi tiết), 08 (lưới) và ảnh code hiện tại
ui/mock-v3-broker-2026-11-23/code-n2/ (01-chat-s, 03-luoi-s, 09-chi-tiet-con-trong-s, 12-canxem-s).
Nguồn mẫu: ui/mock-v3-hybrid-2026-11-16/screens.js (list() dòng 63-73, detail() dòng 79-97).

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.
Bộ chạy node + cây HTML tái dùng tests/test_v3_n2.py (import, không sửa). Phạm vi code: webapp/static/v3/*
(pages-listings.js, pages-canxem.js, v3.css) + webapp/api.py get_listings (CHỈ THÊM khoá).

HỢP ĐỒNG (người code theo đúng tên class / thuộc tính dưới đây):
 A. ĐẦU TRANG GỌN /listings (chế độ thường): danh sách bắt đầu ≈ y150 như mẫu 02.
   A1. Trong trang (.v3-page.v3-llist) KHÔNG có <h1> (tiêu đề do thanh đầu Telegram/router vẽ), KHÔNG có
       role="tablist" / .v3-tabs (Trang chia sẻ, Bài đăng không chiếm hàng riêng).
   A2. Con trực tiếp của .v3-llist đứng trước #listings-list (bỏ qua phần tử có thuộc tính hidden) đúng 2 phần tử
       theo thứ tự: .v3-lhead (một hàng) rồi #chips (.v3-chips). Dòng đếm "N căn" (#l-sum) nếu còn thì nằm SAU danh sách.
   A3. .v3-lhead (viết sẵn trong innerHTML ban đầu của trang, không dựng sau) chứa: ô tìm (input[type=search] hoặc nút [data-search-open]), nút [data-select-start],
       link data-go="/listings/new" có aria-label chứa "Thêm căn". CSS .v3-lhead: display:flex, không flex-wrap:wrap.
   A4. Ngân sách chiều cao đọc từ v3.css (+ biến trong tokens.css/v3.css): padding-top .v3-page
       + (.v3-lhead: margin/padding dọc + max height|min-height của mọi class con trong .v3-lhead)
       + (.v3-chips: margin/padding dọc + height|min-height của .v3-chip) <= 110px
       (= y150 của mẫu trừ 40px thanh đầu Telegram). Khai báo đặt ở bộ chọn đơn `.X`, `.v3-lhead .X`,
       `.v3-llist .X` hoặc `.v3-page .X` (bộ đọc CSS của test chỉ hiểu các dạng này). Ảnh 390px vẫn là cổng cuối.
 B. SỐ ĐẾM CHIP: chip "Tất cả" = tổng status_counts (khi máy chủ trả), nếu không có thì total. KHÔNG cộng
    status_group_counts (nhóm "inactive" chứa "rented" -> cộng đôi: nguyên nhân gốc của "Tất cả 17" trên 14 căn).
    Số này bằng "N căn" hiển thị.
 C. CHIP MỚI. Máy chủ GET /api/listings thêm (giữ mọi khoá cũ):
      chip_counts = {"soon": n, "attn": n}, tính trên CÙNG tập với status_counts (bỏ lọc status), một lượt duyệt;
      mỗi item: soon = availability(parsed, status)["state"] == "dated" (available_from > hôm nay; thuê/cọc/xoá/hết hạn
      không tính); attn = status còn trống (submitted/uncertain/active) và tuổi tin >= FRESHNESS_TIERS[1][0] (=14) ngày
      theo db.matching.freshness (confirmed_at -> updated_at -> created_at); age_days = freshness(row)["age_days"].
    v3: chip theo thứ tự Tất cả, Còn trống, Sắp trống <soon>, Cần chú ý <attn>, rồi Đã thuê, Nuôi thú cưng (v2 có).
    Bấm Sắp trống / Cần chú ý: lọc PHÍA MÁY KHÁCH theo cờ item.soon / item.attn, không gọi lại /api/listings,
    chip mang aria-pressed="true"; bấm Tất cả hiện lại đủ.
 D. DÒNG CĂN (mọi kiểu): .v3-lr__l1 = đường (cleanLabel(street)); không có đường thì title. .v3-lr__l2 =
    "<bedroom_label> · <diện tích> m² · <UI.areaLabel>" (bỏ mục thiếu, không WC, không icon cụt).
    .v3-lr__l3 = "<trạng thái> · <tên môi giới từ GET /api/profile name>" với trạng thái = "Sắp trống" nếu item.soon,
    "Cần xác nhận" nếu item.attn, ngược lại UI.listingStatus(l).label. .v3-lr__side = giá + <span class="v3-age">
    "<age_days> ngày"</span> (thêm class is-late khi item.attn); KHÔNG có .v3-st trong cột phải (giá một dòng ở
    kiểu lưới). Chấm trạng thái <i class="v3-dot v3-dot--(open|soon|attn|rented)"> nằm TRONG .v3-lr__ph (góc ảnh).
    CSS: .v3-lr__pr có white-space:nowrap; có luật `.v3-lr__ph .v3-dot` với position:absolute.
 E. CHI TIẾT: .tn-facts có đúng 8 ô (phần tử con có data-field), nhãn Phòng ngủ, Phòng tắm, Diện tích, Nội thất,
    View, Thú cưng, Trống từ, Cọc, mỗi ô có <svg>; CSS .tn-facts lưới 4 cột (2 hàng). Chip so giá thị trường
    (.tn-mk, chữ từ market.label_vi) hiện khi API có `market` và đứng trước liên hệ; `market` null -> không có chip.
    Thẻ chủ nhà .v3-who: avatar .v3-av (1-2 chữ cái in hoa), chữ "Chủ nhà", nút <button data-call="<landlord_phone>">
    chữ hoặc aria-label "Gọi chủ nhà" (UI.bindCalls -> PF.openTel). Nút đáy: main "Gửi khách", secondary "Hẹn xem".
 F. CẦN XEM: h1 (.v3-h1), chú thích (.cx-sum), đầu nhóm (.tn-sec) có cùng lề trái = margin-left của thẻ (.tn-grp)
    trong .cx-page.v3-page (tính margin-left + padding-left; khai báo trong v3.css ở bộ chọn
    `.cx-page.v3-page .X`, bộ đọc tính thứ tự: app2.css `.X` -> v3.css `.X` -> `.v3-page > .X` -> `.cx-page.v3-page .X`).
Luật v3 (không #hex, không fetch/location/window.Telegram, không /v2) kiểm ở test_v3_n2.test_static_gate_on_n2_sources.

Chạy: python -m pytest tests/test_v3_n2fix.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import os
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

import test_v3_n2 as n2  # bộ chạy node + cây HTML; chỉ dùng, không sửa

ROOT = Path(__file__).resolve().parents[1]
V3, V2 = n2.V3, n2.V2
needs_node = n2.needs_node
tree, go_nodes, buttonish = n2.tree, n2.go_nodes, n2.buttonish
DAY = 86400
BROKER = "Kevin Do"   # = n2.EMPTY["/api/profile"]["name"]


# --------------------------------------------------------------------------
# Đọc CSS (bộ đọc nhỏ, chỉ bộ chọn đơn giản)
# --------------------------------------------------------------------------
def _strip_at_blocks(css):
    out, i = [], 0
    while True:
        m = re.compile(r"@(media|supports|container)[^{]*\{").search(css, i)
        if not m:
            out.append(css[i:])
            return "".join(out)
        out.append(css[i:m.start()])
        depth, j = 1, m.end()
        while j < len(css) and depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        i = j


def css_rules(path):
    css = _strip_at_blocks(re.sub(r"/\*.*?\*/", "", Path(path).read_text(encoding="utf-8"), flags=re.S))
    rules = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        decls = []
        for d in body.split(";"):
            if ":" in d:
                k, v = d.split(":", 1)
                decls.append((k.strip().lower(), v.strip()))
        for one in sel.split(","):
            rules.append((" ".join(one.replace(">", " > ").split()), decls))
    return rules


V3_RULES = css_rules(V3 / "v3.css")


def _vars():
    out = {}
    for f in (V3 / "tokens.css", V3 / "v3.css"):
        for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+)", Path(f).read_text(encoding="utf-8")):
            out.setdefault(k, v.strip())
    return out


VARS = _vars()


def resolve(v):
    for _ in range(5):
        v2 = re.sub(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]+))?\)", lambda m: VARS.get(m.group(1), m.group(2) or "0"), v)
        if v2 == v:
            break
        v = v2
    return v.replace("!important", "").strip()


def px(v):
    v = resolve(v)
    if v in ("0", "auto", "none", ""):
        return 0.0
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)px", v)
    assert m, "không đọc được độ dài CSS %r (dùng px hoặc var() tới px)" % v
    return float(m.group(1))


def side(value, which):
    """Giá trị một cạnh của shorthand margin/padding."""
    parts = resolve(value).split()
    if not parts:
        return "0"
    top, right = parts[0], parts[1] if len(parts) > 1 else parts[0]
    bottom = parts[2] if len(parts) > 2 else top
    left = parts[3] if len(parts) > 3 else right
    return {"top": top, "right": right, "bottom": bottom, "left": left}[which]


def box(rules, selectors, kind, which):
    """margin|padding cạnh which, khai báo cuối thắng theo thứ tự (rules, selectors)."""
    val = "0"
    for rs in rules:
        for want in selectors:
            for sel, decls in rs:
                if sel != want:
                    continue
                for k, v in decls:
                    if k == kind:
                        val = side(v, which)
                    elif k == "%s-%s" % (kind, which):
                        val = v
                    elif which in ("left", "right") and k == kind + "-inline":
                        p = resolve(v).split()
                        val = p[0] if which == "left" or len(p) == 1 else p[1]
                    elif which == "left" and k == kind + "-inline-start":
                        val = v
                    elif which in ("top", "bottom") and k == kind + "-block":
                        p = resolve(v).split()
                        val = p[0] if which == "top" or len(p) == 1 else p[1]
    return px(val)


def height_of(cls, scopes=("", ".v3-lhead ", ".v3-llist ", ".v3-page ")):
    best = 0.0
    for sel, decls in V3_RULES:
        if sel in [s + "." + cls for s in scopes]:
            for k, v in decls:
                if k in ("height", "min-height"):
                    try:
                        best = max(best, px(v))
                    except AssertionError:
                        pass
    return best


def decls_for(sel_pred):
    return [(sel, dict(d)) for sel, d in V3_RULES if sel_pred(sel)]


# --------------------------------------------------------------------------
# Dữ liệu giả
# --------------------------------------------------------------------------
NOW = int(time.time())


def item(i, status="submitted", soon=False, attn=False, age=2, street=None, district="Sơn Trà"):
    st = "Đường Thử %d" % i if street is None else street
    return {"id": "L%d" % i, "title": "2PN · %s, %s" % (st, district) if st else "Căn hộ 2PN", "price_vnd": 12_500_000 + i * 100_000,
            "bedrooms": 2, "bedroom_label": "2PN", "bathrooms": 1, "area_m2": 70, "district": district, "ward": "",
            "street": st, "status": status, "photo_count": 1,
            "photos": [{"thumbnail": "https://img.test/L%d-t.jpg" % i, "web_url": "https://img.test/L%d.jpg" % i}],
            "has_post": True, "created_at": NOW - age * DAY - 3600, "updated_at": NOW - age * DAY - 3600,
            "confirmed_at": NOW - age * DAY - 3600, "quality_score": 80, "amenities": [], "highlights": [],
            "missing_required": [], "soon": soon, "attn": attn, "age_days": age,
            "needs_refresh": False, "refresh_days": None}


def group_counts(sc):
    from db import listing_rules
    return listing_rules.status_group_counts(sc)


def reply(items, sc, chip=None):
    body = {"items": items, "total": len(items), "status_counts": sc, "status_group_counts": group_counts(sc)}
    if chip is not None:
        body["chip_counts"] = chip
    return {"/api/listings": body, "/api/send/listings": {"items": [{"id": x["id"]} for x in items], "max_listings": 5}}


# 7 còn trống thường + 2 sắp trống + 2 cần chú ý + 3 đã thuê + 2 nháp = 16
FLAG_ITEMS = ([item(i) for i in range(1, 8)] + [item(8, soon=True), item(9, soon=True)] +
              [item(10, attn=True, age=17), item(11, attn=True, age=20)] +
              [item(i, status="rented", age=30) for i in (12, 13, 14)] + [item(15, status="draft"), item(16, status="draft")])
FLAG_SC = {"submitted": 11, "rented": 3, "draft": 2}
FLAG_REPLY = reply(FLAG_ITEMS, FLAG_SC, {"soon": 2, "attn": 2})


def v3(tmp_path, path, **kw):
    return n2.v3(tmp_path, path, **kw)


def page_node(html):
    t = tree(html)
    pages = [n for n in t.nodes if "v3-llist" in n.cls]
    assert pages, "không thấy .v3-page.v3-llist"
    return t, pages[0]


def rows(html):
    return [n for n in tree(html).nodes if re.fullmatch(r"/listings/L\d+", n.attrs.get("data-go", ""))]


def part(row, cls):
    found = [k for k in row.walk() if cls in k.cls]
    assert found, "%s: dòng thiếu .%s" % (row.attrs.get("data-go"), cls)
    return found[0]


def chips(html):
    """Chip lọc = <button class="v3-chip"> (DOM giả in nội dung #chips nối sau trang, nên tìm toàn cây)."""
    t = tree(html)
    assert [n for n in t.nodes if n.attrs.get("id") == "chips"], "thiếu #chips"
    return [n for n in t.nodes if n.tag == "button" and "v3-chip" in n.cls]


def list_gets(urls):
    return [u[1] for u in urls if u[0] == "GET" and u[1].startswith("/api/listings")]


# ==========================================================================
# A. Đầu trang gọn
# ==========================================================================
@needs_node
def test_a_list_head_has_no_h1_no_tab_row(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY)
    _, page = page_node(r["html"])
    inside = list(page.walk())
    assert not [n for n in inside if n.tag == "h1"], "đầu trang còn <h1> lớn (mẫu 02 không có)"
    assert not [n for n in inside if n.attrs.get("role") == "tablist" or "v3-tabs" in n.cls], \
        "hàng tab Căn hộ/Trang chia sẻ/Bài đăng vẫn chiếm hàng riêng"


@needs_node
def test_a_only_head_row_then_chips_before_list(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY)
    _, page = page_node(r["html"])
    before = []
    for c in page.children:
        if c.attrs.get("id") == "listings-list":
            break
        if "hidden" not in c.attrs:
            before.append(c)
    desc = [(c.tag, sorted(c.cls), c.attrs.get("id")) for c in before]
    # Bản đồ trang 23/11 09:12 (93c72699, sau test này 22/11): hai lối Căn đã gửi / Bài đăng sẵn nằm DƯỚI thanh lọc.
    assert len(before) == 3 and "v3-lhead" in before[0].cls and before[1].attrs.get("id") == "chips" \
        and "data-lnav" in before[2].attrs, \
        "trước danh sách chỉ được: .v3-lhead, #chips rồi [data-lnav]; đang có %s" % desc


@needs_node
def test_a_head_row_holds_search_select_and_add(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY)
    t = tree(r["html"])
    heads = [n for n in t.nodes if "v3-lhead" in n.cls]
    assert heads, "thiếu .v3-lhead"
    kids = list(heads[0].walk())
    assert any((k.tag == "input" and k.attrs.get("type") == "search") or "data-search-open" in k.attrs for k in kids), \
        "ô tìm phải gộp vào hàng đầu"
    assert any("data-select-start" in k.attrs for k in kids), "nút Chọn để gửi phải ở hàng đầu"
    # EMPTYCODE 13/12 (PA B): nút + tròn rời hàng đầu, thành dòng «+ Thêm căn» đầu nhóm bên dưới (data-addrow).
    assert not [k for k in kids if k.attrs.get("data-go") == "/listings/new"], "nút + tròn không còn ở hàng đầu"
    assert [n for n in t.nodes if "data-addrow" in n.attrs and n.attrs.get("data-go") == "/listings/new"], "thiếu dòng + Thêm căn"
    d = {}
    for sel, decl in decls_for(lambda s: s == ".v3-lhead"):
        d.update(decl)
    assert d.get("display") == "flex" and "wrap" not in d.get("flex-wrap", "nowrap").replace("nowrap", ""), d


@needs_node
def test_a_head_height_budget_from_css(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY)
    t = tree(r["html"])
    head = [n for n in t.nodes if "v3-lhead" in n.cls][0]
    rs = [V3_RULES]
    page_top = box(rs, [".v3-page", ".v3-llist", ".v3-page.v3-llist"], "padding", "top")
    inner = max([height_of(c) for k in head.walk() for c in k.cls] + [height_of("v3-lhead")])
    lhead = sum(box(rs, [".v3-lhead"], k, s) for k in ("padding", "margin") for s in ("top", "bottom")) + inner
    chip_h = height_of("v3-chip")
    chips_ = sum(box(rs, [".v3-chips"], k, s) for k in ("padding", "margin") for s in ("top", "bottom")) + chip_h
    assert inner > 0 and chip_h > 0, "không đọc được chiều cao ô tìm/chip trong v3.css"
    total = page_top + lhead + chips_
    # GAPSCODE 13/12 (8080f1ca, Khanh duyệt 12/16): ô tìm -> chip 12, chip -> nhóm 16; hàng đầu gọn 6px, chip dày thêm 20px => 116 (trước 102).
    assert total <= 116, "phần đầu cao %.0fpx (trang %.0f + hàng đầu %.0f + chip %.0f) > 116px: danh sách không bắt đầu ≈ y156" % (
        total, page_top, lhead, chips_)


# ==========================================================================
# B. Số đếm chip "Tất cả"
# ==========================================================================
def test_b_root_cause_group_counts_overlap():
    """Nguyên nhân gốc (xanh, ghim lại): status_group_counts chồng nhau (inactive chứa rented), cộng lại sai."""
    sc = {"submitted": 9, "deposited": 2, "rented": 3, "draft": 2}
    g = group_counts(sc)
    assert sum(sc.values()) == 16 and sum(g.values()) == 19 and g["inactive"] >= g["rented"] > 0


@needs_node
@pytest.mark.parametrize("sc", [{"submitted": 11, "rented": 3, "draft": 2},
                                {"submitted": 9, "deposited": 2, "rented": 3, "draft": 2}],
                         ids=["sap-trong-theo-ngay", "sap-la-da-coc"])
def test_b_all_chip_equals_sum_of_status_counts(tmp_path, sc):
    its = [item(i) for i in range(1, 17)]
    g = group_counts(sc)
    assert g["inactive"] >= g["rented"] == 3 and sum(g.values()) > 16, "ca phải có nhóm chồng (inactive chứa rented): %s" % g
    r = v3(tmp_path, "/listings", replies=reply(its, sc, {"soon": 2, "attn": 0}))
    all_chip = [c.text for c in chips(r["html"]) if "Tất cả" in c.text]
    assert all_chip and re.search(r"\b16\b", all_chip[0]), "chip Tất cả phải là 16 (tổng status_counts), đang: %s" % all_chip
    txt = n2.text_of(r["html"])
    assert re.search(r"\b16 căn\b", txt) and not re.search(r"\b19\b", txt), "số 'N căn' hiển thị phải là 16: " + txt[:400]


# ==========================================================================
# C. Máy chủ: chip_counts + cờ soon/attn/age_days
# ==========================================================================
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))
A_ID = 731001


@pytest.fixture
def apidb(tmp_path):
    import test_flows  # noqa: F401  đặt BOT_DB_PATH như các bộ khác
    from core import config
    import db
    import api
    with patch.object(config, "DB_PATH", str(tmp_path / "t.db")):
        db.init_db()
        db.get_or_create_broker(A_ID, "a", "Broker A")
        yield db, api, str(tmp_path / "t.db")


def _seed(db, path, status="submitted", available_from=None, age=0.0):
    parsed = {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"}
    if available_from:
        parsed["available_from"] = available_from
    lid = db.create_listing(A_ID, raw_text="2PN", status=status, parsed=parsed)
    if age:
        import sqlite3
        ts = time.time() - age * DAY
        c = sqlite3.connect(path)
        c.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?", (ts, ts, ts, lid))
        c.commit()
        c.close()
    return lid


def _day(delta):
    return (date.today() + timedelta(days=delta)).isoformat()


def test_c_attn_threshold_is_freshness_tier():
    from db import matching
    assert matching.FRESHNESS_TIERS[1][0] == 14


def test_c_server_soon_flag_and_count(apidb):
    db, api, path = apidb
    soon = _seed(db, path, available_from=_day(10))
    past = _seed(db, path, available_from=_day(-3))
    none = _seed(db, path)
    rented = _seed(db, path, status="rented", available_from=_day(10))
    body, code = api.get_listings(A_ID, limit=100)
    assert code == 200
    by = {it["id"]: it for it in body["items"]}
    assert "chip_counts" in body, "GET /api/listings thiếu chip_counts"
    assert {k: by[k].get("soon") for k in (soon, past, none, rented)} == {soon: True, past: False, none: False, rented: False}
    assert body["chip_counts"]["soon"] == 1


def test_c_server_attn_flag_by_age_and_status(apidb):
    db, api, path = apidb
    ids = {age: _seed(db, path, age=age + 1 / 24) for age in (3, 13, 14, 20)}
    unc = _seed(db, path, status="uncertain", age=20.1)
    rented = _seed(db, path, status="rented", age=20.1)
    draft = _seed(db, path, status="draft", age=20.1)
    body, _ = api.get_listings(A_ID, limit=100)
    by = {it["id"]: it for it in body["items"]}
    got = {age: by[lid].get("attn") for age, lid in ids.items()}
    assert got == {3: False, 13: False, 14: True, 20: True}, got
    assert (by[unc].get("attn"), by[rented].get("attn"), by[draft].get("attn")) == (True, False, False)
    assert body["chip_counts"]["attn"] == 3
    from db import matching
    for lid, it in by.items():
        assert it.get("age_days") == matching.freshness(db.get_listing(lid))["age_days"], lid


def test_c_chip_counts_ignore_status_filter_and_old_keys_stay(apidb):
    db, api, path = apidb
    _seed(db, path, available_from=_day(5))
    _seed(db, path, age=15.1)
    _seed(db, path, status="rented")
    full, _ = api.get_listings(A_ID, limit=100)
    only, _ = api.get_listings(A_ID, status="rented", limit=100)
    for k in ("items", "total", "limit", "offset", "status_counts", "status_group_counts", "filter_groups"):
        assert k in full and k in only, "mất khoá cũ " + k
    assert full["chip_counts"] == only["chip_counts"] == {"soon": 1, "attn": 1}, (full.get("chip_counts"), only.get("chip_counts"))
    assert full["total"] == sum(full["status_counts"].values()) == 3


def test_c_chip_counts_match_item_flags_in_same_response(apidb):
    db, api, path = apidb
    for d in (4, 9):
        _seed(db, path, available_from=_day(d))
    _seed(db, path, available_from=_day(-1), age=16.1)
    for age in (14.1, 30.1, 2):
        _seed(db, path, age=age)
    _seed(db, path, status="rented", age=40)
    body, _ = api.get_listings(A_ID, limit=100)
    its = body["items"]
    assert body.get("chip_counts") == {"soon": sum(1 for x in its if x.get("soon") is True),
                                       "attn": sum(1 for x in its if x.get("attn") is True)} == {"soon": 2, "attn": 3}, \
        body.get("chip_counts")


def _get_listings_src():
    src = (ROOT / "webapp" / "api.py").read_text(encoding="utf-8")
    m = re.search(r"\ndef get_listings\(.*?(?=\ndef )", src, re.S)
    assert m
    return src, m.group(0)


def test_c_source_reuses_availability_and_freshness_no_new_14():
    """Định nghĩa dùng availability() + db.matching.freshness có sẵn; không hằng 14 mới trong api.py."""
    src, body = _get_listings_src()
    code = "\n".join(l.split("#", 1)[0] for l in src.splitlines())
    assert re.search(r"\bavailability\(", body) or re.search(r"availability\(", code), "phải dùng listing_codes.availability"
    assert re.search(r"\bfreshness\(", code) and re.search(r"matching", code), "phải dùng db.matching.freshness"
    # BULKCONFIRM 16/12 (Khanh): cờ attn = db.today.listing_needs_refresh (ngưỡng 14 ngày nằm ở db/today.py), không còn FRESHNESS_TIERS trong api.py.
    assert "listing_needs_refresh" in code, "cờ attn lấy từ db.today.listing_needs_refresh"
    body_code = "\n".join(l.split("#", 1)[0] for l in body.splitlines())
    assert not re.search(r"(?<![\w.])14(?![\w.])", body_code), "get_listings không được viết hằng 14"
    assert not re.search(r"(?<![\w.])(14|1209600)(?![\w.])\s*\*?\s*(86400|DAY)?", "\n".join(
        l for l in code.splitlines() if re.search(r"attn|soon|chip", l))), "hằng 14 mới cho chip"


def test_c_no_extra_heavy_queries(apidb):
    db, api, path = apidb
    for i in range(3):
        _seed(db, path, age=i * 10.1)
    calls = {"search": 0, "count": 0, "status": 0}
    real = (db.search_listings, db.count_search, db.listing_status_counts)

    def wrap(name, f):
        def g(*a, **k):
            calls[name] += 1
            return f(*a, **k)
        return g
    with patch.object(api.db, "search_listings", wrap("search", real[0])), \
            patch.object(api.db, "count_search", wrap("count", real[1])), \
            patch.object(api.db, "listing_status_counts", wrap("status", real[2])):
        body, _ = api.get_listings(A_ID, limit=100)
    assert "chip_counts" in body
    # PERF5 #1 13/12 (6eeeb26c): with no filter the chip counts reuse the page query: one search + one count (was 2 + 2).
    assert calls == {"search": 1, "count": 1, "status": 1}, "get_listings thêm truy vấn nặng: %s" % calls


# ==========================================================================
# C (v3). Chip Sắp trống / Cần chú ý, lọc phía máy khách
# ==========================================================================
@needs_node
def test_c_v3_chips_order_and_counts(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY)
    texts = [c.text for c in chips(r["html"])]
    labels = ["Tất cả", "Còn trống", "Sắp trống", "Cần xác nhận"]   # BULKCONFIRM 16/12: đổi tên chip «Cần chú ý»
    first = [next((lab for lab in labels + ["Đã thuê", "Nuôi thú cưng"] if t.startswith(lab)), t) for t in texts]
    assert first[:4] == labels, "4 chip đầu phải đúng thứ tự mẫu: %s" % texts
    assert any(t.startswith("Sắp trống") and re.search(r"\b2\b", t) for t in texts), texts
    assert any(t.startswith("Cần xác nhận") and re.search(r"\b2\b", t) for t in texts), texts
    assert any(t.startswith("Đã thuê") for t in texts) and any(t.startswith("Nuôi thú cưng") for t in texts), texts


@needs_node
@pytest.mark.parametrize("label,flag", [("Sắp trống", "soon"), ("Cần xác nhận", "attn")])
def test_c_v3_chip_filters_client_side(tmp_path, label, flag):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY, steps=[{"click": "text:" + label}, {"click": "text:Tất cả"}])
    on, back = r["afters"]
    assert on["hit"], "không có chip " + label
    want = {"/listings/" + x["id"] for x in FLAG_ITEMS if x[flag]}
    assert {n.attrs["data-go"] for n in rows(on["html"])} == want, "lọc %s sai" % label
    assert len(list_gets(on["urls"])) == 1, "bấm chip mới không được gọi lại /api/listings: %s" % list_gets(on["urls"])
    pressed = [c for c in chips(on["html"]) if c.text.startswith(label)]
    assert pressed and pressed[0].attrs.get("aria-pressed") == "true"
    assert len(rows(back["html"])) == len(FLAG_ITEMS)


# ==========================================================================
# D. Dòng căn khớp mẫu
# ==========================================================================
@needs_node
@pytest.mark.parametrize("kind", ["chat", "luoi"])
def test_d_row_lines_match_mock(tmp_path, kind):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY, prefs={"tn3.list": kind})
    by = {n.attrs["data-go"]: n for n in rows(r["html"])}
    for it in FLAG_ITEMS:
        row = by["/listings/" + it["id"]]
        assert part(row, "v3-lr__l1").text == it["street"], "hàng 1 phải là tên đường (không tiền tố 2PN ·): %r" % part(row, "v3-lr__l1").text
        l2 = part(row, "v3-lr__l2")
        assert l2.text == "2PN1WC70 m²", "hàng 2 = icon giường + WC + m² (Khanh 23/11): %r" % l2.text
        assert len([k for k in l2.walk() if k.tag == "svg"]) == 3, "hàng 2 phải có 3 icon"
        st = ("Sắp trống" if it["soon"] else "Cần xác nhận" if it["attn"] else
              {"submitted": "Còn trống", "rented": "Đã thuê", "draft": "Bổ sung"}[it["status"]])
        assert part(row, "v3-lr__l3").text == "%s · Sơn Trà" % st, "hàng 3 = tình trạng · khu, KHÔNG tên môi giới của chính mình: %r" % part(row, "v3-lr__l3").text
        sidep = part(row, "v3-lr__side")
        assert not [k for k in sidep.walk() if "v3-st" in k.cls], "cột phải không chứa chip trạng thái (giá một dòng)"
        age = part(sidep, "v3-age")
        assert age.text == "%d ngày" % it["age_days"], age.text
        assert ("is-late" in age.cls) == bool(it["attn"])
        dot = [k for k in part(row, "v3-lr__ph").walk() if "v3-dot" in k.cls]
        key = "soon" if it["soon"] else "attn" if it["attn"] else {"submitted": "open", "rented": "rented", "draft": "soon"}[it["status"]]
        assert dot and "v3-dot--" + key in dot[0].cls, "chấm trạng thái phải nằm trên góc ảnh: %s" % it["id"]


@needs_node
def test_d_row_without_street_uses_title(tmp_path):
    its = [item(1, street="")]
    r = v3(tmp_path, "/listings", replies=reply(its, {"submitted": 1}))
    assert part(rows(r["html"])[0], "v3-lr__l1").text == "Căn hộ 2PN"


@needs_node
def test_d_row3_is_availability_not_posting_status(tmp_path):
    its = [item(1, status="active"), item(2, status="submitted"), item(3, status="draft"), item(4, status="rented")]
    r = v3(tmp_path, "/listings", replies=reply(its, {"active": 1, "submitted": 1, "draft": 1, "rented": 1}))
    got = [part(x, "v3-lr__l3").text.split(" · ")[0] for x in rows(r["html"])]
    assert got == ["Còn trống", "Còn trống", "Bổ sung", "Đã thuê"], got
    assert not any("Đang đăng" in x.text for x in rows(r["html"])), "không in trạng thái đăng 'Đang đăng'"


@needs_node
def test_d_row2_hides_empty_cells(tmp_path):
    it = item(1); it["bathrooms"] = None; it["area_m2"] = None
    r = v3(tmp_path, "/listings", replies=reply([it], {"submitted": 1}))
    l2 = part(rows(r["html"])[0], "v3-lr__l2")
    assert l2.text == "2PN" and len([k for k in l2.walk() if k.tag == "svg"]) == 1, l2.text


@needs_node
def test_d_row_never_shows_broker_name(tmp_path):
    """Khanh 23/11: dòng căn không hiện tên môi giới (kể cả căn của môi giới khác)."""
    mine, other = item(1), item(2)
    mine.update(broker_id=7, broker_name="Kevin Do"); other.update(broker_id=9, broker_name="An Binh")
    rp = reply([mine, other], {"submitted": 2}); rp["/api/profile"] = {"tier": "pro", "name": "Kevin Do", "id": 7, "stats": {}}
    r = v3(tmp_path, "/listings", replies=rp)
    for x in rows(r["html"]):
        assert "An Binh" not in x.text and "Kevin" not in x.text, x.text


@needs_node
def test_d_chat_row_four_lines_badge_right_amenities_line(tmp_path):
    it = item(1); it["amenities"] = ["Wifi", "Điều hòa"]
    r = v3(tmp_path, "/listings", replies=reply([it, item(2)], {"submitted": 2}), prefs={"tn3.list": "chat"})
    row = rows(r["html"])[0]
    l3 = part(row, "v3-lr__l3")
    assert part(l3, "v3-st3").text and part(l3, "v3-where").text == "Sơn Trà", l3.text
    l4 = part(row, "v3-lr__l4")
    assert "data-amenities" in l4.attrs and "Wifi" in l4.text and "Điều hòa" in l4.text, l4.text
    assert len([k for k in l4.walk() if k.tag == "svg"]) == 2
    assert not [k for k in rows(r["html"])[1].walk() if "v3-lr__l4" in k.cls], "căn không tiện ích: ẩn hàng 4"


def test_d_chat_css_photo_74_radius_12_dense_48():
    base = {}
    for sel, d in V3_RULES:
        if sel == ".v3-lr__ph":
            base.update(dict(d))
    assert base.get("width") == "74px" and base.get("height") == "74px" and base.get("border-radius") == "12px", base
    assert _ph_height("dense") == 48.0, "dense giữ ảnh nhỏ 48"
    assert _ph_height("anh") >= 200 and _ph_height("luoi") >= 110


def _ph_height(kind):
    h = None
    for sel, d in V3_RULES:
        if sel in (".v3-lr__ph", ':root[data-list="%s"] .v3-lr__ph' % kind) and "height" in dict(d):
            h = dict(d)["height"]   # thứ tự nguồn: luật kiểu đứng sau luật gốc nên thắng (cùng/cao hơn độ ưu tiên)
    return float(re.match(r"([\d.]+)px", h).group(1)) if h and re.match(r"[\d.]+px", h) else None


def test_d_css_photo_height_after_cascade():
    assert _ph_height("anh") >= 200, "kiểu ảnh: ảnh phải cao >=200px (gốc: height:48px của .v3-lr__ph đè aspect-ratio)"
    assert _ph_height("luoi") >= 110, "kiểu lưới: ảnh >=110px"


@needs_node
def test_d_dense_row_is_compact_three_lines(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY, prefs={"tn3.list": "dense"})
    row = rows(r["html"])[0]
    assert part(row, "v3-lr__spec").text == "2PN · 70 m² · Sơn Trà", part(row, "v3-lr__spec").text
    css = {}
    for sel, d in V3_RULES:
        if sel == ':root[data-list="dense"] .v3-lr__l2' or sel == ':root[data-list="dense"] .v3-lr__spec':
            css[sel] = dict(d)
    assert css[':root[data-list="dense"] .v3-lr__l2'].get("display") == "none", "dense ẩn hàng icon"
    assert css[':root[data-list="dense"] .v3-lr__spec'].get("display") == "block", "dense hiện dòng chữ gọn"
    assert not any(k.tag == "button" for k in row.walk()) and "Kevin" not in row.text


def test_d_css_price_one_line_and_dot_on_photo():
    pr = {}
    for sel, d in decls_for(lambda s: s in (".v3-lr__pr", ':root[data-list="luoi"] .v3-lr__pr')):
        pr.update(d)
    assert pr.get("white-space") == "nowrap", "giá phải một dòng (.v3-lr__pr white-space:nowrap)"
    dot = {}
    for sel, d in decls_for(lambda s: s == ".v3-lr__ph .v3-dot"):
        dot.update(d)
    assert dot.get("position") == "absolute", "thiếu luật .v3-lr__ph .v3-dot{position:absolute} (chấm góc ảnh)"


# ==========================================================================
# E. Chi tiết
# ==========================================================================
MARKET = {"vs_median_pct": -12.0, "count": 8, "label_vi": "thấp hơn 12% giá thị trường", "source": "truenest",
          "source_label_vi": "so với căn trên TrueNest"}
# V3FIX 27/11 (điều phối, Khanh quyết sửa chữ Anh sót): nhãn mẫu 03 "View" đổi thành "Tầm nhìn" (trường view = cảnh nhìn ra).
FACT_LABELS = ("Phòng ngủ", "Phòng tắm", "Diện tích", "Nội thất", "Tầm nhìn", "Thú cưng", "Trống từ", "Cọc")


def detail(**over):
    d = dict(n2.DETAIL, view_labels=["Biển"], pet_policy="allowed", available_from="2026-12-01", deposit_months=2,
             market=MARKET)
    d.update(over)
    return {"/api/listing/L1": d, "/api/listing/L1/clients": {"items": [], "count": 0}}


@needs_node
def test_e_facts_grid_eight_cells_two_rows(tmp_path):
    t = tree(v3(tmp_path, "/listings/L1", replies=detail())["html"])
    grids = [n for n in t.nodes if "tn-facts" in n.cls]
    assert grids, "thiếu .tn-facts"
    cells = [c for c in grids[0].children if "data-field" in c.attrs]
    assert len(cells) == 8, "lưới thông số phải 8 ô (mẫu 03), đang %d" % len(cells)
    txt = " ".join(c.text for c in cells)
    assert all(lab in txt for lab in FACT_LABELS), [lab for lab in FACT_LABELS if lab not in txt]
    assert all(any(k.tag == "svg" for k in c.walk()) for c in cells), "mỗi ô cần icon"
    cols = [d.get("grid-template-columns", "") for _s, d in decls_for(lambda s: s.endswith(".tn-facts"))]
    assert any(re.sub(r"\s+", "", c) in ("repeat(4,1fr)", "repeat(4,minmax(0,1fr))", "1fr1fr1fr1fr") for c in cols), \
        "v3.css: .tn-facts phải lưới 4 cột (2 hàng): %s" % cols


@needs_node
def test_e_market_chip_shown_before_contact_when_api_has_it(tmp_path):
    html = v3(tmp_path, "/listings/L1", replies=detail())["html"]
    t = tree(html)
    mk = [n for n in t.nodes if "tn-mk" in n.cls]
    assert mk and "Thấp hơn trung vị 12%" in mk[0].text and "8 căn" in mk[0].text, "thiếu chip so giá thị trường"
    assert html.find("tn-mk") < html.find('data-call="0905123123"'), "chip giá thị trường đứng trước liên hệ như mẫu"


@needs_node
def test_e_no_market_chip_without_market_data(tmp_path):
    html = v3(tmp_path, "/listings/L1", replies=detail(market=None))["html"]
    assert "tn-mk" not in html and "giá thị trường" not in n2.text_of(html)


@needs_node
def test_e_owner_card_avatar_and_call_inside(tmp_path):
    r = v3(tmp_path, "/listings/L1", replies=detail(), steps=[{"click": '@button[data-call="0905123123"]'}])
    t = tree(r["html"])
    who = [n for n in t.nodes if "v3-who" in n.cls]
    assert who, "thiếu thẻ chủ nhà .v3-who"
    kids = list(who[0].walk())
    av = [k for k in kids if "v3-av" in k.cls]
    assert av and re.fullmatch(r"[A-ZÀ-ỸĐ]{1,2}", av[0].text), "avatar chữ cái đầu: %r" % (av[0].text if av else None)
    assert "Chủ nhà" in who[0].text
    call = [k for k in kids if k.tag == "button" and k.attrs.get("data-call") == "0905123123"]
    assert call and "Gọi chủ nhà" in (call[0].text + " " + (call[0].attrs.get("aria-label") or "")), "nút Gọi chủ nhà phải trong thẻ"
    assert r["afters"][0]["tels"] == ["0905123123"], "Gọi chủ nhà phải đi PF.openTel"


@needs_node
def test_e_bottom_buttons_send_main_book_secondary(tmp_path):
    r = v3(tmp_path, "/listings/L1", replies=detail())
    assert n2.bottom(r["buttons0"]) == ("Gửi khách", "Hẹn xem"), r["buttons0"]


# ==========================================================================
# F. Cần xem: lề thẳng hàng
# ==========================================================================
APP2_RULES = css_rules(V2 / "app2.css")


def _left(cls):
    order = [[(s, d) for s, d in APP2_RULES if s == "." + cls],
             [(s, d) for s, d in V3_RULES if s == "." + cls],
             [(s, d) for s, d in V3_RULES if s == ".v3-page > ." + cls],
             [(s, d) for s, d in V3_RULES if s == ".cx-page.v3-page ." + cls]]
    sels = [".%s" % cls, ".v3-page > .%s" % cls, ".cx-page.v3-page .%s" % cls]
    return box(order, sels, "margin", "left") + box(order, sels, "padding", "left")


def test_f_canxem_head_caption_sections_align_with_cards():
    grp = _left("tn-grp") - box([[(s, d) for s, d in APP2_RULES if s == ".tn-grp"],
                                 [(s, d) for s, d in V3_RULES if s in (".tn-grp", ".cx-page.v3-page .tn-grp")]],
                                [".tn-grp", ".cx-page.v3-page .tn-grp"], "padding", "left")
    got = {c: _left(c) for c in ("v3-h1", "cx-sum", "tn-sec")}
    assert all(v == grp for v in got.values()), "lề trái phải bằng lề thẻ %.0fpx: %s" % (grp, got)


@needs_node
def test_f_canxem_page_uses_those_classes(tmp_path):
    r = v3(tmp_path, "/canxem", replies={"/api/canxem": {"items": n2.CX_ITEMS, "count": 5}})
    t = tree(r["html"])
    assert [n for n in t.nodes if "cx-page" in n.cls and "v3-page" in n.cls]
    kids = t.nodes   # DOM giả in nội dung [data-cx-body] nối sau trang
    for cls in ("v3-h1", "cx-sum", "tn-sec", "tn-grp"):
        assert any(cls in k.cls for k in kids), "trang Cần xem thiếu ." + cls


def test_c_attn_includes_soon_listings(apidb):
    """BULKCONFIRM 16/12 (Khanh đổi luật 23/11): cờ attn = db.today.listing_needs_refresh, KỂ CẢ căn Sắp trống quá 14 ngày;
    chip khớp số dòng cờ attn."""
    db, api, path = apidb
    old_soon = _seed(db, path, available_from=_day(10), age=20.1)
    old_plain = _seed(db, path, age=20.1)
    fresh_soon = _seed(db, path, available_from=_day(10), age=2.1)
    body, _ = api.get_listings(A_ID, limit=100)
    by = {it["id"]: it for it in body["items"]}
    assert (by[old_soon]["soon"], by[old_soon]["attn"]) == (True, True)
    assert (by[old_plain]["soon"], by[old_plain]["attn"]) == (False, True)
    assert by[fresh_soon]["attn"] is False
    assert body["chip_counts"] == {"soon": 2, "attn": 2}
    assert body["chip_counts"]["attn"] == sum(1 for it in body["items"] if it.get("attn"))


def test_list_rows_have_no_missing_count_column(tmp_path):
    """Khanh 23/11: dòng danh sách (mọi kiểu) không có cột '⚠ N'; số mục thiếu chỉ ở chi tiết căn."""
    its = [item(i) for i in range(1, 4)]
    its[0]["missing_required"] = [{"field": "area_m2", "label": "Diện tích"}, {"field": "bathrooms", "label": "WC"}]
    r = v3(tmp_path, "/listings", replies=reply(its, {"submitted": 3}, {"soon": 0, "attn": 0}))
    assert "v3-lack" not in r["html"] and "data-edit-field" not in r["html"], "dòng danh sách không được có cột thiếu mục"
    css = open("webapp/static/v3/v3.css", encoding="utf-8").read()
    assert ".v3-lack" not in css


def test_d_divider_indented_to_text_column():
    """Divider kieu Telegram: bat dau o mep trai cot chu (sau anh), khong chay het chieu ngang."""
    div = {}
    ind = {}
    for sel, d in V3_RULES:
        dd = dict(d)
        if sel == ".v3-lr + .v3-lr::before":
            div.update(dd)
        if sel == ".v3-lr" and "--lr-ind" in dd:
            ind["chat"] = dd["--lr-ind"]
        if sel == ':root[data-list="dense"] .v3-lr' and "--lr-ind" in dd:
            ind["dense"] = dd["--lr-ind"]
    assert "border-top" in div and "var(--b-line)" in div["border-top"], div
    assert div.get("left") == "var(--lr-ind)" and div.get("left") not in ("0", "0px"), div
    assert div.get("right") == "14px", div
    assert ind["chat"] == "96px", ind   # 10 + 74 + 12
    assert ind["dense"] == "70px", ind  # 10 + 48 + 12
    assert not any(sel == ".v3-lr + .v3-lr" and "border-top" in dict(d) for sel, d in V3_RULES), "con divider full-width"


# ==========================================================================
# D+. Chat/Dày (Khanh 23/11): giá cùng hàng dòng 1, số ngày cùng hàng dòng 2, dòng 3/4 không có cột phải
# ==========================================================================
def _scoped(prop_sel_part):
    out = {}
    for sel, d in V3_RULES:
        if prop_sel_part in sel and ':not([data-list="luoi"])' in sel:
            out.setdefault(sel, {}).update(dict(d))
    return out


def test_d_chat_price_row1_age_row2_css():
    css = _scoped("")
    def get(tail):
        r = {}
        for sel, d in css.items():
            if tail in sel.split(",") or any(s.strip().endswith(tail) for s in sel.split(",")):
                r.update(d)
        return r
    grid = get(".v3-lr:not(.v3-lr--sk)")
    assert grid.get("display") == "grid", "Chat/Dày: dòng căn là lưới để giá/số ngày nằm cùng hàng với dòng 1/2"
    pr, age = get(".v3-lr__pr"), get(".v3-age")
    l1, l2, l3, l4 = get(".v3-lr__l1"), get(".v3-lr__l2"), get(".v3-lr__l3"), get(".v3-lr__l4")
    assert pr.get("grid-row") == "1" and l1.get("grid-row") == "1", "giá cùng hàng với dòng 1"
    assert age.get("grid-row") == "2" and l2.get("grid-row") == "2", "số ngày cùng hàng với dòng 2"
    assert pr.get("grid-column") == "4" and age.get("grid-column") == "4", "giá/số ngày ở cột phải"
    for name, rule in (("dòng 3", l3), ("dòng 4", l4)):
        assert rule.get("grid-column") == "3 / 5", "%s phải chiếm hết bề rộng phải (không có cột phải)" % name
    assert get(".v3-lr__side").get("display") == "contents", "cột side không còn là khối riêng"
    for sel, d in V3_RULES:   # Lưới/Ảnh không bị luật mới chạm
        assert not (re.match(r':root\[data-list="(luoi|anh)"\]', sel) and "grid-row" in dict(d))


@needs_node
def test_d_chat_dom_price_and_age_are_row1_row2_cells(tmp_path):
    r = v3(tmp_path, "/listings", replies=FLAG_REPLY, prefs={"tn3.list": "chat"})
    row = rows(r["html"])[0]
    side = part(row, "v3-lr__side")
    kids = [k for k in side.walk() if "v3-lr__pr" in k.cls or "v3-age" in k.cls]
    assert [("v3-lr__pr" in k.cls) for k in kids] == [True, False], "side chỉ gồm giá rồi số ngày"
    for sel in ("v3-lr__l3", "v3-lr__l4"):
        for k in row.walk():
            if sel in k.cls:
                assert not [x for x in k.walk() if "v3-lr__pr" in x.cls or "v3-age" in x.cls or "v3-lr__side" in x.cls], "%s không có phần tử cột phải" % sel


def test_d_chat_dense_photo_text_gap_12_matches_divider_indent():
    """Chữ bắt đầu đúng --lr-ind: padding trái 10 + ảnh + gap 12 (Chat 96, Dày 70)."""
    def cols(tail):
        for sel, d in V3_RULES:
            if sel.endswith(tail) and "grid-template-columns" in dict(d):
                if tail == ".v3-lr:not(.v3-lr--sk)" and 'data-list="dense"' in sel:
                    continue
                return dict(d)["grid-template-columns"]
    chat = cols(".v3-lr:not(.v3-lr--sk)")
    dense = _final_cols('dense')
    assert _final_cols('chat').split()[1] == "86px", chat      # ảnh 74 + gap 12
    assert dense.split()[1] == "60px", dense    # ảnh 48 + gap 12
    assert 10 + 74 + 12 == 96 and 10 + 48 + 12 == 70
    ind = {}
    for sel, d in V3_RULES:
        if sel == ".v3-lr" and "--lr-ind" in dict(d): ind["chat"] = dict(d)["--lr-ind"]
        if sel == ':root[data-list="dense"] .v3-lr' and "--lr-ind" in dict(d): ind["dense"] = dict(d)["--lr-ind"]
    assert ind == {"chat": "96px", "dense": "70px"}, ind
    for sel, d in V3_RULES:
        if sel.endswith(".v3-lr__ph") and ":not(" in sel:
            assert "margin-right" not in dict(d), "gap phải nằm ở độ rộng cột, không ở margin ảnh"


def _spec(sel):
    a = len(re.findall(r"\[[^\]]*\]|\.[\w-]+", sel))   # lớp + thuộc tính (kể cả trong :not)
    return (a, len(re.findall(r"(?<![\w-])(?:\:root)", sel)))


def _final_cols(kind):
    """grid-template-columns thắng sau cascade (độ đặc hiệu, rồi thứ tự nguồn) cho dòng thường ở kiểu chat|dense."""
    best = None
    for i, (sel, d) in enumerate(V3_RULES):
        dd = dict(d)
        if "grid-template-columns" not in dd: continue
        for one in sel.split(","):
            one = one.strip()
            if not one.endswith(".v3-lr:not(.v3-lr--sk)"): continue
            if kind == "dense" and not one.startswith(":root:not(") and 'data-list="dense"' not in one: continue
            if kind == "chat" and 'data-list="dense"' in one: continue
            key = (_spec(one), i)
            if best is None or key > best[0]: best = (key, dd["grid-template-columns"])
    return best[1]


def test_d_dense_final_cascade_text_column_60px():
    assert _final_cols("dense").split()[1] == "60px", "Dày: cột ảnh phải là 60px (48+12) sau cascade, không phải 86px của Chat"
    assert _final_cols("chat").split()[1] == "86px"
