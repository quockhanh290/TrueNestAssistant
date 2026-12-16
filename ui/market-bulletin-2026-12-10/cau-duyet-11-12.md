# Bản tin thị trường Premium: câu chữ — ĐÃ DUYỆT 11/12

Khanh duyệt 11/12/2026 qua popup của điều phối, nguyên văn các lựa chọn:
1. Câu 1–23, 25–42, 44–60: «Duyệt hết» (24 và 43 đã duyệt trước đó → cả 60 câu đã duyệt).
2. **ĐỔI LẠI (Khanh nhắn thẳng 11/12 tối: «Để 1 chữ số thập phân có vẻ đáng tin cậy hơn đó», popup chọn «Một số lẻ mọi chỗ»):**
   mọi % bản tin (màn, câu phát hiện, tin bot) hiện một số lẻ: 71,2% · 57,0% · 5,8%. Lệch mẫu ảnh 07/08 (mẫu ghi số nguyên) — chủ ý.
   Lựa chọn cũ bị thay: Kiểu %: «57% (Recommended)» — từ 10% trở lên hiện số nguyên, dưới 10% một số lẻ (5,8%), như mẫu ảnh 07.
   Đã áp cho mọi câu bản tin (db/market/copy.py fmt_pct1, làm tròn một số lẻ trước rồi xét ngưỡng) và thanh % trên màn.
   Lưu ý: mẫu ảnh 02/06 có câu «cọc tăng từ 6,0% lên 10,5%»; theo luật mới sẽ hiện «6,0% lên 11%».
3. Tiếng Anh dòng Dashboard («Market», «Market bulletin», «To-dos, trends and price data»): «Duyệt».
4. Các luật tính số do phiên tự đặt (ngưỡng 5 phát hiện, tuần Thứ Hai–Chủ nhật, studio gồm căn 0 phòng ngủ, luật L0b/L5b bên dưới): «Giữ như đề xuất».
Câu 41/42 (90 ngày) đã thay chân thẻ câu 15 và chân Tra giá câu 31; code không còn chữ «từ 11/10» (đã grep db/market, api_market.py, pages-market.js, market-copy.js).

## ĐÃ DUYỆT 11/12 tối (Khanh nhắn «Duyệt hết» sau tệp duyet-nhanh-11-12.html, mục 2) — lưới giá 0,5 tr cho bảng «% khách đủ»; job 04:40 bù 05:30/06:30; mỗi env tự đọc bản chụp Radar; màu nét biểu đồ tối (token -mark pha nền 88%/82%); thêm 2 chỉ số dạng dài foreign_topic_pct, field_pct; không nhập 287 bài pulse cũ; giữ kiểm «số còn tươi».

## Ghi chép cũ (trước khi duyệt) — giữ để tra

## CHỜ KHANH DUYỆT CUỐI (trước khi lên prod) — Khanh 11/12: «Cứ làm đi, cần duyệt lại cuối cùng thì ghi lại»

- (11/12, lô L5b) Hai nhãn số lớn ở thước giá tách thành khoá riêng: «Giá chào trung vị», «Khách chịu trả trung vị» (đã có trong mẫu ảnh 08, nay nằm trong bảng câu). Câu phát hiện tab Thị trường hiện % một số lẻ («57,0%»), mẫu 07 ghi «57%» — chờ Khanh chọn.

- (11/12, sửa sau tầng 2) Bản tiếng Anh dòng Dashboard: «Thị trường» → «Market», «Bản tin thị trường» → «Market bulletin», «Việc nên làm, xu hướng và số liệu giá» → «To-dos, trends and price data» (webapp/broker_text.py).
Code và staging dùng các câu/quyết định dưới đây như đang soạn; Khanh duyệt một lần trước prod.
- Câu chữ CHƯA duyệt nguyên văn: 1–23, 25–40 (40 câu gốc trừ câu 24), 41–42 (duyệt theo đề xuất, chưa đọc nguyên văn trên màn), 44, 45, 46, 47.
- Câu ĐÃ duyệt nguyên văn: 24 (bản bỏ Facebook), 43 «Tính lúc {08:05} sáng nay.».
- Quyết định agent/phiên tự đặt, chưa ai hỏi Khanh: lưới giá 0,5 tr cho bảng «% khách đủ» (giá căn lệch lưới thì không sinh thẻ giá);
  thêm 2 chỉ số dạng dài foreign_topic_pct, field_pct vào market_week; job dựng số 04:40, bù 05:30/06:30;
  mỗi env tự đọc bản chụp Radar; màu nét biểu đồ tối (token -mark pha nền 88%/82%).
  Bộ dựng (spec mục 13.4): không nhập 287 bài pulse cũ; «tuần» = tuần trọn Thứ Hai–Chủ nhật vừa xong; studio gồm căn 0 phòng ngủ; giữ kiểm «số còn tươi».
- Lô L0b + L5b (đặc tả mục 14, phiên viết đặc tả tự đặt 11/12 tối, chưa ai hỏi Khanh):
  · Chỉ số tuần: tỉ lệ khách tính trên bài khách trong tuần; tỉ lệ tin tính trên MỌI tin cho thuê trong tuần (kể cả tin không rõ quận);
    «khu khách tìm» tính trên bài có nêu khu (một bài nêu 2 quận tính cho cả hai, tổng có thể quá 100 %); ngân sách theo loại căn tính mọi loại nhà.
  · Ghép chủ đề khách ↔ trường tin: thời hạn ↔ hợp đồng, ngày vào ↔ ngày trống, thú cưng ↔ «cho nuôi», giá điện nước ↔ «giá đã gồm», wifi, điều hoà, bếp.
    Yên tĩnh, chỗ làm việc, số tháng cọc: tin Radar không có trường (cột cọc có trong Radar nhưng chưa đưa vào market.db) → không có số «tin ghi».
  · «Đổi thật» của chủ đề = z hai tỉ lệ ≥ 2 trên số đếm thô; chỉ xét 20 chủ đề có nhãn tiếng Việt (chủ đề khác như thang máy tăng mạnh cũng không nói).
  · Luật 5 phát hiện tab Thị trường (bỏ phát hiện không đủ điều kiện, không độn): cả tuần < 30 bài khách thì không phát hiện nào;
    (18) ≥ 30 % khách nhắc thời hạn, là chủ đề nhiều nhất, ≤ 15 % tin ghi, ≥ 10 bài tiếng nước ngoài;
    (19) loại căn có ≥ 30 ngân sách và ≥ 30 tin căn hộ trong tuần, giá chào trung vị cao hơn khách trả ≥ 2 tr (chọn loại lệch nhất; «khoảng» = làm tròn 0,5 tr);
    (20) ≥ 30 bài nêu khu và ≥ 30 tin, % khách nêu quận cao hơn % tin của quận ≥ 15 điểm (chọn quận lệch nhất);
    (21) ≥ 30 bài tiếng nước ngoài, ≥ 20 % trong đó hỏi wifi, ≤ 10 % tin ghi wifi;
    (22) chủ đề tăng có z ≥ 2 và tuần trước ≥ 30 bài khách (chọn z lớn nhất). Thứ tự hiện cố định 18 → 22.
  · Câu 19 «Chỉ {x}% khách … có ngân sách từ {giá chào}» tính trên ngân sách của TUẦN đó (mẫu cũ dùng 30 ngày).
  · Tab Số liệu, khối tuần: «Khách nhắc gì» 8 chủ đề có nhãn nhiều nhất, ▲/▼ khi z ≥ 2; bảng ngân sách «ít» khi < 30 khách;
    câu dẫn bảng ngân sách theo loại căn của phát hiện 19, không có thì loại nhiều khách nhất; khối khu: 3 quận khách nêu nhiều nhất;
    % ≥ 10 hiện số nguyên, < 10 một số lẻ (như mẫu).
  · Nhãn tuần «23–29/11», khác tháng «30/11–6/12»; dòng «Bản tuần · gửi sáng Thứ Hai» lấy ngày = Chủ nhật cuối tuần + 1.
  · Câu mới chờ duyệt nguyên văn: 48–60 dưới đây (nhãn chủ đề 58 lấy từ mẫu ảnh 16, đã thấy trên ảnh nhưng chưa duyệt chữ).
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
6. Thị trường: {57}% khách hỏi thời hạn thuê, chỉ khoảng {8}% tin ghi.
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
    Lý do: Tuần này {242} khách viết tiếng nước ngoài: {26}% hỏi wifi, {22}% hỏi yên tĩnh. Chỉ khoảng {5,8}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.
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
    {57}% khách nhắc thời hạn thuê, chỉ khoảng {7,9}% tin ghi. Khách viết tiếng nước ngoài: {63}%.
19. Căn {2 phòng ngủ}: khách trả thấp hơn giá chào khoảng {4} tr
    Khách tìm {2 phòng ngủ} chịu trả trung vị {16} tr; căn hộ {2 phòng ngủ} chào {20} tr. Chỉ {39}% khách {2 phòng ngủ} có ngân sách từ {20} tr.
20. {Sơn Trà}: nhiều khách, ít tin
    {63}% khách có nêu khu nhắc tới {Sơn Trà}, nhưng {Sơn Trà} chỉ chiếm {29}% tin đăng.
21. Khách nước ngoài hỏi những thứ tin đăng ít ghi
    {59}% bài khách viết tiếng nước ngoài. Trong đó {26}% hỏi wifi, {22}% hỏi yên tĩnh, {14}% hỏi chỗ làm việc; chỉ khoảng {5,8}% tin ghi wifi.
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

## Thêm 11/12 tối (lô L0b + L5b, đặc tả mục 14) — chờ duyệt nguyên văn
Tab «Thị trường» — ảnh 06, 07:
48. Dòng nhỏ dưới câu đầu tab: Bản tuần · gửi sáng Thứ Hai {30/11}
49. Câu đầu tab khi tuần không có phát hiện nào đủ ngưỡng (thay câu 17): Tuần {22–28/11}: số tuần này chưa đủ để rút ra điều đáng biết.
50. Tên loại căn trong câu 19 và câu dẫn bảng ngân sách: studio · 1 phòng ngủ · 2 phòng ngủ · 3 phòng trở lên
Tab «Số liệu», phần Số liệu tuần — ảnh 16, 17:
51. Khối: Khách chịu trả so với giá chào
52. Câu dẫn khối 51: Khách tìm căn {2 phòng ngủ} chịu trả trung vị {16} triệu; căn hộ {2 phòng ngủ} đang chào {20} triệu.
53. Cột bảng khối 51: «Khách» · «Giá chào»; đuôi dòng: «{47} khách», khi dưới 30 khách: «{10} khách · ít»
54. Khối: Khách hỏi, tin đăng có ghi không — chú giải «Khách nhắc» · «Tin đăng có ghi»; dòng: Thời hạn thuê · Giá điện nước · Wifi · Cho nuôi thú cưng
55. Khối: Khu khách tìm và khu có tin — chú giải «Khách nêu khu này» · «Phần tin đăng»
56. Câu dẫn khối 55: {41}% khách có nêu khu; nhiều khách nêu hơn một khu.
57. Chân phần tuần: Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.
58. Nhãn chủ đề (khối «Khách nhắc gì»; câu 22 dùng chữ thường đầu): Thời hạn thuê · Ngày vào ở · Xin ảnh kèm giá · Bếp riêng · Gần biển · Nội thất · Ánh sáng, cửa sổ · Wifi · Yên tĩnh · Máy giặt · Ban công · Điều hoà · Hồ bơi / gym · Chỗ làm việc · View · Thú cưng · Không gần công trình · Giá điện nước · Cọc · Không ẩm mốc
Thước giá tab Số liệu (câu 28 tách thành 3 khoá):
59. Nhãn chấm: «Giá chào {20} tr» · «Khách {16} tr»
60. Dòng dưới thước: Phần lớn tin chào {15–25} tr
