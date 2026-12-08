"""SLANG acceptance (Opus round 0, 08/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_slang.md. Owner decisions 08/11/2026:
  D1 build /s/ directly in the page language (no Vietnamese page translated afterwards);
  D2 broker description + highlights are AI-translated once when the link is made/sent in a
     language other than vi, stored, and shown from storage; failure stores nothing.
Meaning, not sentences (G10): a tenant string "leaks" when it carries Vietnamese letters, or English
words on a ko/zh/ru page. Proper names (broker, buildings, districts/wards, client), TrueNest, Zalo and
the language switcher are allowed. Markup/layout is never pinned (another round reshapes /s/).
Red tests: xfail(strict, raises=AssertionError, reason="SLANG").
"""
import pytest

import slang_harness as S
from slang_harness import FakeAI, Harness, set_vn_clock, setup_broker
import db  # noqa: E402

SLANG = pytest.mark.xfail(strict=True, raises=AssertionError, reason="SLANG")


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    set_vn_clock(h, 2026, 11, 10, 8, 0)          # Tue 10/11/2026 08:00 Vietnam
    setup_broker(h)
    return h


@pytest.fixture
def world(h):
    return S.build_world(h)


def _page(world, state, lang):
    status, html = S.get(world["tokens"][state], lang)
    assert f'<html lang="{lang}"' in html, "page not rendered in the requested language"
    return status, html


# ---------------------------------------------------------------- D1: every state, every language
SCAN_STATES = ("multi", "single", "rented", "types", "client")
_GREEN_NOW = {("rented", "en")}       # measured on main a7eb968: nothing leaks there today


@pytest.mark.parametrize("lang,state", [
    pytest.param(lang, state, id=f"{lang}-{state}")
    for lang in S.FOREIGN for state in SCAN_STATES])
def test_d1_no_vietnamese_or_english_left_on_page(world, lang, state):
    """Groups A (hard-coded words), B (ko/zh/ru keys copied from en), C (half-replaced warning)."""
    status, html = _page(world, state, lang)
    assert status == 200
    strings = S.tenant_strings(html)
    assert len(strings) > 20, "scan found almost nothing - the page did not render"
    found = S.leaks(lang, html)
    assert found == [], f"{len(found)} strings not in {lang}: {found[:40]}"


@pytest.mark.parametrize("lang", S.FOREIGN)
@pytest.mark.parametrize("state", ("expired", "empty", "not_found"))
def test_d1_state_pages_have_no_leak(world, lang, state):
    status, html = _page(world, state, lang)
    assert status in (404, 410)
    assert S.leaks(lang, html) == []


@pytest.mark.parametrize("lang", S.FOREIGN)
def test_d1_post_messages_are_in_page_language(world, lang):
    """The JSON `message` the page shows after a booking/report POST (success and every error)."""
    ids = world["ids"]
    seen = 0
    for name, kind, token, body in S.post_cases(world["tokens"]["multi"], ids["a"], ids["gone"]):
        payload, status = S.post(kind, token, body, lang)
        if payload.get("duplicate"):
            continue
        msg = payload.get("message")
        assert msg, f"{name}: no tenant message in {lang}: {payload}"
        assert S.leak_reason(lang, msg) is None, f"{name}: {msg!r}"
        seen += 1
    assert seen >= 12


@pytest.mark.parametrize("lang", S.FOREIGN)
def test_d1_page_script_never_shows_vietnamese(world, lang):
    """The page script must not carry Vietnamese text nor read the Vietnamese compatibility
    field (error_vi) on a foreign page; it shows the localized `message`."""
    for state in ("multi", "single"):
        _, html = _page(world, state, lang)
        lits = S.script_literals(html)
        assert lits, "no script found"
        assert [x for x in lits if S.VI.search(x)] == []
        assert not any("error_vi" in x for x in lits) and "error_vi" not in html.split("<script")[-1]


@pytest.mark.parametrize("lang", S.FOREIGN)
@pytest.mark.parametrize("state", ("multi", "types", "client"))
def test_d1_translation_keeps_every_item(world, lang, state):
    """Anti-shortcut: no fact is dropped to stop a leak. A foreign page shows about as many
    strings as the vi page, and the market line keeps its percentages and comparable count."""
    _, vi_html = _page(world, state, "vi")
    _, html = _page(world, state, lang)
    n_vi, n = len(S.tenant_strings(vi_html)), len(S.tenant_strings(html))
    assert n >= 0.9 * n_vi, (n, n_vi)
    if state in ("multi", "client"):
        text = " ".join(s for _, s in S.tenant_strings(html))
        for needle in ("5%", "11%", "10"):
            assert needle in text, f"market comparison lost {needle!r} in {lang}"


@pytest.mark.parametrize("lang", S.FOREIGN)
def test_d1_coded_values_use_the_shared_code_table(world, lang):
    """Owner D1: amenities, view and pets come from listing_codes in the page language."""
    from listings import listing_codes as lc
    _, html = _page(world, "multi", lang)
    text = {s for _, s in S.tenant_strings(html)}
    joined = " | ".join(text)
    want = [lc.label("amenities", c, lang) for c in S.FULL["amenities"]]
    want += [lc.label("view", "sea", lang), lc.label("view", "city", lang)]
    want += [lc.label("pet_policy", "allowed", lang), lc.label("pet_policy", "not_allowed", lang)]
    missing = [w for w in want if w not in joined]
    assert missing == [], missing


# ---------------------------------------------------------------- B: 16 keys copied from en
B_KEYS = ("listing_prefix", "listing_for", "bedroom_unit", "bedroom_short", "month_word", "million",
          "photo_word", "compare_data", "from_word", "furnished_full", "pets_allowed", "city", "rent",
          "home_rental", "send_failed_plain", "report_failed_plain")


@pytest.mark.parametrize("lang", ("ko", "zh", "ru"))
def test_b_sixteen_keys_are_translated(lang):
    from webapp import share_text
    t = share_text.TEXT
    assert len(B_KEYS) == 16 and all(k in t["en"] for k in B_KEYS)
    same = [k for k in B_KEYS if t[lang].get(k) == t["en"][k]]
    assert same == [], f"{lang} still copies en for {same}"


def test_harness_detector_catches_known_leaks():
    """Q1-B commit 29ca36ea: allow Telegram/WhatsApp names, but still reject another foreign word."""
    r = S.leak_reason
    assert r("ko", "⚠️ 확인되지 않음 còn trống.") == "vi"                     # C
    assert r("en", "Ảnh 1 của Azura Gold") == "vi"                            # A alt text
    assert r("zh", "3.500 đ/kWh") == "vi"                                     # A currency sign
    assert r("ru", "Home 1/4") == "en" and r("ko", "12,5 million") == "en"    # B
    assert r("zh", "2 BR · 70 m² · Sơn Trà · 即刻入住") == "en"
    assert r("ko", "Language") == "en"                                        # aria-label
    assert r("zh", "为anh/chị精选的 4 套房源") == "vi"                          # pronoun
    assert r("ko", "Sơn Trà, 다낭") is None and r("ru", "Tiếng Việt") is None
    assert r("ko", "kWh당 3.500 ₫") is None and r("en", "Trần Minh Khoa · TrueNest · Zalo") is None
    assert r("ko", "Telegram") is None and r("ru", "WhatsApp") is None
    assert r("ko", "Telegram Home") == "en"


# ---------------------------------------------------------------- vi control: unchanged words
VI_KEEP = {   # measured on main a7eb968 (vi page, same seed); SLANG must not change these words
    # SREDESIGN fbe29e86 (07/12, mau D): the facts line "2 PN · 70 m² · Sơn Trà · Trống ngay" became icon pieces + a
    # status chip, and the price reads "12,5 triệu" + "triệu / tháng" (unit and month in one small line) - same words.
    "multi": ["Ảnh 1 của Azura Gold", "Đông Nam", "Tây Bắc", "Biển", "Thành phố", "Hồ bơi", "Thang máy",
              "Chỗ đậu xe", "Wifi mạnh", "Máy giặt riêng", "Gym", "Cơ bản", "Đầy đủ", "Cho nuôi",
              "Không nuôi", "Giá hợp lý", "Giá cao", "Giá rất tốt",
              "— thấp hơn 5% so với trung vị căn cùng quận, số PN, loại nhà", "— cao hơn 11% so với trung vị căn cùng quận, số PN, loại nhà",
              "Trung vị của 10 căn cùng quận, số PN, loại nhà · TrueNest phân tích", "3.500 đ/kWh", "15.000 đ/m³",
              "500.000 đ/tháng", "2 tháng", "12,5 triệu", "triệu / tháng", "Căn 1/4", "So sánh 4 căn",
              "4 căn chọn riêng cho bạn", "⚠️ Chưa xác nhận còn trống.", "Sơn Trà, Đà Nẵng",
              "2 PN", "70 m²", "Sơn Trà", "Trống ngay", "Studio", "Từ 20/12", "Giá thuê",
              "Căn hộ sáng, gần biển.", "Gần biển", "Nội thất mới", "Kết nối môi giới và người thuê tại Đà Nẵng",
              "Họ tên của bạn *"],
    "types": ["Nhà phố", "Phòng trọ", "Villa", "Giá nhà nước", "20 triệu", "3 triệu", "So sánh 3 căn",
              "Hải Châu, Đà Nẵng", "1 PN", "70 m²", "Hải Châu", "Trống ngay"],
    "client": ["Căn cho Lan", "2 căn chọn riêng cho bạn"],   # MOCKB 15/11: mau B bo dong phu "Chạm một căn để xem chi tiết"; "2 căn chọn riêng cho bạn" giữ
    "rented": ["Đã cho thuê", "Đã cho thuê — Môi giới có thể giới thiệu căn khác phù hợp cho bạn."],
}


@pytest.mark.parametrize("state", sorted(VI_KEEP))
def test_vi_page_words_unchanged(world, state):
    _, html = _page(world, state, "vi")
    have = {s for _, s in S.tenant_strings(html)}
    missing = [w for w in VI_KEEP[state] if w not in have]
    assert missing == [], missing


# ---------------------------------------------------------------- D2: AI translation started at send
# Owner 08/11 (round 0b): the send returns without waiting for the AI; translation is STARTED in the
# background at send time; custom (non-catalogue) amenities go with the highlights in the same call.
PIECES = [S.DESC_A, S.DESC_B] + S.HL_A + S.HL_B + [S.CUSTOM_AMENITY]
SLOW_AI = 2.0           # seconds per fake AI call
SEND_BUDGET = 1.0       # the send must return within this, whatever the AI does


def _two(h):
    a = S.listing("Azura Gold", price=12_500_000,
                  **dict(S.FULL, amenities=S.FULL["amenities"] + [S.CUSTOM_AMENITY]))
    b = S.listing("Monarchy Sky", desc=S.DESC_B, highlights=S.HL_B, price=14_000_000, **S.FULL)
    return a, b


def _send(ids, lang, **kw):
    """Send through the shared bot/web path. Returns (token, seconds, threads started by the send)."""
    import threading
    import time as _t
    from db import send_rules
    before = set(threading.enumerate())
    t0 = _t.perf_counter()
    res = send_rules.prepare_send(S.BROKER, list(ids), None, lang=lang, **kw)
    took = _t.perf_counter() - t0
    assert res.get("ok") and res.get("token"), res
    return res["token"], took, [t for t in threading.enumerate() if t not in before]


def _drain(threads=()):
    """Run the background queue to the end: threads started by the send plus any listing refresh."""
    import threading
    pending = list(threads) + [t for t in threading.enumerate()
                               if t.name == "listing-translation" and t is not threading.current_thread()]
    for t in pending:
        t.join(timeout=30)
        assert not t.is_alive(), f"background thread {t.name} did not finish"


def _render_quiet(monkeypatch, token, lang=None):
    """Render without starting the on-open background refresh (it would call the fake later,
    from another thread, and blur the per-send call count)."""
    from ai import translate
    with monkeypatch.context() as m:
        m.setattr(translate, "schedule_listing_translation", lambda *a, **k: False)
        return S.get(token, lang)


def _fake(monkeypatch, fail=False, delay=0.0):
    from ai import translate
    fake = FakeAI(fail=fail, delay=delay)
    monkeypatch.setattr(translate, "_anthropic", fake)
    return fake


@pytest.mark.parametrize("lang", S.FOREIGN)
def test_d2_send_returns_now_and_starts_translation(h, monkeypatch, lang):
    a, b = _two(h)
    fake = _fake(monkeypatch, delay=SLOW_AI)
    token, took, started = _send([a, b], lang)
    assert took < SEND_BUDGET, f"send waited for the AI: {took:.2f}s"
    _drain(started)                               # queue run to the end BEFORE the first open
    counts = {p: fake.count(p, lang) for p in PIECES}
    assert counts == {p: 1 for p in PIECES}, f"AI calls per piece started at send: {counts}"
    assert {lg for _, lg in fake.calls} == {lang}
    assert any(S.HL_A[0] in t and S.CUSTOM_AMENITY in t for t, _ in fake.calls), \
        "custom amenity not translated in the same AI call as the highlights (owner 08/11)"
    _, html = _render_quiet(monkeypatch, token)   # first open, the link's own language
    text = " | ".join(s for _, s in S.tenant_strings(html))
    for p in PIECES:
        assert FakeAI.expect(p, lang) in text, f"stored translation of {p!r} not shown"
        assert p not in text, f"original {p!r} still shown"
    assert S.leaks(lang, html, allow_broker_text=False) == []


def test_d2_open_before_translation_done_shows_original_with_note(h, monkeypatch):
    """Owner 08/11: a tenant who opens before the AI finishes sees Vietnamese + the note; after the
    queue finishes, opening again shows the translation."""
    from db import translations
    a, b = _two(h)
    fake = _fake(monkeypatch, delay=SLOW_AI)
    token, took, started = _send([a, b], "ko")
    assert took < SEND_BUDGET
    _, early = _render_quiet(monkeypatch, token)
    early_text = " | ".join(s for _, s in S.tenant_strings(early))
    assert S.DESC_A in early_text and translations.FALLBACK_LABELS["ko"] in early_text
    _drain(started)
    _, late = _render_quiet(monkeypatch, token)
    late_text = " | ".join(s for _, s in S.tenant_strings(late))
    assert FakeAI.expect(S.DESC_A, "ko") in late_text and S.DESC_A not in late_text
    assert fake.count(S.DESC_A, "ko") == 1


def test_d2_next_link_reuses_storage_not_ai(h, monkeypatch):
    from ai import translate
    a, b = _two(h)
    fake = _fake(monkeypatch)
    _, _, started = _send([a, b], "ko")
    _drain(started)
    first = len(fake.calls)
    assert first >= 1, "no AI call started when the ko link was sent"
    translate.clear_cache()                        # as after a restart: only stored rows remain
    token, _, started = _send([a, b], "ko")
    _drain(started)
    S.get(token, None)                             # opening the link must not translate again
    _drain()
    assert len(fake.calls) == first, fake.calls[first:]


def test_d2_failed_translation_is_not_stored(h, monkeypatch):
    from ai import translate
    from db import translations
    a, b = _two(h)
    fake = _fake(monkeypatch, fail=True)
    token, _, started = _send([a, b], "ko")
    _drain(started)
    assert translations.get_translation(a, "ko") is None
    _, html = _render_quiet(monkeypatch, token)
    text = " | ".join(s for _, s in S.tenant_strings(html))
    assert S.DESC_A in text and translations.FALLBACK_LABELS["ko"] in text  # original + note (30/10)
    # RUIFIX12 S1 (Khanh popup 11/11): untranslated highlights are hidden on a foreign page, never shown in Vietnamese.
    assert not [x for x in S.HL_A if x in text], "Vietnamese highlights leaked onto the ko page"
    # RUIFIX15 item 1 (Khanh popup 11/11, extends S1): an untranslated broker-typed amenity is hidden too.
    assert S.CUSTOM_AMENITY not in text, "an untranslated broker-typed amenity leaked onto the ko page"
    fake.fail = False
    before = len(fake.calls)
    translate.clear_cache()                        # the 30/10 one-hour retry pause lives in memory
    _, _, started = _send([a, b], "ko")
    _drain(started)
    retry = FakeAI()
    retry.calls = fake.calls[before:]
    assert {p: retry.count(p, "ko") for p in PIECES} == {p: 1 for p in PIECES}, \
        "nothing was stored after the failure, so the next send must translate again"


def test_d2_resend_old_link_in_new_language_translates(h, monkeypatch):
    a, b = _two(h)
    fake = _fake(monkeypatch)
    token, _, started = _send([a, b], "vi")
    _drain(started)
    assert fake.calls == []
    again, took, started = _send([a, b], "ru", existing_token=token)
    assert again == token, "precondition: the same page is reused"
    assert took < SEND_BUDGET
    _drain(started)
    assert {p: fake.count(p, "ru") for p in PIECES} == {p: 1 for p in PIECES}


def test_d2_vi_link_never_calls_ai(h, monkeypatch):
    a, b = _two(h)
    fake = _fake(monkeypatch)
    token, _, started = _send([a, b], "vi")
    _drain(started)
    S.get(token, None)
    S.get(token, "vi")
    _drain()
    assert fake.calls == []


def test_d2_unconfirmed_description_never_reaches_ai(h, monkeypatch):
    """DESCSRC (08/11): only a broker-confirmed description is public, so only it is translated."""
    secret = "Mô tả chưa xác nhận, đừng gửi."
    c = S.listing("Hidden Desc", desc=secret, highlights=[], confirmed=False)
    fake = _fake(monkeypatch)
    token, _, started = _send([c], "en")
    _drain(started)
    _, html = S.get(token, None)
    _drain()
    assert not any(secret in t for t, _ in fake.calls)
    assert secret not in html
