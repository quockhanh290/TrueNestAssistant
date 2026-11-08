# MAPFIX1 — bản đồ căn: bỏ vòng "đường" sai chỗ + nút Mở Google Maps tìm theo tên (Khanh quyết 08/11/2026)

Lượt 1 trong hai lượt ("sửa nhanh rồi dựng lại dữ liệu"). Lượt 2 (KHÔNG làm ở đây): lưu điểm từng way,
chọn way gần phường/quận của căn.
Test chấp nhận: `tests/acceptance/mapfix1/test_mapfix1.py` (Opus viết, R21: Codex không sửa).

## Lỗi đã xác minh
- `data/danang_locations.json` giữ MỘT điểm cho mỗi tên đường = trung bình các way OSM cùng tên. Không có tên
  trùng nên `resolve_map_target` luôn rơi vào nhánh "một ứng viên"; nhánh chọn theo phường/quận không chạy.
- "Đường An Dương Vương": 2 way ở Ngũ Hành Sơn (16.0435,108.2374) + 1 way ở Hội An (15.8932,108.2928).
  Trung bình 15.994,108.256 lệch 5,9 km khỏi đường thật; vòng 300 m vẽ ở đó (căn thử id 19). Võ Nguyên Giáp
  (căn thử id 40) lệch 7,7 km.
- Đo Nominatim 08/11 (khoảng cách lớn nhất giữa điểm các way cùng tên): An Dương Vương 17 729 m, Võ Nguyên
  Giáp 82 318 m, Hà Bổng 6 929 m, Phan Đăng Lưu 2 332 m, Hải Phòng 1 977 m, Nguyễn Văn Thoại 1 083 m,
  Doãn Khuê 690 m, Lê Quang Đạo 610 m. Catalog: 3 682 đường, 1 239 có ≥ 2 way (7 436 way).
- `google_maps_url` (map_geo.py) chỉ gửi `query=lat,lon` → Google mở một chấm, không ra tên đường.
- Thêm (đo khi viết test, CHƯA sửa ở lượt này): so khớp tên bỏ dấu nên "Doãn Khuê" và "Đoàn Khuê" (hai đường
  khác nhau, cách ~1,9 km) cùng khoá `doan khue`; có phường thì có thể chọn nhầm đường kia. Ghi cho lượt 2.

## Thiết kế

### (b) Không vẽ vòng mức đường cho tên đường tản rộng
1. Dữ liệu mới `data/street_spread.json`, đăng ký trong `cities.py` khoá `"street_spread"`
   (`cities.catalog_path("street_spread")`). Dạng:
   `{"generated_at": "<UTC ISO>", "source": "...", "entries": {"<tên mục catalog>": {"spread_m": float|null, "ways": int, "found": int}}}`.
   Chỉ chứa đường có ≥ 2 osm_ids. `found` = số way Nominatim trả về; `found < 2` → `spread_m = null`.
2. Script `scripts/build_street_spread.py`:
   - `build(streets, *, fetch, sleep=time.sleep, batch_size=50, pause_s=1.0, now=None) -> dict` — gom mọi
     osm_id của đường ≥ 2 way, chia lô ≤ 50 (giới hạn của /lookup), gọi `sleep(pause_s)` GIỮA các lô (không
     trước lô đầu, không sau lô cuối), lô lỗi thì bỏ qua lô đó (đường liên quan thành `null`), không dừng cả lượt.
   - spread = khoảng cách lớn nhất giữa các cặp điểm way (haversine, mét, làm tròn 0,1).
   - `nominatim_fetch(ids)`: `urllib.request.urlopen` tới `https://nominatim.openstreetmap.org/lookup?format=json&osm_ids=W1,W2`,
     User-Agent chung có chữ "TrueNest", KHÔNG email cá nhân, timeout ≤ 60 s.
   - `write_spread(result, path)`: UTF-8, `ensure_ascii=False`, ghi đè. `main()` mặc định ghi vào
     `cities.catalog_path("street_spread")`, pause thực tế ≥ 1 s (chính sách Nominatim 1 yêu cầu/giây).
   - Chạy lại được; mỗi lần chạy ghi mốc `generated_at` mới.
   - Lane PHẢI chạy script thật và commit `data/street_spread.json` (test D1 kiểm). 149 lô, vài phút.
3. `map_geo`:
   - `STREET_SPREAD_MAX_M = 1000` (xem Q1). `load_street_spread()` (đệm `_SPREAD`) = `entries` của tệp; tệp
     thiếu → `{}`. KHÔNG thêm khoá vào `load_catalog()`: test multicity1 `test_every_catalogue_reads_the_same`
     băm dict đó (đo trên bản tham chiếu: thêm khoá làm test này đỏ). `resolve_map_target` dùng
     `catalog["street_spread"]` nếu catalog truyền vào có khoá đó, không thì `load_street_spread()`.
   - Đường được chọn (sau logic chọn ứng viên hiện có, giữ nguyên) là "tản" khi: có ≥ 2 osm_ids VÀ
     (không có bản ghi, hoặc `spread_m` null [Q2], hoặc `spread_m > STREET_SPREAD_MAX_M`). Đúng bằng ngưỡng = gọn.
     Đường 0–1 way luôn gọn (không cần đo).
   - Đường tản → không trả mức street; rơi xuống mức phường như luật cũ (có phường + phường có toạ độ → vòng
     1000 m ở điểm phường); không có phường → `None`.
   - Mức toà nhà không đổi.
   - `map_hint`: khi không có vòng vì đường tản và chưa có phường → `{"kind": "add_ward", "field": "ward",
     "points": <max của dòng chất lượng field "ward", 0 nếu không có>, "text": "...phường..."}`. Căn hộ chưa có
     tên toà vẫn hỏi toà nhà trước (luật B12 giữ nguyên). Mini app đã hiện `map_hint.text` (không đổi giao diện).

### (a) Nút "Mở Google Maps" tìm theo tên
4. `map_geo.maps_search_url(parsed, target, *, city=None) -> str`:
   - Mức building và có `building_name` → chữ tìm = `<tên toà>, <thành phố>`.
   - Ngược lại, có tên đường (sau khi bỏ số nhà/kiệt) → `<tên đường>, <phường nếu có>, <quận nếu có>, <thành phố>`
     (bỏ phần trùng chữ). Tên đường = tên mục catalog khớp (đúng dấu, kể cả khi môi giới gõ không dấu);
     không khớp catalog thì dùng chữ môi giới gõ, bỏ các từ đầu có chữ số.
   - KHÔNG BAO GIỜ đưa số nhà/kiệt vào (trang /s/ công khai, bản đồ cố ý "gần đúng").
   - Không có tên đường lẫn toà nhà ở mức building → `google_maps_url(target)` toạ độ như cũ.
   - Thành phố: `city` tham số, không thì `parsed["city"]`, qua `cities.clean_city` (mặc định danang), lấy
     `name_vi` ("Đà Nẵng"). Một link cho mọi ngôn ngữ trang.
   - URL: `https://www.google.com/maps/search/?api=1&query=<urlencode UTF-8>` (dạng Maps URLs chính thức).
5. `map_service._payload`: `maps_url = map_geo.maps_search_url(parsed, target, city=parsed.get("city"))`.
   `google_maps_url(target)` giữ nguyên chữ ký và kết quả (test b12map a12 dùng).

### Chỗ dựng link Maps (đã tìm toàn repo, trừ tests/.coord)
- `map_geo.py:145` `google_maps_url` — nguồn duy nhất của link.
- `map_service.py:24` gắn `maps_url` vào payload → dùng chung cho:
  - `webapp/api.py:215` chi tiết căn (mini app; `webapp/static/v2/pages-listings.js:478` chỉ đọc `d.map.maps_url`).
  - `webapp/share.py:296` + `:611` trang /s/ (chỉ in `public_map["maps_url"]`).
- Bot / bài đăng (`share_text.py` "open_maps", feat_*): không tự dựng link Google Maps.
- Vì /s/ chỉ đọc `maps_url` từ map_service, sửa ở map_service tự áp cho /s/. Lane này KHÔNG sửa
  `webapp/share.py` hay route /s/ (phiên khác đang làm) — **chuyển cho phiên /s/**: biết rằng `maps_url` giờ
  là link tìm theo tên; không cần đổi code bên đó.

### Test cũ phải sửa theo quyết định này
- `tests/acceptance/gmap/test_gmap.py::test_b1` dòng `maps_url == ...query=16.055,108.242` → đổi thành link tìm
  theo tên (vòng 0 này sửa luôn, ghi lý do trong tệp).
- Dữ liệu thật làm hai test cũ dùng catalog thật đổi kết quả (đã sửa trong commit vòng 0, có chú thích MAPFIX1):
  - `gmap` STREET đổi từ "45 Nguyễn Văn Thoại" (1 083 m, mất vòng đường) sang "45 Lê Quang Đạo" (610 m, 16.049,108.246).
  - `b12map::test_a14_single_street...` đổi sang Lê Quang Đạo; `test_a14_duplicate...` (Lê Duẩn 62 km) giờ
    mong mức phường khi có phường, `None` khi chỉ có quận. Logic chọn bản trùng theo phường vẫn được test a6/a7
    (catalog giả) giữ.
- Nếu Khanh đổi ngưỡng (Q1), chỉ sửa `DECIDED_MAX_M` trong test mapfix1; ở 3 km Nguyễn Văn Thoại lại có vòng,
  test cũ vẫn xanh vì đã chuyển sang Lê Quang Đạo.

## Đo bản tham chiếu (cây tạm, đã xoá)
- Script chạy thật 08/11 15:57 UTC: 1 239/1 239 đường nhiều way đo được (0 null), 149 lô, nghỉ 1,1 s giữa lô (vài phút).
- Số đường "tản" theo ngưỡng: > 1 km: 475 · > 2 km: 425 · > 3 km: 404 · > 5 km: 379.
  → 379 tên đường trùng với đường ở nơi khác (> 5 km, do catalog phủ cả vùng sáp nhập); chỉ 71 đường nằm ở
  khoảng 1–3 km (đường dài thật như Hải Phòng 1 977 m, Nguyễn Văn Thoại 1 083 m).
- Đường lớn mất vòng mức đường ở lượt 1 bất kể ngưỡng: Lê Duẩn 62,7 km, Trần Phú 62,9 km, Bạch Đằng 29,2 km,
  Nguyễn Văn Linh 80,5 km, Võ Nguyên Giáp 82,3 km. Căn trên các đường này: có phường → vòng phường 1 km;
  không phường → không bản đồ + gợi ý thêm phường. Lượt 2 trả lại vòng đường cho chúng.
- Kết quả test: mapfix1 27/27 + b12map + gmap = 74/74 xanh trên bản tham chiếu có dữ liệu thật.
- multicity1 trên main dc25b5d đã đỏ sẵn 2 test (`test_text_readers_unchanged_on_frozen_inputs`,
  `test_rentindanang_posts_read_the_same`) — không thuộc lượt này. Lane không được làm đỏ thêm test nào.

## Không làm ở lượt này
- Lượt 2: điểm từng way + chọn way gần phường/quận; sửa va chạm bỏ dấu (Doãn/Đoàn Khuê).
- Không đổi giao diện mini app, không đụng `webapp/static`, `webapp/share.py`, route /s/.

## Cần Khanh quyết
- **Q1 — ngưỡng tản.** (A) 1 km như đã nói [test đang theo]: an toàn nhất, nhưng thêm 71 đường dài thật
  (Hải Phòng, Nguyễn Văn Thoại…) mất vòng đường tới lượt 2. (B) 3 km: giữ vòng cho 71 đường đó, đổi lại vòng
  300 m có thể lệch tới ~1–1,5 km so với căn (điểm trung bình của đường dài). Đề xuất: (A), vì lượt 2 sẽ trả
  vòng đúng chỗ; vòng sai chỗ tệ hơn không có vòng.
- **Q2 — đường nhiều way chưa đo được** (tệp thiếu, lô lỗi). (A) coi là tản → vòng phường/không vòng [test
  đang theo]; (B) coi là gọn → giữ vòng đường như cũ. Đề xuất (A): lần đo thật 0/1 239 null, nên (A) gần như
  không mất gì, còn (B) có thể vẽ lại đúng lỗi Hội An khi tệp hỏng.
- **Q3 — ưu tiên lượt 2.** Lượt 1 làm mất vòng mức đường của hầu hết đường lớn (Lê Duẩn, Trần Phú, Bạch Đằng,
  Nguyễn Văn Linh, Võ Nguyên Giáp). (A) làm lượt 2 ngay sau MAPFIX1; (B) để sau, chấp nhận vòng phường 1 km.

## Quyết định Khanh 08/11/2026 (chốt)
- Q1: ngưỡng tản 1 km (A). Q2: đường nhiều way chưa đo được coi là tản (A). Q3: làm lượt 2 ngay sau MAPFIX1 (lượt khác).
