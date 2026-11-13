# Run9 S5 đóng nhu cầu (07/11/2026 ~09:29-09:37 Calgary), tài khoản 9119079238 hai vai, đọc DB chỉ đọc
Công cụ: tg.py, run6/web3.py (mở thẳng 8080, SWAP), run6/r.sh. Ảnh: run9-s5close/*.png.

## Dữ liệu tạo (để dọn)
- Nhu cầu chính rr:968301ab7e48 (2PN Sơn Trà <=16tr, vào ở 25/11, SĐT 0900 000 321 - số chưa dùng trước đó, DB không có chỗ nào chứa nữa). Đã đóng.
- match mr:d7a515a9ac0b; phản hồi mresp:2baa2ccb5d73 (renter_asked=1); căn dùng lại tg:9bfa8e4636f0 (cũ); renter_shortlist của rr:9683...
- Lịch vw:2bc338ea37e8 (13:00 09/11, cancelled); thẻ khách cli:ad13b662c529 (môi giới Kevin, phone nay rỗng, tên rỗng).
- Nhu cầu thừa rr:6e022b253ad8 (1PN Hải Châu, tạo nhầm vì kho không có căn khớp; không có số, mr:465fe1f354ae) - đã bấm Đồng ý đóng cuối phiên.
- send_queue 14 renter_viewing_ask, 15 renter_viewing_cancelled. Tin khách #3065 hỏi giữ danh sách (chưa trả lời, để nguyên).
- Không đụng rr:9860e276b299 (chosen) và rr:ed4703d9d47d (proposed).

## Các bước
1. Đọc run6 + tg.py: ĐẠT.
2. Nhu cầu mới số khác: ĐẠT (số lưu 0900000321 ở renter_requests.phone khi gửi lịch rảnh).
3. Môi giới nhận liên hệ: ĐẠT. Khách tick căn trong kho -> Đặt lịch xem -> Gửi lịch rảnh (4 giờ 13-16h 09/11) -> bot môi giới #3056 "Khách đã chọn 1 căn của anh" (KHÔNG có số) -> /v2/pick, Xác nhận 13:00 -> intent booked, confirmed_contact=0900000321, thẻ cli:ad13b662c529 phone=0900000321. Môi giới thấy số ở: trang pick (sau xác nhận hiện "0900000321"), thẻ khách (DB). Tin bot sau chốt: không thấy tin mới trong 8 tin cuối (không kiểm kỹ). Khách thấy /contacts: "Số điện thoại 0900000321", hàng K Kevin, held=yes, "Lịch còn hiệu lực".
4. Đóng bằng /my -> Đóng nhu cầu: ĐẠT. Hỏi trước "Lịch xem đã chốt sau đây cũng sẽ bị hủy: 13:00 09/11 · Kevin", Đồng ý -> "Nhu cầu thuê đã được đóng".
5. Môi giới còn thấy số không: KHÔNG còn - ĐẠT theo đặc tả (lịch chưa tới giờ).
   - Tin bot môi giới: đúng một tin #3064 "Lịch xem lúc 13:00 09/11 đã bị khách thuê hủy." (queue 15), không thêm tin "đã đóng" (đúng quyết định 4).
   - DB: clients cli:ad13b662c529 phone='' notes=''; intent status=cancelled, cancelled_by=renter, confirmed_contact=NULL, contact_released_at còn; viewing cancelled; renter_requests.phone=NULL. Quét mọi cột TEXT của DB tìm 0900000321 / 0900 000 321: 0 kết quả.
   - Trang liên hệ của khách sau đóng: held=no, "Môi giới này không còn số của bạn", "Lịch đã huỷ", dòng "Nhu cầu đã kết thúc: không môi giới nào còn giữ số của bạn", "Số điện thoại —".
   - Trang pick của môi giới sau đóng: "Yêu cầu xem nhà này đã đóng." (không còn số).
   - Tin hỏi khách giữ danh sách (S12) #3065 tới sau ~1 phút: ĐẠT có tin, chưa bấm.
6. ID dọn: xem trên.

## Chưa thử được
- Ca "môi giới đã xem căn (slot_at < now) rồi nhu cầu đóng/hết hạn": không thử được, lịch phải qua giờ, thử trong ngày không tạo được lịch quá khứ qua giao diện. Chỉ có đọc mã: db/renter_ended.py ghi "every broker loses it (revoke_all)" khi đóng, và chỉ môi giới đã xem được tin "renter_request_ended".
- Tin bot môi giới sau chốt giờ (có hiện số không): không đo riêng.
## Lệch cần chủ dự án biết
- Đề bài nói "trừ môi giới đã xem căn: giữ số tới khi đóng". Đặc tả mục 2 và mã thì khi đóng THÌ MỌI môi giới đều mất số (người đã xem chỉ giữ đến lúc đóng, rồi được báo "đã đóng"). Hai cách đọc khớp nếu hiểu "giữ tới khi đóng"; không có lệch mã-so-đặc tả ở ca đã thử.
- renter_requests.phone về NULL khi đóng (đặc tả không nêu), có thể ảnh hưởng mở lại; chưa kiểm.
