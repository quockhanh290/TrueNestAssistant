"""Q1-B huỷ lịch (Khanh quyết 24/11/2026): khi lịch xem ĐÃ được môi giới xác nhận rồi bị huỷ,
môi giới GIỮ số khách khi môi giới huỷ hoặc khi lịch qua giờ / hết hạn; CHỈ thu hồi (môi giới mất số)
khi KHÁCH tự huỷ TRƯỚC giờ xem. Một luật cho trang /s/ và bot khách (CB3).

Spec: docs/specs/ux-fix-2026-11-23.md mục 7.1. Rule R21: người code không sửa, đổi tên, bỏ qua hay đánh
xfail tệp này.

Hai thế giới thử, cùng một tệp:
- /s/: ux_harness (trang công khai POST /s/<token>/book, bot môi giới thật, API môi giới thật).
  /s/ CHƯA có nút/route để khách huỷ; test "khách huỷ" của /s/ gọi thẳng chốt dùng chung
  listings.write_core.close_viewing(..., origin="renter") (mức dữ liệu, mục 7.1 ý 5).
- Bot khách CB3: s5s12_harness (trang lịch khách thật, route huỷ thật POST /api/renter/schedule/<rid>/cancel).

Test đánh dấu [GUARD] xanh sẵn hôm nay (canh giữ: luật mới không được làm hỏng). Mọi test khác ĐỎ tới khi có code.
Số điện thoại trong tệp là số thử của harness, không phải số người thật.
"""
import json
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_S5 = str(_HERE.parent / "s5s12")
if _S5 not in sys.path:
    sys.path.insert(0, _S5)

from ux_harness import BROKER, MASKED, PHONE, api, book, confirm_in_bot, deliver, flat, leaks, q, world  # noqa: E402
from s5s12_harness import (CONTACT, L, NAMES, app, booked_at, cancel_visit, client_row, confirm,  # noqa: E402,F401
                           contacts_ok, holds_number, prod, row_of, rw, stage)
from cb3_harness import decline  # noqa: E402
import db  # noqa: E402

HOUR_S = 3600
PAST_THE_VIEWING = 31 * HOUR_S          # /s/: clock Tue 10/11 08:00, viewing Wed 11/11 14:00 -> 30 h ahead
BROKER_READS = ("/api/share-bookings", "/api/shares", "/api/clients", "/api/viewings?scope=all", "/api/today")


# ======================================================================== /s/ (ux_harness)
@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def _confirmed(h, channel="zalo"):
    status, out, token, lid = book(h, channel=channel)
    assert status == 200 and out.get("ok"), (status, out)
    bid, vid = out["booking_id"], out["viewing_id"]
    deliver(h)
    confirm_in_bot(h, vid)
    released = q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"]
    assert released, "control: Xác nhận opened the number"
    return bid, vid, token


def _booking_item(h, bid):
    items = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == bid]
    assert len(items) == 1, items
    return items[0]


def _client_phone(h, vid):
    client = db.get_viewing(vid)["client_id"]
    rows = [c for c in api(h, "/api/clients")["clients"] if c["id"] == client]
    assert rows, "control: the booking made a client card"
    return rows[0]["phone"], api(h, f"/api/client/{client}")["phone"]


def _assert_s_number_open(h, bid, vid):
    item = _booking_item(h, bid)
    assert item["phone"] == PHONE and item.get("phone_hidden") is False, item
    assert q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"]
    listed, detail = _client_phone(h, vid)
    assert listed == PHONE and detail == PHONE, (listed, detail)


def _renter_cancels_s(vid):
    """/s/ has no renter cancel route yet (spec 7.1 ý 5): the shared choke point every cancel goes through."""
    from listings import write_core
    result = write_core.close_viewing(BROKER, vid, "cancelled", origin="renter")
    assert result.get("ok"), result
    assert db.get_viewing(vid)["status"] == "cancelled"


def test_s_broker_cancels_confirmed_viewing_in_bot_keeps_number(h):
    """[GUARD] (1) môi giới huỷ lịch đã xác nhận qua nút bot vw:del: số vẫn mở mọi nơi."""
    bid, vid, _t = _confirmed(h)
    h.tap(BROKER, f"vw:del:{vid}")
    h.tap(BROKER, f"vw:del:ok:{vid}")  # UX-BROKER-REST 22a: huỷ phải qua bước hỏi lại
    assert db.get_viewing(vid)["status"] == "cancelled", "control: the bot button cancelled the viewing"
    _assert_s_number_open(h, bid, vid)


def test_s_confirmed_viewing_past_its_hour_keeps_number(h):
    """[GUARD] (2) lịch đã xác nhận qua giờ (không ai huỷ), các job chạy: số vẫn mở."""
    bid, vid, _t = _confirmed(h)
    h.move_clock(PAST_THE_VIEWING)
    deliver(h)
    _assert_s_number_open(h, bid, vid)


def test_s_broker_cancels_after_the_hour_keeps_number(h):
    """[GUARD] (2) môi giới đóng lịch là huỷ sau giờ xem: số vẫn mở."""
    bid, vid, _t = _confirmed(h)
    h.move_clock(PAST_THE_VIEWING)
    h.tap(BROKER, f"vw:del:{vid}")
    h.tap(BROKER, f"vw:del:ok:{vid}")  # UX-BROKER-REST 22a: huỷ phải qua bước hỏi lại
    assert db.get_viewing(vid)["status"] == "cancelled"
    _assert_s_number_open(h, bid, vid)


def test_s_renter_cancels_before_the_hour_masks_the_number_again(h):
    """(3) khách tự huỷ TRƯỚC giờ xem: số che lại ở mọi đường ra cho môi giới, mốc mở bị xoá."""
    bid, vid, token = _confirmed(h)
    h.move_clock(HOUR_S)                                  # still 29 h before the viewing
    _renter_cancels_s(vid)
    released = q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"]
    assert released is None, "khách huỷ trước giờ: contact_released_at phải về NULL"
    item = _booking_item(h, bid)
    assert item["phone"] == MASKED and item.get("phone_hidden") is True, item
    client = db.get_viewing(vid)["client_id"]
    assert q(h, "SELECT phone_hidden FROM clients WHERE id=?", client)[0]["phone_hidden"] == 1
    for path in BROKER_READS + (f"/api/share/{token}", f"/api/client/{client}"):
        body = api(h, path)
        assert not leaks(body), f"{path} còn lộ số sau khi khách huỷ trước giờ: {flat(json.dumps(body, ensure_ascii=False))[:300]}"


def test_s_renter_cancels_after_the_hour_keeps_number(h):
    """[GUARD] (4) khách huỷ SAU giờ xem: không thu hồi."""
    bid, vid, _t = _confirmed(h)
    h.move_clock(PAST_THE_VIEWING)
    _renter_cancels_s(vid)
    _assert_s_number_open(h, bid, vid)


def test_s_renter_cancels_unconfirmed_booking_stays_masked(h):
    """[GUARD] (5) lịch chưa xác nhận bị huỷ: số vốn chưa mở, vẫn che, không có mốc mở."""
    status, out, _token, _lid = book(h, channel="zalo")
    assert status == 200 and out.get("ok"), (status, out)
    bid, vid = out["booking_id"], out["viewing_id"]
    deliver(h)
    _renter_cancels_s(vid)
    assert q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", bid)[0]["contact_released_at"] is None
    assert _booking_item(h, bid)["phone"] == MASKED
    for path in BROKER_READS:
        assert not leaks(api(h, path)), path


def test_s_renter_cancel_does_not_hide_a_number_the_broker_already_had(h):
    """[GUARD] mục 7.1 ý 4: số môi giới tự nhập từ trước (khách quen) không bị che khi khách huỷ trước giờ."""
    cid = db.create_client(BROKER, name="Lan quen", phone=PHONE, status="new")
    bid, vid, _t = _confirmed(h)
    assert db.get_viewing(vid)["client_id"] == cid, "control: the booking joined the broker's own client"
    h.move_clock(HOUR_S)
    _renter_cancels_s(vid)
    assert api(h, f"/api/client/{cid}")["phone"] == PHONE
    assert q(h, "SELECT phone_hidden FROM clients WHERE id=?", cid)[0]["phone_hidden"] == 0


# ======================================================================== bot khách CB3 (s5s12_harness)
def _broker_cancel(uid, vid):
    assert prod("listings.write_core").close_viewing(uid, vid, "cancelled")["ok"]


def _held_on_renter_screen(app, s):
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    assert isinstance(item.get("held"), bool), sorted(item)
    return item["held"]


def test_cb3_broker_cancels_confirmed_visit_keeps_number(app, rw):
    """(1) môi giới huỷ lịch đã xác nhận, còn trước giờ: thẻ khách của môi giới vẫn giữ số (đổi S5 05/11)."""
    s = booked_at(app, rw)
    assert holds_number(client_row(rw, s.rid, L)), "control: the confirm gave Linh the number"
    rw.at(0, 12)                                          # the visit is tomorrow 09:00
    _broker_cancel(L, s.viewing_id)
    assert rw.intent(s.rid, L)["cancelled_by"] == "broker", "control"
    card = client_row(rw, s.rid, L)
    assert card["phone"] == CONTACT, f"môi giới huỷ: số phải còn trên thẻ khách, đang là {card['phone']!r}"


def test_cb3_broker_cancel_keeps_the_telegram_handle(app, rw):
    """(1) kênh Telegram: tên Telegram ghi trong thẻ khách cũng còn sau khi môi giới huỷ."""
    s = stage(app, rw, channel="telegram", contact="@hoa_thue")
    assert confirm(app, s.rid, L, s.slots[0])[0] == 200
    assert holds_number(client_row(rw, s.rid, L), "@hoa_thue"), "control"
    rw.at(0, 12)
    _broker_cancel(L, rw.intent(s.rid, L)["viewing_id"])
    assert holds_number(client_row(rw, s.rid, L), "@hoa_thue"), "môi giới huỷ: tên Telegram phải còn trên thẻ"


def test_cb3_broker_cancel_renter_screen_says_broker_still_holds_number(app, rw):
    """(1) màn 'Ai có số của tôi' của khách nói thật: môi giới huỷ thì vẫn giữ số (held = true)."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    _broker_cancel(L, s.viewing_id)
    assert _held_on_renter_screen(app, s) is True, "môi giới huỷ vẫn giữ số: màn khách phải ghi held=true"


def test_cb3_renter_cancels_before_the_hour_takes_the_number(app, rw):
    """[GUARD] (3) khách tự huỷ trước giờ qua route thật: thẻ mất số, màn khách ghi held=false."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    assert rw.intent(s.rid, L)["cancelled_by"] == "renter", "control"
    assert not holds_number(client_row(rw, s.rid, L))
    assert _held_on_renter_screen(app, s) is False


def test_cb3_confirmed_visit_past_its_hour_keeps_number(app, rw):
    """[GUARD] (2) lịch đã xác nhận qua giờ, các job chạy: môi giới giữ số."""
    s = booked_at(app, rw)
    rw.at(1, 12)                                          # the 09:00 visit of day 1 is behind us
    rw.tick()
    rw.deliver()
    assert holds_number(client_row(rw, s.rid, L))


def test_cb3_broker_cancels_after_the_hour_keeps_number(app, rw):
    """[GUARD] (2) môi giới huỷ sau giờ xem: giữ số."""
    s = booked_at(app, rw)
    rw.at(1, 12)
    _broker_cancel(L, s.viewing_id)
    assert holds_number(client_row(rw, s.rid, L))


def test_cb3_renter_cancels_after_the_hour_keeps_number(app, rw):
    """[GUARD] (4) khách huỷ SAU giờ xem: không thu hồi."""
    s = booked_at(app, rw)
    rw.at(1, 12)
    cancel_visit(app, s)
    assert rw.intent(s.rid, L)["status"] == "cancelled", "control: the cancel went through"
    assert holds_number(client_row(rw, s.rid, L))


def test_cb3_unconfirmed_visit_never_gives_the_number(app, rw):
    """[GUARD] (5) lịch chưa xác nhận rồi bị từ chối: số chưa bao giờ mở, môi giới không có thẻ."""
    s = stage(app, rw, uids=(L,))
    status, body = decline(app, s.rid, L)
    assert status == 200, (status, body)
    assert rw.intent(s.rid, L)["contact_released_at"] is None
    assert rw.clients(L) == []
