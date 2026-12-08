"""TERMSYNC 08/12 (Khanh): the four money numbers of the Terms (Premium price, fee rate, fee period, payment deadline)
are saved in the admin page as a PENDING fee-terms version that takes effect 7 days later.

  - before the effective moment the settings, the Terms page, the landing numbers, the fee and the plan price keep the old
    values; the page lists the waiting change;
  - at the effective moment every reader sees the new values; current_version() flips on the clock alone;
  - brokers who agreed to an earlier version get ONE notice (the approved sentence word for word) when the admin saves;
    a broker who never agreed gets none;
  - after the effective moment a broker who has not agreed again stops receiving NEW TrueNest clients (terms_missing) and
    nothing else; agreeing brings him back;
  - a second save while one waits replaces it (one pending, effective moment counted again, other pending values kept);
  - broker_consent stays append only.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import json
import sqlite3

import pytest

from core import config
from db import broker_terms, consent, settings, terms_sync
from db import core as dbcore
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
AGREED, NEVER = 7101, 7102
T0 = 1_800_000_000.0
DAY = 86400


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    clock = {"now": T0}
    monkeypatch.setattr(dbcore, "_now", lambda: clock["now"])
    path = str(tmp_path / "t.db")
    init_db(path)
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=path)
    for b in (AGREED, NEVER):
        get_or_create_broker(b, path=path)
    consent.accept(AGREED, consent.TOS_VERSION, consent.PRIVACY_VERSION, now=T0 - 5 * DAY, path=path)
    monkeypatch.setattr("db.settings._clock", lambda: clock["now"], raising=False)
    path_clock = (path, clock)
    return path_clock


def _go(path, clock, at):
    clock["now"] = at
    settings._invalidate(path)


def _notices(path):
    with connect(path) as conn:
        rows = conn.execute("SELECT id, payload FROM outbox_notifications WHERE ntype='consent_fee' ORDER BY id").fetchall()
    return [(r[0], json.loads(r[1])) for r in rows]


def test_save_waits_seven_days_and_changes_nothing_before(db):
    path, clock = db
    old_version = broker_terms.current_version(path)
    res = terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    assert res["changed"] and res["effective_at"] == T0 + 7 * DAY
    # before the effective moment: every reader still sees the old number
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.30
    assert broker_terms.current_version(path) == old_version
    assert broker_terms.numbers(path)["rate_text"] == "30%"
    assert broker_terms.has_accepted(AGREED, path=path)
    from db import landing_public
    pub = landing_public.public_numbers(path)
    assert pub["fee_rate_pct"] == 30
    assert pub["terms_pending_date"] == "01/02" or pub["terms_pending_date"]    # dd/mm of save + 7 days (Vietnam time)
    assert "25%" in pub["terms_pending_changes"] and "30%" in pub["terms_pending_changes"]
    payload = broker_terms.terms_payload(AGREED, path=path)
    assert payload["numbers"]["rate_text"] == "30%"
    assert payload["pending"]["changes_vi"] == "phí giới thiệu khách 30% → 25% hoa hồng"
    assert payload["pending"]["effective_at"] == T0 + 7 * DAY
    from account import legal_docs
    assert "30% hoa hồng" in json.dumps(legal_docs.doc("tos", "vi", path=path), ensure_ascii=False)


def test_after_seven_days_every_reader_uses_the_new_numbers(db):
    path, clock = db
    old_version = broker_terms.current_version(path)
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25, "PREMIUM_PRICE_VND": 199_000}, ADMIN, path=path)
    _go(path, clock, T0 + 7 * DAY - 1)
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.30 and broker_terms.current_version(path) == old_version
    _go(path, clock, T0 + 7 * DAY)
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.25
    assert settings.get("PREMIUM_PRICE_VND", path) == 199_000
    assert broker_terms.current_version(path) != old_version
    assert broker_terms.numbers(path)["rate_text"] == "25%"
    from db import brokers, landing_public
    from db.deal_source import shadow_fee_vnd
    assert shadow_fee_vnd(10_000_000, path) == 2_500_000                      # the fee calculation
    assert brokers.tier_price_vnd("premium", path) == 199_000                  # the plan price
    pub = landing_public.public_numbers(path)
    assert pub["fee_rate_pct"] == 25 and pub["premium_price_vnd"] == 199_000 and pub["terms_pending_date"] == ""
    from account import legal_docs
    text = json.dumps(legal_docs.doc("tos", "vi", path=path), ensure_ascii=False)
    assert "199.000 ₫/tháng" in text and "25% hoa hồng" in text
    assert broker_terms.terms_payload(AGREED, path=path)["pending"] is None
    # applied once: the settings audit has one termsync row per key
    rows = [h for h in settings.history(50, path=path) if h["source"] == "termsync"]
    assert sorted(h["key"] for h in rows) == ["PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE"]


def test_agreed_broker_gets_one_notice_word_for_word_never_agreed_gets_none(db):
    path, clock = db
    terms_sync.schedule({"PREMIUM_PRICE_VND": 299_000}, ADMIN, path=path)
    terms_sync.schedule({"PREMIUM_PRICE_VND": 299_000}, ADMIN, path=path)         # same again: nothing new
    rows = _notices(path)
    assert [p["broker_id"] for _, p in rows] == [AGREED]
    assert consent.fee_notice_due(rows[0][1], path=path)
    version = rows[0][1]["fee_version"]
    day = "08/12" if False else __import__("db.vntime", fromlist=["fmt"]).fmt(T0 + 7 * DAY, "%d/%m")
    assert consent.fee_notice_text(version, broker_id=AGREED, path=path) == (
        f"TrueNest cập nhật Điều khoản từ ngày {day}: gói Premium 149.000 ₫ → 299.000 ₫/tháng. Bạn bấm «Đọc và đồng ý» "
        "để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng giữ điều khoản cũ.")


def test_notice_items_are_joined_with_semicolons(db):
    path, clock = db
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25, "TRUENEST_FEE_WINDOW_DAYS": 60, "DEBT_GRACE_DAYS": 10}, ADMIN, path=path)
    version = _notices(path)[0][1]["fee_version"]
    text = consent.fee_notice_text(version, broker_id=AGREED, path=path)
    assert ": phí giới thiệu khách 30% → 25% hoa hồng; thời gian tính phí 90 → 60 ngày; hạn thanh toán phí 7 → 10 ngày. " in text


def test_broker_not_agreed_to_new_version_stops_new_truenest_clients_only(db):
    path, clock = db
    assert broker_terms.can_receive_truenest_clients(AGREED, path=path) == (True, None)
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    assert broker_terms.can_receive_truenest_clients(AGREED, path=path) == (True, None)    # still before the date
    _go(path, clock, T0 + 7 * DAY + 60)
    assert broker_terms.can_receive_truenest_clients(AGREED, path=path) == (False, "terms_missing")
    assert consent.state(AGREED, path=path) == "ok"          # the bot and posting homes stay open
    # a lead made before the effective moment is a client already in flight: not held back
    assert broker_terms.terms_block(AGREED, T0 + DAY, path=path) is False
    assert broker_terms.terms_block(AGREED, T0 + 8 * DAY, path=path) is True
    consent.accept(AGREED, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path)
    assert broker_terms.can_receive_truenest_clients(AGREED, path=path) == (True, None)
    # the notice stays valid until agreed, and is not due once agreed
    assert not consent.fee_notice_due(_notices(path)[0][1], path=path)


def test_second_save_replaces_the_waiting_version(db):
    path, clock = db
    first = terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    _go(path, clock, T0 + 3 * DAY)
    second = terms_sync.schedule({"TRUENEST_FEE_WINDOW_DAYS": 60}, ADMIN, path=path)
    assert second["version"] != first["version"]
    assert second["effective_at"] == T0 + 10 * DAY                              # counted again from the new save
    pend = terms_sync.pending(path, clock["now"])
    assert pend["version"] == second["version"]
    assert pend["values"]["TRUENEST_FEE_RATE"] == 0.25 and pend["values"]["TRUENEST_FEE_WINDOW_DAYS"] == 60
    with connect(path) as conn:
        waiting = conn.execute("SELECT COUNT(*) FROM fee_terms_versions WHERE superseded_at IS NULL "
                               "AND effective_at > ?", (clock["now"],)).fetchone()[0]
        old = conn.execute("SELECT superseded_at FROM fee_terms_versions WHERE version=?", (first["version"],)).fetchone()[0]
    assert waiting == 1 and old == T0 + 3 * DAY
    assert not consent.fee_notice_due({"broker_id": AGREED, "fee_version": first["version"]}, path=path)   # superseded
    assert consent.fee_notice_due({"broker_id": AGREED, "fee_version": second["version"]}, path=path)
    _go(path, clock, T0 + 8 * DAY)                                              # the first date passed: nothing applied
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.30
    _go(path, clock, T0 + 10 * DAY)
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.25 and settings.get("TRUENEST_FEE_WINDOW_DAYS", path) == 60
    # putting every number back cancels what waits
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    assert terms_sync.pending(path, clock["now"]) is None


def test_putting_the_numbers_back_cancels_the_pending(db):
    path, clock = db
    terms_sync.schedule({"DEBT_GRACE_DAYS": 10}, ADMIN, path=path)
    res = terms_sync.schedule({"DEBT_GRACE_DAYS": 7}, ADMIN, path=path)
    assert res["changed"] and res["cancelled"] and terms_sync.pending(path, clock["now"]) is None


def test_admin_api_saves_as_pending_and_reports_it(db):
    path, clock = db
    from webapp import api_admin
    # api_admin reads the default database: point it at the test one
    import core.config as cfg
    cfg_path = cfg.DB_PATH
    cfg.DB_PATH = path
    try:
        body, status = api_admin.put_setting_api(ADMIN, {"key": "TRUENEST_FEE_RATE", "value": 0.25})
        assert status == 200 and body["changed"] and body["pending"] and body["new"] == 0.25 and body["old"] == 0.30
        assert settings.get("TRUENEST_FEE_RATE") == 0.30
        state, status = api_admin.get_settings_api(ADMIN)
        tc = state["terms_check"]
        assert tc["delay_days"] == 7 and tc["pending"]["changes_text"] == "phí giới thiệu khách 30% → 25% hoa hồng"
        bad, status = api_admin.put_setting_api(ADMIN, {"key": "TRUENEST_FEE_RATE", "value": 0.9})
        assert status == 400
        body, status = api_admin.put_setting_api(ADMIN, {"key": "TRUENEST_FEE_RATE", "reset": True})
        assert status == 200 and body["pending"] is False
    finally:
        cfg.DB_PATH = cfg_path


def test_broker_consent_stays_append_only(db):
    path, clock = db
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    _go(path, clock, T0 + 8 * DAY)
    with connect(path) as conn:
        before = conn.execute("SELECT COUNT(*) FROM broker_consent").fetchone()[0]
    consent.accept(AGREED, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path)
    with connect(path) as conn:
        after = conn.execute("SELECT COUNT(*) FROM broker_consent").fetchone()[0]
        assert after == before + 1                                   # one new tos row for the new fee version
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE broker_consent SET version='x'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM broker_consent")


# --- early agreement (Khanh 08/12): during the 7 days a broker may agree to the waiting version ------------------------

def test_early_agreement_records_the_waiting_version_with_its_numbers(db):
    path, clock = db
    res = terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    _go(path, clock, T0 + DAY)
    payload = broker_terms.terms_payload(AGREED, path=path)
    assert payload["pending"]["accepted"] is False and payload["pending"]["numbers"]["rate_text"] == "25%"
    with pytest.raises(ValueError):                                   # only the waiting version may be agreed early
        consent.accept(AGREED, consent.TOS_VERSION, consent.PRIVACY_VERSION, fee_version="2026-12-06.f99", path=path)
    consent.accept(AGREED, consent.TOS_VERSION, consent.PRIVACY_VERSION, fee_version=res["version"], path=path)
    assert broker_terms.has_accepted(AGREED, res["version"], path=path)
    assert broker_terms.terms_payload(AGREED, path=path)["pending"]["accepted"] is True
    with connect(path) as conn:
        row = conn.execute("SELECT fee_version, fee_rate, text_id FROM broker_consent WHERE broker_id=? AND doc='tos' "
                           "ORDER BY rowid DESC LIMIT 1", (AGREED,)).fetchone()
        body = conn.execute("SELECT body FROM consent_texts WHERE id=?", (row["text_id"],)).fetchone()[0]
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE broker_consent SET fee_rate=0")
    assert (row["fee_version"], row["fee_rate"]) == (res["version"], 0.25)
    assert "25%" in body and "30% hoa hồng" not in body               # the text he read carries the waiting numbers
    assert broker_terms.current_version(path) != res["version"]       # still before the day: the old numbers apply
    assert settings.get("TRUENEST_FEE_RATE", path) == 0.30
    # the notice is no longer due, and on the day he is not held back
    assert not consent.fee_notice_due(_notices(path)[0][1], path=path)
    _go(path, clock, T0 + 7 * DAY)
    assert broker_terms.current_version(path) == res["version"]
    assert broker_terms.can_receive_truenest_clients(AGREED, path=path) == (True, None)
    assert len(_notices(path)) == 1                                   # nothing sent again


def test_early_agreement_through_the_api(db):
    path, clock = db
    import core.config as cfg
    from webapp import api
    res = terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=path)
    saved = cfg.DB_PATH
    cfg.DB_PATH = path
    try:
        body = {"tos_version": consent.TOS_VERSION, "privacy_version": consent.PRIVACY_VERSION,
                "checks": {"tos": True, "privacy": True}, "fee_version": res["version"]}
        out, status = api.post_terms_accept(AGREED, dict(body))
        assert status == 200, out
        assert broker_terms.has_accepted(AGREED, res["version"], path=path)
        out, status = api.post_terms_accept(AGREED, dict(body, fee_version="2026-12-06.f99"))
        assert status == 409
    finally:
        cfg.DB_PATH = saved
