# Đi thử luồng môi giới trên staging — 16/11/2026 (chỉ đọc + thử, không sửa code)
Cách đo: Telegram Web (tài khoản Kevin) + script đo giây từ lúc bấm Gửi/nút tới tin bot đầu tiên. Pane trình duyệt bị ẩn một phần phiên → giây có sai số ±1s. Tin dùng: tin RID thật đã che số (`.coord/tgtrial/rid50/cases_masked.jsonl`, ca 8, 24). Ảnh trong thư mục này (01–06).

## Bảng tình huống (chạm = số lần bấm nút/gõ tính từ khi bắt đầu; giây = tới tin bot đầu)
| # | Tình huống | Chạm | Tin bot | Giây | Vấn đề |
|---|---|---|---|---|---|
| 1 | /start + onboarding người mới | 4 (SĐT, anh/chị, tên) | 5 | 3,6 / 3,8 / 1,6 | Bài dán đầu tiên bị nuốt làm "SĐT" (V1) |
| 2 | Dán tin chữ Zalo (RID ca 24) | 1 | 2 | 3,9 (tin thứ hai ~7,9) | Hai tin nói cùng một ý (V4) |
| 3 | Dán lần hai đúng tin đó | 1 | 2 | 3,9 (~7,8) | Không báo "đã dán rồi" (V5) |
| 4 | Dán tin 2 giá Việt/nước ngoài (ca 8) | 1 | 2 | 3,7 (~6,8) | Nhận đúng, ghi chú giá ở cuối tin 2 — ổn |
| 5 | Xem danh sách căn (Quản lý căn → Danh sách) | 2 | 2 | 2,0 / **5,5** | 14 căn, 5/trang, 12 nút; nháp lẫn căn thật (V3) |
| 6 | Chi tiết căn | 1 | 1 | 3,1 | Tin 29 dòng/698 ký tự, nhãn "Availability" tiếng Anh (V3) |
| 7 | Sửa giá | 5 nút + 1 gõ (Quản lý căn→Danh sách→Chi tiết→Sửa→Giá→gõ) | 2 | 6,3 / 3,9 | Tốt: có "Giữ nguyên"; nhưng 5 chạm trong bot |
| 8 | Báo đã thuê | 1 (từ chi tiết) | 1 | 2,5 | Tốt, không hỏi xác nhận, có "Đánh dấu còn trống" lùi lại; xem V6 |
| 9 | Thêm khách (dán 1 tin) | 4 nút + 1 gõ | 5 | 2,7 / 3,7 / 2,7 | Hiểu sai tên + mất khu (V2); hỏi thêm "yêu cầu đặc biệt" dù đã dán sẵn |
| 10 | Gửi căn cho khách (từ ghép trống) | 3 (Xem tất cả → Xong → tin soạn) | 2 | 2,2 | Tin gửi khách lẫn lỗi (V2) |
| 11 | Mở mini app từ nút Menu | 1 | 0 (webview) | trống ở giây 4, hiện ≤12 | Chỉ đo được 1 lần (V7) |
| 12 | /huy + /menu | 2 | 2 | 3,7–3,9 | /huy không dọn tin đang giữ (V8) |

Đối chiếu: 12 dòng; tổng chạm dòng 9 = 4+1, dòng 7 = 5+1 khớp số nút liệt kê. Mọi lệnh gõ chữ trả lời 3,65–3,9s (rất đều) còn bấm nút 1,0–2,7s: độ đều bất thường → nghi cách đo (độ trễ gửi của Telegram Web + nhịp quét 200ms) HOẶC một độ trễ cố định trong bot; **chưa tách được** (thiếu bằng chứng). Chỉ tin so sánh tương đối "chữ chậm hơn nút ~1,5–2s". Dòng 5 (5,5s) và 7 (6,3s) là hai số cao nhất.

## Top 5 chỗ vướng (xếp theo ảnh hưởng)
1. **V1 — Người mới dán tin đầu tiên → bot lấy SĐT trong tin làm SĐT của môi giới rồi bỏ tin** (đã xác minh, ảnh 01: sau khi chọn "Dùng tên Telegram" bot không xử lý lại tin). Môi giới thật phải dán lại; số trong tin cũng có thể không phải số của họ.
2. **V2 — Hiểu sai tin khách rồi đẩy sang tin gửi khách** (đã xác minh bằng chữ bot): "Khách John Smith" giữ chữ "Khách" thành tên → tin soạn cho khách mở đầu "Chào Khách John Smith!"; "Sơn Trà **hoặc Mỹ An**" chỉ còn Sơn Trà; "ngân sách 15 triệu" thành "dưới 15tr"; tin gửi khách có "Gần biển, Gần biển Mỹ Khê" lặp. Mô tả "anh/chị" vì chưa rõ giới.
3. **V3 — Danh sách căn + chi tiết quá nặng** (đã xác minh, ảnh 02/03): nháp "?/tháng" xếp lẫn căn thật, mỗi dòng "👀 0 | nháp" khó hiểu, 12 nút trên 5 căn, nút "➡️" không chữ; chi tiết căn nháp dài 29 dòng, kèm 10 nút và nhãn "Availability" lẫn tiếng Anh.
4. **V8 — Muốn "sạch" không dọn được bằng /huy** (đã xác minh, ảnh 05): sau /huy "Đã hủy rồi nhé" nhưng /menu vẫn "11 tin chờ"; phải bấm từng nút "Huỷ bài này" ở tin cũ; ba lần tôi bấm không thấy xác nhận → **chưa xác minh được số tin giữ còn lại sau dọn**. Số "tin chờ" cũng nhảy 9→10→9→11 không giải thích được (thiếu bằng chứng nguyên nhân).
5. **V4/V5 — Dán chữ không ảnh: 2 tin bot gần trùng ý + không báo dán trùng** (đã xác minh): "Em nhận bài rồi! Đang đợi ảnh…" rồi tin "Em đã giữ bài… gửi ảnh…"; tin thứ hai đến sau ~4s; dán lại đúng tin cũ vẫn trả y hệt, không hỏi "đã dán rồi".

Phụ (đã xác minh): V6 — bấm Đã cho thuê rồi "Đánh dấu còn trống" khiến căn **nháp** thành "đang trống" (trạng thái đổi ngoài ý muốn); V9 — chính tả lẫn: "Hủy" / "Huỷ", "hủy"; V10 — nút "Danh sách khách" cho người đã có khách lại hiện màn giới thiệu lần đầu "Bắt đầu →", "Để sau" thì nhảy về trang chính; V11 — tiêu đề chọn tin "1. 1PN · Sơn Trà · 1PN" lặp "1PN".
V7 — mini app: lần đầu trống tới ≥4s, hiện đủ (Hôm nay/Khách cần căn/5 dòng, ảnh 06) trong ≤12s; mở lại lần hai không lên (thiếu bằng chứng, có thể do thao tác của tôi).
Không thấy nút bị cắt chữ (script đo scrollWidth: 0 nút cắt). Nhưng "kết quả không cắt" chỉ trên khổ 800px; khổ điện thoại chưa đo.

## Cần máy thật / không dựng được trên web
- Forward tin kèm ảnh, ảnh lẻ rồi gõ mô tả, album nhiều ảnh (V4 phần ảnh: tôi không gửi được ảnh RID thật từ pane; ảnh tạo giả sẽ làm hỏng luật so trùng — nên bỏ qua). Hai ca này cần máy thật hoặc runner Telethon `scripts/dev/tgtrial`.
- Bàn phím che ô nhập / nút đáy khi gõ, `tel:`, vùng tai thỏ, vuốt cạnh, rung, mini app khổ điện thoại.
- Ca không chạy: hỏi lại khi tin trùng ảnh (cần ảnh), thông báo "tin chờ" tự đến (chờ thời gian).

## Dọn staging (chưa sạch hoàn toàn — báo Khanh)
- Đã trả lại: giá căn 1PN Sơn Trà về 25tr (căn này giờ "đang trống" thay vì nháp, xem V6).
- Còn lại: khách "Khách John Smith" (tôi tạo, chưa xoá được từ bot); 2 tin giữ chờ ảnh (Hòa Xuân 40tr, An Hải Bắc 18tr) và 5 nháp cũ; số "11 tin chờ" chưa về 0.
- Giữ nguyên công cụ đo: script nằm trong trang, mất khi tải lại; không lưu tệp code.
