# Bàn giao RENTERUI-CODE — 10/11 tối Calgary (phiên 6c014737)

Phiên điều phối luồng khách thuê (bot + mini app). Đọc kèm: memory project-renterui-code-08-11.md (đã ghi quyết định popup 10/11),
bàn giao trước HANDOFF-2026-11-10-renterui-code.md.

## Lượt 6 + 4b (nhánh renterui6, cây D:\TrueNest\TrueNestRUI6)
Commit (sau rebase lên main ca4141a): WIP Sonnet → round 0b Opus (hợp đồng web_state, _spec_renterui6.md 2a–2e) → code Sonnet
(web_state/web_answer/CODES, sửa ảnh: icon tile + "Đã ghi: {verdict}") → test cổng 1 Opus (fix1, M19–M22) → sửa B1 Sonnet
(màn mở bước T1/T2/T3 đang dở) → cổng 2 Opus ĐẠT (salefix b4 /booked/, renterui4_4b if→assert) → hardening (3 route vào tập).
Kiểm: renterui6 79 đạt; debrief-liên quan 540; pt_c 2438 đạt (2 salefix đỏ đã sửa); phần còn lại 8747 đạt, 1 đỏ mới (hardening, đã sửa).
Trạng thái lên main: ĐÃ LÊN main 29a0a54 (ff từ renterui6 sau rebase ca4141a; kiểm sau rebase 375 đạt 0 đỏ), start-all 22:14 Calgary.

## Ca đỏ SẴN trên main (không phải lượt 6) — giao luồng sở hữu
- tests/test_changed_by_sources.py::test_every_literal_source_reaching_the_rules_is_known: nguồn 't1' (S9B) chưa khai.
- 15 tệp nhập tin (bf2, dupupdate x2, fwdfix x4, intake2 x4, intake3, latephoto, trialfix_r6) lỗi thu thập: thiếu tests/fwdfix/sim/corpus.json
  trên cả main → các test này KHÔNG chạy trên máy này.
- test_gate_prep full_cache x2, pregate_clean x2: đỏ khi TEMP dài ("Filename too long") — dùng TEMP ngắn C:\tmp\...
- test_web_photo_upload 2 ca chập chờn (WinError 10053).

## Việc kế tiếp (không chặn, để lượt sau)
1. webapp/server.py:167 UNOWNED_PARAMS chưa khai tham số {home} (+ SAMPLE["home"] trong test hardening).
2. deal_check: màn 404 dùng câu debrief → thêm deal_check_empty_* (5 ngôn ngữ) khi gắn nút web vào tin deal_check;
   _find chỉ thấy căn có buổi xem 'booked' (db/deal_outcome.py:216/:237 hỏi được căn khác) → xử lý cùng lúc gắn nút.
3. deal_check đã trả lời không đổi được câu trả lời (API cho ghi đè). "Đã đặt cọc/ký" vs "Đã đặt cọc / ký" lệch chữ.
4. Màn đang tải chỉ 1 khối skeleton (nên ≥3 khối như POL1 P3). Lệch mẫu s11 nhỏ (lề ảnh, chip phòng/môi giới, T1 thiếu chip đã ghi).
5. Việc nhỏ S9B cũ: nút [Gõ thêm ghi chú]; close_due/plan_followups mỗi tick chưa đo; deal_check không có {n}.
6. Đột biến M1, M19–M22 CHƯA chạy (agent bị dừng khi đổi kế hoạch so cả bộ).

## Bài học quy trình (Khanh 10/11: "chờ 2 giờ? đùa à")
- full_compare chạy cả bộ 2 lần tuần tự (main ~90 phút + nhánh ~90 phút, 4 luồng). Thay bằng: chỉ chạy phần chưa phủ trên nhánh -n 8
  (34 phút) + chạy lại riêng ca đỏ trên _fullref_<sha> để phân loại.
- Đề xuất chưa duyệt: lưu xml mốc main theo SHA vào thư mục chung để mọi luồng dùng lại (script đã có đường reuse).
- TEMP luôn đường ngắn (C:\tmp\...) để tránh "Filename too long".

## Việc của Khanh
Thử Telegram thật sáng/tối: /v2/debrief (T1→T2→T3, mở lại giữa chừng), /v2/deal/<rid>/<home> (startapp dc_), dòng Hôm nay → Lịch đã đặt,
tin S8 "Xem lịch" → /v2/booked.

## Cập nhật 11/11 (cùng phiên)
- Đột biến lượt 6 (chạy trực tiếp, gốc xanh trước): M1 BẮT, M19 BẮT, M20 BẮT, M21 BẮT, M22 LỌT (bỏ `active = null` trong load() vẫn 7/7 xanh — thiếu ca căn cũ không còn là căn hiện tại; Opus thêm test lượt sau hoặc xác nhận đột biến tương đương).
- RUIFIX7 (cây D:\TrueNest\TrueNestRUIFIX7, nhánh ruifix7): test 3619a5a, code be220af, cổng 1 CHƯA ĐẠT 3 chặn → test 1ee0d9d → Sonnet đang sửa. Ảnh 390px đạt: scratchpad\rf7shots\.
- RUIFIX7 ĐÃ LÊN main 89f10cc (ff, sau rebase lên 7cafdec, không xung đột), start-all 02:04 Calgary 11/11.
  Chuỗi: cổng 1 CHƯA (3 chặn) → fix1 18255c7 → cổng 2 CHƯA chặn 1 (cọc '-'/'(' lùi bước, phủ định hẹp) → test 1816710 → fix2 → cổng 3 ĐẠT.
  Kiểm sau rebase: 1936 đạt 0 đỏ (ruifix7 + hardening + 81 tệp chạm pages-lists/pages-more/UI.note/test mới của main + matchcode/clientbot/compare).
- RUIFIX7B (3 câu cọc hiếm) ĐÃ LÊN main 8cc36f3, start-all 11/11. Phủ định cho chen 0–2 chữ từ danh sách cố định
  (cần/phải/yêu/cầu/có/đặt/tiền/need/needed/required) — chữ bất kỳ thì "không thú cưng cọc 2tr" ra ngân sách 2tr (cổng 1 bắt).
  Mọi dấu ngoặc mở sau "cọc" như nhau. test_rf7b_deposit 38 ca; gộp 1349 đạt 0 đỏ; cổng 2 Opus ĐẠT (21 câu thử ngoài bộ).
- Còn 2 chỗ soft_fit không truyền today (/s/ fit_matched, db/matching.py:609) — đúng nghĩa màn trực tiếp, chỉ ghi lại.
- Bài học: Sonnet chạy từng nhóm nối tiếp (~100 phút). Luôn MỘT lệnh pytest -n 8 gộp (1311–1936 ca trong 3–14 phút).
  Thông báo "waiting on background work" có thể đã kèm báo cáo — mở tệp output xem ngay.
- RUIFIX8 ĐÃ LÊN main d14baa5 (ff sau rebase 05839ca, không xung đột), start-all 11/11. Đặc tả _spec_ruifix8.md (mặc định Opus chọn khi Khanh vắng):
  1 tin deal_check có nút mở /v2/deal, màn tìm căn trong shortlist đã mở liên hệ (không đòi buổi xem booked);
  2 M22 có test bắt (409 tải lại); 3 pick_title_text dùng chung (ru số nhiều) — màn MG luôn tiếng Việt nên CHƯA có tác dụng thật;
  4 "under 50m walk" không thành ngân sách ("fee" en đã đúng sẵn); 5 migrate điền want_*/move_in/lease MỘT lần/yêu cầu
  (bảng renter_wants_backfilled, open/proposed/chosen; DB thật: lần 1 0,36 s, lần 2 0,015 s, không lỗi);
  6 nút "Gõ thêm ghi chú" trong bot: bấm → tin chữ kế tiếp ≤10 phút thành ghi chú căn đó; /cancel xoá trạng thái chờ.
  Kiểm: ruifix8 50/50; gộp 1583 đạt; sau rebase SEC3 982 đạt, 1 chập chờn (renterui5 d2, chạy riêng đạt), 8 lỗi thu thập thiếu corpus (sẵn).
- Rủi ro còn lại (Opus, không chặn): bộ đọc ném lỗi với văn bản một yêu cầu cũ → renter.migrate hỏng mọi màn khách (dấu chưa lưu).
  Lượt sau: bắt ValueError/TypeError từng yêu cầu và vẫn đánh dấu. Ghi chú 10 phút nuốt mọi tin chữ (đúng mặc định đặc tả).
- Test tests/acceptance/multicity1 ghi đè tệp mẫu old_schema_dcc232c.sql khi chạy — sau mỗi lần chạy `git checkout --` nó; báo luồng MULTICITY.
