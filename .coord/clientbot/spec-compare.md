# Đặc tả lượt COMPARE: màn so sánh đề xuất cho khách thuê (31/10/2026)

Mẫu đã duyệt: mẫu D (`ui/mock-compare-2026-10-29/`). Bản dò: `.coord/clientbot/compare-scan-2026-10-31.md`.
Test chấp nhận: `tests/acceptance/compare/` (R21: Codex không sửa, không skip, không xfail). Đột biến: `tests/acceptance/compare/MUTATIONS.md`.

Khách thuê mở một màn, thấy các môi giới đã đề xuất và mọi căn họ gửi, so sánh trực tiếp, đánh dấu những môi giới muốn liên hệ. Lượt này chỉ **ghi lại lựa chọn**. Không ai được báo, không lộ liên hệ nào.

## 1. Hành vi

### 1.1 Một màn, hai kiểu xem
- Đường dẫn `/v2/offers/<id>`, `startapp` là `o_<12 hex>` (id `rr:<12 hex>`). Mở vào kiểu **Theo môi giới**, đổi sang **So sánh** bằng hai nút trên đầu trang. Không có bước thả tim; so sánh trực tiếp mọi căn.
- Đầu trang: ba viên tóm tắt (N môi giới, N căn, N đã chọn) và dòng nhắc.
- Theo môi giới: mỗi khối có chữ cái đầu trên ô màu, tên, dòng "2 căn · từ 11 triệu · khớp 5/5", nút tích, rồi các căn của người đó (ảnh nhỏ, tiêu đề, giá, khớp).
- So sánh: bảng cột theo căn, dòng theo tiêu chí Giá/tháng, Khớp, Khu, Diện tích, PN·WC, Cọc, Nội thất, Thú cưng, Trống từ. Cột nhãn ghim trái. Ô tốt nhất (giá thấp nhất, khớp cao nhất, diện tích lớn nhất) do **máy chủ** quyết trong `best`. Đầu mỗi cột có nút tích theo môi giới của cột: tích ở một cột là tích cả môi giới đó, kể cả ở kiểu xem kia.
- Chạm một căn: tờ ngắn (ảnh, tiêu đề, thông số, giá + cọc, dòng môi giới, dòng "giá tốt hơn" nếu có, nút "Xem chi tiết căn", nút "Bỏ chọn <tên>" nếu đang tích). Chi tiết căn là trang riêng `/v2/offers/<id>/home/<key>`, quay lại bằng BackButton của Telegram, không có nút đáy, không có liên hệ.

### 1.2 Thứ tự (một luật duy nhất, cả cột và khối)
- Căn còn hàng xếp trước. Trong đó: khớp giảm dần (không có số khớp xếp sau cùng), rồi giá tăng dần, rồi môi giới đề xuất sớm hơn, rồi thứ tự môi giới tự xếp trong `listing_ids`.
- Khối môi giới: khớp tốt nhất của khối giảm dần, rồi giá thấp nhất của khối tăng dần, rồi đề xuất sớm hơn. Khối hết sạch căn xếp cuối. Trong khối, căn xếp theo đúng luật trên.
- Thứ tự cứng trong mẫu D1 (`gen_d.py` dòng 59) là lỗi của mẫu, không chép.

### 1.3 Chọn và xác nhận
- Khách chọn **không giới hạn** số môi giới. Thấy tên và chữ cái đầu, không thấy liên hệ nào.
- Nút đáy tự vẽ "Liên hệ N môi giới" hiện khi N ≥ 1, ẩn khi N = 0, là nút duy nhất, rộng hết khung, chừa safe-area theo `CLAUDE.md`.
- Ba chạm: tích, nút đáy, xác nhận. Đây là **ngoại lệ có chủ ý** của luật ≤ 2 chạm; ghi vào bản đồ trang. Tờ xác nhận nêu đúng tên những người đã chọn, có nút Huỷ (giữ nguyên lựa chọn, không ghi gì). Dùng tờ của `ui2.js`, không dùng `showConfirm`, vì phải liệt kê tên; ghi lý do này vào commit (luật B12).
- Trước xác nhận bỏ chọn được ở cả hai kiểu xem và trong tờ ngắn. Sau xác nhận không rút lại được: môi giới đó hiện nhãn đã chọn, không còn nút tích, không có "Bỏ chọn". Những môi giới khác vẫn chọn thêm được.
- Sau xác nhận hiện câu của `offer_intent_saved` trong `[data-intent-saved]`: đã ghi lại lựa chọn, bước tiếp theo là gì, không hứa thời điểm. Gợi ý tiếng Việt: "Đã ghi lại lựa chọn của bạn. Bước tiếp theo là xác nhận số điện thoại để mở liên hệ; môi giới chưa nhận được thông báo nào."
- Nhãn trên môi giới đã chọn (`offer_contacted_label`) gợi ý "Đã chọn liên hệ". **Không dùng "Đã gửi liên hệ" của mẫu.**

### 1.4 Căn đổi trạng thái sau khi đề xuất
| Tình huống | Hiển thị |
|---|---|
| `submitted`, `uncertain`, `active` có giá | Còn hàng |
| Có dòng trong DB, trạng thái khác (`rented`, `deposited`, `expired`, `deleted`, `draft`, `pending_info`) | Mờ, nhãn "đã cho thuê" (`offer_gone_label`), cuối danh sách và cuối khối, `fit` null, không tính vào đếm, "từ giá", khớp tốt nhất, `best`, không có câu "giá tốt hơn" |
| Dòng không còn trong DB | Ẩn |
| Trong `struck_listing_ids` sau khi khách sửa yêu cầu | Ẩn, trang chi tiết 404 |
| Căn còn hàng nhưng đã mất giá | Ẩn (suy diễn, xem mục "Điều phối cần xem" số 3) |
| Môi giới không còn căn nào hiện | Khối biến mất |
| Môi giới bị khoá tài khoản (`spam_strikes.banned = 1`) | Ẩn cả khối và mọi căn của họ, không tính vào `summary`, `best`, số đếm; trang chi tiết căn của họ 404; ghi ý muốn tới họ bị từ chối như mã lạ (xem 2.5). Không chữ nào nói lý do |
| Môi giới đang bị phạt 7 ngày (`brokers.refresh_cooldown_until` còn hạn) | Vẫn hiện như bình thường, chọn được. Phạt này chỉ chặn họ gửi đề xuất mới |
| Môi giới còn khối nhưng toàn căn mờ | Giữ khối, xếp cuối, `selectable` false, chọn thì 409 `broker_unavailable` |
| Đề xuất đến sau khi khách đã chọn | Vẫn hiện, chọn thêm được |

Giữ chỗ không kèm căn (`listing_ids='[]'`) không phải đề xuất, không hiện.
`count` của khối chỉ đếm căn còn hàng; căn mờ vẫn nằm trong `home_keys`.

### 1.5 Yêu cầu đã đóng hoặc hết hạn
Chỉ xem: vẫn thấy mọi đề xuất, có dải `[data-read-only]` nói lý do, không có nút tích, không có nút đáy, `selectable` false hết. Ghi lựa chọn trả 409 `{"error":"read_only","why":"closed|expired","text":...}`. Hết hạn tính cả khi `expires_at <= now` mà trạng thái chưa kịp đổi.

## 2. Hợp đồng máy chủ

Tệp logic mới `renter_offers.py` (R24: không import `telegram`, `webapp`, không import `share`). `webapp/api_renter.py` chỉ nối mỏng ba hàm `get_offers(tg_id, request_id)`, `get_offer_home(tg_id, request_id, offer)`, `post_contact(tg_id, request_id, body)`, thân hàm phải gọi `renter_offers.` và không chứa `sorted(`, `price_vnd`, `broker_id`, `listing_ids`.

`renter_offers.py` phải có: `fit_score(listing, fields, today)`, `fit_criteria(listing, fields, today)`, `cheaper_by_vnd(listing)`, `broker_color(key)`, `offers_page(row, now)`, `home_page(row, key, now)`, `save_contact(row, keys, now)`.

### 2.1 Tuyến
```
GET  /api/renter/offers/{request}              role="renter"
GET  /api/renter/offers/{request}/home/{offer} role="renter"
POST /api/renter/offers/{request}/contact      role="renter"   (không idempotent=True)
```
- Xác thực y hệt REQEDIT: chữ ký token bot bán (`RENTER_BOT_TOKEN`), thiếu token thì 503 `renter_auth_not_configured`, không có demo, không tạo dòng `brokers`, không tính lượt thử.
- `_ownership_ok` áp dụng cho cả tuyến renter: tham số không được tên `{listing}`, `{client}`; thân POST không được chứa `listing_id(s)`, `client_id`. Thêm `"offer"` vào `UNOWNED_PARAMS` (`webapp/server.py:163`). Thân POST chỉ có `broker_keys`.
- Quyền sở hữu: `renter_rules.owned_request(tg_id, request_id)`. Người lạ, yêu cầu không tồn tại, mã căn lạ, mã của yêu cầu khác, id căn thật: đều 404 `{"error":"not_found"}` đúng thân đó.

### 2.2 Mã con
Bảng `renter_offer_codes(request_id, kind 'broker'|'home', target, code UNIQUE, UNIQUE(request_id, kind, target))`. Mã ngẫu nhiên (`secrets`), tạo lúc đọc đầu tiên bằng `INSERT OR IGNORE`, ổn định qua các lần đọc, khác nhau giữa các yêu cầu. Không bao giờ đưa `broker_id` hay id căn thật ra JSON.

### 2.3 GET màn chính
```
{request:{id, language, status, read_only, reason:null|"closed"|"expired", reason_text, days_left},
 summary:{brokers, homes, contacted},
 brokers:[{key, name, initial, color, home_keys, count, from_price_vnd, meta_text, best_fit, selectable, contacted}],
 homes:[{key, broker_key, title, thumb, price_vnd, price_text, fit, fit_text, deposit_text, area_m2, area_text,
         rooms_text, area_label, furnishing_text, pet_text, available_text, gone, status_text,
         cheaper_by_vnd, cheaper_text, cheaper_short}],
 best:{price:[keys], fit:[keys], area:[keys]},
 texts:{...}}
```
- `summary.brokers` đếm mọi khối đang hiện; `summary.homes` chỉ đếm căn còn hàng.
- `best`: chỉ tính căn còn hàng; hoà thì mọi căn hoà đều có; rỗng nếu dưới 2 căn hoặc mọi căn bằng nhau; căn không có diện tích không dự dòng diện tích.
- `area_text` là "<số> m²", thiếu thì "—".
- `deposit_months` lưu dạng số thực sau kiểm hợp lệ: 2.0 phải in "2", không in "2.0" (đo trên dữ liệu test). `deposit_text` thiếu thì "—".
- `color` thuộc `blue|orange|purple|red|green|teal`, `broker_color(key)` là băm của mã, không theo vị trí.
- `title` (chủ dự án quyết 31/10): chỉ hiện tên toà khi `building_name` khớp danh mục toà Đà Nẵng sẵn có, và hiện **tên chuẩn của mục danh mục** (`buildings.find_building(text)["name"]`, danh mục `data/building_catalog.json`), không bao giờ in lại chữ gốc, vì `find_building` khớp cả khi chữ có thừa phần khác ("Monarchy A1502"). Không khớp hoặc rỗng thì tiêu đề là loại nhà + số PN + khu, theo ngôn ngữ của yêu cầu (ví dụ "Căn 2PN Sơn Trà"). Mã như "A1502", "B12" không xuất hiện ở bất kỳ đâu trong JSON. Chỉ áp ở màn khách; không sửa bộ đọc. `db.listing_rules.listing_display_name` không dùng lại được: nó in thẳng `building_name` và chỉ có tiếng Việt. `parser.parse_building` (parser.py:671) có thể đặt mã căn vào `building_name`, đã đo: "căn A1502 Monarchy" cho "A1502".
- `name` đi qua `renter_rules.redact_phones`; rỗng thì dùng `offer_broker_fallback`. `initial` là chữ cái đầu của tên đã che.
- `language` của yêu cầu quyết định mọi chữ; lạ thì tiếng Anh.

### 2.4 GET chi tiết
`{"home":{...các trường trên, photos:[url], amenities:[nhãn], floor_text, direction_text, baths_text, fee_text, electric_text, water_text, contact_note}, "texts":{...}}`.
Căn mờ vẫn 200 với `gone:true`. Căn bị gạch 404.

### 2.5 POST contact
Thứ tự kiểm: chủ sở hữu (404) → chỉ xem (409 `read_only`) → thân sai (400 `{"error":"bad_field"}`: phải là danh sách chuỗi không rỗng, tối đa 50, bỏ trùng) → có mã lạ **hoặc mã của môi giới bị khoá tài khoản** (404 `{"error":"not_found"}` y hệt, không lộ lý do, **không ghi dòng nào**, kể cả các mã hợp lệ cùng danh sách) → có môi giới hết căn (409 `{"error":"broker_unavailable"}`, không ghi dòng nào) → ghi.
Trả 200 `{"ok":true,"added":<số dòng mới>,"text":<offer_intent_saved>, ...toàn bộ trang như GET}`. Gửi lại: `added` 0, `created_at` giữ nguyên.

### 2.6 Dữ liệu (thêm, không đổi cái cũ)
- `db/renter.py` trong `migrate` (chạy lại được): `renter_contact_intents(request_id, broker_id, status TEXT NOT NULL DEFAULT 'pending', created_at REAL NOT NULL, PRIMARY KEY(request_id, broker_id))`; cột `status` để CB3 dùng; và `renter_offer_codes`.
- `db/renter.py`: `add_contact_intents(request_id, broker_ids, now)` trả số dòng mới; `contact_intents(request_id)` trả danh sách `broker_id`.
- `db/match.py`: một hàm đọc mới `offers_for_requests(match_request_ids)`; mọi `match_request_ids` của yêu cầu, chỉ dòng `listing_ids != '[]'`. Không đổi hàm cũ trong `db/match.py`, `db/listings.py`.

## 3. "Khớp x/5"

Hàm thuần `renter_offers.fit_score(listing, fields, today) -> int | None`; `listing` có `parsed`, `status`; `fields` là `parsed_fields` của yêu cầu; `today` là `YYYY-MM-DD` theo giờ Việt Nam. **Không dùng** `db.matching.score`, `raw_score`, `match_scores` đã lưu, không thưởng ảnh, độ đầy đủ, độ mới. Tính lúc đọc, nên đổi ngay khi khách sửa yêu cầu, không chờ cửa sổ 5 phút.

Chỉ tính tiêu chí khách **có nêu**. Dựa trên cách đọc sẵn có: `_criteria_from_fields`, `edit_view`, `matching._accepts_bedroom` (truyền `property_type` None để loại nhà không tính hai lần), `_area_matches_any`, `_excluded_area_matches`, `listing_codes.availability`.

| Tiêu chí (`key`) | Trọng số | Tính khi | Đủ 1 | Một nửa 0,5 | 0 |
|---|---:|---|---|---|---|
| `price` | 3 | có giá tối đa hoặc tối thiểu | min ≤ giá ≤ max | max < giá ≤ max × 1,10; giá < min; căn thiếu giá | giá > max × 1,10 |
| `bedrooms` | 3 | có `accepted_bedrooms` hoặc `bedrooms` | số phòng nằm trong lựa chọn | căn thiếu số phòng | khác |
| `area` | 2 | có `areas` hoặc `excluded_areas` | trong khu chọn và không bị loại | căn thiếu quận và phường | bị loại hoặc ngoài khu |
| `property_type` | 1 | khách có nêu | đúng loại | căn thiếu loại | khác loại |
| `move_in` | 1 | khách có ngày vào ở | trống ngay, hoặc ngày trống ≤ ngày vào ở | chưa rõ ngày | trống sau ngày vào ở |
| `pets` | 1 | `pets == 'allowed'` | `allowed` | `small_only`, `ask`, căn không nói | `not_allowed` |

Công thức: `x = làm tròn nửa lên của 5 × điểm đạt / tổng trọng số` (2,5 thành 3, không dùng `round()` của Python). **Nếu có tiêu chí nào dưới 1 thì x tối đa 4**: 5/5 nghĩa là mọi điều khách nêu đều đạt rõ ràng. Không nêu gì: `None`. Không có sàn: x có thể là 0.
So giá bằng số nguyên `giá × 10 ≤ max × 11`, không dùng 1.1 dấu phẩy động (16,5 triệu với max 15 triệu là đúng biên).

Ca kiểm với max 15tr, 2PN, Hải Châu: 14tr → 5; 15tr → 5; 15,5tr → 4; 16,5tr → 4; 16,6tr → 3; thiếu giá → 4; 3PN → 3; sai khu → 4; giá xa + sai phòng → 1; sai cả ba → 0.
`fit_criteria` trả danh sách `{key, weight, fit}` của tiêu chí có nêu. Căn mờ có `fit` null.

### 3.1 Lý do cạnh x/5 (chủ dự án quyết 01/11/2026)
Ví dụ nguyên văn: "Khớp 4/5 · Thú cưng: phải hỏi".
- **Nguồn duy nhất** là `fit_criteria`: lý do là các dòng có `fit < 1`, đọc từ chính danh sách đó trong cùng lần gọi tính `fit_score`; không tính lại ở chỗ khác, nên số và lý do không thể lệch nhau. `fit` 0,5 đọc là **phải hỏi** (`ask`, gồm thiếu dữ liệu), `fit` 0 đọc là **chưa khớp** (`miss`).
- **Tối đa 2 lý do** mỗi căn, xếp xấu nhất trước: `miss` trước `ask`, rồi trọng số cao trước, rồi theo thứ tự bảng ở mục 3 (price, bedrooms, area, property_type, move_in, pets). Lý do: dòng "Khớp x/5 · khu" ở thẻ căn (khổ 390px, ảnh 52px) và ô bảng so sánh chỉ đủ chỗ cho hai cụm ngắn; quá 2 thì bỏ phần dư, không hiện "+N". Cụm cho phép xuống dòng, không được gây cuộn ngang.
- **Không hiện lý do** khi `fit` là `None` (khách không nêu gì), khi 5/5 (mọi tiêu chí = 1), và với căn mờ.
- **Dữ liệu** thêm vào mỗi phần tử `homes[]` (thêm, không đổi cái cũ): `fit_gaps` = danh sách `{key, state: "ask"|"miss", text}` (rỗng khi không hiện), và `fit_reason_text` = các `text` nối bằng " · ", `null` khi rỗng. `text` = "<nhãn tiêu chí>: <trạng thái>" theo ngôn ngữ của yêu cầu. `fit_text` giữ nguyên ("Khớp 4/5"); giao diện nối `fit_reason_text` sau nó ở thẻ căn, tờ ngắn, chi tiết và ô "Khớp" của bảng.
- **Chữ** (đủ 5 ngôn ngữ, thêm vào `OFFER_KINDS`, **không** thêm vào `PUBLIC_MINIAPP_TEXT_KINDS`, vẫn đúng 12 khoá): `offer_crit_price`, `offer_crit_bedrooms`, `offer_crit_area`, `offer_crit_property_type`, `offer_crit_move_in`, `offer_crit_pets` (nhãn, ví dụ "Thú cưng"), `offer_state_ask` ("phải hỏi"), `offer_state_miss` ("chưa khớp"). Không rơi về tiếng Việt hay tiếng Anh ở ngôn ngữ khác.
- Test: `tests/acceptance/compare/test_compare_fit_reason.py`.

## 4. Câu "có môi giới đang đăng giá tốt hơn"
- Dữ liệu từ đúng một trường `cheaper_by_vnd` do đúng một hàm trả: `renter_offers.cheaper_by_vnd(listing)`, tham số đầu tên `listing`, nhận dòng căn, thân chỉ `return None`. Luôn gọi qua tên toàn cục của module để vá được. Không có logic so sánh hai môi giới, không tham chiếu `find_potential_duplicates`, hash ảnh, `duplicate_of`.
- Khi có giá trị: `cheaper_text` (`offer_cheaper`, slot `{gap}`, có chữ thương lượng), `cheaper_short` (`offer_cheaper_short`), `gap` in bằng `money(triệu, lang, short=True)`. Không tên, không giá của môi giới khác. Giao diện: dòng `[data-cheaper]` ở thẻ căn, chi tiết, tờ ngắn; dòng bảng `[data-row-negotiate]`.
- Khi `None`: hai trường text là `null`, `texts` **không** chứa `offer_row_negotiate` hay nhóm câu này, không chữ nào của câu rơi vào JSON hay DOM. `offer_row_negotiate` chỉ vào `texts` khi có ít nhất một căn có giá trị. Căn mờ luôn `None`.

## 5. Riêng tư
JSON của cả ba tuyến không được chứa, ở bất kỳ độ sâu nào: số điện thoại, zalo, facebook, username, telegram id, số nhà, đường, kiệt, số căn, chữ gốc của môi giới (`raw_text`, `description`, `highlights`, `view_note`, `area_landmark`), `parsed`, `photo_file_ids`, `match_scores`, id thật.
- **Không dùng lại `webapp/share._facts`**: nhãn chỉ tiếng Việt, trả nguyên `p`, id thật và mô tả, gọi thêm thị trường và bản đồ; R24 cấm import từ `webapp`. Tự viết danh sách cho phép trong `renter_offers.py`, dùng `schema.normalize_parsed`, `listing_codes.label(field, value, lang)`, `listing_photos.list_entries`/`web_url`, `photos.thumb_url`. Không dùng thanh liên hệ của `/s/`.
- `listing_codes.label` trả lại nguyên giá trị khi gặp mã lạ, nên tiện ích, nội thất, thú cưng, hướng phải lọc **chỉ mã đã biết**; mã lạ bỏ hẳn.
- `building_name` chỉ đi vào JSON qua `title` theo luật ở 2.3 (chỉ tên chuẩn trong danh mục).

## 6. Chữ
- `renter_text.OFFER_KINDS` (tuple) gộp vào `KINDS`, đủ 5 ngôn ngữ, ít nhất các kind trong `REQUIRED` của `test_compare_text_bot.py`. Slot mới thêm vào `SLOTS_EXAMPLE`: `x`, `n`, `gap`, `date`, `beds`, `baths`, `name`, `price` (cái nào chưa có). `offer_block_meta` dùng `{n}`, `{price}`; `offer_rooms` dùng `{beds}`, `{baths}`; `btn_unselect` dùng `{name}`; `offer_avail_from` dùng `{date}`; `offer_deposit_months` dùng `{n}`.
- `texts` gửi cho trang là các kind của màn, ngôn ngữ của yêu cầu. Chữ cần số do JS điền (`btn_contact_n`) giữ nguyên `{n}` trong `texts`.
- `/api/renter/texts/{feature}` thực ra nhận mã ngôn ngữ, trả 6 khoá cố định: thêm `offer_title`, `offer_loading`, `offer_empty`, `offer_error_network`, `offer_session_expired`, `offer_retry`, giữ nguyên 6 khoá cũ, không thêm gì khác. Trang dùng các chữ này trước khi có phiên, sau đó dùng ngôn ngữ của yêu cầu.
- `offer_empty` không được hứa bot sẽ báo: tin chủ động là việc CB3. Gợi ý: "Chưa có đề xuất nào. Mở lại màn này sau nhé."
- Giá dùng `renter_text.money(triệu, lang, short=True)`.

## 7. Bot bán
`feat_renter.py`: nút web_app "So sánh đề xuất" (`btn_offers`, `webapp_url("/offers/" + id)`) ở `_open_view` (`/my`, `/start`) và `_saved_view`, trên **một hàng riêng**, cùng kiểu với nút Sửa. Hàng đầu giữ nguyên. Không sửa `bot.py`, `feat_match.py`, `feat_intake.py`. Nút vẫn hiện khi yêu cầu đang mở dù chưa có đề xuất (màn có trạng thái rỗng).

## 8. Giao diện (`webapp/static/v2/`)
- Tệp mới `pages-offers.js`, `offers.css`, nạp trong `index.html`. `router.js`: thêm `o_<12hex>` vào `fromStartParam` và tuyến `/offers/:id`, `/offers/:id/home/:key`. URL chỉ nằm trong `api2.js`: `renterOffers`, `renterOfferHome`, `renterContact`.
- Trong `pages-offers.js` không có `fetch`, `window.Telegram`, `location.`, `initData`, không có chữ tiếng Việt, không mã hex; `offers.css` chỉ dùng token, không `rgb(`, `white`, `black`, không `#fff` và padding cứng của mẫu. Rung qua lớp nền tảng. Không tự vẽ nút Quay lại, tab dưới, FAB.
- Bốn trạng thái + hai ca phụ qua `[data-offers-state]`: `loading`, `empty`, `network` (có `[data-retry]`), `session` (401, không có retry), `missing` (404, không lộ gì), `ready`.
- Bảng không làm cả trang cuộn ngang ở 390px. Bảng cuộn ngang trong khung `[data-compare-scroll]`, cột nhãn `position: sticky`.
- Nội dung trang chừa chỗ cho nút đáy; không che phần cuối.

### Hợp đồng DOM (test dựa vào)
`[data-offers-page]`, `[data-offers-state]`, `[data-view-switch="brokers|compare"]` (aria-selected), `[data-view="brokers|compare"]`, `[data-broker=key]`, `[data-select-broker=key]` (aria-pressed; có ở cả hai kiểu xem; không có khi đã chọn, hết căn, chỉ xem), `[data-contacted=key]` (cả hai kiểu xem), `[data-home=key]` + `[data-gone]`, `[data-home-sheet]`, `[data-home-detail]`, `[data-home-unselect]`, `[data-home-page]`, `[data-compare-scroll]`, `[data-compare-table]`, `[data-compare-col]` (một cho mỗi căn), `[data-row-label]`, `[data-compare-end]` (phần tử cuối của kiểu So sánh), `[data-best]` (mỗi ô tốt nhất), `[data-cheaper]`, `[data-row-negotiate]`, `[data-confirm-sheet]`, `[data-confirm-send]`, `[data-confirm-cancel]`, `[data-intent-saved]`, `[data-read-only]`, `[data-retry]`, `.actionbar[data-chrome] .actionbar__btn--main`.

## Must not happen
1. Gọi `choose_broker` hoặc `set_phone`, đặt trạng thái `chosen`, đổi `chosen_broker_id`, `phone`, `parsed_fields`, `expires_at`.
2. Khoá sửa yêu cầu sau khi ghi lựa chọn.
3. Xin số điện thoại, gửi bất cứ gì cho môi giới hay khách, thêm dòng vào `renter_message_queue`, send queue, tăng `match_contacts_unlocked`, đổi `requester_consent`/`responder_consent`.
4. Lộ bất cứ thứ gì trong mục 5, lộ `broker_id` hay id căn thật.
5. Câu nào nói môi giới đã nhận, sẽ gọi, đã gửi. Hứa thời điểm. Nhãn "Đã gửi liên hệ".
6. Dùng điểm môi giới cho "Khớp", thưởng ảnh hay độ đầy đủ.
7. So sánh hai căn của hai môi giới trong lượt này. Chữ của câu "giá tốt hơn" lọt ra khi `None`.
8. Ghi một phần danh sách khi có mã lạ.
9. Sửa `bot.py`, `feat_match.py`, `feat_intake.py`, các hàm cũ của `db/match.py`, `db/listings.py`, đổi 6 khoá cũ của texts.
10. Bật tuyến cho token môi giới, cho demo, tạo dòng `brokers` cho khách.
11. Sửa, skip, xfail test trong `tests/acceptance/`.

## Ranh giới CB3
Các việc sau **thuộc CB3**, không làm ở đây, không để sẵn nửa vời:
- CB3: xin số điện thoại.
- CB3: mở liên hệ cho hai bên, chuyển `renter_contact_intents.status`.
- CB3: báo môi giới không được chọn.
- CB3: tin chủ động "Có N đề xuất".
- CB3: nhắc khách.
- CB3: mời xem kho sau 2 giờ.
- CB3: khoá sửa sau liên hệ.

## Quyết định chủ dự án 31/10 (chốt)
1. Tiêu đề căn: chỉ tên toà trong danh mục; còn lại loại nhà + khu (2.3).
2. Phạt 7 ngày vẫn hiện; khoá tài khoản spam thì ẩn cả khối, không đếm, không chọn được, không lộ lý do (1.4, 2.5).
3. Chưa mở màn cho khách thật trước CB3 (Điều phối số 6).

## Tệp được sửa (danh sách đóng)
Mới: `renter_offers.py`, `webapp/static/v2/pages-offers.js`, `webapp/static/v2/offers.css`.
Sửa: `renter_text.py`, `db/renter.py`, `db/match.py` (chỉ thêm), `feat_renter.py`, `webapp/api_renter.py`, `webapp/server.py`, `webapp/static/v2/api2.js`, `webapp/static/v2/router.js`, `webapp/static/v2/index.html`, `docs/design/navigation-2026-10-17.md`.
Sửa hai chỗ đã định: `tests/test_backend_hardening.py` (thêm 3 mẫu tuyến vào tập khẳng định ở dòng 484–490 và `SAMPLE["offer"]`). Tệp này không thuộc `tests/acceptance/`.
`renter_rules.py` chỉ khi cần tách một hàm đọc dùng chung, không đổi hành vi.
**Không sửa** `tests/acceptance/reqedit/`: cổng vá trước khi giao Codex (Điều phối cần xem, số 1).

## Thứ tự làm
1. `db/renter.py`, `db/match.py`: bảng + hàm đọc, ghi.
2. `renter_offers.py`: `fit_*`, rồi `cheaper_by_vnd`, `offers_page`, `home_page`, `save_contact`.
3. `renter_text.py`.
4. `webapp/api_renter.py`, `webapp/server.py`, `tests/test_backend_hardening.py`.
5. `feat_renter.py`.
6. `api2.js`, `router.js`, `pages-offers.js`, `offers.css`, `index.html`.
7. `docs/design/navigation-2026-10-17.md`: mục Renter offers ghi `/v2/offers/<id>`, `o_<12hex>`, ngoại lệ 3 chạm kèm lý do.
8. Chạy `tests/acceptance/compare`, `tests/acceptance/reqedit`, `tests/test_backend_hardening.py`, toàn bộ test có nhắc tệp đã sửa (R26).

## Việc phải thử máy thật
- Cuộn ngang bảng trong khung có đụng cử chỉ vuốt cạnh quay lại không (iOS, Android).
- Nút web_app của bot bán có `initData` ký bằng token bot bán ở màn này.
- Tờ xác nhận và nút đáy khi có tai thỏ; nút có bị che không.
- `startapp=o_...` chỉ chạy nếu bot bán có Mini App chính; REQEDIT đã có cùng ràng buộc.
- Mở trong Telegram thật một máy iOS hoặc Android. Test ở đây chỉ là Chromium 390px.

## Điều phối cần xem
1. **Đề mâu thuẫn với test đang có.** Thêm nút offers làm đỏ `tests/acceptance/reqedit/test_reqedit_bot_web.py:170` (`len(web)==1`), `:197`, và `tests/acceptance/reqedit/test_reqedit_extra.py:96`. Các dòng `:178-183` và `test_reqedit_extra.py:107,114` khoá "yêu cầu `chosen` không có web_app" cũng đỏ nếu nút hiện ở trạng thái đó. Đo trên bản dựng thử: đỏ 15 test của hai tệp đó và 2 test của `tests/test_backend_hardening.py`, không đỏ thêm test nào trong ba tệp này. Cần cổng vá trước khi giao Codex: lọc `_web_buttons` theo `"/v2/request/" in url`. Tôi không tự vá vì đề không giao.
2. **Bảng x/5 ở trên, cần chủ dự án xem.** Hạn chế thật: bộ lọc cứng đã loại căn sai nhu cầu trước khi môi giới gửi được, nên dữ liệu thật phần lớn ra 5/5 trừ khi khác ngày vào ở, thú cưng, thiếu dữ liệu, hoặc khách vừa sửa yêu cầu. Độ phân tán như mẫu D sẽ không xuất hiện đều.
3. Suy diễn: căn còn hàng mà mất giá thì **ẩn**, theo quyết định 31/10 "không có giá thì không tới khách". Muốn hiện mờ thì đổi một test (`test_a_home_that_lost_its_price_is_not_shown`).
4. Căn bị rút cũng mang nhãn "đã cho thuê" theo quyết định, nhãn này có thể không đúng sự thật với căn rút.
5. `display_name` đã che số. `building_name` là chữ tự do và parser có thể đặt mã căn vào đó; đã quyết 31/10 (xem 2.3): chỉ hiện tên trong danh mục. Chưa đo có bao nhiêu căn thật bị vậy.
6. Câu `offer_intent_saved` nói bước tiếp theo là xác nhận số, nhưng bước đó chưa tồn tại tới khi có CB3. **RÀNG BUỘC DEPLOY (chủ dự án quyết 31/10): không mở màn này cho khách thật trước CB3.** Không phải việc của code lượt này: không thêm cờ, chỉ không phát hành nút `btn_offers` cho khách thật khi chưa có CB3.
8. Tờ xác nhận tự vẽ lệch B12 (`showConfirm`) vì phải nêu tên. `ui2.js` `sheet` có sẵn nhãn aria "Đóng" tiếng Việt cứng; không sửa trong lượt này.
9. `tests/test_backend_hardening.py:484-490` khoá chính xác tập tuyến `{request}`, nên "ma trận giữ xanh" nghĩa là phải sửa tệp đó; đã đưa vào danh sách đóng.
10. Mẫu dùng "500.000đ", code dùng `money()` nên in "0,5 triệu". Theo đề, giữ `money()`.
