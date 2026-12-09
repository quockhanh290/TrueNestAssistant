"""ADMINSETTINGS (Khanh 04/12/2026): 8 knobs that were module constants are now admin settings (db/settings.py).

Rule for every key: the default equals the value that ran before (behaviour unchanged), an edit changes the
behaviour, and a value outside the range is refused. The labels are Vietnamese only and wait for Khanh's approval.
Run: python -m pytest tests/test_admin_settings_0412.py -q --timeout=120
"""
import asyncio
import datetime as dt
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import config  # noqa: E402
from core.flood_gate import FloodCounter  # noqa: E402
from db import bridge_links, broker_terms, deals, gate, kho_age, listing_rules, notify, public_stock  # noqa: E402
from db import referral, settings, share, vntime  # noqa: E402
from db.settings import SettingError  # noqa: E402

ADMIN = 777


@pytest.fixture(autouse=True)
def _admin(monkeypatch, tmp_path):
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s.db"))     # one database per test: no setting leaks over
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    settings._cache.clear()
    yield
    settings._cache.clear()


def put(key, value):
    return settings.set(key, value, ADMIN)


# key -> (default, lo, hi); the default is what the code used before the setting existed
NEW_KEYS = {
    "DEBT_GRACE_DAYS": (7, 3, 30),                         # db/deals.py:586
    "KHO_WEB_PER_MINUTE": (60, 10, 1000),                  # webapp/kho_public.py:23
    "RENTER_API_PER_MINUTE": (120, 20, 2000),              # webapp/server.py:419
    "BROKER_FLOOD_LIMIT": (60, 10, 1000),                  # bot.py:2534
    "FLOOD_LIMIT": (20, 5, 500),                           # renter/feat_renter.py:1898
    "KHO_QUALITY_MIN": (65, 30, 95),                       # db/public_stock.py:21
    "KHO_REMIND_DAYS": (2, 1, 14),                         # db/kho_age.py:26
    "KHO_HIDE_DAYS": (3, 1, 14),                           # db/kho_age.py:27
    "CALL_QUIET_START": (23, 18, 23),                      # db/share.py:859
    "CALL_QUIET_END": (6, 0, 9),
    "DRAFT_REMIND_START": (7, 0, 12),                      # intake/feat_bridge.py:466
    "DRAFT_REMIND_END": (21, 13, 23),
    "PREMIUM_EXPIRY_NOTICE_DAYS": (2, 1, 14),              # db/premium.py:8
    "REFERRAL_REWARD_DAYS": (30, 1, 60),                   # db/referral.py:21
    "REFERRAL_MAX_STACK": (3, 1, 6),                       # db/referral.py:20
    "REFERRAL_QUALIFY_AGE_DAYS": (7, 3, 30),               # db/referral.py:19
}


@pytest.mark.parametrize("key", sorted(NEW_KEYS))
def test_default_is_the_old_constant_and_range_is_enforced(key):
    default, lo, hi = NEW_KEYS[key]
    assert settings.get(key) == default
    assert settings.describe_one(key)["default"] == default if hasattr(settings, "describe_one") else True
    for bad in (lo - 1, hi + 1):
        with pytest.raises(SettingError) as e:
            put(key, bad)
        assert e.value.code == "out_of_range"
    put(key, hi)
    assert settings.get(key) == hi
    put(key, lo)
    assert settings.get(key) == lo


def test_switches_default_on_and_text_notices_default_empty():
    for key in ("DEBTGATE_ENABLED", "BRIDGE_ZALO_ENABLED", "BRIDGE_WA_ENABLED"):
        assert settings.get(key) is True
        put(key, False)
        assert settings.get(key) is False
    assert bridge_links.off_notice("vi") == "Kênh Zalo/WhatsApp đang tạm dừng, vui lòng nhắn qua Telegram."
    assert bridge_links.off_notice("en") == "The Zalo/WhatsApp channel is paused for now. Please message us on Telegram."


def test_quiet_time_keys_default_to_the_old_night_pair():
    assert (settings.get("BROKER_QUIET_START"), settings.get("BROKER_QUIET_END")) == tuple(("23:00", "06:00"))
    put("BROKER_QUIET_START", "21:00")
    assert notify._quiet_night() == ("21:00", "06:00")        # db/notify.py:90,133 read it for the "night" preset


# ------------------------------------------------------------------------------------------ 1. debt grace
def _fake_unpaid(monkeypatch, days_ago):
    now = 1_800_000_000
    monkeypatch.setattr(deals, "unpaid_deals", lambda *a, **k: [{"id": "d1", "closed_at": now - days_ago * 86400 - 60}])
    import db.deal_source as ds
    monkeypatch.setattr(ds, "deal_fee_vnd", lambda deal: 1_000_000)
    return now


def test_grace_days_default_7_then_follows_the_setting(monkeypatch):
    now = _fake_unpaid(monkeypatch, 10)
    assert deals.overdue_fees(1, now=now)["count"] == 1                 # 10 days > 7
    put("DEBT_GRACE_DAYS", 12)
    assert deals.overdue_fees(1, now=now)["count"] == 0                 # 10 days <= 12
    put("DEBT_GRACE_DAYS", 3)
    assert deals.overdue_fees(1, now=now)["oldest_overdue_days"] == 7   # days past the mark: 10 - 3


def test_terms_sentence_reads_the_same_grace_value(monkeypatch):
    assert broker_terms.numbers()["grace_days"] == 7
    put("DEBT_GRACE_DAYS", 14)
    assert broker_terms.numbers()["grace_days"] == 14
    # FEEPAUSE (Khanh 06/12/2026): the approved pause sentence names no number of days, so the grace value can no
    # longer go stale in it; the terms (numbers above) stay the one place the broker reads it.
    assert "14" not in broker_terms.first_block_text(1) and "7 ngày" not in broker_terms.first_block_text(1)


# ------------------------------------------------------------------------------------------ 8. debt gate switch
def test_debt_gate_switch_stops_blocking_but_keeps_the_debt(monkeypatch):
    debt = {"count": 2, "total_vnd": 3_000_000, "oldest_overdue_days": 4, "deal_ids": ["a", "b"]}
    monkeypatch.setattr(listing_rules.db, "overdue_fees", lambda *a, **k: debt)
    monkeypatch.setattr(listing_rules, "_paid_premium", lambda *a, **k: False)
    from db import deal_source
    monkeypatch.setattr(deal_source, "fee_enforced", lambda *a, **k: True)   # TRUENEST_FEE_ENABLED is a separate switch
    monkeypatch.setattr(broker_terms, "fee_overdue", lambda *a, **k: debt)
    monkeypatch.setattr(broker_terms, "has_accepted", lambda *a, **k: True)
    assert listing_rules.debt_refusal(5)["kind"] == "debt_overdue"             # publish door (listing_rules.py)
    assert broker_terms.can_receive_truenest_clients(5) == (False, "fee_overdue")   # client routing (broker_terms.py)
    put("DEBTGATE_ENABLED", False)
    assert listing_rules.debt_refusal(5) is None
    assert broker_terms.can_receive_truenest_clients(5) == (True, None)
    assert broker_terms.fee_overdue(5)["count"] == 2                           # the debt itself is untouched
    assert broker_terms.first_block_due() == []                                # no "you are stopped" notice either


# ------------------------------------------------------------------------------------------ 2. feature tiers
def test_feature_tier_table_default_then_admin_override_with_audit():
    assert gate.tier_needed("natural_query") == "premium" and gate.tier_needed("viewings") == "free"
    put(settings.tier_key("viewings"), True)
    put(settings.tier_key("natural_query"), False)
    assert gate.tier_needed("viewings") == "premium" and gate.tier_needed("natural_query") == "free"
    row = [r for r in settings.history(10) if r["key"] == "TIER_PREMIUM_VIEWINGS"][0]
    assert row["actor_id"] == ADMIN and row["new_value"] is True and row["old_value"] in (False, None) and row["old_source"] == "code" and row["at"]
    settings.reset(settings.tier_key("viewings"), ADMIN)
    assert gate.tier_needed("viewings") == "free"


def test_gate_text_and_refusal_use_the_override():
    put(settings.tier_key("viewings"), True)
    assert gate.feature_refusal(123456, "viewings")["required_tier"] == "premium"
    put(settings.tier_key("viewings"), False)
    assert gate.feature_refusal(123456, "viewings") is None


def test_a_new_feature_row_registers_itself_without_logic_change(monkeypatch):
    monkeypatch.setitem(gate.FEATURE_TIER, "zz_test", "premium")
    monkeypatch.setitem(gate.FEATURE_NAME_VI, "zz_test", "Tính năng thử")
    settings.register_feature_tiers(gate.FEATURE_TIER, gate.FEATURE_NAME_VI)
    try:
        assert gate.tier_needed("zz_test") == "premium"
        put("TIER_PREMIUM_ZZ_TEST", False)
        assert gate.tier_needed("zz_test") == "free"
        item = [i for i in settings.describe() if i["key"] == "TIER_PREMIUM_ZZ_TEST"][0]
        assert item["menu"] == "tiers" and item["label_vi"] == "Tính năng thử: chỉ Premium"
    finally:
        settings.REGISTRY.pop("TIER_PREMIUM_ZZ_TEST", None)
        settings.MENU_OF.pop("TIER_PREMIUM_ZZ_TEST", None)


def test_tier_keys_accept_only_booleans():
    with pytest.raises(SettingError) as e:
        put(settings.tier_key("viewings"), "premium")
    assert e.value.code == "bad_type"


# ------------------------------------------------------------------------------------------ 3. bridge switches
def test_bridge_switch_off_drops_the_message_and_says_nothing_without_a_sentence(monkeypatch):
    from intake import feat_bridge
    post = AsyncMock(return_value=[])
    monkeypatch.setattr(feat_bridge, "_post_original", post)
    monkeypatch.setattr(feat_bridge.bridge_db, "open_session", MagicMock())
    from db import bridge_tier
    monkeypatch.setattr(bridge_tier, "bridge_refusal", lambda *a, **k: None)   # BRIDGETIER (Premium door) is separate
    ctx = types.SimpleNamespace(bot=types.SimpleNamespace(send_message=AsyncMock()), application=MagicMock())
    payload = {"broker_id": 55, "source": "zalo", "text": "Căn hộ 2PN 10 triệu"}
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, payload))
    assert post.await_count == 1                                           # on by default: processed
    put("BRIDGE_ZALO_ENABLED", False)
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, dict(payload)))
    assert post.await_count == 1                                           # off: not processed
    ctx.bot.send_message.assert_awaited_once_with(     # default sentence reaches the broker
        chat_id=55, text="Kênh Zalo/WhatsApp đang tạm dừng, vui lòng nhắn qua Telegram.")
    ctx.bot.send_message.reset_mock()
    put("BRIDGE_OFF_NOTICE_VI", "")
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, dict(payload)))
    ctx.bot.send_message.assert_not_awaited()                              # emptied key: nothing sent
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, dict(payload, source="whatsapp")))
    assert post.await_count == 2                                           # the WhatsApp switch is separate
    put("BRIDGE_OFF_NOTICE_VI", "Câu thử của chủ")
    asyncio.run(feat_bridge.handle_bridge_forward(ctx, dict(payload)))
    ctx.bot.send_message.assert_awaited_once_with(chat_id=55, text="Câu thử của chủ")


def test_bridge_answer_is_dropped_when_that_bridge_is_off(monkeypatch):
    from intake import feat_bridge
    ctx = types.SimpleNamespace(bot=types.SimpleNamespace(send_message=AsyncMock()), application=MagicMock())
    ctx.application.update_queue.put = AsyncMock()
    put("BRIDGE_WA_ENABLED", False)
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, {"broker_id": 9, "channel": "whatsapp", "kind": "text", "text": "ok"}))
    ctx.application.update_queue.put.assert_not_awaited()


def test_channel_enabled_follows_the_switches(monkeypatch):
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "123")
    assert bridge_links.channel_enabled("zalo") and bridge_links.channel_enabled("whatsapp")
    put("BRIDGE_ZALO_ENABLED", False)
    put("BRIDGE_WA_ENABLED", False)
    assert not bridge_links.channel_enabled("zalo") and not bridge_links.channel_enabled("whatsapp")
    assert not bridge_links.wa_enabled()


# ------------------------------------------------------------------------------------------ 4. rate limits
def _update(uid):
    return types.SimpleNamespace(message=types.SimpleNamespace(date=None, media_group_id=None),
                                 effective_user=types.SimpleNamespace(id=uid))


def test_flood_counter_reads_its_limit_each_message():
    live = {"n": 2}
    fc = FloodCounter(2, lambda: 1000.0, limit_fn=lambda: live["n"])
    assert [fc.over(_update(1)) for _ in range(3)] == [False, False, True]
    live["n"] = 50
    assert fc.over(_update(2)) is False and fc.limit == 50


def test_the_two_bot_flood_counters_follow_their_settings():
    import bot
    from renter import feat_renter
    assert bot._broker_flood.limit == 60 and feat_renter._flood.limit == 20
    put("BROKER_FLOOD_LIMIT", 11)
    put("FLOOD_LIMIT", 6)
    bot._broker_flood.over(_update(31))
    feat_renter._flood.over(_update(32))
    assert bot._broker_flood.limit == 11 and feat_renter._flood.limit == 6


def test_kho_web_limit_default_60_then_follows_the_setting():
    from webapp import kho_public
    assert [kho_public._rate_hit("10.0.0.1") for _ in range(61)].count(False) == 1       # 60 pass, the 61st is refused
    put("KHO_WEB_PER_MINUTE", 10)
    assert [kho_public._rate_hit("10.0.0.2") for _ in range(11)].count(False) == 1


def test_renter_api_limit_default_120_then_follows_the_setting():
    from webapp import server
    from db.rate_limit import SlidingWindow
    fake = types.SimpleNamespace(server=types.SimpleNamespace(renter_api_rate=SlidingWindow(120, 60)))
    hits = [server.Handler._renter_api_hit(fake, 1) for _ in range(121)]
    assert hits.count(False) == 1
    put("RENTER_API_PER_MINUTE", 20)
    assert [server.Handler._renter_api_hit(fake, 2) for _ in range(21)].count(False) == 1


# ------------------------------------------------------------------------------------------ 5. kho
def test_kho_quality_min_default_65_then_follows_the_setting(monkeypatch):
    monkeypatch.setattr(listing_rules, "listing_quality", lambda listing: 70)
    monkeypatch.setattr(listing_rules, "critical_missing_fields", lambda *a, **k: [])
    monkeypatch.setattr(public_stock, "_price", lambda listing: 1)
    assert public_stock.eligible({}) is True              # 70 > 65
    put("KHO_QUALITY_MIN", 80)
    assert public_stock.eligible({}) is False             # 70 > 80 is false
    put("KHO_QUALITY_MIN", 69)
    assert public_stock.eligible({}) is True


def test_kho_age_days_read_the_settings():
    assert (kho_age._remind_days(), kho_age._hide_days()) == (2, 3)
    put("KHO_REMIND_DAYS", 5)
    put("KHO_HIDE_DAYS", 1)
    assert (kho_age._remind_days(), kho_age._hide_days()) == (5, 1)


# ------------------------------------------------------------------------------------------ 6. quiet hours
def _vn(h, m=0):
    return dt.datetime(2026, 12, 1, h, m, tzinfo=vntime.VN_TZ).timestamp()


def test_call_button_skips_the_quiet_hours_from_the_settings():
    at = share.call_button_at(_vn(22, 30))                # 30 minutes before 23:00, then 06:00 + 30 minutes
    assert dt.datetime.fromtimestamp(at, vntime.VN_TZ).strftime("%d %H:%M") == "02 06:30"
    put("CALL_QUIET_START", 20)
    put("CALL_QUIET_END", 8)
    at = share.call_button_at(_vn(22, 30))                # already inside 20:00-08:00 -> 08:00 + 1 hour
    assert dt.datetime.fromtimestamp(at, vntime.VN_TZ).strftime("%d %H:%M") == "02 09:00"


def test_draft_reminder_window_follows_the_settings(monkeypatch):
    from intake import feat_bridge
    from db import paste_drafts
    seen = []
    monkeypatch.setattr(paste_drafts, "expiry_window_open", lambda hours, now=None: seen.append(tuple(hours)) or False)
    asyncio.run(feat_bridge.paste_expiry_job(types.SimpleNamespace(), None))
    put("DRAFT_REMIND_START", 9)
    put("DRAFT_REMIND_END", 20)
    asyncio.run(feat_bridge.paste_expiry_job(types.SimpleNamespace(), None))
    assert seen == [(7, 21), (9, 20)]


# ------------------------------------------------------------------------------------------ 7. promotions
def test_referral_knobs_drive_the_reward(monkeypatch):
    assert [referral._cfg(k) for k in ("REFERRAL_REWARD_DAYS", "REFERRAL_MAX_STACK", "REFERRAL_QUALIFY_AGE_DAYS")] == [30, 3, 7]
    put("REFERRAL_MAX_STACK", 1)
    monkeypatch.setattr(referral, "active_referral_months", lambda *a, **k: 1)
    assert referral.grant_referral_reward(1) is None      # at the new cap: no reward (db/referral.py grant_referral_reward)


def test_premium_notice_window_reads_the_setting(monkeypatch):
    from db import premium
    seen = []

    class Conn:
        def execute(self, sql, args):
            seen.append(args[-1])
            return types.SimpleNamespace(fetchall=lambda: [])

        def close(self):
            pass
    monkeypatch.setattr(premium, "connect", lambda path=None: Conn())
    now = dt.datetime(2026, 12, 1, 12, tzinfo=vntime.VN_TZ)
    ts = vntime.to_ts(now)
    premium.expired_pro_brokers(now=now)
    put("PREMIUM_EXPIRY_NOTICE_DAYS", 5)
    premium.expired_pro_brokers(now=now)
    assert seen == [ts - 2 * 86400, ts - 5 * 86400]


# ------------------------------------------------------------------------------------------ menu
def test_every_new_key_has_a_vietnamese_label_and_a_menu_group():
    by_key = {i["key"]: i for i in settings.describe()}
    for key in list(NEW_KEYS) + ["DEBTGATE_ENABLED", "BRIDGE_ZALO_ENABLED", "BRIDGE_WA_ENABLED", "BRIDGE_OFF_NOTICE_VI",
                                 "BRIDGE_OFF_NOTICE_EN", "BROKER_QUIET_START", "BROKER_QUIET_END"]:
        assert by_key[key]["label_vi"] and by_key[key]["menu"] in {
            "switch", "money", "pay", "broker", "renter", "match", "quiet", "kho", "bridge", "spam", "aibudget", "aiuse",
            "system", "tiers"}, key
