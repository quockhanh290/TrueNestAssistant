# Mở rộng sang thuê ngắn ngày (homestay, villa, resort, khách sạn): ghép cộng tác viên bán phòng với khách (18/10/2026)

Câu hỏi của chủ dự án: dùng chung một hệ thống nhưng mở cho phân khúc ngắn ngày, để ghép cộng tác viên bán phòng (gọi tắt CTV: người bán phòng hộ chủ, ăn hoa hồng theo từng lượt đặt) với khách, thì nên làm thế nào?

Nhãn dùng trong tài liệu:
- **[đã xác minh]**: đã đọc code (có số dòng) hoặc đã chạy thử, hoặc đã mở nguồn (có đường dẫn).
- **[nghi ngờ có căn cứ]**: suy ra từ code đã đọc, chưa chạy thử đủ.
- **[chưa kiểm]**: chưa có nguồn, chưa đo. Không được dùng làm căn cứ quyết định.

---

## 0. Tóm tắt

1. **Phần thị trường chưa có nguồn nào.** Lượt nghiên cứu web (hoa hồng CTV, giá theo đêm, mùa cao điểm, OTA, iCal, luật khai báo lưu trú) chưa trả kết quả trước khi tài liệu này phải nộp. Mọi câu về thị trường ở mục 1 vì vậy mang nhãn **[chưa kiểm]**, và tài liệu **không ghi con số thị trường nào**. Việc đầu tiên trước mọi quyết định là lấp mục 1 bằng nguồn thật và bằng 5–10 cuộc nói chuyện với CTV/chủ villa ở Đà Nẵng.
2. **Hệ thống hôm nay không chứa được một căn ngắn ngày mà không làm hỏng dữ liệu.** Đã chạy thử: tin "villa 5PN… 4tr5/đêm" được đọc thành giá 4.500.000 và hiểu ngầm là giá **tháng**; tin "phòng đôi 650k/đêm" mất giá hoàn toàn; giá dưới 1 triệu bị máy chủ từ chối; Hội An không có trong danh mục khu vực. Một căn villa ngắn ngày lọt vào hôm nay sẽ được ghép với khách thuê dài hạn ngân sách 5 triệu/tháng.
3. **Cái giống thật sự:** luồng "một người có khách, nhiều người có hàng, ghép, mở liên hệ khi hai bên đồng ý" (đăng nhu cầu lên nhóm, đề xuất căn, giữ chỗ trả lời 1 giờ) gần với cách CTV hỏi phòng nhất. Trang chia sẻ công khai, hộp thư chờ gửi (bot gửi mỗi 30 giây), lớp kiểm quyền sở hữu dùng lại được.
4. **Cái khác căn bản:** "còn trống" hôm nay là **một cờ** trên căn; ngắn ngày cần **lịch theo ngày** và **giữ chỗ có hạn**. Hoa hồng hôm nay là **một số tiền của một môi giới**; ngắn ngày là **chia ba bên** (chủ → CTV → sàn). Quyền sở hữu hôm nay là **một chủ trên mỗi dòng**; CTV bán phòng của người khác, nên lớp kiểm quyền hiện tại sẽ chặn đúng thao tác cốt lõi của CTV.
5. **Khuyến nghị:** phương án B (bảng riêng cho chỗ ở ngắn ngày và lượt đặt, dùng chung môi giới, xác thực, hộp thư, trang chia sẻ, lớp kiểm quyền), **nhưng chỉ sau một giai đoạn 0 không viết code** để chứng minh có nhu cầu. Không chọn A (thêm cột phân khúc vào bảng căn) vì mọi truy vấn ghép, điểm, kiểm giá trị hôm nay đều ngầm hiểu "giá tháng" và sẽ phải rẽ nhánh ở hàng chục chỗ.

---

## 1. Ngành thuê ngắn ngày vận hành thế nào

**Tình trạng: chưa có nguồn nào được mở trong lượt này. Toàn bộ mục này [chưa kiểm].**

Dưới đây là danh sách câu hỏi phải có nguồn, kèm lý do vì sao mỗi câu chạm tới thiết kế. Không ghi con số nào vì chưa có nguồn.

| Câu hỏi | Vì sao chạm thiết kế | Nguồn cần mở |
|---|---|---|
| Giá theo đêm, chênh cuối tuần/lễ/Tết, mùa cao điểm ở Đà Nẵng – Hội An | Quyết định có cần "bảng giá theo ngày" hay chỉ một giá đêm + phụ thu cuối tuần | Trang niêm yết villa Đà Nẵng, báo cáo du lịch thành phố |
| CTV là ai, nhận bảng giá và hỏi phòng trống bằng cách nào (nhóm Zalo, file lịch dùng chung?) | Quyết định bot thay được bước nào | Tin tuyển CTV bán phòng; phỏng vấn trực tiếp |
| Mức hoa hồng CTV (phần trăm hay số tiền cố định mỗi đêm/mỗi lượt) | Quyết định phí sàn tính trên gì | Tin tuyển CTV homestay/villa/resort |
| Ai giữ tiền cọc, cọc bao nhiêu, chính sách huỷ | Quyết định sàn có dính vào dòng tiền không | Chính sách đặt cọc của các villa Hội An/Đà Nẵng |
| Số khách tối đa, phụ thu người, hồ bơi, khoảng cách biển, BBQ, karaoke, số phòng ngủ cho nhóm | Bộ trường chuẩn và bảng điểm cho loại chỗ ở mới | Mô tả trên trang niêm yết |
| Booking, Agoda, Airbnb: phí của chủ; chủ nhỏ ở Đà Nẵng có dùng không; phần mềm quản lý kênh nào phổ biến ở Việt Nam | Có nên đồng bộ lịch qua iCal không | Trang trợ giúp chính thức của từng OTA |
| iCal đồng bộ bao lâu một lần, có gây đặt trùng không | Độ "tươi" của lịch nếu nhập từ OTA | Trang trợ giúp Airbnb và Booking về đồng bộ lịch |
| Khai báo lưu trú cho khách (Luật Cư trú 2020, Điều 30), điều kiện kinh doanh homestay (Luật Du lịch 2017, Nghị định 168/2017), giấy an ninh trật tự, khai báo cho khách nước ngoài | Sàn có phải nhắc/nhận trách nhiệm gì không; có chặn chủ chưa có giấy phép không | thuvienphapluat.vn, cổng thông tin chính phủ |

Ghi chú về tên văn bản luật ở bảng trên: đó là văn bản người viết biết là có tồn tại, **chưa mở để đối chiếu nội dung và hiệu lực hiện hành** → [chưa kiểm]. Không dùng làm căn cứ cho tới khi có đường dẫn.

---

## 2. So sánh với mô hình thuê dài hạn hôm nay

### 2.1 Hệ thống hôm nay thật sự lưu gì

- **Căn**: bảng `tg_listings`; toàn bộ thông tin căn nằm trong một khối dữ liệu `parsed` (giá, phòng ngủ, khu vực...), cột riêng chỉ có chủ, trạng thái, ảnh, thời gian (`db/core.py:32–45`). [đã xác minh]
- **Giá**: một ô `price_vnd`, nhãn "Giá thuê" (`schema.py:8`). Không có đơn vị; trang chia sẻ in cứng chữ "/tháng" sau giá (`webapp/share.py:110`). [đã xác minh]
- **Khoảng giá hợp lệ**: 1 triệu – 200 triệu cho giá căn (`db/validate.py:245–250`) và cho ngân sách khách (`db/validate.py:48–57`). [đã xác minh]
- **Khách**: bảng `clients` có ngân sách min/max, số phòng ngủ, khu vực, loại nhà, ngày dọn vào, số tháng thuê (`db/core.py:66–89`). Không có ngày nhận/trả phòng, không có số khách. [đã xác minh]
- **Còn trống**: chỉ là trạng thái của căn. Khi ghép, "còn trống" = trạng thái nháp, thiếu tin hoặc đã đăng (`db/listings.py:707–708`, `feat_clients.py:1276–1277`). Không có khái niệm ngày. [đã xác minh]
- **Deal**: bảng `deals` có môi giới, khách, căn, `commission_vnd`, đã trả phí chưa (`db/core.py:115–128`). Phí sàn = 20% hoa hồng của **một** môi giới (`config.py:55`, `feat_payment.py:74–78`). Cùng khách + cùng căn trong 30 ngày bị chặn là deal trùng (`db/deals.py:36`, `db/deals.py:58–65`). [đã xác minh]
- **Ghi deal** tự đặt khách thành "đã thuê" (`write_core.py:138–139`); không đổi trạng thái căn. [đã xác minh]
- **Quyền sở hữu**: mỗi bảng có đúng một cột chủ `broker_id` (`db/ownership.py:7–13`). Mọi lệnh web có mã căn/khách/deal trong thân lệnh đều bị kiểm "thuộc về người gọi", sai thì trả 404 (`webapp/server.py:144–152`, `webapp/server.py:163–184`). [đã xác minh]
- **Ghép trong kho của mình**: chỉ tìm trong căn của chính môi giới (`db/listings.py:709–710`, `feat_clients.py:1445`). [đã xác minh]
- **Ghép chéo giữa môi giới**: đăng nhu cầu lên nhóm, người khác giữ chỗ trả lời (1 giờ, `db/match.py:451`), đề xuất căn của mình, chấm điểm (`feat_match.py:71–128`), lọc cứng (`feat_match.py:131` trở đi), nhắn qua bot, rồi mở liên hệ khi hai bên đồng ý (`feat_match.py:1231–1365`). Nhu cầu tự đóng sau 7 ngày (`db/match.py:233`). Chỗ đang chọn dở được giữ trong bộ nhớ tiến trình, mất khi khởi động lại (`feat_match.py:253–256`). Không có chỗ nào chia hoa hồng giữa hai môi giới (tìm "chia/split/commission" trong `feat_match.py`, `feat_referral.py`, `db/referral.py`: không có kết quả liên quan). [đã xác minh]
- **Điểm ghép**: phòng ngủ 40, giá 30, khu vực 20, ảnh 10, rồi nhân theo **điểm đầy đủ kiểu cũ** (`utils.py:161–182`), không phải bảng điểm chất lượng v5. Hai bảng điểm đang song song. [đã xác minh]
- **Bảng điểm chất lượng v5**: khối chung 75 điểm + khối theo loại nhà 25 điểm (`schema.py:5–44`). "villa" dùng khối "nhà phố" (số nhà, hẻm, số tầng) (`schema.py:55`, `schema.py:74–80`); "phòng" không có khối nào nên tối đa 75. Tức là đã có **chỗ cắm khối trường theo loại**, nhưng nội dung khối hôm nay sai nghĩa với villa nghỉ dưỡng. [đã xác minh]
- **Trùng ảnh**: máy tính dấu vân ảnh cho mọi căn và tìm trên toàn bảng (`db/listings.py:575–600`), nhưng lúc nhận tin chỉ báo khi trùng với căn **của chính người đó** (`feat_intake.py:947`). [đã xác minh]
- **Trang chia sẻ**: hạn 30 ngày (`db/share.py:14`); khách gửi yêu cầu xem kèm **một ngày** (`webapp/share.py:339–374`). [đã xác minh]
- **Hộp thư chờ gửi**: web ghi, bot quét mỗi 30 giây và gửi (`db/core.py:648–663`, `bot.py:1433`). [đã xác minh]
- **Khu vực**: danh mục 7 quận/huyện cũ + 15 phường mới phủ phần Đà Nẵng cũ; ghi chú tự nói 11 phường còn lại thuộc Quảng Nam cũ chưa liệt kê (`data/locations.json`, mục `new_wards_2025_meta`). Tìm "Hội An": 0 kết quả. Luật đã duyệt: không tra được trong danh mục thì từ chối (`docs/design/listing-quality-2026-10-17.md`, mục 2 ý 2). [đã xác minh]

### 2.2 Thử thật bộ đọc tin với ba tin mẫu (đã chạy `parser.parse_listing`)

| Tin mẫu | Giá đọc được | Còn lại |
|---|---|---|
| "Villa 5PN hồ bơi Ngũ Hành Sơn cách biển 300m, giá 4tr5/đêm cuối tuần 6tr, tối đa 16 khách, có BBQ karaoke" | 4.500.000 (không biết là theo đêm) | 5 phòng ngủ, villa, Ngũ Hành Sơn, điểm nổi bật: hồ bơi, BBQ. **Mất**: giá cuối tuần, 16 khách, cách biển 300m, karaoke |
| "Homestay Hội An phòng đôi 650k/đêm, phụ thu 150k/người" | **không đọc được** | loại "phòng"; mất khu vực, mất phụ thu |
| "Cho thuê villa 4PN Sơn Trà 35 triệu/tháng" | 35.000.000 | đúng như mong đợi |

[đã xác minh] Hệ quả: tin villa thứ nhất nếu được lưu sẽ khớp với khách dài hạn có ngân sách tối đa 5 triệu/tháng và 5 phòng ngủ ở Ngũ Hành Sơn với điểm cao (phòng ngủ đúng +40, giá trong ngân sách +30, khu vực đúng +20) theo `feat_match.py:80–110`. [nghi ngờ có căn cứ: suy từ công thức, chưa chạy hàm chấm điểm với dữ liệu này]

### 2.3 Ánh xạ từng trường, từng luồng

| Dài hạn hôm nay | Ngắn ngày | Loại |
|---|---|---|
| Căn (`tg_listings`) | Chỗ ở (villa/homestay/phòng khách sạn); một khách sạn có **nhiều hạng phòng**, mỗi hạng nhiều phòng | Đổi nghĩa |
| Giá tháng, một số | Giá đêm, chênh theo ngày trong tuần/lễ, phụ thu người, số đêm tối thiểu | Đổi nghĩa + mới |
| Còn trống = một cờ | Lịch theo ngày: trống / đang giữ / đã đặt / chủ tự khoá | Mới |
| Khách: ngân sách tháng, phòng ngủ, khu vực, ngày dọn vào | Yêu cầu đặt phòng: ngày nhận – ngày trả, số người lớn/trẻ em, ngân sách/đêm hoặc tổng, tiện ích bắt buộc (hồ bơi, gần biển) | Đổi nghĩa |
| Ghép theo phòng ngủ, giá, khu vực | Lọc cứng: **trống đủ các đêm** + chứa đủ số khách; sau đó mới xếp theo giá, khu vực, tiện ích | Đổi nghĩa |
| Lịch xem nhà | Không cần (khách ngắn ngày ít khi đi xem trước) | Bỏ |
| Trang chia sẻ: danh sách căn + đặt lịch xem | Báo giá: căn + ngày + tổng tiền + điều kiện cọc/huỷ + nút "giữ phòng" | Dùng lại khung, đổi nội dung |
| Deal = hoa hồng của 1 môi giới, ghi sau khi chốt | Lượt đặt: ngày ở, tổng tiền phòng, cọc, trạng thái (giữ → đã cọc → đã ở → hoàn tất/huỷ), hoa hồng CTV, phí sàn | Đổi nghĩa + mới |
| Một chủ trên mỗi dòng | Ba vai: chủ/quản lý (giữ lịch, giá), CTV (có khách, bán hộ), sàn | Mới |
| Ghép chéo: nhóm môi giới, giữ chỗ trả lời 1 giờ, mở liên hệ | CTV đăng yêu cầu; chủ/quản lý đề xuất phòng trống; hoặc ngược lại CTV tìm thẳng trong kho đã mở cho CTV | Dùng lại ý, đổi luật |
| Phí sàn 20% hoa hồng môi giới | Phí trên tổng tiền phòng, hay trên hoa hồng CTV, hay phí cố định mỗi lượt? | Chủ dự án quyết (mục 5) |

---

## 3. Ba phương án "một hệ thống, nhiều phân khúc"

### A. Thêm cột phân khúc vào căn, khách, deal; khối trường theo phân khúc

- **Đổi gì**: thêm cột `segment` vào `tg_listings`, `clients`, `deals` (cách thêm cột hiện nay: chuỗi `ALTER TABLE` trong `db/core.py:333–843`); thêm khối "nghỉ dưỡng" vào `TYPE_DETAIL_SCHEMAS` (`schema.py:30–44`) gồm số khách tối đa, khoảng cách biển, hồ bơi, số đêm tối thiểu, phụ thu.
- **Cái giá**: mọi chỗ ngầm hiểu "giá tháng" phải rẽ nhánh: bộ đọc giá (`parser.py:58–94`), kiểm khoảng giá (`db/validate.py:48–57`, `245–250`), lọc giá khi tìm (`db/listings.py:738–741`, `808–811`), chấm điểm (`feat_match.py:71–128`), lọc cứng (`feat_match.py:131` trở đi), tìm ứng viên với biên 20% (`feat_match.py:225–250`), chữ "/tháng" trên trang chia sẻ (`webapp/share.py:110`), trạng thái khách "đã thuê" khi ghi deal (`write_core.py:138–139`), chặn deal trùng 30 ngày (`db/deals.py:36`) — khách ngắn ngày quay lại cùng villa trong tháng là bình thường.
- **Lịch theo ngày** vẫn phải là bảng mới; cột phân khúc không giải quyết được.
- **Rủi ro với luồng dài hạn**: cao. Mỗi truy vấn quên lọc `segment` là một lần khách dài hạn nhận villa giá đêm. Không có cách kiểm tự động trừ khi viết test cho từng truy vấn. [nghi ngờ có căn cứ]
- **Điểm cộng**: bảng điểm v5 đã có chỗ cắm khối theo loại, nên phần "chất lượng tin" mở rộng gọn. [đã xác minh: cấu trúc tại `schema.py:141–143`]

### B. Bảng riêng cho chỗ ở và lượt đặt, dùng chung phần lõi (khuyến nghị)

- **Bảng mới** (tên gợi ý): `stays` (chỗ ở; khách sạn có thêm `stay_units` cho hạng phòng), `stay_calendar` (mỗi dòng = một đêm của một chỗ ở: trống/giữ/đã đặt/khoá, ai đổi, lúc nào), `stay_rates` (giá theo khoảng ngày), `stay_requests` (yêu cầu của khách qua CTV), `bookings` (lượt đặt: ngày, số khách, tổng tiền, cọc, trạng thái, hạn giữ), `booking_parties` (ai nhận bao nhiêu: chủ, CTV, sàn), `stay_access` (chủ cho CTV nào được bán chỗ ở nào, hoa hồng bao nhiêu).
- **Dùng chung không đổi**: bảng môi giới và xác thực `initData`; hộp thư chờ gửi (`db/core.py:648–663`) với loại tin mới; lớp ghi một đường (`write_core.py`) thêm hàm `create_hold`, `confirm_booking`, `cancel_booking`; mã chống ghi lặp (`write_keys`, `db/core.py:134–138`, `webapp/server.py:509–535`) — rất cần cho "giữ phòng" bấm hai lần; trang công khai `/s/<token>` (thêm loại trang "báo giá"); dấu vân ảnh (`db/listings.py:575`) để phát hiện cùng một villa do nhiều CTV đăng.
- **Kiểm quyền mở rộng thế nào**: hôm nay `owner_of` trả về một chủ (`db/ownership.py:16–31`) và lệnh chỉ đi tiếp khi chủ = người gọi (`webapp/server.py:155–160`). Cần thêm một loại kiểm thứ hai "được quyền bán": `can_sell(broker_id, stay_id)` = là chủ **hoặc** có dòng trong `stay_access` còn hiệu lực. Thêm `stay`, `booking` vào `OWNER_TABLES`; thêm khoá thân lệnh `stay_id` vào `OWNED_BODY_KEYS` nhưng trỏ tới kiểm "được quyền bán" thay vì "là chủ". Lượt đặt thì cả chủ lẫn CTV của lượt đó đều đọc được; chỉ chủ xác nhận/huỷ, chỉ CTV tạo giữ chỗ. [nghi ngờ có căn cứ: thiết kế, chưa viết]
- **Ghép rẽ nhánh ở đâu**: không rẽ nhánh hàm cũ. Hàm ghép mới: lọc cứng = đủ đêm trống trong `stay_calendar` + sức chứa ≥ số khách; xếp hạng = giá tổng so ngân sách, khu vực (dùng lại `ADJACENT_DISTRICTS`, `feat_match.py:41–50`, sau khi danh mục có Hội An), tiện ích bắt buộc, điểm chất lượng.
- **Rủi ro với luồng dài hạn**: thấp; không đụng bảng cũ, không đổi truy vấn cũ. Cổng kiểm: toàn bộ test hiện có chạy xanh, và tìm `stays|bookings` trong `feat_match.py`, `feat_clients.py`, `db/listings.py` ra 0 kết quả.
- **Mini app**: trang chính thêm **một dòng** "Nghỉ dưỡng" (hoặc hai dòng: "Chỗ ở" và "Lượt đặt") vào danh sách 9 dòng (`docs/design/navigation-2026-10-17.md` mục 3.1–3.2). Trang con: danh sách chỗ ở → chi tiết chỗ ở (lịch tháng ở khung đầu, giá đêm, sức chứa). Hành động thường dùng của CTV "báo giá cho khách" = trang chính → Nghỉ dưỡng → (chọn ngày, số khách trong trang) → chọn căn → MainButton "Gửi báo giá": đạt 2 chạm tới form nếu bộ chọn ngày nằm ngay trong trang danh sách. Người chỉ làm một phân khúc có thể ẩn dòng kia trong Cài đặt (lưu tuỳ chọn giao diện, được phép theo luật 6 của `CLAUDE.md`).

### C. Bot và mini app riêng trên cùng gói lõi

- **Đổi gì**: tách `db/`, `write_core.py`, xác thực, hộp thư thành một gói dùng chung; bot thứ hai với tên, lời chào, lệnh riêng cho CTV; mini app thứ hai.
- **Hôm nay khó tách**: bot và webapp đọc thẳng `config` và `db` toàn cục; cách vận hành chỉ có "1 bot + 1 webapp" (`start-all.ps1`, `CLAUDE.md` mục Vận hành), và đã từng có sự cố chạy trùng 16 bản (ghi nhớ dự án 17/10). Thêm bot thứ hai nhân đôi bề mặt sự cố đó. [đã xác minh phần ghi chép; phần "khó tách" là nghi ngờ có căn cứ]
- **Điểm cộng**: thương hiệu và lời thoại riêng cho CTV/khách du lịch; không làm rối trang chính của môi giới dài hạn.
- **Khi nào đáng**: khi phân khúc ngắn ngày đã có người dùng thật và cần thương hiệu riêng. Không phải bước đầu.

### Bảng so sánh

| | A. Cột phân khúc | B. Bảng riêng, lõi chung | C. Bot riêng |
|---|---|---|---|
| Số chỗ code cũ phải sửa | ≥ 10 chỗ đã liệt kê | ~3 (đăng ký quyền, danh sách tuyến, trang chính) | Tách gói + vận hành |
| Rủi ro làm hỏng dài hạn | Cao | Thấp | Thấp với code, cao với vận hành |
| Lịch theo ngày | Vẫn phải bảng mới | Có sẵn trong thiết kế | Như B |
| Chia hoa hồng nhiều bên | Phải đổi bảng `deals` | Bảng mới | Như B |

---

## 4. Những bài toán khó, nói thẳng

1. **Lịch có đúng không.** Đây là bài toán số một. Nếu chủ không cập nhật, CTV bán phòng đã hết, khách đã chuyển cọc, và người chịu tiếng là sàn. Hệ thống hôm nay không có chỗ nào chứng minh căn còn trống ngoài lời môi giới; có cơ chế "làm mới tin" và phạt báo sai (`listing_refresh_log`, `report_penalties`, `db/core.py:721–790`) nhưng ở nhịp ngày/tuần, không phải phút. Nếu chủ dùng OTA, lịch thật nằm ở OTA; nhập iCal giúp được nhưng độ trễ chưa kiểm (mục 1).
2. **Hai CTV bán cùng một đêm.** Cần giữ chỗ có hạn và **khoá ở tầng dữ liệu** (một đêm chỉ một lượt giữ còn hiệu lực, dùng ràng buộc duy nhất trên chỗ ở + đêm), không được giữ trong bộ nhớ như chỗ chọn dở của ghép chéo hôm nay (`feat_match.py:253–256`), vì khởi động lại là mất.
3. **Giữ chỗ hết hạn.** Bot đã có nhịp quét 30 giây (`bot.py:1433`) và nhịp nhắc việc 5 phút (ghi nhớ dự án) để thả chỗ giữ quá hạn; hạn giữ bao lâu là chủ dự án quyết.
4. **Tiền và niềm tin.** Ai giữ cọc: chủ, CTV, hay sàn? Sàn giữ tiền hộ là việc pháp lý và kế toán lớn [chưa kiểm về điều kiện pháp lý]. Hôm nay sàn chỉ thu phí sau, bằng chuyển khoản + ảnh biên lai (`feat_payment.py`), không bao giờ chạm tiền của khách. Giữ nguyên nguyên tắc này ở giai đoạn đầu.
5. **Tranh chấp hoa hồng.** Khách gặp villa qua CTV rồi lần sau đặt thẳng với chủ. Sàn chỉ ghi lại được bằng chứng (báo giá nào gửi lúc nào, cho ai) chứ không ép được. Trang báo giá có mã riêng và đếm lượt xem (`share_pages.view_count`, `db/core.py:247–258`) là loại bằng chứng dùng lại được.
6. **Tốc độ trả lời.** Khách du lịch hỏi nhiều nơi cùng lúc [chưa kiểm: cần số đo thật về thời gian khách chờ]. Luồng ghép chéo hôm nay cho người trả lời 1 giờ (`db/match.py:451`) và để nhu cầu mở 7 ngày (`db/match.py:233`) — quá chậm nếu giả định này đúng. Cần đo ở giai đoạn 0: từ lúc CTV hỏi tới lúc có câu trả lời "còn/hết" mất bao nhiêu phút.
7. **Ảnh.** Villa bán bằng ảnh. Đường ảnh hôm nay đi qua bot (quyết định Q1, `docs/design/api-writes-2026-10-17.md` mục 8); trang chia sẻ dùng ảnh đó. Dùng lại được, nhưng chưa đo chất lượng hiển thị ảnh cỡ lớn cho khách.
8. **Bot làm được gì thật trong Telegram.** Đọc tin chủ đăng (cần bộ đọc riêng: giá đêm, "k", phụ thu, số khách); hỏi "còn trống ngày X–Y không" tới chủ bằng nút bấm Còn/Hết (một chạm cho chủ); giữ chỗ có hạn; gửi báo giá dạng trang công khai; nhắc chủ cập nhật lịch. Không làm được: thu tiền hộ (trừ khi có cổng thanh toán và giấy phép), đảm bảo lịch đúng khi chủ không bấm. Khách du lịch có dùng Telegram không là câu hỏi mở: hôm nay khách nhận trang qua bất kỳ kênh nào (Zalo, SMS) nên không bắt buộc khách có Telegram (`db/core.py:243–246`, chú thích bảng). [đã xác minh phần trang công khai]

---

## 5. Khuyến nghị và kế hoạch theo giai đoạn

### Giai đoạn 0 — chứng minh có nhu cầu, không viết code (2–3 tuần)

- Việc: mở nguồn cho toàn bộ mục 1; phỏng vấn 5–10 CTV và 5 chủ villa/homestay ở một khu (gợi ý Ngũ Hành Sơn, vì danh mục đã có); dùng một nhóm Telegram + một bảng lịch dùng chung làm tay để ghép thử.
- Đo: số yêu cầu khách CTV đưa vào mỗi tuần; thời gian từ lúc hỏi tới lúc chủ trả lời còn/hết; tỉ lệ yêu cầu ra lượt đặt; số lần bán trùng.
- **Cổng đi tiếp**: con số ngưỡng do chủ dự án đặt trước khi bắt đầu (xem câu hỏi Q6). Người viết không đề xuất số vì chưa có dữ liệu nền.

### Giai đoạn 1 — một loại chỗ ở, một khu, lịch nhập tay

- Việc: phương án B, chỉ villa nguyên căn (một chỗ ở = một đơn vị, không có hạng phòng); bảng `stays`, `stay_calendar`, `bookings`, `booking_parties`, `stay_access`; chủ khoá/mở đêm bằng tay trong mini app hoặc bằng nút Còn/Hết bot gửi; CTV giữ chỗ có hạn; trang báo giá công khai; hoa hồng ghi tay như deal hôm nay, sàn thu phí sau.
- Cổng kiểm kỹ thuật: test hiện có xanh; tìm tên bảng mới trong code dài hạn ra 0; test hai CTV giữ cùng đêm cùng lúc → đúng một người thành công; test giữ quá hạn tự thả; bốn trạng thái mỗi màn và luật ≤ 2 chạm theo `CLAUDE.md`.
- **Cổng đi tiếp**: số lượt đặt thật/tuần và số lần bán trùng (mục tiêu: 0) — ngưỡng chủ dự án đặt.

### Giai đoạn 2 — mở rộng

- Homestay theo phòng, khách sạn nhỏ theo hạng phòng (`stay_units`); nhập lịch iCal nếu giai đoạn 0 cho thấy chủ dùng OTA; thêm Hội An vào danh mục (phường Quảng Nam cũ, theo nguồn trong `docs/research/danang-wards-sources-2026-10-18.md`).
- Chỉ cân nhắc phương án C khi có thương hiệu riêng cho phân khúc này.

### Câu hỏi chủ dự án cần quyết

**Q1. Có làm giai đoạn 0 (không code) trước không?**
- A. Có, đo nhu cầu bằng tay trước. B. Dựng giai đoạn 1 luôn.
- **Khuyến nghị A**: phần thị trường chưa có nguồn nào; dựng trước khi biết CTV cần gì là đoán.

**Q2. Kiến trúc.**
- A. Cột phân khúc trên bảng cũ. B. Bảng riêng, lõi chung. C. Bot riêng.
- **Khuyến nghị B** (mục 3).

**Q3. Ai là chủ dữ liệu lịch?**
- A. Chủ/quản lý tự cập nhật, CTV chỉ xem. B. CTV được báo "hết" thay chủ. C. Nhập từ OTA qua iCal.
- **Khuyến nghị A** cho giai đoạn 1, cộng nút Còn/Hết bot gửi chủ mỗi khi có yêu cầu; C sau khi biết chủ nhỏ có dùng OTA không [chưa kiểm].

**Q4. Giữ chỗ bao lâu?**
- A. 30 phút. B. 2 giờ. C. Chủ tự đặt cho từng căn.
- **Khuyến nghị C** với mặc định do chủ dự án chọn sau giai đoạn 0; chưa có số đo nào cho con số này.

**Q5. Sàn có giữ tiền cọc không?**
- A. Không, khách chuyển thẳng cho chủ (hoặc CTV) như hôm nay sàn không chạm tiền. B. Sàn giữ hộ.
- **Khuyến nghị A**. B cần nguồn pháp lý chưa có.

**Q6. Phí sàn tính trên gì, và ngưỡng đi tiếp của giai đoạn 0 là bao nhiêu?**
- Phí: A. % hoa hồng CTV (như 20% hôm nay). B. % tổng tiền phòng. C. Số tiền cố định mỗi lượt đặt.
- **Khuyến nghị A** để giữ một luật với dài hạn, nhưng phải đối chiếu với mức hoa hồng CTV thật (mục 1, chưa có nguồn). Ngưỡng đi tiếp: chủ dự án đặt số lượt đặt/tuần và số lần bán trùng tối đa trước khi bắt đầu đo.

**Q7. Một tài khoản có được vừa là môi giới dài hạn vừa là CTV/chủ ngắn ngày không?**
- A. Có, một hồ sơ, trang chính có thêm dòng "Nghỉ dưỡng". B. Tài khoản tách riêng.
- **Khuyến nghị A**: dùng chung xác thực, gói Pro, hồ sơ.

**Q8. Khu thử đầu tiên.**
- A. Ngũ Hành Sơn (đã có trong danh mục). B. Hội An (phải bổ sung danh mục trước). C. Sơn Trà.
- **Khuyến nghị A** vì không cần sửa danh mục; nhưng nếu phỏng vấn cho thấy CTV tập trung ở Hội An thì đổi.

---

## 6. Chưa kiểm được

- Toàn bộ mục 1 (thị trường, hoa hồng CTV, giá đêm, mùa, cọc/huỷ, OTA, iCal, luật lưu trú và giấy phép homestay): chưa mở được nguồn nào trong lượt này.
- Điểm ghép thực tế của tin villa giá đêm với một khách dài hạn: mới suy từ công thức, chưa chạy hàm chấm điểm.
- Thư mục `TrueNestAssistant/` lồng bên trong kho là bản cũ (số dòng khác); tài liệu này chỉ dùng mã ở gốc kho.
- Không mở cơ sở dữ liệu thật; mọi mô tả dữ liệu lấy từ định nghĩa bảng trong code.
