# Cổng INTAKE2 (Opus) — KHÔNG ĐẠT

Nền 30cbdaa, cây TrueNestNAME, chưa commit. Tôi không chạy lại bộ đầy đủ, sim, pregate; các số đó là của điều phối. Phép dò và đột biến chạy trong tiến trình, không sửa tệp sản phẩm hay test.

## LỖI PHẢI SỬA (đều dựng lại được trừ khi ghi khác; 60/60 test không bắt được)
1. Mất nguyên bài. Tóm tắt A đang chờ, dán B rồi trong 5 giây dán C: giỏ của B bị ghi đè, bộ đếm của B thấy giỏ đã đổi nên thoát im lặng, sau đó chỉ còn A và C. B đã có ảnh cũng mất. Bot vẫn báo đã nhận B. Chỗ: _handle_confirm_correction, feat_intake.py khoảng 2011, gán _buffers[uid] không kiểm giỏ đang mở.
2. Album của B rơi vào A. A chờ, dán B rồi gửi album 2 ảnh: A từ ["pa"] thành ["pa","b1","b2"], B không có ảnh. Ảnh đơn thì đúng. Phạm "tin chờ bị đổi ảnh" và mục 4. Chỗ: _flush_media_group_inner khoảng 2405, nhánh confirming chạy trước, không xét giỏ tay đang mở; mục 10 cũng đòi "no hand basket is open".
3. Một tin mang chữ hai bài. Giỏ chỉ có chữ A (chưa ảnh), trong 5 giây gửi ảnh hoặc album chú thích đầy đủ B: một căn chứa cả 2PN An Thượng lẫn 3PN Sơn Trà. Phạm dòng đầu MUST NOT HAPPEN. Lỗi có sẵn trên main, nhưng đề cấm. Chỗ: next_post_action trả "join" khi giỏ chưa có ảnh; nhánh chữ thì giỏ đã được giữ riêng trước đó, nhánh chú thích thì không.
4. Tạo trùng căn A. Ba chỗ mới xả giỏ (bot.py khoảng 833, _handle_single_photo khoảng 2950, _flush_media_group_inner khoảng 2467) gọi _process_buffer trước khi bỏ giỏ khỏi _buffers, mà _process_buffer luôn chờ thật 1 đến 1,5 giây. Hẹn giờ thức trong lúc đó sẽ xả lần hai. Tôi dựng bằng cách gọi hàm hẹn giờ thật ngay trong lúc chờ: ra 2 căn A giống hệt, 1 chờ, 1 xếp hàng. Thời điểm thức do tôi giả lập, chưa đo trên máy thật. Khung test tắt hẹn giờ nên không thể bắt. Sửa: bỏ giỏ khỏi _buffers trước, như _flush_after.
5. Lọt hạn mức đăng. Hạn mức đã hết, A chờ, gửi ảnh và album chú thích đầy đủ: tạo thêm 2 căn, hàm hạn mức bị gọi 0 lần. Đối chứng không có A: bị chặn, gọi 1 lần. Đường forward có kiểm trước. Đường mới bỏ qua. Cùng nhánh hỏi trường khác (on_photo, gửi ảnh đơn đi thẳng _process_buffer) đọc code thấy cũng thiếu, chưa dựng riêng.
6. Album tin bán hoặc cầu thuê lúc bot hỏi trường khác. Ảnh đầu bị từ chối, ảnh sau không chú thích đi tiếp: tin bán để lại nháp ảnh ["s2","s3"]; nếu thêm tóm tắt chờ thì tin cầu thuê nhét s2, s3 vào A. Phạm "tin bán không tạo gì" và "tin chờ bị đổi ảnh". Hướng sửa: đặt cờ rejected cho album như nhánh forward.
7. G8. Luật ba nhánh "cầu thuê / từ chối / bài mới" chép tay trong năm hàm giao diện: _handle_confirm_correction, _handle_confirm_photo, _flush_media_group_inner, on_photo, _handle_answer; còn so sánh chuỗi hiển thị reason == "là bài đăng bán". Đây là luật trong handler. Gom vào một hàm miền; next_post_action dùng lại hàm đó.
8. Test: M29 sống. Câu lease_back của d1 viết "Bán nhà 3 tầng Hải Châu 5 tỷ + cho thuê lại" không chạm được dòng chắn, có chắn hay không vẫn là tin bán. Code đúng: bỏ chắn thì "Bán 5 tỷ + cho thuê lại...", "Bán và cho thuê lại...", "Bán & cho thuê lại..." đổi từ tin bán thành tin cho thuê. Cần thêm một trong ba câu vào d1; test chấp nhận do vòng 0 sửa, Codex không tự sửa.

## CHANGED CRITERIA (G2, tôi không tự lật, điều phối quyết)
- Bước tìm kiếm. Đề mục 7 nói chạy khi post_is_full_post là false và "tìm kiếm ngắn vẫn là tìm kiếm". Test c9 lại đòi tin ai_dang_tim 87 ký tự, post_is_full_post false, là căn. Hai bên mâu thuẫn. Codex thêm điều kiện intake_kind != "listing" để qua c9; gỡ điều kiện đó thì đúng c9 đỏ (đã đo). Giá phải trả: 14/55 câu tìm ngắn trên lưới tôi tự dựng không còn là tìm kiếm, ví dụ "xem tin studio 7tr", "xem tin căn hộ sơn trà 10tr" đi vào luồng đăng tin. Đề xuất, kèm cổng c9 + c10: chỉ coi là căn khi dài từ 40 ký tự.
- Câu sửa ngắn bị đọc là cầu thuê. Đúng đề (phán quyết trước, cầu thuê không xét độ dài), luật v8 đóng băng. Đo: "đang thuê đến 15/12", "khách đang thuê tới tháng 12", "cần thuê tối thiểu 6 tháng", "tìm nhà giúp khách" lúc tóm tắt chờ đều ra gợi ý Thêm khách, câu sửa không vào A. A không hỏng, nhưng lời sửa mất. Bốn câu này ngoài CORRECTIONS. Chủ dự án cần biết.

## ĐÃ KIỂM ỔN
- Đột biến: 13 trên 14 bị giết đúng test đích, tính cả SUBFAILED: M1, M5, M6, M10, M16, M18, M19, M27, M28, M30, M31, M32, M33. M29 sống (mục 8). Lượt đối chứng không đột biến 18/18 xanh, 139 subtest. M9 tương đương theo khai báo, không chạy.
- Luật: _SALE_EITHER trùng ký tự EITHER v8; 39 mẫu v8 đều có trong cây; sha v8 09b4c151620c, v6 b2a6d33c3e91 đúng. Trên 300 tin gold cộng chuỗi trong test: cầu thuê, bán, rent_amounts, has_several_prices khớp bản đóng băng, 0 khác. Một định nghĩa _is_sale_post, is_rental_relevant gọi đúng nó; biến cũ không còn sót.
- Strike: forward không strike ở mọi đường (có cả M32); cầu thuê trả về trước mọi strike; gõ tay có strike ở bước 5 và lúc tóm tắt chờ (M33).
- Ảnh trễ: created_at hai bảng cùng REAL, so sánh đúng. paste:cur kiểm chủ và còn tóm tắt chờ (M18, M19). Luồng stray:yes không bị đụng.
- Nút clients:frompost: lưu ở user_data, nút cũ không tạo gì. Không cho vào danh sách rời bước là đúng vì sẽ thả tóm tắt A. Không tìm thấy nhánh quyền nào của các nút clients trong bot.py và feat_clients.py.
- Web: parse_text_api không ghi, notice_vi giữ cả lưu ý khu vực (đọc code, không chạy M12).
- Tệp cấm không đổi. db/__init__.py chỉ khác xuống dòng, numstat rỗng; đừng đưa vào commit. Test chấp nhận hai nơi cùng SHA-256.
- Sim: tin cầu thuê từ 1 căn về 0; S5 từ 1 căn về 2 căn, hết tin lai; cảnh báo nhiều giá hiện ở #29 và "hai căn một tin"; 30 dòng đầu không thấy đổi giá, số căn, trạng thái. Soi các dòng lọc theo từ khoá và 30 dòng đầu mỗi bên, chưa đọc hết 272 dòng.

## LƯU Ý, KHÔNG CHẶN
- Tin dán tay kèm ảnh bị từ chối ở _process_buffer nay cũng tính strike khi không có tóm tắt chờ; main không tính. Đề chỉ nói bước 5 và lúc tóm tắt chờ. Cần điều phối xác nhận.
- on_photo chuyển ảnh vào giỏ tay ngay cả khi không có tóm tắt chờ, bỏ qua bước hỏi biên lai và hạn mức ảnh, trong khi chú thích trong code nói chỉ lúc có tóm tắt.
- paste:cur dùng hết chỗ ảnh: ảnh giữ đã bị lấy và mất; nút cũng thêm vào tin đang chờ lúc bấm, có thể đã là tin khác lúc hỏi.

## CHƯA KIỂM
Telegram thật; LISTING_AI bật; thời điểm hẹn giờ thật (mục 4); G4 trên 9.960 tin RID trong cổng này (điều phối ghi đã đo v8 trên 84.248 tin, tôi không kiểm lại); M2 đến M4, M7, M8, M8b, M11 đến M15, M17, M20 đến M26 ngoài danh sách được giao.

Kết luận: KHÔNG ĐẠT. Sửa 1 đến 7, thêm test cho từng lỗi (khung test cần chạy thật hẹn giờ cho lỗi 4), quyết hai mục CHANGED CRITERIA, rồi vòng sau chỉ kiểm các mục này.
