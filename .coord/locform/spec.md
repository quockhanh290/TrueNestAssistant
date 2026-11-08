# LOCFORM — mục "Vị trí" của form căn: chọn phường, gợi ý đường/toà, nút hẻm

Đặc tả vòng 0 (Opus, 08/11/2026), mốc main `dc25b5d`. Test chấp nhận: `tests/acceptance/locform/`
(tệp chấp nhận, luật R21: không sửa/đổi tên/skip/xfail; test có vẻ sai thì dừng, báo tệp:dòng + lý do).

## 0. Quyết định chủ dự án (Khanh, 08/11, xem ảnh form Sửa căn, mục Vị trí)
"Chọn phường, gợi ý đường/toà":
- Phường/xã: ô CHỌN lọc theo quận, cùng nguồn với form khách.
- Đường / địa chỉ và Toà nhà: gõ + gợi ý từ danh mục giống bot; vẫn lưu được tên không có trong
  danh mục, kèm nhãn nhỏ "chưa có trên bản đồ"; số nhà/kiệt trước tên đường giữ nguyên.
- Hẻm / mặt tiền: nút chọn Mặt tiền / Hẻm ô tô / Hẻm xe máy.
- Máy chủ giữ luật, bot = web, một hàm dùng chung.

## 1. Hiện trạng đã đo (dc25b5d)
| Chỗ | Hiện trạng |
|---|---|
| Form căn, `webapp/static/v2/pages-forms.js:268-273` | `ward`, `street`, `building_name`, `alley_info` đều là ô text tự do. Form tạo căn (`:231-232`) cũng có `building_name`, `street` text. |
| Form khách `pages-forms.js:584` | `ward` là `select`, `options: wardOpts` (`:85`, lọc `AREA_OPTIONS.wards` theo `districts`), `dependsOn: 'district'`; nguồn `GET /api/area-options` (`webapp/api.py:141` → `locations.client_area_options()`), `api2.js:143 areaOptions()` có cache. |
| Lưu web | `api.update_listing` (`webapp/api.py:518`) kiểm từng trường bằng `db.listings._check_parsed_value` rồi ghi từng trường qua `listing_rules.edit_listing_field` (district/street/building_name đi dưới dạng `location`). |
| Lưu bot | `feat_listings._finish_edit` (`:1280`) gọi cùng `listing_rules.edit_listing_field(..., source="bot")`; chữ địa chỉ được `listing_parser` tách thành dict `location`. |
| Phường | `db/validate.catalog_location` chỉ kiểm tên có trong danh mục cũ; `locations.area_levels` chuẩn về đơn vị 2025. **Không kiểm phường có thuộc quận không** (đo: ghi `ward=Hòa Cường` cho căn `district=Sơn Trà` được chấp nhận). Đổi quận không xoá phường cũ. |
| Đường | Bot gợi ý bằng `locations.search_streets` (`feat_intake.py:6013`), có nút "Dùng đúng chữ em gõ". Lưu: chuỗi nguyên văn, không chuẩn hoá. `street_by_norm` có khoá đã bỏ dấu + bỏ tiền tố "đường" (`"an duong vuong"` → `"Đường An Dương Vương"`; danh mục cũng có tên kiệt như `"K391 Nguyễn Văn Linh"`). `search_streets("12 an duong vuong")` trả `[]` (số nhà làm hỏng tìm). |
| Toà nhà | `buildings.load_catalog()` (danh mục người dùng + 952 OSM, có `aliases`, ví dụ `"golden bay"` → `"Danang Golden Bay"`); bot tìm bằng `buildings.search_buildings`. Lưu nguyên văn. |
| `alley_info` | Xem mục 1a. |

### 1a. Đo `alley_info` (đọc chỉ-đọc `mode=ro`)
- Không có bộ ghi nào ngoài ô text của form web: parser, AI đọc tin, bot đều không ghi `alley_info`
  (grep `alley_info` trong mã sản phẩm: chỉ `schema.py:48` kiểu `string`, `listing_rules.py:575` danh
  sách trường sửa được, `api.py:200` trả ra, `share.py` cấm lộ, `pages-forms.js`, `pages-listings.js:492` hiện nguyên văn).
- `C:/tmp/rid_testdb/rid_test.db`: 0/296 căn có `alley_info`.
- `broker_bot.db`: 1/23 căn, giá trị `"Hẻm"` (căn `house`).
- `data/listing_codes.json`: không có mục `alley_info`.
→ **Chưa có bộ giá trị chuẩn.** Lượt này tạo bộ mã mới; giá trị chữ tự do cũ được giữ.

## 2. Luật máy chủ — một module dùng chung `location_fields.py` (gốc repo)
Bot và web chỉ đi qua module này; `listing_rules.edit_listing_field` gọi nó cho mọi nguồn
(`source="bot"` hay `"webapp"`), và `api.update_listing` gọi nó trong bước kiểm trước khi ghi
(để lỗi không làm căn ghi dở). Không chép luật sang feat_*.py hay api.py.

Hàm bắt buộc (tên cố định, test gọi/monkeypatch theo tên):
1. `canonical_street(text) -> str | None`
   - Rỗng/None → None. Trim, gộp khoảng trắng.
   - Khớp nguyên chuỗi với danh mục (`locations._norm` + bỏ tiền tố đường/street/st) → tên danh mục
     (`"k391 nguyen van linh"` → `"K391 Nguyễn Văn Linh"`, `"an duong vuong"` → `"Đường An Dương Vương"`).
   - Không khớp nguyên chuỗi: tách **tiền tố số nhà** = chuỗi token đầu chứa chữ số hoặc là một trong
     `số, so, kiệt, kiet, k, hẻm, hem, ngõ, ngo` (so sánh sau bỏ dấu, chữ thường); phần còn lại khớp
     danh mục → `tiền tố nguyên văn + " " + tên danh mục` (`"12 an duong vuong"` → `"12 Đường An Dương Vương"`,
     `"Kiệt 45 an duong vuong"` → `"Kiệt 45 Đường An Dương Vương"`).
   - Không khớp → chuỗi đã trim nguyên văn (không đổi hoa/thường, không bỏ dấu).
   - Hợp với `map_geo._street_key` (bỏ token có số đầu + tiền tố đường): giá trị chuẩn phải cho ra
     cùng khoá bản đồ như tên danh mục (phụ thuộc MAPFIX1, mục 6).
2. `canonical_building(text) -> str | None`: rỗng → None; khớp **nguyên khoá** (tên hoặc alias, sau
   `buildings._norm`, trim) → `name` của mục danh mục; không khớp → nguyên văn đã trim. Không khớp
   chuỗi con ("monarchy" không tự thành "The Monarchy" nếu không phải alias).
3. `in_catalog(field, value) -> bool` cho `street` / `building_name` (True khi hàm chuẩn hoá trả tên
   danh mục, kể cả có tiền tố số nhà).
4. `check_area(district, ward) -> {"district", "ward"}`: ward qua `catalog_location` + `area_levels`
   như cũ; nếu cả hai có giá trị, ward chuẩn là đơn vị trong `unit_map` và `district` không nằm trong
   `old_districts` của nó → `FieldError("ward", "ward_not_in_district")`.
   `listing_rules.listing_error_text("ward", "ward_not_in_district")` = câu tiếng Việt có
   "không thuộc quận" (ví dụ "Phường/xã này không thuộc quận đã chọn, anh chọn lại giúp em nhé.").
   Web trả 400 `{"error":"bad_field","field":"ward","reason":"ward_not_in_district","error_vi":…}`; căn không đổi.
   Kiểm trên **cặp cuối cùng** (giá trị gửi lên, thiếu thì lấy giá trị đang lưu), không phụ thuộc thứ tự khoá trong body.
5. **Đổi quận làm phường cũ không còn thuộc quận mới → máy chủ xoá phường** (`ward` = None, bỏ
   `ward_written`, ghi nhật ký sửa). Lý do chọn xoá thay vì hỏi: bot sửa địa chỉ bằng một câu chữ
   tự do, không có chỗ hỏi lại; form web đã tự xoá ô phường khi đổi quận (`dependsOn`), nên hai bên
   cho cùng kết quả. Gửi kèm phường mới hợp lệ trong cùng lần lưu thì giữ phường mới.
6. `canonical_alley(value) -> str | None`: bộ mã mới trong `data/listing_codes.json`, mục
   `alley_info`, đủ 5 ngôn ngữ như các mục khác:
   `frontage` (vi "Mặt tiền"), `car_alley` ("Hẻm ô tô"), `moto_alley` ("Hẻm xe máy").
   Mã (không phân biệt hoa thường) → mã; nhãn vi bỏ dấu khớp (`"hem o to"`, `"Mặt tiền"`) → mã;
   chữ khác → nguyên văn đã trim (giá trị cũ kiểu "Hẻm", "Hẻm 3m" vẫn ghi/đọc được).
   Chi tiết căn (`GET /api/listing/<id>`) thêm `alley_label` = `listing_codes.label("alley_info", v)`
   (mã → nhãn vi, chữ cũ → nguyên văn); `alley_info` vẫn trả giá trị thô.
   `pages-listings.js` hiện `alley_label` (không hiện mã thô).
7. Chi tiết căn thêm `location_catalog: {"street": bool, "building_name": bool}` (từ `in_catalog`)
   để form hiện nhãn "chưa có trên bản đồ" khi mở lại căn.

Phạm vi ghi: mọi lần sửa qua `edit_listing_field` (bot + web) và form tạo căn web
(`POST /api/listings`, trường `street`/`building_name`). Đường tạo căn của parser/AI và luồng
hỏi-từng-bước của bot (`feat_intake` guided) **không đổi trong lượt này** (ghi vào danh sách sau).

## 3. API gợi ý mới
`GET /api/location-suggest?kind=street|building&q=<chữ>` (xác thực như mọi route broker).
- 200 `{"items": [{"name": <tên danh mục>, "value": <giá trị sẽ điền vào ô>}]}`, **≤ 5 mục**.
  `value` = tiền tố số nhà nguyên văn + " " + `name` khi q có tiền tố (`"12 an duong vuong"` → value
  `"12 Đường An Dương Vương"`), không có tiền tố thì `value == name`.
- Tìm theo chữ không dấu (dùng `locations.search_streets` / `buildings.search_buildings` sau khi tách tiền tố).
- `q` rỗng hoặc < 2 ký tự sau tách tiền tố, hoặc không có kết quả → 200 `{"items": []}`.
- `kind` khác → 400 `bad_field` (field `kind`).
- `api2.js`: `locationSuggest(kind, query)` → Promise của body trên. Trang không gọi `fetch`.

## 4. Giao diện (form Sửa căn `/listings/:id/edit`, và form Thêm căn cho đường/toà)
- `ward`: `type: 'select'`, `options` = `wardOpts` (cùng hàm, cùng `API.areaOptions()` với form khách),
  `dependsOn: 'district'`, `keep` cho giá trị đang lưu không có trong danh sách (căn cũ vẫn hiện đúng
  phường, không bị gửi đi khi không đổi). Đổi quận → phường khác quận bị xoá trong form.
- `street`, `building_name`: ô gõ (`<input name="street">` / `name="building_name"`) + danh sách gợi ý:
  - gõ → sau debounce (≤ 400 ms) gọi `API.locationSuggest('street'|'building', chữ)`;
  - mỗi gợi ý là phần tử có `data-suggest-pick="<tên trường>"` và `data-value="<value>"`, hiện `name`;
    chạm → điền `value` vào ô (là giá trị gửi đi khi lưu);
  - trạng thái: đang tải (chữ "Đang tìm"), rỗng ("chưa có trên bản đồ" — vẫn lưu được chữ đã gõ),
    lỗi mạng (chữ "Không tải được gợi ý", ô vẫn giữ chữ và vẫn lưu được); 401 đi theo xử lý chung của api2.js;
  - danh sách gợi ý nằm trong phần tử `[data-suggest-list="<tên trường>"]` và nên được cập nhật tại
    chỗ (không vẽ lại cả form) để ô gõ không mất focus/bàn phím trên máy thật; test chấp nhận cả hai cách;
  - mở căn có `location_catalog.street === false` (hoặc `building_name`) và ô có chữ → hiện nhãn nhỏ
    "chưa có trên bản đồ" dưới ô đó.
- `alley_info`: `type: 'chips'`, `options` = `codeOptions('alley_info')` (3 nút, từ `/api/listing-codes`);
  giá trị cũ không thuộc bộ mã hiện thêm như một nút đang chọn (nhãn = nguyên văn) và không bị gửi
  khi người dùng không đổi ô đó. Vẫn chỉ hiện cho `house`/`villa` như cũ.
- Luật repo: không mã hex ngoài `tokens.css`; không `fetch(` ngoài `api2.js`/`platform.js`; danh sách
  gợi ý không phải thanh đáy/nút nổi; ẩn nút đáy khi bàn phím mở giữ như cũ.

## 5. Bản đồ test → luật
| Tệp | Luật |
|---|---|
| `test_locform_server.py` | 2.1–2.7 qua HTTP thật (`parity_helpers.web_call`) |
| `test_locform_parity.py` | bot = web: cùng đầu vào cho cùng giá trị lưu; monkeypatch `location_fields.*` đổi kết quả cả hai đường |
| `test_locform_suggest.py` | mục 3 |
| `test_locform_form.py` | mục 4, chạy trang thật trong node (ui2.js + forms.js + pages-forms.js, DOM giả như `tests/acceptance/wardform`) + quét tĩnh |

## 6. Phụ thuộc và xung đột tệp
- **UIROW** đang sửa `pages-forms.js` / `app2.css` ở cây khác: LOCFORM rebase sau UIROW; test
  không ghim chiều cao dòng hay lớp CSS, chỉ ghim `name=`, `data-suggest-pick`, `data-value`, `data-chips`, chữ trạng thái.
- **MAPFIX1** (cây TrueNestMAP) dùng tên đường cho bản đồ: giá trị chuẩn của `canonical_street`
  giữ đúng tên danh mục sau tiền tố số nhà nên `map_geo._street_key` vẫn khớp; không sửa `map_geo.py` trong lượt này.
- Tệp dự kiến sửa: `location_fields.py` (mới), `db/listing_rules.py`, `db/listings.py` (xoá phường khi
  đổi quận), `webapp/api.py`, `webapp/server.py` (route), `data/listing_codes.json`,
  `webapp/static/v2/{api2.js,forms.js,pages-forms.js,pages-listings.js}`, có thể `app2.css` (chỉ token).
- Không sửa `feat_intake.py` trong lượt này.

## 7. Điểm cần Khanh quyết (đặc tả đã chọn mặc định in đậm)
1. Lưu hẻm dạng **mã (frontage/car_alley/moto_alley, hiện nhãn theo ngôn ngữ)** / chữ tiếng Việt.
2. Đổi quận làm phường lệch: **máy chủ tự xoá phường** / hỏi lại trước khi lưu.
3. Bot hỏi-từng-bước lúc tạo căn và parser: **để lượt sau** / chuẩn hoá đường-toà luôn trong lượt này.

## 8. Kết quả vòng 0 (đo 08/11)
- Trên `dc25b5d`: 59 test, **52 đỏ / 7 xanh**. 7 xanh là chốt giữ hành vi cũ (tên lạ lưu nguyên ở
  đường bot=web, phường không dấu → tên chuẩn, đổi quận giữ phường còn thuộc, cặp quận+phường hợp lệ,
  quét hex/fetch, `_finish_edit` vẫn gọi hàm chung). Đỏ đúng lý do: thiếu `location_fields`, thiếu
  route gợi ý, ô phường/hẻm còn là text, không chuẩn hoá đường/toà, không chặn phường ngoài quận.
- Bản tham chiếu ở cây tạm (đã xoá): 59/59 xanh. Đột biến bị bắt: bỏ chặn phường ngoài quận (4 đỏ),
  bỏ tách số nhà (4 đỏ), đổi quận không xoá phường (2 đỏ), bỏ nhãn "chưa có trên bản đồ" (1 đỏ),
  hẻm không chuẩn mã khi viết hoa (1 đỏ), bỏ cả hai giới hạn 5 mục (1 đỏ).
