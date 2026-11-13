ĐẠT

# Cổng chốt CB3 vòng 9 — 02/11/2026 (Opus, chỉ đọc)

Phạm vi: chỉ ba chỗ Codex sửa ở vòng 9. Cây D:\TrueNest\TrueNestCB1 chưa commit, base 21604db.

## Số đo
- Chạy riêng hai tệp, cây không sửa, DB tạm: tests/acceptance/cb3/test_cb3_gate_r4.py + tests/acceptance/cb2a/test_cb2a.py = 311 qua, 0 đỏ (495 giây).
- Đột biến trong bộ nhớ (plugin pytest ở scratchpad, không đụng tệp trên đĩa):
  - sq_all (mọi kind được xếp lại như vòng 8): BẮT, 2 đỏ / 3 ca g5_a_sent.
  - sq_none (không kind nào được xếp lại): BẮT, 1 đỏ.
  - rb_always (lần chốt nào cũng ghi đè số): BẮT, 1 đỏ / 4 ca rebook.
  - rb_never (không bao giờ thay số khi đã có client_id): BẮT, 1 đỏ.
  - rb_overwrite_note (ghi chú bị thay thay vì nối): BẮT, 2 đỏ.
  - rb_note (bỏ phép kiểm "dòng Telegram đã có thì không thêm"): SỐNG, 4 qua. Xem KHÔNG CHẶN 1.

## 1. Hẹn lại không ghi đè chỗ môi giới đã sửa (luật 13d, 4 dòng cuối) — ĐẠT
- renter_schedule.py:300-315: đã có client_id lưu thì chỉ thay số khi kênh không phải telegram và số mới khác `confirmed_contact`; tên không bao giờ bị ghi lại; ghi chú chỉ được nối dòng qua `_append_client_note` (renter_schedule.py:256-267), không thay chữ cũ.
- Cùng số: không ghi gì. Số mới thật: thay số, giữ ghi chú. Telegram: không đụng số, thêm `Telegram: <tài khoản>` nếu chưa có dòng y hệt; đổi tài khoản thì thêm dòng mới. Đúng cả ba dòng luật.
- So sánh dựa trên số đã chuẩn hoá: save_schedule lưu `cleaned` từ renter_rules.clean_contact (renter_schedule.py:135, 157), nên khách gõ lại cùng số khác dấu cách không bị coi là số mới.
- renter_schedule.py:327: `confirmed_contact` ghi trong cùng lệnh UPDATE với viewing_id, client_id, trước conn.commit() ở :334, cả lần chốt nằm trong BEGIN IMMEDIATE ở :278; lỗi thì không commit.
- Migration: db/renter.py:185-195 thêm cột bằng ALTER TABLE khi chưa có, cùng vòng lặp với client_id, reopen_count.
- Ca biên lần chốt đầu (confirmed_contact rỗng): `not stored` đúng, tìm khách theo số; nếu môi giới đã có khách cùng số thì chỉ cột số bị ghi lại (cùng chữ số), tên và ghi chú giữ. Xem KHÔNG CHẶN 2, 3.

## 2. send_queue.enqueue chỉ xếp lại ba kind — ĐẠT
- db/send_queue.py:10-11, 22-34: REQUEUE_KINDS = ask, nudge, cancelled dùng ON CONFLICT DO UPDATE; kind khác INSERT OR IGNORE, trả False, payload giữ. Chỉ mục duy nhất (request_id, broker_id, kind) có sẵn ở main (db/renter.py:155).
- Nơi gọi ngoài tests: duy nhất renter_rules.py:648 với `renter_viewing_cancelled` (thuộc nhóm xếp lại). Main dùng INSERT OR IGNORE cho mọi kind, nên không nơi gọi nào dựa vào hành vi xếp lại cũ của kind khác; renter_scan.py:158 tự chèn renter_lead bằng INSERT OR IGNORE, không qua enqueue. Không gãy chỗ nào.

## 3. Đo lại --actionbar-h khi vùng an toàn đổi — ĐẠT
- platform.js:125-140: `onSafeAreaChange` gom listener; `applySafeAreas` gọi chúng sau khi đặt biến; đăng ký safeAreaChanged/contentSafeAreaChanged ở platform.js:293-294 (có từ main, bọc safe(); máy cũ không phát sự kiện, CSS dùng giá trị dự phòng).
- router.js:73-78 `measureActionbar`, :151-153 đăng ký một lần ở phạm vi module (không nằm trong hàm điều hướng), nên không lặp mỗi lần đổi trang. Router không đọc window.Telegram hay location (grep chỉ ra platform.js).

## CHẶN
Không có.

## KHÔNG CHẶN
1. Kẽ hở test: đột biến rb_note sống. test_rebook_on_telegram_keeps_the_brokers_note đặt notes chỉ còn chữ môi giới (xoá dòng Telegram cũ), nên không kiểm được "đã có dòng thì không thêm". Code đúng khi đọc; nên thêm ca giữ nguyên dòng `Telegram: @hoa_thue` trong ghi chú rồi chốt lại, kiểm đếm = 1.
2. Dòng intent có client_id nhưng confirmed_contact NULL (DB thử từ trước vòng 9) thì lần hẹn lại đầu sẽ ghi đè số môi giới đã sửa. Main không có cột client_id trên intent, nên DB production không có dòng như vậy; chỉ ảnh hưởng DB thử.
3. Lần chốt đầu gặp khách cũ của môi giới cùng số: cột số được ghi lại theo dạng chuẩn hoá (ví dụ "0905 123 456" thành "0905123456"). Không mất chữ số; _find_client_by_phone chỉ bỏ dấu cách, chưa theo chuẩn hoá mục 6 (có sẵn, ngoài phạm vi vòng này).
4. Dòng Telegram chỉ được coi là "đã có" khi trùng nguyên dòng; môi giới sửa thành "Telegram: @x (Zalo cũng được)" thì lần chốt sau thêm một dòng nữa. Không mất dữ liệu.
5. router.js: nếu vùng an toàn đổi lúc thanh đáy đang ẩn vì bàn phím, measureActionbar đo được 0px; khi bàn phím đóng, syncActionbarFocus hiện lại thanh nhưng không đo lại, nội dung cuối trang có thể bị nút che tới lần đổi trang kế. Thuộc nhóm C (bàn phím), cần thử máy thật; sửa gọn: bỏ qua đo khi bar.hidden, hoặc đo lại trong syncActionbarFocus khi hiện.

Chưa mở trong Telegram thật. Không chạy lại bộ lớn (dựa cb3-gate-r9/summary.txt).
