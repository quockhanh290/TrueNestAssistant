INTAKE2 so base (Sonnet 4/11): base 0 trượt / TRF 33 trượt, cả 33 mới, chạy lẻ vẫn trượt (không giòn). Node id: i2_ids.txt; traceback C:\tmp\i2_trf_tb.txt.
A lỗi thật (10):
 - 9 t_junk_short + L1_S06__t_39: "alo em ơi" khi thẻ tóm tắt chờ → bot nói chưa hiểu NHƯNG nối câu vào raw_text căn. db/listing_supplements.py cuối apply_listing_supplement: update raw_text vô điều kiện. Sửa: chỉ nối khi updated hoặc conflicts khác rỗng.
 - test_text_merge_link_survives_until_the_waiting_post_gets_a_photo: sau dup:skip/save nháp vẫn source='duplicate_hold', filter mới db/paste_drafts.py:163,207,246 loại nó → ảnh đến sau mất đích. Sửa: dup quyết xong thì đổi source về bình thường (set_paste_draft_duplicate_of ~616) hoặc filter chỉ loại khi quyết định còn mở.
B theo quyết định Đổi/Giữ 4/11 (17): 14 t_corr + test_guard_a11 (test_intake2.py:366) + B01/B21 (test_intake_matrix.py:1267,1431).
Mâu thuẫn photo11 (6): a_none/p_none S09,S11,T5_S08 — thẻ tóm tắt + hàng đợi → bot hỏi ghép vào đâu.
