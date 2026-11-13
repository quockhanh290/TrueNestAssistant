# MONEY - đặc tả vòng 0 (ô tiền hiểu tr, triệu, k)

Đo trên main 21604db (bản sạch C:\tmp\mny-base). Không đụng feat_intake.py, bot.py, db/paste_drafts.py, utils.py, feat_listings.py, feat_payment.py, parser.py. Lượt này KHÔNG cần đụng tệp nào trong số đó.

## 1. Hiện trạng đã đọc
- Ô tiền: `webapp/static/v2/forms.js` dòng 54-60 `moneyFormat` bỏ mọi ký tự không phải số; dòng 61-74 `moneyFormatInput` chạy ở mỗi sự kiện `input` (dòng 473, và dòng 502 `input` + 503 `change` cùng gọi `onValue`); dòng 41-53 `moneyParse` bỏ chữ, chỉ giữ số thập phân 1-2 chữ số ("14,5" thành "14.5", đã có từ SMALLFIX C). `legacyMoneyParse` (26-39) hiểu tr/k nhưng không ai gọi.
- Máy chủ (đã hiểu đơn vị, không cần sửa): `db/money.py` là bộ đọc duy nhất. `parse_money` (tỷ, triệu, tr, củ, m, nghìn, k, "15tr5", "15 triệu 500 nghìn", đuôi đ/đồng/vnd) và `parse_price_answer` (giá thuê; thêm "14,5" thành 14,5 triệu và rơi về `parser.parse_price`). Giá thuê qua `db/validate.py:246-261` (`price_maybe_millions` khi 0 đến dưới 1.000, đây là chỗ "máy chủ hỏi lại theo triệu"); ngân sách khách `client_money` (51-59) và hoa hồng `commission_money` (62-72) qua `to_number(money=True)` = số thuần rồi `parse_money`; phí quản lý `listing_value` dòng 310-314 cũng `to_number(money=True)`. Bot dùng chính các hàm này (feat_listings, feat_intake, feat_deals).
- Hệ quả đo được: 57/87 ca của test đỏ trên main. 10tr hiện 10, 9,5tr hiện 95, 12tr5 hiện 125 (kiểm bằng Chromium thật).

## 2. Mọi ô tiền (dùng `type:'money'` + `moneyFormat`)
| Ô | Tệp:dòng | Đường gửi | Máy chủ đọc |
|---|---|---|---|
| Giá thuê (tạo + sửa căn) | pages-forms.js:223, 258 | `money(v)` = `moneyParse(v).value` (:80, :304) | `parse_price_answer` |
| Phí quản lý | pages-forms.js:260 | **`num(v)` (LISTING_NUMS, :299-304), không phải money()** | `to_number(money=True)` |
| Ngân sách tối thiểu/tối đa (khách) | pages-forms.js:540-541 | `money(v)` (:570) | `client_money` |
| Hoa hồng (tạo deal) | pages-forms.js:817 | `money(v)` (:824) | `commission_money` |
| Yêu cầu khách: giá min/max (bot khách) | pages-request.js:78-79 | `moneyParse(value).n` làm tròn (:43-47), điền sẵn `moneyFormat` (:62-63) | renter_rules |
| Hoa hồng (SỬA deal) | pages-lists.js:502 (ô tự viết, `data-money`) | gửi nguyên chữ gõ (:479-485), KHÔNG qua moneyFormat | `commission_money` |
Giá trị "cọc" là SỐ THÁNG (`deposit_months`), không phải ô tiền. Điện/nước (`electricity_price`) cũng không phải ô money (kiểu number).

Lỗi thứ hai tìm thấy, độc lập với lỗi đề bài: phí quản lý đi qua `num()`. Ô hiện "500.000", `Number("500.000")` = 500, nên phí 500.000 đ gửi đi là 500 và máy chủ nhận 500 đồng (chỉ chặn ngoài 0-20 triệu, 500 lọt). "2.500" gửi 2,5. Phải đi qua `money()` như giá thuê.

## 3. Hành vi cần có (hợp đồng của test)
1. Đang gõ (`input`): chữ ở lại trong ô nguyên văn, kể cả dấu cách ("10 triệu", "15 triệu 500 nghìn") và chữ có dấu (ê, ệ, ủ, đ). Con trỏ không được nhảy: bản thử của tôi đã lỡ làm "10tr" thành "10rt" vì `moneyFormatInput` đặt con trỏ theo số chữ số. Dấu cách cuối cũng không được bị cắt ("10 " rồi gõ "tr").
2. Rời ô (`change`/blur; forms.js dòng 503 đã gọi `onValue` ở `change`): hàm mới `TrueNestForms.moneyCommit(input)` đổi chữ có đơn vị thành số đầy đủ có chấm nhóm: 9,5tr thành 9.500.000, 12tr5 thành 12.500.000, 500k thành 500.000, "7.500.000đ" thành 7.500.000. Đọc được = `parse_money` đọc được. Không đọc được ("1.500tr", "15 triệu 1500 nghìn", "12tr abc", "abc") thì GIỮ NGUYÊN chữ, không bỏ mất gì, không bịa số.
3. `moneyParse(raw).value` (cái được gửi): đọc được thì là chuỗi số đồng đầy đủ ("12tr5" thành "12500000", `.n` = 12500000); không đọc được và có chữ thì trả nguyên chuỗi gõ (máy chủ tự trả lời như bot). Số thuần giữ như cũ: "14500000" giữ, "14,5" gửi "14.5", "145" gửi "145" (máy chủ vẫn hỏi lại theo triệu).
4. Bấm nút đáy khi con trỏ còn trong ô (chưa blur) vẫn gửi đúng số (mục 3 lo).
5. Bộ đọc JS phải khớp `db/money.py:parse_money` (bảng đơn vị UNIT_WORDS, chữ hoa/thường, "15tr5", "2tr500", đơn vị giảm dần, tối đa 3 chữ số đuôi). Gợi ý: một hàm `moneyRead` trong forms.js, một bảng đơn vị. Bẫy đã gặp khi thử: regex JS `\w`/`\W` không hiểu chữ có dấu, dùng `\p{L}` với cờ `u`; "7.500.000đ" (chỉ có đuôi tiền, không đơn vị) cũng phải đọc được.
6. Gợi ý "Giá trị dưới 1.000 đ..." (moneyHint) không được còn hiện sau khi "10tr" đã đổi thành 10.000.000. Giữ nguyên dòng `if (!isFinite(m.n) || m.n >= 1000) return '';` (test cũ ghim nó).
7. Mọi ô ở bảng mục 2 chạy cùng một đường (ô dùng `create()` tự có; ô sửa hoa hồng pages-lists.js:502 thấy mơ hồ, xem câu hỏi 3). Phí quản lý sửa sang `money()`.
8. KHÔNG đổi `inputmode="decimal"` và `pattern="[0-9.,]*"` (test SMALLFIX ghim), xem câu hỏi 1.
9. Bot = web: luật một nơi (`db/money.py`). Không thêm bộ đọc thứ hai ở Python. Bản JS chỉ để hiện số lúc rời ô; nếu JS không đọc được thì máy chủ vẫn nhận chữ nguyên và trả lời như bot.

## 4. Đối chiếu bot = web (trong test)
Mỗi mẫu gõ: kết quả của `db.validate.listing_value("price_vnd", ...)` khi đưa chữ nguyên (đường bot) bằng kết quả khi đưa giá trị ô gửi đi sau blur (đường web), gồm cả ca phải từ chối/hỏi lại. 25 mẫu (14 đọc được, 4 không đọc được, 4 số thuần đối tác, 3 số nhỏ). Thêm: bộ đọc chung cho ra đúng số chủ dự án (14 mẫu, xanh sẵn).

## 5. Số đo (test_money.py, 87 ca)
- main 21604db (C:\tmp\mny-base): 57 đỏ, 30 xanh. Xanh = đối tác số thuần, bộ đọc máy chủ, "10 vẫn bị hỏi lại", không lỗi trang.
- Bản thử tôi dựng ở C:\tmp\mny-proto (không phải sản phẩm, chỉ chứng minh test đạt được): 3 đỏ còn lại = "7.500.000đ" (2 ca, bản thử chưa đọc) và phí quản lý (kiểm cấu trúc). Tức 84/87 xanh.
- Chạy: `TN_TREE=<cây> python -m pytest .coord/money/test_money.py -q` (cần Playwright Chromium, không chạy được trong sandbox Codex).

## 6. Test cũ sẽ đổi ý (điều phối quyết, Codex không sửa)
- `tests/test_money_input.py` dòng 44: `letters` (`format('36tr000')`) đòi `digits == "36000"`. Đây chính là hành vi bị bỏ. Cần thay bằng đòi chữ ở lại (điều phối sửa khi nhận bản).
- `tests/acceptance/smallfix/test_sf_c_decimal_price.py` và `test_money_input.py:48-52` ghim inputmode decimal, pattern, dòng moneyHint: giữ nguyên, bản sửa không được làm chúng đỏ. Cũng cần chạy các test nhắc forms.js: clientbr_web, clientgender, dataloss, err1_clean (R26).

## 7. Câu hỏi chưa có quyết định (không tự chốt)
1. **Bàn phím.** Ô đang mở bàn phím số thập phân (chủ dự án quyết 19/10). Bàn phím này trên iPhone KHÔNG có chữ t, r, k: không gõ nổi "10tr". Muốn gõ chữ phải đổi `inputmode` sang text (kéo theo sửa 2 test SMALLFIX) hoặc thêm nút nhỏ "tr" / "k" cạnh ô. Chưa đo trên máy thật (nhóm C). Quyết: giữ bàn phím số + thêm nút đơn vị, hay chuyển bàn phím chữ?
2. **Số thuần có dấu thập phân ("14,5", "9,5") khi rời ô.** Máy chủ đọc là 14,5 triệu, nhưng SMALLFIX C cho ô giữ "14,5". Tôi để nguyên (không đổi lúc rời ô). Đổi thành 14.500.000 hay giữ?
3. **Ô sửa hoa hồng của deal** (pages-lists.js:502) tự viết, không có chấm nhóm lúc gõ; hiện đã gửi "14tr" nguyên chữ nên máy chủ đọc đúng. Có đưa vào cùng cách (chữ lúc gõ, số lúc rời ô) không?
4. **Bộ đọc giá thuê nuốt phần chữ thừa** (`parse_price_answer` rơi về `parser.parse_price`): "12tr abc" ra 12.000.000, "15 triệu 1500 nghìn" ra 15.000.000, "1.500tr" ra 1,5 tỷ, trong khi `parse_money` từ chối cả ba (hoa hồng, ngân sách, phí quản lý từ chối). Đầu docstring db/money.py tuyên bố "không bao giờ bỏ phần đã gõ". Ô web giữ chữ nguyên cho các ca này nên bot = web, nhưng giá thuê lưu 12 triệu cho "12tr abc". Chấp nhận (chưa ai kiểm) hay siết?
5. **Phí quản lý bằng số nhỏ.** "2" hoặc "2,5" lưu thẳng 2 đồng/2,5 đồng (không có `price_maybe_millions` cho ô này, validate.py:310-314). Có thêm câu hỏi lại như giá thuê không? (sửa db/validate.py, nằm ngoài lượt này nếu chưa quyết.)
6. **Đơn vị hiếm** "m" (10m = 10 triệu), "củ", "tỷ": web có hiểu hay chỉ tr/triệu/k? Test mặc định theo máy chủ (hiểu hết, giống bot).
7. **Lúc đang gõ có hiện xem trước** ("= 12.500.000 đ" dưới ô) không? Test không đòi; tôi để tuỳ chọn.

## 8. Tệp được sửa
`webapp/static/v2/forms.js` (chính), `webapp/static/v2/pages-forms.js` (phí quản lý qua `money()`). Mọi tệp khác cần báo trước. Không sửa test.

## 9. Quyết định mục 7 (2/11 VN)
Câu 1: giữ bàn phím số, thêm nút tr và k (lượt MONEY2). Câu 2: giữ "14,5". Câu 3: để nguyên. Câu 4: siết, từ chối phần không đọc được (MONEY2). Câu 5: thêm hỏi lại (MONEY2). Câu 6: theo máy chủ. Câu 7: không thêm.
