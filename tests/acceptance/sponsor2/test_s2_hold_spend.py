"""SPONSOR2 — tiền: giữ chỗ lúc gửi, trừ ĐÚNG MỘT LẦN khi chủ yêu cầu mở chi tiết căn, nhả (không trừ) khi hết 7 ngày /
yêu cầu đóng / khách tắt / căn gỡ / Quản trị tắt. Nguồn: docs/research/sponsored-credit-2026-12-07.md mục 10.1, 10.2,
10.4, 12 (thắng mục 2.3); sổ cái đợt 1 (db/sponsor_credit.py).

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
import sqlite3

import pytest

from sponsor2_harness import (B1, B2, DAY, HOUR, OTHER_TG, RENTER_TG, SON_TRA, rw,  # noqa: F401
                              sponsored_keys)


def _sent(rw, **kw):
    rid, mr, ids, lid = rw.ready(**kw)
    res = rw.send(B1, mr, lid)
    assert res.get("ok") is True, res
    return rid, mr, ids, lid, res


def _key(rw, rid):
    keys = sponsored_keys(rw.offers(rid))
    assert len(keys) == 1, keys
    return keys[0]


# ---- giữ chỗ lúc gửi ----------------------------------------------------------------------------------------------

def test_send_holds_one_credit_and_writes_nothing_to_the_ledger(rw):
    rid, mr, ids, lid, res = _sent(rw)
    holds = rw.holds(B1)
    assert len(holds) == 1 and holds[0]["status"] == "held" and holds[0]["listing_id"] == lid
    assert res.get("hold_id") == holds[0]["id"]
    assert rw.credit.total(B1) == 3 and rw.credit.available(B1) == 2, "available = total - held (10.2.1)"
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"], "no ledger row at send time (10.2.1)"


def test_available_zero_refuses_with_no_credit_even_when_total_is_one(rw):
    """10.4: số dư khả dụng 1, MG có 1 chỗ đang giữ → gửi thêm bị từ chối (SC7)."""
    rid, mr, ids, lid, _ = _sent(rw, credits=1)
    assert rw.credit.available(B1) == 0
    rid2, mr2 = rw.full_request(OTHER_TG)
    rw.opt_in(OTHER_TG, True)
    res = rw.send(B1, mr2, lid)
    assert res == {"ok": False, "reason": "no_credit"} or (res.get("ok") is False and res.get("reason") == "no_credit")
    assert len(rw.holds(B1)) == 1 and [r["kind"] for r in rw.ledger(B1)] == ["grant"]


def test_broker_without_any_credit_cannot_send(rw):
    rid, mr, ids, lid = rw.ready(credits=0)
    res = rw.send(B1, mr, lid)
    assert res.get("ok") is False and res.get("reason") == "no_credit", res
    assert rw.holds(B1) == [] and rw.ledger(B1) == []


# ---- trừ đúng một lần khi khách mở căn --------------------------------------------------------------------------

def test_listing_page_alone_never_spends(rw):
    rid, *_ = _sent(rw)
    for _ in range(3):
        rw.offers(rid)
    assert rw.holds(B1)[0]["status"] == "held"
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"]


def test_owner_opening_the_home_spends_exactly_once(rw):
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    body, code = rw.open_home(rid, key)
    assert code == 200, body
    assert body.get("sponsored") is True, "detail screen carries the Tài trợ label (SR1, ảnh 06)"
    hold = rw.holds(B1)[0]
    assert hold["status"] == "spent" and hold["settled_at"] is not None
    spends = [r for r in rw.ledger(B1) if r["kind"] == "spend"]
    assert len(spends) == 1 and spends[0]["delta"] == -1 and spends[0]["ref"] == "hold:%d" % hold["id"]
    for _ in range(3):
        assert rw.open_home(rid, key)[1] == 200
    assert len([r for r in rw.ledger(B1) if r["kind"] == "spend"]) == 1, "second open must not spend again"
    assert rw.credit.total(B1) == 2 and rw.credit.available(B1) == 2


def test_opened_home_stays_on_the_page_after_spending(rw):
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    rw.open_home(rid, key)
    assert sponsored_keys(rw.offers(rid)) == [key]


def test_a_stranger_gets_404_and_nothing_is_spent(rw):
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    body, code = rw.open_home(rid, key, tg=OTHER_TG)
    assert code == 404, body
    assert rw.holds(B1)[0]["status"] == "held"
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"]


def test_a_failed_ledger_write_never_breaks_the_renter_page_and_is_retried(rw, monkeypatch):
    """10.2.2: lỗi ghi thì vẫn trả căn, ghi lại lần sau."""
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    credit = rw.credit

    def boom(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    with monkeypatch.context() as m:      # undo only this patch, not the harness's DB_PATH/clock patches
        m.setattr(credit, "spend", boom)
        body, code = rw.open_home(rid, key)
        assert code == 200, body
        assert rw.holds(B1)[0]["status"] == "held"
    assert rw.open_home(rid, key)[1] == 200
    assert rw.holds(B1)[0]["status"] == "spent"
    assert len([r for r in rw.ledger(B1) if r["kind"] == "spend"]) == 1


# ---- nhả chỗ giữ: sổ cái không đổi -------------------------------------------------------------------------------

def _released(rw, reason_hint=None):
    hold = rw.holds(B1)[0]
    assert hold["status"] == "released", dict(hold)
    assert hold["settled_at"] is not None
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"], "release never touches the ledger (10.2.3)"
    assert rw.credit.available(B1) == rw.credit.total(B1) == 3
    return hold


def test_seven_days_without_opening_releases_and_the_job_is_idempotent(rw):
    rid, *_ = _sent(rw)
    rw.clock.advance(7 * DAY - HOUR)
    rw.release_due()
    assert rw.holds(B1)[0]["status"] == "held", "not before 7 days"
    rw.clock.advance(HOUR + 1)
    rw.release_due()
    _released(rw)
    before = [dict(r) for r in rw.holds()]
    rw.release_due()
    assert [dict(r) for r in rw.holds()] == before, "second run changes nothing"


def test_released_home_leaves_the_page_and_opening_it_spends_nothing(rw):
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    rw.clock.advance(7 * DAY + 1)
    rw.release_due()
    assert key not in sponsored_keys(rw.offers(rid))
    body, code = rw.open_home(rid, key)
    assert code == 404, (code, body)
    _released(rw)


def test_spent_hold_is_never_released_later(rw):
    rid, *_ = _sent(rw)
    rw.open_home(rid, _key(rw, rid))
    rw.clock.advance(8 * DAY)
    rw.release_due()
    assert rw.holds(B1)[0]["status"] == "spent"
    assert len([r for r in rw.ledger(B1) if r["kind"] == "spend"]) == 1


def test_renter_closing_the_request_releases(rw):
    from webapp import api_renter
    rid, *_ = _sent(rw)
    body, code = api_renter.post_close(RENTER_TG, rid, {}, now=rw.clock.t)
    assert code == 200, body
    rw.release_due()
    _released(rw)


def test_renter_turning_sponsored_off_releases_and_hides(rw):
    rid, *_ = _sent(rw)
    rw.opt_in(RENTER_TG, False)
    rw.release_due()
    _released(rw)
    assert sponsored_keys(rw.offers(rid)) == []


def test_listing_removed_before_the_renter_opens_releases(rw):
    rid, mr, ids, lid, _ = _sent(rw)
    rw.set_status(lid, "rented")
    rw.release_due()
    _released(rw)
    assert sponsored_keys(rw.offers(rid)) == []


def test_admin_switch_off_releases_every_held_slot(rw):
    rid, *_ = _sent(rw)
    rw.switch(False)
    rw.release_due()
    _released(rw)


def test_admin_switch_on_again_does_not_bring_back_released_homes(rw):
    rid, *_ = _sent(rw)
    key = _key(rw, rid)
    rw.switch(False)
    rw.release_due()
    rw.switch(True)
    rw.release_due()
    assert key not in sponsored_keys(rw.offers(rid))
    assert rw.holds(B1)[0]["status"] == "released"


# ---- sổ cái chỉ thêm dòng qua cả luồng ----------------------------------------------------------------------------

def test_full_flow_only_appends_ledger_rows(rw):
    rid, mr, ids, lid, _ = _sent(rw)
    first = [tuple(r) for r in rw.ledger()]
    rw.open_home(rid, _key(rw, rid))
    after_open = [tuple(r) for r in rw.ledger()]
    assert after_open[:len(first)] == first and len(after_open) == len(first) + 1
    rw.clock.advance(8 * DAY)
    rw.release_due()
    assert [tuple(r) for r in rw.ledger()] == after_open
    kinds = {r["kind"] for r in rw.ledger()}
    assert kinds <= {"grant", "topup", "spend", "adjust"}, "no 'refund' kind on the normal path (10.2.4)"
    con = sqlite3.connect(rw.path)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            con.execute("DELETE FROM sponsor_credit_ledger WHERE kind='spend'")
            con.commit()
    finally:
        con.close()


def test_two_sends_in_a_row_hold_once(rw):
    """UNIQUE(request_id, broker_id): hai bấm liền nhau không giữ hai lần."""
    rid, mr, ids, lid = rw.ready()
    a = rw.send(B1, mr, lid)
    b = rw.send(B1, mr, lid)
    assert a.get("ok") is True and b.get("ok") is False and b.get("reason") == "already_sent", (a, b)
    assert len(rw.holds(B1)) == 1 and rw.credit.available(B1) == 2
