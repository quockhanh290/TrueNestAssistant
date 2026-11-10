# MATCHCODE — đặc tả (vòng 0, Opus, gốc main 7328549, 09/11/2026)

Người code: Sonnet, nhánh `matchcode`, worktree `D:\TrueNest\TrueNestMATCHCODE`.
Test chấp nhận: `tests/acceptance/matchcode/` (không được sửa, R21). Trên main: 30 xfail đỏ đúng
(mọi lỗi là AssertionError, đã kiểm `--runxfail`) + 17 pass (khoá hành vi cũ).

## 0. Quyết định chủ dự án (Khanh, popup 09/11 tối)
- A. Ghép theo mã cho tiện ích, view, loại thuê (lease_type), nhận khách nước ngoài (foreigner_ok),
  xe điện (ev_policy): LUẬT MỀM, chỉ xếp hạng + dòng "Khớp: …", KHÔNG loại căn.
- B. Thời hạn thuê (`clients.lease_months`) và ngày dọn vào (`clients.move_in_date`) vào ghép chung
  (gợi ý căn, báo căn khớp, bot và mini app): xếp hạng mềm, không loại căn.
- C. Khách có thú cưng gặp căn `pet_policy=small_only` → vẫn khớp + ghi chú "chỉ nhận thú cưng nhỏ".
  Giữ 31/10: yêu cầu khách THUÊ có thú cưng thì loại căn `not_allowed`; khách của môi giới luật mềm
  (xếp thấp + ghi chú thương lượng); căn không rõ chính sách vẫn khớp.
- Cũ còn hiệu lực: 19/10 NORM (mã tiện ích/view/lease_type…; ngắn hạn = tối thiểu < 3 tháng,
  dài hạn ≥ 3, dải nhiều mốc = linh hoạt; "Còn trống" không ngày = trống ngay); 29/10 B7 (thú cưng
  mọi chỗ đọc pet_policy); luật bot = mini app.

## 1. Trường mới của khách (bảng `clients`)
| cột | kiểu SQLite | mặc định | giá trị |
|---|---|---|---|
| `want_amenities` | TEXT NOT NULL | `'[]'` | danh sách JSON mã `amenities` (data/listing_codes.json) |
| `want_views` | TEXT NOT NULL | `'[]'` | danh sách JSON mã `view` |
| `want_lease_type` | TEXT | NULL | một mã `lease_type` (long_term / short_term / flexible) |
| `needs_foreigner_ok` | INTEGER NOT NULL | 0 | 0/1 |
| `needs_ev` | INTEGER NOT NULL | 0 | 0/1 |

- `db/core.py`: thêm vào CREATE TABLE clients và vào vòng migrate idempotent (cạnh `core.py:676-684`).
  Dữ liệu cũ để trống (không đọc lại `requirements_raw`).
- `db/clients.py`: `create_client` ghi 5 cột từ `requirements` (cùng tên khoá); `update_client` cho phép
  5 khoá; `_decode_client` trả list (JSON) và bool (`needs_*`); `_typed_requirements` + đường update
  kiểm: list chỉ gồm mã có trong `listing_codes.codes(field)` (bỏ trùng, giữ thứ tự), không phải list →
  `FieldError(field,"not_allowed")`; `want_lease_type` ∈ codes("lease_type") hoặc rỗng/None; `needs_*`
  nhận bool/0/1.
- `db/matching.client_criteria` thêm 5 khoá + `move_in_date`, `lease_months`.
- Khách chỉ có trường mềm (không khu/ngân sách/PN) vẫn là "chưa có tiêu chí" — `client_is_matchable`
  không đổi.

## 2. Đọc yêu cầu từ chữ — một hàm cho bot và web
- Hàm mới `db/client_rules.read_client_wants(text) -> dict` (chỉ trả khoá có giá trị), gọi từ
  `read_client_requirements` (client_rules.py:390) và gộp vào kết quả. Đường đi: bot dán khách
  (`feat_clients.parse_client_freetext` :280 → pasteok lưu `requirements`), bot thêm khách thường
  (:289, :774), web `POST /api/clients/parse` (api_clients_deals.py:51-53). Không viết parser thứ hai.
- Luật đọc:
  - Tiện ích: `listing_codes.match_field("amenities", text)`; view: `match_field("view", text)` (đã có
    "view biển", "sea view"; "gần biển" KHÔNG là view).
  - Phủ định: bỏ mã nếu trong ~15 ký tự (đã bỏ dấu) trước nó có `khong can|khong co|khong|ko|no|without|
    don't need`, hoặc ngay sau có `not needed`. Ví dụ "không cần hồ bơi", "no pool needed".
  - `want_lease_type`: CHỈ khi có chữ rõ: `ngan han|short[- ]?term` → short_term; `dai han|long[- ]?term`
    → long_term; `linh hoat|flexible` → flexible. KHÔNG suy từ "thuê 12 tháng" (`match_field("lease_type")`
    trả long_term cho câu đó — không dùng hàm này cho khách).
  - `needs_foreigner_ok`: `(nguoi|khach) (nuoc ngoai|tay|ngoai quoc)`, `foreigner(s)`, `expat(s)`.
    Không suy từ ngôn ngữ tin (khách viết tiếng Anh chưa chắc là người nước ngoài).
  - `needs_ev`: `xe dien|sac xe|\bev\b|electric (car|vehicle|scooter|bike|motorbike)|charging`; phủ định
    `khong (co )?xe dien`, `no ev` → không đặt.
- Sửa bằng chữ (`merge_requirements` :575, bot "Sửa yêu cầu" feat_clients.py:1541): danh sách mới
  HỢP với danh sách cũ; cờ True mới thì bật; câu không nhắc thì giữ nguyên. Bỏ bớt mã làm ở mini app.
- Mini app form thêm/sửa khách (`pages-forms.js` `clientSections`): thêm vào nhóm "Nhu cầu" sau
  "Thuê bao lâu": `want_amenities` chips nhiều chọn `codeOptions('amenities')`, `want_views` chips nhiều
  chọn `codeOptions('view')`, `want_lease_type` chips một chọn `codeOptions('lease_type')`,
  `needs_foreigner_ok` và `needs_ev` chips một chọn [[true,'Có'],[false,'Không']] (nhãn "Khách nước
  ngoài", "Có xe điện"). Ô dán tin (`clientPasteBox.fill`) điền thêm 5 trường. Không màn mới, không hex,
  không `fetch` ngoài api2.js; 4 trạng thái giữ như form hiện có.
- `webapp/api_clients_deals.py`: create/update nhận 5 khoá (allowed set); GET `/api/client/<id>` trả
  5 khoá (list rỗng / false khi chưa có) + `wants_labels` (danh sách nhãn vi). Lỗi mã lạ → 400
  `bad_field`, `field` = tên trường, `reason` = `not_allowed`, có `error_vi` (thêm câu trong
  `client_rules._client_error_text_base`).
- Hiển thị yêu cầu: hàm chung `client_rules.client_wants_labels(client, lang="vi")` → ví dụ
  `["Hồ bơi", "View biển", "Nhận khách nước ngoài", "Có xe điện", "Dài hạn"]`. Bot: thẻ khách
  (feat_clients.py:360-366) và màn xác nhận dán thêm dòng `✨ Cần thêm: Hồ bơi · View biển · …`.
  Mini app chi tiết khách (`pages-lists.js:106-108`) thêm một dòng lưới icon `star`, nhãn "Cần thêm".

## 3. Luật điểm xếp hạng (db/matching.py)
### 3.1 Chỗ cộng và trần
- Hằng mới `SOFT_FIT_MAX = 9`. Điểm mềm `soft = SOFT_FIT_MAX × Σ(wᵢ·fitᵢ) / Σ(wᵢ)`, chỉ trên các tiêu
  chí khách CÓ đặt. Khách không đặt tiêu chí mềm nào → `soft = 0` → điểm và thứ hạng y hệt main.
- Cộng `soft` vào `raw_score` TRƯỚC hai hệ số (độ đầy đủ ×1.2/×0.9 và độ mới). Lý do: bước nhỏ nhất
  của điểm cứng hiện có là 10 (ảnh ≥3 = +10; khu 20/10; giá 30/15; PN 40/20) → cùng hệ số, 9 < 10 nên
  điểm mềm KHÔNG BAO GIỜ đảo một khác biệt về giá/khu/PN/ảnh; chỉ đổi thứ tự giữa căn ngang điểm cứng
  (hoặc lệch dưới 9 do hệ số độ mới/độ đầy đủ). Thứ tự xếp không đổi: căn chưa chắc vẫn sau căn đã
  xác nhận; luật thú cưng `PET_RANK_THRESHOLD` giữ nguyên; điểm hiển thị vẫn cắt 100.
- Không lọc thêm gì trong `_passes_hard` (trừ luật 31/10 đã có).

### 3.2 Trọng số
| tiêu chí (khoá trong `fit_matched`) | w | khi nào tính |
|---|---|---|
| ngày dọn vào `move_in` | 3 | `client.move_in_date` có |
| thời hạn `lease` | 2 | `lease_months` có, hoặc `want_lease_type` có |
| khách nước ngoài `foreigner_ok` | 2 | `needs_foreigner_ok` |
| tiện ích `amenity:<mã>` | 2 | `want_amenities` không rỗng |
| view `view:<mã>` | 1 | `want_views` không rỗng |
| xe điện `ev` | 1 | `needs_ev` |

### 3.3 fit từng tiêu chí (0 / 0.5 / 1)
- Tiện ích: `fit = số mã muốn có trong parsed.amenities / số mã muốn`. Danh sách tiện ích chỉ nói "có",
  nên căn không có dữ liệu = căn có danh sách mà thiếu mã = 0 (không có trạng thái "không rõ").
- View: như tiện ích trên `parsed.view` (chỉ list mã; chuỗi chữ cũ = 0).
- Khách nước ngoài: `yes`→1, trống→0.5, `no`→0.
- Xe điện: `allowed`→1, `no_charging`→0.5, trống→0.5, `not_allowed`→0.
- Ngày dọn vào (dùng `listing_codes.availability(parsed, status, today=vntime.today())` như
  renter_offers.py:85-94): `now` → 1; `dated` với `available_from ≤ move_in_date` → 1, muộn hơn → 0;
  còn lại (unknown / chưa chắc không ngày) → 0.5. Ngày dọn vào đã qua = so như hôm nay.
- Thời hạn — ưu tiên `lease_months` (L):
  - căn có `min_lease_months` (M): M ≤ L → 1, ngược lại 0;
  - không có M, dùng `lease_type`: L ≥ 3: long_term 1, flexible 1, short_term 0.5; L < 3: short_term 1,
    flexible 1, long_term 0; căn trống cả hai → 0.5.
  - không có L mà có `want_lease_type`: trùng mã hoặc căn flexible → 1; muốn short_term gặp long_term
    → 0; muốn long_term gặp short_term → 0.5; căn trống → 0.5 (có M: M ≤ 2 coi là short_term).
- Căn THIẾU mã (tri-state) được 0.5, căn có mã KHÔNG khớp được 0 → căn thiếu mã không bị phạt bằng căn
  biết chắc không khớp, nhưng vẫn dưới căn khớp chắc (khuyến khích môi giới điền đủ). Test:
  `test_foreigner_yes_then_unknown_then_no`, `test_ev_…`, `test_lease_months_against_minimum_term`.

### 3.4 Kết quả trên mỗi item (client_matches, listing_clients, responder_candidates — cùng `_rank`)
- `fit_matched`: danh sách khoá tiêu chí fit = 1 (vd `["amenity:pool","view:sea","foreigner_ok","ev",
  "move_in","lease"]`); rỗng khi khách không đặt gì.
- `fit_note_text`: câu vi từ `fit_note_text(fit_matched,"vi")`, chỉ từ các khoá amenity/view/
  foreigner_ok/ev/lease. `move_in` KHÔNG vào câu (mọi căn trống ngay đều khớp → dòng nhiễu). Không có
  mục nào thì không đặt khoá.
- `listing_clients` (báo căn khớp + màn "khách hợp với căn") dùng cùng điểm và cùng hai khoá.

## 4. Câu chữ
### 4.1 `matching.fit_note_text(matched, lang="vi")` (một hàm, bot = web)
- vi: `Khớp: hồ bơi, view biển, nhận khách nước ngoài, cho xe điện, hợp thời hạn thuê`
- en: `Matches: pool, sea view, foreigners welcome, EV allowed, fits lease length`
- Nhãn tiện ích/view lấy từ `listing_codes.label(field, code, lang)` (chữ thường đầu); view thêm
  "view …" / "… view". Danh sách rỗng → `None`. Ngôn ngữ khác en/vi: dùng en.
### 4.2 Thú cưng nhỏ (quyết định C)
- `_pet_note` trả thêm lý do `pet_small_only` khi khách có thú cưng và căn `small_only`; item đặt
  `pet_note = "pet_small_only"`, `pet_note_text = PET_SMALL_ONLY_NOTE = "Chủ nhà chỉ nhận thú cưng nhỏ"`
  (en cho phía khách: "Small pets only"). `_pet_banned` CHỈ cho `not_allowed` (không đổi thứ hạng,
  không loại căn cho cả khách thuê).
### 4.3 Nơi hiện
- Bot: `feat_clients.py:1789-1792` và `:2131-2134` thêm dòng `   ✅ {fit_note_text}` ngay sau tiêu đề
  căn (trước dòng ⚠️); `db/listing_match_notice.py:50` cũng vậy.
- Web: `webapp/api.py:397` và `:455` thêm `fit_note` (= fit_note_text) và `fit_matched`;
  `db/send_rules.py:158` thêm `fit_note`. JS: `pages-listings.js:404`, `pages-more.js:248` đưa
  `fit_note` vào mảng `notes` (dòng ghi chú đã có, không thêm kiểu dòng mới).

## 5. Phía khách thuê (KHÔNG sửa trong lượt này — việc nối của phiên khách)
- Yêu cầu khách thuê dùng chung `_rank` nên tự hưởng 3.x với `move_in_date`/`lease_months` đã lưu trong
  hàng khách ảo (db/renter.py:323-340). Để hưởng nhóm A, phiên khách cần: (1) ghi 5 cột mới vào hàng
  khách ảo từ `client_request.parse_client_request` (`amenities` đang bị bỏ ở :996; `lease_note` →
  `want_lease_type`); hoặc gọi `client_rules.read_client_wants`; (2) chữ cho /s/ và bot khách lấy từ
  bản đồ chữ khách (R13) — có thể dùng `fit_note_text(..., lang)`; (3) ghi chú "Small pets only" ở /s/;
  (4) `renter_offers.fit_criteria` có thể dùng lại fit 3.3 thay luật riêng.

## 6. Tệp Sonnet được sửa
db/core.py · db/clients.py · db/client_rules.py · db/matching.py · db/listing_match_notice.py ·
db/send_rules.py · feat_clients.py · webapp/api.py · webapp/api_clients_deals.py ·
webapp/static/v2/pages-forms.js · webapp/static/v2/pages-lists.js · webapp/static/v2/pages-listings.js ·
webapp/static/v2/pages-more.js · webapp/static/v2/api2.js (chỉ chú thích).
Không đụng: webapp/share.py, share_text.py, route /s/, pages-me|offers|schedule|debrief|contacts|kept.js,
renter_*.py, db/renter*.py, client_request.py, listing_codes.py (chỉ gọi).

## 7. Đột biến bắt buộc (mỗi cái làm đỏ ít nhất test nêu)
1. `SOFT_FIT_MAX` = 0 → test_mc_rank (mọi test xếp hạng A/B).
2. tri-state trống trả 0 thay 0.5 → test_foreigner_yes_then_unknown_then_no.
3. Bỏ trọng số (mọi w = 1) → test_move_in_weighs_more_than_view.
4. Cộng soft SAU hệ số hoặc trần 15 → test_budget_band_beats_every_soft_want / test_photo_points_….
5. Lọc căn trong `_passes_hard` theo trường mềm → test_soft_fields_never_exclude_a_listing.
6. Bỏ phủ định → test_negative_probes_stay_empty[no_pool].
7. `read_client_wants` gọi riêng ở web, không trong `read_client_requirements` → test_bot_paste_and_web….
8. `small_only` đặt `_pet_banned` → test_small_only_matches_with_small_pet_note.

## 8. Phải không xảy ra
- Khách không có yêu cầu mới bị đổi điểm/thứ hạng (pin: test_client_without_new_wants_keeps_main_order_and_scores).
- Căn bị loại vì trường mềm; căn trái tiêu chí cứng lọt vào vì khớp trường mềm.
- Khách thuê có thú cưng thấy căn `not_allowed`; khách môi giới mất căn `not_allowed`.
- Hai parser khác nhau cho bot và web; lưu mã ngoài bảng mã.

## 9. Quyết định nhỏ tôi tự chọn (điều phối hỏi lại Khanh nếu cần)
1. Trần điểm mềm 9 (< bước 10 của điểm cứng), cộng trước hệ số — để không đảo giá/khu/PN/ảnh.
2. Trọng số: dọn vào 3 > thời hạn 2 = khách nước ngoài 2 = tiện ích 2 > view 1 = xe điện 1 (dọn vào
   và thời hạn là điều kiện thuê được hay không; view/xe điện là sở thích).
3. Căn thiếu mã = nửa điểm, căn có mã không khớp = 0; riêng tiện ích/view thiếu = 0 (danh sách chỉ ghi "có").
4. Khách thuê dài (≥3 tháng) gặp căn chỉ ngắn hạn = nửa điểm (căn ngắn hạn thường là căn dịch vụ giá ngày).
5. Xe điện `no_charging` = nửa điểm (giữ một cờ `needs_ev`, không tách "cần sạc").
6. Không suy "khách nước ngoài" từ ngôn ngữ tin; "thuê 12 tháng" không tự thành `want_lease_type`.
7. Sửa bằng chữ chỉ THÊM tiện ích/view; bỏ mã làm ở mini app (bot chưa có đường bỏ — lệch nhỏ bot/web).
8. Căn `small_only` không bị xếp thấp hơn căn `allowed`, chỉ thêm ghi chú.
