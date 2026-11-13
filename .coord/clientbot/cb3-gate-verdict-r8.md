# Cổng chốt CB3 vòng 8 (cây TrueNestCB1, base 21604db, chưa commit, 2/11/2026)
Máy (summary.txt 04:00 2/11): cb3 485/485; toàn bộ 7488 ngoài 4 tệp fwdfix thiếu corpus.json, 8 ca đỏ xanh khi chạy riêng; sim xanh; đột biến 116 bắt, 0 sống, 2 không áp được (031, 032). Tôi chạy lại 12 phép dò vòng 4 và 5 phép dò mới trên DB tạm (`scratchpad\r4\test_r4_probe.py`, `test_r8_probe.py`), số ghi "đo".

## Câu 1. Mười hai CHẶN của vòng 4: đóng cả 12
1. Nhắn mỗi 30 giây: `renter_notify.py:124-131` ref theo lần gửi giờ. Đo: 5 tick, 1 tin (vòng 4: 5).
2. Lộ tên + số khi chốt hỏng: `renter_schedule.py:263-322` khách, viewing, intent, tin trong một BEGIN IMMEDIATE. Đo: ép lỗi lúc ghi tin → 500, khách 0, viewing 0, intent pending; ép tạo lịch bị từ chối → như trên.
3. Thêm căn làm mất căn, mở số cho môi giới bị bỏ: `renter_offers.py:507-515` huỷ intent pending của môi giới bị bỏ, `renter_schedule.py:270` từ chối. Đo: 409, khách 0, viewing 0.
4. Tin nhắc 24 giờ và tin hết hạn: `feat_renter_outbox.py` có nhánh riêng. Đo: "Các căn được đề xuất đang chờ bạn so sánh.", "Yêu cầu thuê nhà của bạn đã hết hạn."
5. Môi giới huỷ, khách tưởng còn: `write_core.py:236-272` ref theo thứ tự thay đổi, payload có cờ huỷ; `feat_renter_outbox.py:54-57`. Đo: "Lịch xem lúc 09:00 04/11 đã bị hủy."; đổi giờ rồi huỷ: 2 tin (vòng 4: 1).
6. Tin đổi giờ phá giờ yên lặng: `renter_notify.py:220-224` dời mọi tin tới khách. Đo 23:30: 0 tin.
7. Tin khách huỷ tới môi giới chữ rỗng: `renter_schedule.py:369-374`, `feat_renter_dispatch.py:36`. Đo: "Lịch xem lúc 09:00 04/11 đã bị khách thuê hủy.", không nút.
8. Nhắc môi giới khi yêu cầu đã đóng: `db/renter.py:496` lọc `r.status='chosen'`, `db/send_queue.py` kiểm lại lúc gửi. Đo: 0 tin nhắc.
9. Sửa giờ rảnh hỏng: `pages-schedule.js:56` bỏ ô quá gần trước khi gửi. Đo: body chỉ còn ô hợp lệ, API 200.
10. Nhãn mã thô: `pages-offers.js:31` dùng khoá `offer_viewing_*` kèm `viewing_at`; test DOM gate_r4 xanh trên máy.
11. Khách không huỷ được hẹn: `api2.js:300`, `pages-schedule.js:25,45`, hỏi lại qua `PF.confirm` → `showConfirm` (`platform.js:199`).
12. Lỗi im lặng: `pages-schedule.js:24` (`data-schedule-error`), `:65` (`data-pick-error`), có `role="alert"`.

## CHẶN mới (1)
1. **Hẹn lại xoá chỗ môi giới đã sửa trên dòng khách.** `renter_schedule.py:295-300`: chốt lần hai dùng lại khách đã lưu (đúng 13d) nhưng luôn ghi đè số điện thoại, và với kênh telegram ghi đè cả ghi chú. Đo: môi giới sửa số thành 0905123456 → chốt lại → 0977888999. Môi giới ghi "Khach can tang thap, co meo" → chốt lại → "Telegram: @hoa_thue", ghi chú cũ mất. Spec 13d chỉ cho ghi số mới khi khách đổi số. Sửa gợi ý: chỉ ghi số khi số khách gửi khác số lúc chốt trước (cần lưu số đó, ví dụ trong intent); ghi chú thì thêm dòng nếu chưa có, không thay. Cần một test cho cả hai.

## Câu 2. 13d: dựng đúng
Hỏi lại tối đa 1 lần: `renter_schedule.py:170-178`, đường bỏ rồi thêm căn dùng chung bộ đếm (`renter_offers.py:512`). Có `cancelled_by`: `write_core.py` ghi theo `origin`, khách tự huỷ không báo lại chính khách. Dùng lại `client_id`: `renter_schedule.py:287-290`. Ref `:<reopen_count>`: `renter_schedule.py:314, 340`, `renter_notify.py:135`. Dòng cũ về queued: `renter_schedule.py:191-195, 369-372`, `db/renter.py:504-507`. Lỗi duy nhất là CHẶN mới ở trên.

## Câu 3. Sửa test phía test
- cb2a g2 (`:540-576`): `_book` ghi `client_id`, đúng như lúc chốt thật ghi (`renter_schedule.py:312`). Không hạ yêu cầu.
- cb2a g5 (`:951`, `:966`): **có hạ một chỗ.** Bảo đảm "dòng đã gửi không bao giờ xếp lại" bị bỏ cho mọi kind, vì `db/send_queue.py:17-21` nay upsert cho mọi kind, rộng hơn 13d (chỉ hỏi lại, nhắc lại, huỷ lần hai). Hành vi chưa đổi: lead đi `renter_scan.py:158` (`INSERT OR IGNORE`), và người gọi `enqueue` duy nhất là `renter_rules.py:648`. Nên giới hạn upsert theo kind và giữ một test "lead đã gửi không xếp lại".
- `test_cb3_ui.py:203, 211, 235` và `test_compare_ui.py:150`: thêm assert thật; `:235` dựa vào `p.wait`, đủ.
- Hai test mới trong `test_cb3_after.py:442, 453` đúng 13d; test ban đêm không kiểm chữ, nhưng `half_past_eleven[close]` ở gate_r4 có kiểm. Import lại test gate_r4 (`:432`) làm 5 test chạy 2 lần, vô hại.

## Câu 4. Lỗi mới, giao dịch, R24
- Giao dịch chốt: return sớm đóng kết nối không commit, nên rollback ngầm; `create_client`, `create_viewing` và cập nhật lần liên hệ dùng chung kết nối, không tự commit (`db/clients.py:49-55`, `db/viewings.py:166-171`, `write_core.py:322-327`). `viewing_time_refusal` và `usable_listing` đọc bằng kết nối riêng, chỉ đọc, không lồng ghi. Đo: không còn dòng mồ côi. Ổn.
- `cancel_booking` (`renter_schedule.py:361-375`): huỷ lịch commit trước, tin cho môi giới ghi ở kết nối sau; hỏng ở giữa thì môi giới không được báo; không có try. KHÔNG CHẶN.
- Khách gửi lại giờ khi intent đang pending thì `reminded_at` về NULL (`renter_schedule.py:181`): mỗi lần sửa giờ, môi giới có thể nhận thêm một tin nhắc. KHÔNG CHẶN.
- `feat_renter_outbox.py:77-101`: nhánh luồng riêng phục vụ test nằm trong mã sản phẩm. Trong PTB, job chạy trong task nên không vào nhánh này. KHÔNG CHẶN, nên dọn.
- R24: logic gửi giữ nguyên thứ tự ưu tiên; `_still_due` nay kiểm lại cả nudge, broker_silent, slots_gone, proposals, viewing_changed. 17 phép dò cho chữ và số tin đúng. Không thấy hành vi đổi ngoài ý muốn.

## Câu 5. KHÔNG CHẶN cũ
Không mục nào thành chặn. Đã sửa: `_still_due` kiểm lại đủ loại; `idempotent=True` trả lại (`webapp/server.py:460, 466`); `renter_owner.py:91-96` giữ yêu cầu có hẹn còn hạn. Còn nguyên: `phone_verified` về 0 khi gửi lại, `save_contact` thừa, tin hết hạn cho dòng expired cũ (dọn trước deploy).

## Nút đáy trang lịch (ảnh schedule-normal)
Không che nội dung cuối trang. `router.js:110` đặt `--actionbar-h` bằng chiều cao thanh (đã gồm safe-bottom, `app2.css:59`); `schedule.css:1` chừa thêm 80px + s-5. Đo DOM 390×844: cuộn hết thì dòng cuối ở 670px, nút ở 774px, cách 104px. Cho safe-area 34 + 20px sau khi trang đã vẽ: thanh 124px, nhưng `--actionbar-h` vẫn 70px vì router không đo lại khi `safeAreaChanged`. Trang lịch vẫn an toàn nhờ 80px riêng (dòng cuối 616, nút 720). Trang khác chỉ dựa vào `--actionbar-h` sẽ bị che 54px. KHÔNG CHẶN: đo lại khi `safeAreaChanged` hoặc `viewportChanged`. Ảnh chưa cuộn mà thanh đè lên hàng kênh liên hệ là bình thường.

## Chưa kiểm
Máy thật; tick chồng nhau (`outbox_batch` không đánh dấu dòng đã nhận); fwdfix trên cây này; 24 ảnh (Sonnet chấm); dịch ngược ru/zh/ko của chữ mới.

CHƯA ĐẠT
