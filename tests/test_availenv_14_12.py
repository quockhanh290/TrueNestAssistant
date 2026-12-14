"""AVAILENV 14/12: «lan trạng thái căn» (AVAIL_ENABLED) on staging with no Quản trị row and no env var follows
TRUENEST_ENV (staging on, prod off: spec 8, db/availability.enabled). Staging 14/12 was measured: no settings row,
no AVAIL_ENABLED in the bot/web process env, TRUENEST_ENV=staging -> on. These tests pin that rule."""
import _layout  # noqa: F401

import pytest

from core import config
import db
from db import availability, settings

ADMIN = 1


@pytest.fixture
def fresh(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s.db"))
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    monkeypatch.delenv("AVAIL_ENABLED", raising=False)
    settings._cache.clear()
    yield str(tmp_path / "s.db")
    settings._cache.clear()


@pytest.mark.parametrize("env, want", [("staging", True), ("prod", False), ("", False)])
def test_default_follows_truenest_env(fresh, monkeypatch, env, want):
    monkeypatch.setenv("TRUENEST_ENV", env)
    assert settings.source_of("AVAIL_ENABLED") == "code"
    assert availability.enabled() is want


def test_admin_off_wins_over_staging(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    settings.set("AVAIL_ENABLED", False, ADMIN)
    assert availability.enabled() is False


def test_admin_on_wins_over_prod(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    settings.set("AVAIL_ENABLED", True, ADMIN)
    assert settings.source_of("AVAIL_ENABLED") == "db"
    assert availability.enabled() is True



def test_env_var_wins_over_staging(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    assert settings.source_of("AVAIL_ENABLED") == "env"
    assert availability.enabled() is False


@pytest.mark.parametrize("env, want", [("staging", True), ("prod", False), ("", False)])
def test_describe_shows_the_effective_value(fresh, monkeypatch, env, want):
    """AVAILOFF 14/12: Quản trị shows what really runs, with the default source, not a flat False."""
    monkeypatch.setenv("TRUENEST_ENV", env)
    item = {i["key"]: i for i in settings.describe()}["AVAIL_ENABLED"]
    assert (item["value"], item["source"], item["default"]) == (want, "code", want)
    assert settings.get("AVAIL_ENABLED") is want is availability.enabled()


def test_admin_off_on_staging_writes_a_row_and_can_be_set_back(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    res = settings.set("AVAIL_ENABLED", False, ADMIN)
    assert res["changed"] is True and settings.source_of("AVAIL_ENABLED") == "db"
    item = {i["key"]: i for i in settings.describe()}["AVAIL_ENABLED"]
    assert (item["value"], item["source"]) == (False, "db")
    settings.set("AVAIL_ENABLED", True, ADMIN)
    assert availability.enabled() is True


def test_admin_on_on_staging_is_already_effective(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    assert settings.set("AVAIL_ENABLED", True, ADMIN)["changed"] is False
    assert availability.enabled() is True


def test_prod_default_stays_off_and_off_there_writes_no_row(fresh, monkeypatch):
    monkeypatch.setenv("TRUENEST_ENV", "prod")
    assert settings.set("AVAIL_ENABLED", False, ADMIN)["changed"] is False
    assert settings.source_of("AVAIL_ENABLED") == "code" and availability.enabled() is False
