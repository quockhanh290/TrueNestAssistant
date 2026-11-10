# PARSER5 — bộ đọc tin không điền ô "Toà nhà" và ô "Số căn" bằng chỗ gần đó, từ chung hay số tiền

Gốc: main 6815f46, nhánh parser5. Viết bởi Opus 09/11 (chưa sửa mã sản phẩm).
Test chấp nhận: `tests/acceptance/parser5/` (người code KHÔNG sửa thư mục này — R21).
Dữ liệu ca thật: `tests/acceptance/parser5/data/parser5_cases.json` (SĐT/handle/link đã thay số giả;
đã kiểm: các ô đang xét đọc ra y hệt trước và sau khi thay).

## 0. Kết luận một dòng mỗi lỗi
| Lỗi | Phán | Nguyên nhân (dòng code) |
|---|---|---|
| 1. Toà nhà = karaoke / Bách Hóa XANH / Bệnh viện đa khoa / khu dân cư / Lotte Mart / Vincom Plaza / nhà hàng / Homestay | LỖI | `buildings.find_building` (buildings.py:76-91) dò MỌI tên trong danh mục, lấy khoá dài nhất; danh mục gộp 952 "toà nhà" OSM (buildings.py:44-66, `source: "osm"`) mà bộ lọc rác ở locations.py:73-78 chỉ bỏ tên < 3 ký tự hoặc không có chữ. OSM gắn tên cho siêu thị, bệnh viện, chợ, quán, và cả mục tên là từ chung ("karaoke", "khu dân cư", "nhà hàng", "Homestay", "Tower", "Kiên", "Tranh", "Nhà 2"). Không có luật nào hỏi "tin nói căn NẰM TRONG chỗ này hay chỉ GẦN chỗ này". parser.py:947 nhận kết quả đó với độ tin "high". |
| 2. Số căn = "4.800" từ giá 4.800.000 | LỖI | parser.py:985 `(?<![./])\b([A-Z]?\d{1,2}[.\-]\d{2,4})\b` khớp "4.800" vì `\b` đứng giữa "800" và ".000"; chỉ lấy ứng viên ĐẦU TIÊN (`re.search`) nên giá đứng trước số căn thật là thắng. Nhánh dự phòng parser.py:992 (`căn/phòng + [A-Z0-9.-]{2,8}`) nhận cả "1PN", "3TR". |
| 3. Phường = Quận = "Ngũ Hành Sơn" | KHÔNG PHẢI LỖI — thiết kế cố ý | Sau Nghị quyết 1659/NQ-UBTVQH15 có **phường Ngũ Hành Sơn mới** = Mỹ An + Khuê Mỹ + Hòa Hải + Hòa Quý (data/danang_ward_map.json, `new_unit: "Ngũ Hành Sơn"`, khoản 7). Ô phường giữ tên phường mới, ô quận giữ quận cũ, nên tin ở Khuê Mỹ ra hai ô trùng tên là đúng. `listing_address.format_listing_address` gộp hai tên trùng kề nhau (ghi trong docstring). Đã có test khoá: tests/test_parser4_ward_as_street.py:34. Cùng hiện tượng ở Hải Châu, Thanh Khê, Sơn Trà, Liên Chiểu, Cẩm Lệ, Hòa Vang. Bộ chấm holdout-8 đếm nhầm. |

## 1. Phạm vi đo (chạy `parse_listing` trên 9.764 tin: 9.700 tin RID `rental.db` chỉ đọc + 28 fwdfix sim + 16 holdout-7 + 20 holdout-8, sau khi bỏ trùng)
Ghi chú: các `texts` trong golden multicity1 là chuỗi địa danh/tên danh mục ngắn để kiểm `locations`, không phải tin đăng; tin thật của golden là bảng RID nên đo thẳng trên `rental.db` (đọc `mode=ro`). Không chạy build_golden.py.

### 1.1 Ô Toà nhà: 1.365 tin có giá trị
| Nhóm | Số tin | Ví dụ |
|---|---|---|
| Danh mục tự lập, đọc đúng (giữ) | ~640 | Sun Cosmo, Monarchy, Sun Ponte, FPT Plaza 1/2/3, Hiyori |
| OSM tên là từ chung / một chữ / "Nhà n" | 344 | khu dân cư 71, Tower 55, nhà hàng 51, Homestay 38, Kiên 30 ("điều kiện"), Retreat 19, Nhà 3 16, karaoke 13, Nhà 2 11, Village 9, Tranh 2 ("tranh treo tường") |
| OSM tên có chữ loại địa điểm (siêu thị, chợ, bệnh viện, khách sạn…) | 143 | Lotte Mart 76, Khach sạn 20, Chợ Bắc Mỹ An 13, Mini Mart 8, Bách Hóa XANH 3, AEON Mall 3 |
| OSM còn lại có chữ "gần/near/cách/sát" ngay trước | 21 | Vincom Plaza (một phần) |
| Danh mục tự lập nhưng tin nói "gần/near/sát" ngay trước | 39 | "near FPT Plaza" 30+, "gần Euro Village" 8 |
| Bí danh danh mục là cụm chung / tên đường | ~115 | "ocean view" → Son Tra Ocean View 76/79; "an trung" → An Trung 2 khi tin ghi đường An Trung Đông 7 (≥16) |
| OSM còn lại không thuộc nhóm nào | 36 | Vincom Plaza 11, Mia Center Point 10 (dự án căn hộ thật — giữ), Helio Center 3 |
| Từ danh sách cứng / regex "căn/toà XYZ" | 33 | Hilton 13, Premier 7, FREE 5 — ngoài phạm vi lượt này |

Tổng sai dự kiến sửa được: **~670/1.365 (≈49%)** (344+143+21+39+~115, cộng Vincom Plaza 11 nhờ chữ "vincom"). Holdout-8: 9 tin trong 60 có Toà nhà sai (gồm cả "Sát FPT Plaza").

### 1.2 Ô Số căn: 613 tin có giá trị, ≈580 sai (≈95%)
| Nhóm | Số tin | Ví dụ |
|---|---|---|
| Là một khúc của số dài hơn (tiền có dấu chấm nghìn, SĐT) | 513 | 4.800 ← 4.800.000; 32-992 ← +84 32-992-1914 |
| Theo sau là chữ tiền/đơn vị (USD, $, mil, triệu, tr, /kwh, tháng, months, m²) | 35 | 14-15 mil; 6-12 months; 2.000 USD; 50-140 m² |
| Số phòng / giá sau "căn/phòng" | 27 | 1PN, 2PHONG, 3TR, 70M2 |
| Đứng sau chữ giá/cọc/điện/nước/LH | 5 | Điện 4.000/kwh |
| Còn lại (phần lớn là số căn thật) | 33 | Căn 504, Unit 601, T2-2003, Căn 1108, PHÒNG 702, P302, B2-135 (số lô FPT) |

Holdout-7+8 + fwdfix: 15 tin số căn là khúc của giá (đều thành ca đỏ B1).

## 2. Sửa gì

### 2.1 Toà nhà (buildings.py + parser.py; KHÔNG đụng locations.py)
Hàm mới `buildings.find_home_building(text)` (giữ nguyên `find_building` — nó còn được gọi ở
feat_intake.py:5813 chọn mốc theo tên đã bấm, renter_offers.py:195 tra theo tên đã lưu,
buildings.add_building; ba chỗ này cần khớp tên chính xác, không đổi). Hàm mới duyệt MỌI khớp
(mọi mục × mọi khoá × mọi vị trí), bỏ các khớp sau, rồi mới lấy khoá dài nhất còn lại:
- **Luật "gần" (mọi nguồn, kể cả danh mục tự lập và danh sách cứng `BUILDINGS`):** trong cùng
  vế câu (không qua `. , ; : ! ? | • xuống dòng`), tối đa 3 chữ ngay trước tên có một từ chỉ vị trí
  lân cận: gần (với), cạnh, kế bên, sát (bên), đối diện, cách, near(by), next to, close to,
  opposite, walk(ing) (distance) to, N mins/minutes/phút (to/tới/đến). Khớp đó bỏ.
- **Luật "từ chung" (chỉ mục `source == "osm"`):** bỏ khi tên toàn chữ thường, hoặc chỉ một chữ,
  hoặc dạng "Nhà <≤2 ký tự>", hoặc chứa chữ loại địa điểm (so không dấu, nguyên chữ): benh vien,
  ngan hang, bank, bach hoa, mart, mall, market, sieu thi, cho, ga, truong, dai hoc, vien,
  trung tam, chi nhanh, chi cuc, cong ty, cty, ubnd, karaoke, nha hang, quan, cafe, coffee,
  restaurant, khach san, hotel, homestay, spa, nha tho, chua, office, vincom, lotte, aeon,
  coopmart, winmart. (OSM giữ `osm_feature_types` nhưng `locations._load` bỏ trường này ở
  locations.py:205-212; dùng loại OSM thay danh sách chữ là việc SAU STREETCAT, ghi ở mục 5.)
- **Luật "bí danh":** sửa dữ liệu `data/building_catalog.json`: bỏ bí danh "ocean view" của
  Son Tra Ocean View và "an trung" của An Trung 2 (giữ "an trung 2", "chung cu an trung 2",
  "son tra ocean view"). Ngoài ra trong hàm mới: khớp nào theo ngay sau là street/st/road hoặc
  đứng ngay sau đường/kiệt/hẻm/street thì bỏ (tên đường, không phải toà).
- `parser.parse_building` (parser.py:935) gọi `find_home_building` thay `find_building` ở dòng
  947 và áp luật "gần" cho vòng `BUILDINGS` (dòng 955-961). Hai nhánh regex "căn/toà XYZ" viết
  hoa (dòng 941, 965) giữ nguyên.
- `parser.parse_building_entry` (parser.py:969) phải trả **cùng mục** đã điền Toà nhà (gọi
  `find_home_building`), nếu không phần tự điền đường/phường/quận ở parser.py:1884-1895 lấy từ
  mục khác (ca A4b: tin Azura gần Vincom Plaza).
- Người gọi `parse_building` bị đổi hành vi theo: `parse_listing`, `parse_query` (parser.py:2532,
  yêu cầu khách — "gần Lotte Mart" cũng không được thành lọc theo toà), feat_listings.py:1178
  (sửa ô vị trí). Cả ba đều muốn "toà mà căn nằm trong", nên đổi chung là đúng ý.

### 2.2 Số căn (parser.py `parse_floor_unit`, dòng 978-995)
Đổi `re.search` thành duyệt mọi ứng viên (cả hai nhánh), lấy ứng viên ĐẦU TIÊN không bị loại. Loại khi:
- U1 dính vào số dài hơn: ngay sau là chữ số, hoặc `[.,-–]` + chữ số (4.800.000; 32-992-1914; 13,5-14,5).
- U2 ngay sau (cho phép khoảng trắng) là chữ tiền/đơn vị: đ, d, vnd, vnđ, usd, $, k, tr, triệu,
  trieu, mil, mln, million, m, m², m2, km, /kwh, kwh, /số, /khối, /m3, /tháng, tháng, /month,
  month(s), /người.
- U3 trong ~15 ký tự ngay trước có: giá, price, rent, from, từ, cọc, deposit, điện, nước, phí, +84,
  zalo, lh, hđ, lease, term, budget.
- U4 nhánh căn/phòng: giá trị là số + PN/PH/PHONG/TR/WC/BR/K/M2 (số phòng, giá, diện tích).
Giữ: ngày ISO (đã có), các mã A1-05, B12.04, 12.05, 15-07, P308, 504, 1108, 702, 2403, T2-2003.

### 2.3 Ward = district: không sửa. Bộ chấm nên đọc địa chỉ qua `format_listing_address` (đã gộp tên trùng).

## 3. Ca đổi dự kiến khi chạy lại trên 9.764 tin
- Toà nhà: ~670 tin mất giá trị sai (đổi thành trống, hoặc thành toà thật khi tin vừa nêu toà vừa nêu chỗ gần). Không quá ~700; nếu > 750 thì có luật bắt quá tay — dừng báo.
- Số căn: ~580 tin trống ô; ~30 số căn thật giữ nguyên. Nếu số căn thật còn lại < 25 thì quá tay.
- Phường/quận: 0 đổi. Giá, PN, diện tích: 0 đổi (test B1 kiểm giá giữ nguyên).
Người code phải chạy lại bảng đo này (script `.coord/parser5/measure.py`, ~15 phút, đọc rental.db mode=ro) và dán số trước/sau.

## 4. Rủi ro
- Tin nói "gần Euro Village" mà căn thật nằm trong Euro Village: mất ô Toà nhà và mất tự điền đường/phường từ danh mục. Chấp nhận (trống hơn sai, R17); môi giới vẫn sửa tay được.
- Danh sách chữ loại địa điểm có thể bắt nhầm toà OSM thật có chữ "Center"/"Plaza": đã KHÔNG đưa "center", "plaza" vào danh sách (Mia Center Point, MIA Plaza, FPT Plaza giữ — có test khoá).
- `parse_query` (yêu cầu khách) đổi theo: chạy test client_request/filter*/smallfix* (mục 6).
- Bỏ bí danh "an trung": tin chỉ ghi "chung cư An Trung" (không số 2) sẽ không ra An Trung 2. Chấp nhận.
- Mục "Con Dau 18" trong danh mục tự lập (74 tin) gần như luôn là đường Cồn Dầu 18 ở Hòa Xuân — CẦN CHỦ DỰ ÁN QUYẾT có phải toà không; lượt này không đổi, không có test.

## 5. Để sau / không làm lượt này
- Lọc OSM theo `osm_feature_types` (hospital, retail, restaurant…): cần giữ trường này trong `locations._load` (locations.py:205-212, danh sách `buildings`). Chỉ làm SAU khi STREETCAT gộp; lượt này dùng danh sách chữ trong buildings.py nên không đụng locations.py.
- "FREE", "Hilton", "Premier" từ regex/danh sách cứng; "Mường Thanh Đà Nẵng" là khách sạn OSM.

## 6. Kiểm khi nộp
- `python -m pytest -p no:cacheprovider tests/acceptance/parser5` → 75 passed, 0 xfail (gỡ dấu xfail trong lúc code là việc của cổng, không phải người code — R21; người code chạy `--runxfail`).
- Gần (R26): `tests/test_parser*.py tests/*pronoun*.py tests/test_fixpack.py tests/acceptance/compare tests/test_client_request_reader.py tests/test_filter13_client_request.py tests/test_filter14_client_request.py tests/test_smallfix1_client_area.py tests/test_listing_codes.py tests/acceptance/multicity1` (không chạy build_golden.py).
- Mốc main 6815f46: parser5 24 passed + 51 xfailed; test_parser*.py + *pronoun*.py 47 passed + 4 xfailed.
- Đo lại bảng mục 1 bằng script tương tự `parse_listing` trên `rental.db` mở `mode=ro`; không mở broker_bot.db.
