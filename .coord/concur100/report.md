# CONC100 - do bot chiu 100 moi gioi cung luc (main 1b63b5d, nhanh conc100)
Ket luan: **KHONG DAT o 100 nguoi** (p95 T_ack 9.3-13.5 s > 5 s; p95 T_done 19.7-24.6 s > 10 s). 10 va 50 nguoi dat T_ack; 10 dat ca hai; 50 sat nguong (T_done p95 7.3 / 9.1 s).
Cong cu: scripts/dev/concur_load.py (--all chay 10/50/100 x2, kiem CPU 10 s truoc moi luot). Du lieu tho: C:\tmp\conc100\out_*.json.
Duong di: bot.main() nguyen van -> app.update_queue -> PerUserUpdateProcessor -> handler that (feat_intake.on_photo, bot.on_text, bot.on_callback: cfm:save, menu:listings, menu:list, send2client:*). Khong goi thang db. Chi gia: tang mang Telegram (150 ms/loi goi), AI (stub ngu 1-2 s, tra None -> parser du phong), getFile/tai anh (anh 96x96 cuc bo + 150 ms), R2 tat, socket that bi chan (0 lan thu). DB rieng C:\tmp\conc100, seed 4 can + khach/nguoi.
Kich ban/nguoi: S1 forward album 3 anh+bai thieu gia (dich: the cfm), S2 tra loi "10 trieu" (dich: the cfm cap nhat; roi bam Luu), S3 Quan ly can -> danh sach, S4 chon 2 can -> ngon ngu vi -> Da gui. Bat dau ngau nhien trong 30 s dau, nghi 1-6 s giua buoc (seed co dinh); chay 46-93 s.
T_ack = tin dau toi nguoi do sau luc dua update dau cua buoc; T_done = tin dich cua buoc (tin dinh ky "Tong ket toi" loai khoi so do).

| n | lan | tai CPU 10s truoc | p50/p95 T_ack (s) | p50/p95 T_done (s) | mat tin | locked | sai thu tu |
|---|---|---|---|---|---|---|---|
| 10 | 1 | 82% may ban | 0.36/0.61 | 3.4/5.0 | 0 | 0 | 0 |
| 10 | 2 | 90% may ban | 0.36/0.73 | 3.4/4.8 | 0 | 0 | 0 |
| 50 | 1 | 45% may ban | 0.72/1.61 | 3.4/7.3 | 0 | 0 | 0 |
| 50 | 2 | 30% ranh (sat 30%) | 0.92/2.11 | 3.7/9.1 | 0 | 0 | 0 |
| 100 | 1 | 70% may ban | 4.3/13.3 | 11.5/24.6 | 0 | 0 | 0 |
| 100 | 2 | 39% may ban | 4.1/13.5 | 11.4/24.4 | 0 | 0 | 0 |
| 100 | 3 | 38% may ban | 3.2/10.1 | 10.3/19.8 | 0 | 0 | 0 |
| 100 | 4 | 22% ranh | 3.4/9.3 | 10.0/19.7 | 0 | 0 | 0 |
Luot 100 chay khi may ranh (lan 4, 22%) van truot, khac lan ban khong nhieu (9.3 vs 13.5) -> truot la do bot, khong phai do may ban. Mat tin 0, "database is locked" 0, 1300 update vao = 1300 xong, so tin gui khop so tin gan vao buoc (1225-1233). Co 3 lan "may ban" vi pytest -n 8 cua phien khac; chua co luot 10/50 nao chay lai khi ranh.
Tu kiem: 10 nguoi, the xac nhan ~3.4 s/5 s (cua so album 2 s + AI 1-2 s + mang) khop cong cu cu (cards 9.3-10.1 s o AI 3 s, cua so 5 s) - cung bac, khong lech xa. Han che: cong cu cu dung kich ban khac; AI stub tra None.
Top 5 cho ton (vong lap asyncio dung > 0.2 s; 30-39 s/ ~90 s o 100 nguoi, 0.5 s o 10 nguoi; lag vong lap p95 0.8-0.9 s):
 1. db/listings.py update_listing (7-9 s) 2. db/intake_events.py record_intake_event (1.6-2.9 s) 3. db/paste_drafts.py recent_same_intake (~2 s) 4. state_persistence.update_user_data (~1.7-2 s) 5. db/listings.py get_listing (1.5-2.3 s); tiep: notify.mark_notification_sent/queue_notification, summary_links.
 Co che: ham db dong bo (sqlite + commit) chay thang tren luong vong lap trong handler async. ~4720 commit/luot 100 nguoi, tong thoi gian commit 22-25 s (lan 3-4) ~ phan lon thoi gian vong lap dung -> hang doi cho: queue_wait p95 7-10 s, handler photo p95 3.4-4.7 s. Pool luong (IO_THREADS) khong giup vi cac loi goi db khong di qua to_thread. Chua thu sua (dung pham vi).
Chua xac minh: tren may that (dia/CPU khac) con so tuyet doi co the khac; cong thuc giam (chuyen db sang to_thread / gom commit) chua do.
