# GROUPGATE — câu chữ chờ Khanh duyệt (lượt 2, 05/12)

Nguồn duy nhất trong code: `account/groupgate_text.py` (bảng TEXTS). Trang landing là HTML tĩnh nên chép lại đúng các câu
LANDING_* và JOIN_BUTTON; test giữ hai nơi giống nhau. Câu nào cũng không chứa link và không chứa từ xưng hô:
link mời luôn nằm trên nút «Tham gia nhóm thử nghiệm». Chưa nhập link mời thì không có nút, dùng câu «…NO_LINK».

## Bot môi giới, mini app, landing

| Khoá | Ở đâu | Tiếng Việt | English |
|---|---|---|---|
| BOT_REFUSE | Bot: tin, lệnh, ảnh, tin chuyển tiếp ở chat riêng; bài trong nhóm MG (nhắn riêng); cầu Zalo/WA (trả về Telegram). Tối đa 1 lần / 10 phút, kèm nút | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm ạ. | TrueNest is open only to agents in the test group for now. |
| BOT_REFUSE_NO_LINK | Như trên, chưa nhập link (không có nút) | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Liên hệ TrueNest để xin vào nhóm ạ. | TrueNest is open only to agents in the test group for now. Contact TrueNest to join. |
| JOIN_BUTTON | Nút inline của bot, nút đáy mini app, nút của khối đáy landing | Tham gia nhóm thử nghiệm | Join the test group |
| CALLBACK_REFUSE | Bấm nút trong bot (hộp thông báo) | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. | TrueNest is open only to agents in the test group. |
| INLINE_BUTTON | Gõ @bot ở chat khác (≤64 ký tự) | Chỉ môi giới trong nhóm thử nghiệm dùng được | Only agents in the test group can use this |
| APP_TITLE | Mini app, tiêu đề màn /groupgate | TrueNest đang mở thử | TrueNest is in a closed test |
| APP_REFUSE | Mini app, một dòng dưới tiêu đề | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. | TrueNest is open only to agents in the test group for now. |
| APP_REFUSE_NO_LINK | Mini app, chưa nhập link (không có nút) | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Liên hệ TrueNest để xin vào nhóm. | TrueNest is open only to agents in the test group for now. Contact TrueNest to join. |
| LANDING_TEXT | Landing: khối đáy (trang chủ, Hỏi đáp, Điều khoản) | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. | TrueNest is open only to agents in the test group for now. |
| LANDING_NO_LINK | Landing: khối đáy, khi máy chủ chưa trả link (cũng là bản tĩnh lúc chưa tải xong) | Liên hệ TrueNest để xin vào nhóm. | Contact TrueNest to join. |

Landing khi công tắc bật: 9 nút «Chat với Daisy» (trang chủ 4, Hỏi đáp 3, Điều khoản 2) cuộn xuống khối đáy, không mở bot.
Khi công tắc tắt: 9 nút mở bot như cũ, khối đáy ẩn.

## Quản trị và bot ops (chỉ Khanh thấy)

| Khoá | Tiếng Việt |
|---|---|
| SET_ENABLED_LABEL / HELP | «Chỉ môi giới trong nhóm thử nghiệm» — Bật: chỉ thành viên nhóm Telegram thử nghiệm (mã nhóm bên dưới) dùng được bot môi giới và mini app. Bật mà chưa nhập mã nhóm thì chặn mọi môi giới. Admin và tài khoản thử luôn dùng được. Khách thuê không bị ảnh hưởng. |
| SET_CHAT_LABEL / HELP | «Mã nhóm thử nghiệm» — Mã chat của nhóm Telegram (số âm, thường bắt đầu bằng -100). Bot môi giới phải là quản trị viên nhóm. |
| SET_LINK_LABEL / HELP | «Link mời nhóm thử nghiệm» — Tuỳ chọn. Link t.me gửi kèm câu báo cho môi giới chưa ở trong nhóm. |
| OPS_NO_GROUP | GROUPGATE: công tắc «Chỉ môi giới trong nhóm thử nghiệm» đang bật nhưng chưa nhập mã nhóm, nên mọi môi giới (trừ admin và tài khoản thử) đang bị chặn. Vào Quản trị › Môi giới để nhập mã nhóm, hoặc tắt công tắc. |
