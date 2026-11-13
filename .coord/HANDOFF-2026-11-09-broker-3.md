# Bàn giao luồng môi giới — 09/11 ~07:30 Calgary

main = Prod = 201d064 (health ok). Hạn mức Claude ĐỐT PHÍ (dự kiến chạm ~12:09 Calgary 09/11, reset 12/11 21:00).

## Phiên này lên (mỗi lượt: test + soát dòng "-" + ff-merge + start-all + health)
- 3a86c17 PARSER4: phường (cả phường cũ đã sáp nhập trong old_unit_by_norm) không thành đường trừ khi có "đường"/"Đ."; tin ảnh lạc kiểu cũ gỡ nút + 1 dòng (dùng hàm FIXPACK). 13 test mới, đột biến 4/4 chết, golden không đổi.
- 764e388 REDFIX (chỉ tests): test_api_templates, matchfix_b2 (harness thiếu setTimeout), err1_clean (+2 ca DESCBTN/COPYLINK), bf2 (Mân Thái), MISSFIX thú cưng kiểu cũ (đột biến 2/3 đỏ, ca đối chứng xanh). 258 xanh.
- 210c18f UIROWFIX: "Ghi chú" chi tiết khách dùng .tn-sec (Khanh chọn popup). uirow + 5 nhóm liên quan 350 xanh.
- 201d064 mc1fix (chỉ tests): viewdone theo thẻ .tn-client-stats (CLIENTINFO); golden multicity1 RentInDanang chạy 242–258 s > hàng rào treo 180 s (tests/conftest.py _hang_guard, exit=True → pytest chết không in gì) → test tự đặt 1200 s. Golden vẫn khớp.
- Dọn: danh sách việc memory 29,8 KB → 1,8 KB (nguyên văn sang archive); gỡ 54 worktree, tar khớp số tệp, D:\TrueNest\_wt_backup_2026-11-09 (+ script wt_cleanup.py); nhánh archive/TrueNestCodex82, 83. Codex70 còn thư mục (khoá tệp).

## Bộ đầy đủ ee200ac (-n 12, 40 phút): 42 đỏ
Đỏ sẵn đã sửa ở trên. Chạy riêng từng bài: 20 bài xanh (lỗi do song song); đỏ thật thuộc luồng khách: compare_round4 vi/ru (đã xfail trên main), share_page_layout "Xem thêm" (phiên khách sửa ở SLANG f62459e). pron_inventory python_files: đỏ sẵn, chưa ai xem.
Bài học: bộ đầy đủ phải chạy -n (phiên trước chạy 1 tiến trình → ~5,5 giờ). Bài chậm > 180 s bị hàng rào treo giết im lặng.

## Sau mốc trên
- 52e0172 pronfix: pron_scan miễn webapp/share_text.py (chữ /s/ cho khách, RENTERUI1 6186e29). Prod.
- Dọn worktree vòng 2: +5 cây; 19 cây có broker Codex nhàn (`app-server-broker.mjs --cwd`) chưa tắt; P4/REDF/UIR/MC1 chờ qua 24 giờ rồi chạy lại wt_cleanup.py --apply.
- AMENEN đang code (Sonnet, cây TrueNestAMEN, nhánh amenen): bảng dịch tiện ích en/ko/zh/ru cố định cho tin Gửi khách (Khanh chọn popup 09/11), vi không đổi, bot = API. Đặc tả R1–R5, T1–T5 trong đề bài agent.

- 6e52580 AMENEN lên Prod (bảng highlight_i18n.py 37 mục). Dọn Codex: tắt 20 broker trơ, worktree 60 → 24 (cấm RUI/S9B/Prod). Còn TrueNestCount, TrueNestPARSEGOLD (không phải worktree) chờ Khanh.
- DESC_AI holdout-4 (.coord/rawdesc/holdout-4, ĐÃ DÙNG — không dùng lại để chấm): SĐT lọt 0/180 (điều phối quét lại độc lập). Đặc điểm (mọi đặc điểm mô tả, không tính PN/m²/giá): 53–55% cả 60 tin, 76–79% 36 tin không rỗng; 24/60 tin rỗng cả 3 lần do bộ lọc _CONTACT bỏ cả dòng có Zalo/contact (tin RID một dòng); bịa 2, sai mềm 5 tin (holdout-3 cho phép ≤2). → CHƯA ĐẠT, cờ vẫn tắt.

## Cập nhật 09/11 chiều
- DESCFIX 9988efe → holdout-5 52% (máy 37%, AI 81%) → Khanh: mọi tin qua AI, ≤700 ký tự, không lặp cọc/thời hạn/thú cưng/điện nước. DESCFIX2 158a9f6 → holdout-6 ×3: lọt 0, giữ 84–88%, bịa 1 tin, lặp "ở lâu dài" 3–4. DESCFIX3 f05f05c chặn tính từ bịa + "lâu dài" (chạy lại holdout-6: 0/0; số ý giảm ~6%, chưa chấm lại). Prod = f05f05c.
- Khanh chọn "Sửa 2 lỗi rồi bật": CHỜ KHANH bật DESC_AI ở Cài đặt quản trị. backfill() là hàm rỗng từ DESCSRC → không có điền bù. holdout-4/5/6 đã dùng; used.json 410.
- Worktree DESCFIX/DESCFIX2/DESCFIX3 đã merge, gỡ sau 30 phút bằng wt_cleanup.py --apply --merged-ok.

- D:\TrueNest\TrueNestPARSEGOLD KHÔNG phải rác: .coord/brokersim/common.py đọc gold_labels.json ở đó. Đã giải nén lại từ tar 09/11 (122 mục). Đừng xoá.
- Đối chiếu danh sách cũ: .coord/broker-backlog-recon-2026-11-09.md (59 mục: 37 xong, 12 mở, 5 bỏ, 5 không rõ). Khanh chọn: AREAFIX (Hóa Sơn/Bà Nà/P. Thanh Khê, cây TrueNestAREAFIX), UICLEAN (chưa có nhu cầu, icon Gym ui2.js, bản đồ trang màn Gửi, 14 xfail MULTI; cây TrueNestUICLEAN), đo lại brokersim + e2e --all trên cây ghim TrueNestSIM (f05f05c). test_remind_viewings 15/15 xanh.

## Hàng chờ
0. (XONG, xem trên) DESCFIX (Khanh chọn popup 09/11 "Sửa rồi chấm bộ mới"): đặc tả + test chấp nhận Opus viết, Sonnet code, rồi chấm holdout-5 (60 tin mới, loại thêm 60 tin holdout-4 khỏi nguồn; pick.py seed khác) ×3.
   - D1 bộ lọc liên hệ trong db/rawdesc (has_source/_CONTACT) cắt theo câu/đoạn quanh từ khoá liên hệ (Zalo, contact, SĐT, inbox…), không bỏ cả dòng; tin một dòng có "Zalo 09…" vẫn giữ phần mô tả căn. Test: 24 tin rỗng của holdout-4 (grade/notes.md liệt kê số) phải có nguồn > 0 ký tự, và 0 SĐT/Zalo còn trong nguồn đã lọc. Ảnh hưởng cả đường máy RAWDESC4 đang chạy Prod → chạy test RAWDESC/golden.
   - D2 prompt: không bỏ view/gần biển/sông; không nói quá (tầng cao chỉ khi tin nói high floor ≥ tầng 10 hoặc "tầng cao"; "partial" giữ "một phần"; "by bike" → "xe máy"); không thêm đặc điểm không có. Chỉ chỉnh bằng holdout-4 (đã dùng), chấm bằng holdout-5.
   - Cổng: SĐT 0/180; giữ ≥90% đặc điểm (cách đếm holdout-4/grade, tin rỗng tính 0); bịa 0; sai mềm ≤2/60 tin. Đạt thì popup hỏi bật cờ + điền bù --dry-run.
1. Chấm mù DESC_AI 60 tin mới ×3 (0 lộ SĐT, ≥90% đặc điểm) — sau reset 12/11. NGUỒN ĐÃ CÓ: RID rental.db (WSL) listings.full_text, 22.950 tin chưa dùng sau lọc (đã dùng 230: measure-50 + holdout-1..3). Script C:\tmp\descai_pick\pick.py (seed 20261109, 40 có SĐT + 20 không), bộ nháp set60.jsonl. Chưa đọc tay 60 tin; regex SĐT chặt của điều phối chỉ thấy 36/60 (agent báo 40) — soát trước khi chốt; 33/60 tin tiếng Việt.
2. Khanh gửi tin mời ≤5 MG (@truenest_bot); notify_match Kevin đã =1. Sau đó đếm MG mới trên DB.
3. pron_inventory đỏ sẵn; worktree "có tiến trình" bị bỏ qua thừa (so chuỗi con) — dọn vòng sau.
4. Ngoài lề chưa hỏi Khanh: tin Gửi khách bản en còn tiện ích tiếng Việt.
Chờ Khanh thử iPhone: danh sách ở HANDOFF-2026-11-09-broker-2.md + ô đường trống với "MT An Hải Bắc" + "Ghi chú" 16px.
