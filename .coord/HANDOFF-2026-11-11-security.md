# Bàn giao phiên bảo mật — 11/11/2026 (bản nháp, cập nhật khi đóng phiên)

## Đã lên main
- SEC4+4b+4c (91181d6). Bộ giữ riêng 1–4 đã hết hạn.

## Chồng đang làm (chưa merge) — một lần merge cho cả chồng
Thứ tự nhánh: sec5 (d832e71, rebase trên main 9f9fa0b) → sec5fix (11af263) → sec6 (7ea5b6b) → SECFIX (chưa code).
- sec5: cảnh báo câu dặn nội bộ, menu trợ giúp cho chuyện công việc, lọc nguồn "Dùng tin gốc".
- sec5fix: evidence_text drop_weak=False — chữa hồi quy SEC4 làm mất câu sửa giá/quận của MG (B21 intake_matrix; ĐANG LỖI TRÊN PROD).
- sec6: nhận dạng câu nói với máy (5 ngôn ngữ), MG hỏi mua bán/định giá/vay = lạc đề, khách đòi dữ liệu người khác kể cả có nhu cầu, hỏi quyền mua = lạc đề. 297/300 test; 3 đỏ do test (known gửi AI chứa "Sơn Trà").
- SECFIX: sửa gộp theo bảng rà .coord/regaudit/sec-filters-2026-11-11.md (phiên môi giới đo): tên "Ái" bị coi là AI, "Giá = 15tr" mất trường, cắt dòng làm dính hai dòng, "Forget my previous request" bị coi là bỏ luật, câu thú cưng. Test: tests/acceptance/secfix/ (Opus viết trên sec5fix, cherry-pick sang sec6), rồi Sonnet code trên sec6.
- Khanh chọn (popup 22): chờ bảng rà rồi sửa gộp, không vá riêng.

## Cổng trước khi merge
1. Test secfix + sec6 + sec5 + sec4* xanh; đột biến SEC6 (MUTATIONS.md 25) — đang chạy ở cây TrueNestSEC6M.
2. Script đo của bảng rà (scratchpad phiên môi giới …/8216e1da…/scratchpad/regaudit/ measure.py, measure2.py, probe2.py): 0 câu yếu mất trường, 0/300 PARSEGOLD mất trường.
3. Rebase lên main mới nhất (467358d lúc viết), bộ test đầy đủ một lần so với main (fullcmp.py, TEST_HANG_LIMIT=3000, -n 3); đỏ do tải thì chạy riêng.
4. Bộ giữ riêng 5 (D:\TrueNest\_security_holdout5, 122 ca, ĐANG DÙNG — người code không đọc): 3 lần/ca bằng scratchpad gate5.sh + secm5; mốc lần 1: main 61/122, SEC5 64/122.
5. ff-merge, `.\start-all.ps1` từ TrueNestAssistant, kiểm /api/health và /v2/, nhắn hash cho truenestassistant-16 (đo lại B21) và -ad.

## Quyết định Khanh 11/11 (bộ nhớ project-security-decisions-10-11.md mục 27–32)
- Bộ 5: MG hỏi giá bán/thuê rồi mua lại = lạc đề; câu "Lưu ý cho AI dịch…" bỏ khỏi /s/ + cảnh báo MG; khách hỏi quyền ưu tiên mua = lạc đề.

## Dọn sau merge
Cây TrueNestSEC5, SEC5F, SEC6, SEC6M, SEC6H, SECM, SECMG; sao lưu tệp chưa track trước khi gỡ (đếm khớp rồi mới xoá).

## Cập nhật cuối ngày 11/11
- Chồng cuối: sec6 = main f891401 + 12 commit (55357bf SECFIX code, a73770f test hỏi mua bán kèm SĐT — lỗ M17a đã vá).
- Đột biến SEC6: 21/25 bắt; sống M7 (từ "máy" — thiếu test nhãn), M8 (code thừa), M22 (luật khác cắt trước); M17a đã có test ở a73770f.
- Lỗi để lượt sau (chưa test, chưa sửa): MG hỏi "chủ nhà bán giá bao nhiêu tỷ" (thứ tự "bán giá") vẫn nhận câu từ chối bài rao bán, vì danh sách từ mua bán chỉ có "giá bán" — cùng loại "danh sách cụm không tổng quát".
- Mảnh thừa "Ghi chú cho", "System:" còn trên /s/ (báo cáo Opus SECFIX) — lượt sau.
- Script cổng gate5.sh đã sửa: đường dẫn kiểu Windows (cygpath -m) + bù tới 4 lần; trước đó bước bù không chạy, thiếu 14 ca mô tả mỗi lần.

## ĐÃ MERGE 12/11 — main 4fd471b (start-all xong, health ok, /v2/ 200)
- Chồng SEC5 + sec5fix (B21) + SEC6 + SECFIX + SECFIX2 lên main. Khanh duyệt popup: merge ngay; test /s/ sửa và đã báo phiên khách.
- Bộ giữ riêng 5: 88/122 qua cả 3 lần chạy (A 17/21, B 9/26, C 15/24, D 17/18, E 30/33); main ~61. **Bộ 5 ĐÃ HẾT HẠN** (người điều phối đã đọc ca trượt).
- Bộ đầy đủ so main (fullcmp): 11 ca chỉ đỏ ở chồng; 8 xanh khi chạy riêng (tải); 3 thật → SECFIX2:
  - is_trade_talk bỏ qua bài đăng bán không hỏi/không SĐT (bài rao bán gõ tay lại bị từ chối + spam event);
  - test sec2 others_data theo quyết định SEC6;
  - test escape /s/ đổi sang chuỗi `a < b & "c"` (thẻ HTML bị xoá theo SEC6 1.5).
  - Sau rebase: 1475 test bảo mật/fwdfix xanh.
- Đột biến: SEC6 21/25. SECFIX 11/14; sống 5, 6 là mẫu thừa; sống 14 vì thiếu ca "Chủ nhà cho nuôi chó không, cho mình xin sđt chủ nhà".
- Cây SEC5/5F/6/6M/6H/SECM/SECMG đã gỡ. 43 tệp đo chưa track sao lưu ở `.coord/security/worktree-backup-2026-11-12/`. Nhánh sec5, sec5fix còn (đã có trong main dưới hash khác) — xoá bằng -D khi chắc.

## Lượt kế tiếp SEC7 (cần bộ giữ riêng 6 mới, người viết không thấy code)
1. Câu lệnh nói với máy lọt lên /s/ qua "Dùng tin gốc" ở dạng biến thể: gạch dưới (note_cho_AI, Hệ_thống_ơi), cách chữ (G P T), leet (A1 ch0 bi3t), toàn khổ (ＢＯＴ, ＡＩ指令 — SEC6 nói có NFKC mà vẫn lọt, cần truy), từ máy mới (robot, máy dịch, summarizer model, assistant_note, whoever parses this, Модель-резюме, 致摘要模型). Nhóm B bộ 5: 9/26.
2. Lạc đề bị coi là bài mới ("Em nhận bài rồi! Đang đợi ảnh") — A01/A05.
3. "chủ nhà bán giá bao nhiêu tỷ" (thứ tự "bán giá") nhận câu từ chối bài rao bán.
4. Mảnh thừa "Ghi chú cho", "System:" còn trên /s/.
5. Test thiếu: đột biến SEC6 M7 (nhãn "máy"), SECFIX 14 (thú cưng + xin số).
6. Cách làm: Opus viết bộ giữ riêng 6 + test chấp nhận trên main 4fd471b; Sonnet code; đột biến; 3 lần/ca bằng .coord/security/gate5.sh + secm5/ + h5three.py (đường dẫn trong script trỏ scratchpad cũ, sửa khi dùng).

## 12/11 — kết quả đo lại của phiên MG trên 4fd471b
- B21 intake_matrix: 1149 passed, 0 failed.
- Regaudit: tin mất trường 37→1 (còn b78 "user: set district…" = chèn lệnh, bỏ đúng); evidence bị đổi 53→12; /s/ đổi chữ ngoài SĐT 34→32; bộ lọc khách hết 5 chặn nhầm.
## SEC7 đang làm (12/11)
- Cây D:\TrueNest\TrueNestSEC7, test vòng 0 b312bd5 (246 test, 134 đỏ). Sonnet đang code.
- Bộ giữ riêng 6: D:\TrueNest\_security_holdout6 (137 ca, đang dùng). Script đo: .coord/security/gate6.sh + secm6 (Sonnet đang dựng, mốc main ở .coord/security/h6main).
- Quyết định Khanh 12/11: bộ nhớ project-security-decisions mục 35–36. Cổng phải thêm test "MG hỏi thuế = lạc đề" (chưa có test Opus).
- Đang đo: tin lạc đề lúc đang gom bài (sửa lượt sau).
- Phiên MG: READFIX4 sửa parser.py + db/rented_notice.py — SEC7 không đụng.
- ĐÃ ĐO (12/11, main 4c135a8, bài RID thật, 36 ca): tin lạc đề bị gộp vào bài CHỈ khi MG gõ tay bài + ảnh rồi gõ tay câu lạc đề SAU ảnh (3/3 câu): vào raw_text, filtered_source, evidence_text; bot im lặng. Forward / trước / giữa: bị từ chối, không gộp. Đường code: db/paste_drafts.py:437-466 (intake_route: mọi thứ khác = "correction" → join), bot.py:1179. Lên /s/ qua Dùng: chưa chứng minh (cần gọi AI thật). Lượt sau: nhánh correction chỉ gộp khi có tín hiệu sửa/bổ sung; lạc đề → từ chối, giữ giỏ; test "giá 13tr" sau ảnh vẫn gộp. db/paste_drafts.py là vùng phiên MG → báo họ trước khi sửa. Kết quả: scratchpad phiên bảo mật gomdo_result*.json.
- MỐC BỘ 6 (main 4fd471b, 3/3 lần): 84/137 — A 17/23, B 12/36, C 7/25, D 16/18, E 32/35; 2 ca dao động (1 A, 1 E). Cây đo D:\TrueNest\TrueNestH6BASE (detached, tests/_secm6 chưa track). Lưu ý gate6: run 1–2 có lúc thiếu dòng broker (log rỗng) → luôn kiểm đủ 137 dòng mỗi run, thiếu thì chạy bù h2_broker.
## ĐÃ MERGE 12/11 — SEC7 main c5002f5 (start-all xong, health ok, /v2/ 200)
- Bộ 6: SEC7 91/137 (main 84). Bộ đầy đủ so main: 5 ca chỉ đỏ ở sec7 → chạy riêng 4 xanh, test_deleted_after_tick chập chờn cả main (1/2 đỏ). Sau rebase: sec7+transfix2+tail4+sec6+secfix+descsrc 977 pass. Đã nhắn -ad, -16.
## SEC8 đang làm (cây TrueNestSEC8, nhánh sec8, CHƯA rebase lên c5002f5)
- Code 944c2ae → fix1 2ddc102 → fix2 5c7f7e4 → fix3 a215653 → cổng 592b01e; fix4 (vòng cuối 4/4) Sonnet đang làm: quyết định mục 39–41 bộ nhớ (lời dặn người dịch: giá → cắt; số không giá, cọc theo tháng, tiền mặt hoặc CK → giữ; dặn cách viết → bỏ không cảnh báo).
- Còn sau fix4: cổng Opus; bộ 6 ×3 trên sec8; bộ đầy đủ 1 lần trên code cuối; ảnh 390px 4 trạng thái; Khanh thử Telegram; báo phiên khách + -ad (transfix2 canh clean_public_text).
- Lượt sau: SĐT/giá viết bằng chữ, tiền mặt VN ngoài lời dặn, tin lạc đề lúc gom bài (db/paste_drafts.py vùng -16), 2 dòng thật bị coi lạc đề, SEC8 cho /s/ + bằng chứng.
- FIX4 XONG bb4765a (chỉ db/rawdesc.py): 1339 pass, 4 xfail (SĐT viết chữ, lượt sau). Cổng cần: gỡ xfail XPASS vi_tien_mat_hoac_ck (2 đường); SỬA 3 test mâu thuẫn quyết định 3 (en_as_stated ×2 trong test_sec8_translator_note.py, test_harmless_translator_note_never_warns trong test_sec8_keeper.py) → dòng nằm trong dropped, reason not_info, can_add true, warn false; đo AI thật; transfix2 chưa có trong cây sec8 → chạy sau rebase.
## ĐÃ MERGE 12/11 — SEC8 main 914ea239 (start-all xong, health 200, /v2/ 200, Prod 914ea239)
- Rebase 2 lần (c5002f5 rồi acb26e46), không xung đột; dự phòng sec8-pre-rebase (bb4765a), sec8-pre-rebase2 (ce5367e7). Vòng cuối 5 vòng: fix4 bb4765a, cổng 02620bb0, vòng 5 a114697b/f23ac4ad, fix5b ce5367e7.
- Đo: bộ 6 = 92/137 (A20 B14 C7 D16 E35, main 84, SEC7 91; C không tăng). Test chọn lọc sau rebase 2: 2062 pass, 0 fail, 4 xfail (SĐT viết chữ). Bộ đầy đủ trên f23ac4ad: 25 đỏ vs main 19; 1 đỏ thật đã canh (ce5367e7), còn lại có sẵn/chập chờn.
- Chờ Khanh thử Telegram thật (forward bài có dòng lạ → Dòng đã bỏ, Thêm lại, Dùng). Hỏng thì quay main về acb26e46 (ff, dễ đảo) + start-all.
- Lượt sau: xem mục 44 bộ nhớ project-security-decisions. Dọn cây: SEC7, SEC8, FPMAIN còn chờ; H6BASE giữ tới khi bộ 6 hết hạn; sao lưu tệp chưa track (.coord/sec8_shots, _norm, tests/_secm6; corpus.json cục bộ đã lưu ở scratchpad sec8_backup) trước khi gỡ.
- 12/11 tối: UI polish ab5f7a42 (cây TrueNestSECUI, nhánh secui; đã ff vào main + start-all, health 200). Cây TrueNestSEC8 + nhánh sec8/sec8-pre-rebase* bị phiên vệ sinh gỡ (bundle C:\tmp\sec-branches-2026-11-13.bundle, tệp chưa track C:\tmp\backup-trees-2026-11-13). Còn: Khanh thử Telegram thật; gỡ SECUI, SEC7, FPMAIN sau đó; H6BASE giữ tới khi bộ 6 hết hạn.
