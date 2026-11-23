"""Rule K (owner 22/11): /kho and the client bot stock have ONE gate. It replaces spec kho 5/11 section 2 and the
"incomplete, under 50 points" group. Only the stock changes: proposals and the brokers' own matching do not.
"""
import pytest

from khorule_renter_harness import (  # noqa: F401
    INCOMPLETE, L, LOW, M, RENTER_TG, T, THIRD, age_ask, aged, app, ask, ban, hold, kho, no_ops_send, offered, pair,
    prod, put, rw, stock_ok,
)
from khorule_renter_harness import OFFERS, only_photos, responses, sql

OUT = ["never_asked", "four_photos", "incomplete", "low_score", "uncertain", "pending_info", "rented", "banned", "hidden", "held"]


def shut(rw, lid, broker, how):
    if how == "banned":
        ban(rw, broker)
    elif how == "hidden":
        age_ask(rw, lid)
    elif how == "never_asked":
        aged(rw, lid, 25)                                    # decision 13: no question row at all
    elif how == "held":
        hold(rw, lid)
    elif how == "four_photos":
        only_photos(rw, lid, ["four-%d" % i for i in range(4)])
    elif how == "incomplete":
        sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.furnishing', NULL) WHERE id=?", (lid,))
    elif how == "low_score":
        sql(rw, "UPDATE tg_listings SET parsed=json_remove(parsed, %s) WHERE id=?"
            % ", ".join("'$.%s'" % key for key in LOW), (lid,))
        from db import listing_rules
        assert listing_rules.listing_quality(rw.db.get_listing(lid)) <= 65, "fixture"
    else:
        sql(rw, "UPDATE tg_listings SET status=? WHERE id=?", (how, lid))


def both(app, rw, rid):
    """(prices on /kho, prices in the client bot stock)."""
    return sorted(e["price_vnd"] for e in kho(rw)), sorted(i["price_vnd"] for i in stock_ok(app, rid)["items"])


@pytest.mark.parametrize("how", OUT)
def test_k_what_the_kho_refuses_is_not_in_the_bot_stock(app, rw, how):
    put(rw, L, 12 * M)
    shut(rw, put(rw, T, 11 * M), T, how)
    assert both(app, rw, rw.request()) == ([12 * M], [12 * M])


@pytest.mark.parametrize("how", ["incomplete", "low_score"])
def test_k_a_bare_copy_with_a_complete_twin_sets_the_price_in_both(app, rw, how):
    _, cheap = pair(rw)
    shut(rw, cheap, T, how)
    assert both(app, rw, rw.request()) == ([11 * M], [11 * M])


@pytest.mark.parametrize("how", ["uncertain", "rented", "banned", "hidden"])
@pytest.mark.parametrize("bare", [None, INCOMPLETE], ids=["complete", "incomplete"])
def test_k_a_copy_that_is_not_available_never_sets_the_price_in_either(app, rw, how, bare):
    _, cheap = pair(rw, low_over=bare)
    shut(rw, cheap, T, how)
    assert both(app, rw, rw.request()) == ([12 * M], [12 * M])


def test_k_a_held_home_leaves_both(app, rw):
    dear, cheap = pair(rw)
    put(rw, THIRD, 10 * M)
    hold(rw, dear, cheap)
    assert both(app, rw, rw.request()) == ([10 * M], [10 * M])


def test_k_only_bare_copies_mean_no_home_in_either(app, rw):
    pair(rw, low_over=INCOMPLETE, high_over=INCOMPLETE)
    put(rw, THIRD, 10 * M)
    assert both(app, rw, rw.request()) == ([10 * M], [10 * M])


@pytest.mark.parametrize("days", [15, 17, 18])
def test_k_asked_but_not_hidden_stays_in_both(app, rw, days):
    age_ask(rw, put(rw, T, 11 * M), days=days, hidden=False)
    assert both(app, rw, rw.request()) == ([11 * M], [11 * M])


def test_k_the_age_job_hides_in_both_five_days_after_the_question(app, rw, monkeypatch):
    import time
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    aged(rw, lid, 14.01)
    from db import kho_age
    now = time.time()

    def job(at):
        # the CB3 world patches every _now with a clock that takes no argument; kho_age._now takes the moment
        monkeypatch.setattr(kho_age, "_now", lambda value=None: time.time() if value is None else value)
        kho_age.tick(rw.path, at)

    job(now)
    assert both(app, rw, rid) == ([11 * M, 12 * M], [11 * M, 12 * M]), "asked is not hidden"
    job(now + 2 * 86400)
    assert both(app, rw, rid) == ([11 * M, 12 * M], [11 * M, 12 * M]), "reminded is not hidden"
    aged(rw, lid, 19.01)
    job(now + 5 * 86400)
    assert both(app, rw, rid) == ([12 * M], [12 * M])


def test_k_a_confirmation_brings_it_back_to_both_at_once(app, rw):
    lid = put(rw, T, 11 * M)
    age_ask(rw, lid)
    rid = rw.request()
    assert both(app, rw, rid) == ([], [])
    rw.bind()
    rw.db.touch_listing(lid)
    assert both(app, rw, rid) == ([11 * M], [11 * M]), "no job in between"


def test_k_the_request_filters_inside_the_kho_set(app, rw):
    put(rw, L, 12 * M)
    put(rw, T, 25 * M)
    put(rw, THIRD, 11 * M, district="Thanh Khê", bedrooms=3)
    assert both(app, rw, rw.request()) == ([11 * M, 12 * M, 25 * M], [12 * M])


def test_k_no_incomplete_group_and_the_price_alone_orders_the_rows(app, rw):
    pair(rw, low=13 * M, high=14 * M, low_over=LOW)
    put(rw, THIRD, 13.5 * M)
    items = stock_ok(app, rw.request())["items"]
    assert [i["price_vnd"] for i in items] == [13 * M, 13.5 * M]
    assert not any(i.get("incomplete") for i in items)


def test_k_the_two_hour_message_counts_only_the_gate(app, rw):
    put(rw, T, 11 * M, **INCOMPLETE)
    rw.request()
    row = prod("db.renter").get_active_request(RENTER_TG)
    assert not prod("renter.renter_stock").has_stock(row)


def test_k_the_two_hour_message_sees_a_home_of_the_gate(app, rw):
    put(rw, T, 11 * M)
    rw.request()
    row = prod("db.renter").get_active_request(RENTER_TG)
    assert prod("renter.renter_stock").has_stock(row)


@pytest.mark.parametrize("how", ["incomplete", "four_photos", "never_asked"])
def test_k_ask_refuses_a_home_that_left_the_gate(app, rw, how):
    lid = put(rw, T, 11 * M)
    rid = rw.request()
    [item] = stock_ok(app, rid)["items"]
    shut(rw, lid, T, how)
    assert ask(app, rid, [item["key"]])[0] == 404
    assert responses(rw, rw.mr_of(rid)) == {}


@pytest.mark.parametrize("how", ["incomplete", "low_score", "four_photos", "hidden"])
def test_k_unchanged_a_broker_may_still_propose_outside_the_gate(app, rw, how):
    lid = put(rw, T, 11 * M)
    rid = rw.request()
    rw.offer(T, rw.mr_of(rid), [lid])
    shut(rw, lid, T, how)
    if how == "hidden":
        status, _ = app.call("GET", OFFERS + rid, uid=RENTER_TG)
        assert status == 200                                  # what offers does with an old copy is not changed here
    else:
        assert [h["price_vnd"] for h in offered(app, rid)] == [11 * M]


@pytest.mark.parametrize("how", ["incomplete", "low_score", "four_photos", "hidden"])
def test_k_unchanged_a_shortlisted_home_stays_pinned_on_offers(app, rw, how):
    lid = put(rw, T, 11 * M)
    rid = rw.request()
    rw.offer(T, rw.mr_of(rid), [lid])
    [seen] = offered(app, rid)
    assert app.call("POST", OFFERS + rid + "/shortlist", uid=RENTER_TG, body={"keys": [seen["key"]]})[0] == 200
    shut(rw, lid, T, how)
    assert [h["key"] for h in offered(app, rid)] == [seen["key"]]


def test_k_unchanged_the_brokers_own_matching_has_no_kho_gate(app, rw):
    bare = put(rw, T, 11 * M, **INCOMPLETE)
    old = put(rw, T, 12 * M)
    aged(rw, old, 61)                                        # matching's own window is 60 days
    rid = rw.request()
    rw.bind()
    match = prod("db.match")
    got = match.request_matching_listings(match.get_match_request(rw.mr_of(rid)), responder_broker_id=T, limit=None)
    assert [i["listing"]["id"] for i in got["items"]] == [bare], "still no quality gate, still no stale copy"


@pytest.mark.parametrize("count,shown", [(4, False), (5, True)])
def test_l_five_photos_is_the_bar_in_both(app, rw, count, shown):
    put(rw, L, 12 * M)
    only_photos(rw, put(rw, T, 11 * M), ["bar-%d" % i for i in range(count)])
    expected = [11 * M, 12 * M] if shown else [12 * M]
    assert both(app, rw, rw.request()) == (expected, expected)


@pytest.mark.parametrize("own,shown", [(1, False), (2, True)])
def test_l_the_merged_card_is_counted_in_both(app, rw, own, shown):
    dear, cheap = pair(rw)
    only_photos(rw, dear, ["pair-1", "pair-2"] + ["dear-%d" % i for i in range(own)])
    only_photos(rw, cheap, ["pair-1", "pair-2", "cheap-0"])
    expected = [11 * M] if shown else []
    assert both(app, rw, rw.request()) == (expected, expected)


def test_l_the_two_hour_message_does_not_count_a_home_under_five_photos(app, rw):
    only_photos(rw, put(rw, T, 11 * M), ["few-%d" % i for i in range(4)])
    rw.request()
    row = prod("db.renter").get_active_request(RENTER_TG)
    assert not prod("renter.renter_stock").has_stock(row)


@pytest.mark.parametrize("job_ran", [True, False], ids=["job_ran", "job_stopped"])
def test_k_decision_13_no_reminder_still_hides_in_both_and_a_confirmation_restores(app, rw, monkeypatch, job_ran):
    """Asked at day 14, silent for 19, the reminder never went out."""
    import time
    from db import kho_age, notify
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    age_ask(rw, lid, days=19.2, hidden=False)
    if job_ran:
        def broken(*_a, **_k):
            raise RuntimeError("the reminder cannot be sent")
        monkeypatch.setattr(notify, "queue_notification", broken)
        monkeypatch.setattr(kho_age, "_now", lambda value=None: time.time() if value is None else value)
        try:
            kho_age.tick(rw.path, time.time())
        except RuntimeError as error:
            raise AssertionError("a reminder that fails must not stop the age job: %s" % error)
    assert both(app, rw, rid) == ([12 * M], [12 * M])
    rw.bind()
    rw.db.touch_listing(lid)
    assert both(app, rw, rid) == ([11 * M, 12 * M], [11 * M, 12 * M])


# ---- decision 13 in full: hidden from REFRESH_AFTER_DAYS + 5 since the confirmation, asked or not (spec 2.K)

def asks(rw):
    import sqlite3
    from contextlib import closing
    from db import kho_age
    with closing(sqlite3.connect(rw.path)) as conn:
        kho_age.migrate(conn)
        return {row[0]: row[1:] for row in conn.execute(
            "SELECT listing_id, asked_at, reminded_at FROM kho_age_asks WHERE closed_at IS NULL")}


@pytest.mark.parametrize("days,shown", [(18, True), (18.99, True), (19, False), (19.01, False), (25, False)])
def test_k_never_asked_is_hidden_from_day_19_in_both(app, rw, days, shown):
    """The bot was broken: no question row and no job. The age alone decides, at read time."""
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    aged(rw, lid, days)
    assert asks(rw) == {}, "fixture: never asked"
    back = [11 * M, 12 * M]
    expected = back if shown else [12 * M]
    assert both(app, rw, rid) == (expected, expected)
    rw.bind()
    rw.db.touch_listing(lid)
    assert both(app, rw, rid) == (back, back), "a confirmation restores at once, no job"


def test_k_asked_late_gets_no_extra_time_in_both(app, rw):
    """Silent for 25 days, asked only yesterday."""
    import time
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    age_ask(rw, lid, days=25, hidden=False)
    yesterday = time.time() - 86400
    sql(rw, "UPDATE kho_age_asks SET asked_at=? WHERE listing_id=?", (yesterday, lid))
    assert asks(rw)[lid] == (yesterday, None), "fixture: asked yesterday, not reminded"
    assert both(app, rw, rid) == ([12 * M], [12 * M])
    rw.bind()
    rw.db.touch_listing(lid)
    assert both(app, rw, rid) == ([11 * M, 12 * M], [11 * M, 12 * M])


@pytest.mark.parametrize("confirmed", [True, False], ids=["confirmed", "no_confirmed_at"])
def test_k_a_price_edit_gives_no_extra_time_in_both(app, rw, confirmed):
    """Decision 9: only a confirmation restarts the clock. A row without confirmed_at counts from created_at."""
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    aged(rw, lid, 25)
    if not confirmed:
        sql(rw, "UPDATE tg_listings SET confirmed_at=NULL WHERE id=?", (lid,))
    rw.bind()
    assert rw.db.update_listing_field(lid, "price_vnd", int(10.5 * M)), "fixture: the edit was saved"
    assert both(app, rw, rid) == ([12 * M], [12 * M])


def test_k_the_limit_follows_the_shared_refresh_window(app, rw, monkeypatch):
    from db import today
    monkeypatch.setattr(today, "REFRESH_AFTER_DAYS", 10)
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    aged(rw, lid, 15.01)
    assert both(app, rw, rid) == ([12 * M], [12 * M])


def test_k_never_asked_is_still_asked_while_hidden(app, rw, monkeypatch):
    """Hidden must not mean forgotten: the broker still gets the question that lets him bring it back."""
    import time
    from db import kho_age
    lid = put(rw, T, 11 * M)
    put(rw, L, 12 * M)
    rid = rw.request()
    aged(rw, lid, 25)
    now = time.time()
    monkeypatch.setattr(kho_age, "_now", lambda value=None: time.time() if value is None else value)
    kho_age.tick(rw.path, now)
    assert list(asks(rw)) == [lid], "asked"
    assert both(app, rw, rid) == ([12 * M], [12 * M]), "the late question gives no extra time"


@pytest.mark.parametrize("web,shown", [(4, False), (5, True)])
def test_l_only_a_photo_with_a_web_url_counts_in_both(app, rw, web, shown):
    import json
    lid = put(rw, T, 11 * M)
    only_photos(rw, lid, ["seen-%d" % i for i in range(web)])
    kept = json.loads(rw.q("SELECT photos FROM tg_listings WHERE id=?", lid)[0]["photos"])
    kept += [{"id": "unseen%d" % i, "telegram_file_id": "file%d" % i} for i in range(3)]
    sql(rw, "UPDATE tg_listings SET photos=? WHERE id=?", (json.dumps(kept), lid))
    put(rw, THIRD, 10 * M)
    want = [10 * M, 11 * M] if shown else [10 * M]
    assert both(app, rw, rw.request()) == (want, want)
