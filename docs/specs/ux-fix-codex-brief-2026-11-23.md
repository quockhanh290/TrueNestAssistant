# Đề bài Codex: UX-FIX 23/11/2026 (Q1-B che số + kiểm số, Q3, Q4, Q5)

Báo cáo bằng tiếng Việt. Đề bài này tự đủ; đặc tả chi tiết ở `docs/specs/ux-fix-2026-11-23.md` (đọc hết trước khi code).

## 0. Trước khi làm

1. Đọc `D:\TrueNest\codex_rules.md` (R1–R19 bắt buộc; R20–R26 cũng áp dụng: pregate, test chấp nhận, tách logic khỏi UI, giữ code của main, chạy test gần tệp đã sửa).
2. Theo R10: liệt kê mọi quyết định của Khanh và mục đặc tả mà đề bài trích (mục "Quyết định của Khanh (23/11/2026)" cuối đặc tả, mục 8.5 "Đã quyết").
3. Số dòng trong đặc tả trích theo `95674984`; main đã có `1c1c9968` (UI v3 khách R1-A, sửa `webapp/share.py` và `webapp/share_text.py`) nên số dòng có thể lệch. Tìm theo tên hàm, không tin số dòng.

## 1. Nhánh

- Cắt nhánh mới từ `origin/main` **SAU KHI PENDVIEW đã gộp** (điều phối báo hash main: `<HASH_MAIN_SAU_PENDVIEW>`). Chưa có hash này thì DỪNG, không bắt đầu.
- Cherry-pick theo thứ tự (đặc tả + test chấp nhận, từ nhánh `claude/elated-blackwell-2297d5`):
  1. `9a490dd1` (đặc tả + 51 test Q1/Q3/Q4/Q5)
  2. `72e75aec` (53 test kiểm số + mục 8)
  3. `<HASH_COMMIT_CAU_BAO_MA_NUOC>` (19 test câu báo mã nước + đặc tả đã quyết 23/11; điều phối điền)
- Xung đột cherry-pick ở tệp đặc tả/test: giữ bản của commit được cherry-pick. Xung đột ở code: DỪNG, báo.

## 2. Mục tiêu (chi tiết từng ý ở đặc tả)

1. **Q1-B che số khách /s/** (mục 1): form chọn kênh liên lạc (Gọi/Zalo/Telegram/WhatsApp), số khách che với môi giới tới khi Xác nhận lịch (`confirm_viewing`/`reschedule_viewing`), mở bằng `release_share_contact`; mọi đường ra (outbox, tin bot, 7 API) che; migration idempotent; khách /s/ trùng số gắn vào hồ sơ khách cũ nhưng dòng lịch và tin bot vẫn che số.
2. **Kiểm số trên form /s/** (mục 8, Khanh duyệt 23/11): hàm dùng chung `db/client_rules.canonical_phone(raw) -> str | None` (R24: logic ở db/, handler chỉ gọi). Số VN lưu `0…`; nước ngoài `+…`; form bắt gõ lại khi có chữ (kể cả chữ O), **bot renter/intake giữ cách đoán hiện có, không sửa**; chỉ từ chối số một chữ số lặp. Số nước ngoài thiếu mã nước: `reason: "missing_country_code"` + khoá mới `err_phone_country` đủ 5 ngôn ngữ (mục 8.2 ý 7b, câu nháp có sẵn; en là chuẩn, soát dịch ngược ko/zh/ru về en và ghi vào báo cáo). JS trình duyệt giữ kiểm mềm ≥ 8 chữ số.
3. **Q3** (mục 2): bot khách, gõ chữ khi đã có yêu cầu mở → kèm cửa mở mini app (Mở yêu cầu / Xem đề xuất / Lịch xem), khoá `btn_open_request`, `btn_schedule` 5 ngôn ngữ.
4. **Q4** (mục 3): tin đặt lịch /s/ đi qua `send_queue` kind `share_booking_created`, thử lại theo `send_due`, lỗi hẳn ghi log `share_booking_failed`.
5. **Q5** (mục 4): nhắc môi giới một lần sau 6 giờ (`queue_share_booking_nudges`, kind `share_booking_nudge`), tôn trọng giờ yên lặng. **Không báo khách /s/; không sửa `renter/renter_notify.py`** (vế 24 giờ ngoài lượt này).

## 3. Tệp được đụng

- Máy chủ/bot: `db/core.py`, `db/share.py`, `db/client_rules.py`, `db/viewings.py`, `db/webreads.py`, `db/send_queue.py`, `webapp/api_clients_deals.py`, `listings/write_core.py`, `broker_clients/feat_viewings.py`, `broker_clients/feat_match.py`, `renter/feat_renter.py`, `renter/renter_text.py`, `renter/renter_schedule.py`, `renter/feat_renter_dispatch.py`.
- Giao diện /s/ (điều phối đã cho phép): `webapp/share.py`, `webapp/share_text.py`, `webapp/static/v3/share3.css`, `webapp/static/v2/renter.css` (màu chỉ qua token, không mã hex).
- `reminders/feat_notify.py` và `webapp/api.py`: chỉ sửa sau khi kiểm `git log origin/main -- reminders/feat_notify.py webapp/api.py` thấy commit PENDVIEW đã vào nhánh của bạn. Chưa thấy → DỪNG, báo.
- Mini app môi giới (`webapp/static/v3/pages-clients.js`, `pages-forms-client.js`, trang lịch đặt /shares v2/v3): KHÔNG đụng trong lượt này; API trả `phone_hidden` + `contact_channel` là đủ. Ghi vào báo cáo những chỗ UI cần sửa ở lượt sau.

## 4. Tệp cấm đụng

- Mọi tệp trong `tests/acceptance/` (R21): không viết, sửa, đổi tên, skip, xfail. Test sai → DỪNG, báo file:line + lý do.
- `renter/renter_notify.py`, `intake/` (cách đoán số của bot giữ nguyên), `scripts/dev/pregate.py`, `CLAUDE.md`, `docs/` (trừ báo cáo của bạn nếu điều phối yêu cầu), mọi tệp `webapp/static/` ngoài hai tệp CSS ở mục 3.

## 5. Chạy test (chỉ qua pytest; cấm chạy app, bot, server ngoài pytest; cấm import app ngoài pytest)

1. Test chấp nhận: `python -m pytest tests/acceptance/ux_fix_2026_11_23 -q` (51 + 53 + 19 = 123 test).
2. Tầng nhanh (CLAUDE.md repo, mục "Chạy test"), PowerShell:
   `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })`
3. Vì sửa tệp dùng chung (`db/core.py`, `webapp/api*.py`, `webapp/share.py`): `python -m pytest tests --ignore=tests/acceptance -n 4`.
4. R26: chạy mọi tệp test nhắc tới tệp bạn sửa; thêm `tests/acceptance/renterui1/test_renterui1.py` và các tệp test `share`/`r1_4` của v3 khách.
5. R20: `python scripts/dev/pregate.py --base <hash main bạn cắt nhánh>`, dán nguyên kết quả.

## 6. Điều kiện xong

- 123 test của `tests/acceptance/ux_fix_2026_11_23` xanh, gồm 2 test canh giữ `/api/shares`, `/api/today` của Q1 vẫn xanh.
- 0 test đỏ mới trong tầng nhanh và trong `tests --ignore=tests/acceptance -n 4` so với main (đỏ có sẵn trên main thì ghi rõ "đỏ cả trên main").
- `tests/acceptance/renterui1/test_renterui1.py` quanh dòng ~302 và ~401 đọc payload `booking_created` (nay không còn `phone`) có thể đổ: **báo lại test nào, lý do, KHÔNG tự sửa**. Tương tự `scripts/e2e/scenarios/r.py`, `f.py` nếu đếm `outbox_notifications`.
- Cổng giao diện: tìm `#[0-9a-fA-F]{3,6}` trong tệp CSS/HTML đã sửa: 0 kết quả ngoài `tokens.css`.
- 0 số điện thoại thật trong code, test, log, báo cáo.

## 7. Hạn mức

Hết hạn mức Codex giữa chừng: DỪNG, commit WIP lên nhánh của bạn nếu được, báo điều phối (điều phối sẽ giao phần còn lại cho Sonnet). Không tự chuyển sang công cụ khác.

## 8. Báo cáo (≤ 40 dòng, tiếng Việt)

- Tên nhánh, hash cắt nhánh, hash commit cuối, danh sách tệp đã sửa (kèm tầng theo R24 cho mỗi hàm mới/đổi).
- Số test: chấp nhận (xanh/tổng theo từng tệp), tầng nhanh, `tests -n 4`, R26; test đỏ kèm lý do và "có đỏ trên main không".
- Câu `err_phone_country` 5 ngôn ngữ + bản dịch ngược về en.
- Test cũ bị đổi do payload (renterui1, e2e): tên test + lý do, chưa sửa.
- Kết quả pregate (R20) dán nguyên.
