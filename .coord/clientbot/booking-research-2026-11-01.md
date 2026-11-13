# Nghiên cứu module đặt lịch xem nhà (01/11/2026)

Nhãn: [TL] = tài liệu chính thức đã đọc (WebFetch). [TK] = chỉ thấy trong kết quả tìm kiếm, chưa mở trang. [BL] = blog/bên thứ ba. Không có nguồn = ghi rõ.
Nhiều trang bị chặn 403 (Acuity, ShowingTime/Zillow agent, ShowingCart) nên phần đó yếu.

## 1. Các công cụ đặt lịch thông thường
- Calendly [TL] https://calendly.com/help/how-to-fine-tune-your-availability-settings : báo trước tối thiểu (ví dụ 4 giờ chặn mọi slot bắt đầu sớm hơn); số ngày mở trước chọn được (số ngày lịch/ngày làm việc, khoảng ngày cụ thể, hoặc không giới hạn); đệm trước/sau buổi; bước giờ (increment) 30 phút thì slot mỗi nửa giờ; múi giờ tự nhận cả hai bên, buổi trực tiếp nên khoá múi giờ khách theo địa điểm. Trang này không nói rõ lưới hay danh sách, không đếm chạm.
- Cal.com [TL] https://cal.com/docs/core-features/event-types/minimum-notice : báo trước tối thiểu tính bằng phút/giờ/ngày, đặt ở "Limits & buffers"; lấy giá trị lớn hơn giữa link và lịch. Trang không nói về đệm, múi giờ, số ngày mở trước.
- Google Calendar appointment schedules [TL] https://support.google.com/calendar/answer/10729749 : trang đặt hẹn công khai; đệm giữa các buổi; "scheduling window" mặc định báo trước tối thiểu 4 giờ (kèm tối đa ngày mở trước); tối đa số lịch/ngày; tối đa 5 nhắc; form bắt buộc họ tên + email, thêm trường tuỳ ý; có tuỳ chọn xác minh email. Trang không mô tả đổi giờ/huỷ.
- Microsoft Bookings [TL] https://learn.microsoft.com/en-us/microsoft-365/bookings/set-scheduling-policies : bước giờ 5 phút đến 4 giờ; lead time tối thiểu theo giờ (áp cho cả đặt và huỷ); tối đa ngày mở trước (365 ngày hoặc hơn); email báo khi đặt/đổi. Đệm và duyệt tay: [TK] (Microsoft Q&A nói đệm chỉ dùng để tính slot trống, không kéo dài sự kiện), không có nguồn đã đọc cho "duyệt tay" của Bookings.
- Acuity [TK] https://help.acuityscheduling.com/hc/en-us/articles/16676926555533 (403): không có nút duyệt tay gốc; cách làm là hai loại cuộc hẹn, một loại khách chọn để "gửi yêu cầu", một loại riêng tư để ghi cái đã xác nhận. Giới hạn thời điểm huỷ cấu hình được [TK]. Số chạm/bố cục: không có nguồn.
- SavvyCal [TL] https://docs.savvycal.com/article/63-introduction-to-savvycal : người được mời bấm giờ trống trên lịch của chủ; có overlay lịch riêng của người được mời lên lịch của chủ; slot bận hiện xám. "Ranked availability" (chủ xếp hạng khung ưu tiên) chỉ thấy tên [TK] https://savvycal.com/meeting-scheduler . Không có nguồn về múi giờ/đệm.
- Doodle [TL] https://help.doodle.com/en/articles/9457279-how-do-i-participate-in-a-group-poll : mỗi khung có 3 trạng thái (một chạm = có, hai chạm = nếu buộc, trống = không), rồi Tiếp tục, nhập tên + email, Gửi. Không cần tài khoản. Đổi vote bằng nút ở màn xác nhận. Không có nguồn về múi giờ và về mobile.
- Số chạm: không công cụ nào có tài liệu chính thức đếm số chạm. Mọi con số chạm bên dưới là ước lượng của tôi.

## 2. Mẫu ngược chiều
- Calendly Meeting Polls [TL] https://calendly.com/help/meeting-polls-overview : chủ đưa tối đa 40 khung, tối đa 40 người; người nhận bỏ phiếu không cần tài khoản, "phiếu là cuối cùng sau khi gửi"; chủ bấm Book cạnh khung chọn rồi Book Meeting; poll đóng khi book hoặc khi mọi khung đã qua. Không hỗ trợ nhắc tự động và đổi giờ. Cho phép book đè lên đệm; xung đột với lịch ngoài chỉ cảnh báo; khung đã book qua Calendly thì không đè được. Không nói về múi giờ hay không ai vote.
- Doodle [TL] https://help.doodle.com/en/articles/9457342 : chủ gắn sao khung nhiều phiếu nhất, bấm "Book it", chỉ chọn được một khung; người tham gia nhận lời mời. Người không phản hồi không được báo, chủ phải tự gửi lời mời [TL] https://help.doodle.com/en/articles/10295132-group-poll-troubleshooting-and-faq . Hạn chót, múi giờ, khung bị trùng sau khi chọn: tài liệu không nói.
- Cal.com "requires confirmation" [TL] https://cal.com/docs/how-to-guides/event-types/how-to-set-up-requires-confirmation : người đặt chọn slot trống, thấy nhãn "Requires confirmation", đặt xong chỉ ở trạng thái chờ và không có email xác nhận; chủ thấy ở tab Unconfirmed, Accept hoặc Reject (kèm lý do tuỳ chọn). Mặc định yêu cầu chờ vẫn chặn slot; tắt tuỳ chọn đó thì slot vẫn mở cho người khác (tài liệu không nói xung đột ra sao). Có tuỳ chọn chỉ duyệt khi đặt gần giờ (ngưỡng báo trước). Tài liệu không nói yêu cầu chờ có hết hạn không.
- Acuity: xem mục 1 (hai loại cuộc hẹn). Microsoft Bookings: không có nguồn.
- SavvyCal: overlay xếp chồng [TL] ở mục 1.
- Kết luận cho "khách khai rảnh, môi giới chọn": gần nhất là Meeting Polls (chủ đưa khung, người kia chọn) nhưng đảo vai: TrueNest thì khách đưa khung, nhiều môi giới chọn; không công cụ nào có "một bộ khung, nhiều người chọn riêng, loại trừ nhau". Doodle giới hạn người/khung chỉ ở gói trả tiền [TK]. Đây là chỗ phải tự thiết kế, không có chuẩn để chép.
- Khung đã bị chọn / hai bên đổi giờ / không ai phản hồi: Calendly poll chặn đè lên khung đã book qua Calendly và poll hết hạn khi khung qua; Doodle và Cal.com không có luật được tài liệu nêu cho phần còn lại. Không có nguồn cho đổi giờ hai bên trong mẫu ngược chiều; hết hạn yêu cầu chờ của Cal.com cũng không có nguồn.

## 3. Bất động sản
- Zillow thuê (2023) [TL] https://techcrunch.com/2023/01/24/zillow-introduces-calendly-like-instant-booking-for-rental-property-tours : đặt trực tiếp kiểu Calendly trên 2.600 căn, bỏ qua trao đổi qua lại; luồng cũ là gửi yêu cầu để nối với quản lý. Khảo sát Zillow: 71% người dùng xem tối đa 4 căn trước khi thuê (số của Zillow, nhà báo trích). Luồng cũ "chọn vài ngày giờ, quản lý chốt một" [TK] từ bài tìm kiếm (nowbam, bài 2023), chưa xác minh bản hiện tại.
- Zillow mua (không phải thuê) [TK]: người mua chọn tối đa 3 khung, đại lý chọn một và đặt qua ShowingTime. Trang gốc zillow.com/agents/showingtime-integration bị 403.
- ShowingTime [TL, yếu] https://showingtimemls.uservoice.com/knowledgebase/articles/1162078 : yêu cầu kèm loại hẹn và giờ muộn nhất có thể ở lại; cài đặt "Allow Overlapping Appointments?" (độc quyền, cho đè, hoặc cảnh báo); chế độ đại lý niêm yết duyệt trước khi báo chủ nhà. Trạng thái chờ/huỷ/đổi giờ: trang không nói.
- ShowingCart [TK] https://connectmls.smartmls.com/hc/en-us/articles/24744362531611 (403): chuỗi nhiều căn một ngày, có bản đồ, chỉ đường; căn ngoài hệ thống phải quản lý tay. Không có nguồn đọc được về chi tiết xếp giờ và giờ đệm di chuyển.
- Rently [TK] https://www.showdigs.com/property-managers/rently-self-tour (BL): xác minh danh tính trước, mã vào dùng một lần, hiệu lực đúng khung giờ. Khác TrueNest (tự xem, không có môi giới).
- Apartments.com: có "Book Tour" và "Request Tour" [TK]; chi tiết khi lộ liên hệ: không có nguồn. SquareFoot: không tìm thấy.
- Lộ thông tin liên hệ khi nào: không nguồn nào đã đọc nói rõ. Với Zillow, người mua phải qua bước Zillow xác nhận trước khi giao lead cho đại lý [TK].

## 4. Trên điện thoại và nghiên cứu UX
- Mẫu chọn nhiều khung giờ trên mobile: không tìm được tài liệu chính thức nào so sánh lưới ngày × giờ, danh sách theo ngày, chọn theo buổi, vuốt kéo. Doodle dùng lưới chạm nhiều trạng thái [TL ở trên], không nói gì về mobile. Mọi đánh giá bên dưới là của tôi.
- Nghiên cứu có nguồn, liên quan gián tiếp: bài SciTePress 2022 so chọn ngày trên mobile: dropdown nhanh nhất, hài lòng hơn, ít lỗi hơn; lịch dạng calendar dễ lỗi nhất [TK] https://www.scitepress.org/PublishedPapers/2022/115778 (chỉ đọc tóm tắt trong kết quả, chưa mở bản đầy đủ). Một bài blog thử nghiệm: chọn khoảng ngày bằng một picker, 50% phải mở lại lịch lần hai [BL] https://medium.com/theuxblog/mobile-dropdowns-revisited-17358ceb5340 (cỡ mẫu không rõ). Đó là chọn ngày thương mại điện tử, không phải chọn khung xem nhà.
- Tỉ lệ bỏ cuộc theo số bước/số lựa chọn cho đặt lịch: KHÔNG CÓ nguồn. Gần nhất: Baymard (khảo sát người mua online Mỹ, không rõ cỡ mẫu và năm) 17% bỏ giỏ vì "thanh toán quá dài/phức tạp" https://baymard.com/lists/cart-abandonment-rate [TL]; đó là thanh toán, không áp được cho đặt lịch. Không dùng làm cơ sở định lượng.

## 5. Luật lịch đáng chép (kèm nguồn)
- Báo trước tối thiểu: Calendly, Cal.com, Google (mặc định 4 giờ), Bookings (tính theo giờ thường, áp cho cả huỷ) đều có [TL mục 1].
- Số ngày mở trước: Calendly, Google, Bookings có [TL]. Với TrueNest nên đọc là "khung rảnh khách khai xa nhất bao nhiêu ngày": không có nguồn quy chuẩn.
- Đệm: Calendly (trước/sau buổi), Google, Bookings (chỉ dùng tính slot trống [TK]). Lưu ý Calendly cho phép chủ đè lên đệm khi book tay từ poll [TL]. Đệm di chuyển giữa hai căn: không có nguồn đọc được (ShowingCart có chỉ đường [TK]).
- Tối đa số buổi: Google (tối đa mỗi ngày), Calendly (theo ngày/tuần/tháng) [TL]. Poll Calendly tối đa 40 khung [TL].
- Tự huỷ giữ chỗ: Cal.com không nêu thời hạn hết hạn yêu cầu chờ [TL]; Calendly poll tự đóng khi mọi khung đã qua [TL]. Không có nguồn cho "hết hạn sau X giờ".
- Nhắc trước buổi: Google tối đa 5 nhắc, không sửa được nội dung [TL]; Calendly nhắc qua Workflows (gói trả tiền) [TK]; Calendly poll không hỗ trợ nhắc [TL].
- Đổi giờ/huỷ: Calendly có link huỷ/đổi trong email, nhưng chính sách huỷ chỉ hiển thị, không được thực thi [TL] https://calendly.com/help/how-to-include-cancel-and-reschedule-links-for-invitees ; Bookings có giờ báo trước tối thiểu cho huỷ [TL]; poll Calendly không cho đổi giờ [TL].

## Đề xuất cho TrueNest
Chưa có nguồn nào đo trên người dùng thật cho tình huống này; mọi con số chạm là ước lượng của tôi, tính từ trang chính đã mở shortlist, chưa đo.

Phương án A. Lưới ngày × buổi (sáng/chiều/tối), khách chạm ô để bật/tắt.
- Khách: chọn 7 ngày tới × 3 buổi, khoảng 5–8 chạm cho 4–6 ô, rồi Gửi (ước lượng). Môi giới: thấy các ô đã khai, chọn một ô + chọn giờ cụ thể trong ô (một ô buổi là khoảng giờ), xác nhận: khoảng 3–4 chạm.
- Yếu: ô buổi quá thô, môi giới phải nhắn lại để chốt giờ, mất mục đích "xác nhận ngày giờ"; không có nguồn nói lưới 21 ô vừa 390px dễ chạm.

Phương án B. Danh sách ngày cuộn dọc, mỗi ngày mở ra các giờ (chip 1 giờ, 08:00–20:00), khách chạm chip; môi giới thấy cùng danh sách và chạm một chip.
- Khách: khoảng 6–10 chạm cho 4–6 khung (ước lượng). Môi giới: 2–3 chạm (chọn chip, xác nhận).
- Yếu: nhiều chip, cuộn dài; nhiều môi giới có thể cùng chọn một chip, phải có luật khung đã bị chọn (cái duy nhất đã có cách xử lý một phần: Calendly chặn đè lên khung đã book [TL]). Với chip theo nửa giờ thì số chạm tăng.

Phương án C. Khách khai khoảng (ví dụ "thứ Bảy 14:00–18:00") bằng hai chạm mỗi khoảng (bấm ngày, kéo/chọn giờ đầu–cuối); môi giới chọn giờ bắt đầu bên trong khoảng, bước 30 phút, tự tính đệm khi các căn nối nhau.
- Khách: 3–4 chạm mỗi khoảng, ~6–8 chạm cho 2 khoảng (ước lượng). Môi giới: 3–4 chạm.
- Yếu: kéo trên mobile chưa có nguồn xác nhận dùng được (cần máy thật); logic chia khoảng cho nhiều môi giới phức tạp nhất.

Khuyên: B, ở dạng chip theo giờ nguyên, có bước "chọn nhanh theo buổi" (một chạm bật cả nhóm chip sáng/chiều/tối của một ngày) để giảm chạm. Lý do: là mẫu gần nhất với Doodle/Calendly (chạm một ô rời), giữ được "giờ cụ thể" để môi giới xác nhận một chạm, không cần thao tác kéo chưa kiểm chứng; điểm yếu số chạm được bù bằng chọn theo buổi. Môi giới nên thấy khung bị môi giới khác chọn là xám ngay (như Calendly chặn khung đã book), và khách chỉ mở liên hệ cho môi giới đã xác nhận.
Luật chép: báo trước tối thiểu (mặc định khởi điểm như Google 4 giờ, giá trị này là của Google, TrueNest cần tự quyết); đệm giữa hai căn xếp nối tiếp (không có chuẩn nguồn, cần đo); hạn môi giới phản hồi và tự trả khung về cho khách (không có chuẩn nguồn); nhắc trước buổi; link đổi giờ/huỷ cho cả hai bên.

Câu hỏi chỉ máy thật trả lời được:
1. Lưới/chip ở 390px: ngón tay có chạm đúng khi có 10+ chip mỗi ngày không; cuộn trong khung Telegram có xung đột với vuốt đóng/vuốt quay lại không.
2. Chọn theo buổi một chạm có bị chạm nhầm khi cuộn không.
3. Kéo chọn khoảng giờ (phương án C) có hoạt động trong WebView Telegram trên iOS/Android không.
4. Khách thực sự khai bao nhiêu khung (trung bình), và môi giới phản hồi trong bao lâu: cần dữ liệu thật, không có sẵn.
5. Múi giờ: hiển thị cố định giờ Việt Nam có làm khách nước ngoài nhầm giờ không (Calendly khuyên khoá múi giờ theo địa điểm cho buổi trực tiếp [TL], nhưng chưa có nghiên cứu về khách du lịch).
