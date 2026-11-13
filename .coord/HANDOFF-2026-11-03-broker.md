# Bàn giao luồng môi giới — 3/11 16:50 Calgary

## Trạng thái
- main = Prod = 2b8a6c3 (REPLYJOIN), deploy 14:07 Calgary, bot + server.py chạy, /v2/ 200.
- Hôm nay deploy: MSGSHAPE 3d725b9, SIMCLOCK 1ce0b42, FWDSPLIT 88fd56c, REPLYJOIN 2b8a6c3.
- Cổng cuối: 9.696 đạt / 2 đỏ có sẵn (decide25 test_viewing_reminders_go_out_on_a_busy_day; fwdfix_r5 N2 thiếu DB lead), sim 153/153, brokersim xanh.
- Không có Codex/agent nào đang chạy.

## Chờ Khanh thử Telegram thật (chưa có tin nào từ 14:07)
1. Forward "album rồi chữ" khi có căn < 2 giờ → mong đợi: không hỏi "Ảnh này cho tin…", 1 căn đủ ảnh + chữ.
2. Vuốt trả lời thẻ tóm tắt bằng tin ngắn → "Em cập nhật rồi nhé ✓" + thẻ; chỉ điền mục trống.
Kiểm: logs/bot.log dòng "intake photo/text uid=… reply=1", DB chỉ đọc `file:broker_bot.db?mode=ro`.
3. Duyệt dọn căn/nháp thử: tg:9edb24e21b13, tg:1b85cb5e5e1f, tg:985dfb7dfcbc, tg:21c3f3c515a5, tg:a580176e8174, pd:0e3dd26345b1480f + ảnh lạc. Sao lưu trước.

## Việc kế tiếp (gộp một lượt Codex "SIMSHAPE", Sonnet viết test trước)
- Tin giả trong scripts/e2e + tests chủ yếu origin channel; thêm origin user / chat theo hình dạng log thật (msg_shape.describe trong bot.log 3/11 07:59: album user, photo_sizes 4–5, caption chỉ ảnh đầu, chữ có thể tới trước album).
- send_forward_album, origin_user, origin_chat trong fake_telegram là code chết.
- tests fwdfix ~dòng 234 "chữ rồi ảnh 6s không ghép" — đối chiếu thực tế (Q37: chữ trước, album 13s sau ghép bằng 1 chạm).
- Sim ép MEDIA_GROUP_WINDOW 0,05s → trả về 2s (đồng hồ sim đã chạy từ SIMCLOCK); helper _user_album gap 0,01 → 0,3 khi đó.
Sau đó: CONCUR (đo lúc máy rảnh) → PRICEFIX → Multicity mức 2–3.

## Cách làm (giữ nguyên)
- Codex: `cd <tree> && codex exec -s workspace-write --skip-git-repo-check - < prompt.md > log 2>&1` chạy nền; prompt đọc D:\TrueNest\codex_rules.md.
- Cổng: `TREE=/d/TrueNest/<tree> OUT=/d/TrueNest/TrueNestAssistant/.coord/<x>/full TAG=<x> BASE=<sha> bash .coord/run_gate.sh` — OUT PHẢI tuyệt đối.
- Commit: tệp liệt kê tường minh, message từ tệp, rồi `git -C /d/TrueNest/TrueNestAssistant merge --ff-only <sha>`, `.\start-all.ps1`, kiểm pythonw bot.py + server.py, Prod HEAD = main, /v2/ 200.
- Worktree cũ có thể gỡ sau khi kiểm không có thay đổi chưa commit: TrueNestSHAPE, TrueNestCLK, TrueNestFS, TrueNestRJ.
- Token: ĐỐT PHÍ (~29 tr/giờ, dự báo chạm trần ~4/11 05:30 Calgary). Phiên mới gọn, mỗi chặng xong thì bàn giao.

## Cập nhật 3/11 ~18:45 Calgary (phiên điều phối mới)
- Khanh chưa thử Telegram: bot.log không có dòng nào 14:07→18:20 (bot pid 38364 + server chạy).
- SIMSHAPE: cây D:\TrueNest\TrueNestSIM (2b8a6c3). Sonnet viết tests/acceptance/simshape/test_simshape.py: 16 test, 6 đỏ đúng mong đợi (sim), 10 xanh. Đã chép corpus.json vào .coord/fwdfix/sim của cây.
- Đề bài Codex: .coord/simshape/prompt.md. Lần chạy 1 THẤT BẠI: Codex hết hạn mức (đặt lại 5/11 07:02). Chờ Khanh đăng nhập tài khoản Codex khác rồi chạy lại đúng lệnh:
  cd /d/TrueNest/TrueNestSIM && codex exec -s workspace-write --skip-git-repo-check - < /d/TrueNest/TrueNestAssistant/.coord/simshape/prompt.md > /d/TrueNest/TrueNestAssistant/.coord/simshape/codex_r2.log 2>&1
- Khanh quyết 3/11: chữ forward từ NGƯỜI tới trước album forward từ người (1–13 giây) → hỏi ghép như kênh ("Bài 1 / Căn mới", 1 chạm). Lượt riêng sau SIMSHAPE (tên đề xuất TEXTFIRST), Sonnet viết test trước. Hiện tại: tách 2 nháp, không mất ảnh.
- Ghi chú Sonnet: Q37 thực tế là album trước, chữ 13 giây sau (commit 88fd56c ghi ngược). fwdfix:234 (chữ rồi 1 ảnh lẻ 6s không ghép) không mâu thuẫn Q37.
- ~19:00: Khanh đổi hạn mức Codex. SIMSHAPE Codex chạy lại (log .coord/simshape/codex_r2.log). TEXTFIRST: Sonnet viết test ở cây D:\TrueNest\TrueNestTF (tests/acceptance/textfirst).
- DB thử CONCUR ĐÃ CÓ: D:/TrueNest/test_dbs/seed_rid.db (SEEDDB 3/11 00:15, 291 căn AI đọc, 0 lỗi AI, $2,35). Script scripts/dev/seed_test_db.py + notes CHƯA commit, nằm ở cây TrueNestSEED → commit riêng sau SIMSHAPE. Kế: đo CONCUR trên DB này lúc máy rảnh (công cụ .coord/multibroker/mb_harness.py).
- ~20:30: Đang chạy 3 Codex: SIMSHAPE (TrueNestSIM, log .coord/simshape/codex_r2.log), TEXTFIRST (TrueNestTF, .coord/textfirst/codex_r1.log; Khanh quyết thêm: album của NGƯỜI KHÁC → tách thẳng không hỏi), CONCUR (TrueNestCC, .coord/concur/codex_r1.log, test 14 ca 8 đỏ).
- CONCUR nền v4 (main, tuần tự, CPU 73%): T1 p95 20 người 23/45 s (AI tắt/bật), 50 người 52/82 s. Nguyên nhân đứng (Sonnet, .coord/concur/table_v5.txt): SQLite 65–74% thời gian đứng, connect mới mỗi lần 5 ms; regex 7–12%.
- Thứ tự merge dự kiến: SIMSHAPE → TEXTFIRST → CONCUR (rebase nếu cần); mỗi cái cổng run_gate.sh rồi deploy. Sau đó commit seed_test_db.py từ TrueNestSEED.
- ~21:40: TEXTFIRST + CONCUR Codex bị ngắt giữa chừng (hết hạn mức, đặt lại 23:46). Code dở còn trong cây (TF: db/paste_drafts.py, feat_intake.py; CC: bot.py, db/core.py, db/send_queue.py, locations.py, concurrency.py). Chạy tiếp (không cùng giây):
  cd /d/TrueNest/TrueNestTF && codex exec -s workspace-write --skip-git-repo-check - < /d/TrueNest/TrueNestAssistant/.coord/textfirst/prompt_resume.md > /d/TrueNest/TrueNestAssistant/.coord/textfirst/codex_r2.log 2>&1
  cd /d/TrueNest/TrueNestCC && codex exec -s workspace-write --skip-git-repo-check - < /d/TrueNest/TrueNestAssistant/.coord/concur/prompt_resume.md > /d/TrueNest/TrueNestAssistant/.coord/concur/codex_r2.log 2>&1
- SIMSHAPE: Codex xong (16/16, sim 154/154), cổng run_gate.sh đang chạy → .coord/simshape/gate.log.
- 20:58: SIMSHAPE 1cb373a vào main (rebase lên CTPOLISH 6db771f của luồng khách) + deploy; Prod = main, 1 bot + 1 webapp, /v2/ 200. Cổng: 9.710 đạt / 4 đỏ — 2 cũ + decide25 test_early_morning_viewing_reminder (đỏ cả trên main, phụ thuộc giờ chạy) + test_flows send_track_schedule (xanh khi chạy riêng, chập chờn). Sim 154/154.
- TF và CC tách từ 2b8a6c3 → rebase lên main trước cổng.
- 4/11 ~02:05 Calgary: SEEDDB 2498278 + FLAKY 64c7581 (2 test nhắc lịch: fixture neo created_at 31/10; test_send_parity gc.collect) vào main + deploy; Prod = 64c7581. Danh sách thử Telegram: .coord/trial/broker-trial-2026-11-04.md (đã gửi Khanh). TEXTFIRST + CONCUR Codex vẫn chạy (r2).
- 4/11 ~03:15: Khanh quyết: Claude tự thử Telegram thật bằng TÀI KHOẢN THỬ RIÊNG qua Telethon (bí mật ở D:\TrueNest\secrets\, ngoài repo). Codex TGTRIAL viết scripts/dev/tgtrial/{login.py,run_trial.py,README.md} ở cây TrueNestTGT. Khanh: lấy api_id/hash ở my.telegram.org bằng tài khoản thử, điền tg_trial.env, chạy login.py một lần. TEXTFIRST cổng đang chạy (.coord/textfirst/gate.log); hoãn deploy nếu Khanh đang thử tay.
- 03:46: TEXTFIRST 56d1b51 vào main + deploy (cổng 9.751/1 đỏ cũ, sim 154/154). Thử Telegram thật đang chạy: .coord/tgtrial/run1/ (tài khoản thử Kevin, onboarding đã qua bằng tay). Script thử ở cây TrueNestTGT (chưa commit).
- 03:50: CONCUR Codex hết hạn mức lần 2 (mở 04:47). Diff db/core.py đang phình vì mẹo hard-link cho Windows test → prompt_r3 bắt đơn giản hoá (close_cached_connections ở conftest). Lịch tự chạy 04:48.

## Cập nhật 04/11 ~04:05 Calgary
- TEXTFIRST đạt trên Telegram thật (bài mới Lê Quang Đạo, Kevin): hỏi Bài 1/Căn mới → Bài 1 → DB tg:02173475e1a3, 4 ảnh, 7.500.000 (đã xác minh). Tin này + nháp thử của Kevin cần dọn sau (sao lưu trước).
- Lỗi máy thật a–f (xem báo cáo trong phiên): Khanh chọn một lượt TRIALFIX. Cây D:/TrueNest/TrueNestTRF (56d1b51). Sonnet đang truy nguyên nhân + viết test b,c,d,e,f → .coord/trialfix/rootcause.md, tests/acceptance/trialfix/. Lỗi a (địa chỉ, locations.py) làm sau CONCUR.
- CONCUR r3: nền bnq41aztg chạy Codex 04:48 trong TrueNestCC → .coord/concur/codex_r3.log.
- TGTRIAL script (TrueNestTGT) chưa commit; cần sửa newest_summary_id, chuỗi kỳ vọng, dọn trạng thái giữa kịch bản.

## Cập nhật 04/11 ~05:50 Calgary
- Thử Telegram lần 2 xong: .coord/tgtrial/run2/report.md. N5 (tunnel) bác — kiểm lại host phân giải, /v2/ 200.
- TRIALFIX gộp một vòng (Khanh: thử hết rồi sửa một lần): b,c,c2,d,f1,N1–N4,N6,thẻ thiếu dòng ngày trống,L1,ảnh đơn hỏi khi ≥2 căn, REPLYLOG. Sonnet đang viết tests/acceptance/trialfix/test_trialfix2.py trong TrueNestTRF. Rồi một đề bài Codex. Codex r1 TRIALFIX chưa chạy (hết hạn mức lúc giao).
- REPLYAI: holdout 90 câu .coord/replyai/holdout.jsonl (sta02 chỉnh 12-01); đề bài đo .coord/replyai/prompt_measure.md, giao sau TRIALFIX. Quyết định trong memory project-replyai-decision-04-11.
- CONCUR r3 Codex vẫn chạy (05:43).

## Cập nhật 04/11 ~06:45 Calgary
- Bỏ giữ chỗ tệp của CONCUR (diff thật nhỏ: locations.py 9 dòng, send_queue 3, bot.py 0). Lượt khác làm trên main; CONCUR rebase sau.
- CONCUR r3: T1 chưa đạt, AI bật tệ hơn trước (6/20, 18/50) dù stall ~0 → Sonnet phân tích chỉ đọc → .coord/concur/t1_regression.md. KHÔNG commit CONCUR tới khi rõ.
- TRIALFIX r2 Codex (TrueNestTRF) đang chạy. ADDRFIX: Sonnet viết test trong D:/TrueNest/TrueNestADR. REPLYAI đo: Codex trong D:/TrueNest/TrueNestRAI → .coord/replyai/results.
- Main đã lên 0e20c18 (luồng khách S9).

## Cập nhật 04/11 07:25 Calgary — Codex hết hạn mức (mở lại 09:48)
- Cả 4 Codex dừng giữa chừng; cây giữ việc dở: TRF 17 tệp, ADR 8, CC 20, RAI 1 (đã có scripts/dev/replyai/ baseline_rules.py…, chưa chạy holdout).
- Đã hẹn nền: 09:49 TRIALFIX (prompt_resume) → 09:50 ADDRFIX (prompt_resume) → 09:51 CONCUR r4 (prompt_r4: xong kiểm r3 + bộ đo v2 + A/B) → 09:52 REPLYAI (prompt_resume).
- ADDRFIX quyết B (Ngũ Hành Sơn (Mỹ An)), test 12 đỏ/5 xanh. CONCUR: cổng mới T_ack p95<2s, T2_net p95<5s, A/B xen kẽ.

## 08:55 04/11 — REPLYAI đo xong (run-20261104T154859Z.json)
- Sửa script đo: Haiku 5.5 mặc định suy nghĩ, ăn hết 120 token → thêm thinking disabled + MAX_TOKENS 400 (TrueNestRAI, chưa commit). Cần ANTHROPIC_WORKSPACE_ID (anthropic_workspace.txt) + PYTHONIOENCODING=utf-8 (score.py ghi JSON SAU khi in bảng; lỗi in = mất kết quả).
- Luật toàn bộ: intent 78.9%, fields 69.2%, lỗi nặng 0. Uncertain 64.4% (holdout lệch về ca khó).
- AI trên 58 ca uncertain ×3: intent 86.2–89.7%, fields 91.3–94.2%, lỗi nặng 3 (cùng 1 ca mỗi lượt: con02/03/05 trả "correct" thay "conflict" → sẽ ghi đè không hỏi). Lai: intent 87.8–90.0%, fields 79.0–80.4%.
- Chi phí thật $0.00142/lần gọi, p50 1.1s p95 1.9s, 0 lỗi API, tổng lần đo $0.25.
- Đề xuất: chốt cứng bằng code — trường đã có giá trị khác thì luôn hỏi lại, bất kể AI nói gì → lỗi nặng 0 theo thiết kế. Chờ Khanh quyết bật hay không.

## 09:15 04/11 — ADDRFIX đã commit 0e70843 + deploy (1 bot + 1 renter bot + 1 webapp từ TrueNestProd @0e70843, /v2/ 200)
- Cổng: 6 đỏ đều đỏ cả trên main 0e20c18 (S9 luồng khách: renter_debrief.py:193 và pages-debrief.js dùng "bạn" → kiểm đại từ + test_bottom_bar). 88 lỗi = thiếu tests/fwdfix/sim/corpus.json (chưa track) trong worktree. Báo phiên khách thuê sửa S9.
- REPLYAI: Khanh duyệt "Làm, kèm chốt hỏi lại". Chờ Codex (hạn mức tới 8/11 20:45), sau TRIALFIX.
- Còn chờ Codex: TRIALFIX 2/51 đỏ (N4), CONCUR r4, REPLYAI. Thay đổi script đo TrueNestRAI chưa commit.

## 09:30 04/11 — Khanh đăng nhập Codex khác; giao lại
- TRIALFIX r4 (prompt .coord/trialfix/prompt_r4.md, log codex_r4.log, báo cáo codex_r4_report.md) trong TrueNestTRF.
- CONCUR r4b (prompt_r4.md, log codex_r4b.log, báo cáo codex_r4b_report.md) trong TrueNestCC.
- REPLYAI: chưa có đặc tả + test chấp nhận (vòng 0, Opus viết) — làm sau khi TRIALFIX xanh vì cùng đụng feat_intake.

## 19:30 04/11 Calgary
- TGTRIAL d2201bd lên main + deploy (Prod d2201bd, 1 bot + 1 renter bot + 1 webapp, /v2/ 200).
- Dọn dữ liệu thử Kevin 9119079238: sao lưu backups/broker_bot.pre-trialclean-20261104-192942.db (integrity ok); xoá 16 tg_listings + 26 tg_events + 4 album links + 29 summary card links + 2 paste_drafts + spam_strikes/events + rate_limit_albums. GIỮ tg:9bfa8e4636f0 (viewing + shortlist của luồng khách thuê) và brokers/clients/viewings.
- Agent Opus đang viết .coord/replyai/spec.md + acceptance/test_replyai_accept.py.
- Khanh 4/11: "cần bot broker chạy trơn tru sớm nhất" → ưu tiên: TRIALFIX commit → CONCUR → vá bot.py (deferred.md trong TrueNestTRF/.coord/trialfix) → chạy lại thử Telegram run3 → REPLYAI.
- Khanh 4/11: thử 50 bài RID thật (chữ + ảnh R2) qua Telegram bằng Kevin, chạy ngay sau TRIALFIX deploy, giãn nhịp tránh chặn spam, thử xong sao lưu rồi xoá. Chuẩn bị: Codex viết scripts/dev/tgtrial/rid_pick.py trong TrueNestTGT (.coord/tgtrial/rid50/); Sonnet dò đường báo khớp ra người thật (chặn nếu có trước khi chạy).

## 4/11 cuối ngày — PHOTOINV (Khanh quyết)
- Chép bù 41 ảnh/6 căn xong (scripts/backfill_photos.py, sao lưu trước). /media trả 200.
- Khanh chọn: tải+băm+lưu ngay khi nhận ảnh (cả nháp) + máy chủ webapp hiện tạm ảnh Telegram theo file_id (kiểm sở hữu, token không ra trình duyệt). Gộp A3 SALEFIX của luồng khách — báo phiên khách đừng code A3 riêng.
- Lượt Codex PHOTOINV ngay sau TRIALFIX commit. Memory: project-photoinv-decision-04-11.
- Đang chạy lúc ghi: TRIALFIX r4 (R26 chạy bộ đầy đủ, 66/68 + 31/31 + 16/16), CONCUR r4b (pregate ~50 phút), rid_pick (cases.jsonl đã có).
- 4/11 tối: Khanh hỏi TrueNest khả thi không. Trả lời: chưa có môi giới thật (DB 5 MG/20 căn, đều thử); Nhà Tốt ĐN 732 tài khoản, 18% (~132) ≥5 căn → trần ~19,7tr/tháng ở 149k. Đề xuất thử 10 MG thật (≥3/10 còn ≥5 căn/tuần tuần 2, ≥1 trả tiền). Khanh chọn: "Chưa, làm bot trơn trước" → giữ thứ tự TRIALFIX → PHOTOINV → REPLYAI → thử 50 bài RID, rồi mời MG.
- REPLYAI Khanh quyết: Q2 vẫn hỏi Đổi/Giữ; Q3 giữ nhật ký đã che SĐT; Q4 bỏ AI khi luật chắc. Q1 trần: Khanh hỏi nguồn số → đã giải thích 30/1.500 là đoán, đề xuất tạm dùng rồi đếm lại sau 1 tuần (chưa trả lời rõ, coi như tạm dùng).
- rid_pick xong: .coord/tgtrial/rid50/cases.jsonl 50 ca, chưa commit (cây TrueNestTGT).
- Khanh 4/11: "phải hoàn thiện bot, đưa MG mà bot lỗi thì không ai quay lại". Mức đủ trơn đề xuất (chấm trên 50 bài RID Telegram thật): 50/50 không mất ảnh/giá/chữ, không ghép nhầm; ≥45/50 đúng giá+PN+khu không sửa tay; ảnh hiện mini app ≤1 phút kể cả nháp; mọi tin trả lời ≤5 giây, 0 lỗi văng. Đạt → mời MG.
- Khanh 4/11 chốt: mức đọc đúng là 50/50 (không phải 45/50). Bài mơ hồ (nhiều giá, giá đêm) bot hỏi lại đúng câu = tính đúng. Chạy 3 lần vì AI không tất định.
- DUPUPDATE (Khanh quyết 4/11, memory project-dupupdate-decision-04-11): nút Cập nhật căn cũ thật; vào mốc đủ trơn. Thứ tự: TRIALFIX → PHOTOINV → DUPUPDATE (cần mã băm sớm) → REPLYAI → 50 bài.
- 4/11 ~22h Calgary: Codex HẾT HẠN MỨC (tới 23:13) giữa CONCUR r4b (chưa báo cáo, cây TrueNestCC dở: sửa _CachedConnection trong db). TRIALFIX r5 xong: bộ bắt buộc xanh, intake2 31 trượt đang Sonnet so base. Chờ Khanh đăng nhập Codex khác.
- Khanh 5/11: CONCUR chạy SAU TRIALFIX: rebase TrueNestCC lên main mới (cùng sửa bot.py), bộ đầy đủ 1 lần qua pregate (R26 bỏ cho lượt này), đo tốc độ lúc máy rảnh, đo lại thời gian vòng. Lý do: r4b chạy pregate ≥2 lần + R26 ~10k test, tranh CPU với TRIALFIX, rồi hết hạn mức chưa có kết quả.
- 5/11 VÌ SAO KIỂM LÂU (đo): 1 test ~0,6–0,8s (intake2 1287 test 12m50s; thời gian ở I/O tệp + sqlite, không phải sleep, chưa chỉ ra dòng); ~10k test liên quan khi sửa tệp lõi → ~100 phút tuần tự; Codex chạy R26 một pytest tuần tự dù máy 16 luồng + có xdist 3.8; pregate 8 luồng mỗi tệp một tiến trình (~3–4s khởi động) + chạy lại base; R26 trùng pregate; hai Codex tranh I/O. VIỆC: khi máy rảnh Sonnet đo -n 12 vs tuần tự + chỉ ra I/O mỗi test; ngưỡng bộ đầy đủ <15 phút.
- 5/11 DUPUPDATE vòng 0 xong: spec .coord/dupupdate/spec.md (mục 9 = quyết định Q1–Q6), test cây TrueNestDUP tests/acceptance/dupupdate/test_dupupdate.py (15 đỏ/3 xanh, lượt bot) + test_dupupdate_web.py (DUPUPDATE_WEB=1, lượt web sau). Sau PHOTOINV.

## 5/11 03:45 Calgary — TRIALFIX XONG
- TRIALFIX e057afb lên main + deploy 03:43 (Prod = e057afb, bot sạch). Kiểm: trialfix 70/70; sau rebase 1575 passed (trialfix, intake2, replyjoin, pnp, regen, flows, addrfix, salefix). Bộ đầy đủ -n 12 hai cây đều đỏ cùng 7 tệp; chạy riêng 161/161 cả hai → do máy quá tải, 0 trượt mới.
- Bài học đo: chạy bộ đầy đủ -n 12 khi máy đang có việc khác thì err1_clean/multi_gate_r7/... đỏ giả. Đừng chạy hai bộ lớn cùng lúc.
- PHOTOINV-2: Codex dở ở TrueNestPHI (đã sửa photos.py, renter_offers.py, start-all.ps1, webapp/api_renter.py, webapp/server.py, scripts/push_photos_r2.py mới), hết hạn mức 03:1x, không có báo cáo. Hẹn chạy tiếp 04:15 bằng prompt_p2_cont.md.
- Kế: PHOTOINV-2 xong → commit → PHOTOINV-1 (trùng photos.py/api.py/server.py với P2 nên tuần tự) → CONCUR rebase (TrueNestCC) → DUPUPDATE bot → REPLYAI → RID50.

## 5/11 04:45 Calgary — PHOTOINV-2 XONG
- f8cceb4 PHOTOINV-2 lên main + deploy 04:40 (R2_PHOTOS_ENABLED=1). Đẩy ảnh cũ: 70/70 lên R2, DB 0 ảnh /media còn lại, 5/5 URL mẫu trả 200. Sao lưu: broker_bot.db.bak-20261105-044041.
- Test PHOTOINV-1 không đưa lên main (đỏ); bản lưu ở .coord/photoinv/p1_tests, đã chép lại vào TrueNestPHI.
- PHOTOINV-1: Codex chạy ở TrueNestPHI (prompt_p1.md, log codex_p1.log, báo cáo codex_p1_report.md). Lúc giao: 12 đỏ / 15 xanh.
- Chưa làm: xoá object broker/_probe/ trên R2 (việc nhỏ, khi rảnh).

## 5/11 05:50 Calgary — PHOTOINV-1 XONG
- fe5b758 PHOTOINV-1 lên main + deploy 05:49 (Prod = fe5b758, log 0 traceback). photoinv 27/27; R26 243 tệp: 3 trượt chạy riêng xanh (máy tải), 13 lỗi nạp do thiếu corpus.json untracked → chép vào cây rồi chạy lại 1672/1672.
- Luôn chép .coord/fwdfix/sim/corpus.json vào cây Codex mới trước R26.
- CONCUR r5 đang chạy ở TrueNestCC (codex_r5.log). Cây đã chép tệp main f8cceb4 vào nhưng HEAD git vẫn 2b8a6c3 (metadata chỉ đọc trong sandbox) → lúc commit: `git reset f8cceb4` (mixed) rồi kiểm diff chỉ còn 12 tệp CONCUR, rồi rebase lên main.
- Kế sau CONCUR: DUPUPDATE bot (tests ở TrueNestDUP) → REPLYAI → RID50.

## 5/11 06:20 — TGTRIAL lần 1 sau PHOTOINV (log scripts/dev/tgtrial/logs/tgtrial-20261105-060328.jsonl)
- LỖI THẬT 1 (crash): feat_intake.py:4072 (+3458?) reply_text + _quote_kwargs → ValueError allow_sending_without_reply vs reply_parameters (lỗi TRIALFIX). Sonnet viết test đỏ tests/acceptance/trialfix/test_trialfix_quote.py → giao Codex sửa.
- LỖI THẬT 2: chậm 22–31 s nhiều loại tin (AI chỉ 2–5 s). Sonnet đang đo (có thể do script đo, chưa biết).
- Nghi lỗi, chưa xử lý: (a) ca 7 trả lời tin "Em đã giữ bài" bằng "trống 15/12" → "chưa đủ dấu hiệu BĐS"; (b) ca 4 "An Thượng 4" thành "An Thượng"; (c) "lưu nháp rồi nhé. Còn thiếu chút thông tin:" không liệt kê gì; (d) nháp chờ ảnh chồng lên (bỏ bài cũ vì >5).
- Kỳ vọng script lỗi thời (không phải lỗi bot): ca 6 nút đổi thành "Vẫn tạo tin mới/Gộp"; ca 1 "2 PN" bot ghi "2PN"; TEXTFIRST dùng bài trùng ca 3 nên ra hỏi trùng trước.

## 5/11 07:00 — đo lại độ trễ bằng message.date (Telethon, chỉ đọc)
- Bot thật: dup/nhu cầu/nút 1–2 s; forward album+chữ 5–6 s; trả lời thẻ 4–6 s; bài dán rồi ảnh → thẻ 12–14 s (gom 5 s + nghỉ 1–1,5 s feat_intake.py:1646 + AI 2,5–4,7 s). Script tgtrial tự chờ ~18 s giữa các bước → latency_ms sai; sửa script: ghi message.date, sent_at sau call().
- "Còn thiếu chút thông tin:" + tin "Căn còn thiếu" tới ~1 s sau khi bấm Lưu → không phải lỗi (hai tin).
- Khanh quyết 5/11 ~07:00: (1) ảnh: BÁO NGAY ≤2 s "đã nhận ảnh, em đang đọc tin…", giữ cửa sổ gom 5 s, bỏ nghỉ 1–1,5 s; (2) REPLYAI làm ngay sau lượt sửa lỗi, trước DUPUPDATE.
- Codex hết hạn mức tới 10:21 Calgary (tài khoản mới). QUOTEFIX đã sửa trong TrueNestQF (feat_intake.py, quote test 3/3), em chạy bộ liên quan. CONCUR r5: chưa có số đo (_mb_gate_v5 trống), cây có diff CONCUR trên tệp main f8cceb4, HEAD git 2b8a6c3.
- Lượt kế (Codex sau 10:21): PHOTOACK (báo ngay + bỏ nghỉ) — cần Sonnet viết test trước; REPLYAI; sửa script tgtrial; nghi lỗi ca 7 (trả lời tin "đã giữ bài" bị coi là không phải BĐS), ca 4 An Thượng 4.

## 5/11 10:05 Calgary
- PHOTOACK vòng 2 commit 3787661 (main=prod, đã start-all). Thử máy thật 09:59: câu báo +2s đạt.
- LỖI THẬT MỚI (NETFAIL, có từ trước): send_chat_action ở _process_buffer (feat_intake.py:1658) TimedOut mạng → task _flush_after chết, giỏ đã pop → bài mất im lặng. Cũng: PHOTOACK gửi 2 câu cho ảnh lẻ + album cùng đợt. Sonnet đang viết test .coord/netfail/tests (N1–N4); sau đó Codex sửa trong TrueNestQF (đang = main).
- REPLYAI vòng 2 đang chạy trong RA2 (paste:fix phải ghi thẳng như main; Codex vòng 1 nhầm 3 test là mâu thuẫn Q2). Khi xong: rebase lên 3787661 (cả hai sửa feat_intake.py), chạy bộ liên quan, commit, deploy.
- 52 test đỏ cả main lẫn nhánh do DB C:\tmp\e2e_run — chưa ai kiểm nguyên nhân.

## 5/11 ~10:30 Calgary — Codex HẾT HẠN MỨC (đặt lại 1:46 PM)
- NETFAIL: Codex dừng giữa chừng trong TrueNestQF (diff dở: feat_intake.py +25, db/paste_drafts.py +11, test đã chép tests/acceptance/netfail). Chạy lại cùng .coord/netfail/prompt.md + câu "diff dở còn trong cây, tiếp tục".
- REPLYAI vòng 2: dừng giữa chừng trong TrueNestRA2. Chạy lại .coord/replyai/prompt_fix_r2.md + "tiếp tục".
- Không giao 2 lượt cùng giây.

## 5/11 ~11:15 Calgary
- NETFAIL commit 0d4d511 (rebase lên S8 7c1f014 của phiên khách thuê), deploy xong. Ngoài sandbox: 2043 pass, 2 đỏ (fwdfix_r5:225 sẵn; pronoun photo_wait = lỗi do PHOTOACK).
- Sandbox Codex làm test dùng C:\tmp đỏ giả (textfirst/trialfix2/simshape) — luôn chạy lại ngoài sandbox.
- PHOTOFIRST (ảnh gửi trước chữ phải có câu chờ chữ, không PHOTOACK) Codex đang chạy trong QF, .coord/photofirst/.
- REPLYAI vòng 2 vẫn chạy trong RA2; khi xong phải rebase lên main mới (0d4d511+), feat_intake.py trùng.
- Rủi ro NETFAIL để ngỏ: thử lại khi TimedOut sau khi Telegram đã nhận → 2 thẻ; lỗi sau khi thẻ đã gửi → câu "chưa xử lý được" sai.

## 5/11 ~18:30 Calgary — Khanh: điều phối tự sửa code tới reset tuần (~21:00 Calgary), sau đó giao Codex lại
- Đã lên main = prod: c84da1b REPLYAI, 4190cfd STREETNUM (An Thượng 4), 1f5e3dc TGTRIAL (script đo theo message.date, bảng đạt/không), eaba40a PHOTOFIRST.
- Bài nháp "dồn quá 5": không phải lỗi (đúng 5, trần chạy đúng — Sonnet đọc DB).
- Đang chạy: tgtrial --all trên Telegram thật (log scripts/dev/tgtrial/logs/ mới nhất).
- Kế: DUPUPDATE (test ở TrueNestDUP); CONCUR đo khi máy rảnh; RID50.
- Rủi ro NETFAIL để ngỏ: thử lại sau TimedOut có thể ra 2 thẻ; câu "chưa xử lý được" sau khi thẻ đã gửi.

## 5/11 18:54 Calgary — LATEPHOTO-1 + PRICESTREET commit ee28d67, đã deploy (2 bot + 1 webapp, TrueNestProd = ee28d67)
- db/paste_drafts.py: route_photo "ask" trả bài mới nhất trước; photo_choice_targets(rows) thêm "dán HH:MM" (rồi HH:MM:SS) khi nhãn trùng; summary_photo_targets dùng chung.
- feat_intake.py: 2 chỗ hỏi (album, ảnh đơn) dùng photo_choice_targets; PHOTO_CHOICE_MARK + is_photo_choice_question + photo_choice_nudge.
- bot.py on_text: chữ trả lời (reply) câu "muốn ghép ảnh này vào" → nhắc bấm nút, ảnh vẫn giữ.
- parser.py _stable_catalog_street: số đi liền đơn vị (12tr, 5tr5, 7 triệu, 70m2, 2 căn, 3 tầng) không còn là số đường; "An Thượng" không số không còn khớp đường "Thưởng". Lý do: cùng STREETNUM 4190cfd thì AI nhận nhầm "An Thượng 12" từ giá.
- Test: tests/acceptance/latephoto (5), tests/test_parser_price_street_number.py (11, 6 đỏ trước).
- Còn mở (chưa ai kiểm sâu): "12tr/tháng An Thượng" → phường "Thăng An" (guess_area khớp "tháng An"). Lỗi riêng, chưa sửa.
- Còn cho Codex sau mốc đặt lại: tự ghép bài giữ mới nhất ≤10 phút + nút "Không phải bài này".

## 5/11 ~20:00 Calgary — BÀN GIAO (Claude tự sửa xong, từ giờ giao Codex lại)
Main = prod = ee28d67 (LATEPHOTO-1 + PRICESTREET, đã deploy).
CHƯA COMMIT trong cây chính TrueNestAssistant (test viết trước, đỏ trước / xanh sau, đã đo):
- AREAACCENT: locations.py `_letter_shape`, `_accents_contradict` + chặn trong vòng ward hits của guess_area.
  "tháng An" không còn = xã Thăng An; dấu thanh vẫn bỏ qua (Hoà=Hòa); bài không dấu vẫn khớp.
  Đo 9711 tin RID: 5 tin đổi, cả 5 trước đây sai. Test tests/test_area_accent_shape.py (2 đỏ trước, 9/9 sau).
- LATEPHOTO-2: db/paste_drafts.py LATE_PHOTO_AUTO_WINDOW=600, route_photo kind "attach_recent";
  feat_intake.py _attach_recent_photos (thông báo + nút "Không phải bài này" paste:notthis:<listing_id>),
  _undo_recent_attach (chỉ khi tin còn draft: discard_unsubmitted_draft, xoá thẻ, khôi phục bài giữ, giữ ảnh, hỏi lại các bài khác + Căn mới);
  db/__init__.py xuất discard_unsubmitted_draft. Test tests/acceptance/latephoto 10/10 (4 đỏ trước).
- Hai lượt chạy nền chưa kịp xong khi bàn giao → PHẢI chạy lại trước khi commit (không đặt LISTING_AI=0: guessask/netfail/photoack/anthropic_workspace đỏ giả khi tắt AI):
  python -m pytest -q -p no:cacheprovider $(grep -rlE "locations|guess_area|find_ward|parse_listing|import parser|listing_parser" tests --include=test_*.py)
  A=tests/acceptance; python -m pytest -q -p no:cacheprovider $A/err1_clean $A/fwdalbum $A/fwdfix $A/fwdsplit $A/intake2 $A/intake2gap $A/intake3 $A/latephoto $A/netfail $A/paste_no_photo $A/photoack $A/pronoun $A/textfirst $A/trialfix $A/dataloss tests/test_flows.py
  Đỏ chấp nhận: chỉ fwdfix_r5:225 (đỏ trên main). Đỏ mới ở ca chờ "hỏi chọn bài" trong ≤10 phút = do luật tự ghép mới → sửa test theo ý (như test_pnp_gate_r2), ghi vào commit.
- Commit tệp tường minh: locations.py db/paste_drafts.py db/__init__.py feat_intake.py tests/test_area_accent_shape.py tests/acceptance/latephoto/test_latephoto.py; rồi .\start-all.ps1, kiểm TrueNestProd = commit mới.
KẾ TIẾP (Codex): DUPUPDATE — đề bài sẵn .coord/dupupdate/codex_prompt.md (cây TrueNestDUP, reset về main trước; 20 test, 17 đỏ).
Sau đó: RID50 thử Telegram thật 3 lần (scripts/dev/tgtrial), CONCUR benchmark lúc máy rảnh, việc nhỏ (R2 broker/_probe/, TrueNestRAI reply_ai.py, replyai spec mục 8 = 47).
- 20:40 Calgary: bộ nhận tin sau LATEPHOTO-2 đã chạy xong: 2347 qua, 10 đỏ (danh sách .coord/latephoto2_red.txt).
  Ngoài fwdfix_r5:225, các ca đỏ (pnp_gate_r1/r2, pnp_r4, trialfix2 n3/quote12a...) đều là ca gửi ảnh trong vòng 10 phút
  sau bài giữ mới nhất và đang chờ bot hỏi chọn bài; luật mới thì tự ghép. Sửa: lùi đồng hồ > 10 phút trước khi gửi ảnh
  (giữ ý "hỏi chọn bài"), KHÔNG đổi luật. Chạy lại các ca đó cho xanh rồi mới commit.
- 20:55 Calgary: bộ có dùng phần dò địa danh/bộ đọc tin (chạy cùng lúc với bộ nhận tin, cây đã có cả AREAACCENT lẫn LATEPHOTO-2): 2399 qua, 36 đỏ; lệnh chạy chỉ giữ 15 dòng cuối nên .coord/areaaccent_red.txt chỉ có 14/36 tên (đều uipolish5, test giao diện trình duyệt). CHƯA PHÂN LOẠI, phải chạy lại để lấy đủ danh sách.
  Trước khi commit: chạy các tệp đó trên TrueNestQF (= main) để tách đỏ sẵn có / đỏ do môi trường (UI trình duyệt, 2 bộ pytest chạy song song) / đỏ do AREAACCENT hay LATEPHOTO-2.

## 5/11 22:20 Calgary — phiên điều phối mới
- 44642a9 LATEPHOTO-2 + AREAACCENT commit + deploy (Prod = 44642a9, có cả REDESIGN R1). Bộ địa danh 2425 qua; bộ nhận tin 2266 qua; đỏ còn lại đều đỏ sẵn trên main (fwdfix_r5 N2; err1_clean mutation pages-listings.js:27 từ REDESIGN c117020). 9 test "hỏi chọn bài" lùi đồng hồ (Sonnet), golden multicity1 7 mục cập nhật sau soát từng bài.
- Khe: guess_client_area vẫn đọc "Trạm hải văn" = Hải Vân (luật dấu chữ chỉ trong guess_area).
- DUPUPDATE: Codex chạy từ 22:00 trong TrueNestDUP (nền = c117020 + patch LATEPHOTO-2, giống hệt 44642a9). Ghi chú giao: .coord/dupupdate/codex_launch_note.md.
- RID50: ảnh tải lại được 237/238 (.coord/tgtrial/rid50/photos), cases_masked.jsonl (37 SĐT thay số giả 0900xxxyyy). Công cụ chưa commit trong TrueNestTGT: cases_mode.py (+test), mask_phones.py, cleanup_trial.py (+test). Khanh quyết 5/11: số giả; ảnh lên R2 rồi xoá; sao lưu + xoá sau mỗi lượt; Kevin notify_match=off (đã tắt 22:18).
- Lượt 1 bắt đầu 22:18 (since trong rid50/run1_since.txt), log rid50/run1.jsonl + run1_stdout.txt. Xong: đọc tóm tắt, rồi cleanup_trial.py --since <since> --broker 9119079238 (chạy khô, rồi --apply). Xoá R2 chưa chạy thật lần nào.
- Lượt thử chỉ đo tốc độ + "trục trặc"; chấm đọc đúng 50/50 cần bảng đáp án (chưa có).

## 5/11 23:58 Calgary — trạng thái
- DUPUPDATE: Codex hết hạn mức (đặt lại 03:00 6/11 Calgary). TrueNestDUP 17 tệp sửa chưa commit (gốc c117020 + LATEPHOTO-2 áp tay = 44642a9). tests/acceptance/dupupdate xanh 20/2 skip. Pregate còn đỏ C2/C3 chưa phân loại (agent Sonnet không để lại kết quả). Việc kế: giao Codex tiếp tục DUPUPDATE trong TrueNestDUP, xử lý đỏ C2/C3, rồi commit tường minh -> main -> start-all -> kiểm Prod.
- INTAKERACE: test bù xong (6/11 ~00:10 Calgary): 35 test, 23 đỏ / 12 xanh trên main 77b9089, đỏ đều AssertionError, không treo (điều phối chạy lại xác nhận). Harness chờ ảo theo task nền, trần 120 s. Test ở tests/acceptance/intakerace (chưa track, cây chính). Sau DUPUPDATE lên main: chạy lại rồi giao Codex C0 theo .coord/intakerace/spec.md.
- Token: bộ soát báo ĐỐT PHÍ 58 tr/giờ -> không mở agent Claude mới tới khi Codex chạy lại.
- 6/11 01:08 Calgary: DUPUPDATE 2dcc068 commit + deploy (Prod = 2dcc068, bảng listing_duplicate_holds có). Main có thêm 25dc18b, faa6b05 của phiên khác (không đụng tệp DUPUPDATE). intakerace trên 2dcc068: 23 đỏ / 12 xanh. C0 giao Codex ở cây TrueNestRACE (đề .coord/intakerace/codex_c0_prompt.md). Opus đang viết .coord/intakerace/c1-spec.md + c1-gate.md (Khanh duyệt viết song song 6/11).
- 6/11 ~02:10: test chấp nhận C1a (28) + C1b (59) ở tests/acceptance/c1 (chưa track), đỏ đúng lý do; 13 câu hỏi cuối c1-spec.md. C1 gác lại sau đích hôm nay (C0 + 3 lượt RID50).
- 6/11 04:08 Calgary: C0 81ec111 commit + deploy (Prod=81ec111). Khanh quyết đích hôm nay: C0 + 3 lượt RID50 đạt chuẩn → mời MG thật; C1 sau. Code do Claude/Sonnet tới khi Khanh bảo đổi Codex. RID50 lượt 2 chạy 04:10 (run2_since.txt 1793963310, log run2.jsonl). Chấm: python D:\TrueNest\TrueNestTGT\scripts\dev\tgtrial\grade_run.py --log .coord\tgtrial\rid50\run2.jsonl --cases .coord\tgtrial\rid50\cases_masked.jsonl --db broker_bot.db --since 1793963310 --broker 9119079238 --out .coord\tgtrial\rid50\run2_grade.md. Sau đó cleanup_trial (cwd TrueNestAssistant), rồi run_trial --all (kịch bản bấm nút). Kevin notify_match=0, bật lại sau 3 lượt.

## 6/11 07:57 Calgary — ALBUMTEXT commit 409e968, đã deploy (Prod = 409e968)
- RID50 lượt 2 (bản 81ec111): 50/50, 0 trục trặc, 0 mất ảnh (trừ 1 bỏ theo thiết kế), 0 ghép nhầm; 7 ca album rồi chữ không có câu nhận ảnh, thẻ 11-14 s -> sửa ở 409e968 (báo nhận ảnh khi chữ tới lúc album gom; quyết định 2 s sau chữ).
- Chốt chặn treo tests/conftest.py: test > 180 s dừng cả bộ, vết ở %TEMP%/truenest_hang_dump.txt.
- Bộ test nhận tin nên chạy: test_flows + 30 thư mục acceptance với -n 8 (6 phút). Đỏ sẵn trước 409e968: fwdsplit a1/b (TestSameSenderRecentListing), fwdfix_r5 N2, trialfix2 f1 -> danh sách làm sau.
- Dọn lượt 2 xong; cleanup_trial.py trước đây KHÔNG xoá R2 (thiếu r2_account.txt ở TGT) -> đã sửa, đã xoá bù R2 lượt 1 (126) + lượt 2 (466).
- Nhãn: RID-67ed894dfa (villa 72tr/tháng) nhãn non_rental sai; RID-5e6ea958d3 chưa rõ thuê đêm hay tháng.
- Đang: run_trial --all (kịch bản bấm nút), mốc .coord/tgtrial/rid50/btn_since.txt. Kế: lượt 3 RID50, Khanh thử 10 phút, mời môi giới thật; bật lại notify_match Kevin sau 3 lượt.

## 06/11 18:10 Calgary — sau lượt RID50 lần 3
- Commit + deploy: 9dd44c1 FWDSPLIT, 9d3e246 DUPREMIND, b76511e KEEPNAME (câu giữ bài nêu tên + trích tin), 55b414b (công cụ ghi lỗi sqlite), 9bb1927 TEXTALBUM2S (chữ trước album sau: chờ 2 s sau album thay 5 s). Prod = 9bb1927.
- RID50 lần 3 (run3.jsonl ca 1–24 bản cũ, run3b.jsonl ca 25–50 bản 55b414b; chấm run3_grade.md / run3b_grade.md): 0 trục trặc, 0 mất ảnh, 0 ghép nhầm. Album trước chữ sau thẻ 6–9 s (lần 2: 11–14). Chữ trước album sau 11–13 s → đã sửa 9bb1927, CHƯA đo lại trên Telegram. Album có chú thích 9–11 s = Telegram giao chậm + AI ~3 s (route=new_post, không chờ thêm). Ack 3–4 s ở 4 ca: Telegram giao chậm / sai số giây.
- Lượt 3 dừng ở ca 25 vì OperationalError sqlite (chưa rõ tệp; giờ log ghi sqlite_msg). Đã dọn dữ liệu lượt 3 (backup _db_backups/tgtrial-20261106-180151.db, R2 464 xoá 0 lỗi).
- Nhãn bộ thử sai: 67ed894dfa + 5e6ea958d3 là villa cho thuê (bot đúng). Ca trùng không kiểm được trong chế độ cases (không bấm Lưu).
- guessask 4 bài đỏ khi chạy -n 8 song song với phiên khác, chạy riêng 13/13 xanh — chập chờn, để danh sách.
- Đang chạy: kịch bản bấm nút trên 9bb1927 → .coord/tgtrial/rid50/btn2.jsonl (since btn2_since.txt). Sau đó: chấm, dọn (cleanup_trial --since btn2_since --apply), rồi Khanh thử tay ~3 phút (forward nhóm thật + mini app), bật lại notify_match của Kevin, mời môi giới thật.

## 06/11 18:35 Calgary — lượt bấm nút trên 9bb1927 + DUPHELDALBUM
- Prod = 9165aaf (DUPHELDALBUM: forward lại căn cũ, chữ giữ hỏi trùng → album ≤60 s ghép vào bài đang giữ).
- Lượt bấm nút (btn2.jsonl): 0 trục trặc; 2,3,4,5,6,7 ĐẠT. Kịch bản 1 SAI do mong đợi cũ (căn thiếu trường → form mini app, nháp; đúng thiết kế feat_intake ~3529). DUPUPDATE SAI do kịch bản: forward lại y nguyên trong 10 phút = luật gửi lặp (recent_same_intake); cần bài D biến thể (đổi giá) hoặc chờ >10 phút. TEXTFIRST là lỗi thật → đã sửa 9165aaf, CHƯA thử lại trên Telegram.
- Dữ liệu lượt bấm nút đã dọn (backup _db_backups/tgtrial-20261106-182417.db).
- guessask/netfail n3 chập chờn khi -n 8, riêng 20/20 xanh.
- Việc kế: Khanh tự thử .coord/tgtrial/thu-may-3-phut.md; sửa mong đợi kịch bản 1 + DUPUPDATE trong run_trial.py (giao Sonnet); bật lại notify_match Kevin khi xong thử; mời môi giới thật.
