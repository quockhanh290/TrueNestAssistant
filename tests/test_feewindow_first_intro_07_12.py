"""FEEWINDOW 07/12 (Khanh): the fee window counts from the FIRST introduction of the renter-broker pair.

Điều khoản (db/broker_terms.py:285): «Ngày giới thiệu là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho
<<pn>>», and the deal owes a fee only «trong vòng {win} ngày kể từ Ngày giới thiệu» (db/broker_terms.py:288).
Before: db/deal_source.released_intents filtered on each intent's own contact_released_at, so a renter who came back
with a new request re-opened the window. Real path: write_core.record_deal -> db.deals.create_deal -> fee_terms.
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

from deal30_harness import h, truenest_renter, record, fee_on, OWNER, RENTER_TG  # noqa: E402,F401

DAY = 86400


def _setup(h, first_days_ago, second_days_ago):
    fee_on()
    lid = h.listing()
    now = time.time()
    first = truenest_renter(h, [lid], released_at=now - first_days_ago * DAY)
    second = truenest_renter(h, [lid], released_at=now - second_days_ago * DAY)
    return lid, first, second


def test_reintroduction_does_not_reopen_an_expired_window(h):
    # window 90 days (db/settings.py:92 default); first introduction 100 days ago, the same renter again 3 days ago
    lid, _first, second = _setup(h, 100, 3)
    _, deal = record(h, client_id=second["client_id"], listing_id=lid)
    assert deal["source"] == "own"                    # db/deal_source.py fee_terms: no link -> "own"
    assert deal["fee_reason"] == "own_client"
    assert int(deal["fee_vnd"] or 0) == 0


def test_reintroduction_inside_the_window_still_counts(h):
    lid, _first, second = _setup(h, 10, 3)
    _, deal = record(h, client_id=second["client_id"], listing_id=lid)
    assert deal["source"] == "truenest"
    assert deal["renter_request_id"] == second["request_id"]
    assert deal["fee_reason"] == "charged"


def test_another_renter_is_its_own_pair(h):
    from db import deal_source
    fee_on()
    lid = h.listing()
    now = time.time()
    truenest_renter(h, [lid], released_at=now - 100 * DAY)                  # RENTER_TG, long ago
    other = truenest_renter(h, [lid], released_at=now - 3 * DAY, tg=RENTER_TG + 1, name="Lan Renter")
    got = deal_source.released_intents(OWNER)
    assert [r["request_id"] for r in got] == [other["request_id"]]
    assert abs(got[0]["first_released_at"] - (now - 3 * DAY)) < 1


def test_rented_question_candidates_use_the_first_introduction(h):
    from db import deal_outcome
    lid, _first, _second = _setup(h, 100, 3)
    assert deal_outcome.rented_by_candidates(OWNER, lid) == []
