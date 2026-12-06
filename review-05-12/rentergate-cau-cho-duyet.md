# RENTERGATE 05/12 — câu gửi khách (Khanh đã duyệt nguyên văn 05/12 qua popup)

Nguồn duy nhất: `renter/renter_text.py` → `rentergate_text(lang)` (dict `_RENTERGATE`).
Dùng ở 3 chỗ: bot khách trả lời tin/`/start` bị chặn; khung cảnh báo khi bấm nút; mini app khách trả 403 (`error_vi` / `error_en`).
Chọn ngôn ngữ: theo cài đặt ngôn ngữ Telegram của khách (`vi…` → Việt, mọi thứ khác → Anh). Khách ru / zh / ko đọc bản Anh.
Không hứa ngày mở, không xin số điện thoại. Bot trả lời mỗi lần gõ `/start`; tin khác tối đa 1 lần mỗi 60 giây.

## Câu gửi khách (ĐÃ DUYỆT)

| | Câu |
|---|---|
| Việt | TrueNest đang thử nghiệm và sắp mở cho người đi thuê. Nếu môi giới đã gửi bạn link, bạn mở link đó nhé. |
| Anh | TrueNest is in a trial and will open to renters soon. If an agent sent you a link, just open that link. |

## Chữ trong Quản trị (chỉ admin thấy, nhóm «Khách thuê»)

| Khoá | Nhãn | Giải thích |
|---|---|---|
| `RENTERGATE_MODE` (số 1–3, mặc định 1) | Khách thuê được dùng bot khách | 1 = chỉ khách đến qua link môi giới gửi; 2 = thêm thành viên nhóm Telegram khách thử nghiệm; 3 = mở cho mọi khách. Quản trị và tài khoản thử luôn dùng được. Trang /s/ và /m/ không bị chặn. |
| `RENTERGATE_CHAT_ID` (chữ, mặc định trống) | Mã nhóm khách thử nghiệm | Mã nhóm Telegram (số âm, ví dụ -100…) dùng ở chế độ 2. Bot khách phải ở trong nhóm. |

## Ai luôn qua
Admin (`ADMIN_TELEGRAM_ID`) và mọi tài khoản trong `UNLIMITED_TELEGRAM_IDS` (đọc qua `db.gate.is_unlimited`), ở cả 3 chế độ,
ở mọi lối vào phía khách. Hàm miễn duy nhất: `core/renter_gate.py::exempt`; không có số tài khoản nào viết cứng trong code.

## Quyết định Khanh 05/12
1. Câu trên duyệt nguyên văn.
2. Khách từ trang `/kho` (nút «Xin xem» → bot khách `k_…`, mã chỉ tới một căn kho còn sống) tính là đến qua link môi giới: cho qua ở chế độ 1 và nhớ lâu dài.
3. Không làm màn riêng cho lỗi 403 ở mini app khách.

## Lượt 2 (05/12) — câu mới CHỜ KHANH DUYỆT

Câu gửi khách không đổi (bản đã duyệt ở trên). Đổi cách gửi: tối đa 1 lần mỗi 60 giây cho mọi tin, kể cả `/start`; nút bấm trong 60 giây đó chỉ tắt vòng quay, không hiện lại câu.

Mini app khách: lỗi 403 `renter_closed` ở mọi màn khách mở màn «TrueNest» (`/v3/me/closed`) hiện đúng câu đã duyệt (Việt nếu ngôn ngữ app là Việt, còn lại Anh). Không có chữ mới.

| Chỗ | Câu (chỉ tiếng Việt, admin/ops đọc) |
|---|---|
| Quản trị, giải thích `RENTERGATE_MODE` (sửa) | 1 = chỉ khách đến qua link môi giới gửi; 2 = thêm thành viên nhóm Telegram khách thử nghiệm; 3 = mở cho mọi khách. Quản trị và tài khoản thử luôn dùng được. Trang /s/, /m/ và /kho không bị chặn. |
| Quản trị, lỗi khi lưu (chế độ 2 mà mã nhóm trống/không phải số âm, hoặc mã nhóm sai dạng) | Chế độ 2 cần mã nhóm khách thử nghiệm là số âm (ví dụ -100…). Đặt «Mã nhóm khách thử nghiệm» trước rồi chọn chế độ 2. |
| Bot ops, một lần mỗi tiến trình khi chế độ 2 mà mã nhóm trống/sai | Cổng khách thuê đang ở chế độ 2 nhưng mã nhóm khách thử nghiệm trống hoặc sai, nên mọi khách không qua link môi giới đều bị chặn. Vào Quản trị › Khách thuê để đặt mã nhóm (số âm) hoặc đổi chế độ. |

Nguồn: lỗi lưu ở `db/settings.py::RENTERGATE_GROUP_TEXT_VI`; câu ops ở `renter/renter_text.py::RENTERGATE_OPS_NO_GROUP`.
Mục landing (Ember, /kho) đã bỏ theo đề bài sửa: landing không có link /kho và không có nút mở bot khách.