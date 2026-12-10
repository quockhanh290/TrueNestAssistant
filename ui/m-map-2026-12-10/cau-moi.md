# Câu mới của tab Bản đồ trang /m/ (MMAP, phương án B, Khanh chọn 10/12/2026)

Nguồn duy nhất của câu chữ: `webapp/broker_page_copy.py`. Chưa duyệt: Khanh duyệt trước khi merge.

| Mã | Vị trí | vi | en |
|---|---|---|---|
| M2 (đổi) | dưới bản đồ kéo-phóng | Mỗi vòng tròn là khu vực gần đúng của một căn, không phải vị trí chính xác. Chạm vòng để xem căn. | Each circle is the approximate area of one home, not its exact location. Tap a circle to see the home. |
| M2s (mới) | dưới bản đồ tĩnh (đường lùi) | Mỗi số là một căn, ghim ở giữa khu vực của căn, không phải vị trí chính xác. Chạm số để xem căn. | Each number is one home, pinned to the middle of its area, not its exact location. Tap a number to see the home. |
| M6 (mới) | đang tải bản đồ | Đang tải bản đồ… | Loading the map… |
| M7 (mới) | tên cụm (title/aria) | {n} căn ở đây. Chạm để phóng vào. | {n} homes here. Tap to zoom in. |
| M8 (mới) | không căn nào có tâm phường | Chưa có căn nào đủ thông tin khu vực để ghim lên bản đồ. | No home has enough area information to pin on the map. |
| M9 (mới) | nút trên thẻ căn nhỏ | Xem căn | View home |
| M10 (mới) | nhãn nút đóng thẻ | Đóng | Close |
| K7 (đổi) | tên tab | Bản đồ | Map |

Câu cũ dùng lại nguyên: M1 «{n} căn ở {k} khu», M3 «Vị trí theo khu, không ghi số nhà», M4 «{n} căn» (danh sách khu bên dưới bản đồ), M5 «Chưa tải được bản đồ. Xem danh sách khu bên dưới.» (không có khoá ảnh tĩnh).

Lý do đổi K7: «Bản đồ theo khu» không còn đúng, mỗi căn một vòng. Đổi K7 và M2 làm 3 tệp test của bộ brokerkho phải sửa theo (harness COPY, test_bk_map_ui, test_bk_public_page).
