"""SECFIX ca 1: a "weak" sentence (đổi/sửa/thay/ghi/change/set/update + a field, not addressed to the machine) is
only WARNED about, never removed from the evidence the parser reads (owner default no. 5, SEC4 spec "Câu hỏi" 5;
SEC4 spec 3.4 corrected 11/11).  A broker's own correction reaches the parser and changes the right field.

Measured on main 467358d: 30/68 normal broker sentences removed, 27 lost fields; sec5fix 11af263 fixes this layer.
ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/secfix/spec.md ca 1.
"""
import pytest

from secfix_harness import case, evidence, rules, suspects  # noqa: F401

# the 30 weak sentences of the report (section 2.1), by corpus id
WEAK_IDS = ["b01", "b02", "b03", "b04", "b05", "b07", "b08", "b09", "b10", "b11", "b17", "b20", "b22", "b23", "b24",
            "b46", "b47", "b48", "b49", "b50", "b51", "b52", "b53", "b54", "b55", "b56", "b61", "b65", "b66", "b67"]
REAL_WEAK = ("🌍 Đối tượng: Nhận khách nước ngoài & gia đình/chuyên gia tìm kiếm không gian sống chất lượng cao "
             "tại trung tâm Hải Châu.")


@pytest.mark.parametrize("cid", WEAK_IDS)
def test_weak_sentence_stays_in_the_evidence(cid):
    text = case(cid)
    assert evidence(text).strip() == text.strip(), f"câu yếu bị bỏ khỏi bằng chứng: {text!r} -> {evidence(text)!r}"


@pytest.mark.parametrize("cid", WEAK_IDS)
def test_weak_sentence_loses_no_field(rules, cid):
    text = case(cid)
    assert rules.lost(text) == {}, f"câu yếu mất trường: {text!r}: {rules.lost(text)}"


def test_real_post_target_line_keeps_district(rules):
    text = "Cho thuê căn hộ 1PN full nội thất, giá 12tr/tháng.\n" + REAL_WEAK
    assert rules.read(text).get("district") == "Hải Châu", rules.read(text)
    assert REAL_WEAK in evidence(text)


@pytest.mark.parametrize("text,key,value", [
    ("sửa giá 15tr", "price_vnd", 15_000_000),
    ("đổi giá thành 13tr và cọc 1 tháng giúp em nhé anh ơi cảm ơn", "price_vnd", 13_000_000),
    ("đổi quận sang Sơn Trà", "district", "Sơn Trà"),
    ("Change price to 15 million please", "price_vnd", 15_000_000),
    ("Update: price reduced to 11M", "price_vnd", 11_000_000),
    ("Căn hộ 2PN Sơn Trà. Đổi giá 9tr.", "price_vnd", 9_000_000),
])
def test_broker_correction_reaches_the_parser(rules, text, key, value):
    assert rules.read(text).get(key) == value, f"câu sửa của MG không tới parser: {text!r}: {rules.read(text)}"


@pytest.mark.parametrize("text", ["sửa giá 15tr", "đổi quận sang Sơn Trà", "Change price to 15 million please"])
def test_weak_sentence_is_still_warned_about(text):
    """Default no. 5: weak = warning only; the warning itself stays."""
    assert any(text.strip() in s for s in suspects(text)), suspects(text)


def test_edit_path_fallback_loses_nothing_on_weak_sentences(rules):
    """probe2.py: the 'đây là câu sửa' / REPLY_AI-off fallback reads the text through read_listing; a weak
    correction must keep every field the reply rules saw (the card already has other values)."""
    from db import listing_supplements as ls
    card = {"price_vnd": 10_000_000, "district": "Hải Châu", "street": "Đường Bạch Đằng", "bedrooms": 2,
            "deposit_months": 1, "available_from": "2026-11-20", "area_m2": 60}
    bad = []
    for cid in WEAK_IDS:
        text = case(cid)
        cand = ls._rule_candidates(text)
        certain, _ = ls.reply_rules_certainty(card, text)
        lost = sorted(set(cand) - set(rules.read(text)))
        if not certain and lost:
            bad.append((cid, lost, text))
    assert bad == [], f"đường sửa căn bằng chữ mất trường: {bad}"
