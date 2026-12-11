# Bản tin thị trường Premium: câu chữ chờ Khanh duyệt nguyên văn (11/12/2026)

## CHỜ KHANH DUYỆT CUỐI (trước khi lên prod) — Khanh 11/12: «Cứ làm đi, cần duyệt lại cuối cùng thì ghi lại»
Code và staging dùng các câu/quyết định dưới đây như đang soạn; Khanh duyệt một lần trước prod.
- Câu chữ CHƯA duyệt nguyên văn: 1–23, 25–40 (40 câu gốc trừ câu 24), 41–42 (duyệt theo đề xuất, chưa đọc nguyên văn trên màn), 44, 45, 46, 47.
- Câu ĐÃ duyệt nguyên văn: 24 (bản bỏ Facebook), 43 «Tính lúc {08:05} sáng nay.».
- Quyết định agent/phiên tự đặt, chưa ai hỏi Khanh: lưới giá 0,5 tr cho bảng «% khách đủ» (giá căn lệch lưới thì không sinh thẻ giá);
  thêm 2 chỉ số dạng dài foreign_topic_pct, field_pct vào market_week; job dựng số 04:40, bù 05:30/06:30;
  mỗi env tự đọc bản chụp Radar; màu nét biểu đồ tối (token -mark pha nền 88%/82%).
  Bộ dựng (spec mục 13.4): không nhập 287 bài pulse cũ; «tuần» = tuần trọn Thứ Hai–Chủ nhật vừa xong; studio gồm căn 0 phòng ngủ; giữ kiểm «số còn tươi».
- Khi Khanh sửa câu nào: sửa bảng câu db/market/copy.py (một nơi duy nhất) và chạy lại sinh market-copy.js.

Chỉ gồm câu sẽ tới môi giới. Chữ trong {ngoặc} là số hoặc tên tự điền, ví dụ lấy từ số thật tuần 22–28/11.
Trả lời kiểu «duyệt hết», «duyệt hết trừ 7, 12», hoặc gõ câu sửa cho số nào. Ảnh minh hoạ cùng thư mục (01–18).

## Tin bot buổi sáng (gắn cuối bản tin sáng; 0 việc thì không có khối này) — ảnh 01
1. 📊 Thị trường hôm qua: {2} việc cho căn của bạn
2. • {3} khách mới tìm {2 phòng ngủ Sơn Trà}. Căn {2PN Võ Nguyên Giáp} {22} tr cao hơn ngân sách của {71}% khách loại này: xem lại giá
3. • {3} khách mới tìm {studio Ngũ Hành Sơn}: đăng lại bài {Studio Nguyễn Văn Thoại} hôm nay
4. Nút: Xem việc nên làm

## Tin bot sáng Thứ Hai — ảnh 05
5. 📈 Tuần {22–28/11}: {5} việc nên làm
   (mỗi dòng dưới = tiêu đề ngắn của thẻ việc + số chính)
6. Thị trường: {57}% khách hỏi thời hạn thuê, chỉ {8}% tin ghi.
7. Nút: Bản tin thị trường tuần

## Tab «Nên làm» — ảnh 02, 03, 04
8. Đầu tab: {5} việc nên làm tuần này cho {12} căn của bạn.
9. Dấu giờ: Cập nhật 07:00 sáng nay · chỉ bạn thấy
10. Thẻ giá — tiêu đề: Xem lại giá căn {tên} ({22} tr)
    Lý do: Chỉ {29}% khách tìm {2 phòng ngủ} ở {Sơn Trà} có ngân sách từ {22} tr. {62}% trong {284} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở {22} tr có {27}% khách {2 phòng ngủ} đủ ngân sách, hạ {20} tr là {39}%.
    Nút: Sửa giá
11. Thẻ mốc giá — tiêu đề: {Studio Nguyễn Văn Thoại}: {8} tr thay vì {8,5} tr mở thêm khách
    Lý do: {8} tr là mốc khách {studio} hay đặt: {49}% khách có ngân sách từ {8} tr, chỉ {41}% từ {8,5} tr. Giá chào trung vị của {594} tin {studio Ngũ Hành Sơn} tuần này là {8} tr.
    Nút: Sửa giá
12. Thẻ bổ sung — tiêu đề: Ghi {wifi và độ yên tĩnh} cho {5} căn
    Lý do: Tuần này {242} khách viết tiếng nước ngoài: {26}% hỏi wifi, {22}% hỏi yên tĩnh. Chỉ {5,8}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.
    Nút: Bổ sung
13. Thẻ gửi khách — tiêu đề: Gửi {Sông Hàn Residence 1PN} ({10} tr) cho khách của bạn
    Lý do: Căn rẻ hơn {62}% tin {1 phòng ngủ Hải Châu} tuần này (trung vị {11,2} tr). Khách tự tìm {1 phòng ngủ ở Hải Châu} ít ({4} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.
    Nút: Chọn khách
14. Thẻ bài đăng — tiêu đề: Ghi số tháng cọc ngay trong bài đăng
    Lý do: Khách nhắc tới cọc tăng từ {6,0}% lên {10,5}% tuần này, mức tăng vượt ngưỡng ngẫu nhiên.
    Nút: Bài đăng sẵn
15. Chân thẻ (độ chắc), ba mẫu: «{52} khách có ngân sách, từ 11/10» · «{242} bài khách, tuần 22–28/11» · «chỉ {4} bài khách tuần này: ít số»
16. Chân tab: Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.

## Tab «Thị trường» — ảnh 06, 07, 15
17. Đầu tab: Tuần {22–28/11}: {5} điều đáng biết về thị trường cho thuê Đà Nẵng.
18. Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi
    {57}% khách nhắc thời hạn thuê, chỉ {7,9}% tin ghi. Khách viết tiếng nước ngoài: {63}%.
19. Căn {2 phòng ngủ}: khách trả thấp hơn giá chào khoảng {4} tr
    Khách tìm {2 phòng ngủ} chịu trả trung vị {16} tr; căn hộ {2 phòng ngủ} chào {20} tr. Chỉ {39}% khách {2 phòng ngủ} có ngân sách từ {20} tr.
20. {Sơn Trà}: nhiều khách, ít tin
    {63}% khách có nêu khu nhắc tới {Sơn Trà}, nhưng {Sơn Trà} chỉ chiếm {29}% tin đăng.
21. Khách nước ngoài hỏi những thứ tin đăng ít ghi
    {59}% bài khách viết tiếng nước ngoài. Trong đó {26}% hỏi wifi, {22}% hỏi yên tĩnh, {14}% hỏi chỗ làm việc; chỉ {5,8}% tin ghi wifi.
22. Khách hỏi về {cọc} nhiều hơn
    Khách nhắc tới {cọc} tăng từ {6,0}% lên {10,5}% so với tuần trước, mức tăng vượt ngưỡng ngẫu nhiên.
23. Dòng nối (chỉ khi phát hiện đã sinh thẻ việc): → Việc số {N} cho căn của bạn
24. (ĐÃ DUYỆT 11/12, bỏ Facebook) Chân tab: Nguồn: bài khách tìm nhà và tin cho thuê ở Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.

## Tab «Số liệu» — phần Tra giá (biểu đồ thước giá kiểu A) — ảnh 08, 09, 18
25. Nhãn chọn: Quận · Số phòng ngủ
26. Tiêu đề khung: Giá chào và khách chịu trả
27. Hai số lớn: «Giá chào trung vị» {20 tr}, dòng dưới «{1.358} tin · 30 ngày»; «Khách chịu trả trung vị» {16 tr}, dòng dưới «{52} khách ghi ngân sách»
28. Trên thước: «Giá chào {20} tr» · «Khách {16} tr» · «Phần lớn tin chào {15–25} tr»
29. Tiêu đề khung dưới: Đặt giá này thì bao nhiêu % khách đủ ngân sách
30. So các quận: {2 phòng ngủ}: so các quận — cột «Giá chào» / «Phần lớn» / «Khách trả»; ô thiếu số ghi «ít khách»
31. Chân: Giá chào: căn hộ và studio trên tin cho thuê 30 ngày tới {28/11}, đã bỏ tin trùng. Khách trả: ngân sách ghi trong bài khách tìm nhà từ 11/10 (thiếu 18–30/10), chỉ hiện khi có từ 30 khách ghi ngân sách. «Phần lớn» = nửa giữa số tin.

## Tab «Số liệu» — phần Số liệu tuần — ảnh 16, 17
32. Tiêu đề: Số liệu tuần · Tuần {22–28/11} so với {15–21/11}
33. Ô số: «Khách tìm nhà» {411}, dưới «Tuần trước: {397}»; «Tin cho thuê mới» {15.545}, dưới «Tuần trước: {17.051}»
34. Bảng: «Giá chào căn hộ (trung vị)», cột «Tuần này» / «Tuần trước», đuôi «{n} tin». Không có mũi tên tăng/giảm trừ khi chênh vượt nhiễu (đo 11/12: 2PN 19 → 20 tr là nhiễu).
35. Khối: «Khách nhắc gì» (8 chủ đề nhiều nhất, % trên bài khách trong tuần)

## Gói Miễn phí và trạng thái — ảnh 10–14
36. Gói Miễn phí (thấy việc số 1, còn lại khoá): {4} việc còn lại có trong gói Premium
    Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.
37. Chưa có số: Số hôm qua chưa về
    Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.
    Nút: Xem bản tuần
38. Lỗi mạng: Không tải được bản tin
    Kiểm tra kết nối mạng rồi thử lại.
    Nút: Thử lại
39. Hết phiên: Phiên đã hết hạn
    Đóng mini app rồi mở lại từ bot để tiếp tục.
40. Đang tải: khung xám, không có chữ.

## Thêm 11/12 chiều (theo trả lời của Khanh cho 7 câu hỏi) — chờ duyệt nguyên văn
41. (thay chân thẻ ở câu 15, đã duyệt theo đề xuất) {52} khách có ngân sách, 90 ngày qua
42. (thay chân Tra giá ở câu 31, đã duyệt theo đề xuất) Khách trả: ngân sách ghi trong bài khách tìm nhà 90 ngày qua, chỉ hiện khi có từ 30 khách ghi ngân sách.
43. (giờ tính trong tin bot, ĐÃ DUYỆT) Tính lúc {08:05} sáng nay.
44. CHỮ NHỎ dưới tab «Số liệu» (Khanh: «fine print subject to availability of data»):
    (bản 2, Khanh 11/12: không nói «thu được», nói độ đầy đủ của dữ liệu thị trường) Số liệu phụ thuộc vào độ đầy đủ của dữ liệu thị trường, nên có lúc chưa sát; ô ghi «ít khách» là chưa đủ số để dựa vào.
45. CHỮ NHỎ cuối mỗi thẻ «Nên làm» (dòng nhỏ dưới nhãn độ chắc):
    (bản 2) Gợi ý phụ thuộc vào độ đầy đủ của dữ liệu thị trường; nhãn độ chắc ở trên cho biết số đủ tới đâu.
46. Gói Miễn phí, tin bot sáng (Khanh duyệt cách làm; câu dùng lại câu 1 «📊 Thị trường hôm qua: {N} việc cho căn của bạn», N đếm cả việc bị khoá, nút «Xem việc nên làm» mở app thấy việc số 1).

Cần Khanh để ý: câu 24 và dòng đầu màn ghi nguồn «nhóm Facebook». Quyết định 29/11 cho tin số đếm là không nói nguồn Facebook,
chỉ nói «người đang tìm thuê ở Đà Nẵng». Nếu giữ luật đó cho bản tin, câu 24 đổi thành:
24b. Nguồn: bài khách tìm nhà và tin cho thuê ở Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.
47. (MỚI, chờ duyệt) Dòng đầu màn, dưới «Thị trường cho thuê» (thay dòng cũ nhắc «nhóm Facebook»): Đà Nẵng · số liệu thị trường TrueNest theo dõi
Rà 11/12: ngoài 44, 45 và dòng đầu màn, không câu nào trong 1–47 nói «thu bài», «cào», «quét» hay «Facebook». Câu 15 «chỉ {4} bài khách tuần này: ít số» nói số bài khách trong tuần, không nói cách lấy; giữ.
