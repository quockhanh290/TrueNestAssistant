"""ENALL3 12/12 (Khanh duyệt trước câu en): phần tiếng Anh còn thiếu của bot môi giới.

- reminders/feat_notify.py, broker_clients/feat_clients.py (khách hợp căn, xoá khách) và chữ db/ gửi môi giới: cặp mới ở
  core/bot_text_en_intake.py (mục ENALL3), quét ở tests/test_enall2_12_12.py (DB_FILES).
- Chữ Việt sinh lúc chạy (thứ, buổi, «3 ngày trước», trạng thái, nhãn trường) dịch ở lớp chung: bot_text_en._residual.
- Nhãn gói Premium mang giá: giá giữ nguyên ({gia} một từ, không phải đại từ).
- Nhãn bot theo mini app: «Cần xem» = To review, «Liên môi giới» = Agent network.
"""
import re

import pytest

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)


def en(text):
    from core import bot_text_en
    return bot_text_en.to_en(text)


@pytest.mark.parametrize("price", ["149.000", "1.290.000", "99.000"])
def test_premium_labels_keep_the_price(price):
    assert en(f"<b>Premium 💎 — {price} ₫/tháng</b>") == f"<b>Premium 💎 — {price} ₫/month</b>"
    assert en(f"<b>Premium 💎 — {price} ₫/tháng</b> ✅ <i>(đang dùng)</i>") == \
        f"<b>Premium 💎 — {price} ₫/month</b> ✅ <i>(current plan)</i>"
    assert en(f"💎 Đăng ký Premium ({price} ₫)") == f"💎 Get Premium ({price} ₫)"


def test_premium_plan_card_has_no_vietnamese_left():
    from db import brokers
    for card in brokers.plan_cards():
        for item in card["benefits_vi"]:
            out = en("• " + item)
            assert not VI.search(out), out


@pytest.mark.parametrize("vi, want", [
    ("Yêu cầu nạp này không còn nữa.", "This top-up request no longer exists."),
    ("Deal này không còn nữa.", "This deal no longer exists."),
    ("Bill này đã thay đổi.", "This bill has changed."),
    ("Bill này đã xử lý rồi.", "This bill has already been handled."),
    ("Deal này đã xác nhận thanh toán rồi.", "This deal is already confirmed as paid."),
    ("Deal này đã xác nhận thanh toán rồi, không từ chối được.",
     "This deal is already confirmed as paid, so it can't be rejected."),
])
def test_admin_bill_toasts(vi, want):
    assert en(vi) == want


def test_admin_billing_texts_are_the_ones_translated():
    from account import admin_billing
    import inspect
    src = inspect.getsource(admin_billing)
    for vi in ("Yêu cầu nạp này không còn nữa.", "Deal này không còn nữa.", "Bill này đã thay đổi.",
               "Bill này đã xử lý rồi.", "Deal này đã xác nhận thanh toán rồi, không từ chối được."):
        assert vi in src, vi


@pytest.mark.parametrize("vi, want", [
    ("📅 Muốn xem: Thứ 7, 13/12 · buổi chiều (từ 14:00)", "📅 Wants to view: Saturday, 13/12 · afternoon (from 14:00)"),
    ("📅 Buổi Chủ nhật, 14/12 lúc 09:30", "📅 Viewing Sunday, 14/12 at 09:30"),
    ("📅 Buổi Thứ 2, 15/12 lúc 10:00 còn 2 căn:", "📅 Viewing Monday, 15/12 at 10:00, 2 listings left:"),
    ("📌 Trạng thái tin: đang trống", "📌 Listing status: available"),
    ("👤 Mai · Trang cá nhân", "👤 Mai · My page"),
    ("Vượt ngân sách khoảng 1.5tr", "About 1.5M over budget"),
])
def test_runtime_vietnamese_inside_english_lines(vi, want):
    assert en(vi) == want


@pytest.mark.parametrize("vi, want", [
    ("3 ngày trước", "3 days ago"), ("1 ngày trước", "1 day ago"), ("5 giờ trước", "5 hours ago"),
    ("buổi tối", "evening"), ("Thứ 6, 12/12", "Friday, 12/12"),
])
def test_residual_pieces(vi, want):
    from core import bot_text_en
    assert bot_text_en._residual(vi) == want


def test_residual_leaves_names_and_typed_text():
    from core import bot_text_en
    assert bot_text_en._residual("Nguyễn Văn Á") == "Nguyễn Văn Á"
    assert bot_text_en._residual("12 Hà Bổng, Sơn Trà") == "12 Hà Bổng, Sơn Trà"


def test_quality_drop_missing_labels_in_english():
    labels = ["Giá điện", "Tiền cọc", "Số phòng tắm"]          # missing-field labels of db.listing_rules
    tips = "\n".join("• " + x for x in labels)
    out = en(f"📉 Tin <b>Sunrise 2PN</b> của anh đang có điểm 40đ (trước 60đ)\n\n💡 Bổ sung để tăng điểm:\n{tips}\n\n"
             "Tin điểm cao dễ được khách chọn hơn!")
    assert out.startswith("📉 Your listing <b>Sunrise 2PN</b> now scores 40 pts (was 60 pts)")
    assert not VI.search(out), out


def test_notify_preferences_screen_in_english():
    import db
    lines = ["🔔 <b>Thông báo của anh:</b>", ""]
    for i, label in enumerate(db.NOTIFY_PREF_LABELS.values()):
        lines.append(f"• {label}: {'✅ Bật' if i % 2 else '❌ Tắt'}")
    out = en("\n".join(lines))
    assert out.startswith("🔔 <b>Your notifications:</b>")
    assert not VI.search(out), out
    for label in db.NOTIFY_PREF_LABELS.values():
        assert not VI.search(en(f"✅ {label}")), label
        assert not VI.search(en(f"Đã tắt thông báo <b>{label}</b>.\nBật lại bằng /thongbao nhé."))


def test_booking_messages_in_english():
    single = "\n".join(["📅 <b>Khách vừa đặt lịch xem!</b>", "", "👤 Mai",
                        "📱 0905 123 456 · Khách chọn Zalo, số hiện sau khi anh xác nhận",
                        "📅 Muốn xem: Thứ 7, 13/12 · buổi sáng (từ 09:00)", "📌 Trạng thái tin: cần xác nhận"])
    multi = "\n".join(["⏰ Khách đặt lịch xem 2 giờ trước, anh chưa trả lời", "", "👤 Mai · Trang giới thiệu căn",
                       "📅 Buổi Thứ 7, 13/12 lúc 09:00", "🏠 2 căn:", " 1. Sunrise · 8tr", " 2. Monarchy · 9tr",
                       "Khách đã thấy nút liên hệ trực tiếp với anh trên trang giới thiệu và có thể nhắn anh bất cứ lúc nào."])
    added = "\n".join(["➕ <b>Khách thêm 1 căn vào buổi đã hẹn</b>", "", "👤 Mai · Trang cá nhân",
                       "📱 Số khách đang ẩn, mọi trao đổi qua bot và trang giới thiệu",
                       "📅 Buổi Thứ 7, 13/12 lúc 09:00: giờ hẹn các căn cũ giữ nguyên", "🆕 Căn mới (<b>Chờ xác nhận</b>):",
                       " 2. Sunrise", "Anh hỏi chủ nhà căn này rồi chọn bên dưới. Xác nhận căn đầu tiên thì số khách sẽ mở cho anh."])
    for msg in (single, multi, added):
        out = en(msg)
        assert not VI.search(out), out
    for label in ("🕙 Chốt giờ và căn (mở app)", "🚫 Từ chối cả buổi", "✅ Căn 2 xem được", "🚫 Căn 2 không",
                  "🕙 Đổi giờ cả buổi", "📞 Gọi khách", "👀 Xem chi tiết", "✅ Xem được cùng buổi"):
        assert not VI.search(en(label)), label


def test_reputation_warning_with_glued_tail():
    out = en('⚠️ <b>Cảnh báo uy tín</b>\n\nTin "Sunrise" anh báo "còn trống"\nnhưng thực tế đã cho thuê.\n\n'
             'Điểm uy tín: 80 → 70 (-10đ)\n🚫 Anh đã bị hạn chế quyền đề xuất trong 7 ngày.')
    assert out.endswith("🚫 You can't propose listings for 7 days.") and not VI.search(out), out
    out = en('⚠️ <b>Cảnh báo uy tín</b>\n\nTin "Sunrise" của chị bị khách báo <b>tiện ích không đúng thực tế</b>.\n\n'
             'Điểm uy tín: — → 70 (-10đ)\nSố lần vi phạm: 3\n\n💡 Chỉ ghi những tiện ích <b>có thật</b>. '
             'Khai khống để lấy điểm sẽ bị phạt nặng.\n\n🚫 chị đã vi phạm 3 lần — bị cấm propose 7 ngày.')
    assert not VI.search(out), out


def test_stale_listings_message():
    out = en("📅 <b>6 tin của anh đã cũ (&gt;14 ngày)</b>\n\n• Sunrise (20 ngày)\n• Monarchy (31 ngày)\n• ... và 1 tin khác"
             "\n\nTin cũ khó được khách chọn. Cập nhật trạng thái nhé!")
    assert "• Sunrise (20 days)" in out and "• ... and 1 more listings" in out and not VI.search(out), out


def test_listing_clients_and_delete_client():
    assert en("Chưa có khách nào của anh phù hợp với căn này.") == "None of your clients match this listing yet."
    assert en("👥 <b>4</b> khách phù hợp với căn này:") == "👥 <b>4</b> clients match this listing:"
    assert en("1. Gửi cho Mai") == "1. Send to Mai"
    out = en("Xóa khách <b>Mai</b>? Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để chị xem lại và có thể mở lại.")
    assert out.startswith("Delete client <b>Mai</b>?") and not VI.search(out), out
    assert en("Em đã chuyển khách sang Đã hủy rồi ạ.") == "I've moved the client to Cancelled."


def test_bot_labels_follow_the_mini_app():
    from webapp.broker_text import EN
    from core import broker_lang
    assert EN["Cần xem"] == "To review" and EN["Đăng tìm liên môi giới"] == "Post to agent network"
    bot_en = " ".join(broker_lang.table().values())
    assert "Needs review" not in bot_en and "cross-agent" not in bot_en
    assert en("📣 Đăng tìm liên môi giới") == "📣 Post to agent network"
    assert en("Liên môi giới") == "Agent network"
