# LOCCREATE — chuẩn hoá vị trí lúc TẠO căn (bot = web)

Đặc tả + test chấp nhận: Opus, vòng 0, 08/11/2026, trên `a7eb968`, nhánh `loccreate`.
Test chấp nhận: `tests/test_loccreate.py` (+ `tests/data/loccreate_rid50.json`). Tệp chấp nhận (R21):
người code không sửa, đổi tên, skip hay xfail; test có vẻ sai thì dừng, báo tệp:dòng + lý do.

## 0. Bối cảnh
LOCFORM (`.coord/locform/spec.md` mục 2, dòng 79-80) chỉ chuẩn hoá đường/toà/hẻm khi **sửa**
(`edit_listing_field`) và ở form tạo căn web. Đường tạo của parser/AI, forward, bot hỏi-từng-bước
(`feat_intake._guided_finish` → tổng hợp chữ → `_process_buffer` → parser) chưa đi qua luật chung.
Số đo của điều phối 08/11: parser trên 50 tin RID50 ra 39 street / 5 building, 0 lệch tên danh mục;
1 phường 'Hội An' ngoài danh mục; 22 căn DB thật (đều căn thử): 1 street lệch ('Hải Phòng' →
'Đường Hải Phòng'), 1 alley_info 'Hẻm' (không phải mã).

Mọi đường tạo căn (bài dán, forward, AI, bot hỏi từng bước, web, `write_core`, `review_queue`) đều
gọi `db.create_listing` (đo bằng grep 08/11: ngoài script dev/e2e chỉ có `write_core.py:51`,
`review_queue.py:371`). Nên chốt đặt ở đó.

## 1. Quyết định chủ dự án (08/11, không đổi)
1. Một chốt trong `db.create_listing`: `street` = `location_fields.canonical_street`,
   `building_name` = `canonical_building`, `alley_info` = `canonical_alley`. `listing_ai` bỏ
   `_canonical_street` riêng, gọi `location_fields`; hai luật riêng của nó (so khớp y/i, bí danh
   '2/9'/'02/09' → '2 Tháng 9') chuyển vào `location_fields`. Đường sửa (`normalize_edit`) giữ nguyên.
2. Phường không thuộc quận lúc tạo → bỏ phường (ward=None, bỏ ward_written), giữ quận, ghi một dòng
   nhật ký sửa. Không ném lỗi, căn vẫn tạo.
3. Parser đặt `alley_info` là mã chỉ khi chữ rõ; mơ hồ/mâu thuẫn → không ghi. Bot hỏi-từng-bước
   không thêm bước.
4. Phường ngoài danh mục (vd 'Hội An') giữ như hiện nay.

## 2. Luật

### 2.1 `location_fields` (một nơi duy nhất cho luật tên đường)
- Hàm công khai mới **`street_match(text) -> str | None`**: tên danh mục (giữ tiền tố số nhà như gõ)
  hoặc `None` khi không khớp / rỗng. Thứ tự thử, mỗi bước trên cả cụm rồi (nếu có tiền tố số nhà theo
  `_split_prefix`) trên phần sau tiền tố:
  1. khoá chuẩn (`locations._norm` + bỏ `duong|street|st` đầu) có trong `street_by_norm` → tên đó;
  2. so khớp y/i: khoá danh mục có `y→i` bằng khoá gõ có `y→i` → tên đó. Đo 08/11: 3404 tên, **0**
     cặp tên khác nhau trùng sau `y→i`; nếu sau này có > 1 tên trùng thì trả `None` (mơ hồ);
  3. bí danh số: `2/9`, `02/09` → khoá `2 thang 9` (catalog: '2 Tháng 9').
- `canonical_street(text)` = `street_match(clean) or clean` (chuỗi đã gộp khoảng trắng); không phải
  chuỗi → trả nguyên (như hiện nay). `canonical_street` **gọi `street_match` qua tên toàn cục của
  module** (test monkeypatch `location_fields.street_match`).
- `in_catalog("street", v)` = `street_match(v) is not None`. `normalize_edit`, `suggest`,
  `canonical_building`, `canonical_alley`, `ward_fits`, `check_area`: giữ hành vi (đường sửa giờ cũng
  hưởng y/i và 2/9 vì dùng chung `canonical_street` — đây là ý của quyết định 1, không phải đổi hành vi
  khác).

### 2.2 `listing_ai`
- Xoá `_canonical_street`. Mọi chỗ dùng (`:148`, `:150`, `:358`, `:401`, `:507`):
  chỗ cần "có trong danh mục không / tên danh mục hay None" → `location_fields.street_match(...)`;
  chỗ gán giá trị (`:507`) → `location_fields.canonical_street(value)`.
- Khác biệt đã biết: `street_match` nhận tiền tố số nhà ('12 Lê Duẩn' → '12 Lê Duẩn' thay vì `None`).
  `_street_candidates` đã bỏ số đầu nên tra quận/phường theo đường vẫn khớp. `_street_in_text` vẫn nhận
  `value` gốc nên kiểm "có trong tin" không đổi. Test cũ `test_listing_ai*.py` + RID50 phải xanh.
- `listing_ai` không tự ghép thêm luật đường nào khác (`_complete_numbered_street` giữ, chỉ đổi hàm gọi).

### 2.3 Chốt trong `db.create_listing`
Sau `_check_parsed_fields` (cả `lenient=True` lẫn mặc định), trên dict đã kiểm:
1. `street`, `building_name`, `alley_info` có mặt và khác `None` → qua `canonical_street` /
   `canonical_building` / `canonical_alley` (gọi qua `location_fields.<tên>` để monkeypatch được).
   Nếu `parsed` có khoá `location` dạng dict thì áp `street`/`building_name` bên trong như
   `normalize_edit("location", ...)`.
2. Phường: khi có cả `district` và `ward` (ward lúc này đã là tên đơn vị mới do `area_levels` trả về,
   vd 'Phước Mỹ' → 'An Hải') và `not location_fields.ward_fits(district, ward)` → nhớ `old = ward`,
   đặt `ward = None`, bỏ `ward_written`, giữ `district`. Sau câu INSERT, trong **cùng giao dịch**, ghi
   đúng một dòng `_log_field_edit(conn, listing_id, "ward", old, None, changed_by, now)` (cùng dạng
   `edit:ward:<cũ>` → `edit:ward:None` như LOCFORM đổi quận, `db/listings.py:439`). Không ném lỗi.
   Không có quận, hoặc phường không có đơn vị danh mục → không làm gì (không có dòng nhật ký).
3. Không đặt chốt trong `_check_parsed_fields` (hàm này còn dùng cho `update_listing`, `:235/:244`,
   ngoài phạm vi). Chốt không đổi `missing_fields` (phường không phải trường bắt buộc).
- `webapp/api.py` POST `/api/listings`: giữ nguyên (đã `normalize_edit` + `check_area` → 400
  `ward_not_in_district` khi phường lệch). Gọi chuẩn hoá hai lần là vô hại (hàm luỹ đẳng).
- **Bot và web khác nhau có lý do ở ca phường lệch quận** (chủ dự án quyết 08/11): web giữ lỗi 400
  vì người gõ form sửa ô phường được ngay; bot/lenient (bài dán, forward, AI, hỏi-từng-bước) bỏ phường,
  giữ quận, ghi nhật ký, vì không có ai để hỏi lại trong lúc tạo. Test bot=web cho ca này chốt đúng
  hai hành vi đó; mọi trường vị trí khác phải giống nhau giữa hai đường.

### 2.4 Parser đọc hẻm (`parser.py`)
Hàm mới `parse_alley(text) -> (code | None, confidence)`, gọi trong `_parse_listing_uncached`
(`set_field("alley_info", ...)`). Làm trên chữ đã bỏ dấu, chữ thường. Mã lấy từ
`listing_codes.CODE_TABLE['alley_info']`: `frontage`, `car_alley`, `moto_alley`.
- **Dương tính** (chữ rõ):
  - `frontage`: `mặt tiền` / `mặt đường` đứng như vị trí của căn (vd "nhà mặt tiền đường Lê Duẩn",
    "nhà mặt đường Hùng Vương"); tiếng Anh `frontage house`, `frontage` + tên đường/`street`, `street front`.
  - `car_alley`: `kiệt|hẻm|ngõ` + trong ≤ 2 từ `ô tô|oto|ôtô|xe hơi`; `ô tô|oto|xe hơi` + `vào tận
    nơi|vào tận nhà|đỗ cửa|đậu cửa|vào được`; tiếng Anh `car alley`, `car-accessible alley`.
  - `moto_alley`: `kiệt|hẻm|ngõ` + ≤ 2 từ `xe máy`; tiếng Anh `motorbike alley`, `scooter alley`.
- **Không ghi** (bẫy, mỗi loại có test):
  - gần/cách/sát/near/close to + `mặt tiền|mặt đường|frontage|main road` (vd "gần mặt tiền",
    "cách mặt đường 50m");
  - số đo mặt tiền: `mặt tiền` (có thể có `rộng|ngang` xen) **liền sau là số + m**, hoặc
    `ngang mặt tiền …m`, hoặc `<số>m frontage` (đây là chỗ `parser.py:268` đang dùng chữ
    `mặt tiền` để loại số đo khỏi giá — không được làm hỏng: 'mặt tiền 5m' vẫn không thành giá);
  - `kiệt`/`hẻm`/`K12` đứng một mình hoặc làm tiền tố địa chỉ ("kiệt Lý Thái Tổ", "K12 Lê Duẩn",
    "nhà kiệt Nguyễn Chí Thanh") — không phải lớp ô tô/xe máy;
  - tiện ích đỗ xe: `chỗ đậu/đỗ ô tô`, `bãi đỗ`, `garage`, `car parking`, `motorbike parking`,
    `chỗ để xe máy`; `xe máy` không gắn với kiệt/hẻm ("thu mua xe máy cũ");
  - phủ định: `không|ko|chẳng|not|no` trong ≤ 2 từ trước, hoặc `không vào được|ko vào được|can't`
    sau ("ô tô không vào được");
  - tìm thấy **hai mã khác nhau** trong một tin → `None` (mâu thuẫn).
- **Chỉ nhà nguyên căn / villa** (chủ dự án quyết 08/11): ghi `alley_info` chỉ khi `property_type`
  mà parser đọc được của chính tin đó là `house` hoặc `villa` — đúng danh sách `propertyTypes: ['house',
  'villa']` mà form dùng để hiện ô hẻm (`webapp/static/v2/pages-forms.js:280`). Căn hộ / chung cư /
  studio / phòng, hoặc loại không đọc được (`None`) → không ghi dù chữ rõ ('căn hộ mặt tiền đường',
  'mặt tiền biển', 'Frontage house on…' mà parser không ra loại). Bot hỏi-từng-bước không thêm bước: nếu chữ tổng hợp
  (`_guided_to_raw`, "đường <đường gõ>") chứa cụm rõ thì cùng luật áp dụng — không có nhánh riêng.

## 3. Tệp
- **Được sửa:** `location_fields.py`, `db/listings.py` (chỉ `create_listing` + hàm phụ mới),
  `listing_ai.py`, `parser.py`.
- **Không đụng:** `webapp/share.py`, route `/s/`, `renter_*`, `webapp/static/v2/pages-*.js`,
  `webapp/api.py`, `feat_intake.py`, `review_queue.py`, `write_core.py`, `map_geo.py`,
  `data/*.json` (danh mục), `tests/acceptance/**`.
- **Test cũ có thể phải cập nhật (ghi lý do trong commit, từng tệp):** test tạo căn qua
  `db.create_listing` với tên đường/toà/hẻm chưa đúng chữ danh mục rồi so nguyên giá trị đã lưu (giờ
  lưu tên danh mục / mã); test có phường lệch quận trong dữ liệu mẫu rồi so phường đã lưu; test đếm số
  dòng `tg_events` ngay sau khi tạo một căn có phường lệch (thêm một dòng `edit:ward`). Không sửa test
  nào ngoài các loại này; test chấp nhận cũ (`tests/acceptance/**`) không sửa.
- Người code chạy toàn bộ bộ test và liệt kê test đổi trạng thái so với `a7eb968`.

## 4. Bản đồ test → luật (`tests/test_loccreate.py`)
| Nhóm test | Luật | Trên a7eb968 |
|---|---|---|
| `test_create_stores_catalog_street` (5 chữ × strict/lenient) | 2.3.1 street | đỏ 8, xanh 2 (dòng 'K12 Lê Duẩn' đã đúng chữ) |
| `test_create_keeps_unknown_street_as_typed` | 2.1 (gộp khoảng trắng) | đỏ |
| `test_create_stores_catalog_building` / `_keeps_unknown_building` | 2.3.1 building | đỏ 6 / xanh |
| `test_create_stores_alley_code` / `_keeps_old_alley_text` | 2.3.1 alley | đỏ 8 / xanh 2 |
| `test_location_fields_has_listing_ai_rules`, `test_street_match_is_none_outside_catalog`, `test_create_applies_yi_and_29_rules` | 2.1 | đỏ (chưa có y/i, 2/9, `street_match`) |
| `test_listing_ai_has_no_private_street_rule`, `test_listing_ai_street_goes_through_location_fields` | 2.2 | đỏ |
| `test_listing_ai_keeps_its_cases`, `test_edit_path_unchanged` | 2.2 / 2.1 giữ ca cũ | xanh (chốt) |
| `test_create_drops_ward_outside_district` (3 cặp × 2) | 2.3.2 | đỏ 6 |
| `test_create_keeps_fitting_ward`, `test_ward_outside_catalog_as_today` | 2.3.2 / quyết định 4 | xanh (chốt) |
| `test_parser_reads_clear_alley` (11 câu dương vi + en, đều đọc ra house/villa) | 2.4 | đỏ 11 |
| `test_parser_no_alley_outside_house_villa` (7 câu: căn hộ ×3, studio, phòng, loại không rõ ×2) | 2.4 chỉ nhà/villa | xanh (chốt) |
| `test_parser_leaves_unclear_alley_empty` (12 bẫy), `test_parser_alley_does_not_disturb_price` | 2.4 | xanh (chốt) |
| `test_bot_equals_web_on_create` (2 ca) | 2.3 bot = web: `_process_buffer` (đầu ra parser cố định) vs POST `/api/listings` thật | đỏ 2 |
| `test_bot_and_web_on_ward_outside_district` | 2.3.2: web 400 + không lưu; bot bỏ phường giữ quận | đỏ (phần bot; phần web đã xanh) |
| `test_rid_street_building_unchanged` (8 tin RID50) | chống hồi quy parser | xanh (chốt) |
| `test_rid_alley` (8 tin) | 2.4 trên tin thật | đỏ 1 (RID-3d1ac9176c "car alley off Tieu La"), xanh 7 |


## 5. Đã chốt (chủ dự án 08/11) và để sau
1. Phường lệch quận: web giữ 400, bot/lenient bỏ phường (mục 2.3). Đã chốt.
2. Hẻm chỉ ghi cho house/villa (mục 2.4). Đã chốt.
3. Dữ liệu cũ (1 căn 'Hẻm', 1 street 'Hải Phòng') không sửa trong lượt này.
4. Để danh sách sau: parser ra tên rác — street 'King Bedrooms' (RID-cbecea0cd5), building 'Nhà 2'/'Nhà 3' (RID-622e2e1461, RID-1608b219da, RID-11f024a4a4).

## 6. Kết quả vòng 0 (đo 08/11 trên `a7eb968`)
- `python -m pytest -q tests/test_loccreate.py` (cwd = cây LCR): **103 test, 54 đỏ / 49 xanh** (vòng 0 lần 2, sau hai quyết định 08/11; lần 1: 94 test, 52/42). Mọi đỏ
  đúng lý do ghi trong docstring (chưa chuẩn hoá lúc tạo, chưa có `street_match`/y-i/2-9 trong
  `location_fields`, `listing_ai` còn hàm riêng, chưa bỏ phường lệch, parser chưa đọc hẻm). 42 xanh là
  chốt giữ hành vi (tên lạ, chữ hẻm cũ, phường hợp lệ, 'Hội An', 12 bẫy hẻm, giá 'mặt tiền 5m',
  ca AI cũ, normalize_edit, RID50 street/building, 7 câu hẻm rõ trên loại không phải nhà/villa, phần web
  của ca phường lệch).
- Test hiện có liên quan, cùng `a7eb968`: `tests/acceptance/locform`, `addrfix`, `hoian`,
  `test_area_levels`, `test_dup_street_rule`, `test_listing_ai`, `test_listing_ai_numbered_street`,
  `test_parser_misreads`, `test_parser_price_street_number`, `test_parser_studio_negation`,
  `test_rent_price_parser`, `test_small2_locations`: **277 xanh, 6 xfail, 0 đỏ** (180 s). Sau khi code
  các tệp này phải giữ 0 đỏ.
