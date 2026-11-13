Đọc D:\TrueNest\codex_rules.md. Cây D:\TrueNest\TrueNestQF (HEAD 3787661 = main). Lượt NETFAIL.

Lỗi thật trên Telegram 5/11 09:59 (bot.log): `await ctx.bot.send_chat_action(chat_id, "typing")` trong _process_buffer (feat_intake.py ~1658) ném telegram.error.TimedOut; task _flush_after (~1221, tạo bằng asyncio.create_task) chết "Task exception was never retrieved"; giỏ đã _buffers.pop → bài mất im lặng. Thêm: PHOTOACK gửi 2 câu "Đã nhận ảnh" cho ảnh lẻ + album cùng đợt (Khanh quyết: một câu mỗi đợt).

Test chấp nhận (Sonnet viết, KHÔNG sửa, chép nguyên vào tests/acceptance/netfail/ của cây này): D:\TrueNest\TrueNestAssistant\.coord\netfail\tests\test_netfail.py — 6 đỏ 1 xanh trên main. Ý:
N1 lời gọi trang trí (send_chat_action, maybe_send_hint_to_chat) lỗi mạng → bỏ qua, ghi log, luồng chạy tiếp. Gom thành một hàm best-effort dùng chung; rà mọi send_chat_action/gợi ý khác trong feat_intake.py và áp cùng hàm.
N2 lời gửi thẻ tóm tắt lỗi mạng (TimedOut/NetworkError) → thử lại 1 lần; không tạo căn thứ hai, không trùng thẻ. Không thử lại khi lỗi là BadRequest.
N3 mọi ngoại lệ bất ngờ trong _process_buffer gọi từ _flush_after (và đường album tương đương) → không mất bài: giữ chữ + ảnh thành bài giữ lại bền theo đường có sẵn (db.should_keep_buffer / kept post, xem cách đường album lỗi trong tests/acceptance/fwdfix/test_fwdfix_r5.py test_captioned_album_that_fails_releases_the_entry_and_tells_the_broker_once báo đúng một lần), báo môi giới đúng một câu, log exception, task không kết thúc bằng ngoại lệ. Bọc tại chỗ tạo task (một wrapper dùng chung cho mọi create_task của intake), không rải try khắp nơi.
N4 một câu PHOTOACK mỗi đợt: ảnh lẻ rồi album trong cùng cửa sổ gom chung một cờ đã báo; hai đợt cách xa vẫn mỗi đợt một câu.

Kiểm: một lệnh `python -m pytest tests/acceptance/netfail tests/acceptance/photoack tests/acceptance/trialfix tests/acceptance/intake2 tests/acceptance/replyjoin tests/acceptance/photoinv tests/acceptance/paste_no_photo tests/acceptance/fwdfix tests/test_flows.py -n 12 -q -p no:cacheprovider`; đỏ thì chạy riêng ở đây và ở main (D:\TrueNest\TrueNestAssistant, chỉ đọc), chỉ báo trượt mới (52 test DB C:\tmp\e2e_run và fwdfix_r5:225 đỏ cả main). Không sửa test cũ; nếu test cũ đỏ vì đổi hành vi thì DỪNG và báo. Không commit. Báo cáo tiếng Việt ≤ 15 dòng.

TIẾP TỤC: lượt trước dừng giữa chừng vì hết hạn mức; diff dở còn trong cây (feat_intake.py, db/paste_drafts.py, tests/acceptance/netfail đã chép). Rà lại diff dở rồi làm tiếp.
