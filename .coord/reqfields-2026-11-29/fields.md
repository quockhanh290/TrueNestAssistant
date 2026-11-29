# REQFIELDS 29/11/2026 - trường của căn vs nhu cầu khách

Nguồn đo (chỉ đọc, bản chép):
- Nhu cầu khách thật: bản chép `D:\TrueNest\radar-backup-2026-11-28\sweep.db`, bảng `stories`, `is_demand=1`, qua `is_renter_request`.
  2.035 tin, bỏ tin lặp (cùng 140 ký tự đầu sau khi bỏ dấu) còn **1.256 tin riêng biệt** = mẫu đếm "% khách nhắc".
  Mẫu 150 tin cho phép thử cặp: bốc ngẫu nhiên (seed 11) trong 937 tin có khu hoặc số phòng.
- Căn: bản chép `broker_bot.db` (324 căn chưa xoá, `tg_listings.parsed`) = cột "% căn có giá trị".
  Đây là kho của máy Windows, có nhiều tin mẫu (SĐT 0900000000 x90), nên số có thể lệch thật; cột "Radar" là
  `supply.db` (74.325 tin cho thuê không trùng) do bộ đọc của Radar rút ra, chỉ để đối chiếu.

## Bảng trường

Cột b = parse_client_request trước REQFIELDS đọc được chưa (đếm trên 1.256 tin); c = matching dùng chưa;
d = % căn có giá trị (kho cục bộ / Radar); e = % khách nhắc (1.256 tin, đếm bằng mẫu chữ, có thể thừa vài tin).

| Trường căn (giá trị) | b. Đọc trước | c. Matching trước | d. % căn có | e. % khách nhắc | Làm lượt này |
|---|---|---|---|---|---|
| pet_policy (allowed / not_allowed / small_only / ask) | `pets` allowed/none: 119 tin (9,5%) nhưng bỏ sót "có thú cưng", "nuôi pet", "have a dog" | chỉ loại căn cấm khi là yêu cầu thuê trên nền tảng; khách môi giới chỉ bị hạ điểm | 97% / Radar 10% | 14,5% | `pets_required`; loại căn `not_allowed`, thưởng `allowed`, `ask`/`small_only`/trống giữ |
| floor_number | không đọc | không | 3% / Radar 12% | 4,2% (tầng cao 2,2%, tầng tối thiểu 2,1%) | `high_floor`, `min_floor`; loại tầng ≤ 2 khi muốn tầng cao, loại tầng < N khi có N; thưởng tầng ≥ 8 hoặc nhãn "Tầng cao" |
| furnishing (full / basic / empty) | `furnishing` full/empty: 119 tin (9,5%), không có mức cơ bản | không | 97% | 15,3% | `furnishing` full / basic (tối thiểu cơ bản) / empty; loại căn trống khi cần có nội thất; "nhà trống" không bao giờ loại căn có nội thất |
| bathrooms | không đọc | không | 97% / Radar 16% | 1,8% | `min_bathrooms` (chỉ khi nêu từ 2 trở lên); loại căn ghi ít hơn |
| area_m2 | không đọc | không | 32% | 3,3% (nêu tối thiểu 2,6%) | `min_area_m2` (chỉ khi có "tối thiểu / ít nhất / trở lên / từ"); loại căn ghi nhỏ hơn |
| deposit_months | không đọc | không | 95% / Radar 3% | 5,2% nhắc "cọc", **0%** nêu mức tối đa | KHÔNG làm (dưới ngưỡng 1% cho mức trần); các tin hay gặp là "không cần cọc" |
| min_lease_months, lease_type | `lease_months` 476 tin (37,9%), `want_lease_type` 152 | có, điểm mềm (`_fit_lease`) | 95% (min) / 7% (loại) | 41,8% | giữ nguyên (đã đọc + đã dùng) |
| available_from | `move_in` 237 tin (18,9%) | có, điểm mềm (`_fit_move_in`) | 97% | 19,9% | giữ nguyên |
| amenities: ban công, chỗ để xe, thang máy, hồ bơi, gym, máy giặt, bếp, bồn tắm | `want_amenities` 576 tin (45,9%) | có, điểm mềm (`soft_fit`) | 4% / Radar 82% | ban công 13,5; hồ bơi 9,1; máy giặt 12,5; bếp 18,0; gym 4,8; để xe 1,6; thang máy 1,4; bồn tắm 0,6 | giữ nguyên; căn gần như không ghi "không có" nên không có luật loại |
| view | `want_views` 41 tin (3,3%) | có, điểm mềm | 1% | 7,8% | giữ nguyên |
| balcony_direction | không đọc | không | 1% | 0,1% | không (dưới 1%) |
| foreigner_ok | `needs_foreigner_ok` 37 tin (2,9%) | có, điểm mềm | 5% (chỉ "yes") | 3,0% | giữ nguyên |
| ev_policy | `needs_ev` 5 tin | có, điểm mềm | 1% | 0,2% | giữ nguyên |
| alley_info (mặt tiền / hẻm ô tô) | không đọc | không | 5% | 1,4% | không làm: chưa có luật rõ ràng cho "trái" (mặt tiền hay hẻm đều có người thích); ghi để xét sau |
| building_name | `preferred_buildings` / `excluded_areas` (đọc tên tòa) | có (loại tòa bị loại) | 6% | 2,5% | giữ nguyên |
| management_fee, electricity_price, water_price | không đọc | không | 1% / 4% / 4% | 0,6% / 0,3% | không (dưới 1%) |
| highlights (yên tĩnh, góc làm việc...) | `soft_needs` (nhãn hiển thị) | không | 21% | yên tĩnh 10,7; làm việc 4,9 | giữ nguyên: không có giá trị "trái" để loại |
| property_type, bedrooms, district, ward, price_vnd | đọc đủ | loại cứng | 100% | - | giữ nguyên |

Các trường chỉ để hiển thị (street, unit_number, description, photo, map...) khách không dùng để lọc.

## Kết quả đọc mới (1.256 tin thật)

| Khoá mới | Số tin | % |
|---|---|---|
| furnishing (full / basic / empty) | 195 | 15,5% |
| pets_required | 86 | 6,8% |
| min_area_m2 | 33 | 2,6% |
| high_floor | 28 | 2,2% |
| min_floor | 27 | 2,1% |
| min_bathrooms | 20 | 1,6% |

Trước REQFIELDS: `pets` đọc được 119 tin nhưng 48 trong đó là "không nuôi" và chỉ 70 là "có nuôi"; 4 khoá còn lại 0 tin.

## Đo mất căn hợp (mẫu căn cục bộ 324 căn)

Cách đo: mỗi tin khách -> `parse_client_request` -> hàng khách (ngân sách, phòng, khu, loại nhà từ chính tin đó, `requirements_raw` = tin) ->
`db.matching._passes_hard` với 324 căn, hai lần: luật mới tắt (như main) và bật. Đếm cặp qua bộ lọc cũ rồi bị loại thêm.
Script: `scratchpad/tools/experiment.py` (chỉ đọc, DB chép).

| Mẫu | Khách | Khách có ≥ 1 khoá mới | Cặp qua bộ lọc cũ | Bị loại thêm | Tỷ lệ |
|---|---|---|---|---|---|
| 150 tin (seed 11) | 150 | 41 | 4.340 | 201 | 4,6% |
| cả 1.256 tin | 1.256 | 343 | 59.528 | 2.421 | 4,1% |

Theo khoá (mẫu 150): min_bathrooms 53, pets_required 51, min_area_m2 49, furnishing 48.
Theo khoá (cả 1.256): furnishing 998, pets_required 951, min_bathrooms 361, min_area_m2 124, min_floor 6, high_floor 5.
Cặp bị loại mà căn KHÔNG ghi giá trị trái (không có lý do): **0** cả hai mẫu (đo bằng `violated_keys` rỗng).
Mỗi cặp bị loại có đúng một lý do: căn ghi `pet_policy=not_allowed`, hoặc `furnishing=empty` khi khách cần nội thất, hoặc
`bathrooms` / `area_m2` / `floor_number` nhỏ hơn khách nêu. Căn không ghi giá trị luôn được giữ.

Giới hạn: kho 324 căn là dữ liệu cục bộ (floor_number chỉ 3% căn nên luật tầng loại rất ít); ca "tầng" sẽ loại nhiều hơn khi
kho thật ghi tầng nhiều hơn. Tỷ lệ 4% là mặt bằng của kho này, chưa phải của prod.
