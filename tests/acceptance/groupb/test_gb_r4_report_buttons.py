"""GROUPB item R4: a client's "đã cho thuê" report can be answered in one tap.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8):
  - POST /s/<token>/report (webapp/share.py:1053-1079) stores the report and
    db.share.create_listing_report (db/share.py:314-347) queues one
    "listing_report" outbox row per listing per Vietnam day;
  - the payload (db/share.py:294-311) has text_html
    "⚠️ <b>Khách báo cáo tin</b>\\n\\n🏠 <name>\\nLý do: <b><reason></b>" and
    button_text "Mở căn"; the poller (feat_match.py:835-848) sends it with that
    single web_app button. Probe on main: 1 message, buttons ['Mở căn'];
  - the existing status writers: listing_rules.change_listing_status
    (db/listing_rules.py:294) and listing_rules.refresh_listing
    (db/listing_rules.py:322), used by the listing detail buttons
    rented:/refresh: (feat_listings.py:502-538, bot.py:1475-1480).
Spec: _spec_groupb.md part 3; plan R4 (e2e-sim-plan-2026-10-25.md:165).
Owner question Q1 (the 21/10 decision text names only "nút mở căn"): these
tests encode option A (proposal) for reason "rented".
"""
from contextlib import closing
import time

import pytest

import db
from gb_harness import (OTHER, OWNER, XF, Harness, button_with, buttons,
                        labels, to_user)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    harness.lid = harness.listing(building_name="Toà Báo Sai")
    harness.lid2 = harness.listing(building_name="Toà Thứ Hai")
    harness.token = db.create_share_page(OWNER, [harness.lid, harness.lid2])
    # The public POST limiter (webapp/share.py:34-53) is per process: 3 posts
    # per 10 minutes per IP. Every test starts with an empty limiter.
    import sys
    for name in ("share", "webapp.share"):
        mod = sys.modules.get(name)
        if mod is not None and hasattr(mod, "_rate_hits"):
            mod._rate_hits.clear()
    yield harness
    harness.close()


def _report(h, reason="rented", lid=None):
    status, body = h.web("POST", f"/s/{h.token}/report",
                         {"listing_id": lid or h.lid, "reason": reason})
    assert status == 200, body
    return [e for e in to_user(h.flush_outbox()) if "Khách báo cáo tin" in (e.get("text") or "")]


def test_rented_report_offers_rented_and_still_available(h):
    notices = _report(h)
    assert len(notices) == 1
    names = labels(notices[0])
    assert button_with(notices[0], "Đã cho thuê") is not None, names
    assert button_with(notices[0], "Vẫn còn") is not None, names
    assert button_with(notices[0], "Mở căn") is not None, "keep the 21/10 'Mở căn' button"
    assert len(buttons(notices[0])) <= 6


def test_one_tap_rented_marks_the_listing_rented_and_offers_the_deal(h):
    notices = _report(h)
    rented = button_with(notices[0], "Đã cho thuê")
    assert rented is not None, labels(notices[0])
    out = h.tap(OWNER, rented.callback_data)
    assert db.get_listing(h.lid)["status"] == "rented", "R4: one tap did not mark the listing rented"
    # Owner decision DATALOSS Q3 (25/10): no second question, the result offers Ghi deal.
    result = to_user(out)
    assert result and button_with(result[-1], "Ghi giao dịch") is not None, [labels(e) for e in result]
    assert db.get_listing(h.lid2)["status"] == "submitted", "the other listing of the page changed"


def test_one_tap_still_available_confirms_the_listing_and_keeps_the_report(h):
    before = db.confirmed_ts(db.get_listing(h.lid))
    time.sleep(1.1)
    notices = _report(h)
    still = button_with(notices[0], "Vẫn còn")
    assert still is not None, labels(notices[0])
    h.tap(OWNER, still.callback_data)
    row = db.get_listing(h.lid)
    assert row["status"] == "submitted"
    assert db.confirmed_ts(row) > before, "R4: 'Vẫn còn' must confirm availability (refresh_listing)"
    import sqlite3
    with closing(sqlite3.connect(h.db_path)) as conn, conn:
        reviewed = conn.execute("SELECT reviewed FROM listing_reports WHERE listing_id = ?",
                                (h.lid,)).fetchall()
    assert reviewed == [(0,)], "the broker's answer must not clear the admin review queue"


def test_another_broker_cannot_use_the_report_buttons(h):
    notices = _report(h)
    rented = button_with(notices[0], "Đã cho thuê")
    still = button_with(notices[0], "Vẫn còn")
    assert rented is not None and still is not None, labels(notices[0])
    h.tap(OTHER, rented.callback_data)
    h.tap(OTHER, still.callback_data)
    assert db.get_listing(h.lid)["status"] == "submitted"


def test_bot_rented_tap_and_web_status_change_give_the_same_row(h):
    """Bot = mini app: the report button and PUT /api/listing/<id>/status use one rule."""
    notices = _report(h)
    rented = button_with(notices[0], "Đã cho thuê")
    assert rented is not None, labels(notices[0])
    h.tap(OWNER, rented.callback_data)
    status, _ = h.web("PUT", f"/api/listing/{h.lid2}/status", {"status": "rented"})
    assert status == 200
    a, b = db.get_listing(h.lid), db.get_listing(h.lid2)
    assert a["status"] == b["status"] == "rented", (a["status"], b["status"])


def test_second_report_same_listing_same_day_sends_nothing_more(h):
    """Control (green on main): one notice per listing per Vietnam day
    (db/share.py:322-338); a second listing still gets its own notice."""
    assert len(_report(h)) == 1
    assert _report(h, reason="price_wrong") == []
    assert len(_report(h, lid=h.lid2)) == 1


def test_wrong_price_report_gets_no_status_buttons(h):
    """Control for owner question Q1 option A: only a "rented" report gets the
    two status buttons; other reasons keep the 21/10 'Mở căn' only."""
    notices = _report(h, reason="price_wrong")
    assert len(notices) == 1
    assert button_with(notices[0], "Đã cho thuê") is None
    assert button_with(notices[0], "Mở căn") is not None
