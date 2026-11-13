TIẾP TỤC VIỆC DỞ (lần trước dừng vì hết hạn mức). Cây đã có thay đổi của bạn: xem git status / git diff trước, KHÔNG làm lại từ đầu, không xoá việc đã làm. Chạy test để biết còn đỏ gì rồi hoàn tất theo đề bài gốc dưới đây.

Đọc D:\TrueNest\codex_rules.md trước và tuân thủ (R21 không sửa test chấp nhận; R25; R26 chạy mọi test nhắc tệp đã sửa).

Cây: D:\TrueNest\TrueNestTRF (detached 56d1b51). Chỉ sửa trong cây này. KHÔNG sửa bot.py, db/core.py, db/send_queue.py, locations.py (phiên CONCUR đang sửa). Nếu một test chỉ xanh được khi sửa các tệp đó, để test đó đỏ và ghi rõ tên test + lý do + bản vá đề xuất (diff) vào D:\TrueNest\TrueNestAssistant\.coord\trialfix\deferred.md.

Việc: làm XANH tests/acceptance/trialfix/test_trialfix.py (9 đỏ) và test_trialfix2.py (47 đỏ). Đặc tả: docstring đầu test_trialfix2.py và D:\TrueNest\TrueNestAssistant\.coord\trialfix\rootcause.md (mục b, c, d, Quyết định chủ dự án 04/11, Vòng 2, ảnh đơn, luật TRÍCH TIN). Luật nghiệp vụ dùng chung một hàm cho bot và web khi có cả hai đường. Nhãn tiếng Việt cho trường lấy từ một chỗ chung. Mini app: màu chỉ qua tokens.css, không hex.
Ưu tiên N4 sửa được từ feat_intake thì sửa ở đó; nếu không thì vào deferred.md.

Trước khi nộp: chạy pytest -q tests/acceptance/trialfix, tests/acceptance/textfirst, tests/acceptance/simshape, và mọi tệp test nhắc tệp bạn đã sửa (grep -l tên module). Ghi số đỏ/xanh thật ở cuối. Không commit.
