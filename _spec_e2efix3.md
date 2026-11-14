# Đặc tả E2EFIX3 — ba lỗi bot môi giới do sim E2E tìm ra (Z4, Z8, Z10)

Vòng 0, viết ngày 25/10/2026 trên main f030ddc. Test chấp nhận: `tests/acceptance/e2efix3/`
(tệp chấp nhận, luật R21: Codex không sửa, không đổi tên, không xfail).
Bằng chứng: `C:\tmp\e2e_run\latest-report.json` (Z4, Z8, Z10 đều CHƯA ĐẠT),
kịch bản `D:\TrueNest\TrueNestE2E\scripts\e2e\scenarios\z.py` (Z4 dòng 240-290, Z8 398-441, Z10 483-509).

## 0. Quyết định của chủ dự án (25/10/2026)
- **Q1:** dán bài mới khi bot đang chờ giá → bỏ bước sửa, nhận bài như căn mới.
- **Q1b:** coi là bài dán khi ngoài giá còn đọc được **≥ 2 trường** (bảng đo ở mục 3).
- **Q2:** câu cho nút cũ/lạ: "Nút này đã cũ, {pn} bấm Menu để làm tiếp giúp em nhé." + nút ☰ Menu.
- **Q3:** làm luôn trong lượt này cho câu hỏi giá lúc nhập căn mới, đo trước. **Đã đo: dính lỗi**
  (mục 3b).
- **Q4:** "-5tr" → từ chối và hỏi lại; sửa ở `db/money` nên áp cho cả bot và mini app.
- **Q5:** mini app không đổi gì ngoài tác động của Q4.
- Để sau (ngoài lượt): nhánh con lạ trong một tiền tố đã có handler (ví dụ `eve:<lạ>`), và bài
  dán kèm ảnh khi đang chờ giá.

Mọi câu mới gửi môi giới dùng xưng hô chung `db.brokers.broker_pronoun` (mẫu `{Pn}`/`{pn}`,
chữ đầu câu viết hoa, giữa câu viết thường), không viết cứng "anh", "anh/chị" hay "bạn".
Logic quyết định nằm trong hàm thuần ở `db/` (luật R24), tầng bot chỉ gọi.

---

## 1. Z4 — nút cũ hoặc nút lạ: phải tắt vòng quay và trả lời

### Hiện trạng (đã đọc code, đã đo)
- `bot.on_callback` (bot.py:974-1475) là chuỗi `if/elif` theo tiền tố, **không có `else` cuối**.
  Nút có tiền tố không khớp (ví dụ `zzz:khong-ton-tai`) không được `answer()` → nút quay mãi,
  môi giới không nhận được tin nào. Đo: test `test_unknown_button_is_acknowledged` đỏ vì
  `answer()` không được gọi lần nào.
- Nút liên môi giới của yêu cầu không còn: `feat_match.match_responses_view` (feat_match.py:1082-1090),
  `match_request_close` (538-547), `match_relay_prompt` (1105-1128) đều `answer()` rồi `return`
  im lặng khi không tìm thấy yêu cầu, khi người bấm không phải chủ yêu cầu, hoặc khi chưa phản hồi.
  Đo: 3 nút `mresp:view:…`, `mreq:close:…`, `mresp:msg:…` → 0 tin.
- Nút chọn nhanh của tin không còn (`editval:tg:<không tồn tại>:pets:yes:0`):
  `feat_listings._finish_edit` (1192-1211) biến mọi kết quả không ok, kể cả `kind == "not_found"`
  của `listing_rules.edit_listing_field` (db/listing_rules.py:338), thành lỗi trường → hiện
  "pets chưa hợp lệ. Bạn kiểm tra và nhập lại giúp em nhé." **không có nút**, lộ mã trường `pets`.

### Hành vi mong muốn
1. `bot.on_callback` có nhánh cuối cho mọi nút không khớp: gọi `answer()` đúng một lần, rồi
   gửi một tin ngắn (≤ 3 dòng) kèm `menu_button_keyboard()` (utils.py:34, nút "☰ Menu" `menu:home`).
   Câu đặt một chỗ, ví dụ hằng `STALE_BUTTON_TEXT` (câu khuyến nghị ở Q2), điền `{Pn}`/`{pn}` theo
   người bấm. Gửi bằng tin mới (`q.message.reply_text` hoặc `ctx.bot.send_message`), không sửa tin cũ.
   Trong nhóm (chat không phải `private`): chỉ `answer(text)` dạng thông báo nổi, **không** gửi tin
   vào nhóm (theo tiền lệ `bot.on_error`, bot.py:1506-1508).
2. Ba handler liên môi giới ở trên: khi yêu cầu không còn (hoặc người bấm không có quyền với nó),
   sửa tin bằng câu có sẵn `db.match.REFUSAL_TEXT_VI["expired"]` — "Yêu cầu này đã hết hạn rồi ạ."
   (db/match.py:763; feat_match.py:1059 đã dùng `REFUSAL_TEXT_VI["closed"]` theo cùng cách) kèm
   `menu_button_keyboard()`. Không nói lý do khác nhau giữa "không tồn tại" và "không phải của
   anh/chị" (không lộ thông tin yêu cầu người khác).
3. `_finish_edit`: `kind == "not_found"` → câu có sẵn "Tin này không còn nữa." (feat_listings.py:905,
   995, 1352) kèm `menu_button_keyboard()`. Các lỗi trường khác của bước sửa cũng luôn có nút thoát
   (xem Z8 mục 2). Không hiện mã trường nội bộ cho môi giới.

### Ca biên
- Nút bấm hai lần: `answer()` vẫn đúng một lần mỗi lần bấm.
- Nút đã có handler nhưng nhánh con không khớp (ví dụ `eve:<lạ>`, bot.py:1358-1367): **chưa ai kiểm**,
  không thuộc lượt này; ghi vào danh sách sau A+B.
- `hint:go:<gốc>` gọi lại `on_callback` với dữ liệu gốc: nhánh cuối không được chạy hai lần.
- Hai handler đăng ký riêng có `pattern` (bot.py:1563, 1566) không đổi.

---

## 2. Z8 — hỏi lại giá không có nút thoát

### Hiện trạng
- Câu hỏi đầu của bước sửa có nút "❌ Giữ nguyên" = `editcancel:<lid>:<page>:<filt>`
  (feat_listings.py:1030-1032), nhưng khi đọc không ra, `_handle_edit_answer` (1248-1254) gọi
  `reply_text(err)` **không có** `reply_markup`. Đo: "13", "abc", "0", "tám triệu rưỡi",
  "mười hai triệu" → câu "Giá này em chưa hiểu, anh ghi lại giúp em VD: 13tr ạ?" không nút.
  Cùng lớp (R23): mọi câu hỏi lại của `_validate_edit` (ví dụ số phòng ngủ "abc") cũng không nút.
- Lỗi thứ hai trong cùng check Z8: "-5tr" được lưu thành 5.000.000 vì bộ đọc tự do
  `parser.parse_price` (db/money.py:58-62) bỏ dấu trừ. Xem Q4.

### Hành vi mong muốn
1. Mọi câu hỏi lại của bước sửa (từ `_validate_edit` và lỗi trường từ `_finish_edit` khi trả lời
   bằng chữ) kèm đúng nút "❌ Giữ nguyên" `editcancel:<lid>:<page>:<filt>` của câu hỏi đầu.
   Gom nút này vào một hàm dùng chung cho cả `_prompt_edit_field` và câu hỏi lại.
2. Bấm nút đó từ câu hỏi lại đi qua `edit_cancel_cb` có sẵn (feat_listings.py:1338-1363): bỏ trạng
   thái `editing`, giá không đổi, tin "13tr" gõ sau đó không còn sửa giá.
3. Câu chữ hỏi lại giữ nguyên từng chữ (đã ghim bởi tests/acceptance/pronoun/test_pron_gate_r3.py).
4. (Theo Q4) "-5tr", "- 5tr": không lưu, hỏi lại kèm nút.

### Ca biên
- Hỏi lại nhiều lần liên tiếp: mỗi lần đều có nút.
- Đang ở chế độ xác nhận trước khi lưu (`confirming`): nút Giữ nguyên quay về bản tóm tắt
  (đã có trong `edit_cancel_cb`).
- "13" vẫn không được tự hiểu là 13 triệu (db/money.py:30-32, MIN_BARE_AMOUNT) — giữ nguyên.

---

## 3. Z10 — dán bài mới khi đang chờ giá: không được lấy giá trong bài

### Đường chạy (đã đọc, đã tái tạo bằng test)
`bot.on_text` bước 1b (bot.py:707-711) đưa **mọi** chữ vào `feat_listings._handle_edit_answer`
→ `_validate_edit("price_vnd", …)` (feat_listings.py:1048-1052) → `db.money.parse_price_answer`
(db/money.py:35) → không phải số tiền gọn → rơi xuống bộ đọc tự do `parser.parse_price`
(db/money.py:58-62) → tìm thấy "15tr" trong bài → ghi đè 12tr của tin cũ. Đo: giá thành 15.000.000.

**Không được bỏ bộ đọc tự do**: SMALLFIX vòng cổng 1 ghim "giá 8tr", "tầm 8tr", "8tr thương lượng",
"8tr/tháng" phải đọc ra 8tr (tests/acceptance/smallfix/test_sf_gate_r1.py:80-88). Lỗi nằm ở chỗ
bước sửa không phân biệt câu trả lời giá với một bài đăng mới.

### Tiền lệ có sẵn
- Bước nhập hoa hồng `feat_deals._handle_add_deal` (feat_deals.py:504-528): chữ không phải số tiền
  và dài/xuống dòng → nhả bước, báo "Em tạm gác bước nhập hoa hồng nhé…", trả `False` để
  `bot.on_text` đi tiếp như tin mới (bot.py:737-742).
- Tin chuyển tiếp luôn là tin mới, bỏ qua mọi trạng thái (bot.py:656-667).

### Hành vi mong muốn (mặc định theo Q1 = nhả bước, xử lý như bài dán mới)
1. Hàm thuần mới trong `db/listing_rules.py`, ví dụ `price_answer_is_new_post(text) -> bool`:
   đúng khi `money.looks_like_amount(text)` sai **và** `parser.parse_listing(text)["fields"]` có
   **≥ 2** trường tin ngoài giá trong {bedrooms, area_m2, primary_phone, district, street,
   building_name}. Không tính `property_type` (đo: "chủ nhà" bị đọc thành loại nhà).
   Số đo trên 17 câu mẫu (main f030ddc):
   | câu | trường khác giá | kết quả |
   |---|---|---|
   | bài Z10 (141 ký tự) | 4 (PN, m², SĐT, quận) | bài mới |
   | "15tr\n2PN Hải Châu 60m2" | 3 | bài mới |
   | "Căn 2PN Sơn Trà 15tr" | 2 | bài mới |
   | "2PN 15tr" | 1 | trả lời giá (15tr) |
   | "Giá mới 13tr nhé, chủ nhà vừa giảm cho khách thuê lâu" | 0 | trả lời giá (13tr) |
   | "13tr", "giá 8tr", "tầm 8tr", "8tr thương lượng", "tu 5tr den 7tr" | 0 | trả lời giá |
2. `bot.on_text` bước 1b: nếu `editing["field"] == "price_vnd"` và hàm trên đúng → bỏ `editing`,
   báo một dòng (theo mẫu bước hoa hồng, ví dụ "Em tạm gác bước sửa giá nhé, tin vừa dán em nhận
   như tin mới ạ."), rồi **đi tiếp** luồng thường của `on_text` (bộ gom tin `_buffers`,
   bot.py:798-821) như khi không có bước nào đang chờ. Tin đang sửa không đổi trường nào.
3. Chỉ áp cho trường giá. Bước sửa mô tả nhận chữ dài như cũ (có test đối chứng).

### Ca biên
- Bài dán chỉ một dòng ngắn "2PN 15tr": vẫn là trả lời giá (1 trường) — xem Q1b.
- Bài dán có ảnh (album): đường ảnh không đi qua `on_text`, **chưa ai kiểm**, ngoài lượt.
- Một lần dán tạo tối đa một tin mới.
- Đang `confirming` (tóm tắt trước khi lưu) mà dán bài: bước `confirming` (bot.py:696-699) chạy
  trước bước 1b, không đổi trong lượt này.

---

## 3b. Q3 — cùng lỗi ở câu hỏi giá lúc nhập căn mới (đã đo 25/10: DÍNH)
Đường chạy: `feat_intake._ask_missing` (feat_intake.py:1533) đặt `awaiting` cho `price_vnd`;
`bot.on_text` bước 1 (bot.py:701-705) đưa mọi chữ vào `feat_intake._handle_answer` (2041) →
nhánh giá (2071-2079) → `money.parse_price_answer` → bộ đọc tự do lấy "15tr" trong bài.
Đo: bản nháp chưa có giá nhận 15.000.000 từ bài dán; bài dán không vào bộ gom tin mới.
Test: `tests/acceptance/e2efix3/test_e3_q3_intake_price_paste.py` (2 strict xfail đỏ đúng lý do,
3 đối chứng xanh: "13tr", "8tr thương lượng", "Giá mới 13tr nhé, …").

Hành vi mong muốn: dùng **cùng hàm** `price_answer_is_new_post` của mục 3. Khi câu hỏi giá lúc
nhập đang chờ mà nhận bài dán → bỏ `awaiting` (và `optional_followup` nếu thuộc cùng tin), báo một
dòng, rồi `bot.on_text` đi tiếp luồng thường như tin mới (bộ gom tin). Bản nháp đang hỏi giữ
nguyên, không nhận trường nào từ bài dán. Cách làm gợi ý: `_handle_answer` trả về `False` khi nhả
(theo mẫu `feat_deals._handle_add_deal`) và bot.py bước 1 chỉ `return` khi kết quả không phải `False`.
Ca biên: bản nháp bị bỏ dở vẫn nằm ở trạng thái chờ như khi môi giới bỏ ngang câu hỏi hôm nay;
không xoá, không tạo thêm.

---

## 4. Tệp Codex được sửa
- `bot.py` — nhánh cuối của `on_callback`; nhả bước sửa giá ở `on_text` bước 1b.
- `feat_listings.py` — nút Giữ nguyên trên câu hỏi lại; `_finish_edit` xử lý `not_found` + nút thoát.
- `feat_match.py` — ba handler liên môi giới báo "hết hạn" thay vì im lặng.
- `feat_intake.py` — nhả câu hỏi giá lúc nhập khi nhận bài dán (Q3, mục 3b).
- `db/listing_rules.py` — hàm thuần nhận diện bài dán trong ô giá (dùng chung bước sửa và bước nhập).
- `utils.py` — chỉ nếu đặt hằng câu "nút cũ" ở đây (hoặc đặt trong bot.py).
- `db/money.py` — từ chối giá âm (Q4 đã quyết), áp cả bot và mini app qua `db/validate.py:249`.
- Test mới của Codex: chỉ thêm tệp mới trong `tests/` (ngoài `tests/acceptance/`).
Không đụng mini app (`webapp/`) trong lượt này (xem Q5).

Test liên quan phải chạy trước khi nộp (R26): `tests/acceptance/e2efix3`, `tests/acceptance/smallfix`,
`tests/acceptance/pronoun`, `tests/acceptance/regen/test_regen_outdated.py`,
`tests/test_xbroker_parity.py`, `tests/test_xbroker_close.py` (đo trên main: 61 passed, 13 xfailed).

---

## 5. Câu hỏi đã trình chủ dự án (giữ để tra; quyết định ở mục 0, 25/10)

- **Q1. Dán bài mới khi bot đang chờ giá (bước sửa).** (A) nhả bước sửa, nhận bài như tin mới —
  **khuyến nghị**, giống bước hoa hồng và tin chuyển tiếp; (B) giữ bước, hỏi lại "đây là giá hay tin
  mới?" kèm 2 nút (thêm một chạm, thêm một màn).
- **Q1b. Ngưỡng nhận diện bài.** (A) ≥ 2 trường tin ngoài giá — **khuyến nghị**, đo ở bảng mục 3;
  (B) luật bước hoa hồng: dài > 30 ký tự hoặc xuống dòng — đo: câu "Giá mới 13tr nhé, chủ nhà vừa
  giảm…" (53 ký tự) sẽ bị nhả nhầm, làm đỏ test đối chứng.
- **Q2. Câu cho nút cũ/lạ.** Khuyến nghị: "Nút này đã cũ, {pn} bấm Menu để làm tiếp giúp em nhé."
  (một dòng, nút ☰ Menu). Test không ghim câu chữ.
- **Q3. Cùng lỗi ở câu hỏi giá lúc nhập tin mới** (`feat_intake._handle_answer`,
  feat_intake.py:2071-2079 cũng gọi `parse_price_answer` và câu hỏi lại cũng không có nút):
  **chưa đo bằng test**. Khuyến nghị: không làm trong lượt này (luật khóa phạm vi 23/10), ghi vào
  danh sách sau A+B.
- **Q4. "-5tr" đang được lưu thành 5tr.** Khuyến nghị: từ chối và hỏi lại (có test, đang đỏ).
  Sửa ở `db/money.parse_price_answer` nên áp cả bot lẫn mini app (`db/validate.py:249`), đúng luật
  bot = web.
- **Q5. Mini app.** Ô giá trên web là ô riêng, không có trạng thái chờ ẩn, nên Z10 không xảy ra ở đó;
  Z4/Z8 là nút Telegram. Khuyến nghị: không đổi mini app ngoài tác động của Q4.

## 6. Ghi chú đo
- Test chấp nhận chạy bằng `--runxfail` trên main f030ddc (cả thư mục, sau khi thêm Q3):
  20 đỏ đúng lý do (AssertionError), 13 đối chứng xanh. Chạy thường: 13 passed, 20 xfailed.
- Bản phác sửa trong tiến trình (monkeypatch, không phải code sản phẩm) cho Z8 + Z10 làm xanh 18/19
  test của hai tệp đó; còn đỏ đúng một test giá âm (Q4, không phác). Z4 chưa phác.
