# Cổng chốt CB3 vòng 4 (cây TrueNestCB1, base 21604db, 1/11/2026)
Máy: cb3 335/335; đột biến 110 bắt, 0 sống, 2 không áp được (31, 32). Toàn bộ: 2 đỏ + 1 lỗi xanh khi chạy riêng; 48 lỗi còn lại là 4 tệp fwdfix × 12 tiến trình thiếu `.coord/fwdfix/sim/corpus.json`, nên fwdfix chưa chạy trên cây này. Điểm chung của lỗi dưới đây: test đếm dòng và gọi API, không đọc chữ tin, không lặp tick, không đi màn thật. Tôi tự chạy 13 phép dò trên DB tạm, số ghi "đo".

## CHẶN (12)
1. **Khách bị nhắn mỗi 30 giây.** `renter_notify.py:119-121`: ref là số lần đã gửi + 1 nên mỗi tick là ref mới. Cảnh: giờ rảnh cuối còn dưới 4 giờ, còn môi giới chờ. Đo: 5 tick, 5 tin. Ban đêm tin dồn lại, 07:00 gửi hết. Đúng phải là một tin cho mỗi lần gửi giờ. Test chỉ chạy 1 tick.
2. **Lộ tên + số khi chốt hỏng (D2).** `renter_schedule.py:268-283, 295-300`: tạo khách trước, lịch hỏng thì chỉ trả intent. Cảnh: môi giới xoá căn rồi bấm chốt. Đo: 500, intent pending, viewing 0, nhưng `/api/clients` của môi giới có "Nguyễn Thị Hoa", 0977888999. Test chỉ soi body, không soi bảng clients.
3. **Thêm căn sau khi gửi làm mất căn cũ và mở số cho môi giới đã bị bỏ (D2, D4).** `pages-offers.js:26` để `selected` rỗng, trang không biết căn nào đã gửi; `renter_offers.py:494-500` thay cả danh sách; `renter_schedule.py:244` không kiểm môi giới còn căn. Đo: bỏ hết căn của Linh, Linh vẫn thấy 0 căn, chốt được, nhận 200 + tên + số, lịch có `listing_ids=[]`.
4. **Tin nhắc 24 giờ và tin hết hạn sai nội dung.** `feat_renter_outbox.py:26-28` không có nhánh `notice:nudge`, `notice:expired`, cũng không có khoá chữ. Đo: có 5 đề xuất mà khách nhận "Chưa có đề xuất mới. Bạn có thể sửa yêu cầu."; yêu cầu hết hạn nhận y câu đó, kèm nút sửa.
5. **Môi giới huỷ hẹn, khách tưởng vẫn còn.** `write_core.py:238-262`, `feat_renter_outbox.py:63-66`. Đo: khách nhận "Lịch xem đã thay đổi: 09:00 04/11", đúng giờ cũ, không có chữ huỷ. Đổi giờ rồi huỷ: ref trùng nên không có tin nào (đo: 1 tin, intent cancelled).
6. **Tin đổi giờ phá giờ yên lặng (D7).** `write_core.py:262` đặt `next_try_at=now`, `renter_tick` không kiểm giờ. Đo: gửi lúc 23:30.
7. **Khách huỷ hoặc đóng yêu cầu: môi giới không nhận được tin (mục 8).** `renter_schedule.py:341-343`, `renter_rules.py:648` xếp hàng không có `text`; `feat_renter_dispatch.py:45-52` rơi vào nhánh tin lead. Đo: chữ rỗng. Telegram từ chối chữ rỗng (chưa thử máy thật), thử 5 lần rồi bỏ; nếu đi được thì kèm nút "Gửi đề xuất" sai.
8. **Nhắc môi giới chốt yêu cầu đã đóng.** `db/renter.py:492-496` không xét status yêu cầu. Đo: khách đóng, 13 giờ sau môi giới vẫn có tin nhắc, trang mở 200.
9. **Sửa giờ rảnh hỏng đúng ở tin "chọn giờ mới" (D4).** `pages-schedule.js:23,52` gửi lại cả ô đã chọn nay quá gần, ô đó bị khoá nên không bỏ tích được; `renter_schedule.py:39` từ chối cả danh sách. Đo: body có ô quá gần, API 400. Khách chỉ thấy rung.
10. **Nhãn trạng thái in mã thô, thiếu giờ (mục 5).** `pages-offers.js:68,101` in "pending", "booked", "declined"; `viewing_at` không ai dùng; `renter_offers.py:416-421` gắn nhãn cả căn chưa chọn của môi giới đó. Test DOM cũ bị xoá, không có test DOM thay (mục 8 dưới).
11. **Khách không có cách huỷ một hẹn (mục 8).** Tuyến `/schedule/{request}/cancel` có, nhưng `api2.js` không có hàm, không màn nào gọi, không có `showConfirm`; `schedule_page` không trả danh sách hẹn và mã môi giới.
12. **Lỗi im lặng ở hai màn chính (mục 6, 7).** `pages-schedule.js:52`: số sai, `no_broker`, mất mạng chỉ rung, không lời nào. `:72-73`: chốt lỗi 400/500 và từ chối lỗi không báo gì, trái "báo lỗi".

## KHÔNG CHẶN
- `feat_renter_outbox.py:71-88` chỉ kiểm lại no_offer và booked: tin nhắc hoặc "môi giới im lặng" dời tới 07:00 vẫn đi dù tình hình đã đổi.
- `renter_notify.py:37-63` tự đếm lại thay vì theo offers_page: không loại môi giới bị cấm (`renter_offers.py:397`), N có thể lớn hơn màn.
- Bot = web: `clean_contact`, `close_request_for`, móc write_core dùng chung, sạch. Lặp: giờ yên lặng 3 bản + 1 chỗ quên (nguồn của CHẶN 6); ghi tin 3 bản; kiểm khoá `renter_schedule.py:137-138` viết lại `_broker_refusal`.
- `webapp/server.py` bỏ `idempotent=True` ở `/api/viewing/{viewing}/cancel` và `/reschedule`: ngoài đặc tả, để test không gửi khoá chạy được. Hàm dưới tự lặp an toàn, nhưng nên trả lại và sửa helper test.
- `router.js:121-128`: trang giờ chỉ ẩn nút đáy khi đo được bàn phím, CLAUDE.md nói ẩn khi focus; thử máy thật. `pages-schedule.js:48` đọc lại 1 lần, đặc tả 3. Trang chốt bỏ qua `status`: mở lại sau khi chốt vẫn hiện nút Xác nhận; không hiện kênh (`:67`).
- `renter_notify.py:77` lần chạy đầu gửi tin hết hạn cho mọi dòng expired cũ: dọn trước khi deploy. `renter_owner.py:91-96`: match đóng trước `expires_at` sẽ đóng cả yêu cầu chosen còn pending, trái 13b; đọc code hai mốc cùng 7 ngày, chưa thấy đường thật. `phone_verified` về 0 khi gửi lại (`renter_schedule.py:150`). `save_contact` thừa (`renter_offers.py:505`).

## Đã kiểm, sạch
- Câu 1: ngoài CHẶN 2, 3: tin ask/nhắc chỉ có số căn; `broker_page` không có tên, số, chữ gốc; 3 tệp mới không ghi nhật ký; đường 404/409 không mang thông tin.
- Câu 2: `confirm` kiểm và ghi trong một BEGIN IMMEDIATE, UPDATE có điều kiện pending, cách đúng 1 giờ được phép, thua trả 409 không mở gì; hỏng thì intent về pending (phần còn thiếu là CHẶN 2).
- Câu 3: 6 tuyến mới có role, `_auth` (`server.py:611-617`) dùng token sale, broker dùng BOT_TOKEN; intent/chủ kiểm ở máy chủ; username chỉ từ initData đã kiểm.
- Câu 4: sender lọc `notice:`, `renter_scan.py:399` lọc kind, không đụng dòng cũ; RetryAfter, Forbidden, lùi dần tối đa 5 đúng; job chỉ ở `build_application`, chỉ `renter_bot.py:54` gọi, có khoá cổng; 15 phút, 3 giờ đúng. Câu 5: 4 giờ, 1 giờ, khoá sửa, 24 giờ, 5 căn, chosen, expire đúng.
- Câu 6: tệp nằm trong danh sách đóng, bot.py, feat_intake.py, feat_match.py, webapp/share.py, renter_bot.py, db/viewings.py không đổi; không có placeholder kho. `renter_scan.py` thêm chặn quét ở chosen, rộng hơn "chỉ lọc kind" nhưng D4 cần. Câu 7: không hex, không fetch, không window.Telegram; đủ 4 trạng thái + khoá; nút đáy qua helper; bản đồ trang và ngoại lệ 3 chạm đã ghi.
- Câu 8: test compare bị xoá thuộc sheet xác nhận và `/contact` cũ, mục 5 đã thay; `broker_keys: []` đổi theo 13b; g2 cb2a đúng mục 9 và 13b; đột biến 73, 78 nhắm dòng thật. Hạ yêu cầu một chỗ: `test_a_chosen_broker_is_marked_on_the_next_open_too` xoá không có bản DOM thay.

## Chưa kiểm
Máy thật (nút requestContact, bàn phím, chữ rỗng trên Telegram thật); tick chồng nhau trong một tiến trình (chưa đọc mặc định bộ lập lịch PTB; hàng đợi đánh dấu sau khi gửi); 24 ảnh tôi không tự xem; fwdfix trên cây này; dịch ngược ru/zh/ko ngoài các câu vòng 4.

CHƯA ĐẠT
