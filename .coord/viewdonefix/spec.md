# VIEWDONEFIX — buổi khách đã trả lời S9 rời nhóm "Chưa ghi kết quả"

Viết 07/11/2026, nhánh `viewdonefix` (từ main `f66b985`). Test chấp nhận: `tests/acceptance/viewdonefix/` (R21).
Nguồn: run11 mục A (`.coord/clientbot/tgtrial-renter/run11-viewdone/report.md`).

## Lỗi (đã xác minh bằng test đỏ trên f66b985)
- `db/viewings.viewings_overview` xếp buổi vào `awaiting_feedback` theo `status='scheduled'` + chưa có feedback,
  không xét `viewing_state`; buổi khách đã trả lời (state `done`) vẫn ở đó, trên web lẫn bot.
- `pages-lists.js` vẽ nhóm 'await' bằng chữ cứng: "· đã qua giờ hẹn", pill "Chưa có kết quả", nút "Khách không đến".
- Nhóm "Đã qua" của trang chỉ lọc theo `status`, nên buổi `scheduled` + state `done` không có chỗ đúng.

## Luật (chủ dự án chốt popup 07/11; thay một ý "Ngoài lượt" của VIEWDONE mục 1)
1. `viewings_overview`: buổi `viewing_state == 'done'` (khách trả lời có căn khác "Không xem được") **không** vào
   `awaiting_feedback` mà vào `past`. Chưa trả lời / mọi căn "Không xem được": vẫn `awaiting_feedback`, nhãn
   "Đã qua giờ hẹn". Buổi môi giới đã bấm Đã xem: như cũ. Tính lúc đọc, không ghi DB.
2. Buổi khách đã trả lời mà môi giới chưa ghi (cột lưu `scheduled`, chưa feedback): nhãn "Đã xem"; môi giới VẪN ghi
   phản hồi được ở cả hai nơi: bot `/viewings` liệt kê nó với nhãn "Đã xem" và nút "Nhập feedback" (`vw:fb:<id>`, mở
   luồng phản hồi như buổi thường); web có hành động `data-vw="done"` (chữ "Ghi phản hồi" hoặc "Đã xem", mở bảng phản
   hồi). Không có "Khách không đến", "Đổi giờ", "Huỷ lịch" cho buổi đó.
3. Bot = web: tập buổi của bot = sắp tới + chờ xác nhận + `awaiting_feedback` + buổi ở luật 2; cùng nhãn.
4. Trang `/v2/viewings`: buổi luật 2 nằm ngoài "Chưa ghi kết quả" (gợi ý nhóm "Đã qua"), pill là `status_label` của
   máy chủ, không chữ cứng "Chưa có kết quả" / "đã qua giờ hẹn".
5. Nhắc phản hồi (quyết định b 07/11): `unfeedbacked_viewings`, `due_feedback_viewings` vẫn tính buổi khách đã trả lời
   mà môi giới chưa ghi; dừng khi môi giới ghi. Đo trên f66b985: hai hàm chỉ lọc SQL theo `status='scheduled'` + chưa
   feedback, nên đã đúng (test đối chứng xanh); không được sửa theo hướng làm chúng đọc `viewing_state`.

## Tệp được sửa
`db/viewings.py` (`viewings_overview`), `feat_viewings.py` (`_viewing_records`/`_viewings_list`, `vw_card` nếu cần),
`webapp/static/v2/pages-lists.js`, `webapp/api_clients_deals.py` chỉ nếu cần. Giữ đoạn `v.status_label || v.status_vi`
(`tests/test_miniapp_u1b2.py` đọc nguồn). Không sửa `write_core.py`, test cũ.

## Tự áp
1. Ở `vw_card` của bot, buổi luật 2 cũng có "Nhập feedback" và không có "Huỷ lịch" (chưa có test, nên làm cho khớp).

## Kiểm khi nộp
Bốn tệp `test_viewdonefix_*.py` xanh, chạy từng tệp với `BOT_DB_PATH` mới trong `_e2e_run`. R26: `tests/acceptance/viewdone/`, `tests/test_viewing_parity.py`, `tests/test_miniapp_u1b2.py`, test Hôm nay/menu.
