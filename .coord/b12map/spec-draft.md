# B12 Bản đồ khoanh vùng căn — NHÁP đặc tả (chưa duyệt)

## 1. Mục tiêu
Môi giới/khách thấy ảnh bản đồ tĩnh có vòng khoanh vùng gần đúng của căn, thay cho việc môi giới tự chụp map gửi khách. Ảnh tự lưu, nền OSM, ghi nguồn, không nhúng bản đồ ngoài (CLAUDE.md luật 15). Quyết định gốc: memory project-map-decisions-19-10 (xếp cuối hàng chờ).

## 2. Dữ liệu vào (đo 29/10, main 916933d)
- tg_listings KHÔNG có cột toạ độ (db/core.py:35-48; vị trí nằm trong cột JSON `parsed`).
- Trường vị trí trong parsed: district, ward, building_name, street (schema.py:14,15,34,42). Chưa có lat/lon.
- data/danang_locations.json (không có đa giác/bbox, chỉ điểm lat/lon):
  - admin_units 94, có toạ độ 32 (23/23 phường nội thành; 9/61 xã; 52 không); đặc khu 1 không có.
  - streets 3682/3682 có toạ độ (một điểm trên đường, không phải tâm cả đường); alleys 2237/2237; neighborhoods 210/210.
  - projects_buildings 952, có toạ độ 902 (50 không).
- Ghép tên: data/building_catalog.json 57 toà (không có toạ độ riêng), tên khớp projects_buildings 57/57 nhưng chỉ 7 có toạ độ; buildings.json 310 toà, 140 khớp có toạ độ (45%). Toạ độ toà ghép được còn thấp.
- Chưa đo (cố ý không mở DB thật): tỉ lệ căn thật có building_name/street ghép được. Cần đo trên bản sao DB hoặc 10 căn test/rid.
- Cảnh báo: toạ độ đường là 1 điểm, vòng 300m quanh điểm đó có thể lệch xa số nhà thật trên đường dài; tên đường trùng giữa các quận (street_district_conflicts.json) cần chọn theo quận/phường của căn.

## 3. Luật chọn vòng (đề xuất theo quyết định 19/10)
1. building_name khớp danh mục có toạ độ -> vòng ~200 m (chỉ khớp đúng, không khớp mờ).
2. Không có -> street khớp (ưu tiên đường nằm trong ward/district của căn) -> vòng ~300 m quanh điểm đường.
3. Không có -> tâm phường (23 phường có), vòng lớn ~1000 m.
4. Chỉ có quận cũ/xã không toạ độ -> KHÔNG vẽ (Q1).
Ghi `map_level` = building|street|ward để hiện nhãn "vị trí gần đúng". Chỉ lưu tâm vòng làm tròn; không geocode ngoài.

## 4. Nơi hiển thị
- Trang chi tiết căn v2 (webapp/static/v2/): ảnh bản đồ + nhãn "Vị trí gần đúng" + nút "Mở Google Maps"; nằm dưới lưới thông số/khối gập, không đẩy giá + liên hệ khỏi khung đầu.
- Trang khách /s/<token> (webapp/share.py): theo Q3. share.py:219 hiện giấu street/alley; vòng 300m lộ vùng đường (Khanh chấp nhận 19/10).
- Ghi nguồn bắt buộc: "© OpenStreetMap contributors" (ODbL) vẽ vào ảnh và dòng HTML.
- Bot: không đụng trừ Q7.
- Bốn trạng thái UI (luật 13): đang tải, không có bản đồ (ẩn khối), lỗi tải ảnh, 401.

## 5. Nguồn nền OSM và lưu trữ
- tile.openstreetmap.org, chính sách https://operations.osmfoundation.org/policies/tiles/ (đọc 29/10): CẤM tải hàng loạt/pre-seed/offline; bắt buộc User-Agent riêng của app (không dùng mặc định python-requests); tôn trọng Cache-Control/ETag hoặc giữ tile >= 7 ngày; ghi nguồn rõ; có thể bị chặn không báo; không SLA. Chính sách không nói riêng về ảnh tĩnh.
- Cách hợp lệ cho quy mô nhỏ: tải theo yêu cầu khi căn lưu/đổi vị trí, ghép 4-9 tile ở một zoom (Pillow 10.2.0 đã cài), vẽ vòng, lưu ảnh; cache ảnh theo khoá (bậc + toạ độ làm tròn + bán kính) để căn cùng toà/đường dùng chung. KHÔNG backfill hàng loạt một lần (giãn cách, vài tile/giây).
- Thay thế (chưa đo giá/giới hạn): nhà cung cấp tile có giấy phép (https://wiki.openstreetmap.org/wiki/Raster_tile_providers), hoặc tự dựng tile (switch2osm.org).
- Lưu như ảnh căn: thư mục photos.get_photo_dir() (photos.py:392), phục vụ qua /media/ (webapp/server.py:791 _media, thumb `.thumb.jpg` photos.py:198); R2 tuỳ chọn khi R2_ENABLED (photos.py:39, bucket truenest-images, tiền tố broker/). Không nhét vào cột photos (listing_photos.py) vì sẽ lẫn vào đếm ảnh/điểm chất lượng/luật bắt buộc ảnh (listing_rules.listing_photo_count, listing_rules.py:401); lưu trường riêng `parsed.map` = {url, level, lat, lon, radius_m, built_at, src_key}.

## 6. Khi nào vẽ lại
Khi building_name/street/ward/district đổi (kể cả môi giới bấm Đúng/Đổi của lượt "đoán rồi hỏi"); so src_key, trùng thì dùng lại. Không vẽ khi ô vị trí còn confidence "low" chưa xác nhận (Q2).

## 7. Ca biên
- Không toà/đường/phường có toạ độ (quận cũ, xã, tên lạ): ẩn khối, không báo lỗi.
- Tên đường trùng nhiều quận: chọn theo ward/district; không phân giải được -> hạ xuống phường.
- Toà khớp mờ nhiều kết quả: hạ bậc, không đoán.
- Tile lỗi/429: không vẽ, thử lại sau, không chặn lưu căn.
- Căn đã xoá/đã thuê: giữ ảnh, ẩn trên /s/ theo luật thẻ hiện có.
- Ảnh bản đồ không tính vào "bắt buộc ảnh" hay điểm chất lượng.
- Nhãn đa ngôn ngữ trên /s/.
- Riêng tư: tâm vòng làm tròn (~100 m); API công khai không trả lat/lon.

## 8. Câu hỏi cần chủ dự án quyết
Q1. Căn chỉ có quận cũ? (a) không vẽ [đề xuất]; (b) vẽ tâm quận vòng rất lớn; (c) hỏi môi giới chọn phường.
Q2. Ô vị trí bot mới đoán (confidence low)? (a) chờ môi giới xác nhận rồi vẽ [đề xuất]; (b) vẽ ngay kèm nhãn "bot đoán"; (c) vẽ bậc phường thôi.
Q3. Hiện trên /s/? (a) cả 3 bậc; (b) /s/ chỉ bậc phường [đề xuất, khớp việc /s/ giấu đường]; (c) môi giới có công tắc từng căn.
Q4. Bán kính: (a) 200/300/1000 m [đề xuất]; (b) 150/250/800; (c) theo mật độ (đo thêm).
Q5. Nguồn nền: (a) tile OSM theo yêu cầu + cache, không backfill hàng loạt [đề xuất]; (b) nhà cung cấp tile có giấy phép (có thể tốn tiền); (c) tự dựng tile (để sau).
Q6. Căn đã có: (a) chỉ căn mới/sửa vị trí; (b) backfill chậm sau 03:00 [đề xuất]; (c) chỉ căn còn trống.
Q7. Bot gửi ảnh bản đồ cùng tin căn? (a) không, chỉ app [đề xuất]; (b) có trong tin gửi khách; (c) nút "Xem vị trí".
Q8. Nút Google Maps trỏ: (a) tâm vòng làm tròn [đề xuất]; (b) tìm theo tên phường/đường; (c) không có nút.

## 9. Tệp sẽ đụng (dự kiến)
- MỚI: map_render.py (chọn bậc + tải/ghép tile + vẽ vòng), hàm tra toạ độ trong locations.py, tests/test_b12_map*.py.
- Sửa: nơi ghi parsed khi vị trí đổi (db/listing_rules.py hoặc tương đương); photos.py (lưu ảnh map + thumb).
- CÓ đụng webapp/api.py (thêm map vào payload chi tiết căn, khoảng dòng 189-236).
- webapp/share.py + share_text.py (nếu Q3 khác "không hiện").
- webapp/static/v2/ trang chi tiết căn (token, không hex), api.js nếu cần.
- webapp/server.py: không cần (/media đủ).
- Bot: không đụng (trừ Q7 b/c). Backfill (Q6) là job riêng sau cổng.

## 10. Cổng kiểm đề xuất
Đo tỉ lệ ghép bậc trên 10 căn test/rid + bản sao DB; ảnh có dòng "© OpenStreetMap contributors"; không CDN ngoài trong giao diện; <= 9 request tile/căn mới, 0 khi trùng khoá; 390px khung đầu giữ giá + liên hệ; bốn trạng thái; /s/ không lộ lat/lon trong HTML.
