# Bàn giao RENTERUI-CODE (luồng khách thuê) — 12/11/2026 đêm, phiên 2

Main = acb26e46. Bot + mini app đã chạy bản này (start-all sau mỗi lần gộp).
Bàn giao trước (vẫn đúng cho phần còn lại): HANDOFF-2026-11-12-renterui-code.md.

## Đã lên main phiên này
- REDFIX 4894b6b5 (test đỏ do tải/thiếu corpus + ru_form), E2E R2 6263d06c (K22 K15 K17 K18 K38),
  TRANSCHECK 4c34cceb (post-check bản dịch: số dòng thêm, câu của dịch giả/prompt lọt, LH/Khu/Master chưa dịch, "kiệt" -> hẻm),
  K22FIX acb26e46 (ghi chú "đang chờ" lưu bảng renter_note_wait, sống qua restart).
- Đo: gói dịch cũ trên main và nhánh đều 652 đạt / 0 đỏ khi chạy cách ly (37 đỏ lần trước không tái lập: nghi dùng chung TEMP/DB với phiên song song, THIẾU BẰNG CHỨNG).
- Đo tốc độ gửi 5 căn CÓ khoá AI lúc máy rảnh: < 1 s đạt (.coord/slang/d21c-sendtime-ai-idle-2026-11-12.md).

## Còn mở
1. B3: Khanh QUYẾT 12/11 = nút "Xóa ghi chú" riêng (nút phụ); ô trống vẫn giữ ghi chú cũ (renter_debrief.py:388 COALESCE).
   Quy trình: Opus vòng 0 (xóa thật; ô trống giữ; showConfirm; bot=web) -> Sonnet code -> cổng + đột biến.
2. Lỗ hổng K22 còn lại: câu hỏi "lưu thành ghi chú hay tạo yêu cầu mới" (debrief_note_or_request, 10 phút) chỉ ở bộ nhớ; restart mất câu hỏi nhưng văn bản vào luồng nháp (không mất ngầm). Chưa hỏi Khanh có làm không.
3. K31 (10 khách song song, p95 <= 2 s): chưa dựng.
4. Câu khách từ lead RID: mới 6 thật; cần Khanh thêm lead cho lạc đề, ru/zh/ko, hỏi dữ liệu người khác.
5. Khanh: thử Telegram thật (K1–K5), tên miền cố định /s/, sao lưu DB ngoài máy (popup chọn nơi).
6. Văn phong dịch ko/zh/ru chưa người bản ngữ đọc.
7. M4: chưa chụp hết màn/trạng thái, chưa quét hex.
8. Chưa báo hai phiên (môi giới "Điều phối luồng môi giới", bảo mật "Bảo mật bot TrueNest") về TRANSCHECK + K22: cả hai đang offline. Báo khi họ online; SEC8 chạm translate? (translate.py:_anthropic đã đổi).
9. Dọn cây: TrueNestTRX, TrueNestK22, TrueNestE2E2, TrueNestREDFIX (redfix-1112), C:\tmp\red_tree, mbtree-c100 (chờ Khanh OK); cây cũ khác chưa kiểm — phiên Vệ sinh repo hỏi từng cây.

## Luật giữ nguyên
Điều phối không code/không chạy bộ dài; Sonnet code, một pytest nền một lúc, TEMP/TMP/BOT_DB_PATH thư mục C:\tmp mới; không import app ngoài pytest; không đụng TrueNestProd; commit liệt kê tệp; SĐT thật không vào git; start-all sau mỗi lần lên main; tiếng Việt; quyết định bằng popup. Mức token: ĐỐT PHÍ (12/11: 130 tr, 92 tr/giờ).

## CẬP NHẬT 13/11: B3 đã lên main 39fddf5b (mục "Còn mở" 1 xong). K22 còn lại: Khanh quyết KHÔNG sửa. transcheck xanh trên main ab5f7a42.
