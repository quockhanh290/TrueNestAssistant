"""ADMINCFG spec 5: real behaviour follows the setting with no restart and no module reload.

Red on main: db.settings does not exist; once it exists, these stay red until the call sites
(db/match.py, translate.py, renter_notify.py) read settings.get instead of config.X.
config.X is never changed here: the only thing that moves is the settings row.
"""
import pytest

from admincfg_harness import world, ADMIN, advance_past_cache, settings_mod

BROKER = 7050


@pytest.fixture
def busy_broker(world, monkeypatch):
    """A qualified broker who already sent 3 broadcasts today (the code default daily limit)."""
    import db.match as match
    monkeypatch.setattr(match, "count_broker_listings", lambda *a, **k: 10)
    monkeypatch.setattr(match, "broadcast_stats",
                        lambda broker_id, path=None: {"last_24h": 3, "last_7d": 3, "last_at": None})
    return match


def test_broadcast_daily_limit_follows_the_setting(world, busy_broker):
    s = settings_mod()
    assert world.config.BROADCAST_DAILY_LIMIT == 3
    ok, reason, _ = busy_broker.can_broadcast(BROKER)
    assert (ok, reason) == (False, "daily_limit"), "baseline: 3 sent, limit 3"
    s.set("BROADCAST_DAILY_LIMIT", 5, ADMIN, path=world.path)
    ok, reason, _ = busy_broker.can_broadcast(BROKER)
    assert (ok, reason) == (True, None), "limit raised to 5 on the dashboard, 3 sent: must be allowed"
    s.set("BROADCAST_DAILY_LIMIT", 2, ADMIN, path=world.path)
    ok, reason, info = busy_broker.can_broadcast(BROKER)
    assert (ok, reason) == (False, "daily_limit") and info["daily_limit"] == 2
    assert world.config.BROADCAST_DAILY_LIMIT == 3, "config is not the switch"


def test_a_limit_written_by_the_other_process_reaches_the_bot_check(world, busy_broker, monkeypatch):
    s = settings_mod()
    assert busy_broker.can_broadcast(BROKER)[1] == "daily_limit"
    assert world.child("set", "BROADCAST_DAILY_LIMIT", 4)["changed"] is True
    advance_past_cache(monkeypatch, s)
    assert busy_broker.can_broadcast(BROKER)[:2] == (True, None)


@pytest.fixture
def fake_claude(monkeypatch):
    from ai import translate
    calls = []

    def provider(fn, text, target_lang, source_lang="vi"):
        calls.append((text, target_lang))
        return "Nice flat"
    monkeypatch.setattr(translate, "_call_provider", provider)
    translate.clear_cache()
    yield translate, calls
    translate.clear_cache()


def test_turning_ai_translation_off_on_the_dashboard_stops_the_call(world, fake_claude):
    translate, calls = fake_claude
    s = settings_mod()
    assert world.config.TRANSLATION_ENABLED is True
    assert translate.translate("Căn hộ đẹp", "en") == "Nice flat" and len(calls) == 1
    translate.clear_cache()
    s.set("TRANSLATION_ENABLED", False, ADMIN, path=world.path)
    assert translate.translate("Căn hộ đẹp", "en") is None
    assert len(calls) == 1, "translation is off: Claude must not be called"


def test_turning_ai_translation_on_on_the_dashboard_overrides_an_env_off(world, fake_claude, monkeypatch):
    translate, calls = fake_claude
    s = settings_mod()
    monkeypatch.setattr(world.config, "TRANSLATION_ENABLED", False)
    assert translate.translate("Căn hộ đẹp", "en") is None and calls == []
    s.set("TRANSLATION_ENABLED", True, ADMIN, path=world.path)
    assert translate.translate("Căn hộ đẹp", "en") == "Nice flat"


def _baseline_2330():
    """23:30 in Vietnam is quiet by the code default (23:00-06:00, Khanh 09/12); moving the start opens it."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    from renter import renter_notify
    vn = ZoneInfo("Asia/Ho_Chi_Minh")
    at_2330 = dt.datetime(2026, 11, 7, 23, 30, tzinfo=vn).timestamp()
    next_6 = dt.datetime(2026, 11, 8, 6, 0, tzinfo=vn).timestamp()
    assert renter_notify.quiet_until(at_2330) == next_6
    return at_2330, next_6


def test_quiet_hours_by_code_default_hold_a_2330_message():
    _baseline_2330()


def test_quiet_hours_start_moved_on_the_dashboard_lets_a_2330_message_out(world):
    s = settings_mod()
    at_2330, next_6 = _baseline_2330()
    s.set("RENTER_QUIET_START", "23:45", ADMIN, path=world.path)
    from renter import renter_notify
    assert renter_notify.quiet_until(at_2330) == at_2330, "23:45 start: 23:30 is not quiet any more"
    s.set("RENTER_QUIET_END", "05:00", ADMIN, path=world.path)
    import datetime as dt
    from zoneinfo import ZoneInfo
    at_0530 = dt.datetime(2026, 11, 8, 5, 30, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh")).timestamp()
    assert renter_notify.quiet_until(at_0530) == at_0530, "05:00 end: 05:30 is not quiet any more"
