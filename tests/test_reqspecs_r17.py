"""Kiểm thử hẹp cho REQSPECS round 17."""
import asyncio
from types import SimpleNamespace

import pytest

import db
import feat_intake
import feat_listings
import parser
import write_core


def _update(uid):
    class Message:
        async def reply_text(self, *args, **kwargs):
            return None
    return SimpleNamespace(
        effective_user=SimpleNamespace(id=uid),
        effective_chat=SimpleNamespace(id=uid),
        message=Message(),
    )


class _Bot:
    async def send_message(self, *args, **kwargs):
        return None


def _deposit_listing(uid, field="deposit_months"):
    db.init_db()
    db.get_or_create_broker(uid, "r17", "R17")
    return db.create_listing(uid, status="pending_info", photo_file_ids=["p"],
                             parsed={"price_vnd": 12_000_000,
                                     "primary_phone": "0905123456",
                                     "district": "Sơn Trà", "bedrooms": 2,
                                     "bathrooms": 1, "property_type": "apartment",
                                     "furnishing": "full", "available_from": "2026-11-01",
                                     "min_lease_months": 1, "pet_policy": "ask"})


@pytest.mark.parametrize("text, expected", [("cọc 0,5 tháng", 0.5),
                                              ("cọc 0.5 tháng", 0.5),
                                              ("cọc 0 tháng", 0.0)])
def test_deposit_post_parser_keeps_zero_decimal_distinct(text, expected):
    # parser.py:375-379 defines decimal deposit and explicit zero precedence.
    assert parser.parse_deposit_lease(text)["deposit_months"][0] == expected
    # parser.py:591-592 stores the post-parser result in the real listing path.
    assert parser.parse_listing(text)["fields"]["deposit_months"] == expected
    # feat_listings.py:1089-1099 is the real saved-listing edit validator.
    assert feat_listings._validate_edit("deposit_months", text)[0] == expected


@pytest.mark.parametrize("text, expected", [("cọc 0,5 tháng", 0.5),
                                              ("cọc 0.5 tháng", 0.5),
                                              ("cọc 0 tháng", 0.0)])
def test_deposit_real_typed_answer_path(text, expected):
    # feat_intake.py:1959-1971 parses and persists typed answers.
    uid = 171701
    lid = _deposit_listing(uid)
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    awaiting = {"listing_id": lid, "field": "deposit_months", "remaining": []}
    asyncio.run(feat_intake._handle_answer(_update(uid), ctx, awaiting, text))
    assert db.get_listing(lid)["parsed"]["deposit_months"] == expected


@pytest.mark.parametrize("text", [
    "nhận cho mình", "nhận cho thuê dài hạn", "chấp nhận cho thuê ngắn hạn",
    "nhận cho khách nước ngoài", "cấm cho thuê lại", "có chỗ nhỏ để xe",
    "nhận cho người nước ngoài", "chấp nhận cho sinh viên", "nhận cho gia đình",
    "cấm chỗ đậu xe ô tô", "cấm chỗ hút thuốc", "không nhận cho ở ghép",
    "không nhận chỗ ở ngắn hạn", "mẹo nhỏ tiết kiệm",
])
def test_pet_reader_keeps_non_pet_cho_phrases_empty(text):
    # parser.py:295-312 must not infer pet_policy from folded ``cho``.
    assert parser.parse_pet(text) == (None, None)
    assert "pet_policy" not in parser.parse_listing(text)["fields"]


def test_pet_reader_accepts_small_dogs_as_small_only():
    # parser.py:295-312 preserves accented chó as an animal signal.
    assert parser.parse_pet("nhận chó nhỏ") == ("small_only", "medium")
    assert parser.parse_listing("nhận chó nhỏ")["fields"]["pet_policy"] == "small_only"


@pytest.mark.parametrize("text", ["cấm cát", "nhận cát vàng", "không nhận cát"])
def test_pet_reader_does_not_fold_vietnamese_cat_sand_into_cat(text):
    # parser.py:295-305 protects whole English dog/cat words before accent folding.
    assert parser.parse_pet(text) == (None, None)


@pytest.mark.parametrize("text", ["no dogs", "cats ok"])
def test_pet_reader_keeps_non_whole_english_animal_words_empty(text):
    # parser.py:295-305 matches dog/cat only as whole English words.
    assert parser.parse_pet(text) == (None, None)


def test_pet_reader_still_accepts_pet_friendly_dog():
    # parser.py:313-316 treats the explicit pet term as an allowed policy.
    assert parser.parse_pet("pet friendly dog") == ("allowed", "medium")


@pytest.mark.xfail(strict=True, reason="REQSPECS-CLEAN: lease parser cleanup")
def test_clean_lease_rejects_duration_in_context():
    assert "min_lease_months" not in parser.parse_listing("đã cho thuê 3 năm nay")["fields"]
    assert "min_lease_months" not in parser.parse_listing("full HD 2 năm")["fields"]
    assert parser.parse_listing("HĐ từ 3 tháng - 6 tháng - 1 năm")["fields"]["min_lease_months"] == 3


@pytest.mark.xfail(strict=True, reason="REQSPECS-CLEAN: shared form of address")
def test_clean_saved_listing_refusal_uses_shared_address():
    # feat_listings.py:1269-1275 currently uses the fixed legacy salutation.
    refusal = feat_listings._intake_button_refusal(
        {"id": "tg:r17", "status": "submitted"}, "tg:other")
    assert "anh" not in refusal.lower()


@pytest.mark.xfail(strict=True, reason="REQSPECS-CLEAN: bot/web available_from parity")
def test_clean_submit_listing_normalizes_available_from_like_web(monkeypatch):
    # write_core.submit_listing must accept the same user-facing date value as web create.
    db.init_db()
    uid = 171702
    db.get_or_create_broker(uid, "r17bot", "R17 bot")
    calls = []
    real_normalize = write_core.listing_rules.normalize_available_from
    monkeypatch.setattr(
        write_core.listing_rules, "normalize_available_from",
        lambda value, *args, **kwargs: (calls.append(value) or
                                         real_normalize(value, *args, **kwargs)))
    lid = db.create_listing(uid, status="draft", photo_file_ids=["p"], parsed={
        "price_vnd": 12_000_000, "primary_phone": "0905123456",
        "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
        "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "min_lease_months": 1,
        "deposit_months": 1, "pet_policy": "ask"})
    result = write_core.submit_listing(uid, lid, source="bot")
    assert result["submitted"]
    assert calls == ["2026-11-01"]


@pytest.mark.xfail(strict=True, reason="REQSPECS-CLEAN: English date normalization")
def test_clean_english_from_october_date_is_normalized():
    from datetime import date
    from db.listing_rules import normalize_available_from

    fixed_vietnam_today = date(2026, 9, 30)
    assert normalize_available_from("from october 1", today=fixed_vietnam_today) == normalize_available_from(
        "1/10", today=fixed_vietnam_today)
