# GEOSEG - đường nằm trên nhiều quận cũ (đặc tả vòng 0, 10/11/2026)

Chủ dự án Khanh duyệt hướng 10/11/2026. Nghiên cứu: `boundary-research.md` (cùng thư mục).
Số đo của vòng 0: `measure-2026-11-10.txt` (cùng thư mục; script nháp đọc ranh giới cũ
`C:\tmp\geo\old.json` + điểm từng đoạn đường trong `data/street_spread.json` / `data/danang_locations.json`).
Test chấp nhận: `tests/acceptance/geoseg/`.

## 0. Quyết định đã chốt (không đổi trong lượt này)
1. Script chạy một lần dựng bảng tĩnh trong repo: đường -> danh sách đoạn {quận cũ, phường cũ}, từ
   ranh giới OSM (ODbL, ghi "© OpenStreetMap contributors"). Lúc chạy bot chỉ tra bảng, không gọi mạng,
   không tính điểm-trong-đa-giác.
2. Tin chỉ có tên đường mà đường nằm trên >= 2 quận -> để trống quận, bot hỏi lại môi giới bằng
   đường hỏi sẵn có (mục 5). Tin có ghi phường hoặc toà nhà -> chọn đúng đoạn.
3. Phía khách dùng cùng hàm (bot = web = khách).
4. Mọi ca golden đổi kết quả phải liệt kê để Khanh duyệt; không tự sửa golden.

## 1. Số đo vòng 0 (đã xác minh bằng script, 10/11)
- 3.000 khoá đường có ít nhất một điểm trong 7 quận cũ; **105 khoá có điểm ở >= 2 quận**
  (danh sách đủ trong `measure-2026-11-10.txt`). Con số 30 của nghiên cứu chỉ đếm đường trải > 3 km;
  105 tính mọi đường có đoạn ở quận khác, kể cả trục lớn (Nguyễn Tất Thành, Lê Duẩn, Võ Nguyên Giáp,
  Trần Thị Lý...) và tên chung "Số N", "Khu A2".
- Hóa Sơn 1/2/3/4/5 đều có hai đoạn: Hải Châu (Hòa Cường Nam) và Ngũ Hành Sơn (Hòa Hải).
  Hóa Sơn 6, 9: một quận (Hải Châu). Hóa Sơn 7, 8, 10: không có trong danh mục OSM (bảng không biết).
- 11 khoá hôm nay có quận từ bảng đếm Nhà Tốt và sẽ chuyển sang để trống (198 tin Nhà Tốt):
  Trần Thị Lý (Ngũ Hành Sơn 56/59), Ông Ích Khiêm (Hải Châu 39/41), Nam Kỳ Khởi Nghĩa (25/27),
  Cách Mạng Tháng Tám (22/23), Mẹ Thứ (18/18), Thanh Vinh 4, Nguyễn An, Mê Linh, Hóa Sơn 3, Âu Cơ, Nam Trần.
- 39 khoá đường một quận mà quận theo ranh giới khác quận đa số của bảng đếm Nhà Tốt. Trong đó
  Mỹ An 7: ranh giới = Ngũ Hành Sơn (phường Mỹ An), bảng đếm = Sơn Trà 5 / Ngũ Hành Sơn 3 - đây là
  "5 ca Nhà Tốt gán sai quận". Hệ quả hôm nay: `street_table_area("my an 7")` = None, và vì khoá này lệch
  gốc "my an" nên mọi "Mỹ An N" không có khoá riêng cũng ra None. An Mỹ 2/3/4/8 (ranh giới Sơn Trà),
  An Xuân 1 (Thanh Khê) cùng loại. Các ca còn lại (Bàu Cầu N, Âu Dương Lân -> Hòa Vang; Hà Huy Giáp ->
  Cẩm Lệ; Lê Văn Thịnh -> Thanh Khê...) **thiếu bằng chứng**: mỗi đường chỉ có 1 điểm đại diện, chưa
  đối chiếu ngoài thực địa. Xem câu hỏi Q1.
- Lỗi thấy khi chạy test vòng 0 (đã xác minh, chạy thật): `listing_ai.read_listing` của tin
  "đường Hóa Sơn 2, 3PN..." khi AI trả `district: null` ra quận **Hòa Vang**: AI rỗng làm bỏ quận Hải Châu
  của bộ luật (listing_ai ~490), rồi khối điền quận (~522) gọi `_legacy_unit_district` đọc "Hóa Sơn" thành
  đơn vị cũ Hòa Sơn (Hòa Vang). GEOSEG sửa luôn: đường có trong bảng thì không chạy `_legacy_unit_district`.
- Cũng thấy: bộ đọc toà nhà nhận "đường Hóa Sơn 2" thành toà nhà **"Dương Hoà"** (mục OSM `project_building`,
  "duong hoa" khớp "đường Hóa"). Mục này không có quận nên hôm nay vô hại; R2 chỉ được dùng toà nhà có quận
  trong `building_catalog.json` (`building_districts`, `parse_building_entry` có `district`), không dùng tên
  toà nhà OSM. Sửa bộ đọc toà nhà là lượt khác (họ PARSER5).
- Bẫy đã thấy: điểm `lat/lon` của mục đường trong `danang_locations.json` là trung bình các đoạn. Với
  Hóa Sơn 2 điểm này rơi vào Hòa Quý (Ngũ Hành Sơn), không thuộc đoạn nào. Bộ dựng KHÔNG được dùng điểm
  này cho đường nhiều đoạn.

## 2. Dữ liệu
Tệp `data/street_segments.json`, khai báo trong `cities.py` (`files["street_segments"]`), đọc qua
`cities.catalog_path("street_segments", city)`. Cỡ dự kiến < 400 KB.
```json
{
  "source": "© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright). Ranh giới quận/phường cũ: Overpass [date:\"2025-05-01T00:00:00Z\"]; đường: danh mục OSM của repo",
  "license": "ODbL-1.0",
  "generated_at": "2026-11-..Z",
  "builder": "scripts/geo/build_street_segments.py",
  "boundaries_date": "2025-05-01",
  "entries": {
    "hoa son 2": {"names": ["Đường Hóa Sơn 2"],
                  "segments": [{"district": "Hải Châu", "wards": ["Hòa Cường Nam"]},
                               {"district": "Ngũ Hành Sơn", "wards": ["Hòa Hải"]}]},
    "my an 7":   {"names": ["Đường Mỹ An 7"],
                  "segments": [{"district": "Ngũ Hành Sơn", "wards": ["Mỹ An"]}]},
    "so 3":      {"names": ["Đường Số 3"], "generic": true, "segments": [...]}
  }
}
```
- Khoá = `locations._strip_road_prefix(locations._norm(name))` (cùng khoá với `street_district_counts`
  và `street_districts`).
- `district` là tên trong `locations.OLD_DISTRICTS` (không có chữ "Quận"/"Huyện"); `wards` là tên phường/xã
  CŨ không có chữ "Phường"/"Xã". Mỗi quận một đoạn (gộp mọi đoạn cùng quận); `segments` xếp theo tên quận.
- Điểm/đoạn nằm ngoài 7 quận cũ (Hội An, Quảng Nam, biển) bị bỏ. Đường không còn điểm nào thì không có mục.
- `generic: true` cho tên đánh số chung không phải một con đường: khoá khớp
  `^(so|khu|lo|duong so)\s*[a-z]?\d+[a-z]?$` hoặc chỉ gồm chữ-số ngắn (`10b`, `ac-03`). Tên chung luôn
  coi như nhiều đoạn (mục 3, R4), kể cả khi đo ra một quận.
- Tên trùng khoá khi bỏ dấu (Doãn Khuê / Đoàn Khuê, DOANFIX): `names` giữ mọi tên; nếu bộ dựng tách được
  đoạn theo từng tên có dấu thì thêm `by_name: {tên có dấu: segments}`. Lúc tra, tin viết có dấu khớp đúng
  một tên -> dùng đoạn của tên đó; viết không dấu -> hợp các đoạn (thường thành nhiều quận -> để trống).

## 3. Luật (một hàm chung trong `locations.py`)
Hàm mới, tên cố định (test gọi đúng tên này):
- `street_segments(street_key, city=DEFAULT_CITY) -> list[dict] | None` - đọc bảng, trả `segments` hoặc None
  khi đường không có trong bảng. Mục `generic` trả danh sách có ít nhất hai phần tử hoặc đánh dấu sao cho
  R4 áp dụng. Mọi chỗ khác chỉ đọc bảng qua hàm này, gọi qua tên module (`street_segments(...)` trong
  `locations`, `locations.street_segments(...)` ở tệp khác) để test thay được.
- `street_segment_area(street_key, text="", city=DEFAULT_CITY) -> dict | None` - trả
  `{"district": X|None, "ward": None, "status": "single"|"picked"|"ambiguous", "districts": [...]}`;
  None khi đường không có trong bảng (khi đó luật cũ chạy như hôm nay).

Thứ tự ưu tiên khi đọc khu vực của một tin/yêu cầu:
- R1 **Quận ghi rõ** ("quận Hải Châu", "Q. NHS") - như hôm nay, thắng mọi thứ.
- R2 **Toà nhà** trong danh mục toà nhà (`building_districts`, `parse_building_entry`) - thắng đường. Với đường
  nhiều đoạn: quận toà nhà là quận của tin (dù có nằm trong danh sách đoạn hay không; toà nhà cụ thể hơn).
- R3 **Phường ghi rõ** (phường cũ hoặc mới) - như hôm nay, thắng đường. Thêm: phường mới gồm nhiều quận cũ
  (đọc ra phường mà quận trống) -> lấy giao của các quận cũ của phường với các quận của đoạn; đúng một quận
  thì điền quận đó (status `picked`), còn lại để trống.
- R4 **Chỉ có tên đường**:
  - đường trong bảng, đúng 1 quận và không `generic` -> quận đó (status `single`). Bảng ranh giới thắng bảng
    đếm Nhà Tốt, bảng 92 đường cũ, `street_ward_learned`, và luật gốc HOASON2c (Mỹ An 7 -> Ngũ Hành Sơn).
  - đường trong bảng, >= 2 quận hoặc `generic` -> **quận trống** (status `ambiguous`), KHÔNG lấy quận đa số,
    KHÔNG lùi về khoá ngắn hơn (`street_catalog_area` dừng như với `street_conflicts`), KHÔNG lùi về khoá gốc
    ("hoa son"), KHÔNG để AI điền quận không viết trong tin.
  - đường không có trong bảng -> luật cũ không đổi (bảng đếm, HOASON2, DOANFIX).
- R5 Phường không bao giờ suy từ đường nhiều đoạn (để trống).
- R6 Đường nằm trên nhiều quận nhưng tin ghi phường/quận mâu thuẫn với mọi đoạn: giữ điều tin ghi (như hôm nay).

## 4. Chỗ nối vào code (mọi đường suy quận từ tên đường phải qua R4)
| Chỗ | Việc |
|---|---|
| `locations._load` (dựng `street_districts`) | bỏ khoá có >= 2 quận/generic; khoá một quận theo bảng ranh giới |
| `locations.street_table_area` | tra `street_segment_area` trước: single -> quận đó; ambiguous -> None, không lùi khoá gốc; khoá "root k" ambiguous không chặn root của khoá khác |
| `locations.street_catalog_area` | khoá ambiguous trong bảng -> trả None ngay (không lùi khoá ngắn) |
| `locations.guess_area` nhánh không có hit (`candidates`, `street_table_district`) | đường ambiguous không góp ứng viên; toà nhà thắng (R2) |
| `locations.guess_area` nhánh hit phường mới nhiều quận | R3 phần "picked" |
| `parser._stable_area` (lùi `street_districts`) và `parse_district` | qua cùng hàm; không tự đọc bảng |
| `listing_ai._street_district`, `_street_district_evidence`, `_street_district_contradicts`, khối điền quận dòng ~522 (`_street_district`, `_district_for_ward`, `_legacy_unit_district`) | đường ambiguous: quận AI không viết trong tin bị bỏ, không lấy từ bảng học, không đọc tên đường thành đơn vị cũ; đường single: quận AI khác quận bảng = mâu thuẫn |
| Khách: `guess_client_area`, `_strip_street_places`, `client_street_district`, `db/client_rules.client_area` | qua `street_catalog_area`/`street_table_area` đã sửa; không viết luật riêng |
Không đụng: `webapp/share.py`, `/s/`, `pages-me|offers|schedule|debrief|contacts|kept.js`, `renter_*`.

## 5. Hỏi lại môi giới (đường sẵn có, không viết đường mới)
Quận trống -> `parser.parse_listing(...)["missing"]` chứa `"district"` (vì `district` thuộc
`db/listing_rules.REQUIRED_LISTING_FIELDS`) -> bot hỏi câu sẵn có `feat_intake._question_text(pn)["district"]`
("Căn này ở quận/khu vực nào ạ?"); môi giới trả lời đi qua nhánh `field == "district"` (feat_intake ~5242)
dùng `parse_district`. Web: `webapp/api_clients_deals.parse_text_api("listing", text)` trả cùng `missing`.
Không thêm nút chọn hai quận trong lượt này (xem Q3).

## 6. Bộ dựng (scripts/geo/build_street_segments.py, chạy tay, không chạy lúc vận hành)
1. Tải ranh giới cũ: Overpass `[date:"2025-05-01T00:00:00Z"]`, relation admin_level 6 (7 quận/huyện) và 8
   (phường/xã) trong bbox Đà Nẵng, `out geom`; lưu bản thô ngoài repo (mặc định `C:\tmp\geo\old.json`,
   đổi bằng `--boundaries`). Có sẵn tệp thì không tải lại.
2. Ghép vòng ngoài (outer) từng relation; kiểm 7 quận đóng vòng, 0 vòng hở, ít nhất 40 phường/xã trong
   7 quận - không đạt thì dừng, không ghi tệp.
3. Điểm của đường: mỗi đoạn OSM (way) một điểm từ `street_spread.json["entries"][name]["points"]`; đường
   một đoạn không có trong spread dùng `lat/lon` của mục danh mục. Tốt hơn (khuyến nghị): tải hình học
   từng way (`way(id:...)`, `out geom`) và lấy mọi nút; khi đó một quận chỉ tính là một đoạn nếu có
   >= 100 m đường nằm trong quận (`SEGMENT_MIN_M = 100`, ghi lý do trong commit nếu đổi).
4. Điểm-trong-đa-giác (ray casting tự viết, không thêm thư viện) -> quận cũ, phường cũ; bỏ điểm ngoài 7 quận.
5. Ghi `data/street_segments.json` (sort_keys, ensure_ascii=False) + in tóm tắt: số khoá, số khoá nhiều quận,
   danh sách khoá single mà khác quận đa số bảng đếm. Chạy lại hai lần ra tệp giống hệt (trừ `generated_at`).
6. Lệnh: `python scripts/geo/build_street_segments.py --boundaries C:\tmp\geo\old.json`.

## 7. Cổng kiểm
- `tests/acceptance/geoseg/` xanh hết.
- Bộ golden: chạy `tests/acceptance/multicity1/test_multicity1.py` (nhóm A) và
  `tests/acceptance/geoseg/test_geoseg_golden.py`. Mọi ca golden đổi kết quả phải có một khoá của bảng
  (khoá nhiều quận, khoá generic, hoặc khoá single mà quận khác bảng cũ) trong chữ của ca; ca đổi không
  giải thích được = 0. Nộp `.coord/geoseg/golden-diff.md`: mỗi ca đổi một dòng (chữ rút gọn, trước -> sau,
  khoá gây ra), đếm theo nhóm "có quận -> trống", "trống -> có quận", "quận A -> quận B". KHÔNG sửa
  `golden_multicity1.json` cho tới khi Khanh duyệt danh sách.
- Test cũ phải đổi theo quyết định 2 (chỉ sửa sau khi Khanh duyệt, liệt kê trong golden-diff.md):
  `tests/test_street_shadows_area.py` - dòng 14-16 (Hóa Sơn 2, Hóa Sơn 1 chỉ tên đường -> Hải Châu),
  dòng 29-33 (Hóa Sơn 2 hai cửa -> Hải Châu), dòng 92-93 (`street_table_area("hoa son 2"/"hoa son 5")`),
  dòng 106-108 (`client_street_district("đường Hóa Sơn 2")`) - sẽ thành trống; dòng 94-96
  (An Mỹ 3/4/8 trống) và 101-102 (An Xuân 1 trống) sẽ có quận (Sơn Trà / Thanh Khê) nếu Q1 = có.
  Các test khác trong repo nhắc Hóa Sơn 1-5, Mỹ An 7, An Mỹ N: chạy `grep -rln` và liệt kê.
- Đo trên tin thật: số tin RID (9.960) đổi quận theo ba nhóm trên; nộp kèm golden-diff.md.
- Bot = web: `listing_ai.read_listing` và `parse_text_api` ra cùng quận và cùng `missing` cho mọi ca test.

## 8. Câu hỏi mở cho Khanh
- Q1. 39 đường một quận mà ranh giới khác bảng Nhà Tốt (Mỹ An 7, An Mỹ N, Bàu Cầu N, Hà Huy Giáp, Lê Văn
  Thịnh...): cho bảng ranh giới thắng hết (đặc tả hiện viết thế), hay chỉ thắng khi đường có >= 2 điểm đo?
  Test chấp nhận chỉ ghim Mỹ An 7 / Mỹ An 5.
- Q2. 11 trục lớn hôm nay có quận (Trần Thị Lý 56/59, Ông Ích Khiêm 39/41...) sẽ thành trống và bot hỏi lại.
  Đặc tả theo đúng quyết định 2. Nếu thấy hỏi nhiều quá: thêm ngưỡng độ dài đoạn (đoạn < X m không tính)
  thay vì lấy quận đa số.
- Q3. Câu hỏi lại hiện chung chung; có muốn gợi ý hai quận của đường (nút) ở lượt sau không?
