# Trợ giúp gom lệnh bot (v3 `/help`) — ảnh chụp từ code thật (28/11/2026)

Khung 390×844, bộ màu `cl`, sáng (`-sang`) và tối (`-toi`). Chụp bằng `test_shoot.py` (máy chủ thật, DB tạm, môi giới bịa):
`python -m pytest ui/v3-help-2026-11-28/test_shoot.py -q -p no:cacheprovider`. Ảnh PNG không vào git (`.gitignore`).

| Ảnh | Màn | Câu hỏi chính | Thấy ở khung đầu? |
|---|---|---|---|
| 01 | Cài đặt, nhóm Thiết lập (đã cuộn) | Trợ giúp ở đâu | CÓ: dòng «Trợ giúp» có icon và `›` |
| 02 | `/help` khung đầu | Bot làm được gì, lệnh nào | CÓ: Bốn việc thường làm, đầu nhóm lệnh đầu tiên |
| 03 | Cuộn tới Đăng căn / Khách và lịch xem | Lệnh nào làm việc này | CÓ: lệnh mono, một câu giải thích, cột phải ghi nơi gõ |
| 04 | Cuộn tới Liên kết Zalo / WhatsApp | Liên kết thế nào | CÓ: /linkzalo, /linkwhatsapp, mã ZN-/WA-, /unlink…, HUY LINK |
| 05 | Cuộn tới Gõ trong Zalo / WhatsApp + Tài khoản | Gõ gì trong Zalo/WA | CÓ: LUU, BO, /huy, trả lời bằng số |
| 06 | Chạm một dòng | Chép được chưa | CÓ: báo «Đã chép /clients» |
| 07–09 | Khối lệnh: đang tải · lỗi mạng (Thử lại) · hết phiên 401 | | sáng; phần Bốn việc thường làm vẫn hiện |

Rỗng: máy chủ luôn trả bảng lệnh; trạng thái rỗng có test (`tests/test_v3_help_28_11.py`).
Chạm từ trang chính: 2 (Trang chính › Cài đặt › Trợ giúp). Trong bot: /help › nút «📖 Tất cả lệnh» mở thẳng trang.
Không có nút đáy (trang tra cứu).
