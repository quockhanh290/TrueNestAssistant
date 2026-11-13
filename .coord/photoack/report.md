Đã triển khai PHOTOACK nhưng dừng vì test cũ đỏ theo đúng chỉ dẫn.

- PHOTOACK-1: [feat_intake.py](D:\TrueNest\TrueNestQF\feat_intake.py:62), cờ trên buffer/media-group; PHOTOACK xanh khi bỏ thay đổi này sẽ đỏ.
- PHOTOACK-2: [feat_intake.py](D:\TrueNest\TrueNestQF\feat_intake.py:1656), bỏ pause 1–1,5 giây và chặn processing hint sau báo nhận.
- PHOTOACK-3: nhánh stray/QUOTEFIX không sửa; control ảnh trễ xanh.
- Đã chép nguyên trạng 2 test, SHA-256 khớp nguồn.
- PHOTOACK riêng: `6 passed`.
- Lệnh tổng: `70 failed, 1571 passed, 4 skipped, 345 subtests passed`.
- Trượt mới E4: `test_e4_{album_with_caption,photo_with_caption,text}_path` — phụ thuộc nhịp sleep `_process_buffer` đã bị yêu cầu loại bỏ.
- Trượt mới matrix: `TP_S04__{t_corr,t_full,t_renter,t_sale,a_full,a_none,p_full,p_none}`, `TW_S03__p_none`, `TW_S08__a_none`, `TW_S07__{a_none,p_none}`, `TW_S05__a_full` — báo nhận thêm điểm nhường luồng, làm thay đổi mô phỏng đồng thời.
- Trượt mới fwdfix: `test_captioned_album_that_fails_releases_the_entry_and_tells_the_broker_once` — test khóa đúng 1 tin, nay có thêm tin PHOTOACK.
- Đối chiếu tập trung: cây này `18 failed, 1 passed`; main `1 failed, 18 passed`; tổng cộng 17 trượt mới nêu trên.
- Chỉ sửa lớp UI `feat_intake.py`; không sửa test, không pregate, không commit.