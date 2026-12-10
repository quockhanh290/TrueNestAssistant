# Câu en mới cần Khanh duyệt: màn /sponsor/:mr và /pick/:id (10/12/2026)

Nguồn: `webapp/broker_text.py` (khối "SPONSOR + PICK en 10/12"). Văn phong theo câu en đã duyệt cùng màn credit/sponsored ("advertise", "ad credit", "the client", "listing").
Duyệt nguyên văn trước khi gộp main. Cột "ghi chú" nói câu dựa vào câu đã duyệt nào.

| # | vi (khoá, giữ nguyên từng byte) | en đề xuất | ghi chú |
|---|---|---|---|
| 1 | Quảng cáo căn cho khách | Advertise a listing to a client | tiêu đề màn |
| 2 | Số dư khả dụng | Available balance | khớp "Available balance: {n}" đã duyệt |
| 3 | Quảng cáo căn này | Advertise this listing | nút đáy; khớp câu xác nhận đã duyệt |
| 4 | Nạp credit | Top up credit | nút đáy khi hết credit; cạnh "Top up ad credit" đã duyệt |
| 5 | Chưa quảng cáo được | Can't advertise yet | tiêu đề khi máy chủ từ chối |
| 6 | Khách này không nhận căn quảng cáo. | This client doesn't receive advertised listings. | lý do renter_off |
| 7 | Yêu cầu này còn chỗ cho các căn thường, nên chưa quảng cáo được. | This request still has room for regular listings, so it can't be advertised yet. | lý do natural_open |
| 8 | Anh/chị đã quảng cáo một căn cho khách này rồi. | You've already advertised a listing to this client. | lý do already_sent |
| 9 | Khách này đã đủ 3 căn quảng cáo. | This client already has 3 advertised listings. | lý do cap_full |
| 10 | Yêu cầu này không còn nữa. | This request no longer exists. | lý do not_found |
| 11 | {n} credit | {n} credits (một: {n} credit) | số dư, số ít/nhiều |
| 12 | Khách cần {summary} | Client needs {summary} | đầu màn; {summary} là tóm tắt nhu cầu máy chủ ghép sẵn, đổi "2PN" thành "2 beds", "tr" thành "M" bằng bộ đổi có sẵn |
| 13 | Vào ở từ {date} | Move-in from {date} | {date} dạng "1 Jan" |
| 14 | thuê {n} tháng | {n}-month lease | |
| 15 | Thiếu {labels} | Missing {labels} | nhãn trường dịch bằng bảng nhãn trường đã duyệt, viết thường: "Missing rent, photos (need 3)" |
| 16 | ảnh (cần 3) | photos (need 3) | |
| 17 | Em đã gửi căn quảng cáo cho khách. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}. | I've sent your advertised listing to the client. I'm holding 1 credit and will only deduct it if the client opens the listing. Available balance: {n}. | thông báo sau khi gửi. Là câu SENT đã duyệt bỏ phần "{ten_can}." |
| 18 | Chưa gửi được, thử lại giúp em. | Couldn't send it. Please try again. | thông báo lỗi khi gửi |
| 19 | căn quảng cáo | advertised listings | chỉ dùng trong "Couldn't load advertised listings" |
| 20 | Chốt giờ xem | Confirm viewing time | tiêu đề ẩn (đọc màn hình) của /pick |

## Câu dùng lại nguyên văn bản đã duyệt (không cần duyệt lại)

- Câu xác nhận trước khi gửi (SC2): "Advertise this listing to the client? I'll hold 1 credit and only deduct it if the client opens the listing. Available balance: {n}."
- Câu hết credit (SC7): "You're out of ad credit. Top up to advertise this listing."
- Câu trống (SC5B): "Some listings are missing details. Fill them in to advertise them."
- Câu chưa mở quảng cáo (CLOSED_BODY): "Listing ads aren't available yet." và tiêu đề "Top-ups aren't open yet" (đã có ở màn credit).
- Mọi câu của màn /pick (pick_title, pick_subtitle, pick_homes_section, pick_privacy_note, pick_times_section, pick_available_count, pick_legend_*, pick_confirm, pick_decline, pick_decline_confirm, pick_closed, pick_empty, pick_not_found, pick_error_*) lấy từ `renter/renter_text.py` bản en đã duyệt, qua `/api/renter/schedule-texts/en`.
- Khung chung: Session expired, Close the app and reopen it from Telegram to continue., Back to home, Check your connection and try again., Try again, Couldn't load {what}, viewings, các nhãn trường (Rent, Bedrooms, Photos...), Full / Basic / Unfurnished.

## Không phải câu chữ nhưng cần Khanh biết

- Ngày giờ ở /pick bản en dùng tên tháng ("Mon 14 Dec", "Confirm 09:00 14 Dec") thay vì "14/12", vì 10/12 đọc được cả hai chiều (ngày/tháng và tháng/ngày). Bản Việt giữ "14/12".
- Tên phường/quận (ví dụ "Mỹ An, Ngũ Hành Sơn") vẫn giữ tiếng Việt như mọi màn en khác: là tên riêng, không dịch.
