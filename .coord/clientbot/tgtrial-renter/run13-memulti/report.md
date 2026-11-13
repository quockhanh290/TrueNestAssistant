# Run13 ME-MULTI + CONTACTLOG + dọn dữ liệu (07/11/2026, Calgary 21:11-21:27 = VN 11:11-11:27 08/11), main 9b7e4eb
Công cụ: tg.py, run10-data/web10.py (SWAP đổi đường dẫn; mở mini app bằng initData thật, 390px). Ảnh: a*.png, b*.png, c*.png, d*.png, e*.png, f_*.png.
Hạn chế chung: trình duyệt giả lập, không có BackButton Telegram thật, không đổi sáng/tối được. Hộp xác nhận showConfirm của Telegram không có trong giả lập nên tôi gán trả lời "Đồng ý" bằng js trước khi bấm nút (nút vẫn là nút thật của app).

## A1 ME-MULTI: ĐẠT (đã xác minh, trừ hai mục ghi rõ)
- 21:12 Calgary: /v2/me có bộ chọn, tiêu đề "Chọn yêu cầu", dòng phụ "Sơn Trà · 2PN · ≤ 15 triệu", "3 đang mở". Mở ra 3 lựa chọn đúng ba nhu cầu (a6380 đang chọn, 4cad, ed4703). Ảnh a1_me.png, a2_open.png.
- Chọn Hải Châu studio (ed4703): Hôm nay (Buổi xem thế nào?) biến mất, Đề xuất 1 -> 0, dòng Kho TrueNest biến mất; còn Lịch xem 0, Yêu cầu, Riêng tư. Ảnh a3_hc.png. Dòng đổi theo nhu cầu: ĐẠT.
- Mở trang con Đề xuất ("Chưa có đề xuất nào") rồi history.back(): về hub vẫn đúng Hải Châu (a3_back.png). Tải lại trang: vẫn Hải Châu; localStorage tn.me.request=rr:ed4703d9d47d (a3_reload.png). ĐẠT. Nhãn: Back bằng history.back trong giả lập, BackButton Telegram thật = thiếu bằng chứng.
- Chụp tối: không làm được = chưa ai kiểm trên máy thật. Ghi nhớ lựa chọn qua phiên Telegram mới (CloudStorage/pref): thiếu bằng chứng (chỉ thấy localStorage trong trình duyệt giả lập).

## A2 CONTACTLOG: ĐẠT với 1 điểm cần quyết (đã xác minh)
- Hub -> Riêng tư & hồ sơ: dòng "Ai giữ số của bạn" (số 1) -> trang "Ai có số của bạn" (b1_priv.png, b2_contacts.png).
- Mẫu duyệt: số hiện đủ ("Số điện thoại 0900000666 · mở khi môi giới chốt giờ"); một dòng mỗi môi giới (Kevin, căn, "xem CN 08/11 lúc 10:00", "Nhận lúc 00:00, 08/11", nhãn SĐT + Đã xem). Đối chiếu DB (ro): renter_contact_intents rr:a6380 = 1 dòng (booked, Kevin, contact_released_at 00:00:34 VN) khớp 1 dòng; rr:4cad = 1 dòng, trang hiện 1 dòng 0900000555, "Nhận lúc 23:56" khớp. ĐẠT.
- Lối vào 2: (a) bot /my có nút "Ai đã nhận liên hệ" cho a6380 và 4cad, KHÔNG có cho ed4703 (chưa gửi giờ) đúng luật; (b) trang lịch /v2/schedule/rr:a6380 có link "Ai có số của bạn ›" mở đúng trang (c1_sched.png, c2_from_link.png). ĐẠT. Chưa kiểm: câu báo trên nút "Gửi lịch rảnh" (cần nhu cầu chưa gửi giờ; ed4703 chưa thử) = chưa ai kiểm.
- Ghi nhận cho Khanh: cùng một trang có 3 tên: nút bot "Ai đã nhận liên hệ", dòng hub "Ai giữ số của bạn", tiêu đề trang "Ai có số của bạn". Dòng 4cad hiện "Căn hộ 2PN Sơn Trà · Căn hộ 2PN Sơn Trà" (2 căn trùng tên). Không thấy chữ "mở lại lần N" vì không có ca mở lại.

## A3 /v2/me lúc rỗng: chưa ai kiểm trên máy thật (tài khoản duy nhất 9119079238 luôn có nhu cầu mở).

## B0 sao lưu
D:\TrueNest\backup\broker_bot-pre-cleanup-20261107-2117.db (1.306.624 byte = bằng DB gốc; integrity_check = ok; tạo bằng backup API nguồn mode=ro).

## B2 đã làm (bằng bot / app, không ghi DB bằng lệnh)
- Đóng nhu cầu rr:a6380 và rr:4cad: sales bot /my -> Đóng nhu cầu -> Đồng ý đóng; hỏi giữ danh sách -> "Không giữ" cả hai. DB: closed, ended_at có. (rr:ed4703 để nguyên.)
- Huỷ buổi vw:ab0f78f2b504: bot môi giới, tin nhắc #3622 -> Huỷ lịch (hai bước). DB: cancelled.
- Xoá căn tg:e52083e745aa: mini app chi tiết căn -> trạng thái -> Xoá tin. DB: status 'deleted' (mềm, dòng còn). tg:9bfa8e4636f0 không đụng.
- Thẻ khách cli:b67f44dffd45, cli:2c9fa9a4720f: app có "Huỷ khách" (chuyển Đã huỷ, giữ dòng); đã bấm cả hai. Phone đã rỗng từ lúc đóng nhu cầu.

## B3 trước/sau (DB, đếm dòng; không dòng nào bị xoá cứng)
| mục | trước | sau |
| tg_listings (tổng / status deleted) | 23 / 0 | 23 / 1 |
| renter_requests (tổng / chưa đóng) | 12 / 3 | 12 / 1 (ed4703) |
| viewings (tổng / scheduled) | 7 / 4 | 7 / 3 |
| clients (tổng / cancelled) | 18 / 9 | 18 / 13 |
| match_requests, match_responses, renter_shortlist, renter_availability, renter_contact_intents, renter_debrief, renter_debrief_closed, renter_offer_codes, renter_page_seen, reminder_log | không đổi | không đổi |
| renter_message_queue / send_queue / tg_events | 39 / 19 / 96 | 42 / 21 / 97 (tin báo sinh ra khi đóng) |
Lưu ý số: clients cancelled tăng 4 chứ tôi chỉ bấm 2 (thiếu bằng chứng nguyên nhân: có thể phiên khác đang chạy hoặc đóng nhu cầu tự huỷ thẻ; chưa tra).

## CẦN KHANH QUYẾT (chưa dọn được)
1. Buổi vw:95d14f8f21ed vẫn 'scheduled': trên /v2/viewings nó hiện "Đã xem" với nút "Ghi phản hồi", không có "Huỷ lịch"; bot không có tin nhắc cho nó. Không cách nào huỷ qua bot/app. Đồng thời vw:6012ee70df05, vw:aaf9ece4ed16 cũng còn scheduled từ các run trước (không thuộc danh sách).
2. Xoá thật dòng: app không xoá cứng căn (chỉ 'deleted'), thẻ khách (chỉ 'cancelled'), buổi xem (không bao giờ xoá). Muốn xoá hẳn phải ghi DB trực tiếp.
3. Còn lại các dòng đi kèm hai nhu cầu đã đóng: match_requests mr:5af529604078/mr:0b6e41b20f07 (open?), match_responses, renter_shortlist, renter_offer_codes, renter_debrief 5 dòng, tg_events/hàng tin: không có thao tác app/bot nào xoá, để nguyên.
4. Thẻ khách cli:316fa6cf8ec5, cli:ad13b662c529 (run6/9/10) không có trong danh sách, để nguyên. Căn tg:9bfa8e4636f0 và rr:ed4703d9d47d để nguyên theo lệnh.
5. Tin trong @truenest_bot #3601-3608, @Truenest_sales_bot #3597-3607 và các tin mới: để nguyên.
