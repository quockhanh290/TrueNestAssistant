"""OPSLOG 06/12: v3 screens /admin/ops and /admin/ops/:id (same node driver as the PILOTTRACK screens).

Four tabs, ONE «Lọc» button opening the «Bộ lọc» sheet (and «Kết quả» only on the sent tab), summary chips with ×,
four states + 403, no bottom button, static gate, the hub row, the detail sections of the mock."""
import pathlib
import re
import sys
from urllib.parse import parse_qs, urlparse

import pytest

_AB = pathlib.Path(__file__).resolve().parent / "acceptance" / "adminbrokers"
if str(_AB) not in sys.path:
    sys.path.insert(0, str(_AB))

import adminbrokers_harness  # noqa: E402,F401  (puts tests/ on sys.path)
import test_v3_admin as va  # noqa: E402
import test_v3_n1 as n1  # noqa: E402
import test_v3_n4a as n4a  # noqa: E402
import test_v3_n5 as n5  # noqa: E402
from test_v3_n2 import FAB, text_of, tree  # noqa: E402

pytestmark = pytest.mark.timeout(120)
V3 = n1.V3
STATIC = V3.parent
NEW = "pages-admin-ops3.js"
NOW = va.NOW
needs_node = n1.needs_node


def v3_scripts():
    n1._need(NEW, *va.ADMIN_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + n4a.N4A_FILES + n5.N5_FILES
                                   + ("pages-listings.js", "pages-admin-brokers3.js", "pages-admin-pilot3.js", NEW)
                                   + va.ADMIN_FILES] + n1._v2(*va.V2_PAGES))


def v3(tmp_path, path, **kw):
    r = va.run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng"
    if kw.get("steps"):
        for a in r["afters"]:
            assert a["hit"] is not None, "bộ chạy không tìm thấy chỗ bấm: %r" % (a["step"],)
        assert not r.get("clickErrors"), r.get("clickErrors")
        r = dict(r, html=r["afters"][-1]["html"], urls=r["afters"][-1]["urls"])
    return r


E1 = {"id": "a12", "at": NOW - 120, "level": "crit", "source": "web", "kind": "web_5xx", "title": "Web trả 14 lỗi 5xx trong 10 phút",
      "broker_id": None, "broker_name": None, "state": "open"}
E2 = {"id": "a13", "at": NOW - 3600, "level": "warn", "source": "bot", "kind": "broker_blocked_bot",
      "title": "Môi giới Trần Quang Vinh đã chặn bot", "broker_id": 9101, "broker_name": "Trần Quang Vinh", "state": "done"}
E3 = {"id": "p7", "at": NOW - 26 * 3600, "level": "error", "source": "ai", "kind": "Timeout", "title": "AI hết giờ",
      "broker_id": None, "broker_name": None, "state": None}
OPS = {"tab": "open", "filters": {}, "open_count": 9, "total": 2, "more": False, "items": [E1, E2, E3]}
MG = [{"broker_id": None, "events": 5, "errors": 2, "open": 3, "last_title": "Web trả 14 lỗi", "last_at": NOW, "broker_name": None},
      {"broker_id": 9101, "events": 2, "errors": 0, "open": 1, "last_title": "Đã chặn bot", "last_at": NOW, "broker_name": "Trần Quang Vinh"}]
SENT = [{"id": "e5", "event_id": "a12", "at": NOW - 100, "level": "crit", "source": "web", "title": "Web trả 14 lỗi 5xx trong 10 phút.",
         "text": "💥 Web trả 14 lỗi 5xx trong 10 phút.", "topic": "can_xu_ly", "delivered": "ok", "send_error": "", "broker_id": None},
        {"id": "e6", "event_id": "e6", "at": NOW - 90, "level": "crit", "source": "ai", "title": "AI chạm trần chi tiêu trong ngày.",
         "text": "🤖 AI chạm trần chi tiêu trong ngày.", "topic": "can_xu_ly", "delivered": "fail", "send_error": "TelegramError", "broker_id": None}]
DETAIL = {"id": "a13", "at": NOW - 3600, "level": "warn", "source": "bot", "kind": "broker_blocked_bot",
          "title": "Môi giới Trần Quang Vinh đã chặn bot", "broker_id": 9101, "broker_name": "Trần Quang Vinh", "state": "done",
          "messages": [{"at": NOW - 3590, "text": "🚫 Môi giới Trần Quang Vinh đã chặn bot hoặc không nhắn được.", "topic": "can_xu_ly",
                        "delivered": "ok", "send_error": "", "kind": "broker_blocked_bot"}],
          "tech": [{"k": "signal", "v": "broker_blocked_bot"}, {"k": "kind", "v": "Forbidden"}],
          "steps": [{"step": "created", "at": NOW - 3600}, {"step": "notified", "at": NOW - 3590, "delivered": "ok", "topic": "can_xu_ly"},
                    {"step": "action", "at": NOW - 3400, "action": "view", "label": "Xem môi giới", "ok": True, "result": "ok"},
                    {"step": "closed", "at": NOW - 3000, "how": "auto"}],
          "related_kind": [dict(E2, id="a2", title="Môi giới Lê Thị Mai đã chặn bot", at=NOW - 86400 - 60)],
          "related_broker": [dict(E3, id="p9", title="Tin nhắc lịch xem gửi lỗi (403)", source="outbox", broker_id=9101)],
          "request_id": "r55"}
ALL = va.merged(va.ADMIN_ALL, {"/api/admin/ops": OPS, "/api/admin/ops/a13": DETAIL})
CASES = [("/admin/ops", "/api/admin/ops"), ("/admin/ops/a13", "/api/admin/ops/a13")]
IDS = [c[0] for c in CASES]


def _src():
    return (V3 / NEW).read_text(encoding="utf-8")


def attr_vals(html, attr):
    return [n.attrs[attr] for n in tree(html).nodes if attr in n.attrs]


def ops_queries(r):
    return [parse_qs(urlparse(u[1]).query) for u in r["urls"] if u[0] == "GET" and u[1].split("?")[0].endswith("/api/admin/ops")]


def test_routes_index_and_static_gate():
    s = _src()
    assert set(re.findall(r"App\.route\(\s*'([^']*)'", s)) == {"/admin/ops", "/admin/ops/:id"}
    idx = (V3 / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', idx)
    assert srcs.index("/static/v3/" + NEW) < srcs.index("/static/v3/pages-admin3.js"), "trước /admin/:group"
    assert "'pages-admin-ops3'" in re.search(r"var BROKER_ONLY = \[(.*?)\];", idx, re.S).group(1)
    assert '/static/v3/adminops3.css' in idx
    css = (V3 / "adminops3.css").read_text(encoding="utf-8")
    for text in (s, css):
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", text)
    assert "fetch(" not in s and "window.Telegram" not in s and not re.search(r"\blocation\b", s)
    assert not re.search(r"\bfab\b|tabbar|bottom-nav", s, re.I)
    api = (STATIC / "v2" / "api2.js").read_text(encoding="utf-8")
    assert re.search(r"\badminOps\s*:", api) and re.search(r"\badminOpsOne\s*:", api)


@needs_node
def test_hub_has_ops_row_with_open_count(tmp_path):
    r = v3(tmp_path, "/admin", replies=ALL)
    t = text_of(r["html"])
    assert "Việc cần làm" in t and "Nhật ký vận hành" in t and "9 sự kiện đang mở · mới nhất" in t, t[:600]
    assert "/admin/ops" in attr_vals(r["html"], "data-go")


@needs_node
def test_open_tab_rows_tabs_and_one_filter_button(tmp_path):
    r = v3(tmp_path, "/admin/ops", replies=ALL)
    t = text_of(r["html"])
    for must in ("Đang mở", "Tất cả", "Theo môi giới", "Tin đã gửi cho Khanh", "sự kiện đang mở · giờ Việt Nam", "Lọc",
                 "Web trả 14 lỗi 5xx trong 10 phút", "Web", "Hệ thống", "Mở", "Trần Quang Vinh", "Đã xử lý", "Bot"):
        assert must in t, (must, t[:800])
    assert len(attr_vals(r["html"], "data-filter")) == 1, "MỘT nút Lọc"
    assert "/admin/ops/a12" in attr_vals(r["html"], "data-go")
    assert not FAB.search(r["html"]) and r["buttons"] == {}
    assert ops_queries(r)[0].get("tab") == ["open"]


# Bottom sheet «Bộ lọc» (UI.sheet) không dựng được trong bộ node: kiểm ở tests/test_opslog_browser_06_12.py (Chromium thật).


@needs_node
def test_sent_tab_rows(tmp_path):
    rep = va.merged(ALL, {"/api/admin/ops": dict(OPS, tab="sent", items=SENT)})
    r = v3(tmp_path, "/admin/ops", replies=rep, steps=[{"click": '@[data-tab="sent"]'}])
    t = text_of(r["html"])
    for must in ("tin bot ops đã gửi", "Chủ đề Cần xử lý · bot ops", "Gửi được", "Gửi lỗi", "Lỗi: TelegramError"):
        assert must in t, (must, t[:800])
    assert "/admin/ops/a12" in attr_vals(r["html"], "data-go"), "tin của một cảnh báo mở cảnh báo đó"


@needs_node
def test_mg_tab_system_first_and_tap_filters_all_tab(tmp_path):
    rep = va.merged(ALL, {"/api/admin/ops": dict(OPS, tab="mg", items=MG)})
    r = v3(tmp_path, "/admin/ops", replies=rep, steps=[{"click": '@[data-tab="mg"]'}])
    t = text_of(r["html"])
    assert t.index("Hệ thống") < t.index("Trần Quang Vinh") and "Không gắn với môi giới" in t and "đang mở" in t
    r2 = v3(tmp_path, "/admin/ops", replies=rep, steps=[{"click": '@[data-tab="mg"]'}, {"click": '@[data-mg="9101"]'}])
    q = ops_queries(r2)[-1]
    assert q.get("tab") == ["all"] and q.get("broker") == ["9101"] and "Môi giới: Trần Quang Vinh" in text_of(r2["html"])


@needs_node
def test_all_tab_groups_by_day(tmp_path):
    rep = va.merged(ALL, {"/api/admin/ops": dict(OPS, tab="all")})
    t = text_of(v3(tmp_path, "/admin/ops", replies=rep, steps=[{"click": '@[data-tab="all"]'}])["html"])
    assert "Hôm nay" in t and "Hôm qua" in t


@needs_node
def test_empty_and_filtered_empty(tmp_path):
    rep = va.merged(ALL, {"/api/admin/ops": dict(OPS, items=[], total=0, open_count=0)})
    assert "Chưa có sự kiện nào" in text_of(v3(tmp_path, "/admin/ops", replies=rep)["html"])
    # rỗng do lọc: tests/test_opslog_browser_06_12.py::test_filtered_empty


@needs_node
def test_detail_sections(tmp_path):
    r = v3(tmp_path, "/admin/ops/a13", replies=ALL)
    t = text_of(r["html"])
    for must in ("Môi giới Trần Quang Vinh đã chặn bot", "Đã xử lý", "Cảnh báo · Trần Quang Vinh", "Tin đã gửi cho Khanh",
                 "Chủ đề Cần xử lý", "Đã che: token hiện ***, số điện thoại hiện 090***.", "Chi tiết kỹ thuật", "Tín hiệu",
                 "Diễn biến", "Tạo", "Báo", "Khanh bấm «Xem môi giới»", "Tự đóng", "Sự kiện liên quan", "Cùng loại",
                 "Cùng môi giới, ±10 phút", "Tin nhắc lịch xem gửi lỗi (403)", "Thông tin liên quan", "Xem môi giới", "Dòng thời gian",
                 "Chỉ xem. Để xử lý, dùng nút trên tin nhắn của bot ops."):
        assert must in t, (must, t[:1200])
    go = attr_vals(r["html"], "data-go")
    assert "/admin/brokers/9101" in go and "/admin/timeline/r55/9101" in go and "/admin/ops/a2" in go
    assert r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_loading(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="delay")
    assert n1.is_loading(r["html"]) and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_network_error(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="network")
    assert n1.has_retry(r["html"]) and 'role="alert"' in r["html"] and r["buttons"] == {}
    assert "Không tải được" in text_of(r["html"])


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_401(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="401")
    t = text_of(r["html"])
    assert "Phiên đã hết hạn" in t and "mở lại từ bot ops" in t and not n1.has_retry(r["html"])


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_403(tmp_path, path, api):
    r = v3(tmp_path, path, replies=va.with_reply(ALL, api, va.status(403, error="not_admin")))
    t = text_of(r["html"])
    assert "chỉ dành cho quản trị" in t and not n1.has_retry(r["html"])
