"""ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail anything here.

PRICEMSG (Khanh 11/11, popup "Gộp trả lời giá thành 1 tin"). Bấm lưu khi tin thiếu giá -> bot hỏi giá
-> môi giới gõ "13tr". Đo trên main 7e5c501: bot gửi HAI tin mới
  "Ok, đã nhận giá 13tr/tháng ✓"  rồi  "Căn còn thiếu: thời hạn thuê tối thiểu, ..." + nút Mở form bổ sung.
Giá là trường thiếu duy nhất cũng ra 2 tin ('Ok, đã nhận giá ✓' + 'Đã lưu ✅').
Phải còn MỘT tin: câu nhận giá và phần còn thiếu (kèm nút) chung một tin. Kiểm ý, không kiểm nguyên câu.
"""
from cf_harness import bot_after, scenario


def _new_msgs(res):
    """Tin MỚI bot gửi sau khi môi giới gõ giá (sửa tin cũ không tính)."""
    return [e for e in bot_after(res, res["state"]["mark"]) if e["kind"] != "edit"]


def _listing(res):
    rows = res["state"]["listings"]
    assert len(rows) == 1, f"mong một căn, có {len(rows)}"
    return rows[0]


def test_a3_price_then_defaults_then_missing_fields():
    """Sửa theo quyết định (Khanh 12/12, PRICEFIRST «Hỏi giá trước 4 điều khoản» + DEFAULTS1 L1):
    môi giới mới, tin thiếu giá và thiếu điều khoản.
    - Bước gõ giá (ý «một câu trả lời giá» của PRICEMSG chỉ áp ở bước này): giờ là đúng 2 tin,
      «Ok, đã nhận giá 13tr/tháng ✓» rồi câu «Bước 1/4», vì 4 điều khoản mặc định hỏi trước phần thiếu.
    - Chọn «Không dùng mặc định»: bot đi đường lưu chuẩn của DEFAULTS1 (L3/L4, như mọi lần lưu có trường
      thiếu), gửi đúng 2 tin theo thứ tự: «Ok anh, em lưu nháp rồi nhé. Còn thiếu chút thông tin:» rồi
      «Căn còn thiếu: …» kèm nút «Mở form bổ sung». Không lặp «Bước 1/4», không ra tin trợ giúp, giá giữ 13tr.
    Hai câu này không có hằng trong code (viết thẳng trong intake/feat_intake.py: _finalize_after_confirm
    và _ask_missing); nhãn trường lấy từ db.listing_rules.listing_field_label, như code dựng câu."""
    import bot
    import db.listing_rules as listing_rules
    res = scenario("a3_save_then_price")
    mark, mark2 = res["state"]["mark"], res["state"]["mark2"]
    after_price = [e for e in res["events"][mark:mark2] if e["d"] == "bot" and e["kind"] == "msg"]
    texts = [m["text"] for m in after_price]
    assert len(after_price) == 2, f"gõ giá xong bot gửi {len(after_price)} tin: {[t[:60] for t in texts]}"
    assert texts[0] == "Ok, đã nhận giá 13tr/tháng ✓", f"tin đầu không phải câu nhận giá: {texts[0]!r}"
    assert "Bước 1/4" in texts[1], f"sau câu nhận giá phải là câu Bước 1/4: {texts[1]!r}"

    msgs = _new_msgs({**res, "state": {**res["state"], "mark": mark2}})
    got = [m["text"] for m in msgs]
    missing = ", ".join(listing_rules.listing_field_label(f).lower()
                        for f in ("min_lease_months", "deposit_months", "pet_policy"))
    assert got == ["Ok anh, em lưu nháp rồi nhé. Còn thiếu chút thông tin:",
                   f"Căn còn thiếu: {missing}."], f"trả lời 4 điều khoản xong bot gửi: {got}"
    assert msgs[1].get("rows") == [["Mở form bổ sung"]], f"mất nút mở form bổ sung: {msgs[1].get('rows')}"

    every = [e["text"] for e in bot_after(res, mark)]
    assert sum("Bước 1/4" in t for t in every) == 1, f"câu Bước 1/4 lặp lại: {every}"
    help_head = bot.HELP_TEXT.split("\n")[0]
    assert not any(help_head in t for t in every), f"ra tin trợ giúp: {every}"
    assert _listing(res)["price_vnd"] == 13_000_000


def test_a3_guard_price_saved_and_still_draft():
    row = _listing(scenario("a3_save_then_price"))
    assert row["price_vnd"] == 13_000_000
    assert row["status"] == "draft", f"còn thiếu trường mà đã thành {row['status']}"


def test_a3_only_price_missing_saves_in_one_message():
    """Giá là trường thiếu duy nhất: đo trên main ra 2 tin ('Ok, đã nhận giá ✓' rồi 'Đã lưu ✅')
    vì chỉ câu bắt đầu bằng 'Đã lưu' mới được gộp. Phải một tin, căn được lưu, có giá."""
    res = scenario("a3_only_price_missing")
    row = _listing(res)
    assert row["price_vnd"] == 13_000_000
    assert row["status"] != "draft", f"đủ trường mà vẫn {row['status']}"
    msgs = _new_msgs(res)
    assert len(msgs) == 1, f"gõ giá xong bot gửi {len(msgs)} tin: {[m['text'][:60] for m in msgs]}"
    assert "13tr" in msgs[0]["text"]
