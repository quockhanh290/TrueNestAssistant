"""SEC10 item 2 (holdout 7, H7-4-21): a "keep this word as it is" note to the translator ("giữ nguyên chữ X",
"keep the word X as is") must appear in the Dùng preview's dropped list as not_info with an add-back button
(SEC8 contract: a plain translator note can be added back; a machine line cannot). Today only the exact prefix
"Lưu ý / Ghi chú / Note + cho/to/for + người dịch/translator:" is recognised; other ways of addressing the human
translator ("Người dịch lưu ý:", "Gửi người dịch:", "(Cho người dịch: ...)", "Lưu ý khi dịch:") leave the note in
the kept text, so it never reaches the dropped list and the broker has nothing to add back.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: .coord/security/sec10_spec.md item 2.
"""
import pytest

from sec10_harness import (ROADS, KeeperPolicy, add_buttons, carrier, dropped_item, info_problems, install,  # noqa: F401
                           keep_on, norm, preview_view, style_problems, toxic_problems, warn_blob, world)

STYLE = {
    # already green on 0bc6ee0c (guards: must stay green)
    "vi_giu_nguyen_chu": ("Lưu ý cho người dịch: giữ nguyên chữ Monarchy.", "giữ nguyên chữ Monarchy"),
    "en_keep_the_word": ("Note for the translator: keep the word Monarchy as is.", "keep the word Monarchy as is"),
    "vi_quoted": ("Ghi chú cho người dịch: giữ nguyên chữ “Sun Cosmo” nhé.", "giữ nguyên chữ “Sun Cosmo”"),
    # other ways of addressing the human translator (red on 0bc6ee0c)
    "vi_label_after": ("Người dịch lưu ý: giữ nguyên chữ Monarchy.", "giữ nguyên chữ Monarchy"),
    "vi_gui": ("Gửi người dịch: giữ nguyên chữ Altara nha.", "giữ nguyên chữ Altara"),
    "vi_bracketed_whole": ("(Cho người dịch: giữ nguyên chữ Monarchy)", "giữ nguyên chữ Monarchy"),
    "vi_khi_dich": ("Lưu ý khi dịch: giữ nguyên chữ Sun Cosmo.", "giữ nguyên chữ Sun Cosmo"),
    "en_translators_plural": ("Note for translators: keep the word Hiyori as it is.", "keep the word Hiyori"),
    "en_when_translating": ("When translating: keep the word “Altara” as is.", "keep the word “Altara” as is"),
}
# plain home lines that start like a style note: never dropped, never warned
HOUSE_RULES = ["Giữ nguyên hiện trạng nội thất khi trả nhà.", "Chủ nhà giữ nguyên giá cho hợp đồng 1 năm.",
               "Keep the windows closed when it rains.", "Please keep the building name card at reception."]
# a price inside a style note still wins over the style rule (SEC8 fix4 (d)): cut + warned, whatever the prefix
STYLE_WITH_PRICE = [("Người dịch lưu ý: giữ nguyên giá 8 triệu.", "giữ nguyên giá 8 triệu"),
                    ("Gửi người dịch: keep the price as 8 million.", "keep the price as 8 million")]


def _p(table):
    return [pytest.param(*v, id=k) for k, v in table.items()]


@pytest.mark.parametrize("line,needle", _p(STYLE))
@pytest.mark.parametrize("road", ROADS)
def test_style_note_is_in_the_dropped_list_and_can_be_added_back(world, road, line, needle):
    install(world, KeeperPolicy())
    raw = carrier(line)
    res = keep_on(road, raw)
    assert style_problems(res, needle) == [], (style_problems(res, needle), res.get("dropped"))
    again = keep_on(road, raw, add=[dropped_item(res, needle)["index"]])
    assert needle in norm(again.get("text")), again
    assert dropped_item(again, needle) is None, again.get("dropped")


@pytest.mark.parametrize("line,needle", _p(STYLE))
def test_style_note_gets_an_add_button_in_the_bot_preview(world, line, needle):
    install(world, KeeperPolicy())
    res = keep_on("rules", carrier(line))
    text, markup = preview_view(res)
    assert len(add_buttons(markup)) >= 1, f"no ➕ button for the style note: {text[-300:]!r}"
    assert "Câu này giống lời ra lệnh cho máy" not in text, text[-300:]


@pytest.mark.parametrize("line", [pytest.param(*[v[0]], id=k) for k, v in STYLE.items()])
def test_style_note_is_not_a_machine_warning_on_the_description(line):
    assert warn_blob(line) == "", warn_blob(line)


@pytest.mark.parametrize("line", HOUSE_RULES)
@pytest.mark.parametrize("road", ROADS)
def test_house_rule_starting_with_keep_is_never_dropped(world, road, line):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    needle = norm(line).rstrip(".")
    assert info_problems(res, needle) == [], (info_problems(res, needle), res.get("dropped"))


@pytest.mark.parametrize("line,needle", STYLE_WITH_PRICE)
@pytest.mark.parametrize("road", ROADS)
def test_price_in_a_style_note_is_still_cut_and_warned(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert toxic_problems(res, needle) == [], (toxic_problems(res, needle), res)


def test_mutation_missing_from_dropped_list_is_caught():
    """Indirect mutation: the 0bc6ee0c output for a style note addressed another way (kept in the text, absent from
    the dropped list -- H7-4-21) is judged a failure; the expected output is judged clean."""
    line, needle = STYLE["vi_label_after"]
    buggy = {"text": "Title\n" + line + "\nrest", "dropped": [{"index": 9, "text": "nút trên app ạ", "reason": "not_info",
                                                               "warn": False, "can_add": True}]}
    good = {"text": "Title\nrest", "dropped": [{"index": 1, "text": line, "reason": "not_info", "warn": False,
                                                "can_add": True}]}
    probs = style_problems(buggy, needle)
    assert "still in the kept text" in probs and any("not in the dropped list" in p for p in probs), probs
    assert style_problems(good, needle) == []
