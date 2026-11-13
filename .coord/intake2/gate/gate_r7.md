KHÔNG ĐẠT? Không: ĐẠT (B1-B5), kèm 3 ghi chú không chặn.

Cách đo: phá từng bản sửa bằng plugin pytest tạm (C:/tmp/g7/mutplug.py, không sửa đĩa), chạy test_intake_matrix_taps.py + test_intake_r7_extra.py (26 test; cây nguyên bản 22 xanh theo điều phối).

B1 (TypeError ghép list + tuple) - đã xác minh
- Sửa: feat_intake.py:2085 (dup:view) và :2339 (imgdup:view), đều `[list(row) for row in kb.inline_keyboard]`.
- Phá dòng 2085: 4 đỏ (4 cửa của matrix_taps). Phá dòng 2339: đỏ test_b1_image_duplicate_view_keeps_a_working_back_button (assert có nút imgdup:back, bấm back không đổi duplicate_of). Hành vi thật.

B2 (time.time() - None khi bản cũ ở giỏ mở) - đã xác minh
- Sửa: db/paste_drafts.py:15-20 duplicate_age_days(None) = 0; feat_intake.py:1906-1913 dùng old.get("id"), dc có old_snapshot; view dùng snapshot (:2064-2065).
- Trả lại công thức cũ (trừ thời gian): 2 đỏ trong matrix_taps (2 cửa gõ chữ/album). Mỗi cửa nhận đúng một câu hỏi (test xanh).
- Ghi chú: Gộp với bản giỏ không id thì old_id=None nên không ghi duplicate_of (không có căn cũ để nối); chấp nhận được, nhãn: không có yêu cầu ngược lại.

B3 (kept vs gone, một câu, giữ Gộp) - đã xác minh
- Sửa: feat_intake.py:1996-2002 (không ảnh -> trả draft_id, không "không còn"), :2123-2138 (một câu "Em đã giữ bài…"), :2130-2131 ghi paste_duplicate_links khi Gộp, :186-191 _complete_kept_photo đọc link và truyền duplicate_of vào _process_buffer (:1374-1375 ghi duplicate_of). Lựa chọn Gộp ĐƯỢC giữ tới khi bài chờ ảnh thành căn; ảnh tới qua merge/photo (dòng 393, 421, 791, 3072, 3660) đều đi _complete_kept_photo.
- Phá _materialize (trả None khi không ảnh): 7 đỏ gồm test_text_merge_link_survives_.... Bỏ dòng ghi link ở nhánh Gộp: 1 đỏ đúng test đó (assert visible == đúng 1 câu, rồi căn có duplicate_of == old_id). Hành vi thật.
- Ghi chú (thiếu bằng chứng): paste_duplicate_links nằm trong ctx.user_data (bộ nhớ); khởi động lại bot giữa lúc bấm Gộp và lúc ảnh tới thì mất liên kết, bài vẫn thành căn. Chưa có test.

B4 (ảnh trễ của album bị hỏi trùng) - đã xác minh cho ảnh tới SAU cửa sổ gom, thiếu bằng chứng cho ảnh tới GIỮA lúc xử lý
- Sửa: feat_intake.py:2962-2963 (entry draft_id + target_kind="draft") để _append_to_album_target (:67-70) cộng ảnh vào nháp giữ; vật chất hoá gom vào căn.
- Bỏ target_kind="draft": đỏ test_late_photo_of_a_held_album_joins_the_held_post và test_b4 (dup:save và dup:skip, ảnh = [n1,n2,n3], duplicate_of đúng).
- Nhánh trong lúc xử lý (feat_intake.py:2950-2955, add_photos_to_draft cho extra_photos): bỏ đi vẫn 22 xanh -> không test nào bắt. Thêm: dòng 2951 so với dup_check (số ít); nếu có câu hỏi thứ hai thì nhánh else (:2956-2961) coi id nháp là id căn. Ca hiếm, chưa ai kiểm tần suất.
- Ảnh trễ SAU khi môi giới đã bấm (nháp đã thành căn): _append_to_album_target nhánh draft không còn dòng, rơi về forward_join hoặc bỏ; chưa có test. Thiếu bằng chứng.

B5 (nút theo câu hỏi, câu đã trả lời báo và không làm gì) - đã xác minh
- Sửa: feat_intake.py:1941 dup_questions theo message_id, :2025-2033 chọn quyết định theo q.message, :2055-2057 answered -> q.answer("Câu hỏi này đã được trả lời rồi ạ ✓", show_alert=True) rồi return trước mọi ghi; :2036-2045 _finish đẩy dup_check về câu chưa trả lời.
- Quay về dùng dup_check số ít: đỏ test_b5_two_questions.... Bỏ khối answered: đỏ cùng test ở assert alert ([None] != [alert]). Test kiểm cả danh sách căn không đổi sau nút cũ và câu thứ hai vẫn ra đúng căn có duplicate_of=old2.
- Ghi chú: nút câu cũ bấm sau khi hết hạn 60 giây (auto_created) cũng ra "đã trả lời" - đúng.

Không chạy: toàn bộ test, sim, bảng kiểm (điều phối đã chạy). Plugin phá: C:/tmp/g7/mutplug.py.
