"""CB2a acceptance tests: renter requests bridged into the cross-broker system, safely (gate, 30/10/2026).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these tests; change product code only.
Spec: .coord/clientbot/spec-cb2.md sections 5, 7, 8, 9.3 and the coordinator addendum (wins over the body).
G10: meaning, not sentences (chat ids, counts, statuses, rows, kinds). Time is the one fake clock.

Groups (names carry the number):  g1 virtual owner never shown / never messaged / stats never move
                                  g2 two-way close sync     g3 receiver rule (one table)
                                  g4 per-request cap        g5 send queue     g6 no customer messages
Tests named test_pin_* pin behaviour that must keep working (green on the base commit); each was
checked to turn red under a mutation (see MUTATIONS.md).

Interface fixed by THIS file where the spec leaves the shape open (Codex must provide exactly this):
  db.renter_owner.is_virtual_owner(broker_id) -> bool        (also exported from db.renter)
  db.renter.REAL_BROKER_SQL == "user_id > 0"
  db.renter_owner.owner_delivery(match_request_row) -> {"route": "broker", "chat_id": id}
        | {"route": "renter_queue", "renter_telegram_id": n} | {"route": "skip"}
  db.renter_owner.sync_closed(now) -> counts (idempotent; second call changes no row)
  db.matching.receiver_may_get_lead(broker_id, request=None) -> (allowed, remaining)
  db.matching.requester_may_send_leads(requester_id) -> bool
  db.send_queue.enqueue(kind, request_id, broker_id, payload=None, *, now=None, path=None) -> truthy if a NEW row
  db.send_queue.send_due(send, *, now=None, path=None)   (sync or async) calls  await send(chat_id, payload)
  table send_queue(id, kind, request_id, broker_id, payload, status, attempts, next_try_at, sent_at) made by
  db.renter.migrate; unique on (request_id, broker_id, kind); status in queued / sent / failed.
"""
import asyncio
import pathlib
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cb2a_harness import (  # noqa: E402,F401
    ADMIN, B1, B2, B3, B4, B5, DAY, GROUP_ID, HOUR, REQ_OWNER, RENTER_TG, ROOT,
    FakeBot, callback_update, make_ctx, need, prod, run, snapshot, w,
)


# =====================================================================================================
# helpers
# =====================================================================================================
def _stats(world, uid):
    row = world.broker_row(uid) or {}
    return {k: row.get(k) for k in ("match_requests_sent", "match_responses_received",
                                    "match_contacts_unlocked", "last_match_at")}


def _neg(bot):
    """Chat ids that are negative and not the legit old broker group."""
    return [c for c in bot.chat_ids() if c < 0 and c != GROUP_ID]


def _all_zero(value):
    if value is None:
        return True
    if isinstance(value, dict):
        return all(_all_zero(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return all(_all_zero(v) for v in value)
    return not value


def _proposed_scenario(w, n_proposers=2, holders=1, lifetime=7 * DAY):
    """Renter request bridged; n_proposers sent a proposal, holders only hold a slot. Outbox drained."""
    w.broker(REQ_OWNER, tier="premium")
    proposers = [B1, B2, B3][:n_proposers]
    holds = [B4, B5][:holders]
    for b in proposers + holds:
        w.broker(b)
    rid, mr = w.renter_request(lifetime=lifetime)
    need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
    for b in proposers:
        w.propose(b, mr)
    for b in holds:
        assert w.match.hold_slot(mr, b)["kind"] == "held"
    w.tick()                      # drains propose_submitted rows (production ticks every 30 s)
    return rid, mr, proposers, holds


# =====================================================================================================
# GROUP 1  virtual owner safety (section 5, 16 rows, D5, D8, stats on every path)
# =====================================================================================================
def test_g1_phantom_probe_has_no_leak_except_the_allowed_one():
    """The probe from the phantom scan, run end to end on a temp DB: every [LO ] line must be [AN TOAN]
    except match.list_open_requests (it feeds the sync loop, spec row 10)."""
    probe = HERE / "phantom_probe_cb2a.py"
    assert probe.exists(), "phantom_probe_cb2a.py must sit next to this file"
    done = subprocess.run([sys.executable, str(probe)], cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
                          timeout=180)
    out = done.stdout
    assert "LEAKED:" in out, done.stderr[-800:]
    leaked_line = [l for l in out.splitlines() if l.startswith("LEAKED:")][0]
    leaked = eval(leaked_line.split(":", 1)[1])          # a python list printed by the probe
    assert leaked == ["match.list_open_requests() all"], leaked


def test_g1_is_virtual_owner_and_real_broker_sql():
    renter = prod("db.renter")
    owner = prod("db.renter_owner")
    assert owner.is_virtual_owner(renter.PLATFORM_BROKER_ID) is True
    assert owner.is_virtual_owner(REQ_OWNER) is False
    assert owner.is_virtual_owner(-5) is False             # a negative id that is not the virtual owner
    # spec section 5 names it in db/renter.py (identity) and calls it as renter_owner.is_virtual_owner (row 5)
    assert getattr(renter, "is_virtual_owner", None) is not None, "db.renter.is_virtual_owner is missing"
    assert renter.is_virtual_owner(renter.PLATFORM_BROKER_ID) is True
    assert renter.is_virtual_owner(REQ_OWNER) is False and renter.is_virtual_owner(-5) is False
    assert getattr(renter, "REAL_BROKER_SQL", None) == "user_id > 0"


def test_g1_owner_delivery_routes_by_owner(w):
    delivery = need("db.renter_owner", "owner_delivery")
    w.broker(REQ_OWNER)
    ordinary = w.mr(w.real_request())
    assert delivery(ordinary) == {"route": "broker", "chat_id": REQ_OWNER}
    rid, mr = w.renter_request()
    got = delivery(w.mr(mr))
    assert got.get("route") == "renter_queue" and got.get("renter_telegram_id") == RENTER_TG, got
    assert "chat_id" not in got                                # nothing addressable to a Telegram chat


def test_g1_owner_delivery_skips_when_the_renter_row_is_missing(w):
    delivery = need("db.renter_owner", "owner_delivery")
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + "rr:doesnotexist"
    mr = w.match.create_match_request(w.PH, cid, "2PN Hải Châu")
    assert delivery(w.mr(mr)) == {"route": "skip"}


def test_g1_renter_request_is_hidden_from_every_broker_list_bot_and_web(w):
    """D8: list_requests_for, the mini app list and the home count xbroker_pending read the same filter."""
    from webapp import api
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    real = w.real_request()
    rid, mr = w.renter_request()
    ids_bot = [r["id"] for r in w.match.list_requests_for(B1)]
    ids_web = [r["id"] for r in api.get_xbroker_requests(B1)[0]["requests"]]
    pending = api.get_today(B1)[0]["counts"]["xbroker_pending"]
    assert real in ids_bot and real in ids_web          # the ordinary request is still listed
    assert mr not in ids_bot and mr not in ids_web
    assert pending == 1


def test_g1_hidden_request_can_still_be_held_and_proposed_by_id(w):
    """D8: hidden from lists, but the proposal page opens it by id (hold and propose accept it)."""
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    rid, mr = w.renter_request()
    need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
    assert mr not in [r["id"] for r in w.match.list_requests_for(B1)]
    hold, body, code = w.propose(B1, mr)
    assert hold["kind"] == "held" and code == 200 and body.get("ok") is True


def test_g1_list_requests_for_and_open_xbroker_hide_every_non_positive_owner(w):
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    cid = w.db.create_client(-5, name="Lan", requirements={"bedrooms": 2, "district": "Hải Châu"})
    odd = w.match.create_match_request(-5, cid, "2PN Hải Châu")
    rid, mr = w.renter_request()
    opened = [r["id"] for r in w.match.list_open_xbroker_requests(exclude_broker_id=B1)]
    listed = [r["id"] for r in w.match.list_requests_for(B1)]
    assert odd not in listed and mr not in listed
    assert odd not in opened and mr not in opened
    real = w.real_request()
    assert real in [r["id"] for r in w.match.list_requests_for(B1)]
    assert real in [r["id"] for r in w.match.list_open_xbroker_requests(exclude_broker_id=B1)]


def test_pin_list_open_requests_still_feeds_the_sync_loop(w):
    """Spec row 10: list_open_requests keeps the renter request (the loop must not message the owner)."""
    rid, mr = w.renter_request()
    assert mr in [r["id"] for r in w.match.list_open_requests()]


def test_g1_top_match_requesters_drops_virtual_and_non_positive_ids(w):
    w.broker(REQ_OWNER, listing=False)
    w.real_request()                                        # REQ_OWNER: match_requests_sent = 1
    w.db.get_or_create_broker(-5, "odd", "Odd")
    w.db.bump_match_stats(-5, requests_sent=2)
    rid, mr = w.renter_request()
    top = [r["user_id"] for r in w.match.top_match_requesters()]
    assert top, "the real requester must still be ranked"
    assert REQ_OWNER in top
    assert w.PH not in top and -5 not in top


@pytest.mark.parametrize("path_name", ["create", "create_then_delete", "response", "hold", "propose",
                                       "reveal_contacts", "outbox_tick"])
def test_g1_virtual_owner_stats_never_move_on_any_path(w, path_name):
    """addendum: no stat row may ever change for the virtual owner (create, delete, response, hold, ...)."""
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1); w.broker(B2)
    rid, mr = w.renter_request(bridged=False)
    before = w.broker_row(w.PH)
    assert before is not None
    mr = w.bridge(rid)
    if path_name == "create_then_delete":
        assert w.match.delete_match_request(mr) is True
    elif path_name == "response":
        w.match.add_match_response(mr, B1, "u")
    elif path_name == "hold":
        assert w.match.hold_slot(mr, B1)["kind"] == "held"
    elif path_name == "propose":
        w.propose(B1, mr)
        w.tick()
    elif path_name == "reveal_contacts":
        w.match.add_match_response(mr, B1, "u")
        asyncio.run(prod("broker_clients.feat_match")._reveal_contacts(make_ctx(), mr, B1))
    elif path_name == "outbox_tick":
        w.clock.advance(days=8)
        w.tick()
    assert w.broker_row(w.PH) == before


def test_pin_real_owner_stats_still_move(w):
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    before = _stats(w, REQ_OWNER)
    mr = w.real_request()
    assert _stats(w, REQ_OWNER)["match_requests_sent"] == before["match_requests_sent"] + 1
    w.match.add_match_response(mr, B1, "u")
    assert _stats(w, REQ_OWNER)["match_responses_received"] == 1
    assert _stats(w, B1)["last_match_at"] is not None


def test_g1_overview_and_metrics_count_only_real_brokers_and_requests(w):
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    w.real_request()
    w.renter_request()
    ov = w.match.match_overview_stats()
    assert ov["week"]["requests"] == 1 and ov["month"]["requests"] == 1
    m = w.db.get_metrics_summary(w.clock.t - 7 * DAY)
    assert m["brokers_new"] == 2                 # REQ_OWNER and B1; the virtual owner is not a broker
    assert m["brokers_active"] == 2
    assert m["match_broadcast"] == 1


def test_g1_renter_requests_get_their_own_count_line(w):
    """Spec rows 14, 15 + decision of 30/10: the separate count has the key `renter_requests` in both
    match_overview_stats (inside each window dict beside requests / responses / unlocks, or at top level) and
    get_metrics_summary (top level, flat dict)."""
    w.broker(REQ_OWNER, tier="premium")
    w.real_request(); w.renter_request()
    ov = w.match.match_overview_stats()
    m = w.db.get_metrics_summary(w.clock.t - 7 * DAY)
    for window in ("week", "month"):          # the spec does not say where: inside the window dict, or top level
        v = ov[window].get("renter_requests", ov.get("renter_requests"))
        v = v.get(window) if isinstance(v, dict) else v
        assert v == 1, ov
    assert m.get("renter_requests") == 1, m


def test_pin_readers_that_were_already_safe_stay_safe(w):
    w.broker(REQ_OWNER); w.broker(B1)
    w.renter_request()
    from db import remindlog, premium
    assert w.PH not in [b["user_id"] for b in w.db.list_brokers()]
    assert w.PH not in remindlog.active_broker_ids(w.clock.t, 30)
    assert w.PH not in [r["user_id"] for r in premium.expired_pro_brokers()]
    assert w.db.list_clients(B1) == [] and w.db.count_clients(B1) == 0
    assert w.db.list_broker_requests(B1) == []


def test_g1_pending_close_notices_never_address_the_virtual_owner(w):
    rid, mr = w.renter_request()
    w.clock.advance(days=8)
    w.match.expire_old_requests()
    notes = w.match.pending_close_notices()
    assert [n for n in notes if n["broker_id"] <= 0] == []
    assert w.match.pending_close_notices() == []             # not re-claimed forever
    assert w.mr(mr)["close_notified_at"] is not None


def test_g1_requirement_change_makes_no_notice_for_the_virtual_owner(w):
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    rid, mr = w.renter_request()
    w.match.hold_slot(mr, B1)
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + rid
    assert w.match.mark_requirement_changed(cid, {"budget_max"}) == [mr]
    w.clock.advance(seconds=400)
    notes = w.match.sync_requirement_change(mr, now=w.clock.t)
    assert isinstance(notes, list)
    assert [n for n in notes if n["broker_id"] <= 0] == []
    assert w.mr(mr)["pending_sync"] == 0


@pytest.mark.parametrize("via", ["domain", "tick"])
def test_g1_requirement_change_still_reaches_holders_and_proposers_but_never_the_virtual_owner(w, via):
    """Row 3 (decision of 30/10): when the customer's needs change, no notice goes to the virtual owner, and
    the brokers holding a slot or having proposed keep getting theirs exactly as today."""
    w.broker(B1); w.broker(B2)
    rid, mr = w.renter_request()
    assert w.match.hold_slot(mr, B1)["kind"] == "held"              # B1 holds only
    w.propose(B2, mr)                                               # B2 proposed
    w.tick()                                                        # drain propose_submitted
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + rid
    assert w.match.mark_requirement_changed(cid, {"budget_max"}) == [mr]
    w.clock.advance(seconds=400)
    if via == "domain":
        notes = w.match.sync_requirement_change(mr, now=w.clock.t)
        who = {n["broker_id"] for n in notes}
        assert {B1, B2} <= who, notes
        assert all(b > 0 for b in who) and w.PH not in who, notes
    else:
        bot = w.tick()
        assert bot.count_to(B1) >= 1 and bot.count_to(B2) >= 1, bot.chat_ids()
        assert bot.count_to(w.PH) == 0 and _neg(bot) == [] and bot.count_to(RENTER_TG) == 0, bot.chat_ids()


def test_g1_outbox_tick_sends_nothing_to_the_virtual_owner_or_the_old_group(w, monkeypatch):
    """Rows 4, 10: expiry and requirement sync of a renter request post nothing to the owner or the group."""
    from core import config
    monkeypatch.setattr(config, "BROKER_GROUP_ID", str(GROUP_ID))
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    rid, mr = w.renter_request()
    w.propose(B1, mr)
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + rid
    w.match.mark_requirement_changed(cid, {"budget_max"})
    w.clock.advance(seconds=400)
    bot = w.tick()                                           # sync + propose_submitted
    w.clock.advance(days=8)
    bot2 = w.tick()                                          # expiry
    for b in (bot, bot2):
        assert _neg(b) == [], b.chat_ids()
        assert b.to(GROUP_ID) == [] and b.to(GROUP_ID, "edit_message_text") == []
        assert b.count_to(RENTER_TG) == 0


def test_g1_new_response_and_full_summary_send_nothing_for_a_virtual_owner(w):
    feat = prod("broker_clients.feat_match")
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    rid, mr = w.renter_request()
    w.propose(B1, mr)
    r = w.mr(mr)
    bot = FakeBot()
    asyncio.run(feat._notify_new_response(make_ctx(bot), r, 1))
    asyncio.run(feat._send_full_summary(make_ctx(bot), r))
    assert bot.calls == [], bot.calls


def test_g1_connect_decline_sends_nothing_for_a_virtual_owner(w):
    feat = prod("broker_clients.feat_match")
    w.broker(B1)
    rid, mr = w.renter_request()
    w.match.add_match_response(mr, B1, "u")
    bot = FakeBot()
    asyncio.run(feat.match_connect_decline(callback_update(f"mresp:decline:{mr}:{B1}", B1), make_ctx(bot)))
    assert bot.calls == [], bot.calls


def test_g1_reveal_contacts_returns_before_any_send_or_stat(w):
    """D5: CB2 blocks contact opening for the virtual owner (CB3 replaces it). Nothing sent, nothing counted."""
    feat = prod("broker_clients.feat_match")
    w.broker(B1)
    rid, mr = w.renter_request()
    w.match.add_match_response(mr, B1, "u")
    real_before = _stats(w, B1)
    ph_before = w.broker_row(w.PH)
    bot = FakeBot()
    asyncio.run(feat._reveal_contacts(make_ctx(bot), mr, B1))
    assert bot.calls == [], bot.calls
    assert _stats(w, B1)["match_contacts_unlocked"] == real_before["match_contacts_unlocked"]
    assert w.broker_row(w.PH) == ph_before


def test_pin_real_owner_still_gets_heads_up_summary_decline_and_contact_cards(w):
    feat = prod("broker_clients.feat_match")
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1)
    mr = w.real_request()
    w.match.add_match_response(mr, B1, "u")
    r = w.mr(mr)
    bot = FakeBot()
    asyncio.run(feat._notify_new_response(make_ctx(bot), r, 1))
    assert bot.count_to(REQ_OWNER) == 1
    asyncio.run(feat._send_full_summary(make_ctx(bot), r))
    assert bot.count_to(REQ_OWNER) == 2
    asyncio.run(feat.match_connect_decline(callback_update(f"mresp:decline:{mr}:{B1}", B1), make_ctx(bot)))
    assert bot.count_to(REQ_OWNER) == 3
    asyncio.run(feat._reveal_contacts(make_ctx(bot), mr, B1))
    assert bot.count_to(REQ_OWNER) == 4 and bot.count_to(B1) == 1
    assert _stats(w, REQ_OWNER)["match_contacts_unlocked"] == 1


def test_g1_notify_new_response_with_missing_renter_row_is_silent(w):
    feat = prod("broker_clients.feat_match")
    w.broker(B1)
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + "rr:doesnotexist"
    mr = w.match.create_match_request(w.PH, cid, "2PN Hải Châu")
    bot = FakeBot()
    asyncio.run(feat._notify_new_response(make_ctx(bot), w.mr(mr), 1))
    asyncio.run(feat._reveal_contacts(make_ctx(bot), mr, B1))
    assert bot.calls == []


def test_g1_dry_run_studio_migration_ignores_virtual_renter_clients(tmp_path):
    import sqlite3
    path = tmp_path / "copy.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE clients (id TEXT, bedrooms REAL, property_type TEXT, accepted_bedrooms TEXT,"
                 " status TEXT)")
    conn.executemany("INSERT INTO clients VALUES (?,?,?,?,?)", [
        ("cl:real1", 0, "studio", "[]", "new"),
        ("renter-client:rr:abc", 0, "studio", "[]", "new"),
        ("renter-client:rr:def", 0, "studio", "[]", "new")])
    conn.commit(); conn.close()
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "dry_run_studio_migration.py"), str(path)],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    import json
    report = json.loads(done.stdout)
    assert report["would_convert"] == 1, report
    assert report["legacy_shapes"]["studio_type_bedrooms_0"] == 1, report


def test_g1_no_message_reaches_a_negative_id_across_a_whole_renter_lifecycle(w):
    """G4 across the lifecycle: bridge, hold, propose, tick, change, expire, tick. Fake bot records all ids."""
    rid, mr, proposers, holds = _proposed_scenario(w)
    bots = [w.tick()]
    w.match.mark_requirement_changed(w.renter.VIRTUAL_CLIENT_PREFIX + rid, {"budget_max"})
    w.clock.advance(seconds=400)
    bots.append(w.tick())
    w.clock.advance(days=8)
    bots.append(w.tick())
    bots.append(w.tick())
    for b in bots:
        assert _neg(b) == [] and b.count_to(RENTER_TG) == 0, b.chat_ids()


# =====================================================================================================
# GROUP 2  close sync both ways (section 7, D6)
# =====================================================================================================
def _both(w, rid, mr):
    return w.rr(rid)["status"], w.mr(mr)["status"], w.mr(mr)["closed_reason"]


def test_g2_expiry_after_seven_days_closes_both_tables_at_the_same_call(w):
    sync = need("db.renter_owner", "sync_closed")
    w.broker(REQ_OWNER)
    rid, mr = w.renter_request()
    w.clock.t = w.rr(rid)["expires_at"] - 60
    sync(w.clock.t)
    assert _both(w, rid, mr)[:2] == ("proposed", "open")             # just inside the 7 days: nothing closes
    w.clock.t = w.rr(rid)["expires_at"] + 5
    sync(w.clock.t)
    status, mstatus, reason = _both(w, rid, mr)
    assert status == "expired" and mstatus == "closed" and reason == "expired"


def test_g2_renter_row_decides_even_when_the_match_request_is_a_little_younger(w):
    """Spec 7 edge: match created_at is later than renter created_at; by age alone it would live longer."""
    sync = need("db.renter_owner", "sync_closed")
    rid, _ = w.renter_request(bridged=False)
    w.clock.advance(seconds=299)
    mr = w.bridge(rid)
    w.clock.t = w.rr(rid)["expires_at"] + 10
    assert w.mr(mr)["created_at"] > w.clock.t - 7 * DAY          # not yet old by its own age
    sync(w.clock.t)
    assert _both(w, rid, mr) == ("expired", "closed", "expired")


def test_g2_customer_close_closes_the_broker_side_at_once(w):
    rules = prod("renter.renter_rules")
    rid, mr = w.renter_request()
    assert rules.close_request_for(RENTER_TG, rid, w.clock.t) == "closed"
    status, mstatus, reason = _both(w, rid, mr)
    assert status == "closed" and mstatus == "closed" and reason == "closed_by_customer"
    assert w.q("SELECT status FROM clients WHERE id=?", w.renter.VIRTUAL_CLIENT_PREFIX + rid)[0]["status"] == "cancelled"


def test_g2_renter_closed_behind_the_back_is_caught_by_sync(w):
    sync = need("db.renter_owner", "sync_closed")
    rid, mr = w.renter_request()
    w.renter.close_request(rid, now=w.clock.t)                 # bypasses close_request_for
    assert w.mr(mr)["status"] == "open"
    sync(w.clock.t)
    assert _both(w, rid, mr) == ("closed", "closed", "closed_by_customer")


def test_g2_match_request_closed_first_closes_the_renter_request(w):
    sync = need("db.renter_owner", "sync_closed")
    rid, mr = w.renter_request()
    w.match.close_match_request(mr, reason="expired", notify=False)
    assert w.rr(rid)["status"] == "proposed"
    sync(w.clock.t)
    assert w.rr(rid)["status"] in ("closed", "expired")
    assert w.q("SELECT status FROM clients WHERE id=?", w.renter.VIRTUAL_CLIENT_PREFIX + rid)[0]["status"] == "cancelled"


def test_g2_expire_old_requests_alone_also_closes_the_renter_row(w):
    """Row 9: expire_old_requests calls the sync after closing by age."""
    rid, mr = w.renter_request()
    w.clock.advance(days=7, seconds=60)
    w.match.expire_old_requests()                 # its return value is not pinned: the sync may close first
    assert w.mr(mr)["status"] == "closed"
    assert w.rr(rid)["status"] in ("closed", "expired")


def test_g2_the_tick_runs_the_sync_by_itself(w):
    """Spec 7: it runs at the start of each outbox tick (renter expired by time, match not yet old)."""
    rid, _ = w.renter_request(bridged=False)
    w.clock.advance(seconds=299)
    mr = w.bridge(rid)
    w.clock.t = w.rr(rid)["expires_at"] + 10
    w.tick()
    assert _both(w, rid, mr) == ("expired", "closed", "expired")


def test_g2_second_run_changes_nothing(w):
    sync = need("db.renter_owner", "sync_closed")
    rid, mr, _p, _h = _proposed_scenario(w)
    w.clock.advance(days=8)
    sync(w.clock.t)
    tables = ("renter_requests", "match_requests", "match_responses", "clients")
    snap = {t: snapshot(w, t) for t in tables}
    second = sync(w.clock.t)
    assert {t: snapshot(w, t) for t in tables} == snap
    assert _all_zero(second), second               # free form: dict / list / int, nested, but all zeros


def test_g2_expiry_message_counts_one_for_proposers_none_for_holders_none_for_owner(w):
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=2)
    w.clock.advance(days=8)
    bot = w.tick()
    for b in proposers:
        assert bot.count_to(b) == 1, (b, bot.chat_ids())
    for b in holds:
        assert bot.count_to(b) == 0, (b, bot.chat_ids())
    assert bot.count_to(w.PH) == 0 and bot.count_to(RENTER_TG) == 0
    again = w.tick()                                         # restart: a new bot object, same database
    assert again.calls == [], again.chat_ids()
    assert w.rr(rid)["status"] == "expired"


def test_g2_customer_close_message_counts_are_the_same(w):
    rules = prod("renter.renter_rules")
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=1)
    rules.close_request_for(RENTER_TG, rid, w.clock.t)
    bot = w.tick()
    for b in proposers:
        assert bot.count_to(b) == 1, (b, bot.chat_ids())
    assert bot.count_to(holds[0]) == 0 and bot.count_to(w.PH) == 0
    assert w.tick().calls == []


def _book(w, rid, broker, slot_at):
    """CB3 meaning: the broker has a booked intent with a viewing; slot_at is the viewing time."""
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO renter_contact_intents(request_id,broker_id,status,created_at,slot_at,viewing_id,client_id)"
                     " VALUES(?,?,?,?,?,?,?)",
                     (rid, broker, "booked", w.clock.t, slot_at, 990000 + broker, 880000 + broker))   # real booking writes client_id in the same transaction (13d)
        conn.commit()


def test_g2_a_broker_with_a_future_viewing_is_not_told_the_request_closed(w):
    """CB3 spec 9 / 13b: 'chosen' means the renter sent free times. A future booked viewing keeps the request alive
    until the latest viewing + 1 day; the booked broker is never told 'closed'; the other proposer is told once."""
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=1)
    w.renter.choose_broker(rid, proposers[0])
    _book(w, rid, proposers[0], w.clock.t + 10 * DAY)
    w.clock.advance(days=8)
    bot = w.tick()
    assert w.rr(rid)["status"] == "chosen"                    # a future viewing keeps it open past the age limit
    assert bot.count_to(proposers[0]) == 0 and bot.count_to(proposers[1]) == 0   # not-chosen notice waits (13b)
    w.clock.advance(days=4)                                    # past viewing + 1 day
    bot = w.tick()
    assert w.rr(rid)["status"] == "expired"
    assert bot.count_to(proposers[0]) == 0                    # booked broker: no wrong 'closed'
    assert bot.count_to(proposers[1]) == 1
    assert bot.count_to(holds[0]) == 0
    assert w.tick().calls == []


def test_g2_a_chosen_request_without_a_viewing_expires_by_age(w):
    """CB3 spec 9: expire_requests includes 'chosen'; with no booked viewing the plain expires_at applies."""
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=1)
    w.renter.choose_broker(rid, proposers[0])
    w.clock.advance(days=8)
    w.tick()
    assert w.rr(rid)["status"] == "expired"


def test_g2_two_close_paths_racing_still_send_one_message_each(w):
    sync = need("db.renter_owner", "sync_closed")
    rules = prod("renter.renter_rules")
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=1)
    w.clock.advance(days=8)
    rules.close_request_for(RENTER_TG, rid, w.clock.t) if w.rr(rid)["status"] in ("open", "proposed") else None
    w.match.expire_old_requests()
    sync(w.clock.t)
    bot = w.tick()
    sync(w.clock.t)
    bot2 = w.tick()
    for b in proposers:
        assert bot.count_to(b) + bot2.count_to(b) == 1, (b, bot.chat_ids(), bot2.chat_ids())
    assert bot.count_to(holds[0]) + bot2.count_to(holds[0]) == 0
    assert _both(w, rid, mr)[1] == "closed"


def test_g2_expiry_first_then_customer_close_does_not_double_notify(w):
    rules = prod("renter.renter_rules")
    rid, mr, proposers, holds = _proposed_scenario(w, n_proposers=2, holders=0)
    w.clock.advance(days=8)
    bot = w.tick()
    assert rules.close_request_for(RENTER_TG, rid, w.clock.t) in ("already_closed", "closed")
    bot2 = w.tick()
    for b in proposers:
        assert bot.count_to(b) + bot2.count_to(b) == 1


def test_g2_holding_a_slot_on_an_already_closed_renter_request_is_refused_and_silent(w):
    rules = prod("renter.renter_rules")
    w.broker(B1); w.broker(B2)
    rid, mr = w.renter_request()
    rules.close_request_for(RENTER_TG, rid, w.clock.t)
    result = w.match.hold_slot(mr, B1)
    assert result["kind"] in ("closed", "expired"), result
    assert w.responses(mr) == []
    bot = w.tick()
    assert bot.count_to(B1) == 0 and bot.count_to(B2) == 0


def test_g2_sync_survives_a_match_request_whose_renter_row_is_missing(w):
    sync = need("db.renter_owner", "sync_closed")
    cid = w.renter.VIRTUAL_CLIENT_PREFIX + "rr:doesnotexist"
    mr = w.match.create_match_request(w.PH, cid, "2PN Hải Châu")
    w.clock.advance(days=8)
    w.match.expire_old_requests()                 # closes it by age (sync_closed itself does not age-close)
    sync(w.clock.t)
    assert w.mr(mr)["status"] == "closed"
    bot = w.tick()
    assert _neg(bot) == []
    assert bot.count_to(w.PH) == 0


def test_pin_broker_to_broker_request_close_still_notifies_responders_and_owner(w):
    """Real-owner expiry keeps today's behaviour: the owner and every responder who held or proposed get one
    'closed' message (this is the branch that must not change)."""
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1); w.broker(B2)
    mr = w.real_request()
    w.propose(B1, mr)
    w.match.hold_slot(mr, B2)
    w.tick()
    w.clock.advance(days=8)
    bot = w.tick()
    assert bot.count_to(REQ_OWNER) == 1 and bot.count_to(B1) == 1 and bot.count_to(B2) == 1


# =====================================================================================================
# GROUP 3  receiver rule: ONE table, bot path and web path (section 8, D7, Q2 answer A)
# =====================================================================================================
BROKER_KINDS = ["free_exhausted", "free_fresh", "premium", "free_in_pilot"]
REQ_KINDS = ["renter", "broker"]
OK = True
# (receives_lead, hold_kind, proposal_http, trial_used_delta) -- the broker-to-broker half is TODAY's behaviour.
# TIERSPLIT 06/12 (365fe132, db/matching.py receiver_may_get_lead, db/trial.py TRIAL_TIER): RECEIVING a request is
# unlimited on every plan (Free included), check_trial gives (True, -1) and nothing is consumed; the 3 uses for life
# moved to POSTING (xbroker_post). So a Free receiver behaves like Premium here.
TABLE = {
    ("free_exhausted", "renter"): (OK, "held", 200, 0),
    ("free_fresh", "renter"): (OK, "held", 200, 0),
    ("premium", "renter"): (OK, "held", 200, 0),
    ("free_in_pilot", "renter"): (OK, "held", 200, 0),
    ("free_exhausted", "broker"): (OK, "held", 200, 0),
    ("free_fresh", "broker"): (OK, "held", 200, 0),
    ("premium", "broker"): (OK, "held", 200, 0),
    ("free_in_pilot", "broker"): (OK, "held", 200, 0),
}
# receiver_may_get_lead(broker) with no request (and with a broker-to-broker request): today's tuples
TODAY = {"free_exhausted": (True, None), "free_fresh": (True, None), "premium": (True, None),
         "free_in_pilot": (True, None)}
USED = {"free_exhausted": 3, "free_fresh": 0, "premium": 0, "free_in_pilot": 3}


def _receiver_world(w, bkind):
    w.broker(REQ_OWNER, tier="premium", listing=False)
    kwargs = {"free_exhausted": dict(trials_used=3), "free_fresh": dict(),
              "premium": dict(tier="premium"), "free_in_pilot": dict(trials_used=3)}[bkind]
    w.broker(B1, **kwargs)
    if bkind == "free_in_pilot":
        w.pilot(True)
    return B1


_seq = [0]


def _new_request(w, rkind):
    _seq[0] += 1
    if rkind == "renter":
        mr = w.renter_request(tg=RENTER_TG + _seq[0])[1]
        need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
        return mr
    return w.real_request()


@pytest.mark.parametrize("bkind", BROKER_KINDS)
def test_pin_receiver_rule_without_a_request_is_todays_rule(w, bkind):
    rule = need("db.matching", "receiver_may_get_lead")
    b = _receiver_world(w, bkind)
    assert tuple(rule(b)) == TODAY[bkind]
    assert w.trial_used(b) == USED[bkind]


@pytest.mark.parametrize("rkind", REQ_KINDS)
@pytest.mark.parametrize("bkind", BROKER_KINDS)
def test_g3_receiver_rule_given_the_request(w, bkind, rkind):
    rule = need("db.matching", "receiver_may_get_lead")
    b = _receiver_world(w, bkind)
    mr = _new_request(w, rkind)
    got = tuple(rule(b, w.mr(mr)))
    assert got == ((True, None) if rkind == "renter" else TODAY[bkind])
    assert tuple(rule(b, None)) == TODAY[bkind]                    # request=None keeps today's behaviour
    assert w.trial_used(b) == USED[bkind]


@pytest.mark.parametrize("rkind", REQ_KINDS)
@pytest.mark.parametrize("bkind", BROKER_KINDS)
def test_g3_bot_lead_goes_by_the_receiver_rule(w, bkind, rkind):
    feat = prod("broker_clients.feat_match")
    b = _receiver_world(w, bkind)
    mr = _new_request(w, rkind)
    expect_lead = TABLE[(bkind, rkind)][0]
    bot = FakeBot()
    sent = asyncio.run(feat.notify_matching_brokers(make_ctx(bot), mr))
    assert bot.count_to(b) == (1 if expect_lead else 0), bot.chat_ids()
    assert sent == (1 if expect_lead else 0)
    assert _neg(bot) == [] and bot.count_to(REQ_OWNER) == 0 and bot.count_to(RENTER_TG + _seq[0]) == 0
    assert w.trial_used(b) == USED[bkind]                              # a lead costs nothing


@pytest.mark.parametrize("rkind", REQ_KINDS)
@pytest.mark.parametrize("bkind", BROKER_KINDS)
def test_g3_bot_and_web_agree_on_holding_a_slot(w, bkind, rkind):
    from webapp import api
    b = _receiver_world(w, bkind)
    want = TABLE[(bkind, rkind)][1]
    bot_result = w.match.hold_slot(_new_request(w, rkind), b)
    web_body, web_code = api.hold_xbroker_slot(b, _new_request(w, rkind))
    assert bot_result["kind"] == want
    assert web_body["kind"] == want
    assert web_code == (200 if want == "held" else 403)


@pytest.mark.parametrize("rkind", REQ_KINDS)
@pytest.mark.parametrize("bkind", BROKER_KINDS)
def test_g3_proposal_and_trial_counter(w, bkind, rkind):
    from webapp import api
    b = _receiver_world(w, bkind)
    _lead, hold, http, delta = TABLE[(bkind, rkind)]
    used_before = w.trial_used(b)
    mr = _new_request(w, rkind)
    held = w.match.hold_slot(mr, b)
    assert held["kind"] == hold
    body, code = api.submit_propose(b, mr, [w.listings[b]])
    if http == 200:
        assert code == 200 and body.get("ok") is True
        assert len(w.responses(mr)) == 1
        assert w.match.propose_refusal(b, w.match.get_propose_request(mr), [w.listings[b]]) is None
    else:
        assert code != 200 and w.responses(mr) == []
    assert w.trial_used(b) - used_before == delta


def test_g3_requester_rule_virtual_owner_is_always_allowed(w):
    rule = need("db.matching", "requester_may_send_leads")
    assert rule(w.PH) is True                       # plan of the virtual owner is never read (it is Free)
    w.pilot(True)
    assert rule(w.PH) is True
    w.pilot(False)
    assert rule(w.PH) is True


def test_g3_requester_rule_for_real_requesters_follows_plan_and_trial_period(w):
    rule = need("db.matching", "requester_may_send_leads")
    w.broker(REQ_OWNER, tier="premium", listing=False); w.broker(B1, listing=False)
    assert rule(REQ_OWNER) is True
    assert rule(B1) is False                        # Free, pilot off: same as db.gate.requires_tier broadcast
    assert rule(-5) is False                        # a negative id that is not the virtual owner is just Free
    w.pilot(True)
    assert rule(B1) is True                         # the shared trial period lifts every Free broker


def test_pin_a_free_requester_still_cannot_push_a_broker_to_broker_lead(w):
    feat = prod("broker_clients.feat_match")
    w.broker(REQ_OWNER, listing=False); w.broker(B1)                # requester is Free, pilot off
    mr = w.real_request()
    bot = FakeBot()
    assert asyncio.run(feat.notify_matching_brokers(make_ctx(bot), mr)) == 0
    assert bot.calls == []


def test_g3_renter_lead_respects_the_lead_notification_off_switch(w):
    feat = prod("broker_clients.feat_match")
    w.broker(B1, notify_match=False); w.broker(B2)
    mr = w.renter_request()[1]
    bot = FakeBot()
    asyncio.run(feat.notify_matching_brokers(make_ctx(bot), mr))
    assert bot.count_to(B1) == 0 and bot.count_to(B2) == 1
    # the switch only stops the push: B1 can still open the proposal page by id and hold a slot
    assert w.match.hold_slot(mr, B1)["kind"] == "held"


def test_pin_broker_lead_respects_the_off_switch_too(w):
    feat = prod("broker_clients.feat_match")
    w.broker(REQ_OWNER, tier="premium", listing=False)
    w.broker(B1, notify_match=False); w.broker(B2)
    mr = w.real_request()
    bot = FakeBot()
    asyncio.run(feat.notify_matching_brokers(make_ctx(bot), mr))
    assert bot.count_to(B1) == 0 and bot.count_to(B2) == 1


def test_g3_renter_lead_goes_once_only_to_brokers_with_a_matching_listing_who_have_not_engaged(w):
    feat = prod("broker_clients.feat_match")
    w.broker(B1); w.broker(B2); w.broker(B3)
    w.broker(B4, listing=False)
    w.db.create_listing(B4, status="submitted", parsed={"price_vnd": 40_000_000, "bedrooms": 5, "district": "Sơn Trà"},
                        raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    mr = w.renter_request()[1]
    assert w.match.hold_slot(mr, B3)["kind"] == "held"            # B3 already engaged
    bot = FakeBot()
    ctx = make_ctx(bot)
    asyncio.run(feat.notify_matching_brokers(ctx, mr))
    asyncio.run(feat.notify_matching_brokers(ctx, mr))            # a second scan must not repeat
    assert bot.count_to(B1) == 1 and bot.count_to(B2) == 1
    assert bot.count_to(B3) == 0 and bot.count_to(B4) == 0
    assert _neg(bot) == []


# =====================================================================================================
# GROUP 4  the renter's own cap (addendum): max_brokers 3 / 5 / 10, garbage means 5
# =====================================================================================================
MISSING = object()
# LEADPRIO L6 (owner 2/11): the cap is fixed at 5; the 3 and 10 cases are gone, a stored 3/10 is only garbage now.
CAP_CASES = [(5, 5), (MISSING, 5), (None, 5), ("abc", 5), (0, 5), (-1, 5), (4, 5), (7, 5),
             (100, 5), (True, 5), (3.5, 5), ([], 5), ({}, 5)]
CAP_IDS = ["5", "missing", "none", "abc", "zero", "minus1", "four", "seven", "hundred", "true",
           "float", "list", "dict"]


def _cap_request(w, value, n=13):
    w.broker(REQ_OWNER, tier="premium", listing=False)
    brokers = [6000 + i for i in range(n)]
    for b in brokers:
        w.broker(b)
    fields = {} if value is MISSING else {"max_brokers": value}
    rid, mr = w.renter_request(fields=fields)
    return rid, mr, brokers


@pytest.mark.parametrize("path_name", ["bot", "web"])
@pytest.mark.parametrize("value,cap", CAP_CASES, ids=CAP_IDS)
def test_g4_cap_decides_who_gets_a_slot_and_who_waits(w, value, cap, path_name):
    from webapp import api
    rid, mr, brokers = _cap_request(w, value)
    kinds = []
    for b in brokers:
        if path_name == "bot":
            kinds.append(w.match.hold_slot(mr, b)["kind"])
        else:
            body, code = api.hold_xbroker_slot(b, mr)
            assert code == 200, body
            kinds.append(body["kind"])
    assert kinds[:cap] == ["held"] * cap, kinds
    assert kinds[cap:] == ["full"] * (len(brokers) - cap), kinds
    waiting = w.q("SELECT broker_id FROM match_waitlist WHERE request_id=? ORDER BY asked_at, broker_id", mr)
    assert sorted(r["broker_id"] for r in waiting) == sorted(brokers[cap:])
    assert len(w.responses(mr)) == cap


@pytest.mark.parametrize("value,cap", CAP_CASES, ids=CAP_IDS)
def test_g4_request_flips_to_matched_exactly_at_the_cap(w, value, cap):
    feat = prod("broker_clients.feat_match")
    rid, mr, brokers = _cap_request(w, value, n=1)
    bot = FakeBot()
    for n in range(1, cap):
        asyncio.run(feat._notify_new_response(make_ctx(bot), w.mr(mr), n))
        assert w.mr(mr)["status"] == "open", (n, cap)
    asyncio.run(feat._notify_new_response(make_ctx(bot), w.mr(mr), cap))
    assert w.mr(mr)["status"] == "matched"
    assert bot.calls == []                                          # the virtual owner gets nothing


@pytest.mark.parametrize("value", ["10", "3", " 5 "])
def test_g4_a_string_cap_never_crashes_and_is_a_number_the_renter_could_choose(w, value):
    """Spec: 'missing or invalid means 5'; it does not say whether the string '3' is valid. Either reading is
    accepted (5 or the number in the string), but nothing may crash and the cap must be a valid choice."""
    rid, mr, brokers = _cap_request(w, value, n=12)
    kinds = [w.match.hold_slot(mr, b)["kind"] for b in brokers]
    cap = kinds.count("held")
    assert cap == 5
    assert kinds == ["held"] * cap + ["full"] * (len(brokers) - cap)


@pytest.mark.parametrize("value,expect", [(MISSING, "open")], ids=["default5"])
def test_g4_end_to_end_three_proposals_flip_a_cap_of_three_but_not_the_default(w, value, expect):
    rid, mr, brokers = _cap_request(w, value, n=3)
    need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
    for b in brokers:
        hold, body, code = w.propose(b, mr)
        assert code == 200
    bot = w.tick()
    assert w.mr(mr)["status"] == expect
    assert _neg(bot) == [] and bot.count_to(RENTER_TG) == 0


def test_pin_broker_to_broker_requests_keep_the_fixed_cap_of_three(w):
    feat = prod("broker_clients.feat_match")
    w.broker(REQ_OWNER, tier="premium", listing=False)
    brokers = [6100 + i for i in range(5)]
    for b in brokers:
        w.broker(b)
    mr = w.real_request()
    kinds = [w.match.hold_slot(mr, b)["kind"] for b in brokers]
    assert kinds == ["held", "held", "held", "full", "full"]
    bot = FakeBot()
    asyncio.run(feat._notify_new_response(make_ctx(bot), w.mr(mr), 2))
    assert w.mr(mr)["status"] == "open" and bot.count_to(REQ_OWNER) == 1
    asyncio.run(feat._notify_new_response(make_ctx(bot), w.mr(mr), 3))
    assert w.mr(mr)["status"] == "matched"


# =====================================================================================================
# GROUP 5  send queue (section 9.3): pacing, 429, Forbidden, give-up, one row per (request, broker, kind)
# =====================================================================================================
class Sender:
    """send(chat_id, payload) fake. attempts/ok log the FAKE clock time of each call."""

    def __init__(self, clock):
        self.clock, self.attempts, self.ok, self.script = clock, [], [], {}

    async def __call__(self, chat_id, payload=None, *_a, **_k):
        self.attempts.append((self.clock.t, chat_id))
        todo = self.script.get(chat_id)
        if todo:
            exc = todo.pop(0)
            if exc is not None:
                raise exc
        self.ok.append((self.clock.t, chat_id))

    def calls_to(self, chat_id):
        return [a for a in self.attempts if a[1] == chat_id]


def _enq(w, request_id="rr:q1", broker=7001, kind="lead"):
    return need("db.send_queue", "enqueue")(kind, request_id, broker, {"text": "hello"}, now=w.clock.t)


def _due(w, sender):
    return run(need("db.send_queue", "send_due")(sender, now=w.clock.t))


def _rows(w):
    return w.q("SELECT * FROM send_queue ORDER BY id")


def test_g5_table_has_the_columns_and_a_unique_key_per_request_broker_kind(w):
    cols = {r["name"] for r in w.q("PRAGMA table_info(send_queue)")}
    assert {"id", "kind", "request_id", "broker_id", "payload", "status", "attempts", "next_try_at",
            "sent_at"} <= cols, cols
    assert _enq(w)
    assert not _enq(w)                                              # same (request, broker, kind): a lead is not requeued
    assert len(_rows(w)) == 1
    assert _enq(w, kind="reminder")                                 # another kind is another row
    assert _enq(w, broker=7002)
    assert _enq(w, request_id="rr:q2")
    assert len(_rows(w)) == 4
    assert {r["status"] for r in _rows(w)} == {"queued"}


def test_g5_a_sent_row_is_not_resent_by_ticks_and_a_13d_requeue_reuses_the_same_row(w):
    """13d: unique (request, broker, kind). A sent row stays sent through plain ticks; only an explicit enqueue
    (ask again / remind again / second cancel) puts the SAME row back to queued with the new payload."""
    s = Sender(w.clock)
    _enq(w, kind="renter_viewing_cancelled")
    _due(w, s)
    row = _rows(w)[0]
    assert row["status"] == "sent" and row["sent_at"] == w.clock.t
    assert s.ok == [(w.clock.t, 7001)]
    w.clock.advance(hours=1)
    _due(w, s)
    _due(w, s)
    assert len(s.attempts) == 1 and len(_rows(w)) == 1 and _rows(w)[0]["status"] == "sent"   # ticks never resend
    need("db.send_queue", "enqueue")("renter_viewing_cancelled", "rr:q1", 7001, {"text": "second"}, now=w.clock.t)
    rows = _rows(w)
    assert len(rows) == 1 and rows[0]["id"] == row["id"]              # same row, no second one
    assert rows[0]["status"] == "queued" and rows[0]["sent_at"] is None
    assert "second" in rows[0]["payload"]                              # new payload
    _due(w, s)
    assert len(s.attempts) == 2 and _rows(w)[0]["status"] == "sent"   # and it goes out once more


@pytest.mark.parametrize("kind", ["lead", "reminder"])   # renter_lead has its own send rule (renter_scan.py)
def test_g5_a_sent_row_of_any_other_kind_is_never_queued_again(w, kind):
    """13d requeues only renter_viewing_ask, renter_viewing_nudge and renter_viewing_cancelled. Any other kind keeps
    the old rule: once a row exists, even sent, enqueue returns False and nothing goes out a second time."""
    s = Sender(w.clock)
    assert _enq(w, kind=kind)
    _due(w, s)
    row = _rows(w)[0]
    assert row["status"] == "sent" and len(s.attempts) == 1
    w.clock.advance(hours=1)
    send = need("db.send_queue", "enqueue")
    assert send(kind, "rr:q1", 7001, {"text": "second"}, now=w.clock.t) is False
    rows = _rows(w)
    assert len(rows) == 1 and rows[0]["status"] == "sent" and rows[0]["sent_at"] == row["sent_at"]
    assert "second" not in rows[0]["payload"], "the payload of a sent row is not rewritten"
    _due(w, s)
    assert len(s.attempts) == 1, "never sent a second time"


def test_g5_a_queued_lead_keeps_its_first_payload(w):
    assert _enq(w)
    assert need("db.send_queue", "enqueue")("lead", "rr:q1", 7001, {"text": "other"}, now=w.clock.t) is False
    assert "hello" in _rows(w)[0]["payload"] and "other" not in _rows(w)[0]["payload"]


def test_g5_overall_pace_is_at_most_25_per_second(w):
    s = Sender(w.clock)
    for i in range(60):
        _enq(w, broker=7100 + i)
    t0 = w.clock.t
    for _ in range(300):
        _due(w, s)
        if len(s.ok) >= 60:
            break
        w.clock.advance(seconds=0.2)
    assert len(s.ok) == 60, len(s.ok)
    assert sorted(c for _t, c in s.ok) == [7100 + i for i in range(60)]          # each exactly once
    times = [t for t, _c in s.ok]
    assert times[0] == t0                                           # a first slice goes out at once
    for t in times:
        assert len([x for x in times if t <= x < t + 1.0]) <= 25, "more than 25 sends inside one second"
    assert all(r["status"] == "sent" for r in _rows(w))


def test_g5_one_message_per_chat_per_second(w):
    s = Sender(w.clock)
    for i in range(3):
        _enq(w, request_id=f"rr:same{i}", broker=7200)
    for _ in range(100):
        _due(w, s)
        if len(s.ok) >= 3:
            break
        w.clock.advance(seconds=0.25)
    times = [t for t, _c in s.ok]
    assert len(times) == 3
    assert all(b - a >= 0.999 for a, b in zip(times, times[1:])), times


def test_g5_429_waits_exactly_the_given_seconds_then_sends_once(w):
    from telegram.error import RetryAfter
    s = Sender(w.clock)
    s.script[7300] = [RetryAfter(3), None]
    _enq(w, broker=7300)
    t = w.clock.t
    _due(w, s)
    row = _rows(w)[0]
    assert row["status"] == "queued" and len(s.attempts) == 1 and not s.ok
    assert t + 3 - 1e-6 <= row["next_try_at"] <= t + 4, row["next_try_at"] - t
    w.clock.t = t + 2.9
    _due(w, s)
    assert len(s.attempts) == 1                                     # still waiting
    w.clock.t = t + 4.5
    _due(w, s)
    assert len(s.ok) == 1 and _rows(w)[0]["status"] == "sent"
    _due(w, s)
    assert len(s.ok) == 1


@pytest.mark.parametrize("which", ["forbidden", "chat_not_found"])
def test_g5_forbidden_and_chat_not_found_fail_at_once_and_never_retry(w, which):
    from telegram.error import BadRequest, Forbidden
    s = Sender(w.clock)
    exc = Forbidden("bot was blocked by the user") if which == "forbidden" else BadRequest("Chat not found")
    s.script[7400] = [exc, None, None]
    _enq(w, broker=7400)
    _enq(w, broker=7401)
    for _ in range(4):
        _due(w, s)
        w.clock.advance(hours=1)
    assert len(s.calls_to(7400)) == 1
    rows = {r["broker_id"]: r for r in _rows(w)}
    assert rows[7400]["status"] == "failed" and rows[7401]["status"] == "sent"


@pytest.mark.parametrize("which", ["network", "runtime"])
def test_g5_other_errors_retry_and_give_up_after_five_attempts(w, which):
    from telegram.error import NetworkError
    s = Sender(w.clock)
    boom = (lambda: NetworkError("boom")) if which == "network" else (lambda: RuntimeError("boom"))
    s.script[7500] = [boom() for _ in range(20)]
    _enq(w, broker=7500)
    for _ in range(15):
        _due(w, s)
        w.clock.advance(hours=1)
    assert len(s.calls_to(7500)) == 5, len(s.calls_to(7500))
    row = _rows(w)[0]
    assert row["status"] == "failed" and row["attempts"] == 5 and row["sent_at"] is None


def test_g5_a_failed_row_for_one_broker_does_not_hold_back_the_others(w):
    from telegram.error import NetworkError
    s = Sender(w.clock)
    s.script[7600] = [NetworkError("x")] * 20
    _enq(w, broker=7600)
    for i in range(5):
        _enq(w, broker=7610 + i)
    for _ in range(12):
        _due(w, s)
        w.clock.advance(seconds=2)
    assert sorted(c for _t, c in s.ok) == [7610 + i for i in range(5)]


def test_g5_nothing_is_ever_sent_to_the_virtual_owner(w):
    s = Sender(w.clock)
    try:
        _enq(w, broker=w.PH)          # refusing at enqueue (False or an exception) is as good as skipping later
    except Exception:
        pass
    _enq(w, broker=7700)
    for _ in range(3):
        _due(w, s)
        w.clock.advance(seconds=2)
    assert s.calls_to(w.PH) == []
    assert [r for r in _rows(w) if r["broker_id"] == w.PH and r["status"] == "sent"] == []
    assert len(s.ok) == 1


# =====================================================================================================
# GROUP 6  CB2a sends nothing about renter requests and adds no kind to renter_message_queue (R14)
# =====================================================================================================
def test_g6_whole_cb2a_flow_adds_no_renter_queue_row_and_no_customer_message(w, monkeypatch):
    w.broker(REQ_OWNER, tier="premium")
    for b in (B1, B2, B3):
        w.broker(b)
    rid, mr = w.renter_request()
    w.renter.queue_message(RENTER_TG, "renter_request_created", {"request_id": rid}, request_id=rid)
    before = w.q("SELECT * FROM renter_message_queue ORDER BY id")
    assert len(before) == 1

    def _forbidden(*_a, **_k):
        raise AssertionError("CB2a must not enqueue a renter message")
    monkeypatch.setattr(w.renter, "queue_message", _forbidden)

    feat = prod("broker_clients.feat_match")
    bots = []
    bot = FakeBot()
    asyncio.run(feat.notify_matching_brokers(make_ctx(bot), mr))
    bots.append(bot)
    w.propose(B1, mr); w.propose(B2, mr)
    w.match.hold_slot(mr, B3)
    bots.append(w.tick())
    w.match.mark_requirement_changed(w.renter.VIRTUAL_CLIENT_PREFIX + rid, {"budget_max"})
    w.clock.advance(seconds=400)
    bots.append(w.tick())
    prod("renter.renter_rules").close_request_for(RENTER_TG, rid, w.clock.t)
    bots.append(w.tick())
    w.clock.advance(days=8)
    bots.append(w.tick())
    assert w.q("SELECT * FROM renter_message_queue ORDER BY id") == before          # untouched, not consumed
    kinds = {r["kind"] for r in w.q("SELECT kind FROM renter_message_queue")}
    assert kinds <= {"renter_request_created"}
    for b in bots:
        assert b.count_to(RENTER_TG) == 0 and _neg(b) == []
    assert bots[0].count_to(B1) + bots[0].count_to(B2) + bots[0].count_to(B3) == 3   # brokers are told, once each


def test_g6_the_new_modules_never_write_to_the_renter_message_queue():
    import ast
    import inspect
    for name in ("db.renter_owner", "db.send_queue"):      # code only: comments and docstrings do not count
        tree = ast.parse(inspect.getsource(prod(name)))
        docs = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = getattr(node, "body", [])
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                    docs.add(id(body[0].value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                assert node.id != "queue_message", name
            elif isinstance(node, ast.Attribute):
                assert node.attr != "queue_message", name
            elif isinstance(node, ast.alias):
                assert node.name != "queue_message", name
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                assert "renter_message_queue" not in node.value, name


# =====================================================================================================
# Added 30/10/2026 to kill surviving mutants (M25a, M13b, M53b, M60, M61a, M61b)
# =====================================================================================================
def test_g2_request_closes_exactly_at_expires_at(w):
    """Coordinator decision 30/10: expires_at <= now closes. One tick earlier stays open, the exact mark closes."""
    sync = need("db.renter_owner", "sync_closed")
    w.broker(REQ_OWNER)
    rid, mr = w.renter_request()
    exp = w.rr(rid)["expires_at"]
    w.clock.t = exp - 1
    sync(w.clock.t)
    assert _both(w, rid, mr)[:2] == ("proposed", "open")
    w.clock.t = exp
    sync(w.clock.t)
    status, mstatus, reason = _both(w, rid, mr)
    assert status == "expired" and mstatus == "closed" and reason == "expired"


def test_g1_slot_reopened_for_a_renter_request_posts_nothing_to_the_old_group(w, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "BROKER_GROUP_ID", str(GROUP_ID))
    w.broker(REQ_OWNER, tier="premium"); w.broker(B1); w.broker(B2)
    rid, mr = w.renter_request()
    w.match.hold_slot(mr, B1)
    w.match.hold_slot(mr, B2)
    w.db.queue_notification("slot_reopened", request_id=mr,
                            payload={"summary": "x", "released_broker_id": B1, "reason": "expired"})
    bot = w.tick(release=False)
    assert bot.to(GROUP_ID) == [] and bot.to(GROUP_ID, "edit_message_text") == []
    assert _neg(bot) == [], bot.chat_ids()
    assert bot.count_to(RENTER_TG) == 0


def test_g5_send_due_never_sleeps(w, monkeypatch):
    import time as _time

    def _boom(*_a, **_k):
        raise AssertionError("send_due must not sleep")

    async def _aboom(*_a, **_k):
        raise AssertionError("send_due must not sleep")
    monkeypatch.setattr(_time, "sleep", _boom)
    monkeypatch.setattr(asyncio, "sleep", _aboom)
    s = Sender(w.clock)
    for i in range(3):
        _enq(w, broker=7800 + i)
    _due(w, s)
    assert sorted(c for _t, c in s.ok) == [7800, 7801, 7802]


def test_g5_a_failing_first_row_does_not_stop_the_same_slice(w):
    from telegram.error import NetworkError
    s = Sender(w.clock)
    s.script[7900] = [NetworkError("x")] * 5
    _enq(w, broker=7900)                      # smallest id, fails
    for i in range(5):
        _enq(w, broker=7910 + i)
    _due(w, s)                                # ONE call
    assert sorted(c for _t, c in s.ok) == [7910 + i for i in range(5)]


def test_g5_a_row_already_in_the_table_for_the_virtual_owner_is_never_sent(w):
    s = Sender(w.clock)
    _enq(w, broker=7950)
    from contextlib import closing
    import sqlite3
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("INSERT INTO send_queue (kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                     " VALUES ('lead','rr:raw',?, '{}', 'queued', 0, ?)", (w.PH, w.clock.t))
        conn.commit()
    for _ in range(3):
        _due(w, s)
        w.clock.advance(seconds=2)
    assert s.calls_to(w.PH) == []
    assert [c for _t, c in s.ok] == [7950]


def test_g5_enqueue_for_the_virtual_owner_leaves_no_row(w):
    try:
        res = _enq(w, broker=w.PH)
        assert not res
    except Exception:
        pass                                  # raising is as good as refusing
    assert [r for r in _rows(w) if r["broker_id"] == w.PH] == []
