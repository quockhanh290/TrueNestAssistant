# MULTICITY2 kiểm kê chỗ viết cứng Đà Nẵng — 11/11/2026 (chỉ đọc)

## Lệnh tái chạy (đã xác minh chạy được)
    cd D:\TrueNest\TrueNestAssistant
    python -I -X utf8 .coord/multicity2/inv_count.py        # bảng đếm
    python -I -X utf8 .coord/multicity2/inv_count.py x      # kèm từng dòng
Tập tìm: nạp cities.py (không import bot/app), lấy districts + name_vi/name_en của DEFAULT_CITY, sinh bốn dạng
(có dấu, không dấu, gạch dưới, dính liền) + "danang"/"Da Nang" = 31 chuỗi. Duyệt `git ls-files *.py *.js`, loại tests/, scripts/, ui/, docs/, data/.
Cột A = số dòng khớp mọi chuỗi (kể cả tên thành phố); B = số dòng khớp riêng tên quận.
Chưa phủ: tên phường/đường/công trình (Mỹ Khê, Hòa Khánh...). Dò nhanh Hội An/Mỹ Khê/sông Hàn: listing_ai 5, locations 2, client_request 2, offtopic/listing_codes/demand_ai/db/rawdesc 1 mỗi tệp.

## 1. Bảng (production: 26 tệp có chỗ khớp; chưa kể test)
| Tệp | A | B | Loại | Có sẵn trong cities.py? |
|---|---|---|---|---|
| locations.py | 25 | 10 | OLD_DISTRICTS (dòng 20); nhãn nguồn "danang_old"; bảng ward lịch sử 440-444, 658 | Đã đa thành phố phần lớn (đọc qua cities.catalog_path/city_info). OLD_DISTRICTS = city_info()["districts"] thay được; "danang_old" và 440-444/658 là dữ liệu cứng, cần khoá mới |
| parser.py | 19 | 16 | danh sách quận (15-16) + alias không dấu->có dấu (20-26); "da nang" trong bộ chặn địa danh (861, 899) | districts thay danh sách; alias = fold(districts) (_fold hiện riêng tư, cần công khai). 861/899 cần khoá mới |
| feat_clients.py | 12 | 12 | câu ví dụ "2PN Sơn Trà" (145, 467, 634, 823, 1053, 1457); nút quận 780-795 | Danh sách quận thay được; nút chỉ 5 quận (không Liên Chiểu/Hòa Vang) -> khoá mới button_districts; ví dụ -> khoá mới example_district |
| feat_match.py | 10 | 9 | bảng kề quận (47-53), +10 điểm | Chưa có: khoá mới district_adjacency (dữ liệu thật mỗi thành phố) |
| offtopic.py | 7 | 7 | tuple không dấu (5, lẫn "hoi an") + phiên âm ko/zh/ru (161-166) | Phiên âm: khoá mới district_translit. Danh sách không dấu = fold(districts), nhưng "hoi an" là thành phố khác, phải tách |
| market_cells.py | 7 | 7 | map không dấu->có dấu (29-35) | thay được bằng fold(districts) |
| client_request.py | 6 | 4 | "danang_old" (406, 421); luật Hải Châu trung tâm (434, quyết 19/10); Sơn Trà (456, 564) | 434/456/564 là luật nghiệp vụ riêng -> khoá mới city_center_district, beach_districts |
| webapp/share_text.py | 4 | 0 | chữ cho khách /s/ (16, 32, 55, 136) | name_vi/name_en có sẵn |
| normalize.py | 4 | 0 | chú thích + một tên toà nhà | dữ liệu buildings.json; bỏ qua |
| feat_intake.py | 4 | 3 | câu ví dụ "VD: Hải Châu/Sơn Trà" (2752, 3715, 5349) | khoá mới example_district |
| db/core.py | 4 | 0 | DEFAULT 'danang' cột (15-19) | = DEFAULT_CITY; có thể để nguyên (đúng ý di trú) |
| renter_text.py | 3 | 1 | "TrueNest hiện chỉ có tin nhà tại Đà Nẵng" (103, 136), ví dụ (86) | name_vi/name_en; ví dụ khoá mới |
| demand_ai.py | 3 | 1 | prompt AI "Da Nang" | name_en |
| utils.py | 2 | 2 | viết tắt quận st/hc/nhs/lc/cl/tk (307-308) | khoá mới district_abbrev |
| renter_rules.py | 2 | 2 | map dính liền -> tên quận (22-23) | thay được bằng fold(districts) |
| feat_listings.py | 2 | 2 | câu ví dụ (1037, 1187) | khoá mới example_district |
| templates_core.py | 2 | 0 | mẫu tin "ở Đà Nẵng"/"in Da Nang" | name_vi/name_en |
| buildings.py | 2 | 0 | docstring | bỏ qua |
| webapp/static/v2/pages-forms.js | 1 | 1 | DISTRICTS (dòng 26), dự phòng khi API lỗi | API đã trả data.districts/wards (dòng 44); dự phòng lấy từ meta máy chủ |
| webapp/static/v2/pages-tools.js | 1 | 1 | chú thích | bỏ qua |
| listing_codes.py | 1 | 1 | luật núi {"son tra","ngu hanh son"} (369) | khoá mới (luật riêng thành phố) |
| listing_ai.py | 1 | 1 | blocked set (415) + 5 Hội An | khoá mới; BỊ GIỮ |
| feat_write.py, db/matching.py, db/listing_rules.py | 1 mỗi | 0-1 | chú thích/docstring | bỏ qua |
| cities.py | 9 | 2 | chính nó | - |

Tóm: sửa thật (không tính chú thích) khoảng 14 tệp. Có sẵn trong cities.py: city_info(city)["districts"/"name_vi"/"name_en"/"aliases"], catalog_path, clean_city, cities_named_in, register_city. Thiếu cho mức 2: fold công khai, district_adjacency, district_translit, district_abbrev, button_districts, example_district, city_center_district, beach_districts, ward_history, origin key.
Test/scripts/ui khớp: hơn 150 tệp (đứng đầu tests/acceptance/multicity1 89, sec2 83, distfix 45); không sửa ở mức 2, dùng làm cổng (chưa đếm tổng).

## 2. Tệp bị luồng khác giữ (theo danh sách đề bài; chưa kiểm nhánh git)
- listing_ai.py (1 cứng + 5 Hội An), db/descsrc.py: SEC5. Hoãn.
- Luồng gửi khách (feat_sendclient, concurrency, db/send_rules, bot.py send2client, webapp/share.py, /s/): trong bảng chỉ webapp/share_text.py (4 chữ) chạm vùng /s/. Hoãn.
- renter_*: renter_text.py (3), renter_rules.py (2). demand_ai.py cùng họ AI khách thuê (suy luận). Hoãn.
- pages-me|offers|schedule|debrief|contacts|kept.js: 0 chỗ cứng. pages-forms.js/pages-tools.js không bị giữ.
- Không kiểm được nhánh nào đang sửa tệp nào (nhiều nhánh: admincfg, audit4, c1a, cb3...). Điều phối chạy `git diff main...<nhánh> --stat` trước khi giao.
Tự do (suy luận): locations, parser, feat_clients, feat_match, offtopic, market_cells, client_request, utils, feat_intake, feat_listings, templates_core, listing_codes, db/core, pages-forms.js. Lưu ý parser/feat_intake/feat_clients là lõi luồng môi giới, mức luồng khác chạm chưa kiểm.

## 3. Đề xuất chia lượt (cỡ là suy luận từ số dòng đếm được)
Cổng chung: golden multicity1 (tests/acceptance/multicity1/golden_multicity1.json, build_golden.py) không đổi với Đà Nẵng; một thành phố giả thứ hai (register_city trong test, 3 quận tên khác) dùng được qua các hàm mới và không lòi tên quận Đà Nẵng; mutation: đổi một giá trị dữ liệu Đà Nẵng thì ít nhất một test đỏ.
- 2a (nền): cities.py + test mới. Thêm fold công khai và các khoá mới, giá trị Đà Nẵng = đúng chữ hiện có. ~120-180 dòng thêm, 0 xoá. Làm trước.
- 2b (bảng tra, rời 2c): parser.py, market_cells.py, utils.py, locations.py, feat_match.py, offtopic.py, listing_codes.py. 7 tệp, ~60-90 dòng đổi. Lõi parser/locations: golden bắt hành vi.
- 2c (chữ + nút, rời 2b): feat_clients.py, feat_intake.py, feat_listings.py, templates_core.py, client_request.py, pages-forms.js (+ meta quận từ máy chủ nếu thiếu). 6 tệp, ~50-80 dòng. Cổng thêm: văn bản vi+en không đổi.
- 2d (sau khi luồng giữ xong): listing_ai.py, demand_ai.py, renter_text.py, renter_rules.py, webapp/share_text.py, db/core.py DEFAULT. ~30-50 dòng.
2b và 2c rời nhau về tệp (đối chiếu bảng) và chỉ phụ thuộc 2a; chạy song song được sau 2a.

## Nhãn
- Đã xác minh: lệnh chạy cho 26 tệp; số dòng; nội dung các dòng; locations.py đã đa thành phố qua cities (grep); cities.py chỉ có districts/tên/aliases/files; golden và build_golden tồn tại.
- Suy luận: phân loại thay được/khoá mới, cỡ diff, tách lượt, tệp nào bị giữ ngoài danh sách đề bài.
- Chưa ai kiểm: tên phường/đường/công trình cứng; tổng test khớp; nhánh git đang giữ tệp; golden khi thêm khoá.
