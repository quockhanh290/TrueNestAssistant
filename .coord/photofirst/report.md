Đã sửa PHOTOFIRST tại [feat_intake.py](/D:/TrueNest/TrueNestQF/feat_intake.py:106): ảnh lẻ/album chưa có chữ trả câu chờ text; có chữ/bài giữ mới PHOTOACK.
PHOTOFIRST — dòng 106, 389, 4136, 4189, 4279; test khóa: `test_photo_first_wait_line_and_kept_notice`.
Hàm đổi/thêm thuộc lớp Telegram UI: `_tell_photo_first_wait`, `_complete_kept_photo`, `_handle_album_photo`, `_handle_single_photo`.
Test riêng: pronoun `349 passed`; photoack `7 passed`; kiểm cuối liên quan `3 passed + 7 passed`.
Lệnh đầy đủ: `1862 passed, 4 skipped, 84 failed`; không có trượt mới.
Main cùng HEAD cũng đúng 84 lỗi: 83 lỗi sandbox SQLite trong `C:\...\Temp`, cộng `fwdfix_r5.py:225` đỏ sẵn.
Không sửa test, không commit; chỉ `feat_intake.py` thay đổi, `.coord/fwdfix/` có sẵn được giữ nguyên.
Pregate: C1 PASS; C2 FAIL tại simshape/textfirst/trialfix nhưng đều đỏ tại base; C3 PASS; C4 PASS; C5 PASS; C6 PASS; C7 SKIP; C8 PASS; C9 PASS.