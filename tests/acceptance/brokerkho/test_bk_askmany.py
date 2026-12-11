"""MASKMANY (10/12/2026, Khanh duyệt mẫu + câu nguyên văn; đặc tả docs/design/m-ask-many-2026-12-10.md).

«Căn đã lưu» trên /m/<tên>: nút chính «Đặt lịch xem» tạo một trang /s/ gồm các căn đã lưu, giống hệt link môi giới gửi nhiều
căn; khách đặt lịch xem tất cả một lần ở đó, môi giới chủ trang nhận lịch chờ + tin như luồng gửi, dòng nguồn «Trang cá nhân».
Trang này do khách tạo: không tính vào link đã gửi / thống kê; khách là khách của môi giới (client_source share_booking).
"""
import datetime
import pathlib
import re

import pytest

from brokerkho_harness import P, Q, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
MJS = ROOT / "webapp" / "static" / "m" / "m.js"
MDATA = ROOT / "webapp" / "static" / "m" / "m-data.js"


def _ask(app, slug, ids, lang=""):
    return app.call("POST", f"/m/{slug}/askmany", body={"ids": ids, "lang": lang})


def _book(ids, **over):
    from db import vntime
    body = {"listing_ids": ids, "name": "Lan", "phone": "0901111111", "band": "morning", "contact_channel": "call",
            "consent": True, "preferred_date": (vntime.today() + datetime.timedelta(days=2)).isoformat()}
    body.update(over)
    return body


def test_saved_sheet_has_book_first_then_open_in_telegram(app, monkeypatch):
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    sheet = raw[raw.index("data-saved-sheet"):]
    assert sheet.index("data-saved-book") < sheet.index("data-saved-tg"), "nút chính trước, Telegram là nút phụ"
    assert ">Đặt lịch xem</button>" in sheet and "Mở trong Telegram" in sheet
    assert 'data-saved-max hidden data-max="5"' in sheet and "Một buổi xem được tối đa 5 căn." in sheet
    en = app.m(slug, "lang=en")[2]
    assert ">Book a viewing</button>" in en and "Up to 5 homes per viewing." in en
    js, data = MJS.read_text(encoding="utf-8"), MDATA.read_text(encoding="utf-8")
    assert "D.askMany(" in js and "localStorage" not in js and "location" not in js.replace("Location", "")
    assert "function askMany" in data and "'tn_sel_' + d.token" in data, "5 căn đầu ghi sẵn vào danh sách xem của /s/"


def test_book_button_is_there_without_a_renter_bot(app, monkeypatch):
    monkeypatch.delenv("RENTER_BOT_USERNAME", raising=False)
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert "data-saved-book" in raw and "data-saved-tg" not in raw


def test_askmany_makes_a_prepared_s_page_of_the_saved_homes_on_the_page_only(app):
    w = app.world
    ids = ["L%d" % i for i in range(1, 13)]
    for lid in ids + ["LH"]:
        w.add(lid, P)
    w.add("LQ", Q)
    slug = open_page(app, P)
    open_page(app, Q)
    assert app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "LH", "hidden": True})[0] == 200
    status, data, raw, _h = _ask(app, slug, ["LH", "LQ", "KHONGCO"] + ids + ["L1"])
    assert status == 200, raw[:300]
    m = re.fullmatch(r"/s/([A-Za-z0-9_-]+)", data.get("url") or "")
    assert m and m.group(1) == data["token"], data
    assert data["pick"] == ids[:5], "5 căn đầu vào danh sách xem"
    from db import broker_page as bp, share as share_db
    page = share_db.get_share_page(data["token"], bump_view=False)
    assert page["broker_id"] == P and page.get("client_id") is None
    assert list(page["listing_ids"] if isinstance(page["listing_ids"], list) else __import__("json").loads(page["listing_ids"])) \
        == ids[:10], "chỉ căn đang hiện trên trang của chủ trang, tối đa 10, không lặp"
    assert bp.is_ask_page(data["token"]) and bp.is_m_page(data["token"])
    assert share_db.list_share_pages(P) == [], "khách tự tạo: không tính là link môi giới đã gửi"
    assert _ask(app, slug, [], "en")[0] == 404 and _ask(app, slug, ["LQ"])[0] == 404
    en = _ask(app, slug, ["L1", "L2"], "en")[1]
    assert en["url"].endswith("?lang=en")


def test_askmany_404_when_the_page_is_closed_or_unknown(app):
    app.world.add("L1", P)
    open_page(app, P)
    assert _ask(app, "khong-co-trang", ["L1"])[0] == 404


def test_s_page_from_m_says_homes_you_saved_not_picked_for_you(app):
    w = app.world
    for lid in ("L1", "L2", "L3"):
        w.add(lid, P)
    slug = open_page(app, P)
    token = _ask(app, slug, ["L1", "L2", "L3"])[1]["token"]
    raw = app.call("GET", f"/s/{token}")[2]
    assert "<h1>Căn bạn đã lưu</h1>" in raw and "3 căn từ trang của " in raw
    assert "môi giới của các căn này" in raw and "chọn những căn này cho bạn" not in raw
    assert "chọn riêng cho" not in raw.split("<script", 1)[0]
    assert "data-bk-multi" in raw, "cùng trang nhiều căn, cùng nút đặt lịch xem tất cả"
    assert "Secret Tower" not in raw and "Bạch Đằng" not in raw, "giữ luật riêng tư của /m/: không lộ tên toà, tên đường qua /s/"
    en = app.call("GET", f"/s/{token}?lang=en")[2]
    assert "Homes you saved" in en and "3 homes from " in en and "the agent for these homes" in en


def test_booking_all_reaches_the_page_owner_as_his_client_with_origin_personal_page(app):
    w = app.world
    for lid in ("L1", "L2", "L3"):
        w.add(lid, P)
    slug = open_page(app, P)
    token = _ask(app, slug, ["L1", "L2", "L3"])[1]["token"]
    status, data, raw, _h = app.call("POST", f"/s/{token}/book", body=_book(["L1", "L3"]))
    assert status == 200 and data.get("ok"), raw[:400]
    rows = w.rows("SELECT broker_id, listing_id FROM share_bookings ORDER BY listing_id")
    assert [(r["broker_id"], r["listing_id"]) for r in rows] == [(P, "L1"), (P, "L3")]
    assert w.rows("SELECT COUNT(*) AS n FROM viewings WHERE broker_id=?", (P,))[0]["n"] == 1, "một buổi xem cho cả 2 căn"
    src = w.rows("SELECT source FROM clients WHERE broker_id=?", (P,))
    assert [r["source"] for r in src] == ["share_booking"], "khách của môi giới, không phải khách TrueNest"
    import json as _json
    note = [_json.loads(r["payload"]) for r in w.rows("SELECT payload FROM outbox_notifications WHERE ntype='booking_created'")]
    assert note and note[-1].get("origin") == "m", note
    from reminders import feat_notify
    assert feat_notify._booking_origin(note[-1]) == "Trang cá nhân"
    assert feat_notify._booking_origin({"booking_id": "khong-co"}) == "Trang giới thiệu căn"


@pytest.mark.timeout(120)
def test_390px_screenshots_saved_sheet_and_s_page(app, monkeypatch):
    """Ảnh 390px (chỉ khi MASKMANY_SHOTS chỉ một thư mục): bảng Căn đã lưu 7 căn, bấm «Đặt lịch xem» -> trang /s/ «Căn bạn
    đã lưu», 5 căn đầu nằm sẵn trong danh sách xem."""
    import os
    out = os.environ.get("MASKMANY_SHOTS")
    if not out:
        pytest.skip("set MASKMANY_SHOTS to a folder to take the pictures")
    sync = pytest.importorskip("playwright.sync_api")
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    import test_bk_profile as prof
    prof._seed_many(app)
    slug = open_page(app, P)
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        for scheme, lang, tag in (("light", "vi", "vi-sang"), ("dark", "vi", "vi-toi"), ("light", "en", "en-sang")):
            page = prof._open(br, app, slug, scheme, lang)
            page.evaluate("localStorage.setItem('tn_m_saved_%s', JSON.stringify(['L1','L2','L3','L4','L5','L6','L7']))" % slug)
            page.reload(wait_until="networkidle")
            page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
            page.click("[data-saved-open]"); page.wait_for_timeout(300)
            page.evaluate("[...document.querySelectorAll('[data-saved-sheet] *')].forEach(e => {"
                          " if (e.scrollHeight > e.clientHeight + 4) e.scrollTop = e.scrollHeight; })")
            assert page.is_visible("[data-saved-max]"), "7 căn > 5: hiện dòng tối đa 5 căn"
            page.screenshot(path=str(out / ("1-can-da-luu-%s.png" % tag)))
            with page.expect_navigation():
                page.click("[data-saved-book]")
            page.wait_for_load_state("networkidle")
            page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
            page.wait_for_timeout(400)
            assert "/s/" in page.url
            page.screenshot(path=str(out / ("2-trang-s-%s.png" % tag)))
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)"); page.wait_for_timeout(300)
            page.screenshot(path=str(out / ("3-trang-s-cuoi-%s.png" % tag)))
            page.close()
        br.close()
