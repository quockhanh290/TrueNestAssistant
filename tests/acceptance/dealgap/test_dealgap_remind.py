"""DEALGAP spec sections 4-6: the reminder to the broker, report-only, and no data of another broker.

RED on main (reason): no `deal_gap` alert is ever raised (no reader), so there is nothing to press; the broker bot's
_send_admin_action_notice also knows no "deal_new" button yet.
"""
from urllib.parse import parse_qs, urlparse

import pytest

from dealgap_harness import (APP_BUTTON, BROKER, BROKER2, DAY, THREE, WEBAPP, g, ops_text,  # noqa: F401
                             remind_text)

VN_DAY = "19/11/2026"


def _gap(g, broker=BROKER, name="Hoa", kind="deposited", building="Monarchy"):
    lid = g.listing(broker, building=building)
    r = g.renter(name, broker, lid)
    if kind == "deposited":
        g.answer(r, "deposited", THREE + 1)
    else:
        g.debrief(r, "may_close", THREE + 1)
    return r


def _row_for(g, lid):
    g.scan()
    rows = [x for x in g.alerts("deal_gap") if g.data(x).get("listing_id") == lid]
    assert len(rows) == 1, f"deal_gap for {lid}: {g.alerts('deal_gap')}"
    return rows[0]


def _untouched(g, lid):
    return (g.deals(), g.status(lid),
            g.sql("SELECT * FROM renter_deal_checks ORDER BY 1, 2"),
            g.sql("SELECT * FROM renter_debrief ORDER BY 1, 2"),
            g.sql("SELECT id, status FROM renter_requests ORDER BY id"))


# ---------------------------------------------------------------- case 7: the reminder

@pytest.mark.parametrize("broker,pronoun,kind", [(BROKER, "anh", "deposited"), (BROKER2, "chị", "may_close")],
                         ids=["anh-deposited", "chi-may-close"])
def test_remind_sends_one_message_with_the_app_button_and_creates_nothing(g, broker, pronoun, kind):
    r = _gap(g, broker, kind=kind)
    row = _row_for(g, r.lid)
    before = _untouched(g, r.lid)
    sentence = remind_text(pronoun, "Hoa", kind, g.label(r.lid), VN_DAY)
    asked = g.press(row["id"], "remind")
    assert sentence in asked["text"], "the question shows the very sentence that will be sent"
    done = g.press(row["id"], "remind.ok")
    assert done["kind"] == "done", done
    notices = g.notices()
    assert len(notices) == 1, notices
    n = notices[0]
    assert n["broker_id"] == broker
    assert n["text"] == sentence
    assert n.get("parse_mode") is None
    assert n.get("button") == "deal_new"
    assert n.get("listing_id") == r.lid
    # what the broker bot actually shows
    chat, text, buttons = g.app_buttons(n)
    assert (chat, text) == (broker, sentence)
    apps = [(label, url) for label, url in buttons if isinstance(url, str) and url.startswith("http")]
    assert len(apps) == 1, buttons
    label, url = apps[0]
    assert label == APP_BUTTON
    parsed = urlparse(url)
    assert url.startswith(WEBAPP) and parsed.path.endswith("/v3/deals/new"), url
    assert parse_qs(parsed.query).get("listing_id") == [r.lid], url
    # report only: no deal, no fee, no status, no renter record touched (owner 07/11)
    assert _untouched(g, r.lid) == before
    assert g.deals() == []


def test_the_app_button_needs_the_listing(g):
    """The new button value does not open arbitrary callbacks: a payload without listing_id gets no app button."""
    r = _gap(g)
    row = _row_for(g, r.lid)
    assert g.do(row["id"], "remind")["kind"] == "done"
    n = dict(g.notices()[0])
    n.pop("listing_id")
    _chat, _text, buttons = g.app_buttons(n)
    assert all("/deals/new" not in str(url) for _, url in buttons), buttons


def test_a_reminder_after_the_deal_was_recorded_is_refused(g):
    r = _gap(g)
    row = _row_for(g, r.lid)
    assert g.press(row["id"], "remind")["kind"] == "confirm"
    g.deal(BROKER, r.lid)
    g.after(5)
    res = g.press(row["id"], "remind.ok")
    assert res["kind"] != "done", res
    assert g.notices() == [], "no reminder once the deal exists"


# ---------------------------------------------------------------- case 8: no data of another broker

def test_each_broker_only_hears_about_his_own_home(g):
    a = _gap(g, BROKER, name="Hoa", building="Monarchy")
    b = _gap(g, BROKER2, name="Tom", building="Hiyori")
    row_a, row_b = _row_for(g, a.lid), _row_for(g, b.lid)
    assert g.data(row_a).get("broker_id") == BROKER and g.data(row_b).get("broker_id") == BROKER2
    assert g.do(row_a["id"], "remind")["kind"] == "done"
    assert g.do(row_b["id"], "remind")["kind"] == "done"
    by = {n["broker_id"]: n for n in g.notices()}
    assert set(by) == {BROKER, BROKER2}
    assert by[BROKER]["listing_id"] == a.lid and by[BROKER2]["listing_id"] == b.lid
    for mine, other, other_name in ((BROKER, b, "Tom"), (BROKER2, a, "Hoa")):
        text = by[mine]["text"]
        assert g.label(other.lid) not in text and other_name not in text, text
        assert other.lid not in text and other.rid not in text
        assert str(other.tg) not in text and str(a.tg) not in text and str(b.tg) not in text, "no renter id"
        assert "Lan Anh" not in text and "Minh" not in text


def test_the_admin_message_names_the_responsible_broker_only(g):
    a = _gap(g, BROKER, name="Hoa", building="Monarchy")
    _gap(g, BROKER2, name="Tom", building="Hiyori")
    g.scan()
    texts = [t for t, _ in g.sink.delivered if t.startswith("🤝")]
    want = ops_text("Hoa", "deposited", g.label(a.lid), "Lan Anh", VN_DAY)
    assert want in texts, texts
    assert "Minh" not in want and "Tom" not in want


def test_a_deal_by_another_broker_on_that_home_does_not_close_the_gap(g):
    """The broker who must record the deal is the one the renter dealt with; a stranger's deal is not his."""
    r = _gap(g, BROKER)
    g.deal(BROKER2, r.lid, client_name="Khách của Minh", age=DAY)
    row = _row_for(g, r.lid)
    assert g.data(row).get("broker_id") == BROKER


def test_a_home_the_renter_did_not_deal_with_this_broker_raises_nothing(g):
    """The renter answers about a home that is not in the broker's shortlist row for this request: no alert names
    a broker the renter never met."""
    lid = g.listing(BROKER)
    stranger_home = g.listing(BROKER2, building="Hiyori")
    r = g.renter("Hoa", BROKER, lid)
    g.answer(r, "deposited", THREE + 1)                       # control
    g.answer(r, "deposited", THREE + 1, lid=stranger_home)    # not shortlisted for this request
    rows = g.gaps()
    assert [g.data(x).get("listing_id") for x in rows] == [lid], rows
    assert all(g.data(x).get("broker_id") != BROKER2 for x in rows)
