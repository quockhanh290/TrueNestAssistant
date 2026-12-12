"""RECONSENT 06/12 (Khanh: «Khi nào có thay đổi trong điều khoản và chính sách thì bot tự gởi tin nhắn yêu cầu môi
giới đồng ý lại»). One Daisy message per broker who agreed to an older version, once per version:
  - TOS_VERSION / PRIVACY_VERSION raised in code: found by consent.detect_version_change() (db.migrate + bot start),
    message T-GRACE-DM with a 7-day deadline (consent_grace row);
  - fee-terms version made by FEEVERSION: message T-RECONSENT-FEE (consent_fee row), no deadline.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import json

import pytest

from core import config
from db import broker_terms, consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
A, B, NEVER = 6101, 6102, 6103


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    path = str(tmp_path / "t.db")
    init_db(path)
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=path)
    for b in (A, B, NEVER):
        get_or_create_broker(b, path=path)
    return path


def _old_consent(path, broker_id, version="2026-12-04"):
    with connect(path) as conn:
        conn.executescript(consent._SCHEMA)
        consent.migrate(conn)
        for doc in ("tos", "privacy"):
            conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel) VALUES (?,?,?,1.0,'miniapp')",
                         (broker_id, doc, version))
        conn.commit()


def _rows(path, ntype):
    with connect(path) as conn:
        try:
            rows = conn.execute("SELECT payload FROM outbox_notifications WHERE ntype=?", (ntype,)).fetchall()
        except Exception:
            return []
    return [json.loads(r[0]) for r in rows]


def test_version_raise_queues_one_message_per_old_acceptor_once(db):
    _old_consent(db, A)
    _old_consent(db, B)
    consent.accept(B, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)   # B already on the new version
    consent.detect_version_change(now=2_000_000.0, path=db)
    consent.detect_version_change(now=2_000_100.0, path=db)                       # bot restart: no second message
    got = sorted(p["broker_id"] for p in _rows(db, "consent_grace"))
    assert got == [A]                                       # NEVER (never agreed) and B (agreed new) get nothing
    assert _rows(db, "consent_grace")[0]["deadline"] == 2_000_000.0 + consent.GRACE_DAYS * 86400


def test_old_acceptor_gets_seven_days_grace_then_required(db):
    _old_consent(db, A)
    consent.rule_since(now=1_000.0, path=db)
    consent.detect_version_change(now=2_000_000.0, path=db)
    assert consent.state(A, now=2_000_000.0 + 86400, path=db) == "grace"
    assert consent.state(A, now=2_000_000.0 + 8 * 86400, path=db) == "required"
    assert consent.state(NEVER, now=2_000_000.0 + 86400, path=db) == "required"


def test_flag_off_queues_nothing_and_does_not_burn_the_version(db):
    settings.set("CONSENT_GATE_ENABLED", False, actor=ADMIN, path=db)
    _old_consent(db, A)
    consent.detect_version_change(now=2_000_000.0, path=db)
    assert _rows(db, "consent_grace") == []
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=db)
    consent.detect_version_change(now=2_000_500.0, path=db)
    assert [p["broker_id"] for p in _rows(db, "consent_grace")] == [A]


def test_fee_change_queues_one_message_per_broker_who_agreed_an_older_fee_version(db):
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    rows = _rows(db, "consent_fee")
    assert [p["broker_id"] for p in rows] == [A]
    assert rows[0]["fee_version"] == broker_terms.current_version(db)
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    assert consent.fee_notice_due(rows[0], path=db) is False          # agreed again: the queued row is skipped
    settings.set("TRUENEST_FEE_RATE", 0.25, actor=ADMIN, path=db)
    assert sorted(p["broker_id"] for p in _rows(db, "consent_fee")) == [A, A]


def test_fee_notice_text_uses_the_numbers(db):
    # TERMSYNC 08/12: the sentence takes a fee-terms VERSION (effective day + items), Vietnamese only
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    version = broker_terms.current_version(db)
    vi = consent.fee_notice_text(version, "vi", path=db)
    assert vi.startswith("TrueNest cập nhật Điều khoản từ ngày ") and "phí giới thiệu khách 20% hoa hồng" in vi
    assert "Bạn bấm «Đọc và đồng ý»" in vi and "{" not in vi and "<<" not in vi


def test_fee_notice_carries_the_numbers_of_the_noticed_version_not_a_stale_cache(db):
    """FEENOTICE 07/12: another process holds the settings cache (CACHE_SECONDS) with the old rate when the rate
    changes; the notice must still say the new version's rate."""
    _old_consent(db, A)
    broker_terms.accept(A, broker_terms.CURRENT_VERSION, path=db)
    assert broker_terms.numbers(path=db)["rate_text"] == "25%"      # this process now caches 0.25
    cached = dict(settings._cache)
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=db)
    settings._cache.update(cached)                                    # the "bot process" never saw the write
    assert broker_terms.numbers(path=db)["rate_text"] == "25%"      # proves the stale cache is real
    payload = _rows(db, "consent_fee")[0]
    nums = broker_terms.numbers_for_version(payload["fee_version"], path=db)
    assert nums["rate_text"] == "20%"
    assert "20%" in consent.fee_notice_text(payload["fee_version"], "vi", broker_id=A, path=db)
