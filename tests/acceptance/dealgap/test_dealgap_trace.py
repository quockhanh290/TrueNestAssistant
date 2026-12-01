"""DEALGAP spec section 7: the second signal `deal_trace` ("theo dấu căn", owner 01/12/2026).

A home of a broker had a viewing with a TrueNest renter that the broker confirmed (renter_schedule.confirm: intent
'booked', contact released, viewing written). Within 30 days after the viewing time the home went to rented, deleted
or expired, and the broker has no deal for it -> report to the ops bot (remind + dismiss). Report only.

RED on main (reason): no ops reader returns `deal_trace`; every scan leaves zero such alerts. The "never raised"
cases each carry a positive control in the same test so they cannot pass by accident.
"""
from urllib.parse import parse_qs, urlparse

import pytest

from dealgap_harness import (APP_BUTTON, BROKER, BROKER2, DAY, HOUR, OPS_BUTTONS, THREE, TRACE, WEBAPP, coded,  # noqa: F401
                             flat, g, trace_remind, trace_text)

VIEWED = "16/11/2026"      # NOW - 6 days - 1 s, Viet Nam day
CHANGED = "21/11/2026"     # NOW - 1 day - 1 s, Viet Nam day


def _listings(g, rows):
    return sorted(g.data(x).get("listing_id") for x in rows)


# ---------------------------------------------------------------- (a) viewed, then gone after 5 days, no deal

@pytest.mark.parametrize("status", ["rented", "deleted", "expired"])
def test_viewed_then_gone_after_five_days_without_a_deal_raises_one_alert(g, status):
    lid = g.listing(BROKER)
    b = g.booked("Hoa", BROKER, lid, view_age=6 * DAY + 1)
    g.set_status(lid, status, DAY + 1)
    g.scan()
    rows = g.alerts(TRACE)
    assert len(rows) == 1, f"deal_trace: {rows}"
    row = rows[0]
    sent = [(t, bt) for t, bt in g.sink.delivered
            if any(str(d).startswith(f"act:{g.env}:{row['id']}:") for _, d in flat(bt))]
    assert len(sent) == 1, g.sink.delivered
    text, buttons = sent[0]
    assert text == trace_text(g.label(lid), "Lan Anh", status, CHANGED, 5, "Hoa", VIEWED)
    assert coded(buttons, row["id"], pair=(g.data(row)["request_id"], g.data(row)["broker_id"])) == OPS_BUTTONS
    data = g.data(row)
    assert (data.get("broker_id"), data.get("listing_id"), data.get("request_id")) == (BROKER, lid, b.rid)
    assert data.get("viewing_id") == b.viewing_id and data.get("status") == status


def test_a_fresh_change_waits_one_day_for_the_deal(g):
    """Proposed rule (spec 7.4, owner to confirm): a broker who marks rented and records the deal a few minutes
    later is not reported; the trace waits 24 h after the status change."""
    lid = g.listing(BROKER)
    g.booked("Hoa", BROKER, lid, view_age=6 * DAY)
    g.set_status(lid, "rented", HOUR)
    assert g.traces() == []
    g.after(DAY - HOUR + 1)
    assert len(g.traces()) == 1


# ---------------------------------------------------------------- (b) a deal exists

def test_a_deal_for_that_home_means_no_trace(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    b = g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.booked("Lan", BROKER, ctl, view_age=10 * DAY)
    import db
    with g.past(5 * DAY):                            # the deal flow itself moves the home to rented
        assert db.create_deal(BROKER, client_id=b.client_id, listing_id=lid, commission_vnd=8_000_000,
                              path=g.path)
    g.set_status(ctl, "rented", 5 * DAY)              # control
    assert _listings(g, g.traces()) == [ctl]


def test_a_deal_recorded_after_the_trace_ends_it(g):
    lid = g.listing(BROKER)
    g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.set_status(lid, "rented", 3 * DAY)
    rows = g.traces()
    assert len(rows) == 1, rows
    g.deal(BROKER, lid, client_name="Khách khác")
    g.after(HOUR)
    g.scan()
    assert g.alert(rows[0]["id"])["status"] == "stale"


# ---------------------------------------------------------------- (c) too late

def test_a_change_31_days_after_the_viewing_is_not_traced_and_30_is(g):
    late, edge = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    g.booked("Hoa", BROKER, late, view_age=33 * DAY)
    g.booked("Lan", BROKER, edge, view_age=32 * DAY)
    g.set_status(late, "rented", 2 * DAY)           # 31 days after the viewing
    g.set_status(edge, "rented", 2 * DAY)           # 30 days after the viewing: still inside
    assert _listings(g, g.traces()) == [edge]


def test_a_change_before_the_viewing_is_not_traced(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    g.booked("Hoa", BROKER, lid, view_age=2 * DAY)
    g.booked("Lan", BROKER, ctl, view_age=6 * DAY)
    g.set_status(lid, "rented", 3 * DAY)            # rented before the viewing time
    g.set_status(ctl, "rented", 3 * DAY)            # control
    assert _listings(g, g.traces()) == [ctl]


# ---------------------------------------------------------------- (d) the broker's own client

def test_the_brokers_own_client_is_not_traced(g):
    own, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    g.own_viewing(BROKER, own, view_age=6 * DAY)
    g.booked("Lan", BROKER, ctl, view_age=6 * DAY)
    g.set_status(own, "rented", 2 * DAY)
    g.set_status(ctl, "rented", 2 * DAY)            # control
    assert _listings(g, g.traces()) == [ctl]


# ---------------------------------------------------------------- (e) not confirmed / cancelled before the time

def test_an_unconfirmed_booking_is_not_traced(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    g.booked("Hoa", BROKER, lid, view_age=6 * DAY, confirm=False)
    g.booked("Lan", BROKER, ctl, view_age=6 * DAY)
    g.set_status(lid, "rented", 2 * DAY)
    g.set_status(ctl, "rented", 2 * DAY)            # control
    assert _listings(g, g.traces()) == [ctl]


def test_a_viewing_cancelled_before_its_time_is_not_traced(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    b = g.booked("Hoa", BROKER, lid, view_age=6 * DAY)
    g.booked("Lan", BROKER, ctl, view_age=6 * DAY)
    g.cancel_viewing(b, 7 * DAY)                    # one day before the viewing time
    g.set_status(lid, "rented", 2 * DAY)
    g.set_status(ctl, "rented", 2 * DAY)            # control
    assert _listings(g, g.traces()) == [ctl]


# ---------------------------------------------------------------- (f) one alert per (request, listing)

def test_when_both_hold_deal_gap_wins(g):
    """Spec 7.6: the renter's own word is the stronger evidence, so deal_gap is the one alert."""
    lid = g.listing(BROKER)
    b = g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.answer(b, "deposited", 5 * DAY)
    g.set_status(lid, "rented", 2 * DAY)
    assert g.both() == [("deal_gap", b.rid, lid)]


def test_a_trace_already_sent_is_not_doubled_by_a_later_deal_gap(g):
    lid = g.listing(BROKER)
    b = g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.set_status(lid, "rented", 3 * DAY)
    assert g.both() == [(TRACE, b.rid, lid)]
    g.answer(b, "deposited", 0)
    g.after(THREE + 1)
    assert g.both() == [(TRACE, b.rid, lid)], "the same home and renter is reported once"


def test_a_deal_gap_already_sent_is_not_doubled_by_a_later_trace(g):
    lid = g.listing(BROKER)
    b = g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.answer(b, "deposited", 5 * DAY)
    assert g.both() == [("deal_gap", b.rid, lid)]
    g.set_status(lid, "rented", 0)
    g.after(DAY + 1)
    assert g.both() == [("deal_gap", b.rid, lid)]


# ---------------------------------------------------------------- (g) stable key, no repeats

def test_the_trace_key_is_stable_and_sent_once(g):
    lid = g.listing(BROKER)
    b = g.booked("Hoa", BROKER, lid, view_age=10 * DAY)
    g.set_status(lid, "rented", 3 * DAY)
    rows = g.traces()
    assert len(rows) == 1, rows
    key = rows[0]["key"]
    assert key.startswith("deal_trace:") and b.rid in key and lid in key, key
    sent = len(g.sink.delivered)
    for step in (60, HOUR, DAY, 5 * DAY):
        g.after(step)
        assert [x["key"] for x in g.traces()] == [key]
    assert len(g.sink.delivered) == sent


# ---------------------------------------------------------------- reminder + report only

@pytest.mark.parametrize("broker,pronoun,name", [(BROKER, "anh", "Lan Anh"), (BROKER2, "chị", "Minh")],
                         ids=["anh", "chi"])
def test_trace_remind_sends_the_app_button_with_the_client_and_creates_nothing(g, broker, pronoun, name):
    lid = g.listing(broker)
    b = g.booked("Hoa", broker, lid, view_age=6 * DAY + 1)
    g.set_status(lid, "rented", DAY + 1)
    rows = g.traces()
    assert len(rows) == 1, rows
    deals_before, status_before = g.deals(), g.status(lid)
    sentence = trace_remind(pronoun, g.label(lid), "rented", VIEWED, "Hoa")
    assert sentence in g.press(rows[0]["id"], "remind")["text"]
    assert g.press(rows[0]["id"], "remind.ok")["kind"] == "done"
    notices = g.notices()
    assert len(notices) == 1, notices
    n = notices[0]
    assert (n["broker_id"], n["text"], n.get("button"), n.get("listing_id")) == (broker, sentence, "deal_new", lid)
    assert n.get("client_id") == b.client_id, "the broker's card of this renter, not the renter-client:... card"
    assert not str(n.get("client_id")).startswith("renter-client:")
    chat, text, buttons = g.app_buttons(n)
    apps = [(label, url) for label, url in buttons if isinstance(url, str) and url.startswith("http")]
    assert (chat, text) == (broker, sentence) and len(apps) == 1, buttons
    label, url = apps[0]
    q = parse_qs(urlparse(url).query)
    assert label == APP_BUTTON and url.startswith(WEBAPP) and urlparse(url).path.endswith("/v3/deals/new"), url
    assert q.get("listing_id") == [lid] and q.get("client_id") == [b.client_id], url
    assert (g.deals(), g.status(lid)) == (deals_before, status_before), "report only"
