"""PILOTMODE: durable global Pro trial, shared by bot and web gates."""
from contextlib import closing
import os
import sqlite3
import http.client
import json
import threading
import time

import pytest

from core import config
import db
import db.gate as gate
from webapp import api_clients_deals as api
from webapp import server


ADMIN = 90001
FREE = 90002
MAX = 90003


@pytest.fixture(autouse=True)
def pilot_db(tmp_path, monkeypatch):
    path = str(tmp_path / "pilot-mode.sqlite3")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    db.init_db(path)
    for uid in (ADMIN, FREE, MAX):
        db.get_or_create_broker(uid, str(uid), str(uid))
    db.update_broker(MAX, tier="max")


def _outbox():
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        return conn.execute("SELECT id, ntype, payload FROM outbox_notifications").fetchall()


def test_on_gives_free_broker_pro_features_with_bot_web_parity():
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    assert gate.requires_tier(FREE, "viewings", source="bot")
    assert gate.requires_tier(FREE, "broadcast", source="bot")
    body, status = api.premium_status_api(FREE)
    assert status == 200 and body["tier"] == "premium"
    # Mutation proof: returning the stored broker tier from premium_status_api
    # makes this assertion red; the shared effective tier is required.


def test_off_returns_to_real_tier():
    gate.set_pilot_mode(ADMIN, True)
    gate.set_pilot_mode(ADMIN, False)
    assert gate.requires_tier(FREE, "viewings", source="bot")
    assert api.premium_status_api(FREE)[0]["tier"] == "free"


def test_web_profile_shows_effective_tier():
    gate.set_pilot_mode(ADMIN, True)
    body, status = api.get_profile_api(FREE)
    assert status == 200 and body["tier"] == "premium"
    # Mutation proof: reading brokers.tier directly makes this red.


def test_expired_paid_tier_is_pro_during_pilot_without_get_write():
    db.update_broker(FREE, tier="premium", tier_expires_at=time.time() - 60)
    gate.set_pilot_mode(ADMIN, True)
    body, status = api.premium_status_api(FREE)
    assert status == 200 and body["tier"] == "premium"
    assert db.get_broker(FREE)["tier"] == "premium"
    gate.set_pilot_mode(ADMIN, False)
    assert api.premium_status_api(FREE)[0]["tier"] == "free"
    # Mutation proof: calling get_tier() from effective_tier makes the stored
    # tier become free during the first GET and makes the pilot assertion red.


def test_max_is_never_downgraded_by_pilot():
    gate.set_pilot_mode(ADMIN, True)
    assert gate.effective_tier(MAX) == "premium"
    assert api.premium_status_api(MAX)[0]["tier"] == "premium"


def test_non_admin_cannot_switch_from_bot_or_web():
    assert gate.set_pilot_mode(FREE, True)["kind"] == "not_admin"
    body, status = api.set_pilot_mode_api(FREE, True)
    assert status == 403 and body["error"] == "not_admin"
    assert not gate.pilot_mode_status()["enabled"]


def test_tier_gate_does_not_count_background_or_gate_checks_as_usage():
    gate.set_pilot_mode(ADMIN, True)
    assert gate.requires_tier(FREE, "viewings")
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_round_usage").fetchone()[0] == 0
    # Mutation proof: putting note_bot_use back into feature_refusal makes this red.


def test_http_admin_pilot_mode_and_non_admin(monkeypatch):
    monkeypatch.setattr(server, "DEV_MODE", True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        def put(uid, value):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("PUT", f"/api/admin/pilot-mode?demo=1&broker_id={uid}",
                         body=json.dumps({"enabled": value}),
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            body = json.loads(response.read().decode())
            conn.close()
            return response.status, body
        assert put(ADMIN, True)[0] == 200
        assert put(ADMIN, "true")[0] == 400
        assert put(FREE, False) == (403, {"error": "not_admin", "error_vi": "Lệnh này chỉ dành cho admin ạ 😊"})
        assert put(ADMIN, False)[0] == 200
    finally:
        srv.shutdown()
        srv.server_close()


def test_pilot_end_message_is_queued_once_only():
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    gate.set_pilot_mode(ADMIN, False)
    gate.set_pilot_mode(ADMIN, False)
    rows = _outbox()
    assert [(r[0], r[1]) for r in rows] == [(f"pilot-ended:1:{FREE}", "pilot_ended")]


def test_two_pilot_rounds_queue_two_end_messages_and_two_audit_rows():
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    gate.set_pilot_mode(ADMIN, False)
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    gate.set_pilot_mode(ADMIN, False)
    rows = _outbox()
    assert [r[0] for r in rows] == [f"pilot-ended:1:{FREE}", f"pilot-ended:2:{FREE}"]
    # Mutation proof: removing either audit INSERT makes the count red.
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_mode_audit WHERE changed_by = ?", (ADMIN,)).fetchone()[0] == 4


def test_missing_pilot_table_reads_as_off(monkeypatch, tmp_path):
    path = str(tmp_path / "not-initialized.sqlite3")
    monkeypatch.setattr(config, "DB_PATH", path)
    assert gate.pilot_mode_status()["enabled"] is False


def test_initialised_db_with_dropped_pilot_tables_has_no_api_500():
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        for table in ("pilot_mode", "pilot_mode_audit", "pilot_bot_usage", "pilot_round_usage"):
            conn.execute("DROP TABLE IF EXISTS " + table)
        conn.commit()
    view_body, view_status = api.list_viewings_api(FREE)
    deal_body, deal_status = api.list_deals_api(FREE)
    assert view_status == 200, view_body
    assert deal_status == 200, deal_body
    # Mutation proof: a raw SELECT without the read-side ensure returns 500 upstream.


def test_admin_put_does_not_depend_on_dead_pilot_bot_usage_table():
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("DROP TABLE IF EXISTS pilot_bot_usage")
        conn.commit()
    body, status = api.set_pilot_mode_api(ADMIN, True)
    assert status == 200 and body["enabled"] is True


def test_verified_web_auth_records_usage_only_while_on(monkeypatch):
    from webapp import server
    db.get_or_create_broker(90004, "90004", "90004")
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": FREE})
    handler = object.__new__(server.Handler)
    handler.headers = {"X-Telegram-Init-Data": "signed"}
    gate.set_pilot_mode(ADMIN, True)
    assert handler._auth({}) == FREE
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_round_usage WHERE broker_id = ?", (FREE,)).fetchone()[0] == 1
    gate.set_pilot_mode(ADMIN, False)
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": 90004})
    assert handler._auth({}) == 90004
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM pilot_round_usage WHERE broker_id = ?", (90004,)).fetchone()[0] == 0
    # Mutation proof: removing the guarded note_bot_use call loses the first row.


def test_fee_is_hidden_during_pilot_but_commission_is_stored():
    from account import feat_payment
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    body, status = api.create_deal_api(FREE, {"commission_amount": 10_000_000})
    assert status == 200 and body["commission_vnd"] == 10_000_000 and body["fee"] is None
    assert feat_payment.fee_is_shown(FREE) is False
    assert "phí sàn đang được ẩn" in feat_payment.payment_instructions_text(
        {"broker_id": FREE, "commission_vnd": 10_000_000})
    assert not any(row[1] == "deal_fee_instructions" for row in _outbox())
    # Mutation proof: queueing deal_fee_instructions unconditionally makes
    # the final assertion red.


def test_today_hides_fee_summary_during_pilot():
    import webapp.api as legacy_api
    db.create_deal(FREE, client_name="Hôm nay", commission_vnd=10_000_000)
    gate.set_pilot_mode(ADMIN, True)
    body, status = legacy_api.get_today(FREE)
    assert status == 200
    assert body["month_summary"]["total_commission_vnd"] == 10_000_000
    assert body["month_summary"]["fee_paid_vnd"] is None
    assert body["month_summary"]["fee_owed_vnd"] is None
    # Mutation proof: returning summary directly exposes both fee fields.


def test_off_keeps_existing_viewing_readable_and_viewing_writes_free():
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    when = time.time() + 86400
    existing = db.create_viewing(FREE, client_name="Khách cũ", scheduled_at=when)
    gate.set_pilot_mode(ADMIN, False)
    body, status = api.list_viewings_api(FREE)
    assert status == 200 and any(v["id"] == existing for v in body["viewings"])
    client_id = db.create_client(FREE, name="Khách mới")
    body, status = api.create_viewing_api(
        FREE, {"client_id": client_id, "scheduled_at": when})
    assert status == 201 and body["id"]


def test_round4_deal_waiver_survives_off_and_new_off_deal_is_chargeable(monkeypatch):
    from account import feat_payment
    gate.set_pilot_mode(ADMIN, True)
    pilot_body, status = api.create_deal_api(FREE, {"commission_amount": 10_000_000})
    assert status == 200
    pilot_deal = db.get_deal(pilot_body["id"])
    # db/gate.py: pilot_fee_waivers stores the durable owner decision.
    assert db.gate.deal_fee_waived(pilot_deal)
    gate.set_pilot_mode(ADMIN, False)
    assert not db.gate.fee_owed_for_deal(pilot_deal)
    assert db.has_unpaid_debt(FREE) is False
    assert "miễn phí sàn" in feat_payment.payment_instructions_text(pilot_deal)
    # DEAL30: only a deal whose renter came from TrueNest owes a fee, so the post-pilot deal needs one.
    from deal30_old_helpers import truenest_client
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
    after_body, status = api.create_deal_api(
        FREE, {"commission_amount": 10_000_000, "client_id": truenest_client(FREE, name="TN")})
    assert status == 200
    after_deal = db.get_deal(after_body["id"])
    assert not db.gate.deal_fee_waived(after_deal)
    assert db.gate.fee_owed_for_deal(after_deal)
    assert db.has_unpaid_debt(FREE) is True
    assert any(row[1] == "deal_fee_instructions" for row in _outbox())
    # Mutation proof: making mark_deal_fee_waived a no-op makes the first flag
    # assertion red; using current pilot state for debt makes the post-off
    # assertions red.


def test_deals_api_fee_fields_null_during_pilot_and_used_broker_readable_after_off():
    unused = 90005
    db.get_or_create_broker(unused, str(unused), str(unused))
    gate.set_pilot_mode(ADMIN, True)
    gate.note_bot_use(FREE)
    body, status = api.create_deal_api(FREE, {"commission_amount": 1_000_000})
    assert status == 200 and body["fee"] is None
    listing, status = api.list_deals_api(FREE)
    assert status == 200
    # webapp/api_clients_deals.py: fee fields are intentionally nullable.
    assert listing["fee_owed_vnd"] is None
    gate.set_pilot_mode(ADMIN, False)
    assert api.list_deals_api(FREE)[1] == 200
    assert api.list_deals_api(unused)[1] == 200
    # Mutation proof: returning fee fields or removing pilot_was_used makes red.


def test_pilot_listing_hourly_limit_is_pro_then_free(monkeypatch):
    from db import listing_rules
    recent = {"n": 30}
    monkeypatch.setattr(db, "count_recent_listings", lambda broker_id, hours=1: recent["n"])
    gate.set_pilot_mode(ADMIN, True)
    assert listing_rules.listing_create_gate(FREE, source="web")["limit"] == 30
    gate.set_pilot_mode(ADMIN, False)
    recent["n"] = 10
    assert listing_rules.listing_create_gate(FREE, source="web")["limit"] == 10
    # Mutation proof: reading real_tier directly makes the first assertion red.


def test_plans_and_cross_broker_trial_use_pilot_entitlement():
    import db.trial as trial
    from account import feat_premium
    gate.set_pilot_mode(ADMIN, True)
    assert "đang dùng" in feat_premium._plans_text(FREE, "anh")
    allowed, remaining = trial.check_trial(FREE, "xbroker_match")
    assert allowed is True and remaining == -1
    # db/trial.py and feat_premium.py: both consume effective_tier/pilot helper.
    # Mutation proof: returning the stored tier makes both assertions red.


def test_pilot_ended_text_is_exact_and_plan_aware():
    from account import feat_payment
    text = feat_payment.pilot_ended_text("Max")
    # feat_payment.py: pilot_ended_text is the importable notification template.
    assert text == ("Chế độ dùng thử đã kết thúc, bạn nhé. Bạn đang dùng gói Max. "
                    "Các deal bạn ghi nhận trong thời gian dùng thử vẫn được miễn phí sàn; "
                    "em không tính phí cho các deal đó.")
    assert "anh/chị" not in text and "Pro đã trở về" not in text
    # Mutation proof: replacing real_tier or the template makes the exact assert red.


def test_effective_tier_uses_one_connection(monkeypatch):
    gate.set_pilot_mode(ADMIN, True)
    real_connect = gate.connect
    calls = []

    def counted(path=None):
        calls.append(path)
        return real_connect(path)

    monkeypatch.setattr(gate, "connect", counted)
    assert gate.effective_tier(FREE) == "premium"
    assert len(calls) == 1
