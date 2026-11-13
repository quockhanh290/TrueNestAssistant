# Run12 dựng dữ liệu S9ONE (07/11/2026 ~09:36-09:58 Calgary), tài khoản 9119079238 hai vai
Tất cả qua thao tác bot/mini app (tg.py, run10-data/web10.py, run6/r.sh); không ghi DB bằng lệnh. DB chỉ đọc xác nhận. Ảnh: run12-s9one/*.png.

## Buổi X (2 căn, thử "Căn tiếp ›" ở căn đầu, "Xong" ở căn cuối, tin kết, tin báo môi giới)
- Nhu cầu rr:4cad0e30ee10 (2PN Sơn Trà <=16tr, vào ở 25/11), match mr:5af529604078, SĐT khách nhập 0900000555.
- Căn: tg:9bfa8e4636f0 (12tr, có sẵn) + tg:e52083e745aa (14tr, TẠO MỚI: ảnh+tin gửi @truenest_bot, form bổ sung cọc 1 tháng, thuê tối thiểu 6, không nuôi thú).
- Viewing vw:ab0f78f2b504, client cli:b67f44dffd45, status scheduled, listing_ids = 2 căn trên (xác nhận DB).
- Giờ hẹn: 09:00 VN CN 08/11 = 02:00 UTC = 19:00 Calgary T7 07/11. Tin hỏi dự kiến 10:00 VN = 20:00 Calgary (03:00 UTC).

## Buổi Y (1 căn, thử tự đóng 120 giây và đóng một phần sau 2 giờ)
- Nhu cầu rr:a6380b66e12b (2PN Sơn Trà <=15tr, vào ở 26/11), match mr:0b6e41b20f07, SĐT khách 0900000666.
- Căn: Kevin gửi 1 căn (bỏ chọn căn 14tr; theo trang đã chọn là tg:9bfa8e4636f0 12tr; DB match_responses chưa đối chiếu).
- Viewing vw:95d14f8f21ed, client cli:2c9fa9a4720f, scheduled, listing_ids ["tg:9bfa8e4636f0"] (xác nhận DB).
- Giờ hẹn: 10:00 VN 08/11 = 03:00 UTC = 20:00 Calgary 07/11. Tin hỏi dự kiến 11:00 VN = 21:00 Calgary. (Dùng 10:00 vì 09:00 đã bị X giữ.)
- Lưu ý: cùng một căn tg:9bfa8e4636f0 nằm trong cả hai buổi.

## Dữ liệu tạo (để dọn)
- tg:e52083e745aa (căn mới, submitted); rr:4cad0e30ee10, rr:a6380b66e12b (đang mở, kèm shortlist, renter_asked/mresp của 2 match); mr:5af529604078, mr:0b6e41b20f07; vw:ab0f78f2b504, vw:95d14f8f21ed; cli:b67f44dffd45, cli:2c9fa9a4720f (thẻ khách, có số 0900000555/0900000666).
- Tin trong @truenest_bot #3601-3608 (nhập căn, "Đã lưu căn", 2 tin "Khách đã chọn..."), @Truenest_sales_bot #3597-3607.
- Không đụng rr:ed4703d9d47d (Studio Hải Châu, đã có từ trước) và 3 căn khác. Chưa gặp "database is locked" ở lượt cuối.
- Để nguyên: không đóng nhu cầu nào, không bấm gì trên tin hỏi.
## Việc chưa làm / lưu ý
- Thẻ shortlist ở trang offers lưu bền theo nhu cầu (bấm lần hai là bỏ chọn); X đang chọn đủ 2 căn.
- Chưa mở lại viewings qua bot /viewings để đối chiếu giờ hiển thị.
