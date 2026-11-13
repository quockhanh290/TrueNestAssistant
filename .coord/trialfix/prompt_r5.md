Đọc D:\TrueNest\codex_rules.md trước và làm đúng theo. Cây làm việc: D:\TrueNest\TrueNestTRF (giữ nguyên toàn bộ thay đổi r3/r4, chưa commit). Đặc tả gốc: D:\TrueNest\TrueNestAssistant\.coord\trialfix\prompt2.md.

LƯỢT r5 — điều phối mở khoá đúng các mục dưới (ngoài các mục này vẫn giữ mọi giới hạn cũ):

1. bot.py — làm 2 mục trong .coord/trialfix/deferred.md (trong cây):
   - N4: bỏ lời hứa "trong 5s" khỏi câu nhận bài chỉ có chữ (bot.py ~1068-1070) để bài chỉ chữ nhận đúng MỘT câu.
   - TRÍCH TIN: lưu update.message.message_id vào _buffers[uid] (bot.py ~1059-1063) để feat_intake._keep_and_tell trả lời trích tin gốc (reply_to_message_id + allow_sending_without_reply=True).
   Chỉ sửa đúng hai chỗ đó trong bot.py.
2. replyjoin 5 trượt (TypeError allow_sending_without_reply): đây là hạ tầng test. Sửa MockBot.send_message trong tests/test_flows.py (~142-146) để nhận allow_sending_without_reply (và **kwargs khác nếu hợp lý). KHÔNG sửa test_replyjoin.py, KHÔNG sửa feat_intake._quote_kwargs.
3. tests/acceptance/regen/test_regen_regenerate.py::test_vi_hand_edit_still_retranslates_the_whole_post_and_failure_keeps_old (dòng ~286): mở khoá. Quyết định mới (TRIALFIX mục 8 / L1): dòng 💰 của bản dịch lấy từ giá của căn, không từ bản dịch. Sửa assert: so từng dòng như cũ, riêng dòng 💰 phải bằng dòng giá dựng từ listing. Giữ nguyên các ý khác của test (sửa tay tiếng Việt vẫn dịch lại cả bài; dịch lỗi thì giữ bản cũ).
4. tests/acceptance/paste_no_photo/test_pnp_r4.py::test_photo_while_a_summary_is_open_goes_to_that_summary_not_the_kept_post (dòng ~86-100): mở khoá. Quyết định Khanh 4/11 (test_trialfix2 mục 11): có từ 2 nơi nhận ảnh (thẻ tóm tắt đang mở + bài chữ chờ ảnh) thì bot HỎI ảnh vào căn nào, không nhét lặng lẽ. Sửa test: ảnh đầu tiên nhận câu hỏi chọn; chạm chọn thẻ tóm tắt; ảnh sau đó vào đúng thẻ đó; bài chữ chờ ảnh không nhận ảnh. Đổi tên test cho đúng ý mới.

KHÔNG sửa: tests/acceptance/trialfix/*.py, db/core.py, db/send_queue.py, locations.py, test_replyjoin.py; các tệp luồng khách (renter_*, pages-debrief.js, router.js).

Kiểm trước khi nộp:
- pytest tests/acceptance/trialfix (mục tiêu 68/68), tests/acceptance/replyjoin, tests/acceptance/regen, tests/acceptance/paste_no_photo, tests/acceptance/textfirst, tests/acceptance/simshape, tests/acceptance/fwdsplit, tests/acceptance/multi.
- Mọi test nhắc tới bot.py hoặc tests/test_flows.py (R26) — chạy theo nhóm thư mục, đặt timeout mỗi lệnh ≤ 15 phút, báo timeout rõ.
- Cuối cùng chạy pregate: python scripts/dev/pregate.py --base 56d1b51 (BOT_DB_PATH riêng như r4). fwdsplit/multi_ui từng đỏ trong pregate r4 nhưng xanh khi chạy lẻ: nếu đỏ lại, chép nguyên dòng assert vào báo cáo, không sửa.
Không commit.

Báo cáo tiếng Việt ≤ 40 dòng: tệp đã sửa, số đạt/trượt từng bộ, kết quả pregate từng mục C1–C9.
