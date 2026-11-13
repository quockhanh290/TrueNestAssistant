# Kiểm kê gắn cứng Đà Nẵng — HEAD 8802f90 (đo 31/10/2026, chỉ đọc)

Nhãn: [XM] đã xác minh (đọc mã/đếm) · [TB] thiếu bằng chứng · [CK] chưa ai kiểm. S/M/L = mức sửa (ước lượng, không đo).
Phạm vi: mã gốc repo, bỏ tests, docs, ui, .coord, thư mục trùng TrueNestAssistant\, stitch_ui.

## Số đã đo
- Code chạm tên khu/Đà Nẵng: 23 tệp .py/.js (locations.py 24 dòng, parser.py 18, feat_clients 12, feat_match 10, client_request 7, normalize 5, demand_ai 4, feat_intake 4...). [XM]
- Dữ liệu: danang_locations.json 2,8 MB (94 đơn vị hành chính, 26 quận cũ, 3682 đường, 2237 hẻm, 210 khu dân cư, 952 toà); danang_ward_map 94; danang_ward_aliases 11; locations.json (7 quận, 15 phường mới 2025, 4 khu ngoài phường); buildings.json 310; building_catalog 57; client_landmarks 16; street_district_learned / street_ward_learned (học từ Nhà Tốt, hàng trăm khoá). [XM]
- `OLD_DISTRICTS` (7 quận cũ) dùng ở ~25 chỗ: locations.py, db/matching.py:272, demand_ai.py:14,54, listing_ai.py:254,306,319,356,412,447, parser.py:561, client_request.py:531,537. [XM]
- DB: bảng nghiệp vụ không có cột city/province [XM]. Nơi mang khu: tg_listings.parsed (JSON, khoá district/ward) 14 dòng, 100% khu thuộc 7 quận Đà Nẵng, 1/14 có ward; clients.district/ward 1 dòng (cả hai NULL); clients.accepted_areas/excluded_areas (JSON); renter_requests.parsed_fields 0 dòng; share_pages 1 dòng; brokers 3 dòng; match_requests 0. Dữ liệu thật rất ít nên điền mặc định rẻ.

## Bảng gắn cứng
| # | Chỗ | Gắn gì | Người dùng thấy gì nếu sang thành phố khác | Mức | Dữ liệu cần cho thành phố mới |
|---|---|---|---|---|---|
| 1 | locations.py (714 dòng): `OLD_DISTRICTS`, đường dẫn 3 tệp json Đà Nẵng, nhánh `origin=="danang_old"`, bảng viết tay "hoa minh→Hòa Khánh", "thuan phuoc→Hải Châu", "tho quang→Sơn Trà", câu "hội an hoặc đà nẵng" (dòng 352-421) | Danh mục nạp một lần ở mức module, không tham số thành phố; mô hình 2 tầng quận cũ + phường mới sau sáp nhập 7/2025 | Không nhận ra khu, hoặc nhận nhầm sang Đà Nẵng | L | Danh mục phường/quận/đường; ánh xạ cũ-mới nếu có sáp nhập |
| 2 | data/danang_*.json, locations.json, street_*_learned, client_landmarks, buildings, building_catalog | Toàn bộ danh mục là của một thành phố | Danh mục sai thành phố | L (dữ liệu) | OSM hoặc nguồn tương đương cho đường, hẻm, toà; landmarks; bảng học đường→quận từ Nhà Tốt |
| 3 | normalize.py:47 ("Danang Golden Bay"), danh sách 310 toà, hàm khớp toà "against Da Nang master list" | Chuẩn hoá toà chỉ biết toà Đà Nẵng | Toà mới không khớp, mất "cùng toà" | M | buildings.json theo thành phố |
| 4 | buildings.py | Nạp danang_locations.projects_buildings + buildings.json | Như dòng 3 | M | Như dòng 3 |
| 5 | parser.py:14-24, 561 | Bảng 7 quận + biến thể bỏ dấu viết lại riêng (trùng locations.py) | Không đọc khu tin dán | M | Từ điển quận và viết tắt |
| 6 | utils.py:306 | Viết tắt st/hc/nhs/lc/cl/tk | Viết tắt vô nghĩa | S | Bảng viết tắt |
| 7 | renter_rules.py:14 | Mã khu cứng (`haichau`, `sontra`...) làm callback nút khách thuê | Nút sai | M | Mã khu theo thành phố |
| 8 | feat_clients.py:720-734, 144, 407, 574 | 5 quận cứng + mã `hai_chau`... trong bàn phím bot; ví dụ "2PN Sơn Trà" | Bot hỏi khu Đà Nẵng | M | Danh sách khu + ví dụ |
| 9 | feat_intake.py:1012, 1482, 2225; feat_listings.py:1018, 1138 | Ví dụ "VD: Hải Châu / Sơn Trà / The Monarchy" | Câu ví dụ sai | S | Chuỗi ví dụ |
| 10 | feat_match.py:45-53 | Bảng kề cận 6 quận viết tay (+10 điểm láng giềng) | Điểm khớp sai hoặc không có láng giềng | M | Đồ thị kề cận (có thể sinh từ toạ độ) |
| 11 | db/matching.py:242-285 | Lọc khu qua locations.areas_match / area_levels / OLD_DISTRICTS; không so sánh thành phố | Cùng tên quận ở hai thành phố sẽ khớp nhau [XM mã; hành vi chưa chạy thử = TB] | M | Khoá khu có tiền tố thành phố |
| 12 | market.py:36-65 | Giá thị trường so theo chuỗi `district`, không city | Lẫn giá hai thành phố | S | Cột city |
| 13 | schema.py:14, `_passes_value_check` | district là chuỗi; kiểm hợp lệ theo danh mục Đà Nẵng | Tin bị đánh thiếu khu | M | Giá trị theo thành phố |
| 14 | map_geo.py (đọc danang_locations + ward_map), map_render.py (tile `tile.openstreetmap.org`, cache `_tiles`) | Toạ độ từ danh mục Đà Nẵng; tile OSM dùng chung toàn cầu [XM] | Bản đồ chỉ vẽ được nơi có toạ độ trong danh mục | M | lat/lon mỗi khu và toà |
| 15 | listing_ai.py:319, 356, 412 | Tập hợp lệ = OLD_DISTRICTS + "Hội An" viết cứng; đối chiếu bằng chứng Nhà Tốt (dòng 219) | AI bị ép trả quận Đà Nẵng | M | Tập khu theo thành phố |
| 16 | data/listing_ai_prompt.txt dòng 1, 3 | "nhà ở Đà Nẵng", 8 quận cứng; USD×26000 | AI đọc tin ngoài Đà Nẵng ép vào 8 quận | S-M | Danh sách khu, tỷ giá |
| 17 | demand_ai.py:14, 88, 95, 98 | `_DISTRICT_CATALOGUE` từ OLD_DISTRICTS; prompt "Da Nang landmark", "Sơn Trà"; USD=25000, KRW cứng | Yêu cầu khách ngoài Đà Nẵng bị ép | M | Khu, landmark, tỷ giá |
| 18 | client_request.py:374-424, 531-537 | danang_old; "city_center = Hải Châu" (chủ dự án quyết 19/10); "bãi biển → Sơn Trà / Ngũ Hành Sơn" | "gần biển / trung tâm" ra khu Đà Nẵng | M | Quy tắc trung tâm và biển theo thành phố |
| 19 | listing_codes.py:328 | tag "núi" = {son tra, ngu hanh son} | Tag sai | S | Bản đồ tag cảnh quan theo khu |
| 20 | renter_text.py:24, 55 | "chỉ có tin nhà tại Đà Nẵng" / "listings only in Da Nang" | Câu tuyên bố sai | S | Tên thành phố trong chuỗi |
| 21 | webapp/share_text.py:51, 132 | "Trusted Da Nang rentals", `city: Đà Nẵng` ở trang /s/ | Trang chia sẻ ghi Đà Nẵng | S | Chuỗi theo thành phố |
| 22 | webapp/static/v2/pages-forms.js:26 | `DISTRICTS` 7 quận cứng trong form; JS khác lấy qua API get_client_area_options (api.py:166) [XM] | Form chọn khu sai | S | API trả danh sách theo thành phố |
| 23 | db/vntime.py (Asia/Ho_Chi_Minh), 39 tệp dùng vntime | Múi giờ VN một nơi | Đúng cho mọi thành phố VN; chỉ sai khi ra nước ngoài | S, nội VN không cần | — |
| 24 | feat_reminders.py:123 `in_quiet_hours` (<8h hoặc >=21h giờ VN) | Giờ yên lặng hằng số | Đúng cho VN | S, nội VN không cần | — |
| 25 | db/money.py (triệu/tr/nghìn/tỷ, VND); config.py gói Premium; tỷ giá 25000/26000 rải rác | Tiền tệ VND cứng | Nội VN không đổi | S nội VN / L ngoài VN | Tỷ giá một nguồn |
| 26 | normalize_phone, mặt nạ SĐT (định dạng 0xxx/+84), Zalo | Định dạng VN | Nội VN không đổi | S | — |
| 27 | scripts/build_street_district.py:18, check_street_districts.py:11, dev/measure_district.py:23 | Nguồn học đường→quận là DB tuyệt đối `D:\RentInDanang\...\nhatot-evidence.db`, chạy tay | Thành phố mới chưa có bảng học | M | Bản thu Nhà Tốt theo thành phố (phủ toàn VN hay không: TB) |
| 28 | config.py:39 `BOARD_CHANNEL_ID`; feat_renter_dispatch.py:53 | Một kênh duy nhất | Yêu cầu mọi thành phố đổ chung một kênh | S-M | Kênh theo thành phố |
| 29 | db/renter_scan.py, feat_renter_dispatch.py | Chưa thấy lọc city [CK: chưa đọc từng dòng] | Môi giới thành phố khác nhận yêu cầu không liên quan | M | city trên môi giới + yêu cầu |
| 30 | Lead RID, pulse_ai | Không có file pulse_ai* trong repo; không mã RID ngoài script Nhà Tốt [XM bằng ls+grep]. Có thể ở repo D:\RentInDanang [TB] | — | — | Kiểm repo RID riêng |
| 31 | Liên môi giới, cùng toà, căn khớp | Dùng chung hàm khu (dòng 11) và khớp toà bằng chuỗi (dòng 3); không có city [XM mã] | Khớp xuyên thành phố | M | Cột city + lọc cùng city |

## Cơ chế gắn ngầm (không có chữ "Đà Nẵng")
1. locations.py nạp danh mục một lần ở cấp module, không tham số thành phố; mọi hàm (guess_area, areas_match, find_street_in_text) là toàn cục. [XM]
2. Mô hình hai tầng "quận cũ / phường mới" là hệ quả sáp nhập Đà Nẵng 7/2025; thành phố khác có thể chỉ một tầng. [XM mã; phần "thành phố khác" = TB]
3. Khoá khu hiện chỉ là chuỗi; tên quận trùng giữa các thành phố (kiểu "Quận 1") sẽ lẫn. [TB: chưa kiểm danh sách tên]
4. Danh sách quận viết tay trùng lặp ở 8 nơi độc lập: parser.py, locations.py, utils.py, renter_rules.py, feat_clients.py, feat_match.py, pages-forms.js, listing_ai_prompt.txt. [XM]
5. Lỗi sẵn có, không liên quan thành phố: tỷ giá USD 25000 (demand_ai) lệch 26000 (listing_ai_prompt). [XM]

## Schema: cần thêm gì
- Cột `city TEXT NOT NULL DEFAULT 'danang'` ở: tg_listings, clients, brokers (thành phố hoạt động; nhiều thành phố thì bảng phụ), renter_requests, renter_drafts, share_pages. match_requests kế thừa qua client/broker. Tối thiểu 5-6 bảng. [ước lượng]
- Số dòng hiện có cần điền mặc định (đo ro): tg_listings 14, clients 1, brokers 3, share_pages 1, renter_requests 0, renter_drafts 0, match_requests 0 = 19 dòng. Rủi ro dữ liệu thấp.
- district/ward là chuỗi tự do trong JSON `parsed`: thêm cột city không phải sửa JSON.

## Ba mức khung (số tệp = ước lượng, chưa đo bằng thử)
Mức 1 — chỉ tầng dữ liệu, không đổi hành vi
- Việc: cột city mặc định danang ở 5-6 bảng (db/migrate.py); gom 12 tệp json vào data/cities/danang/; một hàm tra cứu city_catalog(city) trong locations.py; `OLD_DISTRICTS` thành districts(city) mặc định danang; các nơi gọi truyền mặc định.
- Số tệp: ước 8-10 (locations, migrate, schema, db/core, map_geo, buildings, normalize + dời data). Chưa đếm hết chỗ gọi ngoài ~25 chỗ đã thấy.
- Cổng: suite 5944 xanh y nguyên; băm đầu ra guess_area/areas_match trước và sau trên bộ tin thật; migration trên bản sao DB, 19 dòng nhận default; sim 114/114.

Mức 2 — tách prompt và nội dung
- Việc: dòng 5-10, 15-22, 28 của bảng: danh sách khu, ví dụ, tên thành phố đi qua hàm tra cứu; listing_ai_prompt và demand_ai dựng từ danh sách khu và tỷ giá một nguồn; share_text, renter_text dùng {city}; parser, utils, renter_rules, feat_clients, feat_match (kề cận) đọc từ danh mục; form v2 lấy khu qua API.
- Số tệp: ước 16-20 (đếm từ bảng). Số test cứng chuỗi cũ chưa đo (đã loại tests khỏi phạm vi). [TB]
- Cổng: mọi chuỗi người dùng thấy với thành phố mặc định không đổi từng ký tự (golden diff); cổng AI dùng bộ giữ riêng chạy ba lần; grep không còn tên quận trong .py/.js ngoài data.

Mức 3 — chạy thành phố thứ hai thử
- Việc: dữ liệu thành phố thứ hai (danh mục, toà, landmark, học đường→quận); lọc city ở matching, market, renter_scan; kênh theo thành phố; chọn thành phố khi đăng ký môi giới/khách; xử lý trùng tên quận.
- Số tệp: mức 2 + ước 8 tệp mã + dữ liệu mới; phần lớn công là dữ liệu (dòng 2). Chưa có số giờ công đo được.
- Cổng: hai thành phố chung DB, test chéo không rò tin/yêu cầu; AI đọc bộ tin thành phố mới đạt ngưỡng đặt trước; chụp 390px form chọn khu; thử máy thật.

## Chưa ai kiểm
- Thân hàm db/renter_scan.py, feat_renter_dispatch.py, db/share.py về lọc city [CK].
- Lead RID, pulse_ai, reader: không có trong repo này; chưa tìm ở D:\RentInDanang [TB].
- Số test cứng chuỗi Đà Nẵng/tên quận: chưa đo, nên chi phí mức 2 chưa có số.
- Nhà Tốt có dữ liệu thành phố khác hay không: chưa kiểm [TB].
- Mô hình city (cột đơn vs môi giới nhiều thành phố) là quyết định thiết kế, chưa có số.
