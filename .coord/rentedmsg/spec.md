# RENTEDMSG — môi giới gõ "căn X cho thuê rồi" (vòng 0, Opus, gốc main ea26d60, 11/11/2026)

Nguồn: Khanh báo 11/11 qua phiên bảo mật (SEC5, `tests/acceptance/sec5/spec.md` mục 2.4). Môi giới gõ tay
**"Căn Monarchy tầng 12 của mình cho thuê rồi nhé"**, bot trả **"Em nhận bài rồi! Đang đợi ảnh…"** như một bài đăng
mới. Ý môi giới là: căn Monarchy tầng 12 của tôi đã có người thuê, cập nhật giúp.

Test chấp nhận: `tests/acceptance/rentedmsg/test_rentedmsg.py` (người code không sửa, R21).

## 1. Đã xác minh trên main ea26d60 (đọc code + đo)

**Đường đi của câu này (đo bằng test, môi giới không có việc gì đang dở):**
1. `bot.py:770` `on_text` → `bot.py:937` gọi `db/paste_drafts.py:528` `route_intake`. Không nhánh nào khớp, rơi xuống
   `db/paste_drafts.py:679` trả `"context"`; vì không có bài nào đang mở, `on_text` đi tiếp.
2. `bot.py:1183` gọi `parser.py:2349` `intake_verdict` → `parser.py:2361` `is_rental_relevant`:
   - "cho thuê" nằm trong `RENTAL_INTENT_KEYWORDS` (`parser.py:2118`);
   - "căn" nằm trong `RENTAL_PROPERTY_KEYWORDS` (`parser.py:2124`) → `has_foreign_property` đúng;
   - hai tín hiệu ≥ 2 → `parser.py:2465-2468` trả **"listing"**. Không có luật nào nhìn chữ "rồi"/"đã".
3. `bot.py:1222` qua hạn mức đăng → `bot.py:1231` mở giỏ bài mới → `bot.py:1252` gửi "Em nhận bài rồi! Đang đợi ảnh…".
   Hết 5 giây, giỏ thành **bài giữ lại chỉ có chữ** (bảng paste drafts). Đo: 1 bài giữ lại, nội dung là câu của Khanh.
4. Lỗi phụ (đo): `parse_listing` đọc "tầng 12 … cho thuê" thành **giá 12 triệu** (`price_vnd = 12000000`). Nếu môi giới
   gửi ảnh sau đó, căn mới mang giá sai. Nằm trong `parser.py` (MULTICITY2 sắp giữ) → ghi cho PRICEFIX, không làm ở lượt này.

**Các cách nói khác** ("có khách thuê rồi", "đã chốt khách", "đã có người thuê", "da thue roi", "khách cọc rồi",
"is rented now", "has been rented out", "Căn A1205 có khách thuê rồi"): `intake_verdict` trả `not_rental`
("chưa đủ dấu hiệu bất động sản") → `feat_intake.py:1156` `maybe_offtopic_redirect` → câu "lạc đề". Không tạo bài,
nhưng cũng không giúp môi giới. Câu không dấu "Can Monarchy tang 12 cua minh cho thue roi nhe" đi đường bài mới như câu gốc.

**Không có chỗ nào trong code đọc câu "báo đã thuê" gõ tay** (tìm "cho thuê rồi", "đã thuê", "rented" trong luồng chữ).

**Các đường đánh dấu đã thuê đang có** (môi giới hiện chỉ báo được bằng nút):
| Lối vào | Nút / đường | Hàm |
|---|---|---|
| Bot, chi tiết căn trong danh sách | `rented:<id>:<trang>:<lọc>` (`bot.py:1879`) | `feat_listings.py:529` `mark_rented`: đổi trạng thái + mời Ghi deal + hỏi D7 "có phải khách {tên}?" (`feat_rented_by.py:18`) |
| Bot, thẻ trạng thái mở rộng | `setstatus:<id>:<trạng thái>:…` (`feat_listings.py:428`, xử lý `:483`) | cũng gọi D7 khi là rented (`:504`) |
| Bot, kết quả tìm kiếm | `qrented:<id>` (`bot.py:1885`) | `feat_listings.py:200` `mark_query_rented` — **không** mời Ghi deal, **không** hỏi D7 (lệch, ghi ở mục 6) |
| Bot, nhắc làm mới tin | `refresh_listing(claimed_status="rented")` | `db/listing_rules.py:858` |
| Mini app | `PUT /api/listing/{id}/status` (`webapp/server.py:438`) | `webapp/api.py:816` `set_status` |

Mọi đường đều qua **một hàm** `db/listing_rules.py:830` `change_listing_status`, kiểm chủ sở hữu ở máy chủ bằng
`db/gate.py:386` `usable_listing` (căn của người khác → `not_found`, không đổi gì). Test control xác nhận bấm giả nút
của người khác không đổi trạng thái.

## 2. Luật nhận diện "báo đã thuê"

Xét trên chữ đã bỏ dấu, chữ thường. Một tin là **báo đã thuê** khi đủ cả bốn:

**2.1 Có cụm báo đã thuê** (danh sách đầu, người code được thêm cụm cùng nghĩa):
- tiếng Việt: "cho thuê rồi", "đã cho thuê", "đã thuê", "được thuê", "thuê rồi", "có khách (thuê) rồi",
  "có người thuê (rồi)", "đã có khách/người thuê", "đã chốt (khách)", "chốt (khách) rồi", "khách chốt rồi",
  "đã cọc", "(khách) cọc rồi", "khách lấy rồi";
- tiếng Anh: "rented", "rented out", "has been rented", "leased", "is taken", "no longer available".

**2.2 Không có dấu hiệu chào thuê** như một bài đăng: không có giá kèm đơn vị (tr, triệu, k, usd, $, vnd, đ, million,
"/tháng", "/month"), không có diện tích (m2, m², sqm), không có số phòng ngủ (PN, phòng ngủ, BR, bed), không có số điện
thoại, và dài không quá 160 ký tự. Số tầng ("tầng 12", "12th floor"), mã căn ("A1205"), số phòng ("phòng 304")
**không** tính là giá. (Không dùng `price_vnd` của `parse_listing` vì nó đọc nhầm "tầng 12" thành 12 triệu — mục 1.4.)

**2.3 Không thuộc loại khác đã có luật:** không phải bài bán (`_is_sale_post` — "Bán… đang cho thuê 12tr" vẫn là bán),
không phải nhu cầu tìm thuê (`looks_like_renter_request`), không phải câu tìm kiếm (`search_step_applies` — "tin đã cho
thuê", "cho xem căn đã cho thuê" vẫn là **tìm** căn đã thuê).

**2.4 Chỉ tin gõ tay:** tin chuyển tiếp và chú thích ảnh giữ nguyên đường cũ (bài chuyển tiếp từ kênh có chữ "ĐÃ CHO
THUÊ" là bài của người khác, không phải lệnh của môi giới).

**Phân biệt với bài đăng thật có "cho thuê":** "Cho thuê căn 2PN The Monarchy tầng 12, 12tr/tháng, full nội thất…",
"Cho thuê căn Monarchy tầng 12 giá 13tr", "Cho thuê căn hộ Monarchy 70m2 2PN tầng 12" đều có giá/diện tích/số PN
→ trượt 2.2 → vẫn là bài đăng như hôm nay (test canh).

## 3. Bot làm gì khi nhận ra "báo đã thuê"

**KHÔNG BAO GIỜ** mở giỏ bài mới, giữ lại thành bài, xin ảnh, hay đổi bài đang chờ xác nhận.

**3.1 Đọc gợi ý trong câu:** tên toà (cùng bộ chuẩn hoá toà như lúc tạo căn, `location_fields.canonical_building`),
số tầng ("tầng/lầu/tang/lau N", "floor N", "Nth floor"), mã căn (chữ + số như A1205, hoặc "căn/phòng 1205"),
tên đường khi không có toà. Bộ đọc tầng phải đọc được câu không dấu ("tang 12") — `parse_listing` hiện không đọc được.

**3.2 Tìm căn của CHÍNH môi giới đó** (lọc `broker_id` ở máy chủ), trạng thái đang hoạt động: `submitted`, `uncertain`,
`negotiating`, `deposited`, `expired`; không nháp (Q3). Khớp:
- có toà → cùng toà (sau chuẩn hoá);
- có tầng → loại căn có tầng **khác**; căn chưa ghi tầng vẫn giữ;
- có mã căn → căn có `unit_number` trùng (bỏ hoa/thường, khoảng trắng) hoặc tin gốc chứa mã đó; mã không khớp → loại;
- không có gợi ý nào → 5 căn đang hoạt động mới nhất (Q2).

**3.3 Trả lời theo số căn khớp:**
- **1 căn:** thẻ ngắn (tên căn như trong danh sách + giá + quận) và **một chạm** "Đánh dấu đã cho thuê". Chạm đi **đúng
  đường của nút đang có** `mark_rented` (đổi trạng thái qua `change_listing_status`, mời Ghi deal khi đủ gói, hỏi D7).
  Kèm nút "Không phải căn này" mở danh sách căn.
- **Nhiều căn:** mỗi căn một nút (tối đa 5, mới nhất trước) + nút "Xem tất cả căn". Chạm căn nào là đánh dấu căn đó
  (một chạm; người code được thêm một bước xác nhận, test cho phép tối đa 2 chạm). Căn kia giữ nguyên.
- **0 căn:** nói không tìm thấy căn nào của môi giới khớp + nút mở danh sách căn (`menu:list…` hoặc mini app).
- **Căn khớp duy nhất đã ở trạng thái thuê:** nói căn đó đã được đánh dấu thuê; không đổi gì, không tạo gì.
- "cọc" → đánh dấu **đã cọc** `deposited` qua đường `setstatus` (Khanh quyết Q1).
- **Không nêu căn nào** → tối đa 5 căn đang hoạt động mới nhất, mỗi căn một nút + nút mở cả danh sách (Khanh quyết Q2).

**3.4 Ràng buộc nút (test ghim, mục 4 của file test):** mỗi căn được đề nghị có **đúng một** nút mang mã căn
(`listing_id`) trong callback; nút huỷ/không/xem danh sách **không** mang mã căn. Mã căn của môi giới khác không bao giờ
xuất hiện. Quyền luôn kiểm lại ở máy chủ khi chạm (đường cũ đã làm).

**3.5 Khi đang có việc dở:**
- thẻ tóm tắt đang chờ xác nhận (`confirming`): vẫn nhận ra báo đã thuê, thẻ chờ giữ nguyên chữ/giá/ảnh (test có);
- đang trả lời một câu hỏi trường (`awaiting`), bước có hướng dẫn (`guided`), giỏ ảnh đang mở, hoặc mọi luồng chữ trong
  `unrelated_flow` (`bot.py:875`): **giữ đường cũ** (không chặn), tránh cướp câu trả lời. Xem Q5.

## 4. Chỗ đặt code (đề xuất, tránh tệp đang bị giữ)

- **Mới** `db/rented_notice.py` (hàm thuần, dùng chung bot + web): `read_notice(text) -> None | {"status": "rented"|
  "deposited", "building", "floor", "unit", "street"}` và `find_targets(broker_id, notice) -> {"live": [...],
  "already": [...]}`. Không gọi AI.
- **Mới** `feat_rented_msg.py`: soạn tin + nút cho 3.3, dùng lại callback có sẵn (`rented:<id>:0:s:a`,
  `setstatus:<id>:deposited:0:s:a`, `menu:list:0:s:a`). Không thêm callback mới nếu không cần.
- **Sửa** `bot.py` `on_text`: một lời gọi ngay trước `paste_drafts.route_intake` (`bot.py:937`), trong khối
  `if not unrelated_flow`, chỉ khi không `awaiting`/`guided`/giỏ ảnh và tin không phải chuyển tiếp.
- **Không đụng:** `parser.py`, `feat_intake.py` (MULTICITY2 2b/2c sẽ giữ sau lượt này), `broker_offtopic.py`,
  `db/descsrc.py`, `db/rawdesc.py`, `listing_ai.py` (SEC5 đang giữ). Câu được nhận ra trước khi tới các tệp đó nên không
  cần sửa chúng. Nếu người code thấy buộc phải đụng → dừng, báo điều phối.

## 5. Bot = mini app

Mini app không có ô gõ chữ tự do cho môi giới, nên **không có đường tương ứng** để làm ở lượt này. Phần dùng chung đã
bảo đảm: tìm căn ở `db/rented_notice.find_targets` (nếu sau này mini app có ô "báo đã thuê" phải gọi đúng hàm này),
đánh dấu qua `change_listing_status` (cùng hàm với `PUT /api/listing/{id}/status`), câu hỏi D7 cùng bộ ứng viên.

## 6. Quyết định của Khanh (popup 11/11)

- **Q1. "Đã cọc / khách cọc rồi" → đánh dấu ĐÃ CỌC** (`deposited`, qua đường `setstatus:<id>:deposited:…`), không phải
  đã thuê. Test chỉ chấp nhận đã cọc.
- **Q2. Câu không nêu căn nào** ("Cho thuê rồi nhé") → hiện **tối đa 5 căn đang hoạt động MỚI NHẤT** của chính môi giới,
  mỗi căn một nút, kèm nút mở cả danh sách căn. Có test (đỏ trên main).
- **Q7. Nút `qrented`** ở kết quả tìm kiếm (không mời Ghi deal, không hỏi D7): **lượt nhỏ riêng sau**, không làm ở RENTEDMSG.
- **Khanh duyệt mặc định 11/11** cho Q3–Q6:
  - Q3. Nháp / thiếu thông tin (`draft`, `pending_info`) **không** được đề nghị (test Q2 kiểm nháp không hiện);
  - Q4. Tin chuyển tiếp có chữ "đã cho thuê": **giữ đường cũ** (test canh);
  - Q5. Đang trả lời một trường / bước hướng dẫn / giỏ ảnh đang mở: **giữ đường cũ**;
  - Q6. Câu trộn "căn này thuê rồi, căn kia giá 14tr": có giá → **vẫn là bài đăng** như hôm nay.
- **Lỗi phụ (không cần quyết, cần chỗ):** "tầng 12 … cho thuê" đọc thành giá 12 triệu (mục 1.4) → ghi cho PRICEFIX /
  sau MULTICITY2.

## 7. Test chấp nhận và số đo trên main ea26d60

`LISTING_AI=0 python -m pytest tests/acceptance/rentedmsg -q -n 2`
→ `22 failed, 8 passed, 5 subtests passed` (vòng 0b, sau quyết định Khanh).
- Đỏ (14 test + 8 biến thể câu, đều AssertionError đúng lý do): câu gốc; 8 cách nói (có/không dấu, en); mã căn A1205;
  cọc thành đã cọc; câu không nêu căn ra 5 căn mới nhất (không nháp, không căn người khác); D7 chạy sau chạm; tầng lọc còn 1 căn; thẻ chờ không bị đụng; nhiều căn cho chọn; không nêu tầng ra mọi căn trong
  toà; 0 căn + lối vào danh sách; môi giới chưa có căn; căn đã thuê không tạo gì; căn người khác không bao giờ hiện;
  hai người cùng toà chỉ hiện căn mình.
- Xanh và phải giữ xanh (6 canh + 1 control, 5 biến thể canh): bài đăng thật có "cho thuê" + giá/m²/PN vẫn là bài;
  câu lạc đề như cũ; "tin đã cho thuê" vẫn là tìm kiếm; nhu cầu tìm thuê vẫn mời thêm khách; bài bán có người đang thuê
  vẫn bị từ chối; tin chuyển tiếp không đánh dấu gì; bấm giả nút căn người khác không đổi gì.

## 8. Cổng 1 (Opus, 11/11): bốn hành vi đột biến cho thấy chưa có test ghim

Đột biến trong tiến trình trên bfe6a46 (R3, R4, R9, R10) để cả bộ 22 test xanh. Thêm lớp `TestGate1` (4 test):
- **R3 phủ định:** câu có cụm báo thuê nhưng bị phủ định ("chưa được thuê", "còn trống, chưa có người thuê",
  "không phải đã cho thuê", "is not rented yet") là căn **còn trống** → không phải tin báo: không nút nào mang mã căn,
  căn giữ trạng thái, không chạy D7. Bot đi đường cũ (không ghim là bài hay lạc đề).
- **R4 chỉ có giá:** "The Monarchy tầng 12, 12tr/tháng, đã cho thuê rồi", "… giá 13 triệu cho thuê rồi" (không PN,
  diện tích, SĐT) → theo 2.2 + Q6, có giá là **bài đăng** như hôm nay (bài giữ lại / thẻ chờ / giỏ bài), không đề nghị căn.
- **R10 dài > 160 ký tự:** đoạn kể dài có "đã cho thuê", không giá/PN/SĐT/diện tích → không phải tin báo
  (quyết định an toàn: không đề nghị căn, căn giữ nguyên; đường cũ xử lý tiếp, không ghim là bài).
- **R9 căn đã thuê:** căn khớp duy nhất đã `rented` → câu trả lời **nêu căn đó** (tên toà) và không nói "chưa thấy /
  không có căn"; không nút đánh dấu lại. Kiểm ý, không nguyên câu (G10).
