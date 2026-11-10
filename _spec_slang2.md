# SLANG2 — giá, địa danh, số đếm trên trang khách /s/ ngoại ngữ (đặc tả vòng 0, 09/11/2026)

Bài kiểm chấp nhận: `tests/acceptance/slang2/` (Codex không sửa, R21). Mẫu đo: `HEAD b5ad23a` (= main).

## 1. Vấn đề — đo trên main (trang 5 căn + trang 1 căn, chữ hiện ra thật)
| | vi (giữ nguyên) | en | ko | zh | ru |
|---|---|---|---|---|---|
| Giá 12,5 triệu (dòng danh sách, chi tiết, ô so sánh) | `12,5 triệu / tháng` | `12,5 million / month` | `12,5 백만 /월` | `12,5 百万 / 月` | `12,5 млн / месяц` (thiếu ₫) |
| Giá 14 triệu | `14 triệu` | `14 million` | `14 백만` | `14 百万` | `14 млн` |
| Điện / nước / phí quản lý | `3.500 đ/kWh` · `15.000 đ/m³` · `500.000 đ/tháng` | `3.500 VND/kWh` … `500.000 VND/month` | `3.500 ₫/kWh` … | `3.500 ₫/kWh` … | `3.500 ₫/kWh` … `500.000 ₫/месяц` |
| Địa danh | `Sơn Trà, Đà Nẵng` | `Sơn Trà, Da Nang` | `Sơn Trà, 다낭` | `Sơn Trà, 岘港` | `Sơn Trà, Дананг` |
| Tiêu đề căn không có toà nhà | `Căn hộ Hải Châu` | `Apartment Hải Châu` (cả alt ảnh) | … | … | … |
| Tên toà nhà gõ tay ngoài danh mục | `Ánh Dương Mới Tower` | giữ dấu | giữ dấu | giữ dấu | giữ dấu |
| Đặt cọc 2 / thuê tối thiểu 6 | `2 tháng` · `6 tháng` | `2 month` · `6 month` | `2 개월` | `2 个月` | `2 месяц` · `6 месяц` |
| Nút so sánh 5 căn (ru) | | | | | `Сравнить 5 объекта` (sai, phải `объектов`) |

Trên trang 5 căn: mỗi giá thuê hiện 3 chỗ (dòng danh sách, chi tiết, ô so sánh); phí điện hiện 10 chỗ.
Không có giá USD hay khoảng giá trên /s/ (grep `usd|price_min|price_max` trong `webapp/share.py`: 0).
Dòng giá thị trường chỉ có phần trăm, không có tiền.

## 2. Quyết định (chủ dự án 09/11)
1. Giá kiểu bản địa khi trang ≠ vi: en `12.5M ₫/month`, ko `1,250만 ₫`, zh `1250万 ₫`, ru `12,5 млн ₫`;
   số nguyên không có `.0`; áp cho mọi chỗ (danh sách, chi tiết, so sánh, phí). vi giữ như main.
2. Địa danh + tên toà nhà trên trang ngoại ngữ bỏ dấu, dùng lại `db.post_lang.fold_place_name`
   (bài đăng ngoại ngữ `post_template.build_post` gọi nó cho district, ward, street, **building_name**;
   nên toà nhà cũng gập). Không viết hàm mới. vi giữ dấu.
3. ru số nhiều đúng: `1 месяц`, `2 месяца`, `5 месяцев`. Từ đếm ru đo được trên /s/: tháng (đặt cọc,
   thuê tối thiểu) và `compare_n` ("Сравнить {n} объекта"). Dùng lại `post_template._ru_count_form`
   (đã có, luật 1 / 2–4 / còn lại, trừ 11–14). Phí `₫/месяц` (một tháng) giữ nguyên.

## 3. Cách làm (R24: luật ở hàm thuần, giao diện chỉ gọi)
- `webapp/share.py`: `_price_parts`, `_price_text`, `_money_text`, `_utility_text`, `_months_text`, `_facts`
  (district, area_label, title, building khi `lang != "vi"` qua `fold_place_name`), `price_cell` của
  bảng so sánh, nút `compare_n`.
- `webapp/share_text.py`: `currency_sign` en `VND` → `₫`; đơn vị triệu theo ngôn ngữ (en `M`, ko `만`,
  zh `万`, ru `млн`); dạng số nhiều ru của `month_word` và `compare_n`; en `month`/`months`.
- `listing_labels.py`: không cần sửa (grep: không có giá hay địa danh). Không đụng `renter_text.py`, CSS, `pages-*.js`.
- Tách luật định dạng tiền thành một hàm thuần (ví dụ `share_text.money(vnd, lang, kind)`), các chỗ trên gọi nó.

## 4. Ca biên (đặc tả tự chốt — xem mục 6)
| Ca | vi | en | ko | zh | ru |
|---|---|---|---|---|---|
| Giá có lẻ 12.500.000 | 12,5 triệu | 12.5M ₫ | 1,250만 ₫ | 1250万 ₫ | 12,5 млн ₫ |
| Giá nguyên 14.000.000 | 14 triệu | 14M ₫ | 1,400만 ₫ | 1400万 ₫ | 14 млн ₫ |
| Giá ≥ 10 triệu ×1000 (60.000.000) | 60 triệu | 60M ₫ | 6,000만 ₫ | 6000万 ₫ | 60 млн ₫ |
| Lẻ tới chục nghìn 12.345.000 | 12,35 triệu | 12.35M ₫ | 1,235만 ₫ (tròn 만, nửa lên) | 1235万 ₫ | 12,35 млн ₫ |
| Giá < 1 triệu (900.000, không có đường: DB chặn) | 0,9 triệu | 0.9M ₫ | 90만 ₫ | 90万 ₫ | 0,9 млн ₫ |
| Phí điện 3.500 đ/kWh | 3.500 đ/kWh | 3,500 ₫/kWh | 3,500 ₫/kWh | 3,500 ₫/kWh | 3 500 ₫/kWh |
| Phí quản lý 500.000/tháng | 500.000 đ/tháng | 500,000 ₫/month | 500,000 ₫/개월 | 500,000 ₫/个月 | 500 000 ₫/месяц |
| Điện "giá nhà nước" | giữ chữ (đã dịch ở SLANG) | | | | |
| Không có giá | "Liên hệ để biết giá" theo ngôn ngữ (như main) | | | | |
| Tháng lẻ 1,5 (ru) | | 1.5 months | | | 1,5 месяца |
Luật: giá thuê luôn theo đơn vị triệu/만/万 (như main luôn dùng "triệu"); tiền < 1 triệu (phí) viết đủ số
với dấu nhóm bản địa (en/ko/zh dấu phẩy, ru dấu cách — NBSP được). en/ru giữ tối đa 2 số lẻ như main;
ko/zh làm tròn tới 만/万 nguyên (cùng độ chính xác 10.000 đ).

## 5. Ngoài phạm vi
- Mô tả/điểm nổi bật môi giới gõ (dịch AI ở SLANG). Tên khách trong tiêu đề "Căn cho Lan".
- Bản đồ (`map_service.public_map_payload`): chưa ai kiểm có hiện địa danh có dấu không.
- ru `market_based_on` với 21, 31… tin ("21 объявлений" sai); hiện tối thiểu 5 tin nên ít gặp.
- ko `/개월` cho phí tháng (tự nhiên hơn là `/월`); bot, mini app môi giới, bài đăng.

## 6. Quyết định bổ sung — chủ dự án chốt 09/11/2026 (theo đề xuất đặc tả)
- Q1 Phí < 1 triệu viết đủ số với dấu nhóm bản địa: en/ko/zh `3,500 ₫/kWh`, `500,000 ₫/month`; ru `3 500 ₫/kWh`
  (dấu cách, NBSP được); en đổi `VND` → `₫`. Test: `test_fees_use_local_grouping_and_dong_sign[*]`.
- Q2 en số nhiều: `1 month`, `2 months`. Test: `test_en_months_plural_q2`.
- Q3 Giá thuê luôn theo đơn vị lớn, kể cả dưới 1 triệu. ko/zh tính theo 만/万 (10.000 đ), làm tròn tới số
  nguyên **kiểu nửa lên** (12.345.000 → 1234,5 → `1,235만 ₫` / `1235万 ₫`; không dùng `round()` của Python vì
  làm tròn về số chẵn ra 1234). Giá thuê dưới 1 triệu **không áp dụng trên /s/**: `db/validate.py` chỉ nhận
  `price_vnd` 1.000.000–200.000.000, nên không có căn nào hiện "90만". Nếu sau này mở thì dạng là en `0.9M ₫`,
  ko `90만 ₫`, zh `90万 ₫`, ru `0,9 млн ₫`. Test: `test_odd_price_rounds_half_up_q3[ko|zh]`.
- Q4 ru tháng lẻ `1,5 месяца` (cọc 1,5 tháng: /s/ có đường hiện, main ra `1,5 месяц`). Test:
  `test_ru_fractional_deposit_q4`.
- Q5 Bộ kiểm SLANG: đã thêm dạng bỏ dấu `Son Tra`, `Hai Chau`, `Ngu Hanh Son`, `Man Thai` vào `DISTRICTS`
  trong `tests/acceptance/slang/slang_harness.py` (giữ dạng có dấu) để SLANG không đỏ sau SLANG2.
