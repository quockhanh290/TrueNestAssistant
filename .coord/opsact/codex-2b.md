# Đề bài Codex: OPSACT 2b, nút bill quyết đúng lần gửi

Báo cáo tiếng Việt, ≤ 30 dòng. Đọc trước: `D:\TrueNest\codex_rules.md`, `.coord/opsact/spec-2b.md` (làm đúng cả 7 luật),
`tests/acceptance/opsbot2b/test_opsbot2b_billbtn.py`.

## Chỉ được sửa 4 tệp
- `account/admin_billing.py`: thêm `bill_token`, `decide_bill`; không đổi hành vi hàm cũ.
- `account/feat_payment.py`: mốc trước khi gửi, nút có dấu ở cả hai đường, answer đúng một lần, docstring luồng C.
- `tgkit/ops_report.py`: đối số dấu tuỳ chọn, gọi `decide_bill`.
- `deploy/vps/ops_bot/ops_bot.py`: `BILL_RE` và `on_bill_callback` tách dấu; dùng fullmatch; không import gì của TrueNest.

Cần sửa tệp khác, hoặc thấy test sai: DỪNG và báo `tệp:dòng`, không tự chế luật.

## Cấm
Sửa test, câu chữ mới, sửa luật chọn khoản nợ trong `receipt_yes_cb`, commit, push, git stash, SSH, deploy,
gửi Telegram thật, chạy code app ngoài pytest.

## Trước khi báo xong
`python -m pytest tests/acceptance/opsbot2b tests/acceptance/opsbot tests/test_deal_edit_bot.py tests/acceptance/pronoun/test_pron_gate_r1.py -q`
và `python -m pytest tests/acceptance/opsact/test_opsact_r2_press.py -q -k old_bill_button`.
