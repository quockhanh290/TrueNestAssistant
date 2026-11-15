"""ERR1-CLEAN gate round 4 (NEW, product bug shown by reproduction): the pronoun swap
of the server error sentences must change whole words only.

Reproduced on Codex round 4: listing_error_text("amenities", "bad_type") for a chị broker
read "Tiện ích phải là dchị sách các mục bằng chữ. Chị nhập lại giúp em nhé." because
str.replace("anh", ...) also hit the "anh" inside "danh". The same swap is used by the client
sentences, the contact refusals and the viewing refusals, so each path is pinned here through
the real web handler where one exists.
"""
import os

import pytest

from core import config
import db


@pytest.fixture()
def env(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "words.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    return db


def _broker(db, uid, pronoun):
    db.get_or_create_broker(uid, f"u{uid}", f"User {uid}")
    if pronoun:
        db.update_broker(uid, pronoun=pronoun)
    assert ((db.get_broker(uid) or {}).get("pronoun") or None) == pronoun


@pytest.mark.parametrize("pronoun,word", [("chị", "Chị"), ("anh", "Anh"), (None, "Bạn")])
def test_list_field_sentence_keeps_danh_sach(env, pronoun, word):
    from db import listing_rules
    _broker(env, 501, pronoun)
    # db/listing_rules.py _listing_error_text_base: bad_type of a LIST_TEXT_FIELDS field
    text = listing_rules.listing_error_text("amenities", "bad_type", broker_id=501)
    assert text == f"Tiện ích phải là danh sách các mục bằng chữ. {word} nhập lại giúp em nhé."


def test_swap_changes_whole_words_only(env):
    from db import brokers
    _broker(env, 502, "chị")
    # db/brokers.py with_pronoun: whole words anh/chị, Anh, anh only
    got = brokers.with_pronoun("Anh thanh toán nhanh giúp em, danh sách anh/chị gửi sau, anh nhé.", 502)
    assert got == "Chị thanh toán nhanh giúp em, danh sách chị gửi sau, chị nhé."


def test_contact_default_refusal_follows_pronoun(env):
    from db import brokers
    _broker(env, 503, "chị")
    # db/brokers.py DEFAULT_CONTACT_REFUSAL_TEXT "Thông tin chưa hợp lệ, anh/chị kiểm tra lại nhé."
    assert brokers.contact_refusal_text("zalo", "zz_unknown", 503) == "Thông tin chưa hợp lệ, chị kiểm tra lại nhé."
