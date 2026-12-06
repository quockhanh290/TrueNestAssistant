"""Round RX: cross-broker slots, proposals and notices, bot == web.

Owner decisions 18/10/2026:
- a slot is a stored match_responses row, counted atomically (no in-memory
  pick list): three brokers get three slots; a slot released on the web is
  free for the bot at once (X3, X9);
- one "open" rule by status; closing writes closed_reason (X7, X8, H3);
- fee debt and the 7-day propose ban refuse with the same kind and text on
  both sides (X11); a listing older than 60 days cannot be proposed (X5);
- a web proposal queues propose_submitted and the bot tells the requester,
  full summary at 3 (X6);
- X10 answer A: each held slot expires 60 minutes after it was taken; the
  bot tick releases it, the holder and the first waiting broker are told
  once each;
- lead notices: a free receiver with xbroker_match trial uses left gets the
  notice with the remaining count; none left, nothing;
- plan question 5 answer A: automatic matching needs Pro on bot and web.
"""
import asyncio
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

from core import config
import db
import db.match as xmatch
import db.matching as matching
from broker_clients import feat_clients
from broker_clients import feat_match
from db.core import connect
from parity_helpers import bot_call, snapshot, web_call
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser


REQUESTER = 9101
B1, B2, B3, B4, B5 = 9111, 9112, 9113, 9114, 9115
GROUP_MSG = 4242
MIN = 60


@pytest.fixture
def xdb(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "xbroker.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    for uid in (REQUESTER, B1, B2, B3, B4, B5):
        db.get_or_create_broker(uid, f"u{uid}", f"B{uid}")
    for uid in (B1, B2, B3, B4, B5):
        _listing(uid)
    return SimpleNamespace(outbox=[])


def _listing(uid, confirmed_days=0, price=12_000_000):
    lid = db.create_listing(uid, status="submitted", raw_text="x" * 60,
                            photo_file_ids=["p1", "p2", "p3"],
                            parsed={"price_vnd": price, "bedrooms": 2,
                                    "district": "Sơn Trà",
                                    "primary_phone": "0905123456"})
    if confirmed_days:
        ts = time.time() - confirmed_days * 86400
        with closing(connect()) as conn:
            conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?,"
                         " confirmed_at = ? WHERE id = ?", (ts, ts, ts, lid))
            conn.commit()
    return lid


def _request():
    cid = db.create_client(REQUESTER, name="Lan", requirements={
        "bedrooms": 2, "district": "Sơn Trà", "max_price": 15_000_000})
    rid = db.create_match_request(REQUESTER, cid, "2PN Sơn Trà <15tr")
    db.update_match_request(rid, group_message_id=GROUP_MSG)
    return rid


def _ctx(x):
    return MockContext(x.outbox)


def _reply(x, uid):
    """A group reply to the broadcast through the real bot handler; returns
    the group answers the bot gave this reply."""
    start = len(x.outbox)
    msg = MockMessage(x.outbox, MockChat(-100), MockUser(uid, username=f"u{uid}"),
                      text="em có căn")
    msg.reply_to_message = SimpleNamespace(message_id=GROUP_MSG)
    asyncio.run(feat_match.on_group_reply(MockUpdate(message=msg), _ctx(x)))
    return [m["text"] for m in x.outbox[start:] if m["kind"] == "reply"]


async def _bot_hold_via_parity_helper(uid, group_message_id):
    """Exercise the real group handler through the standard bot test path."""
    async def handler(update, context):
        update.effective_message.reply_to_message = SimpleNamespace(
            message_id=group_message_id)
        await feat_match.on_group_reply(update, context)

    return await bot_call(handler, uid, text="em có căn")


def _tick(x):
    start = len(x.outbox)
    asyncio.run(feat_match.process_outbox_notifications(_ctx(x)))
    return [m for m in x.outbox[start:] if m["kind"] == "send"]


def _held(rid):
    return sorted(r["responder_broker_id"] for r in db.list_responses(rid))


def _rewind_slot(rid, uid, minutes):
    with closing(connect()) as conn:
        conn.execute("UPDATE match_responses SET created_at = ?"
                     " WHERE request_id = ? AND responder_broker_id = ?",
                     (time.time() - minutes * MIN, rid, uid))
        conn.commit()


def _propose(uid, rid, listing_ids):
    return web_call("POST", f"/api/propose/{rid}", {"listing_ids": listing_ids}, uid)


def _own(uid):
    return [l["id"] for l in db.list_broker_listings(uid, limit=100)]


# ---------------------------------------------------------------- plan 1
def test_three_brokers_each_hold_a_slot(xdb):
    rid = _request()
    for uid in (B1, B2, B3):
        answers = _reply(xdb, uid)
        assert any("tin nhắn riêng" in a for a in answers), (uid, answers)
    assert _held(rid) == [B1, B2, B3]
    # the fourth is told full and waits; nothing stored for them
    assert any("Đã hết slot" in a for a in _reply(xdb, B4))
    assert _held(rid) == [B1, B2, B3]


# ---------------------------------------------------------------- plan 2
def test_web_release_frees_the_slot_for_the_bot_at_once(xdb):
    rid = _request()
    for uid in (B1, B2, B3):
        _reply(xdb, uid)
    assert any("Đã hết slot" in a for a in _reply(xdb, B4))
    # B1 has no eligible listing any more -> the web lets them release
    for lid in _own(B1):
        db.set_listing_status(lid, "deleted")
    status, data = web_call("POST", f"/api/propose/{rid}/release", {}, B1)
    assert (status, data.get("released")) == (200, True), data
    answers = _reply(xdb, B4)       # same process: no bot restart
    assert any("tin nhắn riêng" in a for a in answers), answers
    assert _held(rid) == [B2, B3, B4]


# ---------------------------------------------------------------- plan 3
def test_closed_request_is_refused_and_leaves_list_and_count(xdb):
    rid = _request()
    _reply(xdb, B1)
    status, listed = web_call("GET", "/api/xbroker", None, B5)
    assert rid in [r["id"] for r in listed["requests"]]
    _s, today = web_call("GET", "/api/today", None, B5)
    before = today["counts"]["xbroker_pending"]
    assert before == len(listed["requests"]) == 1

    # requester closes in the bot
    q_msg = MockMessage(xdb.outbox, MockChat(REQUESTER), MockUser(REQUESTER))
    from test_flows import MockCallbackQuery
    # UX-BROKER-REST item 22 (24/11): mreq:close only asks; the close runs on mreq:closeyes
    q = MockCallbackQuery(xdb.outbox, f"mreq:closeyes:{rid}", MockUser(REQUESTER), q_msg)
    asyncio.run(feat_match.match_request_close_confirm(MockUpdate(callback_query=q), _ctx(xdb)))
    req = db.get_match_request(rid)
    assert (req["status"], req["closed_reason"]) == ("closed", "closed_by_owner")

    # bot: no slot
    answers = _reply(xdb, B2)
    assert answers == [xmatch.REFUSAL_TEXT_VI["closed"]]
    assert _held(rid) == [B1]
    status, data = web_call("GET", f"/api/propose/{rid}", None, B1)
    assert (status, data.get("kind"), data.get("error_vi")) == (
        410, "closed", xmatch.REFUSAL_TEXT_VI["closed"])
    # web: the holder's proposal is refused with the same kind
    status, data = _propose(B1, rid, _own(B1))
    assert (status, data.get("kind")) == (410, "closed"), data
    assert data["error_vi"] == xmatch.REFUSAL_TEXT_VI["closed"]
    assert db.get_propose_response(rid, B1)["listing_ids"] == []
    # web list and home count drop it
    _s, listed = web_call("GET", "/api/xbroker", None, B5)
    assert rid not in [r["id"] for r in listed["requests"]]
    _s, today = web_call("GET", "/api/today", None, B5)
    assert today["counts"]["xbroker_pending"] == before - 1


def test_own_requests_are_hidden_but_held_requests_stay_listed(xdb):
    rid = _request()
    _s, mine = web_call("GET", "/api/xbroker", None, REQUESTER)
    assert rid not in [r["id"] for r in mine["requests"]]          # X8
    for uid in (B1, B2, B3):
        _reply(xdb, uid)
    _s, held = web_call("GET", "/api/xbroker", None, B1)
    item = next(r for r in held["requests"] if r["id"] == rid)
    assert item["has_slot"] and not item["answered"]
    assert item["slot_minutes_left"] is not None
    _s, full = web_call("GET", "/api/xbroker", None, B5)
    assert rid not in [r["id"] for r in full["requests"]]
    _s, today = web_call("GET", "/api/today", None, B1)
    assert today["counts"]["xbroker_pending"] == len(held["requests"]) == 1


def test_web_hold_has_bot_slot_parity_and_is_idempotent(xdb):
    """Mutation red: monkeypatch db.match.hold_slot to return closed."""
    rid = _request()
    status, held = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B1)
    assert (status, held["kind"]) == (200, "held")
    after_hold = snapshot(["match_responses"])
    assert _held(rid) == [B1]
    status, again = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B1)
    assert (status, again["kind"], again["submitted"]) == (200, "already", False)
    assert snapshot(["match_responses"]) == after_hold
    # The real bot handler observes precisely the same stored slot.
    # feat_match.py: the bot must explain that the broker is choosing a listing.
    assert any("chọn tin" in text.lower() for text in _reply(xdb, B1))


def test_inventory_gate_refuses_bot_and_web_without_creating_a_slot(xdb):
    """A <40 listing and no inventory share one refusal and leave no row."""
    rid = _request()
    for uid in (B2, B3):
        for lid in _own(uid):
            db.set_listing_status(lid, "deleted")
    # It passes the hard price filter but only earns 27 points: no stated
    # bedrooms/district, no photos, and an incomplete payload.
    low_lid = db.create_listing(B2, status="submitted", parsed={"price_vnd": 12_000_000})
    old = time.time() - 31 * 86400
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?, confirmed_at = ? WHERE id = ?",
                     (old, old, old, low_lid))
        conn.commit()
    cid = db.create_client(REQUESTER, name="Ít yêu cầu",
                           requirements={"max_price": 15_000_000})
    low_rid = db.create_match_request(REQUESTER, cid, "<15tr")
    db.update_match_request(low_rid, group_message_id=GROUP_MSG + 1)
    expected = xmatch.REFUSAL_TEXT_VI["no_inventory"]

    assert xmatch.hold_slot(rid, B1)["kind"] == "held"
    before = snapshot(["match_responses"])
    msg = MockMessage(xdb.outbox, MockChat(-100), MockUser(B2, username="u9112"),
                      text="em có căn")
    msg.reply_to_message = SimpleNamespace(message_id=GROUP_MSG + 1)
    asyncio.run(feat_match.on_group_reply(MockUpdate(message=msg), _ctx(xdb)))
    bot = [m["text"] for m in xdb.outbox if m["kind"] == "reply"][-1]
    assert bot == expected
    assert snapshot(["match_responses"]) == before

    status, web = web_call("POST", f"/api/xbroker/{low_rid}/hold", {}, B2)
    assert (status, web["kind"], web["error_vi"]) == (403, "no_inventory", expected)
    assert snapshot(["match_responses"]) == before

    status, web = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B3)
    assert (status, web["kind"], web["error_vi"]) == (403, "no_inventory", expected)
    assert snapshot(["match_responses"]) == before


def test_inventory_gate_at_40_holds_on_bot_and_web(xdb):
    """A precisely 40-point listing is sufficient on both entry points."""
    for lid in _own(B1):
        db.set_listing_status(lid, "deleted")
    # 40 bedroom + 30 budget + 10 unspecified district, then the 0.5
    # freshness multiplier at 31 days.  Its 50% completeness avoids any
    # completeness multiplier, so this is exactly the inclusive threshold.
    lid = db.create_listing(
        B1, status="submitted", raw_text="x" * 60,
        parsed={"price_vnd": 12_000_000, "bedrooms": 2,
                "primary_phone": "0905123456"}, photo_file_ids=["photo"])
    old = time.time() - 31 * 86400
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?, confirmed_at = ? WHERE id = ?",
                     (old, old, old, lid))
        conn.commit()
    cid = db.create_client(REQUESTER, name="Mốc 40", requirements={
        "bedrooms": 2, "max_price": 15_000_000})
    bot_rid = db.create_match_request(REQUESTER, cid, "2PN <15tr")
    db.update_match_request(bot_rid, group_message_id=GROUP_MSG + 2)
    web_rid = db.create_match_request(REQUESTER, cid, "2PN <15tr")

    assert matching.responder_candidates(B1, db.get_client(cid))["items"][0]["score"] == 40.0
    asyncio.run(_bot_hold_via_parity_helper(B1, GROUP_MSG + 2))
    assert _held(bot_rid) == [B1]

    status, body = web_call("POST", f"/api/xbroker/{web_rid}/hold", {}, B1)
    assert (status, body["kind"]) == (200, "held")
    assert _held(web_rid) == [B1]


def test_mutation_inventory_min_zero_turns_inventory_gate_red(xdb, monkeypatch):
    """Mutation red: setting MATCH_INVENTORY_MIN to 0 admits a 27-point slot."""
    for lid in _own(B2):
        db.set_listing_status(lid, "deleted")
    low_lid = db.create_listing(B2, status="submitted", parsed={"price_vnd": 12_000_000},
                                photo_file_ids=["photo"])
    old = time.time() - 31 * 86400
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?, confirmed_at = ? WHERE id = ?",
                     (old, old, old, low_lid))
        conn.commit()
    cid = db.create_client(REQUESTER, name="Ít yêu cầu",
                           requirements={"max_price": 15_000_000})
    rid = db.create_match_request(REQUESTER, cid, "<15tr")
    monkeypatch.setattr(xmatch, "MATCH_INVENTORY_MIN", 0)
    with pytest.raises(AssertionError):
        status, body = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B2)
        assert (status, body["kind"]) == (403, "no_inventory")


def test_web_hold_closed_has_the_bot_refusal_and_expired_slot_releases(xdb):
    """Mutation red: monkeypatch db.match.hold_slot; this test turns red."""
    rid = _request()
    db.update_match_request(rid, status="closed", closed_reason="closed_by_owner")
    status, web = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B1)
    assert (status, web["kind"], web["error_vi"]) == (
        410, "closed", xmatch.REFUSAL_TEXT_VI["closed"])
    assert _reply(xdb, B2) == [web["error_vi"]]

    rid = _request()
    assert web_call("POST", f"/api/xbroker/{rid}/hold", {}, B1)[1]["kind"] == "held"
    _rewind_slot(rid, B1, 61)
    _tick(xdb)
    assert _held(rid) == []
    status, reopened = web_call("POST", f"/api/xbroker/{rid}/hold", {}, B2)
    assert (status, reopened["kind"]) == (200, "held")


# ---------------------------------------------------------------- plan 4
def _debt(uid):
    now = time.time()
    with closing(connect()) as conn:
        # DEAL30 5fa8616: only a deal whose client came from TrueNest and that stored a
        # positive fee (fee_owed_for_deal) counts as a debt, so the fake deal carries both.
        conn.execute("INSERT INTO deals (id, broker_id, client_name,"
                     " commission_vnd, paid, closed_at, created_at, updated_at,"
                     " source, fee_rate, fee_vnd, fee_reason)"
                     " VALUES (?, ?, 'K', 5000000, 0, ?, ?, ?,"
                     " 'truenest', 0.3, 1500000, 'charged')",
                     (f"deal:debt{uid}", uid, now - 8 * 86400, now, now))   # FEEBLOCK: overdue means > 7 whole days
        conn.commit()


def _ban(uid, days=7):
    db.get_refresh_cooldown(uid)        # runs the column migration
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET refresh_cooldown_until = ?"
                     " WHERE user_id = ?", (time.time() + days * 86400, uid))
        conn.commit()


@pytest.fixture(autouse=True)
def _fee_on(monkeypatch):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")


@pytest.mark.parametrize("kind,apply", [("debt", _debt), ("banned", _ban)])
def test_debt_and_ban_refuse_with_one_kind_on_both_sides(xdb, kind, apply):
    rid = _request()
    _reply(xdb, B1)                     # B1 held before the debt / ban
    apply(B1)
    apply(B2)
    from db import vntime
    until = db.get_refresh_cooldown(B2)
    expected = {"text_vi": xmatch.REFUSAL_TEXT_VI[kind].format(
        until=vntime.fmt(until, "%d/%m/%Y") if until else "")}
    # bot: B2 cannot take a slot, and gets the shared text
    assert _reply(xdb, B2) == [expected["text_vi"]]
    assert _held(rid) == [B1]
    # web: B1 (holding) and B2 (not holding) are refused with the same kind
    for uid in (B1, B2):
        status, data = _propose(uid, rid, _own(uid))
        assert (status, data.get("kind")) == (403, kind), (uid, data)
        assert data["error_vi"] == expected["text_vi"]
    status, data = web_call("GET", f"/api/propose/{rid}", None, B1)
    assert (status, data.get("kind"), data.get("error_vi")) == \
        (403, kind, expected["text_vi"])


def test_listing_older_than_60_days_cannot_be_proposed(xdb):
    rid = _request()
    _reply(xdb, B1)
    old = _listing(B1, confirmed_days=90)
    status, data = _propose(B1, rid, [old])
    assert (status, data.get("kind")) == (422, "stale"), data
    assert "Sơn Trà" in data["error_vi"]
    assert db.get_propose_response(rid, B1)["listing_ids"] == []


# ---------------------------------------------------------------- plan 5
def _queued(kind):
    with closing(connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM outbox_notifications WHERE ntype = ?", (kind,))]


def test_web_proposal_queues_one_notice_and_the_bot_sends_the_old_text(xdb):
    rid = _request()
    _reply(xdb, B1)
    status, data = _propose(B1, rid, _own(B1))
    assert status == 200, data
    status, data = _propose(B1, rid, _own(B1))     # replace the list
    assert status == 200, data
    rows = _queued("propose_submitted")
    assert len(rows) == 1 and rows[0]["request_id"] == rid
    sent = _tick(xdb)
    to_req = [m["text"] for m in sent if m["chat_id"] == REQUESTER]
    assert to_req == [f"🎉 Có môi giới phản hồi cho khách <b>Lan</b> (1/{db.MAX_RESPONDERS})."]
    assert _tick(xdb) == []


def test_third_web_proposal_sends_the_full_summary(xdb):
    rid = _request()
    for uid in (B1, B2, B3):
        _reply(xdb, uid)
        assert _propose(uid, rid, _own(uid))[0] == 200
    sent = [m["text"] for m in _tick(xdb) if m["chat_id"] == REQUESTER]
    # the old bot sequence: heads-up 1/3, 2/3, then one full summary
    assert sent[:2] == [f"🎉 Có môi giới phản hồi cho khách <b>Lan</b> ({n}/3)."
                        for n in (1, 2)], sent
    assert len(sent) == 3, sent
    assert sent[2].startswith("🎉 Có 3 môi giới phản hồi cho khách <b>Lan</b>:"), sent
    assert db.get_match_request(rid)["status"] == "matched"


# ---------------------------------------------------------------- X10
def test_expired_slot_is_released_by_one_tick_and_told_once(xdb):
    rid = _request()
    for uid in (B1, B2, B3):
        _reply(xdb, uid)
    assert any("Đã hết slot" in a for a in _reply(xdb, B4))
    _rewind_slot(rid, B1, 61)
    _rewind_slot(rid, B2, 59)
    sent = _tick(xdb)
    assert _held(rid) == [B2, B3]
    holder = [m["text"] for m in sent if m["chat_id"] == B1]
    waiter = [m["text"] for m in sent if m["chat_id"] == B4]
    assert holder == [feat_match._slot_expired_holder_text(B1,
        summary="2PN Sơn Trà <15tr")]
    assert waiter == [feat_match._slot_reopened_waiter_text(B4,
        summary="2PN Sơn Trà <15tr")]
    assert [m for m in sent if m["chat_id"] == B2] == []
    assert _tick(xdb) == []
    # the waiting broker can take the slot now
    assert any("tin nhắn riêng" in a for a in _reply(xdb, B4))
    assert _held(rid) == [B2, B3, B4]


def test_slot_held_59_minutes_stays_and_web_shows_minutes_left(xdb):
    rid = _request()
    _reply(xdb, B1)
    _s, fresh = web_call("GET", f"/api/propose/{rid}", None, B1)
    assert fresh["slot_minutes_left"] == 59 and not fresh["request"]["expired"]
    _rewind_slot(rid, B1, 59)
    assert _tick(xdb) == []
    assert _held(rid) == [B1]
    _s, data = web_call("GET", f"/api/propose/{rid}", None, B1)
    assert data["slot_minutes_left"] == 0 and data["has_slot"]
    _rewind_slot(rid, B1, 61)
    status, data = _propose(B1, rid, _own(B1))
    assert (status, data.get("kind"), data.get("error")) == (410, "slot_expired", "expired")
    assert data["error_vi"] == "Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo."


# ---------------------------------------------------------------- lead notices
@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_free_receiver_with_trial_left_gets_the_lead_with_the_count(xdb):
    db.set_tier(REQUESTER, "max", days=30)
    db.set_tier(B3, "pro", days=30)
    for _ in range(3):
        db.increment_trial_usage(B2, "xbroker_match")
    db.increment_trial_usage(B1, "xbroker_match")
    rid = _request()
    ctx = _ctx(xdb)
    asyncio.run(feat_match.notify_matching_brokers(ctx, rid))
    got = {m["chat_id"]: m["text"] for m in xdb.outbox if m["kind"] == "send"}
    assert got[B1].startswith("🎯 Có lead mới phù hợp với tin của bạn!")
    assert got[B1].endswith("\n\n🎁 Bạn còn 2 lượt thử liên môi giới.")
    assert B2 not in got                                     # no use left
    assert "lượt dùng thử" not in got[B3]                    # Pro as before
    assert matching.receiver_may_get_lead(B1) == (True, 2)
    assert matching.receiver_may_get_lead(B2) == (False, 0)
    assert matching.receiver_may_get_lead(B3) == (True, None)


# ---------------------------------------------------------------- C7
def test_automatic_matching_needs_pro_on_bot_and_web(xdb):
    cid = db.create_client(B1, name="Hoa", requirements={
        "bedrooms": 2, "district": "Sơn Trà", "max_price": 15_000_000})
    client = db.get_client(cid)
    refusal = db.gate.feature_refusal(B1, "auto_match")
    assert refusal is None

    seen = []

    async def deliver(text, kb):
        seen.append(text)
    asyncio.run(feat_clients._run_match_and_show(
        _ctx(xdb), B1, cid, client, "anh", deliver=deliver))
    assert "tin phù hợp" in seen[0]
    status, data = web_call("GET", f"/api/client/{cid}/matches", None, B1)
    assert status == 200 and data["items"], data

    db.set_tier(B1, "pro", days=30)
    seen.clear()
    asyncio.run(feat_clients._run_match_and_show(
        _ctx(xdb), B1, cid, client, "anh", deliver=deliver))
    assert "Gói Pro tự động gợi ý" not in seen[0]
    status, data = web_call("GET", f"/api/client/{cid}/matches", None, B1)
    assert status == 200 and data["items"], data


# ------------------------------------------------- C7 on listing -> clients
def test_listing_clients_needs_pro_with_one_refusal_on_bot_and_web(xdb):
    """Mutation red: drop the gate in feat_clients._listing_clients_content
    or in api.get_listing_clients."""
    lid = _listing(B1)
    db.create_client(B1, name="Hoa", requirements={
        "bedrooms": 2, "district": "Sơn Trà", "max_price": 15_000_000})
    refusal = db.gate.feature_refusal(B1, "auto_match")
    assert refusal is None
    text, kb = feat_clients._listing_clients_content(B1, lid)
    assert "hợp với căn này" in text
    status, data = web_call("GET", f"/api/listing/{lid}/clients", None, B1)
    assert status == 200 and data["total"] == 1, data

    db.set_tier(B1, "pro", days=30)
    text, _kb = feat_clients._listing_clients_content(B1, lid)
    assert "hợp với căn này" in text
    status, data = web_call("GET", f"/api/listing/{lid}/clients", None, B1)
    assert status == 200 and data["total"] == 1, data


# ------------------------------------------------- 60.0-day boundary
def test_freshness_boundary_60_days_is_one_rule_on_bot_and_web():
    """Exactly 60.0 days is "Rất cũ", not stale, in db.matching (bot,
    propose_refusal) and in api.freshness_info (mini app); one second more
    is stale in both.  Mutation red: the old api tier loop (age < 60)."""
    import api
    now = 1_000_000_000
    at_60 = {"confirmed_at": now - 60 * 86400}
    past_60 = {"confirmed_at": now - 60 * 86400 - 1}
    assert matching.freshness(at_60, now)["stale"] is False
    assert api.freshness_info(at_60, now)[2:] == ("Rất cũ", 0.5, "fresh")
    assert matching.freshness(past_60, now)["stale"] is True
    assert api.freshness_info(past_60, now)[2:] == ("Quá cũ", 0.0, "stale")
