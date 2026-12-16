"""BULKCONFIRM 16/12 (Khanh duyet): xac nhan / danh dau da thue nhieu can mot luc o Quan ly can v3.

May chu: cờ attn = db.today.listing_needs_refresh (ke ca can Sap trong); POST /api/listings/bulk_status.
Trinh duyet (playwright, API gia bang route): chip «Can xac nhan» -> «Chon tat ca {n}» -> nut day -> toast / hop hoi lai /
cau hoi theo sau tung can; chip dang bat nam tron trong hang chip o 360 va 390.
Chay: python -m pytest tests/test_bulkconfirm_16_12.py --timeout=120 -q
"""
import _layout  # noqa: F401
import json
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))
DAY = 86400
A, B = 731101, 731102


# --------------------------------------------------------------------------------------------------------------
# May chu
# --------------------------------------------------------------------------------------------------------------
@pytest.fixture
def apidb(tmp_path):
    import test_flows  # noqa: F401
    from core import config
    import db
    import api
    with patch.object(config, "DB_PATH", str(tmp_path / "t.db")):
        db.init_db()
        db.get_or_create_broker(A, "a", "Broker A")
        db.get_or_create_broker(B, "b", "Broker B")
        yield db, api, str(tmp_path / "t.db")


def _seed(db, path, broker=A, status="submitted", age=0.0, available_from=None):
    parsed = {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà"}
    if available_from:
        parsed["available_from"] = available_from
    lid = db.create_listing(broker, raw_text="2PN", status=status, parsed=parsed)
    if age:
        ts = time.time() - age * DAY
        c = sqlite3.connect(path)
        c.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?", (ts, ts, ts, lid))
        c.commit()
        c.close()
    return lid


def _age_of(db, lid):
    from db import today
    return today.listing_needs_refresh(db.get_listing(lid))


def test_attn_is_needs_refresh_including_soon(apidb):
    from datetime import date, timedelta
    db, api, path = apidb
    soon_day = (date.today() + timedelta(days=10)).isoformat()
    old_soon = _seed(db, path, age=20.1, available_from=soon_day)
    old = _seed(db, path, age=15.1)
    unc = _seed(db, path, status="uncertain", age=20.1)
    fresh = _seed(db, path, age=13.0)
    rented = _seed(db, path, status="rented", age=30.0)
    body, _ = api.get_listings(A, limit=100)
    by = {it["id"]: it for it in body["items"]}
    assert (by[old_soon]["soon"], by[old_soon]["attn"]) == (True, True)
    assert {k: by[k]["attn"] for k in (old, unc, fresh, rented)} == {old: True, unc: True, fresh: False, rented: False}
    from db import today
    for lid, it in by.items():
        assert it["attn"] == (today.listing_needs_refresh(db.get_listing(lid)) is not None), lid
    assert body["chip_counts"]["attn"] == sum(1 for it in body["items"] if it["attn"]) == 3


def test_bulk_available_confirms_and_resets_age(apidb):
    db, api, path = apidb
    ids = [_seed(db, path, age=20.1) for _ in range(3)]
    body, code = api.bulk_listing_status(A, ids + [ids[0]], "available")   # trung id bi bo qua
    assert code == 200 and [r["id"] for r in body["results"]] == ids and all(r["ok"] for r in body["results"])
    assert all(_age_of(db, i) is None for i in ids)


def test_bulk_rented_marks_and_returns_followup(apidb):
    db, api, path = apidb
    ids = [_seed(db, path) for _ in range(2)]
    fu = {"ask_renter": [{"request_id": 5, "name": "Chị Lan"}], "open_viewings": [], "ask_renter_text_vi": "x",
          "viewings_head_vi": "", "viewings_ask_vi": ""}
    empty = {"ask_renter": [], "open_viewings": [], "ask_renter_text_vi": "", "viewings_head_vi": "", "viewings_ask_vi": ""}
    seq = iter([fu, empty])
    with patch.object(api, "_rented_followup", lambda *a, **k: next(seq)):
        body, code = api.bulk_listing_status(A, ids, "rented")
    assert code == 200 and all(r["ok"] for r in body["results"])
    assert body["results"][0]["followup"]["ask_renter"][0]["name"] == "Chị Lan"
    assert "followup" not in body["results"][1]
    assert all(db.get_listing(i)["status"] == "rented" for i in ids)


def test_bulk_rejects_other_brokers_listing(apidb):
    db, api, path = apidb
    mine = _seed(db, path, broker=A, age=20.1)
    theirs = _seed(db, path, broker=B, age=20.1)
    for action in ("available", "rented"):
        body, code = api.bulk_listing_status(A, [mine, theirs], action)
        by = {r["id"]: r for r in body["results"]}
        assert code == 200 and by[mine]["ok"] is True, action
        assert by[theirs]["ok"] is False and by[theirs]["error"] == "not_found", (action, by[theirs])
        assert db.get_listing(theirs)["status"] == "submitted", "căn của MG khác không được đổi"
        mine = _seed(db, path, broker=A, age=20.1)   # căn mới cho vòng sau
    assert _age_of(db, theirs) is not None, "căn MG khác vẫn chưa xác nhận"


def test_bulk_bad_input(apidb):
    db, api, path = apidb
    lid = _seed(db, path)
    assert api.bulk_listing_status(A, [], "available")[1] == 400
    assert api.bulk_listing_status(A, None, "available")[1] == 400
    assert api.bulk_listing_status(A, [lid], "deleted")[1] == 400
    assert api.bulk_listing_status(A, [{"a": 1}], "available")[1] == 400
    big = ["tg:%d" % i for i in range(201)]
    body, code = api.bulk_listing_status(A, big, "available")
    assert code == 400 and body["error"] == "too_many_ids"
    body, code = api.bulk_listing_status(A, ["tg:%d" % i for i in range(200)], "available")   # đúng 200 thì qua (không thuộc MG: ok False)
    assert code == 200 and len(body["results"]) == 200


def _q(path, sql, *a):
    c = sqlite3.connect(path)
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def test_bulk_counts_as_one_velocity_claim(apidb):
    """«Một lần bấm = một lần đếm»: 8 căn -> tối đa 1 dòng velocity_flag, tối đa 1 thông báo, count_recent +1."""
    db, api, path = apidb
    ids = [_seed(db, path, age=20.1) for _ in range(8)]
    before = db.count_recent_refreshes(A)
    body, code = api.bulk_listing_status(A, ids, "available")
    assert code == 200 and all(r["ok"] for r in body["results"])
    assert db.count_recent_refreshes(A) == before + 1
    assert _q(path, "SELECT COUNT(*) FROM listing_refresh_log WHERE broker_id=?", A)[0][0] == 8, "mọi căn vẫn có dòng log"
    assert _q(path, "SELECT COUNT(*) FROM listing_refresh_log WHERE velocity_flag=1")[0][0] <= 1
    assert _q(path, "SELECT COUNT(*) FROM outbox_notifications WHERE ntype='velocity_warning'")[0][0] <= 1
    assert "warning_vi" not in body, "đợt đầu tiên chưa bị cờ"


def test_bulk_flagged_batch_one_flag_one_notification_and_warning(apidb):
    db, api, path = apidb
    for _ in range(5):   # 5 lần xác nhận lẻ -> đợt kế tiếp bị cờ
        api.refresh_listing(A, _seed(db, path, age=20.1), "available")
    ids = [_seed(db, path, age=20.1) for _ in range(8)]
    body, code = api.bulk_listing_status(A, ids, "available")
    assert code == 200 and body.get("warning_vi") == api.listing_rules.REFRESH_VELOCITY_WARNING
    flagged = _q(path, "SELECT COUNT(*) FROM listing_refresh_log WHERE velocity_flag=1 AND source IS NOT 'bulk'")[0][0]
    assert flagged == 1
    assert _q(path, "SELECT COUNT(*) FROM listing_refresh_log WHERE velocity_flag=1")[0][0] == 1
    assert _q(path, "SELECT COUNT(*) FROM outbox_notifications WHERE ntype='velocity_warning'")[0][0] == 1
    assert _q(path, "SELECT COUNT(*) FROM listing_refresh_log WHERE source='bulk'")[0][0] == 7


def test_single_refresh_velocity_unchanged_and_send_not_counted(apidb):
    db, api, path = apidb
    flags = []
    for _ in range(6):
        body, _c = api.refresh_listing(A, _seed(db, path, age=20.1), "available")
        flags.append(bool(body.get("velocity_flagged")))
    assert flags == [False] * 5 + [True], flags
    from db import listing_rules
    before = db.count_recent_refreshes(A)
    listing_rules.refresh_listing(A, _seed(db, path, age=20.1), "available", source="webapp", check_velocity=False)
    assert db.count_recent_refreshes(A) == before, "luồng 'send' không đếm"


def test_bulk_route_registered_and_api2_and_no_fetch():
    srv = (ROOT / "webapp" / "server.py").read_text(encoding="utf-8")
    assert re.search(r'Route\("POST", "/api/listings/bulk_status"', srv)
    api2 = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    assert "bulkListingStatus" in api2 and "/api/listings/bulk_status" in api2
    pl = (ROOT / "webapp" / "static" / "v3" / "pages-listings.js").read_text(encoding="utf-8")
    assert "fetch(" not in pl and "window.Telegram" not in pl


# --------------------------------------------------------------------------------------------------------------
# Trinh duyet
# --------------------------------------------------------------------------------------------------------------
pw_mod = pytest.importorskip("playwright.sync_api")
from test_v3fix_post import FAKE_TG  # noqa: E402

BROKER_ID = 886091
# 8 can: 7 can xac nhan (id 11..17), 1 can khong
ROWS = [(11 + i, "Đường %d" % i, i < 7) for i in range(8)]
ROWS[7] = (18, "Đường 7", False)


def _items(attn_only_ids=None):
    out = []
    for (i, st, attn) in ROWS:
        out.append({"id": i, "title": "%s, Sơn Trà" % st, "street": st, "district": "Sơn Trà", "price": "10tr", "price_vnd": 10000000,
                    "bedrooms": 2, "bedroom_label": "2 PN", "area_m2": 60, "bathrooms": 1, "status": "submitted", "photo_count": 0,
                    "photos": [], "photo_urls": [], "photo_thumb_urls": [], "needs_refresh": attn, "attn": attn, "soon": False,
                    "age_days": 20 if attn else 2})
    return out


@pytest.fixture(scope="module")
def web():
    import os
    os.environ["GROUPGATE_ENABLED"] = "0"
    import tempfile
    from core import config
    import db
    import server
    config.DB_PATH = os.path.join(tempfile.mkdtemp(), "r.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER_ID, "bulkc", "Bulkc")
    db.update_broker(BROKER_ID, name="Kevin Do", phone="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pw = pw_mod.sync_playwright().start()
    br = pw.chromium.launch(headless=True)
    yield "http://127.0.0.1:%d" % srv.server_address[1], br
    br.close()
    pw.stop()
    srv.shutdown()


class Page:
    def __init__(self, web, width=390, bulk=None, lang="vi", confirm_yes=True):
        base, br = web
        self.calls, self.confirms = [], []
        its = _items()
        listing_body = {"items": its, "total": len(its), "limit": 50, "offset": 0, "listing_total": len(its), "status_counts": {"submitted": len(its)},
                        "status_group_counts": {"open": len(its)}, "chip_counts": {"soon": 0, "attn": 7}, "filter_groups": {}}
        self.ctx = br.new_context(viewport={"width": width, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1)
        tg = FAKE_TG.replace("showConfirm:function(m,cb){cb&&cb(true)}",
                             "showConfirm:function(m,cb){(window.__confirms=window.__confirms||[]).push(m);cb&&cb(window.__confirmYes!==false)}")
        self.ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
        self.ctx.route(re.compile(r"/api/listings([?].*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(listing_body)))
        self.ctx.route(re.compile(r"/api/send/listings"), lambda r: r.fulfill(status=200, content_type="application/json",
                       body=json.dumps({"items": [{"id": i} for (i, _, _) in ROWS], "max_listings": 5, "stale_ids": [], "stale_count": 0})))

        def bulk_route(route):
            body = json.loads(route.request.post_data or "{}")
            self.calls.append(body)
            res = bulk(body) if bulk else {"results": [{"id": i, "ok": True} for i in body["ids"]]}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(res))
        self.ctx.route(re.compile(r"/api/listings/bulk_status"), bulk_route)
        self.ctx.route(re.compile(r"/api/listing/[^/]+/rented-by"), lambda r: (self.calls.append({"rented_by": r.request.url}), r.fulfill(status=200, content_type="application/json", body="{}"))[1])
        self.ctx.add_init_script("localStorage.setItem('tn3.lang','%s'); window.__confirmYes=%s" % (lang, "true" if confirm_yes else "false"))
        self.page = self.ctx.new_page()
        self.page.set_default_timeout(15000)
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        self.page.goto(base + "/v3/listings?demo=1&broker_id=%d&lang=%s#tgWebAppData=x&tgWebAppVersion=8.0" % (BROKER_ID, lang))
        self.page.wait_for_selector(".v3-lr", timeout=15000)
        self.page.wait_for_timeout(300)

    def chip(self, js=False):
        # js=True: click qua DOM, không để playwright tự cuộn chip vào khung (sẽ che lỗi cắt mép chip)
        if js:
            self.page.evaluate("document.querySelector('[data-q=flag][data-v=attn]').click()")
        else:
            self.page.click("[data-q=flag][data-v=attn]")
        self.page.wait_for_timeout(200)

    def select_all(self):
        self.page.click("[data-select-all]")
        self.page.wait_for_selector(".v3-lr--pick")
        self.page.wait_for_timeout(100)

    def close(self):
        self.ctx.close()


def test_chip_renamed_and_select_all_row(web):
    p = Page(web)
    try:
        chip = p.page.locator("[data-q=flag][data-v=attn]")
        assert chip.inner_text().startswith("Cần xác nhận")
        assert p.page.locator("[data-select-all]").count() == 0, "chưa bật chip thì chưa có dòng Chọn tất cả"
        p.chip()
        assert p.page.inner_text("[data-select-all]").strip() == "Chọn tất cả 7"
        assert p.page.locator(".v3-st3.v3-late").first.inner_text() == "Cần xác nhận"
    finally:
        p.close()


def test_select_all_selects_only_visible_and_no_cap_5(web):
    p = Page(web)
    try:
        p.chip(); p.select_all()
        assert p.page.locator(".v3-lr--pick.is-on").count() == 7, "chọn đúng 7 căn đang hiện, không dính căn thứ 8"
        head = p.page.inner_text(".v3-selhead").replace("\n", " ")
        assert "7" in head and "/5" not in head, head
        # bỏ chọn một căn rồi chọn lại: vẫn được (không có giới hạn 5)
        p.page.locator(".v3-lr--pick").first.click()
        assert p.page.locator(".v3-lr--pick.is-on").count() == 6
        p.page.locator(".v3-lr--pick").first.click()
        assert p.page.locator(".v3-lr--pick.is-on").count() == 7
    finally:
        p.close()


def test_send_mode_still_capped_at_5(web):
    p = Page(web)
    try:
        p.page.click("[data-select-start]")
        p.page.wait_for_selector(".v3-lr--pick:not(.is-bad)")
        rows = p.page.locator(".v3-lr--pick")
        for i in range(6):
            rows.nth(i).click()
        assert p.page.locator(".v3-lr--pick.is-on").count() == 5, "chọn để gửi vẫn chặn ở 5"
        assert "/5" in p.page.inner_text(".v3-selhead")
        assert p.page.locator("[data-select-all]").count() == 0
    finally:
        p.close()


def test_action_bar_only_when_selected_and_texts(web):
    p = Page(web)
    try:
        p.chip(); p.select_all()
        bar = p.page.locator(".actionbar")
        assert bar.count() == 1
        sec, main = bar.locator(".actionbar__btn--secondary"), bar.locator(".actionbar__btn--main")
        assert sec.inner_text().strip() == "Đã thuê (7)" and main.inner_text().strip() == "Xác nhận còn trống (7)"
        # một dòng, nút phụ ~38%
        for b in (sec, main):
            h = b.evaluate("e=>{var r=document.createRange();r.selectNodeContents(e);return [r.getClientRects().length,e.scrollWidth>e.clientWidth]}")
            assert h == [1, False], h
        wb, ws = bar.bounding_box()["width"], sec.bounding_box()["width"]
        assert 0.33 < ws / wb < 0.43, ws / wb
        # bỏ chọn hết -> nút đáy biến mất
        rows = p.page.locator(".v3-lr--pick")
        for i in range(7):
            rows.nth(i).click()
        p.page.wait_for_timeout(200)
        assert p.page.locator(".actionbar").count() == 0 or not p.page.locator(".actionbar").first.is_visible()
    finally:
        p.close()


def test_confirm_available_no_ask_toast_and_exit(web):
    p = Page(web)
    try:
        p.chip(); p.select_all()
        p.page.click(".actionbar__btn--main")
        try:
            p.page.wait_for_selector("text=Đã xác nhận 7 căn còn trống", timeout=4000)
        except Exception:
            raise AssertionError("không thấy toast; lỗi trang: %s; calls=%s" % (p.errors, p.calls))
        assert len(p.calls) == 1 and p.calls[0]["action"] == "available"
        assert sorted(int(x) for x in p.calls[0]["ids"]) == list(range(11, 18))
        assert p.page.evaluate("window.__confirms||[]") == [], "Xác nhận còn trống không hỏi lại"
        p.page.wait_for_timeout(300)
        assert p.page.locator(".v3-lr--pick").count() == 0, "đã thoát chế độ chọn"
    finally:
        p.close()


def test_rented_cancel_does_not_call_api(web):
    p = Page(web, confirm_yes=False)
    try:
        p.chip(); p.select_all()
        p.page.click(".actionbar__btn--secondary")
        p.page.wait_for_timeout(300)
        assert p.page.evaluate("window.__confirms") == ["Đánh dấu 7 căn là đã thuê?"]
        assert p.calls == [], "Hủy thì không gọi API"
        assert p.page.locator(".v3-lr--pick.is-on").count() == 7, "vẫn giữ lượt chọn"
    finally:
        p.close()


def test_rented_followup_boxes_in_order_only_for_listings_with_question(web):
    def bulk(body):
        res = []
        for i in body["ids"]:
            r = {"id": i, "ok": True}
            if i in ("12", "15"):
                r["followup"] = {"ask_renter": [{"request_id": 9, "name": "Chị Lan"}], "open_viewings": [], "ask_renter_text_vi": "Có phải khách Chị Lan thuê căn này không ạ?",
                                 "viewings_head_vi": "", "viewings_ask_vi": ""}
            res.append(r)
        return {"results": res}
    p = Page(web, bulk=bulk)
    try:
        p.chip(); p.select_all()
        p.page.click(".actionbar__btn--secondary")
        p.page.wait_for_selector("[role=dialog]")
        assert p.page.locator("text=Đã đánh dấu 7 căn đã thuê").count() == 0, "có câu hỏi theo sau thì không toast đè lên hộp"
        assert p.page.evaluate("window.__confirms") == ["Đánh dấu 7 căn là đã thuê?"]
        p.page.wait_for_selector("[role=dialog]")
        t1 = p.page.get_attribute("[role=dialog]", "aria-label")
        assert t1.startswith("Căn 1/2: "), t1
        assert "Chị Lan" in p.page.inner_text("[role=dialog]")
        # Khanh 16/12: hai nút «Đúng, khách …» / «Không, khách khác» không được dính nhau (khoảng cách >= 8px)
        gap = p.page.evaluate("""()=>{var b=[].map.call(document.querySelectorAll('[role=dialog] [data-rb]'),function(x){return x.getBoundingClientRect()});
            var g=[];for(var i=1;i<b.length;i++){g.push(b[i].top>=b[i-1].bottom-1?b[i].top-b[i-1].bottom:b[i].left-b[i-1].right)}return g}""")
        assert gap and min(gap) >= 7.5, gap
        p.page.click("[role=dialog] [data-rb='9']")
        p.page.wait_for_function("(()=>{var d=document.querySelector('[role=dialog]');return d&&d.getAttribute('aria-label').indexOf('Căn 2/2')===0})()")
        assert p.page.get_attribute("[role=dialog]", "aria-label").startswith("Căn 2/2: ")
        p.page.click("[role=dialog] .icon-btn")   # đóng hộp cuối
        p.page.wait_for_timeout(300)
        assert p.page.locator("[role=dialog]").count() == 0, "chỉ 2 hộp, không hộp thứ 3"
    finally:
        p.close()


def test_rented_without_followup_still_toasts(web):
    p = Page(web)
    try:
        p.chip(); p.select_all()
        p.page.click(".actionbar__btn--secondary")
        p.page.wait_for_selector("text=Đã đánh dấu 7 căn đã thuê", timeout=5000)
        assert p.page.locator("[role=dialog]").count() == 0
    finally:
        p.close()


def test_partial_failure_keeps_failed_selected(web):
    def bulk(body):
        return {"results": [{"id": i, "ok": i not in ("11", "12"), **({} if i not in ("11", "12") else {"error": "not_found"})} for i in body["ids"]]}
    p = Page(web, bulk=bulk)
    try:
        p.chip(); p.select_all()
        p.page.click(".actionbar__btn--main")
        p.page.wait_for_selector("text=5/7 căn đã cập nhật; 2 căn lỗi, thử lại")
        p.page.wait_for_timeout(300)
        assert p.page.locator(".v3-lr--pick.is-on").count() == 2
        assert p.page.inner_text(".actionbar__btn--main").strip() == "Xác nhận còn trống (2)"
    finally:
        p.close()


@pytest.mark.parametrize("width", [360, 390])
def test_active_chip_fully_inside_chip_row(web, width):
    p = Page(web, width=width, lang="en")
    try:
        p.chip(js=True)
        p.page.wait_for_timeout(200)
        r = p.page.evaluate("""()=>{var c=document.getElementById('chips').getBoundingClientRect(),b=document.querySelector('[data-q=flag][data-v=attn]').getBoundingClientRect();
          return [Math.round(c.left),Math.round(c.right),Math.round(b.left),Math.round(b.right),document.getElementById('chips').scrollLeft,document.querySelector('[data-q=flag][data-v=attn]').textContent.trim()]}""")
        assert r[2] >= r[0] and r[3] <= r[1], r
        assert r[5].startswith("Needs confirming"), r
        # vẽ lại với chip đang bật (chọn một căn rồi huỷ -> render lại): vẫn trọn
        p.page.click("[data-select-all]"); p.page.click("[data-select-cancel]")
        p.page.wait_for_timeout(200)
        r2 = p.page.evaluate("""()=>{var c=document.getElementById('chips').getBoundingClientRect(),b=document.querySelector('[data-q=flag][data-v=attn]').getBoundingClientRect();return [c.left,c.right,b.left,b.right]}""")
        assert r2[2] >= r2[0] - 0.5 and r2[3] <= r2[1] + 0.5, r2
    finally:
        p.close()
