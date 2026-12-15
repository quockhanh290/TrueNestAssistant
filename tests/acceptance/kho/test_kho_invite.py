"""KHOINVITE (Khanh 09/12): the bot suggests the TrueNest stock ONCE per request, and the mini app shows the stock only
from that moment on. Milestone 1: 30 minutes after the request with fewer than 3 homes offered. Milestone 2: 3 or more
homes offered, but after 24 hours no viewing confirmed. The three numbers are Quản trị settings.

Time is faked (rw.clock.t). Offers = renter_offers.offer_stats()["count"]; viewing confirmed = a renter_contact_intents
row with status 'booked' and a slot_at (see renter_notify._plan_stock_invite)."""
import json
import sqlite3
from contextlib import closing

import pytest

from kho_harness import (H, L, M, RENTER_TG, T, T0, app, buttons, good, market, stock_ok, walk_dicts)  # noqa: F401
from cb3_harness import Cb3World  # noqa: E402

MIN = 60
HOUR = 3600


def web_urls(call):
    return [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]



@pytest.fixture
def rw(monkeypatch, tmp_path):
    """The plain world: here the stock is hidden until the bot has suggested it."""
    return Cb3World(monkeypatch, str(tmp_path / "cb3.db"), stock_open=False)


def world(rw, monkeypatch, tmp_path, offers=0):
    """A request with stock homes; `offers` of them are also offered by their brokers."""
    rid, created, _ids, _mr = world_ids(rw, monkeypatch, tmp_path, offers)
    return rid, created


def world_ids(rw, monkeypatch, tmp_path, offers=0):
    market(monkeypatch, tmp_path, present=False)
    ids = [good(rw, uid, 11_000_000 + n * 100_000) for n, uid in enumerate((L, T, M, H))]
    rid = rw.request()
    rw.tick()                                           # flush "request saved"
    mr = rw.mr_of(rid)
    for uid, lid in list(zip((L, T, M, H), ids))[:offers]:
        rw.offer(uid, mr, [lid])
    created = rw.q("SELECT created_at c FROM renter_requests WHERE id=?", rid)[0]["c"]
    return rid, created, ids, mr


def invites(rw, rid):
    return rw.notices(rid, "notice:no_offer")


def kho_rows(app):
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG)
    assert status == 200, status
    return [d for d in walk_dicts(body) if d.get("kind") == "kho" and d.get("path")]


def request_card(app, rid):
    status, body = app.call("GET", "/api/renter/request/" + rid, uid=RENTER_TG)
    assert status == 200, status
    return body["stock"]


def put(monkeypatch, key, value):
    from core import config
    from db import settings
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == 1)
    settings._cache.clear()
    settings.set(key, value, 1)
    settings._cache.clear()


def book(rw, rid, at):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at,slot_at)"
                     " VALUES (?,?,?,?,?)", (rid, L, "booked", at, at + 3 * HOUR))
        conn.commit()


def test_milestone_1_sends_at_30_minutes_with_the_stock_button(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 30 * MIN - 1
    rw.plan()
    assert invites(rw, rid) == [], "not before the first milestone"
    rw.clock.t = created + 30 * MIN
    bot = rw.tick()
    calls = rw.told_calls(bot)
    assert len(calls) == 1 and any("/kho/" + rid in u for u in web_urls(calls[0])), web_urls(calls[0])
    row = invites(rw, rid)[0]
    assert json.loads(row["payload"])["stage"] == 1 and row["sent_at"] is not None
    assert [r["ref"] for r in rw.log(rid, "notice:no_offer")] == ["1"], "the moment is recorded"


def test_three_offers_means_no_message_at_milestone_1(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=3)
    rw.clock.t = created + 30 * MIN + 5
    rw.plan()
    assert invites(rw, rid) == []
    rw.clock.t = created + 24 * HOUR - 60
    rw.plan()
    assert invites(rw, rid) == [], "and not before 24 hours either"


def test_two_offers_is_still_milestone_1(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=2)
    rw.clock.t = created + 30 * MIN + 5
    rw.plan()
    assert [json.loads(r["payload"])["stage"] for r in invites(rw, rid)] == [1]


def test_milestone_2_sends_after_24_hours_without_a_confirmed_viewing(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=3)
    rw.clock.t = created + 24 * HOUR
    bot = rw.tick()
    # the "new homes" message due at the same moment goes first or second (ten minute gap between the two), never both at once
    rw.clock.t += 11 * MIN
    rw.tick(bot)
    assert [json.loads(r["payload"])["stage"] for r in invites(rw, rid)] == [2]
    texts = [c["text"] for c in rw.told_calls(bot) if any("/kho/" in u for u in web_urls(c))]
    assert len(texts) == 1


def test_milestone_2_stays_silent_when_a_viewing_is_confirmed(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=3)
    book(rw, rid, created + 5 * HOUR)
    rw.clock.t = created + 25 * HOUR
    rw.plan()
    assert invites(rw, rid) == []


def test_a_request_gets_one_suggestion_only(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 30 * MIN
    bot = rw.tick()
    for hours in (1, 5, 25, 72):
        rw.clock.t = created + hours * HOUR
        rw.tick(bot)
    assert len(invites(rw, rid)) == 1
    assert len([c for c in rw.told_calls(bot) if any("/kho/" in u for u in web_urls(c))]) == 1


def test_an_old_two_hour_message_counts_as_the_suggestion(app, rw, monkeypatch, tmp_path):
    """A request that already had the old 120 minute message (payload {}) gets no second one and sees the stock."""
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                     (rid, "notice:no_offer", "1", created + 7200))
        conn.execute("INSERT INTO renter_message_queue(id,renter_telegram_id,request_id,kind,payload,created_at,sent_at)"
                     " VALUES ('rmq:old',?,?,?,'{}',?,?)", (RENTER_TG, rid, "notice:no_offer", created + 7200, created + 7300))
        conn.commit()
    rw.clock.t = created + 30 * HOUR
    rw.plan()
    assert len(invites(rw, rid)) == 1
    assert request_card(app, rid) is not None


def test_stock_is_hidden_until_the_bot_has_suggested_it(app, rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    assert request_card(app, rid) is None, "Request screen: no «N homes» row yet"
    assert kho_rows(app) == [], "hub: no stock row and no Today line yet"
    assert stock_ok(app, rid)["items"] == [], "opening /kho/:id by hand: the empty state"
    rw.clock.t = created + 30 * MIN
    rw.tick()
    card = request_card(app, rid)
    assert card and card["count"] >= 1 and card["path"] == "/kho/" + rid
    assert kho_rows(app), "hub shows the stock row now"
    assert len(stock_ok(app, rid)["items"]) >= 1


def test_a_waiting_message_keeps_the_stock_hidden_and_a_blocked_bot_opens_it(app, rw, monkeypatch, tmp_path):
    """Same moment for the bot message and the app. Queued (quiet hours / retry) = still hidden. The renter blocked the
    bot = the message cannot arrive, so the stock opens anyway and the reason is kept on the queue row."""
    from telegram.error import Forbidden
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 30 * MIN
    rw.plan()
    assert len(invites(rw, rid)) == 1 and invites(rw, rid)[0]["sent_at"] is None
    assert request_card(app, rid) is None, "planned but not sent: not open yet"
    bot = rw.bot()
    bot.fail_for[RENTER_TG] = Forbidden("blocked")
    rw.tick(bot)
    row = invites(rw, rid)[0]
    assert row["failed_at"] is not None and row["sent_at"] is None
    assert json.loads(row["payload"])["fail_reason"] == "Forbidden"
    assert request_card(app, rid) is not None, "the stock opens even though the message failed"


def test_no_stock_no_message_and_nothing_opens(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, present=False)
    good(rw, L, 25_000_000)                         # over budget: nothing matches
    rid = rw.request()
    rw.tick()
    rw.clock.t = rw.clock.t + 3 * HOUR
    rw.plan()
    assert invites(rw, rid) == [] and request_card(app, rid) is None


def test_settings_from_quan_tri_change_the_milestones(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=2)
    put(monkeypatch, "RENTER_STOCK_INVITE_MIN_OFFERS", 2)
    rw.clock.t = created + 30 * MIN + 5
    rw.plan()
    assert invites(rw, rid) == [], "2 offers now count as enough: wait for milestone 2"
    put(monkeypatch, "RENTER_STOCK_INVITE_LATE_HOURS", 2)
    rw.clock.t = created + 2 * HOUR + 5
    rw.plan()
    assert [json.loads(r["payload"])["stage"] for r in invites(rw, rid)] == [2]


def test_milestone_1_minutes_setting_moves_the_moment(rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    put(monkeypatch, "RENTER_NO_OFFER_INVITE_MINUTES", 45)
    rw.clock.t = created + 44 * MIN
    rw.plan()
    assert invites(rw, rid) == []
    rw.clock.t = created + 45 * MIN
    rw.plan()
    assert len(invites(rw, rid)) == 1


def test_the_suggestion_is_the_lock_of_auto_none(rw, monkeypatch, tmp_path):
    """renter_notify plan_auto_more: the suggestion already told the renter nobody has a home, so no second «nobody»
    message follows at AUTO_MORE_MINUTES (the lock that the old 2 hour message held)."""
    from db import lead_more
    monkeypatch.setattr(lead_more, "max_runs", lambda path=None: 3)
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 30 * MIN
    rw.tick()
    assert len(invites(rw, rid)) == 1
    rw.clock.t = created + 125 * MIN
    rw.tick()
    assert rw.notices(rid, "notice:auto_none") == [] and rw.notices(rid, "notice:auto_more") == []


def test_without_stock_the_old_truth_message_still_comes_at_two_hours(rw, monkeypatch, tmp_path):
    from db import lead_more
    monkeypatch.setattr(lead_more, "max_runs", lambda path=None: 3)
    market(monkeypatch, tmp_path, present=False)
    rid = rw.request()
    rw.tick()
    created = rw.q("SELECT created_at c FROM renter_requests WHERE id=?", rid)[0]["c"]
    rw.clock.t = created + 125 * MIN
    rw.tick()
    assert invites(rw, rid) == []
    assert len(rw.notices(rid, "notice:auto_none")) + len(rw.notices(rid, "notice:auto_more")) == 1


def test_quiet_hours_hold_the_message_and_the_stock_opens_when_it_is_sent(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, present=False)
    good(rw, L, 11_000_000)
    rw.at(0, 22, 50)                                   # 22:50 Vietnam time; 30 minutes later is inside 23:00-06:00
    rid = rw.request()
    created = rw.q("SELECT created_at c FROM renter_requests WHERE id=?", rid)[0]["c"]
    rw.clock.t = created + 30 * MIN
    bot = rw.tick()
    assert len(invites(rw, rid)) == 1 and invites(rw, rid)[0]["sent_at"] is None
    assert [c for c in rw.told_calls(bot) if any("/kho/" in u for u in web_urls(c))] == []
    assert request_card(app, rid) is None, "held at night: the app stays closed too"
    rw.at(1, 5, 59)
    rw.tick(bot)
    assert invites(rw, rid)[0]["sent_at"] is None, "05:59 is still quiet"
    rw.at(1, 6, 1)
    rw.tick(bot)
    assert invites(rw, rid)[0]["sent_at"] is not None
    assert request_card(app, rid) is not None


def test_defaults_of_the_new_numbers():
    from db import settings
    assert settings.REGISTRY["RENTER_NO_OFFER_INVITE_MINUTES"].default == 30
    assert settings.REGISTRY["RENTER_STOCK_INVITE_MIN_OFFERS"].default == 3
    assert settings.REGISTRY["RENTER_STOCK_INVITE_LATE_HOURS"].default == 24
    assert settings.REGISTRY["RENTER_FIRST_NOTICE_MINUTES"].default == 1
    assert settings.REGISTRY["RENTER_NOTICE_GAP_MINUTES"].default == 30
    assert settings.REGISTRY["RENTER_STOCK_ENABLED"].default is False   # Khanh 14/12 tắt (KHOOFF)
    for key, value in (("RENTER_QUIET_START", "23:00"), ("RENTER_QUIET_END", "06:00"),
                       ("BROKER_QUIET_START", "23:00"), ("BROKER_QUIET_END", "06:00")):
        assert settings.REGISTRY[key].default == value, key
    assert settings.REGISTRY["CALL_QUIET_START"].default == 23 and settings.REGISTRY["CALL_QUIET_END"].default == 6
    assert settings.get("RENTER_QUIET_START") == "23:00" and settings.get("CALL_QUIET_START") == 23, "no legacy constant overrides"


def test_new_homes_message_and_stock_suggestion_never_land_in_the_same_minute(rw, monkeypatch, tmp_path):
    """Offer 1 minute before the 30 minute mark: the «new homes» message (1 minute after the first offer) and the stock
    suggestion (30 minutes after the request) are both due; one goes now, the other 10 minutes later."""
    rid, created, ids, mr = world_ids(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 28 * MIN
    rw.offer(L, mr, [ids[0]])
    rw.clock.t = created + 31 * MIN
    bot = rw.tick()
    kinds = [r["kind"] for r in rw.notices(rid) if r["sent_at"] is not None]
    assert len(rw.told_calls(bot)) == 1 and len(kinds) == 1, kinds
    rw.clock.t = created + 31 * MIN + 601
    rw.tick(bot)
    assert sorted(r["kind"] for r in rw.notices(rid) if r["sent_at"] is not None) == ["notice:no_offer", "notice:proposals"]


def test_switch_off_hides_the_stock_everywhere_and_on_brings_it_back(app, rw, monkeypatch, tmp_path):
    from webapp import kho_public
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    rw.clock.t = created + 30 * MIN
    rw.tick()
    assert request_card(app, rid) is not None and kho_rows(app) and stock_ok(app, rid)["items"], "control: open"
    assert "chưa mở" not in kho_public.page(None, "vi")[0] and kho_public.list_stock({}, "9.9.9.1")[1] == 200
    put(monkeypatch, "RENTER_STOCK_ENABLED", False)
    assert request_card(app, rid) is None and kho_rows(app) == [] and stock_ok(app, rid)["items"] == []
    html, status = kho_public.page(None, "vi")
    assert status == 200 and "chưa mở" in html and "kho-" not in html.lower().split("<body")[0]
    assert kho_public.list_stock({}, "9.9.9.2")[1] == 404 and kho_public.get_entry("x", {}, "9.9.9.3")[1] == 404
    assert kho_public.market_table({}, "9.9.9.4")[1] == 404 and kho_public.post_event({"kind": "contact", "id": "x"}, "9.9.9.5")[1] == 404
    put(monkeypatch, "RENTER_STOCK_ENABLED", True)
    assert request_card(app, rid) is not None and kho_rows(app) and stock_ok(app, rid)["items"]
    assert kho_public.list_stock({}, "9.9.9.6")[1] == 200


def test_switch_off_at_the_30_minute_mark_sends_nothing_and_marks_nothing_then_resumes(app, rw, monkeypatch, tmp_path):
    rid, created = world(rw, monkeypatch, tmp_path, offers=0)
    put(monkeypatch, "RENTER_STOCK_ENABLED", False)
    rw.clock.t = created + 30 * MIN
    rw.tick()
    rw.clock.t = created + 5 * HOUR
    rw.tick()
    assert invites(rw, rid) == [] and rw.log(rid, "notice:no_offer") == []
    put(monkeypatch, "RENTER_STOCK_ENABLED", True)
    rw.clock.t = created + 5 * HOUR + 60
    bot = rw.tick()
    assert [json.loads(r["payload"])["stage"] for r in invites(rw, rid)] == [1] and request_card(app, rid) is not None
    assert len(rw.told_calls(bot)) >= 1
