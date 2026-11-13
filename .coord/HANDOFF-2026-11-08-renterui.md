# Bàn giao RENTERUI-CODE — 08/11/2026 (sau lượt 1)

## Đã xong
- Lượt 1 (/s/ theo mẫu B) trên main + Prod = b027c47 (ff-merge, start-all 13:21 Calgary; migrate thêm cột preferred_band/preferred_from vào share_bookings, sao lưu backups/broker_bot.pre-migrate-20261108-132134.db). /s/ thật trả 200 có renter.css; token sai 404.
- Cổng chốt Opus: ĐẠT sau vòng sửa (LF tokens.css: chỉ +23 dòng; luật Q11 về db/viewing_bands.resolve_booking_band). Q1–Q15 đạt; 25 đột biến đều đỏ (M24 bỏ); 25 đầu vào thật không ra 500.
- Bộ đầy đủ lane vs main (song song -n 4): không hồi quy; test_sales_flow_fixes + test_send_parity đỏ khi chạy song song nhưng xanh 20/20 khi chạy riêng ở cả hai cây; uirow chập chờn cả hai bên.
- CHƯA thử trên điện thoại thật (/s/ là trang web, mở link trong Telegram).

## Việc còn mở
1. Lượt 2 (hub /v2/me + Đề xuất + chi tiết trong app): vòng 0 ở D:\TrueNest\TrueNestRUI2 nhánh renterui2 commit f880081 (44 test, đặc tả _spec_renterui2.md, popup Khanh đã chốt — xem memory project-renterui-code-08-11). Việc kế: rebase renterui2 lên b027c47, Sonnet soi test, rồi code (Codex hết hạn tới 05:21 12/11 → Sonnet). renter.css phải gắn dưới [data-renter] (hiện có reset toàn cục *, body, a, button, h1). renter_text.py chỉ THÊM khoá (s9b cũng sửa).
2. shots_check.py (tests/acceptance/renterui1) sửa 4 tiêu chí: C4 so --c-primary; C2 chỉ đếm thanh getClientRects().length>0; C5 bỏ /media của seed + mã trạng thái chính trang; s4 selector [data-report-open]. Việc của Opus/Sonnet viết test, không giao người code.
3. Lỗi có sẵn ở main: POST đặt lịch /s/ với name là số → 500 (.strip() trong webapp/share.py _handle_booking_raw). Lượt nhỏ.
4. Điểm nhỏ giao diện: chip ngôn ngữ đang chọn gạch chân (renter.css:24); bản en giá "12,5 million".
5. Lượt 3–5 vòng 0 (so sánh, đặt lịch + Lịch đã đặt, Ai có số + Riêng tư + Hồ sơ thuê) — chỉ 2–3 lượt trước. Lượt 6 chờ s9b lên main.
6. Dọn: cây D:\TrueNest\TrueNestRUI (nhánh đã merge) có tệp chưa track .gap_s.md, .pregate_r*.txt, _norm/ — xoá khi không cần.

## Lệnh test
Từng tệp, BOT_DB_PATH tạm mới: python -m pytest -q -p no:cacheprovider tests/acceptance/renterui1 (thêm --runxfail), tests/acceptance/cb3, tests/test_share_page_layout.py, tests/test_send_parity.py, tests/test_sales_flow_fixes.py.
