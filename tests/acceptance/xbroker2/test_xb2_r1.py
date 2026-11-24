"""XBROKER2 round 1 acceptance: one posting function for bot and web.

Spec: handoff-2026-11-17/xbroker2-spec.md, xbroker2-dupupdate2-decisions.md (A, D, F).
Real paths only: bot = bot.on_callback with fake Telegram objects, web = the real
webapp/server.py Handler, outbox = feat_match.process_outbox_notifications.
Every test uses a fresh temporary SQLite file (gb_harness). Run through pytest only.
"""
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, OTHER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402

MG1, MG2, MG3 = 7711, 7712, 7713
FREE = 7720


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")      # no Telegram group anywhere
    yield harness
    harness.close()


@pytest.fixture
def calls(monkeypatch):
    """Record every db.post_xbroker_request call (args + result)."""
    log = []
    real = db.post_xbroker_request

    def wrap(*args, **kwargs):
        result = real(*args, **kwargs)
        log.append({"args": args, "kwargs": kwargs, "result": result})
        return result
    monkeypatch.setattr(db, "post_xbroker_request", wrap)
    return log


def relax_limits(monkeypatch):
    real = db.match.settings.get

    def get(key, path=None):
        if key == "BROADCAST_COOLDOWN_HOURS":
            return 0
        if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT"):
            return 99
        return real(key, path)
    monkeypatch.setattr(db.match.settings, "get", get)


def far_listing(h, uid):
    """A listing that does NOT fit the default client (4PN villa, 40M, Hải Châu)."""
    return h.listing(uid=uid, bedrooms=4, price_vnd=40_000_000, district="Hải Châu",
                     area_m2=200.0, property_type="villa")


def xrows(h):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute("SELECT * FROM xbroker_posts")]
        except sqlite3.OperationalError:
            return []


def requests_of(h, uid):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(
            "SELECT * FROM match_requests WHERE broker_id = ?", (uid,))]


def dms_to(entries, uid):
    return [e for e in entries if e.get("chat_id") == uid]


# ------------------------------------------------------------------ (a) bot = web
def _scenario_ok(h):
    h.broker(MG1)
    h.listing(uid=MG1)
    return OWNER, h.client(OWNER)


def _scenario_foreign_client(h):
    h.broker(OTHER)
    return OWNER, h.client(OTHER)


def _scenario_low_urgency(h):
    cid = h.client(OWNER)
    db.update_client(cid, broker_id=OWNER, urgency="low")
    return OWNER, cid


def _scenario_already_open(h):
    cid = h.client(OWNER)
    db.create_match_request(OWNER, cid, "x")
    return OWNER, cid


def _scenario_trial_exhausted(h):
    h.broker(OWNER, tier="free")
    for _ in range(3):
        db.increment_trial_usage(OWNER, "xbroker_post")
    return OWNER, h.client(OWNER)


def _scenario_not_matchable(h):
    cid = db.create_client(OWNER, name="Khach rong", requirements={}, status="new")
    return OWNER, cid


SCENARIOS = {
    "ok": (_scenario_ok, True, None),
    "foreign_client": (_scenario_foreign_client, False, "client_not_found"),
    "low_urgency": (_scenario_low_urgency, False, "low_urgency"),
    "already_open": (_scenario_already_open, False, "already_open"),
    "trial_exhausted": (_scenario_trial_exhausted, False, "trial_exhausted"),
    "not_matchable": (_scenario_not_matchable, False, "not_matchable"),
}


@pytest.mark.parametrize("name", list(SCENARIOS))
def test_bot_and_web_call_the_same_function_with_the_same_outcome(h, calls, name):
    build, want_ok, want_reason = SCENARIOS[name]
    uid, cid = build(h)
    before = {r["id"] for r in requests_of(h, uid)}

    h.tap(uid, f"client:xpostok:{cid}")   # 24/11 item 8: xpost = preview, xpostok posts
    assert len(calls) == 1 and calls[0]["args"][:3] == (uid, cid, "bot")
    bot_result = calls[0]["result"]

    # same data again for the web: remove what the bot call created
    if bot_result["request_id"]:
        db.delete_match_request(bot_result["request_id"])
    assert {r["id"] for r in requests_of(h, uid)} == before

    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {}, uid=uid)
    if name == "foreign_client":
        # the router's ownership check (server.py _ownership_ok) answers 404 before the
        # handler; the function refuses the same client with the same code when called directly
        assert status == 404 and len(calls) == 1
        direct = db.post_xbroker_request(uid, cid, "web")
        assert (direct["ok"], direct["reason"]) == (False, "client_not_found")
        assert (bot_result["ok"], bot_result["reason"]) == (False, "client_not_found")
        return
    assert len(calls) == 2 and calls[1]["args"][:3] == (uid, cid, "web")
    web_result = calls[1]["result"]

    for result in (bot_result, web_result):
        assert result["ok"] is want_ok
        assert result["reason"] == want_reason
    assert bot_result["notified_count"] == web_result["notified_count"]
    assert (status == 200) == want_ok
    if want_ok:
        assert body["request_id"] == web_result["request_id"]
    else:
        assert body["reason"] == want_reason and body["error_vi"]


def test_xpost_refusal_text_is_the_same_sentence_on_bot_and_web(h):
    h.broker(OWNER, tier="free")
    for _ in range(3):
        db.increment_trial_usage(OWNER, "xbroker_post")
    cid = h.client(OWNER)
    sent = h.tap(OWNER, f"client:xpostok:{cid}")   # 24/11 item 8
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {})
    assert status == 403 and body["error"] == "trial_exhausted"
    assert any(body["error_vi"] in (e.get("text") or "") for e in sent), (sent, body)


# ------------------------------------------------------------------ (b) Free plan
def test_free_has_three_posting_trials_charged_only_by_a_first_proposal(h, monkeypatch):
    relax_limits(monkeypatch)
    h.broker(OWNER, tier="free")
    h.broker(MG1)
    lid = h.listing(uid=MG1)
    for n in (1, 2, 3):
        cid = h.client(OWNER, name=f"Khach {n}")
        posted = db.post_xbroker_request(OWNER, cid, "web")
        assert posted["ok"], posted
        assert db.get_trial_usage(OWNER, "xbroker_post") == n - 1     # posting alone costs nothing
        db.save_propose_response(posted["request_id"], MG1, [lid])
        assert db.get_trial_usage(OWNER, "xbroker_post") == n         # the first proposal costs one
        if n == 1:
            # a second broker answering, or the same one editing, the same request costs nothing more
            h.broker(MG2)
            db.save_propose_response(posted["request_id"], MG2, [h.listing(uid=MG2)])
            db.save_propose_response(posted["request_id"], MG1, [lid, h.listing(uid=MG1)])
            assert db.get_trial_usage(OWNER, "xbroker_post") == 1
    # the receiver-side trial is a different counter
    assert db.get_trial_usage(OWNER, "xbroker_match") == 0
    # fourth post: refused, by both entrances
    cid4 = h.client(OWNER, name="Khach 4")
    refused = db.post_xbroker_request(OWNER, cid4, "bot")
    assert (refused["ok"], refused["reason"]) == (False, "trial_exhausted")
    status, body = h.web("POST", f"/api/clients/{cid4}/xbroker", {})
    assert status == 403 and body["reason"] == "trial_exhausted"


def test_a_request_that_expires_unanswered_does_not_cost_a_trial(h, monkeypatch):
    relax_limits(monkeypatch)
    h.broker(OWNER, tier="free")
    cid = h.client(OWNER)
    posted = db.post_xbroker_request(OWNER, cid, "bot")
    assert posted["ok"]
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?",
                     (time.time() - 8 * 86400, posted["request_id"]))
        conn.commit()
    assert db.match.expire_old_requests() >= 1
    assert db.get_match_request(posted["request_id"])["status"] == "closed"
    assert db.get_trial_usage(OWNER, "xbroker_post") == 0
    assert db.check_trial(OWNER, "xbroker_post") == (True, 3)
    # and the same client can post again
    assert db.post_xbroker_request(OWNER, cid, "web")["ok"]


def test_pro_posts_without_limit_and_is_never_charged(h, monkeypatch):
    relax_limits(monkeypatch)
    h.broker(MG1)
    lid = h.listing(uid=MG1)
    for n in range(5):
        cid = h.client(OWNER, name=f"Khach {n}")
        posted = db.post_xbroker_request(OWNER, cid, "web")
        assert posted["ok"], posted
        db.save_propose_response(posted["request_id"], MG1, [lid])
    assert db.get_trial_usage(OWNER, "xbroker_post") == 0


# ------------------------------------------------------------------ (c) no 10-listing gate
def test_a_broker_with_no_listings_can_post(h):
    assert db.count_broker_listings(OWNER, statuses=["submitted"]) == 0
    ok, reason, _ = db.can_broadcast(OWNER, {"id": "x", "urgency": "normal"})
    assert (ok, reason) == (True, None)
    posted = db.post_xbroker_request(OWNER, h.client(OWNER), "bot")
    assert posted["ok"] and posted["request_id"]


def test_the_other_anti_spam_limits_still_apply(h):
    first = db.post_xbroker_request(OWNER, h.client(OWNER, name="A"), "bot")
    assert first["ok"]
    second = db.post_xbroker_request(OWNER, h.client(OWNER, name="B"), "web")
    assert (second["ok"], second["reason"]) == (False, "cooldown")


# ------------------------------------------------------------------ (d) no group needed
def test_without_a_group_every_broker_with_a_matching_listing_gets_the_request(h):
    assert not config.BROKER_GROUP_ID
    h.broker(OWNER, tier="free")                       # a Free poster is enough
    for uid in (MG1, MG2, MG3):
        h.broker(uid)
    h.listing(uid=MG1)
    h.listing(uid=MG2)
    far_listing(h, MG3)                                # no match
    cid = h.client(OWNER)
    posted = db.post_xbroker_request(OWNER, cid, "web")
    assert posted["ok"] and posted["notified_count"] == 2
    sent = h.flush_outbox()
    assert len(dms_to(sent, MG1)) == 1 and len(dms_to(sent, MG2)) == 1
    assert dms_to(sent, MG3) == [] and dms_to(sent, OWNER) == []
    link = str(dms_to(sent, MG1)[0])
    assert "xbroker" in link and posted["request_id"] in link
    # a second tick does not repeat
    assert dms_to(h.flush_outbox(), MG1) == []
    # nothing was posted to any group chat
    assert all(isinstance(e.get("chat_id"), int) and e["chat_id"] > 0 for e in h.outbox)


def test_the_bot_entrance_sends_the_same_dms(h):
    h.broker(MG1)
    h.listing(uid=MG1)
    cid = h.client(OWNER)
    h.tap(OWNER, f"client:xpostok:{cid}")   # 24/11 item 8
    sent = h.flush_outbox()
    assert len(dms_to(sent, MG1)) == 1


# ------------------------------------------------------------------ (e) 5 DMs a day
def test_a_broker_gets_at_most_five_bot_dms_a_day(h, monkeypatch):
    relax_limits(monkeypatch)
    h.broker(MG1)
    h.listing(uid=MG1)
    requesters = [7730 + i for i in range(7)]
    got = []
    for uid in requesters:
        h.broker(uid)
        cid = h.client(uid)
        posted = db.post_xbroker_request(uid, cid, "web")
        assert posted["ok"], posted
        got.append(len(dms_to(h.flush_outbox(), MG1)))
    assert got == [1, 1, 1, 1, 1, 0, 0], got
    assert db.XBROKER_DM_PER_DAY == 5
    # a DM sent more than 24 h ago stops counting
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE match_notifications SET sent_at = ? WHERE broker_id = ?",
                     (time.time() - 90000, MG1))
        conn.commit()
    h.broker(7740)
    posted = db.post_xbroker_request(7740, h.client(7740), "bot")
    assert len(dms_to(h.flush_outbox(), MG1)) == 1


# ------------------------------------------------------------------ (f) web entrance
def test_the_web_entrance_shows_only_when_the_client_has_no_matching_stock(h):
    cid = h.client(OWNER)
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}")
    assert status == 200 and body["empty_state"] == "no_sendable"
    assert body["xbroker"] == {"open_request_id": None}        # no stock at all: entrance shown
    far_listing(h, OWNER)
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}")
    assert body["empty_state"] == "no_match"
    assert body["xbroker"] == {"open_request_id": None}        # stock but nothing fits: shown
    h.listing(uid=OWNER)                                       # now one fits
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}")
    # UX-BROKER-REST item 8b (Khanh 24/11): the entrance also shows when a listing fits (bot = web)
    assert body["empty_state"] is None and body["xbroker"] == {"open_request_id": None}


def test_the_web_entrance_turns_into_searching_once_a_request_is_open(h):
    cid = h.client(OWNER)
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {})
    assert status == 200
    status, listing_body = h.web("GET", f"/api/send/listings?client_id={cid}")
    assert listing_body["xbroker"] == {"open_request_id": body["request_id"]}
    status, again = h.web("POST", f"/api/clients/{cid}/xbroker", {})
    assert status == 409 and again["reason"] == "already_open"


def test_the_web_route_refuses_another_brokers_client(h):
    h.broker(OTHER)
    foreign = h.client(OTHER)
    status, body = h.web("POST", f"/api/clients/{foreign}/xbroker", {}, uid=OWNER)
    assert status == 404
    assert db.post_xbroker_request(OWNER, foreign, "web")["reason"] == "client_not_found"
    assert requests_of(h, OWNER) == [] and requests_of(h, OTHER) == []
    status, body = h.web("POST", "/api/clients/cli:doesnotexist/xbroker", {}, uid=OWNER)
    assert status == 404


def test_the_bot_nomatch_screen_offers_add_listing_and_post_without_a_group(h):
    h.broker(OWNER, tier="free")
    cid = h.client(OWNER)
    far_listing(h, OWNER)
    sent = h.tap(OWNER, f"client:match:{cid}")
    texts = " ".join(str(e) for e in sent)
    assert "menu:new" in texts and f"client:xpost:{cid}" in texts, texts
    assert "client:broadcast" not in texts


def test_a_free_broker_with_a_fitting_listing_still_gets_the_manual_picker(h):
    h.broker(OWNER, tier="free")
    cid = h.client(OWNER)
    h.listing(uid=OWNER)
    sent = h.tap(OWNER, f"client:match:{cid}")
    texts = " ".join(str(e) for e in sent)
    assert "client:send:" in texts and f"client:xpost:{cid}" not in texts, texts
