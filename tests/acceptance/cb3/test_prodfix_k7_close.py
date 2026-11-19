"""PRODFIX 19/11 viec 8 (K7, RB-41a/41b, Khanh quyet 19/11): khach dong yeu cau / xoa ho so ->
lich xem chua toi gio thi huy, lich da qua giu lam lich su; dong "y dinh lien he" cua yeu cau don theo cung
luat dang don SDT/shortlist (xoa dong chua mo so; dong da mo so la bang chung phi, giu va da an danh);
moi moi gioi co lich bi huy nhan 1 tin "khach da dong nhu cau" (bot moi gioi, hang gui send_queue)."""
from cb3_harness import L, RENTER_TG, app, booked, prod, rw  # noqa: F401


def _to(bot, chat):
    return [c["text"] for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == chat]


def test_close_with_future_viewing_tells_the_broker_once_that_the_renter_closed(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.deliver()
    assert prod("renter.renter_rules").close_request_for(RENTER_TG, s.rid, rw.clock.t) == "closed"
    bot = rw.deliver(rw.bot())
    told = _to(bot, L)
    assert len(told) == 1, told
    assert "đã đóng nhu cầu" in told[0] and "hủy" in told[0], told
    assert rw.q("SELECT status FROM viewings WHERE id=?", s.viewing_id)[0]["status"] == "cancelled"


def test_profile_delete_with_future_viewing_same_single_message(app, rw):
    s = booked(app, rw, uids=(L,))
    rw.deliver()
    body, status = prod("renter.renter_profile").delete(RENTER_TG, rw.clock.t)
    assert status == 200, body
    told = _to(rw.deliver(rw.bot()), L)
    assert len(told) == 1 and "đã đóng nhu cầu" in told[0], told


def test_past_viewing_kept_and_unreleased_intents_cleaned(app, rw):
    s = booked(app, rw)                                # L chot lich, T chua (dong y dinh chua mo so)
    rw.deliver()
    rw.clock.t = s.slot + 3 * 3600                     # buoi xem da qua
    before = rw.q("SELECT broker_id,contact_released_at FROM renter_contact_intents WHERE request_id=?", s.rid)
    assert any(row["contact_released_at"] is None for row in before), ("khoi dau: can 1 dong chua mo so", before)
    assert any(row["contact_released_at"] is not None for row in before), ("khoi dau: can 1 dong da mo so", before)
    body, status = prod("renter.renter_profile").delete(RENTER_TG, rw.clock.t)
    assert status == 200, body
    assert rw.q("SELECT status FROM viewings WHERE id=?", s.viewing_id)[0]["status"] != "cancelled"
    left = rw.q("SELECT contact_released_at,confirmed_contact FROM renter_contact_intents WHERE request_id=?", s.rid)
    assert all(row["contact_released_at"] is not None and row["confirmed_contact"] is None for row in left), left
    assert len(left) == sum(1 for row in before if row["contact_released_at"] is not None)
