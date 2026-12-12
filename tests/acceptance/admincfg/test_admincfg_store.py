"""ADMINCFG spec 1-2: the settings table, db/settings.py get/set, audit, types, secrets, the 2-second cache.

Red on main: db/settings.py does not exist (need() fails with that message).
"""
import sqlite3
from contextlib import closing

import pytest

from admincfg_harness import (world, ADMIN, FIRST_ROUND_KEYS, GROUPS, OTHER, SECRET_SAMPLE, advance_past_cache, audit_rows,
                      settings_mod, settings_rows)


def test_the_names_promised_to_deal30_exist_and_the_cache_is_short(world):
    s = settings_mod()
    for name in ("get", "set", "reset", "describe", "history", "SettingError", "REGISTRY", "SECRET_KEYS"):
        assert hasattr(s, name), name
    assert 0 < float(s.CACHE_SECONDS) <= 5, "spec 2.3: the other process must see a change within seconds"


def test_every_first_round_key_is_registered_in_one_of_four_groups(world):
    s = settings_mod()
    assert FIRST_ROUND_KEYS <= set(s.REGISTRY), sorted(FIRST_ROUND_KEYS - set(s.REGISTRY))
    described = {item["key"]: item for item in s.describe(path=world.path)}
    assert FIRST_ROUND_KEYS <= set(described)
    for key in FIRST_ROUND_KEYS:
        item = described[key]
        assert item["group"] in GROUPS, (key, item["group"])
        assert item["label_vi"].strip(), key
        assert item["type"] in {"bool", "int", "float", "text", "time"}, key


def test_with_no_row_get_takes_env_then_code_default(world, monkeypatch):
    s = settings_mod()
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 3
    assert s.get("TRUENEST_FEE_RATE", path=world.path) == pytest.approx(0.25)
    assert s.get("RENTER_QUIET_START", path=world.path) == "23:00"
    monkeypatch.setenv("BROADCAST_DAILY_LIMIT", "4")
    advance_past_cache(monkeypatch, s)
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 4, ".env stays the default under the table"


def test_set_is_seen_at_once_in_the_same_process_and_writes_old_new_actor(world):
    s = settings_mod()
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 3       # warms the cache
    res = s.set("BROADCAST_DAILY_LIMIT", 5, ADMIN, path=world.path)
    assert res["changed"] is True and res["old"] == 3 and res["new"] == 5
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 5, "own write must invalidate the cache"
    s.set("BROADCAST_DAILY_LIMIT", 7, ADMIN, source="bot", path=world.path)
    rows = audit_rows(world.path)
    assert [(r[0], r[1], r[2], r[3], r[4]) for r in rows] == [
        ("BROADCAST_DAILY_LIMIT", "3", "5", ADMIN, "webapp"),
        ("BROADCAST_DAILY_LIMIT", "5", "7", ADMIN, "bot")]
    hist = s.history(path=world.path)
    assert hist[0]["key"] == "BROADCAST_DAILY_LIMIT" and hist[0]["old_value"] == 5 and hist[0]["new_value"] == 7
    assert hist[0]["actor_id"] == ADMIN and hist[0]["at"] > 0
    assert hist[1]["old_source"] == "code" and hist[0]["old_source"] == "db"


def test_setting_the_value_already_in_force_logs_nothing(world):
    s = settings_mod()
    res = s.set("BROADCAST_DAILY_LIMIT", 3, ADMIN, path=world.path)
    assert res["changed"] is False
    assert audit_rows(world.path) == []


def test_a_non_admin_actor_is_refused_in_the_db_layer(world):
    s = settings_mod()
    with pytest.raises(s.SettingError) as err:
        s.set("BROADCAST_DAILY_LIMIT", 9, OTHER, path=world.path)
    assert err.value.code == "not_admin"
    assert settings_rows(world.path) == {} and audit_rows(world.path) == []


@pytest.mark.parametrize("key,value,code", [
    ("BROADCAST_DAILY_LIMIT", "abc", "bad_type"),
    ("BROADCAST_DAILY_LIMIT", "5", "bad_type"),
    ("BROADCAST_DAILY_LIMIT", True, "bad_type"),
    ("BROADCAST_DAILY_LIMIT", 2.5, "bad_type"),
    ("BROADCAST_DAILY_LIMIT", -1, "out_of_range"),
    ("BROADCAST_DAILY_LIMIT", 101, "out_of_range"),
    ("TRANSLATION_ENABLED", "yes", "bad_type"),
    ("TRANSLATION_ENABLED", 1, "bad_type"),
    ("TRUENEST_FEE_RATE", 0.75, "out_of_range"),
    ("TRUENEST_FEE_ENABLED", "1", "bad_type"),
    ("TRUENEST_FEE_RATE", "30%", "bad_type"),
    ("RENTER_QUIET_START", "25:00", "bad_type"),
    ("RENTER_QUIET_START", 22, "bad_type"),
    ("PAYMENT_BANK", "x" * 201, "out_of_range"),
    ("NO_SUCH_KEY", 1, "unknown_key"),
])
def test_wrong_type_or_out_of_range_raises_and_writes_nothing(world, key, value, code):
    s = settings_mod()
    with pytest.raises(s.SettingError) as err:
        s.set(key, value, ADMIN, path=world.path)
    assert err.value.code == code, (key, value, err.value.code)
    assert settings_rows(world.path) == {} and audit_rows(world.path) == []


@pytest.mark.parametrize("key", SECRET_SAMPLE)
def test_secret_keys_cannot_be_read_or_written_through_settings(world, key):
    s = settings_mod()
    assert key in s.SECRET_KEYS and key not in s.REGISTRY
    assert key not in {item["key"] for item in s.describe(path=world.path)}
    with pytest.raises(s.SettingError) as err:
        s.set(key, "x", ADMIN, path=world.path)
    assert err.value.code == "not_editable"
    with pytest.raises(s.SettingError) as err:
        s.get(key, path=world.path)
    assert err.value.code == "not_editable"
    assert settings_rows(world.path) == {}


def test_reset_goes_back_to_the_default_and_logs_a_null_new_value(world):
    s = settings_mod()
    s.set("SEND_MAX_LISTINGS", 8, ADMIN, path=world.path)
    s.reset("SEND_MAX_LISTINGS", ADMIN, source="webapp", path=world.path)
    assert s.get("SEND_MAX_LISTINGS", path=world.path) == 5
    assert "SEND_MAX_LISTINGS" not in settings_rows(world.path)
    last = audit_rows(world.path)[-1]
    assert last[0] == "SEND_MAX_LISTINGS" and last[1] == "8" and last[2] is None


def test_a_broken_row_falls_back_to_the_default_instead_of_breaking_the_bot(world, monkeypatch):
    s = settings_mod()
    s.describe(path=world.path)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?)",
                     ("BROADCAST_DAILY_LIMIT", "not json", 1.0, ADMIN))
        conn.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?)",
                     ("BROADCAST_WEEKLY_LIMIT", "9999", 1.0, ADMIN))
        conn.commit()
    advance_past_cache(monkeypatch, s)
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 3
    assert s.get("BROADCAST_WEEKLY_LIMIT", path=world.path) == 10, "out-of-range row must not be obeyed"


def test_a_write_from_another_process_is_seen_after_the_cache_window(world, monkeypatch):
    """The webapp and the bot are two processes: no restart, at most CACHE_SECONDS late."""
    s = settings_mod()
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 3       # this process has it cached
    out = world.child("set", "BROADCAST_DAILY_LIMIT", 6)
    assert out == {"changed": True, "new": 6}
    advance_past_cache(monkeypatch, s)
    assert s.get("BROADCAST_DAILY_LIMIT", path=world.path) == 6
    s.set("BROADCAST_DAILY_LIMIT", 4, ADMIN, path=world.path)
    assert world.child("get", "BROADCAST_DAILY_LIMIT") == {"value": 4}
    assert [r[4] for r in audit_rows(world.path)] == ["bot", "webapp"]
