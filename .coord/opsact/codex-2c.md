# Đề bài Codex: OPSACT 2c, hỏi bill cho khoản nào

Báo cáo tiếng Việt, ≤ 30 dòng. Đọc trước: `D:\TrueNest\codex_rules.md`, `.coord/opsact/spec-2c.md` (làm đủ A, B, C, D),
`.coord/opsact/spec-2b.md`, `tests/acceptance/opsbot2b/test_opsact2c_billpick.py`.

## Chỉ được sửa 8 tệp
- `db/bill_groups.py` (mới): bảng nhóm, ghi, đọc, quyết trong một transaction. SQL nằm ở đây, không ở feat.
- `db/deals.py`: thứ tự `unpaid_deals`; `set_deal_bill_sent` huỷ nhóm cùng transaction; chặn tách nhóm ở `mark_deal_paid`.
- `db/__init__.py`: chỉ khi cần export.
- `account/admin_billing.py`: luật nhóm, D4, chặn tách nhóm.
- `account/ops_signals_money.py`: chỉ `bill_wait`.
- `account/feat_payment.py`: câu hỏi, chọn, gửi nhóm, escape chú thích, docstring luồng C.
- `bot.py`: chỉ một route `pay:pick:`.
- `core/utils.py`: chỉ thêm khoá `bill_picks` vào `PENDING_STEP_KEYS`.

Cần sửa tệp khác, hoặc thấy đặc tả hay test sai: DỪNG và báo `tệp:dòng` kèm lý do, không tự chế luật.

## Bẫy đã đo trong repo này
- Đường chỉ đọc và đường bị từ chối KHÔNG được tạo bảng: test 2b so nguyên bản dump DB trước và sau khi từ chối. Chỉ tạo
  bảng khi thật sự ghi nhóm; chỗ đọc phải chạy được khi bảng chưa có.
- `confirm_bill`, `reject_bill` phải là hàm cấp module, không closure, giữ chữ ký: test OPSACT thay `__code__` của chúng.
- `admin_billing` không import telegram hay core.utils. `feat_*` không đọc giờ (S3): dùng `admin_billing.bill_sent_now()`.
- Ops bot và `tgkit/ops_report.py` không cần sửa.

## Cấm
Sửa hay thêm test, sửa spec, câu chữ ngoài spec, dấu miễn trừ của bộ quét, commit, push, git stash, git checkout, SSH,
deploy, gửi Telegram thật, chạy code app ngoài pytest, đọc tệp .env, mở broker_bot.db.

## Trước khi báo xong
1. `python -m pytest tests/acceptance/opsbot2b tests/test_html_escape.py tests/test_deal_edit_bot.py -q`
2. `python -m pytest tests/acceptance/opsact/test_opsact_r2_decide.py tests/acceptance/pronoun/test_pron_gate_r1.py -q`
3. `python scripts/dev/sep_check.py --base ff6f1543`
Nếu sandbox không ghi được C:\tmp thì ghi rõ lệnh nào chưa chạy được. Không ghi là xanh, không né bằng cách đổi test.

## Vòng 2 (phiên 2c đọc diff vòng 1)
Vẫn đúng 8 tệp, cùng lệnh cấm. Test mới nằm cuối `test_opsact2c_billpick.py`, mục round 2.
1. C4: id nhóm không có thì cả `decide_bill`, `confirm_bill`, `reject_bill` trả not_found "Deal này không còn nữa.".
2. C5: so với SỐ thành viên đã lưu trong `bill_group_deals`. JOIN làm rơi khoản đã mất rồi chốt phần còn lại.
3. C5: quyết nhóm bị từ chối thì không ghi gì, kể cả không đổi status sang replaced.
4. D-a: tên môi giới cắt 100 ký tự trước khi escape, nhãn cắt 120. Cả chú thích vẫn ≤ 960 và luôn còn dòng tổng.
5. Nút giả: chỉ nhận chữ số ASCII ở chỉ số và số trang. `"²".isdigit()` đúng nhưng `int` ném lỗi.
6. Ẩn phí dùng `fee_is_shown(uid)` sẵn có, không tự đọc `pilot_mode_status`.
7. Ghi nhóm ném lỗi sau khi ảnh đã gửi: log, báo môi giới câu "Em chưa gửi được bill…", không để lỗi thoát ra.
8. Dọn: dòng docstring luồng C còn thừa, nhánh trùng ở `_group_result` và `_closed_group_result` (một chỗ dịch status ra
   câu), `shown = items`, và phần gửi ops bot chép đôi (một hàm chung, đường bill đơn giữ nguyên hành vi).
9. Hồi quy vòng 1: 23 ca `tests/acceptance/opsact/test_opsact_r2_decide.py` đỏ. BEGIN IMMEDIATE trong `mark_deal_paid` và
   `reject_bill` giữ khoá ghi TRƯỚC câu UPDATE; test ghim rằng một lần ghi khác chen ngay trước UPDATE vẫn vào được và
   điều kiện đúng tại lúc ghi. Bỏ khoá sớm: hoặc điều kiện nhóm nằm trong chính câu UPDATE, hoặc UPDATE trước rồi kiểm
   nhóm trong cùng transaction và rollback nếu là thành viên. Vẫn phải chạy khi bảng nhóm chưa có, vẫn không tạo bảng.
   Test `..._group_born_just_before_a_single_update_is_not_split` giữ C6.

Lệnh 1 và 2 ở trên thường không chạy được trong sandbox: báo rõ, phiên 2c chạy lại.
