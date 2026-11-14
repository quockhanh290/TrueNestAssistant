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

## Cập nhật 14/11 17:40 giờ VN
- Bản package xong 921/921. Phân loại theo dòng kết quả (gốc/sys.path/package): 836 xanh cả ba, 51 đỏ cả ba, 34 tệp lệch.
- Gốc chung của hai nhánh sắp xếp là `4894b6b5`, KHÔNG phải `68a2f5a2` như ghi ở trên. Lượt gốc cũ chạy trên cây khác (có đặt PHOTO_DIR), nên không so thẳng được.
- Đang chạy lại 34 tệp lệch trên cả ba cây, cùng script, máy rảnh: `/opt/truenest/scratch/rerun3.sh`, cây gốc `/opt/truenest/scratch/base-4894b6b5/src`, kết quả `/var/lib/truenest/scratch/rerun3-14-11/res_{goc,sys,pkg}.txt`.
- Tệp chỉ đỏ ở package (so với sys.path): test_bf1, test_compare_privacy, test_pregate, test_sep_check, test_staleq, test_swipefix.

## Kết quả chạy lại 34 tệp (14/11 18:09–21:42 giờ VN, máy rảnh, cùng script)
Lỗi THẬT do dời tệp (xanh ở gốc cả hai lần, đỏ ở bản dời cả hai lần):
| Tệp | Bản | Dòng lỗi |
|---|---|---|
| test_cb1 | sys.path + package | FileNotFoundError `src/renter_text.py` (đọc mã theo đường dẫn gốc) |
| test_intake2_r3 | sys.path + package | gốc 104 s xanh; bản dời quá 900 s (lần đầu đỏ). Chưa đọc vì sao treo |
| test_bf1 | package | `test_no_import_cycle_whatever_loads_first[schema]` AssertionError |
| test_pregate | package | `test_c8_utf8_pipe_is_verified_in_subprocess` assert 1 == 0 |
| test_sep_check | package | `test_line_rules_have_real_findings` IndexError + `test_end_to_end_diff_inventory_and_untracked_file` |
| test_staleq | package | không thấy WARNING trên logger `tg_safe` (nghi tên logger đổi theo package) |

Không do dời tệp:
- Đỏ ngay trên gốc khi chạy lại: test_multi_parity, test_compare_gate_new, test_swipefix, test_c2_decided.
- Quá 900 s cả trên gốc: test_cb3_gate_r4, test_intake_matrix, test_rf_after_ab, test_compare_cheaper, test_compare_ui.
- Lúc đỏ lúc xanh: test_swipefix2 (đo thời gian vuốt 207 ms > 160 ms), test_contactlog_notice_entry, test_multi_templates, test_web_photo_upload, test_renterui3.
- 11 tệp đỏ ở lượt gốc cũ nay xanh: lượt gốc cũ nhiễu, không dùng làm mốc.

Chưa rõ: test_s8 ở sys.path (không có dòng tổng kết, chỉ thấy lỗi định dạng log của photos.py); gốc và package xanh.

Lỗi công cụ đếm: mẫu `" (failed|error)"` khớp cả dòng log `getFile failed for ...`, nên vài tệp xanh bị đếm đỏ (5 dòng ở lượt gốc, 7 ở sys.path, 3 ở package). Các số 69/63/62 dòng đỏ ở trên vì vậy lệch. Phải đếm theo dòng tổng kết `N failed`.

## Review 6 tệp hỏng (14/11 22:30 giờ VN, đọc code nhánh package + chạy riêng trên VPS)
| Tệp | Nguyên nhân (đã xác minh) | Loại | Sửa ở đâu |
|---|---|---|---|
| test_cb1 | đọc `ROOT/renter_text.py`, tệp đã dời sang `renter/` | test | test: đọc qua `module.__file__` |
| test_intake2_r3 E7 | so `p.name` (tên trần) với chuỗi `"intake/feat_intake.py"` do script dời tệp đổi máy móc → cả phép kiểm E7 tắt | test | test: so đường dẫn tương đối |
| test_bf1 `[schema]` | tham số `"schema"` không còn là module gốc, giờ là `core.schema` | test | test: đổi tham số |
| test_staleq | logger `getLogger(__name__)` đổi tên `tg_safe` → `tgkit.tg_safe` | test + log | test: đổi tên; soát script đọc log theo tên logger cũ |
| test_sep_check | luật S6 chỉ bắt `module.startswith("feat_")`, không bắt `from account import feat_payment` → web import module bot lọt qua | CÔNG CỤ (lỗ chốt) | `scripts/dev/sep_check.py` |
| test_pregate c8 | C9 nạp `pron_check.py`, tệp này gọi `__import__("_layout")`; bản package bỏ dòng thêm gốc vào sys.path → C9 crash, MỌI lần chạy pregate đều FAIL | CÔNG CỤ (cổng gãy) | `scripts/dev/pron_check.py` |

- Không tệp nào chạm hành vi bot khi chạy thật (đọc 6 chỗ lỗi đều nằm ở test hoặc công cụ kiểm).
- intake2_r3 "treo 900 s": chạy riêng 55 bài còn lại xong 99 s, E7 hỏng ngay. CHƯA tái hiện được treo; sau khi sửa E7 chạy lại cả tệp một lần.
- Chưa kiểm: mọi logger `getLogger(__name__)` khác cũng đổi tên (thấy `media.photos`); script nào đọc log theo tên cũ (ví dụ `photos:`) sẽ lệch.

## Đã sửa (14/11, subagent Sonnet, chạy trên Windows, chưa push, chưa gộp)
- Nhánh `reorg-pkg-fix` c775ad50 (nền 25d33d78): pron_check + sep_check (nạp _layout theo đường dẫn; S1/S6 bắt `from pkg import feat_x`), cb1, intake2_r3 E7, bf1, staleq, write_core (assertLogs `listings.write_core`). 6 tệp xanh; đột biến is_feature → test_sep_check đỏ 2.
- Nhánh `reorg-sys-fix` 90722978 (nền aa658726): cb1, intake2_r3 E7. Xanh.
- Còn: test_write_core 5 đỏ vì `git show 9bac7bc:broker_clients/feat_deals.py` (hash cũ + đường dẫn mới). sep_check --all báo S6:2, chưa so với trước khi sửa. Chưa chạy lại toàn bộ 921 tệp sau sửa.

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
