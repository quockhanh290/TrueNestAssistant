# Chẩn đoán test đỏ — 12/11/2026 (cây sạch C:\tmp\red_tree, detached tại main 636a4928 = c5002f5 + 1 commit chỉ md/py/sh)

Mỗi test chạy riêng, TEMP/TMP/BOT_DB_PATH = C:\tmp\red_tmp. Lúc đầu tôi lỡ chạy chồng 2 vòng của chính mình vài phút (đã tắt, xoá log, chạy lại sạch); số đo dưới là các lần chạy sạch.

## (2) multi test_deleted_after_tick — NGUYÊN NHÂN GỐC ĐÃ XÁC MINH (test chạy đua, không phải lỗi sản phẩm)
- Riêng: 10/10 xanh (~8,7 s/lần).
- Cơ chế: pages-more.js, route /send/review, hàm failed(): khi máy chủ từ chối kèm listing_ids đã xoá thì lọc `ids` ngay, gọi load() (POST /api/send/preview, bất đồng bộ), rồi toast câu từ chối NGAY. Test (test_multi_ui.py:231-234) chờ toast xong là đọc luôn `[data-review]`, không chờ vẽ lại. Hàng chỉ được vẽ lại khi preview trả về.
- Ép tái hiện: plugin pytest ngoài cây (C:\tmp\slowplug\slowplug.py) chỉ làm /api/send/preview trễ 1,5 s thì test ĐỎ đúng dòng 234: `the deleted listing must be dropped from the review: ['tg:ad43…','tg:d7d2…']`. (Harness import module `server` cấp cao nhất, không phải `webapp.server`; chèn trễ phải vá `server`.)
- Tách tầng: kích hoạt = máy tải nặng làm preview chậm; nguyên nhân = test đọc DOM trước khi vẽ lại.
- Sửa nhỏ nhất: test_multi_ui.py:233 thay đọc tức thời bằng chờ có hạn tới khi tập `data-review` == [ids[1]] rồi mới assert. Không đụng mã sản phẩm.

## (1) reqedit test_the_web_route_can_refuse… — THIẾU BẰNG CHỨNG, chưa tái hiện được
- Riêng 3/3 xanh; `-n 8` thư mục reqedit 235 passed; `-n 8` reqedit+multi 411 passed x3. 4/4 lần -n 8 xanh.
- Đã xác minh (chưa chứng minh gây đỏ): harness cb2a chỉ vá `_now` của module `db`/`db.*`; webapp/api_renter.py làm `from db.core import _now` nên route web dùng giờ THẬT, còn rw.window() dùng đồng hồ giả. Từ chối "limit_reached" cần pending_sync==0, mà db.match.sync_requirement_change chỉ xoá khi last_change_at <= now-299. Thử ép trễ 3,5 s sau rw.request() vẫn xanh, nên giả thuyết "trễ thật làm sync không được tiêu" bị bác ở test lẻ.
- Còn mở (chưa ai kiểm): rò rỉ trạng thái toàn cục giữa test cùng worker khi chạy nguyên suite (config.UNLIMITED_TELEGRAM_IDS, settings._cache/_clock, env RENTER_EDITS_MAX; admincfg/sec1/c2 đụng chúng nhưng đều qua monkeypatch). Cần log đỏ thật.
- Đề xuất: giữ nguyên, xin log đỏ; có thể vá `webapp.api_renter._now` trong vòng for của harness cb2a để hai đồng hồ trùng (một dòng).

## (3) intake2 / trialfix / fwdfix — NGUYÊN NHÂN ĐÃ XÁC MINH
- Tệp thiếu: `.coord/fwdfix/sim/corpus.json` (25 611 B, 30 bài thật, mảng {n,text}; chưa track, không bị gitignore). Cây phụ có checks.py, plan.md, thiếu corpus.json.
- tests/acceptance/fwdfix/test_fwdfix.py:675-677 đọc tệp lúc import (tìm tests/acceptance/sim/ không tồn tại, rồi .coord/...). Mọi module import test_fwdfix chết theo. `--collect-only` trên 12 thư mục: 19 tệp lỗi FileNotFoundError (141 test thu được); sau khi chép tệp: 1757 test, 0 lỗi.
- 19 tệp: intake2 x5 (test_intake2, _r3, intake_matrix, intake_matrix_taps, intake_r7_extra), fwdfix x4 (test_fwdfix, _r3, _r4, _r5), trialfix x1 (test_trialfix_r6; trialfix/2/quote không hỏng), bf2, dupupdate x2, intake3_gaps, latephoto, readfix4, rentedmsg, tailfix x2. test_money2 trỏ cứng D:\ tới tệp này (không hỏng lúc nạp). test_bf2 có đường lùi chép từ bên cạnh nhưng nguồn đó cũng không có trong git.
- Nội dung: không có SĐT (chỉ trùng id "rid:grp:…").
- Đề xuất (a) TRACK vào git đúng đường .coord/fwdfix/sim/corpus.json: 25 KB, 19 tệp test phụ thuộc, nhãn NOT_RENTAL={9} gắn với nó. (b) tự bỏ qua sẽ làm 19 tệp xanh giả khi thiếu dữ liệu, trái tinh thần multicity1 ("thiếu corpus thì phải đỏ"). (c) giữ nguyên chỉ ổn nếu mọi cây phụ luôn được chép tay. Điều phối liếc nội dung một lần trước khi track.

## (4) pronoun test_pron_gate_r1 — XANH
- tests/acceptance/pronoun -k gate_r1: 23 passed (15 s) trên cây sạch. Nếu đỏ ở nơi khác thì do thứ tự/rò rỉ khi chạy cả suite, chưa kiểm.

## Dọn
Cây C:\tmp\red_tree (detached, không sửa tệp theo dõi; chỉ chép rồi xoá corpus.json tạm). Phụ: C:\tmp\slowplug, C:\tmp\red_*.sh/log, C:\tmp\red_tmp. Không commit, không đụng TrueNestProd.
