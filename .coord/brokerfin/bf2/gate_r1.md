# BF2 cổng vòng 1 (Sonnet, chỉ đọc) — 2/11

Kết luận: ĐẠT (không có mục chặn). Có 4 mục không chặn bên dưới.

Đã xác minh (đọc diff + chạy):
- test_bf2.py: 66 passed, chạy lại trên cây BF2 (76 giây). Lượt kiểm không đổi tệp theo dõi nào.
- Phạm vi: mọi tệp sản phẩm đổi đều nằm trong danh sách cho phép. parse_price, parse_availability, route_intake chỉ thêm đúng nhánh đặc tả, không đổi nhánh khác.
- T1: một tập duy nhất schema.ALLOWED_PARSED_FIELDS (schema.py:130), không có danh sách thứ hai. Strict ném FieldError unknown_field (db/listings.py:396, 496). Lenient bỏ khoá lạ bằng continue, không vào dropped nên không vào missing_fields. update_listing_field giữ nhánh location, private_note, description. Cổng form hẹp của web (webapp/api.py:719) không bị đổi. Bot nhận câu trả lời không rỗng (test pass).
- T2: một hàm listing_rules.occupied_until_date (db/listing_rules.py:307); normalize_available_from và parser.parse_availability cùng gọi. Ngày giữ nguyên, chỉ tháng thì ra 1/tháng, có và không dấu. route_intake trả context khi field_name=available_from hoặc có căn chờ (paste_drafts.py:392); _handle_confirm_correction (feat_intake.py:2525) và _handle_answer (:3834) có bước tương ứng. Không đụng looks_like_renter_request / intake_verdict.
- T3: peek_held_photos (paste_drafts.py:223) đọc không lấy. Hết chỗ: giữ hold, sửa câu hỏi có "20" và "0", nút Bài i + Căn mới, không có "Tin đang xác nhận". Còn chỗ một phần: cộng phần vừa, phần dư vào hold mới cùng nút. Đủ chỗ: như cũ (feat_intake.py:388-420).
- T4: grep -ri enterprise trên *.py, *.js ngoài tests/: 0 kết quả; 2 tệp docs: 0. TIER_ORDER = free, premium. LISTING_CAP=300, điều kiện "> 300" (300 qua, 301 chặn) tại listing_rules.py:482. Một hàm listing_cap_refusal cho cả hai cửa bot (feat_intake.py:963, 1690) và web (api.py:748, 403 + error_vi). Bot gửi menu_button_keyboard, không có nút "Xem các gói". ui2.js đổi key listing_cap.
- T5: phone_change_notice một hàm duy nhất (listing_rules.py:759), trả rỗng khi số không đổi hoặc căn chưa có số; câu nêu số cũ và số mới; gọi ở chữ gõ (feat_intake.py:2475) và ảnh có caption (:2706); nút đi qua đường sửa sẵn, test cho thấy nêu hai số. Nhánh fixask chỉ khi highlights_stage + >=40 ký tự + not_rental + có phone hoặc price (paste_drafts.py:415); highlights_stage đặt ở bot.py:744 và feat_intake.py:595.
- T6: 40 và 120 giữ nguyên; luật bán v8 không đổi (guard test_guard_t6_* xanh). Nhánh Q5 (paste_drafts.py:420) chỉ khi pending_listing, đứng sau kiểm bán/người thuê và trước refuse cũ, thứ tự với trùng/lặp không đổi.
- T7: chỉ bỏ "**" nằm trong số (parser.py:86-88). Đo tay: "1**5,000,000 VND/month**" ra 15.000.000; "**Price:** **$302** ... (8M VND)" vẫn 8.000.000.
- Bot = web: T2 ngày trống qua occupied_until_date / normalize_available_from; T4 trần 300 qua listing_cap_refusal; cả bot và web dùng chung.

Đột biến (monkeypatch trong tiến trình, plugin ở scratchpad, không sửa cây): gỡ bản sửa thì đỏ đúng nhóm.
- T1 (cho mọi khoá qua): 7 đỏ, 59 xanh.
- T2 (occupied_until_date trả None): 13 đỏ, 53 xanh.
- T4 (listing_cap_refusal trả None): 4 đỏ, 62 xanh.
- T5 (phone_change_notice trả rỗng): 3 đỏ, 63 xanh.
- T3, T6, T7: chưa ai kiểm bằng đột biến (bản sửa nằm trong thân hàm, không monkeypatch gọn).

Không chặn:
1. parser.py:86-89 và :880-885: chuỗi mô tả của parse_price và parse_availability bị đẩy xuống sau mã nên __doc__ thành None. Hình thức; nên đặt mã dưới docstring.
2. Regex T7 (parser.py:87-88) không có ranh giới từ sau đơn vị tiền: "5**text" cũng bỏ "**" vì "t" khớp đơn vị. Đúng chữ đặc tả nhưng rộng hơn cần. Tác hại thực: thiếu bằng chứng (chưa đo trên 9.960 bài).
3. Nhánh T2 trong route_intake (paste_drafts.py:392) đứng trước kiểm bán/người thuê và tìm kiếm: khi có căn chờ, một bài mới dán nguyên có "đang thuê đến 15/12" bị coi là sửa căn đang chờ chứ không phải bài mới. Đúng chữ đặc tả nhưng là rủi ro thật; tần suất thiếu bằng chứng (RID 1/9.960). Điều phối cân nhắc.
4. parser.parse_availability import ngược từ db.listing_rules (parser.py:880): lệch tầng nhẹ, chạy được, không vòng import.

Chưa ai kiểm: bộ đầy đủ, ma trận intake, mô phỏng (đang chạy riêng); mở Telegram thật; bot khởi động lại giữa lúc giữ ảnh.
