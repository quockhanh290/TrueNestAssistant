# Cài đặt › Kết nối Zalo / WhatsApp — ảnh chụp từ code thật (27/11/2026)

Khung 390×844, bộ màu `cl`, sáng (`-sang`) và tối (`-toi`). Chụp bằng `test_shoot.py` (máy chủ thật, DB tạm, môi giới bịa):
`python -m pytest ui/v3-settings-bridges-2026-11-27/test_shoot.py -q -p no:cacheprovider` (~35 giây).

| Ảnh | Màn | Câu hỏi chính | Thấy ở khung đầu? |
|---|---|---|---|
| 00 | Cài đặt, khung đầu (chọn bộ màu) | Đang dùng bộ màu nào | CÓ: «Kem cam / Kem mực / Olive / Xanh khói» (bỏ chữ Claude, Khanh 27/11) |
| 01 | Cài đặt, nhóm Thiết lập (đã cuộn) | Đã kết nối Zalo/WhatsApp chưa | CÓ: dòng «Kết nối Zalo / WhatsApp», dòng phụ «Zalo đã kết nối · WhatsApp chưa kết nối» |
| 02 | `/settings/bridges` chưa kết nối | Kết nối thế nào | CÓ: hai thẻ, mỗi thẻ nút «Lấy mã kết nối» |
| 03 | Đang hiện mã Zalo | Mã là gì, gửi đâu | CÓ: mã lớn + Sao chép + 3 bước + hạn 15 phút |
| 04 | Zalo đã kết nối | Kết nối với tài khoản nào, lúc nào | CÓ: id che bớt + tên + giờ kết nối, nút Huỷ kết nối |
| 05 | Hỏi lại khi Huỷ kết nối | Huỷ thì mất gì | CÓ. Hộp này do Telegram vẽ (showConfirm); trong ảnh là lớp phủ giả để thấy câu chữ |
| 06 | Cả hai đã kết nối | | CÓ: WhatsApp hiện số che giữa `+84 90•••555` |
| 07 | WhatsApp chưa bật cầu (không có WA_PHONE_NUMBER_ID) | Sao không lấy mã được | CÓ: «Chưa bật», không có nút lấy mã |
| 08–10 | Đang tải · lỗi mạng (Thử lại) · hết phiên 401 (mở lại từ bot) | | sáng |

Rỗng: máy chủ luôn trả hai kênh, nên «rỗng» của người dùng là ảnh 02 (chưa kết nối); trạng thái máy chủ trả rỗng có test (`tests/test_v3_bridges_27_11.py`).
Chạm từ trang chính: 2 (Trang chính › Cài đặt › Kết nối Zalo / WhatsApp).

Ảnh chụp lại 27/11 sau khi Khanh sửa chữ: «Nối» → «Kết nối»; bỏ «Claude» khỏi tên bộ màu.
