"""ADMINBROKERS: «Lần cuối hoạt động» = brokers.last_seen_at, written at most once per 5 minutes (spec section 2)."""
import time

import pytest

from adminbrokers_harness import ADMIN, OTHER, need, app, world  # noqa: F401

B = 8101
T0 = 1_796_000_000.0


def seen(world, uid):
    return world.sql("SELECT last_seen_at FROM brokers WHERE user_id=?", (uid,))[0]["last_seen_at"]


def test_touch_writes_then_waits_five_minutes(world):
    touch = need("db.brokers", "touch_last_seen")
    world.broker(B, "Chạm", seen=None)
    assert touch(B, now=T0, path=world.path) is True
    assert seen(world, B) == pytest.approx(T0)
    assert touch(B, now=T0 + 299, path=world.path) is False
    assert seen(world, B) == pytest.approx(T0)
    assert touch(B, now=T0 + 300, path=world.path) is True
    assert seen(world, B) == pytest.approx(T0 + 300)


def test_touch_unknown_broker_writes_nothing(world):
    touch = need("db.brokers", "touch_last_seen")
    assert touch(424242, now=T0, path=world.path) is False
    assert world.sql("SELECT COUNT(*) n FROM brokers WHERE user_id=424242")[0]["n"] == 0


def test_touch_respects_a_newer_value_from_another_process(world):
    touch = need("db.brokers", "touch_last_seen")
    world.broker(B, "Hai Tiến Trình", seen=T0 + 100)        # the bot wrote later than this webapp clock
    assert touch(B, now=T0 + 200, path=world.path) is False
    assert seen(world, B) == pytest.approx(T0 + 100)


def test_mini_app_request_stamps_last_seen(app):
    app.world.sql("UPDATE brokers SET last_seen_at=NULL WHERE user_id=?", (OTHER,))
    before = time.time()
    status, _, raw = app.get("/api/profile", uid=OTHER)
    assert status == 200, raw[:300]
    value = seen(app.world, OTHER)
    assert value is not None and before - 1 <= value <= time.time() + 1, value


def test_mini_app_does_not_stamp_without_valid_init_data(app):
    app.world.sql("UPDATE brokers SET last_seen_at=NULL WHERE user_id=?", (OTHER,))
    status, _, _ = app.call("GET", "/api/profile", init="user=%7B%22id%22%3A7002%7D&hash=bad")
    assert status == 401
    assert seen(app.world, OTHER) is None


def test_bot_marker_uses_touch_last_seen():
    """bot.record_last_seen must go through db.brokers.touch_last_seen (one 5-minute rule for bot, app, bridge)."""
    import inspect
    import bot
    src = inspect.getsource(bot.record_last_seen)
    assert "touch_last_seen" in src, "bot.record_last_seen chưa dùng db.brokers.touch_last_seen"
    assert "UPDATE brokers SET last_seen_at" not in src


def test_bridge_photo_path_stamps_last_seen():
    """The bridge photo batch has no Update, so record_last_seen never sees it (spec section 2, round 3)."""
    import inspect
    from intake import feat_bridge
    src = inspect.getsource(feat_bridge)
    i = src.index("_route_bridge_photos(")
    window = src[max(0, i - 1500):i + 200]
    assert "touch_last_seen" in window, "nhánh ảnh cầu chưa gọi touch_last_seen"
