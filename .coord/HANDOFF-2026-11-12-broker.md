# Bàn giao luồng môi giới — 12/11/2026 (đóng băng code)

Main và Prod: c5002f5 (SEC7 của phiên bảo mật nằm trên d47fb9e; start-all xong, /api/health ok). Trên c5002f5: tail4+dupcmp+readfix4+canxem+dupfix = 339 passed, 0 đỏ. Luồng môi giới ĐÓNG BĂNG code từ đây; chỉ sửa lỗi chặn.

## Đã gộp 12/11
- DUPFIX e671af5, READFIX4 cc80f42, PHOTOFIX2 aca2d3b, SQLITEBLOCK 24a5b42.
- TAIL4 fb18cd8: "Tầng N: phòng" → tầng trống; demand_ai cắt số PN không bằng chứng (0/39 cắt sai); câu trùng stale được hỏi lại theo ảnh (Khanh Q2).
- DUPCMP 1e77e95 + font d47fb9e: màn Cần xem → Tin trùng so sánh tại chỗ (mẫu ui/mock-dupcompare-2026-11-12, Khanh duyệt).

## Số đo cuối
- Bộ đầy đủ trên 1e77e95: 17280 passed / 26 đỏ → chạy lại tuần tự còn 2: font (sửa d47fb9e), e7 (phiên bảo mật, SEC7).
- S2CFAST máy rảnh d47fb9e: tap p95 0,17 s ở 10/50 người (ĐẠT 2 s); 100 người 2,6/3,6 s (TRƯỢT, chờ hàng 0,5–1,3 s, phần còn lại chưa tách).

## Còn mở (không phải code)
1. Khanh thử Telegram thật: màn Tin trùng (76 câu trùng mở, tự hết hạn ~15:35 VN 13/11), nút gửi căn cho khách không báo 2 lần, RENTEDMSG, qrented.
2. ĐÃ XONG: SEC7 lên main c5002f5, e7 xanh (intake2_r3 + font: 68 passed). Phiên bảo mật lượt sau sẽ sửa db/paste_drafts.py:437-466 (tin lạc đề gõ tay sau ảnh bị gộp vào bài) — họ hỏi trước khi đụng; đóng băng: chỉ nhận nếu là lỗi chặn.
3. VPS: Khanh chạy scripts/ops/probe_vps.sh (thay <ACCOUNT>); chấm RAM ≥3 GB, đĩa ≥20 GB, p95 <500 ms 0 lỗi, Telegram token giả 401.
4. Trên VPS: scripts/ops/measure_slow.py (DB chậm, Khanh Q3) + scripts/dev/concur_load.py --all có thêm bộ đếm chờ giới hạn 30 tin/s (Khanh: để sau).

## Lệnh
- Deploy: git -C D:\TrueNest\TrueNestProd checkout -q --detach main; .\start-all.ps1; GET http://127.0.0.1:8080/api/health
- Cây còn lại có thể dọn: TrueNestTAIL4, TrueNestDUPCMP, TrueNestFPMAIN (đã gộp hết).
