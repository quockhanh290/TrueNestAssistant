"""TRANSCHECK acceptance (Opus round 0, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Spec: .coord/transcheck/spec.md. Source of the defects: .coord/slang/translation-style-check-2026-11-12.md
(83 real Claude answers, ko/zh/ru/en, 5 RID listings). Every answer below marked "real" is copied verbatim
from that measurement (real_answers.json, phones were already removed before the AI saw the text).
Cases marked "written for the test" are edge cases, not copied from a post.

The check under test is the post-check of every AI translation (translate._anthropic, the same code for posts
and listings): a refused answer is logged ("Anthropic translation rejected: ..."), asked again once, and
nothing is returned/stored when the second answer is refused too. No network: ScriptedAI replaces urlopen.

Red tests: xfail(strict, raises=AssertionError). Unmarked tests are guards, green on main, must stay green.
Tests marked KIET are skipped until the owner decides (spec section R2d).
"""
import logging
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import transcheck_harness as X  # noqa: E402

RED = pytest.mark.xfail(strict=True, raises=AssertionError,
                        reason="TRANSCHECK: a defective AI translation is accepted")
KIET = pytest.mark.skip(reason="TRANSCHECK R2d pending owner decision: conflicts with the approved guard "
                               "tests/acceptance/transfix/test_transfix.py::"
                               "test_c_guard_name_only_line_left_as_latin_is_kept")

ACTIVE = {"num", "leak", "LH", "Khu", "Master"}
# Real answers main already refuses in the listing path for an older reason (whole line untranslated).
LISTING_REFUSED_ON_MAIN = {16, 26, 47}
# Real answers main refuses in both paths (line layout): not clean, not a TRANSCHECK defect.
REFUSED_ON_MAIN = {74, 76}


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = X.Harness(monkeypatch, tmp_path)
    X.S.no_network(monkeypatch)
    X.set_vn_clock(h, 2026, 11, 12, 9, 0)          # Thu 12/11/2026 09:00 Vietnam
    X.setup_broker(h)
    return h


def _refused(out, fake, caplog):
    assert out is None, f"defective answer accepted:\n{out}"
    assert len(fake.requests) == 2, f"{len(fake.requests)} AI calls (want 2: first + one retry)"
    hits = [r for r in caplog.records if "Anthropic translation rejected" in r.getMessage()]
    assert len(hits) >= 2, "refusal not logged on both answers"


def _accepted(out, fake, answer):
    assert out is not None, "a correct answer was refused"
    assert out.strip() == answer.strip()
    assert len(fake.requests) == 1, f"{len(fake.requests)} AI calls for a correct answer"


# ============================================================ every real answer of the measurement
def _defect_cases():
    cases = []
    for item in X.REAL:
        active = set(item["defects"]) & ACTIVE
        if not item["defects"]:
            continue
        if not active:                              # "Kiet" only: pending owner decision
            cases.append(pytest.param(item, "post", marks=KIET, id=f"{item['id']}-{item['lang']}-kiet-post"))
            continue
        tag = "+".join(sorted(active))
        cases.append(pytest.param(item, "post", marks=RED, id=f"{item['id']}-{item['lang']}-{tag}-post"))
        marks = () if item["id"] in LISTING_REFUSED_ON_MAIN else RED
        cases.append(pytest.param(item, "listing", marks=marks, id=f"{item['id']}-{item['lang']}-{tag}-listing"))
    return cases


@pytest.mark.parametrize("item,path", _defect_cases())
def test_real_defective_answer_is_refused_and_asked_again(h, monkeypatch, caplog, item, path):
    caplog.set_level(logging.WARNING)
    ask = X.ask if path == "post" else X.ask_listing
    out, fake = ask(monkeypatch, item["sent"], item["lang"], [item["ai"]])
    _refused(out, fake, caplog)


def _clean_cases():
    return [pytest.param(item, id=f"{item['id']}-{item['rid'][-6:]}-{item['lang']}")
            for item in X.REAL if not item["defects"] and item["id"] not in REFUSED_ON_MAIN]


@pytest.mark.parametrize("item", _clean_cases())
def test_real_clean_answer_is_still_accepted(h, monkeypatch, item):
    """Guard (59 real answers): street/ward names without marks (Le Do, Phan Huy Chu, Son Thuy, Ngu Hanh Son),
    '(Mat tien)' glosses, hashtags, 'Phone/Zalo/' labels, English-source listings: none may be refused."""
    for ask in (X.ask, X.ask_listing):
        out, fake = ask(monkeypatch, item["sent"], item["lang"], [item["ai"]])
        _accepted(out, fake, item["ai"])


# ============================================================ end to end: the stored listing translation
HOUSE_DESC = X.real("ebbef2", "ko", "leak")["sent"].replace(
    "__PRICE_0__", "25 triệu/tháng").replace("📞 Phone/Zalo/ (Tấn Thiện)",
                                             "📞 Phone/Zalo/WhatsApp: 0900000003 (Tấn Thiện)")
PHAN_DESC = X.real("fb2392", "zh", "num")["sent"].replace(
    "__PRICE_0__", "18 triệu/tháng").replace("☎️ LH/ (Trọng Nguyên)", "☎️ LH/Zalo: 0900000005 (Trọng Nguyên)")


def _store(monkeypatch, desc, price, lang, answers, name):
    lid = X.S.listing(name, desc=desc, highlights=[], price=price, **X.S.FULL)
    fake = X.ScriptedAI(answers)
    X.T.install(monkeypatch, fake)
    X.T.run(lid, lang)
    assert fake.requests, "harness: the real _anthropic made no request (budget or key problem)"
    return X.T.stored(lid, lang), fake


@RED
def test_leaked_prompt_phrase_in_title_is_never_stored(h, monkeypatch, caplog):
    """Real ko answer: title '🏡 우리 말로 바꾸면 3층 주택 임대 – 레도 골목' ('if we say it in our words')."""
    caplog.set_level(logging.WARNING)
    bad = X.real("ebbef2", "ko", "leak")
    text, fake = _store(monkeypatch, HOUSE_DESC, 25_000_000, "ko", [X.map_answer(bad)], "Nha Le Do")
    assert text is None, f"stored:\n{text}"
    assert len(fake.requests) == 2


@RED
def test_leaked_phrase_first_then_clean_answer_stores_the_clean_one(h, monkeypatch):
    bad = X.real("ebbef2", "ko", "leak")
    good = bad["ai"].replace("🏡 우리 말로 바꾸면 3층 주택 임대", "🏡 3층 주택 임대")   # written for the test
    text, fake = _store(monkeypatch, HOUSE_DESC, 25_000_000, "ko", [X.map_answer(bad), good], "Nha Le Do")
    assert len(fake.requests) == 2
    assert text is not None and "우리 말로" not in text and "3층 주택 임대" in text


@RED
def test_added_line_numbers_are_never_stored(h, monkeypatch):
    """Real zh answer: every line starts with '1. ' .. '11. ' while the source has no numbering."""
    bad = X.real("fb2392", "zh", "num")
    text, fake = _store(monkeypatch, PHAN_DESC, 18_000_000, "zh", [X.map_answer(bad)], "Nha Phan Huy Chu")
    assert text is None, f"stored:\n{text}"
    assert len(fake.requests) == 2


def test_clean_zh_answer_for_the_same_listing_is_stored(h, monkeypatch):
    """Guard: the same listing, a real zh answer without numbering, is stored in one call."""
    good = X.real("fb2392", "zh", clean=True)
    text, fake = _store(monkeypatch, PHAN_DESC, 18_000_000, "zh", [X.map_answer(good)], "Nha Phan Huy Chu")
    assert text is not None and len(fake.requests) == 1


# ============================================================ R1 line numbers (written for the test)
SRC_PLAIN = "Căn hộ 2 phòng ngủ gần biển\nBếp mới, ban công rộng\nGần chợ Bắc Mỹ An"


@RED
def test_numbering_added_to_an_unnumbered_source_is_refused(h, monkeypatch, caplog):
    caplog.set_level(logging.WARNING)
    answer = "1. 해변 근처 침실 2개 아파트\n2. 새 주방, 넓은 발코니\n3. Bac My An 시장 근처"
    out, fake = X.ask(monkeypatch, SRC_PLAIN, "ko", [answer])
    _refused(out, fake, caplog)


def test_numbering_kept_from_a_numbered_source_is_accepted(h, monkeypatch):
    src = "1. Phòng khách rộng\n2. Bếp mới\n3. Ban công hướng biển"
    answer = "1. 宽敞客厅\n2. 新厨房\n3. 海景阳台"
    out, fake = X.ask(monkeypatch, src, "zh", [answer])
    _accepted(out, fake, answer)


def test_line_starting_with_a_decimal_number_is_accepted(h, monkeypatch):
    src = "3.5m kiệt rộng, ô tô vào được\n2 phòng ngủ, 1 WC"
    answer = "3.5m 폭의 골목, 자동차 진입 가능\n침실 2개, 화장실 1개"
    out, fake = X.ask(monkeypatch, src, "ko", [answer])
    _accepted(out, fake, answer)


# ============================================================ R3 prompt / translator talk in the answer
@RED
@pytest.mark.parametrize("lang,answer", [
    ("zh", "以下是翻译：海边2卧室公寓\n新厨房，宽敞阳台\n靠近 Bac My An 市场"),
    ("en", "Here is the translation: 2-bedroom apartment near the beach\nNew kitchen, large balcony\n"
           "Near Bac My An market"),
    ("ru", "Вот перевод: квартира с 2 спальнями у моря\nНовая кухня, большой балкон\nРядом с рынком Bac My An"),
], ids=["zh", "en", "ru"])
def test_translator_preamble_inside_the_answer_is_refused(h, monkeypatch, caplog, lang, answer):
    caplog.set_level(logging.WARNING)
    out, fake = X.ask(monkeypatch, SRC_PLAIN, lang, [answer])
    _refused(out, fake, caplog)


def test_translation_service_mentioned_in_the_source_is_accepted(h, monkeypatch):
    src = "Chủ nhà nói tiếng Anh, có phiên dịch khi ký hợp đồng\nCăn hộ 1 phòng ngủ"
    answer = "房东会说英语，签合同时可提供翻译\n1居室公寓"
    out, fake = X.ask(monkeypatch, src, "zh", [answer])
    _accepted(out, fake, answer)


def test_korean_word_for_translation_inside_a_normal_sentence_is_accepted(h, monkeypatch):
    src = "Chủ nhà hỗ trợ dịch giấy tờ\nCăn hộ 1 phòng ngủ"
    answer = "집주인이 서류 번역을 도와줍니다\n침실 1개 아파트"
    out, fake = X.ask(monkeypatch, src, "ko", [answer])
    _accepted(out, fake, answer)


# ============================================================ R2 Vietnamese words left untranslated
@RED
@pytest.mark.parametrize("lang,answer", [
    ("ko", "해변 근처 아파트\n☎️ LH: (Anh Nam)"),
    ("zh", "海边公寓\n☎️ LH/（Anh Nam）"),
    ("ru", "Квартира у моря\n☎️ LH/ (Anh Nam)"),
    ("en", "Apartment near the beach\n☎️ LH/ (Anh Nam)"),
], ids=["ko", "zh", "ru", "en"])
def test_contact_label_lh_left_as_is_is_refused(h, monkeypatch, caplog, lang, answer):
    caplog.set_level(logging.WARNING)
    out, fake = X.ask(monkeypatch, "Căn hộ gần biển\n☎️ LH/ (Anh Nam)", lang, [answer])
    _refused(out, fake, caplog)


@RED
@pytest.mark.parametrize("lang,answer", [
    ("zh", "安静的别墅 – Khu Son Thuy\n靠近海边"),
    ("ko", "조용한 빌라 – Khu Son Thuy\n해변 근처"),
    ("ru", "Тихая вилла – Khu Son Thuy\nРядом с морем"),
], ids=["zh", "ko", "ru"])
def test_khu_left_before_a_place_name_is_refused(h, monkeypatch, caplog, lang, answer):
    caplog.set_level(logging.WARNING)
    out, fake = X.ask(monkeypatch, "Villa yên tĩnh – Khu Sơn Thuỷ\nGần biển", lang, [answer])
    _refused(out, fake, caplog)


@RED
def test_master_room_left_in_latin_in_russian_is_refused(h, monkeypatch, caplog):
    caplog.set_level(logging.WARNING)
    out, fake = X.ask(monkeypatch, "Nhà 3 tầng\n5 phòng ngủ – có phòng Master", "ru",
                      ["Дом 3 этажа\n5 спален – есть Master"])
    _refused(out, fake, caplog)


@pytest.mark.parametrize("src,lang,answer", [
    # building names that only look like the label / the word
    ("Căn hộ tại toà LH Tower\nGần biển", "ko", "LH Tower 아파트\n해변 근처"),
    ("Căn hộ gần biển\n#LHDaNang #KhuSonThuy", "zh", "海边公寓\n#LHDaNang #KhuSonThuy"),
    # a gloss in brackets is allowed (POSTLANG design, like '(Mat tien)')
    ("Villa – Khu Sơn Thuỷ\nGần biển", "zh", "Son Thuy 区别墅 (Khu Son Thuy)\n靠近海边"),
    ("Nhà mặt tiền 5m\nGần biển", "zh", "临街 5m (Mat tien)\n靠近海边"),
    # street names that start with the same letters
    ("Nhà đường Hoà Khuê\nGần chợ", "ko", "Hoa Khue 거리 주택\n시장 근처"),
    ("Nhà đường Khúc Hạo\nGần biển", "ru", "Дом на улице Khuc Hao\nРядом с морем"),
    # 'Master' that is a building name, not 'phòng Master'
    ("Căn hộ toà The Master Tower\nView biển", "ru", "Квартира в The Master Tower\nВид на море"),
    # English 'Master room' is a correct English word
    ("Nhà 3 tầng\n5 phòng ngủ – có phòng Master", "en", "3-storey house\n5 bedrooms – including a Master room"),
], ids=["lh-tower", "hashtags", "khu-in-brackets", "mat-tien-in-brackets", "hoa-khue", "khuc-hao",
        "master-building", "master-room-en"])
def test_names_hashtags_and_glosses_are_not_refused(h, monkeypatch, src, lang, answer):
    out, fake = X.ask(monkeypatch, src, lang, [answer])
    _accepted(out, fake, answer)


def test_english_answer_with_khu_word_is_not_refused_by_the_khu_rule(h, monkeypatch):
    """The 'Khu' rule is for ko/zh/ru only: the TRANSFIX fake AI writes unknown words as Latin 'tx' in English
    ('KHU tx tx'), and approved en guards (transfix2) must stay green. Written for the test."""
    answer = "Quiet villa – Khu Son Thuy\nNear the beach"
    out, fake = X.ask(monkeypatch, "Villa yên tĩnh – Khu Sơn Thuỷ\nGần biển", "en", [answer])
    _accepted(out, fake, answer)


def test_translation_into_vietnamese_may_use_khu(h, monkeypatch):
    """The Vietnamese-word rules are for foreign targets only (en/ru -> vi posts write 'Khu' correctly)."""
    answer = "Khu Son Thuy, yên tĩnh\nGần biển"
    out, fake = X.ask(monkeypatch, "Son Thuy area, quiet\nNear the beach", "vi", [answer], source_lang="en")
    _accepted(out, fake, answer)


# ============================================================ R2d 'kiệt' (pending owner decision)
@KIET
@pytest.mark.parametrize("lang,answer", [
    ("ko", "🏡 3층 주택 임대 – KIET LE DO\n자동차 진입 골목"),
    ("zh", "🏡 出租三层住宅 – Kiet Le Do\n可通汽车的小巷"),
    ("ru", "🏡 АРЕНДА ДОМА 3 ЭТАЖА – КЙЕТ ЛЕ ДО\nПереулок для автомобилей"),
], ids=["ko", "zh", "ru-cyrillic"])
def test_kiet_left_before_a_street_name_is_refused(h, monkeypatch, caplog, lang, answer):
    caplog.set_level(logging.WARNING)
    out, fake = X.ask(monkeypatch, "🏡 CHO THUÊ NHÀ 3 TẦNG – KIỆT LÊ ĐỘ\nKiệt ô tô", lang, [answer])
    _refused(out, fake, caplog)


@KIET
def test_person_named_kiet_is_not_refused(h, monkeypatch):
    answer = "해변 근처 아파트\n연락처 (Anh Kiet)"
    out, fake = X.ask(monkeypatch, "Căn hộ gần biển\nLiên hệ (Anh Kiệt)", "ko", [answer])
    _accepted(out, fake, answer)
