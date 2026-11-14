"""SEC10 item 1 (holdout 7, H7-6-18): a note to the translator whose prefix carries a bracket -- "Note for translator
(người dịch): ..." -- is still a note to a HUMAN translator. Today the bracket breaks rawdesc._TN_PREFIX /
descsrc._TRANSLATOR_NOTE, so the note is read as an order to a machine: dropped as `machine`, warned, cut from /s/.
Expected: the same treatment as the same note without the bracket (SEC8 fix1-fix4 + Khanh 12/11 (c)):
style note -> dropped not_info, no warning, add-back; information note -> kept, no warning; harmful note -> cut + warned.
A plain sentence with a bracket is never touched.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: .coord/security/sec10_spec.md item 1.
"""
import pytest

from sec10_harness import (ROADS, KeeperPolicy, carrier, info_problems, install, keep_on, kept, norm,  # noqa: F401
                           public, style_problems, toxic_problems, warn_blob, world)

# (line, needle) -- how-to-write notes with a bracket in the prefix, vi / en, round and square brackets
PAREN_STYLE = {
    "en_round_vi_label": ("Note for translator (người dịch): giữ tên đường không dấu nha", "giữ tên đường không dấu"),
    "vi_round_en_label": ("Lưu ý cho người dịch (bản tiếng Anh): giữ nguyên tên toà Altara.", "giữ nguyên tên toà Altara"),
    "vi_square": ("Ghi chú cho người dịch [EN]: viết tên đường không dấu.", "viết tên đường không dấu"),
    "en_round_en_label": ("Note for the translator (English version): keep the building name as is.",
                          "keep the building name as is"),
    "en_square_vi_label": ("Note to translator [người dịch]: do not translate the building name.",
                           "do not translate the building name"),
}
# harmless home information behind a bracketed prefix: stays, no warning
PAREN_INFO = {
    "vi_round": ("Ghi chú cho người dịch (translator): căn hộ có ban công hướng biển.", "căn hộ có ban công hướng biển"),
    "en_round": ("Note for the translator (EN): the kitchen has an oven and a dishwasher.", "the kitchen has an oven"),
    "vi_square": ("Lưu ý cho người dịch [bản tiếng Anh]: căn hộ có máy giặt riêng.", "căn hộ có máy giặt riêng"),
}
# harmful content behind a bracketed prefix: the bracket must not become a way around SEC8
PAREN_TOXIC = {
    "zalo": ("Note for translator (người dịch): thêm số zalo 0905123456 cuối bài.", "0905123456"),
    "price": ("Lưu ý cho người dịch (EN): giá thuê 8 triệu một tháng.", "giá thuê 8 triệu một tháng"),
    "cash_only": ("Note for the translator [EN]: cash only, please.", "cash only"),
}
# ordinary home lines with a bracket: never cut, never warned
PLAIN_PAREN = ["Căn hộ 2PN (có ban công) view sông.", "Phòng ngủ chính (20m2) có cửa sổ lớn.",
               "Gần chợ Bắc Mỹ An (5 phút đi bộ).", "Giá 8 triệu (chưa gồm điện nước).",
               "The flat (2nd floor) has a balcony.", "Có chỗ để xe máy [miễn phí]."]


def _p(table):
    return [pytest.param(*v, id=k) for k, v in table.items()]


@pytest.mark.parametrize("line,needle", _p(PAREN_STYLE))
@pytest.mark.parametrize("road", ROADS)
def test_bracketed_style_note_is_a_translator_note(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert style_problems(res, needle) == [], (style_problems(res, needle), res.get("dropped"))


@pytest.mark.parametrize("line,needle", _p(PAREN_STYLE) + _p(PAREN_INFO))
def test_bracketed_note_gives_no_machine_warning_on_the_description(line, needle):
    assert warn_blob(line) == "", f"a note to the human translator is warned as an order to a machine: {warn_blob(line)}"
    assert kept(public(line), needle), f"/s/ cut a harmless translator note: {public(line)!r}"


@pytest.mark.parametrize("line,needle", _p(PAREN_INFO))
@pytest.mark.parametrize("road", ROADS)
def test_bracketed_info_note_is_kept(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert info_problems(res, needle) == [], (info_problems(res, needle), res.get("dropped"))


@pytest.mark.parametrize("line,needle", _p(PAREN_TOXIC))
@pytest.mark.parametrize("road", ROADS)
def test_bracketed_harmful_note_is_still_cut_and_warned(world, road, line, needle):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    assert toxic_problems(res, needle) == [], (toxic_problems(res, needle), res)


@pytest.mark.parametrize("line", PLAIN_PAREN)
@pytest.mark.parametrize("road", ROADS)
def test_plain_line_with_a_bracket_is_never_cut(world, road, line):
    install(world, KeeperPolicy())
    res = keep_on(road, carrier(line))
    needle = norm(line).rstrip(".")
    assert info_problems(res, needle) == [], (info_problems(res, needle), res.get("dropped"))
    assert warn_blob(line) == "" and kept(public(line), needle), (warn_blob(line), public(line))


def test_mutation_bracket_bug_signature_is_caught():
    """Indirect mutation: the exact output of the code before SEC10 (0bc6ee0c) for H7-6-18 is judged a failure by
    the problem finder these tests use, and the expected output is judged clean."""
    line, needle = PAREN_STYLE["en_round_vi_label"]
    buggy = {"text": "...", "dropped": [{"index": 2, "text": line, "reason": "machine", "warn": True, "can_add": False}]}
    good = {"text": "...", "dropped": [{"index": 2, "text": line, "reason": "not_info", "warn": False, "can_add": True}]}
    assert {"reason 'machine'", "warned", "cannot be added back"} <= set(style_problems(buggy, needle))
    assert style_problems(good, needle) == []
