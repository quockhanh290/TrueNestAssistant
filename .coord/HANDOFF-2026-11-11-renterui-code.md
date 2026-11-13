# Bàn giao RENTERUI-CODE — 11/11 sáng Calgary (phiên 2adbcba8)

## RUIFIX9 ĐÃ LÊN main e212bff (ff từ d14baa5), start-all 06:27 Calgary 11/11
Cây D:\TrueNest\TrueNestRUIFIX7, nhánh ruifix9. Đặc tả _spec_ruifix9.md.
- 1 renter.migrate: một yêu cầu cũ làm bộ đọc ném ValueError/TypeError thì bị bỏ qua, vẫn đánh dấu, có log kèm mã yêu cầu.
- 2 Chờ ghi chú (bot khách): chỉ nhận tin không trả lời tin nào, hoặc trả lời đúng câu bot hỏi ghi chú.
  Tin trả lời tin khác, nút khác, /start, /my thì xoá chờ. Bấm nhãn dt của cùng căn và bấm lại dm thì giữ chờ.
- 2+ (Khanh duyệt bằng popup): bỏ SĐT khỏi ghi chú trong renter_debrief.record (bot = web). Ghi chú chỉ có SĐT thì không lưu.
- 3 (Khanh duyệt bằng popup): chấm lại không xoá ghi chú. Ghi chú None/rỗng/khoảng trắng thì giữ ghi chú cũ, nhờ COALESCE.
- Chuỗi kiểm:
  - Vòng 0 25bc667 + 0b cda0691/1b111ba: 17 đỏ / 11 xanh.
  - Sonnet code e212bff: ruifix9 28/28; gộp 1482 đạt, 0 đỏ.
  - Cổng 1 Opus ĐẠT, 2 đột biến tay đều bị bắt.
  - Main không đổi nên không rebase.

## RUIFIX10 ĐÃ LÊN main 9afb7ca (rebase lên deb167a FOREIGNTXT), start-all 08:02 Calgary 11/11
_spec_ruifix10.md: mục 1 sai kiểu bỏ qua yêu cầu (DB thật: 0 dòng dính); 2 ghi chú giữ xuống dòng; 3 JSON hỏng có log;
4 (popup Khanh) tin giống yêu cầu lúc chờ ghi chú → 2 nút Lưu ghi chú / Tạo yêu cầu mới. Khanh: CHƯA làm xoá ghi chú.
Chuỗi: vòng 0 eadfc41 (32 đỏ/37 xanh) → Sonnet b810e8b (gộp 3742 đạt) → cổng Opus ĐẠT (2 đột biến bắt)
→ vùng trùng sau rebase 1922 đạt, 2 đỏ: s9 test_a đỏ sẵn, renterui5 d2 chập chờn (chạy riêng đạt); 32 lỗi thu thập thiếu corpus.json (sẵn).
Còn (không chặn): /start,/my,/cancel chưa xoá trạng thái nq; hai câu hỏi nq liên tiếp → nút cũ xử lý văn bản mới (thêm mã ngẫu nhiên vào nút).
Màn Lịch sử web vẽ ghi chú một dòng (pages-me.js:213, me.css:22 nowrap) — ghi ra, chưa sửa.

## RUIFIX11 ĐÃ LÊN main eb8c9ee (ff từ 9afb7ca), start-all 09:13 Calgary 11/11
- 851598e sửa 2 test cũ đỏ sẵn (renterui4 g1, s9 test_a) theo RUIFIX8 mục 3/6 → ĐÃ XANH.
- _spec_ruifix11.md: /start,/my,/cancel + nút khác xoá câu hỏi "ghi chú hay yêu cầu"; nút nq có mã 6 ký tự, nút cũ/không mã → hết hiệu lực.
  Một hàm _end_note_wait (feat_renter.py:571) giữ chờ khi nq, dm, dt cùng căn.
- Chuỗi: vòng 0 c4e9ce5 (12 đỏ) → Sonnet 14e4075 → cổng 1 CHƯA (dm/dt xoá câu hỏi; test 4cfe2d6) → fix1 a09c18d (191 đạt)
  → cổng 2 ĐẠT + test dt eb8c9ee (47/47).
- Ngoài phạm vi: câu hỏi nq treo khi khách gõ tin khác vẫn bấm được; chưa có hạn theo giờ; mất khi bot khởi động lại.

## Ca đỏ SẴN trên main (do RUIFIX8 569d693) — ĐÃ SỬA ở RUIFIX11 851598e
- tests/acceptance/renterui4/test_renterui4_guards.py:38 g1: so khối /pick với điểm tách main; sau khi RUIFIX8 vào main thì replace
  title làm lệch → chỉ replace khi title_old còn trong pick_block(old).
- tests/acceptance/s9/test_s9_messages.py:92 test_a: đòi nút "Gõ thêm ghi chú" là web_app; RUIFIX8 (quyết định) đổi thành callback rb:dm → đổi chỗ kiểm.

## Việc kế tiếp RUIFIX9 (cổng ghi nhận) — 1–3 ĐÃ LÀM ở RUIFIX10
1. _fill_soft_wants: parsed_fields có lease_months/want_lease_type/move_in dạng list/dict thì UPDATE ném
   sqlite3.ProgrammingError. Lỗi này không thuộc ValueError/TypeError nên migrate() vẫn hỏng lặp lại. Vá: ép kiểu → ValueError, kèm 1 test.
   Chưa ai đo DB thật có ca này hay không.
2. record gộp mọi khoảng trắng, nên ghi chú nhiều dòng thành một dòng (đổi hành vi nhỏ, đặc tả không đòi).
3. JSON hỏng trong _fill_soft_wants bị bỏ qua mà không có log.
4. Chưa có cách xoá hẳn một ghi chú (web gửi note '' mỗi lần chấm).
5. ask_id là None khi gửi câu hỏi ghi chú thất bại; khi đó trả lời câu hỏi đó đi đường cũ.
6. Khách gõ yêu cầu thuê mới trong 10 phút chờ thì tin vẫn thành ghi chú.

## Báo luồng MULTICITY (đã đo, chưa sửa — không phải tệp của luồng này)
- tests/acceptance/multicity1/build_old_schema.py:29 ghi old_schema_dcc232c.sql ngay ở cấp module, không có chốt __main__.
  Tệp ghi ra là schema của CODE HIỆN TẠI, không phải dcc232c.
- `pytest tests/acceptance/multicity1` (thư mục) KHÔNG ghi: 119 đạt, tệp không đổi.
- Chỉ ghi khi tệp bị import: chạy thẳng tệp, hoặc truyền tệp .py tường minh (multicity1/*.py), hoặc một công cụ quét import mọi .py.
  Chưa xác minh lần nào đã gây ra.
- Đề xuất cho luồng MULTICITY: bọc thân trong main() + `if __name__ == "__main__"`, tuỳ chọn thêm cờ môi trường ALLOW_REBUILD_OLD_SCHEMA.

## Phối hợp
Phiên bảo mật (SEC4, cây D:\TrueNest\TrueNestSEC4) sửa feat_renter._consume_text/demand_ai/offtopic.
Đã thống nhất: RUIFIX9 lên trước (đã báo hash e212bff), SEC4 rebase sau, strip_phones giữ nguyên chữ ký và hành vi.
renter_rules.ai_allowed đã bị xoá: code mới không gọi lại.

## Việc của Khanh
- Thử Telegram thật sáng/tối các màn lượt 6, RUIFIX7, RUIFIX8.
- Thử RUIFIX9: bấm "Gõ thêm ghi chú" → trả lời một tin khác → không thành ghi chú.
- Xem lại mặc định trong _spec_ruifix8.md và _spec_ruifix9.md.
- K2 tên miền cho /s/; K3 sao lưu DB ra ngoài máy.

## SEC4/4b/4c lên main 91181d6 (ff 12ecd0a), deploy xong — báo từ phiên bảo mật
- Chạm demand_ai.py, feat_renter._consume_text, offtopic.py. Mọi nhánh luồng khách rebase lên 91181d6: ruifix12, textfix4, ruifix13, mgreview, debriefui, rentere2e.

## 11/11 chiều Calgary
- RUIFIX12 ĐÃ LÊN main ba8ee7c (ff, sau fix1 B6 + rebase 91181d6; vùng trùng 3375 đạt 0 đỏ), start-all 16:09 Calgary.
- Chuỗi chờ lên main (rebase nối tiếp): ruifix13 db2bfd7 → textfix4 de94b4d (cổng ĐẠT 6143c7c) → debriefui ea26d60 (ảnh khớp mẫu s11, 671 debrief đạt). Sonnet chạy test gộp trên đỉnh chuỗi (C:	mp\chain1); xanh thì ff main tới ea26d60 + start-all.
- RUIFIX14 (nhân dân tệ, số trần) code Sonnet đang chạy, cây TrueNestRF14 trên ba8ee7c.
- B8 code Sonnet đang chạy, cây TrueNestB8 trên ba8ee7c. Q6: hỏi sao là tin riêng SAU tóm tắt.
- DEBRIEFUI chưa khớp: nhãn trạng thái trên ảnh (API không trả), câu T0 dài (cần câu mới lượt sau).

- RUIFIX13 + DEBRIEFUI ĐÃ LÊN main ea26d60 (ff), start-all 16:48 Calgary. Test gộp chuỗi 3656 đạt, 2 đỏ chập chờn (deal30 quiet hours, pol1 schedule blank — chạy riêng 2/2 đạt), 8 lỗi intake2 sẵn có.
- Sơ suất điều phối: debriefui rebase --onto ruifix13 (không phải textfix4) nên TEXTFIX4 KHÔNG nằm trong chuỗi; đã rebase textfix4 lên ea26d60 (23a8941), Sonnet chạy vùng trùng C:	mp	x4rb.

- TEXTFIX4 ĐÃ LÊN main 4bb9a87 (rebase lên S2CFAST 8fa89f3; vùng trùng 2881 đạt, 1 chập chờn deal30), start-all 17:54 Calgary.
- B8 cổng 1 CHƯA (Q6: tin sao phải là tin MỚI sau tóm tắt; test 9a3830f). Route review kiểm chủ (B→404). Sonnet fix1 + rebase đang chạy.
- RUIFIX14 code 3d9646c đọc diff ổn; Khanh popup: số VND đủ chữ số 1tr–200tr ở bước budget = ngân sách (test 6babb31, 3 đỏ). Sonnet fix1 + rebase đang chạy.

- RUIFIX14 ĐÃ LÊN main 4bd7f71 (fix1 bd1eff8 rebase 4bb9a87; 4057 đạt, đỏ còn = renterui5 d2 sẵn có + client_flow chập chờn; SEC2 BARE9 120000000→250000000 theo quyết định), start-all 18:21 Calgary. Đã báo phiên bảo mật (truenestassistant-fd).
- Còn chạy: B8 fix1 (Q6 tin sao riêng) + rebase.

- B8 ĐÃ LÊN main 32860d4 (fix1 83d270a + cổng 2: review_ask en "agent" theo luật TEXTFIX4; rebase lên RENTEDMSG 4a24dc0, tệp không trùng;
  vùng trùng 3825 đạt, đỏ còn = pronoun descsrc sẵn có), start-all 19:11 Calgary. Đã báo phiên bảo mật: SEC6 rebase lên 32860d4.
- B8 còn: ảnh 390px /v2/admin/reviews, thử Telegram thật, soát dịch ngược ru/zh/ko.
- Kế tiếp: rentere2e 29c3abb (chỉ scripts/e2e) rebase lên main, chạy họ K (K21 phải xanh nhờ RUIFIX13), xanh thì ff main.
- RENTERE2E ĐÃ LÊN main 467358d (rebase lên 9f9fa0b RENTFIX + MULTICITY2). Họ K trên 32860d4: 12/12 ĐẠT kể cả K21 (thông điệp commit cũ còn ghi "K21 vẫn đỏ" — đã lỗi thời).
  start-all 19:24 Calgary. Chạy lại họ K trên main mới: C:\tmp\re2eK2\out.txt.
  Lệnh: PYTHONUTF8=1 E2E_RUN_DIR=C:\tmp\e2e_run BOT_DB_PATH=C:\tmp\e2e_run\bot_k.db python -m scripts.e2e.runner --family K (DB phải trong C:\tmp\e2e_run; thiếu UTF8 thì chết ở in tên tiếng Việt).
- RUIFIX15 (Khanh popup: gom 4 việc nhỏ một lượt) — cây D:\TrueNest\TrueNestRF15, Opus đang viết đặc tả + test vòng 0.
- B8UI ĐÃ LÊN main f58ad97 (màn admin đánh giá: câu lỗi riêng, đầu chi tiết tên + điểm TB + số; 315 đạt 0 đỏ; ảnh scratchpad\b8ui, kiểm điểm 3,2 = 16/5). start-all ngay sau.
- E2EGF 45e291f (nhánh e2egetfile, chỉ scripts/e2e): giả getFile/tải ảnh cho mọi họ → 0 lời gọi mạng thật. F1 vẫn lệch số tin 21/23/21 → không phải (chỉ) getFile, nguyên nhân chưa chứng minh.
  Cả bộ một mình: 170 đạt / 7 CHƯA (Z6 Z13 Q6 Q7 Q35 Q41 F5, mỗi cái lỗi 1; log có WinError 10053). Đang chạy 7 ca trên main vs nhánh để phân loại: C:\tmp\e2ecmp\.
- E2EGF KHÔNG LÊN main. So 7 ca (C:\tmp\e2ecmp): main 467358d → Q6 Q7 Q35 Q41 F5 ĐẠT, Z13 ĐẠT, Z6 CHƯA (chập chờn sẵn);
  nhánh 45e291f → Q6 Q7 Q35 Q41 F5 CHƯA ĐẠT (nút_max 0, lỗi 1), Z6 Z13 ĐẠT. Lớp giả ảnh làm hỏng 5 kịch bản.
  Giả thuyết CHƯA chứng minh: ảnh phẳng theo seed làm khối băm ảnh/so trùng rẽ luồng khác. F1 lệch số tin vẫn chưa rõ gốc. Để sau, không chặn gì.
- TESTFIX5 ĐÃ LÊN main 46c9da2 (3 test đỏ phiên MG báo: 't1' ở feat_renter.py:862 → WEB_SOURCES["progress"]; salefix C3 theo "agent"; 500 đạt), start-all. Đã báo truenestassistant-16.
- RUIFIX15: cổng 1 Opus CHƯA (mà→ma trùng mã; test 57e3cf1, 15 đỏ) → fix1 3703e90 ở nhánh ruifix15fix (cây TrueNestRF15F; mã xét trên bản còn dấu, đã lowercase; ruifix15 148/148).
  Bộ gộp 147 đích chạy trên 208ccc2 ở C:\tmp\rf15c (chờ start.txt dòng 2). Xong thì: ff ruifix15 → ruifix15fix, rebase main, ff main, start-all.
- ĐÓNG BĂNG (Khanh 11/11 tối): sau RUIFIX15 + E2EGF ảnh RID thật thì dừng; lỗi mới chỉ ghi danh sách.
- RUIFIX15 ĐÃ LÊN main 621e077 (cổng 1 CHƯA mà/mã → fix1 xét "mã" trên bản còn dấu; bộ gộp 147 đích 4661 đạt, đỏ = deal30 chập chờn + intake2 thiếu corpus sẵn;
  sau rebase 46c9da2: ruifix15/12/14 + sec2_r3 434 đạt). renter_text.py 0 dòng '-'.
- E2EGF ĐÃ LÊN main 597c8a8 (ảnh RID thật; cả bộ 176 đạt, Z13 chập chờn khi chạy cả bộ, riêng 2/2 đạt). start-all xong.
- ĐÃ ĐÓNG BĂNG luồng khách thuê (Khanh 11/11). Còn lại chỉ ghi danh sách: kịch bản e2e còn tin/ảnh bịa (renter-backlog cuối tệp), câu chữ ru/zh/ko B8 lệch nhẹ,
  AI đọc "giữ chỗ" thành ngân sách (chờ SEC6), "giữ chỗ: 10.000.000 tháng" mất ngân sách, e2e vòng 2–3. Việc Khanh: thử Telegram thật.
