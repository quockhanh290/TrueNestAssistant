Đọc D:\TrueNest\codex_rules.md. Cây D:\TrueNest\TrueNestRA2, REPLYAI vòng 2 (diff vòng 1 còn nguyên, chưa commit).

3 test cũ đỏ KHÔNG mâu thuẫn Q2 — code sai: Matrix::test_B01, Matrix::test_B21 (tests/acceptance/intake2/test_intake_matrix.py b_B01 ~1310, b_B21 ~1473) và tests/acceptance/trialfix/test_trialfix_r6.py::test_paste_fix_button_writes_conflicting_price_without_asking. Quyết định Khanh 5/11 (TRIALFIX e057afb): Q2 "sửa/nhầm vẫn hỏi Đổi/Giữ" chỉ áp cho câu môi giới GÕ trả lời thẻ. Bấm nút paste:fix là môi giới đã xác nhận → ghi thẳng giá trị vào căn, không hỏi Đổi/Giữ, như main hiện làm. Sửa code để đường nút paste:fix đi lại như main (truyền cờ/nhánh riêng, không qua bước phân loại xung đột), giữ nguyên mọi hành vi REPLYAI khác. Không sửa test.

Kiểm: một lệnh `python -m pytest tests/acceptance/replyai tests/acceptance/trialfix tests/acceptance/trialfix2 tests/acceptance/intake2 tests/acceptance/replyjoin tests/acceptance/paste_no_photo tests/acceptance/fwdfix tests/test_flows.py -n 12 -q -p no:cacheprovider`; đỏ thì chạy riêng ở đây và ở main (D:\TrueNest\TrueNestAssistant, chỉ đọc), chỉ báo trượt mới. Không commit. Báo cáo tiếng Việt ≤ 15 dòng.

TIẾP TỤC: lượt trước dừng giữa chừng vì hết hạn mức; diff dở còn trong cây. Rà lại diff dở rồi làm tiếp.
