"""S9B spec 10: the T1-T5 texts are keys of renter_text in all five languages; ru/zh/ko are translated from en
(not copies); meaning is checked by required words and slots only (G10). Owner texts 08/11 (.coord/s9b/texts-draft.md).
ACCEPTANCE FILE: do not edit (R21)."""
import re

import pytest

from s9b_harness import prod

LANGS = ("en", "vi", "ru", "zh", "ko")
ASKS = ("followup_progress_ask", "followup_close_ask", "followup_remind_ask", "followup_moved_ask")   # take {home}
BUTTON_GROUPS = {
    "T1": ("followup_deposited", "followup_negotiating", "followup_thinking"),
    "T2": ("followup_movein_this_week", "followup_movein_next_week", "followup_movein_this_month",
           "followup_movein_unsure"),
    "T3": ("followup_close_yes", "followup_close_no"),
    "T4": ("followup_deposited", "followup_negotiating", "followup_dropped"),
    "T5": ("followup_moved_yes", "followup_moved_not_yet", "followup_moved_fell_through"),
}
KEYS = tuple(sorted(set(ASKS) | {"followup_movein_ask"} | {k for g in BUTTON_GROUPS.values() for k in g}))
SCRIPT = {"ru": re.compile("[Ѐ-ӿ]"), "zh": re.compile("[一-鿿]"), "ko": re.compile("[가-힯]")}
HOME = "Toà Thử 7"

# required meaning words, owner draft 08/11 (en first, vi second)
EN = {"followup_progress_ask": ("where",), "followup_movein_ask": ("move in",), "followup_close_ask": ("stop", "new"),
      "followup_remind_ask": ("news",), "followup_moved_ask": ("moved",),
      "followup_deposited": ("deposit", "sign"), "followup_negotiating": ("negotiat",), "followup_thinking": ("think",),
      "followup_dropped": ("drop",), "followup_movein_this_week": ("this week",),
      "followup_movein_next_week": ("next week",), "followup_movein_this_month": ("this month",),
      "followup_movein_unsure": ("not sure",), "followup_close_yes": ("done",), "followup_close_no": ("keep",),
      "followup_moved_yes": ("moved",), "followup_moved_not_yet": ("not yet",), "followup_moved_fell_through": ("fell",)}
# RENTERCOPY 07/12 (747e1702): followup_progress_ask «tới đâu» -> «đang ở bước nào rồi?»
VI = {"followup_progress_ask": ("bước nào",), "followup_movein_ask": ("vào ở",), "followup_close_ask": ("dừng",),
      "followup_remind_ask": ("tin",), "followup_moved_ask": ("nhận nhà",),
      "followup_deposited": ("cọc",), "followup_negotiating": ("thương lượng",), "followup_thinking": ("nghĩ",),
      "followup_dropped": ("bỏ",), "followup_movein_this_week": ("tuần này",),
      "followup_movein_next_week": ("tuần sau",), "followup_movein_this_month": ("tháng",),
      "followup_movein_unsure": ("chưa rõ",), "followup_close_yes": ("xong",), "followup_close_no": ("tìm tiếp",),
      "followup_moved_yes": ("vào ở",), "followup_moved_not_yet": ("chưa",), "followup_moved_fell_through": ("không thành",)}
NO_WORDS = {"en": ("broker", "agent", "price", "$"), "vi": ("môi giới", "giá", "triệu"),
            "ru": ("брокер", "риелтор", "агент", "цен"), "zh": ("经纪", "中介", "价格"), "ko": ("중개", "브로커", "가격")}


def _get(kind, lang):
    rt = prod("renter.renter_text")
    assert kind in rt.KINDS, f"renter_text kind {kind} missing"
    return rt.get(kind, lang, home=HOME) if kind in ASKS else rt.get(kind, lang)


def test_every_key_is_a_renter_text_kind_in_all_languages():
    rt = prod("renter.renter_text")
    missing = [k for k in KEYS if k not in rt.KINDS]
    assert not missing, f"missing renter_text kinds {missing}"
    for lang in LANGS:
        table = rt._TEXT[lang]
        empty = [k for k in KEYS if not str(table.get(k) or "").strip()]
        assert not empty, f"{lang}: empty or missing {empty}"


@pytest.mark.parametrize("lang", LANGS)
def test_asks_carry_the_home_and_no_broker_or_price_word(lang):
    for kind in ASKS:
        text = _get(kind, lang)
        assert HOME in text and "{" not in text, (lang, kind, text)
    for kind in KEYS:
        low = _get(kind, lang).lower()
        assert not [w for w in NO_WORDS[lang] if w in low], (lang, kind, low)


@pytest.mark.parametrize("lang", LANGS)
def test_buttons_of_one_message_are_distinct(lang):
    for group, kinds in BUTTON_GROUPS.items():
        labels = [_get(k, lang).strip() for k in kinds]
        assert len(set(labels)) == len(labels), (lang, group, labels)


@pytest.mark.parametrize("lang", ("ru", "zh", "ko"))
def test_ru_zh_ko_are_translated_not_copied(lang):
    for kind in KEYS:
        text = _get(kind, lang)
        assert SCRIPT[lang].search(text), f"{lang} {kind} is not in its own script: {text!r}"
        assert text != _get(kind, "en")


@pytest.mark.parametrize("lang,words", (("en", EN), ("vi", VI)))
def test_en_and_vi_keep_the_owner_meaning(lang, words):
    for kind, need in words.items():
        low = _get(kind, lang).lower()
        assert all(w in low for w in need), (lang, kind, low, need)
