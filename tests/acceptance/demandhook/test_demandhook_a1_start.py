"""DEMANDHOOK lô A-1 — mã khu trong link Bắt đầu, câu số đếm ở bước cuối đăng ký.

ACCEPTANCE FILE (rule R21): written by the gate (Opus). Do not edit, rename, skip or xfail.
Spec: .coord/demandhook-2026-11-29/spec.md, lô A-1 + luật L1, L2, L6, L7, L8.

HỢP ĐỒNG GIAO DIỆN cho người code (tests gọi đúng các tên này):
  * Module mới ``db/demand_counts.py`` (import ``db.demand_counts``) — xem test_demandhook_rules.py.
  * Không thêm handler mới: test đi qua handler thật ``bot.cmd_start`` (ctx.args[0] = mã sau
    ``start=``), callback ``onboard2:pronoun:anh`` và ``onboard2:skip_phone`` / gõ SĐT, tới
    ``bot._onboard2_finish``.
  * Mã khu: ``k_<district_code>`` với ``db.listing_rules.district_code(<tên quận cũ>)``,
    ví dụ ``k_ngu_hanh_son``. Mã khu phải lưu vào DB (cột mới, migration trong db/core.py),
    vì bản tin sáng (lô A-3) đọc lại nó — xem test_demandhook_a3_morning.py.
  * Tệp số đếm: biến môi trường ``DEMAND_COUNTS_PATH``, đọc lúc gọi (không cache theo lúc import).
  * Câu mới có số (khung "7d"): "... N người đang tìm thuê có tính <quận> ..." (một quận) hoặc
    "... N người đang tìm thuê ở Đà Nẵng ..." (không mã khu), có chữ "7 ngày".
    Nút "📝 Chuyển tiếp bài ở đây" với callback_data "menu:new" (giữ hành vi nút cũ).
    Nút A-2 ("➕ Thêm Daisy vào nhóm đăng bài") chưa kiểm ở lượt này.
  * Không có số (thiếu tệp / tệp cũ hơn 3 giờ): câu + bàn phím cũ, giống từng byte.

Hand totals (fixture, khung 7d): Ngũ Hành Sơn = 50 + 30 + 20 + 17 = 117 (ô có tính NHS, ô
"NHS + Sơn Trà" chỉ một lần); Sơn Trà = 30 + 40 = 70; toàn thành phố = people_total = 230.
"""
import datetime as dt

import db
from db.listing_rules import district_code

from dh_harness import (BotHarness, EXPECTED, NHS, ST, assert_no_zero_no_source, buttons,
                        demand_counts, kb_spec, no_counts, plain, run, write_counts)

# The current last onboarding step for a broker who chose "anh" (bot._onboard2_finish on main).
OLD_TEXT_ANH = (
    "💎 Anh biết không? Hồ sơ của anh có <b>điểm uy tín</b>.\n"
    "Điểm càng cao → càng được ưu tiên giới thiệu "
    "<b>khách hàng thật</b> sau này.\n\n"
    "Cách tăng điểm:\n"
    "✅ Điền đầy đủ thông tin tin đăng\n"
    "✅ Cập nhật tình trạng tin thường xuyên\n\n"
    "Xong! Anh gửi tin đầu tiên cho em nhé —\n"
    "cứ gửi text + ảnh như đăng group là được 📸"
)
OLD_KB = [[("📝 Gửi tin đầu tiên", "menu:new", None, None)],
          [("☰ Trang chính", "menu:back", None, None)]]


def _count_line(text, area_words):
    """The number printed right before 'người đang tìm thuê <area_words>', else None."""
    import re
    m = re.search(r"(\d+)\s+người đang tìm thuê\s+" + re.escape(area_words), plain(text))
    return int(m.group(1)) if m else None


def _finish(h, uid, args, **kw):
    out = {}

    async def go():
        out["msg"] = await h.onboard(uid, args, **kw)
    run(go())
    return out["msg"]


# 1. Có mã khu + tệp mẫu → đúng số L2, có "có tính", không số 0, không nguồn.
def test_area_code_gives_the_district_count(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    msg = _finish(h, 8601, ["k_" + district_code(NHS)])
    text = msg["text"]
    assert _count_line(text, "có tính " + NHS) == EXPECTED["7d"][NHS] == 117, plain(text)
    assert "7 ngày" in plain(text), plain(text)
    assert "điểm uy tín" not in plain(text), "old score text must be replaced when counts exist"
    assert_no_zero_no_source(text, "finish with area code")
    # never the sum of districts, never the city number for a district link
    assert "230" not in plain(text) and "187" not in plain(text), plain(text)
    fwd = [b for b in buttons(msg["markup"]) if b.text == "📝 Chuyển tiếp bài ở đây"]
    assert fwd and fwd[0].callback_data == "menu:new", kb_spec(msg["markup"])


def test_area_code_survives_the_typed_phone_path(monkeypatch, tmp_path):
    # Same rule when the broker types a phone number instead of tapping "Bỏ qua".
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    msg = _finish(h, 8602, ["k_" + district_code(ST)], phone="0905123456")
    assert _count_line(msg["text"], "có tính " + ST) == EXPECTED["7d"][ST] == 70, plain(msg["text"])
    assert_no_zero_no_source(msg["text"], "finish after typed phone")


# 2. Không mã khu → số toàn thành phố (people_total, không phải tổng các ô).
def test_no_area_code_gives_the_city_count(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    msg = _finish(h, 8603, [])
    assert _count_line(msg["text"], "ở Đà Nẵng") == EXPECTED["7d"]["city"] == 230, plain(msg["text"])
    assert_no_zero_no_source(msg["text"], "finish without area code")


# 3. Tệp cũ hơn 3 giờ, hoặc thiếu tệp → câu cũ, từng byte; bàn phím cũ.
def test_stale_file_keeps_the_old_text_byte_for_byte(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, age=dt.timedelta(hours=3, minutes=5))
    msg = _finish(h, 8604, ["k_" + district_code(NHS)])
    assert msg["text"] == OLD_TEXT_ANH, msg["text"]
    assert kb_spec(msg["markup"]) == OLD_KB, kb_spec(msg["markup"])


def test_missing_file_keeps_the_old_text_byte_for_byte(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    no_counts(tmp_path, monkeypatch)
    msg = _finish(h, 8605, ["k_" + district_code(NHS)])
    assert msg["text"] == OLD_TEXT_ANH, msg["text"]
    assert kb_spec(msg["markup"]) == OLD_KB, kb_spec(msg["markup"])


def test_unset_env_and_no_default_file_keeps_the_old_text(monkeypatch, tmp_path):
    # Windows bot / CI: DEMAND_COUNTS_PATH unset and /var/lib/radar-export absent → old text.
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    monkeypatch.delenv("DEMAND_COUNTS_PATH", raising=False)
    msg = _finish(h, 8606, [])
    assert msg["text"] == OLD_TEXT_ANH, msg["text"]


# 4. ref_<id> vẫn báo người mời như cũ (kể cả khi có tệp số đếm).
def test_referral_link_still_announces_the_inviter(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    inviter = 8610
    db.get_or_create_broker(inviter, "inviter", "Inviter")
    since = len(h.outbox)
    msg = _finish(h, 8611, [f"ref_{inviter}"])
    told = [t for t in h.texts_to(inviter, since) if "Có bạn mới tham gia" in t]
    assert len(told) == 1, h.texts_to(inviter, since)
    # a referral link carries no area code → city count
    assert _count_line(msg["text"], "ở Đà Nẵng") == 230, plain(msg["text"])


# 5. Mã lạ / sai → không lỗi, coi như không có mã khu (số toàn thành phố).
def test_unknown_codes_are_ignored_silently(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    for i, arg in enumerate(("k_khong_co_quan", "k_", "zzz", "k_ngu_hanh_son" + "x" * 80)):
        msg = _finish(h, 8620 + i, [arg])
        assert _count_line(msg["text"], "ở Đà Nẵng") == 230, (arg, plain(msg["text"]))
        assert "có tính" not in plain(msg["text"]), (arg, plain(msg["text"]))


# 6. Không có chữ Facebook hay Radar, với cả ba loại mã.
def test_no_source_named_in_any_variant(monkeypatch, tmp_path):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch)
    for i, args in enumerate(([], ["k_" + district_code(NHS)], ["k_" + district_code(ST)])):
        msg = _finish(h, 8630 + i, args)
        assert "người đang tìm thuê" in plain(msg["text"]), (args, plain(msg["text"]))
        assert_no_zero_no_source(msg["text"], str(args))
        for b in buttons(msg["markup"]):
            assert "facebook" not in b.text.lower() and "radar" not in b.text.lower(), b.text

