# Run10 thử máy thật dữ liệu thật (07/11/2026 ~11:15-11:42 Calgary), bản 97ead0c, tài khoản 9119079238 hai vai
Công cụ: ../tg.py, web10.py (bản web8.py, SWAP đổi đường dẫn trên tunnel), DB chỉ đọc. Ảnh: run10-data/*.png. Không ghi DB, không đụng cổng/cloudflared/bot.
Lưu ý: có phiên khác dùng cùng tài khoản và phiên Telethon lúc đó (dán tin vào @truenest_bot, tạo nháp Kevin; cũng khoá session "database is locked", thử lại thì qua).

## Dữ liệu tạo (để dọn)
- rr:06f02b713243 (2PN Sơn Trà <=16tr, mr:17d255229b67, mresp:ba1cb81c0ac3 Kevin gửi tg:9bfa8e4636f0) - đã đóng.
- rr:c959c795c52c (2PN Sơn Trà <=14tr, mr:e14f2d44aab4, Kevin gửi tg:9bfa8e4636f0) - đã đóng.
- Kevin nhận 2 tin "Yêu cầu này đã đóng (...)" #3320, #3321 khi đóng hai nhu cầu trên.
- rr:9860e276b299 đã đóng (bước C). Tin khách #3323 hỏi giữ danh sách, chưa trả lời, để nguyên. send_queue 17 renter_request_ended.
- renter_page_seen có dòng cho 3 nhu cầu trên. renter_offer_skips: 0 dòng (đã hoàn tác).

## A. Bỏ qua / Hoàn tác: ĐẠT
Cách có căn chưa lịch: khách tạo nhu cầu -> Kevin mở /v2/xbroker/mr:... (gõ đường dẫn thẳng, xem lỗi 1) -> "Gửi 1 căn đề xuất".
- Bỏ qua: căn ẩn, hiện "Đã bỏ qua 1 căn ›" + "Hoàn tác"; DB renter_offer_skips có dòng ('rr:06f02b713243','tg:9bfa8e4636f0',9119079238). Mở lại trang vẫn ẩn (lưu bền).
- Hoàn tác (nút trong thanh): DB về 0 dòng, căn hiện lại. Bỏ qua rồi "Hiện lại" trong danh sách đã bỏ qua: cũng 0 dòng, căn hiện lại.
- Căn đã chốt lịch (rr:9860, trước khi đóng): bấm Bỏ qua -> 409 và chữ hiện nguyên văn: "Căn này đã có lịch xem được chốt nên không bỏ qua được." DB skips 0. Bản C2FIX hoạt động. Ảnh off_booked_toast.png.

## B. /v2/me có dữ liệu: ĐẠT (một điểm cần xác minh)
- Trước khi có đề xuất (me0.png): Hôm nay = "Có thêm căn khớp / Xem trong kho TrueNest"; Đề xuất 0; Lịch xem 0; Yêu cầu của bạn "Đang tìm"; Kho TrueNest 1; Riêng tư & hồ sơ.
- Có 1 đề xuất mới chưa mở (rr:c959, me2_new.png): Hôm nay = "Đề xuất mới / 1 căn"; Đề xuất 1 kèm chấm xanh "mới"; Lịch xem 0; Kho TrueNest 1.
- Số khớp: dòng Đề xuất 1 = trang Đề xuất "Căn 1".
- Mở Đề xuất rồi tải lại /me (me5_fresh.png): hết dòng Hôm nay và hết chấm. DB renter_page_seen ghi lúc mở trang.
- Cần xem: quay lại bằng history.back() trong trình duyệt giả lập thì hub vẫn hiện cũ ("Đề xuất mới 1 căn", me4_after.png), tải mới mới hết. Có thể chỉ là do giả lập (không có BackButton Telegram); chưa thử trên Telegram thật, nhãn: thiếu bằng chứng.
- Dòng Kho chỉ hiện khi có căn trong kho (số 1); khi đã có đề xuất, dòng Hôm nay "Có thêm căn khớp" biến mất (đúng mã: chỉ hiện khi chưa có đề xuất).

## C. Đóng nhu cầu sau khi đã xem (S5): ĐẠT theo đặc tả, có 3 điểm lệch nhỏ
Trước khi đóng (c_before-*.png): intent booked, slot 09:00 07/11 đã qua, viewing vw:6012ee70df05 vẫn status 'scheduled'.
- Thẻ khách Kevin (/v2/clients/cli:316fa6cf8ec5): "0900000000" + nút Gọi; Lịch xem 09:00 07/11 "Đã hẹn".
- Trang liên hệ của khách: "Số điện thoại 0900000000", hàng Kevin "Lịch còn hiệu lực".
- Lịch sử xem rr:9860: có căn "Căn hộ 2PN Sơn Trà / 07/11/2026 / Chưa ghi chú / Ưng" (đã có). Trang pick của Kevin: "Yêu cầu xem nhà này đã đóng." (cả trước khi đóng).
Đóng: /my -> Đóng nhu cầu -> hỏi lại (không có dòng "lịch xem sẽ bị hủy", đúng vì lịch đã qua) -> "Nhu cầu thuê đã được đóng.".
Sau khi đóng:
- Môi giới nhận đúng một tin về nhu cầu này, nguyên văn: "Khách — đã đóng nhu cầu." (#3322, kind renter_request_ended, payload {"status":"closed","name":"—"}). Không có số, không mã yêu cầu. Khớp spec mục 6 "Khách {name} đã đóng nhu cầu." (tên rỗng nên thành "—").
- Số: mất. Thẻ khách phone='' (trước 0900000000); intent confirmed_contact NULL (contact_released_at còn); thẻ hiện "Chưa có số điện thoại"; renter_requests.phone NULL, ended_at có, keep_choice NULL. Khớp spec mục 2 (mọi môi giới có thẻ mất số).
- Trang liên hệ của khách: "Số điện thoại —", "Nhu cầu đã kết thúc: không môi giới nào còn giữ số của bạn...", hàng Kevin "Môi giới này không còn số của bạn". Nhật ký giữ lại (xem T7 07/11 lúc 09:00). Khớp spec mục 3.
- Lịch sử xem vẫn còn căn "Ưng" (S5: nhật ký giữ). Khách nhận #3323 hỏi giữ danh sách (S12) sau ~1,5 phút.
Điểm lệch nhỏ (không nằm trong spec, cần chủ dự án biết):
1. Hàng Kevin trên trang liên hệ của khách vẫn ghi "Lịch còn hiệu lực" dù nhu cầu đã đóng và số đã gỡ (run9 hiện "Lịch đã huỷ" vì lịch bị huỷ). Câu mâu thuẫn với dòng "không còn số".
2. Viewing vw:6012ee70df05 vẫn 'scheduled', thẻ khách hiện "Đã hẹn" cho buổi 09:00 đã qua, và "Căn đã xem 0 / chưa đi xem" dù lịch sử khách ghi "Ưng". Không có việc nào đánh dấu buổi đã xem hoàn tất.
3. Tên rỗng thành "Khách — đã đóng nhu cầu." (chỉ khi khách không có tên; tài khoản thử).

## Lỗi/điểm lệch khác thấy khi thử
1. Kevin KHÔNG nhận tin "Có lead mới phù hợp" cho hai nhu cầu mới (không có tin trong @truenest_bot sau ~10 phút; match_notifications không có dòng; /v2/xbroker "Chưa có yêu cầu nào"), nhu cầu cũ mr:cb7f0433eee3 năm 06/11 thì có. Chưa điều tra nguyên nhân (người yêu cầu là môi giới ảo -900000001; luật requester_may_send_leads / receiver_may_get_lead trong notify_matching_brokers). Mở thẳng /v2/xbroker/mr:... vẫn gửi đề xuất được. Nhãn: chưa ai kiểm nguyên nhân.
2. Khi khách có đề xuất mới, khách không nhận tin bot nào (chỉ thấy khi mở /me). Không có đặc tả thấy trong phạm vi này; nêu để biết.
3. Đóng hai nhu cầu thử khiến Kevin nhận "Yêu cầu này đã đóng (2PN · Sơn Trà · dưới 14tr)" mỗi cái (hành vi cũ của match, bình thường).

## Không thử được
- Hoàn tác/Bỏ qua trên Telegram thật (chỉ trình duyệt 390px qua tunnel với initData thật).
- BackButton Telegram với chấm "mới" (xem mục B).
