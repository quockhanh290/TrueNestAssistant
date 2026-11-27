"""Đ1 (Khanh quyết 26/11): bot khách nhận ra khách quen theo telegram id, so số đã chuẩn hoá.

Viết TRƯỚC code, trên main 3e2b25b7. Đường thật: renter_schedule.confirm (môi giới chốt giờ một lời mời
của bot khách). Hiện nay:
- lời mời chưa gắn hồ sơ thì chỉ so số bằng chuỗi bỏ dấu cách, nên "+84 938 471 256" không khớp
  "0938471256";
- khách chọn liên hệ qua Telegram thì số để trống, không so gì, mỗi yêu cầu mới thành một hồ sơ mới.

Luật mới: khi lời mời chưa gắn hồ sơ, tìm lời mời trước đó của CÙNG telegram id với CÙNG môi giới đã có hồ
sơ còn mở (không phải đã thuê / đã huỷ), dùng lại hồ sơ đó; nếu không có thì so số đã chuẩn hoá
(client_rules.canonical_phone). Không đổi luật hiện số: đường này vẫn mở số đúng lúc môi giới chốt giờ.
Khách quen gõ số mới thì giữ số cũ trên hồ sơ, số mới ghi vào ghi chú (giống trang /s/).
"""
import datetime as dt
import os
import tempfile
import time
from contextlib import closing

import pytest

import db
from core import config
from db import renter
from db.core import connect
from renter import renter_schedule

A, B = 88601, 88602
DAY = 86400
VN = dt.timezone(dt.timedelta(hours=7))


@pytest.fixture(autouse=True)
def fresh_db():
    if os.path.exists(config.DB_PATH):
        tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
        if not os.path.normcase(os.path.realpath(config.DB_PATH)).startswith(tmp_root + os.sep):
            raise RuntimeError("refusing to reset a DB outside the temp dir: %s" % config.DB_PATH)
        os.remove(config.DB_PATH)
    db.init_db()
    renter.migrate()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), "Broker %d" % broker)
        db.update_broker(broker, tier="pro")


def _slot(days):
    """10:00 giờ VN, `days` ngày sau hôm nay: luôn đủ xa để qua MIN_NOTICE và khung giờ xem."""
    day = (dt.datetime.now(VN) + dt.timedelta(days=days)).date()
    return dt.datetime(day.year, day.month, day.day, 10, 0, tzinfo=VN).timestamp()


def _book(tg_id, broker, *, name="Chị Lan", phone="0938471256", channel="phone", days=2, close_after=True):
    """Một yêu cầu bot khách, khách chọn `broker`, môi giới chốt giờ. Trả (request_id, client_id)."""
    now = time.time()
    rid = renter.create_request(tg_id, name, {}, "", now=now - 120, expires_at=now + 30 * DAY)
    slot = _slot(days)
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_requests SET status='chosen', chosen_broker_id=?, phone=?, contact_channel=?"
                     " WHERE id=?", (broker, phone, channel, rid))
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at) VALUES (?,?,?,?)",
                     (rid, broker, "pending", now - 60))
        conn.execute("INSERT INTO renter_availability(request_id,slot_at) VALUES (?,?)", (rid, slot))
        conn.commit()
    body, status = renter_schedule.confirm(broker, rid, slot)
    assert status == 200, (status, body)
    with closing(connect()) as conn:
        client_id = conn.execute("SELECT client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                                 (rid, broker)).fetchone()[0]
    assert client_id, "chốt giờ xong lời mời phải gắn hồ sơ"
    if close_after:   # khách xem xong, yêu cầu đóng; lần sau khách tạo yêu cầu mới
        # Buổi xem phải ĐÃ diễn ra trước khi đóng: đóng khi lịch còn ở tương lai là khách huỷ (S5,
        # db/renter_ended.py), môi giới mất số — ca khác, không phải "khách quen quay lại".
        with closing(connect()) as conn:
            conn.execute("UPDATE renter_contact_intents SET slot_at=? WHERE request_id=? AND broker_id=?",
                         (time.time() - 3600, rid, broker))
            conn.commit()
        renter.close_request(rid)
    return rid, client_id


def _real_clients(broker):
    with closing(connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT id,name,phone,notes,status FROM clients WHERE broker_id=? AND id NOT LIKE ?",
            (broker, renter.VIRTUAL_CLIENT_PREFIX + "%"))]


def test_same_telegram_id_twice_same_broker_keeps_one_client_telegram_channel():
    _, first = _book(5550001, A, phone="@lan_dn", channel="telegram")
    _, second = _book(5550001, A, phone="@lan_dn", channel="telegram", days=3)
    assert second == first, "cùng telegram id, cùng môi giới: phải dùng lại hồ sơ cũ"
    assert len(_real_clients(A)) == 1, _real_clients(A)


def test_same_telegram_id_new_number_reuses_client_keeps_old_number():
    _, first = _book(5550002, A, phone="0938471256")
    _, second = _book(5550002, A, phone="0905123456", days=3)
    assert second == first, "khách quen gõ số mới: vẫn là khách đó (khoá telegram id)"
    rows = _real_clients(A)
    assert len(rows) == 1, rows
    assert rows[0]["phone"] == "0938471256", "giữ số cũ trên hồ sơ"
    assert "0905123456" in (rows[0]["notes"] or ""), "số mới ghi vào ghi chú"


def test_different_telegram_ids_same_name_make_two_clients():
    _, first = _book(5550003, A, phone="@a_one", channel="telegram")
    _, second = _book(5550004, A, phone="@a_two", channel="telegram", days=3)
    assert second != first, "telegram id khác: không được gộp, dù trùng tên"
    assert len(_real_clients(A)) == 2


def test_plus84_number_matches_existing_zero_client():
    from db import clients
    existing_id = clients.create_client(A, name="Chị Lan", phone="0938471256", status="new")
    _, got = _book(5550005, A, phone="+84 938 471 256")
    assert got == existing_id, "+84… phải khớp hồ sơ 0… sau khi chuẩn hoá"
    assert len(_real_clients(A)) == 1, _real_clients(A)


def test_telegram_id_lookup_is_per_broker():
    _, at_a = _book(5550006, A, phone="@lan", channel="telegram")
    _, at_b = _book(5550006, B, phone="@lan", channel="telegram", days=3)
    assert at_a != at_b, "hồ sơ của môi giới A không được dùng cho môi giới B"
    assert len(_real_clients(A)) == 1 and len(_real_clients(B)) == 1


def test_number_revoked_by_s5_is_written_back_when_the_renter_books_again():
    """Khách huỷ trước giờ xem (S5): hồ sơ mất số. Khách quay lại bằng cùng telegram id, gõ số mới, môi giới
    chốt giờ: theo luật 24/11 (bot khách: hiện số khi môi giới chốt lịch) hồ sơ phải có lại số, không chỉ
    nằm trong ghi chú. Đo 27/11: nhánh khoá telegram id chỉ ghi ghi chú, hồ sơ không có số."""
    rid, first = _book(5550008, A, phone="0938471256", close_after=False)
    renter.close_request(rid)                       # lịch còn ở tương lai: khách huỷ, S5 thu hồi số
    assert _real_clients(A)[0]["phone"] == "", "đối chứng: S5 phải xoá số trên hồ sơ"
    _, second = _book(5550008, A, phone="0905123456", days=3)
    assert second == first
    row = _real_clients(A)[0]
    assert row["phone"] == "0905123456", f"hồ sơ bị xoá số phải nhận số khách vừa gõ: {row}"


def test_closed_earlier_client_does_not_break_booking():
    _, first = _book(5550007, A, phone="@lan", channel="telegram")
    with closing(connect()) as conn:
        conn.execute("UPDATE clients SET status='cancelled' WHERE id=?", (first,))
        conn.commit()
    _, second = _book(5550007, A, phone="@lan", channel="telegram", days=3)
    with closing(connect()) as conn:
        status = conn.execute("SELECT status FROM clients WHERE id=?", (second,)).fetchone()[0]
    assert status not in ("cancelled", "rented"), "lịch xem mới phải gắn vào hồ sơ đang mở"
