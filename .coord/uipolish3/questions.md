# UIPOLISH3: câu hỏi cho chủ dự án

Số đo gốc (máy thật 390 x 844): thẻ căn đầu tiên bắt đầu ở 442 px trên 844 px, tức hơn một nửa màn.
Trên màn Căn hộ nút "Thêm căn" hiện 2 chỗ khi có căn, 3 chỗ khi kho trống. Màn Khách: 2 chỗ.

**Q1. Nút "Thêm căn" và "Thêm khách" giữ ở đâu?**
- A (đề xuất). Giữ nút nhỏ cạnh dòng đếm ("12 căn  [+ Thêm căn]"); bỏ dòng trong nhóm đầu trang. Khi kho trống thì chỉ
  giữ nút lớn ở giữa màn trống. Lý do: bỏ dòng trong nhóm tiết kiệm đúng một dòng cao 44 px phía trên thẻ đầu;
  nút cạnh số đếm nằm ngay chỗ người ta nhìn danh sách; màn trống vẫn có lời mời rõ.
- B. Giữ dòng trong nhóm đầu trang, bỏ nút nhỏ. Nhược: nằm trên cùng, không tiết kiệm chiều cao, nút nhỏ bị bỏ ở nơi
  gần danh sách nhất.
- C. Để một nút nổi tròn kiểu "+". Luật dự án cấm nút nổi, nên không đề xuất.
Áp cùng một đáp án cho cả màn Khách.

**Q2. Hai lối tắt "Trang đã chia sẻ" và "Bài đăng sẵn", cùng nút "Chọn để gửi": gom thế nào?**
- A (đề xuất). Giữ cả hai lối tắt nhưng gom thành MỘT dòng hai ô cạnh nhau (kiểu hai ô chip lớn), và đưa "Chọn để gửi"
  lên cùng dòng với ô tìm kiếm hoặc dòng đếm. Lý do: còn đúng 2 chạm từ trang chính tới hai nơi đó (luật điều hướng
  yêu cầu ≤ 2); bỏ nhóm ba dòng và dòng "Chọn để gửi" riêng thu khoảng 130 đến 180 px, đủ để thẻ đầu lên khoảng 270-310 px (ước lượng từ chiều cao các dòng, chưa đo sau khi làm).
- B. Bỏ hẳn hai lối tắt khỏi màn Căn hộ, đưa lên trang chính hoặc vào Hồ sơ. Nhược: tăng số chạm hoặc đẩy lên trang
  chính vốn đã đầy (tối đa 5 dòng điều hướng).
- C. Gom vào một dòng "Công cụ" mở danh sách. Nhược: thành 3 chạm từ trang chính, vi phạm luật ≤ 2 chạm.

**Q3. Chữ thay cho "Pet friendly" (nhãn lọc và nhãn chip)?**
- A (đề xuất). "Nuôi thú cưng". Ngắn, đúng nghĩa lọc (căn cho nuôi), khớp chữ "thú cưng" đã dùng ở bot và thẻ căn.
- B. "Cho nuôi thú cưng". Rõ hơn, dài thêm 4 ký tự trên chip nhỏ.
- C. "Có nuôi pet được". Không đề xuất: vẫn lẫn tiếng Anh.

**Q4. Dải "Thiếu: ảnh, tiện ích, WC" trên mỗi thẻ căn: làm gì?**
Hiện nó nằm ở mọi thẻ chưa đủ thông tin và mỗi ô trong đó là nút mở thẳng form sửa đúng trường (nút thêm ảnh qua bot).
- A. Bỏ hẳn khỏi thẻ ở danh sách, chỉ giữ ở chi tiết căn (đã có banner "Thiếu thông tin" và ô "Chưa rõ").
  Ưu: danh sách gọn, thẻ thấp hơn. Nhược: mất lối sửa nhanh ngay từ danh sách.
- B (đề xuất). Rút thành một chấm nhỏ trên ảnh kèm số ("3 thiếu"), chạm vào mở form sửa. Lý do: vẫn có đường sửa một
  chạm từ danh sách, mà mỗi thẻ bớt một dải riêng (hiện chiếm một dòng cao khoảng 32 px mỗi thẻ). Trước khi chốt
  cần xem số thật: nếu đa số căn của một môi giới đã đủ thông tin thì dải ít lặp hơn ta tưởng (chưa ai đo trên dữ liệu thật).
- C. Chỉ hiện ở các căn thiếu giá hoặc ảnh (thông tin chặn việc gửi cho khách), ẩn nếu chỉ thiếu tiện ích, WC.
  Ưu: dải chỉ hiện khi có ý nghĩa. Nhược: thêm một luật cần giải thích.

**Q5. "Cùng tòa" khó hiểu: đổi chữ hay đổi chỗ hiện?**
Hiện nó xuất hiện dưới thẻ ở danh sách thường nếu có hai căn cùng toà, không chỉ lúc chọn để gửi.
- A (đề xuất). Chỉ hiện trong chế độ "Chọn để gửi", đổi chữ thành "Cùng toà với căn khác" (nói rõ so với cái gì).
  Lý do: nhãn này sinh ra cho việc chọn nhiều căn gửi khách (tránh gửi hai căn gần như giống nhau), ngoài chế độ
  chọn nó không phục vụ quyết định nào.
- B. Giữ như cũ nhưng đổi chữ thành "Cùng toà nhà". Ngắn, vẫn hiện mọi lúc.
- C. Bỏ hẳn nhãn. Nhược: mất cảnh báo khi chọn hai căn cùng toà để gửi.
