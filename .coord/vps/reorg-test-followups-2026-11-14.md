# Việc test còn lại sau khi sắp xếp 97 tệp .py (14/11/2026)

Ghi để áp MỘT LẦN sau khi cả hai bản chạy xong. Chưa sửa gì trong code. Không đụng 97 tệp gốc khi chờ.

## Cơ sở đo
- Lượt gốc (nhánh `68a2f5a2`): `/var/lib/truenest/scratch/testrun-13-11/results.txt`, 921 tệp: 853 xanh, 64 đỏ, 4 chưa đủ.
- Bản `sys.path` (nhánh `worktree-agent-a7f879f8ef2aebe1e`, aa658726): `.../reorg-13-11/results.txt`, xong 921/921 lúc 07:36 ngày 14/11: 858 xanh, 56 đỏ, 7 chưa đủ.
- Bản package (nhánh `worktree-agent-a5cfac9558154ac18`, 25d33d78): `.../pkg-13-11/results.txt`, tự chạy tiếp từ 14/11 sáng (32/921 lúc 07:36), dự kiến xong 13:00-14:00.
- Cách chạy: mỗi tệp một tiến trình pytest, DB tạm riêng, timeout 900 s mỗi tệp.

## Xanh -> đỏ (5 tệp, NGUYÊN NHÂN CHƯA XÁC MINH)
Chưa chạy lại trên bản gốc nên chưa biết do dời tệp, do tải máy, hay lỗi sẵn có.
| Tệp | Bài đỏ |
|---|---|
| tests/acceptance/clientbot/test_cb1.py | test_pure_modules_import_nothing_from_telegram (1 đỏ / 115) |
| tests/acceptance/intake2/test_intake2_r3.py | TestE7_OneRule::test_e7_no_code_decides_on_a_display_sentence |
| tests/acceptance/multi/test_multi_parity.py | test_web_message_equals_bot_copy[ko] và [zh] |
| tests/acceptance/multi/test_multi_templates.py | test_review_templates_and_edit |
| tests/test_web_photo_upload.py | test_listing_codes_late_then_failure_has_chips_and_retry |

Giả thuyết cho test_cb1 (chưa kiểm): đọc mã theo ROOT/(name+".py"), dạng đã biết hỏng khi tệp bị dời.

## Chưa đủ kết quả (7 tệp, chạy lại riêng khi máy rảnh)
test_cb3_gate_r4, test_compare_cheaper, test_contactlog_notice_entry, test_intake_matrix, test_rf_after_ab, test_renterui2_guards, test_photos_batch.
Lý do khả dĩ: timeout 900 s khi hai lượt chạy đè nhau hoặc log dài; test_cb3_gate_r4 lượt gốc xanh ở results2.txt.

## Cách tách nguyên nhân (làm sau khi bản package xong, máy rảnh)
1. Chạy 12 tệp trên (5 + 7) từng tệp trên bản gốc 68a2f5a2. Đỏ cả ở bản gốc = không do dời tệp.
2. Tệp chỉ đỏ ở bản dời: đọc dòng lỗi, phân loại vào một trong các dạng dưới.
3. Sửa test theo từng dạng, một commit riêng cho đợt sửa test; dời tệp và dọn code vẫn tách commit.

## Các dạng hỏng cần soát khi dời tệp
- Test đọc mã nguồn theo đường dẫn (ROOT/name.py, đọc tệp bằng open).
- Test so với git REF cũ (`git show REF:tệp`): renterui2/3, ruifix15/16 và tương tự.
- `patch('tên_module.hàm')` bằng chuỗi; tên module truyền qua biến, tuple, f-string; `sys.modules`.
- Bản package: tên module cũ phải thành `thư_mục.tên` (đã gặp: db/settings.py "config" -> "core.config", tests/test_config_imports.py).

## Sau khi test xong (thứ tự)
1. So ba bản (gốc, sys.path, package) từng tệp.
2. Sửa test theo danh sách trên.
3. Sửa 47 tệp .md và start-all.ps1 (282 chỗ nhắc tên tệp cũ), chỉ sau khi chọn bản.
4. Gộp nhánh sắp xếp vào main CHỈ sau đợt thử Telegram và khi anh Khanh đồng ý.
5. Chia feat_intake.py (6.611 dòng) là bước sau, commit riêng.
