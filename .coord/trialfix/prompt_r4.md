Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây làm việc: D:\TrueNest\TrueNestTRF. Đặc tả: D:\TrueNest\TrueNestAssistant\.coord\trialfix\prompt2.md (giữ nguyên mọi giới hạn trong đó: không sửa bot.py, db/core.py, db/send_queue.py, locations.py; việc nào không làm được nếu không sửa các tệp đó thì ghi vào .coord/trialfix/deferred.md trong cây).

Test chấp nhận KHÔNG được sửa, đổi tên, skip hay xfail: tests/acceptance/trialfix/test_trialfix.py, tests/acceptance/trialfix/test_trialfix2.py.

LÀM TIẾP (r4): lượt r3 đã sửa 17 tệp (chưa commit, xem git status / git diff) rồi dừng vì hết hạn mức. Theo báo cáo r3 còn 2/51 đỏ trong test_trialfix2.py, nhóm N4: (1) bài chỉ có chữ nhận cả câu "gửi ảnh trong 5s" và câu "giữ 3 ngày" — chỉ được một câu; (2) câu báo đã giữ nháp (feat_intake `_keep_and_tell` / `_kept_notice`) phải trả lời trích tin gốc (reply_to_message_id + allow_sending_without_reply). Nếu (1) chỉ sửa được trong bot.py thì ghi deferred.md và nói rõ tep:dong.

Trước khi nộp: chạy pytest tests/acceptance/trialfix và mọi test nhắc tới tệp đã sửa (R26). Không sửa code đúng của lượt khác (R25). Không commit.

Báo cáo tiếng Việt ≤ 40 dòng: tệp đã sửa, kết quả từng bộ test (số đạt/trượt), mục nào vào deferred.md và vì sao.
