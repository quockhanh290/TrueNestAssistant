# Có nên làm chế độ riêng cho chủ căn hộ / toà nhà dịch vụ không? (16/12/2026)

Câu hỏi của Khanh: một chế độ chỉ để chủ căn hộ hoặc chủ toà nhà dịch vụ ở Đà Nẵng quản lý căn (danh mục, còn trống / đã thuê, giá, ảnh) và tìm khách.

Lượt này chỉ nghiên cứu, không viết code, không ghi DB, không nhắn ai. Mỗi ý mang một nhãn: **đã xác minh** (đã đọc code hoặc đo dữ liệu), **thiếu bằng chứng** (chưa có số hoặc nguồn), **chưa ai kiểm**.

---

## 0. Kết luận ngắn

1. **Chưa nên dựng chế độ riêng.** Dữ liệu cho thấy có một nhóm chủ toà nhà dịch vụ thật, nhưng nhỏ (khoảng 13–27 tài khoản đang đăng trên Nhà Tốt), và không có bằng chứng nào là họ sẵn lòng trả tiền cho TrueNest.
2. **Nhóm này không tách được bằng dữ liệu Nhà Tốt.** Cờ «môi giới / cá nhân» của Nhà Tốt không nói ai là chủ nhà thật. Các toà nhà nhiều căn nằm gần hết ở phía «tài khoản môi giới».
3. **Tiền là chỗ khó nhất.** Chủ nhà không có hoa hồng. Mọi đường thu tiền nghĩ ra được đều chưa có bằng chứng chủ nhà chịu trả, và có đường (thu phí trên tiền nhà) đụng thẳng vào môi giới.
4. **Khuyến nghị: làm bản thử rất nhỏ, gần như không code** (mục 4): cho chủ toà nhà vào dùng đúng luồng môi giới hiện có, với đúng 5–10 chủ được chọn, đo bốn con số đặt trước. Nếu bốn con số không đạt thì dừng, không mất công dựng chế độ.

---

## 1. Nhu cầu có thật không (đã đo, chỉ đọc)

### 1.1 Nguồn dữ liệu và giới hạn

| Nguồn | Có tách được chủ nhà với môi giới không | Nhãn |
|---|---|---|
| Bộ bằng chứng Nhà Tốt (`nhatot-evidence.db`, bản cục bộ, mở chỉ đọc): 8.076 bài cho thuê Đà Nẵng, quan sát từ giữa tháng 7 đến giữa tháng 10/2026 | **Một phần.** Mỗi bài có mã tài khoản đăng và một cờ «tài khoản doanh nghiệp». Cờ này không phải lời khai «tôi là chủ nhà» (xem 1.2) | đã xác minh (đọc trực tiếp) |
| DB thị trường staging (`market.db`, `market_ai.db`) | **Không.** Bảng chỉ gồm số gộp (quận, số phòng ngủ, giá, có wifi…), không có cột người đăng. Đã đọc lược đồ từng bảng | đã xác minh |
| DB môi giới staging (`tg_listings`) | **Không có gì để đo.** 21 căn của 2 môi giới trong tổng 4 tài khoản môi giới, đều là dữ liệu thử (trạng thái: 13 đã gửi, 3 đã thuê, 2 đang thương lượng, 1 đã cọc, 2 nháp). Không có cột chủ nhà / toà nhà | đã xác minh |

Dữ liệu Nhà Tốt đã hơn hai tháng tuổi (quan sát cuối khoảng 12/10/2026). Đây là một phép đo thời điểm, không phải số hiện tại.

### 1.2 Cờ «doanh nghiệp» của Nhà Tốt đáng tin tới đâu

- Trong 8.076 bài: 6.854 bài (84,9%) có cờ doanh nghiệp bật, 1.222 bài (15,1%) không bật. Có 1.331 tài khoản, trong đó **76 tài khoản có bài lúc bật lúc không**, nên cờ không cố định theo người. (đã xác minh)
- Tôi đọc cờ bật = «nhìn như môi giới / đơn vị kinh doanh», không bật = «nhìn như cá nhân». **Đây là suy đoán về ý nghĩa của cờ**, chưa có tài liệu của Nhà Tốt xác nhận. Nhãn: thiếu bằng chứng.
- Kiểm chéo bằng chữ trong mô tả: trong 2.443 căn đang đăng, 115 căn (4,7%) ghi «chính chủ»; trong đó **63 căn thuộc tài khoản có cờ doanh nghiệp bật** và 52 thuộc tài khoản cá nhân. Nghĩa là hơn một nửa số người tự xưng chính chủ vẫn nằm ở phía «doanh nghiệp». Cờ vì vậy **không dùng được để đếm chủ nhà**. (đã xác minh số đếm; kết luận về cờ là suy ra từ số đếm)
- Chữ «chủ nhà» chỉ có ở 11 căn (0,5%), «không / miễn môi giới» ở 9 căn (0,4%) — quá ít để làm thước đo.

### 1.3 Bao nhiêu tin là của chủ nhà / toà nhà dịch vụ

Đếm theo **căn thật** (đã gộp tin trùng bằng nhóm trùng sẵn có), chỉ tin đang đăng:

| Phạm vi | Số tin | Số căn | Căn của tài khoản không bật cờ («cá nhân») |
|---|---|---|---|
| Mọi loại, đang đăng | 3.443 | 2.443 | 382 (15,6%) |
| Loại «Căn hộ dịch vụ, mini», đang đăng | 801 | 662 (hoặc 641 nếu gán mỗi nhóm trùng cho một loại; chênh do 21 nhóm trùng có tin ghi hai loại khác nhau) | 109 (16,5%) |
| Loại căn hộ chung cư | 1.826 | 1.318 | 133 (10,1%) |

(đã xác minh số đếm.) Vậy cỡ 15–16% căn do «cá nhân» đăng, kể cả loại căn hộ dịch vụ. Một con số «chủ nhà chiếm bao nhiêu phần trăm» đúng nghĩa thì **chưa có**, vì cờ không đo được điều đó.

### 1.4 Có bao nhiêu toà có nhiều căn

Hai cách đo, ra hai câu trả lời khác nhau, nên nói cả hai:

- **Theo tài khoản (đã xác minh).** Tài khoản «cá nhân»: trung vị 1 căn, tối đa 3 căn, **không tài khoản nào từ 5 căn trở lên**. Tài khoản «doanh nghiệp»: 113 tài khoản có từ 5 căn đang đăng (đã bỏ riêng một tài khoản tổng hợp «Cộng Đồng Nhà Đất» 537 căn, vì làm lệch số).
- **Nhóm giống chủ toà nhà dịch vụ.** Tài khoản đang đăng từ 5 căn trở lên mà ít nhất 80% là loại căn hộ dịch vụ / mini:

| Ngưỡng | Số tài khoản | Số căn của họ | Tỉ lệ so với ~641 căn dịch vụ |
|---|---|---|---|
| ≥ 5 căn | 27 | 288 | 45% |
| ≥ 8 căn | 16 | 231 | 36% |
| ≥ 10 căn | 13 | 205 | 32% |

Tên các tài khoản đầu bảng trông giống đơn vị vận hành chuyên một dòng sản phẩm («Ha for rent APT» 21 căn đều là dịch vụ, «HAVILAND HOUSE CHO THUÊ» 16/16, «Asta Apartment in Da Nang» 14/14, «Apartment Đà Nẵng» 14/14, «Mr Khanh Haviland» 28/28). Nhưng **chưa ai kiểm** họ là chủ toà nhà hay môi giới chuyên một sản phẩm: tên không chứng minh quyền sở hữu.

- Gom theo toạ độ (làm tròn khoảng 11 m): 51 vị trí có từ 3 căn dịch vụ trở lên (278 căn). Nhưng chỉ 2 vị trí là một tài khoản đăng cả 3 căn tại một điểm, và cả hai thuộc tài khoản tổng hợp. Tức là nhiều căn trong cùng một toà thường do **nhiều người khác nhau** đăng (môi giới đăng chung một toà), chứ không phải một chủ đăng cả toà. (đã xác minh số đếm; ý nghĩa là suy ra)

### 1.5 Điều rút ra về nhu cầu

- **Có tín hiệu:** một nhóm nhỏ (13–27 tài khoản) giữ gần một nửa số căn dịch vụ đang đăng — tức nếu họ là chủ thật thì mỗi người có chừng 10–20 căn, đúng nhóm có nhu cầu quản lý còn trống.
- **Thiếu bằng chứng:** họ có đau nỗi «quản lý căn» không, có sẵn lòng trả không, có muốn qua TrueNest không. Không nguồn nào trong repo trả lời được. Chủ dự án từng dặn (30/10, memory `reference-nhatot-seller-data`) rằng «nhu cầu» đo từ nguồn này chỉ là phép gần đúng.
- **Cỡ thị trường (đo từ Nhà Tốt, chỉ một sàn):** nếu tất cả 27 tài khoản trả đúng giá Premium hiện tại 149.000 ₫/tháng thì là 27 × 149.000 = **4,0 triệu ₫/tháng**; nếu có 100 chủ trả thì 14,9 triệu ₫/tháng. Đây là phép nhân minh hoạ, không phải dự báo. (nhãn: thiếu bằng chứng về số người trả)

---

## 2. Code hiện có dùng lại được bao nhiêu

Lưu ý phạm vi: tôi đã đọc quyền sở hữu, tệp Quản lý căn, mã tính phí nguồn deal và các tài liệu gói/phí; **chưa đọc hết đường chạy của bot khách thuê**. Phần bot khách mang nhãn chưa ai kiểm.

| Phần | Dùng lại được không | Nhãn |
|---|---|---|
| Quản lý căn: danh mục, lọc, chip trạng thái, ảnh, chế độ «chọn để gửi», chế độ chọn để xác nhận nhiều căn (`webapp/static/v3/pages-listings.js`, 1.511 dòng) | **Gần như nguyên.** Màn hình không hỏi «hoa hồng» hay «khách của ai» để vẽ danh sách | đã xác minh (đọc cấu trúc; chưa chạy thử với tài khoản chủ nhà) |
| Quyền sở hữu: mỗi dòng căn / khách / deal / trang chia sẻ có một cột `broker_id` (`db/ownership.py`) | **Dùng được ngay**: một chủ nhà đăng ký như một «môi giới» là xong, không cần bảng mới | đã xác minh |
| Xác nhận còn trống, xác nhận nhiều căn, trang chia sẻ `/s/`, khớp khách | Dùng lại được vì không phụ thuộc loại người dùng; nhưng **chưa thử** với một danh mục 15–20 căn của cùng một chủ | thiếu bằng chứng |
| Tìm khách: bot khách thuê, đề xuất căn, giữ chỗ trả lời | Cùng luồng. Nhưng căn của chủ nhà lọt vào chung kho với căn của môi giới → xem mục 2.3 | chưa ai kiểm |
| Mô hình phí (25% tiền nhà × số tháng ÷ 12 trên deal có khách TrueNest trong 90 ngày, Khanh chốt 13/12; `db/deal_source.py`) | **Mô hình sinh ra cho môi giới, không áp thẳng cho chủ nhà** — xem 2.2 | đã xác minh (mô hình), thiếu bằng chứng (chủ nhà chịu trả) |
| Gói Free / Premium 149.000 ₫/tháng (`db/gate.py`) | Dùng được; nhưng ngay môi giới trả phí cũng chưa có: DB local 04/12 ghi 5 môi giới cả 5 ở gói Free, 0 deal (tài liệu `tier-premium-2026-12-04.md`) | đã xác minh (theo tài liệu), staging hôm nay thiếu bằng chứng |

### 2.1 Thứ chủ toà nhà cần mà luồng môi giới chưa có

Chưa kiểm hết, nhưng đọc cấu trúc thì ba thứ nổi ra:
- **Căn nhóm theo toà.** Danh mục môi giới là danh sách phẳng. Chủ toà nhà quản lý 15–20 căn cùng địa chỉ thường nghĩ theo «toà» và «tầng» (thiếu bằng chứng: chưa hỏi họ).
- **Lịch trống theo ngày.** Hôm nay «còn trống» là một cờ trên căn (đã xác minh trong nghiên cứu `short-stay-segments-2026-10-18.md`, mục 0 ý 4). Chủ toà cho thuê tháng thì cờ đủ; cho thuê ngắn ngày thì không. Chế độ này **chỉ nên phục vụ thuê dài tháng** để khỏi dính chuyện đó.
- **Nhiều người cùng quản một toà** (chủ + quản lý). Quyền sở hữu hiện chỉ một chủ trên mỗi dòng.

### 2.2 Chủ nhà không có hoa hồng — TrueNest thu tiền thế nào

Bốn đường, chưa đường nào có bằng chứng:

| Đường | Cách thu | Vấn đề |
|---|---|---|
| A. Thuê bao | 149.000 ₫/tháng như Premium | Công cụ tương tự rẻ hơn hoặc miễn phí: Khutro 60.000 ₫/tháng tới 10 phòng; Simple House miễn phí tới 5 phòng (từ kết quả tìm kiếm, chưa mở trang gốc — thiếu bằng chứng); chủ toà 15–20 căn có thể thấy 149.000 ₫ không đắt nhưng cũng không thấy lý do trả |
| B. Phí trên tiền nhà khi thuê được qua khách TrueNest | 25% tiền nhà × số tháng ÷ 12, như môi giới | Môi giới thu hoa hồng từ khách hoặc chủ rồi mới trả TrueNest; chủ nhà thu thẳng từ khách rồi **tự bỏ tiền túi** trả — việc trả này khó ép (chủ nhà có thể không ghi deal). Nhãn: thiếu bằng chứng |
| C. Phí theo lead | Trả mỗi khách mở liên hệ | Chưa có số khách đủ để định giá; không có lịch sử giá thị trường |
| D. Miễn phí, lấy dữ liệu | Chủ toà đưa căn vào để môi giới có hàng | Doanh thu 0; chỉ có lý do khi coi chủ toà là nguồn căn cho môi giới — đây là một sản phẩm khác (xem 2.3) |

### 2.3 Có xung đột với môi giới không (môi giới là xương sống)

Xương sống là quy định của chủ dự án (1/11, memory `feedback-intake-is-backbone-01-11`): không đề xuất cắt hay dời việc ở flow môi giới. Chế độ chủ nhà **không cắt flow môi giới**, nên không vi phạm câu đó. Nhưng có ba chỗ chạm:

1. **Cùng kho căn, cùng khách.** Nếu căn của chủ toà vào chung kho khớp với khách, môi giới sẽ thấy «đối thủ không tính hoa hồng». Đã xác minh về cấu trúc (một kho, một bot khách); chưa ai kiểm môi giới phản ứng ra sao.
2. **Môi giới đang đăng chính các căn của chủ.** Theo mục 1.4, nhiều căn cùng một toà do nhiều người khác nhau đăng. Chủ toà vào TrueNest sẽ đẻ ra bản trùng với bản môi giới đã đăng; hệ thống đã có gộp trùng (`duplicate_of`) nhưng chưa thử với trường hợp «chủ nhà vs môi giới cùng căn».
3. **Tiếng nói chung cho nhóm mời thử.** Nhóm môi giới đang được mời thử là môi giới; mời thêm chủ nhà vào cùng nhóm đổi thông điệp đã hứa với họ. Phần này là quyết định của Khanh (câu hỏi 3 bên dưới).

Hướng đi giảm xung đột: **tách kho** — căn của chủ nhà chỉ hiện cho khách khi môi giới có hợp tác (chủ cho phép), hoặc không hiện ở kho môi giới. Phải làm rõ trước khi code.

---

## 3. Thị trường: chủ căn hộ dịch vụ ở Việt Nam đang dùng gì

Phần này **mỏng**. Tìm kiếm trên web trả về nhiều bài quảng cáo, ít trang giá; hai trang quan trọng không đọc được. Ghi rõ từng ý.

| Công cụ | Dùng để làm gì | Giá | Nguồn | Nhãn |
|---|---|---|---|---|
| ACMan Building (ACMan) | Quản lý chung cư mini / căn hộ dịch vụ / phòng trọ: ghi điện nước, hoá đơn, kế toán | Không có giá trên trang; chỉ có form dùng thử miễn phí. Bài đăng 14/12/2020, không nhắc đăng tin tìm khách | [trang ACMan](https://acman.vn/phan-mem-quan-ly-chung-cu-mini.html) | đã xác minh (đã đọc) |
| Landager | Quản lý bất động sản cho thuê (quốc tế) | $0 (≤ 3 căn), $10/tháng (≤ 15 căn), $29/tháng (không giới hạn). Giao diện tiếng Anh/Tây Ban Nha/Pháp/Đức, không có tiếng Việt; mục «Listings» ghi «Soon» | [trang giá Landager](https://landager.com/vi/pricing) | đã xác minh (đã đọc) — không phải sản phẩm nhắm Việt Nam |
| Khutro | Quản lý phòng trọ | 60.000 ₫/tháng cho ≤ 10 phòng (gói 1) | Từ kết quả tìm kiếm, chưa mở được trang gốc | thiếu bằng chứng |
| Simple House | Quản lý phòng trọ | Miễn phí cho ≤ 5 phòng; gói trả phí không rõ | Từ kết quả tìm kiếm, chưa mở trang gốc | thiếu bằng chứng |
| Phần mềm khách sạn / homestay (ezCloud, KiotViet Hotel, DLD Partner) | Quản lý lưu trú, kênh bán, ngắn ngày | ezCloud không đăng giá; DLD Partner miễn phí; (từ nghiên cứu 18/10) | [`short-stay-competitors-2026-10-18.md`](short-stay-competitors-2026-10-18.md) | đã xác minh trong tài liệu cũ (đọc 17/10), chưa kiểm lại hôm nay |
| Nhà Tốt (đăng tin) | Tìm khách | Có gói PRO và «Tin Nổi Bật»; bài hướng dẫn nói PRO tiết kiệm hơn 86% so với mua tin lẻ, **không nêu số tiền**. Không tìm được bảng giá 2026 | [bài hướng dẫn Chợ Tốt](https://www.chotot.com/kinh-nghiem/?p=61105) | thiếu bằng chứng (giá) |

**Các kênh bạn nêu mà chưa có nguồn:** nhóm Zalo, Facebook, và việc chủ toà dùng cái nào để tìm khách — **tôi không tìm được nguồn nào đo hoặc nêu số**. Nhãn: chưa ai kiểm. Muốn biết thì phải hỏi trực tiếp chủ toà (việc này cần Khanh cho phép, tôi không liên hệ ai).

**Một thông tin có thể dùng:** các công cụ quản lý có sẵn đều tập trung vào **điện nước, hoá đơn, hợp đồng**, không phải **tìm khách**. Chỗ «tìm khách» của chủ toà là đăng Nhà Tốt hoặc nhờ môi giới. Đây là kết luận từ các trang đã đọc, không phải khảo sát — nhãn: thiếu bằng chứng.

---

## 4. Khuyến nghị

**Làm bản thử nhỏ, không dựng chế độ riêng.** Lý do xếp theo mức nặng:

1. Nhóm mục tiêu nhỏ và không tách được chắc chắn (13–27 tài khoản, có thể là môi giới chuyên một dòng).
2. Chưa có đường thu tiền nào có bằng chứng chủ nhà chịu trả.
3. Ngay phía môi giới chưa có người trả phí để so (5 môi giới đều Free, 0 deal theo tài liệu 04/12).
4. Khanh đã dặn không mở việc mới trước đợt mời môi giới (memory 13/12). Chế độ chủ nhà chỉ nên bắt đầu sau khi đợt thử môi giới có số.

### 4.1 Phạm vi tối thiểu của bản thử (gần như không code)

- 5–10 chủ toà (do Khanh chọn, mời tay, không do hệ thống tự nhắn) dùng **đúng luồng môi giới hiện có**: đăng ký như môi giới, đăng căn, xác nhận còn trống hàng tuần, gửi `/s/` cho khách.
- Không gói riêng, không thu phí trong bản thử. Chỉ ghi nhận.
- Căn của họ **không** vào kho chung với môi giới trong bản thử (cần Khanh duyệt; xem câu hỏi 2).
- Việc code duy nhất có thể cần: một cờ «chủ toà» trên tài khoản để lọc số liệu và để tách kho. Việc này cần đề bài riêng, không làm trong lượt này.

### 4.2 Cổng kiểm đo được (tôi đề xuất, Khanh sửa được; đặt trước khi chạy)

| Số cần đo | Ngưỡng để làm tiếp | Cách đo |
|---|---|---|
| Có ít nhất N chủ nhận lời thử | ≥ 5 chủ nhận trong số 10 được mời | Khanh đếm tay |
| Họ thật sự dùng | ≥ 4 chủ còn xác nhận còn trống ≥ 1 lần mỗi tuần suốt 4 tuần | Đếm sự kiện xác nhận trong DB staging |
| Có khách thuê thật qua TrueNest | ≥ 2 deal ghi nhận có khách từ TrueNest trong 8 tuần | Bảng deal + nguồn deal (đã có) |
| Chủ chịu trả | ≥ 3 chủ nói «sẽ trả» theo một trong bốn đường ở 2.2 khi được hỏi giá cụ thể | Phỏng vấn ngắn, ghi lại nguyên văn |

Không đạt hai số đầu thì dừng. Ngưỡng cam kết trước thì không nới sau khi thấy kết quả.

### 4.3 Rủi ro

- Dính chủ giả: không có cách chắc chắn kiểm một tài khoản là chủ thật (xem 1.2). Chưa có luật xác minh chủ sở hữu trong sản phẩm.
- Môi giới thấy mình bị cạnh tranh bởi căn không hoa hồng.
- Phân tâm: đợt mời môi giới chưa kết thúc.
- Thông tin sai nếu hiểu ngược cờ Nhà Tốt (mục 1.2).
- Pháp lý: lưu thông tin chủ nhà và người thuê trong một DB chung — đã có tài liệu pháp lý dữ liệu 04/12; chưa kiểm xem có cần sửa cho chủ nhà.

---

## 5. Các quyết định cần Khanh chốt (đưa thành popup)

**Câu 1. Có làm chế độ riêng cho chủ căn hộ / toà dịch vụ không?**
- (a) Không làm bây giờ, quay lại sau đợt thử môi giới *(Recommended)*
- (b) Làm bản thử nhỏ theo mục 4.1 ngay, song song với đợt mời môi giới
- (c) Dựng chế độ riêng đầy đủ (gói, nhóm toà, lịch) trước khi thử

**Câu 2. Nếu thử: căn của chủ toà có vào kho chung với căn của môi giới không?**
- (a) Không, kho riêng trong bản thử *(Recommended)*
- (b) Có, như một môi giới thường, để đo đúng phản ứng của môi giới
- (c) Chỉ khi môi giới nào bấm «hợp tác» mới thấy

**Câu 3. Nếu thử: mời chủ toà bằng cách nào?**
- (a) Khanh tự chọn 5–10 chủ và mời tay, không qua kênh nhóm môi giới *(Recommended)*
- (b) Gửi lời mời qua nhóm môi giới hiện tại
- (c) Nhờ tôi lập danh sách ứng viên từ Nhà Tốt để Khanh duyệt từng tên trước khi ai liên hệ

**Câu 4. Đường thu tiền thử hỏi chủ toà ở vòng phỏng vấn (chọn nhiều):**
- (a) Thuê bao hàng tháng *(Recommended)*
- (b) Phí theo lần thuê được (như môi giới)
- (c) Phí theo lead
- (d) Miễn phí, coi chủ toà là nguồn căn cho môi giới

**Câu 5. Ngưỡng cổng ở 4.2 có giữ nguyên không?**
- (a) Giữ nguyên *(Recommended)*
- (b) Siết (ví dụ ≥ 3 deal)
- (c) Nới (ví dụ ≥ 1 deal)

---

## Phụ lục: cách đo và độ tin

- Số liệu Nhà Tốt: đọc trực tiếp bản cục bộ, chế độ chỉ đọc; đếm theo nhóm trùng sẵn có (`dedup_clusters`), chỉ tin đang đăng; tách riêng tài khoản «Cộng Đồng Nhà Đất». Kiểm chéo: số tài khoản cá nhân + doanh nghiệp (299 + 343 = 642) khớp với tổng 642 tài khoản đang đăng.
- Hai số khác nhau cho căn dịch vụ (662 và 641) đã nêu ở 1.3, cùng một nguyên nhân (nhóm trùng có tin ghi hai loại).
- Phép đo là một sàn trong 3 tháng. Không đại diện cho chủ toà dùng Zalo, Facebook hoặc người quen. Phần đó **chưa ai kiểm**.
- Đã đọc lược đồ DB staging qua SSH chỉ đọc, không ghi, không đọc `.env`.
