# Rà soát trải nghiệm: bot môi giới, bot khách, trang /kho, trang chia sẻ /s/ (23/11/2026)

Chỉ đọc, không sửa code sản phẩm.

## Cách đọc và độ tin cậy

Ba nhãn:
- **[chạy thật]**: đã chạy trên bot thử. Hiện **chưa có mục nào** mang nhãn này.
- **[đọc code]**: đã đọc đường code chạy, chưa chạy thật.
- **[chưa kiểm]**: chưa ai kiểm.

Vì sao chưa chạy thật: phiên này gọi trình duyệt tích hợp để mở Telegram Web. Lần gọi bị người dùng dừng lại trước khi chạy, nên tôi không thử tiếp hay tìm đường vòng. Mọi phát hiện dưới đây là đọc code do ba agent Sonnet làm, kèm một agent đo riêng đường trang `/s/`. Số đếm tin là đếm theo code, không phải đếm trên máy thật.

Chưa đọc: `reminders/feat_reminders.py`, `reminders/feat_evening.py`, cổng mini app `/pick`, các màn `/viewings` và `/canxem`, bản dịch ru/zh/ko của nhãn nút, bảng nhật ký liên hệ (CONTACTLOG).

## Quyết định đã có

- **/kho nút "Xin xem": chọn phương án A "Đăng là gửi luôn"** (Khanh, 23/11/2026). Chưa code. Đặc tả và test điều phối giao sau.

## Mức 1: ảnh hưởng lớn nhất

### 1. Trang /s/: môi giới thấy số khách ngay lúc đặt, trước khi bấm Xác nhận [đọc code]

Việc đang xảy ra: khách mở trang chia sẻ, điền tên, số điện thoại, bấm Đặt lịch. Môi giới nhận ngay tin bot có dòng "📱 {số nguyên văn}" kèm nút Xác nhận / Đổi giờ / Từ chối. Số có trước khi môi giới chốt giờ.

Luật CB3 (1/11) là môi giới chốt giờ rồi mới mở thông tin. Luật này chỉ đúng ở đường bot khách. Đường /s/ có từ 16/10, trước CB3, chưa chuyển sang mô hình mới.

Bằng chứng:
- Form: tên bắt buộc, số bắt buộc, ghi chú, chọn ngày và buổi (`webapp/share.py:738-748`). Không có ô Telegram/Zalo/WhatsApp, không chọn kênh liên lạc.
- Kiểm số chỉ là đếm ≥ 8 chữ số, không kiểm đầu số Việt Nam (`webapp/share.py:986-990`, `1311-1323`).
- Ghi DB: số vào `share_bookings`, vào `clients.phone`, tạo lịch `pending` (`db/share.py:347-390`).
- Hàng đợi tin chứa số nguyên văn (`webapp/share.py:1376-1387`). Tin bot in số (`db/viewings.py:204`, `reminders/feat_notify.py:195-255`).
- Xác nhận chỉ đổi `pending` thành `scheduled`, không có bước "mở số" (`listings/write_core.py:531-561`).
- Mini app: `/shares` trả cả tên và số (`webapp/api.py:1425-1435`). `/clients` hiện số kèm nút Gọi (`pages-clients.js:120-121`).
- Đường bot khách thì đúng: số che tới `contact_released_at` (`renter/renter_schedule.py:49-51`, `681-684`).

Hệ thống không biết khách có Telegram hay không: bảng `clients` và `share_bookings` không có cột `tg_user_id` hay kênh liên lạc. Môi giới chỉ có nút Gọi. Không có tin nào về phía khách: xác nhận hay từ chối lịch không báo ngược cho khách, và trang /s/ không mời khách vào bot khách.

**Ví dụ.** Khách để số 09xx. Môi giới thấy số ngay trong tin, bỏ qua nút Xác nhận, gọi thẳng. TrueNest không biết đã có liên hệ. Nếu khách có Telegram thì không có cách nào nhắn qua TrueNest.

Các hướng tối ưu: phần "Quyết định cần Khanh" bên dưới.

### 2. /kho: nút "Xin xem" không gửi yêu cầu xem [đọc code]

Nút ghi "Xin xem" mở bot với `?start=k_<mã>`. Bot trả câu "đã điền sẵn nhu cầu... bấm Đăng" (`renter/renter_text.py:2623`, `renter/feat_renter.py:699-707`). Đó là bản nháp yêu cầu thuê.

Bấm Đăng chỉ ghim căn vào yêu cầu (`renter/renter_rules.py:329-336`). Môi giới chỉ nhận yêu cầu xem khi khách vào trang kho và bấm "Hỏi" (`renter/renter_stock.py:293-366`). Không câu nào nói bước này.

- Số chạm tối thiểu: thẻ, Xin xem, Start, Đăng, mở trang kho, Hỏi = 5, thường 6. Thiếu ngân sách, số phòng hay khu thì thêm 1–2 chạm (`renter_rules.py:217-226`).
- Tin "Xong. {căn} đã nằm trong các căn của nhu cầu" (`renter_text.py:2627`) khiến khách tưởng đã gửi, mà không có nút đi tiếp.
- Khách đang có yêu cầu mở: thêm 1–2 chạm và hai câu hỏi gần giống nhau (`feat_renter.py:691-697`, `975-989`).
- Môi giới (giá thấp nhất) im lặng: chỉ có một tin nhắc sau 2 giờ ("chưa có đề xuất", nút Xem căn trong kho). Không tin riêng về căn khách chọn (`renter_stock.py:382-394`).

**Ví dụ.** Khách bấm Xin xem căn 8 triệu ở Sơn Trà, thấy "Xong, căn đã nằm trong các căn của nhu cầu", rồi chờ. Môi giới không nhận gì.

**Quyết định:** phương án A, Đăng là gửi luôn yêu cầu xem căn đã chọn.

### 3. Tin báo cho môi giới có thể mất mà không ai biết [đọc code]

- Tin đặt lịch từ trang chia sẻ nuốt lỗi gửi (`reminders/feat_notify.py:254-255`). Hàng outbox luôn bị đánh dấu xong trong `finally` (`broker_clients/feat_match.py:1168-1177`). Hàng đợi `send_queue` thì có thử lại, đường này thì không.
- Đặt lịch từ /s/ mà môi giới không trả lời thì không ai nhắc môi giới. Chỉ lead CB3 có một lần nhắc sau 12 giờ (`feat_renter_dispatch.py:58-76`, `renter.py:738-753`). Khách thì bị báo "môi giới im" sau 24 giờ (`renter/renter_notify.py:245-252`), còn môi giới không biết.
- Khách trang chia sẻ có được báo khi môi giới hủy hoặc từ chối không: [chưa kiểm]. `_renter_viewing_changed` chỉ chạy khi có `renter_contact_intents` (`listings/write_core.py:275-278`).

**Ví dụ.** Mạng lỗi lúc gửi tin: môi giới không biết có khách xin xem. Khách tưởng đã gửi.

## Mức 2: ngõ cụt cho khách (bot khách)

4. **Gõ chữ khi đang có yêu cầu mở** chỉ nhận "đóng yêu cầu trước" với nút "Đóng nhu cầu". Hỏi "mấy giờ xem?" thì nhận `cannot_answer`, không nút, chỉ nhắc gõ /my (`feat_renter.py:549-553`). [đọc code]
5. **Chạm trần 3 yêu cầu trong 7 ngày**: tin `limit_7d` không nút, không nói bao giờ tạo lại được (`feat_renter.py:554-556`). [đọc code]
6. **Bản nháp hết hạn**: câu "Bản nháp đã hết hạn, hãy bắt đầu lại" có trong `renter_text.py:119,149` nhưng không được gọi. Khách bấm chỉ thấy toast "Nút này không còn hiệu lực", không có nút Tạo mới (`feat_renter.py:908-915`). [đọc code]
7. **Môi giới im lặng sau khi khách gửi giờ rảnh**: bot không xác nhận "đã gửi cho N môi giới" (`renter_schedule.py:377-465`). Chỉ một tin sau 24 giờ, mỗi môi giới một lần, nút duy nhất "So sánh đề xuất" (`renter_notify.py:245-252`, `feat_renter_outbox.py:170-176`). Sau đó im tới hết hạn 7 ngày. [đọc code]
8. **Môi giới nợ phí hoặc đang cooldown bị bỏ khỏi danh sách gửi mà không báo khách** (`renter_schedule.py:408-412`). [đọc code]
9. **Giờ yên lặng 22:00–07:00 áp cho tin chốt lịch**: môi giới chốt lúc 23:00 cho buổi 07:30 thì khách nhận tin lúc 07:00. Chỉ tin S8 "30 phút trước" được miễn (`renter_notify.py:435-441`). [đọc code]
10. **Tin nhắc tối trước (S8)** gửi ngay sau tin chốt nếu mốc 20:00 đã qua: hai tin liền nhau. Với buổi xem trong ngày, câu chữ "Ngày mai" có thể sai. [đọc code về logic gửi, chưa kiểm câu chữ] (`renter_notify.py:144-154`)
11. **Nút "Yêu cầu thêm"** (`rb:more`) chỉ hiện toast, không sửa tin, không gỡ nút, bấm lại nhiều lần (`feat_renter.py:1285-1291`). [đọc code]
12. **Nút "Sửa" ở bước xác nhận** xóa hết trường đã trả lời, bắt gõ lại cả yêu cầu (`feat_renter.py:1382-1384`). [đọc code]
13. **Hỏi sau xem (S9)**: mỗi căn tối thiểu 2 chạm; xong nhận ngay 2 tin liền (tóm tắt rồi hỏi sao môi giới); bỏ qua S9 chỉ được nhắc một lần sau 24 giờ (`feat_renter.py:310-335, 1231-1233`, `renter_notify.py:167-168`). [đọc code]
14. **Số tin khách nhận** trong đời một yêu cầu thuận lợi (1 môi giới, 1 căn): khoảng 10–13 tin, không có trần số tin mỗi ngày (chỉ riêng `deal_check` có khoảng cách 3 giờ). [đọc code, chưa đếm trên máy thật]
15. **Khách đã chốt lịch rồi shortlist thêm căn của cùng môi giới**: nhánh `existing != pending` bỏ qua, không gửi lời hỏi mới, không báo khách (`renter_schedule.py:445-450`). [thiếu bằng chứng: có thể xử lý ở chỗ khác]
16. **Mã hết hạn / căn đã thuê** từ /kho qua nút: tin bị sửa thành "căn không còn", không có nút nào (`feat_renter.py:683-685`, `957-960`). Mức nặng thấp. [đọc code]

## Mức 3: bot môi giới

17. **Lead CB3 chỉ có một nút "Chọn giờ xem"**: câu chữ nói "Không theo được giá thì bỏ qua" (`renter_text.py:1131`) mà bot không có nút Bỏ qua. Gõ chữ trả lời thì không có handler. Tin khách hủy lịch trơ trụi, không tên khách, tên căn hay nút ("Lịch xem lúc {at} đã bị khách thuê hủy", `renter_text.py:1142`). [đọc code]
18. **Nút Kết nối** bấm lại là gửi lại tin cho bên kia, bên kia im thì không có hạn và không nhắc. Tin "đã từ chối" và "đã đồng ý, đợi" không có nút. Lẫn chữ Anh trong tiếng Việt: "lead", "slot", "Match", "listing" (`feat_match.py:1450-1476`, `732`, `763`, `1467`, `1535`). [đọc code]
19. **Nhập hoa hồng**: hỏi "Ý anh là 15 triệu?" không có nút Có/Không, phải gõ lại. Câu hỏi nói "gõ bỏ qua" nhưng nút ghi "Hủy". Trạng thái `adding_deal` không hết hạn: gõ "ok" thì lặp "chưa hiểu số tiền" (`broker_clients/feat_deals.py:519-520, 593-598`). [đọc code]
20. **Gợi ý bổ sung sau khi lưu căn** chỉ ghi "Gợi ý bổ sung sau: giá điện…" nhưng bot đã bật chờ trả lời. Gõ gì cũng bị đọc như giá điện, rồi nhận "Đã nhận thông tin bổ sung ✓" không nói trường nào (`intake/feat_intake.py:3261, 3272, 6479-6489`). [đọc code]
21. **Nút chọn trường thiếu bị cụt chữ**: ba nút một hàng với nhãn như "Thuê tối thiểu 12 tháng", "Cọc 3 tháng", không kèm gợi ý mở app (`feat_intake.py:4917-4918, 4952`). Chỉ khi quá nhiều trường mới có nút "Mở form bổ sung" (5013). Vi phạm quy tắc nhãn dài phải gợi ý mở app. [đọc code]
22. **Feedback sau buổi xem**: các căn giữa chuỗi không có nút Hủy, chỉ gõ "hủy" được; hàng 3 nút có "👍 Đã xem, khách thích" dễ cụt chữ; buổi xem ngoài TrueNest chỉ hỏi một lần (`broker_clients/feat_viewings.py:875-877`, `reminders/feat_remind_viewings.py:143-149`). [đọc code]
23. **Nhắc tin trùng** dùng `loop.call_later`, mất khi bot khởi động lại, chỉ nhắc một lần; bàn phím trùng có tới 6 nút, trong đó 2 nút "Xem" (`feat_intake.py:3811-3816, 3672-3698`). [đọc code; có bản bền sau restart không thì chưa kiểm]
24. Ngõ cụt nhỏ: thẻ "Em chưa bóc được thông tin gì" không nút (`core/utils.py:932-935`); phiên gửi khách nằm trong bộ nhớ, restart là hiện "Phiên hết hạn" (`feat_sendclient.py:687`). [đọc code]
25. **Số tin**: forward đủ trường 2–3 tin; thiếu trường cộng 1 câu hỏi mỗi nhóm (mỗi câu chờ 1 giây); trùng 1 câu hỏi + 1 nhắc sau 10 phút. [đọc code]

## Mức 4: trang /kho (web)

26. **Nhãn nút lệch nghĩa giữa các ngôn ngữ**: Anh "Request" mơ hồ; Hàn "문의", Trung "咨询" nghĩa là hỏi thông tin, không phải xin xem (`webapp/static/kho/kho-i18n.js:22,138,155`). Khóa `askL` ("Xin xem căn này") có sẵn nhưng `kho-ui.js` không dùng. [đọc code] **Đính chính sau khi chạy thật** (bản thử 0d17da32, bản EN, 375px): dòng "The request goes to every broker listing this home" CÓ hiện trong thẻ môi giới trên trang chi tiết, nên ý "khách không biết yêu cầu tới ai" trong bản nháp là sai. [chạy thật]
27. **Ngôn ngữ không đi theo mã**: mã chỉ `k_<12 hex>` (`db/public_stock.py:259-260`); bot lấy ngôn ngữ từ yêu cầu hoặc Telegram. Khách xem /kho tiếng Anh mà Telegram để tiếng Việt nhận bot tiếng Việt (`feat_renter.py:679`). [đọc code]
28. **Phễu liên hệ có thể đo thấp hơn thật**: `kho-beacon.js:7-10` đọc `data-id` do máy chủ gắn một lần; chuyển từ danh sách vào chi tiết thì không cập nhật, nên sự kiện contact chỉ ghi khi mở thẳng `/kho/<id>`. Thấp bao nhiêu: [chưa kiểm]. (`webapp/kho_public.py:240-243`)
29. **Mã `TODO_K4_DEEPLINK`** trong `kho-data.js:274` đã lỗi thời. Bốn trạng thái (tải, rỗng, lỗi mạng, 429) đầy đủ. Bố cục 390px nhìn từ CSS không thấy lỗi; bản KO/RU nhãn nút dài trong khung 150px chưa đo. Ảnh hỏng `onerror`: chưa thấy xử lý. [đọc code / chưa kiểm]
30. Số liên hệ môi giới không hiện trên /kho: khớp CB3. [đọc code]

### Đã chạy thật trên bản thử (23/11, trang /kho, không cần đăng nhập)

- [chạy thật] Danh sách /kho mở được, bảng giá trung vị theo quận hiện đúng, 4 ô có n<5 ghi "not enough data". Bản thử chỉ có 1 căn (`/api/kho` trả total=1).
- [chạy thật] Trang chi tiết căn (375px): ảnh, giá "15M ₫/mo", loại phòng, quận, thẻ môi giới (tên tài khoản thử), nút "Add to compare", nút đáy "Request". Đạt khung đầu tiên.
- [chạy thật] Trên bản thử nút "Request" **bị khóa**; lý do "Client bot not set up yet" nằm ở cuối trang, rất xa nút đáy, nên khách chỉ thấy nút xám không giải thích ngay cạnh nút. Đây là do bản thử chưa cấu hình tên bot khách, không phải lỗi bản thật; nhưng nếu một ngày tên bot bị mất thì khách thấy đúng cảnh này.
- Chưa chạy được: bấm Request → bot khách, và trang /s/ (bản thử chưa có bot khách cấu hình; không có token /s/ thử; Telegram Web bị trình phân loại quyền của phiên chặn lần thứ hai, tôi không tìm đường vòng). Mục 1 (số /s/ hiện trước Xác nhận) vẫn là [đọc code].

## Bot và mini app khác nhau (luật "bot = web")

- Mini app khách **không có thao tác đóng yêu cầu**; chỉ đóng được trong bot qua `rb:close` (`feat_renter.py:1292-1325`; `webapp/api_renter.py` không có route đóng). [đọc code]
- Bot khách **không có** shortlist, bỏ qua, đặt lịch, hủy lịch: tất cả chỉ qua nút mở mini app (`api_renter.py:105-135, 246-255`). [đọc code]
- Môi giới: xác nhận/từ chối lead CB3 nằm hết trong app. [đọc code]
- Số điện thoại: bot khách che tới lúc chốt, trang /s/ không che. Đây là lệch lớn nhất.

## Chồng lấn với phiên review mini app (`ux-miniapp`) và trang thông báo trong app

Tin bot nên cũng hiện trong trang thông báo trong app (đề xuất; chưa đối chiếu với đặc tả trang đó):
- Môi giới: khách yêu cầu xem (CB3 và /s/), khách hủy lịch (nay không tên khách, không căn), khách bị báo "môi giới im", nhắc tin trùng sắp hết hạn, nhắc chốt hoa hồng.
- Khách: môi giới chốt/từ chối giờ, nhắc S8, hỏi sau xem S9 chưa trả lời.
- Lý do: nhiều tin có nút duy nhất mở mini app; nếu tin bot bị bỏ lỡ (mất khi gửi lỗi, giờ yên lặng) thì trang thông báo là nơi cuối để tìm lại.

## Quyết định cần Khanh (đề xuất kèm ví dụ)

**Q1. Trang /s/ (số khách trước chốt lịch).** Hiện: khách điền số, môi giới thấy ngay trong tin bot.
- A) Che số tới khi môi giới bấm Xác nhận (bỏ số khỏi tin và `/shares`, `/clients` tới lúc đó). Dễ làm nhất, đúng CB3. Mất: môi giới không gọi thử được trước khi nhận.
- B) A cộng cho khách chọn kênh (Gọi / Zalo / Telegram / WhatsApp) trong form, hiện kênh trong tin; số vẫn che tới Xác nhận. Ví dụ: "Khách chọn Zalo, số hiện sau khi bạn xác nhận".
- C) B cộng mời khách vào bot khách sau khi đặt (nút "Nhận nhắc lịch trên Telegram"), TrueNest nhắn khách khi môi giới xác nhận, và nhắc S8/S9 như đường CB3. TrueNest đứng giữa được, đo được môi giới có liên hệ không.
- D) Chuyển hẳn /s/ sang `renter_contact_intents` (cùng mô hình CB3). Việc lớn nhất.
- **Đề xuất: B trước, C sau.** A là mức tối thiểu; C cho TrueNest tham gia (tin cho khách, nhắc, đo). Cầu Zalo/WhatsApp (phiên bridge-zalo-wa) dùng được cho kênh Zalo ở C.

**Q2. /kho "Xin xem"**: đã chọn A.

**Q3. Khách im lặng/ngõ cụt chat.** Hiện: gõ chữ khi có yêu cầu mở chỉ nhận "đóng yêu cầu trước" (mục 4).
- A) Thêm nút "Mở yêu cầu / Đề xuất / Lịch xem" vào tin này. Đề xuất.
- B) Giữ nguyên.

**Q4. Tin báo môi giới mất khi gửi lỗi (mục 3).**
- A) Đưa tin đặt lịch /s/ qua hàng đợi `send_queue` có thử lại. Đề xuất.
- B) Chỉ ghi nhật ký lỗi cho ops.

**Q5. Môi giới im sau 24 giờ.** Hiện khách bị báo, môi giới không được nhắc.
- A) Nhắc môi giới trước (ví dụ sau 6 giờ) rồi mới báo khách. Đề xuất.
- B) Giữ nguyên.

## Chưa làm / việc kế tiếp

- Thử trên bot thử (Telegram Web) khi được phép mở trình duyệt.
- Đọc `feat_reminders.py`, `feat_evening.py`, `/pick`, `/viewings`, `/canxem` và nhật ký liên hệ.
- Đo nhãn nút dài bản ru/zh/ko.
