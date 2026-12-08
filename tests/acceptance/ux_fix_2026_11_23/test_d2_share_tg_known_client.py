"""Đ2 (Khanh quyết 26/11): /s/ mở trong mini app của bot khách thì gửi initData; máy chủ kiểm chữ ký rồi dùng
telegram id làm khoá khách quen thứ ba.

Viết TRƯỚC code, trên main 3e2b25b7 + nhánh claude/khachquen-x-26-11. Quy tắc R21: Codex không sửa tệp này.

Ca lọt đo 26/11 (.coord/cleanup-booking/khach-quen-do-26-11.md): link chung + khách quen gõ SỐ MỚI → máy chủ
không nhận ra, tạo hồ sơ thứ hai, che số. Luật mới:
  - POST /s/<token>/book có header X-Telegram-Init-Data, chữ ký hợp lệ theo token BOT KHÁCH (RENTER_BOT_TOKEN),
    auth_date còn hạn (webapp/server.py validate_init_data), lấy user.id;
  - telegram id đó đã có một lời mời bot khách (renter_contact_intents nối renter_requests.renter_telegram_id)
    với CHÍNH môi giới của trang, lời mời đã gắn hồ sơ (client_id) → đó là khách quen: gắn lịch vào hồ sơ đó và
    hiện đủ số ngay (contact_released_at = created_at), số mới ghi vào ghi chú, hồ sơ giữ số cũ (luật 24/11);
  - mọi ca khác giữ nguyên như hiện nay (che số với khách lạ): không header, header rỗng, chữ ký giả,
    chữ ký bằng token bot môi giới, auth_date quá hạn, telegram id chưa từng có lời mời với môi giới này.
  - trang /s/ gửi header này chỉ khi chạy trong Telegram (Telegram.WebApp.initData khác rỗng).
"""
import hashlib
import hmac
import http.client
import json
import time
from urllib.parse import urlencode

import pytest

import db
from ux_harness import (BROKER, BAND, DAY, PHONE, listing, q, share_page, world)

RENTER_TOKEN = "777001:RENTER-test-token"
BROKER_TOKEN = "777002:BROKER-test-token"
TG = 8812345
OLD = "0905123456"            # số trên hồ sơ khách quen (khác số khách gõ lần này)
OTHER_BROKER = 7103


def sign(token, user_id, auth_date=None, tamper=False):
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_d2", "user": json.dumps({"id": user_id, "first_name": "Lan"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    digest = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    data["hash"] = ("0" * 6 + digest[6:]) if tamper else digest
    return urlencode(data)


@pytest.fixture
def h(monkeypatch, tmp_path):
    w = world(monkeypatch, tmp_path)
    import server
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", RENTER_TOKEN)
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "DEV_MODE", False)
    return w


def _known_client(broker=BROKER, tg=TG):
    """A client this broker got from the renter bot: an earlier booked invitation of `tg` tied to the client."""
    from db import renter
    from db.core import connect
    from contextlib import closing
    cid = db.create_client(broker, name="Chị Lan", phone=OLD, status="new")
    now = time.time()
    rid = renter.create_request(tg, "Chị Lan", {}, "", now=now - 3 * 86400, expires_at=now + 20 * 86400)
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_requests SET status='closed' WHERE id=?", (rid,))
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at,client_id,"
                     "confirmed_contact,contact_released_at) VALUES (?,?,?,?,?,?,?)",
                     (rid, broker, "booked", now - 3 * 86400, cid, OLD, now - 3 * 86400))
        conn.commit()
    return cid


def _book(init=None, name="Chị Lan", phone=PHONE):
    import server
    import share
    share._rate_hits.clear()
    lid = listing("D2 Toa A")
    token = share_page([lid])                     # link chung, không gắn khách
    body = {"listing_id": lid, "name": name, "phone": phone, "note": "", "preferred_date": DAY,
            "band": BAND, "lang": "vi", "contact_channel": "zalo", "consent": True}
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    import threading
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        headers = {"Content-Type": "application/json"}
        if init is not None:
            headers["X-Telegram-Init-Data"] = init
        conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
        try:
            conn.request("POST", f"/s/{token}/book", body=json.dumps(body).encode(), headers=headers)
            resp = conn.getresponse()
            out = json.loads(resp.read().decode("utf-8"))
        finally:
            conn.close()
    finally:
        srv.shutdown()
        srv.server_close()
    assert resp.status == 200 and out.get("ok"), (resp.status, out)
    return out


def _state(h, out):
    row = q(h, "SELECT contact_released_at, created_at, note FROM share_bookings WHERE id=?", out["booking_id"])[0]
    client = db.get_viewing(out["viewing_id"])["client_id"]
    opened = row["contact_released_at"] is not None and row["contact_released_at"] == row["created_at"]
    return client, opened, row["note"] or ""


# ------------------------------------------------------------------ khoá thứ ba: mở số
def test_signed_renter_bot_init_data_opens_known_client_with_new_number(h):
    cid = _known_client()
    out = _book(init=sign(RENTER_TOKEN, TG))
    client, opened, note = _state(h, out)
    assert client == cid, "telegram id đã có lời mời với môi giới này: phải gắn vào hồ sơ đó"
    assert opened, "khách quen theo telegram id: hiện đủ số ngay lúc đặt"
    assert PHONE in note.replace(" ", ""), f"số mới phải vào ghi chú: {note}"
    kept = q(h, "SELECT phone FROM clients WHERE id=?", cid)[0]["phone"]
    assert kept == OLD, "hồ sơ giữ số cũ"
    assert len(q(h, "SELECT id FROM clients WHERE broker_id=?", BROKER)) == 1, "không tạo hồ sơ thứ hai"


# ------------------------------------------------------------------ mọi ca khác: vẫn che
@pytest.mark.parametrize("case", ["none", "empty", "forged", "broker_token", "stale", "no_hash"])
def test_without_a_valid_renter_signature_stays_masked(h, case):
    cid = _known_client()
    init = {
        "none": None,
        "empty": "",
        "forged": sign(RENTER_TOKEN, TG, tamper=True),
        "broker_token": sign(BROKER_TOKEN, TG),
        "stale": sign(RENTER_TOKEN, TG, auth_date=time.time() - 30 * 86400),
        "no_hash": sign(RENTER_TOKEN, TG).split("&hash=")[0],
    }[case]
    out = _book(init=init)
    client, opened, _note = _state(h, out)
    assert not opened, f"{case}: chữ ký không hợp lệ thì vẫn che số"
    assert client != cid or not opened


def test_valid_signature_but_unknown_telegram_id_stays_masked(h):
    _known_client()
    out = _book(init=sign(RENTER_TOKEN, TG + 1))
    _client, opened, _note = _state(h, out)
    assert not opened, "telegram id chưa từng có lời mời với môi giới này: khách lạ, che số"


def test_telegram_id_known_only_to_another_broker_stays_masked(h):
    h.broker(OTHER_BROKER)
    other = _known_client(broker=OTHER_BROKER)
    out = _book(init=sign(RENTER_TOKEN, TG))
    client, opened, _note = _state(h, out)
    assert client != other, "không được gắn vào hồ sơ của môi giới khác"
    assert not opened, "khách quen của môi giới khác: với môi giới này vẫn là khách lạ"


def test_signature_from_another_telegram_user_cannot_borrow_the_known_client(h):
    cid = _known_client()
    out = _book(init=sign(RENTER_TOKEN, TG + 99), name="Chị Lan", phone=OLD[:-1] + "9")
    client, opened, _note = _state(h, out)
    assert not (client == cid and opened), "người khác (telegram id khác) không được xem số khách quen"


# ------------------------------------------------------------------ trang /s/ gửi initData khi trong Telegram
def test_share_page_sends_init_data_header_only_from_the_platform_wrapper(h):
    import share
    lid = listing("D2 Toa B")
    token = share_page([lid])
    html = share.render_share_page(token, "vi")
    html = html[0] if isinstance(html, tuple) else html
    html = html if isinstance(html, str) else html.decode("utf-8")
    assert "X-Telegram-Init-Data" in html, "trang /s/ phải gửi header initData khi chạy trong Telegram"
    assert "telegram-web-app.js" in html, "trang /s/ cần script chính thức của Telegram để đọc initData"
