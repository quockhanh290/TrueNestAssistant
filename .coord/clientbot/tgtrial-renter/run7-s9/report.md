# Run7 S9 (07/11 10:33-10:35 VN = 03:33-03:35 UTC), tài khoản 9119079238, bot @Truenest_sales_bot
Công cụ: tg.py + run6/r.sh. Hiển thị giờ của tg.py là UTC (03:00:17 UTC = 10:00:17 VN).

1. Tin hỏi (#2539, ĐẠT, gửi 10:00:17 VN đúng hàng rmq:c363554e031a):
"Buổi xem lúc 09:00 07/11 với Kevin xong chưa bạn? Cho mình biết cảm nhận từng căn nhé, mỗi căn một chạm. / 🏠 Căn hộ 2PN Sơn Trà · 12 triệu"
Nút: [Ưng] [Không ưng] / [Có thể chốt] [Không xem được]
2. Bấm "Ưng" (ĐẠT): tin #2539 sửa tại chỗ: "Đã ghi: Ưng. Thêm vài điểm nếu muốn (bỏ qua cũng được):"
Nút tag: Đúng như ảnh, Sáng, Yên tĩnh, Môi giới nhiệt tình, Ồn, Mùi/ẩm, Giá chưa xứng; + [Gõ thêm ghi chú (web /v2/debrief)] [Căn tiếp ›]
3. Tin kết #2662 (ĐẠT) tự tới 27 giây sau khi bấm Ưng, TRƯỚC khi tôi bấm tag hay "Căn tiếp" (chỉ có 1 căn nên tự kết):
"Tóm tắt các căn bạn đã xem: / 👍 Ưng — Căn hộ 2PN Sơn Trà · 12 triệu"
Nút: [Xem thêm căn khác (web /v2/offers)] [Dừng ở đây (cb rb:ds)]  -> đúng 2 nút.
4. Bấm tag "Đúng như ảnh" (ĐẠT): nút đổi thành "✓ Đúng như ảnh"; DB tags=["as_photos"] (sau khi đã kết).
Không bấm "Căn tiếp", "Dừng ở đây" hay nút khác.

## DB chỉ đọc
- renter_debrief: (rr:9860e276b299, vw:6012ee70df05, broker 9119079238, tg:9bfa8e4636f0, verdict=liked, tags=["as_photos"], created 03:33:26 UTC, updated 03:35:05 UTC).
- renter_message_queue: rmq:c363554e031a notice:debrief_ask sent_at 03:00:17 UTC, attempts 0; MỚI rmq:35cdb63b0799 notice:debrief_done payload {} gửi 03:33:53 UTC (= tin tóm tắt).
- renter_notice_log: thêm (notice:debrief_done, ref rr:9860e276b299, 03:33:53 UTC); debrief_ask ref vw:6012ee70df05 đã có.
- Tin báo môi giới (@truenest_bot, #2661 lúc 03:33:28 UTC, 2 giây sau khi ghi verdict): "Khách thuê đã xem 1 căn của anh lúc 09:00 07/11: / • Căn hộ 2PN Sơn Trà — Ưng". ĐẠT. Không thấy bảng/hàng riêng cho tin này trong các bảng debrief/verdict/queue; chưa tìm bảng log phía môi giới.

## Chỗ lạ
- Tin kết đến trước khi bấm "Căn tiếp": hợp lý với 1 căn, nhưng khách vẫn còn thấy tin tag cũ với nút "Căn tiếp ›"; chưa thử bấm nó sau khi đã kết (cấm bấm ngoài nhánh Ưng).
- Tin báo môi giới (03:33:28) tới trước tin tóm tắt cho khách (03:33:53), lệch 25 giây, có thể do tick 30 giây.
- Tag chọn sau khi đã kết vẫn ghi vào DB (updated_at đổi) nhưng tin báo môi giới đã gửi trước đó nên không phản ánh tag.
- Chat môi giới đang bị RID50 của phiên khác đổ bài vào, không ảnh hưởng.
