Đã triển khai REPLYAI nhưng dừng do 3 test cũ mâu thuẫn quyết định Q2 mới.

- Q1: trần 30/1.500 theo ngày VN tại [reply_ai_budget.py](D:/TrueNest/TrueNestRA2/db/reply_ai_budget.py:37); kiểm bởi A4/A10.
- Q2/Q4: phân loại luật chắc, hỏi Đổi/Giữ và bỏ cả hai AI tại [listing_supplements.py](D:/TrueNest/TrueNestRA2/db/listing_supplements.py:51); kiểm bởi A1/Q4.
- AI, che SĐT, model/thinking/timeout tại [reply_ai.py](D:/TrueNest/TrueNestRA2/reply_ai.py:51); kiểm bởi A8/A11.
- Hai cửa bot gọi `db.understand_reply` tại [feat_intake.py](D:/TrueNest/TrueNestRA2/feat_intake.py:263) và dòng 2915; kiểm bởi A12.
- `REPLY_AI` mặc định tắt; [start-all.ps1](D:/TrueNest/TrueNestRA2/start-all.ps1:99) bật bằng `1`.
- Acceptance được chép nguyên bản; SHA-256 nguồn/đích cùng `AC6EA2…F564`.

Kết quả:

- `tests/acceptance/replyai`: **47 passed**.
- Riêng: trialfix2 **51 passed**; trialfix **17 passed**; start-all liên quan **12 passed**.
- Lệnh tổng hợp: **3221 passed, 5 failed, 4 skipped, 4 xfailed**.
- Trượt mới, đều xanh trên main nhưng đòi ghi đè ngay, trái Q2 “phải hỏi Đổi/Giữ”:
  - `Matrix::test_B01`
  - `Matrix::test_B21`
  - `TestTrialfixR6CorrectionIntent::test_paste_fix_button_writes_conflicting_price_without_asking`

Không sửa/skip test, không pregate theo yêu cầu, không commit. Các hàm luật/DB nằm ở domain; `feat_intake.py` chỉ nối và render.