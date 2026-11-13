Đọc D:\TrueNest\codex_rules.md trước và tuân thủ. Cây: D:\TrueNest\TrueNestFLK (main 2498278). Không commit.

Lượt FLAKY: 3 test đỏ không ổn định trên main, cần tìm NGUYÊN NHÂN GỐC rồi sửa đúng tầng.
1. tests/acceptance/decide25/test_d25_quiet_hours.py::test_early_morning_viewing_reminder_still_goes_in_quiet_hours — đỏ cả khi chạy riêng trên main (3/11 20:57 Calgary): "the 06:45 viewing reminder must go early: []".
2. tests/acceptance/decide25/test_d25_quiet_hours.py::test_viewing_reminders_go_out_on_a_busy_day — đỏ từ trước.
3. tests/test_flows.py::TestClientPipelinePro::test_send_track_schedule — xanh khi chạy riêng, đỏ khi chạy cả bộ (lần cổng 3/11: 9.710 đạt / 4 đỏ).
Giả thuyết cần kiểm (đừng tin trước): 1–2 phụ thuộc giờ thật lúc chạy (ngày/giờ Việt Nam, Calgary, ET) thay vì giờ cố định trong test; 3 phụ thuộc thứ tự hoặc trạng thái module/DB để lại từ test khác.
Cách làm: tái hiện bằng cách cố định giờ (freezegun hoặc vá vntime/now nếu repo có sẵn cách) ở vài mốc giờ VN khác nhau; với 3, tìm test gây nhiễm bằng chia đôi (pytest -p no:randomly, chạy cặp tệp).
Luật: nếu lỗi do TEST (dùng giờ thật, thiếu dọn trạng thái) thì sửa test sao cho kiểm ĐÚNG ý cũ (không nới điều kiện, không xoá assert). Nếu lỗi là HÀNH VI SẢN PHẨM (ví dụ nhắc lịch 06:45 thật sự không gửi ở giờ yên lặng vào một số giờ chạy) thì KHÔNG sửa sản phẩm — dừng và báo, kèm giờ tái hiện và đường code.
Trước khi nộp: chạy 3 test này ở ≥3 mốc giờ cố định + chạy tests/acceptance/decide25 và tests/test_flows.py đầy đủ, ghi số. Báo cáo ngắn tiếng Việt: nguyên nhân gốc từng test (đã xác minh bằng tái hiện hay chưa), sửa gì, số đo.
