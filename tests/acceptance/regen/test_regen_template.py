"""REGEN acceptance: the fixed 11-line post template (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Reference: preview artifact Wbn8hAUaAec2vMs2YP3Y28 approved by the owner on
20/10 (memory project-regen-post-decisions-20-10) and _spec_regen.md section
A. The frame (order, prefixes, separators, number formats, dropped lines) is
pinned exactly. Owner 23/10 (Q1): table labels inside a Vietnamese line are
lower case and furnishing reads "nội thất đầy đủ / cơ bản / trống"; this is
pinned exactly for vi. English label casing is compared case-insensitively.

Lane REGEN-A (template + setting), see _spec_regen.md "Lanes".

Posts are produced through POST /api/post/<id>/generate (webapp/server.py:312)
and the bot button writegenlang (bot.py:1011), never by calling the formatter.
"""
import pytest

import db

from regen_harness import (FULL, MINIMAL, PHONE, PHONE_SHOWN, INBOX_VI,
                           INBOX_EN, Harness, fake_translation, fold, labels,
                           line_starting, lines_of, no_line_starting)

pytestmark = []

BED = "\U0001F6CF️"   # 🛏️ as the preview writes it (with VS16)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def clean_translation(text, lang):
    return {"gần biển 200m": "near the beach",
            "Căn góc, thoáng, nội thất mới.": "Bright corner home."}.get(text,
                                                                           f"Translated {lang}")


def _assert_leftover_rejected(h, uid):
    """POSTLANG D3 probe used by each old test whose fake became invalid."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def _expect_full_vi(text):
    lines = lines_of(text)
    assert len(lines) == 13, f"full vi post must have 13 lines (11 slots + 2 blanks):\n{text}"
    assert lines[0] == "🏠 Cho thuê căn hộ 2PN — Toà A, An Hải, Sơn Trà"
    assert lines[1] == "💰 15.000.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng"
    assert lines[2] == "📍 Võ Nguyên Giáp, An Hải, Sơn Trà · tầng 12"
    # Owner 23/10 (Q1): table labels inside a line are lower case; furnishing
    # reads "nội thất đầy đủ / cơ bản / trống".
    assert lines[3] == f"{BED} 2PN · 🛁 2WC · 📐 75m² · nội thất đầy đủ", lines[3]
    assert lines[4].startswith("🌅 "), lines[4]
    assert "biển, thành phố" in lines[4], lines[4]
    assert lines[4].endswith(" · ban công hướng đông"), lines[4]
    assert lines[4] == lines[4][:2] + lines[4][2:].lower(), f"labels must be lower case: {lines[4]}"
    assert lines[5] == "✨ Tiện ích: hồ bơi, gym, thang máy", lines[5]
    assert lines[6] == "⭐ Nổi bật: gần biển 200m"
    assert lines[7] == "" and lines[9] == ""
    assert lines[8] == "Căn góc, thoáng, nội thất mới."
    assert lines[10] == ("💡 Chi phí: quản lý 500.000đ/tháng · điện 3.500đ/kWh"
                         " · nước 100.000đ/người/tháng")
    assert lines[11] == ("📋 Điều kiện: vào ở từ 01/11/2026 · dài hạn · chỉ thú nhỏ"
                         " · nhận khách nước ngoài · cho xe điện"), lines[11]
    assert lines[12] == f"📞 {PHONE_SHOWN} (Zalo/Call)"
    assert "A1502" not in text      # unit number never printed


def test_full_listing_vietnamese_post_matches_the_approved_frame(h):
    uid = h.broker(51001)
    lid = h.listing(uid)
    _expect_full_vi(h.generated(uid, lid, "vi"))


def test_full_listing_english_post_uses_english_frame_and_translated_free_text(h):
    uid = h.broker(51002)
    _assert_leftover_rejected(h, uid)
    lid = h.listing(uid)
    h.translator = clean_translation
    text = h.generated(uid, lid, "en")
    lines = lines_of(text)
    assert len(lines) == 13, text
    assert lines[0] == "🏠 2BR Apartment for Rent — Toa A, An Hai, Son Tra"
    assert lines[1] == "💰 15,000,000 VND/month · 1-month deposit · minimum 6 months"
    assert lines[2] == "📍 Vo Nguyen Giap, An Hai, Son Tra · floor 12"
    assert lines[3].startswith(f"{BED} 2BR · 🛁 2BA · 📐 75m² · "), lines[3]
    assert lines[4].startswith("🌅 ")
    for word in labels("view", ["sea", "city"], "en") + ["east"]:
        assert fold(word) in fold(lines[4]), (word, lines[4])
    assert lines[5].startswith("✨ Amenities: ")
    for word in labels("amenities", ["pool", "gym", "elevator"], "en"):
        assert fold(word) in fold(lines[5]), (word, lines[5])
    assert lines[6] == "⭐ Highlights: " + clean_translation("gần biển 200m", "en")
    assert lines[8] == clean_translation("Căn góc, thoáng, nội thất mới.", "en")
    assert lines[10].startswith("💡 Costs: ")
    for number in ("500,000", "3,500", "100,000"):
        assert number in lines[10], (number, lines[10])
    assert lines[11].startswith("📋 Terms: ") and "01/11/2026" in lines[11]
    for word in (labels("lease_type", ["long_term"], "en") + labels("pet_policy", ["small_only"], "en")
                 + labels("foreigner_ok", ["yes"], "en") + labels("ev_policy", ["allowed"], "en")):
        assert fold(word) in fold(lines[11]), (word, lines[11])
    assert lines[12] == f"📞 {PHONE_SHOWN} (Zalo/Call)"
    assert "A1502" not in text


def test_translator_gets_only_free_text_never_phone_or_private_note(h):
    uid = h.broker(51003)
    _assert_leftover_rejected(h, uid)
    lid = h.listing(uid)
    status, body = h.web_edit(uid, lid, {"private_note": "GHICHU-RIENG-51003"})
    assert status == 200, body
    h.translator = clean_translation
    h.generated(uid, lid, "en")
    sent = [text for text, _lang in h.translations]
    assert sent, "the English post did not translate the description"
    assert "Căn góc, thoáng, nội thất mới." in sent
    for text in sent:
        assert PHONE not in text and "GHICHU-RIENG" not in text, text
        assert text in ("Căn góc, thoáng, nội thất mới.", "gần biển 200m"), text


def test_translation_unavailable_refuses_to_save_a_foreign_post(h):
    """POSTLANG D3 replaces the old Vietnamese fallback with failure."""
    uid = h.broker(51004)
    lid = h.listing(uid)
    h.translator = lambda text, lang: None
    status, body = h.web_generate(uid, lid, "en")
    assert status == 400 and body["error"] == "translation_failed", body
    assert db.get_saved_post(lid, "en") is None


@pytest.mark.parametrize("lang,expected", [
    ("vi", ["🏠 Cho thuê căn hộ 1PN — Hải Châu", "💰 6.000.000đ/tháng",
            "📍 Hải Châu", f"{BED} 1PN", f"📞 {PHONE_SHOWN} (Zalo/Call)"]),
    ("en", ["🏠 1BR Apartment for Rent — Hai Chau", "💰 6,000,000 VND/month",
            "📍 Hai Chau", f"{BED} 1BR", f"📞 {PHONE_SHOWN} (Zalo/Call)"]),
])
def test_minimal_listing_drops_every_empty_line(h, lang, expected):
    uid = h.broker(51010 + (lang == "en"))
    lid = h.listing(uid, base=MINIMAL)
    assert lines_of(h.generated(uid, lid, lang)) == expected


LEVELS = {
    # level: (title suffix, address line, words that must be absent)
    "district": ("— Sơn Trà", "📍 Sơn Trà", ["Toà A", "An Hải", "Võ Nguyên Giáp", "tầng 12"]),
    "ward": ("— An Hải, Sơn Trà", "📍 An Hải, Sơn Trà", ["Toà A", "Võ Nguyên Giáp", "tầng 12"]),
    "street": ("— An Hải, Sơn Trà", "📍 Võ Nguyên Giáp, An Hải, Sơn Trà", ["Toà A", "tầng 12"]),
    "full": ("— Toà A, An Hải, Sơn Trà", "📍 Võ Nguyên Giáp, An Hải, Sơn Trà · tầng 12", []),
}


@pytest.mark.parametrize("level", ["district", "ward", "street"])
def test_each_location_level_changes_only_title_and_address(h, level):
    ref_uid = h.broker(51020)
    reference = lines_of(h.generated(ref_uid, h.listing(ref_uid), "vi"))
    uid = h.broker(51021 + list(LEVELS).index(level))
    h.set_ok(uid, location_level=level)
    text = h.generated(uid, h.listing(uid), "vi")
    lines = lines_of(text)
    suffix, address, absent = LEVELS[level]
    assert lines[0] == "🏠 Cho thuê căn hộ 2PN " + suffix
    assert lines[2] == address
    assert lines[1] == reference[1] and lines[3:] == reference[3:], \
        "a location level may change only the title and the address line"
    for word in absent + ["A1502"]:
        assert word not in text, (level, word)


SWITCH_CASES = {
    "show_deposit": lambda ref: [ref[0], "💰 15.000.000đ/tháng"] + ref[2:],
    "show_costs": lambda ref: [x for x in ref if not x.startswith("💡")],
    "show_terms": lambda ref: [x for x in ref if not x.startswith("📋")],
    "show_phone": lambda ref: ref[:-1] + [INBOX_VI],
}


@pytest.mark.parametrize("switch", list(SWITCH_CASES))
def test_each_switch_removes_exactly_its_part(h, switch):
    ref_uid = h.broker(51030)
    reference = lines_of(h.generated(ref_uid, h.listing(ref_uid), "vi"))
    _expect_full_vi("\n".join(reference))
    uid = h.broker(51031 + list(SWITCH_CASES).index(switch))
    h.set_ok(uid, **{switch: False})
    text = h.generated(uid, h.listing(uid), "vi")
    assert lines_of(text) == SWITCH_CASES[switch](reference)
    if switch == "show_deposit":
        assert "cọc" not in text and "thuê tối thiểu" not in text
    if switch == "show_phone":
        assert PHONE not in text and PHONE_SHOWN not in text


def test_hidden_phone_in_english_says_message_for_details(h):
    uid = h.broker(51040)
    _assert_leftover_rejected(h, uid)
    h.translator = clean_translation
    h.set_ok(uid, show_phone=False)
    text = h.generated(uid, h.listing(uid), "en")
    assert lines_of(text)[-1] == INBOX_EN
    assert PHONE not in text and PHONE_SHOWN not in text


def test_bot_and_web_generate_the_same_new_post(h):
    uid = h.broker(51050)
    _assert_leftover_rejected(h, uid)
    bot_lid, web_lid = h.listing(uid), h.listing(uid)
    h.translator = clean_translation
    entries = h.bot_generate(uid, bot_lid, "en")
    assert entries, "writegenlang answered nothing"
    web_text = h.generated(uid, web_lid, "en")
    assert lines_of(web_text)[1] == "💰 15,000,000 VND/month · 1-month deposit · minimum 6 months"
    assert h.stored_posts(bot_lid).get("en") == web_text
    vi_bot = h.bot_generate(uid, bot_lid, "vi")
    assert vi_bot is not None
    _expect_full_vi(h.stored_posts(bot_lid)["vi"])


def test_auto_post_on_web_create_uses_the_template_and_the_broker_setting(h):
    """write_core.submit_listing (write_core.py:116-123) saves the vi post on
    publish for both bot and web; it must use the same template + setting."""
    uid = h.broker(51060)
    h.set_ok(uid, location_level="district", show_phone=False)
    fields = {k: v for k, v in FULL.items()}
    fields["photo_add_urls"] = ["https://example.invalid/regen-51060.jpg"]
    status, body = h.web("POST", "/api/listings",
                         {"fields": fields, "duplicate_action": "new"}, uid)
    assert status == 201, body
    text = h.stored_posts(body["id"]).get("vi") or ""
    lines = lines_of(text)
    assert lines[0] == "🏠 Cho thuê căn hộ 2PN — Sơn Trà", text
    assert lines[-1] == INBOX_VI and PHONE not in text


@pytest.mark.parametrize("code,label", [("full", "nội thất đầy đủ"),
                                        ("basic", "nội thất cơ bản"),
                                        ("empty", "nội thất trống")])
def test_furnishing_reads_as_a_lower_case_phrase(h, code, label):
    """Owner 23/10 (Q1)."""
    uid = h.broker(51070)
    lid = h.listing(uid, furnishing=code)
    specs = line_starting(h.generated(uid, lid, "vi"), BED)
    assert specs == f"{BED} 2PN · 🛁 2WC · 📐 75m² · {label}", specs
