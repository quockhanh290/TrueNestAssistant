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
5. (Khanh 10/11, Q2) **Giữ quận khi dữ liệu áp đảo**: đường >= 2 quận mà bảng đếm Nhà Tốt có >= 10 tin
   và >= 90% cùng một quận (quận đó phải là một đoạn của đường) -> giữ quận đó. Chỉ để trống + hỏi lại khi
   không áp đảo (như Hóa Sơn 1-5). Hằng số: `STREET_SEGMENT_KEEP_MIN_LISTINGS = 10`,
   `STREET_SEGMENT_KEEP_MIN_SHARE = 0.9` (trong `locations.py`). Tên chung ("Số N"...) không bao giờ áp đảo.
6. (Khanh 10/11, Q1) **Ranh giới thắng khi >= 2 điểm đo cùng một quận**: đường một quận có >= 2 điểm đo
   (`STREET_GEO_MIN_POINTS = 2`) -> quận theo ranh giới, thắng bảng đếm/bảng cũ. Đường chỉ 1 điểm đo ->
   giữ nguyên luật hôm nay (bảng đếm, HOASON2...), kể cả khi lệch ranh giới. Mỹ An 7 và Mỹ An 5 chỉ có
   **1 điểm đo** -> vẫn như hôm nay (trống); không nới luật, đã báo Khanh.
7. (Khanh 10/11, Q3) **Gợi ý nút khi hỏi lại**: hỏi quận cho đường >= 2 quận thì bot và web hiện sẵn nút các
   quận của đường (Hóa Sơn 2 -> Hải Châu / Ngũ Hành Sơn) kèm lối gõ tay; một hàm chung cấp danh sách (mục 5).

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

### 1b. Đo lại theo luật Khanh 10/11 (`measure-2026-11-10-r2.txt`, cùng nguồn)
Chú ý: các ý ở mục 1 về "39 khoá ranh giới thắng" và Mỹ An 7 đã được thay bằng số đo dưới đây.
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
- Đường nhiều quận: mỗi đoạn là một way OSM riêng, nên một điểm mỗi quận là đủ để tính nhiều quận
  (Hóa Sơn 1: 1 + 1 điểm). Ngưỡng 2 điểm chỉ áp dụng cho câu hỏi "ranh giới thắng bảng đếm".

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
                  "segments": [{"district": "Hải Châu", "wards": ["Hòa Cường Nam"], "points": 1},
                               {"district": "Ngũ Hành Sơn", "wards": ["Hòa Hải"], "points": 2}]},
    "my an 7":   {"names": ["Đường Mỹ An 7"],
                  "segments": [{"district": "Ngũ Hành Sơn", "wards": ["Mỹ An"], "points": 1}]},
    "so 3":      {"names": ["Đường Số 3"], "generic": true, "segments": ["..."]}
  }
}
```
- Khoá = `locations._strip_road_prefix(locations._norm(name))` (cùng khoá với `street_district_counts`).
- `district` là tên trong `locations.OLD_DISTRICTS`; `wards` là tên phường/xã CŨ không có chữ "Phường"/"Xã".
  Mỗi quận một đoạn (gộp mọi way cùng quận); `segments` xếp theo tên quận.
- `points` = số điểm đo trong quận đó = số way OSM (mỗi way một điểm: `street_spread.json[...]["points"]`;
  đường không có trong spread dùng `lat/lon` của mục danh mục, tính 1 điểm). Không dùng điểm trung bình của
  danh mục cho đường nhiều way. Không thay bằng hình học đầy đủ trong lượt này (ngưỡng Q1 đếm theo điểm này).
- Điểm nằm ngoài 7 quận cũ bị bỏ. Đường không còn điểm nào thì không có mục.
- `generic: true` cho tên đánh số chung: khoá khớp `^(so|khu|lo|duong so)\s*[a-z]?\d+[a-z]?$` hoặc
  `^[a-z]{0,2}-?\d+[a-z]?$` (`10b`, `ac-03`). Tên chung luôn coi như nhiều đoạn, không bao giờ áp đảo.
- Tên trùng khoá khi bỏ dấu (Doãn Khuê / Đoàn Khuê): `names` giữ mọi tên; nếu tách được đoạn theo tên có dấu
  thì thêm `by_name`. Tin viết có dấu khớp đúng một tên -> đoạn của tên đó; không dấu -> hợp các đoạn.

## 3. Luật (một hàm chung trong `locations.py`)
Hằng số có tên: `STREET_SEGMENT_KEEP_MIN_LISTINGS = 10`, `STREET_SEGMENT_KEEP_MIN_SHARE = 0.9`,
`STREET_GEO_MIN_POINTS = 2`. Hàm mới, tên cố định (test gọi đúng tên):
- `street_segments(street_key, city=DEFAULT_CITY) -> list[dict] | None` - đọc bảng; None khi đường không có.
  Mọi chỗ khác đọc bảng qua hàm này, gọi qua tên module để test thay được.
- `street_segment_area(street_key, text="", city=DEFAULT_CITY) -> dict | None` - trả
  `{"district": X|None, "ward": None, "status": ..., "districts": [các quận của đoạn]}`, status một trong:
  `single` (1 quận, >= 2 điểm -> quận ranh giới), `table` (1 quận, 1 điểm -> kết quả luật hôm nay, có thể
  None), `dominant` (>= 2 quận, áp đảo theo mục 0 ý 5), `picked` (R3), `ambiguous` (>= 2 quận hoặc generic,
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
  - 1 quận, 1 điểm -> luật hôm nay nguyên vẹn (Mỹ An 7, Hà Huy Giáp, An Mỹ N giữ như cũ).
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
3. Điểm đo theo mục 2 (mỗi way một điểm). Ray casting tự viết, không thêm thư viện.
4. Ghi `data/street_segments.json` (sort_keys, ensure_ascii=False) + in tóm tắt: số khoá, số khoá nhiều quận,
   số khoá áp đảo/để trống, danh sách single >= 2 điểm lệch bảng đếm. Chạy hai lần ra tệp giống hệt (trừ
   `generated_at`). Số in ra phải khớp mục 1b (153 / 8 / 145 / 13); lệch thì giải thích trong báo cáo.
5. Lệnh: `python scripts/geo/build_street_segments.py --boundaries C:\tmp\geo\old.json`.

## 7. Cổng kiểm
- `tests/acceptance/geoseg/` xanh hết, trừ ca xfail strict Mỹ An (phải còn xfail).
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
  - KHÔNG đổi: dòng 94-96 (An Mỹ 3/4/8 trống) và 101-102 (An Xuân 1 trống) - chỉ 1 điểm đo nên giữ luật hôm
    nay; dòng 36-40 (phường/quận ghi rõ) và các test còn lại giữ nguyên.
  - Test khác nhắc Hóa Sơn 1-5, Trần Thị Lý, Hải Phòng, Âu Dương Lân: `grep -rln` và liệt kê.
- Đo trên tin thật: số tin RID (9.960) đổi quận theo ba nhóm; nộp trong golden-diff.md.
- Bot = web: cùng quận, cùng `missing`, cùng danh sách nút gợi ý.

## 8. Câu hỏi đã trả lời (Khanh 10/11) và việc còn mở
- Q1, Q2, Q3: xem mục 0 ý 5-7.
- Mở: Mỹ An 7 / Mỹ An 5 chỉ có 1 điểm đo nên vẫn trống như hôm nay (5 tin Nhà Tốt ghi Sơn Trà vẫn chặn khoá
  gốc "my an"). Muốn sửa cần thêm điểm đo (tải hình học đầy đủ của way) - lượt khác, Khanh quyết.
- Mở: Hải Phòng sẽ có quận Thanh Khê dù đang nằm trong bảng mâu thuẫn (danh mục cũ ghi Hải Châu); đúng luật
  áp đảo, nêu để Khanh biết.
