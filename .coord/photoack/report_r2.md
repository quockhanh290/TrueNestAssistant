Hoàn tất PHOTOACK vòng 2, không commit và không chạy pregate.

- C1: đổi trạng thái trước `await` tại [feat_intake.py](D:/TrueNest/TrueNestQF/feat_intake.py:4033), [feat_intake.py](D:/TrueNest/TrueNestQF/feat_intake.py:4140), [feat_intake.py](D:/TrueNest/TrueNestQF/feat_intake.py:4172).
- Test C1 mới tại [test_photoack.py](D:/TrueNest/TrueNestQF/tests/acceptance/photoack/test_photoack.py:118).
- C1 trước sửa: **1 failed**, bản ghi chỉ có `race-1`; sau sửa: **1 passed**, đủ hai ảnh.
- B: chuyển hook sang `send_chat_action` tại [test_intake2_r3.py](D:/TrueNest/TrueNestQF/tests/acceptance/intake2/test_intake2_r3.py:45) và [test_intake_matrix.py](D:/TrueNest/TrueNestQF/tests/acceptance/intake2/test_intake_matrix.py:988).
- B-yếu: chỉ năm cell chỉ định bỏ qua PHOTOACK tại [test_intake_matrix.py](D:/TrueNest/TrueNestQF/tests/acceptance/intake2/test_intake_matrix.py:945).
- A: tách PHOTOACK khỏi tin nghiệp vụ tại [test_fwdfix_r5.py](D:/TrueNest/TrueNestQF/tests/acceptance/fwdfix/test_fwdfix_r5.py:345).
- File riêng: photoack **7 passed**; intake2_r3 **56 passed, 86 subtests**; matrix **1149 passed, 4 skipped**; fwdfix_r5 **22 passed, 1 deselected**.
- Lệnh tổng: **1589 passed, 4 skipped, 53 failed, 345 subtests passed**.
- Trong 53 lỗi: 52 lỗi DB `C:\tmp\e2e_run`, chạy riêng ở nhánh và main đều **52 failed, 21 passed**; lỗi còn lại là test lead-database được yêu cầu bỏ qua.
- Kết luận: **không có trượt mới**. `git diff --check` và `py_compile` đều qua.