# Run12 lượt X (07/11/2026 Calgary 20:04-20:14 = 03:04-03:14 UTC 08/11 = 10:04-10:14 VN 08/11)
- B1 tin hỏi #3618 (03:00:21 UTC = 20:00 Calgary = 10:00 VN) có sẵn, 4 nút verdict. ĐẠT (đã xác minh).
- B2 Ưng căn 1: tag x7, [Gõ thêm ghi chú], [Căn tiếp ›], KHÔNG [Xong]. ĐẠT. Chạm "Đúng như ảnh" (✓). @truenest_bot chưa có tóm tắt. ĐẠT.
  Ghi chú: 2 lần bấm Ưng đầu không ăn (log renter_bot: BadRequest "Query is too old" ở feat_renter.py:501 query.answer()); lần 3 ăn. Có pytest chạy song song lúc đó; nguyên nhân lag chưa kiểm (thiếu bằng chứng).
- B3 Căn 2 (14tr) Không ưng: hàng cuối [Gõ thêm ghi chú] [Xong], không [Căn tiếp ›]. ĐẠT. Chạm "Ồn".
- B4 Xong (03:10:40 UTC, ~25 s sau tag): tin hỏi #3618 sửa thành "Cảm ơn bạn, mình đã ghi lại buổi xem này.", hết nút. Tin kết #3620 date 03:10:51; tin môi giới #3619 date 03:10:44 (2 dòng: Ưng · Đúng như ảnh / Không ưng · Ồn; không ghi chú). ĐẠT, mỗi bên 1 tin. DB: renter_debrief 2 dòng, updated_at 1794107302 / 1794107410.
- B5 Bấm lại Xong / tag trên #3618: không còn nút ("không thấy nút") nên không tạo tin. Sau ~3 phút (03:14 UTC) dump cả hai bot: vẫn 1 tin kết + 1 tin môi giới. ĐẠT (phần "chạm tag sau khi đóng" không thử được vì tin đã hết nút).
- B6 Không có ảnh: tg.py shot chỉ chụp nút web; dùng dump làm bằng chứng. Không có x_*.png.
- Quan sát nhỏ (không phải lệch đặc tả): hai căn khác nhau cùng tên "Căn hộ 2PN Sơn Trà", chỉ phân biệt bằng giá ở tin hỏi; tin tóm tắt môi giới không có giá.

# Run12 lượt Y (vw:95d14f8f21ed, 1 căn) 07/11/2026. Giờ UTC; Calgary = UTC-7, VN = UTC+7 (04:00 UTC = 21:00 Calgary = 11:00 VN 08/11)
- Y1 tin hỏi #3621 date 04:00:21 UTC (21:00 Calgary / 11:00 VN) có sẵn, 4 nút verdict. ĐẠT (đã xác minh).
- Y2 Bấm Ưng lúc 04:03:33 UTC (hệ thống; DB updated_at 1794110615.78 = 04:03:35.8). 1 lần bấm, không mất. Tin sửa: 7 tag, [Gõ thêm ghi chú], [Xong], KHÔNG [Căn tiếp ›]. ĐẠT. (message.date của tin sửa vẫn là 04:00:21, không phải mốc chạm; mốc dùng DB.)
- Y3 Chạm tag "Yên tĩnh" lúc 04:04:39 UTC (~64 s sau Ưng; DB updated_at 1794110682.43 = 04:04:42.4 = lần chạm cuối đã ghi). 1 lần bấm, không mất. Không bấm Xong. ĐẠT.
- Y4 Không chạm gì. closed_at = 1794110810.63 = 04:06:50.6 UTC, how='auto'. Trễ từ lần chạm cuối = 128.2 s (trong 120-180). Tin môi giới #3624 date 04:06:51 "Khách thuê đã xem 1 căn ... Ưng · Yên tĩnh" (có tag bước 3); tin khách #3623 date 04:06:51 "Tóm tắt các căn bạn đã xem" 2 nút. Mỗi bên đúng 1 tin. ĐẠT (đã xác minh, độ trễ theo message.date ~129 s, theo DB 128.2 s).
- Y5 Tin cũ #3621 vẫn còn nút [Xong]. Bấm lúc 04:07:56 UTC: tin sửa thành "Cảm ơn bạn, mình đã ghi lại buổi xem này.", hết nút; dump 04:08 cả hai bot: vẫn 1 tin kết, 1 tin môi giới, không tin mới. ĐẠT (đã xác minh).
- Y6 Luật đóng một phần sau 2 giờ (2.3d, how='partial'): KHÔNG thử ở run12 (Y chỉ 1 căn, X đóng bằng Xong). Nhãn: chưa ai kiểm trên máy thật; chỉ có 4 test tự động.
- Số lần bấm bị mất ở lượt Y: 0. Không có ảnh (dump làm bằng chứng). Không thấy lỗi mới.
Run12 xong 21:09 Calgary; dữ liệu để dọn: xem setup.md
