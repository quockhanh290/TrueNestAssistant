"""OPSBOT spec 4: one admin check, and PUT /api/admin/pilot-mode removed.

RED on main (reason): core.config.is_admin does not exist; 13 copies of the comparison remain; the pilot-mode
route, its API function and api2.js setPilotMode still exist.
GREEN on main (must stay): db.gate.is_admin answers, /pilotmode bot command and db.gate.set_pilot_mode stay.
"""
import re

import pytest

from opsbot_harness import ADMIN, OTHER, ROOT, need, web  # noqa: F401

DUP_FILES = ["account/feat_metrics.py", "account/feat_payment.py", "account/feat_premium.py", "db/brokers.py",
             "db/gate.py", "db/settings.py", "renter/broker_review.py", "webapp/api.py", "webapp/api_admin.py",
             "webapp/api_clients_deals.py"]
CMP = re.compile(r"(?:==|!=)\s*(?:config\.)?ADMIN_TELEGRAM_ID\b|\bADMIN_TELEGRAM_ID\s*(?:==|!=)")


def test_config_is_admin_rules(monkeypatch):
    from core import config
    is_admin = need("core.config", "is_admin")
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    assert is_admin(ADMIN) is True
    assert is_admin(OTHER) is False
    assert is_admin(str(ADMIN)) is False
    assert is_admin(None) is False
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 1)
    assert is_admin(True) is False                # bool is not a Telegram id
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    assert is_admin(0) is False


def test_gate_is_admin_still_answers(monkeypatch):
    from core import config
    from db import gate
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    assert gate.is_admin(ADMIN) is True and gate.is_admin(OTHER) is False
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    assert gate.is_admin(0) is False


@pytest.mark.parametrize("rel", DUP_FILES)
def test_no_copy_of_the_admin_comparison_is_left(rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    hits = [ln.strip() for ln in src.splitlines() if CMP.search(ln)]
    assert hits == [], f"{rel}: còn tự so với ADMIN_TELEGRAM_ID (spec 4.1): {hits}"


def test_the_only_comparison_lives_in_core_config():
    src = (ROOT / "core" / "config.py").read_text(encoding="utf-8")
    assert "def is_admin(" in src


# ---------------------------------------------------------------- pilot-mode API removed

def test_pilot_mode_route_is_gone(web):
    status, _ = web.call("PUT", "/api/admin/pilot-mode", uid=ADMIN, body={"enabled": True})
    assert status == 404


def test_pilot_mode_api_function_and_js_binding_are_gone():
    import webapp.api_clients_deals as api2
    assert not hasattr(api2, "set_pilot_mode_api")
    js = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    assert "pilot-mode" not in js and "setPilotMode" not in js
    server = (ROOT / "webapp" / "server.py").read_text(encoding="utf-8")
    assert "/api/admin/pilot-mode" not in server


def test_pilot_mode_bot_command_and_domain_switch_stay():
    from db import gate
    assert callable(gate.set_pilot_mode)
    bot = (ROOT / "bot.py").read_text(encoding="utf-8")
    assert 'CommandHandler("pilotmode"' in bot


def test_pilot_mode_dashboard_setting_still_works(web):
    status, data = web.call("PUT", "/api/admin/settings", uid=ADMIN, body={"key": "PILOT_MODE", "value": True})
    assert status == 200, data
