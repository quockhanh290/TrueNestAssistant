Đọc D:\TrueNest\codex_rules.md trước và tuân thủ (R21: không sửa test chấp nhận; R25; R26: chạy mọi test nhắc tệp đã sửa trước khi nộp).

Cây: D:\TrueNest\TrueNestTRF (detached tại 56d1b51). Chỉ sửa trong cây này. KHÔNG sửa bot.py, db/core.py, db/send_queue.py, locations.py (phiên khác đang sửa).

Việc: làm XANH tests/acceptance/trialfix/test_trialfix.py (hiện 9 đỏ, 8 xanh) mà không làm đỏ test khác. Nguyên nhân gốc đã truy ở D:\TrueNest\TrueNestAssistant\.coord\trialfix\rootcause.md — đọc mục b, c, d.
b. feat_intake._ask_missing: mọi trường trong danh sách bắt buộc (db/listing_rules.py) phải có nhãn tiếng Việt; lấy nhãn từ một chỗ chung, không lặp từ điển. Không được in khoá thô.
c. Chỉ báo "cập nhật rồi" khi có ít nhất một trường thật sự đổi giá trị so với trước. Không đổi gì thì báo ngắn rằng tin đã có đủ thông tin đó (không nói đã cập nhật). Vuốt-trả lời không được nối lặp câu vào raw_text khi không có gì mới. Cả hai đường (handle_summary_card_supplement và gõ thường khi thẻ mở) dùng chung một hàm so trước/sau. Hành vi ghi đè bedrooms Studio→2 GIỮ NGUYÊN (chờ chủ dự án quyết).
d. parser: "đang thuê tới/đến <ngày|tháng>" là tình trạng căn (occupied_until), không phải yêu cầu tìm thuê. Câu tìm nhà thật ("cần tìm căn 2PN tầm 10tr", v.v. trong test) vẫn phải nhận đúng.

Trước khi nộp: chạy pytest -q tests/acceptance/trialfix, tests/acceptance/textfirst, và mọi tệp test nhắc feat_intake, parser, listing_supplements, listing_rules (grep -l). Ghi số đỏ/xanh thật vào cuối phần trả lời. Không commit.
