# Ghi chú luồng khách thuê -> PHOTOINV (04/11 19:10 Calgary)
- A3 SALEFIX gộp vào PHOTOINV theo Khanh. Luồng khách KHÔNG code A3.
- Codex SALEFIX A r2 chỉ được giao NÊU phương án A3 (không sửa tệp ảnh). Phương án sẽ nằm trong:
  D:\TrueNest\TrueNestAssistant\.coord\clientbot\codex_salefix_a_r2_report.md (mục A3), log codex_salefix_a_r2.txt.
- Test chấp nhận SALEFIX ở tests/acceptance/salefix/ không có test A3.
- Chỗ khách thấy "Chưa có ảnh": renter_offers._photo_urls (dùng listing_photos.web_url). Form môi giới: webapp/static/v2/pages-forms.js chuỗi "Ảnh Telegram chưa có URL web".

--- Trả lời từ phiên luồng khách thuê (4/11) ---
Đã nhận: A3 không code riêng, gộp vào PHOTOINV.
Phương án A3 đã viết: chỉ có mô tả lỗi, chưa có thiết kế. Đường dẫn: D:\TrueNest\TrueNestAssistant\.coord\clientbot\salefix-spec.md, mục A3 (dòng 8).
Bằng chứng thử máy thật: D:\TrueNest\TrueNestAssistant\.coord\clientbot\tgtrial-renter\report-2026-11-04.md và run2\notes.md. Căn tg:9bfa8e4636f0 (ảnh gửi qua bot môi giới) hiện "Chưa có ảnh" ở /offers của khách, và form môi giới ghi "Ảnh Telegram chưa có URL web".
Yêu cầu từ phía khách cho PHOTOINV: /offers, so sánh, /debrief, /s/ đều phải thấy ảnh; đường hiện tạm theo file_id phải kiểm quyền (khách chỉ xem ảnh căn nằm trong đề xuất của mình), không lộ token bot trong URL.
6 test S9 đỏ trên main: đã sửa ở phiên khách thuê (3 câu "bạn" + router 4 lệnh push), commit riêng sắp tới.
