# VIEWDONEFIX — buổi khách đã trả lời S9 rời nhóm "Chưa ghi kết quả"

Viết 07/11/2026, nhánh `viewdonefix` (từ main `f66b985`). Test chấp nhận: `tests/acceptance/viewdonefix/` (R21).
Nguồn: run11 mục A (`.coord/clientbot/tgtrial-renter/run11-viewdone/report.md`).

## Lỗi (đã xác minh bằng test đỏ trên f66b985)
- `db/viewings.viewings_overview` xếp buổi vào `awaiting_feedback` theo `status='scheduled'` + chưa có feedback,
  không xét `viewing_state`; buổi khách đã trả lời (state `done`) vẫn ở đó, trên web lẫn bot.
- `pages-lists.js` vẽ nhóm 'await' bằng chữ cứng: "· đã qua giờ hẹn", pill "Chưa có kết quả", nút "Khách không đến".
- Nhóm "Đã qua" của trang chỉ lọc theo `status`, nên buổi `scheduled` + state `done` không có chỗ đúng.

## Luật (thay một ý "Ngoài lượt" của VIEWDONE mục 1)
1. `viewings_overview`: buổi có `viewing_state == 'done'` (khách trả lời có căn khác "Không xem được") **không** vào
   `awaiting_feedback` mà vào `past`. Buổi chưa trả lời hoặc mọi căn "Không xem được" vẫn ở `awaiting_feedback`
   (state `past`, nhãn "Đã qua giờ hẹn"). Buổi môi giới đã bấm Đã xem: như cũ.
2. `/api/viewings` và bot `/viewings` cùng đọc overview đó: bot không còn liệt kê buổi khách đã trả lời (danh sách bot
   = chờ xác nhận + chờ phản hồi + sắp tới), web scope=past/all liệt kê nó một lần với state `done`, nhãn "Đã xem".
3. Trang `/v2/viewings`: buổi state `done` nằm ngoài "Chưa ghi kết quả" (gợi ý: nhóm "Đã qua"), pill là
   `status_label` của máy chủ qua `vwStatusPill`, không có chữ cứng "Chưa có kết quả" / "đã qua giờ hẹn".
4. Tính lúc đọc, không ghi DB, không migrate.

## Tệp được sửa
`db/viewings.py` (`viewings_overview`), `webapp/api_clients_deals.py` chỉ nếu cần, `webapp/static/v2/pages-lists.js`
(trang /viewings). Giữ nguyên đoạn `v.status_label || v.status_vi` (test `tests/test_miniapp_u1b2.py` đọc nguồn).
Không sửa `feat_viewings.py`, `write_core.py`, test cũ.

## Tự áp
1. Nút cho buổi khách đã trả lời trên web: **giữ** hành động `data-vw="done"` (mở bảng phản hồi, chữ có thể là
   "Đã xem" hoặc "Ghi phản hồi"), **bỏ** "Khách không đến", "Đổi giờ", "Huỷ lịch". Lý do: VIEWDONE 7.5 nói luồng môi
   giới bấm Đã xem vẫn chạy trên buổi này; bot sau sửa không còn liệt kê buổi đó, nên web là lối duy nhất để môi giới
   ghi phản hồi của mình (Khách thích / nhận xét) và chuyển cột lưu sang `done`. "Khách không đến" trái với câu trả lời
   của khách nên bỏ.
2. Nhắc phản hồi (`unfeedbacked_viewings`, `due_feedback_viewings`) ngoài lượt, giữ nguyên.

## Câu hỏi còn mở
- Nhắc phản hồi của bot vẫn có thể nhắc buổi khách đã trả lời (chưa đo). Ghi lại, không sửa trong lượt này.
- Bot không còn nút "Nhập feedback" cho buổi đã trả lời; web còn. Chủ dự án có muốn bot giữ không?

## Kiểm khi nộp
Ba tệp `test_viewdonefix_*.py` xanh, chạy từng tệp với `BOT_DB_PATH` mới trong `_e2e_run`. R26: `tests/acceptance/viewdone/`, `tests/test_viewing_parity.py`, `tests/test_miniapp_u1b2.py`, test Hôm nay/menu.
