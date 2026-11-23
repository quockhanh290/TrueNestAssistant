# parseb-rest 23/11 — ghi chú để xử lý sau

## Test đỏ CÓ SẴN trên main 0827e8ef (không do lượt này, không sửa ở lượt này)
Đã chạy lại trên cây sạch tách từ HEAD, vẫn đỏ:
- `tests/acceptance/transfix2/test_transfix2.py::test_guard_no_phone_reaches_the_ai`
- `tests/acceptance/transfix2/test_transfix2.py::test_guard_ai_call_strips_phones_itself`
  Lý do: harness kiểm `'Khu Sơn Thủy' in <tin gửi AI>` nhưng tin gửi đi viết `Thuỷ` (dấu hỏi đặt trên chữ u thay vì y).
  Hai cách viết cùng chữ, khác vị trí dấu; cần quyết bên nào chuẩn hoá (harness hay đường gửi).
- `tests/acceptance/pol2/test_pol2.py::test_p1_list_title_two_lines_clamped[vi|en|ru]` (3 ca): chưa đọc nguyên nhân.

## Độ phủ tiện ích bộ mù 94,4% vs 95,0%
Cùng một bộ (`D:/TrueNest/amenfp_holdout/labels.json`, 300 tin, 483 mã), cùng script `C:/tmp/amenfp_measure.py`:
- AMENFP 50d1ff3c: 459/483 = 95,0%, sai 2/192
- AMENFP2 37218b60: 456/483 = 94,4%, sai 3/192 (máy giặt 73→72, an ninh 15→13: theo quyết định Khanh 16/11
  "laundry facilities không là máy giặt", "an ninh trơn không là an ninh 24/7"; nhãn bộ mù gán trước quyết định)
- a3d7ae3a, 0827e8ef: y hệt 37218b60
- Lượt này (026e9c1c): 456/483, sai 1/192.
Kết luận: tụt TRƯỚC lượt này, do AMENFP2 làm theo quyết định chủ dự án, không phải lỗi. Nhãn bộ mù chưa sửa theo
các quyết định đó (cả ca hồ bơi jacuzzi), nên số "sai"/"phủ" của bộ này lệch với luật hiện hành ở 4 mã.

## 9 bản dịch điểm nổi bật sai đã lưu trên staging (CHỈ ĐỀ XUẤT, chưa chạy)
Đọc chỉ-đọc 23/11: 33 bản dịch AI, 142 mục; sai nghĩa 9 mục ở 9 dòng, 3 căn (đều submitted):
tg:1b5a246cf44c en/ko/ru/zh, tg:af410f242445 en/ko/ru/zh ("Sáng"→"Morning"...), tg:c07f531a1790 ko ("Nhiều ánh sáng"→"다양한 조명").
Các dòng này vẫn "mới" theo băm nội dung nên app KHÔNG tự dịch lại sau deploy. Cách chữa sau khi Khanh duyệt:
gọi đường dịch bình thường với `force=True` cho đúng 9 cặp (căn, ngôn ngữ):
`translate.translate_listing(lid, lang, force=True, include_extras=True)`. Lưu ý: với force=True hàm KHÔNG giữ bản
môi giới sửa tay (chỉ giữ khi force=False), nên phải lọc hand_edited=1 trước khi gọi (cả 9 dòng hiện hand_edited=0). Chi phí: 9 lần gọi Haiku ≈ 0,005 USD. Đây cũng là phép đo nghĩa thật của HLTRANS: so 9 mục trước/sau;
"Sáng" vẫn ra "Morning" thì mở lượt sửa tiếp. Chưa có script; nếu cần thì viết script có dry-run mặc định.
