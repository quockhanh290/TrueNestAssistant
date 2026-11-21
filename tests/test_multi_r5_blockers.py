"""Regression coverage for the three MULTI round-5 blockers."""
import datetime as dt

import pytest

from core import config
import db
from db import send_message, send_rules, share
from webapp import api


@pytest.fixture
def world(monkeypatch, tmp_path):
    path = str(tmp_path / "r5.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example.test")
    db.init_db()
    for uid in (801, 802):
        db.get_or_create_broker(uid, f"u{uid}", f"User {uid}")
        db.update_broker(uid, tier="pro", pronoun="chị")
    lids = [db.create_listing(
        801, status="submitted", photo_file_ids=["p"], raw_text="2PN Sơn Trà",
        parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000,
                "building_name": "R5"}, missing_fields=[])]
    cid = db.create_client(801, name="Lan", requirements={
        "district": "Sơn Trà", "bedrooms": 2, "max_price": 15_000_000})
    return path, lids, cid


def _share_request(lids, cid, text, token):
    body, status = api.create_share(801, lids, client_id=cid,
                                    session_token=token, text=text)
    return status, body


def test_literal_share_link_must_be_the_live_page_of_this_review(world):
    _path, lids, cid = world
    own = share.create_share_page(801, lids, client_id=cid)
    other_review = share.create_share_page(801, lids, client_id=cid)
    foreign = share.create_share_page(802, lids, client_id=None)
    expired = share.create_share_page(801, lids, client_id=cid)
    assert share.cancel_share_page(expired, 801)
    before = db.get_client(cid)["sent_listings"]

    for token in (expired, foreign, other_review):
        status, body = _share_request(lids, cid, f"X /s/{token}", own)
        assert status == 400, body  # webapp/api.py:create_share returns the shared refusal
        assert body.get("error") == "bad_share_link"
        assert db.get_client(cid)["sent_listings"] == before

    status, body = _share_request(lids, cid, f"X /s/{own}", own)
    assert status == 200, body
    assert body["token"] == own
    assert [row["id"] for row in db.get_client(cid)["sent_listings"]] == lids


def _assert_bad_links_refused(world):
    _path, lids, cid = world
    own = share.create_share_page(801, lids, client_id=cid)
    bad = share.create_share_page(801, lids, client_id=cid)
    assert share.cancel_share_page(bad, 801)
    before = db.get_client(cid)["sent_listings"]

    status, body = _share_request(lids, cid, f"before /s/{bad} after", own)
    assert status == 400 and body.get("error") == "bad_share_link"
    assert db.get_client(cid)["sent_listings"] == before

    status, body = _share_request(lids, cid, f"/s/{own} and /s/{bad} end", own)
    assert status == 400 and body.get("error") == "bad_share_link"
    assert db.get_client(cid)["sent_listings"] == before


def test_literal_share_links_in_middle_and_two_links_refuse_any_bad_one(world):
    _assert_bad_links_refused(world)


def test_link_boundary_matrix_turns_red_when_old_regex_is_restored(world, monkeypatch):
    monkeypatch.setattr(send_rules, "_SHARE_LINK_RE",
                        __import__("re").compile(r"/s/([A-Za-z0-9_-]+)(?:[/?#]|$)"))
    with pytest.raises(AssertionError):
        _assert_bad_links_refused(world)


def _assert_template_matrix():
    for key in send_message.TEMPLATE_KEYS:
        for lang in send_message.LANGS:
            for client in (None, {"name": "Lan"}):
                for count in (1, 2):
                    listings = [{"id": str(i), "parsed": {"price_vnd": 9_000_000,
                                 "bedrooms": 2, "district": "Sơn Trà"}}
                                for i in range(count)]
                    text = send_message.fill_template(
                        key, lang, client, listings, "chị", {"url": "", "compare_url": ""})
                    assert "  " not in text
                    assert " ," not in text and " ." not in text and " !" not in text
                    assert "{" not in text and "}" not in text
                    if lang != "vi":
                        assert not any(p in text.lower() for p in ("anh", "chị", "anh/chị"))


NAMELESS_CASES = [
    ("short", "vi", "Chào anh/chị! Em gửi anh/chị 1 căn nhé:", "Anh/chị xem rồi nhắn em nha!"),
    # ONEHOME (owner 21/11): one listing gets the approved one-listing closing line (vi/en exact);
    # ko/zh/ru viewing closing lines are Codex translations, checked by meaning in
    # tests/acceptance/linkline/test_onehome.py (None = first line only here).
    ("short", "en", "Hi! I am sending you 1 property:", "Message me after you view it!"),
    ("short", "ko", "안녕하세요! 요청하신 매물 1개를 보내요:", "보신 뒤 연락 주세요!"),
    ("short", "zh", "您好！给您发1套房源：", "看完请联系我！"),
    ("short", "ru", "Здравствуйте! Отправляю вам 1 вариант:", "Напишите после просмотра!"),
    ("viewing", "vi", "Chào anh/chị! Em gửi lại anh/chị 1 căn mình đã trao đổi:", "Anh/chị muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅"),
    ("viewing", "en", "Hi! Here are the 1 property we discussed:", "Tell me when you would like to view it. 📅"),
    ("viewing", "ko", "안녕하세요! 이야기한 매물 1개를 다시 보내요:", None),
    ("viewing", "zh", "您好！这是我们讨论过的1套房源：", None),
    ("viewing", "ru", "Здравствуйте! Вот 1 объект, который мы обсуждали:", None),
]


def test_nameless_template_matrix_has_exact_gate_shapes():
    assert NAMELESS_CASES, "the nameless matrix must cover the gate cases"
    listing = [{"id": "1", "parsed": {"price_vnd": 9_000_000,
                                      "bedrooms": 2, "district": "Sơn Trà"}}]
    for key, lang, first, last in NAMELESS_CASES:
        text = send_message.fill_template(key, lang, None, listing, "chị",
                                           {"url": "", "compare_url": ""})
        lines = [line for line in text.splitlines() if line.strip()]
        assert lines[0] == first
        if last is not None:
            assert lines[-1] == last


def test_all_templates_languages_names_counts_are_whole_sentences():
    _assert_template_matrix()


def test_template_matrix_turns_red_when_foreign_pronoun_rule_is_mutated():
    mutation = pytest.MonkeyPatch()
    try:
        mutation.setattr(send_message, "normalize_lang", lambda _lang: "vi")
        with pytest.raises(AssertionError):
            _assert_template_matrix()
    finally:
        mutation.undo()


def test_send_listing_options_carries_match_metadata(world):
    _path, lids, cid = world
    client = db.get_client(cid)
    client["pets"] = "có mèo"
    db.update_client(cid, broker_id=801, pets="có mèo")
    row = db.get_listing(lids[0])
    parsed = dict(row["parsed"])
    parsed["pet_policy"] = "not_allowed"
    db.update_listing(lids[0], parsed=parsed)
    result = send_rules.send_listing_options(801, cid)
    assert result["ok"]
    item = result["items"][0]
    assert item["matched"] is True
    assert item["match_score"] is not None
    assert item["pet_note"] == send_rules.matching.PET_NOT_ALLOWED_NOTE
