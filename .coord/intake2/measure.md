# INTAKE2, số đo vòng 0 (31/10)

Cây đo: bản chép C:\tmp\ik2 từ D:\TrueNest\TrueNestNAME (HEAD dcc232c + diff FWDFIX chưa commit, 16 tệp). AI tắt, DB tạm. Tập RID mở chỉ đọc.
Script: .coord/intake2/measure/ (cand.py là luật ứng viên, dev.py, newpost.py, holdout.py). Chạy lại: python <script>.

## Ngưỡng cam kết TRƯỚC khi chạy bộ giữ riêng (viết lúc 31/10, chưa ai mở bộ giữ riêng)
Luật chỉ chỉnh trên DEV: 300 bài gold, 30 bài corpus giả lập, câu tay trong dev.py.
Không chỉnh luật sau khi chạy holdout.py; số xấu thì ghi nguyên.
- Cầu thuê: bộ RID150 (nhãn do chủ dự án chấm 26/10) độ phủ >= 70%, độ chính xác >= 85%. Trên 9.960 bài RID (đã lọc là tin thuê) nhận nhầm <= 20 bài (0,2%).
- Bán: 19 bài RID có nhãn bán (qc_reasons) độ phủ >= 75%. Trên 9.960 bài RID nhận nhầm <= 5 bài (0,05%), chưa kể các bài có nhãn bán.
- Nhiều giá: trên ba bộ có nhãn multi_unit (holdout_new, holdout_old, shape): báo trên bài nhãn một căn <= 3%, độ phủ >= 30%.

## Ngưỡng cam kết TRƯỚC khi chạy bộ mù (bản luật v2, viết trước khi chạy blind.py)
Bộ mù do một agent Sonnet viết, không đọc repo, không thấy luật (C:\tmp\ik2_run\blind.json, chép vào measure/blind.json).
- Cầu thuê: độ phủ >= 70% trên 50 tin; nhận nhầm <= 3 trên 60 tin cho thuê dễ nhầm.
- Bán: độ phủ >= 75% trên 30 tin; nhận nhầm <= 1 trên 20 tin thuê có chữ dễ nhầm.
- Nhiều giá: độ phủ >= 70% trên 25 tin; báo nhầm <= 2 trên 40 tin một giá.
- Bài mới: hàm chốt trước = (dài >= 40 và price_answer_is_new_post) hoặc dài >= 120. Nhận nhầm 0 trên 40 câu sửa; bắt >= 80% trên 30 bài ngắn.

## Ngưỡng cam kết TRƯỚC khi chạy bộ mù 2 (bản luật v3, sha 216715e46d9b, viết trước khi chạy blind2.py)
Bộ mù 2 do một agent Sonnet khác viết, không đọc repo, không thấy luật (measure/blind2.json). Giữ nguyên tỉ lệ ngưỡng của bộ mù 1, không nới.
- Cầu thuê: độ phủ >= 70% trên 30 tin; nhận nhầm <= 2 trên 40 tin quảng cáo nhắm người đang tìm nhà (5%, bộ 1 là 3/60).
- Bán: độ phủ >= 75% trên 15 tin.
- Nhiều giá: độ phủ >= 70% trên 15 tin; báo nhầm <= 1 trên 20 tin một giá (bộ 1 là 2/40).
- Bài mới, hàm không đổi: nhận nhầm 0 trên 20 câu sửa; bắt >= 80% trên 15 bài ngắn.

## Kết quả (số thật, chưa nới ngưỡng nào)

### Bản v1 trên bộ giữ riêng (sha 4a7f04b3a84f, measure/holdout_v1.txt)
- Cầu thuê RID150: phủ 109/135 = 80,7%, chính xác 96,5%. ĐẠT. RID nhận 18/9.960 ĐẠT (mẫu 12: 10 khách thật, 2 quảng cáo). Pulse LISTING 59/21.648 = 0,273%.
- Bán: 0/20 nhãn RID, TRƯỢT (>= 75%). Đọc lại: nhãn đều là xe, đồ điện tử hoặc gán sai, không phải bán nhà, nên bộ này không đo đúng thứ cần. RID nhận 15, TRƯỢT chữ (<= 5), nhưng đều "[BÁN - MONARCHY...]" là bán thật, thiếu nhãn. Ngưỡng đặt sai chỗ, không phải đạt.
- Nhiều giá: phủ 71/146 = 48,6% ĐẠT (>= 30%), báo trên nhãn một căn 61/2.363 = 2,58% ĐẠT (<= 3%). 75/75 bài trượt chỉ có một giá trong chữ. Mẫu 12 bài "báo nhầm": cả 12 thật sự nhiều giá theo khách Việt/nước ngoài hoặc thời hạn, 0/12 là bài một giá.

### Bản v2 trên bộ mù 1 (sha ce7675fb1a50, measure/blind_v2.txt, chạy một lần)
Cầu thuê 36/50 = 72% ĐẠT; nhận nhầm 25/60 TRƯỢT nặng (<= 3). Bán 27/30 = 90% ĐẠT; nhận nhầm 0/20 ĐẠT. Nhiều giá 18/25 = 72% ĐẠT; báo nhầm 2/40 ĐẠT. Bài mới: câu sửa nhầm 1/40 TRƯỢT (0), bài ngắn 24/30 = 80% ĐẠT.
Bộ mù 1 đã dùng để sửa thành v3, từ đây KHÔNG tính cổng. Số v3 trên nó (cầu thuê 42/50, nhận nhầm 2/60, bán 30/30, nhiều giá 24/25, một giá 0/40) là số nhiễm, chỉ ghi ở measure/blind_v3_on_used.txt.

### Bản v3 trên bộ mù 2, cổng hiện hành (sha 216715e46d9b, measure/blind2_v3.txt, chạy một lần, luật đóng băng cand_v3_frozen.py)
| Việc | Số | Ngưỡng | Kết quả |
|---|---|---|---|
| Cầu thuê phủ | 24/30 = 80% | >= 70% | ĐẠT |
| Quảng cáo bị nhận là cầu thuê | 6/40 = 15% | <= 2 | TRƯỢT |
| Bán phủ | 12/15 = 80% | >= 75% | ĐẠT |
| Quảng cáo bị nhận là bán | 0/40 | | sạch |
| Nhiều giá phủ | 13/15 = 86,7% | >= 70% | ĐẠT |
| Một giá báo nhầm | 0/20 | <= 1 | ĐẠT |
| Câu sửa nhầm thành bài mới | 0/20 | 0 | ĐẠT |
| Bài ngắn bắt được | 14/15 = 93,3% | >= 80% | ĐẠT |
6 tin nhận nhầm đều mở bằng người đọc đang tìm rồi mới chào hàng, kiểu "Ai đang tìm phòng... thì", "If you are looking for...". Bộ 2 cố ý toàn kiểu này, nên 15% là trần của kiểu tin đó, không phải tỉ lệ thật. Tỉ lệ nền đo trên dữ liệu thật: gold 2/300, cả hai đúng là khách; RID 18/9.960 = 0,18%; pulse 60/21.648 = 0,277%. Hậu quả mỗi ca: căn thật không tạo được. Vì vậy cần câu hỏi nút đi tiếp, xem báo cáo.
3 bài bán trượt đều có người thuê sẵn ("Bán căn hộ đang cho thuê 12tr/tháng... 2.9 tỷ"), chạy tiếp như tin cho thuê với giá thuê.

### Hàm bài mới, chốt: (dài >= 40 và price_answer_is_new_post) hoặc dài >= 120
- Gold 300/300, ngắn nhất 93. Corpus trước khi thêm nhánh dài: 27/30.
- 59 câu sửa từ test: price_answer_is_new_post nhầm 12, tất cả dài <= 24; L >= 25 hết nhầm.
- Bộ mù 1 theo L, câu sửa nhầm /40, bài ngắn /30: L25 4, 25; L30 2, 25; L35 2, 25; L40 1, 24; L45 0, 18; L50 0, 12.
- Bộ mù 2 theo L, /20, /15: L25 3, 14; L30 1, 14; L35 0, 14; L40 0, 14; L45 0, 13; L50 0, 9.
- Câu sửa dài nhất 47, bài ngắn ngắn nhất 38: hai tập chồng nhau, độ dài không tách hẳn. Ca nhầm còn lại "giá thuê 9tr, diện tích 50, quận Thanh Khê" (41 ký tự): nếu nhầm, A giữ nguyên và câu đó thành nháp, không mất dữ liệu.
- Nhánh dài >= 120 là phần thêm của tôi vì 19 bài gold không đủ 2 trường; chưa có quyết định riêng của chủ dự án.

### Gold và corpus với v3
Gold: cầu thuê 2 (đều khách thật), bán 0, báo nhiều giá 12 (trên 23 nhãn nhiều căn: dev v3 đúng 9, sai 3, trượt 14, trượt do bài chỉ ghi một giá). Corpus: 0, 0.

### Giới hạn phép đo
Cây đo chưa có "bỏ nha trần" của FWDFIX vòng 3. Bộ mù do mô hình viết, không phải tin thật. Bộ RID150, RID, pulse, holdout đều đã dùng để sửa v2 và v3, số v3 trên chúng ở measure/holdout_v3_on_used.txt không tính cổng: RID150 122/135, chính xác 97,6%; RID bán 20; pulse bán 362; nhiều giá phủ 74/146, báo 61/2.363.
Bộ mù 2 cũng đã nhiễm kể từ giờ: chỉnh luật tiếp thì cần bộ mù 3. Cổng sau code nên chạy bộ mù mới một lần, ba lần không cần vì luật tất định.

## Vòng 2 sau quyết định chủ dự án (31/10): bản v4
Đóng băng measure/cand_v4_frozen.py, sha 50384a6fabb9, trước khi có bộ mù 3. Các chỉnh: người đọc là người tìm ("Ai đang tìm...", "nhiều bạn đang tìm", "If you are looking..."), người viết chào hàng về sau, bài bán có người thuê, "cho thuê hoặc bán" giữ là tin thuê (phần này tôi thêm), "khách nước ngoài 11tr" không còn bị coi là tiền nước.
Không có số cổng nào cho v4 cho tới khi chạy bộ mù 3. Mọi số dưới đây trên bộ đã nhiễm, chỉ để biết không tụt: measure/blind_v4_on_used.txt, blind2_v4_on_used.txt, holdout_v4_on_used.txt.
- Bộ mù 2: quảng cáo nhận nhầm 0/40, bán 15/15 (đã chỉnh trên chính bộ này nên 0 và 100% không có giá trị cổng), cầu thuê 24/30, nhiều giá 13/15, một giá 0/20.
- Bộ mù 1: cầu thuê 42/50, nhận nhầm 2/60, bán 30/30, nhiều giá 24/25, một giá 0/40.
- RID150: phủ 122/135, chính xác 97,6%, không tụt so với v3. Pulse nhận cầu thuê 55/21.648 = 0,254%. Gold: cầu thuê 2, bán 0, nhiều giá 15.
- RID bán 20/9.960 chưa đổi.

Cảnh báo nhiều giá theo khách (quyết định 3): sửa "nước ngoài" đẩy báo trên nhãn một căn từ 61 lên 93/2.363 = 3,94%, vượt ngưỡng cũ <= 3% theo chữ. Đọc đủ 32 bài tăng thêm: cả 32 ghi giá khách Việt và khách nước ngoài khác nhau, đúng ý quyết định 3; nhãn multi_unit chỉ đếm số căn nên không phản ánh. Không nới ngưỡng, ghi là TRƯỢT theo chữ, trên bộ đã nhiễm. Bộ một giá đúng nghĩa: 0/20 và 0/40. Phủ giữ 74/146.

Bước tìm kiếm trong on_text (measure/querystep.py, kết quả mới): looks_like_query chạy trước bước lọc, khớp "xem tin", "tìm giúp". Gold 0/300, cầu thuê 3/80, quảng cáo 1/100 bị giữ lại ở đó, và môi giới Free thấy cổng Premium. 5/5 chuỗi tìm kiếm trong test ngắn hơn 40 ký tự. Đề bài: chỉ tìm kiếm khi không phải bài đầy đủ.

Phụ thuộc FWDFIX vòng 3: cây NAME đã bỏ "nha" trần, parser.py và feat_intake.py đã chép lại vào C:\tmp\ik2 trước số v4 và trước khi đếm test. looks_like_renter_request, looks_like_sale, has_several_prices không gọi is_rental_relevant; chúng chỉ dùng _rental_price_evidence của parser. Phần rác và "Bán nhà" ngắn có đi qua is_rental_relevant: test_guard_d2 xanh trước code là nhờ vòng 3 này.

## Bộ mù 3, chưa chạy
Lệnh: python .coord\intake2\measure\blind3.py, đọc measure/blind3.json, luật sha cố định, tự chặn chạy lần hai bằng blind3_v4.txt.
Định dạng: JSON UTF-8, đúng 3 khoá, mỗi khoá là mảng chuỗi không trùng: renter (>= 30), offer_ad (>= 40), sale_tenant (>= 15).
Ngưỡng cam kết, viết trước khi có bộ: cầu thuê phủ >= 70%; quảng cáo nhận là cầu thuê <= 5% (2/40); bán có người thuê phủ >= 75%; quảng cáo nhận là bán <= 5%; cầu thuê nhận là bán 0; bán nhận là cầu thuê 0.

## Bộ mù 3 trên v4 (measure/blind3_v4.txt, chạy một lần, đã nhiễm)
Cầu thuê 29/33 = 87,9% ĐẠT. Quảng cáo nhận là cầu thuê 4/44 = 9,1% TRƯỢT. Bán có người thuê 14/19 = 73,7% TRƯỢT. Quảng cáo nhận là bán 0/44, cầu thuê nhận là bán 0/33, bán nhận là cầu thuê 0/19, ĐẠT. Sau đó sửa cả hai nhóm trượt, nên bộ này không còn tính cổng.

## Bản v5 (cand_v5_frozen.py, sha ce33db2ac855), đóng băng trước khi có bộ mù 4
Đổi sang dấu hiệu cấu trúc: tin mở bằng "Ai..." hoặc tiêu đề hỏi, kèm giá thuê cố định (không có chữ ngân sách đứng trước), mô tả căn, và không có giọng cần, là cung. Tiêu đề hỏi còn cần lời liên hệ; mở bằng "Ai" thì không cần, vì một tin thật trong bộ 3 không có số liên hệ. "Ai có căn..." vẫn là hỏi, trừ "Ai có nhu cầu". Tin bán nhận theo cặp: chữ bán ở bất kỳ đâu cộng giá tỷ hoặc người thuê sẵn; "selling", "asking", "chuyển nhượng", "mua nhà" tính là chữ bán. Tin mở bằng cho thuê hoặc ghi cho thuê hoặc bán giữ là tin thuê. Đã bỏ "sở hữu" vì bắt nhầm một tin mặt bằng RID.
Số trên bộ đã nhiễm (không phải cổng, measure/v5check.py): bộ 1, 2, 3 cầu thuê 42/50, 24/30, 29/33, y v4, không tụt; quảng cáo nhận nhầm 2/60, 0/40, 0/44; bán 30/30, 15/15, 19/19; mọi quảng cáo và tin một giá nhận là bán 0; cầu thuê nhận là bán 0. RID150 không mất tin nào so với v4. RID 9.960: cầu thuê 18, bán 20, không tin nào khác v4 sau khi bỏ "sở hữu". Gold: cầu thuê 2, bán 0. Số 0 và 100% ở đây là do đã chỉnh trên chính các bộ này, đừng hiểu là luật hoàn hảo.

## Nhiều giá: đổi phép đo, không phải nới ngưỡng
Ngưỡng giữ <= 3%. Mẫu số cũ là nhãn multi_unit, đếm số căn, nên một căn ghi giá khách Việt và khách nước ngoài bị tính là báo nhầm (93/2.363 = 3,94% ở trên). Mẫu số mới là bài chỉ ghi một giá, đo trên khoá one_price của bộ mù 4. Không tính lại số cũ theo cách mới vì ba bộ cũ không có nhãn số giá; dùng chính luật để lọc sẽ thành vòng tròn.

## Bộ mù 4, chưa chạy
Lệnh: python .coord\intake2\measure\blind4.py, đọc measure/blind4.json, kiểm sha ce33db2ac855, tự chặn lần hai bằng blind4_v5.txt, in OVERALL.
Định dạng: JSON UTF-8, đúng 5 khoá, mảng chuỗi không trùng: renter (>= 30), offer_ad (>= 40), sale_tenant (>= 15), one_price (>= 40, ghi đúng một giá thuê), multi_price (>= 15, nhiều căn hoặc giá theo khách/thời hạn).
Ngưỡng ghi trước: cầu thuê phủ >= 70%; quảng cáo nhận là cầu thuê <= 5%; bán phủ >= 75%; quảng cáo nhận là bán <= 5%; cầu thuê nhận là bán 0; bán nhận là cầu thuê 0; nhiều giá phủ >= 70%; một giá báo <= 3%.
Trượt thì dừng, không có v6 trừ khi chủ dự án quyết.

## Bản v6 (cand_v6_frozen.py, sha b2a6d33c3e91), đóng băng trước khi có bộ mù 5. Chủ dự án chọn: chỉ chỉnh phần nhận tin bán
Kết quả bộ mù 4 trên v5 giữ nguyên là TRƯỢT 6/8; blind4.json từ đây chỉ để xem, không tính cổng. Tin "Căn hộ đầu tư, đang thuê 11 triệu, giá bán 2 tỷ 4" nhận CẢ HAI nhãn và nằm trong 11 tin đã phủ; lên máy thật nó vẫn là bán vì intake_verdict xét bán trước.

Đo trước khi viết luật, chỉ đọc: gold 300, RID 9.960, pulse 22.908 bài khác nhau (mọi intent), holdout_new 628, holdout_old 387, shape 1.494. 189 bài khác nhau chứa từ khoá, phân loại tay đủ 189: bán nhà 35, cho thuê thật 107, khác 47 (đồ cũ, doanh nghiệp, hỏi đáp). 35 + 107 + 47 = 189.
| Từ | Tổng | Bán nhà | Cho thuê | Khác |
|---|---|---|---|---|
| chuyển nhượng | 18 | 18 | 0 | 0 |
| nhượng lại | 6 | 4 | 2 | 0 |
| sang nhượng | 4 | 0 | 1 | 3 (bán cửa hàng/quán) |
| sang lại | 2 | 0 | 2 (một là "sửa sang lại") | 0 |
| thanh khoản | 8 | 6 | 2 (khớp nhầm "Tất Thành khoảng") | 0 |
| handover | 15 | 3 (ngày giao nhà của căn bán) | 12 | 0 |
| sell | 57 | 0 | 30 ("selling fast", chân trang "rent, buy, sell") | 27 |
| for sale | 22 | 4 | 5 ("not for sale") | 13 |
Một bài có thể chứa hai từ nên cột Tổng cộng lại 132, không phải 189. Gold gần như không có các từ này (1 bài "selling fast"); RID đã lọc là tin thuê; vì vậy số liệu chủ yếu đến từ pulse. Thêm 53 bài chuyển hợp đồng thuê thật (pass phòng, sublease, take over, nhượng hợp đồng, cho thuê lại): v5 và v6 đều nhận bán 0/53.
Rút ra: "nhượng lại" 2/6 = 33% là chuyển thuê, nên không đứng một mình được. "Handover" 0/15 mang nghĩa bán, nên không thêm vào luật. "Sell", "for sale" đứng một mình cũng không đủ, phải có cặp như v5.

Thay đổi so với v5: phần nhiều giá giữ nguyên. Phần tìm thuê thêm đúng một câu chặn đầu hàm: tin đã là bán thì không là tìm thuê; intake_verdict xét bán trước nên không đổi kết quả máy thật, chỉ đổi nhãn hàm. Phần bán: thêm chữ thanh khoản, cắt lỗ; cặp mở rộng thêm lợi suất, giấy tờ sở hữu; "nhượng lại", "sang nhượng" cần giá tỷ, lợi suất hoặc giấy tờ, không tính người thuê sẵn; giá tỷ + người thuê thứ ba là bán dù không có chữ bán; cả toà đang có thu nhập và không chào thuê, không tìm đối tác, không còn phòng trống là bán; chuyển hợp đồng thuê không có giá tỷ là cho thuê. "Hoặc cho thuê" chỉ còn tính là hai đường khi đi với chữ bán, vì một tin bán thật ghi "có thể ở hoặc cho thuê" bị bỏ lọt ở v5. Chưa sửa một hành vi có sẵn của v5: tin ghi "bán & cho thuê" vẫn tính là bán, không tính là hai đường.

Đổi nhãn v5 sang v6 (số trên bộ đã dùng, không phải cổng):
- Gold: 0 bài. Bán 0, tìm thuê 2, không đổi.
- RID: bán 20 lên 22. Pulse: bán 403 lên 419. Tổng 2 + 16 = 18 bài, đều từ không-bán sang bán, đọc đầu cuối cả 18: 17 nhà đất, 1 xe máy, 0 tin cho thuê.
- 107 bài cho thuê thật trong bảng trên: v5 nhận bán 0, v6 nhận bán 0.
- Tìm thuê: RID150 122/135 sai 3, y v5 (122 + 3 = 125 lượt nhận). Mọi bộ khác không đổi. Nhiều giá đổi 0 bài trên mọi bộ.
- Bộ 1, 2, 3: không đổi nhãn nào. Bộ 4: bán 11/16 lên 16/16 = 100%, bán nhận là tìm thuê 1/16 về 0/16, 5 + 1 = 6 dòng đổi. Số 100% này do chỉnh trên chính bộ đó, không phải cổng (blind4_v6_on_used.txt).
Còn bỏ lọt có chủ ý: "nhượng lại" bán nhà không ghi giá tỷ, v6 bắt 1/4. Bỏ lọt thì tin thành nháp cho thuê; bắt nhầm thì từ chối tin thuê thật, nên chọn bên này.

## Bộ mù 5, chưa chạy
Lệnh: python .coord\intake2\measure\blind5.py, đọc measure/blind5.json, kiểm sha b2a6d33c3e91, tự chặn lần hai bằng blind5_v6.txt, in OVERALL. Bộ mới do agent chưa thấy luật viết; đã chạy thử trên bản chép ở thư mục tạm bằng dữ liệu cũ để chắc script chấm và chặn đúng, chưa có blind5.json trong measure.
Định dạng: JSON UTF-8, đúng 6 khoá, mảng chuỗi không trùng: renter (>= 30), offer_ad (>= 40), sale_tenant (>= 15), one_price (>= 40), multi_price (>= 15), lease_transfer (>= 20, tin chuyển hợp đồng thuê, sang quán, cho thuê lại, không tin nào bán nhà).
Ngưỡng ghi trước, không nới: cầu thuê phủ >= 70%; quảng cáo nhận là cầu thuê <= 5%; bán phủ >= 75%; quảng cáo nhận là bán <= 5%; cầu thuê nhận là bán 0; bán nhận là cầu thuê 0; nhiều giá phủ >= 70%; một giá báo <= 3%; chuyển thuê nhận là bán <= 5%.
Nếu đạt: task và test của lượt phải đổi sha từ ce33db2ac855 sang b2a6d33c3e91 và port bản v6.

## Bản v7 (cand_v7_frozen.py, sha 5b6c219fc636), đóng băng trước khi có bộ mù 6
Chỉ đổi mẫu EITHER: nhận thêm nối & + và, cả hai chiều, cả tiếng Anh. Chủ dự án 31/10: dạng "BÁN & CHO THUÊ" là tin thuê.
Tin thật (pulse_posts thô, 84.248 tin, không phải cổng): tin Golden Bay id 2667047563797098 chuyển từ bán sang không bán; đó là tin duy nhất đổi phán quyết, 1/84.248. Kho RID 9.960 đã lọc là tin thuê nên không chứa dạng này (0 đổi), gold 0/300.
## Bộ mù 6 trên v7 (measure/blind6_v7.txt, chạy một lần, đã nhiễm)
Do Sonnet chưa thấy luật viết, 208 tin mô phỏng. Bán chấm theo điều kiện lên production (luật + ngoại lệ FWDFIX có giá thuê + số phòng, không tỷ).
9 chỉ số bộ mù 5 ĐẠT 9/9: cầu thuê 25/34 = 73,5%; quảng cáo nhận nhầm 2/45 = 4,4%; bán 17/18 = 94,4%; quảng cáo nhận là bán 0/45; cầu thuê nhận là bán 0/34; bán nhận là cầu thuê 0/18; nhiều giá 18/18; một giá báo nhầm 0/45; chuyển hợp đồng nhận là bán 0/24.
Hai chỉ số thêm, ngưỡng đặt trước: rao hai chiều nhận là cầu thuê 0/24 ĐẠT; rao hai chiều nhận là bán 8/24 = 33,3% TRƯỢT (cần <= 5%). 8 tin đều có chữ hoặc giá chen giữa, như "bán 3,9 tỷ & cho thuê 14tr". Tin thật (v7gap.txt, regex bắt 8/8 tin trượt): 1/590 tin v7 nhận là bán khớp dạng này, và là dòng chữ ký "ký gửi mua bán, cho thuê nhà đất", không phải căn rao hai chiều.

## Bản v8 (cand_v8_frozen.py, sha 09b4c151620c), chủ dự án chọn sau khi v7 trượt chỉ số thêm. Đóng băng trước bộ mù 7
Chỉ đổi EITHER: thêm giá chen giữa ("bán 3,9 tỷ & cho thuê"), "vừa bán vừa thuê", "bán gấp / cho thuê", chặn "cho thuê lại". Trước khi đo (v8check.txt, không phải cổng): 0 tin bán dịch chuyển trên các bộ 3, 4, 5, 6; 0/84.248 tin thô đổi so với v7.
## Bộ mù 7 trên v8 (measure/blind7_v8.txt, chạy một lần, đã nhiễm)
Sonnet mới, chưa thấy luật, 227 tin mô phỏng, nhóm bán có người thuê tăng lên 30 và có nối sát giá thuê.
9 chỉ số ĐẠT 9/9: cầu thuê 25/35 = 71,4%; quảng cáo nhận nhầm 0/45; bán 30/30; quảng cáo nhận là bán 0/45; cầu thuê nhận là bán 0/35; bán nhận là cầu thuê 0/30; nhiều giá 16/18 = 88,9%; một giá báo nhầm 0/45; chuyển hợp đồng nhận là bán 1/24 = 4,2%.
Rao hai chiều nhận là cầu thuê 0/30 ĐẠT; nhận là bán 3/30 = 10,0% TRƯỢT (cần <= 5%, v7 là 33,3%). Ba tin: "Thuê 9tr, bán 2,6 tỷ"; "Bán căn hộ 2,8 tỷ hoặc cho thuê 10tr"; "bán nhà 8 tỷ hay cho thuê 30tr".
