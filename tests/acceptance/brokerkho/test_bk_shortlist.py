"""BROKERKHO-SHORTLIST (04/12/2026, phần 4; Khanh duyệt trước mọi câu hỏi chờ tới sáng 05/12 -> phương án khuyến nghị của phiên).

Khách trên /m/<tên> lưu căn («Lưu căn» trên chi tiết), xem lại «Căn đã lưu ({n})» trên trang, rồi «Mở trong Telegram»:
máy chủ ghi một mã chuyển (7 ngày, chỉ căn đang hiện trên trang, tối đa 10) và trả link t.me/<bot khách>?start=m_<mã>.
Căn đã lưu nằm trên máy (localStorage) trong lớp bọc nền tảng m-data.js; không phải dữ liệu nghiệp vụ, không tạo trang chia sẻ.
"""
import pathlib
import re

import pytest

from brokerkho_harness import E, P, Q, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
MJS = ROOT / "webapp" / "static" / "m" / "m.js"
MDATA = ROOT / "webapp" / "static" / "m" / "m-data.js"
MSAVE = ROOT / "webapp" / "static" / "m" / "m-save.js"


@pytest.fixture
def bot(monkeypatch):
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    return "truenest_sale_testbot"


def _post(app, slug, ids):
    return app.call("POST", f"/m/{slug}/shortlist", body={"ids": ids})


def test_detail_has_the_save_button(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.call("GET", f"/m/{slug}/L1")[2]
    assert 'data-m-save="L1"' in raw and f'data-slug="{slug}"' in raw
    assert 'data-off="Lưu căn"' in raw and 'data-on="Đã lưu"' in raw
    assert "/static/m/m-data.js" in raw and "/static/m/m-save.js" in raw
    en = app.call("GET", f"/m/{slug}/L1?lang=en")[2]
    assert 'data-off="Save home"' in en and 'data-on="Saved"' in en
    save = MSAVE.read_text(encoding="utf-8")
    assert "localStorage" not in save and "savedLoad" in save, "m-save.js chỉ gọi MData, không đụng localStorage"


def test_page_has_the_saved_list_and_open_in_telegram(app, bot):
    app.world.add("L1", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert "data-saved-open" in raw and 'data-tpl="Căn đã lưu ({n})"' in raw
    assert "data-saved-sheet" in raw and "Danh sách chỉ lưu trên máy này." not in raw, "Khanh 10/12 bỏ câu này"
    assert "data-saved-tg" in raw and "Mở trong Telegram" in raw
    en = app.m(slug, "lang=en")[2]
    assert 'data-tpl="Saved homes ({n})"' in en and "This list is saved on this device only." not in en
    assert "Open in Telegram" in en
    js, data = MJS.read_text(encoding="utf-8"), MDATA.read_text(encoding="utf-8")
    assert "[data-saved-open]" in js and "localStorage" not in js
    for name in ("savedLoad", "savedSave", "handoff"):
        assert name in data, f"m-data.js phải có {name}"


def test_no_open_in_telegram_without_a_renter_bot(app, monkeypatch):
    monkeypatch.delenv("RENTER_BOT_USERNAME", raising=False)
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert "data-saved-tg" not in app.m(slug)[2], "không có bot khách thì không có nút mở Telegram"
    status, data, _raw, _h = _post(app, slug, ["L1"])
    assert status == 503 and data.get("error") == "unavailable"


def test_shortlist_handoff_keeps_only_listings_on_the_page(app, bot):
    w = app.world
    for lid in ("L1", "L2", "LH"):
        w.add(lid, P)
    w.add("LQ", Q)
    slug = open_page(app, P)
    open_page(app, Q)
    assert app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "LH", "hidden": True})[0] == 200
    status, data, raw, _h = _post(app, slug, ["L1", "LH", "LQ", "L2", "KHONGCO", "L1"])
    assert status == 200, raw[:300]
    m = re.fullmatch(r"https://t\.me/truenest_sale_testbot\?start=m_([0-9a-f]{12})", data.get("url") or "")
    assert m, data
    from db import broker_page as bp
    got = bp.read_handoff(m.group(1))
    assert got and got["broker_id"] == P and got["listing_ids"] == ["L1", "L2"], got
    assert w.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] == 0, "lưu căn không tạo trang chia sẻ"


def test_shortlist_gates(app, bot):
    w = app.world
    w.add("L1", P)
    w.add("E1", E)
    slug = open_page(app, P)
    eslug = open_page(app, E)
    w.end_premium(E)
    assert _post(app, slug, ["KHONGCO"])[0] == 404, "không còn căn nào hợp lệ"
    assert _post(app, slug, [])[0] == 404
    assert _post(app, eslug, ["E1"])[0] == 404, "hết Premium: 404 như trang"
    assert _post(app, "khongco", ["L1"])[0] == 404
    assert app.call("POST", f"/m/{slug}/shortlist", body={"ids": "L1"})[0] == 404, "ids phải là danh sách"


def test_shortlist_caps_at_ten(app, bot):
    ids = [f"L{i}" for i in range(12)]
    for lid in ids:
        app.world.add(lid, P)
    slug = open_page(app, P)
    status, data, _raw, _h = _post(app, slug, ids)
    assert status == 200
    from db import broker_page as bp
    assert len(bp.read_handoff(data["url"].rsplit("m_", 1)[1])["listing_ids"]) == 10


def test_handoff_expires_after_seven_days_and_drops_gone_listings(app, bot):
    w = app.world
    w.add("L1", P)
    w.add("L2", P)
    open_page(app, P)
    from db import broker_page as bp
    code = bp.create_handoff(P, ["L1", "L2"], now=1_000_000.0)
    assert re.fullmatch(r"[0-9a-f]{12}", code)
    assert bp.read_handoff(code, now=1_000_000.0 + 6 * 86400)["listing_ids"] == ["L1", "L2"]
    assert bp.read_handoff(code, now=1_000_000.0 + 8 * 86400) is None, "quá 7 ngày: hết hạn"
    w.exec("UPDATE tg_listings SET status='rented' WHERE id='L2'")
    assert bp.read_handoff(code, now=1_000_000.0)["listing_ids"] == ["L1"], "căn đã thuê rơi khỏi mã"
    w.exec("UPDATE tg_listings SET status='rented' WHERE id='L1'")
    assert bp.read_handoff(code, now=1_000_000.0) is None, "không còn căn nào: như hết hạn"
    assert bp.read_handoff("zz") is None and bp.read_handoff("0123456789ab") is None
