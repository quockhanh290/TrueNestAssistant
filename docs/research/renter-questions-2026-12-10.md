# Khách thuê hỏi và đòi gì khi tìm nhà ở Đà Nẵng (10/12/2026)

Câu hỏi của Khanh: «khi đăng một căn nhà cho thuê thì nên trả lời sẵn những câu hỏi nào của khách thuê?» và «khách thuê thường đưa ra những yêu cầu gì?».
Dữ liệu: bài «cần thuê» thật do Radar thu từ các group Facebook, đối chiếu với tin cho thuê Nhà Tốt, tin cho thuê trong group Facebook, và bộ đọc yêu cầu khách của chính TrueNest.
Mỗi kết luận gắn một trong ba nhãn: **[đã xác minh]** (đã đo, chạy lại ra đúng số) · **[thiếu bằng chứng]** (không có dữ liệu để kết luận) · **[chưa kiểm]** (chưa ai đo).

## 1. Tóm tắt trong 10 dòng

1. **[đã xác minh]** Có 1.485 bài «cần thuê» riêng biệt, đăng từ 30/10 tới 29/11/2026 trong 19 group, tức **chỉ giai đoạn hệ quét hiện tại của Radar chạy** (từ 30/10; Radar còn chạy trước đó bằng hệ cũ, xem mục 2.1). Khách đòi nhiều hơn tin đăng ghi: mỗi bài trung vị 3 yêu cầu ngoài các trường cơ bản (trung bình 4,28), khách nước ngoài trung bình 5,1, khách Việt 3,1.
2. **[đã xác minh]** Câu khách hỏi/đòi nhiều nhất là **thời hạn thuê** (57% bài nhắc, khách nước ngoài 65%) và **ngày vào ở** (37%). Thời hạn thuê là thứ tin đăng ghi ít: chỉ 27–31% tin đăng có nhắc.
3. Tiếp theo là **bếp** (24%), **gần biển** (23%), **nội thất** (22%), **ánh sáng/cửa sổ** (20%), **wifi** (19%), **yên tĩnh** (19%), **máy giặt** (19%), **ban công** (17%).
4. **[đã xác minh]** Khoảng trống lớn nhất giữa «khách đòi» và «tin ghi»: thời hạn thuê (57% so với 27–31%), «không gần công trình / ồn» (12% so với 1–2%), «không ẩm mốc» (7,2% so với 0,3–0,5%), bếp riêng (24% so với 17,5% tin group), điều hòa (14% so với 7% tin group), chỗ làm việc (12,4% so với 4,8% tin group), wifi (19% so với 10–14%).
5. **[đã xác minh]** 29% bài khách xin «gửi ảnh/video kèm giá», 10,5% xin vị trí chính xác (ghim), và thêm 10,2% **không ghi tên khu mà khoanh vùng trên ảnh/bản đồ** («khu như hình»). Chỉ 46% bài đọc ra được khu vực bằng chữ.
6. **[đã xác minh]** TrueNest đã đọc tốt: bếp, wifi, ban công, điều hòa, hồ bơi, máy giặt, nội thất, yên tĩnh, không ẩm mốc (95–100% bài nhắc đến; máy giặt 94,7%). **Chưa đọc được gì**: cọc, giá điện nước/phí, hợp đồng, hóa đơn, đăng ký tạm trú, trường học, gần trung tâm, gia đình có trẻ em, ở một mình, ở ghép/phòng riêng, xin ảnh/vị trí/bảng giá.
7. Ngân sách trung vị theo số phòng (triệu đồng/tháng): studio 7,5 · 1 phòng 11 · 2 phòng 17 · 3 phòng trở lên 25 (mỏng: 43 bài).
8. Khu hay xin: phường Ngũ Hành Sơn 26,4%, An Hải 17,2%, Sơn Trà 14,7%, Hải Châu 9,9% (tính trên toàn bộ 1.485 bài, trong đó chỉ 46% nêu khu).

## 2. Nguồn dữ liệu và cỡ mẫu

| Nguồn | Có gì | Cỡ mẫu | Thời gian |
|---|---|---|---|
| Radar `sweep.db`, bảng `stories` (bản chép `radar-backup-2026-11-28`) | bài Facebook, cờ `is_demand` của Radar | 408.456 bài; 2.866 bài cờ «cần thuê», bỏ 116 bài đăng trước mốc → 2.750 → 2.589 qua bộ lọc `is_renter_request` của TrueNest → **1.485 bài riêng biệt** (bỏ trùng 140 ký tự đầu) | bài cầu đăng 30/10 – 29/11/2026, 19 group |
| Radar `insights.db`, `demand_post_comments` | bình luận dưới bài cầu | chỉ tính bình luận dưới bài cầu đăng sau mốc: 25.380 bình luận / 1.810 bài (trước khi lọc 29.656 / 1.922); 589 bình luận có dấu «?» | kéo 31/10 – 29/11/2026 |
| Radar `insights.db`, `post_comments` | bình luận dưới bài hỏi chung | 4.835 / 340 bài, 304 bài là bài hỏi chung, **không phải tin cho thuê** | 10–11/2026 |
| Radar `analysis.db`, `lead_analysis` | nhãn AI sẵn của Radar (ngôn ngữ, ngân sách…) | 6.040 lead; chỉ dùng để kiểm nhãn ngôn ngữ | tới 11/2026 |
| Radar `supply.db`, `supply_items` | tin cho thuê đã tách trường, không trùng | 74.026 tin thuê đăng sau mốc (trước khi lọc 74.325; trong 396.184 dòng) | 30/10 – 29/11/2026 |
| Nhà Tốt `nhatot-evidence.db` (mở `mode=ro`) | tin cho thuê Nhà Tốt, tiêu đề + mô tả | **8.076** tin, **không cắt** | 10/07 – 12/10/2026: **không trùng giai đoạn** Radar (hết trước mốc 18 ngày); cắt theo mốc sẽ mất cả nguồn |
| tin cho thuê trong group Facebook (cùng `sweep.db`) | bài `LISTING`, đăng sau mốc (bản trước: từ 01/09/2026), bỏ trùng | 82.531 bài riêng biệt (bản trước 82.726), lấy mẫu ngẫu nhiên 20.000 | 30/10 – 29/11/2026 |
| `DanangRental\rental-leads\hidden_files\fb-raw-archive` (thư mục Radar trên máy này) | 20.652 bài thô 18 group | chỉ ~106 bài hỏi nhà ở theo bộ phân loại của Radar | 12/07 – 13/10/2026 |

Ghi chú nguồn:
- Thư mục `DanangRental\` trên máy này chỉ giữ kho bài thô 20.652 bài (quá ít bài khách, ~0,5%) và Nhà Tốt. Nguồn bài cầu đủ cỡ nằm ở bản chép DB của Radar (`D:\TrueNest\radar-backup-2026-11-28`), cùng nguồn mà phiên REQFIELDS 29/11 đã dùng (lúc đó 1.256 bài riêng biệt; bản 10/12 đầu tiên 1.582 vì dữ liệu tới 29/11; nay 1.485 vì chỉ lấy giai đoạn hệ quét hiện tại chạy).
- Bản chép có tệp `sweep.db-wal` / `supply.db-wal`; mở `immutable=1` thì SQLite **không đọc** phần nằm trong WAL. Bản trước cũng mở như vậy nên hai bản so được với nhau. **[chưa kiểm]** WAL có chứa bài chưa gộp vào DB hay không.
- Mọi DB mở chỉ đọc (`mode=ro&immutable=1`). Không chạy AI, không dùng khoá API: chi phí 0 đồng.
- Radar còn một bảng lead trên D1 (đám mây, khoảng 267 lead mỗi 7 ngày) mà máy này không đọc được. **[chưa kiểm]** số trên D1 có khác bản chép 28/11 hay không.

### 2.1 Chỉ dùng giai đoạn hệ quét hiện tại chạy (Khanh yêu cầu 10/12) [đã xác minh]

**Vì sao:** bài đăng trước khi Radar chạy không phải bài Radar bắt được lúc vừa đăng, mà là bài lần chạy đầu cuộn ngược lại thu; số đó phụ thuộc vào việc cuộn được bao xa, không phản ánh nhu cầu của tháng đó.

**Mốc = lần chạy đầu tiên của hệ quét hiện tại (RentalLeadRadar): 30/10/2026 16:49:36 giờ Việt Nam**, lấy từ `min(runs.started_at)` trong `sweep.db` (bảng nhật ký chạy, 20.988 lượt).

**Sửa 10/12 tối: đây KHÔNG phải lần chạy đầu của Radar.** 30/10 là ngày dựng hệ quét hiện tại (`radar-src/sweep/README.md`: «Dựng 2026-10-30 … port đủ 3 món của demand pulse cũ»); cả 5 DB của bản chép 28/11 (sweep, supply, insights, analysis, notify) đều bắt đầu 30/10, và bộ dọn dữ liệu đang giữ hết nên không phải bị xoá. Trước đó Radar chạy bằng hệ «demand pulse» cũ:
- **[đã xác minh]** Bản chép `D:\RentInDanang\_scratch\pulse_fix\pulse_copy_20261018.db`: quét từ 11/10/2026 10:11 tới 18/10/2026 13:20 giờ VN, 85.925 bài trong 21 group (82.140 tin cho thuê, 773 bài loại «demand»). Bài tìm thuê đăng từ lần quét đầu (bỏ bài cuộn ngược): 693 → 440 qua bộ lọc `is_renter_request` của TrueNest → **287 bài riêng biệt** sau bỏ trùng.
- **[thiếu bằng chứng]** Dữ liệu hệ cũ từ 18/10 tới 30/10: không có trên máy này (có thể còn trên VPS).
- **Bài này KHÔNG gộp 287 bài đó**: mọi số trong bài vẫn chỉ từ hệ quét hiện tại (1.485 bài). Khanh duyệt 10/12 gộp tin tìm thuê của hệ cũ (chỉ tin tìm thuê, tin cho thuê cũ không dùng); đã gộp ở mẫu bản tin thị trường (`ui/market-bulletin-2026-12-10/`, nhánh `claude/market-bulletin-mock`, 1.759 bài), số ngân sách đổi dưới 2 điểm. **[chưa kiểm]** Chạy lại bài này với dữ liệu gộp: hai hệ phân loại «demand» bước đầu khác nhau, chưa đo lệch.

Bằng chứng mốc của hệ quét hiện tại:
- `min(stories.first_seen_at)` = 30/10/2026 16:50:06, 30 giây sau lượt chạy đầu; không bài nào có `first_seen_at` rỗng.
- 20 group có lượt chạy đầu trong 30/10 16:49–17:08; group thứ 21 bắt đầu 01/11 18:54.
- Hai cột thời điểm thu (`runs.started_at`, `stories.first_seen_at`) ghi **giờ Việt Nam**, còn `creation_time` là giờ UTC: khoảng cách nhỏ nhất `first_seen_at − creation_time` trên cả 408.456 bài là 25.204 giây ≈ 7 giờ, đúng độ lệch múi giờ. Mọi khoảng cách dưới đây đã trừ 7 giờ.
- `supply.db.first_seen_date` cũng bắt đầu 30/10/2026; bình luận bài cầu kéo từ 31/10/2026.

**Bài cầu theo tháng đăng** (1.582 bài riêng biệt của bản trước): 08/2024: 1 · 10/2024: 1 · 03/2026: 1 · 07/2026: 2 · 08/2026: 1 · 09/2026: 4 · 10/2026: 132 · 11/2026: 1.440. **Theo ngày thu**: tất cả 1.582 bài thu trong 30/10 – 29/11/2026, không bài nào thu trước mốc.

**Khoảng cách từ lúc đăng tới lúc thu:**

| | < 1 ngày | 1–3 ngày | 3–7 ngày | 7–30 ngày | ≥ 30 ngày |
|---|---|---|---|---|---|
| 99 bài đăng **trước** mốc | 14 | 24 | 21 | 27 | 13 |
| 1.483 bài đăng **sau** mốc | 1.475 | 6 | 2 | 0 | 0 |

Bài đăng sau mốc: trung vị 0,2 giờ, p90 1,5 giờ, p99 12 giờ, lâu nhất 116 giờ. Bài đăng trước mốc: 85/99 thu trễ từ 1 ngày trở lên, 56 bài thu ngay trong ngày 30–31/10 (lần cuộn đầu). Đó là dấu hiệu bài cuộn ngược.

(1.483 là số khi bỏ trùng trên cả tập rồi mới cắt; `measure.py --since radar` cắt trước rồi bỏ trùng, nên được 1.485: 2 bài có bản đăng lại sau mốc được giữ.)

**Ghi chú về số bài mỗi ngày:** ngày 30/10 và 31/10 chỉ có 27 và 28 bài, từ 01/11 trở đi 34–74 bài mỗi ngày. Hai ngày đầu có thể chưa thu đủ. **[chưa kiểm]** Cắt từ 01/11 thì còn khoảng 1.440 bài; chưa chạy lại với mốc này.

**Trước / sau khi cắt** (số chính; đánh dấu khi đổi quá 3 điểm %):

| Chỉ số | Trước (08/2024 – 11/2026) | Sau (từ mốc Radar) | Đổi > 3 điểm? |
|---|---|---|---|
| Bài cầu riêng biệt / group | 1.582 / 20 | 1.485 / 19 | |
| Tiếng Việt / ngoại ngữ | 42,2% / 57,8% | 42,5% / 57,5% | không |
| Top 10 chủ đề | thời hạn 56,4 · ngày vào 36,5 · xin ảnh 29,5 · bếp 25,0 · gần biển 23,3 · nội thất 21,4 · ánh sáng 20,2 · yên tĩnh 19,7 · wifi 19,6 · máy giặt 19,5 | thời hạn 56,9 · ngày vào 36,8 · xin ảnh 29,2 · bếp 24,4 · gần biển 23,0 · nội thất 21,6 · ánh sáng 19,8 · **wifi 19,3 · yên tĩnh 19,2** · máy giặt 19,0 | không (lệch nhiều nhất 0,6 điểm; wifi và yên tĩnh đổi chỗ 8–9) |
| Ngân sách trung vị studio / 1 / 2 / 3+ phòng (triệu) | 7,5 / 10,4 / 17 / 26 | 7,5 / **11** / 17 / 25 (3+ mỏng: 43 bài) | 1 phòng tăng 0,6 triệu |
| Khu: Ngũ Hành Sơn / An Hải / Sơn Trà / Hải Châu | 26,5 / 17,1 / 14,6 / 10,1 | 26,4 / 17,2 / 14,7 / 9,9 | không |
| Có nêu khu | 46,3% | 46,2% | không |
| Yêu cầu tuỳ chọn trung bình: tất cả / Việt / ngoại ngữ | 4,34 / 3,21 / 5,16 | 4,28 / 3,15 / 5,11 | không |

**Không số chính nào đổi quá 3 điểm %.** Cắt bỏ 6% số bài nhưng không đổi kết luận. Nhóm «tin rao ghi nhiều, khách ít hỏi» ở trang trực quan có thêm «Ánh sáng, cửa sổ», vì mức chênh của nó vượt ngưỡng 10 điểm (9,8 lên 10,2 điểm). Kết quả cũ giữ ở `results-full-2024.json`.

### Cách đếm
- **Từ khoá, không dùng AI** (`rules.py`, 44 chủ đề, đã bỏ dấu tiếng Việt, gồm tiếng Anh). «% bài nhắc» = bài có nhắc tới chủ đề, không có nghĩa bài *bắt buộc* chủ đề đó. Ví dụ «nội thất» tính cả bài đòi nhà **không** nội thất.
- **Khách Việt / nước ngoài = ngôn ngữ của bài viết**, không phải quốc tịch. Bài tiếng Việt có nhiều trường hợp môi giới đăng giúp khách Hàn, Tây. Có 631 bài tiếng Việt (42,5%) và 854 bài ngoại ngữ (57,5%, chủ yếu tiếng Anh, vài bài tiếng Nga). Nhãn ngôn ngữ khớp 97,7% (1.451/1.485) với nhãn AI sẵn của Radar.
- Các trường lấy từ bộ đọc của TrueNest (`broker_clients.client_request.parse_client_request`, `db.softreq`, `db.request_fields`): ngân sách, số phòng, loại nhà, khu.
- **Kiểm tay 60 bài** (bốc ngẫu nhiên, seed 11), mỗi bài đọc 420 ký tự đầu: 58 bài là yêu cầu thuê thật, **2 bài (3,3%) không phải** (một bài mở nhà hàng, một bài tìm nguyên tòa nhà). Trên 221 lần gán chủ đề kiểm được: **đúng 95,5%** (211/221). Bỏ sót 18 chủ đề mà người chấm thấy rõ: độ phủ **92,1%**. Phần nằm ngoài 420 ký tự đầu không kiểm được nên không tính. Điểm yếu: «xin vị trí chính xác» (3/6 sai ở bản đầu, đã siết luật, chưa kiểm tay lại) và «người nước ngoài» (2/3 sai: bài chỉ nói «gần cộng đồng expat»). Nhãn tay: `docs/research/renter-questions-2026-12-10/manual_check.json`. Mẫu 60 bài này bốc từ tập 1.582 bài của bản trước; độ chính xác đo cho luật từ khoá nên vẫn dùng được, nhưng **[chưa kiểm]** lại riêng trên tập 1.485 bài.

## 3. Khách thuê thường đưa ra những yêu cầu gì

### 3.1 Tần suất (% trên 1.485 bài «cần thuê»)

| Yêu cầu | Tất cả | Khách Việt | Khách nước ngoài | TrueNest đọc được* |
|---|---|---|---|---|
| Thời hạn thuê (dài hạn, 3 tháng, 1 năm…) | **56,9** | 45,5 | 65,3 | 87% |
| Ngày vào ở | 36,8 | 24,1 | 46,1 | 54% |
| Xin ảnh/video (kèm giá) | 29,2 | 22,2 | 34,4 | 0% |
| Bếp (bếp riêng, nấu ăn) | 24,4 | 14,1 | 32,1 | 100% |
| Gần biển | 23,0 | 14,4 | 29,3 | 81% |
| Nội thất (đủ/cơ bản/trống) | 21,6 | 21,6 | 21,7 | 98% |
| Ánh sáng, cửa sổ, thoáng | 19,8 | 18,7 | 20,6 | 55% |
| Wifi / internet | 19,3 | 7,4 | 28,0 | 100% |
| Yên tĩnh | 19,2 | 9,5 | 26,3 | 97% |
| Máy giặt | 19,0 | 10,8 | 25,1 | 95% |
| Ban công | 17,3 | 10,0 | 22,7 | 100% |
| Điều hòa | 13,7 | 9,5 | 16,9 | 100% |
| Hồ bơi / gym | 13,5 | 7,4 | 17,9 | 100% |
| Chỗ làm việc / bàn làm việc | 12,4 | 10,5 | 13,8 | 32% |
| View (biển, sông, thành phố) | 12,4 | 7,8 | 15,8 | 32% |
| Không gần công trình, không ồn | 11,9 | 6,8 | 15,7 | 77% |
| Thú cưng (có chó/mèo) | 10,8 | 11,6 | 10,3 | 76% |
| Xin vị trí chính xác / ghim | 10,5 | 4,3 | 15,1 | 0% |
| Khoanh khu trên ảnh/bản đồ thay vì ghi tên khu | 10,2 | 6,3 | 13,0 | 0% |
| Cặp đôi | 10,2 | 6,2 | 13,2 | 71% |
| Giá điện, nước, hoá đơn tiện ích | 10,1 | 3,5 | 15,0 | 0% |
| Tầng (cao/thấp/từ tầng N) | 10,0 | 7,8 | 11,6 | 79% |
| Cọc | 8,8 | 5,7 | 11,0 | 0% |
| Gia đình, trẻ em | 8,6 | 8,1 | 8,9 | 0% |
| Phòng tắm (riêng, số lượng) | 8,1 | 5,5 | 10,1 | 46% |
| Hợp đồng (loại, thời hạn) | 8,1 | 9,5 | 7,1 | 0% |
| Gần chợ, siêu thị, quán cà phê | 7,7 | 2,5 | 11,5 | 58% |
| Gần trung tâm / cầu Rồng / sông Hàn / sân bay | 7,7 | 12,4 | 4,2 | 0% |
| Ở một mình | 7,5 | 4,4 | 9,7 | 0% |
| Xin báo giá chi tiết | 7,4 | 4,8 | 9,4 | 0% |
| Không ẩm mốc, không mùi | 7,2 | 5,2 | 8,7 | 99% |
| Ở ghép / phòng riêng | 6,2 | 7,9 | 4,9 | 0% |
| Chỗ để ô tô | 5,4 | 9,5 | 2,3 | 30% |
| Diện tích (m²) | 4,9 | 5,9 | 4,2 | 60% |
| Chỗ để xe (bất kỳ) | 4,2 | 3,3 | 4,9 | 71% |
| Chủ cho người nước ngoài thuê | 3,4 | 5,5 | 1,8 | 98% |
| An ninh, camera | 3,0 | 1,6 | 4,1 | 27% |
| Đăng ký tạm trú, visa, giấy tờ | 3,0 | 2,1 | 3,7 | 0% |
| Gần trường học | 2,4 | 4,3 | 0,9 | 0% |
| Thang máy | 2,2 | 2,4 | 2,0 | 100% |
| Phí quản lý, phí dịch vụ | 1,5 | 1,1 | 1,8 | 0% |
| Thương lượng giá | 1,1 | 1,4 | 0,9 | 0% |
| Xuất hoá đơn / VAT | 0,4 | 1,0 | 0,0 | 0% |
| Sạc xe điện | 0,3 | 0,3 | 0,4 | 100% |

\* «TrueNest đọc được» = trong số bài có nhắc chủ đề, tỉ lệ bài mà bộ đọc hiện tại (`parse_client_request` + 9 khoá `softreq` + `request_fields`) rút ra được ít nhất một giá trị tương ứng. **0%** = hệ thống không có bộ đọc cho chủ đề đó. **[đã xác minh]** Sai số bắt nguồn từ cả hai phía (từ khoá gán chủ đề và bộ đọc), nên coi là ước lượng ±vài điểm.

**Các trường cơ bản** (lấy từ bộ đọc của TrueNest, trên 1.485 bài): loại nhà 91,1%; ngân sách 70,0%; số phòng ngủ 62,2%; **khu vực chỉ 46,2%** (Việt 52,9%, nước ngoài 41,2%). Bài nước ngoài hay chỉ gửi ảnh bản đồ, nên khu bị bỏ trống.

### 3.2 Số yêu cầu trên mỗi bài [đã xác minh]

| | Tất cả | Khách Việt | Khách nước ngoài |
|---|---|---|---|
| Số bài | 1.485 | 631 | 854 |
| Yêu cầu «tuỳ chọn» (ngoài giá/phòng/loại nhà/khu, thời hạn, ngày vào): trung bình | **4,28** | 3,1 | 5,1 |
| trung vị | 3 | 2 | 4 |
| p90 | 10 | 8 | 12 |
| Bài không có yêu cầu tuỳ chọn nào | 13,3% | 21,1% | 7,6% |
| Gộp cả 4 trường cơ bản + thời hạn + ngày vào: trung bình / trung vị | 7,9 / 7 | 6,5 / 5 | 8,9 / 8 |

Gần một trong năm bài (275/1.485 = 18,5%) có từ 8 yêu cầu tuỳ chọn trở lên: đây là kiểu bài «danh sách phải có» dài, hầu hết do khách nước ngoài viết.

### 3.3 Theo phân khúc giá (ngân sách tối đa trong bài) [đã xác minh]

| Chủ đề (% bài) | ≤ 7 triệu (n=220) | 7–10 (n=279) | 10–15 (n=261) | > 15 (n=280) |
|---|---|---|---|---|
| Thời hạn thuê | 46 | 65 | 64 | 66 |
| Nội thất | 20 | 23 | 27 | 29 |
| Bếp | 29 | 35 | 29 | 23 |
| Wifi | 17 | 30 | 23 | 19 |
| Máy giặt | 16 | 29 | 28 | 19 |
| Ban công | 20 | 29 | 20 | 15 |
| Yên tĩnh | 16 | 23 | 27 | 22 |
| Thú cưng | 7 | 11 | 14 | 17 |
| Chỗ để ô tô | 4 | 7 | 7 | 6 |
| Hồ bơi / gym | 2 | 10 | 17 | 25 |
| View | 6 | 15 | 15 | 17 |
| Giá điện nước | 8 | 18 | 15 | 10 |
| Số yêu cầu tuỳ chọn trung bình | 3,8 | 5,4 | 5,2 | 5,0 |

Khách ngân sách 7–10 triệu đòi nhiều nhất (5,4 yêu cầu); khách dưới 7 triệu đòi ít nhất. Thú cưng và hồ bơi tăng theo giá; giá điện nước được quan tâm nhất ở nhóm 7–10 triệu.

### 3.4 Ngân sách theo số phòng [đã xác minh] (triệu đồng/tháng; bộ đọc ngân sách của TrueNest; bỏ 4 bài ngoài khoảng 1–100 triệu)

| Số phòng | n | p25 | Trung vị | p75 | Việt (n, trung vị) | Nước ngoài (n, trung vị) |
|---|---|---|---|---|---|---|
| Studio | 161 | 6,0 | **7,5** | 10,0 | 43, 7,0 | 118, 7,6 |
| 1 phòng ngủ | 322 | 9,0 | **11,0** | 15,0 | 95, 10,0 | 227, 11,0 |
| 2 phòng ngủ | 160 | 12,0 | **17,0** | 25,0 | 69, 16,0 | 91, 18,0 |
| 3 phòng trở lên | 43 (mỏng) | 20,0 | **25,0** | 32,5 | 20, 27,5 (mỏng) | 23, 25,0 (mỏng) |

Hai phía Việt/nước ngoài cùng mặt bằng giá; khác biệt nhỏ hơn độ phân tán trong từng nhóm. Cỡ mẫu 3 phòng trở lên nhỏ (n=43, «mỏng»; tách Việt 20 / nước ngoài 23 bài, dưới 30 mỗi nhóm), đọc như gợi ý.

### 3.5 Khu khách hay xin [đã xác minh] (% trên 1.485 bài; chỉ 686 bài = 46,2% nêu khu)

| Phường (theo đơn vị hành chính 2025 trong bộ đọc) | Tất cả | Khách Việt | Khách nước ngoài |
|---|---|---|---|
| Ngũ Hành Sơn | 26,4 | 25,7 | 26,9 |
| An Hải | 17,2 | 15,1 | 18,7 |
| Sơn Trà | 14,7 | 16,3 | 13,6 |
| Hải Châu | 9,9 | 16,0 | 5,4 |
| Hội An | 3,4 | 2,1 | 4,3 |
| Thanh Khê | 1,1 | 2,2 | 0,4 |
| Hoà Cường | 1,1 | 2,2 | 0,2 |
| Hoà Xuân | 0,9 | 1,4 | 0,6 |
| Cẩm Lệ | 0,9 | 1,4 | 0,5 |

Theo quận: Sơn Trà 27,2%, Ngũ Hành Sơn 26,4%, Hải Châu 10,4%, Hội An 3,5%, Cẩm Lệ 1,5%, Thanh Khê 1,1%, Liên Chiểu 0,9%. Khách nước ngoài tập trung vùng biển (Ngũ Hành Sơn + Sơn Trà = 53%), Hải Châu chỉ 5,5%; khách Việt chia đều hơn (Hải Châu 17%). Tên khu quen miệng khách (Mỹ An, An Thượng, Mỹ Khê, Phước Mỹ…) nằm trong các phường trên; bộ đọc đã gộp.

## 4. Đối chiếu với tin cho thuê: khách đòi, tin có ghi không

«Tin nhắc» = % tin có nhắc tới chủ đề trong chữ tiêu đề + mô tả (không có nghĩa là căn **có** tiện ích; chỉ là tin có trả lời chủ đề đó). Cột cuối lấy từ trường đã tách của Radar trên 74.026 tin thuê không trùng, đăng sau mốc Radar. Nhà Tốt là tin 10/07 – 12/10/2026, khác giai đoạn với bài cầu.

| Chủ đề | Khách nhắc | Nhà Tốt nhắc (n=8.076) | Group FB nhắc (n=20.000) | Trường đã tách (74.026 tin) |
|---|---|---|---|---|
| Thời hạn thuê | **56,9** | 30,6 | 26,8 | 7,5 (`contract_term`) |
| Ngày vào ở | 36,8 | 23,1 | 38,4 | 29,1 (`availability`) |
| Nội thất | 21,6 | 70,9 | 61,9 | 53,8 (đầy đủ) |
| Bếp | 24,4 | 28,1 | 17,5 | 16,4 |
| Gần biển | 23,0 | 20,1 | 25,6 | 12,8 (`beach_distance`) |
| Ánh sáng, cửa sổ | 19,8 | 30,0 | 26,3 | – |
| Yên tĩnh | 19,2 | 10,5 | 15,8 | – |
| Không gần công trình, ồn | 11,9 | **0,8** | **1,7** | – |
| Không ẩm mốc | 7,2 | **0,3** | **0,5** | – |
| Wifi | 19,3 | 9,9 | 14,3 | 6,0 |
| Máy giặt | 19,0 | 20,1 | 28,1 | 26,4 |
| Ban công | 17,3 | 19,2 | 26,4 | 26,2 |
| Điều hòa | 13,7 | 12,3 | 6,9 | 6,5 |
| Hồ bơi / gym | 13,5 | 10,2 | 14,1 | 13,3 / 5,0 |
| Chỗ làm việc | 12,4 | 11,2 | 4,8 | – |
| View | 12,4 | 12,2 | 17,8 | 5,4 (biển + sông) |
| Thú cưng | 10,8 | 10,4 | 16,9 | 10,2 (cho 5,5 · cấm 4,7) |
| Giá điện, nước, hoá đơn | 10,1 | 7,5 | 11,2 | 2,6 (`price_includes`) |
| Tầng | 10,0 | 18,5 | 17,8 | 11,9 |
| Cọc | 8,8 | 16,3 | 13,4 | 3,3 |
| Phòng tắm | 8,1 | 22,7 | 17,3 | – |
| Hợp đồng | 8,1 | 7,7 | 5,8 | – |
| Chỗ để ô tô | 5,4 | 12,0 | 5,0 | – (có chỗ để xe 9,1) |
| Diện tích | 4,9 | 40,0 | 20,9 | – |
| Đăng ký tạm trú, giấy tờ | 3,0 | 1,3 | 5,6 | – |
| Phí quản lý | 1,5 | 4,8 | 6,2 | – |
| Hoá đơn / VAT | 0,4 | 0,3 | 0,4 | – |

**Đọc kết quả [đã xác minh về số, ý nghĩa là suy luận]:**
- Tin đăng ghi dư những thứ khách ít hỏi (diện tích 40%, nội thất 71%, phòng tắm 23%).
- Tin đăng ghi **thiếu** đúng những thứ khách nước ngoài quan tâm: thời hạn thuê, yên tĩnh/không ồn/không công trình, không ẩm mốc, wifi, chỗ làm việc, bếp riêng, điều hoà.
- Khách đòi ít, tin ghi nhiều: diện tích, nội thất, phòng tắm — chỉ cần điền sẵn, không cần hỏi thêm.
- Thú cưng: 10,8% khách nhắc, nhưng chỉ 10% tin nói tới và chỉ 5,5% tin cho nuôi. Với khách có thú cưng nguồn căn rất hẹp, nên đây là trường «hỏi sớm» chứ không là mục phụ.

### Yêu cầu khó đáp ứng (đòi nhiều, tin ít ghi hoặc ít có) [đã xác minh số; kết luận là ước lượng]
1. **Yên tĩnh / không gần công trình / không ẩm mốc:** khách nhắc lần lượt 19,2 / 11,9 / 7,2%; tin đăng gần như không bao giờ tự nói về công trình, ẩm mốc (1–2% và dưới 1%), yên tĩnh thì 10–16%. Đây là yêu cầu khách nước ngoài (26,3% yêu cầu yên tĩnh so với 9,5% khách Việt) mà môi giới hiếm khi trả lời trước.
2. **Thú cưng:** 10,8% khách nhắc, chỉ 5,5% tin cho nuôi.
3. **Wifi:** 19,3% khách nhắc (nước ngoài 28%), chỉ 6% tin tách được wifi là tiện ích.
4. **Chỗ làm việc:** 12,4% khách nhắc, chỉ 4,8% tin group có nhắc (11,2% Nhà Tốt).
5. **Bếp riêng:** 24% khách nhắc so với 16,4% tin có bếp.
6. **Chỗ để ô tô:** 5,4% khách nhắc (Việt 9,4%); tin có «chỗ để xe» chung 9,1%, không phân biệt ô tô với xe máy.
7. **Khoanh vùng:** 10,2% khách không ghi tên khu, chỉ khoanh trên bản đồ → môi giới phải trả lời theo vị trí chính xác, nhưng tin đăng chỉ có địa chỉ chữ.

## 5. Danh sách câu hỏi nên trả lời sẵn khi đăng căn (xếp theo mức quan trọng)

Mức quan trọng = số khách hỏi (cột đầu). Dấu ★ = tin đăng hiện đang ghi quá ít so với khách hỏi (khoảng trống lớn).

| # | Câu khách muốn biết | % khách nhắc | Tin đăng đã trả lời | Ghi chú |
|---|---|---|---|---|
| 1 | ★ Thuê tối thiểu bao lâu? Có thuê ngắn 1–3 tháng được không? | 57 (nước ngoài 65) | 27–31 | khoảng trống lớn nhất |
| 2 | ★ Bao giờ vào ở được? Căn trống từ ngày nào? | 37 | 23–38 | |
| 3 | Có ảnh / video thật của đúng căn không? (kèm giá) | 29 | – | thẻ căn đã bắt buộc ảnh |
| 4 | ★ Bếp riêng, nấu ăn được không? | 24 | 18–28 | |
| 5 | ★ Cách biển bao xa (số phút đi bộ)? | 23 | 20–26 | khoảng cách thực, không chỉ «gần biển» |
| 6 | Nội thất những gì? | 22 | 62–71 | đã đủ |
| 7 | Ánh sáng, cửa sổ, hướng? | 20 | 26–30 | |
| 8 | ★ Wifi có sẵn không? (tốc độ, nhà mạng) | 19 | 6–14 | |
| 9 | ★ Có yên tĩnh không? (gần quán, công trình, hẻm ồn?) | 19 / 12 | 10–16 / 1–2 | |
| 10 | Máy giặt riêng hay chung? | 19 | 20–28 | |
| 11 | Ban công? | 17 | 19–26 | |
| 12 | ★ Điều hòa? | 14 | 7–12 | |
| 13 | Hồ bơi, gym trong toà? | 14 | 10–14 | |
| 14 | ★ Có chỗ làm việc không? | 12 | 5–11 | |
| 15 | View gì? | 12 | 12–18 | |
| 16 | ★ Cho nuôi thú cưng không? | 11 | 10 (cho 5,5) | |
| 17 | Vị trí chính xác (ghim bản đồ)? | 10,5 | – | |
| 18 | ★ Giá điện, nước, phí khác? Giá đã gồm gì? | 10 | 8–11 (tách 2,6) | |
| 19 | Tầng mấy? Có thang máy? | 10 / 2 | 12–19 | |
| 20 | Cọc mấy tháng? | 9 | 13–16 | |
| 21 | ★ Không ẩm mốc? | 7,2 | 0,3–0,5 | |
| 22 | Chỗ để ô tô, xe máy? | 5 / 4 | 5–14 | |
| 23 | Cho đăng ký tạm trú? Xuất hoá đơn? Hợp đồng ra sao? | 3 / 0,4 / 8 | 1–6 / 0,3 / 6–8 | thấp nhưng người nước ngoài hỏi nhiều |

## 6. Gợi ý cho trường nhập căn của TrueNest

### 6.1 Thẻ căn hiện có (đã đọc `db/listing_rules.py`, `listings/listing_codes.py`)
- **Bắt buộc để đăng:** giá, điện thoại, quận, ảnh, số phòng ngủ, số phòng tắm, loại nhà, nội thất, ngày trống, thuê tối thiểu (`min_lease_months`), cọc (`deposit_months`), thú cưng (`pet_policy`).
- **Có nhưng không bắt buộc:** diện tích, tầng, phí quản lý, hướng ban công, giá điện/nước (kèm đơn vị), tiện ích (18 mã: hồ bơi, gym, chỗ đậu xe, ban công, an ninh, wifi, bếp, điều hoà, dọn phòng, thang máy, máy giặt, máy sấy, sân thượng, vườn, bồn tắm, spa, BBQ…), điểm nổi bật, view (10 mã), loại hợp đồng, `foreigner_ok`, `ev_policy`, `alley_info`, mốc khu vực.

### 6.2 Đối chiếu với khách đòi [đã xác minh phần đếm; đề xuất là ý kiến]

| Yêu cầu của khách | Thẻ căn đã có? | Đề xuất |
|---|---|---|
| Thời hạn thuê, ngày vào, thú cưng, cọc | **Đã bắt buộc** (4 trường) | Giữ. Hai trường «thuê tối thiểu» và «ngày trống» là hai câu nhiều khách hỏi nhất: kiểm tin cũ chưa ghi (bắt MG hỏi lại khi cập nhật). |
| Bếp | Có mã `kitchen` | Tách «bếp riêng» khỏi «có bếp»: 24% khách nhắc, 17,5% tin group ghi. Tự điền khi tin có chữ «bếp riêng / full kitchen», hỏi một lần khi thiếu. |
| Wifi, điều hoà | Có mã `wifi`, `ac` | Tự điền từ mô tả (chỉ 6% tin có mã), không cần hỏi thêm. |
| Yên tĩnh, không ẩm mốc, không gần công trình, ánh sáng | Chỉ có «điểm nổi bật» chữ tự do; khách bên đọc thì có 9 khoá `softreq` | Thêm 3 ô chọn nhanh «Có / Không / Không rõ» trong màn xác nhận căn (yên tĩnh · không ẩm mốc · không gần công trình). Chiều ngược lại đã có: khách đòi → MG trả lời theo từng căn; làm sẵn ở bước đăng sẽ bớt một vòng hỏi. |
| Chỗ làm việc | Có `workspace` trong softreq, không có trên thẻ căn | Thêm mã tiện ích `workspace` (bàn làm việc). 12,4% khách nhắc, tin ghi 5–11%. |
| Chỗ để ô tô | Mã `parking` chung | Tách `parking_car` / `parking_moto`: khách Việt 9,5% hỏi ô tô; tin hiện chỉ ghi «chỗ để xe». |
| Giá điện, nước, wifi, quản lý (đã gồm gì) | Có `electricity_price`, `water_price` + đơn vị `included`; `management_fee`; **không có wifi/vệ sinh** | Thêm một ô «Giá đã gồm» (điện / nước / wifi / vệ sinh / quản lý). Trường tương ứng của Radar chỉ có ở 2,6% tin; đây là chỗ MG hiếm điền nhất. |
| Đăng ký tạm trú, xuất hoá đơn | Không có | Thêm hai mặc định theo MG (như `listing_defaults`: cọc / thuê tối thiểu / thú cưng / ngày trống): «cho đăng ký tạm trú» và «xuất hoá đơn / VAT». Tạm trú 3,0% khách nhắc (đủ ngưỡng 1% của REQFIELDS), hoá đơn 0,4% (dưới ngưỡng, chỉ để hiển thị). |
| Ảnh/video, vị trí chính xác | Ảnh bắt buộc; có địa chỉ + ghim ở phía khách | Thêm đường «gửi video ngắn» tuỳ chọn (29% khách xin ảnh/video kèm giá); ghim vị trí ở thẻ căn cho khách khoanh bản đồ (10,2%). |
| Số khách / hộ (cặp đôi, gia đình có trẻ, ở một mình) | Không có | Không cần trên thẻ căn. Chỉ là điều kiện của khách. |
| Gần trường học, gần trung tâm / cầu Rồng | Không có (chỉ mốc khu vực) | **[chưa kiểm]** khả năng tự điền từ toạ độ căn (repo có thư mục `geo/`, chưa kiểm dùng được): chỉ 2,4% và 7,7% khách nhắc, để sau. |

### 6.3 Phía bộ đọc yêu cầu khách của TrueNest: chưa đọc được
Những thứ khách hay nhắc mà `parse_client_request`, `softreq`, `request_fields` hiện không rút ra: **cọc** (8,8%), **giá điện nước/bao gồm gì** (10,1%), **hợp đồng** (8,1%), **tạm trú/giấy tờ** (3,0%), **xin ảnh/video** (29,2%), **xin vị trí chính xác** (10,5%), **khoanh khu trên ảnh/bản đồ** (10,2%), **gần trung tâm / sông Hàn / cầu Rồng** (7,7%), **gia đình có trẻ** (8,6%), **ở một mình** (7,5%), **ở ghép / phòng riêng** (6,2%), **gần trường học** (2,4%), **thương lượng giá** (1,1%). Đọc **một phần**: chỗ để ô tô (30%), an ninh (27%), chỗ làm việc (32%), view (32%), phòng tắm (46%), ngày vào (54%), ánh sáng (55%), gần chợ/siêu thị (58%).
Ghi chú REQFIELDS 29/11: «mức trần cọc» đo 0%, nên cọc không nên làm bộ lọc cứng; nhưng 8,8% khách nhắc tới cọc (theo ghi chú REQFIELDS, các bài hay gặp là «không cần cọc»), đủ lý do hiển thị để môi giới trả lời.
**[chưa kiểm]** Không biết các khoá chưa đọc có làm môi giới mất khách hay không; chỉ biết tần suất khách nêu.

## 7. Độ tin cậy

**[đã xác minh]** (đo và chạy lại ra đúng số bằng `measure.py`)
- 1.485 bài cầu riêng biệt (chỉ giai đoạn hệ quét hiện tại chạy, mốc đo ở mục 2.1; chưa gộp 287 bài hệ cũ 11–18/10), tần suất từng chủ đề, số yêu cầu mỗi bài, ngân sách theo số phòng, khu, phân khúc giá.
- Độ chính xác từ khoá 95,5% trên 221 lần gán (kiểm tay 58 bài); độ phủ 92,1%; 3,3% bài lọt qua bộ lọc không phải yêu cầu thuê.
- Nhãn ngôn ngữ khớp 97,7% nhãn AI của Radar.
- Phân khúc giá: cỡ mỗi nhóm 220–280 bài, sai số lấy mẫu của mỗi % khoảng ±5–6 điểm (nhóm ≤7 triệu và 3 phòng trở lên rộng hơn).

**[thiếu bằng chứng]**
- **Câu khách thực sự hỏi môi giới** (trong chat, trong bình luận dưới tin cho thuê): Radar chưa kéo bình luận dưới tin cho thuê; `post_comments` toàn là bình luận dưới bài hỏi chung. Danh sách câu hỏi ở mục 5 suy ra từ **yêu cầu khách ghi trong bài**, không phải từ hội thoại. Lệnh mới: kéo bình luận dưới ~500 tin cho thuê hoặc xin 50 hội thoại môi giới–khách thật của pilot.
- Khách thuê qua Zalo/WhatsApp (không lên group Facebook) không nằm trong dữ liệu; hành vi có thể khác.
- Khách Việt/nước ngoài tách theo **ngôn ngữ bài**, không phải quốc tịch (môi giới Việt đăng giúp khách Tây/Hàn nằm ở nhóm Việt).

**[chưa kiểm]**
- Đổi theo mùa/theo năm: bài cầu nay chỉ trải một tháng (30/10 – 29/11/2026), nên không đo được mùa; cần Radar chạy thêm.
- Lead trên D1 của Radar (khác bản chép 28/11?).
- Khách hỏi chủ đề nào thì **chốt thuê** nhiều hơn (cần nối với deal của TrueNest).
- Mẫu tay 60 bài chỉ đọc 420 ký tự đầu; phần sau bị loại khỏi mẫu số.

## 8. Cách chạy lại
```
python docs/research/renter-questions-2026-12-10/measure.py \
    --radar D:/TrueNest/radar-backup-2026-11-28 \
    --nhatot D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db \
    --since radar \
    --out docs/research/renter-questions-2026-12-10/results.json
```
Bỏ `--since radar` là cách chạy cũ (mọi bài, kể cả bài cuộn ngược); kết quả cách đó lưu ở `results-full-2024.json`.
Chạy từ thư mục gốc repo TrueNest (script gọi bộ đọc của TrueNest), mất khoảng 4 phút. Kết quả tổng hợp: `results.json` (chỉ số, không có chữ bài viết, tên hay số điện thoại). `rules.py` giữ 44 mẫu từ khoá. `check_labels.py` + `manual_check.json` tính độ chính xác từ nhãn tay (mẫu bài không đưa vào repo vì chứa chữ thật; tạo lại bằng `--dump-sample`).
