"""TRANSFIX acceptance (Opus round 0, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Spec: .coord/_spec_transfix.md. Measurement: TrueNestAssistant/.coord/slang/d21c-measure-2026-11-12.md
(real AI, main 495656c). Owner decisions: SLANG2 09/11 (local price style, place names without marks),
DESCSRC 08/11 (only the confirmed, phone-filtered description reaches the AI), TRANSFIX 12/11 popup
(prices INSIDE the AI-translated description use the local style of the main price field; the
"keep as written" branch is dropped).

Meaning, not sentences (G10): the stored translation is read for amounts, marks and words, never
compared whole. No network: FakeHTTPAI replaces urllib.request.urlopen under the REAL translate._anthropic.
Red tests: xfail(strict, raises=AssertionError, reason="TRANSFIX ..."). Unmarked tests are guards that
are green on main and must stay green.
"""
import sqlite3
import threading
import time

import pytest

import transfix_harness as T
import slang_harness as S
from transfix_harness import FakeHTTPAI, Harness, set_vn_clock, setup_broker

A = pytest.mark.xfail(strict=True, raises=AssertionError, reason="TRANSFIX A: per-listing work on the send path")
B = pytest.mark.xfail(strict=True, raises=AssertionError, reason="TRANSFIX B: number check refuses local money forms")
C = pytest.mark.xfail(strict=True, raises=AssertionError, reason="TRANSFIX C: Vietnamese left in the stored translation")
P = pytest.mark.xfail(strict=True, raises=AssertionError, reason="TRANSFIX P: description prices in the local style (owner 12/11)")

# Shaped like the measured listings (d21c report lines 33-36): untranslated title, "25 triệu/tháng",
# a person name with marks, a gloss "(Mặt tiền)". Written for the test, not copied from a post (G4).
DESC_C = ("Cho thuê nhà 3 tầng – Kiệt Lê Độ, Thanh Khê\n"
          "Giá 25 triệu/tháng, cọc 2 tháng\n"
          "Mặt bằng rộng 5m (Mặt tiền)\n"
          "Liên hệ anh Tấn Thiện 0905 123 456")
# Same without the price line: the C tests are about marks only, not about money forms.
DESC_C_NOPRICE = ("Cho thuê nhà 3 tầng – Kiệt Lê Độ, Thanh Khê\n"
                  "Cọc 2 tháng\n"
                  "Mặt bằng rộng 5m (Mặt tiền)\n"
                  "Liên hệ anh Tấn Thiện 0905 123 456")
# The listing whose ko/zh translation was refused (d21c report line 41: source 10,500,000 VND/month).
DESC_B = ("Căn hộ 2 phòng ngủ gần biển\n"
          "Giá thuê 10,500,000 VND/tháng")
PRICE_WORDS = ("triệu", "trieu", "tháng", "thang")


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 12, 9, 0)          # Thu 12/11/2026 09:00 Vietnam
    setup_broker(h)
    return h


def _listing(desc, name="Nha Pho One", price=25_000_000):
    return S.listing(name, desc=desc, highlights=[], price=price, **S.FULL)


def _translate(monkeypatch, desc, lang, price=25_000_000, **fake_kw):
    fake = T.install(monkeypatch, FakeHTTPAI(**fake_kw))
    lid = _listing(desc, price=price)
    T.run(lid, lang)
    assert fake.requests, "harness: the real _anthropic made no request (budget or key problem)"
    return lid, fake, T.stored(lid, lang)


def _folded_lower(text):
    from db.post_lang import fold_place_name
    return fold_place_name(text).lower()


# ============================================================ A. send returns at once
def _caller_connects(monkeypatch, ids, enabled):
    """DB connections opened on the CALLER thread by one send in ko (translation on/off)."""
    import config
    from db import send_rules
    monkeypatch.setattr(config, "TRANSLATION_ENABLED", enabled, raising=False)
    caller = threading.current_thread()
    count = [0]
    real = sqlite3.connect

    def counting(*a, **k):
        if threading.current_thread() is caller:
            count[0] += 1
        return real(*a, **k)
    with monkeypatch.context() as m:
        m.setattr(sqlite3, "connect", counting)
        res = send_rules.prepare_send(S.BROKER, list(ids), None, lang="ko")
    assert res.get("ok"), res
    return count[0]


def _drain():
    for t in [t for t in threading.enumerate() if t.name == "listing-translation"]:
        t.join(timeout=30)
        assert not t.is_alive()


@A
@pytest.mark.parametrize("n", [1, 5])
def test_a_translation_adds_no_per_listing_db_work_to_the_send(h, monkeypatch, n):
    """Spec A: measured 12/11 on the test DB (cProfile, fake AI): with translation on, the caller thread
    of prepare_send opens ~4 more DB connections PER LISTING (translate.schedule_listing_translation
    translate.py:491-514: get_listing + get_content_translation -> _ensure + get_listing + select +
    get_listing), 0.32-0.45 s of 0.64-0.78 s for 5 listings. The send may start the background work but
    must not read per listing for it: on - off <= 2 connections whatever the number of listings."""
    from db import send_rules
    fake = S.FakeAI(delay=2.0)
    monkeypatch.setattr(T.translate, "_anthropic", fake)
    ids = [_listing(S.DESC_A, name=f"Villa {chr(65 + i)}", price=10_000_000 + i * 500_000) for i in range(n)]
    send_rules.prepare_send(S.BROKER, ids, None, lang="vi")          # warm imports and tables
    off = _caller_connects(monkeypatch, ids, False)
    on = _caller_connects(monkeypatch, ids, True)
    _drain()
    assert on - off <= 2, f"{n} listing(s): translation adds {on - off} caller-thread DB connections (off {off}, on {on})"


def test_a_guard_background_still_translates_every_listing(h, monkeypatch):
    """Guard (D2 owner 08/11, _spec_slang.md:51-56): the send still starts one translation per listing,
    all stored before the first open."""
    from db import send_rules
    fake = S.FakeAI(delay=0.2)
    monkeypatch.setattr(T.translate, "_anthropic", fake)
    ids = [_listing(S.DESC_A, name=f"Villa {chr(65 + i)}", price=10_000_000 + i * 500_000) for i in range(5)]
    res = send_rules.prepare_send(S.BROKER, ids, None, lang="ko")
    assert res.get("ok"), res
    _drain()
    assert len(fake.calls) == 5, f"AI calls started by the send: {len(fake.calls)}"
    for lid in ids:
        assert T.stored(lid, "ko") == S.FakeAI.expect(S.DESC_A, "ko")


def test_a_guard_one_listing_send_returns_fast_with_slow_ai(h, monkeypatch):
    """Guard: 1 listing, AI 2 s slow -> the send returns well under 1 s (measured 0.16-0.26 s real)."""
    from db import send_rules
    monkeypatch.setattr(T.translate, "_anthropic", S.FakeAI(delay=2.0))
    lid = _listing(S.DESC_A)
    send_rules.prepare_send(S.BROKER, [lid], None, lang="vi")
    t0 = time.perf_counter()
    res = send_rules.prepare_send(S.BROKER, [lid], None, lang="ko")
    took = time.perf_counter() - t0
    _drain()
    assert res.get("ok") and took < 1.0, f"one-listing send took {took:.2f}s"


# ============================================================ B. local money forms are not refused
@B
@pytest.mark.parametrize("lang", ["ko", "zh"])
def test_b_local_money_form_from_the_ai_is_kept(h, monkeypatch, lang):
    """Spec B: the AI writes 10,500,000 VND as 1,050만 ₫ (ko) / 1050万 ₫ (zh). translate.py:228-240
    _same_number_in only knows x1000/x1e6/x1e9 and trailing-zero cuts (10500000 -> 105), never x10000,
    so the whole translation is refused twice and the listing falls back to Vietnamese + 1 h lock."""
    lid, fake, text = _translate(monkeypatch, DESC_B, lang, price=10_500_000, mode="native")
    assert text is not None, f"{lang}: correct local amount refused, {len(fake.requests)} AI calls, nothing stored"
    assert T.compact(T.native(10_500_000, lang)) in T.compact(text)


@B
def test_b_ru_space_grouped_amount_is_kept(h, monkeypatch):
    """Spec B: ru writes 10 500 000 ₫ (space / no-break space groups). _NUMBER_TOKEN (translate.py:214)
    splits it into 10, 500, 0 and descsrc._RE_GROUPED reads '000 ₫' as an added amount 0."""
    # Refused by the added-money check, which returns at once without a second attempt (translate.py:342-344).
    lid, fake, text = _translate(monkeypatch, DESC_B, "ru", price=10_500_000, mode="spaced")
    assert text is not None, f"ru: correct amount refused, {len(fake.requests)} AI calls, nothing stored"
    assert T.compact(T.native(10_500_000, "ru")) in T.compact(text), \
        "stored ru amount not in the local price style (owner 12/11)"


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_b_guard_decimal_million_form_is_kept(h, monkeypatch, lang):
    """Guard: 10.5M ₫ (en) / 10,5 млн ₫ (ru) pass today (105 = 10500000 without zeros) and must stay."""
    lid, fake, text = _translate(monkeypatch, DESC_B, lang, price=10_500_000, mode="native")
    assert text is not None and T.compact(T.native(10_500_000, lang)) in T.compact(text)
    assert len(fake.requests) == 1


@B
def test_b_added_price_in_local_form_is_refused(h, monkeypatch):
    """Spec B / SEC1 1.3 (translate.py:193): a price the source lacks must never be stored. Today the
    added-money check reads only Vietnamese/Latin forms, so an added 1,500만 ₫ slips through."""
    def add_price(out, lang):
        lines = out.split("\n")
        lines[0] += " 월 1,500만 ₫"
        return "\n".join(lines)
    # mode obey: the real amount stays as written (accepted today), so only the added local-form
    # price decides the outcome.
    lid, fake, text = _translate(monkeypatch, DESC_B, "ko", price=10_500_000, mode="obey", edit=add_price)
    assert text is None, f"added price stored: {text!r}"


def test_b_guard_changed_number_is_refused(h, monkeypatch):
    """Guard (SEC4 1.2, translate.py:237): 2 bedrooms must not come back as 3."""
    def change(out, lang):
        return out.replace("2", "3", 1)
    lid, fake, text = _translate(monkeypatch, DESC_B, "en", price=10_500_000, mode="native", edit=change)
    assert text is None, f"changed number stored: {text!r}"
    assert len(fake.requests) == 2, "a refused attempt is asked once more (translate.py:310 loop)"


# ============================================================ C. no Vietnamese left
@C
@pytest.mark.parametrize("lang", T.FOREIGN)
def test_c_leftover_name_and_gloss_lose_their_marks(h, monkeypatch, lang):
    """Spec C: the AI kept 'Tấn Thiện' and '(Mặt tiền)' with marks. translate_listing saves after only
    shape + number checks (translate.py:341-347, 449-481); the foreign post path folds such words
    (db/post_lang.py:111 fold_marked_words) but the listing path does not. No price in this text,
    so the test is only about marks."""
    lid, fake, text = _translate(monkeypatch, DESC_C_NOPRICE, lang, mode="native", sloppy=True)
    assert text is not None, f"{lang}: translation with two short leftovers refused instead of folded"
    left = T.VI_WORD.findall(text)
    assert left == [], f"{lang}: Vietnamese letters left: {left}"
    assert "Tan Thien" in text, "the name is written in Latin letters without marks (owner 09/11)"


@C
@pytest.mark.parametrize("lang", ["ko", "ru"])
def test_c_untranslated_title_line_is_asked_again(h, monkeypatch, lang):
    """Spec C: one ko run kept the title line untranslated (d21c line 34). An output line equal to its
    source line (after folding) that has >= 2 lowercase marked words is an untranslated line: that
    attempt is refused and asked once more (same as a shape refusal)."""
    lid, fake, text = _translate(monkeypatch, DESC_C_NOPRICE, lang, mode="native", stale_title={1})
    assert len(fake.requests) == 2, f"untranslated title accepted on the first answer ({len(fake.requests)} call)"
    assert text is not None and "thuê" not in text and "thue" not in _folded_lower(text)


@C
def test_c_title_untranslated_twice_stores_nothing(h, monkeypatch):
    lid, fake, text = _translate(monkeypatch, DESC_C_NOPRICE, "ko", mode="native", stale_title={1, 2})
    assert text is None, f"untranslated title stored: {text!r}"


def test_c_guard_name_only_line_left_as_latin_is_kept(h, monkeypatch):
    """Guard: a line of proper names only ('Kiệt Lê Độ, Sơn Trà') legitimately comes back the same in
    Latin letters; that is not an untranslated line."""
    desc = "Căn hộ 2 phòng ngủ gần biển\nKiệt Lê Độ, Sơn Trà"

    def names_latin(out, lang):
        lines = out.split("\n")
        lines[1] = "Kiet Le Do, Son Tra"
        return "\n".join(lines)
    lid, fake, text = _translate(monkeypatch, desc, "ko", mode="native", edit=names_latin)
    assert text is not None and "Kiet Le Do, Son Tra" in text
    assert len(fake.requests) == 1


# ============================================================ P. prices in the local style (owner 12/11)
@P
@pytest.mark.parametrize("lang", T.FOREIGN)
def test_p_description_price_written_as_main_price_field(h, monkeypatch, lang):
    """Owner 12/11 popup: '25 triệu/tháng' in the AI-translated description becomes the local style of the
    main price field (webapp/share_text.py:434 money kind=rent: 25M ₫ / 2,500만 ₫ / 2500万 ₫ / 25 млн ₫),
    even when the AI kept it as written (the prompt says so, translate.py:257). No Vietnamese price word
    may remain."""
    lid, fake, text = _translate(monkeypatch, DESC_C, lang, mode="obey")
    assert text is not None, f"{lang}: nothing stored"
    assert T.compact(T.native(25_000_000, lang)) in T.compact(text), f"{lang}: price not in local style: {text!r}"
    low = _folded_lower(text)
    assert not [w for w in PRICE_WORDS if w in low], f"{lang}: Vietnamese price words left: {text!r}"


@pytest.mark.skip(reason="owner 12/11 chose the local style; the 'keep 25 triệu/tháng as written' branch is "
                         "dropped (kept only as the record of the alternative, never to be enabled)")
def test_p_alt_description_price_kept_as_written(h, monkeypatch):
    lid, fake, text = _translate(monkeypatch, DESC_C, "ko", mode="obey")
    assert "25 triệu/tháng" in text


# ============================================================ guards: phones, numbers
@pytest.mark.parametrize("mode", ["obey", "native"])
def test_guard_no_phone_reaches_ai_or_storage(h, monkeypatch, mode):
    """Guard (DESCSRC 08/11 + SEC1): the phone in the description never reaches the AI nor the stored text."""
    lid, fake, text = _translate(monkeypatch, DESC_C, "ko", mode=mode, sloppy=False)
    digits = "0905123456"
    for source, _ in fake.requests:
        assert digits not in "".join(ch for ch in source if ch.isdigit()), "phone sent to the AI"
    if text is not None:
        assert digits not in "".join(ch for ch in text if ch.isdigit()), "phone stored"


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_guard_every_source_number_survives(h, monkeypatch, lang):
    """Guard (SEC4 1.2): whatever form the price takes, the other numbers of the source (3 floors,
    2 months deposit, 5 m) are all in the stored text."""
    lid, fake, text = _translate(monkeypatch, DESC_C, lang, mode="obey")
    assert text is not None, f"{lang}: nothing stored"
    import re
    found = set(re.findall(r"\d+", text))
    assert {"3", "2", "5"} <= found, f"{lang}: numbers lost: {text!r}"
