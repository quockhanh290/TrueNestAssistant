"""DEALGAP spec sections 1-3: when `deal_gap` is raised, what it says, when it goes away.

RED on main (reason): no ops reader returns the signal `deal_gap`, so every scan leaves zero `deal_gap` alerts; the
"never raised" cases are paired with a positive control in the same test so they cannot pass by accident.
"""
from dealgap_harness import (BROKER, BROKER2, DAY, HOUR, OPS_BUTTONS, THREE, coded, g, ops_text)  # noqa: F401

VN_DAY = "19/11/2026"      # NOW - 3 days - 1 s = 19/11 00:29:59 in Viet Nam (18/11 in UTC and in Calgary)


def _one(g):
    rows = g.gaps()
    assert len(rows) == 1, f"deal_gap: expected one alert, got {rows}"
    return rows[0]


# ---------------------------------------------------------------- case 1: deposited, 3 days + 1 s, no deal

def test_deposited_three_days_ago_without_a_deal_raises_one_alert(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, text, buttons = g.raised()
    assert text == ops_text("Hoa", "deposited", g.label(lid), "Lan Anh", VN_DAY)
    assert "18/11" not in text, "the day the renter answered is a Viet Nam day"
    assert coded(buttons, row["id"], pair=(g.data(row)["request_id"], g.data(row)["broker_id"])) == OPS_BUTTONS
    data = g.data(row)
    assert (data.get("broker_id"), data.get("listing_id"), data.get("request_id")) == (BROKER, lid, r.rid)
    assert data.get("kind") == "deposited"
    assert len(g.alerts("deal_gap")) == 1


def test_the_remind_button_asks_before_it_sends(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, _, _ = g.raised()
    asked = g.press(row["id"], "remind")
    assert asked["kind"] == "confirm", asked
    assert coded(asked["buttons"], row["id"]) == [("Xác nhận", "remind.ok"), ("Hủy", "back")]
    assert g.notices() == [], "nothing reaches the broker before the admin confirms"


# ---------------------------------------------------------------- case 2: may_close (S9 debrief)

def test_may_close_three_days_ago_without_a_deal_raises_one_alert(g):
    lid = g.listing(BROKER2, building="Hiyori")
    r = g.renter("Tom", BROKER2, lid)
    g.debrief(r, "may_close", THREE + 1)
    row, text, buttons = g.raised()
    assert text == ops_text("Tom", "may_close", g.label(lid), "Minh", VN_DAY)
    assert coded(buttons, row["id"], pair=(g.data(row)["request_id"], g.data(row)["broker_id"])) == OPS_BUTTONS
    data = g.data(row)
    assert (data.get("broker_id"), data.get("listing_id"), data.get("kind")) == (BROKER2, lid, "may_close")


def test_liked_or_disliked_is_not_a_close(g):
    lid1, lid2, lid3 = g.listing(BROKER), g.listing(BROKER, building="Hiyori"), g.listing(BROKER, building="Azura")
    r1, r2, r3 = g.renter("A", BROKER, lid1), g.renter("B", BROKER, lid2), g.renter("C", BROKER, lid3)
    g.debrief(r1, "liked", 5 * DAY)
    g.debrief(r2, "disliked", 5 * DAY)
    g.debrief(r3, "may_close", 5 * DAY)          # control: the only home that must raise
    rows = g.gaps()
    assert [g.data(x).get("listing_id") for x in rows] == [lid3], rows


# ---------------------------------------------------------------- case 3: too early

def test_two_days_is_too_early_and_the_line_is_three_days(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", 2 * DAY)
    assert g.gaps() == []
    g.after(DAY - 1)                              # 3 days - 1 s
    assert g.gaps() == []
    g.after(2)                                    # 3 days + 1 s
    assert len(g.gaps()) == 1


# ---------------------------------------------------------------- case 4: a deal exists

def test_a_deal_by_the_broker_for_that_home_with_any_client_means_no_alert(g):
    lid, other = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r = g.renter("Hoa", BROKER, lid)
    r2 = g.renter("Lan", BROKER, other)
    g.answer(r, "deposited", 5 * DAY)
    g.answer(r2, "deposited", 5 * DAY)            # control
    g.deal(BROKER, lid, client_name="Một khách khác", age=DAY)
    rows = g.gaps()
    assert [g.data(x).get("listing_id") for x in rows] == [other], rows


def test_a_deal_recorded_after_the_alert_ends_it(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, _, _ = g.raised()
    g.after(HOUR)
    g.deal(BROKER, lid)
    g.scan()
    assert g.alert(row["id"])["status"] == "stale"
    assert g.open_gaps(scan=False) == []
    g.after(DAY)
    assert g.open_gaps() == [], "a recorded deal keeps the alert closed"


def test_an_old_deal_on_the_same_home_before_this_request_does_not_count(g):
    """A deal for the previous tenant (recorded before this renter's request existed) is not this renter's deal."""
    lid = g.listing(BROKER)
    g.deal(BROKER, lid, client_name="Khách năm ngoái", age=40 * DAY)
    r = g.renter("Hoa", BROKER, lid, age=10 * DAY)
    g.answer(r, "deposited", 5 * DAY)
    rows = g.gaps()
    assert [g.data(x).get("listing_id") for x in rows] == [lid], rows


def test_a_deal_for_another_home_of_the_same_broker_does_not_count(g):
    lid, other = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", 5 * DAY)
    g.deal(BROKER, other, age=DAY)
    assert [g.data(x).get("listing_id") for x in g.gaps()] == [lid]


# ---------------------------------------------------------------- case 5: the renter takes it back

def test_not_renting_after_deposited_means_no_alert(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r, c = g.renter("Hoa", BROKER, lid), g.renter("Lan", BROKER, ctl)
    g.answer(r, "deposited", 6 * DAY)
    g.answer(r, "not_renting", 5 * DAY)
    g.answer(c, "deposited", 6 * DAY)             # control
    assert [g.data(x).get("listing_id") for x in g.gaps()] == [ctl]


def test_not_renting_after_may_close_means_no_alert(g):
    lid, ctl = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r, c = g.renter("Hoa", BROKER, lid), g.renter("Lan", BROKER, ctl)
    g.debrief(r, "may_close", 6 * DAY)
    g.answer(r, "not_renting", 5 * DAY)
    g.debrief(c, "may_close", 6 * DAY)            # control
    assert [g.data(x).get("listing_id") for x in g.gaps()] == [ctl]


def test_not_renting_after_the_alert_ends_it(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", 4 * DAY)
    row, _, _ = g.raised()
    g.answer(r, "not_renting", 0)
    g.after(HOUR)
    g.scan()
    assert g.alert(row["id"])["status"] == "stale"


# ---------------------------------------------------------------- case 6: no repeats

def test_scanning_again_keeps_one_stable_key_and_sends_once(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, _, _ = g.raised()
    key = row["key"]
    assert key.startswith("deal_gap:") and r.rid in key and lid in key, key
    sent = len(g.sink.delivered)
    for step in (60, HOUR, DAY, 3 * DAY):         # the day count grows; the key must not
        g.after(step)
        rows = g.gaps()
        assert [x["key"] for x in rows] == [key], rows
    assert len(g.sink.delivered) == sent, "the same gap is not announced twice"


def test_deposited_and_may_close_for_the_same_home_is_one_alert(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.debrief(r, "may_close", 6 * DAY)
    g.answer(r, "deposited", 5 * DAY)
    rows = g.gaps()
    assert len(rows) == 1, rows
    assert g.data(rows[0]).get("kind") == "deposited", "the renter's latest word is the one reported"


def test_two_homes_of_one_request_are_two_alerts(g):
    lid1, lid2 = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r = g.renter("Hoa", BROKER, lid1)
    g.shortlist(r.rid, BROKER, lid2, at=g.t - 9 * DAY)
    g.answer(r, "deposited", 5 * DAY, lid=lid1)
    g.answer(r, "deposited", 5 * DAY, lid=lid2)
    rows = g.gaps()
    assert sorted(g.data(x).get("listing_id") for x in rows) == sorted([lid1, lid2])
    assert len({x["key"] for x in rows}) == 2


def test_after_a_reminder_the_same_gap_is_not_raised_again(g):
    lid = g.listing(BROKER)
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)
    row, _, _ = g.raised()
    assert g.do(row["id"], "remind")["kind"] == "done"
    # the outbox sender does not run in this test; without this the unsent notice ages into a queue_stuck alert
    g.sql("UPDATE outbox_notifications SET sent_at = created_at WHERE sent_at IS NULL")
    sent = len(g.sink.delivered)
    for _ in range(3):
        g.after(DAY)
        g.scan()
    assert [x["id"] for x in g.alerts("deal_gap")] == [row["id"]]
    assert len(g.sink.delivered) == sent
    assert len(g.notices()) == 1, "one reminder only"
