# GEOSEG - đếm tin THẬT SỰ bị hỏi lại quận (spec mục 7, bắt buộc trước merge)

**Kết quả: 229 / 565 tin (40,5%)** trên 57 đường để trống có tin Nhà Tốt vẫn thiếu quận sau `parser.parse_listing`
(luật mới). Cận trên 565 đã giảm còn 229 vì các tin còn lại có ghi phường/quận/toà nhà. Cũng chạy với bảng đoạn
TẮT (luật hôm nay): **231** tin bị hỏi. Tức GEOSEG hầu như không thêm câu hỏi mới ở mức tổng (-2); nhưng theo từng
đường có chỗ tăng rõ: Nguyễn Văn Linh 1 -> 14, Hùng Vương 0 -> 9, Nguyễn Hoàng 0 -> 5 (các đường hôm nay còn được
bảng đếm điền quận, nay để trống), và chỗ giảm: Lê Duẩn 19 -> 9, Võ Nguyên Giáp 35 -> 29, Võ Chí Công 16 -> 10
(ghi phường/quận nay thắng đúng đoạn).

## Cách đếm
- Nguồn tin: `D:\RentInDanang\DanangRental\sale-leads\hidden_files
hatot-evidence.db`, bảng `normalized_observations`
  (đúng nguồn sinh `data/street_district_counts.json`; mở chỉ đọc, 8.076 dòng có địa chỉ và quận). Lọc như
  `scripts/build_street_district.py`: khoá đường lấy từ `address_norm`, bỏ tin trong holdout, cần `district_norm`.
- Tập khoá: 180 khoá danh mục có trạng thái `ambiguous` (nhiều quận hoặc tên chung, không áp đảo), trong đó 57 khoá
  có tin; **đọc được 565 tin**.
- Văn bản tin = tiêu đề + mô tả (không dùng trường địa chỉ có sẵn, vì môi giới chỉ dán chữ). Đọc bằng
  `parser.parse_listing(text)`; tính "bị hỏi" khi `district` nằm trong `missing`. Tin ghi phường, quận hoặc toà nhà
  có quận thì reader đã điền nên không bị hỏi.
- Script chạy lại được: `PYTHONUTF8=1 python .coord/geoseg/asked_count.py`.

## Theo khoá (bị hỏi nay / số tin / bị hỏi hôm nay)
```
  vo nguyen giap: 29 / 70 / 35
  nguyen van thoai: 25 / 48 / 25
  nguyen tat thanh: 22 / 57 / 23
  nguyen huu tho: 19 / 44 / 18
  nguyen van linh: 14 / 30 / 1
  xo viet nghe tinh: 13 / 32 / 14
  vo chi cong: 10 / 36 / 16
  le duan: 9 / 29 / 19
  hung vuong: 9 / 11 / 0
  ha bong: 6 / 15 / 7
  to huu: 6 / 29 / 6
  nguyen hoang: 5 / 14 / 0
  truong chinh: 5 / 11 / 5
  hoang van thai: 4 / 5 / 3
  pham hung: 4 / 4 / 4
  hoang sam: 4 / 5 / 4
  luong nhu hoc: 4 / 8 / 4
  nguyen an: 4 / 6 / 5
  me linh: 4 / 6 / 4
  le thach: 3 / 4 / 3
  bui tan dien: 3 / 4 / 3
  au co: 3 / 3 / 2
  ha huy giap: 2 / 6 / 2
  hoang thi loan: 2 / 6 / 1
  cao son phao: 2 / 4 / 2
  truong cong huan: 2 / 2 / 2
  le hien mai: 2 / 2 / 2
  thang long: 2 / 5 / 2
  pham tu: 1 / 6 / 1
  nguyen du: 1 / 4 / 1
  cau hoa xuan: 1 / 1 / 1
  le van thu: 1 / 9 / 1
  truong son: 1 / 3 / 1
  nam tran: 1 / 3 / 1
  pham nhu xuong: 1 / 2 / 1
  ly nhan tong: 1 / 5 / 1
  khanh an 5: 1 / 1 / 1
  nguyen thi can: 1 / 1 / 1
  le trong tan: 1 / 1 / 1
  quoc lo 1: 1 / 1 / 1
  hoa son 3: 0 / 5 / 0
  cau tran thi ly: 0 / 4 / 0
  thanh vinh 1: 0 / 1 / 0
  thanh vinh 4: 0 / 7 / 4
  huynh tan phat: 0 / 1 / 0
  hoa son 4: 0 / 1 / 0
  nguyen van tao: 0 / 1 / 1
  cau rong: 0 / 1 / 0
  phung hung: 0 / 1 / 0
  so 5: 0 / 1 / 1
  huy can: 0 / 3 / 0
  cau vuot nga ba hue: 0 / 1 / 0
  tran bach dang: 0 / 1 / 1
  nguyen hanh: 0 / 1 / 0
  nguyen kim: 0 / 1 / 0
  doan khue: 0 / 1 / 0
  nguyen nghiem: 0 / 1 / 0
```

## 10 ví dụ tin bị hỏi lại (rút gọn 200 ký tự, mỗi ví dụ một đường)
```
  [vo nguyen giap] 🏞️ Căn Hộ 2 Phòng Ngủ tại Alphanam Luxury Apartment – Nội Thất Cao Cấp 🏞️ Cho thuê Căn Hộ 2 Phòng Ngủ tại Alphanam Luxury Apartment – View mé biển, Nội Thất Cao Cấp [English below] 🏡 Diện tích: 80m², 
  [nguyen van thoai] NHÀ MT NGUYỄN VĂN THOẠI 6 TẦNG , NHÀ MỚI SẴN ĐIỀU HOÀ Dự án: Thông tin chi tiết: CHO THUÊ TÒA CĂN HỘ MẶT TIỀN NGUYỄN VĂN THOẠI - CÓ HẦM ĐỂ XE - LỄ TÂN - 11 PHÒNG ✅✅✅ Vị trí đẹp – gần biển Mỹ Khê, khu 
  [nguyen tat thanh] 🔥 CĂN HỘ ĐẦY ĐỦ NỘI THẤT | ĐƯỜNG NGUYỄN TẤT THÀNH – VIEW BIỂN 🔥 🔥 CĂN HỘ ĐẦY ĐỦ NỘI THẤT | ĐƯỜNG NGUYỄN TẤT THÀNH – VIEW BIỂN 🔥 ✨ NỘI THẤT HOÀN CHỈNH • MÁY GIẶT RIÊNG • CÁCH BÃI BIỂN VÀI BƯỚC CHÂN ✨ 📍
  [nguyen huu tho] Cho thuê căn hộ Chung cư Quang Nguyễn - MT Nguyễn Hữu Thọ Dự án: Thông tin chi tiết: Cho thuê căn hộ Chung cư Quang Nguyễn - MT Nguyễn Hữu Thọ - 2pn, 2wc - Dt: 80m2 - full nội thất - view đẹp - Giá: 1
  [nguyen van linh] Mặt tiền nguyễn văn linh nguyên căn chỉ hơn 30tr Dự án: Thông tin chi tiết: Cho thuê MT Nguyễn Văn Linh, đoạn gần ĐH Duy Tân siêu đông đúc, tiện nghi Nhà 3 tầng phù hợp văn phòng, yoga, gym DTĐ 107m2.
  [xo viet nghe tinh] Cho thuê 2PN Vista Residences 76m2, 22 triệu Cho thuê căn hộ 2 phòng ngủ Vista mới 100%, 40A Xô Viết Nghệ Tĩnh, Đà Nẵng. Nội thất cao cấp đầy đủ, nuôi pet thoải mái. Tầng 8 – 76m² – 2 phòng ngủ – 2 WC
  [vo chi cong] CĂN HỘ 2PN MỚI DÃY SHOPHOUSE VÕ CHÍ CÔNG - GẦN CẦU KHUÊ ĐÔNG Lô 29 Võ Chí Công 🔥 ✅ CÓ NHẬN KHÁCH NƯỚC NGOÀI Ạ ----------------------- 💰 Căn 2PN 🌿 Tất cả các phòng đều full nội thất, máy giặt riêng, bà
  [le duan] NHÀ MT LÊ DUẨN , DT:150m2 , NGANG :10M CỰC ĐẸP Dự án: Thông tin chi tiết: CHO THUÊ NHÀ 3 TẦNG MẶT TIỀN LÊ DUẨN – ĐÀ NẴNG 📍 Vị trí đẹp, mặt tiền rộng 10m, phù hợp kinh doanh nhiều mô hình. * 📐 Diện tíc
  [hung vuong] Cho thuê Studio Hùng Vương, trung tâm thành phố, full nội thất 🏠 STUDIO HÙNG VƯƠNG – TRỐNG 28/9 📅 Nhận phòng: 28/9 💰 Giá: 8 triệu/tháng ✨ Studio mới keng 🛋️ Full nội thất 📍 Ngay trung tâm thành phố 📲 
  [ha bong] CHO THUÊ NHÀ KHO MẶT TIỀN ĐƯỜNG: HÀ BỒNG - HÒA XUÂN Dự án: Thông tin chi tiết: CHO THUÊ NHÀ MẶT TIỀN ĐƯỜNG: HÀ BỒNG - HÒA XUÂN - CẨM LỆ. *** Diện Tích Đất: 100m2 - Diện tích sử dụng: 170m2 *** Công Nă
```
Nhận xét: đúng loại tin "mặt tiền X" / "đường X" không ghi quận. Hùng Vương và Nguyễn Văn Linh là hai đường đáng
chú ý nhất vì hôm nay còn tự điền được quận từ bảng đếm.
