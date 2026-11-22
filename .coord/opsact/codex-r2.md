# Đề bài Codex — OPSACT lượt 2: khung nút bot ops + Tiền

Báo cáo bằng tiếng Việt, ≤ 40 dòng. Đọc trước, theo thứ tự:

1. `D:\TrueNest\codex_rules.md` (R1–R26, bắt buộc).
2. `.coord/opsact/spec.md` mục 0, 1, 2, 3, 8. Mục 4–7 là lượt sau: KHÔNG làm, KHÔNG dựng sẵn chỗ chờ.
3. `tests/acceptance/opsact/test_opsact_r2_*.py`: test chấp nhận, không được sửa (R21).

## Việc
Làm đúng lượt 2 của đặc tả: hai bảng + hàm quét + hàm bấm, bốn tín hiệu tiền, đường gửi chỉ qua bot ops, hai lệnh CLI,
handler `act:` của bot ops, nút `premium_plans` cho tin nhắc môi giới, unit + timer, README.

## Tệp được sửa
- Mới: `db/ops_act.py`, `account/ops_act.py`, `account/ops_signals_money.py`,
  `deploy/vps/truenest-ops-act@.service`, `deploy/vps/truenest-ops-act@.timer`
- Sửa: `tgkit/admin_notify.py` (chỉ thêm `send_ops_sync`), `tgkit/ops_report.py` (chỉ thêm hai lệnh),
  `deploy/vps/ops_bot/ops_bot.py` (chỉ thêm `run_act`, handler `act:` và đăng ký),
  `broker_clients/feat_match.py` (chỉ `_send_admin_action_notice`), `deploy/vps/README.md`,
  `account/admin_billing.py` + `db/deals.py` (chỉ tham số tuỳ chọn ở đặc tả 2.7), `db/money.py` (chỉ thêm `format_vnd_full`)

Ngoài danh sách này: dừng và báo, không sửa. Đặc biệt không đụng `broker_clients/feat_clients.py`, `db/clients.py`,
`renter/*`, `feat_intake.py`, `paste_drafts.py`, `webapp/static/*`.

## Giữ nguyên
- `send`, `send_sync`, `send_photo`, `incident`, `resolve` của admin_notify.
- Handler `rpt:`, `bill:`, `ok:`/`no:` và mọi hành vi OPSBOT2b.
- `account/admin_billing.py`: gọi lại, không chép luật. Không truyền tham số mới thì hành vi y như cũ (R1).
- `run_cmd` và `format_vnd`: không đổi.

## Cấm
- Câu mới tới môi giới. Hai câu ở đặc tả mục 3 là nguyên văn Khanh duyệt, không sửa một ký tự.
- SSH, deploy, gửi Telegram thật, đọc tệp env thật, chạy code app ngoài pytest (có thể xoá DB thật).
- `git stash`, commit, push, sửa test.

## Trước khi báo xong
1. `python -m pytest tests/acceptance/opsact tests/acceptance/opsbot2b -q`
2. R26: các tệp test nêu tên tệp đã sửa, gồm `admin_notify`, `ops_report`, `ops_bot`, `feat_match`.
3. Tầng nhanh theo `CLAUDE.md` mục "Chạy test".
4. `python scripts/dev/pregate.py --base <commit chứa test>` và dán kết quả.

Đặc tả mâu thuẫn với code thật hoặc test sai: dừng ở chỗ đó, báo `tệp:dòng` và lý do, không tự chế luật.
