"""CONTACTSET L5-A (30/11/2026): Zalo nhận số HOẶC link zalo.me, ảnh mã QR Zalo, Telegram mặc định bật.

Phủ: kiểm link ở máy chủ, giới hạn ảnh QR (loại, 2 MB, chặn trước khi đọc thân), lưu bằng kho ảnh sẵn có, tải/xoá qua HTTP thật,
tải ảnh không làm «đã lưu», Telegram mặc định bật khi có username, và trang /s/ (nút Zalo mở khung QR, link, đường dẫn không lộ ID).
Chạy: python -m pytest tests/test_contactset_qr_30_11.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import http.client
import json
import re
import sys
import threading
from io import BytesIO
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "webapp")):
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from db import broker_contacts as bc  # noqa: E402
from media import photos  # noqa: E402

BROKER = 55502


@pytest.fixture()
def conn_db(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "contactset_qr.db"))
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    db.init_db()
    db.get_or_create_broker(BROKER, "kevin_do", "Kevin")
    db.update_broker(BROKER, name="Kevin Đỗ", phone="0901234567", zalo="0905111222", status="active")
    return db


def _broker():
    return db.get_broker(BROKER)


def _sql(sql, args):
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as conn:
        conn.execute(sql, args)
        conn.commit()


def _img(fmt="PNG", size=(40, 40)):
    from PIL import Image
    out = BytesIO()
    Image.new("RGB", size, "black").save(out, fmt)
    return out.getvalue()


# ------------------------------------------------------------------------------------------------ kiểm link Zalo
@pytest.mark.parametrize("raw,want", [
    ("https://zalo.me/0905111222", "https://zalo.me/0905111222"),
    ("zalo.me/0905111222", "https://zalo.me/0905111222"),
    ("  zalo.me/g/abc123  ", "https://zalo.me/g/abc123"),
    ("https://zalo.me/s/12345?x=1", "https://zalo.me/s/12345?x=1"),
    ("0905 111 222", "0905111222"), ("+84 905 111 222", "0905111222"), ("", ""), (None, ""),
])
def test_zalo_accepts_phone_or_zalo_me_link(raw, want):
    assert bc.normalize_zalo(raw) == want


@pytest.mark.parametrize("raw", [
    "http://zalo.me/0905111222",            # không phải https
    "https://zalo.me.evil.com/x", "https://evil.com/zalo.me/x", "https://zalo.me/", "zalo.me",
    "https://zalo.me/../etc", "https://zalo.me/a b", "https://www.zalo.me/x", "ftp://zalo.me/x",
    "javascript:alert(1)//zalo.me/x", "https://zalo.me/" + "a" * 121, "123",
])
def test_zalo_rejects_other_links_and_bad_numbers(raw):
    with pytest.raises(db.FieldError) as e:
        bc.normalize_zalo(raw)
    assert (e.value.field, e.value.reason) == ("zalo", "bad_phone")


def test_refusal_text_follows_the_new_rule():
    assert "zalo.me" in bc.refusal_text("zalo", "bad_phone") and "Số Zalo chưa đúng" not in bc.refusal_text("zalo", "bad_phone")


def test_saving_a_link_keeps_the_phone_column_and_builds_the_link_button(conn_db):
    out = bc.save(BROKER, {"zalo": {"value": "zalo.me/g/abc123", "show": True}})
    z = out["channels"]["zalo"]
    assert (z["value"], z["kind"], z["show"]) == ("https://zalo.me/g/abc123", "link", True)
    assert _broker()["zalo"] == "0905111222"                       # cột số không bị link ghi đè
    zc = [c for c in bc.public_channels(_broker()) if c["channel"] == "zalo"][0]
    assert zc["href"] == "https://zalo.me/g/abc123"
    back = bc.save(BROKER, {"zalo": {"value": "0905 333 444", "show": True}})   # gõ lại số thì link hết
    assert back["channels"]["zalo"]["kind"] == "phone" and _broker()["zalo"] == "0905333444"
    assert [c["href"] for c in bc.public_channels(_broker()) if c["channel"] == "zalo"] == ["https://zalo.me/0905333444"]


def test_put_api_rejects_a_foreign_link_with_the_new_text(conn_db):
    import api_contacts
    body, code = api_contacts.put_contacts_api(BROKER, {"channels": {"zalo": {"value": "https://evil.com/x", "show": True}}})
    assert code == 400 and body["field"] == "zalo" and "zalo.me" in body["error_vi"]
    assert _broker()["contact_channels"] is None


# ------------------------------------------------------------------------------------------------ Telegram mặc định bật
def test_telegram_is_on_by_default_when_the_broker_has_a_username(conn_db):
    b = _broker()
    assert not bc.is_saved(b)
    assert [c["channel"] for c in bc.public_channels(b)] == ["telegram", "zalo"]
    assert [c["href"] for c in bc.public_channels(b)][0] == "https://t.me/kevin_do"


def test_telegram_default_off_without_username_and_off_after_the_broker_turns_it_off(conn_db):
    _sql("UPDATE brokers SET username = NULL WHERE user_id = ?", (BROKER,))
    assert [c["channel"] for c in bc.public_channels(_broker())] == ["zalo"]
    _sql("UPDATE brokers SET username = ? WHERE user_id = ?", ("kevin_do", BROKER))
    bc.save(BROKER, {"telegram": {"value": "kevin_do", "show": False}})
    assert "telegram" not in [c["channel"] for c in bc.public_channels(_broker())]


# ------------------------------------------------------------------------------------------------ ảnh QR: giới hạn + kho ảnh sẵn có
def test_qr_upload_limits_type_and_two_megabytes():
    assert bc.check_qr_upload("image/png", 1) is None
    assert bc.check_qr_upload("image/jpeg", 2 * 1024 * 1024) is None
    assert bc.check_qr_upload("image/webp", 100) is None
    assert bc.check_qr_upload("image/jpeg", 2 * 1024 * 1024 + 1) == "qr_too_large"
    assert bc.check_qr_upload("image/gif", 100) == "qr_type"
    assert bc.check_qr_upload("application/pdf", 100) == "qr_type"
    assert bc.check_qr_upload("", 100) == "qr_type"


@pytest.mark.parametrize("fmt,ctype", [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")])
def test_qr_is_stored_in_the_existing_photo_store_and_forgotten_on_delete(conn_db, fmt, ctype, tmp_path):
    out = bc.set_zalo_qr(BROKER, _img(fmt), ctype)
    qr = out["channels"]["zalo"]["qr"]
    assert re.fullmatch(r"/media/[0-9a-f]{32}\.(png|jpg|webp)", qr), qr           # tên ngẫu nhiên, không có ID môi giới
    assert str(BROKER) not in qr
    assert (tmp_path / "media" / qr[len("/media/"):]).is_file()
    assert bc.is_saved(_broker()) is False                                         # tải ảnh không tính là đã bấm Lưu
    cleared = bc.clear_zalo_qr(BROKER)
    assert cleared["channels"]["zalo"]["qr"] == ""


def test_qr_survives_a_later_save_and_bad_files_are_refused(conn_db):
    bc.set_zalo_qr(BROKER, _img(), "image/png")
    qr = bc.view(_broker())["channels"]["zalo"]["qr"]
    bc.save(BROKER, {"zalo": {"value": "zalo.me/g/abc", "show": True}})
    assert bc.view(_broker())["channels"]["zalo"]["qr"] == qr
    with pytest.raises(db.FieldError) as e:
        bc.set_zalo_qr(BROKER, b"not an image", "image/png")
    assert e.value.reason == "qr_invalid"
    with pytest.raises(db.FieldError) as e:
        bc.set_zalo_qr(BROKER, _img("GIF"), "image/gif")
    assert e.value.reason == "qr_type"
    assert bc.view(_broker())["channels"]["zalo"]["qr"] == qr                      # lỗi không làm mất ảnh cũ


def test_a_tampered_qr_path_in_the_json_is_ignored(conn_db):
    _sql("UPDATE brokers SET contact_channels = ? WHERE user_id = ?",
         (json.dumps({"zalo": {"show": True, "qr": "/media/../../etc/passwd"}}), BROKER))
    assert bc.view(_broker())["channels"]["zalo"]["qr"] == ""


# ------------------------------------------------------------------------------------------------ HTTP thật: POST/DELETE
def _srv(monkeypatch):
    from webapp import server
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": BROKER} if value == "good" else None)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t


def _call(srv, method, data, ctype=None, auth="good"):
    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
    h = {}
    if ctype:
        h["Content-Type"] = ctype
    if auth:
        h["X-Telegram-Init-Data"] = auth
    c.request(method, "/api/profile/contacts/zalo-qr", data, h)
    r = c.getresponse()
    body = json.loads(r.read() or b"{}")
    c.close()
    return r.status, body


def test_http_upload_and_delete_follow_the_limits(conn_db, monkeypatch):
    srv, t = _srv(monkeypatch)
    try:
        assert _call(srv, "POST", _img(), "image/png", auth="bad")[0] == 401
        st, body = _call(srv, "POST", b"GIF89a", "image/gif")
        assert st == 415 and body["field"] == "zalo" and body["reason"] == "qr_type" and body["error_vi"]
        st, body = _call(srv, "POST", b"x" * (2 * 1024 * 1024 + 1), "image/png")
        assert st == 413 and body["reason"] == "qr_too_large" and "2 MB" in body["error_vi"]
        st, body = _call(srv, "POST", b"not an image", "image/png")
        assert st == 400 and body["reason"] == "qr_invalid"
        st, body = _call(srv, "POST", _img(), "image/png")
        assert st == 201 and body["contacts"]["channels"]["zalo"]["qr"].startswith("/media/")
        assert _call(srv, "DELETE", None)[0] == 200
        assert bc.view(_broker())["channels"]["zalo"]["qr"] == ""
    finally:
        srv.shutdown(); srv.server_close(); t.join(timeout=2)


def test_two_megabyte_guard_runs_before_the_body_is_read():
    from webapp import server

    class Unreadable:
        called = False

        def read(self, _):
            self.called = True
            raise AssertionError("body must not be read")
    h = server.Handler.__new__(server.Handler)
    h.headers = {"Content-Type": "image/png", "Content-Length": str(3 * 1024 * 1024)}
    h.rfile = Unreadable()
    h._auth = lambda _: BROKER
    with pytest.raises(server.BadRequest) as exc:
        h._upload_zalo_qr({})
    assert exc.value.status == 413 and exc.value.payload["reason"] == "qr_too_large" and not h.rfile.called


def test_delete_route_is_registered_and_owned_by_the_caller():
    from webapp import server
    routes = [r for r in server.ROUTES if r.pattern == "/api/profile/contacts/zalo-qr"]
    assert len(routes) == 1 and routes[0].method == "DELETE" and not routes[0].public


# ------------------------------------------------------------------------------------------------ trang /s/
def _share(channels=None, qr=False):
    lid, _ = db.create_listing(BROKER, raw_text="2PN Sơn Trà 10tr", status="submitted", photo_file_ids=["x1"],
                               parsed={"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà", "street": "Hồ Xuân Hương",
                                       "property_type": "apartment", "area_m2": 70, "primary_phone": "0905000111"}, lenient=True)
    if channels is not None:
        bc.save(BROKER, channels)
    if qr:
        bc.set_zalo_qr(BROKER, _img(), "image/png")
    token = db.create_share_page(BROKER, [lid], title="Thử")
    import share
    html, status = share.render_share_page(token)
    assert status == 200
    return html


def _card(html):
    m = re.search(r'<section class="s2-broker" data-broker-card>.*?</section>', html, re.S)   # SREDESIGN 07/12
    assert m, "không có thẻ môi giới"
    return m.group(0)


def test_share_without_qr_keeps_the_plain_zalo_link(conn_db):
    card = _card(_share({"zalo": {"value": "0905111222", "show": True}}))
    assert 'href="https://zalo.me/0905111222"' in card and "data-zalo-qr" not in card and "data-zqr" not in card


def test_share_with_a_zalo_link_and_no_qr_uses_that_link(conn_db):
    card = _card(_share({"zalo": {"value": "https://zalo.me/g/abc123", "show": True}}))
    assert 'href="https://zalo.me/g/abc123"' in card and "data-zqr" not in card


def test_share_with_qr_zalo_chip_opens_a_frame_with_the_code_text_and_link(conn_db):
    html = _share({"zalo": {"value": "https://zalo.me/g/abc123", "show": True}}, qr=True)
    card = _card(html)
    assert re.search(r'<button type="button" class="s2-sheet__r" data-contact="zalo" data-zalo-qr aria-label="[^"]*">', card)
    frame = re.search(r'<div class="zqr" data-zqr hidden.*?</div></div>', card, re.S).group(0)
    assert "Quét mã để nhắn Zalo" in frame
    assert 'href="https://zalo.me/g/abc123"' in frame
    src = re.search(r'<img src="(/media/[0-9a-f]{32}\.png)"', frame).group(1)
    assert str(BROKER) not in src and "broker" not in src
    assert "closest('[data-zalo-qr]')" in html and "data-zqr-close" in html and "Escape" in html


def test_share_with_qr_but_zalo_switched_off_shows_no_zalo_and_no_image(conn_db):
    card = _card(_share({"zalo": {"value": "0905111222", "show": False}}, qr=True))
    assert "zalo.me" not in card and "data-zqr" not in card and "<img" not in card


def test_share_with_qr_and_phone_only_still_gets_the_frame_and_the_phone_link(conn_db):
    card = _card(_share({"zalo": {"value": "0905111222", "show": True}}, qr=True))
    assert "data-zalo-qr" in card and 'href="https://zalo.me/0905111222"' in card


def test_share_qr_text_has_all_five_languages():
    import share_text
    for key in ("r_zalo_qr", "r_zalo_qr_link", "r_zalo_qr_close"):
        vals = {lang: share_text.text(lang, key) for lang in share_text.LANGS}
        assert all(v and v != key for v in vals.values()), (key, vals)
        assert len(set(vals.values())) >= 4                      # không bản nào bị chép nguyên từ tiếng Việt
    assert share_text.text("vi", "r_zalo_qr") == "Quét mã để nhắn Zalo"
