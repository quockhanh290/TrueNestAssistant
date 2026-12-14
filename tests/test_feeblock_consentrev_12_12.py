"""CONSENTFIX 12/12 (Khanh duyet): every consent row points at the exact text the broker was shown.

The Terms text changed while TOS_VERSION stayed 2026-12-10. consent_texts is keyed (doc, version, fee_version, lang),
so when the DB already holds the older text under that key, store_texts used to hand back None and the new broker's
broker_consent.text_id was NULL (no evidence of what he agreed to). Now a changed text gets its own appended row
(keyed by its sha256), the old row stays as it was, and brokers who already agreed are not asked again.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import hashlib
import json

import pytest

from core import config
from db import consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db

ADMIN = 1
OLD = 7201      # agreed while the older text was live
NEW = 7202      # agrees after the text changed, same version
NEW2 = 7203


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    alerts = []
    monkeypatch.setattr(consent, "_ops_alert", lambda key, text: alerts.append((key, text)))
    path = str(tmp_path / "t.db")
    init_db(path)
    for uid in (OLD, NEW, NEW2):
        get_or_create_broker(uid, path=path)
    return path, alerts


def _texts(path):
    with connect(path) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM consent_texts ORDER BY id")]


def _consent(path, broker_id):
    with connect(path) as conn:
        return {r["doc"]: dict(r) for r in conn.execute(
            "SELECT * FROM broker_consent WHERE broker_id=? ORDER BY rowid", (broker_id,))}


def _old_text_live(monkeypatch, docs):
    """Render the 'older' text (what was deployed before the wording change) for the given docs."""
    real = consent._render_text
    monkeypatch.setattr(consent, "_render_text", lambda doc, lang, path=None, nums=None:
                        real(doc, lang, path, nums) + (" OLD WORDING" if doc in docs else ""))
    return real


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_new_broker_after_text_change_gets_the_text_he_saw(db, monkeypatch, lang):
    path, alerts = db
    real = _old_text_live(monkeypatch, {"tos", "privacy"})
    consent.accept(OLD, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang=lang)
    before = _texts(path)
    old_ids = {d: r["text_id"] for d, r in _consent(path, OLD).items()}
    assert all(old_ids.values())
    monkeypatch.setattr(consent, "_render_text", real)          # deploy: new wording, same version

    consent.accept(NEW, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang=lang)
    rows = _consent(path, NEW)
    after = _texts(path)
    assert after[:len(before)] == before                         # append only: old rows untouched
    by_id = {t["id"]: t for t in after}
    for doc in ("tos", "privacy"):
        tid = rows[doc]["text_id"]
        assert tid is not None, f"{doc} {lang}: text_id NULL"
        assert tid != old_ids[doc]
        shown = by_id[tid]
        assert shown["doc"] == doc and shown["lang"] == lang and shown["version"] == rows[doc]["version"]
        assert shown["body"] == real(doc, lang, path)            # exactly the text on screen
        assert "OLD WORDING" not in shown["body"]
        assert shown["sha256"] == hashlib.sha256(shown["body"].encode("utf-8")).hexdigest()
    assert alerts                                                # ops still told the wording changed in place

    # the old broker keeps pointing at the old wording
    assert {d: r["text_id"] for d, r in _consent(path, OLD).items()} == old_ids
    assert "OLD WORDING" in by_id[old_ids["tos"]]["body"]

    # a second new broker reuses the new row, nothing else appended, no second alert
    n_alerts, n_texts = len(alerts), len(after)
    consent.accept(NEW2, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang=lang)
    assert {d: r["text_id"] for d, r in _consent(path, NEW2).items()} == \
        {d: r["text_id"] for d, r in rows.items()}
    assert len(_texts(path)) == n_texts and len(alerts) == n_alerts


def test_wording_change_back_and_forth_reuses_stored_rows(db, monkeypatch):
    path, _ = db
    real = _old_text_live(monkeypatch, {"tos"})
    old = consent.store_texts("vi", path=path)
    monkeypatch.setattr(consent, "_render_text", real)
    new = consent.store_texts("vi", path=path)
    assert new["tos"] and new["tos"] != old["tos"] and new["privacy"] == old["privacy"]
    _old_text_live(monkeypatch, {"tos"})
    assert consent.store_texts("vi", path=path) == old            # the older wording maps to its own row again
    assert len(_texts(path)) == 3


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("on_rent", [True, False])
def test_stored_checkbox_is_the_sentence_of_the_fee_mode_on_screen(db, lang, on_rent):
    """pages-terms.js shows COPY.tosRent while numbers.on_rent, else COPY.tos; the stored text must say the same."""
    from webapp import broker_text
    path, _ = db
    settings.set("TRUENEST_FEE_ON_RENT", on_rent, actor=ADMIN, path=path)
    consent.accept(NEW, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang=lang)
    tid = _consent(path, NEW)["tos"]["text_id"]
    body = json.loads({t["id"]: t for t in _texts(path)}[tid]["body"])
    copy = consent._page_copy()
    want = copy["tosRent" if on_rent else "tos"]
    if lang == "en":
        want = broker_text.EN[want]
    assert body["checkbox"] == want.replace("{rate}", "25%")
    rent_word = "one month's rent" if lang == "en" else "một tháng tiền nhà"
    assert (rent_word in body["checkbox"]) is on_rent
    if lang == "vi":
        assert ("25% hoa hồng" in body["checkbox"]) is (not on_rent)


def test_broker_who_agreed_before_the_change_is_not_asked_again(db, monkeypatch):
    path, _ = db
    settings.set("CONSENT_GATE_ENABLED", True, actor=ADMIN, path=path)
    real = _old_text_live(monkeypatch, {"tos", "privacy"})
    consent.accept(OLD, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    monkeypatch.setattr(consent, "_render_text", real)
    consent.accept(NEW, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=path, lang="vi")
    assert consent.state(OLD, path=path) == "ok"
    assert consent.state(NEW, path=path) == "ok"
    assert consent.detect_version_change(path=path) == 0
    json.dumps(_consent(path, OLD))                              # rows readable, nothing rewritten
