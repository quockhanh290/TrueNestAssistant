"""ADMINWIDE 07/12: du lieu gia cho cac man Quan tri (khong cham DB, khong cham staging).

Dung chung cho tests/test_adminwide_07_12.py va ui/mock-admin-wide-2026-12-07/shoot_real.py.
`install(ctx, settings, mode)` chan moi lan goi /api/ cua trang va tra JSON gia; mode:
  ok     du lieu day du
  empty  danh sach rong
  error  500 (loi mang)
  401    het phien
  hang   /api/admin/brokers khong bao gio tra loi (xem khung xuong)
"""
import json
import re
import os
import time
from urllib.parse import parse_qs, urlparse

NOW = float(os.environ.get('ADMINWIDE_NOW') or time.time())
H, D = 3600, 86400

def _svg(c1, c2):
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='300' height='220'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
           "<stop offset='0' stop-color='%s'/><stop offset='1' stop-color='%s'/></linearGradient></defs><rect width='300' height='220' fill='url(#g)'/></svg>" % (c1, c2))
    return "data:image/svg+xml;utf8," + svg.replace("#", "%23").replace("<", "%3C").replace(">", "%3E").replace("'", "%27").replace(" ", "%20")

PH = [_svg("#c9b79c", "#8a7458"), _svg("#9db7c9", "#587a8a"), _svg("#c99db0", "#8a5870"), _svg("#b0c99d", "#6f8a58"), _svg("#c9c29d", "#8a8458")]

NAMES = ["Anh Hùng", "Chị Mai", "Trần Quang Vinh", "Lê Thu Hà", "Phạm Đức Long", "Nguyễn Thanh Tâm", "Võ Minh Khôi", "Đặng Ngọc Ánh"]


def _broker(i):
    return {"broker_id": 9100 + i, "name": NAMES[i % len(NAMES)], "phone": "09012345%02d" % i, "username": "mg%d" % i,
            "tier": ["premium", "trial", "free"][i % 3], "tier_expires_at": NOW + 20 * D if i % 3 == 0 else None,
            "last_active_at": NOW - (i + 1) * 3 * H, "joined_at": NOW - (30 + i * 9) * D, "channels": ["telegram", "zalo"][: 1 + i % 2],
            "listings_open": 12 - i, "listings_total": 30 + i * 3, "listings_new_7d": 4 - i % 4, "listings_new_30d": 11 + i, "sends_30d": 40 + i * 5,
            "clients": 9 + i, "viewings_booked_30d": 6 + i % 3, "viewings_done_30d": 4 + i % 3, "deals": i % 3, "reports_open": 1 if i == 2 else 0,
            "debt": {"total_vnd": 3_500_000 if i == 1 else 0}, "rating": {"n": 7, "avg": 4.6}, "group": "in",
            "flags": ([{"label_vi": "Nợ phí quá hạn", "tone": "urgent"}] if i == 1 else []) + ([{"label_vi": "Im 7 ngày", "tone": "soon"}] if i == 2 else [])}


def _event(i, level, title, state="open", broker=None):
    return {"id": "e%d" % i, "at": NOW - (i + 1) * 40 * 60, "level": level, "source": ["web", "bot", "kho", "outbox"][i % 4], "kind": "k%d" % i, "title": title,
            "broker_id": 9100 + broker if broker is not None else None, "broker_name": NAMES[broker] if broker is not None else None, "state": state}


EVENTS = [_event(0, "crit", "Web trả 14 lỗi 5xx trong 10 phút"), _event(1, "warn", "Môi giới Trần Quang Vinh đã chặn bot", broker=2),
          _event(2, "warn", "Hàng đợi gửi tin tồn 31 tin"), _event(3, "info", "Kho gộp 3 nhóm tin tự động", "done"), _event(4, "error", "AI đọc tin lỗi 3 lần liên tiếp", broker=1)]

TASKS = [{"code": "c%d" % i, "label": lab, "short": lab[:12], "measured": i != 5, "how": "Hỏi trực tiếp", "unit": "lần", "manual": ""}
         for i, lab in enumerate(["Đăng một căn bằng tin nhắn", "Gửi căn cho khách", "Thêm khách", "Đặt lịch xem", "Ghi một deal", "Mở Cài đặt"])]


def _pair_rows():
    rows = [("price_vnd", "Giá thuê", "price", "diff", 12000000, 12500000, False, "a", True), ("deposit_months", "Cọc", "price", "same", 1, 1, True, "a", False),
            ("min_lease_months", "Thuê tối thiểu", "price", "diff", 6, 12, True, "a", False), ("management_fee", "Phí quản lý", "price", "a_empty", "Miễn phí", None, True, "a", False),
            ("bedrooms", "Phòng ngủ", "unit", "same", 2, 2, True, "a", False), ("area_m2", "Diện tích", "unit", "diff", 65, 72, True, "a", False),
            ("district", "Quận", "location", "same", "Hải Châu", "Hải Châu", True, "a", False), ("furnishing", "Nội thất", "unit", "diff", "full", "basic", True, "a", False)]
    return [{"key": k, "label_vi": lab, "group": g, "state": st, "a": a, "b": b, "choosable": ch, "default": df, "locked": lk} for k, lab, g, st, a, b, ch, df, lk in rows]


def _kho_pair(a, b):
    def side(i, price, n):
        return {"id": i, "photos": PH[:n], "photo_count": n + 2, "broker_name": NAMES[0 if i == a else 1], "posted_dm": "02/11" if i == a else "17/11", "age_days": 19 if i == a else 4}
    return {"pair": {"position": 1, "total": 2}, "a": side(a, 12, 3), "b": side(b, 12.5, 2), "shown": a, "shown_reason_vi": "còn trống, giá thấp nhất (12tr)",
            "reason_vi": "Chung 1 ảnh; lệch diện tích (giá, quận, số phòng ngủ giống nhau).", "counts": {"diff": 9, "one_empty": 5}, "rows": _pair_rows()}


def _groups(n):
    out = []
    for g in range(n):
        out.append({"first_seen": NOW - (g + 1) * 7 * H, "notified": g % 2 == 0,
                    "listings": [{"photos": PH[:2], "price_text": "%dtr" % (12 + g), "district": "Hải Châu", "broker_name": NAMES[0]},
                                 {"photos": PH[1:3], "price_text": "%s tr" % (12.5 + g), "district": "Hải Châu", "broker_name": NAMES[1]}],
                    "pairs": [{"a": "k%da" % g, "b": "k%db" % g, "reason_vi": "Chung 1 ảnh, lệch diện tích"}, {"a": "k%da" % g, "b": "k%dc" % g, "reason_vi": "Cùng tòa, cùng giá"}]})
    return out


def _timeline_items():
    kinds = [("home_picked", "Khách chọn căn Monarchy B", "renter", "Khách"), ("broker_chosen", "Khách chọn môi giới", "renter", "Khách"), ("times_sent", "Môi giới gửi giờ xem", "broker", "Môi giới"),
             ("viewing_confirmed", "Buổi xem được xác nhận", "broker", "Môi giới"), ("deal_check_answered", "Khách báo đã đặt cọc", "renter", "Khách"), ("listing_status_changed", "Căn đổi sang đã thuê", "system", "Hệ thống")]
    return [{"kind": k, "label_vi": lab, "actor": a, "actor_vi": av, "listing_label": "Monarchy B · 2PN" if i % 2 == 0 else "Sơn Trà 3PN", "created_at": NOW - (len(kinds) - i) * 5 * H, "source": "live",
             "detail": {"answer": "deposited"} if k == "deal_check_answered" else {}} for i, (k, lab, a, av) in enumerate(kinds)]


def payload(path, query, settings, mode="ok"):
    """-> (status, body) cho GET /api/admin/... ; None = khong thuoc nhom nay."""
    empty = mode == "empty"
    if path == "/api/admin/settings":
        return 200, settings
    if path == "/api/admin/brokers":
        items = [] if empty else [_broker(i) for i in range(8)]
        totals = {"all": 0 if empty else 48, "active_7d": 31, "attention": 4, "premium": 12, "premium_soon": 2, "trial": 6}
        return 200, {"totals": totals, "total": len(items), "items": items, "flags_ready": {"outside_group": True}}
    m = re.match(r"^/api/admin/brokers/(\d+)/chart$", path)
    if m:
        return 200, {"dates": ["2026-11-%02d" % d for d in range(7, 31)] + ["2026-12-%02d" % d for d in range(1, 7)],
                     "series": {"new_listings": [(i * 3) % 5 for i in range(30)], "sends": [(i * 7) % 9 for i in range(30)], "viewings_booked": [(i * 5) % 4 for i in range(30)]}}
    m = re.match(r"^/api/admin/brokers/(\d+)$", path)
    if m:
        b = _broker(int(m.group(1)) - 9100)
        return 200, {"broker": b, "flags": b["flags"], "links": {}}
    if path == "/api/admin/ops":
        tab = query.get("tab", "open")
        items = [] if empty else EVENTS
        if tab == "sent" and not empty:
            items = [{"id": "s1", "event_id": "e0", "at": NOW - 100, "level": "crit", "source": "web", "title": "Web trả 14 lỗi 5xx", "text": "💥 Web trả 14 lỗi 5xx", "topic": "can_xu_ly", "delivered": "ok", "broker_id": None}]
        return 200, {"tab": tab, "filters": {}, "open_count": 0 if empty else 4, "total": len(items), "more": False, "items": items, "now": NOW}
    m = re.match(r"^/api/admin/ops/(\w+)$", path)
    if m:
        e = dict(next((x for x in EVENTS if x["id"] == m.group(1)), EVENTS[0]))
        e.update({"messages": [{"topic": "can_xu_ly", "at": NOW - 600, "text": "💥 %s\nNguồn: web · 14 lỗi trong 10 phút. Token abc***, SĐT 090***." % e["title"], "delivered": "ok"}],
                  "tech": [{"k": "kind", "v": "web_5xx"}, {"k": "status", "v": "500"}, {"k": "module", "v": "server.py"}, {"k": "n", "v": "14"}],
                  "steps": [{"step": "created", "at": NOW - 900}, {"step": "notified", "at": NOW - 600, "topic": "can_xu_ly", "delivered": "ok"}],
                  "related_kind": EVENTS[1:3], "related_broker": EVENTS[4:5], "request_id": "rq1" if e.get("broker_id") else None})
        return 200, e
    if path == "/api/admin/pilot":
        brokers = [] if empty else [{"broker_id": 9100 + i, "name": NAMES[i], "opened_at": NOW - (5 + i) * D, "done": 6 - i % 5, "all_done": i == 0,
                                     "tasks": [{"code": t["code"], "status": "done" if j < 6 - i % 5 else "todo"} for j, t in enumerate(TASKS)]} for i in range(6)]
        return 200, {"group": {"state": "on", "member_count": 21}, "totals": {"opened": len(brokers), "all_done": 1}, "funnel": {"gate_out": 2, "terms_pending": 1},
                     "tasks": TASKS, "measured_n": 5, "brokers": brokers}
    m = re.match(r"^/api/admin/pilot/(\d+)$", path)
    if m:
        i = int(m.group(1)) - 9100
        return 200, {"broker": {"broker_id": 9100 + i, "name": NAMES[i % len(NAMES)], "username": "mg%d" % i, "opened_at": NOW - 5 * D, "done": 4, "all_done": False,
                                "tasks": [{"code": t["code"], "status": "done" if j < 4 else "todo", "count": 3, "first_at": NOW - 4 * D} for j, t in enumerate(TASKS)]},
                     "tasks": TASKS, "measured_n": 5, "bug_reports": [],
                     "feedback": [], "errors": [{"at": NOW - 2 * H, "step": "Đăng căn", "source": "bot", "kind": "ai_timeout", "detail": "AI đọc tin quá 20 giây"}],
                     "replies": [{"at": NOW - 3 * H, "kind": "send", "text": "Mình đã đăng căn <b>Monarchy B</b> cho bạn."}, {"at": NOW - 4 * H, "kind": "send_photo", "text": "Ảnh đã ghép vào căn."}]}
    if path == "/api/admin/khoreview":
        g = [] if empty else _groups(5)
        return 200, {"groups": g, "open_pairs": 2 * len(g), "labeled": 17}
    if path == "/api/admin/khoreview/pair":
        return 200, _kho_pair(query.get("a", "k0a"), query.get("b", "k0b"))
    if path == "/api/admin/khostock":
        return 200, {"copies": 412, "merged_copies": 96}
    if path == "/api/admin/khoage":
        return 200, {"threshold_days": 14, "waiting": 23, "will_hide": 4, "held_30d": 7, "buckets": {"le7": 210, "d8_14": 96, "d15_30": 70, "gt30": 36}}
    if path == "/api/admin/timeline/pairs":
        pairs = [] if empty else [{"request_id": "rq%d" % i, "broker_id": 9100 + i, "renter_name": ["Chị Lan", "Anh Peter", "Mai Anh", "Tom"][i % 4], "broker_name": NAMES[i], "home_label": "Monarchy B · 2PN",
                                   "signal": {"level": ["bad", "soon", "ok", None][i % 4]}, "days": 3 + i, "deal_at": NOW - D, "last_at": NOW - 2 * D} for i in range(5)]
        return 200, {"pairs": pairs}
    if path == "/api/admin/timeline":
        return 200, {"summary": {"renter_name": "Chị Lan", "broker_name": NAMES[0], "chosen": 2, "views": 1, "opened_at": NOW - 2 * D, "deal_at": None, "act": True,
                                 "signal": {"level": "bad", "title": "Khách báo đã đặt cọc, chưa ghi deal", "text": "Đã 3 ngày kể từ lúc khách báo cọc."}}, "items": _timeline_items()}
    if path.startswith("/api/admin/support") or path.startswith("/api/admin/bugs"):
        return 200, {"items": [], "tickets": [], "counts": {}}
    return None


def install(ctx, settings, mode="ok", log=None):
    def handler(route):
        url = route.request.url
        parsed = urlparse(url)
        path = parsed.path
        q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        if log is not None:
            log.append(path)
        if path.startswith("/api/admin/") and route.request.method == "GET":
            if mode == "hang" and path == "/api/admin/brokers":
                return   # khong tra loi: man dang o trang thai «dang tai»
            if mode == "401":
                return route.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "expired"}))
            if mode == "error" and path != "/api/admin/settings":
                return route.fulfill(status=500, content_type="application/json", body=json.dumps({"error": "boom"}))
            got = payload(path, q, settings, mode)
            if got is not None:
                return route.fulfill(status=got[0], content_type="application/json", body=json.dumps(got[1], ensure_ascii=False))
        return route.continue_()
    ctx.route(re.compile(r"/api/"), handler)
