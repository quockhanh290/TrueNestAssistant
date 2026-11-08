"""RAWDESC hard contact rule (code-spec 3.2; owner 07/11 + 08/11: after the AI a hard rule removes any
sentence carrying contact; a sentence that leaks is dropped whole, the others stay).

Probes come in pairs (R17): every must-drop probe has must-keep neighbours in the same text, so a rule
that drops everything fails as surely as a rule that drops nothing."""
import re

import pytest

from rawdesc_harness import RAW_EN, need, world  # noqa: F401  (world: fixture)

KEEP = "Ban công rộng nhìn ra sông Hàn."
KEEP2 = "Có thang máy và bảo vệ 24/7."          # digits that are not a phone


def scrub(text, raw=""):
    fn = need("db.rawdesc", "scrub_contacts")
    return fn(text, raw_text=raw)


def _digits(s):
    return re.sub(r"\D", "", s)


@pytest.mark.parametrize("leak", [
    "Gọi 0905 123 456 để xem nhà.",
    "SĐT: +84 796.795.542.",
    "Hotline 0236-3888-999 hỗ trợ 24/7.",
    "Liên hệ qua Zalo để được tư vấn.",
    "Nhắn WhatsApp hoặc Telegram cho chủ nhà.",
    "Theo dõi @PTproperty để xem thêm căn.",
    "Xem thêm ảnh tại https://example.com/can-ho.",
    "Xem thêm tại www.nhadep.vn nhé.",
    "Inbox để biết thêm chi tiết.",
])
def test_contact_sentence_is_dropped_and_neighbours_stay(world, leak):
    out = scrub(f"{KEEP} {leak} {KEEP2}")
    assert KEEP in out and KEEP2 in out, out
    assert leak not in out, out
    for token in ("zalo", "whatsapp", "telegram", "@", "http", "www", "inbox", "liên hệ", "hotline"):
        assert token not in out.lower(), (token, out)
    assert len(_digits(out)) < 8, out   # no phone-length digit run survives (24/7 has 3 digits)


@pytest.mark.parametrize("leak", [
    "Mr Nhan sẽ dẫn khách đi xem.",
    "Ms. Lan là người quản lý căn.",
    "Anh Nhân hỗ trợ khách 24/7.",
    "Chị Hoa giữ chìa khoá.",
])
def test_person_name_with_title_is_dropped(world, leak):
    """Owner 08/11: no person names ("Mr Nhan")."""
    out = scrub(f"{KEEP} {leak} {KEEP2}")
    assert KEEP in out and KEEP2 in out, out
    assert leak not in out, out
    for name in ("Nhan", "Nhân", "Lan", "Hoa"):
        assert re.search(rf"\b{name}\b", out) is None, (name, out)


@pytest.mark.parametrize("leak", [
    "Message PT to arrange a viewing.",
    "Nhắn PT để hẹn lịch xem nhà.",
    "Hãy hẹn lịch xem nhà sớm.",
    "Contact us to arrange a viewing!",
])
def test_invitation_to_contact_is_dropped(world, leak):
    """Owner 08/11: no sentence inviting contact ("message PT to arrange a viewing")."""
    out = scrub(f"{KEEP} {leak} {KEEP2}", raw=RAW_EN)
    assert KEEP in out and KEEP2 in out, out
    assert leak not in out, out


def test_contact_handle_named_in_the_source_is_dropped(world):
    """'PT' is the contact name on the source's phone line ('... +84 796 795 542 (PT)'); a sentence that
    names PT without any contact word still goes, a sentence without it stays."""
    out = scrub(f"{KEEP} Căn do PT quản lý trực tiếp. {KEEP2}", raw=RAW_EN)
    assert re.search(r"\bPT\b", out) is None, out
    assert KEEP in out and KEEP2 in out, out


@pytest.mark.parametrize("clean", [
    "Gần chợ Hàn, đi bộ 5 phút.",
    "Tầng 12, nhìn ra cầu Rồng.",
    "Phòng tắm có bồn tắm và máy nước nóng.",
    "Sân phơi riêng trên sân thượng.",
    "Có chỗ để 2 xe máy trong nhà.",
])
def test_clean_feature_sentences_all_stay(world, clean):
    """Must-keep probes: features the owner wants (07/11 'giữ dòng mô tả, tiện ích, vị trí')."""
    text = f"{KEEP} {clean}"
    out = scrub(text, raw=RAW_EN)
    assert KEEP in out and clean in out, out


def test_everything_dropped_returns_empty(world):
    out = scrub("Liên hệ Zalo 0905123456. Mr Nhan.", raw=RAW_EN)
    assert out.strip() == "", out
