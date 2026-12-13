"""RUIFIX16 item 8 - ru/zh/ko wording of the broker rating (B8 keys, renter_text.py:2124-2166).
English is the source copy (renter_text.py:2124): "On time", "Late or rushed", "Helpful, clear answers",
"Pushed me to pay a deposit". Measured on main 597c8a8:
- ru tags use masculine-only past verbs (Пришёл, Опоздал, спешил, Помог, Торопил, Просил) while review_ask already uses
  the neutral провёл(а) (renter_text.py:2146): a woman agent gets a male verb.
- ru pushy_deposit "Торопил с задатком" / ko "계약금을 재촉함" say "hurried about the deposit", not "pushed me to PAY".
- zh "热情" / ko "친절" in helpful mean "warm / kind", not "helpful" (帮 / 도움).
- ko review_ask says "집 보기" while the ko renter texts call a viewing "방문" (40+ times in renter_text.py).
- zh review_ask "表现如何" reads like a performance review of the agent.
Meaning only (G10): roots and forbidden forms, never the whole sentence. Exception on purpose (spec section 8): this item
may CHANGE these B8 lines of renter_text.py; every other line of the file stays (guard at the end)."""
import re
import subprocess
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
BASE = "597c8a8"
TAGS = ("on_time", "as_described", "helpful", "no_pressure", "late", "not_as_described", "pushy_deposit", "extra_fees")


def _t(lang, kind):
    from renter import renter_text
    return renter_text._TEXT[lang]["review_" + kind]


# Russian masculine-only past tense: a word ending in -л / -ёл / -ел, or помог, NOT followed by a feminine variant "(а)"/"(ла)".
_MASC = re.compile(r"\b(\w+л|помог)\b(?!\s*\((?:а|ла)\))", re.IGNORECASE)


def _masc_only(s):
    return [m.group(1) for m in _MASC.finditer(s)]


@pytest.mark.parametrize("probe,bad", [
    ("Пришёл вовремя", True), ("Опоздал или спешил", True), ("Помог, ясные ответы", True),
    ("Пришёл(а) вовремя", False), ("Вовремя", False), ("Опоздание или спешка", False), ("Помог(ла)", False),
    ("Как {broker} провёл(а) просмотр", False), ("Без давления", False)])
def test_8_probe_the_masculine_detector(probe, bad):
    assert bool(_masc_only(probe)) is bad, (probe, _masc_only(probe))


@pytest.mark.parametrize("tag", TAGS)
def test_8_ru_tags_have_no_masculine_only_verb(tag):
    s = _t("ru", "tag_" + tag)
    assert not _masc_only(s), (tag, s, "use a neutral form or the (а) variant like review_ask провёл(а)", _masc_only(s))


@pytest.mark.parametrize("tag,root", [("on_time", "вовремя"), ("late", "опозд")])
def test_8_ru_tags_keep_their_meaning(tag, root):
    assert root in _t("ru", "tag_" + tag).lower(), (tag, _t("ru", "tag_" + tag))


def test_8_ru_pushy_deposit_means_pushed_to_pay():
    s = _t("ru", "tag_pushy_deposit").lower()
    assert re.search(r"задат|залог|депозит", s), s
    assert re.search(r"оплат|внес|внёс|заплат|платит", s), (s, "no 'pay': only 'hurried about the deposit'")
    assert re.search(r"давил|давлен|настаива|торопил|вынужда|заставля|требова|подгоня|склоня", s), (s, "no pressure")


def test_8_ko_pushy_deposit_means_pushed_to_pay():
    s = _t("ko", "tag_pushy_deposit")
    assert re.search(r"계약금|보증금|예약금|디파짓", s), s
    assert re.search(r"내라|내도록|지불|입금|송금|결제|납부", s), (s, "no 'pay': only 'urged the deposit'")
    assert re.search(r"재촉|강요|압박|독촉|요구", s), (s, "no pressure")


@pytest.mark.parametrize("lang,want,avoid", [("zh", "帮", "热情"), ("ko", "도움", "친절")])
def test_8_helpful_means_helpful(lang, want, avoid):
    s = _t(lang, "tag_helpful")
    assert want in s and avoid not in s, (lang, s)


def test_8_ko_review_ask_uses_the_viewing_word_of_the_ko_texts():
    s = _t("ko", "ask")
    assert "집 보기" not in s, s
    assert "방문" in s, (s, "ko renter texts call a viewing 방문")


def test_8_zh_review_ask_is_not_a_performance_review():
    s = _t("zh", "ask")
    assert "表现" not in s, s
    assert "看房" in s, s


@pytest.mark.parametrize("lang", ["ru", "zh", "ko"])
def test_8_guard_ask_keeps_slots_and_private_note(lang):
    # REDFIX4 13/12: PUBRATE (50cc805e, 11/12, câu 5 ngôn ngữ Khanh duyệt) replaced the "only TrueNest sees it" note
    # with the anonymous public score note, so "TrueNest" is no longer in the question; the slots stay.
    s = _t(lang, "ask")
    assert "{broker}" in s and "{at}" in s, (lang, s)


@pytest.mark.parametrize("lang", ["ru", "zh", "ko"])
def test_8_guard_tags_distinct_and_short(lang):
    got = [_t(lang, "tag_" + tag) for tag in TAGS]
    assert len(set(got)) == len(TAGS) and all(0 < len(x) <= 40 for x in got), (lang, got)   # button labels


def _ru_plural_moved():
    import importlib.util
    path = pathlib.Path(__file__).resolve().parents[1] / "textfix4" / "tx4_guard.py"
    spec = importlib.util.spec_from_file_location("tx4_guard_for_rf16_8", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.RU_PLURAL_MOVED


def test_8_guard_only_b8_ru_zh_ko_lines_change():
    """The exception covers the ru/zh/ko B8 lines only: no removed line outside them (en/vi B8 and every other key stay)."""
    try:
        base = subprocess.run(["git", "show", BASE + ":renter_text.py"], cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", timeout=30)
        diff = subprocess.run(["git", "diff", "--unified=0", BASE, "--", "renter/renter_text.py"], cwd=ROOT,
                              capture_output=True, text=True, encoding="utf-8", timeout=30)
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git not available")
    if base.returncode != 0 or diff.returncode != 0:
        pytest.skip("base commit not in this checkout")
    lines = base.stdout.splitlines()
    start = next(i for i, x in enumerate(lines) if x.startswith("_B8_TRANSLATIONS"))
    allowed, lang = set(), None
    for x in lines[start + 1:]:
        m = re.match(r'\s+"(\w\w)": \{', x)
        if m:
            lang = m.group(1)
        if x.startswith("}"):
            break
        if lang in ("ru", "zh", "ko"):
            allowed.add(x)
    removed = [x[1:] for x in diff.stdout.splitlines() if x.startswith("-") and not x.startswith("---")]
    moved = _ru_plural_moved()   # REDFIX S3: the 7-line block that moved into ru_plural.ru_form (one contiguous run)
    for i in range(len(removed) - len(moved) + 1):
        if tuple(removed[i:i + len(moved)]) == moved:
            removed = removed[:i] + removed[i + len(moved):]
            break
    outside = [x for x in removed if x not in allowed]
    assert outside == [], outside[:5]
