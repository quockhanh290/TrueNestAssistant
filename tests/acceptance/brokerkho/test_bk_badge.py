"""BROKER-KHO spec 5.5: the trust line «✓ Đã xác minh · N căn đã cho thuê». Only deals.source = 'truenest' count;
a missing part is hidden; no part = no line. Phone verified through Telegram's share-contact button."""
import re

from brokerkho_harness import COPY, P, PHONES, Q, app, bp, open_page, world  # noqa: F401


def _trust(raw):
    """Spec 5.5 đặt theo mẫu 34 (MAVALEFT 10/12): dấu tích cạnh tên (trong <h1>) + «N căn đã cho thuê» trong dòng số liệu.
    Trả «Đã xác minh · N căn đã cho thuê» ghép từ hai vế có mặt; None khi không vế nào."""
    h1 = re.search(r'<h1 class="v3-h1 mf-name">(.*?)</h1>', raw, re.S)
    stats = re.search(r'<p class="mf-stats">(.*?)</p>', raw, re.S)
    tick = re.search(r'<span class="mf-tick" data-verified[^>]*aria-label="([^"]*)"', h1.group(1)) if h1 else None
    rented = re.search(r'<span data-rented>([^<]*)</span>', stats.group(1)) if stats else None
    parts = [m.group(1) for m in (tick, rented) if m]
    return " · ".join(parts) if parts else None


def test_rented_counts_only_truenest_deals(app):
    w = app.world
    w.add("L1", P)
    for i in range(3):
        w.deal(f"dt{i}", P, "truenest")
    w.deal("do1", P, "own")
    w.deal("dn1", P, None)
    w.deal("dq1", Q, "truenest")       # another broker's deal never counts here
    slug = open_page(app, P)
    status, data, _raw, _ = app.page_settings(P)
    assert data.get("rented_n") == 3, f"chỉ đếm deal nguồn TrueNest của chính MG (Khanh 03/12), nhận {data.get('rented_n')}"
    raw = app.m(slug)[2]
    assert _trust(raw) == "3 căn đã cho thuê", f"chưa xác minh: chỉ vế sau (K4), nhận {_trust(raw)!r}"


def test_verified_and_rented_join_with_a_dot(app):
    w = app.world
    w.add("L1", P)
    w.deal("dt1", P, "truenest")
    slug = open_page(app, P)
    assert bp().verify_phone(P, P, PHONES[P]) == "ok"
    text = _trust(app.m(slug)[2])
    assert text and re.fullmatch(r"✓?\s*Đã xác minh · 1 căn đã cho thuê", text), text


def test_verified_only(app):
    app.world.add("L1", P)
    app.world.deal("do1", P, "own")
    slug = open_page(app, P)
    bp().verify_phone(P, P, "+84 901 234 567")      # same number written another way
    text = _trust(app.m(slug)[2])
    assert text and re.fullmatch(r"✓?\s*Đã xác minh", text), f"0 deal TrueNest: ẩn vế sau, nhận {text!r}"


def test_no_part_no_line(app):
    app.world.add("L1", P)
    app.world.deal("do1", P, "own")
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert "data-verified" not in raw and "data-rented" not in raw, "không vế nào thì ẩn cả hai vế (README mục 1.2)"
    assert "Đã xác minh" not in raw


def test_verify_phone_checks_the_sender_and_the_profile_number(app):
    verify = bp().verify_phone
    assert verify(P, Q, PHONES[P]) == "not_own", "contact.user_id khác người gửi: không nhận (README mục 2)"
    assert verify(P, P, PHONES[Q]) == "mismatch", "số Telegram khác số hồ sơ: lỗi C36"
    assert bp().phone_mismatch_text("vi") == COPY["C36"]
    assert verify(P, P, PHONES[P]) == "ok"
    _s, data, _r, _ = app.page_settings(P)
    assert data.get("verified") is True


def test_changing_the_profile_phone_drops_the_verified_mark(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert bp().verify_phone(P, P, PHONES[P]) == "ok"
    app.world.exec("UPDATE brokers SET phone='0999888777' WHERE user_id=?", (P,))
    _s, data, _r, _ = app.page_settings(P)
    assert data.get("verified") is False, "xác minh gắn với số đã kiểm; đổi số hồ sơ thì hết xác minh (spec 5.5)"
    assert "data-verified" not in app.m(slug)[2]
