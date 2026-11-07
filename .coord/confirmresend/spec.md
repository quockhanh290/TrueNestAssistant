# CONFIRMRESEND — gửi lại thẻ xác nhận treo sau khởi động lại (chủ dự án duyệt 07/11)

## Hiện trạng (đã đọc code, đã có probe xanh)
- Thẻ "Đúng rồi, lưu tin" đang mở lưu ở `user_data["confirming"]`; bài mới tới thì vào `confirming_queue` kèm câu
  "Em đã lưu nháp tin này rồi 📝 ... xác nhận tin trước xong, em hiện tin này tiếp nhé!" (feat_intake.py:2107-2127).
- Cả `confirming` và `confirming_queue` được lưu qua khởi động lại (state_persistence.py:21-32, KEPT_KEYS).
- Sau khởi động lại, môi giới chỉ thấy câu xếp hàng, không thấy lại thẻ (có thể đã trôi mất trong chat).
  Lối thoát có sẵn: bấm nút trên thẻ cũ (confirm_save_cb, feat_intake.py:2635) hoặc /huy. Probe: tests/test_probe_restart_mid_confirm.py.
- Cổng tự gỡ có sẵn: nháp đã lưu/đã xoá thì `_confirming_still_open` (2677) và `drop_stale_confirming` (2180) bỏ thẻ treo.

## Không có cách phân biệt "trước khi khởi động lại" trong code hiện tại
`confirming` không có giờ gửi, không có cờ nạp lại; không có hằng số giờ khởi động tiến trình.
Đề xuất tối thiểu (ĐỀ XUẤT, Codex được chọn cách khác nếu test vẫn xanh): trong `IntakeStatePersistence.get_user_data`
(đường duy nhất đọc lại trạng thái lúc khởi động), gắn `confirming["restored"] = True` cho thẻ nạp lên. Cờ nằm trong
`confirming` nên tự được lưu, và tự mất khi thẻ bị pop (lưu xong/huỷ). Sau khi gửi lại, đặt `confirming["resent"] = True`.
Test không đọc các cờ này; test mô phỏng khởi động lại bằng đúng đường nạp thật (`get_user_data`).

## Hành vi
1. Bài mới tới (ảnh/forward/gõ tay xếp hàng), `confirming` còn mở (nháp còn draft/pending_info), thẻ có cờ restored và
   chưa resent: bot vẫn xếp bài mới vào hàng như cũ (câu xếp hàng giữ nguyên), rồi GỬI LẠI thẻ cũ.
2. Thẻ gửi lại dựng bằng `_confirm_summary(l, pn, phone_note, fwd_source, hl_stage=False)` y như thẻ gốc
   (feat_intake.py:2147-2154: thêm several_prices_notice, area_notice nếu có) nên đủ tóm tắt và đủ nút. Nút có cùng
   `callback_data` `cfm:save:<id>` nên thẻ cũ và thẻ gửi lại cùng dùng được, lưu chỉ một lần (chặn sẵn ở 2649: "Tin này đã lưu rồi").
3. Kèm một câu nhắc (gửi liền sau thẻ, hoặc gộp vào đầu thẻ), dự kiến:
   "Thẻ này em chưa lưu từ trước khi em khởi động lại. {Anh/Chị} bấm 'Đúng rồi, lưu tin' hoặc gõ /huy để bỏ nhé!".
   Test chỉ kiểm có "/huy" trong tin gửi ra; chữ còn lại tuỳ Codex (theo đại từ xưng hô get_pronoun).
4. Bấm nút (thẻ cũ hay thẻ gửi lại) hoặc /huy: chạy đường hiện có, `_promote_next_confirming` đưa bài xếp hàng lên (2205).

## Luật biên — ĐỀ XUẤT, cần chủ dự án duyệt
- B1. Một lần cho mỗi thẻ treo được khôi phục: bài thứ hai, thứ ba chỉ nhận câu xếp hàng như cũ. (Test: card_is_resent_only_once.)
- B2. Khởi động lại lần nữa khi thẻ vẫn treo thì được nhắc thêm một lần (cờ resent bị cờ restored mới ghi đè khi nạp lại).
  Hệ quả: tối đa một thẻ gửi lại cho mỗi lần khởi động lại. (Test: resend_flag_survives_a_second_restart.)
- B3. Thẻ treo mà không qua khởi động lại: giữ nguyên hành vi hiện tại, chỉ câu xếp hàng. (Test canh.)
- B4. Bài gõ tay không xếp hàng (probe ca 5/c2) và tin chat thường ("xin chào") không kích hoạt gửi lại. (Test canh.)
- B5. Nháp đã lưu/đã xoá sau khởi động lại: cổng hiện có gỡ thẻ, bài mới thành thẻ hiện hành, không gửi lại gì. (Test canh.)
- B6. Bài mới là bản trùng căn cũ (nhánh duplicate_old, 2096) hoặc `suppress_confirmation` (2094) trả về trước đoạn xếp hàng:
  không đổi, không gửi lại.
- B7. Nhiều thẻ trong hàng: chỉ gửi lại thẻ đang `confirming`, không gửi lại các thẻ trong `confirming_queue`
  (chúng sẽ hiện khi đến lượt như cũ).
- B8. Gửi lại thẻ lỗi mạng: dùng `_send_summary_card` (có thử lại một lần) và `_remember_summary_card` để liên kết tin mới với
  nháp; nếu gửi hỏng thì bài mới vẫn đã vào hàng, không mất gì.

## Tệp sản phẩm Codex sẽ phải sửa
- state_persistence.py (đánh dấu restored lúc nạp) — hoặc cách khác tương đương.
- feat_intake.py (đoạn 2107-2127: gọi hàm gửi lại sau khi xếp hàng; thêm hàm dựng thẻ gửi lại tái dùng đoạn 2147-2159).
- Không cần đổi bot.py, db/, webapp.

## Test chấp nhận
tests/acceptance/confirmresend/test_confirm_resend.py (11 test; 7 đỏ vì thiếu tính năng, 4 canh xanh). Chạy:
`PYTHONUTF8=1 python -m pytest -q -p no:cacheprovider tests/acceptance/confirmresend`
Phụ thuộc: tests/test_probe_restart_mid_confirm.py (mượn fixture; không được xoá/đổi tên các hàm `_fwd/_first_card/_restart/_reborn`).
