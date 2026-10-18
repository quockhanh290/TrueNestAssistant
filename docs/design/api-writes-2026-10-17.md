# Đặc tả lệnh ghi cho 6 màn nhập/sửa của mini app v2 (17/10/2026)

Người viết: phiên đặc tả (chỉ đọc code, không sửa code, không commit). Đọc code trên đĩa lúc 08:01 sáng 17/10 giờ Calgary (MDT), tức 22:01 tối 17/10 giờ Việt Nam. Mốc commit `8d94d72`, nhưng thư mục làm việc đang có thay đổi chưa commit của một phiên khác ở `webapp/*`, `db/*`, `feat_clients.py` và nhiều tệp khác. Số dòng dẫn bên dưới là số dòng trên đĩa lúc đọc và có thể trôi nếu phiên kia còn sửa.

Nhãn dùng trong tài liệu:
- **[đọc]**: tôi đã đọc đúng dòng code đó.
- **[đo]**: tôi đã chạy thật trên một cơ sở dữ liệu tạm (thư mục tạm, không phải `broker_bot.db`) và thấy kết quả.
- **[chưa đọc]** / **[chưa kiểm]**: chưa ai xác minh. Không được coi là đúng.
- **[đề xuất]**: ý kiến của tôi, chủ dự án chưa duyệt.

Tài liệu này là đặc tả để chủ dự án duyệt trước khi giao code. Mọi quyết định đã duyệt trước đó (mục 7 của `api-coverage-2026-10-17.md`, và `listing-quality-2026-10-17.md`) được dùng lại, không bàn lại.

---

## 0. Tóm tắt

Sáu màn cần sáu lệnh ghi. **Năm lệnh đã có đường trên máy chủ nhưng chưa an toàn để nối giao diện. Chỉ một lệnh (thêm căn) chưa có đường nào.**

| # | Màn | Đường | Hiện trạng trên đĩa | Việc cần làm |
|---|---|---|---|---|
| W1 | Thêm căn (2.18) | `POST /api/listings` | **Chưa có** [đọc server.py:259–266: chỉ có `/api/listings/parse` và `PUT /api/listing/...`] | Dựng mới, cùng chuỗi bước với bot |
| W2 | Sửa căn (2.19) | `PUT /api/listing/{listing}` | Có [đọc api.py:273–303], kiểm kiểu và khoảng giá trị đã chạy, nhưng khu vực lưu nguyên chữ gõ, lưu cả giá trị không đổi, và mô tả không ăn điểm | Siết thêm |
| W3 | Thêm khách (2.17) | `POST /api/clients` | Có [đọc api_clients_deals.py:181–215], kiểm yếu | Siết |
| W4 | Sửa khách (2.17) | `PUT /api/client/{client}` | Có [đọc api_clients_deals.py:218–230], **nhận `notes` rồi bỏ đi mà vẫn trả thành công** | Siết |
| W5 | Đặt lịch xem (2.8) | `POST /api/viewings` | Có [đọc api_clients_deals.py:247–262], chặn được broker khác, còn lại để mở | Siết |
| W6 | Ghi nhận hoa hồng (2.10) | `POST /api/deals` | Có [đọc api_clients_deals.py:359–384], **gửi trùng vẫn trả 200 với `id` rỗng** | Siết và thêm tác dụng phụ giống bot |

### 0.1 Số đo đã làm (cơ sở dữ liệu tạm, gọi thẳng các hàm của webapp)

| Thử gì | Kết quả đo |
|---|---|
| Tạo khách với `budget_max: 15` (ý là 15 triệu) | Lưu **15 đồng** [đo; do `db/validate.py:66–90` `to_number` chỉ kiểm không âm, và `db/clients.py:48–57` không có khoảng] |
| Tạo khách với tối thiểu 20 triệu, tối đa 15 triệu | Lưu nguyên, không báo lỗi [đo] |
| Sửa khách gửi `notes` | Trả `{"ok": true}`, ghi chú trong DB vẫn trống [đo; do `db/clients.py:190–192` không có `notes` trong danh sách được sửa, còn `api_clients_deals.py:223–225` lại có] |
| Sửa khách: khu vực "zzz", tên rỗng, số điện thoại "abc" | Cả ba lưu nguyên và trả 200 [đo] |
| Tạo khách với số điện thoại "abc" | Lưu "abc" [đo]. Bot thì từ chối (`feat_clients.py:575–580`) |
| Tạo khách với mức khẩn "zzz" | Lưu thành "normal", không báo lỗi [đo; do `db/clients.py:25–26`] |
| Hai lần tạo khách giống hệt nhau | Ra **2 khách** [đo] |
| Hai lần đặt lịch xem giống hệt nhau | Ra **2 buổi** với 2 mã khác nhau [đo] |
| Đặt lịch lúc 00:00:01 ngày 1/1/2000 | Lưu thành công [đo; `to_epoch` chỉ chặn trước năm 2000] |
| Đặt lịch không khách, không tên, không căn nào | Lưu thành công [đo]. Bot đòi có ít nhất một căn (`feat_viewings.py:354–357`) |
| Hai lần ghi hoa hồng giống hệt nhau (cùng khách, cùng căn) | Lần hai trả **200 kèm `id: null`** [đo]. Tầng DB chặn đúng (`db/deals.py:58–68`) nhưng lớp web nuốt tín hiệu |
| Ghi hoa hồng không có số tiền | Tạo khoản 0 đồng [đo]. Bot không tạo (trả lời "bỏ qua" là không lưu, `feat_deals.py:292–297`) |
| Ghi hoa hồng với `commission_amount: 15` | Lưu **15 đồng** [đo] |
| Sửa khu vực căn thành "zzz" và "son tra" | Cả hai lưu nguyên [đo]. Bot đưa "son tra" về "Sơn Trà" (`parser.py:15–24`, `147–165`) |
| Sửa mô tả căn dài hơn 50 ký tự | Điểm tin **21 → 21**, tức không được điểm "Mô tả" [đo; mô tả ghi vào cột `raw_text`, còn bảng điểm đọc `parsed["description"]`, `db/listings.py:260` nhánh `description` và `schema.py:134`] |
| Lưu lại căn với giá trị không đổi (`bedrooms` vẫn 2) | **Thêm 1 dòng nhật ký sửa** vào `tg_events` [đo; do `_log_field_edit` gọi vô điều kiện, `db/listings.py:312`] |
| Sửa căn có làm mốc "xác nhận còn trống" nhích không | Không [đo, khớp quyết định Q3] |

Ba kết luận từ bảng:
1. Cái "ghi trùng thì báo lỗi" và "đòi đủ trường" mà bot có, web đang thiếu hoặc nuốt mất.
2. Hai chỗ **lớp web nói dối thành công** (sửa `notes`, ghi hoa hồng trùng): chúng nguy hiểm hơn việc thiếu kiểm, vì giao diện sẽ báo "đã lưu".
3. Khu vực là chỗ duy nhất mà quyết định đã duyệt (listing-quality mục 2, ý 2) chưa có dòng code nào [đọc: `db/validate.py:152–271` không có nhánh khu vực hay phường; `grep not_in_catalog` chỉ ra tài liệu, không ra code].

---

## 1. Quy ước chung cho cả sáu lệnh

### 1.1 Nguyên tắc "không có đường ghi thứ hai"

Mỗi lệnh web **gọi cùng một hàm ghi** mà bot gọi, cộng cùng một luật kiểm. Chỗ nào bot đang gói luật trong handler Telegram (không dùng lại được), lượt code **tách luật đó ra một hàm thuần** rồi cho cả bot lẫn web gọi. Không viết lại luật trong `webapp/`.

Hai nơi luật được phép nằm:
- **Tầng DB** (`db/validate.py`, `db/*.py`): luật về giá trị của một cột (khoảng, kiểu, danh sách cho phép, chuẩn hoá số điện thoại và khu vực). Đã có chỗ này; bot và web cùng đi qua [đọc: `db/listings.py:344–363` `_check_parsed_value`, `db/clients.py:48–57`].
- **Một mô-đun dùng chung mới ở gốc repo** (tên do lượt code chọn; gọi tạm là "lõi ghi"): luật về **chuỗi bước** (tạo nháp rồi mới chuyển sang đã đăng, ghi "đã liên hệ" cho khách, đặt khách thành "đã thuê", xếp thông báo ra hộp thư đi). Hiện các chuỗi này nằm trong handler của bot: `feat_intake.py:463–` (`_try_final_submit`), `feat_viewings.py:348–371` (`vw_confirm`), `feat_deals.py:285–345` (`_handle_add_deal`).

Một điểm khác biệt có chủ đích giữa bot và web (đã duyệt ở listing-quality): **bot lenient, web strict**. Bot gặp trường sai thì bỏ trường đó, ghi vào danh sách thiếu và vẫn lưu (`create_listing(lenient=True)`, `feat_intake.py:306`, `db/listings.py:61–110`). Web gặp trường sai thì **từ chối cả lệnh** và đánh dấu đỏ ô sai. Cùng một luật kiểm, khác cách xử lý khi vi phạm.

### 1.2 Xác thực, sở hữu, thứ tự xử lý

Thứ tự trong máy chủ (đã có, giữ nguyên) [đọc server.py `_handle`, `_ownership_ok` ở dòng 156, `OWNED_BODY_KEYS` ở dòng 141]:
1. Đọc thân JSON. Không phải JSON → `400 bad_json`; JSON nhưng không phải đối tượng → `400 body_must_be_object`.
2. Xác thực `initData` → thiếu hoặc sai → `401 unauthorized`.
3. **Kiểm sở hữu mọi mã trong đường dẫn và thân** (`listing_id`, `listing_ids`, `client_id`, `viewing_id`, `deal_id`, `share_token`). Mã không tồn tại hoặc của broker khác → `404 not_found`, **không tiết lộ mã có tồn tại hay không**.
4. (**Mới**, mục 5) Khoá chống gửi hai lần.
5. Chạy lệnh. `FieldError` trong lúc chạy → `400 bad_field` kèm tên trường và lý do. Lỗi bất ngờ → `500 server_error`, chi tiết chỉ vào nhật ký.

Thêm một khoá thân cần kiểm sở hữu cho lệnh W1: **`duplicate_of`** (mã căn cũ mà căn mới đánh dấu là trùng) phải được thêm vào `OWNED_BODY_KEYS` với loại `listing`. Nếu thiếu, broker B có thể gắn căn của mình vào mã căn của A. Bộ test ma trận hiện có (`tests/test_backend_hardening.py:436–550`) lặp qua `OWNED_BODY_KEYS`, nên khoá mới tự rơi vào ma trận.

### 1.3 Dạng lỗi

Dùng đúng hợp đồng lỗi trong đầu `webapp/server.py` (dòng 20–30). Hai bổ sung nhỏ:
- `400 bad_field` thêm mảng **`fields`**: danh sách mọi trường sai cùng lúc, mỗi phần tử `{field, reason}`. Hai trường `field` và `reason` ở cấp ngoài vẫn là trường sai đầu tiên, để giao diện cũ không gãy. Lý do: hiện `FieldError` chỉ ném lỗi đầu tiên (`db/validate.py:53–59`), còn màn thiết kế đòi tô đỏ mọi ô sai một lượt. [đề xuất]
- Mã mới: `409 possible_duplicate` (W1), `409 duplicate_deal` (W6), `409 in_progress` và `422 key_reused` (mục 5), `429 rate_limited` (W1), `402 enterprise_required` (W1).

Tiền luôn là **đồng (VND)** trên đường truyền. Giao diện nhân triệu thành đồng trước khi gửi. Máy chủ vẫn nhận chữ viết tắt kiểu "15tr", "500k" cho các trường tiền (đã có: `to_number(..., money=True)`, `db/validate.py:66–90`) để dùng chung với bot.

Ngày giờ: giao diện gửi **`date` ("2026-10-19") và `time` ("10:00") theo giờ Việt Nam**; máy chủ đổi bằng `vntime.to_ts` (đúng cách bot làm, `feat_viewings.py:364–366`). Vẫn nhận `scheduled_at` kiểu giây epoch để tương thích. Lý do: bộ chọn ngày giờ của trình duyệt theo múi giờ điện thoại [đọc pages-listings.js:77–78 theo api-coverage C5, tôi không đọc lại dòng này].

### 1.4 Giới hạn kích thước thân

Máy chủ đọc đúng `Content-Length` byte mà không đặt trần [đọc server.py:371–388]. Với các lệnh ghi, **thêm trần 64 KB cho thân JSON** (`413 too_large`). Riêng đường tải ảnh (mục 4, nếu chọn) có trần riêng.

---

## 2. Từng lệnh

Mỗi lệnh theo một mẫu: thân yêu cầu, kiểm giá trị (dùng hàm nào), thành công, lỗi, tác dụng phụ, hàm dùng lại, đối chiếu với bot.

### W1. Thêm căn: `POST /api/listings`

**Thân yêu cầu** (JSON đối tượng):

| Trường | Kiểu | Bắt buộc | Kiểm giá trị bằng |
|---|---|---|---|
| `fields.price_vnd` | số đồng, hoặc chữ "14tr" | **có** | `listing_value("price_vnd")` [đọc validate.py:168–174]: 1 triệu–200 triệu; dưới 1.000 → `price_maybe_millions` |
| `fields.district` | chữ | **có** | tên khu vực chuẩn trong danh mục; **chưa có trong code** (việc nền N1) |
| `fields.property_type` | `studio`/`apartment`/`house`/`villa`/`room` | không | `listing_value` [đọc validate.py:231–242] |
| `fields.bedrooms`, `fields.bathrooms` | số nguyên 0–10 | không | `listing_value` [đọc validate.py:176–182] |
| `fields.area_m2` | 10–2.000 | không | `listing_value` [đọc validate.py:184–188] |
| `fields.building_name`, `street`, `unit_number`, `ward` | chữ | không | `ward`: danh mục (N1). Còn lại: chuỗi thường |
| `fields.floor_number`, `house_floors`, `min_lease_months` | số nguyên | không | `listing_value` [đọc validate.py:190–200] |
| `fields.furnishing` | `full`/`basic`/`empty` | không | `listing_value`; chấp nhận khoá cũ `furnished` (`schema.FIELD_ALIASES`, `schema.py:89–92`) |
| `fields.deposit_months` | 0–12 tháng; nhận "2 tháng" | không | `listing_value`; chấp nhận khoá cũ `deposit` |
| `fields.pet_friendly` | đúng/sai | không | `to_bool` [đọc validate.py:115–128] |
| `fields.available_from` | "YYYY-MM-DD" | không | `listing_value` [đọc validate.py:244–258] |
| `fields.primary_phone` | chữ | không | `normalize_phone` qua `listing_value` [đọc validate.py:224–229]; **bỏ trống thì tự điền số của broker**, giống bot (`feat_intake.py:291`) |
| `fields.management_fee`, `balcony_direction`, `view`, `alley_info`, `electricity_price`, `water_price` | theo bảng luật | không | `listing_value` [đọc validate.py:218–222, 231–242, 260–271] |
| `fields.description` | chữ | không | xem Q11 (mô tả hiện không ăn điểm) |
| `duplicate_action` | `"ask"` (mặc định) / `"new"` / `"link"` | không | `choice` |
| `duplicate_of` | mã căn cũ | bắt buộc nếu `duplicate_action="link"` | kiểm sở hữu (mục 1.2) |

Các trường ngoài danh sách trên → `400 bad_field` lý do `unknown_field`. Không im lặng bỏ qua.

**Chuỗi bước** (đúng thứ tự bot đi qua, dùng cùng hàm):
1. Cổng "đầu nậu": `db.requires_enterprise_tier(uid)` đúng → `402 enterprise_required` [đọc feat_intake.py:481]. Giới hạn 20 căn của gói miễn phí **không áp** (quyết định Q8).
2. Giới hạn tần suất: `db.count_recent_listings(uid, hours=1)` so `config.RATE_LIMITS_PER_HOUR[tier]` (free 10, pro 20, ...) → `429 rate_limited` [đọc bot.py:808–820, config.py:16]. Có tính "vạ" (strike) như bot không: câu Q7.
3. Điền số của broker nếu thiếu số: `db.get_broker_phone(uid)` [đọc feat_intake.py:291].
4. Kiểm mọi trường, gom lỗi (mục 1.3).
5. Tạo nháp: `db.create_listing(uid, raw_text=..., photo_file_ids=[...], parsed=fields, missing_fields=[...], status="draft", content_hash=...)` (strict, không `lenient`) [đọc db/listings.py:61–110]. Bot cũng tạo nháp trước rồi mới chuyển trạng thái [đọc feat_intake.py:306 rồi 502], nên **cùng hai dòng sự kiện `NULL→draft`, `draft→submitted`**.
6. Tính thiếu như bot: thiếu `price_vnd`, `primary_phone`, hoặc ảnh (`config.CRITICAL_FIELDS`, `config.py:29`), tối đa `MAX_MISSING_QUESTIONS` = 2 → trạng thái **`pending_info`** và lưu `missing_fields` [đọc feat_intake.py:569–608]. Với web hiện không có ảnh (mục 4), **mọi căn thêm từ web sẽ ở `pending_info` cho tới khi có ảnh**, nếu giữ đúng luật bot. Câu Q2.
7. Nếu đủ: tìm trùng theo thứ tự của bot: `db.find_exact_duplicate_by_hash(...)` rồi `db.find_potential_duplicates(uid, parsed, exclude_id=new_id)` [đọc feat_intake.py:492–495].
   - Có nghi trùng và `duplicate_action="ask"` → **không chuyển sang đã đăng**, xoá nháp vừa tạo (hoặc làm bước 7 trước bước 5, chọn cách nào là việc của lượt code, miễn kết quả là không còn dòng nháp rác) và trả `409 possible_duplicate` kèm `candidates` (tối đa 3 căn: mã, tiêu đề, giá, khu vực).
   - `"new"`: bỏ qua nghi trùng, đi tiếp (tương đương bấm "Lưu căn mới" của bot, `feat_intake.py:800–806`).
   - `"link"`: lưu **không đăng**, gắn `duplicate_of=<mã cũ>` [đọc feat_intake.py:815], giống nút "đã lưu dạng trùng để tham khảo".
8. Đủ và không trùng: `db.set_listing_status(id, "submitted", changed_by="webapp")` (hàm này đặt mốc xác nhận và tăng `approved_count` đúng một lần, `db/listings.py:183–227`).
9. Bài đăng tiếng Việt: `feat_write.generate_post(listing, "vi")` rồi `db.save_post(id, text, "vi")` [đọc feat_intake.py:517]. Hàm này không dùng AI [báo cáo phụ trong api-coverage mục 1.20; tôi không đọc lại `feat_write.py`].
10. Xếp hộp thư đi (mục tác dụng phụ bên dưới).

**Thành công** `201`:
```
{"id": "tg:...", "status": "submitted" | "pending_info" | "draft",
 "quality_score": 63.0, "missing_fields": ["photos"],
 "listing": { ...cùng dạng GET /api/listing/<id>... }}
```
Dùng lại `api.listing_detail(row)` [đọc api.py:85–123] và `schema.quality_score(parsed, photo_count)` [đọc schema.py], để điểm trên màn "Điểm tin dự kiến" và điểm sau khi lưu là một.

**Lỗi**: `400 bad_field` (kèm `fields`), `400 required` (`price_vnd`, `district`), `401`, `402 enterprise_required`, `404` (mã `duplicate_of` không phải của mình), `409 possible_duplicate`, `413`, `429 rate_limited`, `500`.

**Tác dụng phụ**:
- `tg_events`: 2 dòng (`NULL→draft`, `draft→submitted`) với `changed_by="webapp"`; hoặc 2 dòng (`NULL→draft`, `draft→pending_info`).
- `brokers.listings_count` +1 và, khi đăng, `approved_count` +1 (đều trong hàm DB đã có).
- Điểm chất lượng: không lưu thành cột; tính lúc đọc từ `parsed` (không có việc "cập nhật điểm" riêng).
- **Thưởng giới thiệu**: bot gọi `feat_referral.on_listing_submitted(ctx, uid)` ngay khi đăng [đọc feat_intake.py:507]; hàm này là `async` và cần `ctx` của bot nên web không gọi được. Web xếp một tin hộp thư đi loại **`referral_check`** với `{broker_id}`, và bot thêm một nhánh để gọi đúng hàm đó. Hiện bộ xử lý hộp thư đi (`feat_match.py:798–890`) chỉ biết 7 loại: `slot_reopened`, `booking_created`, `trial_expiring`, `velocity_warning`, `false_refresh_suspect`, `false_amenity_suspect`, `premium_request`. [đọc đến dòng 900; phần sau tôi chưa đọc để biết loại không nhận ra bị bỏ hay báo lỗi, api-coverage ghi là bị đánh dấu đã gửi và vứt im lặng, tôi chưa tự kiểm]. Test bắt buộc ở mục 6 chống thiếu nhánh.
- Không nhắn tin Telegram cho chính broker (họ đang nhìn màn hình).

**Dùng lại**: `db.create_listing`, `db.set_listing_status`, `db.get_broker_phone`, `db.count_recent_listings`, `db.requires_enterprise_tier`, `db.find_exact_duplicate_by_hash`, `db.find_potential_duplicates`, `feat_write.generate_post`, `db.save_post`, `utils.content_hash_for_listing` (tạo `content_hash` từ chuỗi chuẩn hoá các trường, vì web không có tin dán; lệch công thức so với bot nên **trùng chính xác bot-gửi và web-gửi sẽ không bắt bằng hash**, vẫn bắt được bằng `find_potential_duplicates`; ghi nhận là giới hạn).

**Phải tách khỏi bot**: các bước 5–9 hiện nằm trong `_process_buffer`/`_try_final_submit`/`_finalize_after_confirm`, trộn với `await ctx.bot...` và `ctx.user_data`. Tách thành một hàm thuần `submit_listing(...)` trong "lõi ghi"; bot gọi rồi tự nhắn, web gọi rồi trả JSON.

### W2. Sửa căn: `PUT /api/listing/{listing}`

Thân giữ nguyên dạng cũ: `{"fields": {<tên>: <giá trị>}}` [đọc server.py:266–268], chỉ gửi **trường đã đổi** (màn thiết kế tắt nút khi chưa đổi gì).

**Đang đúng** [đọc api.py:273–303]: kiểm mọi giá trị trước khi ghi bất kỳ trường nào (không để căn nửa cũ nửa mới); kiểu và khoảng giá trị đi qua `_check_parsed_value`; lưu không làm nhích mốc "xác nhận còn trống" [đo].

**Cần siết** (mỗi mục có số đo ở mục 0.1):
1. **Khu vực/phường qua danh mục** như bot (listing-quality ý 2, việc nền N1). Hiện "zzz" và "son tra" đều lưu nguyên.
2. **Không ghi giá trị không đổi**: so với bản đang có, trường nào bằng nhau thì bỏ qua, không ghi nhật ký. Trả danh sách `updated` chỉ gồm trường thật sự đổi. Hiện lưu lại giá trị cũ vẫn thêm một dòng `tg_events` [đo]. Việc này cũng làm bấm hai lần không đẻ thêm nhật ký.
3. **Tên trường lạ → `400 bad_field` lý do `unknown_field`** thay vì bỏ qua im lặng [đọc api.py:283–285 `continue`].
4. **Mô tả**: xem Q11.
5. **Ghi chú kín** của căn (quyết định Q9): thêm `private_note` vào danh sách được sửa khi trường này tồn tại; hiện **chưa có trong code** (grep không ra).
6. **Gom lỗi**: kiểm hết trước, trả mảng `fields` (mục 1.3).
7. Tính nguyên tử: hiện vòng lặp gọi `update_listing_field` từng trường, mỗi lời gọi tự `commit` [đọc api.py:285–301]. Kiểm giá trị làm trước nên rủi ro thật chỉ là sự cố giữa chừng. [đề xuất] Thêm một hàm DB nhận cả nhóm trường và ghi trong một giao dịch; không bắt buộc cho đợt này.

**Thành công** `200`: `{"updated": ["price_vnd"], "listing": {...chi tiết...}}` (giữ nguyên).
**Lỗi**: `400 bad_field`, `401`, `404` (căn của broker khác hoặc không có), `413`, `500`.
**Tác dụng phụ**: dòng `tg_events` kiểu `edit:<trường>:<cũ>` / `edit:<trường>:<mới>` với `changed_by="webapp"` (chỉ trường đổi thật). Căn đang `pending_info` mà vừa điền nốt trường cuối thì **tự chuyển `submitted`** [đọc db/listings.py:326–340]; điều đó đúng với bot, và web phải biết để cập nhật nhãn trạng thái trên màn. Không đụng mốc xác nhận. Không có tin Telegram.
**Dùng lại**: `db.update_listing_field` (đã dùng), `_check_parsed_value`.
**Đối chiếu bot**: bot sửa từng ô qua `db.update_listing_field` [chưa đọc handler sửa của bot trong `feat_listings.py`, chỉ biết nó cùng gọi hàm DB theo `changed_by="bot"`]. Test đối chiếu so bản ghi `parsed` sau khi sửa cùng giá trị qua hai đường.
**Ngoài phạm vi**: đổi trạng thái căn ("Đánh dấu đã thuê") dùng `PUT /api/listing/{listing}/status` đã có và đã kiểm danh sách trạng thái [đọc api.py `set_status`]; không bàn ở đây.

### W3. Thêm khách: `POST /api/clients`

**Thân yêu cầu** (phẳng):

| Trường | Bắt buộc | Kiểm bằng |
|---|---|---|
| `name` | **có**, sau khi cắt khoảng trắng không rỗng, tối đa 100 ký tự | hiện có (`name_required`, [đọc api_clients_deals.py:184–187]); thêm trần độ dài |
| `phone` | không | `normalize_phone`, lấy số đầu tiên; sai → `bad_phone`. Bot làm đúng thế [đọc feat_clients.py:575–582]. Hiện web lưu nguyên chữ gõ [đo] |
| `budget_min`, `budget_max` | không | luật **mới** (Q3): 1 triệu–200 triệu đồng/tháng, dưới 1.000 → `price_maybe_millions`; `budget_min` ≤ `budget_max` nếu có cả hai → lý do `min_gt_max`. Hiện không có luật nào [đo] |
| `bedrooms` | không | số nguyên 0–10 như căn (`not_an_integer`/`out_of_range`). Hiện số sai kiểu bị **bỏ qua im lặng** [đọc api_clients_deals.py:196–201], dù tầng DB đã sẵn sàng ném lỗi (`db/clients.py:48–57`) |
| `district` | không | danh mục (N1), đưa về tên chuẩn. Bot có `parse_query` làm việc này |
| `property_type` | không | cùng danh sách loại nhà như căn |
| `requirements_raw` | không | chuỗi, tối đa 2.000 ký tự |
| `urgency` | không, mặc định `normal` | `choice` ∈ {urgent, normal, low}. Hiện giá trị lạ bị đổi thành `normal` im lặng [đo; `db/clients.py:25–26`] |

Khoá lạ → `400 unknown_field`. Trạng thái khi tạo luôn là `new` (web không cho đặt; hiện `status` được nhận từ thân [đọc api_clients_deals.py:213], bỏ).

**Thành công** `201`: `{"id": "cli:...", "client": {...cùng dạng GET /api/client/<id>...}}`.
**Lỗi**: `400 required` (`name`), `400 bad_field` (kèm `fields`), `401`, `413`, `500`. Không có `404` (không có mã nào để sở hữu) và không có `409` (bot cũng không chặn trùng tên; xem mục 5).
**Tác dụng phụ**: tạo dòng `clients` với `last_contact_at = bây giờ` (hàm DB đã làm, `db/clients.py:33–45`). Không có sự kiện, không có tin Telegram. Điểm chất lượng: không áp dụng.
**Dùng lại**: `db.create_client` (đã dùng), `normalize.normalize_phone`, luật mới nằm ở tầng DB (`_typed_requirements`).
**Đối chiếu bot**: bot nhận **chữ** rồi bóc bằng `parse_client_freetext` → `create_client` [đọc feat_clients.py:307–322, 626–631]. Phép so: lấy chuỗi tin mẫu, chạy `parse_client_freetext`, đưa kết quả có cấu trúc đó vào lệnh web, rồi so với hàng bot tạo ra từ chính chuỗi đó. Phải ra cùng `name`, `phone`, `budget_*`, `bedrooms`, `district`, `property_type`, `urgency`, `status`. Khác biệt có chủ đích: `requirements_raw` của web là ô "Yêu cầu khác" tự do, còn bot lưu nguyên tin dán.

### W4. Sửa khách: `PUT /api/client/{client}`

Thân: `{"fields": {...}}` (giữ nguyên). Trường được sửa: `name`, `phone`, `requirements_raw`, `status`, `urgency`, `budget_min`, `budget_max`, `bedrooms`, `district`, `property_type`. Luật kiểm **giống hệt W3**, thêm:
- **`notes` bị bỏ khỏi danh sách** và gửi vào thì `400 bad_field` lý do `use_notes_route`. Ghi chú chỉ thêm qua `POST /api/client/{client}/notes`, thêm vào cuối, có dấu giờ (`db.add_note`, `db/clients.py:234–261`), đúng cách bot làm. Hiện web nhận `notes`, bỏ đi, trả thành công [đo]. Prompt thiết kế 2.17 ghi "PUT nhận thêm notes" là **sai so với code**; cần sửa tài liệu thiết kế.
- `name` nếu có thì không được rỗng (`required`). Hiện lưu được tên rỗng [đo].
- `phone` rỗng được phép (xoá số, bot cho "xoá", [đọc feat_clients.py:1221–1223]); khác rỗng thì chuẩn hoá hoặc `bad_phone`.
- `status` ∈ `db.CLIENT_STATUSES` (đã kiểm ở `db/clients.py:205–207`, trả `400 not_allowed` đúng). Khi đổi trạng thái, bot gọi thêm `touch_contact` [đọc feat_clients.py:1102–1103]; web làm giống (đổi trạng thái là một lần liên hệ).
- Giá trị không đổi thì bỏ qua (không có nhật ký, nhưng `updated_at` vẫn nhích trong `update_client`, nên cũng bỏ qua để bấm lưu hai lần không đổi gì).
- Rỗng sau khi lọc → `400 no_fields` (đã có).
- Hàm hiện trả `{"ok": true}` dù `update_client` có thể trả sai (không có dòng nào đổi) [đọc api_clients_deals.py:229–230]; sửa: dùng kết quả hàm.

**Thành công** `200`: `{"updated": [...], "client": {...}}`. **Lỗi**: `400`, `401`, `404` (khách của broker khác), `413`, `500`.
**Tác dụng phụ**: `clients.updated_at` nhích; đổi trạng thái → `last_contact_at` nhích. Không tin Telegram.
**Dùng lại**: `db.update_client(client_id, broker_id=uid, ...)` (truyền thêm `broker_id` để WHERE cũng lọc chủ, hàng rào thứ hai; bot đã truyền, [đọc feat_clients.py:1102]; web hiện không truyền, [đọc api_clients_deals.py:229]).
**Khác biệt có chủ đích với bot**: bot sửa "nhu cầu" bằng cách dán chữ rồi `parse_query` ghi đè cả các cột (`feat_clients.py:1231–1234`). Web sửa từng cột có cấu trúc; chữ "Yêu cầu khác" chỉ là ghi chú, **không bóc lại**. Hai đường cùng cho kết quả khi dùng cùng giá trị có cấu trúc.

### W5. Đặt lịch xem: `POST /api/viewings`

**Thân yêu cầu**:

| Trường | Bắt buộc | Kiểm bằng |
|---|---|---|
| `client_id` | một trong `client_id`/`client_name` | kiểm sở hữu (server) và `db.create_viewing` tự kiểm lần hai [đọc db/viewings.py:28–35] |
| `client_name` | như trên | chuỗi ≤ 100. **Nếu có `client_id` mà thiếu tên, máy chủ điền tên khách** (bot ghi tên khách vào buổi hẹn [đọc feat_viewings.py:93–95, 365–367]; web hiện ghi chuỗi rỗng, [đọc api_clients_deals.py:257]) |
| `listing_ids` | xem Q4 | `to_id_list` [đọc validate.py:131–143]; mọi mã là căn của mình (server) |
| `date` + `time` (giờ VN) **hoặc** `scheduled_at` (epoch) | **có** | `vntime.to_ts` rồi `to_epoch` [đọc validate.py:93–112]; **luật mới** (Q4): không sớm hơn bây giờ quá 5 phút, không muộn hơn 1 năm → `in_the_past` / `too_far` |
| `notes` | không | chuỗi ≤ 1.000 |

**Thành công** `201`: `{"id": "vw:...", "scheduled_at": 1792..., "warnings": [{"code": "time_overlap", "viewing_id": "vw:..."}]}`.
`warnings` là **thông tin, không chặn và không đổi bản ghi**: có buổi khác của broker trong khoảng ±60 phút (`db.viewings_between`, [đọc db/viewings.py:193–203]). Bot không có cảnh báo này nên đây là tiện ích thêm của web, nêu ra để chủ dự án biết. [đề xuất]

**Lỗi**: `400 required` (thiếu khách/tên, thiếu giờ), `400 bad_field`, `401`, `404` (khách hoặc căn không phải của mình), `413`, `500`. Hàm DB trả `None` khi khách không phải của mình; lớp web hiện trả `{"id": null}` 200 [đo]; phải đổi thành `404`.
**Tác dụng phụ**:
- Ghi dòng `viewings` trạng thái `scheduled`.
- Nếu có `client_id`: `db.touch_contact(client_id, broker_id=uid)` [đọc feat_viewings.py:369–370]. Hiện web **không** làm bước này [đọc api_clients_deals.py:247–262]. Bot **không** đặt trạng thái khách thành "scheduled" khi tạo buổi xem [đọc feat_viewings.py:348–371]; web cũng không (khác với đề xuất M10 trong `api-coverage`, tài liệu đó nói "làm giống bot" nhưng bot không làm).
- **Không có nhắc trước buổi xem**: bot hứa nhưng không có tác vụ nhắc (api-coverage B6). Màn thiết kế dòng "Bạn sẽ nhận nhắc nhở" không được hiện cho tới khi có thật. Có tài liệu `docs/design/reminders-2026-10-17.md` của phiên khác [chưa đọc].
**Dùng lại**: `db.create_viewing`, `db.touch_contact`, `vntime.to_ts`, `db.viewings_between`.
**Đối chiếu bot**: cùng khách + cùng danh sách căn + cùng giờ VN → cùng hàng `viewings` (trừ `id`, `created_at`, `updated_at`) và cùng `last_contact_at` mới của khách.
**Cổng gói**: bot chỉ kiểm gói `viewings` (Pro) ở **màn xem danh sách** (`feat_viewings.py:387`); các nút "đặt lịch" từ khách/căn không kiểm [đọc grep `requires_tier` trong `feat_viewings.py`: chỉ dòng 387 và 551; tôi chưa đọc hết các nơi đăng ký nút]. Web hiện không kiểm. Câu Q10.

### W6. Ghi nhận hoa hồng: `POST /api/deals`

**Thân yêu cầu**:

| Trường | Bắt buộc | Kiểm bằng |
|---|---|---|
| `client_id` | một trong `client_id`/`client_name` | kiểm sở hữu (server) |
| `client_name` | như trên | chuỗi ≤ 100; có `client_id` mà thiếu tên thì máy chủ điền (bot điền, [đọc feat_deals.py:258–260]) |
| `listing_id` | không | kiểm sở hữu (server) |
| `commission_amount` | **có, > 0** (Q5) | số đồng, hoặc chữ đi qua `db.money.parse_money` ("15tr5" = 15,5 triệu); mơ hồ → `400 bad_amount`; luật khoảng **mới** (Q3): 100.000 đ–5 tỷ, dưới 1.000 → `price_maybe_millions`. Hiện `15` lưu thành 15 đồng [đo] |
| `closed_at` hoặc `closed_date` (giờ VN) | không, mặc định bây giờ | `to_epoch` [đọc db/deals.py:44]; không muộn hơn hôm nay |
| `notes` | không | ≤ 1.000 |
| `received` | không, mặc định false | **chỉ khi cột "broker đã nhận" tồn tại** (quyết định Q2, việc nền N2). Hiện chưa có cột [đọc db/core.py:112–124] |

**Thành công** `201`:
```
{"id": "deal:...", "commission_vnd": 14000000,
 "fee": {"platform_fee_vnd": 2800000, "paid": false,
         "bank": "...", "momo": "...", "transfer_note": "<6 ký tự cuối mã>"},
 "client_status": "rented"}
```
`fee` lấy từ `feat_payment.platform_fee_for(commission)` và cấu hình thanh toán, để màn hiện hướng dẫn chuyển khoản ngay (quyết định Q2: "phí sàn kèm hướng dẫn chuyển khoản"). Không ghi cứng 20% hay số tài khoản trong giao diện [đọc feat_payment.py:73–92].

**Lỗi**: `400 required`/`bad_amount`/`bad_field`, `401`, `404`, **`409 duplicate_deal`** khi trùng (cùng broker + cùng khách + cùng căn trong 30 ngày, `db/deals.py:36, 58–68`) kèm `existing_id`, `413`, `500`. Hiện trả 200 với `id` rỗng [đo]; sau khi đã qua kiểm sở hữu của server, `None` từ hàm DB nghĩa duy nhất là trùng.
Chú ý: luật trùng chỉ chạy khi có **cả** `client_id` và `listing_id` [đọc db/deals.py:58]. Ghi bằng tên khách tự do không được bảo vệ, chỉ có khoá chống gửi hai lần (mục 5).

**Tác dụng phụ** (giống bot, `feat_deals.py:321–344`):
1. Ghi dòng `deals` với `paid = 0` (nghĩa: **chưa trả phí sàn**, không phải "chưa nhận hoa hồng", api-coverage B3). Khoản này lập tức thành **công nợ** nếu số tiền > 0, và công nợ **chặn broker giữ chỗ liên broker** [đọc db/deals.py:118–143, api-coverage B3]. Giao diện phải nói rõ trên màn.
2. Đặt khách thành `rented` nếu chưa [đọc feat_deals.py:331–334] (có `client_id`).
3. Xếp tin hộp thư đi loại **`deal_fee_instructions`** `{broker_id, deal_id}`; bot gửi `payment_instructions_text(deal)` vào chat vì bước "up ảnh bill" diễn ra trong bot [đọc feat_deals.py:337–344; chưa đọc cách `feat_payment` nhận ảnh bill để biết có cần trạng thái nào]. Loại này chưa có nhánh xử lý bên bot (việc nền N6).
4. Không có sự kiện hay điểm chất lượng.
**Dùng lại**: `db.create_deal`, `db.update_client`, `db.money.parse_money`, `feat_payment.platform_fee_for`, `payment_instructions_text`. Tách phần 2–3 thành hàm thuần trong "lõi ghi".
**Đối chiếu bot**: cùng khách + căn + số tiền → cùng hàng `deals` (trừ id, thời gian), cùng trạng thái khách `rented`, cùng một dòng hộp thư đi (xem mục 6.3).
**Cổng gói**: giống W5 (bot kiểm `commission` ở màn danh sách `feat_deals.py:83`, không ở lúc tạo qua nút [chưa đọc hết]). Q10.

---

## 3. Việc nền phải xong trước (hoặc cùng lượt)

| # | Việc | Vì sao | Trạng thái trên đĩa |
|---|---|---|---|
| N1 | Luật khu vực/phường từ danh mục, ở tầng DB, dùng chung bot và web | W1–W4 đều cần; quyết định listing-quality ý 2 | **Chưa có.** Bot chuẩn hoá khu vực trong bộ tách (`parser.py:147–165`), tầng DB thì không [đọc validate.py:152–271]. Máy chạy bot phải có `data/danang_locations.json` (listing-quality mục 5); trên đĩa có `data/locations.json` và `locations.py:15–16` trỏ tới `danang_locations.json` [chưa kiểm tệp này có tồn tại: `ls data` chỉ thấy `building_catalog.json`, `buildings.json`, `locations.json`] |
| N2 | Cột "broker đã nhận tiền" cho `deals` | W6 trường `received`; quyết định Q2 | **Chưa có** [đọc db/core.py:112–124] |
| N3 | Trường ghi chú kín của căn | W2; quyết định Q9 | **Chưa có** (grep `private_note` rỗng) |
| N4 | Bảng khoá chống gửi hai lần | mục 5 | Chưa có |
| N5 | "Lõi ghi" dùng chung: tách `submit_listing`, "tạo lịch xem + liên hệ khách", "ghi deal + đặt khách + xếp hướng dẫn phí" khỏi handler của bot | W1, W5, W6 | Chưa có |
| N6 | Hai nhánh mới ở bot cho hộp thư đi: `referral_check`, `deal_fee_instructions` | W1, W6 | Chưa có (`feat_match.py:798–890`) |
| N7 | Thêm `duplicate_of` vào `OWNED_BODY_KEYS`; trần 64 KB cho thân | W1; mục 1.4 | `server.py:141` chưa có |
| N8 | Server hiện còn nhận `init_data` / `init_data_b64` trên địa chỉ [đọc server.py:400, 411], trái luật A5 và khiến lệnh ghi có thể bị phát lại từ nhật ký địa chỉ | an toàn chung (api-coverage A6) | Chưa sửa |

**Tuyến tệp** (nhiều phiên song song): `webapp/*`, `db/validate.py`, `db/clients.py`, `db/viewings.py`, `db/deals.py`, `db/core.py` là tuyến web/DB; `feat_intake.py`, `feat_viewings.py`, `feat_deals.py`, `feat_clients.py`, `feat_match.py`, `bot.py` là tuyến bot. N5 và N6 vắt qua cả hai tuyến: **phải chia hai lượt**, lượt đầu tách hàm và cho bot gọi (bot không đổi hành vi, test hiện có vẫn xanh), lượt sau dựng đường web. Hiện chính các tệp này đều đang ở trạng thái `M` chưa commit của phiên khác (git status lúc đọc).

---

## 4. Ảnh khi thêm căn từ web

**Hiện trạng** [đọc]: không có đường nào nhận ảnh từ web. Ảnh vào hệ thống qua Telegram dưới dạng `photo_file_ids` (mã ảnh của Telegram) trong `tg_listings` (`db/listings.py:82–90`). Bot sau đó tải lên kho ảnh trong nền (`feat_intake.py:520–532`); công cụ tải ở `photos.py:25` trỏ tới tệp không có trên máy này (api-coverage B2, tôi không kiểm lại). Điểm chất lượng tính theo **số ảnh** (≥ 3 mới được điểm, `schema.py:125–127`), nên căn thêm từ web không ảnh mất 7 điểm và (theo luật bot) nằm ở `pending_info`.

Ba phương án:

| | Mô tả | Được | Mất |
|---|---|---|---|
| **A. Không tải ảnh từ web** | W1 tạo căn không ảnh. Màn báo "Còn thiếu ảnh" và dẫn broker sang bot để gửi ảnh cho căn đó | Không đổi cách lưu ảnh. Không code mới về ảnh. Đúng quyết định Q1 ("máy chủ chuyển tiếp từ Telegram trước, công cụ tải lên kho ảnh để sau") | Căn mới ở `pending_info` cho tới khi gửi ảnh qua bot. Cần bot nhận ảnh gắn vào một căn đã có: bước hỏi ảnh thiếu có sẵn (`_ask_missing`, `feat_intake.py:604–606`), nhưng **lối vào từ nút/đường dẫn của mini app thì chưa có** [chưa đọc] |
| **B. Web gửi ảnh, máy chủ đẩy qua Telegram lấy mã ảnh** | Giao diện gửi ảnh (JSON base64 hoặc multipart); máy chủ gọi Bot API `sendPhoto` tới chat riêng của broker để lấy `file_id`, xoá tin vừa gửi, rồi lưu `file_id` vào `photo_file_ids` như bot | **Chỉ một dạng dữ liệu ảnh.** Tuyến chuyển tiếp ảnh theo Q1 chạy luôn cho ảnh web; điểm chất lượng tính đúng | Phải thử trên máy thật: xoá tin rồi `file_id` còn dùng được không [chưa kiểm, chưa có nguồn]. Broker thấy ảnh nhấp nháy trong chat. Cần đọc dữ liệu nhiều phần hoặc base64 (thư viện chuẩn của máy chủ chưa đọc thân nhiều phần). Cần trần 10 MB/ảnh và tối đa ~15 ảnh |
| **C. Web lưu ảnh vào đĩa máy chủ** | Máy chủ ghi tệp vào thư mục `uploads`, ghi đường dẫn vào `photo_urls` (cột có sẵn, `db/listings.py:504` `add_photo_url`) | Không phụ thuộc Telegram | **Tạo dạng ảnh thứ hai** (trái nguyên tắc "không có đường ghi thứ hai"): bot không thấy ảnh, trang chia sẻ phải đọc hai nguồn, cần sao lưu và dọn đĩa |

**Khuyến nghị [đề xuất]: A cho đợt này, B ở đợt sau, bỏ C.** Lý do: A khớp quyết định Q1 và không phát minh dạng dữ liệu mới. B là hướng đúng nhưng điều kiện sống còn (file_id sau khi xoá tin) chưa có bằng chứng; thử một lần trên máy thật bằng một script tạm trước khi cam kết. C bị loại vì tạo nguồn sự thật thứ hai.

Hệ quả của A phải nói rõ với chủ dự án: **căn thêm từ web sẽ ở trạng thái "thiếu thông tin" cho tới khi có ảnh** (câu Q2 hỏi có nên khác bot không).

---

## 5. Chống gửi hai lần (bấm nút hai lần)

### 5.1 Vấn đề đo được

- Tạo khách và đặt lịch: gửi hai lần giống hệt → 2 bản ghi [đo]. Bot không bị vì trạng thái phiên được lấy ra một lần (`ctx.user_data.pop("scheduling")`, `feat_viewings.py:352`).
- Ghi hoa hồng: DB đã chặn trùng 30 ngày nhưng chỉ khi có đủ khách và căn; lớp web che mất tín hiệu [đo].
- Sửa căn: không có bản ghi trùng nhưng đẻ thêm nhật ký [đo].

### 5.2 Hai lớp

**Lớp giao diện** (không thuộc đặc tả máy chủ nhưng ghi để khớp): MainButton tắt và quay ngay lúc bấm, không bật lại cho đến khi có phản hồi; khi lỗi mạng thì giữ nguyên khoá (mục dưới) rồi cho "Thử lại".

**Lớp máy chủ: khoá chống gửi hai lần** (cho 4 lệnh `POST`: W1, W3, W5, W6; hai lệnh `PUT` tự an toàn khi đã bỏ qua giá trị không đổi):
- Giao diện sinh một mã ngẫu nhiên (UUID) **khi mở form**, gửi trong header **`Idempotency-Key`** ở mọi lần gửi của form đó, kể cả khi thử lại. Mở form mới thì mã mới.
- Thiếu header → `400 idempotency_key_required` (ép giao diện luôn gửi).
- Bảng mới `write_keys(broker_id, key, route, body_hash, status_code, response, created_at)`, khoá chính `(broker_id, key)`.
- Quy trình, **sau** bước kiểm sở hữu (nếu để trước, một lệnh bị `404` vẫn ghi vào bảng và làm hỏng test ma trận A/B vốn so ảnh chụp toàn DB trước/sau, `tests/test_backend_hardening.py:466–481`):
  1. Chèn hàng giữ chỗ bằng `INSERT OR IGNORE`. Chèn được → mình đang là lần đầu, chạy lệnh rồi cập nhật hàng với mã trạng thái và phản hồi.
  2. Không chèn được, hàng đã có phản hồi, cùng `body_hash` → **phát lại đúng phản hồi cũ** (kèm header `Idempotent-Replay: true`), không ghi gì thêm.
  3. Không chèn được, hàng còn đang xử lý (chưa có phản hồi) → `409 in_progress`.
  4. Cùng khoá nhưng `body_hash` khác (hoặc khác đường) → `422 key_reused`.
  5. Hàng giữ chỗ quá 120 giây mà vẫn chưa có phản hồi (máy chủ chết giữa chừng) → coi như lỗi, cho thử lại.
  6. Lỗi `400` do dữ liệu sai không được lưu làm kết quả: **xoá hàng giữ chỗ** để broker sửa rồi gửi lại cùng khoá được.
- Giữ 24 giờ; dọn trong tác vụ dọn hằng đêm đã có (`feat_shares.py:51–55` là mẫu cho tác vụ dọn lúc 03:15 giờ VN).
- Không thể gói "chèn khoá + chạy lệnh + ghi phản hồi" trong **một** giao dịch SQLite, vì các hàm DB hiện mở kết nối riêng và tự `commit` (ví dụ `db/viewings.py:27–47`). Hệ quả có thật nhưng hẹp: nếu máy chủ chết đúng giữa "đã ghi bản ghi" và "đã ghi phản hồi", lần thử lại sau 120 giây có thể tạo trùng. Hàng rào phụ: luật trùng sẵn có (hoa hồng 30 ngày, căn theo giá/phòng/khu vực).

**Không** thêm luật chống trùng mới theo nội dung cho khách hay lịch xem: bot không có, mà "web không được có luật khác bot". Khoá chống gửi hai lần là luật của **đường truyền**, không đổi nội dung bản ghi.

---

## 6. Cổng kiểm cho lượt code

Nguyên tắc: **test đỏ trước, xanh sau**; mỗi luật có một test; gỡ luật (monkeypatch trong tiến trình, không sửa tệp) thì đúng test của nó đỏ lại. Tên test theo hành vi, không theo số thứ tự. Mỗi danh sách duyệt phải khẳng định danh sách không rỗng trước khi duyệt.

### 6.1 Test từng lệnh (đỏ trên mã hiện tại, xanh sau khi sửa)

Các test dưới đây dựng trên `tests/test_backend_hardening.py` (dùng lại `world()`, `HTTPCase`, `snapshot`). Cột "Đỏ hôm nay vì" lấy từ số đo mục 0.1.

| Lệnh | Test | Đỏ hôm nay vì |
|---|---|---|
| W1 | `test_adding_a_listing_from_the_web_makes_the_same_events_as_the_bot` (hai dòng `tg_events`) | không có đường |
| W1 | `test_price_8_is_refused_with_price_maybe_millions_and_field_name` | không có đường |
| W1 | `test_a_nearly_identical_listing_answers_409_and_leaves_no_draft_row` | không có đường |
| W1 | `test_duplicate_action_link_stores_duplicate_of_and_does_not_publish` | không có đường |
| W1 | `test_duplicate_of_another_brokers_listing_answers_404` | khoá chưa ở `OWNED_BODY_KEYS` |
| W1 | `test_missing_photo_keeps_the_listing_pending_info_like_the_bot` | không có đường |
| W1 | `test_broker_phone_is_filled_in_when_the_form_has_none` | không có đường |
| W1 | `test_hourly_limit_answers_429_after_the_tier_cap` | không có đường |
| W1 | `test_publishing_queues_a_referral_check_that_the_bot_knows_how_to_handle` | không có nhánh bot |
| W2 | `test_saving_an_unchanged_value_writes_no_event` | đo: +1 dòng |
| W2 | `test_district_typed_in_ascii_is_stored_as_the_catalog_name` ("son tra" → "Sơn Trà") | đo: lưu nguyên |
| W2 | `test_district_outside_the_catalog_answers_400_not_in_catalog` | đo: "zzz" lưu được |
| W2 | `test_unknown_field_name_answers_400_unknown_field` | bỏ qua im lặng |
| W2 | `test_two_bad_fields_come_back_together_in_the_fields_array` | chỉ báo lỗi đầu |
| W3 | `test_budget_of_15_is_refused_as_maybe_millions` | đo: lưu 15 đồng |
| W3 | `test_budget_min_above_max_answers_400_min_gt_max` | đo: lưu được |
| W3 | `test_bad_phone_answers_400_and_a_good_one_is_normalized_to_ten_digits` | đo: lưu "abc" |
| W3 | `test_bedrooms_text_answers_400_instead_of_being_dropped` | bỏ qua im lặng |
| W3 | `test_unknown_urgency_answers_400_instead_of_becoming_normal` | đo: thành normal |
| W3 | `test_district_is_canonicalized_like_the_bot_parser` | lưu nguyên |
| W4 | `test_notes_in_put_answers_400_use_notes_route` | đo: 200 và mất |
| W4 | `test_notes_route_appends_with_a_timestamp_like_the_bot` | (đã xanh; giữ để ghim) |
| W4 | `test_empty_name_and_bad_phone_are_refused` | đo: lưu được |
| W4 | `test_update_passes_broker_id_so_the_where_clause_also_filters_the_owner` | không truyền |
| W5 | `test_viewing_without_a_listing_answers_400` (nếu Q4 chọn bắt buộc) | đo: lưu được |
| W5 | `test_viewing_in_the_past_answers_400_in_the_past` | đo: năm 2000 lưu được |
| W5 | `test_viewing_time_sent_as_vietnam_date_and_time_is_stored_as_that_wall_clock` (chạy với múi giờ máy khác) | chưa nhận `date`+`time` |
| W5 | `test_viewing_fills_in_the_client_name_and_touches_last_contact` | đo/đọc: tên rỗng, không `touch_contact` |
| W5 | `test_viewing_overlap_is_a_warning_not_an_error` | chưa có |
| W6 | `test_second_deal_for_same_client_and_listing_answers_409_with_existing_id` | đo: 200 `id` rỗng |
| W6 | `test_deal_without_an_amount_answers_400_required` (nếu Q5 chọn >0) | đo: tạo khoản 0 |
| W6 | `test_amount_15_is_refused_as_maybe_millions` | đo: lưu 15 đồng |
| W6 | `test_deal_sets_the_client_to_rented_and_queues_the_fee_instructions` | không có |
| W6 | `test_fee_in_the_reply_equals_platform_fee_for_the_amount` | không có |
| W6 | `test_deal_after_30_days_for_the_same_pair_is_allowed` | (ghim luật 30 ngày đã có) |
| chung | `test_double_post_with_the_same_key_creates_one_row_and_replays_the_reply` (4 lệnh POST) | chưa có khoá |
| chung | `test_same_key_with_a_different_body_answers_422` | chưa có |
| chung | `test_a_404_or_400_leaves_no_key_row_behind` | chưa có |
| chung | `test_post_without_the_header_answers_400` | chưa có |
| chung | `test_body_over_64kb_answers_413` | không có trần |

### 6.2 Ma trận sở hữu A/B

Bộ test ma trận **đã có** và sinh từ danh sách đường của máy chủ [đọc tests/test_backend_hardening.py:436–550]: B gọi mọi đường ghi bằng mã của A (trong đường dẫn và trong từng khoá thân của `OWNED_BODY_KEYS`) → `404` và **ảnh chụp toàn DB không đổi**; A gọi bằng mã của chính mình → không `404`, không `500`. Việc cần làm cho đợt này:
1. Thêm `duplicate_of` vào `OWNED_BODY_KEYS`; ma trận tự phủ cả `POST /api/listings`.
2. Thêm cho từng lệnh một **ca bắt buộc**: B gọi W5/W6 với `client_id` của A (đã có: `test_reported_cases_viewing_and_deal_for_another_brokers_client`, dòng 522–534); B gọi W5 với `listing_ids` có một mã của A lẫn mã của B → `404` và không buổi nào được tạo (kiểm chủ phải duyệt **cả danh sách**, không dừng ở phần tử đầu; vòng lặp ở `server.py:156–185` duyệt hết, ghim thành test).
3. Thêm hai ca cho khoá chống gửi hai lần: A và B dùng **cùng giá trị khoá** → hai không gian riêng (khoá chính gồm `broker_id`); B không phát lại được phản hồi của A.
4. Thêm một khẳng định "ma trận không rỗng" cho mỗi lệnh mới (số đường ghi ≥ 10 hiện đã có; nâng lên đúng số đường sau khi thêm).
5. Ca A đúng chủ: mỗi lệnh gọi bằng dữ liệu hợp lệ của A phải ra `2xx` (đối chứng dương; chống 404 vì đường không khớp).

### 6.3 Bản đối chiếu bot và web (cùng đầu vào, cùng bản ghi)

Một tệp `tests/test_write_parity.py`. Với mỗi ca: dựng hai DB tạm giống nhau, cho đầu vào đi **đường bot** (gọi hàm lõi ghi mà bot gọi, hoặc chính handler nếu dựng được `update` giả) và **đường web** (HTTP vào `Handler`), rồi so **bản ghi chuẩn hoá**: bỏ `id`, mọi cột thời gian, `changed_by`; giữ nguyên mọi cột còn lại, mọi dòng `tg_events` (so theo `old_status`/`new_status`), mọi dòng `outbox_notifications` (so theo `ntype` và `payload`), và các dòng khách liên quan.

| Lệnh | Đầu vào chung | So cái gì | Khác biệt có chủ đích (được loại khỏi phép so, ghi rõ trong test) |
|---|---|---|---|
| W1 | một tập trường căn hợp lệ (lấy từ `parse_listing` của vài tin mẫu trong bộ test) | `parsed`, `missing_fields`, `status`, 2 dòng sự kiện, `approved_count`, bài đăng tiếng Việt đã lưu, tin `referral_check` | `raw_text` (bot lưu tin dán), `content_hash` |
| W1 | một tập trường có một trường sai | web `400`; bot lưu và bỏ trường đó (lenient) | cố ý khác |
| W3 | chuỗi tin khách mẫu → `parse_client_freetext` → đưa kết quả vào web | `name`, `phone`, `budget_*`, `bedrooms`, `district`, `property_type`, `urgency`, `status` | `requirements_raw` |
| W4 | cùng giá trị có cấu trúc | các cột sau khi sửa | cách bot bóc lại chữ |
| W5 | cùng khách, cùng 2 căn, cùng giờ VN | hàng `viewings`, `last_contact_at` của khách, trạng thái khách (không đổi) | `warnings` (chỉ web) |
| W6 | cùng khách, căn, số tiền | hàng `deals`, trạng thái khách = `rented`, tin hộp thư đi `deal_fee_instructions` | `fee` trong phản hồi (chỉ web) |
| tất cả | cùng đầu vào hai lần | cả hai đường đều **không** tạo bản ghi thứ hai ở nơi đã có luật (hoa hồng); ở nơi bot cũng tạo hai (khách, lịch) thì web chỉ trùng khi **khoá khác nhau** | |

Điều kiện để phép so có giá trị: **ghim trước khi refactor**. Lấy bản ghi mẫu bằng cách chạy đường bot hiện tại **trước khi tách hàm** và lưu thành giá trị kỳ vọng cố định; sau khi tách, bot phải vẫn ra đúng các bản ghi đó. Nếu chỉ so bản mới với bản mới thì đúng theo cấu tạo mà không chứng minh gì.

### 6.4 Cổng khác

- **Phát lại lệnh lưu của app cũ** trên cổng phụ với bản sao DB thật: không lệnh hợp lệ nào bị chặn nhầm (như listing-quality mục 5). Riêng các luật mới (ngân sách khách, giờ quá khứ, bắt buộc số tiền) phải đếm trên bản sao DB thật: **bao nhiêu khách/buổi/khoản hiện có sẽ vi phạm** nếu áp dụng ngược; con số đó vào báo cáo trước khi duyệt luật.
- **Mọi loại tin hộp thư đi mới có nhánh ở bot**: test duyệt mọi `ntype` mà `webapp/` có thể xếp (`db.queue_notification("..."`) và khẳng định mỗi loại có nhánh `elif` trong bộ xử lý (danh sách không rỗng).
- **Gỡ luật thì đúng test đỏ** (kiểm đột biến) cho ít nhất: giá nhỏ hơn 1.000, trùng căn, trùng hoa hồng, khoá chống gửi hai lần, kiểm sở hữu `duplicate_of`.
- **Bốn trạng thái** của mỗi form (đang tải danh sách chọn khách/căn, rỗng, lỗi mạng, hết phiên 401) là cổng của lượt giao diện, không thuộc đặc tả này.
- Mở trong Telegram thật (iOS hoặc Android) trước khi báo xong: gửi một lần, gửi hai lần liên tiếp, gửi rồi tắt mạng rồi thử lại.

---

## 7. Những gì tôi chưa đọc hoặc chưa kiểm

- `feat_listings.py` (handler sửa căn của bot) và `feat_write.py` (`generate_post`): chưa đọc; dựa vào lời dẫn trong `api-coverage`.
- Cách bot nhận **ảnh bill** của hoa hồng (`feat_payment.py` ngoài dòng 73–92) và liệu có cần trạng thái phiên: chưa đọc.
- Phần `feat_match.process_outbox_notifications` sau dòng 900 và hành vi với loại tin không nhận ra: chưa đọc.
- `_send_date_picker` của bot (có chặn ngày quá khứ không): chưa đọc, nên luật "giờ quá khứ" ở W5 là **luật mới đề xuất**, chưa phải luật của bot.
- Tất cả nơi đăng ký nút "đặt lịch" và "nhập deal" để kết luận chắc chắn bot không kiểm gói lúc tạo: mới grep `requires_tier` trong 4 tệp `feat_*`.
- `data/danang_locations.json` có trên máy chạy bot không: chưa kiểm (listing-quality mục 5 nói là điều kiện).
- Hiệu năng: chưa đo (ví dụ `find_potential_duplicates` quét mọi căn đang đăng của broker, `db/listings.py:842–900`, với broker có hàng trăm căn).
- Phần giao diện v2 (`webapp/static/v2/*`): chưa đọc; tài liệu này không đụng.
- `docs/design/reminders-2026-10-17.md` và `docs/reviews/backend-architecture-2026-10-17.md` của phiên khác: cố ý không đọc để không giẫm tuyến.
- Mọi phép đo ở mục 0.1 chạy trên DB tạm với 1–2 broker và vài bản ghi. Chúng chứng minh **hành vi của code**, không đo tần suất lỗi trên dữ liệu thật. DB thật không được động tới.

---

## 8. Câu hỏi cần chủ dự án quyết

Mỗi câu kèm khuyến nghị. Khuyến nghị là ý kiến của người viết, chưa phải kết luận đã đo trừ chỗ có nhãn.

**Q1. Ảnh khi thêm căn từ web (mục 4).**
- A. Đợt này không tải ảnh từ web, ảnh gửi qua bot; đợt sau mới làm B.
- B. Làm ngay: web gửi ảnh, máy chủ đẩy qua Telegram lấy mã ảnh.
- C. Lưu ảnh vào đĩa máy chủ.
- **Khuyến nghị: A.** Khớp quyết định Q1 trước đó, không tạo dạng dữ liệu thứ hai. B cần một lần thử máy thật để biết mã ảnh còn dùng được sau khi xoá tin (chưa có nguồn). Bỏ C.

**Q2. Căn thêm từ web mà chưa có ảnh nằm ở đâu?**
- A. Giống bot: `pending_info` (chưa đăng) cho tới khi có ảnh.
- B. Cho đăng ngay (`submitted`) dù thiếu ảnh, chỉ mất 7 điểm.
- C. Chỉ cho thêm từ web khi đã có ảnh (chặn nút Lưu).
- **Khuyến nghị: A** cho đến khi có đường ảnh (Q1-B). Nó giữ đúng một luật cho cả hai đường. Cái giá phải nói thẳng: mọi căn thêm từ web ban đầu "chưa đăng", không lọt vào danh sách đã đăng, đếm "còn trống" của hồ sơ (chỉ đếm `submitted`) hay chia sẻ cho khách. B làm web dễ dùng hơn bot nhưng tạo hai luật.

**Q3. Luật khoảng cho tiền của khách và hoa hồng (hiện không có luật, ngân sách 15 lưu thành 15 đồng).**
- A. Áp **chung cho bot và web**, đặt ở tầng DB: ngân sách 1 triệu–200 triệu/tháng (cùng khoảng giá căn), `min ≤ max`; hoa hồng 100.000 đ–5 tỷ; dưới 1.000 thì hỏi "ý anh là X triệu?".
- B. Chỉ áp cho web, bot giữ nguyên.
- C. Không thêm luật mới, chỉ bắt buộc sai kiểu.
- **Khuyến nghị: A**, kèm đếm trên bản sao DB thật xem bao nhiêu khách/khoản hiện có vi phạm trước khi bật. B tạo đúng lỗi mà quy tắc "web và bot cùng luật" cấm. Các ngưỡng cụ thể là con số đề xuất của tôi, chưa có dữ liệu thật; nới nếu chặn nhầm.

**Q4. Luật cho lịch xem.**
- A. Bắt buộc ít nhất một căn (như bot) **và** không nhận giờ quá khứ quá 5 phút, không quá 1 năm sau.
- B. Như A nhưng cho phép lịch không có căn (form thiết kế 2.8 không đòi căn).
- C. Giữ như hiện nay (không luật).
- **Khuyến nghị: A cho giờ; B cho căn**, tức bắt buộc có khách (hoặc tên) và giờ hợp lệ, còn căn thì không bắt (bot đòi vì luồng của nó dẫn đi chọn căn; hôm nay bot lưu được buổi nào cũng có căn nên không có số liệu nói buổi không căn gây hại). Cần chủ dự án nói bot cố ý đòi căn hay chỉ do luồng.

**Q5. Ghi hoa hồng với số tiền trống.**
- A. Bắt buộc số tiền > 0 (bot: bỏ qua nghĩa là không lưu deal).
- B. Cho lưu khoản 0 đồng làm "chỗ giữ" như hôm nay.
- **Khuyến nghị: A.** Màn thiết kế đã tắt nút cho tới khi nhập số tiền (2.10). Khoản 0 đồng không phải công nợ (`db/deals.py:118–131` chỉ tính khoản > 0) nên nó che mất một deal thật mà sàn không thu được phí.

**Q6. Khi ghi hoa hồng, có tự đặt khách thành "đã thuê" như bot không?**
- A. Có, giống bot (`feat_deals.py:331–334`).
- B. Không, để broker tự đổi.
- **Khuyến nghị: A**, nếu không hai đường cho ra hai trạng thái khách. Nhưng hỏi để chắc: broker ghi hoa hồng cho một khách nhưng chưa muốn đóng hồ sơ khách (còn tìm căn khác) thì web làm họ mất tuỳ chọn; có thể thêm một ô "không đổi trạng thái khách" mà bot không có, chủ dự án quyết có muốn.

**Q7. Giới hạn tần suất tạo căn: web có tính "vạ" như bot không?** Bot: quá 10 tin/giờ (gói miễn phí) thì ghi một lần vi phạm tự động (`bot.py:808–820`).
- A. Web có giới hạn như nhau và cũng ghi vi phạm.
- B. Web có giới hạn nhưng chỉ báo `429`, không ghi vi phạm.
- C. Web không giới hạn.
- **Khuyến nghị: B.** Chống bấm lặp mà không phạt người dùng vì lỗi giao diện; nhưng nên nói rõ với chủ dự án vì đây là chỗ web **nhẹ tay hơn** bot, một người vòng qua bot bằng web sẽ không bị tính vạ. Nếu chủ dự án coi vạ là cốt lõi chống spam thì chọn A.

**Q8. Khoá chống gửi hai lần (mục 5).**
- A. Bảng `write_keys` + header `Idempotency-Key` cho 4 lệnh POST.
- B. Không bảng; chỉ nút tắt phía giao diện + các luật trùng sẵn có.
- **Khuyến nghị: A.** Số đo: khách và lịch xem gửi hai lần ra hai bản ghi, và giao diện không thể bảo đảm (mạng chậm, người dùng thoát rồi vào lại form). B chỉ chặn được hoa hồng.

**Q9. Gửi tên trường lạ trong lệnh sửa (căn, khách).**
- A. `400 unknown_field`.
- B. Bỏ qua im lặng như hôm nay.
- **Khuyến nghị: A.** Đây chính là cơ chế làm `notes` biến mất mà vẫn báo thành công. Nếu giao diện cũ gửi thừa trường thì lộ ra ngay ở bước kiểm thử thay vì mất dữ liệu sau này.

**Q10. Gói trả phí có áp cho lệnh tạo lịch xem và ghi hoa hồng từ web không?** Bot kiểm gói Pro ở màn xem danh sách lịch xem và danh sách hoa hồng, còn các nút tạo thì tôi chưa thấy kiểm (mục 7).
- A. Web không kiểm lúc tạo (giữ như hôm nay), chỉ kiểm khi xem danh sách như bot.
- B. Web kiểm gói Pro lúc tạo (`402`).
- **Khuyến nghị: A**, cho đến khi chủ dự án xác nhận bot cố ý để mở lúc tạo. Nếu đó là sơ hở của bot thì sửa **cả hai đường cùng lúc** (B), không chỉ web.

**Q11. Mô tả căn: lưu ở đâu để ăn điểm? (số đo: sửa mô tả 21 → 21 điểm.)** Hôm nay web ghi vào cột `raw_text` (ghi đè tin gốc!), còn bảng điểm đọc `parsed["description"]`.
- A. Ghi vào `parsed["description"]` và **không đụng `raw_text`** (giữ tin gốc), cho cả bot lẫn web.
- B. Giữ `raw_text`, và đổi bảng điểm đọc từ đó.
- C. Giữ nguyên, chấp nhận mô tả không có điểm.
- **Khuyến nghị: A.** `raw_text` là tin gốc bot dán, dùng cho dò trùng và truy vết; ghi đè nó khi sửa mô tả là mất bằng chứng. Cần xác nhận không nơi nào đọc `parsed["description"]` với ý khác [chưa kiểm hết]. Đây là thay đổi chạm schema điểm nên phải qua phiên giữ listing-quality.

**Q12. Ghi nhận hoa hồng có cho đánh dấu "đã nhận" ngay lúc tạo không?** Chỉ hỏi vì quyết định Q2 đã duyệt cột "broker đã nhận" nhưng chưa nói giá trị lúc tạo.
- A. Luôn "chưa nhận" lúc tạo; đánh dấu sau bằng lệnh sửa hoa hồng (R7 trong api-coverage, chưa đặc tả ở đây).
- B. Cho tick "đã nhận" ngay trong form.
- **Khuyến nghị: A** cho đợt này (form 2.10 không có ô này, câu gợi ý trong form là "nằm ở Chờ nhận cho đến khi bạn đánh dấu"). Lệnh đánh dấu cần đặc tả riêng.

### 8.1 Chủ dự án đã quyết (17/10/2026)
- Q1: A — đợt này không tải ảnh từ web, ảnh gửi qua bot.
- Q2: A — căn thêm từ web chưa có ảnh nằm ở pending_info như bot.
- Q3: A — luật khoảng tiền áp chung cho bot và web ở tầng DB (ngân sách 1 triệu–200 triệu/tháng, min ≤ max; hoa hồng 100.000 đ–5 tỷ; dưới 1.000 thì hỏi "ý anh là X triệu?"). Đếm số bản ghi vi phạm trên bản sao DB thật trước khi bật.
- Q4: chặn giờ quá khứ quá 5 phút và xa hơn 1 năm; bắt buộc có khách; căn không bắt buộc.
- Q5: A — số tiền hoa hồng bắt buộc > 0.
- Q6: A — ghi hoa hồng tự chuyển khách sang "đã thuê" như bot.
- Q7: B — web vượt giới hạn chỉ trả 429, không ghi vi phạm.
- Q8: A — bảng write_keys + header Idempotency-Key cho 4 lệnh POST.
- Q9: A — trường lạ trả 400 unknown_field; đồng thời sửa để ghi chú khách (notes) lưu được thật.
- Q10: A — giống bot, chỉ kiểm gói Pro khi xem danh sách.
- Q11: A — mô tả lưu vào parsed description, không ghi đè raw_text, cho cả bot và web.
- Q12: A — deal luôn "chờ nhận" lúc tạo; lệnh đánh dấu đã nhận đặc tả riêng.
- Thêm: môi giới được sửa hoặc xoá deal khi deal chưa đánh dấu đã trả phí; mỗi lần sửa ghi nhật ký số cũ → số mới để chủ dự án đối soát. Lệnh này cần đặc tả bổ sung (đường dẫn, quyền sở hữu, ảnh hưởng tới chặn trùng 30 ngày và công nợ).

### 8.2 Chủ dự án đã quyết thêm (18/10/2026, giờ Việt Nam)

Quyết định bằng hộp hỏi, trong lúc gác cổng lượt C (sáu lệnh ghi web):

- **Ghi chú khách chỉ nối thêm**, như bot: thêm qua POST /api/client/<id>/notes, có giờ. PUT khách có trường notes → 400 use_notes_route.
- **Đặt lịch xem cho khách đã có mà không gõ tên** → lấy tên từ hồ sơ khách, cả bot lẫn web. Ghi hoa hồng chỉ có mã khách cũng lấy tên từ hồ sơ.
- **Căn thêm từ web cứ lưu**, ở trạng thái chờ thông tin vì chưa có ảnh; web không chặn trùng theo chữ. Trùng được tìm theo **mã băm ảnh** khi ảnh về qua bot (dùng bước kiểm ảnh trùng sẵn có), rồi bot hỏi môi giới như hiện nay. Lối gửi ảnh cho đúng căn: liên kết mở bot với tham số photos_<mã căn>; bot kiểm căn đó thuộc môi giới trước khi nhận ảnh.
- **Căn đã xoá không làm đích được**: căn gốc khi đánh dấu trùng, căn trong lịch xem, căn của hoa hồng mà đã xoá → 404 như căn không phải của mình. Giới hạn 10 tin mỗi giờ vẫn đếm mọi căn, kể cả căn đã xoá, như bot.
- **Khu vực và phường kiểm theo danh mục**, áp chung bot và web. Danh mục phường tra từ Nghị quyết 1251/NQ-UBTVQH15 (hiệu lực 1/1/2025) và 1659/NQ-UBTVQH15 (hiệu lực 1/7/2025): nhận **cả tên cũ lẫn tên mới** (56 phường/xã trước 2025, các phường sau đợt nhập 1/1/2025, các phường mới từ 1/7/2025), lưu đúng chính tả chuẩn của tên đã gõ, **không đổi tên cũ sang tên mới** (nhiều tên mới trùng tên cũ nhưng khác phạm vi). Bốn khu không phải phường chính thức (An Thượng, Bạch Đằng, Bà Nà, Hòa Cường) vẫn được nhận và giữ danh sách đường.
- **Phạm vi đợt này**: phần đọc cộng năm form ghi (thêm/sửa căn, thêm/sửa khách, đặt lịch xem, ghi hoa hồng), triển khai sau khi chủ dự án thử trên Telegram thật. Sửa/xoá hoa hồng và nhắc việc làm đợt sau.

Quy ước kỹ thuật chốt khi gác cổng (không phải quyết định của chủ dự án, ghi để không bàn lại): các hàm dựng chuỗi dùng chung của bot trả chữ thô; chỉ thoát ký tự HTML tại đúng chỗ gửi tin có định dạng HTML.
