# LANDFIX 11/12/2026 - câu NHÁP (chưa duyệt, KHÔNG nằm trong trang)

Nhãn: **[xm]** đã xác minh đọc mã; **[tb]** thiếu bằng chứng; **[ck]** chưa ai kiểm.

## A. Hai mục thêm vào danh sách gói Premium
Giọng và độ dài theo các dòng bên cạnh (một dòng, dạng «Tên: ý chính», không chấm cuối).

### A1. Dữ liệu thị trường
Hiện trạng: bản tin thị trường (giá theo quận/loại căn, cung cầu tuần) mới có mẫu, chưa có trong app [xm: grep không thấy mã bản tin thị trường trong repo].

Bản thường (chỉ dùng khi tính năng đã chạy):
- vi: Dữ liệu thị trường: bản tin giá thuê theo quận và loại căn, cung cầu theo tuần
- en: Market data: a weekly briefing on rents by district and home type, and supply and demand

Bản «Sắp có»:
- vi: Dữ liệu thị trường (sắp có): bản tin giá thuê theo quận và loại căn, cung cầu theo tuần
- en: Market data (coming soon): a weekly briefing on rents by district and home type, and supply and demand

### A2. Gợi ý tối ưu tin đăng
Hiện trạng [xm, đọc `core/utils.py` dòng 170-207]: ĐÃ CÓ một phần. Điểm chất lượng tin 0-100 và danh sách trường còn thiếu (giá, SĐT, phòng ngủ, khu vực, diện tích, ≥ 3 ảnh, nội thất, thú cưng, mô tả) đã chạy và đã nằm ở gói Miễn phí («Đánh giá chất lượng tin đăng»). CHƯA có: gợi ý dựa trên thị trường (giá so với mặt bằng quận), gợi ý thứ tự ảnh, gợi ý tiêu đề/mô tả [xm: chú thích trong mã ghi «no market data needed»]. Nên nếu viết là tính năng Premium riêng thì phải nói đúng phần chưa có; nếu chỉ viết «gợi ý trường còn thiếu» thì trùng gói Miễn phí.

Bản thường (chỉ dùng khi phần gợi ý theo thị trường đã chạy):
- vi: Gợi ý tối ưu tin đăng: so giá với mặt bằng khu vực, gợi ý bổ sung ảnh và thông tin để tin dễ được chọn hơn
- en: Listing tips: compare your price with the area, and get hints on photos and details that help your listing get picked

Bản «Sắp có»:
- vi: Gợi ý tối ưu tin đăng (sắp có): so giá với mặt bằng khu vực, gợi ý bổ sung ảnh và thông tin
- en: Listing tips (coming soon): compare your price with the area, and get hints on photos and details to add

Ghi chú: cả hai bản thường nhắc «so với mặt bằng khu vực» nên phụ thuộc A1 (cần dữ liệu thị trường). Nếu A1 chưa chạy thì chỉ dùng bản «Sắp có».

## B. «Seven steps» (idx.136 + 7 bước của mục Ember, người đi thuê)

Nó đang liệt kê [xm, `landing/src/pages/index.html`, phần `kh-path`]: dòng phụ «Bảy bước giúp bạn tìm căn phù hợp, so sánh các lựa chọn và quản lý lịch xem hiệu quả» đứng dưới tiêu đề của bảy bước, mỗi bước một màn điện thoại minh hoạ:
1. Mô tả tiêu chí tìm nhà (nói nhu cầu, ghim bản đồ)
2. Nhận đề xuất các căn phù hợp
3. Gom các căn muốn xem vào một danh sách
4. Chủ động chọn khung giờ xem nhà
5. Chuẩn bị trước buổi xem (nhắc lịch, câu hỏi)
6. Lưu lại đánh giá sau khi xem
7. Linh hoạt cập nhật khi kế hoạch thay đổi

Gộp còn **4 bước** mà không mất ý (mỗi ý cũ vẫn còn một câu):
- 2+3: cùng một việc «từ đề xuất tới chọn căn» (bước 3 chỉ là cách chọn căn của bước 2).
- 4+5: cùng việc «lên lịch và đi xem».
- 6+7: cùng việc «sau buổi xem, và khi kế hoạch đổi».
- Bước 1 đứng riêng (khai nhu cầu).
Có thể gộp còn 3 (bỏ bước 1 vào 2) nhưng mất ý «ghim bản đồ» là điểm nổi của người thuê; không khuyên.

Tác động giao diện [xm]: mỗi bước hiện có một màn điện thoại (demo k1, k2, k2l, k3, k4, k5, k6). Gộp thì phải chọn demo nào đại diện cho bước gộp hoặc chạy hai demo nối nhau; quyết định này cần Khanh/phiên dựng demo, chưa làm.

Lệch cần Khanh biết [xm]: bản en của bước 6 và 7 (idx.153, idx.156) kể cụ thể hơn bản vi (en: «một giờ sau buổi xem Ember hỏi từng căn: thích / không hợp / có thể ký / không xem được»; vi chỉ nói «ghi nhận đánh giá»). Khi gộp nên viết lại cho hai bản nói cùng một ý.

### Tiêu đề phụ mới (thay idx.136)
- vi: Bốn bước giúp bạn tìm căn phù hợp, so sánh các lựa chọn và quản lý lịch xem hiệu quả.
- en: Four steps to find the right home, compare your options and manage your viewings with ease.

### Bốn bước gộp (tên bước + một câu)
1.
- vi: Mô tả tiêu chí tìm nhà của bạn
- vi (câu): Chia sẻ nhu cầu bằng ngôn ngữ quen thuộc, rồi thả ghim lên bản đồ vào nơi bạn muốn ở và chọn bán kính. Ember tự động tổng hợp ngân sách, số phòng ngủ, thời gian dự kiến chuyển vào để bạn rà soát, xác nhận hoặc điều chỉnh.
- en: Share what you are looking for
- en (câu): Write your need in your own language, then drop a pin on the map where you want to live and choose a radius. Ember reads out budget, bedrooms and move-in date, and asks you to confirm. Edit it later in the mini app.

2.
- vi: Nhận đề xuất và gom các căn muốn xem
- vi (câu): Ember chuyển yêu cầu đến những môi giới có căn khớp tiêu chí mà vẫn bảo mật thông tin liên lạc của bạn. Khi có đề xuất, bạn xem ảnh, so sánh, rồi thêm từng căn thích vào một Danh sách xem.
- en: Get offers and build your viewing list
- en (câu): Ember sends your request to agents whose listings match, while keeping your contact details private. When offers arrive, view photos, compare, and add each home you like to one viewing list.

3.
- vi: Chọn giờ xem và chuẩn bị trước buổi xem
- vi (câu): Chọn một ngày và một buổi cho cả danh sách; môi giới chốt giờ cụ thể và Ember báo ngay khi lịch được xác nhận. Thông tin liên lạc của bạn chỉ được chia sẻ với môi giới của căn bạn chọn, sau khi họ xác nhận giờ xem. Ember nhắc lịch và gợi ý câu hỏi cần trao đổi trước khi đặt cọc.
- en: Pick times and get ready to view
- en (câu): Choose a day and part of the day for the whole list; the agent confirms the exact time and Ember tells you as soon as it is confirmed. Your contact details are shared only with the agent of the home you chose, after the time is confirmed. Ember reminds you and suggests questions to ask before you pay a deposit.

4.
- vi: Đánh giá sau khi xem và đổi kế hoạch khi cần
- vi (câu): Sau mỗi buổi xem, bạn ghi đánh giá cho từng căn để so sánh trước khi quyết định. Khi lịch thay đổi, Ember giúp bạn chọn lại khung giờ khác; danh sách các căn đã lưu vẫn được giữ nguyên.
- en: Rate each viewing and re-plan when needed
- en (câu): After each viewing, rate each home so you can compare before you decide. If plans change, Ember helps you book another time; the list of homes you saved stays as it is.

## C. Việc Khanh thêm: nhãn «Giai đoạn 1/2/3»
Đã xoá (không phải câu nháp): ba nhãn «Giai đoạn 1 · Thiết lập nhu cầu», «Giai đoạn 2 · Khám phá lựa chọn», «Giai đoạn 3 · Đặt lịch và xem nhà» (bản en «Stage 1/2/3 ...») ở mục Ember. Ba câu còn nằm trong `strings.json` (idx.137, idx.141, idx.145) nhưng không còn dùng.
