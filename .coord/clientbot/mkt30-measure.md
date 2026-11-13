# MKT30 vòng 0 — đo thị trường theo ô yêu cầu (2/11/2026, chỉ đọc)

Script đo: C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\3868b97d-49da-48b6-89d7-33dc54b7a7eb\scratchpad\mkt30_measure.py
(mở DB bằng mode=ro; áp dụng M5 dedup, M7 studio theo chữ, M8 dải giá 1tr..<100tr của spec-mkt30.md).

## 1. market.py hôm nay
- `market.py:28-104` `get_market_insight(parsed, exclude_id, path)`. Đầu vào: một tin đã parse (district, bedrooms, price_vnd) — `market.py:35-44`; thiếu trường -> `insufficient_data/missing_fields`.
- Đọc bảng `tg_listings` của DB TrueNest (status submitted/uncertain, `duplicate_of IS NULL`) — `market.py:46-54`. Không đụng Nhà Tốt, không có cửa sổ ngày (không lọc thời gian).
- Lọc: cùng `district` chuỗi bằng nhau + cùng `bedrooms` bằng nhau (`market.py:65-73`); giá > 0. Không lọc loại nhà.
- Thống kê: median/p25/p75 nội suy tuyến tính `_pct` (`market.py:16-25`, 76-83), `count`, `vs_median_pct`, nhãn. Ngưỡng tối thiểu `MIN_COMPARABLES = 5` (`market.py:12`, 76-78) -> `too_few` kèm count, không điền số.
- Người gọi: chỉ `webapp/share.py:293` (`_facts`, trang chia sẻ /s/). Không có người gọi trong bot (Grep `get_market_insight` trên *.py: ngoài market.py chỉ có share.py:293, bản sao .coord/reqspecs/webapp/share.py:203, và test monkeypatch tests/acceptance/furn_send/test_furn_send_gate_r1.py:125). `market.insight_badge_text` ở `market.py:107`.
- Kết luận: số này là "tin của chính TrueNest", không phải thị trường Nhà Tốt, không có ngày, ngưỡng 5.

## 2. nhatot-evidence.db
- Đường dẫn: D:\RentInDanang\DanangRental\sale-leads\hidden_files\nhatot-evidence.db (167 MB, sửa lần cuối 12/10/2026 22:25). Glob dưới D:\TrueNest không thấy tệp (nằm ngoài cây TrueNest); đường dẫn lấy từ scripts/build_street_district.py:18.
- Bảng (8.076 dòng mỗi bảng chính): `source_payloads` (source, external_id, payload_json, observed_at), `normalized_observations` (district_norm, bedrooms, bathrooms, area_m2, price_vnd, text_norm...), `dedup_clusters` (cluster_id, external_id, cluster_status: confirmed/singleton), `dedup_edges` 24.465, `media_fingerprints` 54.191. Chỉ một nguồn: `nhatot`.
- Cột theo yêu cầu: giá `normalized_observations.price_vnd` (VND/tháng, float); quận `district_norm` (vd `quan hai chau`); phòng ngủ `bedrooms` (REAL, NULL 897/8.076); diện tích `area_m2`; loại nhà và ngày nằm trong `payload_json`: `property_type` (`apartment` 4.080 / `nha o` 3.996), `property_subtype`, `listing_status` (active 3.443 / deleted 4.633), `original_posted_at` (epoch ms; chỉ 2.028/8.076 dòng có), `observed_at` (epoch ms, cả `source_payloads.observed_at` lẫn payload).
- Quận (district_norm): ngu hanh son 2.375, son tra 1.938, hai chau 1.286, cam le 1.119, lien chieu 746, thanh khe 590, huyen hoa vang 22.
- Khoảng ngày: `observed_at` 2026-07-10 03:51 UTC .. 2026-10-12 05:14 UTC; `original_posted_at` 2026-04-01 .. 2026-10-11 (tập trung tháng 8-10).
- Độ tươi: dòng mới nhất 12/10/2026; hôm nay 2/11/2026 -> cũ 21 ngày. Cửa sổ 30 ngày tính từ hôm nay chỉ phủ 12/10 trở lại 3/10 -> 10 ngày dữ liệu thật của 30.
- Ghi chú: số dòng spec ghi "4.443 deleted"; đo được 4.633 deleted (spec-mkt30.md dòng ~101 lệch 190 dòng — chưa tìm lý do).

## 3. Ô yêu cầu của khách thuê
- Trường: `db/renter.py:211-231`: budget_min/max, bedrooms (int, list, hoặc "studio"/"4+" qua accepted_bedrooms), areas (chuỗi hoặc {"district","ward"}), property_type, excluded_areas. Spec M10 (spec-mkt30.md:52-68) đã định nghĩa ô = quận x số phòng ngủ.
- Ánh xạ sang Nhà Tốt và chỗ lệch:
  1. Quận: yêu cầu dùng tên có dấu `locations.OLD_DISTRICTS` (locations.py:19, 7 quận cũ); Nhà Tốt dùng `district_norm` bỏ dấu có tiền tố `quan`/`huyen`. Khớp được sau khi bỏ dấu + bỏ tiền tố (M9). Không có cột phường chuẩn trong normalized_observations (ward chỉ trong payload).
  2. Studio: Nhà Tốt KHÔNG có mã studio; không có dòng nào `bedrooms = 0`. Studio chỉ nhận ra bằng chữ "studio" trong title/description/subtype (534 dòng sau dedup+dải giá). Dòng có chữ studio còn mang bedrooms 1 hoặc NULL -> nếu không loại riêng sẽ đếm trùng vào ô 1PN.
  3. Loại nhà: Nhà Tốt chỉ có 2 giá trị (`apartment`, `nha o`); `nha o` gộp nhà phố, hẻm, biệt thự (subtype `Nhà biệt thự` 205), duplex. Yêu cầu có villa/house/room/commercial: không tách được villa khỏi house bằng `property_type`; chỉ bằng `property_subtype`. `apartment` gồm cả "Căn hộ dịch vụ, mini" (1.900) và chung cư thương mại.
  4. Ngân sách: yêu cầu là khoảng/trần (`budget_max`), Nhà Tốt là giá chào một số; ô thị trường không dùng ngân sách để lọc (đúng spec); chỉ so sánh sau.
  5. Phòng ngủ: `bedrooms` = 11 xuất hiện 255 dòng (hầu hết nhà mặt phố) — giống mã "trên 10" chứ không phải 11 phòng thật (chưa xác minh); NULL 897 dòng không vào ô nào. "4+" cần gộp >= 4 kể cả 11.
  6. Ngày: `observed_at` là lúc cào, không phải lúc đăng. `original_posted_at` chỉ có 25% dòng. Spec M5 chọn `observed_at`.

## 4. Đo n, trung vị, p25, p75 (VND/tháng) — Đà Nẵng, sau dedup M5 + dải giá M8, tính cả tin đã gỡ
Tập sau lọc: 8.076 -> 5.040 (dedup) -> 4.825 (dải giá). Ngày mới nhất trong dữ liệu (observed_at, giờ VN): 12/10/2026.

| Ô | Mốc | n 30 ngày | trung vị | p25 | p75 | n 90 ngày |
|---|---|---|---|---|---|---|
| Sơn Trà, 1PN, căn hộ | mới nhất (12/10) | 247 | 11.000.000 | 8.500.000 | 13.500.000 | 338 |
| | hôm nay (2/11) | 97 | 11.200.000 | 8.000.000 | 13.500.000 | 337 |
| Ngũ Hành Sơn, 1PN, căn hộ | 12/10 | 276 | 9.000.000 | 7.000.000 | 12.500.000 | 415 |
| | 2/11 | 110 | 9.250.000 | 7.000.000 | 12.500.000 | 415 |
| Hải Châu, 2PN, căn hộ | 12/10 | 76 | 16.750.000 | 12.150.000 | 22.250.000 | 106 |
| | 2/11 | 23 | 21.300.000 | 15.000.000 | 25.500.000 | 105 |
| Sơn Trà, studio | 12/10 | 130 | 9.000.000 | 6.900.000 | 13.000.000 | 177 |
| | 2/11 | 42 | 9.000.000 | 7.000.000 | 13.000.000 | 177 |
| Hải Châu, nhà (mọi PN) | 12/10 | 256 | 20.000.000 | 13.000.000 | 30.000.000 | 374 |
| | 2/11 | 103 | 20.000.000 | 13.500.000 | 35.000.000 | 364 |
| Thanh Khê, 1PN, căn hộ | 12/10 | 35 | 6.500.000 | 5.900.000 | 7.500.000 | 55 |
| | 2/11 | 18 | 6.750.000 | 6.000.000 | 8.250.000 | 55 |

Tổng cả kho: 90 ngày tính từ 12/10 gần bằng toàn bộ dữ liệu (kho bắt đầu 10/7, nên 90 ngày chạm đúng đáy). Tin đã gỡ chiếm khoảng 1/3 n (so với n chỉ-active 30 ngày: 152/187/47/94/172/28 tại mốc 12/10).

Nếu dùng `original_posted_at` (ngày đăng thật, chỉ 25% dòng có), n 30 ngày tại mốc 12/10 chỉ còn 66/84/25/33/60/12, và tại mốc 2/11 chỉ 21/20/8/9/20/6 — hai ô dưới MIN_N = 10 của spec.

## 5. Tự kiểm
- Giá nhỏ nhất/lớn nhất sau lọc: 1,5tr / 96tr; mọi trung vị trong 6,5tr-21,3tr: không có số bất khả. Không ô nào n = 0.
- Đơn vị VND/tháng khớp (mẫu: nhà 3PN Hải Châu 15.000.000, 70 m2).
- Đối chiếu: 30 ngày cuối cùng của kho có 3.344/4.825 dòng sau lọc (69%); cột "n 30 ngày" cho mốc 12/10 hợp lý so với n 90 ngày.
- Trung vị Hải Châu 2PN đổi từ 16,75tr sang 21,3tr khi dời mốc sang 2/11 chỉ vì n rơi 76 -> 23: mẫu nhỏ nhảy, không phải giá đổi.

## Ba vấn đề ánh xạ lớn nhất
1. Cửa sổ "30 ngày gần nhất" tính từ hôm nay gần như rỗng: dữ liệu dừng ở 12/10 (cũ 21 ngày), cửa sổ 30 ngày tính từ 2/11 chỉ chứa 10 ngày dữ liệu thật và n tụt 2-3 lần. Spec M3 dùng as_of của chính nguồn là cách đúng, nhưng dòng chữ phải nói rõ "đến 12/10", đừng ngụ ý "30 ngày qua".
2. Ngày: `observed_at` là ngày cào, không phải ngày đăng; `original_posted_at` chỉ có ở 25% dòng. Tin đăng từ tháng 8 nhưng cào lại tháng 10 vẫn nằm trong "30 ngày". Đây là "giá chào đang thấy", không phải "đăng trong 30 ngày".
3. Studio và loại nhà: không có mã studio (không dòng nào bedrooms 0; chỉ bắt bằng chữ), `nha o` gộp biệt thự/nhà phố/hẻm, bedrooms 11 là mã lạ, NULL 897 dòng.

## Chưa xác minh
- Ý nghĩa bedrooms = 11 (nghi mã "trên 10", chưa kiểm payload).
- Chất lượng dedup `confirmed` của kho (giữ 1 trên cụm) — dùng nguyên spec, chưa đối chiếu tay.
- Kho Nhà Tốt có phủ đủ thị trường hay chỉ phần cào được; không có tập tham chiếu để so.
- Lý do spec ghi 4.443 deleted, đo 4.633.
- Nguồn RID/Facebook (nửa còn lại của MKT30) chưa đo ở lượt này.
- Cách spec đặt tên `villa` cho loại Nhà Tốt (spec-mkt30.md dòng 67 trở đi) chưa đọc hết.
