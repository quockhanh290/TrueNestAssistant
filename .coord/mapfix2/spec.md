# MAPFIX2 — bản đồ căn: chọn đúng đoạn đường theo phường/quận + tách tên chỉ khác dấu (lượt 2, Khanh quyết 08/11/2026)

Lượt 2 của "sửa nhanh rồi dựng lại dữ liệu" (lượt 1 = MAPFIX1, `.coord/mapfix1/spec.md`, đã merge).
Test chấp nhận: `tests/acceptance/mapfix2/test_mapfix2.py` (Opus viết, R21: lane không sửa).
Nhánh `mapfix2` từ main 16dfdec, cây `D:\TrueNest\TrueNestMAP`.

## 1. Hiện trạng (đo 08/11 trên main 16dfdec, chỉ đọc)

- Catalog `data/danang_locations.json`: 3 682 tên đường, mỗi tên MỘT điểm (trung bình các way OSM cùng tên),
  0 tên trùng nguyên văn. **1 239 tên có ≥ 2 way** (7 436 way).
- MAPFIX1: tên có các way cách nhau > 1 km (475 tên) thì không vẽ vòng đường; có phường → vòng phường 1 km,
  không phường → không bản đồ + gợi ý thêm phường. Chỉ có quận → không bản đồ.
- Đo lại điểm từng way bằng Nominatim `/lookup` (cùng cách `scripts/build_street_spread.py`, ghi ra thư mục
  nháp, KHÔNG ghi `data/`): 7 433/7 436 way trả điểm, 0 lô lỗi, 149 lô. 1 237/1 239 tên định vị đủ mọi way.
- Gom cụm (way nối nhau khi điểm cách ≤ 1 km, nối chuỗi), trên 475 tên "tản":
  1 558 cụm; 308 tên mọi cụm đều gọn (≤ 1 km); 167 tên có ít nhất một cụm dài > 1 km; 60 tên chỉ một cụm
  (một con đường dài thật, ví dụ Hải Phòng 1 977 m, Nguyễn Văn Thoại 1 083 m).
  Ngưỡng nối 500 m: 2 067 cụm, 83 tên có cụm dài; 2 km: 1 219 cụm, 212 tên có cụm dài.
- Thử luật mới trên dữ liệu thật (điểm phường lấy từ catalog):
  - An Dương Vương: 2 cụm — Đà Nẵng (16.0436,108.2375, dài 20 m) và Hội An (15.8932,108.2928).
    Quận Sơn Trà (phường An Hải, Sơn Trà) → cụm Đà Nẵng, cách 2,95 km. Phường Ngũ Hành Sơn → cụm Đà Nẵng 4,0 km.
    Phường Hội An Tây → cụm Hội An 1,99 km. Không còn điểm trung bình 15.994,108.256 lệch 5,9 km.
  - Lê Duẩn: cụm Đà Nẵng dài 1 953 m; phường Hòa Cường → way 624451501 (16.0663,108.2068) cách điểm phường
    2,97 km; quận Hải Châu → way 610420095 (16.0708,108.2163) cách 1,36 km.
  - Bạch Đằng (cụm dài 4,4 km), Nguyễn Văn Linh (2,2 km), Võ Nguyên Giáp (6,2 km), Hải Phòng (2,0 km): cụm
    gần nhất đều dài → luật Q3 quyết chúng có vòng đường hay không. Trần Phú quận Hải Châu: 7 cụm, cụm gần
    nhất gọn, cách 469 m.
  - Mọi cặp (tên tản, quận cũ) có cụm trong 6 km: 1 923 cặp; 1 406 rơi vào cụm gọn, **517 (27%) rơi vào cụm dài**.
- Tên chỉ khác dấu (khoá bỏ dấu trùng, tên có dấu khác): **14 cặp**, 28 mục catalog, đều là đường thường
  (không phải kiệt). Danh sách: Doãn/Đoàn Khuê (1,98 km), Hỏa/Hóa Sơn 1–5 (2,7–5,3 km), Huyen Tran Cong Chua
  (OSM thiếu dấu)/Huyền Trân Công Chúa (3,0 km), Lê Đình Thám/Thâm (14 km), Nguyên/Nguyễn Bá Phát (6,9 km),
  Nguyễn Nghiễm/Nghiêm (10,9 km), Nguyễn Nho Tuý/Túy (8,8 km, chỉ khác vị trí dấu), Nguyễn Thành Hãn/Hân
  (61 km), Phan Thành Tái/Tài (45 km), Thành/Thanh Vinh 5 (14 km).
  Hiện `_pick_street` gom cả hai vào ứng viên; không phường mà hai mục cách ≤ 3 km thì lấy mục đầu → gõ
  "Đoàn Khuê" ra vòng ở Doãn Khuê (đã thấy trong test, đỏ).
- Ngoài map_geo (KHÔNG sửa ở lượt này, ghi để quyết riêng): `locations.find_street_in_text` trả MỘT tên cho
  mỗi khoá bỏ dấu (`street_by_norm["doan khue"] = "Đường Doãn Khuê"`), nên bài dán có "Đoàn Khuê" bị đọc thành
  Doãn Khuê; `search_streets` (ô chọn đường của bot) bỏ trùng theo khoá nên chỉ gợi ý được một trong hai.
  Sửa ở đó làm đổi băm `text_outputs` của multicity1 → xem Q5.

## 2. Luật

### 2.1 Chọn mục catalog theo tên (sửa `_pick_street`, dùng chung cho vòng và link Maps)
1. Khoá có dấu: như `_street_key` (bỏ từ đầu có chữ số, bỏ "đường/duong/street/st") nhưng GIỮ dấu, chữ
   thường, NFC; dấu thanh (sắc, huyền, hỏi, ngã, nặng) tách khỏi vị trí đặt trong âm tiết (Tuý = Túy, Hoà = Hòa).
   Dấu mũ/trăng/móc và đ giữ nguyên (Doãn ≠ Đoàn).
2. Môi giới gõ CÓ dấu (có ít nhất một dấu hoặc chữ đ): ứng viên = mục có tên/alias trùng khoá có dấu. Nếu
   không mục nào trùng (gõ sai dấu, ví dụ "Doàn Khuê") → quay về so bỏ dấu như cũ.
3. Gõ KHÔNG dấu: so bỏ dấu như cũ. Nhiều mục khác tên có dấu cùng khoá → cần phường/quận để chọn (mục gần nhất,
   ≤ 6 km như luật cũ); không có phường/quận → **không chọn** (Q4) → không vòng đường; `map_hint` trả
   `add_ward` như đường tản; link Maps dùng chữ môi giới gõ.
4. Phường không đè được tên có dấu khớp đúng (gõ "Đoàn Khuê", phường Hòa Hải sát Doãn Khuê → vẫn Đoàn Khuê).
5. Mục catalog tên không dấu (lỗi OSM như "Huyen Tran Cong Chua") chỉ khớp khi gõ không dấu hoặc rơi về luật 2b.

### 2.2 Chọn đoạn đường theo phường/quận (sửa `resolve_map_target`)
Áp cho đường đã chọn ở 2.1 mà MAPFIX1 coi là "tản" (≥ 2 way và spread > 1 km hoặc chưa đo).
1. Điểm tham chiếu: có phường → điểm phường đó trong `admin_units`; chỉ có quận → điểm mọi phường mới thuộc quận
   cũ đó (`ward_districts`). Cách lấy giống nhánh chọn bản trùng hiện có.
2. Không có điểm tham chiếu → giữ luật MAPFIX1 (vòng phường nếu có, không thì `None` + gợi ý thêm phường).
3. Bản ghi không có `clusters`, hoặc `found < ways` (thiếu điểm way) → giữ luật MAPFIX1. Đường gọn (spread ≤ 1 km)
   → giữ vòng ở điểm catalog như MAPFIX1, không dùng cụm.
4. Khoảng cách của một cụm = nhỏ nhất giữa mọi điểm way của cụm và mọi điểm tham chiếu. Lấy cụm gần nhất.
5. Cụm gần nhất xa hơn `CLUSTER_PICK_MAX_M = 6000` m → luật MAPFIX1 (Q2).
6. Cụm gần nhất gọn (`span_m ≤ STREET_SPREAD_MAX_M` = 1 000, bằng ngưỡng là gọn) → vòng đường 300 m ở điểm
   trung bình của cụm.
7. Cụm gần nhất dài (> 1 000 m) → **vòng đường 300 m ở điểm của way gần điểm tham chiếu nhất trong cụm đó** (Q3).
   Không nhảy sang cụm gọn xa hơn.
8. Mức toà nhà, `guessed_fields` có phường/quận → không đổi.
9. `map_hint`: có vòng thì không gợi ý (nhánh đầu hàm đã lo). Không phường/quận + đường tản hoặc tên mơ hồ
   (2.1.3) → `add_ward` như MAPFIX1.
10. `maps_search_url`: dùng tên mục chọn ở 2.1 (đúng dấu) + phường + quận + thành phố, như MAPFIX1.

### 2.3 Giữ `load_catalog()` (multicity1)
Không thêm khoá vào `load_catalog()`; cụm đi qua `load_street_spread()` / `catalog["street_spread"]` như MAPFIX1.
Băm `map_geo.load_catalog` khớp `golden_multicity1.json` (test d1 đã xanh, phải giữ xanh). **Giữ được.**
Không sửa `locations.py` ở lượt này → băm `text_outputs` multicity1 không đổi.

## 3. Định dạng dữ liệu mới — mở rộng `data/street_spread.json` (không thêm tệp)
Mỗi bản ghi giữ `spread_m`, `ways`, `found` (MAPFIX1) và THÊM:
```
"points":   {"way/303448716": [16.04353, 108.23739], ...}      mọi way Nominatim trả về
"clusters": [{"lat": 16.04356, "lon": 108.23748, "span_m": 18.6,
              "osm_ids": ["way/303448716", "way/303448717"]}, ...]
```
- Cụm = nối chuỗi: hai way cùng cụm khi có dãy way nối nhau, mỗi bước điểm cách ≤ `CLUSTER_LINK_M = 1000` m
  (hằng trong script, Q1). `lat/lon` = trung bình điểm các way trong cụm; `span_m` = khoảng cách lớn nhất giữa
  hai way trong cụm (haversine, 0,1 m; một way → 0).
- Chỉ đường ≥ 2 way (như MAPFIX1). Lô lỗi → bản ghi không có điểm/cụm của các way đó. Way thiếu → không có
  trong `points`/`clusters`, `found` < `ways`.
- Chạy lại cho kết quả giống hệt (thứ tự cụm cố định). Ước lượng thêm ~0,5 MB vào tệp 113 KB.
- Lane PHẢI chạy script thật (149 lô, ~3 phút, nghỉ ≥ 1 s giữa lô) và commit tệp (test e1–e5 đọc tệp thật).
- Bản ghi kiểu MAPFIX1 (không có `clusters`) vẫn đọc được: luật MAPFIX1 (test MAPFIX1 dùng bảng giả kiểu cũ).

## 4. Tệp dự kiến sửa
- `scripts/build_street_spread.py`: `CLUSTER_LINK_M`, `build()` thêm `points` + `clusters`.
- `map_geo.py`: `CLUSTER_PICK_MAX_M`, khoá có dấu, `_pick_street`, nhánh chọn cụm trong `resolve_map_target`,
  `map_hint` cho tên mơ hồ.
- `data/street_spread.json`: dựng lại bằng script.
- KHÔNG sửa: `map_service.py` (đã gọi `maps_search_url`), `locations.py`, `cities.py`, `webapp/`, test.
- Test cũ đã nới trong vòng 0 này (ghi chú MAPFIX2 trong tệp):
  - `mapfix1::test_c4` dòng cuối, `mapfix1::test_d2`: An Dương Vương có phường/quận giờ có thể ra vòng đường
    Đà Nẵng; giữ ý "không bao giờ ở điểm trung bình Hội An", "không khu vực → không bản đồ".
  - `b12map::test_a14_duplicate…` (Lê Duẩn): có phường/quận → vòng trong khu Đà Nẵng (đường hoặc phường);
    không khu vực → `None`. Đang đỏ ở nhánh "chỉ quận Hải Châu" (hiện ra `None`) — đúng lý do.

## 5. Test chấp nhận (`tests/acceptance/mapfix2/test_mapfix2.py`) — 39 ca, trên code hiện tại 30 đỏ, 9 xanh
- A (catalog dựng trong test): chọn cụm theo phường (a1), theo quận (a2), không khu vực giữ MAPFIX1 (a3), cụm
  quá 6 km (a4), biên 6 km (a5), cụm gọn → điểm trung bình (a6), cụm dài → way gần nhất (a6b), thiếu way /
  bản ghi cũ (a7), đường gọn giữ điểm catalog (a8), vùng đoán (a9).
- B: gõ có dấu (b1), phường không đè tên (b2), vị trí dấu thanh (b3), gõ không dấu mơ hồ (b4), gõ sai dấu (b5),
  mục OSM không dấu (b6), link Maps đúng dấu (b7).
- C: script ghi điểm + cụm (c1), nối chuỗi và biên 1 km (c2), lô lỗi/way thiếu (c3), chạy lại + đọc tệp (c4).
- D: `load_catalog()` giữ khoá và băm multicity1 (d1).
- E (dữ liệu thật, đỏ tới khi lane dựng lại tệp): e1 tệp có cụm; e2 An Dương Vương + Sơn Trà/Ngũ Hành Sơn/An Hải
  → đoạn Đà Nẵng; e3 Hội An Tây → đoạn Hội An, không khu vực → `None`; e4 Doãn/Đoàn Khuê tách; e5 Lê Duẩn +
  Hòa Cường → way 624451501.
- Xanh sẵn (giữ xanh): a3, a4, a7, a8, a9, b1 (Doãn), b3, b5, d1.
- Đỏ đúng lý do: thiếu `CLUSTER_PICK_MAX_M` / `CLUSTER_LINK_M` / `points`; tản + phường ra vòng phường thay vì
  vòng đường; chỉ quận ra `None`; "Đoàn Khuê" ra điểm Doãn Khuê; "Doan Khue" không khu vực vẫn đoán.

## 6. Cần Khanh quyết (mặc định in đậm, test đang theo mặc định; đổi thì chỉ sửa hằng đầu tệp test)
- **Q1 — ngưỡng nối cụm: (A) 1 km**, bằng ngưỡng tản MAPFIX1 [test]. (B) 500 m: cụm nhỏ hơn, ít cụm dài (83 tên
  thay vì 167). (C) 2 km: ít cụm hơn, nhiều cụm dài (212 tên).
- **Q2 — cụm gần nhất phải cách điểm phường ≤ (A) 6 km**, bằng luật chọn bản trùng hiện có [test]. (B) 3 km:
  An Dương Vương + phường Ngũ Hành Sơn (4,0 km) sẽ mất vòng đường.
- **Q3 — cụm gần nhất là đoạn dài > 1 km (517/1 923 cặp tên–quận = 27%; Lê Duẩn, Bạch Đằng, Nguyễn Văn Linh,
  Võ Nguyên Giáp, Hải Phòng): (B) vòng 300 m ở way gần điểm phường nhất** [test] — đúng ý "chọn đoạn gần
  phường/quận của căn nhất", trả vòng đường cho đường lớn như MAPFIX1 hứa. Rủi ro: điểm phường là trụ sở
  phường, căn có thể ở đầu kia đường (Lê Duẩn + Hòa Cường: way chọn cách trụ sở 2,97 km). (A) vòng phường 1 km
  như MAPFIX1 — an toàn, nhưng đường lớn vẫn không có vòng đường.
- **Q4 — gõ không dấu mà tên mơ hồ ("Doan Khue"), không phường/quận: (A) không vòng + gợi ý thêm phường** [test].
  (B) vẫn chọn mục đầu như cũ (có thể sai đường 2 km).
- **Q5 — va chạm dấu ở trình đọc bài (`locations.find_street_in_text`, ô chọn đường `search_streets`): (A) lượt
  riêng sau MAPFIX2**, kèm cập nhật băm multicity1 có lý do. (B) gộp vào MAPFIX2 — phải đổi băm vàng multicity1.

## 7. Quyết định Khanh 08/11/2026
Khanh chọn đúng các mặc định in đậm: Q1 nối cụm 1 km (A); Q2 cụm gần nhất cách điểm phường <= 6 km (A);
Q3 cụm dài > 1 km thì vòng 300 m ở way gần điểm phường nhất (B); Q4 gõ không dấu trùng nhiều đường, không
phường/quận thì không vẽ và gợi ý thêm phường (A); Q5 va chạm dấu ở trình đọc bài / ô chọn đường để lượt riêng
sau MAPFIX2 (A) — lượt này KHÔNG sửa `locations.py`, parser, `feat_intake`.
