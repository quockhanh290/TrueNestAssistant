"""PAYSAFE (04/12/2026): every new sentence of the payment safe mode, in one place.

NHÁP — chờ Khanh duyệt nguyên văn. Sau khi duyệt chỉ sửa tệp này (mini app chép lại R5_TITLE_VI, R1_CODE_VI và
hai câu xác nhận của admin; tests/test_paysafe.py so các bản chép với tệp này).
Luật chữ (docs/research/telegram-payments-stars-deep-2026-12-04.md mục 10): khi chế độ an toàn bật, bot và mini app
chỉ nói trạng thái và quyền lợi; không giá, không cách trả, không link, không "nâng cấp", "gia hạn".
"""

# R0: old "Đăng ký Premium" / "Tôi đã chuyển khoản" buttons still sitting in chats.
R0_VI = "Mục này không còn dùng nữa ạ."

# R1: /premium and the "Xem các gói" screen.
R1_FREE_VI = "💎 {pn} đang dùng gói <b>Free</b>."
R1_PREMIUM_VI = "💎 {pn} đang dùng gói <b>Premium</b>, tới hết ngày {date}."
R1_PREMIUM_NODATE_VI = "💎 {pn} đang dùng gói <b>Premium</b>."
R1_BENEFITS_HEAD_VI = "Gói Premium có thêm:"
R1_CODE_VI = "Mã tài khoản: <code>{code}</code>"

# R2: a Free broker reaches a Premium feature.
R2_VI = "🔒 <b>{name}</b> là tính năng của gói Premium 💎."

# R5: mini app /profile/upgrade while safe mode is on.
R5_TITLE_VI = "Gói của tôi"

# Admin settings row (Quản trị › Cài đặt › Tiền & gói).
ADMIN_LABEL_VI = "Chế độ an toàn thanh toán"
ADMIN_HELP_VI = ("Bật khi Telegram nhắc về thanh toán: bot và mini app ẩn giá, chuyển khoản và nút mua gói Premium. "
                 "Trang truenest.vn/premium vẫn nhận tiền như thường.")
ADMIN_CONFIRM_ON_VI = "Bật chế độ an toàn? Bot và mini app sẽ ẩn giá và chuyển khoản của gói Premium."
ADMIN_CONFIRM_OFF_VI = "Tắt chế độ an toàn? Bot và mini app hiện lại giá và chuyển khoản như cũ."
