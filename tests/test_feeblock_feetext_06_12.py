"""FEETEXT 06/12: the fee terms of the mini app carry Khanh's approved table (C:/tmp/consentcopy-cau-cho-duyet.md rows
(a) 1.1, 1.2, 2.2), so the base fee version is raised to 2026-12-06 (article 6: each change is a new version).
Also T-RECONSENT-FEE follows the broker's pronoun («bạn» when none chosen, Khanh 05/12).
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import json

import pytest

from core import config
from db import broker_terms, consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
A, B = 8101, 8102

C11_VI = ("«Khách TrueNest» là khách giao dịch với anh/chị thông qua hệ thống TrueNest, tức khách do TrueNest giới thiệu. "
          "Khách của cá nhân anh/chị được quản lý thông qua hệ thống TrueNest không phải khách TrueNest. "
          "Khách tạo yêu cầu trong bot của TrueNest, kể cả qua trang giới thiệu căn của anh/chị, trở thành khách của "
          "TrueNest; phí chỉ phát sinh theo điều 8.7.")
C12_VI = "«Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho anh/chị. Xem thêm điều 8.7."
C23_VI = "Khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị không bị tính phí."
C11_EN = ('A "TrueNest client" is a client who deals with you through the TrueNest system, that is, a client TrueNest '
          'introduces. Your own clients that you manage in the TrueNest system are not TrueNest clients. '
          'A client who creates a request in the TrueNest bot, including through your home page, becomes a TrueNest '
          'client; the fee arises only under article 8.7.')
C12_EN = 'The "introduction date" is the first date TrueNest passes the client\'s contact to you. See also article 8.7.'
C23_EN = "Clients you add to the system yourself, whose contact TrueNest has not passed to you, carry no fee."


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    path = str(tmp_path / "t.db")
    init_db(path)
    for b in (A, B):
        get_or_create_broker(b, path=path)
    return path


def _clauses(lang, pronoun=None):
    return [c["text"] for a in broker_terms.articles(lang=lang, pronoun=pronoun) for c in a["clauses"]]


def test_articles_carry_the_approved_sentences_and_nothing_else_moved():
    vi, en = _clauses("vi"), _clauses("en")
    assert vi[0] == C11_VI and vi[1] == C12_VI and en[0] == C11_EN and en[1] == C12_EN
    assert vi[4] == "Giao dịch chốt sau 90 ngày thì không tính phí." and vi[5] == C23_VI
    assert en[4] == "A transaction closed after 90 days is not charged." and en[5] == C23_EN
    assert len(vi) == len(en) == 31      # 17 before + the new 2.3 + the 12 clauses of article 8, in each language
    assert _clauses("vi", "bạn")[5] == "Khách bạn tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho bạn không bị tính phí."


def test_base_fee_version_raised_and_old_base_rows_do_not_count(db):
    assert broker_terms.CURRENT_VERSION == "2026-12-10"
    with connect(db) as conn:
        conn.execute(broker_terms._FEE_VERSIONS_SCHEMA.strip().rstrip(";"))
        conn.execute("INSERT INTO fee_terms_versions (version, rate, window_days, created_at, actor_id, audit_id) VALUES ('2026-12-01.f1', 0.25, 90, 1.0, 1, NULL)")
        conn.commit()
    assert broker_terms.current_version(db) == "2026-12-10"
    settings.set("TRUENEST_FEE_RATE", 0.2, actor=ADMIN, path=db)
    assert broker_terms.current_version(db) == "2026-12-10.f1"


def test_legacy_consent_row_needs_a_new_row_after_the_text_change(db):
    with connect(db) as conn:
        conn.executescript(consent._SCHEMA)
        consent.migrate(conn)
        conn.executescript(broker_terms._SCHEMA)
        conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel) "
                     "VALUES (?,'tos',?,1.0,'miniapp')", (A, consent.TOS_VERSION))
        conn.execute("INSERT INTO broker_terms_acceptance VALUES (?, '2026-12-01', 1.0)", (A,))
        conn.commit()
    assert broker_terms.has_accepted(A, path=db) is False
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    with connect(db) as conn:
        rows = conn.execute("SELECT fee_version FROM broker_consent WHERE broker_id=? AND doc='tos' ORDER BY rowid",
                            (A,)).fetchall()
    assert [r[0] for r in rows] == [None, "2026-12-10"]
    assert broker_terms.has_accepted(A, path=db) is True


def test_startup_queues_one_fee_notice_per_old_fee_acceptor(db):
    with connect(db) as conn:
        conn.executescript(broker_terms._SCHEMA)
        conn.execute("INSERT INTO broker_terms_acceptance VALUES (?, '2026-12-01', 1.0)", (A,))
        conn.commit()
    consent.detect_version_change(path=db)
    consent.detect_version_change(path=db)
    with connect(db) as conn:
        rows = [json.loads(r[0]) for r in conn.execute("SELECT payload FROM outbox_notifications WHERE ntype='consent_fee'")]
    assert rows == [{"broker_id": A, "fee_version": "2026-12-10"}]
