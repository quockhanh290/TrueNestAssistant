# Câu mô tả cho khối khách mới (LANDAUDIT lượt 2, 10/12/2026) — **CHỜ DUYỆT**

Khanh chọn thêm 3 màn khách: danh sách xem + đặt lịch xem (đặt trước khối «Chọn khung giờ»), và ghim bản đồ (đặt ở khối «Mô tả tiêu chí»). Không thêm: Lịch xem môi giới, «Hỏi thêm về căn».
**Mọi câu dưới đây là bản nháp, CHƯA ĐƯỢC DUYỆT.** Đã dựng sẵn trong landing (`landing/src/strings.json` idx.193–196; khối có `data-draft="cau-chua-duyet"` trong `index.html`) để Khanh xem chỗ đặt. Chưa deploy. Giọng theo các khối cạnh nó (idx.138–147): nhắc «Ember» bằng biểu tượng bot, câu ngắn, xưng «bạn».

## Khối A — ghim bản đồ (sau khối 1 «Mô tả tiêu chí tìm nhà của bạn», nhãn số tạm «+»)
Ảnh: màn Yêu cầu của khách cuộn tới bản đồ, có ghim + vòng bán kính chiếm phần lớn khung (`kh-map`, vi/en, sáng/tối). Bản đồ trong ảnh là **ô bản đồ minh hoạ** (không phải Google Maps thật): môi trường chụp không có khoá, dùng bản đồ vẽ sẵn thay cho ô Google để không có trạng thái lỗi.
- Tiêu đề vi: **Thả ghim vào nơi bạn muốn ở**
- Câu vi: Chạm lên bản đồ để thả ghim vào nơi bạn muốn ở, rồi chọn bán kính. Ember tìm các căn quanh điểm đó, bạn không cần biết tên quận hay tên đường.
- Title en: **Drop a pin where you want to live**
- Text en: Tap the map to drop a pin on your preferred location, then choose a radius. Ember looks for homes around that spot, so you do not need to know the district or street name.

## Khối B — danh sách xem + đặt lịch xem (trước khối 3 «Chủ động chọn khung giờ xem nhà», nhãn số tạm «+»)
Ảnh: 2 màn trên trang /s/ của khách: danh sách có thanh «Danh sách xem · 2 căn» + nút «Đặt lịch xem», rồi màn «Xác nhận đặt lịch xem» (các căn đã tích, một ngày + một buổi, thông tin của bạn). Chạm nút «Đặt lịch xem» để sang màn hai.
- Tiêu đề vi: **Gom các căn muốn xem vào một danh sách**
- Câu vi: Thêm từng căn bạn thích vào Danh sách xem, rồi chọn một ngày và một buổi cho cả danh sách. Môi giới sẽ chốt giờ cụ thể trong buổi bạn chọn.
- Title en: **Build one viewing list**
- Text en: Add each home you like to your viewing list, then choose one day and part of the day for all of them. The agent confirms the exact time within the part of the day you chose.

## Điểm Khanh cần quyết
1. Câu A, B (vi + en) như trên hay sửa.
2. Nhãn số của hai khối mới: đang là «+» để không đổi số các bước cũ và không làm sai câu «Sáu bước» ở đầu mục; nếu muốn đánh số lại 1–8 thì phải sửa câu «Sáu bước…» (idx.136) và các test đang khoá câu đó.
3. Ảnh ghim bản đồ dùng ô bản đồ minh hoạ vẽ sẵn: chấp nhận, hay chờ chụp bằng Google Maps thật (cần khoá do Khanh xử lý, tôi không đụng khoá).
