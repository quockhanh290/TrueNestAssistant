# Ranh giới quận/phường Đà Nẵng (bản cũ) - nghiên cứu 10/11/2026

## 1. Các nguồn (đã mở được = gọi thật trong phiên này)
| Nguồn | Có phường cũ? | Giấy phép | Cách tải | Ghi chú |
|---|---|---|---|---|
| OSM qua Overpass, tra ngược ngày `[date:"2025-05-01..."]` (https://overpass-api.de/api/interpreter) - ĐÃ MỞ, ĐÃ TẢI | CÓ: 7 quận/huyện (admin_level=6) + 45 phường/xã Đà Nẵng cũ (admin_level=8) | ODbL (ghi "© OpenStreetMap contributors"; https://www.openstreetmap.org/copyright chưa mở được từ máy này) | 1 truy vấn POST, `out geom`, 2,36 MB thô (gồm cả Hội An) | Dữ liệu OSM HIỆN TẠI đã là sau sáp nhập: admin_level=6 là 14 phường + 3 xã mới (Phường Hải Châu, Hòa Cường...), 9 là tổ dân phố; quận cũ KHÔNG còn. Chỉ lấy được bản cũ nhờ truy vấn lịch sử |
| HDX/OCHA "Viet Nam - Subnational Administrative Boundaries" (qua API https://data.humdata.org/api/3/action/package_search) - API mở được, CHƯA TẢI tệp | Chưa biết; bản cập nhật 26/01/2026 có thể đã là đơn vị mới | CC BY-IGO | tải shapefile/GeoJSON từ trang dataset | Chưa kiểm cấp nào |
| HDX bản khác (ODbL, 26/08/2025; 10/07/2023 "Administrative Division with Aggregated Population") - API liệt kê được, CHƯA TẢI | bản 2023 nhiều khả năng là cấp cũ (quận/phường), chưa kiểm | ODbL | như trên | cần tải để xác minh |
| GADM 4.1 (https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VNM_3.json.zip trả 200, CHƯA TẢI) | cấp 3 = xã/phường cũ trước 2025 (suy từ tài liệu GADM, chưa mở tệp) | Chỉ phi thương mại, cấm phân phối lại/dùng thương mại không xin phép (đọc tại https://gadm.org/license.html) | tệp tĩnh | LOẠI: bot là sản phẩm thương mại |
| Dữ liệu chính phủ (bản đồ hành chính Bộ TN&MT / Cục Đo đạc) | - | - | - | CHƯA MỞ ĐƯỢC / chưa tìm thấy nguồn tải công khai; không dùng |

Kết luận: chọn OSM-Overpass-lịch sử (đủ, ODbL dùng được nếu ghi nguồn, tải một lần). Rủi ro: ranh giới OSM không phải ranh giới pháp lý chính thức; điểm sát biên có thể lệch vài chục m.

## 2. Kiểm thử thật (C:\tmp\geo, script pip.py + t2.py, ray casting tự viết, không cần shapely)
- Tải được: 7 đa giác quận (đóng vòng đủ, 0 vòng hở) + 59 phường/xã trong bbox (43 nằm trong 7 quận Đà Nẵng cũ, còn lại là Hội An/Quảng Nam; 45 theo truy vấn hẹp - phần chênh là xã Hòa Vang gần bbox rìa, chưa đối chiếu từng tên).
- Hóa Sơn 2 và Hóa Sơn 3: cụm (16.0312, 108.2274) -> Quận Hải Châu / Phường Hòa Cường Nam; cụm (15.9955, 108.2613) -> Quận Ngũ Hành Sơn / Phường Hòa Hải. Khớp mô tả 5,3 km.
- Phát hiện quan trọng: street_spread.json gồm cả toạ độ ở Quảng Nam (Hội An, Tam Kỳ... lat 15.4-15.9). Bỏ cụm nằm ngoài 7 quận thì số đường >3 km chỉ còn 47 (trên 391 đường trước lọc), trong đó 30 đường có cụm ở >=2 quận, 25 đường trong số đó bảng đếm hiện chỉ có <=1 quận. Con số 123 trong đề bài không tái hiện được: cần xem lại cách đếm (nhiều khả năng lẫn cụm ngoài thành phố).
- 10 đường ngẫu nhiên (hạt giống 2) trong nhóm 25: Hóa Sơn 2/3 (Hải Châu + NHS), Tránh Nam Hải Vân-Túy Loan, Nguyễn Bá Phát, Sồ 12, Số 10 (Hòa Vang + Liên Chiểu), Số 3 (5 quận), Nguyễn Bình (Hải Châu + Liên Chiểu), Trường Sơn (Hòa Vang + Cẩm Lệ), Thành Vinh 2 (Liên Chiểu + Sơn Trà). Đều gán được quận và phường cho từng cụm.
- Bẫy: tên đường trùng chữ ("Số 3", "Số 10") là đường đánh số riêng từng khu, không phải một đường; cụm xa nhau ở đây là nhiều đường khác nhau gộp tên - nên để trống là đúng.

## 3. Đề xuất cách dùng
1. Script một lần (tools/, KHÔNG chạy lúc vận hành): tải ranh giới (truy vấn như trên), lưu `data/danang_boundaries_old.json` (đơn giản hoá Douglas-Peucker ~20 m, ước vài trăm KB; ghi nguồn + ngày + giấy phép ODbL), rồi sinh `data/street_cluster_district.json`: tên đường chuẩn hoá -> danh sách {quận, phường, số cụm, toạ độ}. Cụm ngoài 7 quận bị bỏ.
2. Lúc chạy chỉ tra bảng đó, không gọi mạng, không point-in-polygon.
3. Luật: đường có đúng 1 quận (sau khi bỏ cụm ngoài thành phố) -> gán quận như nay. Đường có >=2 quận mà tin không ghi phường/quận/toà -> ĐỂ TRỐNG quận (không đoán, không lấy quận đa số), hỏi môi giới như ca thiếu vị trí. Tin có phường/toà rõ -> dùng phường để chọn cụm cùng quận. Tên đường kiểu "Số N" -> luôn coi là mơ hồ.
4. Cổng: test với Hóa Sơn 2/3 (2 quận), Nguyễn Tất Thành (nhiều quận), một đường 1 quận; đo trên bộ tin thật số tin chuyển từ "đoán" sang "để trống".
5. Việc còn mở: tải thử HDX 2023 để so ranh giới; xác minh số 123; đối chiếu 45 phường theo danh sách phường cũ chính thức.
