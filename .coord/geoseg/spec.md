# GEOSEG - đường nằm trên nhiều quận cũ (đặc tả vòng 0 + r2 + r3, 10/11/2026)

Chủ dự án Khanh duyệt hướng 10/11/2026. Nghiên cứu: `boundary-research.md` (cùng thư mục).
Số đo: vòng 0 `measure-2026-11-10.txt`, r2 `measure-2026-11-10-r2.txt` (mỗi way một điểm), **r3
`measure-2026-11-10-r3.txt` (hình học đầy đủ, mẫu 50 m) - r3 là số đang dùng**. Ranh giới cũ `C:\tmp\geo\old.json`,
hình học đường `C:\tmp\geo\ways.json` (cả hai ngoài repo).
Test chấp nhận: `tests/acceptance/geoseg/`.

## 0. Quyết định đã chốt (không đổi trong lượt này)
1. Script chạy một lần dựng bảng tĩnh trong repo: đường -> danh sách đoạn {quận cũ, phường cũ}, từ
   ranh giới OSM (ODbL, ghi "© OpenStreetMap contributors"). Lúc chạy bot chỉ tra bảng, không gọi mạng,
   không tính điểm-trong-đa-giác.
2. Tin chỉ có tên đường mà đường nằm trên >= 2 quận -> để trống quận, bot hỏi lại môi giới bằng
   đường hỏi sẵn có (mục 5). Tin có ghi phường hoặc toà nhà -> chọn đúng đoạn.
3. Phía khách dùng cùng hàm (bot = web = khách).
4. Mọi ca golden đổi kết quả phải liệt kê để Khanh duyệt; không tự sửa golden.
5. (Khanh 10/11, Q2) **Giữ quận khi dữ liệu áp đảo**: đường >= 2 quận mà bảng đếm Nhà Tốt có >= 10 tin
   và >= 90% cùng một quận (quận đó phải là một đoạn của đường) -> giữ quận đó. Chỉ để trống + hỏi lại khi
   không áp đảo (như Hóa Sơn 1-5). Hằng số: `STREET_SEGMENT_KEEP_MIN_LISTINGS = 10`,
   `STREET_SEGMENT_KEEP_MIN_SHARE = 0.9` (trong `locations.py`). Tên chung ("Số N"...) không bao giờ áp đảo.
   **(Khanh 15/11) Thêm dải 85-90%**: đường >= 10 tin, tỉ lệ tin của một quận trong [85%, 90%) cũng được giữ,
   NHƯNG chỉ khi quận đó đồng thời là quận có nhiều điểm đo nhất trong `data/street_segments.json`
   (`STREET_SEGMENT_KEEP_MIN_SHARE_OSM_TOP = 0.85`). Từ 90% trở lên luật cũ giữ nguyên (không xét OSM). Đo 15/11:
   chỉ Trần Hưng Đạo đổi (hỏi quận -> Sơn Trà; 149/167 = 89,2%; OSM Sơn Trà 192 / Ngũ Hành Sơn 40). Nguyễn Hữu Thọ
   (88,6% Hải Châu nhưng OSM Cẩm Lệ 181 > Hải Châu 177), Xô Viết Nghệ Tĩnh (84,4%), Hà Bổng (80%) vẫn hỏi quận.
   Nếu áp luật "OSM nhiều nhất" cho cả >= 90% thì Kinh Dương Vương và Nguyễn Xí mất quận (OSM Thanh Khê nhiều hơn);
   Khanh chưa quyết điều đó nên không áp.
6. (Khanh 10/11, Q1) **Ranh giới thắng khi >= 2 điểm đo cùng một quận**: đường một quận có >= 2 điểm đo
   (`STREET_GEO_MIN_POINTS = 2`) -> quận theo ranh giới, thắng bảng đếm/bảng cũ. Đường chỉ 1 điểm đo ->
   giữ nguyên luật hôm nay (bảng đếm, HOASON2...), kể cả khi lệch ranh giới. (r3, Khanh 10/11) điểm đo = mẫu
   cách đều ~50 m trên hình học đầy đủ của đường: Mỹ An 7 có 6 mẫu, Mỹ An 5 có 3 mẫu, cùng Ngũ Hành Sơn ->
   Ngũ Hành Sơn (hết xfail). Cùng ngưỡng: một quận chỉ tính là một đoạn của đường khi có >= 2 mẫu.
7. (Khanh 10/11, Q3) **Gợi ý nút khi hỏi lại**: hỏi quận cho đường >= 2 quận thì bot và web hiện sẵn nút các
   quận của đường (Hóa Sơn 2 -> Hải Châu / Ngũ Hành Sơn) kèm lối gõ tay; một hàm chung cấp danh sách (mục 5).
   Khanh chấp nhận việc hỏi lại kèm nút (r3, 10/11), kèm bước đếm bắt buộc trước merge (mục 7).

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

### 1c. Số đo r3 - SỐ ĐANG DÙNG (`measure-2026-11-10-r3.txt`, hình học đầy đủ, mẫu 50 m)
Nguồn: Overpass `[date:"2025-05-01T00:00:00Z"]; way["highway"]["name"](15.90,107.80,16.22,108.35); out geom;`
(8.609 way, 66.148 đỉnh, 77.172 mẫu, 70.822 mẫu trong 7 quận cũ, 3.810 khoá). Một quận là đoạn khi >= 2 mẫu.

| | r2 (mỗi way 1 điểm) | r3 (mẫu 50 m) |
|---|---|---|
| Khoá nhiều quận hoặc tên chung | 153 | 195 (trong 2.814 khoá có ở danh mục: 192) |
| Trục giữ quận nhờ áp đảo | 8 | 12 |
| Khoá để trống + hỏi lại | 145 | 183 (danh mục: 180) |
| Khoá để trống có tin Nhà Tốt / số tin (cận trên bị hỏi) | 46 / 510 | 57 / 565 |
| Đường 1 quận lệch bảng đếm: >= 2 điểm (ranh giới thắng) / 1 điểm (giữ bảng) | 13 / 26 | 35 / 0 |

- Trục giữ (12): 8 của r2 + Ngô Quyền -> Sơn Trà (91/94), Nguyễn Lương Bằng -> Liên Chiểu (30/32), Nguyễn Sinh Sắc
  -> Liên Chiểu (13/14), Dũng Sĩ Thanh Khê -> Thanh Khê (16/16).
- Để trống lớn nhất: Võ Nguyên Giáp 70, Nguyễn Tất Thành 57, Nguyễn Văn Thoại 48, Nguyễn Hữu Thọ 44, Võ Chí Công 36,
  Xô Viết Nghệ Tĩnh 32, Nguyễn Văn Linh 30, Tố Hữu 29 (mới), Lê Duẩn 29, Hà Bổng 15. Mới thành 2 quận: Trần Bạch Đằng
  (Sơn Trà 7 + Ngũ Hành Sơn 23 mẫu, 1 tin), Hà Huy Giáp (Hải Châu 7 + Cẩm Lệ 9, 6 tin), Hóa Sơn 4 và 5.
- Ranh giới thắng (35): Âu Dương Lân, Nguyễn Hồng Ánh, Huỳnh Tịnh Của, Nguyễn Bá, Bàu Cầu N -> Hòa Vang; Mỹ An 7,
  Phạm Khiêm Ích, An Tư Công Chúa -> Ngũ Hành Sơn; An Mỹ 2, Nguyễn Sĩ Cố, An Trung 3 -> Sơn Trà; Hồ Quý Ly, Nguyễn
  Chích -> Thanh Khê... (đủ trong tệp đo). Mỗi đường nay có >= 2 mẫu (đầu + cuối), nên nhánh "1 điểm" không còn ca
  thật; luật vẫn giữ và test ghim bằng bảng giả.
- Đường một quận mà bảng đếm trống nay có quận: An Mỹ 3/4/8 (Sơn Trà, 2-3 mẫu), An Xuân 1/2 (Thanh Khê, 3 mẫu),
  Mỹ An 5 (Ngũ Hành Sơn, 3 mẫu).
- Độ nhạy: nếu một mẫu đã tính là một đoạn (minpts 1) thì 244 khoá nhiều quận, 229 để trống, 757 tin - đường chạm
  ranh giới vài chục mét đã thành 2 quận; vì vậy dùng sàn 2 mẫu (cùng hằng số `STREET_GEO_MIN_POINTS`).
- 586 khoá danh mục không khớp tên đường OSM nào -> không có mục trong bảng -> luật cũ.

### 1b. Đo lại theo luật Khanh 10/11 (`measure-2026-11-10-r2.txt`, mỗi way một điểm) - ĐÃ THAY BẰNG 1c
Chú ý: các ý ở mục 1 về "39 khoá ranh giới thắng" và Mỹ An 7 đã được thay bằng số đo dưới đây, rồi bằng 1c.
- 153 khoá nhiều quận hoặc tên chung. **8 trục giữ quận nhờ áp đảo**: Trần Thị Lý -> Ngũ Hành Sơn (56/59),
  Ông Ích Khiêm -> Hải Châu (39/41), Nam Kỳ Khởi Nghĩa -> Ngũ Hành Sơn (25/27), Kinh Dương Vương -> Liên Chiểu
  (24/26), Cách Mạng Tháng Tám -> Cẩm Lệ (22/23), Mẹ Thứ -> Cẩm Lệ (18/18), Hải Phòng -> Thanh Khê (16/16;
  hôm nay trống vì nằm trong `street_district_conflicts.json` -> sẽ CÓ quận), Nguyễn Xí -> Liên Chiểu (10/10).
- **145 khoá để trống + hỏi lại**; 46 khoá trong số đó có tin Nhà Tốt, tổng **510 tin** trên các đường này
  (cận trên của số tin bị hỏi lại: tin có ghi phường/quận/toà vẫn không bị hỏi). Lớn nhất: Võ Nguyên Giáp 70,
  Nguyễn Tất Thành 57, Nguyễn Văn Thoại 48, Nguyễn Hữu Thọ 44, Võ Chí Công 36, Xô Viết Nghệ Tĩnh 32,
  Nguyễn Văn Linh 30, Lê Duẩn 29, Hà Bổng 15, Nguyễn Hoàng 14, Trường Chinh 11, Hùng Vương 11. Các trục này hôm
  nay cũng đã trống khi chỉ có tên đường (tỷ lệ < 90% hoặc nằm trong bảng mâu thuẫn); số tin chuyển từ
  "có quận" sang "trống" đo ở cổng bằng golden-diff (mục 7).
- Đường một quận lệch bảng đếm: 39 khoá; **13 khoá có >= 2 điểm -> ranh giới thắng** (Âu Dương Lân -> Hòa Vang
  6 điểm, Nhà Tốt ghi Cẩm Lệ 6; Trần Bạch Đằng -> Ngũ Hành Sơn 3 điểm; Nguyễn Sĩ Cố -> Sơn Trà; Phạm Khiêm Ích
  -> Ngũ Hành Sơn...); **26 khoá chỉ 1 điểm -> giữ bảng** (Mỹ An 7, Mỹ An 5, Hà Huy Giáp, An Mỹ N, An Xuân 1,
  Lê Văn Thịnh...).
- (r2, đã bỏ ở r3) Một điểm mỗi quận đủ để tính nhiều quận. r3: mỗi quận cần >= 2 mẫu.

## 2. Dữ liệu
Tệp `data/street_segments.json`, khai báo trong `cities.py` (`files["street_segments"]`), đọc qua
`cities.catalog_path("street_segments", city)`. Cỡ dự kiến < 600 KB (3.810 khoá).
```json
{
  "source": "© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright). Ranh giới quận/phường cũ và hình học đường: Overpass [date:\"2025-05-01T00:00:00Z\"]",
  "license": "ODbL-1.0",
  "generated_at": "2026-11-..Z",
  "builder": "scripts/geo/build_street_segments.py",
  "boundaries_date": "2025-05-01",
  "entries": {
    "hoa son 2": {"names": ["Đường Hóa Sơn 2"],
                  "segments": [{"district": "Hải Châu", "wards": ["Hòa Cường Nam"], "points": 4},
                               {"district": "Ngũ Hành Sơn", "wards": ["Hòa Hải"], "points": 9}]},
    "my an 7":   {"names": ["Đường Mỹ An 7"],
                  "segments": [{"district": "Ngũ Hành Sơn", "wards": ["Mỹ An"], "points": 6}]},
    "so 3":      {"names": ["Đường Số 3"], "generic": true, "segments": ["..."]}
  }
}
```
- Khoá = `locations._strip_road_prefix(locations._norm(name))` (cùng khoá với `street_district_counts`).
- `district` là tên trong `locations.OLD_DISTRICTS`; `wards` là tên phường/xã CŨ không có chữ "Phường"/"Xã".
  Mỗi quận một đoạn (gộp mọi way cùng quận); `segments` xếp theo tên quận.
- (r3, Khanh 10/11) `points` = số mẫu trong quận đó trên **hình học đầy đủ** của mọi way OSM cùng khoá
  (`way["highway"]["name"]`, Overpass cùng ngày lịch sử): mỗi cạnh giữa hai đỉnh chia thành n = max(1,
  floor(dài / 50 m)) khúc, lấy điểm đầu từng khúc, cộng đỉnh cuối của way. Không dùng `street_spread.json` hay điểm
  `lat/lon` trung bình của danh mục. `wards` lấy phường của các mẫu trong quận đó.
- Một quận chỉ thành đoạn khi có >= `STREET_GEO_MIN_POINTS` mẫu; quận ít hơn bị bỏ khỏi `segments`.
- Mẫu ngoài 7 quận cũ bị bỏ. Đường không còn đoạn nào thì không có mục. Khoá chỉ có trong danh mục (không khớp
  tên OSM) không có mục -> luật cũ.
- `generic: true` cho tên đánh số chung: khoá khớp `^(so|khu|lo|duong so)\s*[a-z]?\d+[a-z]?$` hoặc
  `^[a-z]{0,2}-?\d+[a-z]?$` (`10b`, `ac-03`). Tên chung luôn coi như nhiều đoạn, không bao giờ áp đảo.
- Tên trùng khoá khi bỏ dấu (Doãn Khuê / Đoàn Khuê): `names` giữ mọi tên; nếu tách được đoạn theo tên có dấu
  thì thêm `by_name`. Tin viết có dấu khớp đúng một tên -> đoạn của tên đó; không dấu -> hợp các đoạn.

## 3. Luật (một hàm chung trong `locations.py`)
Hằng số có tên: `STREET_SEGMENT_KEEP_MIN_LISTINGS = 10`, `STREET_SEGMENT_KEEP_MIN_SHARE = 0.9`,
`STREET_SEGMENT_KEEP_MIN_SHARE_OSM_TOP = 0.85` (mục 0.5), `STREET_GEO_MIN_POINTS = 2`. Hàm mới, tên cố định (test gọi đúng tên):
- `street_segments(street_key, city=DEFAULT_CITY) -> list[dict] | None` - đọc bảng; None khi đường không có.
  Mọi chỗ khác đọc bảng qua hàm này, gọi qua tên module để test thay được.
- `street_segment_area(street_key, text="", city=DEFAULT_CITY) -> dict | None` - trả
  `{"district": X|None, "ward": None, "status": ..., "districts": [các quận của đoạn]}`, status một trong:
  `single` (1 quận, >= 2 điểm -> quận ranh giới), `table` (1 quận, < 2 điểm -> kết quả luật hôm nay, có thể
  None; r3 không còn ca thật, chỉ bảng giả trong test), `dominant` (>= 2 quận, áp đảo theo mục 0 ý 5), `picked` (R3), `ambiguous` (>= 2 quận hoặc generic,
  không áp đảo -> district None). None khi đường không có trong bảng (luật cũ chạy như hôm nay).
- `street_district_options(street, city=DEFAULT_CITY) -> list[str]` - quận gợi ý khi hỏi lại: các quận của
  đoạn (thứ tự `OLD_DISTRICTS`) khi status `ambiguous` và không generic; [] trong mọi ca khác (tên chung
  "Số 3" chỉ gõ tay). Nhận tên đường có hoặc không có chữ "Đường".

Thứ tự ưu tiên:
- R1 **Quận ghi rõ** - như hôm nay, thắng mọi thứ.
- R2 **Toà nhà** có quận trong `building_catalog.json` (`building_districts`, `parse_building_entry`) - thắng
  đường. Không dùng tên toà nhà OSM `project_building` (lỗi "Dương Hoà", mục 1).
- R3 **Phường ghi rõ** (cũ hoặc mới) - như hôm nay, thắng đường. Thêm: phường mới gồm nhiều quận cũ -> giao với
  các quận của đoạn, đúng một quận thì điền (status `picked`).
- R4 **Chỉ có tên đường**, đường trong bảng:
  - 1 quận, >= 2 điểm, không generic -> quận ranh giới (thắng bảng đếm, bảng 92 đường, `street_ward_learned`,
    luật gốc HOASON2c).
  - 1 quận, < 2 điểm -> luật hôm nay nguyên vẹn (r3: không còn đường thật nào; Mỹ An 7 nay 6 mẫu -> Ngũ Hành Sơn).
  - >= 2 quận, áp đảo (>= 10 tin, >= 90%, quận đầu là một đoạn) -> quận áp đảo (Trần Thị Lý -> Ngũ Hành Sơn).
    Áp đảo đọc `street_district_counts.json` kể cả khi khoá nằm trong `street_district_conflicts.json`
    (Hải Phòng -> Thanh Khê, đã nêu ở 1b).
  - >= 2 quận không áp đảo, hoặc generic -> **quận trống**, không lùi khoá ngắn/khoá gốc, AI không điền quận
    không viết trong tin; bot/web hỏi lại kèm nút (mục 5).
  - Đường không có trong bảng -> luật cũ.
- R5 Phường không bao giờ suy từ đường nhiều đoạn.
- R6 Tin ghi phường/quận mâu thuẫn với mọi đoạn: giữ điều tin ghi.

## 4. Chỗ nối vào code (mọi đường suy quận từ tên đường phải qua R4)
| Chỗ | Việc |
|---|---|
| `locations._load` (dựng `street_districts`) | khoá ambiguous/generic bị bỏ; single >= 2 điểm theo ranh giới; dominant theo quận áp đảo |
| `locations.street_table_area` | tra `street_segment_area` trước theo R4; ambiguous -> None, không lùi khoá gốc |
| `locations.street_catalog_area` | khoá ambiguous -> trả None ngay (không lùi khoá ngắn) |
| `locations.guess_area` nhánh không có hit | đường ambiguous không góp ứng viên; toà nhà thắng (R2) |
| `locations.guess_area` nhánh phường mới nhiều quận | R3 "picked" |
| `parser._stable_area`, `parse_district` | qua cùng hàm |
| `listing_ai._street_district`, `_street_district_evidence`, `_street_district_contradicts`, khối điền quận ~522 (`_street_district`, `_district_for_ward`, `_legacy_unit_district`) | ambiguous: quận AI không viết trong tin bị bỏ, không lấy từ bảng học, không đọc tên đường thành đơn vị cũ |
| Khách: `guess_client_area`, `_strip_street_places`, `client_street_district`, `db/client_rules.client_area` | qua hàm đã sửa; không viết luật riêng |
| Bot hỏi lại: `feat_intake._missing_keyboard_for_fields`, `_missing_keyboard`, xử lý `editval` | nút quận gợi ý (mục 5) |
| Web: `webapp/api_clients_deals.parse_text_api` + API chi tiết tin + form sửa tin v2 | trả và hiện `district_options` (mục 5) |

Không đụng: `webapp/share.py`, `/s/`, `pages-me|offers|schedule|debrief|contacts|kept.js`, `renter_*`.

## 5. Hỏi lại môi giới + nút gợi ý (Khanh 10/11, Q3)
- Đường hỏi giữ nguyên: quận trống -> `missing` chứa `district` -> câu `feat_intake._question_text(pn)["district"]`.
- **Một hàm chung** `listing_rules.district_options(fields)` (dựa trên `locations.street_district_options(
  fields["street"])`; [] khi đã có quận) cấp danh sách cho cả bot và web.
- Bot: `_missing_keyboard_for_fields(listing_id, ["district"])` đọc tin, thêm một nút mỗi quận gợi ý; callback
  `editval:<lid>:district:<mã>:0:s:a:i`, mã = tên quận gập dấu nối gạch dưới (`hai_chau`, `ngu_hanh_son`),
  khớp regex của `feat_listings` (`[a-z0-9_+\-]+`); bấm nút lưu quận như môi giới gõ tay (cập nhật `location`,
  bỏ `district` khỏi `missing_fields`/`guessed_fields`). Gõ tay vẫn chạy như nay (nhánh `field == "district"`).
  Nút tính vào giới hạn 6 nút của `_ask_missing` như các trường khác.
- Web: `parse_text_api("listing", ...)` trả `district_options` (cùng danh sách, cùng thứ tự); API chi tiết tin
  trả cùng khoá khi quận trống; form sửa tin v2 hiện các quận này thành nút chọn nhanh cạnh ô chọn quận (vẫn
  chọn quận khác được). Giao diện theo `docs/research/tma-design-2026-10-17.md` và CLAUDE.md (màu qua token...).

## 6. Bộ dựng (scripts/geo/build_street_segments.py, chạy tay, không chạy lúc vận hành)
1. Tải ranh giới cũ: Overpass `[date:"2025-05-01T00:00:00Z"]`, relation admin_level 6 và 8 trong bbox Đà Nẵng,
   `out geom`; lưu bản thô ngoài repo (mặc định `C:\tmp\geo\old.json`, `--boundaries`). Có sẵn thì không tải lại.
2. Ghép vòng ngoài từng relation; kiểm 7 quận đóng vòng, 0 vòng hở, >= 40 phường/xã trong 7 quận - không đạt
   thì dừng, không ghi tệp.
3. Tải hình học đường: Overpass `[out:json][timeout:600][date:"2025-05-01T00:00:00Z"];
   way(15.90,107.80,16.22,108.35)["highway"]["name"];out geom;` (gửi kèm User-Agent, thiếu thì máy chủ trả 406),
   lưu ngoài repo (mặc định `C:\tmp\geo\ways.json`, `--ways`); có sẵn thì không tải lại. Mẫu 50 m theo mục 2.
   Ray casting tự viết có lọc khung bao trước, không thêm thư viện.
4. Ghi `data/street_segments.json` (sort_keys, ensure_ascii=False) + in tóm tắt: số khoá, số khoá nhiều quận,
   số khoá áp đảo/để trống, danh sách single >= 2 điểm lệch bảng đếm. Chạy hai lần ra tệp giống hệt (trừ
   `generated_at`). Số in ra phải khớp mục 1c (195 / 12 / 183 / 35; 57 khoá trống có 565 tin); lệch thì giải
   thích trong báo cáo.
5. Lệnh: `python scripts/geo/build_street_segments.py --boundaries C:\tmp\geo\old.json --ways C:\tmp\geo\ways.json`.

## 7. Cổng kiểm
- `tests/acceptance/geoseg/` xanh hết (r3 không còn xfail).
- **BẮT BUỘC trước merge (Khanh 10/11 r3)**: người code đếm trên các tin Nhà Tốt của 57 khoá để trống (565 tin,
  cận trên) có bao nhiêu tin THẬT SỰ bị hỏi lại - tức sau `parser.parse_listing` (luật mới) tin vẫn có
  `district` trong `missing`: không ghi phường, quận, toà nhà có quận. Nộp con số, chia theo khoá, kèm 10 ví dụ
  rút gọn trong `.coord/geoseg/asked-count.md`; nêu đường dẫn nguồn tin (đúng nguồn đã sinh
  `street_district_counts.json`) và số tin đọc được. Không có con số này thì không merge.
- Golden: `tests/acceptance/multicity1/test_multicity1.py` (nhóm A) và
  `tests/acceptance/geoseg/test_geoseg_golden.py`. Mọi ca đổi phải có một khoá GEOSEG được phép đổi (ambiguous,
  generic, dominant, hoặc single >= 2 điểm lệch bảng cũ, cùng khoá gốc của chúng) trong chữ; ca đổi không giải
  thích được = 0. Nộp `.coord/geoseg/golden-diff.md`: mỗi ca một dòng (chữ rút gọn, trước -> sau, khoá gây ra),
  đếm theo nhóm "có quận -> trống", "trống -> có quận", "quận A -> quận B". KHÔNG sửa `golden_multicity1.json`
  trước khi Khanh duyệt.
- Test cũ phải đổi (chỉ sửa sau khi Khanh duyệt; ghi trong golden-diff.md), `tests/test_street_shadows_area.py`:
  - dòng 14-16: "Hóa Sơn 2" và "Hóa Sơn 1" chỉ tên đường -> Hải Châu: sẽ TRỐNG (2 quận, không có tin Nhà Tốt).
    Hóa Sơn 7/8/10 (không có trong OSM) và Hóa Sơn 9 (1 quận, 2 điểm, Hải Châu) giữ Hải Châu.
  - dòng 27-33: "đường Hóa Sơn 2" hai cửa = Hải Châu: sẽ TRỐNG (Hóa Sơn 8 giữ).
  - dòng 92-93: `street_table_area("hoa son 2")`, `("hoa son 5")` = Hải Châu: sẽ None (8, 10 giữ).
  - dòng 106-108: `client_street_district("đường Hóa Sơn 2")` = Hải Châu: sẽ None (Hóa Sơn 8 giữ).
  - (r3) dòng 94-96: An Mỹ 3/4/8 trống -> sẽ **Sơn Trà** (2-3 mẫu cùng Sơn Trà, ranh giới thắng).
  - (r3) dòng 101-102: An Xuân 1 trống -> sẽ **Thanh Khê** (3 mẫu).
  - (r3) dòng 89 chú thích "Hóa Sơn 3,4,...,9 all Hải Châu": Hóa Sơn 4 nay 2 quận; dòng 92 chỉ còn Hóa Sơn 8, 10
    (không có trong OSM, đi khoá gốc) giữ Hải Châu.
  - KHÔNG đổi: dòng 36-40 (phường/quận ghi rõ) và các test còn lại.
  - Test khác nhắc Hóa Sơn 1-5, Trần Thị Lý, Hải Phòng, Âu Dương Lân: `grep -rln` và liệt kê.
- Đo trên tin thật: số tin RID (9.960) đổi quận theo ba nhóm; nộp trong golden-diff.md.
- Bot = web: cùng quận, cùng `missing`, cùng danh sách nút gợi ý.

## 8. Câu hỏi đã trả lời (Khanh 10/11) và việc còn mở
- Q1, Q2, Q3: xem mục 0 ý 5-7.
- Đã giải (r3): Mỹ An 7 (6 mẫu) và Mỹ An 5 (3 mẫu) -> Ngũ Hành Sơn.
- Mở: sàn 2 mẫu (~50-100 m) cho một đoạn là cách đọc của người viết đặc tả theo cùng hằng số Q1; minpts 1 cho
  244 / 229 / 757 (mục 1c). Khanh xác nhận hoặc đổi.
- Mở: Hải Phòng sẽ có quận Thanh Khê dù đang nằm trong bảng mâu thuẫn (danh mục cũ ghi Hải Châu); đúng luật
  áp đảo, nêu để Khanh biết.
