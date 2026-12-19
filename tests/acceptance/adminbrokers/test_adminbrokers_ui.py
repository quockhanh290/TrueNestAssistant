"""ADMINBROKERS: v3 screens /admin/brokers and /admin/brokers/:id (spec section 6).

Same node driver and contract as tests/test_v3_admin.py (H1 frame, H2 four states + 403, no bottom buttons, static
gate). Fixtures follow the API shape of spec section 5.
"""
import re

import pytest

import adminbrokers_harness  # noqa: F401  (puts tests/ on sys.path)
import test_v3_admin as va
import test_v3_n1 as n1
import test_v3_n4a as n4a
import test_v3_n5 as n5
from test_v3_n2 import FAB, assert_v3_links, text_of, tree

V3 = n1.V3
STATIC = V3.parent
NEW = "pages-admin-brokers3.js"
ROUTES = {"/admin/brokers", "/admin/brokers/:id"}
needs_node = n1.needs_node
NOW = va.NOW


def v3_scripts():
    n1._need(NEW, *va.ADMIN_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + n4a.N4A_FILES + n5.N5_FILES
                                   + ("pages-listings.js", NEW) + va.ADMIN_FILES]
            + n1._v2(*va.V2_PAGES))


def v3(tmp_path, path, **kw):
    r = va.run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng"
    return r


def _flag(code, label, tone):
    return {"code": code, "label_vi": label, "tone": tone}


def _item(bid, name, flags=(), tier="free", seen=NOW - 3600, open_=3):
    return {"broker_id": bid, "name": name, "username": "u%d" % bid, "phone": "0905%06d" % bid, "tier": tier,
            "tier_expires_at": None, "joined_at": NOW - 90 * 86400, "last_active_at": seen, "listings_open": open_,
            "listings_total": open_ + 2, "listings_new_7d": 1, "sends_30d": 4, "clients": 6, "viewings_booked_30d": 5,
            "viewings_done_30d": 3, "deals": 2, "flags": list(flags)}


ITEMS = [_item(9001, "Nguyễn Thị Lan"),
         _item(9002, "Phạm Văn Bình", [_flag("debt", "Nợ phí 3,0tr", "urgent"), _flag("quiet", "Im 9 ngày", "soon"),
                                       _flag("reports", "Báo sai ×2", "urgent")], seen=NOW - 9 * 86400),
         _item(9003, "Lê Văn Hùng", [_flag("premium_ending", "Premium còn 2 ngày", "soon")], tier="premium")]
LIST_BODY = {"totals": {"all": 3, "active_7d": 2, "premium": 1, "premium_soon": 1, "trial": 0, "attention": 2},
             "counts_by_flag": {"debt": 1, "quiet": 1, "reports": 1, "premium_ending": 1},
             "flags_ready": {"debt": True, "quiet": True, "outside_group": False},
             "settings": {"quiet_days": 7, "lead_reply_hours": 24, "viewing_stale_hours": 24, "review_min_count": 3,
                          "premium_soon_days": 3},
             "filter": "all", "q": "", "offset": 0, "limit": 50, "total": 3, "items": ITEMS}
LIST = {"/api/admin/brokers": LIST_BODY}
LIST_EMPTY = {"/api/admin/brokers": dict(LIST_BODY, totals=dict(LIST_BODY["totals"], all=0, active_7d=0, premium=0,
                                                                  premium_soon=0, attention=0),
                                         counts_by_flag={}, total=0, items=[])}
LIST_NONE = {"/api/admin/brokers": dict(LIST_BODY, q="zzz", total=0, items=[])}
DETAIL = {"/api/admin/brokers/9002": {
    "broker": dict(ITEMS[1], listings_new_30d=4, channels=["telegram", "zalo"],
                   debt={"count": 1, "total_vnd": 3_000_000, "oldest_overdue_days": 2}, reports_open=2,
                   rating={"avg": 4.2, "n": 5}, deal_gaps=0, missed_leads=0, stale_viewings=0, group="unknown"),
    "flags": ITEMS[1]["flags"],
    "links": {"timeline": "/admin/timeline/broker/9002", "reviews": "/admin/reviews/9002"}}}
CHART = {"/api/admin/brokers/9002/chart": {
    "days": 30, "dates": ["2026-11-%02d" % d for d in range(6, 31)] + ["2026-12-%02d" % d for d in range(1, 6)],
    "series": {"new_listings": [i % 3 for i in range(30)], "sends": [i % 2 for i in range(30)],
               "viewings_booked": [0] * 29 + [2]}}}
ALL = va.merged(va.ADMIN_ALL, LIST, DETAIL, CHART)

CASES = [("/admin/brokers", ALL, ["Tổng môi giới", "Hoạt động 7 ngày", "Premium", "Cần chú ý", "Nguyễn Thị Lan"],
          "/api/admin/brokers"),
         ("/admin/brokers/9002", ALL, ["Phạm Văn Bình", "Căn đang đăng", "Gửi khách"], "/api/admin/brokers/9002")]
IDS = [c[0] for c in CASES]


def _src(name):
    return (V3 / name).read_text(encoding="utf-8")


def _index():
    return (V3 / "index.html").read_text(encoding="utf-8")


def attr_vals(html, attr):
    return [n.attrs[attr] for n in tree(html).nodes if attr in n.attrs]


# ---------------------------------------------------------------- files, loading order, static gate
def test_file_registers_exactly_its_routes():
    n1._need(NEW)
    assert set(re.findall(r"App\.route\(\s*'([^']*)'", _src(NEW))) == ROUTES


def test_index_loads_before_admin_group_route_and_v2_pages():
    n1._need(NEW)
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', _index())
    s = "/static/v3/" + NEW
    assert s in srcs, NEW + " chưa nạp trong v3/index.html"
    pick = next(i for i, x in enumerate(srcs) if x.endswith("/v3/pages-pick.js"))
    admin = srcs.index("/static/v3/pages-admin3.js")
    first_v2 = next(i for i, x in enumerate(srcs) if "/static/v2/pages-" in x)
    assert pick < srcs.index(s) < admin < first_v2 or pick < srcs.index(s) < min(admin, first_v2), \
        "phải nạp sau pages-pick.js, trước pages-admin3.js (/admin/:group) và trước mọi tệp v2"
    m = re.search(r"var BROKER_ONLY = \[(.*?)\];", _index(), re.S)
    assert "'pages-admin-brokers3'" in m.group(1), "thiếu trong BROKER_ONLY"


def test_static_gate():
    n1._need(NEW)
    s = _src(NEW)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", s), "mã hex ngoài tokens.css"
    assert "fetch(" not in s and "window.Telegram" not in s
    assert not re.search(r"\blocation\b", s), "từ `location`"
    assert "/v2" not in s
    assert not re.search(r"TrueNest(UI|API|Platform)\s*=[^=]", s)
    assert not re.search(r"\bfab\b|tabbar|bottom-nav", s, re.I)


def test_api_layer_has_the_three_calls():
    api = (STATIC / "v2" / "api2.js").read_text(encoding="utf-8")
    for fn, path in (("adminBrokers", "/api/admin/brokers"), ("adminBroker", "/api/admin/brokers/"),
                     ("adminBrokerChart", "/chart")):
        assert re.search(r"\b%s\s*:" % fn, api), "api2.js thiếu API.%s" % fn
        assert path in api
    s = _src(NEW) if (V3 / NEW).is_file() else ""
    for fn in ("adminBrokers", "adminBroker", "adminBrokerChart"):
        assert re.search(r"\b%s\b" % fn, s), NEW + " phải gọi API.%s" % fn


def test_wide_layout_css_exists():
    css = ""
    for href in re.findall(r'<link[^>]+href="(/static/v3/[^"]+\.css)"', _index()):
        css += (STATIC.parent / href.lstrip("/")).read_text(encoding="utf-8")
    blocks = re.findall(r"@media\s*\(\s*min-width\s*:\s*(\d+)px\s*\)\s*\{(.*?)\}\s*\}", css, re.S)
    assert any(int(w) <= 1024 and "adm-brokers" in body for w, body in blocks), \
        "thiếu @media (min-width: …px) cho lớp adm-brokers (bảng 10 cột / chi tiết 2 cột)"
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", "".join(b for _, b in blocks if "adm-brokers" in b))


# ---------------------------------------------------------------- hub row
@needs_node
def test_hub_has_broker_list_row(tmp_path):
    r = v3(tmp_path, "/admin", replies=ALL)
    assert "Danh sách môi giới" in text_of(r["html"])
    assert any(g.endswith("/admin/brokers") for g in attr_vals(r["html"], "data-go")), attr_vals(r["html"], "data-go")


# ---------------------------------------------------------------- data state
@needs_node
@pytest.mark.parametrize("path,rep,markers,api", CASES, ids=IDS)
def test_data_state(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep)
    assert not r.get("clickErrors"), r.get("clickErrors")
    t = text_of(r["html"])
    assert all(m in t for m in markers), (path, t[:600])
    assert not FAB.search(r["html"])
    assert_v3_links(r["html"], path)
    assert r["buttons"] == {}, path + ": màn chỉ đọc, không nút đáy"


@needs_node
def test_list_rows_flags_and_links(tmp_path):
    r = v3(tmp_path, "/admin/brokers", replies=ALL)
    t = text_of(r["html"])
    assert "Nợ phí 3,0tr" in t and "Im 9 ngày" in t and "+1" in t, "2 huy hiệu đầu + «+N»"
    assert "Premium còn 2 ngày" in t
    gos = attr_vals(r["html"], "data-go")
    for bid in (9001, 9002, 9003):
        # Điều phối 05/12: data-go giữ đường dẫn không tiền tố; href mới là /v3/... (assert_v3_links bắt href == "/v3" + data-go).
        assert "/admin/brokers/%d" % bid in gos, gos
    assert "/api/admin/brokers" in n5.get_paths(r)


@needs_node
def test_filter_chip_asks_server(tmp_path):
    r = v3(tmp_path, "/admin/brokers", replies=ALL, steps=[{"click": '@[data-filter="attention"]'}])
    urls = n4a.gets(r, "/api/admin/brokers")
    assert any("filter=attention" in u for u in urls), urls
    for f in ("all", "active", "attention", "premium"):
        assert f in attr_vals(r["html"], "data-filter"), f


@needs_node
def test_search_box_present(tmp_path):
    r = v3(tmp_path, "/admin/brokers", replies=ALL)
    assert any(n for n in tree(r["html"]).nodes if "data-brokers-q" in n.attrs), "thiếu ô tìm data-brokers-q"


@needs_node
def test_empty_and_no_match_sentences(tmp_path):
    assert "Chưa có môi giới nào" in text_of(v3(tmp_path, "/admin/brokers", replies=va.merged(ALL, LIST_EMPTY))["html"])
    assert "Không tìm thấy" in text_of(v3(tmp_path, "/admin/brokers", replies=va.merged(ALL, LIST_NONE))["html"])


@needs_node
def test_detail_content(tmp_path):
    r = v3(tmp_path, "/admin/brokers/9002", replies=ALL)
    t = text_of(r["html"])
    for must in ("Cần chú ý", "Căn mới 7 ngày", "Khách", "Lịch xem", "Deal đã chốt", "Nợ phí", "Bị báo tin sai",
                 "Điện thoại", "Kênh sử dụng", "Hoạt động gần nhất", "Dòng thời gian", "Đánh giá"):
        assert must in t, must
    assert len(attr_vals(r["html"], "data-bar")) == 90, "3 biểu đồ × 30 cột data-bar"
    assert r["html"].count('role="img"') >= 3
    gos = attr_vals(r["html"], "data-go")
    # Cùng lý do với test danh sách: data-go không có tiền tố /v3 (href có).
    assert "/admin/timeline/broker/9002" in gos and "/admin/reviews/9002" in gos, gos
    assert {"/api/admin/brokers/9002", "/api/admin/brokers/9002/chart"} <= n5.get_paths(r)
    assert "Căn của môi giới" not in t and "Khách của môi giới" not in t, "chưa có màn (Q5): không hiện"


@needs_node
def test_detail_survives_chart_failure(tmp_path):
    r = v3(tmp_path, "/admin/brokers/9002", replies=va.with_reply(ALL, "/api/admin/brokers/9002/chart", {"__network": True}))
    t = text_of(r["html"])
    assert "Phạm Văn Bình" in t and "Căn đang đăng" in t, t[:400]


# ---------------------------------------------------------------- four states + 403
@needs_node
@pytest.mark.parametrize("path,rep,markers,api", CASES, ids=IDS)
def test_loading_skeleton(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="delay")
    assert n1.is_loading(r["html"]) and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", CASES, ids=IDS)
def test_network_error_retry(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="network")
    assert n1.has_retry(r["html"]) and 'role="alert"' in r["html"] and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", CASES, ids=IDS)
def test_401_expired_without_retry(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="401")
    t = text_of(r["html"])
    assert "hết hạn" in t or "hết phiên" in t or "mở lại" in t, t[:300]
    assert not n1.has_retry(r["html"]) and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", CASES, ids=IDS)
def test_403_admin_only_without_retry(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=va.with_reply(rep, api, va.status(403, error="not_admin")))
    t = text_of(r["html"])
    assert "chỉ dành cho quản trị" in t or "không có quyền" in t, t[:300]
    assert not n1.has_retry(r["html"]) and r["buttons"] == {}
