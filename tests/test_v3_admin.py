"""UI v3 ADMIN + 5 route môi giới còn chạy v2 — test ĐỎ (đặc tả docs/design/v3-admin-spec-2026-11-23.md, 23/11/2026).

Mẫu Khanh duyệt 23/11: ui/mock-v3-admin-2026-11-23/png/ (27 ảnh, sáng + tối).

HỢP ĐỒNG (code v3 phải giữ; test chỉ dựa vào các điểm này):
  H0  Tệp mới trong webapp/static/v3/, mỗi tệp chỉ đăng ký đúng route của mình (bảng ROUTES_OF):
        pages-admin3.js      /admin, /admin/log, /admin/reviews, /admin/reviews/:broker, /admin/zalo (ZALOQR 23/11), /admin/:group
        pages-admin-kho3.js  /admin/khoreview, /admin/khoreview/labeled, /admin/khostock, /admin/khoage,
                             /admin/khometrics, /admin/khoreview/:a/:b, .../merge, .../preview
        pages-dupupdate.js   /dupupdate/:id, /dupupdate/:id/:old
        pages-xboard.js      /xbroker/board/:id
        pages-post3.js       /listings/:id/post, /send/review
      Mỗi tệp tự đủ: chỉ dựa vào api2.js, ui2.js, router.js, forms.js, theme.js, ui3.js và các tệp v2 (không gọi hàm của
      tệp v3 khác). index.html nạp chúng TRƯỚC mọi pages-*.js v2 (route đăng ký trước thắng) và SAU pages-pick.js;
      /admin/:group đăng ký SAU các route /admin/... cụ thể; cả 5 tên có trong BROKER_ONLY.
      Sau khi xong, không route nào ở bảng trên còn "sống bằng v2" trong khung v3 (tests/test_v3_v2routes.py).
  H1  Khung: UI3.page (class v3-page) ở mọi trạng thái; href của data-go = "/v3" + đường dẫn; không FAB/tab dưới;
      không '/v2', '#hex', 'fetch(', 'window.Telegram', 'location', không gán lại TrueNestUI/API/Platform.
  H2  Bốn trạng thái + 403: đang tải (khung xương), lỗi mạng ("Thử lại" + role="alert"), 401 (câu "hết phiên", KHÔNG
      Thử lại), 403 (câu "chỉ dành cho quản trị" hoặc "không có quyền", KHÔNG Thử lại); rỗng theo câu của v2.
  H3  Gọi API: tập GET của v3 ⊆ tập GET của v2 cho cùng màn; lệnh ghi (method, đường dẫn, thân) y v2.
  H4  Nút đáy: chỉ 4 màn chấm cặp có nút đáy (xem B1..B3), mọi màn admin khác không nút đáy.
  H5  Màn chấm cặp /admin/khoreview/:a/:b: nút đáy ĐÚNG 3 nút theo khoá tertiary "Bỏ qua" · secondary "Khác căn" ·
      main "Cùng căn". CSS v3 làm tertiary HẸP HƠN (flex:0 0 N% với 20 ≤ N ≤ 32), secondary và main rộng bằng nhau.
  H6  Mọi tệp .js mới không chứa từ `location`; webapp/static/v2/pages-admin.js cũng không (hai test
      test_miniapp_u1b*.py::TestLayerGates xanh).
"""
import itertools
import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest

import test_v3_n1 as n1
import test_v3_n2 as n2
import test_v3_n4a as n4a
import test_v3_n5 as n5
from test_v3_n2 import FAB, assert_v3_links, go_nodes, text_of, tree

V2, V3 = n1.V2, n1.V3
STATIC = V3.parent
needs_node = n1.needs_node
is_loading, has_retry = n1.is_loading, n1.has_retry
PRESS, BACK = n4a.PRESS, n4a.BACK
SEC = {"press": "secondary"}
TER = {"press": "tertiary"}

ADMIN_FILES = ("pages-admin3.js", "pages-admin-kho3.js", "pages-dupupdate.js", "pages-xboard.js", "pages-post3.js")
ROUTES_OF = {
    "pages-admin3.js": {"/admin", "/admin/log", "/admin/reviews", "/admin/reviews/:broker", "/admin/zalo", "/admin/:group"},
    "pages-admin-kho3.js": {"/admin/khoreview", "/admin/khoreview/labeled", "/admin/khostock", "/admin/khoage",
                            "/admin/khometrics", "/admin/khoreview/:a/:b", "/admin/khoreview/:a/:b/merge",
                            "/admin/khoreview/:a/:b/preview"},
    "pages-dupupdate.js": {"/dupupdate/:id", "/dupupdate/:id/:old"},
    "pages-xboard.js": {"/xbroker/board/:id"},
    "pages-post3.js": {"/listings/:id/post", "/send/review"},
}
ALL_ROUTES = set().union(*ROUTES_OF.values())
V2_PAGES = ("pages-admin.js", "pages-canxem.js", "pages-board.js", "pages-more.js", "pages-lists.js", "pages-tools.js")

_seq = itertools.count()
_CACHE = {}


# --------------------------------------------------------------------------
# Bộ chạy: n5.DRIVER (n4a.DRIVER + sao chép / mở link / chia sẻ), cùng cách đặt `run`/`v2`/`v3`
# --------------------------------------------------------------------------
def v2_scripts():
    return n1._v2(*n1.V2_BASE, *V2_PAGES)


def v3_scripts():
    n1._need(*ADMIN_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + n4a.N4A_FILES + n5.N5_FILES + ("pages-listings.js",) + ADMIN_FILES]
            + n1._v2(*V2_PAGES))


def run(tmp_path, scripts, path, **kw):
    spec = n4a._spec(scripts, path, **kw)
    key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    res = _CACHE.get(key)
    if res is None:
        res = _CACHE[key] = n5._exec(tmp_path, spec)
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def v2(tmp_path, path, **kw):
    return run(tmp_path, v2_scripts(), path, **kw)


def v3(tmp_path, path, **kw):
    if os.environ.get("ADMIN_REF_V2"):  # kiểm các mong đợi hành vi bằng chính v2 (chạy tay khi sửa test); không dùng trong CI
        return run(tmp_path, v2_scripts(), path, **kw)
    r = run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng (không thấy khung v3-page; route rơi về v2?)"
    return r


writes, writes_to, gets = n4a.writes, n4a.writes_to, n4a.gets
get_paths = n5.get_paths
last = n5.last
all_html = n5.all_html


def with_reply(replies, key, value):
    out = dict(replies)
    out[key] = value
    return out


def merged(*parts):
    out = {}
    for p in parts:
        out.update(p)
    return out


def status(code, **body):
    return {"__status": code, "__body": body or {"error": "x"}}


# --------------------------------------------------------------------------
# Dữ liệu giả theo hình máy chủ (hình lấy từ v2: pages-admin.js, pages-canxem.js, pages-board.js, pages-more.js)
# --------------------------------------------------------------------------
NOW = int(time.time()) // 3600 * 3600
PH = ["/static/v2/img/ph1.jpg", "/static/v2/img/ph2.jpg"]


def _item(key, label, typ="int", value=5, default=3, source="db", **more):
    return dict({"key": key, "label_vi": label, "help_vi": "Giải thích " + label, "type": typ, "value": value,
                 "default": default, "source": source, "scale": 1, "unit_vi": "", "min": 0, "max": 100, "max_len": 80}, **more)


SETTINGS = {"/api/admin/settings": {
    "groups": [
        {"id": "broker", "label_vi": "Môi giới", "items": [_item("broker_daily_cap", "Trần tin mỗi ngày"),
                                                           _item("broker_nudge", "Bật nhắc môi giới", "bool", True, True, "default")]},
        {"id": "renter", "label_vi": "Khách thuê", "items": [_item("renter_cap", "Số căn mỗi đề xuất", value=6, default=6, source="default")]},
        {"id": "money", "label_vi": "Tiền", "items": [_item("fee_pct", "Phí chốt (%)", "float", 30, 30, "default", unit_vi="%")]},
        {"id": "system", "label_vi": "Hệ thống", "items": [_item("ops_time", "Giờ báo ops", "time", "08:00", "08:00", "default")]},
    ],
    "audit": [{"key": "broker_daily_cap", "old_value": "3", "new_value": "5", "at": NOW - 3600, "source": "bot"},
              {"key": "fee_pct", "old_value": "20", "new_value": "30", "at": NOW - 86400, "source": "web"}]}}
SETTINGS_EMPTY = {"/api/admin/settings": {"groups": [], "audit": []}}


def _kl(price, district, broker, n=3):
    return {"price_text": price, "district": district, "broker_name": broker, "photos": PH * (n // 2 + 1)}


def _group(i, pairs=1, notified=False):
    return {"first_seen": NOW - i * 86400, "notified": notified,
            "listings": [_kl("12tr", "Sơn Trà", "MG A"), _kl("12,5tr", "Sơn Trà", "MG B")],
            "pairs": [{"a": "a%d" % (i * 10 + k), "b": "b%d" % (i * 10 + k), "reason_vi": "Cùng tòa, giá gần nhau"} for k in range(pairs)]}


KHOREVIEW = {"/api/admin/khoreview": {"groups": [_group(2), _group(1, 2, True), _group(0)], "open_pairs": 4, "labeled": 7}}
KHOREVIEW_EMPTY = {"/api/admin/khoreview": {"groups": [], "open_pairs": 0, "labeled": 7}}
STOCK = {"/api/admin/khostock": {"copies": 120, "homes": 90, "merged_groups": 8, "merged_copies": 20, "open_groups": 3,
                                 "open_pairs": 4, "oldest_days": 2, "labeled": 7, "labeled_same": 5, "labeled_different": 2,
                                 "new_14d": [3, 5, 2, 0, 4, 6, 1, 3, 2, 5, 4, 3, 2, 7], "ops_ready": True, "last_tick_at": NOW - 600}}
AGE = {"/api/admin/khoage": {"buckets": {"le7": 40, "d8_14": 20, "d15_30": 9, "gt30": 4}, "threshold_days": 14, "waiting": 9,
                             "will_hide": 3, "hidden_stale": 2, "held_homes": 1, "held_30d": 2,
                             "holds": [{"id": "h1", "line": "2PN Hoàng Sa · 12tr", "text": "Một bên báo đã thuê", "rented": 1, "available": 1}],
                             "asking": [{"line": "1PN Mỹ Khê · 9tr", "unit_id": "u1", "state": "reminded", "hide_in_days": 2, "age_days": 15},
                                        {"line": "Studio An Thượng · 7tr", "unit_id": "u2", "state": "new", "hide_in_days": 10, "age_days": 11}]}}
AGE_EMPTY = {"/api/admin/khoage": dict(AGE["/api/admin/khoage"], holds=[], asking=[], held_homes=0, waiting=0, will_hide=0)}
METRICS = {"/api/admin/khometrics": {"days": 30, "funnel": [{"label_vi": "Khách xem danh mục", "count": 400, "rate_prev": None},
                                                            {"label_vi": "Mở chi tiết", "count": 220, "rate_prev": 55},
                                                            {"label_vi": "Xin liên hệ", "count": 60, "rate_prev": 27},
                                                            {"label_vi": "Đặt lịch", "count": 30, "rate_prev": 50},
                                                            {"label_vi": "Đã xem", "count": 20, "rate_prev": 66},
                                                            {"label_vi": "Cân nhắc", "count": 10, "rate_prev": 50},
                                                            {"label_vi": "Chốt thuê", "count": 4, "rate_prev": 40}],
                                   "daily": [{"day": "2026-11-%02d" % d, "visitors": 10 + d} for d in range(1, 11)],
                                   "by_entry": [{"entry_id": "e1", "line": "2PN Hoàng Sa · 12tr", "detail": "40 lượt", "contact": 6, "no_contact": 34}],
                                   "by_district": [{"name": "Sơn Trà", "detail": "200 lượt", "contact": 30}],
                                   "by_price": [{"band": "10–15tr", "detail": "150 lượt", "contact": 25}],
                                   "by_source": [{"label_vi": "Bot khách", "visitors": 250, "contact": 40}]}}
METRICS_EMPTY = {"/api/admin/khometrics": {"days": 30, "funnel": [], "daily": [], "by_entry": [], "by_district": [], "by_price": [], "by_source": []}}
LABELED = {"/api/admin/khoreview/labeled": {"counts": {"all": 3, "same": 2, "different": 1}, "items": [
    {"a": "a1", "b": "b1", "label": "same", "labeled_at": NOW - 3600, "line": "12tr ↔ 12,5tr · Sơn Trà", "changed_after": True,
     "changed_fields": ["Giá"]},
    {"a": "a2", "b": "b2", "label": "different", "labeled_at": NOW - 7200, "line": "9tr ↔ 9tr · Mỹ Khê", "changed_after": False,
     "changed_fields": []}]}}
LABELED_EMPTY = {"/api/admin/khoreview/labeled": {"counts": {"all": 0, "same": 0, "different": 0}, "items": []}}
REVIEWS = {"/api/admin/reviews": {"brokers": [
    {"broker_id": "b1", "name": "Môi giới A†", "test_account": False, "avg": 4.5, "n": 6, "enough": True,
     "bad_tags": [{"tag": "Trễ giờ", "n": 2}], "good_tags": [{"tag": "Nhiệt tình", "n": 4}], "moved": 1, "skipped": 0},
    {"broker_id": "b2", "name": "Môi giới B†", "test_account": False, "avg": 3.0, "n": 2, "enough": False,
     "bad_tags": [], "good_tags": [], "moved": 0, "skipped": 1}]}}
REVIEWS_EMPTY = {"/api/admin/reviews": {"brokers": []}}
REVIEW_ONE = {"/api/admin/reviews/b1": {"name": "Môi giới A†", "n": 2, "avg": 4.0, "reviews": [
    {"slot_at": NOW - 86400, "tags": ["Nhiệt tình"], "homes_seen": 2, "stars": 5},
    {"slot_at": NOW - 3 * 86400, "tags": ["Trễ giờ"], "homes_seen": 1, "stars": 3}]}}
REVIEW_ONE_EMPTY = {"/api/admin/reviews/b1": {"name": "Môi giới A†", "n": 0, "avg": None, "reviews": []}}
PROFILE = {"/api/profile": {"name": "Admin", "tier": "free", "plan": "free"}}


def _side(i, who):
    return {"id": i, "photos": PH * 2, "photo_count": 4, "broker_name": who, "posted_dm": "%02d/11" % (10 + len(who)), "age_days": 3}


def _row(key, label, group, a, b, state, default="a", choosable=True, locked=False):
    return {"key": key, "label_vi": label, "group": group, "a": a, "b": b, "state": state, "default": default,
            "choosable": choosable, "locked": locked}


# Khoá nhóm vị trí của máy chủ ghép lúc chạy: tệp test cũng không được chứa từ nguyên chữ.
LOCK = "".join(["loc", "ation"])
PAIR = {"/api/admin/khoreview/pair": {
    "a": _side("a1", "MG A"), "b": _side("b1", "MG B"), "shown": "a1", "shown_reason_vi": "Giá thấp hơn", "reason_vi": "Cùng tòa, giá gần nhau",
    "pair": {"position": 1, "total": 4}, "counts": {"diff": 2, "one_empty": 1},
    "rows": [_row("price_vnd", "Giá", "price", "12.000.000", "12.500.000", "diff"),
             _row("area_m2", "Diện tích", "unit", "55", "55", "same"),
             _row("district", "Quận", LOCK, "Sơn Trà", "Sơn Trà", "same"),
             _row("deposit", "Cọc", "terms", "2 tháng", "", "b_empty"),
             _row("phone", "Số điện thoại", "contact", "0905000111", "0905000222", "diff", locked=True, choosable=False)]}}
PREVIEW_BODY = {"ok": True, "entry": {"price_vnd": 12_000_000, "bedrooms": 2, "bathrooms": 2, "area_m2": 55, "property_type": "apartment",
                                      "building_name": "Hoàng Sa", "ward": "An Hải Bắc", "district": "Sơn Trà",
                                      "photos": [{"web_url": p} for p in PH], "marks": {"price_vnd": "chosen", "deposit": "filled"},
                                      "copies": 2, "map": {"url": PH[0], "label": "An Hải Bắc"}, "description": "Căn 2PN gần biển"},
                "summary": {"chosen": [{"key": "price_vnd", "label_vi": "Giá", "from": "b"}],
                            "filled": [{"key": "deposit", "label_vi": "Cọc", "from": "a"}],
                            "photos": {"shown": 4, "other": 4, "dropped": 2}}}
PREVIEW = {"POST /api/admin/khoreview/preview": PREVIEW_BODY}
PUBLISH = {"POST /api/admin/khoreview/publish": {"ok": True, "entry_id": "kho123", "url": "/kho/kho123"}}
LABEL_OK = {"POST /api/admin/khoreview/label": {"ok": True}}
PAIR_NEXT = merged(KHOREVIEW, PAIR, LABEL_OK, PREVIEW, PUBLISH)

OLD = {"id": "L9", "kind": "listing", "title": "2PN Hoàng Sa", "status_label": "Còn trống", "date_label": "10/11", "photo_count": 6,
       "preview": {"change": [{"field": "price_vnd", "label": "Giá", "old": 12000000, "new": 11500000},
                              {"field": "description", "label": "Mô tả", "old": "Căn đẹp, gần biển, có ban công.", "new": "Căn đẹp, gần biển, ban công lớn, mới sơn."}],
                   "fill": [{"field": "deposit_months", "label": "Cọc", "value": 2}],
                   "photos_new": 2, "photos_dup": 3, "nothing_new": False}}
DUP = {"/api/canxem/dup/tok1": {"olds": [OLD, dict(OLD, id="L8", title="2PN Sơn Trà")], "new": {"thumbs": PH}}}
DUP_NONE = {"/api/canxem/dup/tok1": {"olds": [], "new": {"thumbs": []}}}
DUP_NOTHING = {"/api/canxem/dup/tok1": {"olds": [dict(OLD, preview={"change": [], "fill": [], "photos_new": 0, "photos_dup": 2, "nothing_new": True})],
                                        "new": {"thumbs": []}}}
DUP_UPDATE = {"POST /api/canxem/dup/tok1/update": {"ok": True, "open": "/listings/L9"}}

XB_ITEM = {"id": "p1", "price": "12.000.000", "price_vnd": 12_000_000, "title": "2PN Hoàng Sa", "street": "Hoàng Sa", "ward": "An Hải Bắc",
           "district": "Sơn Trà", "photo": PH[0], "score": 92, "label": "Hợp 92", "shortlisted": False, "skipped": False, "confirmed": False,
           "rented": False, "area_m2": 55, "bedroom_label": "2PN", "bathrooms": 2, "deposit_months": 2, "furnishing": "full",
           "pet_policy": "allowed", "availability": {"label": "Trống ngay"}}
XBOARD = {"/api/xbroker/x1/board": {"request": {"state": "open", "days_left": 3, "client_name": "Chị Lan"},
                                    "counts": {"proposed": 3, "brokers": 2}, "can_act": True, "contacts": [],
                                    "items": [XB_ITEM, dict(XB_ITEM, id="p2", price_vnd=9_000_000, price="9.000.000", title="1PN Mỹ Khê", score=80, label="Hợp 80"),
                                              dict(XB_ITEM, id="p3", title="Studio An Thượng", score=70, label="Hợp 70")]}}
XBOARD_EMPTY = {"/api/xbroker/x1/board": dict(XBOARD["/api/xbroker/x1/board"], items=[], counts={"proposed": 0, "brokers": 0})}
XBOARD_VIEW_ONLY = {"/api/xbroker/x1/board": dict(XBOARD["/api/xbroker/x1/board"], can_act=False)}

LISTING = {"/api/listing/L1": {"id": "L1", "title_plain": "2PN Hoàng Sa", "bedrooms": 2, "district": "Sơn Trà", "price_vnd": 17_500_000}}
POST_NONE = {"/api/post/L1": {"langs": [], "text": "", "outdated": False, "can_use_as_description": False}}
POST_HAS = {"/api/post/L1": {"langs": ["vi"], "text": "Cho thuê 2PN Hoàng Sa, 17,5tr/tháng, full nội thất.", "outdated": False,
                              "can_use_as_description": True}}
SEND_PREVIEW = {"POST /api/send/preview": {"lang": "vi", "text": "Chào chị Lan, em gửi chị 2 căn phù hợp.", "text_limit": 1000,
                                           "templates": [{"key": "std", "label": "Chuẩn"}, {"key": "short", "label": "Ngắn"}],
                                           "listings": [{"id": "L1", "title": "2PN Hoàng Sa"}, {"id": "L2", "title": "1PN Mỹ Khê"}],
                                           "reminder": ""}}
SEND_Q = "/send/review?ids=L1,L2&client=c1"

# Admin chỉ chạy được khi máy chủ nhận ra Khanh: mọi màn cần một bản đồ trả lời đủ mọi điểm đọc.
ADMIN_ALL = merged(SETTINGS, KHOREVIEW, STOCK, AGE, METRICS, LABELED, REVIEWS, REVIEW_ONE, PROFILE, PAIR_NEXT)

# (đường dẫn, bản đồ trả lời, chữ phải thấy, API GET chính gây lỗi khi thử trạng thái)
CASES = [
    ("/admin", ADMIN_ALL, ["Quản trị", "Môi giới"], "/api/admin/settings"),
    ("/admin/log", ADMIN_ALL, ["Nhật ký thay đổi"], "/api/admin/settings"),
    ("/admin/reviews", ADMIN_ALL, ["Đánh giá môi giới"], "/api/admin/reviews"),
    ("/admin/reviews/b1", ADMIN_ALL, ["Môi giới A"], "/api/admin/reviews/b1"),
    ("/admin/broker", ADMIN_ALL, ["Môi giới"], "/api/admin/settings"),
    ("/admin/khoreview", ADMIN_ALL, ["Chấm cặp danh mục"], "/api/admin/khoreview"),
    ("/admin/khoreview/labeled", ADMIN_ALL, ["Đã chấm"], "/api/admin/khoreview/labeled"),
    ("/admin/khostock", ADMIN_ALL, ["Tình hình danh mục"], "/api/admin/khostock"),
    ("/admin/khoage", ADMIN_ALL, ["Tin cũ đang hỏi lại"], "/api/admin/khoage"),
    ("/admin/khometrics", ADMIN_ALL, ["Số liệu danh mục"], "/api/admin/khometrics"),
    ("/admin/khoreview/a1/b1", ADMIN_ALL, ["Tin A", "Tin B"], "/api/admin/khoreview/pair"),
    ("/admin/khoreview/a1/b1/merge", ADMIN_ALL, ["Chưa lưu"], "/api/admin/khoreview/pair"),
    ("/admin/khoreview/a1/b1/preview", ADMIN_ALL, ["Xem trước"], "/api/admin/khoreview/pair"),
]
CASE_IDS = [c[0] for c in CASES]
# Bốn trạng thái của màn ngoài nhóm admin.
OTHER = [
    ("/dupupdate/tok1", merged(DUP), ["Cập nhật căn cũ", "GIÁ"], "/api/canxem/dup/tok1"),
    ("/dupupdate/tok1/L8", merged(DUP), ["Cập nhật căn cũ"], "/api/canxem/dup/tok1"),
    ("/xbroker/board/x1", merged(XBOARD), ["2PN Hoàng Sa"], "/api/xbroker/x1/board"),
    ("/listings/L1/post", merged(LISTING, POST_HAS), ["Cho thuê 2PN Hoàng Sa"], "/api/post/L1"),
    (SEND_Q, merged(SEND_PREVIEW, LISTING), ["Gửi cho khách"], "POST /api/send/preview"),
]
OTHER_IDS = [c[0] for c in OTHER]
ALL_CASES = CASES + OTHER
ALL_IDS = CASE_IDS + OTHER_IDS


def _marker_ok(html, markers):
    t = text_of(html)
    return all(m in t for m in markers)


# ==========================================================================
# 0. Bộ chạy trên v2 thật (XANH từ đầu): chứng minh dữ liệu giả đúng hình + mong đợi "như v2"
# ==========================================================================
@needs_node
@pytest.mark.parametrize("path,rep,markers,_api", ALL_CASES, ids=ALL_IDS)
def test_harness_v2_screens_render_with_fixtures(tmp_path, path, rep, markers, _api):
    r = v2(tmp_path, path, replies=rep)
    assert not r.get("clickErrors"), r.get("clickErrors")
    assert _marker_ok(r["html"], markers), (path, text_of(r["html"])[:600])


@needs_node
def test_harness_v2_pair_buttons_order_and_writes(tmp_path):
    r = v2(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL, steps=[TER, SEC])
    b = r["buttons0"]
    assert (b["tertiary"]["text"], b["secondary"]["text"], b["main"]["text"]) == ("Bỏ qua", "Khác căn", "Cùng căn")
    labels = [w[2]["label"] for w in writes_to(r, "POST", "/api/admin/khoreview/label")]
    assert labels[:1] == ["skip"], labels


# ==========================================================================
# 1. Tệp, nạp trang, cổng tĩnh
# ==========================================================================
def _src(name):
    return (V3 / name).read_text(encoding="utf-8")


def _index():
    return (V3 / "index.html").read_text(encoding="utf-8")


def _routes_in(text):
    return set(re.findall(r"App\.route\(\s*'([^']*)'", text))


@pytest.mark.parametrize("f", ADMIN_FILES)
def test_admin_files_exist_and_register_only_their_routes(f):
    n1._need(f)
    assert _routes_in(_src(f)) == ROUTES_OF[f], f + ": đăng ký lệch bảng ROUTES_OF"


def test_index_loads_admin_files_before_v2_pages_and_in_broker_only():
    html = _index()
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html)
    first_v2 = next(i for i, s in enumerate(srcs) if "/static/v2/pages-" in s)  # platform/api/ui của v2 nạp trước v3 là bình thường
    pick = next(i for i, s in enumerate(srcs) if s.endswith("/v3/pages-pick.js"))
    for f in ADMIN_FILES:
        s = "/static/v3/" + f
        assert s in srcs, f + " chưa nạp trong v3/index.html"
        assert pick < srcs.index(s) < first_v2, f + ": phải nạp sau pages-pick.js và trước mọi tệp v2"
    m = re.search(r"var BROKER_ONLY = \[(.*?)\];", html, re.S)
    for f in ADMIN_FILES:
        assert "'%s'" % f[:-3] in m.group(1), f + " thiếu trong BROKER_ONLY"


def test_admin_group_route_is_last_in_its_file():
    n1._need("pages-admin3.js")
    order = re.findall(r"App\.route\(\s*'([^']*)'", _src("pages-admin3.js"))
    assert order[-1] == "/admin/:group", order


def test_pair_routes_register_after_labeled_route_not_needed_but_specific_first():
    n1._need("pages-admin-kho3.js")
    order = re.findall(r"App\.route\(\s*'([^']*)'", _src("pages-admin-kho3.js"))
    assert order.index("/admin/khoreview/labeled") < order.index("/admin/khoreview/:a/:b/preview"), order


@pytest.mark.parametrize("f", ADMIN_FILES)
def test_static_gate_on_admin_sources(f):
    n1._need(f)
    s = _src(f)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", s), f + ": mã hex ngoài tokens.css"
    assert "fetch(" not in s and "window.Telegram" not in s, f
    assert not re.search(r"\blocation\b", s), f + ": từ `location` (H6)"
    assert "/v2" not in s, f + ": đường dẫn v2"
    assert not re.search(r"TrueNest(UI|API|Platform)\s*=[^=]", s), f + ": gán lại đối tượng dùng chung"
    assert not re.search(r"\bfab\b|tabbar|bottom-nav", s, re.I), f + ": FAB / thanh tab dưới"


def test_v2_admin_file_has_no_location_word_for_layer_gates():
    s = (V2 / "pages-admin.js").read_text(encoding="utf-8").replace("/api/location-suggest", "")
    assert not re.search(r"\blocation\b", s), "pages-admin.js còn từ `location` (u1b/u1b2 TestLayerGates)"


def test_layer_gate_tests_green_for_v2_sources():
    # Tái hiện luật của test_miniapp_u1b*.py::TestLayerGates cho MỌI tệp v2 trừ platform.js.
    bad = []
    for p in sorted(V2.glob("*")):
        if p.suffix not in (".js", ".css", ".html") or p.name == "platform.js":
            continue
        if re.search(r"\blocation\b", p.read_text(encoding="utf-8").replace("/api/location-suggest", "")):
            bad.append(p.name)
    assert not bad, bad


def test_bottom_bar_css_makes_skip_button_narrower():
    css = "".join((V3 / n).read_text(encoding="utf-8") for n in ("v3.css",) if (V3 / n).is_file())
    for href in re.findall(r'<link[^>]+href="(/static/v3/[^"]+\.css)"', _index()):
        css += (STATIC.parent / href.lstrip("/")).read_text(encoding="utf-8")
    m = re.search(r"actionbar__btn--tertiary\s*\{[^}]*flex\s*:\s*0\s+0\s+(\d+)%", css)
    assert m, "thiếu luật CSS .actionbar__btn--tertiary{flex:0 0 N%} (Bỏ qua hẹp hơn)"
    assert 20 <= int(m.group(1)) <= 32, m.group(1)
    assert not re.search(r"v3-adm[^{}]*actionbar__btn--(secondary|main)\s*\{[^}]*flex\s*:\s*0\s+0\s+\d+%", css), "Khác căn và Cùng căn rộng bằng nhau (không đặt % riêng)"


def test_no_admin_route_left_alive_in_v2():
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', _index())
    v3_routes, v2_routes = set(), set()
    for s in srcs:
        text = (STATIC.parent / s.lstrip("/")).read_text(encoding="utf-8")
        (v3_routes if "/v3/" in s else v2_routes).update(_routes_in(text))
    alive = sorted((ALL_ROUTES - v3_routes) & v2_routes)
    assert not alive, "còn sống bằng v2: %s" % alive


# ==========================================================================
# 2. Bốn trạng thái + 403 cho mọi màn
# ==========================================================================
def _break(rep, api, how):
    key = api if " " in api else api
    if how == "network":
        return with_reply(rep, key, {"__network": True})
    if how == "401":
        return with_reply(rep, key, status(401, error="unauthorized"))
    if how == "403":
        return with_reply(rep, key, status(403, error="forbidden"))
    return rep


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", ALL_CASES, ids=ALL_IDS)
def test_data_state_renders_v3_frame_and_content(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep)
    assert not r.get("clickErrors"), r.get("clickErrors")
    assert _marker_ok(r["html"], markers), (path, text_of(r["html"])[:600])
    assert not FAB.search(r["html"]), path + ": FAB / thanh tab dưới"
    assert_v3_links(r["html"], path)


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", ALL_CASES, ids=ALL_IDS)
def test_loading_state_is_skeleton_without_buttons(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="delay")
    assert is_loading(r["html"]), path + ": thiếu khung xương khi đang tải"
    assert r["buttons"] == {}, path + ": không nút đáy khi chưa có dữ liệu"


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", ALL_CASES, ids=ALL_IDS)
def test_network_error_has_retry_alert_and_no_buttons(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="network")
    assert has_retry(r["html"]), path + ": thiếu nút Thử lại"
    assert 'role="alert"' in r["html"], path + ": thiếu role=alert"
    assert r["buttons"] == {}, path


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", ALL_CASES, ids=ALL_IDS)
def test_401_says_expired_without_retry(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=rep, mode="401")
    t = text_of(r["html"])
    assert "hết hạn" in t or "hết phiên" in t or "mở lại" in t, (path, t[:300])
    assert not has_retry(r["html"]), path + ": 401 không có Thử lại"
    assert r["buttons"] == {}, path


ADMIN_403 = [c for c in ALL_CASES if c[0].startswith("/admin")]


@needs_node
@pytest.mark.parametrize("path,rep,markers,api", ADMIN_403, ids=[c[0] for c in ADMIN_403])
def test_403_says_admin_only_without_retry(tmp_path, path, rep, markers, api):
    r = v3(tmp_path, path, replies=_break(rep, api, "403"))
    t = text_of(r["html"])
    assert "chỉ dành cho quản trị" in t or "không có quyền" in t, (path, t[:300])
    assert not has_retry(r["html"]), path + ": 403 không có Thử lại"
    assert r["buttons"] == {}, path


@needs_node
def test_empty_states_use_v2_sentences(tmp_path):
    cases = [("/admin/log", merged(ADMIN_ALL, SETTINGS_EMPTY), "Chưa có thay đổi nào"),
             ("/admin/reviews", merged(ADMIN_ALL, REVIEWS_EMPTY), "Chưa có đánh giá nào"),
             ("/admin/reviews/b1", merged(ADMIN_ALL, REVIEW_ONE_EMPTY), "Chưa có khách nào đánh giá"),
             ("/admin", merged(ADMIN_ALL, SETTINGS_EMPTY), "Chưa có cài đặt nào"),
             ("/admin/khoreview", merged(ADMIN_ALL, KHOREVIEW_EMPTY), "Không còn cặp nào chờ chấm"),
             ("/admin/khoreview/labeled", merged(ADMIN_ALL, LABELED_EMPTY), "Chưa có cặp nào được chấm"),
             ("/admin/khoage", merged(ADMIN_ALL, AGE_EMPTY), "Không có tin nào đang hỏi lại"),
             ("/admin/khometrics", merged(ADMIN_ALL, METRICS_EMPTY), "Chưa có số liệu"),
             ("/dupupdate/tok1", merged(DUP_NOTHING), "Không có gì để cập nhật"),
             ("/xbroker/board/x1", XBOARD_EMPTY, "Chưa ai đề xuất"),
             ("/send/review", {}, "Chưa chọn căn nào")]
    for path, rep, sentence in cases:
        r = v3(tmp_path, path, replies=rep)
        assert sentence in text_of(r["html"]), (path, text_of(r["html"])[:400])
        assert r["buttons"] in ({},) or path in ("/dupupdate/tok1",), (path, r["buttons"])


@needs_node
def test_dupupdate_form_gate_without_handoff_is_empty(tmp_path):
    r = v3(tmp_path, "/dupupdate/form", replies={})
    assert "Không còn gì để so sánh" in text_of(r["html"]) and not r["buttons"].get("main")


@needs_node
def test_unknown_admin_group_says_not_found_group(tmp_path):
    r = v3(tmp_path, "/admin/zzz", replies=ADMIN_ALL)
    assert "Không có nhóm này" in text_of(r["html"])


# ==========================================================================
# 3. Màn chấm cặp: ba nút đáy, ghi nhãn, nhảy cặp, bước gộp, đăng
# ==========================================================================
@needs_node
def test_pair_screen_three_buttons_in_order(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL)
    b = r["buttons0"]
    assert set(b) == {"tertiary", "secondary", "main"}, b
    assert (b["tertiary"]["text"], b["secondary"]["text"], b["main"]["text"]) == ("Bỏ qua", "Khác căn", "Cùng căn")
    assert not any(v["disabled"] for v in b.values())


@needs_node
def test_pair_screen_shows_both_listings_reason_and_diff_table(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL)
    t = text_of(r["html"])
    for must in ("Tin A", "Tin B", "Cùng tòa, giá gần nhau", "So sánh từng trường", "Giá", "12.000.000", "12.500.000", "Số điện thoại"):
        assert must in t, must


@needs_node
@pytest.mark.parametrize("step,label,toast", [(TER, "skip", "Đã bỏ qua cặp này"), (SEC, "different", "Đã ghi: hai tin khác căn")])
def test_pair_label_writes_same_as_v2_and_goes_to_next_pair(tmp_path, step, label, toast):
    r = v3(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL, steps=[step])
    w = writes_to(r, "POST", "/api/admin/khoreview/label")
    assert len(w) == 1 and w[0][2] == {"a": "a1", "b": "b1", "label": label}, w
    assert toast in "".join(last(r)["toasts"]), last(r)["toasts"]
    assert "/api/admin/khoreview" in get_paths(r), "phải đọc lại danh sách để nhảy cặp kế"
    ref = v2(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL, steps=[step])
    assert [w2[2] for w2 in writes(ref)] == [w2[2] for w2 in writes(r)], "lệnh ghi y v2"


@needs_node
def test_pair_label_error_keeps_screen_and_buttons(tmp_path):
    rep = with_reply(ADMIN_ALL, "POST /api/admin/khoreview/label", {"__network": True})
    r = v3(tmp_path, "/admin/khoreview/a1/b1", replies=rep, steps=[SEC])
    a = last(r)
    assert set(a["buttons"]) == {"tertiary", "secondary", "main"} and not any(v["disabled"] for v in a["buttons"].values()), a["buttons"]


@needs_node
def test_pair_same_goes_to_merge_without_writing(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1", replies=ADMIN_ALL, steps=[PRESS])
    assert not writes_to(r, "POST", "/api/admin/khoreview/label"), "Cùng căn chưa ghi nhãn"
    assert any(p.startswith("/admin/khoreview/a1/b1/merge") for p in last(r)["pushes"]), last(r)["pushes"]


@needs_node
def test_merge_screen_buttons_texts_and_preview_post_same_as_v2(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1/merge", replies=ADMIN_ALL, steps=[PRESS])
    b = r["buttons0"]
    assert (b["secondary"]["text"], b["main"]["text"]) == ("Sửa lựa chọn", "Xem trước tin") and "tertiary" not in b, b
    t = text_of(r["html"])
    assert "Chưa lưu" in t and "Bạn chọn khác tin hiện" in t and "Bổ sung từ Tin" in t and "Luôn theo tin hiện" in t
    assert any(p.endswith("/preview") for p in last(r)["pushes"]), last(r)["pushes"]
    ref = v2(tmp_path, "/admin/khoreview/a1/b1/merge", replies=ADMIN_ALL, steps=[PRESS])
    assert [w[2] for w in writes_to(r, "POST", "/api/admin/khoreview/preview")] == [w[2] for w in writes_to(ref, "POST", "/api/admin/khoreview/preview")]


@needs_node
def test_merge_back_button_is_secondary_edit_choices(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1/merge", replies=ADMIN_ALL, steps=[SEC])
    assert not writes_to(r, "POST", "/api/admin/khoreview/label")


@needs_node
def test_preview_publish_flow_and_next_pair_button(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1/preview", replies=ADMIN_ALL, steps=[PRESS])
    b = r["buttons0"]
    assert (b["secondary"]["text"], b["main"]["text"]) == ("Sửa lựa chọn", "Đăng lên danh mục"), b
    assert r["confirms"], "Đăng lên danh mục phải hỏi xác nhận trước"
    w = writes_to(r, "POST", "/api/admin/khoreview/publish")
    ref = v2(tmp_path, "/admin/khoreview/a1/b1/preview", replies=ADMIN_ALL, steps=[PRESS])
    assert [x[2] for x in w] == [x[2] for x in writes_to(ref, "POST", "/api/admin/khoreview/publish")] and len(w) == 1
    a = last(r)
    assert "Đã đăng lên danh mục" in text_of(a["html"]) and "kho123" in text_of(a["html"])
    assert set(a["buttons"]) == {"main"} and a["buttons"]["main"]["text"] in ("Cặp tiếp theo", "Về danh sách"), a["buttons"]


@needs_node
def test_preview_declined_confirm_does_not_publish(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/a1/b1/preview", replies=ADMIN_ALL, steps=[PRESS], confirm=False)
    assert not writes_to(r, "POST", "/api/admin/khoreview/publish")


@needs_node
@pytest.mark.parametrize("path", [p for p in CASE_IDS if p not in ("/admin/khoreview/a1/b1", "/admin/khoreview/a1/b1/merge", "/admin/khoreview/a1/b1/preview")])
def test_other_admin_screens_have_no_bottom_buttons(tmp_path, path):
    rep = next(c[1] for c in CASES if c[0] == path)
    assert v3(tmp_path, path, replies=rep)["buttons"] == {}


# ==========================================================================
# 4. Các màn danh sách / cấu hình: đi tiếp ≤ 2 chạm, ghi đúng như v2
# ==========================================================================
@needs_node
def test_hub_links_reach_every_admin_area(tmp_path):
    r = v3(tmp_path, "/admin", replies=ADMIN_ALL)
    gos = set(attr_vals(r["html"], "data-go"))
    for must in ("/admin/kho", "/admin/broker", "/admin/renter", "/admin/money", "/admin/system", "/admin/switch"):
        # ADMINMENU 04/12: moi muc chi nam o mot nhom; muc kho chi o nhom Kho công khai (khong con tren hub)
        assert any(g.endswith(must) or g == must for g in gos), (must, sorted(gos))


@needs_node
def test_kho_group_note_when_fewer_than_five_groups(tmp_path):
    r = v3(tmp_path, "/admin/kho", replies=ADMIN_ALL)
    assert "nhóm nữa là bot thông báo cho bạn" in text_of(r["html"])


@needs_node
def test_kho_group_failure_does_not_break_settings_part(tmp_path):
    r = v3(tmp_path, "/admin/kho", replies=with_reply(ADMIN_ALL, "/api/admin/khostock", {"__network": True}))
    t = text_of(r["html"])
    assert "Chấm cặp danh mục" in t and "Số liệu danh mục" in t and not r.get("clickErrors")
    hub = text_of(v3(tmp_path, "/admin", replies=ADMIN_ALL)["html"])
    assert "Chấm cặp danh mục" not in hub and "Tình hình danh mục" not in hub and hub.count("Hệ thống") == 1


@needs_node
def test_get_calls_subset_of_v2(tmp_path):
    for path, rep, _m, _a in ALL_CASES:
        a, b = v3(tmp_path, path, replies=rep), v2(tmp_path, path, replies=rep)
        # OPSLOG 06/12: the v3-only «Nhật ký vận hành» row on the hub reads /api/admin/ops (no v2 page exists);
        # it is the one intended exception, any other extra call still fails.
        # RENEWCARD 13/12: the v3-only «Lệch gia hạn» card reads /api/admin/renewal-mismatches.
        assert get_paths(a) - {"/api/admin/ops", "/api/admin/renewal-mismatches"} <= get_paths(b), (path, get_paths(a) - get_paths(b))


def test_group_screen_writes_only_through_existing_api_functions():
    # Tờ sửa (UI.sheet) không chạy được trong bộ node; khoá hợp đồng ở nguồn: cùng hàm API như v2, không tự gọi mạng.
    s = _src("pages-admin3.js") if (V3 / "pages-admin3.js").is_file() else ""
    for fn in ("putAdminSetting", "resetAdminSetting", "setTestTier"):
        assert re.search(r"\b%s\b" % fn, s), "pages-admin3.js phải dùng API.%s như v2" % fn
    assert 'data-akey' in s, "dòng mục cấu hình mang data-akey=<key> như v2"


@needs_node
def test_money_group_reads_profile_but_survives_its_failure(tmp_path):
    ok = v3(tmp_path, "/admin/money", replies=ADMIN_ALL)
    assert "/api/profile" in get_paths(ok)
    bad = v3(tmp_path, "/admin/money", replies=with_reply(ADMIN_ALL, "/api/profile", {"__network": True}))
    assert "Phí chốt" in text_of(bad["html"])


@needs_node
def test_labeled_rows_have_filter_counts_and_row_per_item(tmp_path):
    r = v3(tmp_path, "/admin/khoreview/labeled", replies=ADMIN_ALL)
    t = text_of(r["html"])
    assert "Tất cả" in t and "Cùng căn" in t and "Khác căn" in t and "đổi sau khi chấm" in t, t[:500]
    assert len(attr_vals(r["html"], "data-lab")) == 2, "mỗi cặp đã chấm là một dòng data-lab=<chỉ số>"


def test_labeled_sheet_actions_use_same_api_and_confirm():
    s = _src("pages-admin-kho3.js") if (V3 / "pages-admin-kho3.js").is_file() else ""
    assert re.search(r"\badminKhoUnmerge\b", s) and re.search(r"PF\.confirm|showConfirm", s), "Gỡ gộp: API.adminKhoUnmerge + hỏi xác nhận"
    assert "Mở cặp để chấm lại" in s and "Gỡ gộp" in s


def attr_vals(html, attr):
    return [n.attrs[attr] for n in tree(html).nodes if attr in n.attrs]


@needs_node
def test_khoreview_group_row_opens_first_pair(tmp_path):
    r = v3(tmp_path, "/admin/khoreview", replies=ADMIN_ALL, steps=[{"click": "@[data-pair]"}])
    assert any(p.startswith("/admin/khoreview/a") for p in last(r)["pushes"]), last(r)["pushes"]


# ==========================================================================
# 5. /dupupdate/:id[/:old]
# ==========================================================================
@needs_node
def test_dupupdate_default_all_checked_and_main_label(tmp_path):
    r = v3(tmp_path, "/dupupdate/tok1", replies=DUP)
    b = r["buttons0"]
    assert b["main"]["text"] == "Cập nhật 2 trường" and b["secondary"]["text"] == "Vẫn tạo căn mới" and "tertiary" not in b, b
    t = text_of(r["html"])
    assert "Khác nhau" in t and "Sẽ tự thêm" in t and "ảnh trùng đã bỏ" in t


@needs_node
def test_dupupdate_main_label_follows_selection_like_v2(tmp_path):
    uncheck_all = [{"click": "@[data-dupu-all]"}]
    a = v3(tmp_path, "/dupupdate/tok1", replies=DUP, steps=uncheck_all)
    b = v2(tmp_path, "/dupupdate/tok1", replies=DUP, steps=uncheck_all)
    assert last(a)["buttons"].get("main", {}).get("text") == last(b)["buttons"].get("main", {}).get("text")


@needs_node
def test_dupupdate_update_posts_same_body_as_v2_and_opens_listing(tmp_path):
    rep = merged(DUP, DUP_UPDATE)
    r = v3(tmp_path, "/dupupdate/tok1", replies=rep, steps=[PRESS])
    ref = v2(tmp_path, "/dupupdate/tok1", replies=rep, steps=[PRESS])
    w = writes_to(r, "POST", "/api/canxem/dup/tok1/update")
    assert len(w) == 1 and [x[2] for x in w] == [x[2] for x in writes_to(ref, "POST", "/api/canxem/dup/tok1/update")]
    assert any("/listings/L9" in p for p in last(r)["pushes"] + last(r).get("pushes", [])), last(r)["pushes"]


@needs_node
def test_dupupdate_second_old_listing_uses_old_param(tmp_path):
    rep = merged(DUP, DUP_UPDATE)
    r = v3(tmp_path, "/dupupdate/tok1/L8", replies=rep, steps=[PRESS])
    assert writes_to(r, "POST", "/api/canxem/dup/tok1/update")[0][2]["old_id"] == "L8"


@needs_node
def test_dupupdate_new_listing_asks_confirm_then_posts_new(tmp_path):
    rep = merged(DUP, {"POST /api/canxem/dup/tok1/new": {"ok": True}})
    r = v3(tmp_path, "/dupupdate/tok1", replies=rep, steps=[SEC])
    ref = v2(tmp_path, "/dupupdate/tok1", replies=rep, steps=[SEC])
    assert r["confirms"], "Vẫn tạo căn mới phải hỏi xác nhận"
    assert [w[2] for w in writes(r)] == [w[2] for w in writes(ref)]


@needs_node
def test_dupupdate_none_redirects_to_canxem_dup(tmp_path):
    # màn đích /canxem/dup là route v2 chưa có v3 (ngoài phạm vi), nên không đòi khung v3-page ở cuối: chỉ kiểm có chuyển hướng
    r = run(tmp_path, v3_scripts(), "/dupupdate/tok1", replies=DUP_NONE)
    assert "/canxem/dup/tok1" in json.dumps([r.get("pushes", []), r.get("replaces", []), r.get("urls", [])]) or "canxem" in r.get("url", ""),         "ca không có căn cũ phải chuyển sang /canxem/dup/tok1"


# ==========================================================================
# 6. /xbroker/board/:id  (chọn = shortlist: mỗi lần bấm POST rồi tải lại bảng; nút đáy theo số căn shortlist)
# ==========================================================================
def board(*shortlisted):
    b = XBOARD["/api/xbroker/x1/board"]
    return dict(b, items=[dict(i, shortlisted=i["id"] in shortlisted) for i in b["items"]])


SHORT_OK = {"POST /api/xbroker/x1/shortlist": {"ok": True}, "POST /api/xbroker/x1/skip": {"ok": True},
            "POST /api/xbroker/x1/confirm": {"ok": True}}
# GET bảng trả lần lượt: lúc mở, sau lần bấm 1, sau lần bấm 2.
XSEQ = merged({"/api/xbroker/x1/board": [board(), board("p1"), board("p1", "p2")]}, SHORT_OK)
S1, S2 = {"click": '@[data-short="p1"]'}, {"click": '@[data-short="p2"]'}


@needs_node
def test_harness_v2_xboard_selection_buttons(tmp_path):
    r = v2(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1, S2])
    assert r["afters"][0]["hit"] is not None and r["afters"][1]["hit"] is not None, "bộ chạy phải tìm thấy nút data-short"
    assert r["afters"][0]["buttons"]["main"]["text"] == "Xác nhận 1 căn"
    assert r["afters"][1]["buttons"]["main"]["text"] == "So sánh 2 căn" and r["afters"][1]["buttons"]["secondary"]["text"] == "Xác nhận 2 căn"


@needs_node
def test_xboard_button_labels_follow_selection(tmp_path):
    r = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1, S2])
    assert r["buttons0"] == {}, "chưa chọn: không nút đáy"
    one, two = r["afters"]
    assert one["buttons"] == {"main": {"text": "Xác nhận 1 căn", "disabled": False}}, one["buttons"]
    assert two["buttons"]["main"]["text"] == "So sánh 2 căn" and two["buttons"]["secondary"]["text"] == "Xác nhận 2 căn", two["buttons"]
    assert [w[2] for w in writes(r)] == [{"proposed_id": "p1", "on": True}, {"proposed_id": "p2", "on": True}], writes(r)


@needs_node
def test_xboard_confirm_asks_then_posts_same_body_as_v2(tmp_path):
    steps = [S1, PRESS]
    r = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=steps)
    ref = v2(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=steps)
    assert r["afters"][-1]["confirms"], "Xác nhận phải hỏi trước (không rút lại được)"
    w = writes_to(r, "POST", "/api/xbroker/x1/confirm")
    assert len(w) == 1 and [x[2] for x in w] == [x[2] for x in writes_to(ref, "POST", "/api/xbroker/x1/confirm")], w


@needs_node
def test_xboard_declined_confirm_does_not_post(tmp_path):
    r = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1, PRESS], confirm=False)
    assert not writes_to(r, "POST", "/api/xbroker/x1/confirm")


@needs_node
def test_xboard_view_only_has_no_bottom_buttons(tmp_path):
    r = v3(tmp_path, "/xbroker/board/x1", replies=XBOARD_VIEW_ONLY)
    assert r["buttons0"] == {} and r["buttons"] == {}


@needs_node
def test_xboard_compare_view_has_confirm_and_back(tmp_path):
    r = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1, S2, PRESS])
    b = r["afters"][-1]["buttons"]
    assert b["main"]["text"] == "Xác nhận 2 căn" and b["secondary"]["text"] == "Quay lại", b
    back = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1, S2, PRESS, SEC])
    assert back["afters"][-1]["buttons"]["main"]["text"] == "So sánh 2 căn"


@needs_node
def test_xboard_card_has_detail_button_instead_of_skip(tmp_path):
    """Khanh 23/11: nút "Chi tiết" thay nút "Bỏ qua" trên thẻ; Bỏ qua nằm trong bảng trượt Chi tiết."""
    html = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ)["html"]
    cards = re.findall(r'<article class="v3-xb-card.*?</article>', html, re.S)
    assert cards
    for c in cards:
        if "data-rented" in c or "Đã xác nhận" in c:
            continue
        assert re.search(r'<button[^>]*data-detail="[^"]+"[^>]*>[^<]*Chi tiết', c), "thẻ phải có nút Chi tiết"
        assert "data-skip" not in c and "Bỏ qua" not in text_of(c), "Bỏ qua không còn trên thẻ"
        assert "data-short" in c, "nút trái tim vẫn ở thẻ"


def test_xboard_detail_sheet_source_contract():
    src = _src("pages-xboard.js")
    assert "TrueNestV3Detail" in src and "render(" in src, "bảng trượt dùng chi tiết căn v3 dùng chung"
    assert "UI.sheet(" in src and "data-detail" in src
    assert re.search(r"data-skip", src) and "mark('skip'" in src, "Bỏ qua nằm trong bảng và vẫn gọi API.xbSkip"
    for banned in ("fetch(", "window.Telegram", "location."):
        assert banned not in src, banned


# ==========================================================================
# 7. /listings/:id/post  +  /send/review
# ==========================================================================
@needs_node
def test_post_no_text_main_is_create_and_posts_like_v2(tmp_path):
    rep = merged(LISTING, POST_NONE, {"POST /api/post/L1/generate": {"ok": True, "text": "Bài mới", "langs": ["vi"]}})
    r = v3(tmp_path, "/listings/L1/post", replies=rep, steps=[PRESS])
    assert r["buttons0"] == {"main": {"text": "Tạo bài đăng", "disabled": False}}, r["buttons0"]
    ref = v2(tmp_path, "/listings/L1/post", replies=rep, steps=[PRESS])
    assert [w[2] for w in writes(r)] == [w[2] for w in writes(ref)] and writes(r)


@needs_node
def test_post_with_text_has_edit_and_copy_and_shows_stats(tmp_path):
    r = v3(tmp_path, "/listings/L1/post", replies=merged(LISTING, POST_HAS), steps=[PRESS])
    b = r["buttons0"]
    # Khanh 27/11 (theo quyết định mới nhất = mẫu T6 trong bộ mẫu duyệt 23/11): Sao chép bài đăng + Chia sẻ; Sửa bài vào đầu Xem trước.
    assert (b["main"]["text"], b["secondary"]["text"]) == ("Sao chép bài đăng", "Chia sẻ"), b
    assert "data-edit-post" in r["html"], "Sửa bài nằm ở đầu khung Xem trước"
    assert any("Cho thuê 2PN Hoàng Sa" in c for c in last(r)["copies"]), last(r)["copies"]
    t = text_of(r["html"])
    assert "Ký tự" in t and "Dòng" in t and "Ngôn ngữ" in t


@needs_node
def test_post_outdated_banner_and_regenerate_like_v2(tmp_path):
    rep = merged(LISTING, {"/api/post/L1": dict(POST_HAS["/api/post/L1"], outdated=True)},
                 {"POST /api/post/L1/regenerate": {"ok": True, "text": "Bài mới", "langs": ["vi"]}})
    r = v3(tmp_path, "/listings/L1/post", replies=rep, steps=[{"click": "@[data-regen]"}])
    assert "Thông tin căn đã đổi" in text_of(r["html"])
    assert writes_to(r, "POST", "/api/post/L1/regenerate")


@needs_node
def test_send_review_buttons_copy_and_send_like_v2(tmp_path):
    rep = merged(SEND_PREVIEW, LISTING, {"POST /api/share": {"token": "tok9", "url": "/s/tok9"},
                                         "POST /api/share/prepare": {"ok": True, "prepared_id": "pm1"}})
    r = v3(tmp_path, SEND_Q, replies=rep)
    b = r["buttons0"]
    assert (b["main"]["text"], b["secondary"]["text"]) == ("Gửi cho khách", "Quay lại chọn"), b  # 23/11 theo mẫu T7; không có client => "khách"
    t = text_of(r["html"])
    assert "2PN Hoàng Sa" in t and "1PN Mỹ Khê" in t and "Chuẩn" in t and "Ngắn" in t
    s = v3(tmp_path, SEND_Q, replies=rep, steps=[PRESS])
    ref = v2(tmp_path, SEND_Q, replies=rep, steps=[PRESS])
    assert [w[2] for w in writes(s)] == [w[2] for w in writes(ref)] and writes(s)


@needs_node
def test_send_review_copy_copies_text_and_shows_toast(tmp_path):
    r = v3(tmp_path, SEND_Q, replies=merged(SEND_PREVIEW, LISTING), steps=[{"click": "@[data-copy]"}])
    assert any("em gửi chị 2 căn" in c for c in last(r)["copies"]), last(r)["copies"]


# 23/11 SENDPREVIEW-EXT: màn xem lại có khối "Gửi cho <khách>", dòng căn có ảnh/giá/tuổi, nút theo mẫu T7
SEND_X = {"POST /api/send/preview": dict(SEND_PREVIEW["POST /api/send/preview"],
    client={"name": "Anh Minh", "summary": "1PN · Sơn Trà · tới 19M"},
    listings=[{"id": "L1", "title": "2PN Hoàng Sa", "photo": "/p/a.jpg", "price": 17_500_000, "age_days": 3},
              {"id": "L2", "title": "1PN Mỹ Khê", "photo": None, "price": 12_000_000, "age_days": 0}])}


@needs_node
def test_send_review_shows_client_card_and_rich_rows(tmp_path):
    r = v3(tmp_path, SEND_Q, replies=merged(SEND_X, LISTING))
    t = text_of(r["html"])
    assert "Gửi cho" in t and "Anh Minh" in t and "1PN · Sơn Trà · tới 19M" in t, t[:400]
    assert "17,5" in t and "3 ngày" in t, "dòng căn phải có giá và tuổi: " + t[:600]
    assert "/p/a.jpg" in r["html"], "dòng căn có ảnh khi API trả photo"
    assert "get /api/client" not in " ".join(get_paths(r)).lower() and not [p for p in get_paths(r) if p.startswith("/api/client")],         "không thêm GET riêng cho khách: dữ liệu khách đến từ /api/send/preview"


@needs_node
def test_send_review_buttons_named_after_client_and_back(tmp_path):
    r = v3(tmp_path, SEND_Q, replies=merged(SEND_X, LISTING))
    b = r["buttons0"]
    assert (b["main"]["text"], b["secondary"]["text"]) == ("Gửi cho Anh Minh", "Quay lại chọn"), b
    s = v3(tmp_path, SEND_Q, replies=merged(SEND_X, LISTING), steps=[SEC])
    assert [w for w in writes(s) if w[1] != "/api/send/preview"] == [], "Quay lại chọn không được ghi gì (chỉ POST xem trước lúc mở màn)"


@needs_node
def test_send_review_rows_without_extra_fields_still_render(tmp_path):
    """Máy chủ cũ/thiếu trường: dòng căn vẫn vẽ được (không ảnh/giá/tuổi), nút chính rơi về 'Gửi cho khách'."""
    r = v3(tmp_path, SEND_Q, replies=merged(SEND_PREVIEW, LISTING))
    assert "2PN Hoàng Sa" in text_of(r["html"]) and r["buttons0"]["main"]["text"] == "Gửi cho khách"


@needs_node
def test_send_review_without_ids_is_empty_with_link_to_listings(tmp_path):
    r = v3(tmp_path, "/send/review", replies={})
    assert "Chưa chọn căn nào" in text_of(r["html"])
    assert "/listings" in attr_vals(r["html"], "data-go") or "Mở danh sách căn" in text_of(r["html"])
    assert r["buttons"] == {}


# ==========================================================================
# 8. Số tay chạm: mọi màn ≥2 chạm từ trang chính (bản đồ trang)
# ==========================================================================
def test_page_map_lists_every_new_route():
    doc = (STATIC.parents[1] / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    missing = [r for r in sorted(ALL_ROUTES) if r not in doc]
    assert not missing, "bản đồ trang thiếu: %s" % missing


# ==========================================================================
# H7 · Dòng "Chấm cặp kho (n)" trên trang chính khi is_admin (Khanh quyết 23/11: KHÔNG miễn luật ≤ 2 chạm).
# Làm SAU khi PENDVIEW (ux-miniapp, sửa pages-hub.js) gộp; test này đỏ tới lúc đó.
# ==========================================================================
HUB_TODAY = {"/api/today": {"registered": True, "counts": {"listings": 3, "clients": 2}, "open_clients": [], "open_clients_total": 0}}


def hub(tmp_path, **kw):
    """Trang chính: nạp thêm v3/pages-hub.js (không nằm trong bộ nạp admin)."""
    sc = v3_scripts()
    i = next(k for k, x in enumerate(sc) if x.endswith("ui3.js"))
    sc.insert(i + 1, str(V3 / "pages-hub.js"))
    r = run(tmp_path, sc, "/", **kw)
    assert "v3-hub" in r["html"], "trang chính không do v3 dựng"
    return r


def test_hub_admin_row_links_to_pair_review_with_count(tmp_path):
    r = hub(tmp_path, replies=merged(HUB_TODAY, {"/api/profile": {"name": "Admin", "tier": "free", "is_admin": True}}, KHOREVIEW))
    html = r["html"]
    assert "Chấm cặp danh mục" in text_of(html), "trang chính thiếu dòng Chấm cặp kho khi is_admin"
    assert "/admin/khoreview" in attr_vals(html, "data-go"), "dòng phải đi thẳng /admin/khoreview (2 chạm)"
    assert "/api/admin/khoreview" in get_paths(r), "số cặp lấy từ GET /api/admin/khoreview (open_pairs)"
    assert "4" in text_of(html), "phải hiện số cặp chờ chấm (open_pairs=4)"


def test_hub_admin_row_survives_count_failure(tmp_path):
    r = hub(tmp_path, replies=merged(HUB_TODAY, {"/api/profile": {"name": "Admin", "tier": "free", "is_admin": True}},
                                          {"/api/admin/khoreview": {"__network": True}}))
    assert "/admin/khoreview" in attr_vals(r["html"], "data-go"), "lỗi lấy số cặp không được làm mất dòng; chỉ ẩn số"
    assert "Hôm nay" in text_of(r["html"]) or "TrueNest" in text_of(r["html"]), "phần còn lại của trang chính vẫn hiện"


def test_hub_no_admin_row_for_non_admin(tmp_path):
    r = hub(tmp_path, replies=merged(HUB_TODAY, {"/api/profile": {"name": "Môi giới", "tier": "free"}}, KHOREVIEW))
    assert "Chấm cặp danh mục" not in text_of(r["html"])
    assert not [p for p in get_paths(r) if p.startswith("/api/admin")], "môi giới thường không được gọi API admin từ trang chính"


def test_index_loader_collects_script_sources():
    """Lỗi đã xảy ra 23/11: mất đối số querySelectorAll của Array.prototype.map.call làm MỌI trang /v3 kẹt ở 'Đang tải'."""
    html = _index()
    pat = r"Array\.prototype\.map\.call\(\s*document\.querySelectorAll\('script\[type=\"application/x-truenest-script\"\]'\),\s*function \(node\)"
    assert re.search(pat, html), "v3/index.html: bộ nạp tệp mất lời gọi document.querySelectorAll(script[type=application/x-truenest-script])"


@needs_node
def test_preview_screen_reuses_v3_listing_detail_not_own_frame(tmp_path):
    """Mau 05-preview (Khanh 23/11): Xem truoc dung lai chi tiet can v3 (window.TrueNestV3Detail.render, che do khong-broker),
    khong ve khung rieng v3-adm-hero / v3-adm-pv."""
    r = v3(tmp_path, "/admin/khoreview/a1/b1/preview", replies=ADMIN_ALL)
    h = last(r)["html"]
    assert 'class="tn-detail' in h and "tn-dp" in h, "phai dung khung chi tiet can v3 (tn-detail + khoi gia tn-dp)"
    assert "v3-adm-hero" not in h and "v3-adm-pv" not in h, "khong tu ve khung moi"
    assert "data-act=\"status\"" not in h and "Gọi chủ nhà" not in h, "che do xem truoc khong co nut cua moi gioi / so chu nha"
    t = text_of(h)
    assert "bạn chọn" in t or "bổ sung" in t, "giu cac cham nho chi admin thay"
    assert "Chưa đăng" in t, "giu nhan Chua dang"


def _pet_cell(html):
    import re
    m = re.search(r'<[^>]*class="tn-fact[^"]*"[^>]*>(?:(?!</(?:div|button)>).)*?Thú cưng(?:(?!</(?:div|button)>).)*</(?:div|button)>', html, re.S)
    return text_of(m.group(0)) if m else ""


@needs_node
@pytest.mark.parametrize("policy,expect", [("allowed", "Có"), ("not_allowed", "Không")])
def test_detail_pet_cell_is_only_yes_or_no(tmp_path, policy, expect):
    """Khanh 23/11: o Thu cung trong luoi thong so khung chi tiet chung chi ghi Co/Khong (nhan o van la Thu cung)."""
    body = json.loads(json.dumps(PREVIEW_BODY))
    body["entry"]["pet_policy"] = policy
    r = v3(tmp_path, "/admin/khoreview/a1/b1/preview", replies=with_reply(ADMIN_ALL, "POST /api/admin/khoreview/preview", body))
    cell = _pet_cell(last(r)["html"])
    assert "Thú cưng" in cell, "thieu o Thu cung"
    assert expect in cell and "cho nuôi" not in cell.lower() and "Được" not in cell, cell
    assert cell.replace("Thú cưng", "").strip() == expect, cell


@needs_node
def test_xboard_shortlist_is_icon_button_with_accessible_name(tmp_path):
    """Khanh 23/11: nut Shortlist doi thanh icon tim/bookmark (chu chi con trong aria-label); van la nut data-short."""
    import re
    r = v3(tmp_path, "/xbroker/board/x1", replies=XSEQ, steps=[S1])
    for h in (r["html"], r["afters"][0]["html"]):
        btns = re.findall(r'<button[^>]*data-short="[^"]*"[^>]*>.*?</button>', h, re.S)
        assert btns, "khong thay nut data-short"
        for b in btns:
            assert "<svg" in b, "nut Shortlist phai la icon"
            assert "Shortlist" not in text_of(b), "khong con chu Shortlist hien tren nut"
            assert re.search(r'aria-label="[^"]*[Ss]hortlist', b), "icon phai co aria-label ten Shortlist"


# --- Dong so sanh gia 1 dong (Khanh 23/11: "sao bi thanh 2 dong") ---
@needs_node
@pytest.mark.parametrize("pct,expect", [(-12.0, "Thấp hơn trung vị 12%"), (8.0, "Cao hơn trung vị 8%"), (0.2, "Sát trung vị")])
def test_market_chip_is_one_short_line(tmp_path, pct, expect):
    import test_v3_n2fix as n2f
    mk = dict(n2f.MARKET, vs_median_pct=pct, count=24,
              label_vi="cao hơn 8% so với trung vị căn cùng quận, số PN, loại nhà")
    html = v3(tmp_path, "/listings/L1", replies=n2f.detail(market=mk))["html"]
    i = html.find('class="tn-mk')
    chip = text_of(html[html.rfind("<", 0, i):][:600].split("</span></span>")[0]) if i >= 0 else ""
    assert expect in chip and "24 căn" in chip, chip
    assert "số PN, loại nhà" not in chip and "cùng quận" not in chip, "bo cau dai cua may chu khoi dong"
    assert len(chip) <= 48, "chip phai du ngan de vua 1 dong o 390px: %d ky tu" % len(chip)


def test_market_chip_css_forbids_wrapping():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    blocks = re.findall(r"[^{}]*\.tn-mk[^{}]*\{[^}]*\}", css)
    assert any("white-space:nowrap" in b.replace(" ", "") for b in blocks), "v3.css: .tn-mk phai nowrap (1 dong)"


# --- Khối giá so với thị trường, mẫu A "dải phổ biến" (Khanh chọn 23/11; ui/mock-v3-market2-2026-11-23/A-dai-pho-bien-*.png) ---
RANGE = dict(price=13_000_000, median=12_000_000, p25=11_000_000, p75=14_000_000, min=10_500_000, max=15_000_000)


def _mkb(tmp_path, **over):
    import test_v3_n2fix as n2f
    mk = dict(n2f.MARKET, vs_median_pct=8.0, count=24, label_vi="cao hơn 8% so với trung vị", **RANGE)
    mk.update(over)
    return v3(tmp_path, "/listings/L1", replies=n2f.detail(market=mk))["html"]


def _left(html, cls):
    m = re.search(r'class="[^"]*%s[^"]*"[^>]*style="[^"]*left:\s*([0-9.]+)%%' % cls, html)
    return float(m.group(1)) if m else None


@needs_node
def test_market_block_a_shows_verdict_labels_and_bar(tmp_path):
    """Mẫu A2-gon (Khanh duyệt 23/11): câu so + "24 căn" chung một dòng, thanh mỏng, chỉ số ở hai đầu."""
    html = _mkb(tmp_path)
    t = text_of(html)
    assert "tn-mkb" in html
    assert "Cao hơn trung vị 8%" in t and "24 căn" in t
    assert "10,5tr" in t and "15tr" in t, t
    for gone in ("Phần lớn căn tương tự", "Trung vị 12tr", "Giá 13tr so với", "Thấp 10,5tr", "Cao 15tr"):
        assert gone not in t, "A2 bỏ chữ thừa: " + gone
    for part in ("tn-mkb__bar", "tn-mkb__band", "tn-mkb__med", "tn-mkb__dot"):
        assert part in html, part
    head = html[html.index("tn-mkb"):]
    assert head.index("Cao hơn trung vị 8%") < head.index("tn-mkb__bar"), "câu so nằm trên thanh"


@needs_node
def test_market_block_a_positions_are_percent_of_min_max(tmp_path):
    html = _mkb(tmp_path)
    assert abs(_left(html, "tn-mkb__med") - 33.33) < 0.1      # (12-10,5)/(15-10,5)
    assert abs(_left(html, "tn-mkb__dot") - 55.56) < 0.1      # (13-10,5)/4,5
    band = re.search(r'tn-mkb__band[^>]*style="([^"]*)"', html).group(1)
    assert "left:11.11%" in band.replace(" ", "") or abs(float(re.search(r"left:\s*([0-9.]+)%", band).group(1)) - 11.11) < 0.1
    assert abs(float(re.search(r"width:\s*([0-9.]+)%", band).group(1)) - 66.67) < 0.1


@needs_node
def test_market_block_a_dot_is_clamped_inside_the_bar(tmp_path):
    html = _mkb(tmp_path, price=16_500_000, vs_median_pct=37.5)
    assert 99.9 <= _left(html, "tn-mkb__dot") <= 100.0
    html = _mkb(tmp_path, price=9_000_000, vs_median_pct=-25.0)
    assert 0.0 <= _left(html, "tn-mkb__dot") <= 0.1


@needs_node
@pytest.mark.parametrize("over", [dict(min=15_000_000, max=15_000_000), dict(min=None), dict(max=10_000_000), dict(p25=14_000_000, p75=11_000_000)])
def test_market_block_a_degenerate_range_says_not_enough_data(tmp_path, over):
    html = _mkb(tmp_path, **over)
    t = text_of(html)
    assert "chưa đủ dữ liệu" in t.lower(), t
    for bad in ("NaN", "Infinity", "undefined", "tn-mkb__band", "tn-mkb__dot"):
        assert bad not in html, bad


@needs_node
def test_market_block_without_range_keys_keeps_one_line_chip(tmp_path):
    import test_v3_n2fix as n2f
    html = v3(tmp_path, "/listings/L1", replies=n2f.detail(market=dict(n2f.MARKET, vs_median_pct=8.0, count=24)))["html"]
    assert 'class="tn-mk ' in html and "tn-mkb" not in html


def test_market_block_a_css_has_no_hex_colours():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    blocks = re.findall(r"[^{}]*\.tn-mkb[^{}]*\{[^}]*\}", css)
    assert blocks, "v3.css: thiếu kiểu .tn-mkb"
    assert not [b for b in blocks if re.search(r"#[0-9a-fA-F]{3,6}", b)], "mã hex ngoài tokens.css"
