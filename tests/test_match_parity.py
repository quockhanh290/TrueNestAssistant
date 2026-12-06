"""RM part A: one matching rule (db.matching) behind every bot path.

Owner decisions 18/10/2026: hard filters -> score all -> sort -> cut; soft
minimum budget with an 80% floor; drafts counted, never sent; listings not
confirmed for more than 60 days hidden unless asked; automatic matching
needs Pro on both sides; displayed score capped at 100.

PART B (webapp/api.py switch) adds the web side of tests 1 and 2 here:
GET /api/client/<id>/matches must return the same ordered listing ids as
the bot handler below.  Marked "PART B" where the assertion goes.
"""
import asyncio
import time
from contextlib import closing

import pytest

from core import config
import db
import db.matching as matching
from broker_clients import feat_clients
from broker_clients import feat_match
from broker_clients import feat_sendclient
from db.core import connect
from parity_helpers import web_call


BROKER = 8101
OTHER = 8102
DAY = 86400


@pytest.fixture
def match_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "matching.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    for uid in (BROKER, OTHER):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.set_tier(BROKER, "pro")
    db.set_tier(OTHER, "pro")


class _Ctx:
    def __init__(self):
        self.user_data = {}
        self.sent = []

        async def send_message(**kwargs):
            self.sent.append(kwargs)
        self.bot = type("Bot", (), {"send_message": staticmethod(send_message)})()


def _client(broker=BROKER, **over):
    req = {"bedrooms": 2, "district": "Sơn Trà", "min_price": 10_000_000,
           "max_price": 20_000_000}
    req.update(over)
    cid = db.create_client(broker, name="Lan", requirements=req)
    return db.get_client(cid)


FULL = dict(primary_phone="0901234567", area_m2=70, furnishing="full",
            pet_friendly=True)


def _listing(price=12_000_000, status="submitted", photos=1, created_days=0,
             confirmed_days=0, broker=BROKER, raw_text="", **parsed):
    data = {"price_vnd": price, "bedrooms": 2, "district": "Sơn Trà"}
    data.update(parsed)
    lid = db.create_listing(broker, status=status, parsed=data,
                            raw_text=raw_text,
                            photo_file_ids=[f"p{i}" for i in range(photos)])
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?,"
                     " confirmed_at = ? WHERE id = ?",
                     (now - created_days * DAY, now - confirmed_days * DAY,
                      now - confirmed_days * DAY, lid))
        conn.commit()
    return lid


def _ids(result):
    return [item["listing"]["id"] for item in result["items"]]


def _bot_run(client, limit=5, include_stale=False, keywords=None):
    """Run the real bot match core; return (text, listing ids, callbacks)."""
    seen = []

    async def deliver(text, kb):
        seen.append((text, kb))

    extra = {"include_stale": True} if include_stale else {}
    asyncio.run(feat_clients._run_match_and_show(
        _Ctx(), BROKER, client["id"], client, "anh", limit=limit,
        extra_keywords=keywords, deliver=deliver, **extra))
    text, kb = seen[0]
    callbacks = [b.callback_data for row in kb.inline_keyboard for b in row
                 if b.callback_data]
    prefix = f"client:send:{client['id']}:"
    ids = [cb[len(prefix):] for cb in callbacks if cb.startswith(prefix)]
    return text, ids, callbacks


def _thirteen():
    """One client, 13 listings, the mix of the audit run (C1)."""
    lid = {}
    lid["best_old_post"] = _listing(12_000_000, photos=5, created_days=50,
                                    raw_text="x" * 60, **FULL)
    lid["fresh_full"] = _listing(13_000_000, photos=4, created_days=1,
                                 raw_text="x" * 60, **FULL)
    lid["fresh_bare"] = _listing(14_000_000, created_days=2)
    lid["week_old"] = _listing(15_000_000, photos=3, created_days=3,
                               confirmed_days=10)
    lid["month_old"] = _listing(16_000_000, photos=3, created_days=4,
                                confirmed_days=40)
    lid["near_min"] = _listing(9_000_000, photos=3, created_days=5,
                                raw_text="x" * 60, **FULL)  # 90% of min
    lid["uncertain"] = _listing(12_000_000, status="uncertain", photos=5,
                                 created_days=5, raw_text="x" * 60, **FULL)
    lid["below_floor"] = _listing(7_000_000, photos=3, created_days=6)
    lid["draft"] = _listing(12_000_000, status="draft", created_days=0)
    lid["pending"] = _listing(12_000_000, status="pending_info", created_days=0)
    lid["rented"] = _listing(12_000_000, status="rented", created_days=0)
    lid["stale"] = _listing(12_000_000, photos=3, created_days=7,
                            confirmed_days=90)
    lid["other_district"] = _listing(12_000_000, created_days=0,
                                     district="Hải Châu")
    lid["over_max"] = _listing(25_000_000, created_days=0)
    return lid


# 1 -------------------------------------------------------------------------
def test_1_bot_order_equals_shared_order_on_thirteen_listings(match_db):
    lid = _thirteen()
    client = _client()
    shared = matching.client_matches(BROKER, client, limit=30)
    _text, bot_ids, _cbs = _bot_run(client, limit=30)
    # BTN6 cap: the bot sends the first 3 shared matches; the rest opens the app.
    assert len(_ids(shared)) > 3
    assert bot_ids == _ids(shared)[:3]
    status, web = web_call("GET", f"/api/client/{client['id']}/matches?limit=30",
                           None, BROKER)
    assert status == 200, web
    assert [item["id"] for item in web["items"]] == _ids(shared)
    assert web["total"] == shared["total"]
    assert web["hidden_draft_count"] == shared["hidden_draft_count"]
    # raw scores: 120, 120 (photos break the tie), 102 (90% of min: soft
    # price credit), 90 (x0.9 confirmed 10 days ago), 81, 50 (x0.5, 40 days)
    assert _ids(shared) == [lid["best_old_post"], lid["fresh_full"],
                            lid["near_min"], lid["week_old"],
                            lid["fresh_bare"], lid["month_old"],
                            lid["uncertain"]]
    for hidden in ("below_floor", "draft", "pending", "rented", "stale",
                   "other_district", "over_max"):
        assert lid[hidden] not in bot_ids, hidden
    assert shared["hidden_draft_count"] == 2
    assert shared["hidden_stale_count"] == 1
    assert shared["hidden_budget_floor_count"] == 1


# PART B: web routes and the two later owner decisions ----------------------
def test_part_b_uncertain_is_last_warning_on_web_and_bot_picker(match_db):
    confirmed = _listing(12_000_000, photos=3)
    uncertain = _listing(12_000_000, status="uncertain", photos=5,
                         raw_text="x" * 60, **FULL)
    client = _client()
    result = matching.client_matches(BROKER, client)
    assert _ids(result) == [confirmed, uncertain]
    assert result["items"][-1]["warning_label"] == matching.UNCERTAIN_WARNING_LABEL
    status, web = web_call("GET", f"/api/client/{client['id']}/matches", None, BROKER)
    assert status == 200, web
    assert [item["id"] for item in web["items"]] == [confirmed, uncertain]
    assert web["items"][-1]["warning_label"] == matching.UNCERTAIN_WARNING_LABEL

    _free(BROKER)
    candidates, automatic = feat_sendclient._candidates(BROKER, client["id"])
    assert automatic
    uncertain_row = next(row for row in candidates if row["id"] == uncertain)
    assert uncertain_row["warning_label"] == matching.UNCERTAIN_WARNING_LABEL

    # Mutation proof: classifying uncertain as confirmed breaks its forced
    # placement below every confirmed listing, in this process only.
    with pytest.MonkeyPatch.context() as mutation:
        mutation.setattr(matching, "UNCERTAIN_STATUS", "never-uncertain")
        with pytest.raises(AssertionError):
            assert _ids(matching.client_matches(BROKER, client)) == [confirmed, uncertain]


def test_part_b_web_score_equals_shared_fresh_score_and_raw_mutation_red(match_db,
                                                                            monkeypatch):
    old = _listing(12_000_000, photos=3, confirmed_days=10)
    client = _client()
    expected = matching.client_matches(BROKER, client)["items"][0]["score"]
    status, web = web_call("GET", f"/api/client/{client['id']}/matches", None, BROKER)
    assert status == 200, web
    assert web["items"][0]["match_score"] == expected

    import api
    real = api.get_client_matches

    def old_raw_web(broker_id, client_id, include_stale=False, limit=30):
        payload, code = real(broker_id, client_id, include_stale, limit)
        row = db.get_listing(old)
        payload["items"][0]["match_score"] = round(
            matching.raw_score(row, db.get_client(client_id), now=time.time()) /
            matching.freshness(row)["multiplier"], 1)
        return payload, code

    monkeypatch.setattr(api, "get_client_matches", old_raw_web)
    _status, raw_web = web_call("GET", f"/api/client/{client['id']}/matches", None, BROKER)
    with pytest.raises(AssertionError):
        assert raw_web["items"][0]["match_score"] == expected


def test_part_b_submit_propose_stores_matcher_score(match_db):
    listing = _listing(12_000_000, photos=3, confirmed_days=10)
    client = _client()
    request_id = db.create_match_request(BROKER, client["id"], "2PN Sơn Trà")
    db.add_match_response(request_id, BROKER)
    status, shown = web_call("GET", f"/api/propose/{request_id}", None, BROKER)
    assert status == 200, shown
    shown_score = next(item["match_score"] for item in shown["listings"]
                       if item["id"] == listing)
    status, submitted = web_call("POST", f"/api/propose/{request_id}",
                                 {"listing_ids": [listing]}, BROKER)
    assert status == 200, submitted
    response = db.get_propose_response(request_id, BROKER)
    import json
    assert json.loads(response["match_scores"])[listing] == shown_score


def test_part_b_free_send_candidates_exclude_drafts_and_mutation_red(match_db):
    _free(BROKER)
    draft = _listing(12_000_000, status="draft")
    uncertain = _listing(12_000_000, status="uncertain")
    client = _client()
    candidates, automatic = feat_sendclient._candidates(BROKER, client["id"])
    assert automatic
    assert draft not in [row["id"] for row in candidates]
    assert uncertain in [row["id"] for row in candidates]

    real = matching.is_sendable
    with pytest.MonkeyPatch.context() as mutation:
        mutation.setattr(matching, "is_sendable",
                         lambda row: real(row) or row.get("status") == "draft")
        broken, _ = feat_sendclient._candidates(BROKER, client["id"])
        with pytest.raises(AssertionError):
            assert draft not in [row["id"] for row in broken]


# 2 -------------------------------------------------------------------------
def test_2_best_listing_outside_newest_five_still_first(match_db):
    best = _listing(12_000_000, photos=5, created_days=30, raw_text="x" * 60,
                    **FULL)
    for i in range(10):
        _listing(12_000_000, created_days=i / 10)
    client = _client()
    newest5 = [row["id"] for row in db.list_broker_listings(BROKER, limit=5)]
    assert best not in newest5          # the old bot would never see it
    _text, bot_ids, _cbs = _bot_run(client, limit=5)
    assert bot_ids[0] == best
    assert _ids(matching.client_matches(BROKER, client, limit=5))[0] == best
    status, web = web_call("GET", f"/api/client/{client['id']}/matches?limit=5",
                           None, BROKER)
    assert status == 200, web
    assert web["items"][0]["id"] == best


# 80% floor -----------------------------------------------------------------
def test_budget_floor_79_hidden_80_shown_and_ranked_below_in_budget(match_db):
    below = _listing(7_900_000, photos=3)
    edge = _listing(8_000_000, photos=3)
    inside = _listing(12_000_000, photos=3)
    client = _client()
    result = matching.client_matches(BROKER, client)
    assert below not in _ids(result)
    assert _ids(result) == [inside, edge]
    assert result["hidden_budget_floor_count"] == 1
    assert matching.MIN_BUDGET_FLOOR == 0.80


# drafts --------------------------------------------------------------------
def test_drafts_counted_never_in_send_list_and_bot_says_so(match_db):
    draft = _listing(12_000_000, status="draft")
    pending = _listing(12_000_000, status="pending_info")
    sendable = _listing(12_000_000)
    client = _client()
    result = matching.client_matches(BROKER, client)
    assert _ids(result) == [sendable]
    assert result["hidden_draft_count"] == 2
    text, bot_ids, cbs = _bot_run(client)
    assert draft not in bot_ids and pending not in bot_ids
    assert "Có <b>2</b> căn nháp/chờ bổ sung" in text
    assert "drafts:resume" in cbs


def test_only_drafts_match_shows_count_on_the_no_match_screen(match_db):
    _listing(12_000_000, status="draft")
    text, bot_ids, cbs = _bot_run(_client())
    assert bot_ids == []
    assert "Em chưa tìm thấy tin nào" in text
    assert "Có <b>1</b> căn nháp/chờ bổ sung" in text
    assert "drafts:resume" in cbs


# 60 days -------------------------------------------------------------------
def test_60_days_shown_61_hidden_unless_include_stale(match_db):
    day60 = _listing(confirmed_days=59.99)
    day61 = _listing(confirmed_days=61)
    client = _client()
    default = matching.client_matches(BROKER, client)
    assert _ids(default) == [day60]
    assert default["hidden_stale_count"] == 1
    assert default["hidden_stale_ids"] == [day61]
    assert day61 in _ids(matching.client_matches(BROKER, client,
                                                 include_stale=True))
    # bot: hidden by default with the button, shown after the button
    text, bot_ids, cbs = _bot_run(client)
    assert bot_ids == [day60]
    assert f"client:match:{client['id']}:old" in cbs
    assert "Đang ẩn <b>1</b> căn quá 60 ngày" in text
    text, bot_ids, cbs = _bot_run(client, include_stale=True)
    assert set(bot_ids) == {day60, day61}
    assert "61 ngày chưa xác nhận" in text
    status, web = web_call("GET", f"/api/client/{client['id']}/matches", None, BROKER)
    assert status == 200, web
    assert [item["id"] for item in web["items"]] == [day60]
    assert web["hidden_stale_count"] == 1 and web["include_stale"] is False
    status, shown_old = web_call(
        "GET", f"/api/client/{client['id']}/matches?include_stale=1", None, BROKER)
    assert status == 200, shown_old
    assert {item["id"] for item in shown_old["items"]} == {day60, day61}
    assert shown_old["include_stale"] is True


def test_freshness_boundary_exactly_60_days_is_not_stale():
    now = 1_000_000_000
    assert matching.freshness({"confirmed_at": now - 60 * DAY}, now)["stale"] is False
    assert matching.freshness({"confirmed_at": now - 60 * DAY - 1}, now)["stale"] is True


# Pro gate ------------------------------------------------------------------
def test_free_broker_gets_manual_picker_not_automatic_match(match_db, monkeypatch):
    _free(BROKER)
    assert db.gate.requires_tier(BROKER, "auto_match")
    _listing()
    calls = []
    real = matching.client_matches
    monkeypatch.setattr(matching, "client_matches",
                        lambda *a, **k: calls.append(a) or real(*a, **k))
    text, _ids_, _cbs = _bot_run(_client())
    assert "tin phù hợp" in text
    assert calls


def _free(uid):
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET tier = 'free', tier_expires_at = NULL"
                     " WHERE user_id = ?", (uid,))
        conn.commit()


def _lead_request():
    client = _client(broker=BROKER)
    _listing(12_000_000, photos=3, broker=OTHER)
    return db.create_match_request(BROKER, client["id"], "2PN Sơn Trà")


def test_lead_notification_needs_pro_requester(match_db):
    mr = _lead_request()
    _free(BROKER)
    ctx = _Ctx()
    assert asyncio.run(feat_match.notify_matching_brokers(ctx, mr)) == 0
    assert ctx.sent == []


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_lead_notification_free_responder_needs_trial_uses_left(match_db):
    """RX (owner 18/10): a free responder gets the lead while xbroker_match
    trial uses remain, with the count; none left, no notice.
    Mutation red: notify_matching_brokers ignores receiver_may_get_lead."""
    mr = _lead_request()
    _free(OTHER)
    db.increment_trial_usage(OTHER, "xbroker_match")
    ctx = _Ctx()
    assert asyncio.run(feat_match.notify_matching_brokers(ctx, mr)) == 1
    [msg] = ctx.sent
    assert msg["chat_id"] == OTHER
    assert msg["text"].endswith(
        "\n\n🎁 Bạn còn 2 lượt thử liên môi giới.")
    db.increment_trial_usage(OTHER, "xbroker_match")
    db.increment_trial_usage(OTHER, "xbroker_match")
    ctx = _Ctx()
    assert asyncio.run(feat_match.notify_matching_brokers(ctx, mr)) == 0
    assert ctx.sent == []


def test_lead_notification_sent_when_both_pro_with_shared_score(match_db):
    mr = _lead_request()
    ctx = _Ctx()
    assert asyncio.run(feat_match.notify_matching_brokers(ctx, mr)) == 1
    [msg] = ctx.sent
    assert msg["chat_id"] == OTHER
    client = db.get_client(db.get_match_request(mr)["client_id"])
    [item] = matching.responder_candidates(OTHER, client)["items"]
    assert f"(Match {int(item['score'])}%)" in msg["text"]


# score cap -----------------------------------------------------------------
def test_score_never_above_100_but_rank_uses_uncapped_value(match_db):
    # older but more complete: 100 x1.2 x0.9 = 108; fresh plain: 100 x1 = 100
    older_full = _listing(12_000_000, photos=5, raw_text="x" * 60,
                          confirmed_days=8, **FULL)
    fresh_plain = _listing(12_000_000, photos=5)
    client = _client()
    result = matching.client_matches(BROKER, client)
    scores = [item["score"] for item in result["items"]]
    assert all(s <= 100 for s in scores)
    assert scores == [100.0, 100.0]                   # both capped ...
    assert _ids(result) == [older_full, fresh_plain]  # ... rank by raw
    assert result["items"][0]["raw_score"] > result["items"][1]["raw_score"]


# cross-broker and listing -> clients -----------------------------------------
def test_responder_candidates_use_hard_filters_no_drafts_no_stale(match_db):
    ok = _listing(12_000_000, broker=OTHER)
    _listing(12_000_000, status="draft", broker=OTHER)
    _listing(12_000_000, confirmed_days=70, broker=OTHER)
    _listing(12_000_000, bedrooms=3, broker=OTHER)      # old bot: +-1 ok
    _listing(12_000_000, district="Hải Châu", broker=OTHER)
    client = _client()
    assert _ids(matching.responder_candidates(OTHER, client)) == [ok]
    assert [item["listing"]["id"] for item in
            feat_match._responder_candidates(OTHER, client)] == [ok]


def test_listing_clients_rule_and_unusable_listing(match_db):
    lid = _listing(12_000_000)
    fit = _client()
    _client(district="Hải Châu")
    floor = _client(min_price=16_000_000)            # 12tr < 80% of 16tr
    result = matching.listing_clients(BROKER, {"id": lid})
    assert [item["client"]["id"] for item in result["items"]] == [fit["id"]]
    assert result["hidden_budget_floor_count"] == 1
    assert floor["id"] not in [i["client"]["id"] for i in result["items"]]
    assert matching.listing_clients(OTHER, {"id": lid})["items"] == []
    draft = _listing(12_000_000, status="draft")
    assert matching.listing_clients(BROKER, {"id": draft})["listing_hidden"] == "draft"
    db.set_listing_status(lid, "deleted", changed_by="broker")
    assert matching.listing_clients(BROKER, {"id": lid})["items"] == []
    text, _kb = feat_clients._listing_clients_content(BROKER, lid)
    assert text == "Tin này không còn nữa."


def test_bot_listing_clients_screen_lists_send_buttons(match_db):
    lid = _listing(12_000_000)
    fit = _client()
    text, kb = feat_clients._listing_clients_content(BROKER, lid)
    assert "<b>1</b> khách phù hợp với căn này" in text
    cbs = [b.callback_data for row in kb.inline_keyboard for b in row]
    assert f"client:send:{fit['id']}:{lid}" in cbs


def test_keywords_only_break_ties_never_change_score(match_db):
    plain = _listing(12_000_000, created_days=1)
    pool = _listing(12_000_000, created_days=2, highlights=["Hồ bơi"])
    client = _client()
    base = matching.client_matches(BROKER, client)
    kw = matching.client_matches(BROKER, client, keywords=["ho boi"])
    assert _ids(kw)[0] == pool
    assert sorted(i["score"] for i in base["items"]) == \
        sorted(i["score"] for i in kw["items"])
    assert set(_ids(base)) == {plain, pool}
