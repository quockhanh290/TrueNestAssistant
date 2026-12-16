# Báo cáo kiểm kỹ thuật

Snapshot `20261215-18cb10ce-r2`. Phạm vi: 15193 vị trí trong nhóm A/B/C.

## Phụ thuộc kỹ thuật trong phạm vi biên tập

| Rủi ro | Vị trí |
|---|---|
| asserted_by_tests | 6409 |
| en_app_key | 1780 |
| not_auto_patchable | 845 |
| en_bot_key_exact | 698 |
| same_text_matched_in_code | 652 |
| translation_table_key | 360 |
| protected | 351 |
| dynamic_concat | 204 |
| nested_fragment | 81 |
| dynamic_percent | 79 |
| en_bot_key_line | 14 |
| used_as_key | 4 |
| used_as_compare | 1 |
| dynamic_format | 1 |

- `en_bot_key_*` / `en_app_key` / `translation_table_key`: câu tiếng Việt là KHOÁ bảng dịch. Đổi câu mà không đổi khoá thì người dùng tiếng Anh thấy lại tiếng Việt, và không có lỗi nào báo. Bộ vá chặn các câu này cho tới khi có bản cập nhật bảng dịch đi kèm.
- `asserted_by_tests`: có test chứa nguyên văn câu (≥ 15 ký tự, hoặc trùng nguyên đoạn). Áp câu mới phải sửa test cùng commit.
- `same_text_matched_in_code`: cùng câu bị so khớp (==, in, startswith, replace, khoá dict) ở chỗ khác. Thuộc nhóm C2, bộ vá chặn.
- `not_auto_patchable`: literal không thay tự động an toàn được (chuỗi nối nhiều mảnh, %-format, HTML có thực thể). Kỹ thuật sửa tay.

Vị trí trong phạm vi mà bộ vá có thể thay tự động (không phụ thuộc chặn, literal đơn): **11295 / 15193**.

## Bộ kiểm (validator) kiểm những gì

Kiểm máy, chặn import:
- lược đồ;
- copy_id có thật;
- băm nội dung và ngữ cảnh còn khớp (phát hiện kết quả lỗi thời);
- câu gốc khớp code;
- trùng và xung đột trong một đợt;
- không ghi đè câu đã duyệt;
- gói chỉ rà soát không được viết lại;
- biến động giữ nguyên (multiset, gồm `{expr}`, `${expr}`, `%s`, `%(x)s`, `__ADDRESS__`, `<<pn>>`, `[[You]]`);
- thẻ HTML, URL, lệnh bot, số/tiền/đơn vị giữ nguyên;
- không có ngoặc nhọn lạ trong f-string/.format, không có `${` lạ trong template JS;
- giới hạn Telegram (tin 4096, thông báo nổi 200).

Chỉ cảnh báo, không chặn:
- emoji, số dòng, markdown, thực thể HTML khác đi;
- nhãn nút dài;
- chữ chưa ở dạng NFC;
- tham chiếu «tên nút/màn» không khớp nhãn nào có trong code.

Kiểm máy KHÔNG chứng minh được nghĩa nghiệp vụ còn đúng. Giữ đủ placeholder không có nghĩa là giữ đúng ý.

Bộ vá dry-run làm thêm ba bước: dựng tệp mới trong bộ nhớ, parse lại, rồi quét lại để chắc câu hiển thị đúng bằng câu đề xuất tại chỗ đó. Lệch thì chuyển sang làm tay.

## Kết quả test của chính pipeline

Xem `reports/TEST_RESULTS.md` (sinh khi chạy `python -m pytest copy-audit/tests`).

