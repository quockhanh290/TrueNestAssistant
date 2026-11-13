# Rà soát toàn bộ giao diện TrueNest, 30/10/2026

Người soát xem ảnh chụp khổ 390px, sáng và tối, trên dữ liệu thử.

**Phạm vi đã xem:** 35/38 màn (33 màn mini app, trang khách /s/ nhiều căn và một căn).

**Chưa xem được:**
- Chi tiết yêu cầu liên môi giới, chi tiết và sửa mẫu tin, bước "Xem lại" của luồng gửi.
- Chạm căn và đặt lịch trên /s/.
- Telegram thật, bàn phím, tai thỏ. Ảnh căn là ô xám.
- Trạng thái đang tải, rỗng, lỗi, hết phiên: đã chụp 7 màn nhưng mới đọc 4 (Căn, Khách, Hoa hồng, Trang chính).

**Kết quả:** không có lỗi chặn việc. 13 lỗi khó chịu nhiều, 8 khó chịu vừa, 6 đánh bóng. Một mục trong số đó đã loại, xem cuối tệp.

Các mục dưới đây là thấy trên ảnh, chưa kiểm trên điện thoại. Mục nào có thể do dữ liệu thử hoặc chưa kiểm thì ghi rõ.

## Nặng nhất

1. **Sửa hoa hồng:** nút "Xoá deal" màu xanh thường, trong khi "Huỷ lịch" màu đỏ. Nên đổi sang kiểu nút nguy hiểm có hỏi lại.
2. **Sửa hoa hồng:** ô nhập thô của trình duyệt (khung đen, ghi chú khối xám), khác hẳn form Ghi nhận hoa hồng. Nên dùng chung bộ form.
3. **Bài đăng hiện gì:** lựa chọn chưa chọn là chấm tím đặc, nhìn như đã chọn; lựa chọn đang chọn là ô tick vuông. Không biết chọn một hay nhiều. Nên dùng một kiểu vòng rỗng/đặc.
4. **Hết phiên:** trang chính nói đúng cách mở lại, còn danh sách căn, khách, hoa hồng lại hiện câu kỹ thuật "thêm ?demo=1&broker_id=… vào địa chỉ". Nên dùng một câu chung; câu kỹ thuật chỉ hiện khi bật chế độ dev.
5. **"Thêm căn" lặp 2–3 lần trên một màn** (dòng có mũi tên, nút +, nút xanh khi rỗng); màn Khách cũng lặp. Nên giữ một nút.
6. **Danh sách Căn hộ:** tới nửa màn mới thấy thẻ căn đầu tiên, vì phía trên có 3 dòng lối tắt, Chọn để gửi, ô tìm, bộ lọc, số đếm. Nên gom lối tắt vào một dòng.
7. **Trang khách /s/:**
   - Thanh ngôn ngữ dính góc trên trái, không lề, không có Tiếng Việt.
   - Dòng phụ thẻ căn bị cắt ("Trống ng…").
   - Khối nền xám/đen "Đã cho thuê…".
   - Chữ "1 ảnh" là chuyện của môi giới, không nên hiện cho khách.
8. **Căn hợp với khách:** không hiện tên khách; "9 căn khớp" mâu thuẫn "12 căn phù hợp" (chưa kiểm nguyên nhân); tên căn bị cắt và lặp giá.

## Khó chịu nhiều, còn lại

9. Số liệu lệch giữa các màn: Dashboard 12 trống + 2 thuê = 14, Hồ sơ "đang đăng 11/14"; điểm uy tín 82 trong khi hai thanh là 70% và 100%. Có thể do dữ liệu thử, chưa kiểm.
10. Mở thẳng /send/clients ra trang trắng chỉ có tiêu đề. Chưa kiểm đường vào thật.
11. Thêm căn hiện lỗi đỏ "Cần có ít nhất 1 ảnh" ngay khi vừa mở. Nên để chữ xám tới khi bấm lưu.
12. Bộ chọn ngôn ngữ ở Bài đăng bị cắt sát mép, không gợi ý cuộn; 中文 và Русский không thấy.
13. Gộp vào mục 7.

## Khó chịu vừa

14. Ô Zalo/Facebook/Số điện thoại ở Sửa hồ sơ và Thêm khách không viền, thiếu chữ gợi ý; muốn bỏ Zalo phải gõ chữ "xoa".
15. Chi tiết căn: "Mô tả" nằm sát mép ngoài thẻ; 7 dòng "Không xác định" gạch chân chấm trông như lỗi. Nên đổi thành "Chưa có" hoặc "Thêm".
16. Thẻ căn nào cũng lặp dải "Thiếu: ảnh, tiện ích, WC"; "Cùng tòa" khó hiểu; chữ "Pet friendly" tiếng Anh.
17. Tiêu đề lặp (Cài đặt/Cài đặt, Căn hộ/Quản lý căn). Chỉ thấy ở trình duyệt thường, chưa kiểm trong Telegram.
18. Đã chia sẻ: hai thẻ cùng tên "Gợi ý nhà cho thuê"; Huỷ đứng cạnh Mở cùng cỡ.
19. Mẫu tin: "Chỗ trống sẽ để [ ]" khó hiểu, "bạn chưa có…" viết thường, nhãn đỏ "Còn 3 chỗ trống" trông như lỗi, lẫn "bạn" và "em".
20. Thông báo: chữ "đang bật" chạm viền vòng 7/7; "Lead phù hợp", "Lượt dùng thử" khó hiểu.
21. Nâng cấp gói: "Chưa cài thông tin chuyển khoản". Có thể do cấu hình máy soát.

## Đánh bóng

22. Ảnh đại diện lấy chữ cuối tên nên "Khách Thử 02" thành "0".
23. Ô số liệu thừa dòng phụ khi bằng 0.
24. /s/ dùng nút So sánh đen/trắng, khác nút xanh mini app (có thể cố ý).
25. Form Đặt lịch/Hoa hồng lặp nhãn, câu hướng dẫn dài.
26. Mở thẳng /welcome ra "Không tìm thấy mục này". Chưa rõ đường vào thật, chưa tính là lỗi.

**Đã loại:** tưởng lịch xem và hoa hồng mất tên khách. Kiểm code thì máy chủ tự điền tên; đó là do dữ liệu thử chèn thẳng vào DB.

## Không thấy lỗi

- Tương phản sáng/tối đọc được ở mọi màn đã xem.
- Không cuộn ngang, trừ bộ chọn ngôn ngữ ở mục 12.
- Đang tải, lỗi mạng, rỗng đúng ở các danh sách đã xem.
- Thêm căn/khách/lịch/hoa hồng từ trang chính không quá 2 chạm.
- Không có mã màu viết tay ngoài tệp token; không có gọi Telegram, location, fetch ngoài lớp nền tảng.
- Có 13 cỡ chữ khác nhau (11 đến 30px), hơi nhiều.

## Thêm từ ảnh chụp điện thoại của chủ dự án, 30/10 (iPhone, Telegram thật)

27. **Cuộn xuống thì nội dung chạy dưới đồng hồ và nút Back.** Trang chi tiết, Sửa căn. `.tn-page-header` (app2.css:38) không ghim, không có dải nền che vùng trên. Đã đọc code.
28. **Sửa căn: ảnh hỏng, hiện dấu "?".** Khung chọn ảnh lấy ảnh nhỏ trước (pages-forms.js:319, :337) và không lùi về ảnh gốc khi lỗi. Log webapp có nhiều 404 ở `/media/*.jpg.thumb.jpg`. Căn trong ảnh dùng ảnh trên R2 nên chưa thấy log của đúng ca này. Nút xoá ảnh là vòng trắng to, dấu × tí hon.
29. Chi tiết căn: chữ "Thêm tên đường…" và mô tả sát mép trái thẻ (gộp với mục 15).
30. Sửa căn: gợi ý tiện ích vẫn hiện mục đã chọn (Hồ bơi, Bếp đầy đủ), và "Phòng gym" đã chọn cạnh gợi ý "Gym".
31. Sửa căn: ngày hiện "Oct 19, 2026" tiếng Anh trong khi gợi ý ghi ngày/tháng/năm; "Trống ngay" trông như đang chọn cùng lúc với ngày. Ô ngày do iOS vẽ, chưa kiểm có phụ thuộc ngôn ngữ máy không.
32. **Các khối dính nhau, lỗi hệ thống chứ không riêng màn nào.** Dashboard: thẻ "Hôm nay" dính 3 ô số; Căn hộ: "Chọn để gửi" dính nhóm phía trên; chủ dự án nhắc lại 30/10. app2.css chỉ có khoảng cách cho hai nhóm dòng liền nhau (dòng 283) và thẻ trong danh sách (dòng 345), không có luật chung cho các khối khác loại xếp chồng. Sửa bằng một luật khoảng cách chung, rồi quét mọi màn: đo khoảng cách giữa các khối liền kề trên ảnh 390px, không vá từng chỗ.
33. Sửa căn: đường kẻ giữa các ô chạy sát mép phải, lề trái có khoảng; Phí quản lý không có chữ gợi ý.
34. Sửa căn: nút "Lưu thay đổi" nhạt màu, không rõ vì sao. Chưa kiểm.
35. Dashboard hiện "Lịch xem nhà cần gói Pro": bị thay trong lượt PLANRULES. Chưa kiểm vì sao bị khoá nếu đợt thử chung đang bật.

## Thứ tự sửa đề xuất

0. Mục 27, 28 (thấy trên máy thật, dễ thấy nhất).
1. Mục 1–3 (đúng/sai rõ ràng, nhỏ).
2. Mục 4 và trang /s/ (mục 7).
3. Mục 5, 6, 16 (danh sách căn).
4. Mục 8, 9, sau khi đọc luật khớp và định nghĩa các số đếm.

Ảnh: `.coord/uireview/shots/` (98 tệp cả trang) và `.coord/uireview/fold/` (bảng ghép khung nhìn đầu, sáng và tối cạnh nhau).
