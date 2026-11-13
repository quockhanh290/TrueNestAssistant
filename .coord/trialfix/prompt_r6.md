Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây làm việc: D:\TrueNest\TrueNestTRF (giữ mọi thay đổi r3–r5, chưa commit). Đặc tả gốc: .coord/trialfix/prompt2.md trong D:\TrueNest\TrueNestAssistant. Phân loại lỗi: D:\TrueNest\TrueNestAssistant\.coord\trialfix\intake2_triage.md (đọc trước); node id: i2_ids.txt cùng thư mục.

Bối cảnh: tests/acceptance/intake2 ở base 56d1b51 đạt hết; ở TRF trượt 33. Làm r6:

SỬA CODE (lỗi thật):
1. Câu rác ngắn ("alo em ơi") khi thẻ tóm tắt đang chờ: bot nói "chưa hiểu" nhưng vẫn nối câu vào raw_text của căn. Trong db/listing_supplements.py chỉ nối raw_text khi có trường được hiểu (updated hoặc conflicts khác rỗng). 9 test t_junk_short + L1_S06__t_39 phải xanh lại, KHÔNG sửa các test đó.
2. Ảnh đến sau bài đã giữ sau quyết định trùng (dup:skip/dup:save): nháp vẫn source='duplicate_hold' nên bộ lọc mới (db/paste_drafts.py ~163, 207, 246) loại nó khỏi định tuyến ảnh. Sửa để khi quyết định trùng đã xong thì nháp lại nhận ảnh bình thường. test_text_merge_link_survives_until_the_waiting_post_gets_a_photo phải xanh, KHÔNG sửa test đó.
3. Khanh quyết 5/11: môi giới đã bấm nút "Đây là nội dung sửa tin" (callback paste:fix, feat_intake.py ~697/724) rồi gõ giá trị mới → GHI THẲNG, không hỏi Đổi/Giữ (ngoại lệ duy nhất của luật hỏi lại: ý sửa đến từ nút, không phải đoán). test_B01, test_B21 (test_intake_matrix.py ~1267, ~1431) phải xanh, KHÔNG sửa hai test đó. Thêm 1 test mới trong tests/acceptance/trialfix/test_trialfix_r6.py khoá ngoại lệ này và 1 test chứng minh câu giá khác KHÔNG qua nút vẫn hỏi Đổi/Giữ.

SỬA TEST CŨ theo quyết định (mở khoá đúng các test này):
4. Luật Đổi/Giữ 4/11 — 14 test t_corr (S06,07,08,09,10,11,17,26,27, T5_S04,S07,S08, TW_S07,S08 trong test_intake_matrix.py ~1082) và test_intake2.py::test_guard_a11_correction_changes_the_field (~366): câu "giá 13tr" lên căn đang 12tr không có chữ sửa/nhầm → assert bot hỏi Đổi/Giữ và DB chưa đổi; giữ thêm một biến thể có chữ "nhầm" thì vẫn hỏi Đổi/Giữ (Khanh 4/11: kể cả có chữ sửa/nhầm vẫn hỏi).
5. Khanh quyết 5/11 — ảnh không chú thích khi thẻ tóm tắt mở và còn bài khác xếp hàng → bot HỎI ảnh vào căn nào. 6 test a_none/p_none (S09, S11, T5_S08): assert câu hỏi chọn + ảnh còn chờ, không vào thẳng căn A.
Ghi chú ngắn ở đầu mỗi chỗ sửa test: "đổi theo quyết định Khanh <ngày>: <ý>".

KHÔNG sửa: tests/acceptance/trialfix/test_trialfix.py, test_trialfix2.py, db/core.py, db/send_queue.py, locations.py; tệp luồng khách (renter_*, pages-debrief.js, router.js).

Kiểm trước khi nộp:
- tests/acceptance/intake2 (mục tiêu 0 trượt), tests/acceptance/trialfix (tất cả), replyjoin, regen, paste_no_photo, textfirst, simshape, fwdsplit, multi, tests/test_flows.py.
- R26 cho tệp mới sửa ở r6 (db/listing_supplements.py, db/paste_drafts.py, feat_intake.py), timeout ≤15 phút mỗi lệnh.
- Pregate: python scripts/dev/pregate.py --base 56d1b51, cho chạy tới 90 phút. C3 bản sao sạch thiếu tệp chưa theo dõi (tests/acceptance/trialfix/, db/reply_log.py, .coord/fwdfix/sim/corpus.json): ghi rõ lỗi nào chỉ do thiếu tệp chưa theo dõi.
Không commit.

Báo cáo tiếng Việt ≤ 40 dòng: tệp đã sửa, số đạt/trượt từng bộ, pregate C1–C9.
