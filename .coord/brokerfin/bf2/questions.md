# BF2: câu hỏi cần chủ dự án quyết (1/11/2026)

Sáu câu. Chưa có test nào cho các câu này. Q1 không chặn lượt; Q2 và Q3 chặn một phần việc 3 và 4; Q4, Q5, Q6 chặn toàn bộ việc 5 và 6.

## Q1. Môi giới nói "tới tháng 12" thì căn trống ngày nào? (việc 2)
Hiện nay: bot không đọc được cụm này. Cụm có ngày cụ thể thì lấy đúng ngày đã nói (15/12), không cộng một ngày.
Đề xuất: lấy ngày 1 của tháng đó, khớp cách bot đang hiểu "đầu tháng 12". Vì khách đang ở "tới tháng 12" có thể ở hết tháng, nên ngày 1 có thể sớm hơn thực tế; môi giới vẫn sửa được ở tóm tắt.
Hỏi thêm, cùng họ: có đọc luôn dạng ngày đứng trước ("Ngày 19/10 hết hợp đồng cũ") và "trống từ tháng 12" không? Đề xuất: có.
Số đo: 1/9.960 bài RID có cụm này, và đúng là dạng ngày đứng trước. RID là bài đã viết xong, không phải câu trả lời cho bot, nên tần suất thật ở bước hỏi ngày là thiếu bằng chứng.
Test hiện chỉ kiểm tháng 12, không kiểm ngày.

## Q2. Tin đã đủ 20 ảnh mà môi giới bấm "Tin đang xác nhận" thì sao? (việc 3)
Hiện nay (đã tái hiện): căn 20 ảnh, giữ 1 hoặc 3 ảnh, bấm nút: bot báo "Đã thêm 0 ảnh ✓", ảnh giữ bị mất, không quay lại chọn được.
Đề xuất: kiểm chỗ trước khi lấy ảnh ra. Không còn chỗ: giữ ảnh, hỏi lại, bỏ nút "Tin đang xác nhận", còn "Bài i" và "Căn mới". Thừa một phần: thêm phần vừa, phần dư giữ lại để chọn tiếp.
Đụng: feat_intake.py kept_paste_callback, thêm một hàm luật. Ảnh gửi lẻ tạo mỗi ảnh một câu hỏi riêng, nên ca dư nhiều sẽ có nhiều câu hỏi; chưa đo trên người thật.
Làm ngay không chờ: bỏ câu báo thành công giả.

## Q3. Cổng trên 300 căn còn không, khi chỉ còn hai gói? (việc 4)
Đề bài là dọn enterprise, nhưng enterprise không chỉ là một dòng cấu hình: nó là cổng "trên 300 căn thì không đăng thêm" ở bot và web. Quyết định 30/10 ghi hai gói; ghi chú lượt PLANRULES ghi cổng này "đứng ngoài, giữ nguyên"; 5 chỗ test đang ghim nó. Hai nguồn lệch nhau.
Cẩn thận: nếu chỉ bỏ chữ enterprise khỏi bảng thứ hạng, mọi môi giới trên 300 căn bị chặn mà không có gói nào để nâng.
A. Bỏ cổng: không có trần số căn.
B. Giữ trần 300, đổi lời thành liên hệ admin (đề xuất): chặn được tài khoản nền tảng, không cần gói thứ ba.
C. Giữ enterprise làm gói bán riêng, không hiện trên bảng giá.
Số đo: 0 môi giới enterprise ở mọi DB. Nhà Tốt 1.331 tài khoản, đúng 1 trên 300 căn (940 căn mọi trạng thái, là tài khoản nền tảng "Cộng Đồng Nhà Đất"), kế tiếp 210. DB TrueNest là dữ liệu thử.
Làm ngay không chờ: xoá dòng enterprise khỏi bảng trần tin mỗi giờ.

## Q4. Ở bước điểm nổi bật, tin rác có chứa số thì xử lý thế nào? (việc 5)
Nặng hơn báo cáo ban đầu. Đã đo trên cây INTAKE2:
- "Thu mua laptop cũ giá cao, gọi ngay 0905123460 để được báo giá tốt nhất nhé" (75 ký tự): SĐT của căn bị đổi sang số trong tin rác, chữ rác nối vào bài gốc, bot trả "Giá thuê chưa hợp lệ". Môi giới không được báo là SĐT đã đổi.
- "Vay tiền nhanh lãi thấp 0905123461" (34 ký tự): đổi SĐT, đổi loại nhà thành nhà nguyên căn.
- "Thu mua laptop cũ giá cao, thu mua điện thoại cũ, sửa máy tính tận nhà" (70): bot nói đã cập nhật, loại nhà thành nhà nguyên căn.
- "Thu mua laptop cũ giá cao" (25): thành một điểm nổi bật.
Mâu thuẫn: bảng trạng thái chốt 1/11 ghi ở bước này tin không phải bài đầy đủ là câu trả lời, kể cả từ 40 ký tự, không hiện nút câu sửa. Bảng chấm xanh vì chỉ kiểm không có nút, không kiểm SĐT căn. Nên đây là đổi một luật đã chốt, tôi không tự đổi.
Đề xuất: tin từ 40 ký tự, phán định không phải cho thuê, mà đọc ra trường có cấu trúc (SĐT, giá) thì không tự ghi vào căn, bot hỏi kèm nút "Đây là câu sửa cho căn này", không strike. Câu thật "Căn góc thoáng mát, gần chợ và trường học, nội thất mới tinh" (60 ký tự) không đọc ra trường nào nên vẫn vào điểm nổi bật.
Chưa giải quyết: tin dưới 40 ký tự kèm SĐT (ca "Vay tiền" ở trên) vẫn lọt, vì không tách được với câu sửa ngắn "đổi sđt 0905999888" nếu chỉ nhìn độ dài. Một lựa chọn là mọi lần đổi SĐT ở bước này đều nói rõ số cũ, số mới. Tin 25 ký tự thành điểm nổi bật cũng vẫn hở, môi giới thấy ở tóm tắt.

## Q5. Hai ngưỡng độ dài 40 và 120 ký tự có giữ không? (việc 6)
Đã đo lúc căn đang chờ:
- Bài cho thuê đủ thông tin 38, 39 ký tự: nhập vào căn đang chờ (đọc ra PN, SĐT, đường). 40 ký tự: thành bài mới.
- Bài 119 ký tự thiếu dấu hiệu: nhập vào căn. 120: bài mới.
- Câu sửa 119 ký tự không phải cho thuê: hỏi kèm nút. 125 ký tự: từ chối, có strike, ngược tinh thần "câu sửa không strike".
- Câu sửa thật 148 ký tự có phán định cho thuê: thành bài mới.
Trên 9.960 bài RID: dưới 40 ký tự 70 bài (1 là bài cho thuê), 40–119 ký tự 45 bài (27 cho thuê, 15 đầy đủ, 12 không), từ 120 trở lên 9.845. Bài cho thuê dưới 120 mà bị coi là không đầy đủ: 13/9.960 = 0,13%.
Câu sửa thật của môi giới: n = 0, không có dữ liệu. Nên phía bài đăng đo được là hiếm, phía câu sửa dài là thiếu bằng chứng.
Đề xuất: giữ 40, giữ 120 đến đợt thử, ghi lại câu sửa thật rồi đo. Riêng tin dài từ 120 ký tự phán định không phải cho thuê lúc căn chờ: cũng hỏi kèm nút thay vì từ chối có strike, đồng nhất với quyết định 1/11.

## Q6. Ba dạng rao hai chiều có xem lại bây giờ không? (việc 6)
Chủ dự án đã chọn giữ v8, xem lại khi có tin thật. Đo lại trên cây: "Bán căn hộ 2,8 tỷ hoặc cho thuê", "Bán nhà 8 tỷ hay cho thuê", "Thuê 9tr, bán 2,6 tỷ" vẫn bị coi là bán và bị từ chối; luật v8 khớp sha 09b4c151620c. Bộ mù 7: 3/30 = 10%, ngưỡng 5%.
RID: 8/9.960 bị phán bán, 0 có chữ thuê. Số 0 này không chứng minh gì vì RID đã lọc bài cho thuê. 84.248 tin thô: chỉ Golden Bay đổi phán quyết.
Chưa có dữ liệu mới so với lần quyết trước. Đề xuất: không đổi, giữ quyết định cũ, đợi tin thật của đợt thử. Nếu muốn xử lý sớm mà không đụng luật: khi từ chối tin bán có chữ "cho thuê", thêm nút để môi giới xác nhận đây là tin cho thuê; đó là chính nút từng được bàn và chưa chọn.

# Đã quyết 2/11 VN (chủ dự án chọn đề xuất Q2, Q3-B, Q4 kèm câu báo đổi SĐT, Q5; điều phối áp đề xuất Q1, Q6)
Xem memory project-brokerfin-decisions-01-11.
