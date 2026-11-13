# UNLIMITED — gỡ mọi giới hạn cho tài khoản thử của chủ dự án (04/11/2026)

Quyết định: memory project-unlimited-test-accounts-04-11 (Khanh, popup 4/11). Luật: CLAUDE.md repo, D:\TrueNest\codex_rules.md, bot = web một hàm chung.

## Ai
- Danh sách lấy từ cấu hình, không viết cứng trong code nghiệp vụ: config.UNLIMITED_TELEGRAM_IDS = ADMIN_TELEGRAM_ID + các ID trong biến môi trường UNLIMITED_TELEGRAM_IDS (phân cách dấu phẩy). Giá trị chạy thật: 9119079238 (tài khoản thử Kevin) + ADMIN_TELEGRAM_ID (Khanh). Ghi biến môi trường vào nơi start-all đọc .env; không in giá trị ra log.
- Một hàm duy nhất db/gate.is_unlimited(telegram_id) -> bool. Mọi chỗ kiểm giới hạn gọi hàm này; không chỗ nào tự so ID.

## Gỡ gì (tài khoản trong danh sách)
Phía khách thuê:
1. Giới hạn 3 nhu cầu / 7 ngày (feat_renter gate limit_7d).
2. Giới hạn 3 lượt sửa nhu cầu (renter_rules edits_left): luôn còn lượt; hiện "không giới hạn" thay cho "Còn N lượt sửa".
3. Một nhu cầu mở cùng lúc (unique index idx_renter_one_open trong db/renter.py): tài khoản trong danh sách mở được nhiều nhu cầu. Đổi cấu trúc DB bằng migration có sao lưu (start-all đã sao lưu trước migrate); khách thường vẫn bị DB chặn như cũ. Bot phải xử lý được nhiều nhu cầu mở của một người: tin chữ tự do không có nháp tạo nhu cầu mới (không lặp tóm tắt nhu cầu cũ); /my liệt kê mọi nhu cầu mở; nút/tin của từng nhu cầu luôn mang mã nhu cầu nên không lẫn.
4. Mọi quota thời gian khác phía khách (ví dụ "Yêu cầu thêm" lead_priority.can_request_more, rate limit giờ) nếu có.
Phía môi giới:
5. effective_tier trả gói cao nhất (Premium) bất kể trạng thái trả tiền/thử; không hiện lời mời nâng gói, không đếm lượt dùng thử.
6. Mọi quota gói, kể cả gói Premium: lượt gửi (send_quota_refusal), BROADCAST_DAILY_LIMIT / BROADCAST_WEEKLY_LIMIT, RATE_LIMITS_PER_HOUR, trần số tin/ảnh, ưu tiên ≥50 điểm trong 30 phút (LEADPRIO) và trần 5, giờ chờ lead Free.
Không gỡ: kiểm quyền sở hữu (chỉ thấy dữ liệu của mình), kiểm chữ ký initData, giờ yên lặng gửi tin cho người khác, chống trùng.

## Kiểm
- Test chấp nhận do điều phối viết trước ở tests/acceptance/unlimited/ (mỗi mục 1–6: tài khoản trong danh sách vượt được; tài khoản thường vẫn bị chặn đúng như cũ).
- Codex: chạy tests/acceptance/unlimited, cb1, cb2b, cb3, reqedit, compare, leadprio, multi và mọi test nhắc tệp đã sửa (R26) trước khi nộp.
- Thử máy thật: tài khoản Kevin mở nhu cầu thứ 4 trong 7 ngày và hai nhu cầu cùng lúc.

## Bổ sung khi viết test (05/11)
- db.gate.is_unlimited đọc config.UNLIMITED_TELEGRAM_IDS lúc gọi (test thay giá trị bằng monkeypatch); None và 0 luôn False; ADMIN_TELEGRAM_ID=0 không đưa số 0 vào danh sách.
- renter_rules.edit_status trả thêm "unlimited": True cho tài khoản trong danh sách; màn sửa và bot hiện chữ renter_text "edit_unlimited" (đủ 5 ngôn ngữ, tiếng Anh làm chuẩn, tiếng Việt không dùng "bạn") thay cho "Còn N lượt sửa".
- can_broadcast: tài khoản trong danh sách bỏ qua cả điều kiện ≥10 tin, giới hạn ngày/tuần và thời gian chờ.
- Test chấp nhận: tests/acceptance/unlimited/test_unlimited.py (16 test; 2 test đối chứng cho tài khoản thường xanh sẵn trên main).
