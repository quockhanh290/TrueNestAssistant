# B6AMEN — tiện ích gõ tay, nổi bật lặp trường, một dòng Khu vực (chủ dự án quyết 29/10)

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26). Cây: <TREE> (main <MAIN>).
<PARALLEL>

## Đo (Sonnet 29/10)
- `schema.py:99 _per_item_score` cộng 0,5đ cho mọi chuỗi khác nhau trong amenities/highlights, không xét mã.
- Nổi bật "2PN, giá 8tr, Sơn Trà" (gõ ở bot `feat_intake.py:1437`, hoặc form web tag_list) được cộng điểm như điểm bán thật.
- `COMMON_SCHEMA` có hai dòng "Khu vực" (district, 6đ) và "Phường" (ward, 3đ).
- `webapp/static/v2/ui2.js:646 amenityIcon` thiếu icon cho các mã mới.

## Luật (một chỗ, không viết cách thứ hai)
1. **Tiện ích:** chỉ giá trị thuộc danh mục `listing_codes.codes("amenities")` mới được điểm: mã, hoặc nhãn vi/en
   của mã (so không phân biệt hoa thường/dấu cách đầu cuối). Mã và nhãn của cùng một mã chỉ tính một lần.
   Chuỗi gõ tay vẫn lưu, vẫn hiện như hiện nay, chỉ 0 điểm. Câu `reason` của dòng amenities nói rõ chỉ tiện
   ích trong danh sách mới tính điểm (có chữ "danh sách"). Không đổi `clean_listing_text_list`.
2. **Nổi bật lặp trường:** `db.listing_rules.highlight_repeats_field(text) -> str | None` trả tên trường bị lặp
   (bedrooms, price_vnd, district/ward, furnishing, available_from, pet_policy, area_m2, deposit_months) hoặc None.
   Dùng các hàm đọc có sẵn trong `parser.py` (parse_bedrooms, parse_price, parse_district, parse_furnishing,
   parse_availability, parse_pet, parse_area, parse_deposit_lease…), không viết bộ đọc thứ hai. "Gần biển",
   "Cách biển 5 phút", "View sông Hàn", "Yên tĩnh" KHÔNG phải lặp.
   - Lặp theo loại trường, chỉ dựa vào chuỗi: căn chưa có trường đó thì mục vẫn là lặp.
   - Bộ đọc trả (giá_trị, độ_tin_cậy): kiểm `giá_trị is not None` (Studio = 0 phòng vẫn là lặp);
     parse_deposit_lease trả dict.
   - Điểm highlights chỉ đếm mục không lặp.
   - `db.listing_rules.highlight_repeat_notice(items) -> str`: một câu (≤ 2 dòng) nêu các mục lặp, ví dụ
     "Mục '2PN', 'Sơn Trà' là thông tin có ô riêng nên không cộng điểm nổi bật." Không có mục lặp → "".
     Xưng hô theo hàm chung hiện có nếu câu có xưng hô.
   - `reason` của dòng highlights khi có mục lặp chứa đúng các mục đó, kể cả khi dòng đã đủ điểm (ok=True)
     (mini app hiện trong bảng điểm).
   - Bot: sau khi thêm nổi bật (`feat_intake.py` ~1437, "Đã thêm N điểm nổi bật") nối câu nhắc này nếu khác "".
   - Web: `PUT /api/listing/{id}` trả thêm `notice` = câu nhắc (rỗng/không có khi không lặp); form mini app hiện
     `notice` bằng cơ chế báo có sẵn của form (toast/banner), JS không tự ghép câu.
   - Vẫn cho lưu, không chặn.
3. **Một dòng Khu vực:** bảng điểm chỉ còn một dòng field "district", nhãn "Khu vực", tối đa 9đ, đạt khi district
   HOẶC ward qua kiểm giá trị. Không còn dòng "ward" trong `quality_rows`; "Phường" không còn trong danh sách
   thiếu. Phần chung vẫn 75đ, tổng 100. Trường ward vẫn giữ trong schema cho form/lọc (không xoá trường).
4. **Icon:** `ui2.js amenityIcon` có icon cho elevator, washing_machine, laundry_service, dryer, rooftop_terrace,
   garden, bathtub, spa_sauna, bbq — dùng icon nét đã có trong bộ (ví dụ laundry cho máy giặt/sấy), chỉ thêm path
   mới khi không có cái nào hợp; không màu mới, không hex.
5. `db/listings.py detect_amenity_gaming` giữ nguyên.

## Cổng
- tests/acceptance/b6amen/test_b6amen.py do điều phối viết; KHÔNG sửa (R21). Hiện đỏ phần lớn; phải xanh hết.
- R26: chạy mọi test nhắc quality_rows, quality_score, quality_breakdown, _per_item_score, amenities, highlights,
  amenityIcon, "Khu vực", "Phường", update_listing; cùng tests/test_listing_quality.py, test_listing_card_fields.py,
  test_listing_detail_layout.py, test_listing_manage_parity.py, test_share_page_full_info.py,
  tests/acceptance/listname, b2ask, b4pick (nếu có). Bài cũ đỏ vì điểm/dòng đổi có chủ đích → G2/G10, liệt kê từng bài.
- Quét: `#[0-9a-fA-F]{3,6}` không có trong tệp giao diện ngoài tokens.css; `fetch(` chỉ trong api2.js.
- pregate.py --base <MAIN> PASS. Không commit. Báo ≤ 20 dòng tiếng Việt: tệp, số test, bài G2.
