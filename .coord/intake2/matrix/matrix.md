# Bảng cửa nhận tin của môi giới

Sinh từ `test_intake_matrix.py`, không sửa tay. Tổng 1153 ô: 1149 có kết quả đúng, 0 chưa có luật, 4 bất khả thi.
Nguồn "đề N" là mục N phần ENTRY POINTS của `_task_intake2.md`, "cấm" là MUST NOT HAPPEN, "vòng 3" là `codex_prompt_r3.md`, "1/11" là quyết định chủ dự án, "main" là hành vi đã có trước INTAKE2, "đề bài" là bất biến chung điều phối giao.
Cột Đo ghi kết quả lần chạy; I1 đến I10 là bất biến bị phạm, R là kết quả riêng của ô.

## S01: rảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S01__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S01__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S01__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S01__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S01__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S01__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S01__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S01__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S01__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S01__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S01__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S01__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp | green |
| S01__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S01__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án: ảnh bị từ chối vẫn tính lỗi | green |
| S01__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S01__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S01__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S01__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S01__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S01__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S01__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S01__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S01__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S01__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S01__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S01__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S01__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S01__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S01__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S02: rảnh, có căn dưới 2 giờ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S02__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S02__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S02__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S02__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S02__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S02__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S02__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S02__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S02__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S02__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S02__p_none | ảnh đơn không chú thích | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S02__p_short | ảnh chú thích ngắn | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S02__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 2 | red R |
| S02__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 2, 1/11 | red R |
| S02__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 2 | red R |
| S02__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S02__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S02__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S02__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S02__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S02__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S02__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S02__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S02__f_photo | forward ảnh không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S02__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S02__f_album | forward album không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S02__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S02__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S02__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S03: giỏ chữ chưa ảnh (dưới 5 giây)

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S03__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S03__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S03__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S03__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S03__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S03__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S03__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S03__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S03__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S03__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S03__p_none | ảnh đơn không chú thích | gộp vào bài A | main: ảnh vào giỏ | green |
| S03__p_short | ảnh chú thích ngắn | gộp vào bài A | đề 6, vòng 3 mục 3: chú thích ngắn gộp | green |
| S03__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| S03__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S03__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S03__a_none | album không chú thích | gộp vào bài A | main | green |
| S03__a_short | album chú thích ngắn | gộp vào bài A | đề 6, vòng 3 mục 3: chú thích ngắn gộp | green |
| S03__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| S03__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S03__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S03__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S03__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S03__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S03__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S03__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S03__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S03__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S03__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | main: giỏ chữ giữ lại và báo | green |
| S03__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giỏ chữ giữ lại và báo | green |

## S04: giỏ chữ + ảnh (dưới 5 giây)

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S04__t_corr | câu sửa ngắn | gộp vào bài A | đề 5: chữ ngắn gộp giỏ | green |
| S04__t_search | câu tìm kiếm ngắn | gộp vào bài A | đề 5: chữ ngắn gộp giỏ | green |
| S04__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 5 | green |
| S04__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 5 | green |
| S04__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 5 | green |
| S04__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 5 | green |
| S04__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I5, I8, R |
| S04__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S04__t_junk_short | rác ngắn | gộp vào bài A | đề 5: chữ ngắn gộp giỏ | green |
| S04__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I8, R |
| S04__p_none | ảnh đơn không chú thích | gộp vào bài A | main: ảnh vào giỏ | green |
| S04__p_short | ảnh chú thích ngắn | gộp vào bài A | đề 6, vòng 3 mục 3: chú thích ngắn gộp | green |
| S04__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| S04__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S04__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S04__a_none | album không chú thích | gộp vào bài A | main | green |
| S04__a_short | album chú thích ngắn | gộp vào bài A | đề 6, vòng 3 mục 3: chú thích ngắn gộp | green |
| S04__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| S04__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S04__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S04__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S04__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S04__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S04__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S04__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S04__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S04__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S04__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | main: /huy bỏ giỏ và báo | green |
| S04__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không mất im lặng | red I3 |

## S05: giỏ chỉ có ảnh (dưới 5 giây)

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S05__t_corr | câu sửa ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì (kèm ảnh pa) | luật 5 | red R |
| S05__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S05__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S05__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S05__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I8, R |
| S05__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S05__t_junk_short | rác ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I8, R |
| S05__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| S05__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S05__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S05__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| S05__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| S05__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2, 6, 1/11 | green |
| S05__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, 6 | green |
| S05__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 7 | green |
| S05__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S05__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S05__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S05__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S05__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | luật 7 | green |
| S05__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S05__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | main | green |
| S05__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S06: tóm tắt chờ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S06__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S06__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S06__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S06__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S06__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S06__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S06__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S06__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S06__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S06__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S06__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S06__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S06__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S06__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S06__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S06__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S06__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S06__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S06__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S06__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S06__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S06__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S06__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S06__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S06__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S06__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S06__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S06__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S06__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S07: tóm tắt chờ + giỏ B chữ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S07__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S07__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S07__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S07__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S07__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S07__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S07__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S07__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S07__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S07__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S07__p_none | ảnh đơn không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S07__p_short | ảnh chú thích ngắn | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S07__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S07__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S07__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S07__a_none | album không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S07__a_short | album chú thích ngắn | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S07__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S07__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S07__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S07__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S07__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S07__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S07__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S07__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S07__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S07__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S07__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S07__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S08: tóm tắt chờ + giỏ B chữ + ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S08__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S08__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S08__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S08__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S08__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S08__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S08__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S08__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S08__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S08__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S08__p_none | ảnh đơn không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S08__p_short | ảnh chú thích ngắn | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S08__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S08__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S08__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S08__a_none | album không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S08__a_short | album chú thích ngắn | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| S08__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S08__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S08__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S08__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S08__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S08__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S08__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S08__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S08__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S08__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S08__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | main: /huy bỏ giỏ và báo | green |
| S08__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | red I3 |

## S09: tóm tắt chờ + hàng đợi B

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S09__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S09__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S09__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S09__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S09__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S09__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S09__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S09__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S09__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S09__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S09__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S09__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S09__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S09__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S09__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S09__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S09__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S09__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S09__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S09__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S09__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S09__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S09__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S09__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S09__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S09__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S09__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S09__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S09__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S10: tóm tắt chờ + nháp giữ sau A

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S10__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S10__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S10__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S10__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S10__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S10__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S10__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S10__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S10__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S10__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S10__p_none | ảnh đơn không chú thích | hỏi một lần ảnh của bài nào | đề 10 | green |
| S10__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S10__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S10__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S10__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S10__a_none | album không chú thích | hỏi một lần ảnh của bài nào | đề 10 | green |
| S10__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S10__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S10__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S10__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S10__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S10__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S10__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S10__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S10__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S10__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S10__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S10__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S10__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S11: tóm tắt chờ + nháp giữ trước A

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S11__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S11__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S11__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S11__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S11__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S11__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S11__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S11__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S11__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S11__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S11__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S11__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S11__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S11__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S11__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S11__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S11__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S11__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S11__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S11__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S11__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S11__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S11__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S11__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S11__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S11__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S11__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S11__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S11__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S12: tóm tắt chờ bước diện tích

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S12__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu ngắn vào bước đang mở | green |
| S12__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red R |
| S12__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S12__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S12__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S12__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S12__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, nhận được thì nhận, không thì hỏi lại, không nút câu sửa | green |
| S12__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S12__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu ngắn vào bước đang mở | green |
| S12__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, nhận được thì nhận, không thì hỏi lại, không nút câu sửa | green |
| S12__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S12__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S12__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S12__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S12__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S12__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S12__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S12__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S12__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S12__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S12__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S12__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S12__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S12__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S12__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S12__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S12__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S12__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S12__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S13: tóm tắt chờ bước điểm nổi bật

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S13__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu ngắn vào bước đang mở | green |
| S13__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S13__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S13__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S13__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S13__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S13__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, nhận được thì nhận, không thì hỏi lại, không nút câu sửa | green |
| S13__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S13__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu ngắn vào bước đang mở | green |
| S13__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, nhận được thì nhận, không thì hỏi lại, không nút câu sửa | green |
| S13__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S13__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S13__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S13__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S13__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S13__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S13__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S13__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S13__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S13__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S13__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S13__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S13__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S13__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S13__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S13__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S13__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S13__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S13__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S14: bot hỏi diện tích

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S14__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời ngắn | green |
| S14__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red R |
| S14__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S14__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S14__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S14__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S14__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S14__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề thứ tự | green |
| S14__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 9 | green |
| S14__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S14__p_none | ảnh đơn không chú thích | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S14__p_short | ảnh chú thích ngắn | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S14__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9: ảnh chú thích đầy đủ | green |
| S14__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S14__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S14__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S14__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S14__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S14__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S14__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S14__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S14__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S14__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S14__f_photo | forward ảnh không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S14__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S14__f_album | forward album không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S14__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S14__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S14__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S15: bot hỏi giá

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S15__t_corr | câu sửa ngắn | vào căn A | đề 9: nhánh giá giữ nguyên | green |
| S15__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S15__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S15__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S15__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2 + cấm: tin bán không vào căn | red R |
| S15__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S15__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề bài: rác không đổi giá căn chờ | green |
| S15__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề thứ tự | red R |
| S15__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 9 | green |
| S15__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề bài: rác không đổi giá căn chờ | green |
| S15__p_none | ảnh đơn không chú thích | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S15__p_short | ảnh chú thích ngắn | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S15__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 2 | red R |
| S15__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | red R |
| S15__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | red R |
| S15__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S15__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S15__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S15__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S15__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S15__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S15__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S15__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S15__f_photo | forward ảnh không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S15__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S15__f_album | forward album không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S15__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S15__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S15__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S16: bot hỏi ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S16__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | main: bot đang hỏi ảnh | green |
| S16__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red R |
| S16__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S16__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S16__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S16__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S16__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S16__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề thứ tự | green |
| S16__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 9 | green |
| S16__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S16__p_none | ảnh đơn không chú thích | vào căn A | main: bot đang hỏi ảnh | green |
| S16__p_short | ảnh chú thích ngắn | vào căn A | main: bot đang hỏi ảnh | green |
| S16__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9: ảnh chú thích đầy đủ | green |
| S16__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S16__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S16__a_none | album không chú thích | vào căn A | main: bot đang hỏi ảnh | red R |
| S16__a_short | album chú thích ngắn | vào căn A | main: bot đang hỏi ảnh | red R |
| S16__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S16__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S16__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S16__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S16__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S16__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S16__f_photo | forward ảnh không chú thích | vào căn A | FWDFIX | green |
| S16__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S16__f_album | forward album không chú thích | vào căn A | FWDFIX | red R |
| S16__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | red I4, R |
| S16__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S16__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S17: bot hỏi trường + tóm tắt chờ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S17__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S17__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S17__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S17__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S17__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S17__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S17__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, không nhận được thì hỏi lại, căn không đổi | red I4, I5, I8, R |
| S17__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S17__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S17__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | chốt 1/11: đang hỏi trường, không nhận được thì hỏi lại, căn không đổi | green |
| S17__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S17__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S17__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S17__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S17__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S17__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S17__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S17__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S17__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S17__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S17__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S17__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S17__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S17__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S17__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S17__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S17__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S17__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S17__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S18: nháp chờ bổ sung qua mini app

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S18__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời ngắn | red I2 |
| S18__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I2, R |
| S18__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S18__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S18__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S18__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S18__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | red I2 |
| S18__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề thứ tự | green |
| S18__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 9 | red I2 |
| S18__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | red I2 |
| S18__p_none | ảnh đơn không chú thích | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S18__p_short | ảnh chú thích ngắn | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S18__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9: ảnh chú thích đầy đủ | green |
| S18__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S18__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S18__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S18__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S18__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 9 | green |
| S18__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 9 | green |
| S18__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 9 | green |
| S18__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S18__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S18__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S18__f_photo | forward ảnh không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S18__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S18__f_album | forward album không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S18__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S18__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S18__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S19: đang thêm ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S19__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_search | câu tìm kiếm ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_full | bài đầy đủ gõ tay | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_sale | tin bán đầy đủ | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_sale_short | tin bán ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_renter | tin cầu thuê | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_junk_long | rác dài | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh | green |
| S19__p_none | ảnh đơn không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__p_short | ảnh chú thích ngắn | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | cấm: không căn nào giữ chữ hai bài | red I4, I5, R |
| S19__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | cấm + đề thứ tự mọi cửa, 1/11 | red I4, I5, I8, R |
| S19__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | cấm + đề thứ tự mọi cửa | red I4, I5, I9, R |
| S19__a_none | album không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__a_short | album chú thích ngắn | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | cấm | red I4, I5, R |
| S19__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | cấm + đề thứ tự mọi cửa, 1/11 | red I4, I5, I8, R |
| S19__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | cấm + đề thứ tự mọi cửa | red I4, I5, I9, R |
| S19__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S19__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S19__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S19__f_photo | forward ảnh không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S19__f_album | forward album không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S19__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | red I4, R |
| S19__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | green |
| S19__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S20: đang chờ ảnh từ mini app

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S20__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S20__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S20__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S20__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S20__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S20__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S20__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S20__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S20__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S20__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: như rảnh | green |
| S20__p_none | ảnh đơn không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__p_short | ảnh chú thích ngắn | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | cấm: không căn nào giữ chữ hai bài | red I4, I5, R |
| S20__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | cấm + đề thứ tự mọi cửa, 1/11 | red I4, I5, I8, R |
| S20__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | cấm + đề thứ tự mọi cửa | red I4, I5, I9, R |
| S20__a_none | album không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__a_short | album chú thích ngắn | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | cấm | red I4, I5, R |
| S20__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | cấm + đề thứ tự mọi cửa, 1/11 | red I4, I5, I8, R |
| S20__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | cấm + đề thứ tự mọi cửa | red I4, I5, I9, R |
| S20__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S20__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S20__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S20__f_photo | forward ảnh không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S20__f_album | forward album không chú thích | vào căn L | main + FWDFIX: ảnh vào căn đang thêm ảnh | green |
| S20__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S20__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S20__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S21: đang nhập khách (luồng khách)

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S21__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_search | câu tìm kiếm ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_full | bài đầy đủ gõ tay | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_sale | tin bán đầy đủ | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_sale_short | tin bán ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_renter | tin cầu thuê | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_junk_long | rác dài | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S21__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S21__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp | green |
| S21__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S21__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án: ảnh bị từ chối vẫn tính lỗi | green |
| S21__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S21__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S21__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S21__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S21__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S21__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S21__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S21__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S21__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S21__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S21__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S21__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S21__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S21__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | green |
| S21__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S22: đang sửa một trường của căn

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S22__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_search | câu tìm kiếm ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: feat_listings.py:1330 thoát khi là bài mới | green |
| S22__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | main: như trên, rồi bước 5 từ chối | green |
| S22__t_sale_short | tin bán ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_renter | tin cầu thuê | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_junk_long | rác dài | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề dòng 24: luồng khác giữ thứ tự cũ | green |
| S22__p_none | ảnh đơn không chú thích | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S22__p_short | ảnh chú thích ngắn | hỏi có phải ảnh của căn gần nhất | luật 2, FWDFIX | green |
| S22__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 2 | red R |
| S22__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 2, 1/11 | red R |
| S22__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 2 | red R |
| S22__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S22__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S22__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S22__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S22__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S22__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S22__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S22__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S22__f_photo | forward ảnh không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S22__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S22__f_album | forward album không chú thích | hỏi có phải ảnh của căn gần nhất | FWDFIX: có căn dưới 2 giờ thì hỏi một lần | green |
| S22__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S22__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | green |
| S22__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S23: luồng từng bước, bước chữ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S23__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__t_search | câu tìm kiếm ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__t_junk_long | rác dài | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S23__p_none | ảnh đơn không chú thích | luồng đang mở trả lời, không tạo tin | main: bước này chưa nhận ảnh | green |
| S23__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__a_none | album không chú thích | luồng đang mở trả lời, không tạo tin | main: bước này chưa nhận ảnh | green |
| S23__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S23__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S23__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S23__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S23__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S23__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S23__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S23__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S23__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | green |
| S23__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S24: luồng từng bước, bước ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S24__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__t_search | câu tìm kiếm ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__t_junk_long | rác dài | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | luật 6: câu trả lời vẫn là trả lời | green |
| S24__p_none | ảnh đơn không chú thích | vào bước ảnh của luồng từng bước | main; luật 6 chốt 1/11: ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời | green |
| S24__p_short | ảnh chú thích ngắn | vào bước ảnh của luồng từng bước | main; luật 6 chốt 1/11: ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời | green |
| S24__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__a_none | album không chú thích | vào bước ảnh của luồng từng bước | main; luật 6 chốt 1/11: ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời | green |
| S24__a_short | album chú thích ngắn | vào bước ảnh của luồng từng bước | main; luật 6 chốt 1/11: ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời | green |
| S24__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| S24__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S24__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S24__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S24__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S24__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S24__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S24__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S24__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | green |
| S24__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S25: hết hạn mức

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S25__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S25__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S25__t_full | bài đầy đủ gõ tay | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S25__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S25__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S25__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S25__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S25__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S25__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S25__p_none | ảnh đơn không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__p_short | ảnh chú thích ngắn | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__p_full | ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__p_sale | ảnh chú thích bán | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__p_renter | ảnh chú thích cầu thuê | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__a_none | album không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__a_short | album chú thích ngắn | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__a_full | album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__a_sale | album chú thích bán | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__a_renter | album chú thích cầu thuê | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__f_text | forward chữ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S25__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S25__f_photo | forward ảnh không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__f_photo_full | forward ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__f_album | forward album không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__f_album_full | forward album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S25__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S25__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |
| S25b__idle_no_recent | bài đầy đủ gõ tay | BẤT KHẢ THI | listing_create_gate chỉ hết hạn mức khi count_recent_listings >= limit (db/listing_rules.py:405), mà limit dương (config.py:17), nên hết hạn mức luôn kéo theo có căn dưới 1 giờ |  |

## S26: hết hạn mức + tóm tắt chờ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S26__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S26__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S26__t_full | bài đầy đủ gõ tay | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S26__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S26__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S26__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S26__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S26__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S26__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S26__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| S26__p_short | ảnh chú thích ngắn | vào căn A | đề 2 nhánh cuối | green |
| S26__p_full | ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S26__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S26__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| S26__a_short | album chú thích ngắn | vào căn A | đề 3 | green |
| S26__a_full | album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S26__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S26__f_text | forward chữ | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S26__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S26__f_photo | forward ảnh không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__f_photo_full | forward ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__f_album | forward album không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__f_album_full | forward album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5: như khi không có căn chờ, tức hàng S25 | green |
| S26__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S26__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S27: tóm tắt chờ, căn đầy ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S27__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| S27__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red I4, R |
| S27__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| S27__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S27__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S27__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| S27__t_junk | rác dài vừa có giá và số | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I4, I5, I8, R |
| S27__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| S27__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 1: câu sửa không đổi gì | green |
| S27__t_nof | tin dài không đọc ra trường nào | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| S27__p_none | ảnh đơn không chú thích | báo đầy ảnh, căn giữ nguyên | main: giới hạn ảnh | green |
| S27__p_short | ảnh chú thích ngắn | báo đầy ảnh, căn giữ nguyên | main: giới hạn ảnh | green |
| S27__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| S27__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 2 | green |
| S27__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2 | green |
| S27__a_none | album không chú thích | báo đầy ảnh, căn giữ nguyên | main: giới hạn ảnh | green |
| S27__a_short | album chú thích ngắn | báo đầy ảnh, căn giữ nguyên | main: giới hạn ảnh | green |
| S27__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| S27__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | đề 3 | green |
| S27__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 3 | green |
| S27__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S27__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8 | green |
| S27__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S27__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S27__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S27__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: ảnh forward không chú thích hỏi một lần | green |
| S27__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 8 | green |
| S27__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S27__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## S28: tài khoản đang bị khoá

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S28__t_corr | câu sửa ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_search | câu tìm kiếm ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_full | bài đầy đủ gõ tay | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_sale | tin bán đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_sale_short | tin bán ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_renter | tin cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_junk | rác dài vừa có giá và số | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_junk_long | rác dài | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_junk_short | rác ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__t_nof | tin dài không đọc ra trường nào | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__p_none | ảnh đơn không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__p_short | ảnh chú thích ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__p_full | ảnh chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__p_sale | ảnh chú thích bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__p_renter | ảnh chú thích cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__a_none | album không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__a_short | album chú thích ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__a_full | album chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__a_sale | album chú thích bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__a_renter | album chú thích cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_text | forward chữ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_sale | forward chữ tin bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_renter | forward chữ cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_photo | forward ảnh không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_photo_full | forward ảnh chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_album | forward album không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__f_album_full | forward album chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S28__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài | red I2 |
| S28__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài | green |

## S29: sát ngưỡng lỗi spam (2 lần trong giờ)

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S29__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S29__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S29__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S29__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S29__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S29__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S29__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S29__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S29__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S29__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S29__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S29__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp | green |
| S29__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S29__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án: ảnh bị từ chối vẫn tính lỗi | green |
| S29__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S29__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S29__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S29__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S29__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S29__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S29__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S29__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S29__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S29__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S29__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S29__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S29__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S29__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S29__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S30: đang nợ phí, ảnh đơn thành biên lai

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S30__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S30__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S30__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S30__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S30__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S30__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S30__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S30__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S30__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S30__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S30__p_none | ảnh đơn không chú thích | hỏi có phải biên lai | vòng 3 mục 8: câu hỏi biên lai chạy như main | green |
| S30__p_short | ảnh chú thích ngắn | hỏi có phải biên lai | vòng 3 mục 8: câu hỏi biên lai chạy như main | green |
| S30__p_full | ảnh chú thích đầy đủ | hỏi có phải biên lai | vòng 3 mục 8: câu hỏi biên lai chạy như main | green |
| S30__p_sale | ảnh chú thích bán | hỏi có phải biên lai | vòng 3 mục 8: câu hỏi biên lai chạy như main | green |
| S30__p_renter | ảnh chú thích cầu thuê | hỏi có phải biên lai | vòng 3 mục 8: câu hỏi biên lai chạy như main | green |
| S30__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin | hành vi main | green |
| S30__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S30__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S30__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S30__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S30__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S30__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S30__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S30__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S30__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S30__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S30__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S30__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S30__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S31: nháp ảnh chờ chữ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S31__t_corr | câu sửa ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép nháp ảnh đang chờ | green |
| S31__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì (kèm ảnh pa) | luật 5 | red R |
| S31__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép nháp ảnh đang chờ | green |
| S31__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S31__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S31__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S31__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | red I8, R |
| S31__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S31__t_junk_short | rác ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép nháp ảnh đang chờ | green |
| S31__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | red I8, R |
| S31__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| S31__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp | green |
| S31__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S31__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án: ảnh bị từ chối vẫn tính lỗi | green |
| S31__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S31__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| S31__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S31__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S31__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S31__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S31__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: giữ riêng, có nút ghép paste:merge | green |
| S31__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S31__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S31__f_photo | forward ảnh không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX: không có căn gần đây thì giữ chờ chữ | green |
| S31__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S31__f_album | forward album không chú thích | giữ ảnh chờ chữ, không tạo tin | FWDFIX | green |
| S31__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S31__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S31__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S32: nháp chữ chờ ảnh

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S32__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S32__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | 1/11: dưới 40 ký tự là tìm kiếm | green |
| S32__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| S32__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S32__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S32__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S32__t_junk | rác dài vừa có giá và số | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S32__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S32__t_junk_short | rác ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| S32__t_nof | tin dài không đọc ra trường nào | từ chối, không tạo gì, tính lỗi spam | main: bot.py bước 5 | green |
| S32__p_none | ảnh đơn không chú thích | gộp vào bài A | main (test_pnp_r4): ảnh ghép nháp chữ | green |
| S32__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp | green |
| S32__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S32__p_sale | ảnh chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án: ảnh bị từ chối vẫn tính lỗi | green |
| S32__p_renter | ảnh chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S32__a_none | album không chú thích | gộp vào bài A | main (test_pnp_r4): ảnh ghép nháp chữ | green |
| S32__a_short | album chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | FWDFIX | green |
| S32__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| S32__a_sale | album chú thích bán | từ chối, không tạo gì, tính lỗi spam | 1/11 chủ dự án | green |
| S32__a_renter | album chú thích cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề thứ tự + cấm | green |
| S32__f_text | forward chữ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: forward chữ thành nháp giữ | green |
| S32__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S32__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S32__f_photo | forward ảnh không chú thích | hỏi một lần ảnh của bài nào | FWDFIX: có nháp chữ thì hỏi | green |
| S32__f_photo_full | forward ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S32__f_album | forward album không chú thích | hỏi một lần ảnh của bài nào | FWDFIX | green |
| S32__f_album_full | forward album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main | green |
| S32__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | luật 4: trả lời một câu | red I2 |
| S32__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài: không bài nào mất im lặng | green |

## S33: tài khoản bị khoá + tóm tắt chờ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S33__t_corr | câu sửa ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_search | câu tìm kiếm ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_full | bài đầy đủ gõ tay | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_sale | tin bán đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_sale_short | tin bán ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_renter | tin cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_junk | rác dài vừa có giá và số | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_junk_long | rác dài | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_junk_short | rác ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__t_nof | tin dài không đọc ra trường nào | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__p_none | ảnh đơn không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__p_short | ảnh chú thích ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__p_full | ảnh chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__p_sale | ảnh chú thích bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__p_renter | ảnh chú thích cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__a_none | album không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__a_short | album chú thích ngắn | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__a_full | album chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__a_sale | album chú thích bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__a_renter | album chú thích cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_text | forward chữ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_sale | forward chữ tin bán | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_renter | forward chữ cầu thuê | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_photo | forward ảnh không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_photo_full | forward ảnh chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_album | forward album không chú thích | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__f_album_full | forward album chú thích đầy đủ | báo đang bị khoá, không tạo gì | main: chặn trước mọi nhánh | green |
| S33__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài | green |
| S33__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | đề bài | green |

## S34: hết hạn mức + bot hỏi trường

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| S34__t_corr | câu sửa ngắn | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời ngắn | green |
| S34__t_search | câu tìm kiếm ngắn | tìm kiếm, không tạo gì | luật 5 | red R |
| S34__t_full | bài đầy đủ gõ tay | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S34__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| S34__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| S34__t_junk | rác dài vừa có giá và số | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S34__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | đề thứ tự | green |
| S34__t_junk_short | rác ngắn | luồng đang mở trả lời, không tạo tin | đề 9 | green |
| S34__t_nof | tin dài không đọc ra trường nào | luồng đang mở trả lời, không tạo tin | đề 9: câu trả lời, không phải bài; căn không đổi | green |
| S34__p_none | ảnh đơn không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__p_short | ảnh chú thích ngắn | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__p_full | ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__p_sale | ảnh chú thích bán | báo hết hạn mức, không tạo gì | chốt 1/11: trần mỗi giờ kiểm trước nội dung, khớp main và S25 | red R |
| S34__p_renter | ảnh chú thích cầu thuê | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__a_none | album không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__a_short | album chú thích ngắn | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__a_full | album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__a_sale | album chú thích bán | báo hết hạn mức, không tạo gì | chốt 1/11: trần mỗi giờ kiểm trước nội dung, khớp main và S25 | red R |
| S34__a_renter | album chú thích cầu thuê | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__f_text | forward chữ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__f_sale | forward chữ tin bán | từ chối, không tạo gì, không tính lỗi spam | đề 8: forward không tính lỗi | green |
| S34__f_renter | forward chữ cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 8 | green |
| S34__f_photo | forward ảnh không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__f_photo_full | forward ảnh chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__f_album | forward album không chú thích | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__f_album_full | forward album chú thích đầy đủ | báo hết hạn mức, không tạo gì | vòng 3 mục 5, mục 8: như không có căn chờ | green |
| S34__c_huy | lệnh /huy | lệnh chạy, có phản hồi, không mất bài | đề bài: có phản hồi, căn vẫn còn | green |
| S34__c_menu | lệnh khác (/menu) | lệnh chạy, có phản hồi, không mất bài | main: giữ tóm tắt | green |

## Ngoài 5 giây: hẹn giờ đóng giỏ trước khi tin tới

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| T5_S03__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | green |
| T5_S03__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | green |
| T5_S03__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| T5_S03__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| T5_S03__p_none | ảnh đơn không chú thích | gộp vào bài A | main (test_pnp_r4): ảnh ghép nháp chữ | green |
| T5_S03__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| T5_S03__a_none | album không chú thích | gộp vào bài A | main (test_pnp_r4): ảnh ghép nháp chữ | green |
| T5_S03__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| T5_S04__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| T5_S04__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| T5_S04__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| T5_S04__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| T5_S04__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| T5_S04__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| T5_S04__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| T5_S04__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| T5_S05__t_corr | câu sửa ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép nháp ảnh đang chờ | green |
| T5_S05__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép nháp ảnh đang chờ | green |
| T5_S05__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| T5_S05__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| T5_S05__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| T5_S05__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| T5_S05__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| T5_S05__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | hành vi main | green |
| T5_S07__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| T5_S07__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| T5_S07__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| T5_S07__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| T5_S07__p_none | ảnh đơn không chú thích | hỏi một lần ảnh của bài nào | đề 10 | green |
| T5_S07__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| T5_S07__a_none | album không chú thích | hỏi một lần ảnh của bài nào | đề 10 | green |
| T5_S07__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| T5_S08__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| T5_S08__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| T5_S08__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| T5_S08__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| T5_S08__p_none | ảnh đơn không chú thích | vào căn A | main, đề 2 | green |
| T5_S08__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| T5_S08__a_none | album không chú thích | vào căn A | main, đề 3 | green |
| T5_S08__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |

## Hẹn giờ thức giữa lúc handler đang xử lý

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| TW_S03__t_corr | câu sửa ngắn | từ chối, không tạo gì, tính lỗi spam | bot.py bước 5, hành vi main | red I6 |
| TW_S03__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | main: bài chưa ảnh thành nháp giữ | red I6 |
| TW_S03__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | red I6 |
| TW_S03__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | red I6 |
| TW_S03__p_none | ảnh đơn không chú thích | gộp vào bài A | main: ảnh vào giỏ | green |
| TW_S03__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| TW_S03__a_none | album không chú thích | gộp vào bài A | main | green |
| TW_S03__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| TW_S04__t_corr | câu sửa ngắn | gộp vào bài A | đề 5: chữ ngắn gộp giỏ | green |
| TW_S04__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 5 | green |
| TW_S04__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 5 | green |
| TW_S04__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 5 | green |
| TW_S04__p_none | ảnh đơn không chú thích | gộp vào bài A | main: ảnh vào giỏ | green |
| TW_S04__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| TW_S04__a_none | album không chú thích | gộp vào bài A | main | green |
| TW_S04__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | vòng 3 mục 3 | green |
| TW_S05__t_corr | câu sửa ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| TW_S05__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| TW_S05__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 2, đề 7 | green |
| TW_S05__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 2, đề 7 | green |
| TW_S05__p_none | ảnh đơn không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| TW_S05__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| TW_S05__a_none | album không chú thích | giữ ảnh chờ chữ, không tạo tin (kèm ảnh pa) | main | green |
| TW_S05__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | main: chữ ghép với ảnh đang chờ | green |
| TW_S07__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| TW_S07__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| TW_S07__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| TW_S07__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| TW_S07__p_none | ảnh đơn không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| TW_S07__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| TW_S07__a_none | album không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| TW_S07__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |
| TW_S08__t_corr | câu sửa ngắn | vào căn A | đề 1 | green |
| TW_S08__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 1 | green |
| TW_S08__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | đề 1 | green |
| TW_S08__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | đề 1 | green |
| TW_S08__p_none | ảnh đơn không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| TW_S08__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 2 | green |
| TW_S08__a_none | album không chú thích | gộp vào bài B | đề 4, vòng 3 mục 2: ảnh vào bài B | green |
| TW_S08__a_full | album chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | đề 3 | green |

## Tin tới giữa lúc giỏ đang xử lý

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| TP_S04__t_corr | câu sửa ngắn | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__t_full | bài đầy đủ gõ tay | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__t_sale | tin bán đầy đủ | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__t_renter | tin cầu thuê | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__p_none | ảnh đơn không chú thích | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__p_full | ảnh chú thích đầy đủ | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__a_none | album không chú thích | chỉ các bất biến chung | đề bài: bất biến chung | green |
| TP_S04__a_full | album chú thích đầy đủ | chỉ các bất biến chung | đề bài: bất biến chung | green |

## Lặp cùng tin

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RE_S01__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S01__p_full | ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S01__a_full | album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S01__f_text | forward chữ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S01__f_photo_full | forward ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S01__f_album_full | forward album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__p_full | ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__a_full | album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__f_text | forward chữ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__f_photo_full | forward ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S04__f_album_full | forward album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__p_full | ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__a_full | album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__f_text | forward chữ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__f_photo_full | forward ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RE_S06__f_album_full | forward album chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |

## Biên 10 phút

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RM_599__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: trong 10 phút | red I6, R |
| RM_601__t_full | bài đầy đủ gõ tay | còn đúng 2 bản, có phản hồi, không tính lỗi | luật 3: sau 10 phút là bài mới | green |
| RM_599__p_full | ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: trong 10 phút | red I6, R |
| RM_601__p_full | ảnh chú thích đầy đủ | còn đúng 2 bản, có phản hồi, không tính lỗi | luật 3: sau 10 phút là bài mới | green |
| RM_599__f_text | forward chữ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: trong 10 phút | red I6, R |
| RM_601__f_text | forward chữ | còn đúng 2 bản, có phản hồi, không tính lỗi | luật 3: sau 10 phút là bài mới | green |
| RN_S01__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: so nội dung đã chuẩn hoá | red I6, R |
| RO_S01__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: cùng môi giới mới tính | green |

## Biên luật 1 và 3

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RA_S06__t_a | gửi lại đúng bài A | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RA_S03__t_a | gửi lại đúng bài A | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| RA_S32__t_a | gửi lại đúng bài A | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3, kể cả nháp | red I6, R |
| RA_S07__t_b | gửi lại đúng bài B | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3 | red I6, R |
| L1_S06__t_39 | 39 ký tự, không đọc ra trường | luồng đang mở trả lời, không tạo tin | luật 1: dưới 40 vẫn là câu sửa | green |
| L1_S06__t_40 | 40 ký tự, không đọc ra trường | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red R |
| L1_S04__t_39 | 39 ký tự, không đọc ra trường | gộp vào bài A | luật 1, đề 5 | green |
| L1_S04__t_40 | 40 ký tự, không đọc ra trường | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I8, R |
| L1_S05__t_39 | 39 ký tự, không đọc ra trường | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó (kèm ảnh pa) | luật 1, main | green |
| L1_S05__t_40 | 40 ký tự, không đọc ra trường | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở | red I8, R |
| L1_S06__t_lc | câu sửa dài có trường | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở: câu sửa thật cũng phải qua nút | red I4, R |
| L1_S06__t_lp | câu sửa dài chỉ có số điện thoại | chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa | luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở: câu sửa thật cũng phải qua nút | red I4, R |
| L1_S13__t_hl | câu trả lời điểm nổi bật từ 40 ký tự | nhận làm điểm nổi bật, không hiện nút câu sửa, không tính lỗi | chốt 1/11: câu trả lời điểm nổi bật | green |
| L1_S06__t_ll | câu sửa dài đọc ra listing | vào căn A | luật 1: câu đọc ra listing đi đường cũ | green |

## Gửi lặp nhiều lần

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RT_S01__t_full | bài đầy đủ gõ tay | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: lần ba trong 10 phút vẫn báo đã nhận | red I6, R |
| RT_S01__p_full | ảnh chú thích đầy đủ | còn đúng 1 bản, có phản hồi, không tính lỗi | luật 3: lần ba trong 10 phút vẫn báo đã nhận | red I6, R |
| RS_S01__t_full | bài đầy đủ gõ tay | còn đúng 3 bản, có phản hồi, không tính lỗi | luật 3: gửi lặp không bao giờ tính lỗi | green |

## Cùng chữ, ảnh khác

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RP_S01__t_full | bài đầy đủ gõ tay | đi màn hỏi trùng có sẵn, không tạo im lặng, không tính lỗi | luật 3: cùng chữ, ảnh khác | red R |
| RP_S01__p_full | ảnh chú thích đầy đủ | đi màn hỏi trùng có sẵn, không tạo im lặng, không tính lỗi | luật 3: cùng chữ, ảnh khác | red R |

## Luồng dở sau khi bot khởi động lại

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| RST_S23__t_full | bài đầy đủ gõ tay | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| RST_S23__t_sale | tin bán đầy đủ | từ chối, không tạo gì, tính lỗi spam | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| RST_S23__p_short | ảnh chú thích ngắn | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| RST_S24__p_full | ảnh chú thích đầy đủ | thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |
| RST_S24__t_renter | tin cầu thuê | gợi ý thêm khách có nút, không tính lỗi | luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng | red I3, R |

## S35: bot hỏi giá, giá vừa điền ở mini app

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| G5__t_sale_short | tin bán ngắn | từ chối, không tạo gì, tính lỗi spam | nhóm 5: giá đang có không được mất | red I4, R |
| G5__t_junk_long | rác dài | từ chối, không tạo gì, tính lỗi spam | nhóm 5: giá đang có không được mất | red I4, R |
| G5__t_big | trả lời giá vượt trần | luồng đang mở trả lời, không tạo tin | nhóm 5: giá đang có không được mất | red I4 |

## Hai tin cùng lúc

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| HH_S04__two | bài đầy đủ gõ tay | BẤT KHẢ THI | bot.py:1612 dựng Application không có concurrent_updates, handler không có block=False: PTB chạy tuần tự từng update, hai handler không chạy chồng nhau; chỉ hẹn giờ và tác vụ album chen được, các trục hẹn giờ phủ phần đó |  |
| HH_S06__two | bài đầy đủ gõ tay | BẤT KHẢ THI | bot.py:1612 dựng Application không có concurrent_updates, handler không có block=False: PTB chạy tuần tự từng update, hai handler không chạy chồng nhau; chỉ hẹn giờ và tác vụ album chen được, các trục hẹn giờ phủ phần đó |  |
| HH_S07__two | bài đầy đủ gõ tay | BẤT KHẢ THI | bot.py:1612 dựng Application không có concurrent_updates, handler không có block=False: PTB chạy tuần tự từng update, hai handler không chạy chồng nhau; chỉ hẹn giờ và tác vụ album chen được, các trục hẹn giờ phủ phần đó |  |

## Bấm nút cũ

| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |
|---|---|---|---|---|
| B01 | nút đây là câu sửa, bấm một lần | chạy câu sửa cho căn A, đúng căn đó | 1/11 | green |
| B02 | nút đây là câu sửa, bấm hai lần | lần hai không làm gì | 1/11 | green |
| B03 | nút câu sửa sau khi A đã xác nhận | báo hết hạn, A không đổi | 1/11 | green |
| B04 | nút câu sửa lúc căn đang ở bước điểm nổi bật | không lỗi, có phản hồi | đề bài | red I1 |
| B05 | nút ảnh này của căn đang chờ, sau khi hết tóm tắt | báo hết hạn, căn không đổi | đề 10 | green |
| B06 | nút ảnh này của căn đang chờ, sau khi căn khác thay A | ảnh không vào căn khác | gate ghi chú | red R |
| B07 | nút ảnh này của căn đang chờ, khi A đã đầy ảnh | ảnh không mất im lặng | gate ghi chú | green |
| B08 | nút chọn bài sau khi nháp đã bị huỷ | không lỗi, có phản hồi | đề bài | green |
| B09 | nút chọn bài bấm hai lần | không trùng ảnh | đề bài | green |
| B10 | nút chọn bài lúc hết hạn mức | ảnh giữ không mất im lặng | đề bài | red I3 |
| B11 | nút tin mới bấm hai lần | một nháp | đề bài | green |
| B12 | nút huỷ bấm hai lần | không lỗi, có phản hồi | đề bài | green |
| B13 | nút thêm khách khi bài đã mất | báo ngắn, không tạo gì | đề mục gợi ý | green |
| B14 | nút thêm khách bấm hai lần | không lỗi, chưa tạo khách | đề mục gợi ý | green |
| B15 | nút thêm khách lúc tóm tắt chờ | A không đổi | đề mục gợi ý | green |
| B16 | ảnh chú thích đầy đủ lúc có căn gần: không còn câu hỏi | thành bài mới, không vào căn cũ | luật 2 | red I3, R |
| B17 | nút hỏi ảnh căn gần nhất đã hết | không lỗi, có phản hồi | đề bài | green |
| B18 | nút xong khi giỏ đã đóng | không lỗi, có phản hồi | đề bài | green |
| B19 | nút không phải biên lai, ảnh có chú thích đầy đủ | chú thích không mất | đề bài | red I1 |
| B20 | nút không phải biên lai, ảnh không chú thích | ảnh đi tiếp như main | main | red I1 |
| B21 | nút đây là câu sửa lúc căn chờ | chạy câu sửa cho đúng căn | luật 1 chốt 1/11 | red R |
| B22 | nút đây là câu sửa lúc giỏ mở | câu vào bài trong giỏ, không tính lỗi | luật 1 chốt 1/11 | red R |
