# INTAKE2, test cũ có thể bị ảnh hưởng (31/10)

Cách dò: script measure/oldtests.py quét tĩnh 10.581 chuỗi trong 499 tệp test bằng luật v3, cộng đọc các chỗ gọi tới hàm bị sửa. CHƯA chạy test cũ trên code mới vì code chưa có. Danh sách này là dự đoán có căn cứ; Codex chạy bộ đầy đủ rồi đối chiếu, test đỏ ngoài danh sách phải báo, không tự sửa.

## Phải sửa theo quyết định mới
- tests/acceptance/fwdfix/test_fwdfix_r3.py, GOLD_REJECTED_TODAY và test_guard_gold_300_verdicts_do_not_move: giữ nguyên phán quyết is_rental_relevant; hai bài gold là người tìm nhà sẽ đi nhánh cầu thuê ở tầng intake_verdict, không đổi hàm cũ. Nếu Codex đổi hàm cũ thì test này đỏ là đúng cảnh báo, phải dừng.
- Mọi test đẩy bài đầy đủ vào lúc confirming rồi chờ "đã cập nhật" hoặc giá bị đổi: rà nhánh sửa trong tests/test_flows.py, tests/test_high_fixes.py, tests/test_write_core.py (dòng 254, 653 đặt awaiting_highlights). Chỉ đổi test nếu câu gửi dài >= 120 hoặc qua post_is_full_post; khi đó đổi câu gửi thành câu sửa ngắn, giữ nguyên ý kiểm.

## Phải giữ xanh, không sửa
- tests/acceptance/pronoun/test_pron_spam.py: bán xe vẫn là rác, vẫn tính strike.
- tests/acceptance/fwdfix/test_fwdfix.py và test_fwdfix_r3.py (trừ mục trên).
- tests/acceptance/e2efix3/test_e3_z10_paste_while_editing.py và test_e3_z8_price_retry_exit.py: bài dán lúc bot hỏi giá. Đây là nơi canh price_answer_is_new_post, nên hàm đó không được đổi; hàm mới gọi nó.
- tests/test_required_listing_specs.py, tests/test_required_listing_mutations.py: hàng chờ confirming.
- tests/acceptance/readerfix/rf_harness.py và các test dùng nó.

## Quét tĩnh: không đổi hành vi, chỉ để yên tâm
- 413 chuỗi trong 69 tệp khớp mẫu cầu thuê, gần hết là bộ đọc yêu cầu khách (test_client_request_reader, test_filter13 đến 18, clientbot). Các bộ đó gọi hàm đọc trực tiếp hoặc đi qua adding_client, chạy TRƯỚC bước 5 của on_text. Rủi ro chỉ ở test dán "cần thuê" vào luồng căn: tests/acceptance/hoian/test_hoian_gate_r1.py, tests/acceptance/smallfix/test_sf_gate_r1.py. Chưa chạy, phải xem.
- 8 chuỗi khớp mẫu bán: 4 trong r3, 1 pron_spam, 3 không phải tin nhắn gửi bot (số tiền, docstring).
- 30 chuỗi khớp mẫu nhiều giá; phần lớn là ngân sách khách và docstring. Liên quan: tests/acceptance/readerfix/test_rf_gate_r1.py, test_rf_gate_r2.py, test_rf_after_ab.py có bài bảng giá thật, sẽ có thêm dòng cảnh báo. Test nào ghim đúng nguyên câu tóm tắt thì đỏ; sửa bằng kiểm ý, không bỏ cảnh báo.
- tests/acceptance/clientbot: nút mới clients:frompost phải qua nhánh quyền và danh sách callback như các nút clients khác; không đụng bot khách.

## Thêm sau quyết định vòng 2 (31/10)
- tests/test_planrules.py: câu tìm ngắn "tìm tin 2PN Sơn Trà dưới 12 triệu" (33 ký tự) vẫn là tìm kiếm, phải xanh; đã quét: 5/5 chuỗi tìm kiếm trong test đều < 40 ký tự, không chuỗi nào là bài đầy đủ.
- Nhóm test câu trả lời trường (awaiting): tests/test_required_listing_specs.py, tests/test_required_listing_mutations.py, các test guessask. Câu trả lời dài >= 120 hoặc đủ hai trường sẽ thành bài mới; nếu đỏ thì xem câu gửi, giữ ý kiểm.
- Test nút paste: tests/acceptance/fwdfix/test_fwdfix.py (paste:pick, paste:new, paste:merge). Hành động mới paste:cur không được đổi các nhánh này. on_callback có danh sách nút cũ ở bot.py dòng 962-966: thêm vào nếu nhánh đó kiểm tiền tố.
- Quét lại bằng v4: cầu thuê 413 chuỗi, bán 8, nhiều giá 30, không đổi so với v3, đã gồm bản sửa "nước ngoài".
