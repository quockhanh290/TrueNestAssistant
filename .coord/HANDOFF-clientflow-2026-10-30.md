# Bàn giao: phiên làm flow khách thuê, 30/10/2026

Vai trò: điều phối riêng flow khách thuê. Phiên điều phối khác vẫn giữ UIFIX, PLANRULES, POSTLANG, UIPOLISH; không đụng các lượt đó.

## Đọc trước
- `.coord/clientbot/inventory-2026-10-29.md`: kiểm kê 27 tính năng, mục 4 chia lượt CB0–CB8.
- Memory `project-client-bot-decisions-29-10`, `project-client-bot-b2-decisions-20-10`, `project-tier-decisions-30-10`.
- `ui/mock-compare-2026-10-29/`: mẫu D đã duyệt.

## Trạng thái
- main ở 63fea7d. Chưa có code flow khách. Bot khách chưa có tiến trình.
- Các câu C1, C2, C3, C8 trong kiểm kê đã có quyết định 29/10 trong memory, nên CB0 không còn bị chặn. Câu C1 đã đổi: bot nhắn riêng môi giới + 1 channel bảng tin, nhóm cũ thôi nhận reply; đặc tả theo quyết định này, không theo cột cũ của kiểm kê.
- Đặc tả slice-1 cũ (Codex62) đã mất, viết lại vòng 0.
- Chưa có token bot khách (C7). CB1 code được với chế độ tắt khi thiếu token, nhưng chưa chạy thật được.

## Việc đầu tiên
1. CB0: Sonnet viết đặc tả vòng lõi + test chấp nhận cho CB1 và CB2 trong `.coord/clientbot/`, chỉ 2–3 lượt kế tiếp.
2. Song song: Sonnet chỉ đọc, rà mọi hàm đọc `brokers/clients/match_requests` chưa lọc `user_id > 0` (nguy cơ lộ chủ ảo).
3. CB1: giao Codex ở cây riêng, tạo mới từ main.

## Ràng buộc
- CB1 chỉ sửa `renter_bot.py`, `feat_renter.py`, `start-all.ps1` và test của nó; không đụng tệp lượt khác.
- CB2, CB3 đụng `feat_match.py`, `db/match.py`, mà PLANRULES đang sửa. Chờ PLANRULES commit rồi mới giao, và đưa cây về main trước khi nộp.
- `start-all.ps1` chỉ phiên điều phối chính chạy để deploy; phiên này không deploy khi chưa báo chủ dự án.
- Không đụng `broker_bot.db` thật, cổng 8765, cloudflared, TrueNestProd. Commit danh sách tệp tường minh; `git status` lệch thì dừng.
- Hạn mức Claude đang ĐỐT PHÍ: chạm trần ước khoảng 01–02/11. Không mở Opus; mỗi agent ghi model, báo cáo ≤ 40 dòng; code giao Codex. Codex hết hạn mức thì DỪNG, báo chủ dự án.
- Quyết định hỏi bằng popup, tiếng Việt.

## Cập nhật cuối phiên 30/10
- CB1: Codex task-mvup8jg1-wu8flt ở D:\TrueNest\TrueNestCB1, gốc 63fea7d, đề bài _task_cb1.md, 93 test chấp nhận (74 hàm), R21 không sửa test.
- Khi Codex nộp: đo (tệp, --runxfail, pregate), so git status với danh sách tệp, chạy 39 đột biến trong MUTATIONS.md với code thật, chạy cổng AI `.coord/clientbot/demand_ai_gate.py --tree D:\TrueNest\TrueNestCB1 --gold .coord/clientbot/demand_gold.json` (ngưỡng ≥ 90% mỗi trường mỗi tiếng, 0 giá trị tự bịa, giá truyền --price-in/--price-out).
- Bộ đáp án 50 câu do Sonnet chấm, 23 câu chưa chắc, cần người thật duyệt trước khi dùng làm cổng thật.
- Đặc tả: `.coord/clientbot/spec-cb1.md` (mục 14 chốt mục 13), `spec-cb2.md` (cuối tệp là quyết định mới). Rà chủ ảo: `phantom-scan-2026-10-30.md`, `phantom_probe.py`.
- CB2: chia CB2a, CB2b; test chỉ viết sau khi PLANRULES commit. Cần chủ dự án tạo channel + thêm bot làm quản trị trước CB2b.
- Chưa làm: màn sửa yêu cầu trong mini app; token bot sale. Chữ ru/zh/ko: không cần người, ở vòng cổng cho model khác dịch ngược mù rồi so nghĩa.
- Không gộp: chỉ giao start-all cho điều phối chính deploy; phiên này không deploy khi chưa báo chủ dự án.

## Cập nhật 31/10 sáng (máy Calgary ~03:50): CB1 CHƯA ĐẠT, dừng vì Codex hết hạn mức

Cây TrueNestCB1, chưa commit, chưa deploy. Codex vòng 3 và 4 đã nộp (đo lại: 95 test cũ qua, đúng phạm vi tệp). Vòng 5 (task-mvus83rj-rsytvz) thất bại sau 7 giây vì hết hạn mức, báo thử lại 6:45 AM (múi giờ chưa rõ), KHÔNG tệp nào đổi.

Việc tiếp, đúng thứ tự:
1. Chạy lại Codex: node codex-companion task --background --write --resume-last --cwd D:/TrueNest/TrueNestCB1 --prompt-file D:/TrueNest/TrueNestCB1/_task_cb1_r5.md
2. Hai test cuối test_cb1.py (dấu phẩy thập phân, câu chỉ có căn ở Đà Nẵng) phải chuyển xanh; đang đỏ đúng dự kiến.
3. Sonnet viết bộ giữ riêng MỚI (bộ 2), 50 câu, không đọc prompt, không đọc demand_gold.json, không đọc demand_holdout.json. demand_holdout.json đã bị nhìn khi chẩn đoán, không còn sạch.
4. Chạy demand_ai_gate.py trên bộ mới 3 LẦN, vì AI cho kết quả khác nhau giữa các lần với cùng câu. Ngưỡng cũ: mỗi lần mọi tiếng ≥90% mọi trường, 0 tự bịa. Cổng giờ in dòng SAI từng câu. Lệnh đặt ANTHROPIC_API_KEY và ANTHROPIC_WORKSPACE_ID từ anthropic_key.txt, anthropic_workspace.txt của repo chính.
5. Đột biến đủ: run_mutations.py (74 biến thể gồm M40); dịch ngược mù 5 câu ask_area mới.
6. Đạt thì đưa lên main hiện tại, commit danh sách tệp tường minh, không gồm _task_*. Không deploy khi chưa báo chủ dự án.

Số đo 30/10:
- Bộ gold 50 câu 100% nhưng KHÔNG dùng được: ví dụ trong prompt lấy từ chính bộ đó.
- Bộ giữ riêng 1, sau khi sửa 5 đáp án Hội An theo quyết định chủ dự án: giá 100%, phòng 100%, khu vi 90, en 100, ru 100, zh 80, ko 80; 0 tự bịa; 0/50 lùi về luật. TRƯỢT.
- 5 câu sai đều là AI trả khu rỗng (kiểm hợp lệ không loại gì). Rỗng thì bot hỏi nút, không ghi sai dữ liệu, nhưng ngưỡng không nới.
- Không tất định: gọi lại "gan san bay" ra Hải Châu; "清溪区 一室 800万" rỗng hết trong khi lần cổng đọc đúng giá.
- 409 token vào + 297 ra mỗi câu, ≈0,00019 USD (giá 0,10/0,50 USD mỗi triệu token theo bảng trong skill claude-api, cache 06/10, chưa đối chiếu trang giá). Phần lớn token ra là khối thinking của model.
- Đột biến: 73/73 đỏ + M40 đỏ. Dịch ngược mù 123/123 câu đúng nghĩa, 9 câu sửa lại đúng nghĩa, vài chỗ ko/ru cứng văn phong, giữ nguyên.

Quyết định mới: nơi ngoài Đà Nẵng vẫn giữ giá + phòng, khu rỗng, bước chọn khu báo TrueNest chỉ có căn ở Đà Nẵng.
Nhãn: chưa ai kiểm: chạy thật start-all.ps1, bot token thật, đáp án địa danh của bộ giữ riêng (sân bay = Hải Châu là suy luận). spec-cb1.md dòng 31 "No AI" còn cũ.

## Cập nhật cuối 31/10 (máy Calgary): CB1 ĐÃ LÊN MAIN 9b3cacb, CHƯA DEPLOY

Thay mục "CB1 CHƯA ĐẠT" ở trên. Codex vòng 5 xong sau khi tắt tiến trình cũ của cây CB1 (đổi tài khoản Codex lúc 04:09).
Cổng trên 9b3cacb: 116 test CB1, 74/74 đột biến, pregate qua trên mốc 73965de.
AI, bộ giữ riêng 2 (.coord/clientbot/demand_holdout2.json, gate-h2-run1..3.txt), 3/3 lần đạt: giá 100%, khu 100%, phòng thấp nhất 90% ở vi, zh, ko, 0 tự bịa, 0 lùi về luật. Sát ngưỡng: 7 trường sai trên 450, đều là số phòng sai giá trị, không phải rỗng; khách sửa được ở bước xác nhận.
- H2-ko-06 "1룸": điều phối chốt là studio (cùng nghĩa 원룸), đáp án bộ 2 đặt 1 là sai.
- H2-vi-04 "3pn tro len" 2/3 lần chỉ ra [3]; H2-zh-01 "2卧室" 2/3 lần ra [2,3,4]: lỗi AI thật, không ổn định, theo dõi ở lượt sau.
- 542 token vào + 200 ra mỗi câu, ≈0,00015 USD (giá chưa đối chiếu trang chính thức).

Trước lần deploy kế tiếp: start-all.ps1 đã đổi (đếm bot, đọc renter_token.txt) và CHƯA ai chạy thật. Lần đầu phải chạy hai lần rồi đếm lại tiến trình: 1 bot + 1 webapp nếu chưa có renter_token.txt, 2 bot + 1 webapp nếu có. Bot sale chưa chạy thật lần nào, chờ chủ dự án tạo token.
Cây TrueNestCB1 còn giữ, chỉ thừa _task_*.md, có thể xoá sau khi CB2 bắt đầu.
Việc kế tiếp: CB2a, viết test sau khi PLANRULES commit (.coord/clientbot/spec-cb2.md). spec-cb1.md dòng 31 "No AI" đã cũ.

## Cập nhật 30/10 06:58 Calgary: test CB2a đang viết, CHƯA giao Codex
Chủ dự án bảo bắt đầu trước khi PLANRULES commit. Sonnet viết test ở .coord/clientbot/cb2a-acceptance/, chạy trên cây TrueNestCB1 = main 560f804 + bản chép 63 tệp chưa commit của PLANRULES (06:58). Cây CB1 giờ là mốc test, không còn "có thể xoá". spec-cb2.md có thêm mục addendum: max_brokers thay trần 3 cho yêu cầu khách, thống kê chủ ảo ở dòng 431 và 685.
Khi PLANRULES lên main: chạy lại test CB2a trên main mới, so với kết quả mốc này. Chỉ sau đó mới giao Codex. Codex hết hạn mức tới 09:12 Calgary.

## Cập nhật 30/10 07:25 Calgary
- Test CB2a đã viết: 152 ca, 117 đỏ, 35 xanh, điều phối tự chạy lại khớp. Sonnet đang soi G12. Người viết chưa dựng cài đặt tham chiếu cho nhóm 1–4, 6 và chưa chạy 59 đột biến.
- Chủ dự án đã đăng nhập lại Codex, không còn chờ 09:12.
- PLANRULES đã lên main 0026b8b lúc 07:22. Bản chép ở cây CB1 chỉ lệch 3 tệp trong 65, không tệp nào là tệp CB2a sửa (feat_viewings.py, tests/test_flows.py, tests/test_money_premium.py).
- Việc kế tiếp sau G12: đưa cây CB1 về đúng main mới nhất, chạy lại test CB2a, viết _task_cb2a.md, giao Codex. Không đổi cây CB1 khi G12 còn chạy.
- ĐÃ LÀM: G12 đạt sau 8 sửa. Cây CB1 ở đúng 0026b8b, không còn bản chép. Điều phối chạy: 154 test, 119 đỏ, 35 xanh. Đề bài D:\TrueNest\TrueNestCB1\_task_cb2a.md. Đã gửi lệnh giao Codex, phải đo xác nhận đang chạy.
- Codex CB2a đang chạy: task-mvv0ptmd-r6ff67, cây TrueNestCB1, đã đo running 07:38. Lần đầu hỏng vì broker cũ giữ token cũ, đã tắt broker của riêng cây CB1.
- CB2a ĐÃ LÊN MAIN, chưa deploy (hash ở git log). Việc kế tiếp: CB2b, chờ chủ dự án tạo channel + thêm bot quản trị; spec-cb2.md mục 6, 9, 10. Lưu ý CB2b: nối send_queue (chưa ai gọi), danh sách web còn ghi cứng trần 3, phải đọc trang xbroker v2 về chọn sẵn. Lượt riêng: màn sửa yêu cầu khách.
- Cổng CB2a đã đo xong (dòng dưới giữ làm lịch sử): nhóm 2, 4, 5, 6 chưa từng xanh với cài đặt thật; chạy đủ đột biến trong MUTATIONS.md; kiểm send_due không ngủ (chưa có test); kiểm vị trí khoá renter_requests trong match_overview_stats.

## Bàn giao sang phiên CB2b (cuối 30/10)
Trạng thái đo lúc bàn giao: CB2a nằm trong main (aaea554). Main đã tiến tới bbb810e do phiên khác, nhưng không tệp CB2a nào đổi từ aaea554 tới bbb810e. Cây TrueNestCB1 còn ở aaea554, phải đưa về main mới nhất trước khi viết test. Chưa deploy.
Channel chỉ cần khi chạy thật: spec mục 9.5 quy định biến BOARD_CHANNEL_ID rỗng thì bỏ bảng tin, vẫn nhắn riêng. Viết test và code CB2b không phải chờ channel. Bot đăng bảng tin là bot môi giới (bot.py), không phải bot sale.
Toàn bộ test 5525 đạt đo trước khi thêm 6 test cuối của CB2a. Sau đó chỉ chạy 160 test CB2a. Bộ đầy đủ ở cổng chốt CB2b sẽ phủ phần này.

Lệnh mở phiên:
Bạn là điều phối flow khách thuê TrueNest. Đọc mục "Bàn giao sang phiên CB2b" ở cuối .coord/HANDOFF-clientflow-2026-10-30.md, rồi đọc .coord/clientbot/spec-cb2.md mục 6, 9, 10 và ba mục quyết định ở cuối tệp. Đưa cây TrueNestCB1 về main mới nhất. Việc đầu: giao Sonnet đọc trang xbroker v2 và đường get_xbroker_requests/submit để trả lời spec 9.4 về chọn sẵn 5 căn, và chỗ danh sách web ghi cứng trần 3. Sau đó viết test chấp nhận CB2b rồi giao Codex; vòng 0 tối đa 50 lượt. Không đụng broker_bot.db thật, cổng 8765, cloudflared, TrueNestProd. Không chạy start-all.ps1. Commit theo danh sách tệp tường minh.

## CB2b vòng 1 (30/10 tối Calgary)
Codex task-mvvrmi7u-pvngrj ở D:\TrueNest\TrueNestCB1, gốc a4992b1, đề bài _task_cb2b.md. Test chấp nhận tests/acceptance/cb2b chưa commit: 159 test (16 xanh, 143 đỏ, đo lại), perf 6, MUTATIONS 81 đột biến chưa chạy. Quyết định D10–D13 và luật che số ở cuối spec-cb2.md. Soi G12 đã xong. Kế tiếp: đo kết quả Codex, vòng giữa dùng máy + Sonnet, Opus chỉ ở vòng định cho đạt.

## CB2b xong (30/10, 22:50 Calgary)
Commit 8802f90 trên main, chưa push, chưa deploy. Prod vẫn ở a4992b1. TrueNestCB1 đứng ở 8802f90, sạch.
Số đo: 189 test chấp nhận (159 + 24 vòng 2 đến 4 + 6 tốc độ), bộ đầy đủ 5944 đạt + 44 xfail cũ, mô phỏng 114/114, đột biến 78/84, 6 cái sống đều không đổi hành vi (lý do ở tests/acceptance/cb2b/MUTATIONS.md). Tệp đột biến và script: .coord/clientbot/cb2b_mutations.py, run_cb2b_mutations.py.
Chưa kiểm: Telegram thật, token bot sale, channel bảng tin. Ảnh 390px dùng dữ liệu giả. Môi giới bị khoá nhận tin rút gọn là phần điều phối bổ sung cho D13, chủ dự án chưa phản hồi.
Biết trước: mỗi yêu cầu mở được quét lại 30 giây một lần, xếp 500 môi giới khoảng 1,8 giây một yêu cầu, tính nhẩm 17 yêu cầu mở là vượt nhịp 30 giây. Môi giới nợ phí đã nhận tin rút gọn thì trả phí xong không nhận lại chi tiết của yêu cầu đó. _MONEY_SUFFIX trong renter_post.py là nhánh chết, vô hại.
Việc kế: chờ token bot sale + channel để chạy thật; sau đó chạy start-all mới hai lần đếm tiến trình; rồi màn sửa yêu cầu khách, màn so sánh mẫu D, CB3.

## REQEDIT xong (31/10, 12:30 Calgary)

- Màn sửa yêu cầu khách ở main aa758db, chưa push, chưa deploy. Prod không đổi. Cây TrueNestCB1 detached ở aa758db, còn _norm/ và _task_*.md không thuộc commit.
- Số đo: 235 test chấp nhận; đột biến 146: 142 bắt, 4 không cần bắt; bộ đầy đủ trên b3ab90b 6306 đạt, 13 đỏ (9 đỏ cả trên main vì test ngày tháng khi VN sang 1/11, 4 test_send_parity khoá tệp, chạy riêng đạt); sim 114/114 trên 652d98c; môi giới với môi giới 32/32 khớp main.
- Đặc tả: .coord/clientbot/spec-reqedit.md mục 18 ghi thay đổi sau vòng 0. Mẫu D dùng lại hai token, đường chữ công khai /api/renter/texts/{feature}.
- Việc kế tiếp: màn so sánh mẫu D, rồi CB3. Chạy phiên mới, bắt đầu bằng đưa TrueNestCB1 về main mới nhất.
- Bài học: gate_prep bước chạy lại ra 0 ca nên "chập chờn" của nó không đáng tin, phải chạy riêng các test đỏ. COMMIT_FILES.draft.txt có cột "copy" đầu dòng, cắt cột 2 trước khi git add.

## COMPARE xong (1/11, 05:30 Calgary)
- Commit dd08164 ở main (31 tệp), chưa push, chưa deploy. Cây TrueNestCB1 detached tại dd08164, sạch.
- 4 vòng code, cổng vòng 4 ĐẠT: .coord/clientbot/compare-gate-verdict-r4.md (mục 6 là lỗi nhỏ để lại, mục "Chưa kiểm được").
- Số: đầy đủ 6648 đạt, 4 đỏ, 48 lỗi môi trường; sim 148/149; đột biến 49/51; 28 ảnh; chưa Telegram thật.
- Không phát hành btn_offers cho khách thật trước CB3.
- Kế tiếp: CB3. Khi viết đặc tả phải kiểm "mời xem kho sau 2 giờ". Đặc tả COMPARE có mục "Ranh giới CB3": .coord/clientbot/spec-compare.md.
- Công cụ dùng lại: .coord/clientbot/run_compare_gate.py (--only abc --out ...), shots_compare.py, run_mutations_compare.py. Đột biến phải rà chuỗi tìm sau mỗi vòng sửa: "KHONG AP DUOC" không phải là đạt.
- Bài học vòng này: Codex hết hạn mức vẫn thoát mã 0, phải grep "usage limit" trong báo cáo.

## CB3 vòng 1 (1/11, 09:10 Calgary)
- Hướng đổi so với ranh giới CB3 cũ: khách chọn căn, khai giờ rảnh, môi giới chốt giờ rồi mới mở thông tin. Quyết định: memory project-cb3-decisions-01-11. Đặc tả: .coord/clientbot/spec-cb3.md (mục 13b thắng phần trên). Mẫu duyệt: ui/mock-cb3-2026-11-01/. Nghiên cứu: .coord/clientbot/booking-research-2026-11-01.md.
- Mời xem kho sau 2 giờ: đo main là chưa có, trang kho chưa tồn tại. CB3 chỉ gửi tin chưa có đề xuất. Trang kho + lời mời là lượt riêng sau lượt mã ảnh, lệch quyết định 29/10 tới khi đó.
- Test tests/acceptance/cb3 ở TrueNestCB1, chưa commit: 314 test, 310 đỏ, 4 xanh đối chứng, đo trên dd08164; MUTATIONS.md 112 đột biến chưa chạy.
- Codex vòng 1: đề _task_cb3.md, báo cáo .coord/clientbot/codex_cb3_r1.txt. Đo xong phải grep usage limit.
- Sau khi có code: 51 test compare đi qua /contact, data-confirm, data-select-broker phải viết lại theo chọn căn (Sonnet, sau vòng code); chỉnh run_compare_gate.py, shots_compare.py, run_mutations_compare.py sang CB3; chữ ru/zh/ko dịch ngược mù.
- Còn thiếu test: kênh telegram ô trống lấy username initData (chưa biết harness có username); Zalo từ chối @name.
- Đo token: Opus viết test 108 lượt 14,5 triệu vào (trần 50); Sonnet soi 39 lượt (trần 35), tự báo 24. Bài học: lượt lớn phải tách test theo tệp cho agent nhỏ, không tin số tự báo.

## CB3 cuối vòng 1 (1/11, 10:15 Calgary)
- Codex tài khoản đầu hết hạn mức, mở lại 13:06. Tài khoản thứ hai (đăng nhập 08:47) hết lúc khoảng 09:28, mở lại 13:50. Đổi tài khoản thì phải tắt cầu nối plugin của từng cây (loadBrokerSession + sendBrokerShutdown theo cwd dạng D:/TrueNest/...), không thì báo "access token could not be refreshed".
- Máy đo trên cây TrueNestCB1 (.coord/clientbot/cb3-gate-r1): CB3 313/314; toàn bộ 7320 test, 82 đỏ. Trong đó: compare 70 (đổi hợp đồng, Sonnet đang viết lại), pronoun 4, cb2a 1, cb2b 1 (Codex phải sửa, đề _task_cb3_r2.md), share 2 (đã sửa ở main b659ae8), workspace 2 và share_page 429 chạy riêng xanh, CB3 6 căn 1 (cảnh test không tới được). Lỗi fwdfix 48 như cũ.
- Đột biến: BẮT 7, SỐNG 7, KHÔNG ÁP DỤNG 98 / 112: chuỗi tìm viết trước khi có code. Phải rà lại chuỗi sau vòng 2, chưa có giá trị đo. Ảnh 24/24 ở .coord/clientbot/cb3-shots.
- Bộ share: b659ae8 trên main, chưa push, chưa deploy.
- Lệnh nền chờ 13:52 rồi tự giao Codex vòng 2 (--resume, báo cáo codex_cb3_r2.txt). Lệnh chết nếu máy/phiên tắt: giao lại tay.
- Việc sau vòng 2: rà MUTATIONS, chạy run_cb3_gate.py + shots_cb3.py, test thiếu (kênh telegram ô trống lấy username, Zalo từ chối @name), dịch ngược ru/zh/ko, cổng giữa Sonnet, cổng chốt Opus.
- 10:25: Sonnet viết lại compare: 329 test, 10 đỏ (Codex làm mất thẻ bấm được và nhãn đã thuê); CB3 314/314 (số Sonnet báo, chưa đo lại). Xoá 7 test + 1 tham số, danh sách trong báo cáo. Sonnet chấm ảnh: 9 LỖI, .coord/clientbot/cb3-shots-review-r1.md; đã tự xác nhận (pages-schedule.js 75 dòng, schedule.css 9 dòng). Đề vòng 2 _task_cb3_r2.md đã gồm hết. Bộ test CB3 chưa kiểm độ khớp mẫu: cổng phải chấm ảnh, không chỉ DOM.

## CB3 cổng chốt vòng 4 (1/11, 19:45 Calgary): CHƯA ĐẠT, 12 CHẶN
- Máy sạch (cb3 335/335; đột biến 110 BẮT, 0 SỐNG, 2 không có đích; bộ đầy đủ 3 ca chạy riêng xanh + 48 lỗi fwdfix) nhưng Opus đọc code và dò 13 phép trên DB tạm bắt 12 lỗi: .coord/clientbot/cb3-gate-verdict-r4.md. Ảnh: 3 LỖI, 8 NÊN XEM: cb3-shots-review-r4.md.
- Nặng nhất: khách bị nhắn mỗi 30 giây; lộ tên + số khi chốt hỏng (khách đã vào bảng clients); thêm căn sau khi gửi làm mở số cho môi giới bị bỏ; tin 24 giờ/hết hạn/huỷ sai chữ; môi giới không nhận tin khi khách huỷ; khách không có cách huỷ hẹn.
- Agent cổng đang viết tests/acceptance/cb3/test_cb3_gate_r4.py + spec mục 13c. Sau đó đề _task_cb3_r5.md gồm 12 CHẶN + 3 LỖI ảnh. Bài học: test chấp nhận phải đọc chữ tin thật, chạy nhiều tick, đi màn thật; đột biến không bắt được hành vi thiếu.
- Hai việc nhỏ (tên đường, gate_prep) Codex đang làm ở TrueNestUI6, đề _task_small2.md, chưa commit.

## 2/11 tối — CB3FIX xong
- main 3d62fa9 (commit 0a487fb, gộp sau PARSEFIX e262a84). Chưa push, chưa deploy (chờ Khanh bảo chạy start-all).
- Cổng: cb3 509/509; full 8006 đạt, 1 trượt (postlang, riêng thì xanh), 132 lỗi do thiếu .coord/fwdfix/sim/corpus.json; sim xanh; đột biến 116 bắt/0 sống/2 không áp (renter_offers.py). Ảnh .coord/clientbot/cb3-shots.
- Nút đáy khoá đổi màu cho mọi trang (token --c-primary-disabled/--c-on-primary-disabled).
- Còn: "2.0 PN · 68.0 m²" ở màn chọn giờ (lỗi cũ); ảnh căn trên màn chọn giờ chỉ có test chứng (bộ chụp không có ảnh căn); chưa thử Telegram thật.
- Chờ Khanh: luật "cùng một căn" (≥2 ảnh hay luật F, .coord/photohash/same-unit-measure.md).
