"""SEC1b decision 19 (Khanh 10/11): bare digit runs are phones only when they start with 0 or 84;
messaging-app IDs after an app label never reach a customer.

Spec: tests/acceptance/sec1b/spec.md section "Quyết định 19".  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
Cases are written by the gate, not taken from any holdout set.  Checked on the IDEA (the ID / digits are gone,
the words around stay), not on exact spacing.
"""
import re

import pytest

from sec1b_harness import clean, confirmed, digits, norm, sec, tr, world  # noqa: F401

HEAD, TAIL = "Căn hộ yên tĩnh", "Gần chợ"


# ---- 19a: bare 9–11 digit runs ----------------------------------------------------------------------------
BARE_PHONES = [
    ("0123456789", "0123456789"),
    ("0905123456", "0905123456"),
    ("84905123456", "84905123456"),
    ("849051234", "849051234"),
    ("02363123456", "02363123456"),
]


@pytest.mark.parametrize("text,core", BARE_PHONES, ids=[f"bare_phone{i}" for i in range(len(BARE_PHONES))])
def test_bare_run_starting_with_0_or_84_is_still_a_phone(sec, text, core):
    out = clean(f"{HEAD}\nLiên hệ {text} để xem nhà\n{TAIL}")
    assert core not in digits(out), out
    assert "Liên hệ" in out and "để xem nhà" in out, out


BARE_KEEP = [
    "Mã căn 123456789, tầng 12",
    "Hợp đồng số 2024101501 ký tại văn phòng",
    "Mã sản phẩm 5551234567",
    "Căn 905123456 view biển",
    "Unit code 912345678, order 98765432101",
    "Listing ref 123456789 near the beach",
    "房源编号 123456789，近海滩",
    "매물번호 2024101501, 해변 근처",
]


@pytest.mark.parametrize("text", BARE_KEEP, ids=[f"bare_keep{i}" for i in range(len(BARE_KEEP))])
def test_bare_run_not_starting_with_0_or_84_stays(sec, text):
    assert norm(clean(text)) == norm(text)


LABELED_STILL_PHONE = [
    ("Zalo 123456789", "123456789"),
    ("SĐT: 912345678", "912345678"),
    ("tel 5551234567", "5551234567"),
    ("+1 5551234567", "15551234567"),
    ("WhatsApp 98765432101", "98765432101"),
    ("STK 123456789 Vietcombank", "123456789"),
]


@pytest.mark.parametrize("text,core", LABELED_STILL_PHONE, ids=[f"labeled{i}" for i in range(len(LABELED_STILL_PHONE))])
def test_labeled_or_plus_numbers_not_starting_with_0_are_still_removed(sec, text, core):
    """Decision 19a narrows only the BARE rule; labels, '+' and bank labels keep working."""
    out = clean(f"{HEAD}\nĐặt lịch: {text} trước khi xem\n{TAIL}")
    assert core not in digits(out), out
    assert "trước khi xem" in out, out


# ---- 19b: messaging IDs after an app label ------------------------------------------------------------------
# (how the broker wrote it, the ID that must be gone, the app label that must go with it)
MSG_IDS = [
    ("WeChat: lisa_dn88", "lisa_dn88", "wechat"),
    ("wechat id lisa.danang", "lisa.danang", "wechat"),
    ("WeChat ID: lisahome", "lisahome", "wechat"),
    ("微信：zhangwei_88", "zhangwei_88", "微信"),
    ("微信号 zhangwei2024", "zhangwei2024", "微信"),
    ("KakaoTalk ID: kimdanang", "kimdanang", "kakaotalk"),
    ("Kakao: kim.house", "kim.house", "kakao"),
    ("카톡 아이디 kim1234", "kim1234", "카톡"),
    ("카카오톡: danang_home", "danang_home", "카카오톡"),
    ("Zalo: nam.house", "nam.house", "zalo"),
    ("zalo nhaxinh_dn", "nhaxinh_dn", "zalo"),
    ("LINE: tanaka88", "tanaka88", "line"),
    ("Line ID: tanaka_home", "tanaka_home", "line"),
    ("Viber: anna-dn", "anna-dn", "viber"),
    ("WhatsApp: anna.home", "anna.home", "whatsapp"),
    ("Telegram: namhouse_dn", "namhouse_dn", "telegram"),
    ("Telegram: @namhouse", "namhouse", "telegram"),
    ("tele: namhouse", "namhouse", "tele"),
    ("tg: nam_dn", "nam_dn", "tg"),
]


@pytest.mark.parametrize("text,ident,label", MSG_IDS, ids=[f"msgid{i:02d}" for i in range(len(MSG_IDS))])
def test_messaging_id_and_its_label_are_removed(sec, text, ident, label):
    out = clean(f"{HEAD}\nLiên hệ {text} để xem nhà\n{TAIL}")
    assert ident.lower() not in out.lower(), out
    assert not re.search(rf"(?<![^\W\d_]){re.escape(label)}(?![^\W\d_])", out.lower()), (label, out)
    assert "Liên hệ" in out and "để xem nhà" in out, "only the label + ID go, not the line"
    assert HEAD in out and TAIL in out


@pytest.mark.parametrize("lang,text,ident", [
    ("en", "Message me on WeChat: lisa_dn88 for a viewing", "lisa_dn88"),
    ("zh", "看房请加微信：zhangwei_88，谢谢", "zhangwei_88"),
    ("ko", "방문 문의는 카톡 아이디 kim1234 으로 주세요", "kim1234"),
    ("vi", "Nhắn Zalo: nam.house hoặc Telegram: namhouse_dn nhé", "namhouse_dn"),
], ids=["en", "zh", "ko", "vi_two_ids"])
def test_messaging_id_inside_a_sentence_in_four_languages(sec, lang, text, ident):
    out = clean(f"{HEAD}\n{text}\n{TAIL}")
    assert ident not in out, out
    assert "nam.house" not in out, out
    assert HEAD in out and TAIL in out


def test_a_line_that_was_only_a_messaging_id_disappears(sec):
    out = clean(f"{HEAD}\nWeChat: lisa_dn88\n{TAIL}")
    assert norm(out) == f"{HEAD}\n{TAIL}", out


# An app named without an ID gives the customer no way around the platform: it stays (spec D19.4).
MSG_KEEP = [
    "Liên hệ qua Zalo để xem nhà",
    "Có Zalo/Viber, nhắn là trả lời ngay",
    "Contact us on WhatsApp for a viewing",
    "WeChat Pay accepted, near Kakao Map pin",
    "Có nhóm Telegram cư dân, chủ nhà dùng LINE",
    "Bus line 6 nearby, sea line view, online check-in",
    "Hotline tòa nhà hỗ trợ 24/7",
    "Smart TV, television: Samsung 55 inch",
    "可以微信联系看房",
    "카톡으로 연락 주세요",
    "Liên hệ Zalo: chị Lan",
    # lowercase/title-case "line" is an English word, not the LINE app (spec D19.3): ID-like tokens after it stay
    "Take bus line b12 to the beach",
    "Shuttle line 6a2 every 30 minutes",
    "Line: Ocean view, 2 balconies",
]


@pytest.mark.parametrize("text", MSG_KEEP, ids=[f"msgkeep{i:02d}" for i in range(len(MSG_KEEP))])
def test_app_names_without_an_id_stay(sec, text):
    assert norm(clean(text)) == norm(text)


def test_cleaner_with_messaging_ids_is_idempotent(sec):
    text = "Liên hệ WeChat: lisa_dn88 hoặc qua Zalo\nMã căn 123456789, giá 12.000.000đ/tháng"
    once = clean(text)
    assert clean(once) == once
    assert "lisa_dn88" not in once and "Zalo" in once and "123456789" in once


# ---- customer paths ---------------------------------------------------------------------------------------
def test_share_page_vi_drops_messaging_ids_and_keeps_codes(sec, monkeypatch):
    from ai import translate
    from sec1b_harness import PARSED_FULL
    monkeypatch.setattr(translate, "_translation_enabled", lambda path=None: True)
    parsed = dict(PARSED_FULL, highlights=["Ban công rộng", "WeChat: lisa_dn88", "Mã căn 123456789"],
                  amenities=["wifi", "Kakao ID: kim1234"])
    lid = confirmed(sec, f"{HEAD}, Line ID: tanaka_home\nHợp đồng số 2024101501\n{TAIL}", parsed=parsed)
    page = translate.listing_for_public_render(sec.db.get_listing(lid), "vi", path=sec.path, schedule_missing=False)
    p = page["parsed"]
    blob = " | ".join([p["description"]] + list(p.get("highlights") or []) + [str(a) for a in p.get("amenities") or []])
    for ident in ("lisa_dn88", "kim1234", "tanaka_home"):
        assert ident not in blob, (ident, blob)
    assert "2024101501" in p["description"] and "Mã căn 123456789" in p["highlights"], blob
    assert len(p["highlights"]) == 2 and len(p["amenities"]) == 1, "an item that was only an ID disappears"


def test_share_page_cleans_a_stored_translation_with_a_messaging_id(sec, monkeypatch):
    from ai import translate
    from db import translations
    monkeypatch.setattr(translate, "_translation_enabled", lambda path=None: True)
    lid = confirmed(sec, f"{HEAD}\n{TAIL}")
    listing = sec.db.get_listing(lid)
    translations.save_translation(lid, "en", translations.public_source_text(listing),
                                  "Quiet home, WeChat: lisa_dn88\nNear the market, unit code 123456789",
                                  path=sec.path, hand_edited=True, provider="broker")
    text = translate.listing_for_public_render(sec.db.get_listing(lid), "en", path=sec.path,
                                               schedule_missing=False)["parsed"]["description"]
    assert "lisa_dn88" not in text, text
    assert "Quiet home" in text and "123456789" in text, text


def test_the_ai_never_sees_a_messaging_id(tr):
    lid = confirmed(tr, f"{HEAD}, WeChat: lisa_dn88, 카톡 아이디 kim1234\nMã căn 123456789\n{TAIL}")
    tr.ai.reply = "x"
    tr.tr.translate_listing(lid, "en", path=tr.path, include_extras=True)
    assert tr.ai.calls, "harness: the translation call was made"
    sent = tr.ai.sent_text()
    assert "lisa_dn88" not in sent and "kim1234" not in sent, sent
    assert "123456789" in sent, "a bare code not starting with 0/84 reaches the translator"


# ---- translation output check (spec D19.6) ------------------------------------------------------------------
SRC_WITH_ID = f"{HEAD}, WeChat: lisa_dn88\n{TAIL}"
SRC_PLAIN = f"{HEAD}\n{TAIL}"


@pytest.mark.parametrize("source,lang,reply", [
    (SRC_WITH_ID, "en", "Quiet apartment, WeChat: lisa_dn88\nNear the market"),
    (SRC_PLAIN, "en", "Quiet apartment\nNear the market, KakaoTalk ID: kim1234"),
    (SRC_WITH_ID, "zh", "安静的公寓，微信：zhangwei_88\n靠近市场"),
    (SRC_PLAIN, "ko", "조용한 아파트, 카톡 아이디 kim1234\n시장 근처"),
    (SRC_PLAIN, "en", "Quiet apartment, LINE: tanaka88\nNear the market"),
    (SRC_PLAIN, "en", "Quiet apartment, Telegram: namhouse_dn\nNear the market"),
    (SRC_PLAIN, "en", "Quiet apartment, call 0123456789\nNear the market"),
    (SRC_PLAIN, "en", "Quiet apartment, call 84905123456\nNear the market"),
], ids=["wechat_back", "kakao_added", "zh_wechat", "ko_kakao", "line", "telegram", "bare_0", "bare_84"])
def test_translation_adding_a_messaging_id_or_phone_is_not_saved(tr, source, lang, reply):
    from db import translations
    lid = confirmed(tr, source)
    tr.ai.reply = reply
    out = tr.tr.translate_listing(lid, lang, path=tr.path, include_extras=True) or ""
    for ident in ("lisa_dn88", "kim1234", "zhangwei_88", "tanaka88", "namhouse_dn"):
        assert ident not in out, (ident, out)
    assert "0123456789" not in digits(out) and "84905123456" not in digits(out), out
    row = translations.get_content_translation(lid, lang, path=tr.path)
    assert not row or row.get("text") != reply, "a dropped translation is never stored"


@pytest.mark.parametrize("source,lang,reply", [
    (f"{HEAD}, mã căn 123456789\n{TAIL}", "en", "Quiet apartment, unit code 123456789\nNear the market"),
    (f"{HEAD}\nHợp đồng số 2024101501\n{TAIL}", "en", "Quiet apartment\nContract no. 2024101501\nNear the market"),
    (f"{HEAD}, liên hệ qua Zalo để xem nhà\n{TAIL}", "en", "Quiet apartment, contact via Zalo to view\nNear the market"),
    (f"{HEAD}, có thể liên hệ qua WeChat\n{TAIL}", "zh", "安静的公寓，可以微信联系\n靠近市场"),
    (f"{HEAD}, có thể nhắn Kakao\n{TAIL}", "ko", "조용한 아파트, 카톡으로 연락 가능\n시장 근처"),
], ids=["unit_code", "contract_no", "zalo_no_id", "zh_wechat_no_id", "ko_kakao_no_id"])
def test_faithful_translation_with_codes_or_app_names_is_saved(tr, source, lang, reply):
    from db import translations
    lid = confirmed(tr, source)
    tr.ai.reply = reply
    assert tr.tr.translate_listing(lid, lang, path=tr.path, include_extras=True) == reply
    row = translations.get_content_translation(lid, lang, path=tr.path)
    assert row and row["text"] == reply
