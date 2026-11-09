"""DESCFIX D1 (owner 09/11): the contact filter cuts by sentence/segment around the contact word, not the whole line.

A RID post pasted as one line used to lose everything (a "Zalo" at the end killed the only line) -> no_source.
Function under test: db.rawdesc.filtered_source(raw_text) -> str (contract in descfix_harness.py docstring).
"""
import re

import pytest

from descfix_harness import (EMPTY_24, NO_SOURCE_ON_MAIN, PARSED, RAW_EN, EXPECTED_EN, RAW_VI_ONE_LINE, TODO,
                             leaks, letters, load_items, need, vn_phones, world)  # noqa: F401

ITEMS = load_items()


def filtered(raw):
    return need("db.rawdesc", "filtered_source")(raw)


def has_source(raw):
    return need("db.rawdesc", "has_source")({"raw_text": raw})


# --- tool check: the test's own phone detector really sees the phones (a clean result must not be a blind tool) --
def test_tool_phone_detector_sees_every_holdout4_phone():
    """Holdout-4 picking notes: 40 posts carry a real phone (4 in odd groupings), 20 carry none."""
    with_phone = {n for n, r in ITEMS.items() if vn_phones(r["raw_text"])}
    assert with_phone == {n for n, r in ITEMS.items() if r["has_phone"]}
    assert len(with_phone) == 40
    for odd in ("0905 123 456", "09.05.12.34.56", "+84 905 123 456", "+84 7666 17590", "84 89 822 00 37",
                "0905123456", "(+84) 905-123-456"):
        assert vn_phones("Căn đẹp " + odd + " nhé"), odd
    for not_phone in ("Giá 4.300.000 VNĐ", "18,500,000 VND/month", "1,000,000,000 đồng", "P306 tầng 3",
                      "B2-8-8 Sun Cosmo", "Ngày 3/11"):
        assert not vn_phones(not_phone), not_phone


def test_main_measurement_still_holds_before_the_fix():
    """Baseline the D1(a) list comes from: on the unfixed has_source these 23 posts have no source.
    (Stays true only until the fix; after it the gate drops this test together with the xfail markers.)"""
    try:
        need("db.rawdesc", "filtered_source")
    except BaseException:
        assert [n for n in ITEMS if not has_source(ITEMS[n]["raw_text"])] == list(NO_SOURCE_ON_MAIN)
        return
    pytest.skip("filtered_source exists: baseline belongs to the unfixed code")


# --- D1(a) the 24 empty posts get a source ---------------------------------------------------------------------
@pytest.mark.parametrize("n", EMPTY_24)
def test_a_empty_post_now_has_a_source(n):
    raw = ITEMS[n]["raw_text"]
    text = filtered(raw)
    assert isinstance(text, str) and text.strip(), f"#{n}: filtered source is empty"
    assert has_source(raw) is True, f"#{n}: has_source still False; filtered = {text[:200]!r}"


@pytest.mark.parametrize("n,words", [
    (2, ["nội thất", "gần biển"]),
    (3, ["ban công", "máy giặt", "thang máy"]),
    (8, ["swimming pool", "gym"]),
    (16, ["river view", "high floor"]),
    (42, ["hồ bơi", "sân thượng"]),
    (60, ["swimming pool", "washing machine"]),
])
def test_a_describing_words_survive(n, words):
    """The cut keeps the post's own describing words (an empty or near-empty result is not a fix)."""
    text = filtered(ITEMS[n]["raw_text"]).casefold()
    missing = [w for w in words if w not in text]
    assert not missing, f"#{n}: lost {missing}; filtered = {text[:300]!r}"


def test_a_has_source_measures_the_filtered_text():
    rawdesc = need("db.rawdesc")
    wrong = [n for n, r in ITEMS.items()
             if has_source(r["raw_text"]) != (letters(filtered(r["raw_text"])) >= rawdesc.MIN_SOURCE_LETTERS)]
    assert not wrong, f"has_source disagrees with filtered_source on {wrong}"


def test_a_control_posts_with_a_source_keep_it():
    """Control (green now, must stay green): the 37 posts that already had a source still have one."""
    lost = [n for n in ITEMS if n not in NO_SOURCE_ON_MAIN and not has_source(ITEMS[n]["raw_text"])]
    assert not lost, lost


# --- D1(b) nothing of the contact reaches the model, on all 60 posts ---------------------------------------------
@pytest.mark.parametrize("n", sorted(ITEMS))
def test_b_filtered_source_has_no_contact(n):
    raw = ITEMS[n]["raw_text"]
    bad = leaks(filtered(raw), raw)
    assert not bad, f"#{n}: {bad}"


# --- D1(c) separators inside one line ----------------------------------------------------------------------------
CASES = [
    ("full_stop", "Căn 2PN view biển, full nội thất, ban công rộng thoáng mát. Zalo 0905 123 456",
     ["2PN", "view biển", "nội thất", "ban công"]),
    ("dash", "Căn hộ 2 phòng ngủ view biển Mỹ Khê, full nội thất cao cấp - Zalo 0905123456",
     ["view biển", "nội thất cao cấp"]),
    ("pipe", "Studio ban công rộng, máy giặt riêng, gần chợ Bắc Mỹ An | Liên hệ chị Lan 0905.123.456",
     ["ban công", "máy giặt", "Bắc Mỹ An"]),
    ("comma", "Nhà nguyên căn 3 phòng ngủ có sân để ô tô và bếp rộng thoáng mát gần chợ Hòa Khánh, gọi 09.05.12.34.56",
     ["3 phòng ngủ", "sân để ô tô", "bếp rộng"]),
    ("en_dash", "Căn hộ có hồ bơi và phòng gym ngay trong toà nhà, bảo vệ 24/7 – WhatsApp +84 905 123 456",
     ["hồ bơi", "phòng gym"]),
    ("emoji", "Căn góc 2 mặt thoáng, nhiều ánh sáng tự nhiên, yên tĩnh 📞 0905 123 456 (Mr. Tuan)",
     ["Căn góc", "ánh sáng", "yên tĩnh"]),
    ("no_punctuation", "Căn hộ studio ban công rộng có máy giặt riêng gần biển Mỹ Khê yên tĩnh inbox zalo 0905123456",
     ["studio", "ban công", "máy giặt", "yên tĩnh"]),
    ("english", "Bright 1BR apartment with a big balcony and a washing machine near My Khe beach. "
                "Contact Ms. Hoa on WhatsApp +84 905 123 456 to book a viewing",
     ["balcony", "washing machine", "My Khe beach"]),
]


@pytest.mark.parametrize("name,raw,keep", CASES, ids=[c[0] for c in CASES])
def test_c_one_line_keeps_description_drops_contact(name, raw, keep):
    text = filtered(raw)
    missing = [w for w in keep if w.casefold() not in text.casefold()]
    assert not missing, f"{name}: lost {missing}; filtered = {text!r}"
    assert not leaks(text, raw), f"{name}: {leaks(text, raw)}; filtered = {text!r}"
    words = " " + " ".join(re.findall(r"\w+", text.casefold())) + " "
    for word in ("liên hệ", "inbox", "gọi", "contact", "lan", "tuan", "hoa"):
        assert f" {word} " not in words, (name, word, text)
    assert has_source(raw) is True, name


# --- D1(d) control: a post that is only contact has no source ----------------------------------------------------
CONTACT_ONLY = [
    "Zalo 0905 123 456 - liên hệ anh Minh để xem nhà\nWhatsApp +84 905 123 456\nTelegram @minh_rental",
    "📞 Liên hệ: 0905123456 (Ms. Lan) | Zalo/WhatsApp | inbox để xem nhà, gọi ngay",
    "Contact Mr. Long via WhatsApp +84 905 123 456 or Telegram @longhomes, message me to book a viewing",
]


@pytest.mark.parametrize("raw", CONTACT_ONLY)
def test_d_contact_only_post_has_no_source(raw):
    assert has_source(raw) is False


@pytest.mark.parametrize("raw", CONTACT_ONLY)
def test_d_contact_only_filters_to_almost_nothing(raw):
    rawdesc = need("db.rawdesc")
    text = filtered(raw)
    assert letters(text) < rawdesc.MIN_SOURCE_LETTERS and not leaks(text, raw), text


# --- wiring: the model receives exactly the filtered source --------------------------------------------------------
def test_ai_road_sends_the_filtered_source(world):
    out = world.draft(RAW_VI_ONE_LINE, reply=[{"vi": "hồ bơi vô cực", "quote": "hồ bơi vô cực trên tầng thượng"}])
    assert len(world.calls) == 1, out
    sent = world.calls[0]["source"]
    assert sent == filtered(RAW_VI_ONE_LINE)
    assert not leaks(sent, RAW_VI_ONE_LINE), leaks(sent, RAW_VI_ONE_LINE)
    assert "hồ bơi vô cực trên tầng thượng" in sent
    assert out["ok"] is True and out["route"] == "ai" and "hồ bơi" in out["text"], out


def test_holdout4_one_line_vietnamese_post_gets_a_draft(world):
    """#3 (one line, Vietnamese, 'Liên hệ/Zalo/WhatsApp' at the end) was no_source; now the AI road runs."""
    raw = ITEMS[3]["raw_text"]
    out = world.draft(raw, parsed={"property_type": "studio"},
                      reply=[{"vi": "ban công thoáng mát", "quote": "Có ban công thoáng mát"}])
    assert out["kind"] != "no_source", out
    assert out["ok"] is True and "ban công" in out["text"], out


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_control_machine_road_unchanged(world):
    """Control (green now, must stay green): the English post still goes the machine road, same text, no AI call."""
    out = world.draft(RAW_EN, parsed=dict(PARSED, district="Ngũ Hành Sơn"))
    assert out == {"ok": True, "kind": "ok", "text": EXPECTED_EN, "route": "machine"}
    assert world.calls == [] and world.call_rows() == 0
