"""CONSENTTEXT 06/12 (Khanh: lần nào Điều khoản hoặc Chính sách đổi mà môi giới đồng ý thì đều phải lưu lại).

consent_texts keeps, append only, the full text a broker was shown for each (doc, version, fee_version, lang): the
mini app consent sentences (summary + checkbox with the rate filled in) and the legal document as rendered.
Every broker_consent row points at it (text_id). Same version with a different text: ops alert, nothing overwritten.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import hashlib
import json
import sqlite3

import pytest

from core import config
from db import broker_terms, consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
A = 7101


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    alerts = []
    monkeypatch.setattr(consent, "_ops_alert", lambda key, text: alerts.append((key, text)))
    path = str(tmp_path / "t.db")
    init_db(path)
    get_or_create_broker(A, path=path)
    path_alerts = (path, alerts)
    return path_alerts


def _texts(path):
    with connect(path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM consent_texts ORDER BY id")]


def _consents(path):
    with connect(path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM broker_consent WHERE broker_id=? ORDER BY rowid", (A,))]


def test_accept_stores_the_rendered_text_and_links_it(db):
    path, alerts = db
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    texts = {(t["doc"], t["lang"]): t for t in _texts(path)}
    tos = texts[("tos", "vi")]
    body = json.loads(tos["body"])
    assert body["checkbox"].startswith("Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách 25% hoa hồng, chỉ áp dụng")
    assert "{rate}" not in tos["body"] and tos["fee_version"] == broker_terms.current_version(path)
    assert tos["sha256"] == hashlib.sha256(tos["body"].encode("utf-8")).hexdigest()
    rows = _consents(path)
    by_doc = {r["doc"]: r for r in rows}
    assert by_doc["tos"]["text_id"] == tos["id"] and by_doc["privacy"]["text_id"] == texts[("privacy", "vi")]["id"]
    assert ("privacy", "en") not in texts                    # only the language he was shown
    ids = consent.store_texts("en", path=path)
    en = {t["doc"]: t for t in _texts(path) if t["lang"] == "en"}
    assert ids == {"tos": en["tos"]["id"], "privacy": en["privacy"]["id"]}
    assert json.loads(en["privacy"]["body"])["checkbox"] == \
        "I agree that TrueNest processes my personal data under the Privacy policy."
    assert alerts == []


def test_fee_change_makes_a_new_text_old_rows_stay_and_agreeing_again_adds_a_row(db):
    path, alerts = db
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    before = _texts(path)
    settings.set("TRUENEST_FEE_RATE", 0.20, actor=ADMIN, path=path)
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    after = _texts(path)
    assert after[:len(before)] == before                                  # old texts untouched
    new_tos = [t for t in after if t["doc"] == "tos" and t["lang"] == "vi"][-1]
    assert new_tos["fee_version"] == broker_terms.current_version(path)
    assert "20% hoa hồng" in json.loads(new_tos["body"])["checkbox"]
    tos_rows = [r for r in _consents(path) if r["doc"] == "tos"]
    assert len(tos_rows) == 2 and tos_rows[-1]["text_id"] == new_tos["id"]
    assert tos_rows[0]["text_id"] == [t for t in before if t["doc"] == "tos" and t["lang"] == "vi"][0]["id"]
    assert alerts == []


def test_same_version_with_other_text_alerts_and_keeps_the_stored_text(db, monkeypatch):
    path, alerts = db
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    before = _texts(path)
    real = consent._render_text
    monkeypatch.setattr(consent, "_render_text",
                        lambda doc, lang, path=None: real(doc, lang, path) + (" CHANGED" if doc == "tos" else ""))
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    after = _texts(path)
    # CONSENTFIX 12/12: stored rows untouched; the new wording is appended as its own row (fee_version '<fee>#<sha>')
    assert after[:len(before)] == before and len(after) == len(before) + 1
    assert after[-1]["doc"] == "tos" and after[-1]["body"].endswith(" CHANGED")
    assert after[-1]["fee_version"].endswith("#" + after[-1]["sha256"])
    assert alerts and "tos" in alerts[0][1]


def test_update_and_delete_are_refused(db):
    path, _ = db
    consent.accept(A, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    with connect(path) as conn:
        for sql in ("UPDATE consent_texts SET body='x'", "DELETE FROM consent_texts",
                    "UPDATE broker_consent SET fee_rate=0.1", "DELETE FROM broker_consent"):
            with pytest.raises(sqlite3.DatabaseError):
                conn.execute(sql)
