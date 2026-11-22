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
