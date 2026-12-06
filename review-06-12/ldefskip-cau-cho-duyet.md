# LDEFSKIP 06/12: câu chờ Khanh duyệt (lời mời đặt mặc định)

Trạng thái: chờ Khanh duyệt sáng (đêm 06/12 dùng luôn bản đề xuất này). Code đã dùng đúng các câu "mới" dưới đây để Khanh xem trên bot / ảnh.
`{trường}` là tên trường: Cọc, Thuê tối thiểu, Thú cưng, Ngày trống.
Nguồn trong code: `COPY` ở `db/listing_defaults.py` (bot hiện chỉ dùng bản vi; bản en để sẵn).

| Chỗ | Câu cũ | Câu mới (vi) | Câu mới (en) |
|---|---|---|---|
| Nút 1 | Dùng làm mặc định | giữ nguyên | Use as default |
| Nút 2 | Không | giữ nguyên | No |
| Nút 3 (mới) | (không có) | Không hỏi nữa | Don't ask again |
| Bấm «Không» | Ok, em vẫn hỏi như cũ. Muốn đặt mặc định lúc nào cũng được bằng /macdinh. | Ok, em vẫn hỏi «{trường}» như cũ. Muốn đặt mặc định lúc nào cũng được bằng /macdinh. | Ok, I'll keep asking about "{field}". You can set a default any time with /macdinh. |
| Bấm «Không hỏi nữa» (mới) | (không có) | Ok, em không mời đặt mặc định nữa. Muốn đặt lúc nào cũng được bằng /macdinh. | Ok, I won't offer defaults any more. You can set one any time with /macdinh. |

Hành vi nút 3: tắt mọi lời mời còn lại (hàng chờ + trường chưa mời + lời mời từ form mini app), lưu theo môi giới,
không tự bật lại. /macdinh vẫn đặt được. Trên Zalo/WhatsApp ba nút thành lựa chọn gõ số 1/2/3.
