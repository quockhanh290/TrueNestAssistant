# MISSFIX — "Thiếu N" một luật, "Nên thêm" tách tên (chủ dự án chốt 08/11/2026)

Nhánh `missfix`, cây `D:\TrueNest\TrueNestMISS`, mốc main `f0bb714`.
Test chấp nhận: `tests/acceptance/missfix/test_missfix.py` (15 ca: 14 đỏ trên main, 1 ca canh bot đã xanh; Opus viết trước code).

## 0. Hiện trạng (đã đọc code, mốc f0bb714)

| Chỗ hiện | Luật đang dùng | Nguồn |
|---|---|---|
| Thẻ danh sách "⚠ N" | hàng điểm chất lượng earned==0 trong 7 trường (giá, ảnh, PN, WC, diện tích, tiện ích, ngày trống) | `webapp/api.py` `CARD_MISSING_FIELDS` + `_card_missing` → `quality_missing`; `ui2.js` `cardMissing` |
| Chi tiết "Thiếu N mục" | 12 trường bắt buộc | `api.listing_detail` → `listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True)` |
| Form Sửa "Còn thiếu: …" | cột cũ `tg_listings.missing_fields` (rỗng ở 16/16 căn đã đăng) | `pages-forms.js` route `/listings/:id/edit`, `d.missing_fields` |
| Bot chi tiết căn "Thiếu thông tin: …" | 12 trường bắt buộc (đã đúng) | `feat_listings._detail_content` |
| Hôm nay "N căn thiếu thông tin" | 12 trường bắt buộc (đã đúng) | `db/today.incomplete_listings_for` |

`ui2.js missingChip` không còn ai gọi (mã chết). `forms.js` ~dòng 276 chép tay lại danh sách 12 trường bắt buộc.

## 1. Hàm chung (máy chủ)

- Một điểm vào duy nhất cho căn đã lưu: `listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True)`
  (có thể bọc tên ngắn `listing_rules.listing_missing_required(row)`, nhưng mọi chỗ gọi đi qua đúng một hàm).
  Trả `[{field, label}]` theo thứ tự `REQUIRED_LISTING_FIELDS`. Tính từ `parsed` + số ảnh mỗi lần đọc;
  **không đọc cột `missing_fields`**.
- Hàm mới `listing_rules.listing_recommended(row)` → `[{field, label}]` = các hàng `master_schema.quality_rows`
  có `earned < max` **và** field không nằm trong danh sách thiếu bắt buộc của chính căn đó.
  Ảnh 0 → "Thiếu" (bắt buộc); ảnh 1–2 → "Nên thêm". Diện tích, tiện ích → luôn "Nên thêm".

## 2. API trả gì

- `GET /api/listings` mỗi item: thêm `missing_required` (cùng hàm, cùng dạng với chi tiết).
  Bỏ `quality_missing` khỏi item danh sách (thẻ không còn đọc điểm chất lượng). Bỏ `CARD_MISSING_FIELDS`, `_card_missing`.
- `GET /api/listing/<id>`: giữ `missing_required`; thêm `recommended`; `missing_fields` hoặc bỏ, hoặc bằng
  đúng danh sách field của `missing_required` (không bao giờ là cột cũ). `quality_missing` của chi tiết
  (chuỗi nhãn chất lượng, test B7AUD1 ghim) giữ nguyên.

## 3. Mỗi màn hiện gì

- **Thẻ danh sách**: "⚠ N" với N = `len(missing_required)`, aria-label/title "Thiếu N mục". Badge có
  `data-edit-field="<trường thiếu đầu tiên>"`; chạm badge → `/listings/<id>/edit?field=<đầu tiên>`
  (stopPropagation; phần còn lại của dòng vẫn mở chi tiết). N = 0 → không có badge. Không chip theo từng
  trường; chip thẻ map đúng một trường: trường thiếu bắt buộc đầu tiên. Ảnh thiếu (0 ảnh) → vẫn `field=photos`
  vào form (hàng chọn ảnh), không đi link bot.
- **Chi tiết**: "Thiếu N mục" trên dòng Sửa thông tin như hiện tại (đã đúng hàm). Thân trang không có chữ
  "Thiếu" cho mục chất lượng. Màn điểm chất lượng (`data-act="quality"`, sheet "Vì sao x/100") thêm nhóm
  **"Nên thêm"** liệt kê `recommended` (nhãn tiếng Việt như "Tiện ích", "Diện tích", "Ảnh"); không dùng chữ "Thiếu".
- **Form Sửa**: dòng phụ dưới tiêu đề "Thiếu N mục" (N từ `missing_required`, không có thì không hiện);
  mỗi hàng `.tn-fr[data-row=<field>]` thiếu có class `is-missing` (viền/nhãn màu trạng thái "gấp" qua token,
  chữ nhỏ "Còn thiếu"); điền xong ô đó thì bỏ đánh dấu khi lưu thành công. Mở bằng `?field=` thì cuộn + focus
  hàng đó (đã có `focusRequestedField`). Mục "Nên thêm" không đánh dấu trong form.
- **Bot**: `_detail_content` đã dùng cùng hàm; dòng gợi ý chất lượng "💡 Để tin nổi bật hơn…" giữ, không đổi
  thành "Thiếu". Hôm nay giữ nguyên.

## 4. Tệp sửa

| Tệp | Việc | Đang bị lượt khác sửa |
|---|---|---|
| `db/listing_rules.py` | `listing_recommended` (+ tên bọc nếu dùng) | không |
| `webapp/api.py` | summary thêm `missing_required`, bỏ `_card_missing`/`CARD_MISSING_FIELDS`/`quality_missing` ở summary; detail thêm `recommended`, sửa `missing_fields` | **RAWDESC (cây TrueNestRawdesc)** + **GMAP phiên d6 (dòng map)** |
| `webapp/static/v2/ui2.js` | `cardMissing` đọc `missing_required`; badge có `data-edit-field`; bỏ `missingChip`; bắt chạm badge | không (kiểm lại trước khi giao) |
| `webapp/static/v2/pages-listings.js` | sheet điểm thêm nhóm "Nên thêm" | **GMAP phiên d6** |
| `webapp/static/v2/pages-forms.js` | form Sửa dùng `missing_required`, dòng phụ "Thiếu N mục" | **RAWDESC** |
| `webapp/static/v2/forms.js` | đánh dấu `is-missing` theo danh sách từ `load()` | không |
| `webapp/static/v2/app2.css` | kiểu `.tn-fr.is-missing` (chỉ token) | **GMAP phiên d6** |
| test cũ (mục 5) | sửa theo luật mới | — |

→ **Lượt này code SAU khi RAWDESC và GMAP đã vào main**, dựng lại cây từ main mới.

## 5. Test cũ ghim luật cũ (phải sửa cùng lượt)

- `tests/test_listing_card_fields.py`: `test_list_item_missing_fields_match_detail_quality_rows`,
  `test_card_missing_is_core_only`, `test_amenity_chip_means_empty_and_shared_labels_reach_card` (ghim `_card_missing`,
  `CARD_MISSING_FIELDS`, chip tiện ích trên thẻ).
- `tests/acceptance/redesign/test_redesign_b4.py` `want_lack=1` / `want_lack=3` (đo theo luật chất lượng cũ).
- `tests/acceptance/redesign/test_redesign_r1.py::test_list_row_shell_thumb_three_lines_and_missing_count` (đếm từ `quality_missing`).
- `tests/acceptance/uipolish5/test_uipolish5_fg.py` `server_missing()` đọc `quality_missing` của summary.
- Giữ: `test_redesign_r1.py::test_detail_missing_count_opens_the_form_at_the_first_missing_field`, `b7aud1` (chi tiết `quality_missing`).

## 6. Cổng

`pytest tests/acceptance/missfix -q` xanh + các test mục 5 đã sửa xanh + `tests/test_bot_today_parity.py`;
grep `#[0-9a-fA-F]{3,6}` trong tệp giao diện sửa: 0; ảnh 390px thẻ, chi tiết, form có ô thiếu (sáng + tối).

## CHỐT 8/11 (Khanh, popup)
- Dấu "⚠ N" ở thẻ danh sách: mở form Sửa tới ô thiếu đầu tiên; phần còn lại của dòng mở chi tiết. Nới vùng chạm của dấu, thử máy thật.
- Căn 0 ảnh, bấm mục thiếu ảnh: vào ô chọn ảnh trong form Sửa (không mở link gửi ảnh qua bot).
- Số thiếu trên thẻ tăng theo luật mới: chấp nhận (là hệ quả của "Hai mức tách tên").
