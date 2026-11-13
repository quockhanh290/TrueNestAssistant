# Bàn giao luồng khách thuê — khung bot sale v3 (02/11/2026, giờ Calgary ~19:30)

## Nguồn
- Khung v3 đầy đủ: .coord/clientbot/framework-v3-2026-10-31.md (63.630 ký tự, mục 0–10).
- Bảng khoảng trống: .coord/clientbot/framework-v3-gap.md (63 mục: 8 đã có, 16 một phần, 8 lệch, 29 chưa có, 2 chưa kiểm).
  SAI CẦN SỬA trong bảng: Ý 2.1 ghi "điểm số chưa có" — sai, đã có listing_quality thang 100 (db/listing_rules.py).
- Quyết định Khanh 2/11: memory project-framework-v3-decisions-02-11.md (S3, S7, ẩn danh, nguồn số, tiền).

## Cập nhật 3/11
- LEADPRIO xong: main cad8614, deploy 04:13 Calgary (1 bot + 1 webapp, Prod=main, /v2/ 200, bảng lead_rounds có). Ghi chú để sau trong project-todo-khanh.
- MKT30: phiên khác đã viết spec + test (memory project-mkt30-decisions-02-11); phiên này không làm trùng. Số đo kiểm chéo: .coord/clientbot/mkt30-measure.md.
- Kế tiếp của luồng này: CONTACTLOG (dựng mẫu 390px cho Khanh duyệt).

## Đang chạy (cũ, 2/11)
- LEADPRIO r1: Codex trong cây D:\TrueNest\TrueNestLP (detached main 3d62fa9), báo cáo .coord/clientbot/codex_leadprio_r1.txt.
  Xong thì: tìm "usage limit" trong báo cáo (có = DỪNG, báo Khanh); đo bằng chạy tests/acceptance/leadprio trong cây LP
  (vòng 0: 21 đỏ / 6 xanh trên e262a84); git status cây LP đối chiếu spec mục 5; cổng máy rồi cổng chốt Opus đề hẹp.
  Đặc tả: .coord/clientbot/spec-leadprio.md (mục 10 = trả lời của Khanh). Test: tests/acceptance/leadprio (chưa track ở main, đã chép sang cây LP).

## Hàng chờ (thứ tự)
1. LEADPRIO (trên).
2. MKT30: số thị trường theo ô yêu cầu, cửa sổ 30 ngày, n + mốc ngày, market.py + kho Nhà Tốt (nhatot-evidence.db). Chưa có vòng 0.
3. CONTACTLOG: trang "Ai đã nhận liên hệ của tôi" + câu báo 1 dòng trước khi gửi giờ rảnh (khung Ý 4.4). cb3fix đã lên main (3d62fa9) nên hết vướng router.js. Cần mẫu 390px Khanh duyệt trước khi code.
4. Sau: S9 hỏi khách sau buổi xem (phần không dính mục 4), S8 pack 2 nhịp, S3b thẻ chi phí thật, giá thấp nhất cụm trùng (chờ luật "cùng một căn").

## Chưa chốt — không dựng
Mục 4/4B/4C/S9b/2C; Ý 1 nhắn ngược người đăng lead (lệch quyết định 19/10, 30/10); Ý 3 lưu nguồn forward (lệch BROKERFIN 1/11); Ý 2.1 cổng điểm chặn cứng lúc nộp căn (lệch "1 ảnh là đăng").

## Ràng buộc
Không đụng broker_bot.db thật, cổng 8765, cloudflared, TrueNestProd; không start-all; không push/deploy khi chưa được yêu cầu; commit theo danh sách tệp. Hạn mức Claude ĐỐT PHÍ.

## Ghi chú để sau của LEADPRIO (cổng Opus 3/11)
- Form gửi căn mở trước tin lead đầu không báo trước mà bấm gửi có thể bị chặn (có câu giải thích).
- Yêu cầu đang mở trước deploy không có dòng lead_rounds; quyết định cửa sổ tính lại ở lần gửi căn.
- Chữ "30 phút" viết cứng trong lead_priority.py:178, :227.
- Miễn so byte trong test_compare_more ~362-371 nên siết (i1 == branch + 1); lift_to_50 có thể che test "trường trống".
- Chạy leadprio chung tiến trình với intake2gap: 1 test intake2gap đỏ (nhiễu trạng thái test, chạy riêng xanh).
