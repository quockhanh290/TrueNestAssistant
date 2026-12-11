# Khách thuê hỏi và đòi gì khi tìm nhà ở Đà Nẵng (10/12/2026)

Câu hỏi của Khanh: «khi đăng một căn nhà cho thuê thì nên trả lời sẵn những câu hỏi nào của khách thuê?» và «khách thuê thường đưa ra những yêu cầu gì?».
Dữ liệu: bài «cần thuê» thật do Radar thu từ các group Facebook, đối chiếu với tin cho thuê Nhà Tốt, tin cho thuê trong group Facebook, và bộ đọc yêu cầu khách của chính TrueNest.
Mỗi kết luận gắn một trong ba nhãn: **[đã xác minh]** (đã đo, chạy lại ra đúng số) · **[thiếu bằng chứng]** (không có dữ liệu để kết luận) · **[chưa kiểm]** (chưa ai đo).

## 1. Tóm tắt trong 10 dòng

1. **[đã xác minh]** Có 1.582 bài «cần thuê» riêng biệt (08/2024 – 29/11/2026, 20 group). Khách đòi nhiều hơn tin đăng ghi: mỗi bài trung vị 3 yêu cầu ngoài các trường cơ bản (trung bình 4,34), khách nước ngoài trung bình 5,2, khách Việt 3,2.
2. **[đã xác minh]** Câu khách hỏi/đòi nhiều nhất là **thời hạn thuê** (56% bài nhắc, khách nước ngoài 65%) và **ngày vào ở** (37%). Cả hai đều là thứ tin đăng ghi ít: chỉ 27–31% tin đăng có nhắc thời hạn.
3. Tiếp theo là **bếp** (25%), **gần biển** (23%), **nội thất** (21%), **ánh sáng/cửa sổ** (20%), **yên tĩnh** (20%), **wifi** (20%), **máy giặt** (20%), **ban công** (18%).
4. **[đã xác minh]** Khoảng trống lớn nhất giữa «khách đòi» và «tin ghi»: thời hạn thuê (56% so với 27–31%), «không gần công trình / ồn» (12% so với 1–2%), «không ẩm mốc» (7,5% so với 0,3–0,6%), bếp riêng (25% so với 17%), điều hòa (14% so với 6%), chỗ làm việc (12,6% so với 4,6%), wifi (20% so với 6–14%).
5. **[đã xác minh]** 30% bài khách xin «gửi ảnh/video kèm giá», 10% xin vị trí chính xác (ghim), và thêm 10,6% **không ghi tên khu mà khoanh vùng trên ảnh/bản đồ** («khu như hình»). Chỉ 46% bài đọc ra được khu vực bằng chữ.
6. **[đã xác minh]** TrueNest đã đọc tốt: bếp, wifi, ban công, điều hòa, hồ bơi, máy giặt, nội thất, yên tĩnh, không ẩm mốc (95–100% bài nhắc đến). **Chưa đọc được gì**: cọc, giá điện nước/phí, hợp đồng, hóa đơn, đăng ký tạm trú, trường học, gần trung tâm, gia đình có trẻ em, ở một mình, ở ghép/phòng riêng, xin ảnh/vị trí/bảng giá.
7. Ngân sách trung vị theo số phòng (triệu đồng/tháng): studio 7,5 · 1 phòng 10,4 · 2 phòng 17 · 3 phòng trở lên 26.
8. Khu hay xin: phường Ngũ Hành Sơn 26,5%, An Hải 17,1%, Sơn Trà 14,6%, Hải Châu 10,1% (tính trên toàn bộ 1.582 bài, trong đó chỉ 46% nêu khu).

## 2. Nguồn dữ liệu và cỡ mẫu

| Nguồn | Có gì | Cỡ mẫu | Thời gian |
|---|---|---|---|
| Radar `sweep.db`, bảng `stories` (bản chép `radar-backup-2026-11-28`) | bài Facebook, cờ `is_demand` của Radar | 408.456 bài; 2.866 bài cờ «cần thuê» → 2.700 qua bộ lọc `is_renter_request` của TrueNest → **1.582 bài riêng biệt** (bỏ trùng 140 ký tự đầu) | bài cầu 23/08/2024 – 29/11/2026, 20 group |
| Radar `insights.db`, `demand_post_comments` | bình luận dưới bài cầu | 29.656 bình luận / 1.922 bài; chỉ 716 bình luận có dấu «?» | tới 11/2026 |
| Radar `insights.db`, `post_comments` | bình luận dưới bài hỏi chung | 4.835 / 340 bài, 304 bài là bài hỏi chung, **không phải tin cho thuê** | 10–11/2026 |
| Radar `analysis.db`, `lead_analysis` | nhãn AI sẵn của Radar (ngôn ngữ, ngân sách…) | 6.040 lead; chỉ dùng để kiểm nhãn ngôn ngữ | tới 11/2026 |
| Radar `supply.db`, `supply_items` | tin cho thuê đã tách trường, không trùng | 74.325 tin thuê (trong 396.184 dòng) | tới 11/2026 |
| Nhà Tốt `nhatot-evidence.db` (mở `mode=ro`) | tin cho thuê Nhà Tốt, tiêu đề + mô tả | **8.076** tin | 10/07 – 12/10/2026 |
| tin cho thuê trong group Facebook (cùng `sweep.db`) | bài `LISTING`, từ 01/09/2026, bỏ trùng | 82.726 bài riêng biệt, lấy mẫu ngẫu nhiên 20.000 | 09–11/2026 |
| `DanangRental\rental-leads\hidden_files\fb-raw-archive` (thư mục Radar trên máy này) | 20.652 bài thô 18 group | chỉ ~106 bài hỏi nhà ở theo bộ phân loại của Radar | 12/07 – 13/10/2026 |

Ghi chú nguồn:
- Thư mục `DanangRental\` trên máy này chỉ giữ kho bài thô 20.652 bài (quá ít bài khách, ~0,5%) và Nhà Tốt. Nguồn bài cầu đủ cỡ nằm ở bản chép DB của Radar (`D:\TrueNest\radar-backup-2026-11-28`), cùng nguồn mà phiên REQFIELDS 29/11 đã dùng (lúc đó 1.256 bài riêng biệt, nay 1.582 vì dữ liệu tới 29/11).
- Mọi DB mở chỉ đọc (`mode=ro&immutable=1`). Không chạy AI, không dùng khoá API: chi phí 0 đồng.
- Radar còn một bảng lead trên D1 (đám mây, khoảng 267 lead mỗi 7 ngày) mà máy này không đọc được. **[chưa kiểm]** số trên D1 có khác bản chép 28/11 hay không.

### Cách đếm
- **Từ khoá, không dùng AI** (`rules.py`, 44 chủ đề, đã bỏ dấu tiếng Việt, gồm tiếng Anh). «% bài nhắc» = bài có nhắc tới chủ đề, không có nghĩa bài *bắt buộc* chủ đề đó. Ví dụ «nội thất» tính cả bài đòi nhà **không** nội thất.
- **Khách Việt / nước ngoài = ngôn ngữ của bài viết**, không phải quốc tịch. Bài tiếng Việt có nhiều trường hợp môi giới đăng giúp khách Hàn, Tây. Có 668 bài tiếng Việt (42%) và 914 bài ngoại ngữ (58%, chủ yếu tiếng Anh, vài bài tiếng Nga). Nhãn ngôn ngữ khớp 97,7% (1.545/1.582) với nhãn AI sẵn của Radar.
- Các trường lấy từ bộ đọc của TrueNest (`broker_clients.client_request.parse_client_request`, `db.softreq`, `db.request_fields`): ngân sách, số phòng, loại nhà, khu.
- **Kiểm tay 60 bài** (bốc ngẫu nhiên, seed 11), mỗi bài đọc 420 ký tự đầu: 58 bài là yêu cầu thuê thật, **2 bài (3,3%) không phải** (một bài mở nhà hàng, một bài tìm nguyên tòa nhà). Trên 221 lần gán chủ đề kiểm được: **đúng 95,5%** (211/221). Bỏ sót 18 chủ đề mà người chấm thấy rõ: độ phủ **92,1%**. Phần nằm ngoài 420 ký tự đầu không kiểm được nên không tính. Điểm yếu: «xin vị trí chính xác» (3/6 sai ở bản đầu, đã siết luật, chưa kiểm tay lại) và «người nước ngoài» (2/3 sai: bài chỉ nói «gần cộng đồng expat»). Nhãn tay: `docs/research/renter-questions-2026-12-10/manual_check.json`.

## 3. Khách thuê thường đưa ra những yêu cầu gì

### 3.1 Tần suất (% trên 1.582 bài «cần thuê»)

| Yêu cầu | Tất cả | Khách Việt | Khách nước ngoài | TrueNest đọc được* |
|---|---|---|---|---|
| Thời hạn thuê (dài hạn, 3 tháng, 1 năm…) | **56,4** | 45,1 | 64,8 | 88% |
| Ngày vào ở | 36,5 | 24,6 | 45,2 | 54% |
| Xin ảnh/video (kèm giá) | 29,5 | 22,8 | 34,5 | 0% |
| Bếp (bếp riêng, nấu ăn) | 25,0 | 14,7 | 32,6 | 100% |
| Gần biển | 23,3 | 14,7 | 29,5 | 81% |
| Nội thất (đủ/cơ bản/trống) | 21,4 | 21,6 | 21,3 | 97% |
| Ánh sáng, cửa sổ, thoáng | 20,2 | 18,9 | 21,1 | 57% |
| Yên tĩnh | 19,7 | 10,2 | 26,7 | 97% |
| Wifi / internet | 19,6 | 7,9 | 28,1 | 100% |
| Máy giặt | 19,5 | 11,2 | 25,5 | 95% |
| Ban công | 17,6 | 10,8 | 22,6 | 100% |
| Điều hòa | 14,0 | 9,9 | 17,0 | 100% |
| Hồ bơi / gym | 13,9 | 7,6 | 18,5 | 100% |
| Chỗ làm việc / bàn làm việc | 12,6 | 10,5 | 14,2 | 33% |
| View (biển, sông, thành phố) | 12,1 | 7,5 | 15,5 | 32% |
| Không gần công trình, không ồn | 11,9 | 6,7 | 15,6 | 78% |
| Thú cưng (có chó/mèo) | 11,1 | 11,7 | 10,6 | 74% |
| Khoanh khu trên ảnh/bản đồ thay vì ghi tên khu | 10,6 | 6,9 | 13,2 | 0% |
| Xin vị trí chính xác / ghim | 10,4 | 4,2 | 15,0 | 0% |
| Cặp đôi | 10,3 | 6,3 | 13,2 | 71% |
| Giá điện, nước, hoá đơn tiện ích | 10,2 | 3,6 | 15,0 | 0% |
| Tầng (cao/thấp/từ tầng N) | 10,1 | 7,8 | 11,7 | 80% |
| Cọc | 8,7 | 5,5 | 10,9 | 0% |
| Gia đình, trẻ em | 8,5 | 7,9 | 8,9 | 0% |
| Phòng tắm (riêng, số lượng) | 8,2 | 5,5 | 10,2 | 48% |
| Hợp đồng (loại, thời hạn) | 8,0 | 9,6 | 6,8 | 0% |
| Gần chợ, siêu thị, quán cà phê | 8,0 | 2,7 | 11,8 | 56% |
| Gần trung tâm / cầu Rồng / sông Hàn / sân bay | 7,8 | 12,7 | 4,3 | 0% |
| Ở một mình | 7,8 | 4,9 | 9,8 | 0% |
| Không ẩm mốc, không mùi | 7,5 | 5,4 | 9,1 | 99% |
| Xin báo giá chi tiết | 7,5 | 4,5 | 9,7 | 0% |
| Ở ghép / phòng riêng | 6,2 | 8,1 | 4,8 | 0% |
| Chỗ để ô tô | 5,4 | 9,4 | 2,4 | 29% |
| Diện tích (m²) | 4,9 | 5,5 | 4,4 | 61% |
| Chỗ để xe (bất kỳ) | 4,3 | 3,3 | 5,0 | 71% |
| An ninh, camera | 3,4 | 2,1 | 4,3 | 30% |
| Chủ cho người nước ngoài thuê | 3,4 | 5,7 | 1,8 | 98% |
| Đăng ký tạm trú, visa, giấy tờ | 3,2 | 2,2 | 3,9 | 0% |
| Thang máy | 2,3 | 2,5 | 2,1 | 100% |
| Gần trường học | 2,3 | 4,2 | 0,9 | 0% |
| Phí quản lý, phí dịch vụ | 1,6 | 1,2 | 1,9 | 0% |
| Thương lượng giá | 1,1 | 1,3 | 0,9 | 0% |
| Xuất hoá đơn / VAT | 0,4 | 0,9 | 0,0 | 0% |
| Sạc xe điện | 0,3 | 0,3 | 0,3 | 100% |

\* «TrueNest đọc được» = trong số bài có nhắc chủ đề, tỉ lệ bài mà bộ đọc hiện tại (`parse_client_request` + 9 khoá `softreq` + `request_fields`) rút ra được ít nhất một giá trị tương ứng. **0%** = hệ thống không có bộ đọc cho chủ đề đó. **[đã xác minh]** Sai số bắt nguồn từ cả hai phía (từ khoá gán chủ đề và bộ đọc), nên coi là ước lượng ±vài điểm.

**Các trường cơ bản** (lấy từ bộ đọc của TrueNest, trên 1.582 bài): loại nhà 91,1%; ngân sách 69,7%; số phòng ngủ 62,5%; **khu vực chỉ 46,3%** (Việt 53,0%, nước ngoài 41,4%). Bài nước ngoài hay chỉ gửi ảnh bản đồ, nên khu bị bỏ trống.

### 3.2 Số yêu cầu trên mỗi bài [đã xác minh]

| | Tất cả | Khách Việt | Khách nước ngoài |
|---|---|---|---|
| Số bài | 1.582 | 668 | 914 |
| Yêu cầu «tuỳ chọn» (ngoài giá/phòng/loại nhà/khu, thời hạn, ngày vào): trung bình | **4,34** | 3,2 | 5,2 |
| trung vị | 3 | 2 | 4 |
| p90 | 10 | 8 | 12 |
| Bài không có yêu cầu tuỳ chọn nào | 13,1% | 21,0% | 7,4% |
| Gộp cả 4 trường cơ bản + thời hạn + ngày vào: trung bình / trung vị | 7,9 / 6 | 6,6 / 5 | 9,0 / 8 |

Gần một trong năm bài (299/1.582 = 18,9%) có từ 8 yêu cầu tuỳ chọn trở lên: đây là kiểu bài «danh sách phải có» dài, hầu hết do khách nước ngoài viết.

### 3.3 Theo phân khúc giá (ngân sách tối đa trong bài) [đã xác minh]

| Chủ đề (% bài) | ≤ 7 triệu (n=234) | 7–10 (n=303) | 10–15 (n=271) | > 15 (n=294) |
|---|---|---|---|---|
| Thời hạn thuê | 45 | 65 | 64 | 66 |
| Nội thất | 20 | 22 | 27 | 28 |
| Bếp | 29 | 36 | 30 | 24 |
| Wifi | 17 | 31 | 23 | 19 |
| Máy giặt | 16 | 30 | 28 | 19 |
| Ban công | 19 | 29 | 20 | 15 |
| Yên tĩnh | 17 | 25 | 27 | 22 |
| Thú cưng | 7 | 10 | 15 | 18 |
| Chỗ để ô tô | 3 | 7 | 7 | 5 |
| Hồ bơi / gym | 2 | 11 | 17 | 27 |
| View | 6 | 15 | 14 | 17 |
| Giá điện nước | 8 | 19 | 14 | 10 |
| Số yêu cầu tuỳ chọn trung bình | 3,8 | 5,6 | 5,2 | 5,0 |

Khách ngân sách 7–10 triệu đòi nhiều nhất (5,6 yêu cầu); khách dưới 7 triệu đòi ít nhất. Thú cưng và hồ bơi tăng theo giá; giá điện nước được quan tâm nhất ở nhóm 7–10 triệu.

### 3.4 Ngân sách theo số phòng [đã xác minh] (triệu đồng/tháng; bộ đọc ngân sách của TrueNest; bỏ 4 bài ngoài khoảng 1–100 triệu)

| Số phòng | n | p25 | Trung vị | p75 | Việt (n, trung vị) | Nước ngoài (n, trung vị) |
|---|---|---|---|---|---|---|
| Studio | 171 | 6,0 | **7,5** | 10,0 | 47, 7,0 | 124, 7,7 |
| 1 phòng ngủ | 346 | 9,0 | **10,4** | 15,0 | 102, 10,0 | 244, 10,7 |
| 2 phòng ngủ | 165 | 12,0 | **17,0** | 25,0 | 71, 16,0 | 94, 18,0 |
| 3 phòng trở lên | 45 | 20,0 | **26,0** | 35,0 | 20, 27,5 | 25, 25,0 |

Hai phía Việt/nước ngoài cùng mặt bằng giá; khác biệt nhỏ hơn độ phân tán trong từng nhóm. Cỡ mẫu 3 phòng trở lên nhỏ (n=45), đọc như gợi ý.

### 3.5 Khu khách hay xin [đã xác minh] (% trên 1.582 bài; chỉ 732 bài = 46,3% nêu khu)

| Phường (theo đơn vị hành chính 2025 trong bộ đọc) | Tất cả | Khách Việt | Khách nước ngoài |
|---|---|---|---|
| Ngũ Hành Sơn | 26,5 | 25,4 | 27,4 |
| An Hải | 17,1 | 15,3 | 18,5 |
| Sơn Trà | 14,6 | 16,2 | 13,5 |
| Hải Châu | 10,1 | 16,3 | 5,5 |
| Hội An | 3,3 | – | 4,3 |
| Thanh Khê | 1,3 | 2,2 | 0,5 |
| Hoà Cường | 1,1 | 2,2 | – |
| Hoà Xuân | 0,9 | – | – |
| Cẩm Lệ | 0,8 | – | – |

Theo quận: Sơn Trà 27,2%, Ngũ Hành Sơn 26,5%, Hải Châu 10,5%, Hội An 3,4%, Cẩm Lệ 1,5%, Thanh Khê 1,3%, Liên Chiểu 0,9%. Khách nước ngoài tập trung vùng biển (Ngũ Hành Sơn + Sơn Trà = 54%), Hải Châu chỉ 6%; khách Việt chia đều hơn (Hải Châu 17%). Tên khu quen miệng khách (Mỹ An, An Thượng, Mỹ Khê, Phước Mỹ…) nằm trong các phường trên; bộ đọc đã gộp.

## 4. Đối chiếu với tin cho thuê: khách đòi, tin có ghi không

«Tin nhắc» = % tin có nhắc tới chủ đề trong chữ tiêu đề + mô tả (không có nghĩa là căn **có** tiện ích; chỉ là tin có trả lời chủ đề đó). Cột cuối lấy từ trường đã tách của Radar trên 74.325 tin thuê không trùng.

| Chủ đề | Khách nhắc | Nhà Tốt nhắc (n=8.076) | Group FB nhắc (n=20.000) | Trường đã tách (74.325 tin) |
|---|---|---|---|---|
| Thời hạn thuê | **56,4** | 30,6 | 26,7 | 7,5 (`contract_term`) |
| Ngày vào ở | 36,5 | 23,1 | 38,3 | 29,0 (`availability`) |
| Nội thất | 21,4 | 70,9 | 62,1 | 53,8 (đầy đủ) |
| Bếp | 25,0 | 28,1 | 17,4 | 16,5 |
| Gần biển | 23,3 | 20,1 | 26,2 | 12,9 (`beach_distance`) |
| Ánh sáng, cửa sổ | 20,2 | 30,0 | 25,8 | – |
| Yên tĩnh | 19,7 | 10,5 | 15,8 | – |
| Không gần công trình, ồn | 11,9 | **0,8** | **1,8** | – |
| Không ẩm mốc | 7,5 | **0,3** | **0,6** | – |
| Wifi | 19,6 | 9,9 | 13,9 | 6,0 |
| Máy giặt | 19,5 | 20,1 | 28,0 | 26,4 |
| Ban công | 17,6 | 19,2 | 26,4 | 26,2 |
| Điều hòa | 14,0 | 12,3 | 6,4 | 6,5 |
| Hồ bơi / gym | 13,9 | 10,2 | 14,3 | 13,3 / 5,1 |
| Chỗ làm việc | 12,6 | 11,2 | 4,6 | – |
| View | 12,1 | 12,2 | 18,1 | 5,4 (biển + sông) |
| Thú cưng | 11,1 | 10,4 | 17,0 | 10,2 (cho 5,5 · cấm 4,7) |
| Giá điện, nước, hoá đơn | 10,2 | 7,5 | 10,8 | 2,6 (`price_includes`) |
| Tầng | 10,1 | 18,5 | 17,6 | 11,9 |
| Cọc | 8,7 | 16,3 | 13,9 | 3,3 |
| Phòng tắm | 8,2 | 22,7 | 17,1 | – |
| Hợp đồng | 8,0 | 7,7 | 5,7 | – |
| Chỗ để ô tô | 5,4 | 12,0 | 5,4 | – (có chỗ để xe 9,1) |
| Diện tích | 4,9 | 40,0 | 20,6 | – |
| Đăng ký tạm trú, giấy tờ | 3,2 | 1,3 | 5,5 | – |
| Phí quản lý | 1,6 | 4,8 | 6,4 | – |
| Hoá đơn / VAT | 0,4 | 0,3 | 0,4 | – |

**Đọc kết quả [đã xác minh về số, ý nghĩa là suy luận]:**
- Tin đăng ghi dư những thứ khách ít hỏi (diện tích 40%, nội thất 71%, phòng tắm 23%).
- Tin đăng ghi **thiếu** đúng những thứ khách nước ngoài quan tâm: thời hạn thuê, yên tĩnh/không ồn/không công trình, không ẩm mốc, wifi, chỗ làm việc, bếp riêng, điều hoà.
- Khách đòi ít, tin ghi nhiều: diện tích, nội thất, phòng tắm — chỉ cần điền sẵn, không cần hỏi thêm.
- Thú cưng: 11% khách nhắc, nhưng chỉ 10% tin nói tới và chỉ 5,5% tin cho nuôi. Với khách có thú cưng nguồn căn rất hẹp, nên đây là trường «hỏi sớm» chứ không là mục phụ.

### Yêu cầu khó đáp ứng (đòi nhiều, tin ít ghi hoặc ít có) [đã xác minh số; kết luận là ước lượng]
1. **Yên tĩnh / không gần công trình / không ẩm mốc:** khách nhắc lần lượt 19,7 / 11,9 / 7,5%; tin đăng gần như không bao giờ tự nói (1–2% và dưới 1%). Đây là yêu cầu khách nước ngoài (26,7% yêu cầu yên tĩnh so với 10,2% khách Việt) mà môi giới hiếm khi trả lời trước.
2. **Thú cưng:** 11% khách nhắc, chỉ 5,5% tin cho nuôi.
3. **Wifi:** 19,6% khách nhắc (nước ngoài 28%), chỉ 6% tin tách được wifi là tiện ích.
4. **Chỗ làm việc:** 12,6% khách nhắc, chỉ 4,6% tin group có nhắc (11,2% Nhà Tốt).
5. **Bếp riêng:** 25% khách nhắc so với 16,5% tin có bếp.
6. **Chỗ để ô tô:** 5,4% khách nhắc (Việt 9,4%); tin có «chỗ để xe» chung 9,1%, không phân biệt ô tô với xe máy.
7. **Khoanh vùng:** 10,6% khách không ghi tên khu, chỉ khoanh trên bản đồ → môi giới phải trả lời theo vị trí chính xác, nhưng tin đăng chỉ có địa chỉ chữ.

## 5. Danh sách câu hỏi nên trả lời sẵn khi đăng căn (xếp theo mức quan trọng)

Mức quan trọng = số khách hỏi (cột đầu). Dấu ★ = tin đăng hiện đang ghi quá ít so với khách hỏi (khoảng trống lớn).

| # | Câu khách muốn biết | % khách nhắc | Tin đăng đã trả lời | Ghi chú |
|---|---|---|---|---|
| 1 | ★ Thuê tối thiểu bao lâu? Có thuê ngắn 1–3 tháng được không? | 56 (nước ngoài 65) | 27–31 | khoảng trống lớn nhất |
| 2 | ★ Bao giờ vào ở được? Căn trống từ ngày nào? | 37 | 23–38 | |
| 3 | Có ảnh / video thật của đúng căn không? (kèm giá) | 30 | – | thẻ căn đã bắt buộc ảnh |
| 4 | ★ Bếp riêng, nấu ăn được không? | 25 | 17–28 | |
| 5 | ★ Cách biển bao xa (số phút đi bộ)? | 23 | 20–26 | khoảng cách thực, không chỉ «gần biển» |
| 6 | Nội thất những gì? | 21 | 62–71 | đã đủ |
| 7 | Ánh sáng, cửa sổ, hướng? | 20 | 26–30 | |
| 8 | ★ Có yên tĩnh không? (gần quán, công trình, hẻm ồn?) | 20 / 12 | 10–16 / 1–2 | |
| 9 | ★ Wifi có sẵn không? (tốc độ, nhà mạng) | 20 | 6–14 | |
| 10 | Máy giặt riêng hay chung? | 20 | 20–28 | |
| 11 | Ban công? | 18 | 19–26 | |
| 12 | ★ Điều hòa? | 14 | 6–12 | |
| 13 | Hồ bơi, gym trong toà? | 14 | 10–14 | |
| 14 | ★ Có chỗ làm việc không? | 13 | 5–11 | |
| 15 | View gì? | 12 | 12–18 | |
| 16 | ★ Cho nuôi thú cưng không? | 11 | 10 (cho 5,5) | |
| 17 | Vị trí chính xác (ghim bản đồ)? | 10 | – | |
| 18 | ★ Giá điện, nước, phí khác? Giá đã gồm gì? | 10 | 8–11 (tách 2,6) | |
| 19 | Tầng mấy? Có thang máy? | 10 / 2 | 12–19 | |
| 20 | Cọc mấy tháng? | 9 | 14–16 | |
| 21 | ★ Không ẩm mốc? | 7,5 | 0,3–0,6 | |
| 22 | Chỗ để ô tô, xe máy? | 5 / 4 | 5–14 | |
| 23 | Cho đăng ký tạm trú? Xuất hoá đơn? Hợp đồng ra sao? | 3 / 0,4 / 8 | 1–5 / 0,3 / 6–8 | thấp nhưng người nước ngoài hỏi nhiều |

## 6. Gợi ý cho trường nhập căn của TrueNest

### 6.1 Thẻ căn hiện có (đã đọc `db/listing_rules.py`, `listings/listing_codes.py`)
- **Bắt buộc để đăng:** giá, điện thoại, quận, ảnh, số phòng ngủ, số phòng tắm, loại nhà, nội thất, ngày trống, thuê tối thiểu (`min_lease_months`), cọc (`deposit_months`), thú cưng (`pet_policy`).
- **Có nhưng không bắt buộc:** diện tích, tầng, phí quản lý, hướng ban công, giá điện/nước (kèm đơn vị), tiện ích (18 mã: hồ bơi, gym, chỗ đậu xe, ban công, an ninh, wifi, bếp, điều hoà, dọn phòng, thang máy, máy giặt, máy sấy, sân thượng, vườn, bồn tắm, spa, BBQ…), điểm nổi bật, view (10 mã), loại hợp đồng, `foreigner_ok`, `ev_policy`, `alley_info`, mốc khu vực.

### 6.2 Đối chiếu với khách đòi [đã xác minh phần đếm; đề xuất là ý kiến]

| Yêu cầu của khách | Thẻ căn đã có? | Đề xuất |
|---|---|---|
| Thời hạn thuê, ngày vào, thú cưng, cọc | **Đã bắt buộc** (4 trường) | Giữ. Hai trường «thuê tối thiểu» và «ngày trống» là hai câu nhiều khách hỏi nhất: kiểm tin cũ chưa ghi (bắt MG hỏi lại khi cập nhật). |
| Bếp | Có mã `kitchen` | Tách «bếp riêng» khỏi «có bếp»: 25% khách nhắc, 17% tin ghi. Tự điền khi tin có chữ «bếp riêng / full kitchen», hỏi một lần khi thiếu. |
| Wifi, điều hoà | Có mã `wifi`, `ac` | Tự điền từ mô tả (chỉ 6% tin có mã), không cần hỏi thêm. |
| Yên tĩnh, không ẩm mốc, không gần công trình, ánh sáng | Chỉ có «điểm nổi bật» chữ tự do; khách bên đọc thì có 9 khoá `softreq` | Thêm 3 ô chọn nhanh «Có / Không / Không rõ» trong màn xác nhận căn (yên tĩnh · không ẩm mốc · không gần công trình). Chiều ngược lại đã có: khách đòi → MG trả lời theo từng căn; làm sẵn ở bước đăng sẽ bớt một vòng hỏi. |
| Chỗ làm việc | Có `workspace` trong softreq, không có trên thẻ căn | Thêm mã tiện ích `workspace` (bàn làm việc). 12,6% khách nhắc, tin ghi 5–11%. |
| Chỗ để ô tô | Mã `parking` chung | Tách `parking_car` / `parking_moto`: khách Việt 9,4% hỏi ô tô; tin hiện chỉ ghi «chỗ để xe». |
| Giá điện, nước, wifi, quản lý (đã gồm gì) | Có `electricity_price`, `water_price` + đơn vị `included`; `management_fee`; **không có wifi/vệ sinh** | Thêm một ô «Giá đã gồm» (điện / nước / wifi / vệ sinh / quản lý). Trường tương ứng của Radar chỉ có ở 2,6% tin; đây là chỗ MG hiếm điền nhất. |
| Đăng ký tạm trú, xuất hoá đơn | Không có | Thêm hai mặc định theo MG (như `listing_defaults`: cọc / thuê tối thiểu / thú cưng / ngày trống): «cho đăng ký tạm trú» và «xuất hoá đơn / VAT». Tạm trú 3,2% khách nhắc (đủ ngưỡng 1% của REQFIELDS), hoá đơn 0,4% (dưới ngưỡng, chỉ để hiển thị). |
| Ảnh/video, vị trí chính xác | Ảnh bắt buộc; có địa chỉ + ghim ở phía khách | Thêm đường «gửi video ngắn» tuỳ chọn (30% khách xin ảnh/video kèm giá); ghim vị trí ở thẻ căn cho khách khoanh bản đồ (10,6%). |
| Số khách / hộ (cặp đôi, gia đình có trẻ, ở một mình) | Không có | Không cần trên thẻ căn. Chỉ là điều kiện của khách. |
| Gần trường học, gần trung tâm / cầu Rồng | Không có (chỉ mốc khu vực) | **[chưa kiểm]** khả năng tự điền từ toạ độ căn (repo có thư mục `geo/`, chưa kiểm dùng được): chỉ 2,3% và 7,8% khách nhắc, để sau. |

### 6.3 Phía bộ đọc yêu cầu khách của TrueNest: chưa đọc được
Những thứ khách hay nhắc mà `parse_client_request`, `softreq`, `request_fields` hiện không rút ra: **cọc** (8,7%), **giá điện nước/bao gồm gì** (10,2%), **hợp đồng** (8,0%), **tạm trú/giấy tờ** (3,2%), **xin ảnh/video** (29,5%), **xin vị trí chính xác** (10,4%), **khoanh khu trên ảnh/bản đồ** (10,6%), **gần trung tâm / sông Hàn / cầu Rồng** (7,8%), **gia đình có trẻ** (8,5%), **ở một mình** (7,8%), **ở ghép / phòng riêng** (6,2%), **gần trường học** (2,3%), **thương lượng giá** (1,1%). Đọc **một phần**: chỗ để ô tô (29%), an ninh (30%), chỗ làm việc (33%), view (32%), phòng tắm (48%), ngày vào (54%), gần chợ/siêu thị (56%), ánh sáng (57%).
Ghi chú REQFIELDS 29/11: «mức trần cọc» đo 0%, nên cọc không nên làm bộ lọc cứng; nhưng 8,7% khách nhắc tới cọc (theo ghi chú REQFIELDS, các bài hay gặp là «không cần cọc»), đủ lý do hiển thị để môi giới trả lời.
**[chưa kiểm]** Không biết các khoá chưa đọc có làm môi giới mất khách hay không; chỉ biết tần suất khách nêu.

## 7. Độ tin cậy

**[đã xác minh]** (đo và chạy lại ra đúng số bằng `measure.py`)
- 1.582 bài cầu riêng biệt, tần suất từng chủ đề, số yêu cầu mỗi bài, ngân sách theo số phòng, khu, phân khúc giá.
- Độ chính xác từ khoá 95,5% trên 221 lần gán (kiểm tay 58 bài); độ phủ 92,1%; 3,3% bài lọt qua bộ lọc không phải yêu cầu thuê.
- Nhãn ngôn ngữ khớp 97,7% nhãn AI của Radar.
- Phân khúc giá: cỡ mỗi nhóm 234–303 bài, sai số lấy mẫu của mỗi % khoảng ±5–6 điểm (nhóm ≤7 triệu và 3 phòng trở lên rộng hơn).

**[thiếu bằng chứng]**
- **Câu khách thực sự hỏi môi giới** (trong chat, trong bình luận dưới tin cho thuê): Radar chưa kéo bình luận dưới tin cho thuê; `post_comments` toàn là bình luận dưới bài hỏi chung. Danh sách câu hỏi ở mục 5 suy ra từ **yêu cầu khách ghi trong bài**, không phải từ hội thoại. Lệnh mới: kéo bình luận dưới ~500 tin cho thuê hoặc xin 50 hội thoại môi giới–khách thật của pilot.
- Khách thuê qua Zalo/WhatsApp (không lên group Facebook) không nằm trong dữ liệu; hành vi có thể khác.
- Khách Việt/nước ngoài tách theo **ngôn ngữ bài**, không phải quốc tịch (môi giới Việt đăng giúp khách Tây/Hàn nằm ở nhóm Việt).

**[chưa kiểm]**
- Đổi theo mùa/theo năm: bài cầu trải 27 tháng, chưa tách 2024/2025/2026.
- Lead trên D1 của Radar (khác bản chép 28/11?).
- Khách hỏi chủ đề nào thì **chốt thuê** nhiều hơn (cần nối với deal của TrueNest).
- Mẫu tay 60 bài chỉ đọc 420 ký tự đầu; phần sau bị loại khỏi mẫu số.

## 8. Cách chạy lại
```
python docs/research/renter-questions-2026-12-10/measure.py \
    --radar D:/TrueNest/radar-backup-2026-11-28 \
    --nhatot D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db \
    --out docs/research/renter-questions-2026-12-10/results.json
```
Chạy từ thư mục gốc repo TrueNest (script gọi bộ đọc của TrueNest), mất khoảng 4 phút. Kết quả tổng hợp: `results.json` (chỉ số, không có chữ bài viết, tên hay số điện thoại). `rules.py` giữ 44 mẫu từ khoá. `check_labels.py` + `manual_check.json` tính độ chính xác từ nhãn tay (mẫu bài không đưa vào repo vì chứa chữ thật; tạo lại bằng `--dump-sample`).
