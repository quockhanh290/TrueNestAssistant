"""CONSENTGATE review round 1 (04/12/2026): one test per defect the code review found.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

Each test names the rule it guards. Choices made where the review left a detail open:
- 2/3/9: bot._outbox_send_job is driven with a recording bot; broker_clients.feat_match.send_outbox_notifications
  is replaced by a counter so only the consent rows are in play.
- 4: "no write, no brokers scan" is measured with a SQLite trace on every connection db.consent opens
  (db.consent.connect wrapped): after the rule is on and the broker agreed, calling state() again runs no
  INSERT/UPDATE/DELETE/CREATE and no statement that reads the brokers table.
- 6/7: bot._group_intake is driven directly; core.group_intake.relay (the old path) is replaced by a recorder.
- 8: the Telegram Business update goes through broker_clients.feat_secretary.on_business_update (the real handler).
  A control broker who agreed gets the same customer text stored, so the red is the consent rule, not the parser.
- 9: the broker's language is the Telegram language_code in the initData of the POST that agreed (the same rule the
  gate uses: "en" -> en, anything else -> vi); the consent_ok row must carry it to the T-THANKS send.
- 10: rows of ops_counters whose name or day contains the broker id.
"""
import asyncio
import hashlib
import hmac
import json
import logging
import pathlib
import sqlite3
import sys
import time
import types
from contextlib import closing
from urllib.parse import urlencode

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import (  # noqa: E402
    BROKER_TOKEN, DAY, HOUR, L, NEWB, STRANGER, T, T0, RecBot, app, consent, count, flag_off, need_fn, new_broker,
    prod, rule_on, rw, spec_sentences, versions, vn_ts,
)

CUSTOMER = 9200001
CONN_ID = "bc-consent-1"
NEED_TEXT = "Em cần thuê căn hộ 2 phòng ngủ ở Sơn Trà, giá khoảng 12 triệu một tháng"


def good_body():
    tos, privacy = versions()
    return {"tos_version": tos, "privacy_version": privacy, "checks": {"tos": True, "privacy": True}}


def outbox(rw, ntype, uid):
    try:
        rows = rw.q("SELECT payload FROM outbox_notifications WHERE ntype=?", ntype)
    except sqlite3.OperationalError:
        return []
    return [r for r in rows if json.loads(r["payload"] or "{}").get("broker_id") == uid]


def run_outbox_job(monkeypatch, bot):
    """One tick of bot._outbox_send_job; returns how many times feat_match.send_outbox_notifications ran."""
    import bot as bot_module
    calls = []

    async def fake_send(ctx):
        calls.append(1)

    monkeypatch.setattr(bot_module.feat_match, "send_outbox_notifications", fake_send)
    asyncio.run(bot_module._outbox_send_job(types.SimpleNamespace(bot=bot)))
    return len(calls)


def sign_init(uid, lang):
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_test",
            "user": json.dumps({"id": uid, "first_name": "T", "language_code": lang}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", BROKER_TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


# 1 ----------------------------------------------------------------------------------------------------------------
def test_1_flag_off_agreeing_queues_no_consent_ok_and_flag_on_queues_it_once(rw, app):
    rw.named_broker(L)
    flag_off(rw)
    code, _ = app.call("POST", "/api/terms/accept", uid=L, token=BROKER_TOKEN, body=good_body())
    assert code == 200
    assert outbox(rw, "consent_ok", L) == [], "flag off: the bot must not thank / onboard anyone"
    new_broker(rw)
    for _ in range(2):
        code, _ = app.call("POST", "/api/terms/accept", uid=NEWB, token=BROKER_TOKEN, body=good_body())
        assert code == 200
    assert len(outbox(rw, "consent_ok", NEWB)) == 1


# 2 ----------------------------------------------------------------------------------------------------------------
class ForbiddenBot(RecBot):
    async def send_message(self, chat_id=None, text=None, **kw):
        from telegram.error import Forbidden
        self._record("send_message", dict(kw, chat_id=chat_id, text=text))
        raise Forbidden("Forbidden: bot was blocked by the user")


def test_2_a_blocked_broker_does_not_stop_the_outbox_and_is_not_retried_forever(rw, monkeypatch):
    new_broker(rw)
    prod("db").queue_notification("consent_ok", payload={"broker_id": NEWB})
    bot = ForbiddenBot()
    ran = run_outbox_job(monkeypatch, bot)
    assert len(bot.sends(NEWB)) == 1
    assert ran == 1, "the ordinary outbox (feat_match.send_outbox_notifications) must still run in the same tick"
    rw.clock.advance(5)
    ran = run_outbox_job(monkeypatch, bot)
    assert len(bot.sends(NEWB)) == 1, "a Forbidden row is finished, not released for the next tick"
    assert ran == 1


# 3 ----------------------------------------------------------------------------------------------------------------
def test_3_a_grace_reminder_is_not_sent_to_a_broker_who_agreed_meanwhile(rw, monkeypatch):
    rw.named_broker(L)
    rw.clock.advance(DAY)
    since = rule_on(rw)
    prod("db").queue_notification("consent_grace", payload={"broker_id": L, "deadline": since + 7 * DAY})
    consent().accept(L, *versions())
    rw.clock.advance(6 * DAY)          # the day-5 reminder is due too
    bot = RecBot()
    run_outbox_job(monkeypatch, bot)
    assert bot.sends(L) == [], [c["text"] for c in bot.sends(L)]


# 4 ----------------------------------------------------------------------------------------------------------------
def test_4_state_of_an_agreed_broker_writes_nothing_and_does_not_scan_brokers(rw, monkeypatch):
    mod = consent()
    new_broker(rw)
    mod.accept(NEWB, *versions())
    assert mod.state(NEWB) == "ok"
    statements = []
    real_connect = mod.connect

    def traced(*a, **k):
        conn = real_connect(*a, **k)
        conn.set_trace_callback(statements.append)
        return conn

    monkeypatch.setattr(mod, "connect", traced)
    ops_before = count(rw, "ops_counters")
    for _ in range(3):
        assert mod.state(NEWB) == "ok"
    writes = [s for s in statements if s.lstrip().split(" ", 1)[0].upper() in ("INSERT", "UPDATE", "DELETE",
                                                                                 "CREATE", "REPLACE")]
    scans = [s for s in statements if "brokers" in s.lower().replace("broker_", "")]
    assert writes == [], writes
    assert scans == [], f"state() read the brokers table {len(scans)} times in 3 calls"
    assert count(rw, "ops_counters") == ops_before


# 5 ----------------------------------------------------------------------------------------------------------------
def test_5_accept_on_a_fresh_database_creates_the_fee_table_append_only(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DROP TABLE IF EXISTS broker_terms_acceptance")
        conn.commit()
    new_broker(rw)
    consent().accept(NEWB, *versions())
    triggers = {r["name"] for r in rw.q(
        "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='broker_terms_acceptance'")}
    assert {"broker_terms_acceptance_no_update", "broker_terms_acceptance_no_delete"} <= triggers, triggers
    with closing(sqlite3.connect(rw.path)) as conn:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM broker_terms_acceptance")
            conn.commit()


# 6 / 7 ------------------------------------------------------------------------------------------------------------
def _relay_recorder(monkeypatch):
    from core import group_intake
    seen = []

    async def fake_relay(update, context, **kw):
        seen.append(update)

    monkeypatch.setattr(group_intake, "relay", fake_relay)
    return seen


def _group_update(bot, uid):
    from telegram import Update
    return Update.de_json({"update_id": 880001, "message": {
        "message_id": 41, "date": int(T0), "chat": {"id": -100555000, "type": "supergroup", "title": "MG"},
        "from": {"id": uid, "is_bot": False, "first_name": "Khach", "language_code": "vi"},
        "text": "Cho thuê căn 2PN Sơn Trà 12 triệu"}}, bot)


def _nudge_rows(rw, uid):
    try:
        return [r for r in rw.q("SELECT name, day FROM ops_counters")
                if str(uid) in str(r["name"]) or str(uid) in str(r["day"])]
    except sqlite3.OperationalError:
        return []


def test_6_a_group_member_who_is_not_a_broker_keeps_the_old_path(rw, monkeypatch, caplog):
    import bot as bot_module
    rule_on(rw)
    rw.clock.advance(HOUR)
    seen = _relay_recorder(monkeypatch)
    bot = RecBot()
    caplog.set_level(logging.WARNING)
    asyncio.run(bot_module._group_intake(_group_update(bot, STRANGER),
                                         types.SimpleNamespace(bot=bot, user_data={}, application=None)))
    assert bot.sends(STRANGER) == [], "no consent DM to someone who is not a broker"
    assert _nudge_rows(rw, STRANGER) == []
    assert len(seen) == 1, "the old «not registered» path (group_intake.relay) must still run"
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_7_an_update_without_a_user_breaks_neither_the_gate_nor_group_intake(rw, monkeypatch):
    import bot as bot_module
    from telegram import Update
    rule_on(rw)
    _relay_recorder(monkeypatch)
    bot = RecBot()
    upd = Update.de_json({"update_id": 880002, "channel_post": {
        "message_id": 3, "date": int(T0), "chat": {"id": -100777999, "type": "channel", "title": "Kênh"},
        "text": "tin kênh"}}, bot)
    assert upd.effective_user is None
    ctx = types.SimpleNamespace(bot=bot, user_data={}, chat_data={}, application=None, args=[])
    asyncio.run(prod("account.consent_gate").gate(upd, ctx))
    asyncio.run(bot_module._group_intake(upd, ctx))
    assert bot.calls == []


# 8 ----------------------------------------------------------------------------------------------------------------
def _business_message(uid):
    from telegram import Update
    bot = RecBot()
    secretary = prod("db.secretary")
    res = secretary.register_connection({"id": f"{CONN_ID}-{uid}", "user_id": uid, "user_chat_id": uid,
                                         "is_enabled": True, "can_reply": True, "rights": {}})
    assert res["result"] in ("enabled", "updated"), res
    upd = Update.de_json({"update_id": 880100 + uid % 100, "business_message": {
        "message_id": 9, "date": int(T0), "business_connection_id": f"{CONN_ID}-{uid}",
        "chat": {"id": CUSTOMER, "type": "private", "first_name": "Khách"},
        "from": {"id": CUSTOMER, "is_bot": False, "first_name": "Khách"}, "text": NEED_TEXT}}, bot)
    from broker_clients import feat_secretary
    from telegram.ext import ApplicationHandlerStop
    try:
        asyncio.run(feat_secretary.on_business_update(upd, types.SimpleNamespace(bot=bot)))
    except ApplicationHandlerStop:
        pass


def _inbox(rw, uid):
    try:
        return rw.q("SELECT i.text FROM business_inbox i JOIN business_connections c "
                    "ON c.connection_id = i.connection_id WHERE c.broker_id=?", uid)
    except sqlite3.OperationalError:
        return []


def test_8_the_secretary_stores_no_customer_text_for_a_broker_who_must_agree(rw, monkeypatch):
    # SECRETARY2 05/12: the secretary only runs for SECRETARY_TEST_IDS, so the two test brokers are put on that list.
    from core import config
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", {T, NEWB})
    from db import secretary_auto        # SECEMBER 14/12 (Khanh): the secretary is Premium only
    monkeypatch.setattr(secretary_auto, "is_premium", lambda *a, **k: True)
    new_broker(rw)
    rw.named_broker(T)
    consent().accept(T, *versions())
    _business_message(T)
    assert len(_inbox(rw, T)) == 1, "control: an agreed broker's customer text is stored (the text is a need)"
    assert consent().state(NEWB) == "required"
    _business_message(NEWB)
    assert _inbox(rw, NEWB) == [], "D3: nothing is kept before the broker agrees"


# 9 ----------------------------------------------------------------------------------------------------------------
def test_9_t_thanks_is_sent_in_the_language_of_the_broker(rw, app, monkeypatch):
    new_broker(rw)
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "en"), body=good_body())
    assert code == 200
    bot = RecBot()
    run_outbox_job(monkeypatch, bot)
    vi, en = spec_sentences()["T-THANKS"]
    import bot as bot_module
    # TERMSLANG 07/07 -> Khanh 09/12 bỏ TERMSLANG: the bot speaks brokers.ui_lang; this broker never chose English
    # (the body sends no lang; Telegram «en» is ignored), so Vietnamese. CONSENTFIX 08/12: the pronoun question follows.
    assert [c["text"] for c in bot.sends(NEWB)] == [vi, bot_module._onboard2_greeting(NEWB)[0]]


# 10 ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("channel", ["zalo", "grace"])
def test_10_daily_nudges_keep_one_row_per_channel(rw, channel):
    due = need_fn(consent(), "nudge_due")
    rw.named_broker(L)
    for day in range(3):
        assert due(L, channel, now=vn_ts(day, 9)) is True
    rows = _nudge_rows(rw, L)
    assert len(rows) <= 1, rows
