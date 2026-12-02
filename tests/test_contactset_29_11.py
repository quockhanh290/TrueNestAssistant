"""CONTACTSET 29/11/2026: kênh liên lạc công khai của môi giới (Telegram / Zalo / WhatsApp) + công tắc «Hiện trên trang chia sẻ».

Phủ: kiểm định dạng (db/broker_contacts), luật mặc định (chưa lưu = luật cũ, không kênh nào tự lộ), ghi nguyên khối,
API (GET /api/profile khoá contacts, PUT /api/profile/contacts), trang /s/ (nút đúng kênh, đúng link), nhật ký bấm nút,
màn /v3/settings/contacts trong Chromium với API giả (bốn trạng thái, lỗi định dạng, nút đáy), cổng v3 (không hex, không fetch).
Chạy: python -m pytest tests/test_contactset_29_11.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "webapp")):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import broker_contacts as bc  # noqa: E402

BROKER = 55501


@pytest.fixture()
def conn_db(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "contactset.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "kevin_do", "Kevin")
    db.update_broker(BROKER, name="Kevin Đỗ", phone="0901234567", zalo="0905111222", status="active")
    return db


def _broker():
    return db.get_broker(BROKER)


# ------------------------------------------------------------------------------------------------ định dạng
@pytest.mark.parametrize("raw,want", [
    ("@Kevin_do", "Kevin_do"), ("kevin_do", "kevin_do"), ("t.me/Kevin_do", "Kevin_do"),
    ("https://t.me/Kevin_do?start=1", "Kevin_do"), (" https://telegram.me/Kevin_do/ ", "Kevin_do"), ("", ""), (None, ""),
])
def test_telegram_accepts_username_or_link(raw, want):
    assert bc.normalize_telegram(raw) == want


@pytest.mark.parametrize("raw", ["ab", "1abcde", "kevin do", "@@@", "a" * 33, "kevin-do"])
def test_telegram_rejects_bad_names(raw):
    with pytest.raises(db.FieldError) as e:
        bc.normalize_telegram(raw)
    assert (e.value.field, e.value.reason) == ("telegram", "bad_telegram")


@pytest.mark.parametrize("raw,want", [
    ("0905 123 456", "84905123456"), ("+84 905-123-456", "84905123456"), ("84905123456", "84905123456"),
    ("+1 403 555 0100", "14035550100"), ("0084905123456", "84905123456"), ("", ""),
])
def test_whatsapp_normalises_to_country_code_digits(raw, want):
    assert bc.normalize_whatsapp(raw) == want


@pytest.mark.parametrize("raw", ["abc", "12345", "+0905", "1" * 16, "0905 abc 456"])
def test_whatsapp_rejects_bad_numbers(raw):
    with pytest.raises(db.FieldError) as e:
        bc.normalize_whatsapp(raw)
    assert (e.value.field, e.value.reason) == ("whatsapp", "bad_whatsapp")


def test_zalo_uses_the_profile_phone_rule():
    assert bc.normalize_zalo("+84 905 111 222") == "0905111222"
    assert bc.normalize_zalo("") == ""
    with pytest.raises(db.FieldError):
        bc.normalize_zalo("123")


# ------------------------------------------------------------------------------------------------ mặc định + ghi
def test_unsaved_broker_keeps_the_old_public_rule(conn_db):
    """Chưa bấm Lưu lần nào: /s/ có Telegram (mặc định bật khi có username, 30/11) và Zalo (đã có số), không WhatsApp."""
    b = _broker()
    assert not bc.is_saved(b)
    assert [c["channel"] for c in bc.public_channels(b)] == ["telegram", "zalo"]
    v = bc.view(b)
    assert v["saved"] is False
    assert v["channels"]["telegram"] == {"value": "kevin_do", "display": "@kevin_do", "show": True, "source": "telegram"}
    assert v["channels"]["zalo"]["source"] == "saved" and v["channels"]["whatsapp"]["value"] == ""


def test_unsaved_broker_without_zalo_shows_only_telegram_but_suggests_the_phone(conn_db):
    db.update_broker(BROKER, zalo=None)
    b = _broker()
    assert [c["channel"] for c in bc.public_channels(b)] == ["telegram"]    # 30/11: Telegram mặc định bật
    z = bc.view(b)["channels"]["zalo"]
    assert (z["value"], z["source"], z["show"]) == ("0901234567", "phone", True)


def test_save_writes_all_three_switches_and_zalo_column(conn_db):
    out = bc.save(BROKER, {"telegram": {"value": "@Kevin_do", "show": True}, "zalo": {"value": "0905 111 222", "show": False},
                           "whatsapp": {"value": "0905 123 456", "show": True}})
    assert out["saved"] is True
    b = _broker()
    assert b["zalo"] == "0905111222"
    assert [c["channel"] for c in bc.public_channels(b)] == ["telegram", "whatsapp"]       # Zalo tắt
    hrefs = {c["channel"]: c["href"] for c in bc.public_channels(b)}
    assert hrefs == {"telegram": "https://t.me/Kevin_do", "whatsapp": "https://wa.me/84905123456"}
    stored = json.loads(b["contact_channels"])
    assert set(stored) == {"telegram", "zalo", "whatsapp"} and stored["zalo"] == {"show": False}


def test_a_switch_on_an_empty_channel_is_stored_off(conn_db):
    out = bc.save(BROKER, {"whatsapp": {"value": "", "show": True}})
    assert out["channels"]["whatsapp"]["show"] is False


def test_one_bad_channel_writes_nothing(conn_db):
    before = _broker()
    with pytest.raises(db.FieldError):
        bc.save(BROKER, {"telegram": {"value": "kevin_do", "show": True}, "whatsapp": {"value": "abc", "show": True}})
    after = _broker()
    assert after["contact_channels"] == before["contact_channels"] and after["zalo"] == before["zalo"]


def test_clearing_zalo_removes_the_number(conn_db):
    bc.save(BROKER, {"zalo": {"value": "", "show": True}})
    assert not _broker()["zalo"]


# ------------------------------------------------------------------------------------------------ API
def test_put_api_returns_every_bad_channel_with_vietnamese_text(conn_db):
    import api_contacts
    body, code = api_contacts.put_contacts_api(BROKER, {"channels": {"telegram": {"value": "ab", "show": True},
                                                                    "whatsapp": {"value": "abc", "show": True}}})
    assert code == 400 and body["error"] == "bad_field"
    assert {f["field"] for f in body["fields"]} == {"telegram", "whatsapp"}
    assert all(f["error_vi"] for f in body["fields"]) and body["field"] == "telegram"
    assert _broker()["contact_channels"] is None


def test_put_api_rejects_unknown_channel_and_empty_body(conn_db):
    import api_contacts
    assert api_contacts.put_contacts_api(BROKER, {"channels": {"facebook": {"value": "x"}}})[1] == 400
    assert api_contacts.put_contacts_api(BROKER, {})[1] == 400
    assert api_contacts.put_contacts_api(BROKER, {"channels": []})[1] == 400


def test_put_api_ok_and_profile_carries_contacts(conn_db):
    import api_clients_deals as api2
    import api_contacts
    body, code = api_contacts.put_contacts_api(BROKER, {"channels": {"telegram": {"value": "kevin_do", "show": True},
                                                                    "zalo": {"value": "0905111222", "show": True},
                                                                    "whatsapp": {"value": "+84905123456", "show": False}}})
    assert code == 200 and body["ok"] is True and body["contacts"]["saved"] is True
    prof, pcode = api2.get_profile_api(BROKER, {})
    assert pcode == 200 and prof["contacts"] == body["contacts"]
    assert prof["contacts"]["channels"]["whatsapp"] == {"value": "84905123456", "display": "84905123456", "show": False, "source": "saved"}


def test_put_route_is_registered_and_owned_by_the_caller():
    import server
    routes = [r for r in server.ROUTES if r.pattern == "/api/profile/contacts"]
    assert len(routes) == 1 and routes[0].method == "PUT" and not routes[0].public
    src = (ROOT / "webapp" / "api_contacts.py").read_text(encoding="utf-8")
    assert "broker_id" in src and "tg_user_id" not in src


# ------------------------------------------------------------------------------------------------ trang /s/
def _share(conn_db, channels, with_client=False):
    lid, _ = db.create_listing(BROKER, raw_text="2PN Sơn Trà 10tr", status="submitted", photo_file_ids=["x1"],
                               parsed={"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà", "street": "Hồ Xuân Hương",
                                       "property_type": "apartment", "area_m2": 70, "primary_phone": "0905000111"}, lenient=True)
    if channels is not None:
        bc.save(BROKER, channels)
    token = db.create_share_page(BROKER, [lid], title="Thử")
    import share
    html, status = share.render_share_page(token)
    assert status == 200
    return token, html


def _card(html):
    m = re.search(r'<section class="card-b broker-b" data-broker-card>.*?</section>', html, re.S)
    assert m, "không có thẻ môi giới"
    return m.group(0)


def test_share_page_unsaved_shows_call_zalo_and_default_on_telegram(conn_db):
    _, html = _share(conn_db, None)
    card = _card(html)
    assert 'data-contact="phone"' in card and 'data-contact="zalo"' in card
    assert 'href="https://t.me/kevin_do"' in card and "wa.me/" not in card


def test_share_page_shows_exactly_the_switched_on_channels(conn_db):
    _, html = _share(conn_db, {"telegram": {"value": "kevin_do", "show": True}, "zalo": {"value": "0905111222", "show": False},
                               "whatsapp": {"value": "84905123456", "show": True}})
    card = _card(html)
    assert 'href="https://t.me/kevin_do"' in card and 'href="https://wa.me/84905123456"' in card
    assert "zalo.me" not in card and 'data-contact="phone"' in card
    assert card.index("t.me") < card.index("wa.me"), "thứ tự chip: Telegram, Zalo, WhatsApp (kênh có thì hiện đúng thứ tự)"
    assert 'data-contact="zalo"' not in card and "chip--off" not in card, "Zalo tắt -> không có chip nào (không còn chip mờ)"


def test_share_page_all_off_keeps_only_the_call_chip(conn_db):
    _, html = _share(conn_db, {"telegram": {"value": "kevin_do", "show": False}, "zalo": {"value": "0905111222", "show": False},
                               "whatsapp": {"value": "", "show": False}})
    card = _card(html)
    assert 'data-contact="phone"' in card and not re.search(r'<a [^>]*data-contact="(zalo|whatsapp|telegram)"', card)
    assert "chip--off" not in card and not re.search(r'data-contact="(zalo|whatsapp|telegram)"', card), "cả ba kênh tắt -> không chip nào"


def test_every_contact_link_carries_a_log_hook_and_the_page_posts_it(conn_db):
    _, html = _share(conn_db, {"telegram": {"value": "kevin_do", "show": True}, "zalo": {"show": True}, "whatsapp": {"value": "", "show": False}})
    assert "closest('[data-contact]')" in html and "sharePath+'/contact'" in html
    assert 'data-contact="phone" data-action="call"' in html     # icon Gọi trong box môi giới được ghi
    assert not re.search(r"<(?:div|nav|footer)\b[^>]*\bdata-actionbar", html)


# ------------------------------------------------------------------------------------------------ nhật ký bấm nút
def test_contact_click_is_logged_counted_and_validated(conn_db):
    import share
    token, _ = _share(conn_db, {"telegram": {"value": "kevin_do", "show": True}})
    assert share.handle_contact_click(token, {"channel": "telegram"}, "1.1.1.1") == ({"ok": True}, 200)
    assert share.handle_contact_click(token, {"channel": "phone"}, "1.1.1.1")[1] == 200
    assert share.handle_contact_click(token, {"channel": "email"}, "1.1.1.1")[1] == 400
    assert share.handle_contact_click("khongco", {"channel": "zalo"}, "1.1.1.1")[1] == 404
    assert bc.click_counts(BROKER) == {"telegram": 1, "phone": 1}
    assert bc.click_counts(BROKER, since=10 ** 11) == {}


def test_contact_click_route_is_public_post():
    import server
    r = [x for x in server.ROUTES if x.pattern == "/s/{token}/contact"]
    assert len(r) == 1 and r[0].method == "POST" and r[0].public


# ------------------------------------------------------------------------------------------------ bot = mini app
def test_bot_contacts_card_names_what_clients_see_and_opens_the_mini_app(conn_db):
    import bot
    bc.save(BROKER, {"telegram": {"value": "kevin_do", "show": True}, "zalo": {"show": False}})
    text = bot._contacts_text(_broker())
    assert "Kênh liên hệ hiển thị: Gọi · Telegram" in text
    kb = bot._contacts_kb()
    first = kb.inline_keyboard[0][0]
    assert first.web_app is not None and first.web_app.url.endswith("/settings/contacts") or "settings/contacts" in first.web_app.url


# ------------------------------------------------------------------------------------------------ giao diện (Chromium, API giả)
pytest.importorskip("playwright.sync_api")
from test_v3_qa1 import close, ev, world  # noqa: E402,F401
from test_v3_qa2 import open_v3  # noqa: E402


def _bottom(page):
    return ev(page, "return [...document.querySelectorAll('.actionbar__btn')].filter(vis).map(b => b.textContent.replace(/\\s+/g, ' ').trim());")


def _prof(saved, **ch):
    base = {"telegram": {"value": "kevin_do", "display": "@kevin_do", "show": True, "source": "telegram"},
            "zalo": {"value": "0905111222", "display": "0905111222", "show": True, "source": "saved"},
            "whatsapp": {"value": "", "display": "", "show": False, "source": ""}}
    base.update(ch)
    return {"phone": "0901234567", "name": "Kevin", "bridges": {}, "contacts": {"saved": saved, "channels": base}}


def _page(world, prof=None, put=(200, None)):
    ok = {"ok": True, "contacts": _prof(True)["contacts"]}
    return open_v3(world, "/settings/contacts",
                   mocks=[(r"/api/profile(\?|$)", {"GET": (200, prof or _prof(False))}),
                          (r"/api/profile/contacts(\?|$)", {"PUT": (put[0], put[1] if put[1] is not None else ok)})],
                   wait="[data-ct]", settle=700)


def test_screen_first_visit_prefills_three_cards_and_one_bottom_button(world):
    page = _page(world)
    try:
        assert page.locator("[data-ct]").count() == 3
        assert page.input_value("#ct-telegram") == "@kevin_do" and page.input_value("#ct-zalo") == "0905111222"
        assert page.input_value("#ct-whatsapp") == ""
        assert _bottom(page) == ["Lưu thay đổi"]
        assert page.locator('[data-ct-sw="telegram"]').get_attribute("aria-checked") == "true"
        assert page.locator('[data-ct-sw="whatsapp"]').get_attribute("aria-checked") == "false"
        assert "Có thay đổi chưa lưu" in page.inner_text("[data-ct-msg]"), "lần đầu: nhắc bấm Lưu mới hiện cho khách"
    finally:
        close(page)


def test_screen_save_sends_all_three_channels_in_one_put(world):
    page = _page(world)
    try:
        page.fill("#ct-whatsapp", "0905 123 456")
        page.locator('[data-ct-sw="whatsapp"]').click()
        page.locator(".actionbar__btn:visible", has_text="Lưu thay đổi").click()
        page.wait_for_timeout(700)
        puts = [json.loads(p[2] or "null") for p in page._qa.posts if p[0] == "PUT" and p[1] == "/api/profile/contacts"]
        assert len(puts) == 1, page._qa.posts
        assert puts[0] == {"channels": {"telegram": {"value": "kevin_do", "show": True},
                                        "zalo": {"value": "0905111222", "show": True},
                                        "whatsapp": {"value": "0905 123 456", "show": True}}}
        assert "Đã lưu" in page.inner_text("[data-ct-msg]")
    finally:
        close(page)


def test_screen_bad_format_blocks_the_call_and_marks_the_field(world):
    page = _page(world)
    try:
        page.fill("#ct-telegram", "ab")
        page.fill("#ct-whatsapp", "abc")
        page.locator(".actionbar__btn:visible", has_text="Lưu thay đổi").click()
        page.wait_for_timeout(400)
        assert not [p for p in page._qa.posts if p[0] == "PUT"], "định dạng sai thì không gọi máy chủ"
        errs = ev(page, "return [...document.querySelectorAll('[data-ct-err]')].filter(vis).map(e => e.textContent);")
        assert len(errs) == 2 and "Nhập tên người dùng Telegram" in errs[0] and "Nhập số WhatsApp" in errs[1]
        assert page.locator("#ct-telegram").get_attribute("aria-invalid") == "true"
    finally:
        close(page)


def test_screen_server_400_marks_every_field_it_names(world):
    bad = {"error": "bad_field", "field": "zalo", "fields": [{"field": "zalo", "reason": "bad_phone", "error_vi": "Số Zalo chưa đúng, thử lại."}]}
    page = _page(world, put=(400, bad))
    try:
        page.fill("#ct-whatsapp", "0905 123 456")
        page.locator(".actionbar__btn:visible", has_text="Lưu thay đổi").click()
        page.wait_for_timeout(600)
        assert "Số Zalo chưa đúng, thử lại." in page.inner_text('[data-ct="zalo"]')
    finally:
        close(page)


def test_screen_preview_follows_the_switches(world):
    page = _page(world, prof=_prof(True))
    try:
        chips = lambda: ev(page, "return [...document.querySelectorAll('[data-ct-pv] .v3-ctchip')].map(c => c.textContent.trim());")
        assert chips()[1:] == ["Zalo", "Telegram"], chips()
        page.locator('[data-ct-sw="zalo"]').click()
        assert chips()[1:] == ["Telegram"], chips()
    finally:
        close(page)


def test_screen_four_states_error_and_session(world):
    for status, want in ((500, "Không tải được thông tin liên hệ"), (401, "bot")):
        page = open_v3(world, "/settings/contacts", mocks=[(r"/api/profile(\?|$)", {"GET": (status, {"error": "x"})})],
                       wait=".v3-page", settle=900)
        try:
            text = page.inner_text(".v3-page")
            assert want in text, text
            assert page.locator("[data-ct]").count() == 0
        finally:
            close(page)


def test_settings_row_summarises_what_clients_see(world):
    prof = {"is_admin": False, "bridges": {}, "contacts": _prof(True)["contacts"], "name": "Kevin", "stats": {}}
    page = open_v3(world, "/settings", mocks=[(r"/api/profile(\?|$)", {"GET": (200, prof)}), (r"/api/listings(\?|$)", {"GET": (200, {"items": []})})],
                   wait='[data-go="/settings/contacts"]', settle=600)
    try:
        row = page.inner_text('[data-go="/settings/contacts"]')
        assert "Thông tin liên hệ" in row and "Hiển thị: Gọi · Telegram · Zalo" in row, row
    finally:
        close(page)


# ------------------------------------------------------------------------------------------------ cổng v3
def test_v3_gates_no_hex_no_direct_fetch_one_api_function():
    js = (ROOT / "webapp/static/v3/pages-settings.js").read_text(encoding="utf-8")
    start = js.index("var CT_ORDER")
    end = js.index("App.route('/settings/bridges'")
    block = js[start:end]
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", block), "không mã hex trong màn mới"
    assert "fetch(" not in block and "window.Telegram" not in block and "location." not in block
    assert "API.saveContacts" in block and "App.route('/settings/contacts'" in block
    api = (ROOT / "webapp/static/v2/api2.js").read_text(encoding="utf-8")
    assert "request('PUT', '/api/profile/contacts'" in api
    css = (ROOT / "webapp/static/v3/v3.css").read_text(encoding="utf-8")
    tail = css[css.index("CONTACTSET 29/11"):]
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", tail), "CSS mới chỉ dùng token"


def test_actionbar_regex_catches_a_planted_bar():
    """Nghịch: regex kiểm thanh đáy phải đỏ khi chèn data-actionbar giả (trước đây thiếu \\b nên không bao giờ khớp)."""
    pat = r"<(?:div|nav|footer)\b[^>]*\bdata-actionbar"
    assert re.search(pat, '<div class="actionbar" data-actionbar>')
    assert re.search(pat, '<nav data-actionbar hidden>')
    assert not re.search(pat, '<section data-broker-card>')


def test_only_present_channels_render_and_book_jump_button_is_in_the_box(conn_db):
    _, html = _share(conn_db, {"telegram": {"value": "", "show": False}, "zalo": {"show": False}, "whatsapp": {"value": "84905123456", "show": True}})
    card = _card(html)
    assert 'data-contact="whatsapp"' in card and 'data-contact="telegram"' not in card and 'data-contact="zalo"' not in card
    assert "chip--off" not in card
    cards = re.findall(r'<section class="card-b broker-b" data-broker-card>.*?</section>', html, re.S)
    assert cards and "data-book-jump" in cards[-1], "thẻ ở trang chi tiết có nút Đặt lịch xem"
    card = cards[-1]
    m = re.search(r'<button type="button" class="chip chip--book broker-b__book" data-book-jump="([^"]+)">.*?Đặt lịch xem</button>', card, re.S)
    assert m, "box môi giới có nút Đặt lịch xem"
    # 02/12 (sharechips): Đặt lịch xem là hàng riêng rộng hết khung, nằm NGOÀI hàng chip kênh (hàng 4 chip tràn ở 390px).
    links = re.search(r'<div class="broker-b__links">(.*?)</div>', card, re.S)
    assert links and "data-book-jump" not in links.group(1) and "wa.me" in links.group(1)
    assert re.search(r'<form data-form="book" data-listing="%s"' % m.group(1), html), "nút trỏ đúng form của căn"
    assert card.index("wa.me") < card.index("data-book-jump"), "nút Đặt lịch xem nằm sau các kênh"
