# Mẫu v3: màn "Kết quả buổi xem" (`/viewings/:id/outcome`) — 29/11/2026, chờ Khanh duyệt

Mẫu vẽ tay, chưa code app. Chụp lại: `python shoot.py` (20 ảnh 390×844, mỗi màn một ảnh, sáng `-sang` và tối `-toi`). Mở tay: `outcome.html?theme=light|dark&screen=main|fresh|noshow|saved|afterno|loading|empty|error|session|list`.

Màu: không đổi. `tokens.css` là bản chép nguyên `webapp/static/v3/tokens.css` (bộ `cl`), nên không chạy lại `contrast.py`. Mọi màu đi qua token; phông tự lưu như `ui/mock-v3-schedule-2026-11-25/`.

## Ảnh
01 màn chính (2 căn đã chọn, 1 chưa) · 02 mới vào chưa chọn (nút Lưu mờ) · 03 hỏi xác nhận Khách không đến · 04 sau khi lưu · 05 sau khi ghi Khách không đến · 06 đang tải · 07 rỗng (đã có kết quả) · 08 lỗi mạng · 09 hết phiên (401) · 10 lối vào ở Lịch xem.

## Phạm vi
Buổi xem của khách TrueNest (DEAL30 D6). Buổi xem khách riêng của môi giới giữ nguyên: nút Đã xem / Ghi phản hồi bằng chữ có sẵn ở `/viewings` (bot cũng hỏi kiểu khác, `_feedback_markup`).

## Lối vào và số chạm (tính tới màn bắt đầu hành động, luật 05/11)
- Hub › Lịch xem › tab Đã xem › dòng "Chờ kết quả" mở thẳng `/viewings/:id/outcome` = 2 chạm. (Dòng này không đi qua chi tiết buổi xem, vì qua chi tiết sẽ thành 3.)
- Tin nhắc của bot mở thẳng màn: nút "Mở trong app" gắn `web_app` tới `/v3/viewings/:id/outcome` = 1 chạm từ tin nhắc.
- Từ màn này tới Ghi deal: nút đáy ở ảnh 04 mở `/deals/new` điền sẵn khách + căn (form F7 đã có).
- Một hành động chính = nút đáy tự vẽ "Lưu kết quả · n/3 căn"; nút phụ "Khách không đến" (tối đa 2 nút, luật mục A.3).

## Câu chữ lấy từ đâu
- Bốn mức Chốt / Sắp chốt / Cân nhắc / Loại, và 4 câu "đã ghi …": `reminders/feat_remind_viewings.py:67-71` (`OUTCOME_LABELS`, `OUTCOME_DONE`).
- "Khách thế nào ạ?", "Khách từ TrueNest": `reminders/feat_remind_viewings.py:102-117` (`home_question`). Nhắc 24 giờ / 72 giờ: `:167` + `db/deal_outcome.py:15`.
- Hộp hỏi Khách không đến: `broker_clients/feat_viewings.py:877`. Hỏi hẹn lại sau đó: `:848/:886`. Chặn khi đã có căn ghi kết quả: `:825`.
- "Ghi giao dịch luôn để TrueNest tính phí nhé?" + nút Ghi giao dịch: cuối `vw_outcome_home` (`broker_clients/feat_viewings.py:1227-1257`).
- Rỗng: `:1216` ("đã xử lý câu này rồi") và `:1212` ("Lịch này không còn nữa"). Lỗi mạng / hết phiên: câu chung của `webapp/static/v2/ui2.js:305-320`.
- API đã có: `POST /api/viewing/<id>/outcome` (`webapp/api_clients_deals.py:1292`), cùng luật `db/deal_outcome.py` với bot.
- Phí: `TRUENEST_FEE_RATE` mặc định 0,30 (`db/settings.py:77`), chỉ thu với khách TrueNest.

## Chỗ bot và mẫu còn khác nhau (chờ Khanh quyết)
1. Bot lưu ngay mỗi lần bấm, mỗi căn một tin. Mẫu chọn hết rồi bấm một nút Lưu (căn chưa chọn vẫn để mở, tương đương căn chưa trả lời ở bot).
2. Bot không in con số 30% ở bước này, chỉ hỏi "tính phí nhé?". Mẫu theo bot, không ghi 30%. Muốn hiện thì thêm một dòng ở ảnh 04.
3. Bot dùng đại từ anh/chị theo môi giới; mẫu dùng câu trung tính ("Bạn", "Có muốn hẹn lại…"), như các màn v3 khác.
4. Bot dùng emoji trên nút (🔑 ⏳ 🤔 👋); mẫu dùng icon nét đơn sắc (luật v3).
5. Bot: tin hỏi từng căn (`home_question`) chưa có nút "Mở trong app" (các tin nhắc khác đã có, APPLINK2). Cần thêm nút và hàm tạo đường dẫn `/viewings/:id/outcome` (`core/utils.py:36` hiện chỉ trả `/viewings/:id`).
6. Mini app hiện chưa có màn này; `/viewings` còn hiện "Đã xem / Khách không đến" cho buổi TrueNest, nên khi code phải đổi nút đó thành "Ghi kết quả" cho buổi TrueNest.
7. Ảnh căn trong mẫu là ô giữ chỗ (không có ảnh thật); khi code lấy ảnh đầu của căn như dòng căn v3.
