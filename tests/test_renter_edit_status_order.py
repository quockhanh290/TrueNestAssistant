"""edit_status: a closed request reports 'closed' even when it is also past its expiry."""
from renter import renter_rules

NOW = 1_000_000.0


def _row(status, expires_at):
    return {"status": status, "expires_at": expires_at, "renter_telegram_id": 1}


def test_closed_not_expired_reports_closed():
    assert renter_rules.edit_status(_row("closed", NOW + 86400), NOW)["reason"] == "closed"


def test_closed_and_past_expiry_reports_closed():
    assert renter_rules.edit_status(_row("closed", NOW - 1), NOW)["reason"] == "closed"


def test_open_and_past_expiry_reports_expired():
    assert renter_rules.edit_status(_row("open", NOW - 1), NOW)["reason"] == "expired"
