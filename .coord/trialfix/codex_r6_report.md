Chưa thể nộp r6 hoàn chỉnh vì môi trường Windows cạn tài nguyên tiến trình sau hai lệnh R26 timeout.

- Đã sửa: `db/listing_supplements.py`, `db/paste_drafts.py`, `feat_intake.py`.
- Đã sửa test được mở khoá: `test_intake2.py`, `test_intake_matrix.py`.
- Đã thêm: `tests/acceptance/trialfix/test_trialfix_r6.py`.
- Không sửa các tệp bị cấm; không commit.

Kết quả đã chạy:

- Nhóm 34 lỗi mục tiêu: `34 đạt`, `0 trượt`, 2 subtests đạt.
- Matrix sau sửa: `1149 đạt`, `0 trượt`, `4 bỏ qua`.
- `test_intake2.py`: `60 đạt`, `0 trượt`, 237 subtests đạt.
- Test r6 mới: `2 đạt`; mutation proof: cả hai đỏ đúng nhánh khi đảo product code.
- `test_trialfix.py`: `17 đạt`.
- `test_trialfix2.py`: `47 đạt`, `4 trượt` vì test cũ bắt “sửa/nhầm” ghi thẳng, trái quyết định mới và tệp bị cấm sửa.
- replyjoin `9/0`; regen `82/0`; paste_no_photo `47/0`; textfirst `31/0`.
- simshape `16/0`; fwdsplit `8/0`; multi `164/0`, 14 xfail; flows `42/0`.

R26:

- Matrix: `1149/0`.
- Lô 1 feat_intake: `499/0`, 4 xfail, 349 subtests.
- Lô paste còn lại: `384 đạt`, 2 trượt; lỗi nút do r6 đã sửa và kiểm lại `3/3`, lỗi còn lại thiếu 2/4 bản ghi lead cục bộ.
- Các lô lớn vượt giới hạn 15 phút nên đã chia nhỏ; lô kế tiếp bị hệ thống chặn trước khi chạy.

Pregate C1–C9: chưa chạy được. Mọi tiến trình mới hiện thất bại với `-1073741502`; Node báo `0xc0000142`, kể cả lệnh kiểm tra đơn giản. Cần khởi động lại môi trường/thu hồi các subprocess Python–Node, rồi mình có thể tiếp tục R26 và pregate.