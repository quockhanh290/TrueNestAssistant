"""TRANSFIX gate 1 (Opus, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Why this file: in round 1 the listing path masks every source amount as __PRICE_n__ before the AI sees it
(spec P), so the round-0 B tests (test_b_local_money_form_from_the_ai_is_kept, test_b_ru_space_grouped_
amount_is_kept) pass through the mask and no longer reach the number check. Mutations M2 (drop the x10,000
reading) and M3 (drop space / no-break-space groups) would survive them. The number check is still the only
guard on the paths that do NOT mask: translate.translate / translate_post (saved FB posts), so these tests
drive the REAL translate._anthropic through translate.translate with the fake HTTP AI below it, with the
amount in the AI output written the local way (spec B "Hanh vi dung": 만/万 x10,000, ru space groups, the
added-price check reads every form).

The second half covers what the mask itself must never do (spec "Khong duoc xay ra" + owner 12/11): a
broken code never reaches the renter, several amounts and a fee in one description are each written in the
main price field style. Meaning, not sentences (G10).
"""
import pytest

import transfix_harness as T
import slang_harness as S
from transfix_harness import FakeHTTPAI, Harness, set_vn_clock, setup_broker

import translate

DESC_B = ("Căn hộ 2 phòng ngủ gần biển\n"
          "Giá thuê 10,500,000 VND/tháng")


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 12, 9, 0)
    setup_broker(h)
    return h


def _post(monkeypatch, text, lang, **fake_kw):
    fake = T.install(monkeypatch, FakeHTTPAI(**fake_kw))
    out = translate.translate(text, lang, force=True)
    assert fake.requests, "harness: the real _anthropic made no request"
    return fake, out


# ============================================================ number check read directly (no price mask)
@pytest.mark.parametrize("lang", ["ko", "zh"])
def test_g1_number_check_reads_ten_thousand_unit(h, monkeypatch, lang):
    """Spec B.1 on the unmasked path: 10,500,000 VND written as 1,050만 ₫ / 1050万 ₫ is the same amount.
    Kills M2 (drop the x10,000 reading)."""
    fake, out = _post(monkeypatch, DESC_B, lang, mode="native")
    assert out is not None, f"{lang}: correct local amount refused ({len(fake.requests)} AI calls)"
    assert T.compact(T.native(10_500_000, lang)) in T.compact(out)
    assert len(fake.requests) == 1, "a correct answer is accepted on the first call"


@pytest.mark.parametrize("space", [" ", " ", " "], ids=["space", "nbsp", "narrow_nbsp"])
def test_g1_number_check_reads_ru_space_groups(h, monkeypatch, space):
    """Spec B.2 on the unmasked path: ru '10 500 000 ₫' (space, no-break space, narrow no-break space)
    is one amount, not 10 / 500 / 000 (and not an added amount 0). Kills M3."""
    def group(out, lang):
        return out.replace("10 500 000", "10" + space + "500" + space + "000")
    fake, out = _post(monkeypatch, DESC_B, "ru", mode="spaced", edit=group)
    assert out is not None, f"ru {space!r}: correct grouped amount refused ({len(fake.requests)} AI calls)"
    assert len(fake.requests) == 1


def test_g1_changed_local_amount_is_refused(h, monkeypatch):
    """Guard (SEC4 1.2): the x10,000 reading must not let a changed amount through (1,150만 != 10.5 trieu)."""
    def change(out, lang):
        return out.replace("1,050", "1,150")
    fake, out = _post(monkeypatch, DESC_B, "ko", mode="native", edit=change)
    assert out is None, f"changed amount accepted: {out!r}"


@pytest.mark.parametrize("added", ["월 1,500만 ₫", "15 000 000 ₫"], ids=["ko_man", "ru_space"])
def test_g1_added_amount_in_local_form_is_refused(h, monkeypatch, added):
    """Spec B.3 / SEC1 1.3 on the unmasked path: an amount the source lacks is refused in every form."""
    def add(out, lang):
        lines = out.split("\n")
        lines[0] += " " + added
        return "\n".join(lines)
    fake, out = _post(monkeypatch, DESC_B, "ko", mode="obey", edit=add)
    assert out is None, f"added amount accepted: {out!r}"


# ============================================================ the price mask never leaks
DESC_MULTI = ("Căn hộ 2 phòng ngủ gần biển\n"
              "Giá 25 triệu/tháng, phí quản lý 500.000đ\n"
              "Cọc 30.000.000 VND")


def _listing(desc, price=25_000_000):
    return S.listing("Nha Pho One", desc=desc, highlights=[], price=price, **S.FULL)


@pytest.mark.parametrize("how", ["dropped", "renamed", "lowercased"])
def test_g1_broken_price_code_never_reaches_the_renter(h, monkeypatch, how):
    """Owner 12/11 + 'Khong duoc xay ra': when the AI breaks a __PRICE_n__ code on both attempts nothing
    is saved and the page text (Vietnamese fallback) has no code in it."""
    def broken(out, lang):
        if how == "dropped":
            return out.replace("__PRICE_0__", "")
        if how == "renamed":
            return out.replace("__PRICE_0__", "__PRICE_7__")
        return out.replace("__PRICE_0__", "__price_0__")
    fake = T.install(monkeypatch, FakeHTTPAI(mode="obey", edit=broken))
    lid = _listing(DESC_MULTI)
    page = T.run(lid, "en")
    assert T.stored(lid, "en") is None, "a translation with a broken price code was saved"
    assert len(fake.requests) == 2, "a broken code is asked once more"
    assert "price_" not in str(page).lower(), f"code leaked to the page: {page!r}"


@pytest.mark.parametrize("lang", T.FOREIGN)
def test_g1_several_amounts_and_a_fee_each_in_local_style(h, monkeypatch, lang):
    """Owner 12/11 (spec P): every amount of the description is written like the price field: rent-size
    amounts with money(kind='rent'), amounts under 1,000,000 with money(kind='fee'). No code, no
    Vietnamese price word, no source amount reaches the AI."""
    from webapp import share_text
    fake = T.install(monkeypatch, FakeHTTPAI(mode="obey"))
    lid = _listing(DESC_MULTI)
    T.run(lid, lang)
    text = T.stored(lid, lang)
    assert text is not None, f"{lang}: nothing stored"
    flat = T.compact(text)
    assert "__PRICE_" not in text
    for vnd in (25_000_000, 30_000_000):
        assert T.compact(T.native(vnd, lang)) in flat, f"{lang}: {vnd} not in local style: {text!r}"
    fee_number, fee_unit = share_text.money(500_000, lang)
    assert T.compact(fee_number + fee_unit) in flat, f"{lang}: fee not in local fee style: {text!r}"
    sent = fake.requests[0][0]
    for raw in ("25 triệu", "500.000", "30.000.000"):
        assert raw not in sent, f"source amount {raw!r} reached the AI unmasked"


# ============================================================ A. five listings, slow AI
def test_g1_five_listing_send_returns_fast_and_translates_in_parallel(h, monkeypatch):
    """Spec A + D2 (_spec_slang.md:51-56): AI 2 s slow per call, 5 listings in ko. The send returns under
    1 s (caller does no AI and no per-listing DB work), and the 5 translations run in parallel: all stored
    well before 5 x 2 s. Times are printed for the gate report (run with -s)."""
    import threading
    import time
    from db import send_rules
    fake = S.FakeAI(delay=2.0)
    monkeypatch.setattr(T.translate, "_anthropic", fake)
    ids = [S.listing(f"Villa {chr(65 + i)}", desc=S.DESC_A, highlights=[], price=10_000_000 + i * 500_000, **S.FULL)
           for i in range(5)]
    send_rules.prepare_send(S.BROKER, ids, None, lang="vi")          # warm imports and tables
    t0 = time.perf_counter()
    res = send_rules.prepare_send(S.BROKER, ids, None, lang="ko")
    took = time.perf_counter() - t0
    assert res.get("ok"), res
    for t in [t for t in threading.enumerate() if t.name == "listing-translation"]:
        t.join(timeout=30)
        assert not t.is_alive()
    done = time.perf_counter() - t0
    print(f"\nTRANSFIX gate1 five-listing send: returned {took:.3f}s, all translated {done:.2f}s, "
          f"AI calls {len(fake.calls)}")
    assert took < 1.0, f"five-listing send took {took:.2f}s"
    assert len(fake.calls) == 5
    assert done < 6.0, f"translations look serial: {done:.1f}s for 5 x 2 s"


# ============================================================ NEW at gate 1 (red, reproduced)
NEW = pytest.mark.xfail(strict=True, raises=AssertionError, reason="TRANSFIX gate-1 NEW")


@NEW
def test_g1_new_ai_writes_the_amount_instead_of_the_code_is_asked_again(h, monkeypatch):
    """NEW (gate 1). Spec P: 'Ma bi mat/doi -> lan tra loi hong' = that attempt fails and the AI is asked once
    more, like a shape or number failure. Reproduced: when the AI writes the amount itself in place of
    __PRICE_0__ ('25 million'), _output_adds_nothing (translate.py:457) runs BEFORE the code check and sees an
    amount the masked source lacks -> returns None at once: 1 AI call, nothing saved, Vietnamese + 1 h lock.
    The second answer here is correct, so it must be saved."""
    def first_writes_amount(out, lang):
        return out.replace("__PRICE_0__", "25 million") if len(fake.requests) == 1 else out
    fake = T.install(monkeypatch, FakeHTTPAI(mode="obey", edit=first_writes_amount))
    lid = _listing("Căn hộ 2 phòng ngủ gần biển\nGiá 25 triệu/tháng")
    T.run(lid, "en")
    assert len(fake.requests) == 2, f"AI asked {len(fake.requests)} time(s); a lost code is asked once more"
    text = T.stored(lid, "en")
    assert text is not None and T.compact(T.native(25_000_000, "en")) in T.compact(text)


@NEW
@pytest.mark.parametrize("lang", ["ko", "zh"])
def test_g1_new_price_range_low_end_in_local_style(h, monkeypatch, lang):
    """NEW (gate 1). Spec P: EVERY amount >= 1,000,000 VND in the description is written in the main price
    field style. Brokers write ranges '6-7 triệu/tháng'; descsrc._RE_MILLION only matches '7 triệu', so the
    mask gives '6-__PRICE_0__' and ko/zh show '6-700만 ₫' / '6-700万 ₫': the low end reads as 6 VND next to
    7,000,000. The low end must be at the same scale as the high end (600 next to 700)."""
    import re
    fake = T.install(monkeypatch, FakeHTTPAI(mode="obey"))
    lid = _listing("Căn hộ 2 phòng ngủ gần biển\nGiá 6-7 triệu/tháng", price=7_000_000)
    T.run(lid, lang)
    text = T.stored(lid, lang)
    assert text is not None, f"{lang}: nothing stored"
    flat = T.compact(text)
    assert not re.search(r"(?<![\d,.])6[-–~]", flat), f"{lang}: low end left as a bare 6: {text!r}"
    assert "600" in flat, f"{lang}: low end not in the local scale: {text!r}"
