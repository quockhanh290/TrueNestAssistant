"""RECONSENTPN 06/12: T-RECONSENT-FEE follows the broker's pronoun («bạn» when none chosen, Khanh 05/12).
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import pytest

from core import config
from db import consent
from db.brokers import get_or_create_broker
from db.core import connect, init_db

A, B = 8201, 8202


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: False)
    path = str(tmp_path / "t.db")
    init_db(path)
    for b in (A, B):
        get_or_create_broker(b, path=path)
    return path


def test_fee_notice_follows_the_pronoun(db):
    nums = {"rate_text": "25%", "window_days": 60}
    vi = consent.fee_notice_text(nums, "vi", broker_id=A, path=db)
    assert "Bạn đồng ý bản mới" in vi and "Anh/chị" not in vi and "<<" not in vi
    with connect(db) as conn:
        conn.execute("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (B,))
        conn.commit()
    assert "Anh đồng ý bản mới" in consent.fee_notice_text(nums, "vi", broker_id=B, path=db)
    assert "<<" not in consent.fee_notice_text(nums, "en", broker_id=B, path=db)
