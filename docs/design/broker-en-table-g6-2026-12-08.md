# Bảng đối chiếu tiếng Anh nhóm 6: Liên môi giới (08/12/2026)

> **Khanh duyệt 08/12 (bảng nguyên văn + các lựa chọn dưới đây; lựa chọn thắng cột English khi khác):**
> - C1 hai tab: «Sent» / «Received» (không dùng «You posted» / «Sent to you»).
> - C2 giữ chỗ = phương án B: «Reserve» / «Reserved» / «Not reserved» / «Release reservation» / «Reservation expired»; các câu khác trong bảng có chữ «slot» phải viết lại theo reserve/reservation, danh sách câu viết lại chờ Khanh duyệt nguyên văn.
> - C3 = A: «Confirm {n} listings» / «Confirmed».
> - C4 = A: «Hợp {n}», «Khớp {n}», hàng so sánh «Hợp» đều là «Match», dùng một khoá «Hợp {score}».
> - Dòng 145: sửa chữ gốc Việt «Bỏ bỏ qua» → «Hoàn tác bỏ qua» = «Undo skip».
> - K1–K5 đổi khoá như đề xuất; câu Cài đặt «Liên môi giới: trả lời yêu cầu không giới hạn» = «Agent network: unlimited replies to requests».

Số câu mới cần duyệt: **181** (Yêu cầu đang tìm 37 · Đề xuất căn 71 · Đề xuất nhận được 43 · Chữ do máy chủ gửi về 31); trong đó 5 khoá xung đột với bảng g2/g3 (mục «Khoá trùng chữ mà nghĩa khác»).
Số câu đã có (EN hoặc g2/g3/g4) và dùng lại ở các màn này: **45**, không liệt kê lại (Hết hạn, Đã thuê, Còn trống, Khách, Gấp, Chi tiết, Trống ngay, /tháng, Chưa có giá, Cọc, {n} tháng, Nội thất, Đầy đủ, Cơ bản, Thú cưng, Hỏi chủ, Không, Diện tích, Chưa xác nhận, Yêu cầu đang tìm, {n} căn hợp, Hợp {score}, {n}WC, Cho nuôi, Trừ {label}, Gọi {name}, Studio, Nhà phố, Biệt thự, Phòng trọ, các khung tải/lỗi/hết phiên...).

Phạm vi: `webapp/static/v3/pages-xbroker.js` (danh sách yêu cầu `/xbroker`, đề xuất căn `/xbroker/:id`, xác nhận còn trống ngay trong màn này), `pages-xboard.js` (đề xuất nhận được `/xbroker/board/:id`, hộp Chi tiết, so sánh). Chữ máy chủ: `db/xbroker.py`, `db/xbroker_confirm.py`, `db/match.py`, `db/lead_priority.py`, `db/lead_decline.py`, `webapp/api.py`. Chữ nằm ngoài nhóm nhưng nối vào: nút «Đăng tìm liên môi giới / Đang tìm liên môi giới · Xem đề xuất» ở chi tiết khách và Căn hợp (g4), dòng «{n} yêu cầu đang tìm căn» ở trang chính (g2), nhãn «Liên môi giới: trả lời yêu cầu không giới hạn» ở Cài đặt (nhóm 1; chưa thấy trong EN, báo ở mục cuối).

Cột Nguồn: `app` = tệp trang; `dùng chung` = ui2.js/ui3.js; `máy chủ` = câu máy chủ dựng và gửi về (đã thế đại từ/số thì ghi «cần khuôn»). «Cần khuôn» = code đang ghép chuỗi, phải đổi sang `T(câu, {…})` mới dịch được. Giọng: ngắn kiểu app, giá «28M», môi giới là «you», TrueNest là chủ thể, nút liên môi giới «Post to agent network».

## 1. Yêu cầu đang tìm (`/xbroker`, hai tab Tôi gửi / Gửi tới tôi)

Mới: 37.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Thanh hai tab (aria-label) | Yêu cầu liên môi giới | Agent network requests | app |  |
| 2 | Tab 1 | Tôi gửi | You posted | app | xem C1; số đếm đứng sau bằng ô riêng, không dịch |
| 3 | Tab 2 | Gửi tới tôi | Sent to you | app | xem C1 |
| 4 | Tab 1, dòng của tôi: dòng 2 khi thiếu tóm tắt | Yêu cầu tìm căn | Home request | app |  |
| 5 | Tab 1, dòng của tôi: dòng 3 | {n} căn đề xuất | {n} listings proposed | app | số ít: 1 listing proposed; code đang ghép chuỗi, cần khuôn {n} |
| 6 | Tab 1, dòng của tôi: nhãn bên phải | Đã đóng | Closed | app |  |
| 7 | Tab 1, rỗng: tiêu đề | Chưa gửi yêu cầu nào | No requests posted yet | app |  |
| 8 | Tab 1, rỗng: câu phụ | Mở một khách rồi bấm Đăng tìm liên môi giới để gửi yêu cầu. | Open a client and tap Post to agent network to send a request. | app | tên nút theo quyết định Khanh «Post to agent network»; g4 dòng 47/48/45 phải đổi theo (xem mục cuối) |
| 9 | Tab 1, rỗng: nút | Chọn khách để đăng tìm | Choose a client to post | app |  |
| 10 | Tab 1, lỗi/tải: tên thứ không tải được | yêu cầu đã gửi | your posted requests | app | đi qua `Không tải được {what}` → «Couldn't load your posted requests» |
| 11 | Tab 2, khung hết lượt thử | Đã hết lượt thử trả lời yêu cầu. Cần gói {plan} để trả lời tiếp. | You've used all your free tries for answering requests. You need the {plan} plan to keep answering. | app | code đang ghép chuỗi, cần khuôn {plan}; {plan} = «Premium» (không dịch) hoặc câu ngay dưới |
| 12 | Tab 2, giá trị {plan} khi chưa rõ gói | cao hơn | higher | app | chỉ điền vào khuôn trên |
| 13 | Tab 2, khung còn lượt thử | Còn {n} lượt thử trả lời yêu cầu. | {n} free tries left to answer requests. | app | số ít: 1 free try left; code đang ghép chuỗi |
| 14 | Tab 2, kiểu cũ: ô số liệu 1, nhãn | Yêu cầu | Requests | app | chỉ hiện cho yêu cầu kiểu cũ (nhóm Telegram) |
| 15 | Tab 2, kiểu cũ: ô số liệu 1, ghi chú | từ môi giới khác | from other agents | app |  |
| 16 | Tab 2, kiểu cũ: ô số liệu 2, ghi chú khi có gấp | cần trả lời sớm | reply soon | app |  |
| 17 | Tab 2, kiểu cũ: ô số liệu 2, ghi chú khi không gấp | không có yêu cầu gấp | none urgent | app |  |
| 18 | Tab 2, kiểu cũ: dòng đếm | Còn chỗ: {n} | Open slots: {n} | app | code đang ghép chuỗi |
| 19 | Tab 2, kiểu cũ: dòng đếm | {n} yêu cầu | {n} requests | app | số ít: 1 request; code đang ghép chuỗi |
| 20 | Tab 2, kiểu cũ: khung lỗi khi bấm Giữ chỗ | Chưa giữ được chỗ | Couldn't hold a slot | app | dòng sau là câu lỗi của máy chủ (mục 4) |
| 21 | Tab 2: tên nhóm (yêu cầu kiểu mới) | Phù hợp với danh mục cho thuê · {n} | Fits your rental catalog · {n} | app | code đang ghép chuỗi |
| 22 | Tab 2: tên nhóm | Đã đề xuất · {n} | Proposed · {n} | app | code đang ghép chuỗi |
| 23 | Tab 2: chân nhóm | Xếp theo thời gian đăng. Tên và số điện thoại khách không hiện. | Sorted by posting time. Client names and phone numbers are hidden. | app |  |
| 24 | Tab 2, dòng: tên khi không có tóm tắt | Yêu cầu tìm căn | Home request | app | khoá lặp, đã đếm ở dòng 4. KHOÁ LẶP với tab «Tôi gửi» (cùng chữ, cùng bản Anh); không dùng khoá «Yêu cầu» số ít để khỏi trùng ô số liệu (Requests) |
| 25 | Tab 2, dòng: giá cột phải | đến {price} | up to {price} | app | code đang ghép chuỗi; {price} đã là «28M» |
| 26 | Tab 2, dòng: dòng 2 khi gấp | Gấp · còn {n} ngày | Urgent · {n}d left | app | code đang ghép chuỗi |
| 27 | Tab 2, dòng: dòng 2 khi không gấp | Từ môi giới khác · còn {n} ngày | From another agent · {n}d left | app | code đang ghép chuỗi |
| 28 | Tab 2, dòng: dòng 2 khi đã gửi (kiểu mới), có Gấp | Gấp · {seen} | Urgent · {seen} | app | code đang ghép chuỗi; {seen} là nhãn máy chủ ở mục 4 |
| 29 | Tab 2, dòng: dòng 3 khi đã gửi | Đã gửi {n} căn | Sent {n} listings | app | số ít: Sent 1 listing; code đang ghép chuỗi; trùng khoá với nút đáy ở mục 2 |
| 30 | Tab 2, dòng: dòng 3, đuôi | · {n}/{cap} căn đã đề xuất | · {n}/{cap} listings proposed | app | code đang ghép chuỗi |
| 31 | Tab 2, kiểu cũ: dòng 2 | {n}/{max} môi giới đã trả lời | {n}/{max} agents replied | app | tỷ lệ nên giữ số nhiều |
| 32 | Tab 2, kiểu cũ: dòng 2, đã gửi căn | Đã gửi căn | Listings sent | app |  |
| 33 | Tab 2, kiểu cũ: dòng 2, đang giữ chỗ | Đang giữ chỗ | Slot held | app | khoá lặp với nhãn ở mục 2 |
| 34 | Tab 2, kiểu cũ: dòng 2, số phút còn lại | còn {n} phút | {n} min left | app | code đang ghép chuỗi |
| 35 | Tab 2, kiểu cũ: nút cạnh dòng | Giữ chỗ | Hold a slot | app | xem C2 |
| 36 | Tab 2, rỗng: tiêu đề | Chưa có yêu cầu nào | No requests yet | app |  |
| 37 | Tab 2, rỗng: câu phụ | Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật thông báo Khách khớp căn đang có. | The bot will message you when a request fits your listings, if the "Clients matching your listings" notification is on. | app | tên thông báo phải trùng bản dịch ở Cài đặt (nhóm 1) |
| 38 | Tab 2, lỗi/tải: tên thứ không tải được | yêu cầu từ môi giới khác | requests from other agents | app |  |

## 2. Đề xuất căn (`/xbroker/:id`, chọn căn gửi cho một yêu cầu)

Mới: 71.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 39 | Tiêu đề ẩn cho trình đọc màn hình | Đề xuất căn | Propose listings | app |  |
| 40 | Khung lỗi: tên thứ không tải được | đề xuất căn | the proposal screen | app | «Couldn't load the proposal screen» |
| 41 | Nhãn đầu thẻ nhu cầu | Yêu cầu đã đóng | Request closed | app | khoá lặp với tiêu đề khung từ chối |
| 42 | Nhãn đầu thẻ nhu cầu | Hết giờ giữ chỗ | Slot expired | app | khoá lặp với tiêu đề khung từ chối |
| 43 | Nhãn đầu thẻ nhu cầu | Còn {n} phút giữ chỗ | {n} min left on your slot | app | code đang ghép chuỗi |
| 44 | Nhãn đầu thẻ nhu cầu | Đang giữ chỗ | Slot held | app | khoá lặp, đã đếm ở dòng 33.  |
| 45 | Nhãn đầu thẻ nhu cầu | Chưa giữ chỗ | No slot held | app | khoá lặp với tiêu đề khung từ chối |
| 46 | Nhãn đầu thẻ nhu cầu (yêu cầu kiểu mới) | Còn {n} ngày | {n}d left | app | code đang ghép chuỗi; khoá chỉ khác chữ hoa với «còn {n} ngày» đã có (g4); đề xuất dùng lại khoá đã có |
| 47 | Nhãn đầu thẻ nhu cầu | Tạm khoá đến {date} | Paused until {date} | app | code đang ghép chuỗi; {date} theo quyết định «25 Dec» |
| 48 | Thẻ nhu cầu: chip ngân sách có đủ hai đầu | {lo} – {hi}/tháng | {lo}–{hi}/month | app | code đang ghép chuỗi: đang dùng `fmtPrice(lo).replace('tr','')`, ở en không bỏ được «M» nên ra «12M–15M»; sửa code bỏ replace và dùng khuôn (en: «12–15M/month» nếu giữ replace bỏ M của đầu dưới) |
| 49 | Thẻ nhu cầu: chip ngân sách tối đa | ≤ {price}/tháng | ≤ {price}/month | app | code đang ghép chuỗi |
| 50 | Thẻ nhu cầu: chip ngân sách tối thiểu | ≥ {price}/tháng | ≥ {price}/month | app | code đang ghép chuỗi |
| 51 | Thẻ nhu cầu: chip loại nhà | Căn hộ | Apartment | app | XUNG ĐỘT KHOÁ: g3 đã dùng «Căn hộ» = Listings (tên màn); g3 C1 đề xuất đổi khoá màn thành «Quản lý căn»; bảng này giả định đã đổi |
| 52 | Thẻ nhu cầu: chip số phòng ngủ | {n}PN / Studio | bed count (UI.bed()) / Studio | app | code dùng bedLabel() tự ghép «{n}PN», KHÔNG qua UI.bed(): cần đổi sang UI.bed() để ra «3 beds»; không thêm khoá mới |
| 53 | Ô số liệu nhỏ, nhãn 1 | căn khớp | matches | app |  |
| 54 | Ô số liệu nhỏ, nhãn 2 | đã chọn | selected | app |  |
| 55 | Ô số liệu nhỏ, nhãn 3 (yêu cầu kiểu mới) | căn đã đề xuất | proposed | app |  |
| 56 | Ô số liệu nhỏ, nhãn 3 (kiểu cũ có giữ chỗ) | phút giữ chỗ | min on slot | app |  |
| 57 | Ô số liệu nhỏ, nhãn 3 (kiểu cũ chưa giữ) | tối đa chọn | max to pick | app |  |
| 58 | Ghi chú (yêu cầu kiểu mới) | Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này. | The poster sees the photos, price, specs and the address up to the street name. Your name and phone show only once the poster confirms this listing. | app |  |
| 59 | Ghi chú đã gửi | Đã gửi {n} căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi. | You've sent {n} listings for this request. Change your picks and send again to replace the sent list. | app | số ít: 1 listing; code đang ghép chuỗi |
| 60 | Nút nhả chỗ | Nhả chỗ đã giữ | Release held slot | app |  |
| 61 | Hộp xác nhận nhả chỗ | Nhả chỗ đã giữ cho môi giới khác? | Release your held slot to other agents? | app |  |
| 62 | Thông báo nhả chỗ | Đã nhả chỗ đã giữ | Slot released | app |  |
| 63 | Thông báo nhả chỗ lỗi | Chỗ này không nhả được nữa | This slot can't be released anymore | app |  |
| 64 | Rỗng: tiêu đề | {Pn} chưa có căn nào khớp | You have no matching listings | app | code đang viết hoa `UI.address()` rồi ghép chuỗi; cần khuôn __ADDRESS__ (en: «You have no matching listings») |
| 65 | Rỗng: câu phụ | Thêm căn mới phù hợp yêu cầu này, rồi quay lại để đề xuất. | Add a listing that fits this request, then come back to propose it. | app |  |
| 66 | Rỗng: nút | Thêm căn mới | Add a listing | app | cùng nghĩa «Thêm căn» (g3: Add listing); đề xuất dùng lại khoá «Thêm căn» |
| 67 | Dòng đếm | {n} căn khớp | {n} matches | app | số ít: 1 match; code đang ghép chuỗi |
| 68 | Dòng đếm, câu phụ | Chọn tối đa {n} căn | Pick up to {n} listings | app | code đang ghép chuỗi |
| 69 | Chân danh sách | Hiện 30 căn khớp nhất trong {n} căn. | Showing the 30 best matches out of {n} listings. | app | code đang ghép chuỗi |
| 70 | Thông báo khi chọn quá số căn | Chỉ chọn tối đa {n} căn | You can pick up to {n} listings | app | code đang ghép chuỗi |
| 71 | Dòng căn: ô chọn (aria) | Chọn {name} | Select {name} | app | code đang ghép chuỗi; {name} là tên căn (dữ liệu) |
| 72 | Dòng căn: hàng 2, số phòng tắm | {n}WC | {n} baths | app | KHOÁ ĐÃ CÓ ở g3 («{n}WC»); quyết định Khanh «2 baths/1 bath» → g3 dòng 48 đổi English; số ít: 1 bath; code đang ghép «WC» |
| 73 | Dòng căn: nhãn độ mới (máy chủ) | Mới | Fresh | máy chủ | XUNG ĐỘT KHOÁ: g3 đã dùng «Mới» = New (nhãn giá mới ở màn Cập nhật căn cũ); xem K1 |
| 74 | Dòng căn: nhãn độ mới (máy chủ) | Cần cập nhật | Needs update | máy chủ | FRESHNESS_TIERS (db/matching.py) |
| 75 | Dòng căn: nhãn độ mới (máy chủ) | Rất cũ | Very old | máy chủ |  |
| 76 | Dòng căn: nhãn độ mới (máy chủ) | Quá cũ | Too old | máy chủ | chỉ hiện nhãn; căn này bị ẩn và không chọn được |
| 77 | Dòng căn: cột phải, nhãn đã gửi | Đã gửi | Sent | app |  |
| 78 | Dòng căn: cột phải, điểm khớp | Khớp {n} | Match {n} | app | đề xuất dùng lại khoá «Hợp {score}» đã có ở g4 (Match {score}); xem C4 |
| 79 | Hộp xác nhận còn trống (kiểu mới): nhóm (aria) | Xác nhận căn còn trống | Confirm availability | app |  |
| 80 | Hộp xác nhận còn trống: tiêu đề | Căn còn trống không ạ? | Is it still available? | app |  |
| 81 | Hộp xác nhận còn trống: câu phụ | Xác nhận từng căn trước khi gửi. Căn chọn Đã thuê sẽ chuyển sang Đã thuê và không gửi. | Confirm each listing before sending. A listing you mark Rented is changed to Rented and not sent. | app |  |
| 82 | Hộp xác nhận còn trống: giá từng căn | {price}/tháng | {price}/month | app | code đang ghép chuỗi; có thể dùng khoá «/tháng» của g3 |
| 83 | Hộp xác nhận còn trống: nút dưới | Quay lại chọn căn | Back to choosing listings | app |  |
| 84 | Khối «Không có căn hợp» (khi máy chủ cho phép): nút | Không có căn hợp | No matching listing | app | cùng chữ với nút trong bot |
| 85 | Khối «Không có căn hợp»: ghi nhận trên trang | Đã ghi: __ADDRESS__ không có căn hợp khách này. Lần này không tính là bỏ lỡ khách. | Noted: you have no listing that fits this client. This time it does not count as a missed client. | app | code đang ghép chuỗi; cùng câu máy chủ DONE_TEXT_VI (Khanh duyệt nguyên văn 06/12); «Đã ghi» ở g3 là khoá khác |
| 86 | Thông báo sau khi bấm Không có căn hợp (khi máy chủ không trả câu) | Đã ghi | Noted | app | g3 có «Đã ghi nhận» = Noted; đề xuất đổi code sang khoá «Đã ghi nhận» |
| 87 | Chân trang khi có căn bị ẩn | Đã ẩn các căn không khớp tiêu chí cứng: {list}. | Hid listings that don't meet the hard criteria: {list}. | app | code đang ghép chuỗi; {list} nối bốn từ dưới |
| 88 | Tiêu chí cứng | số phòng ngủ | bedrooms | app |  |
| 89 | Tiêu chí cứng | ngân sách | budget | app |  |
| 90 | Tiêu chí cứng | khu vực | area | app |  |
| 91 | Tiêu chí cứng | loại nhà | property type | app |  |
| 92 | Chân trang khi có căn không còn trống | {n} căn không còn trống bị ẩn. | {n} unavailable listings are hidden. | app | số ít: 1 unavailable listing is hidden; code đang ghép chuỗi |
| 93 | Chân trang khi có căn quá cũ | {n} căn quá cũ (trên 60 ngày) bị ẩn. | {n} listings older than 60 days are hidden. | app | số ít: 1 listing is hidden; khác câu g4 «(trên 60 ngày chưa xác nhận) đang bị ẩn»; code đang ghép chuỗi |
| 94 | Nút đáy khi có chọn | Gửi {n} căn đề xuất | Send {n} listings | app | số ít: Send 1 listing; code đang ghép chuỗi |
| 95 | Nút đáy khi không đổi so với lần đã gửi | Đã gửi {n} căn | Sent {n} listings | app | khoá lặp, đã đếm ở dòng 29. khoá lặp với mục 1 (dòng 3) |
| 96 | Nút đáy ở bước xác nhận còn trống | Gửi đề xuất | Send proposal | app |  |
| 97 | Toast sau khi gửi | Đã gửi {n} căn đề xuất | Sent {n} listings | app | code đang ghép chuỗi; khoá riêng |
| 98 | Toast sau khi gửi, đuôi khi có căn đã thuê | ; {n} căn đã chuyển Đã thuê | ; {n} marked Rented | app | code đang ghép chuỗi; nối sau câu trên |
| 99 | Khung từ chối: tiêu đề mặc định | Chưa gửi được | Couldn't send | app | dòng dưới là câu lỗi của máy chủ (mục 4) |
| 100 | Khung từ chối: màn không mở được | Chưa thể đề xuất căn | Can't propose listings yet | app |  |
| 101 | Khung từ chối: tiêu đề theo loại | Yêu cầu đã đóng | Request closed | app | khoá lặp, đã đếm ở dòng 41. dùng cho cả closed và expired |
| 102 | Khung từ chối: tiêu đề theo loại | Đã đủ môi giới | Enough agents already | app |  |
| 103 | Khung từ chối: tiêu đề theo loại | Đang trong lượt ưu tiên | In priority window | app |  |
| 104 | Khung từ chối: tiêu đề theo loại | Tin chưa đủ điểm ưu tiên | Listing below priority score | app |  |
| 105 | Khung từ chối: tiêu đề theo loại | Còn nợ phí sàn | Platform fee overdue | app |  |
| 106 | Khung từ chối: tiêu đề theo loại | Tạm khoá đề xuất | Proposing paused | app | dùng cho cả banned và propose_cooldown |
| 107 | Khung từ chối: tiêu đề theo loại | Cần xác nhận còn trống | Confirm availability first | app |  |
| 108 | Khung từ chối: tiêu đề theo loại | Các căn đã thuê | Listings rented | app |  |
| 109 | Khung từ chối: tiêu đề theo loại | Đủ 3 căn cho yêu cầu này | 3 listings reached for this request | app | số 3 cứng trong chữ, bằng XBROKER_MAX_PER_BROKER; đổi hằng phải đổi câu |
| 110 | Khung từ chối: tiêu đề theo loại | Yêu cầu đã đủ căn | Request is full | app |  |
| 111 | Khung từ chối: tiêu đề theo loại | Có căn quá cũ | A listing is too old | app |  |
| 112 | Khung từ chối: tiêu đề theo loại | Không có căn hợp lệ | No eligible listings | app |  |

## 3. Đề xuất nhận được (`/xbroker/board/:id`, bảng của người đăng yêu cầu)

Mới: 43.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 113 | Tiêu đề màn / tiêu đề ẩn | Đề xuất nhận được | Offers received | app | g4 dòng 45 dùng «View offers» cho nút vào màn này |
| 114 | Khung lỗi: tên thứ không tải được | đề xuất nhận được | offers received | app | «Couldn't load offers received» |
| 115 | Dòng 1 đầu bảng, hạn | đã hết hạn | expired | app | viết thường vì đứng cạnh tên khách |
| 116 | Dòng 1 đầu bảng, hạn | đã đóng | closed | app |  |
| 117 | Dòng 2 đầu bảng | {n} căn từ {m} môi giới · đã mở liên hệ | {n} listings from {m} agents · contact open | app | số ít: 1 listing / 1 agent; code đang ghép chuỗi |
| 118 | Dòng 2 đầu bảng | {n} căn từ {m} môi giới · liên hệ chưa mở | {n} listings from {m} agents · contact not open | app | như trên |
| 119 | Dòng 2 đầu bảng khi chưa có đề xuất | 0 căn · chưa có môi giới nào gửi | 0 listings · no agent has sent any yet | app |  |
| 120 | Ghi chú đầu bảng, khi đã mở liên hệ | Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được. | Phone numbers show for agents of confirmed listings; the house number stays hidden. A confirmed listing can't be withdrawn. | app |  |
| 121 | Ghi chú đầu bảng, khi chưa mở liên hệ | Tên và số điện thoại môi giới chỉ hiện sau khi __ADDRESS__ xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được. | Agent names and phone numbers show only after you confirm (the house number stays hidden). A confirmed listing can't be withdrawn. | app | code đang ghép chuỗi với `UI.address()`; cần khuôn __ADDRESS__ |
| 122 | Ghi chú đầu bảng, đuôi khi hết hạn | Yêu cầu đã hết 7 ngày, chỉ xem được. | This request is past its 7 days and is view-only. | app | code ghép «Yêu cầu » + vế; cần câu nguyên |
| 123 | Ghi chú đầu bảng, đuôi khi đóng | Yêu cầu đã đóng, chỉ xem được. | This request is closed and view-only. | app | như trên |
| 124 | Rỗng: tiêu đề | Chưa ai đề xuất | No offers yet | app |  |
| 125 | Rỗng: câu phụ | Em báo ngay khi có môi giới gửi căn cho yêu cầu này. | TrueNest will tell you as soon as an agent sends a listing for this request. | app | bỏ «Em» (TrueNest là chủ thể, Daisy chỉ là bot) |
| 126 | Tên nhóm khi có căn đã xác nhận | {n} căn đã xác nhận · {m} môi giới | {n} confirmed · {m} agents | app | số ít: 1 confirmed · 1 agent; code đang ghép chuỗi |
| 127 | Tên nhóm khi chưa căn nào xác nhận | Căn được đề xuất · {n} | Offered listings · {n} | app | code đang ghép chuỗi |
| 128 | Hàng liên hệ: tên khi trống / avatar | Môi giới | Agent | app |  |
| 129 | Hàng liên hệ: tên và nhãn phụ | Môi giới {label} | Agent {label} | app | {label} là chữ cái A, B... máy chủ gán; code đang ghép chuỗi |
| 130 | Thẻ căn: nhãn nhỏ dưới tên | MG {label} | Agent {label} | app | «MG» → «Agent»; code đang ghép chuỗi |
| 131 | Thẻ căn: điểm khớp | Hợp {n} | Match {n} | app | đề xuất dùng lại khoá «Hợp {score}» (g4); xem C4 |
| 132 | Thẻ căn: nút tim (aria), đã chọn | Đã shortlist | Shortlisted | app |  |
| 133 | Thẻ căn: nút tim (aria), chưa chọn | Shortlist | Shortlist | app | giữ nguyên chữ |
| 134 | Thẻ căn: nhãn trạng thái | Đã xác nhận | Confirmed | app |  |
| 135 | Thẻ căn: dòng khách cần thêm do môi giới chủ căn trả lời | {line} | không dịch | máy chủ | softreq_line: câu máy chủ dựng từ bảng khoá SOFTREQ; dịch ở g4 («Khách cần thêm»), nhóm này không thêm khoá |
| 136 | Nút cuối bảng | Đóng yêu cầu | Close request | app |  |
| 137 | Hộp xác nhận đóng yêu cầu | Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo. | Close this request? Other agents will get a short notice. | app |  |
| 138 | Thông báo sau khi đóng | Đã đóng yêu cầu | Request closed | app | khoá khác «Yêu cầu đã đóng» |
| 139 | Nút đáy (1 căn chọn) / nút phụ (≥ 2) / nút đáy ở màn so sánh | Xác nhận {n} căn | Confirm {n} listings | app | số ít: Confirm 1 listing; code đang ghép chuỗi; xem C3 |
| 140 | Nút đáy khi ≥ 2 căn | So sánh {n} căn | Compare {n} listings | app | code đang ghép chuỗi |
| 141 | Nút đáy phụ ở màn so sánh; nút ở rỗng so sánh | Quay lại | Back | app | g4 chỉ có «Quay lại chọn»; khoá riêng |
| 142 | Hộp xác nhận mở liên hệ | Xác nhận {n} căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được. | Confirm {n} listings? Contact with the agents of these listings will open and can't be undone. | app | số ít: Confirm 1 listing? Contact with its agent will open…; code đang ghép chuỗi |
| 143 | Thông báo sau khi xác nhận | Đã mở liên hệ | Contact opened | app |  |
| 144 | Hộp Chi tiết (sheet): nút trái | Bỏ qua | Skip | app |  |
| 145 | Hộp Chi tiết (sheet): nút trái khi đã bỏ qua | Bỏ bỏ qua | Undo skip | app | chữ gốc «Bỏ bỏ qua» đọc ngượng; đề xuất sửa gốc thành «Hoàn tác bỏ qua» (không đổi nghĩa) |
| 146 | Hộp Chi tiết: nút tim (aria), đã chọn | Bỏ shortlist | Remove from shortlist | app |  |
| 147 | So sánh: rỗng, tiêu đề | Chọn ít nhất 2 căn để so sánh | Pick at least 2 listings to compare | app |  |
| 148 | So sánh: rỗng, câu phụ | Quay lại và shortlist thêm căn. Xác nhận 1 căn vẫn được từ màn danh sách. | Go back and shortlist more listings. You can still confirm a single listing from the list. | app |  |
| 149 | So sánh: hàng 1, nhãn | Giá | Price | app |  |
| 150 | So sánh: hàng 2, nhãn | Hợp | Match | app | xem C4 |
| 151 | So sánh: hàng 4, nhãn | Phòng | Rooms | app | XUNG ĐỘT KHOÁ: g3 đã có «Phòng» = Room (tiền tố loại nhà); đề xuất đổi khoá ở code thành «Số phòng»; xem K2 |
| 152 | So sánh: hàng 7, giá trị | Cho phép | Allowed | app | quyết định Khanh «Allowed»; trùng nghĩa «Cho nuôi» (g3); đề xuất đổi code sang khoá «Cho nuôi» |
| 153 | So sánh: hàng 8, nhãn | Trống | Availability | app | XUNG ĐỘT KHOÁ: «Trống» = Unfurnished ở hàng 6 (g3); đề xuất đổi khoá ở code thành «Tình trạng trống» (en: «Availability»; giá trị bên dưới là «Available now»/«From {date}»); xem K3 |
| 154 | So sánh: hàng 9, nhãn | Khu | Location | app | để khác «Area» của hàng 3 (Diện tích = Area đã chốt ở g3) |
| 155 | So sánh: chú thích dưới | Giá rẻ hơn và điểm hợp cao hơn được tô nhấn. Số nhà vẫn ẩn. Xác nhận sẽ mở liên hệ với môi giới của các căn này. | The lower price and higher match score are highlighted. The house number stays hidden. Confirming opens contact with the agents of these listings. | app |  |

## 4. Chữ do máy chủ gửi về (hiện ở ba màn trên; «Nguồn = máy chủ»)

Mới: 31.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 156 | Nhãn «đã xem» ở dòng yêu cầu của tôi | Chưa xem | Not seen yet | máy chủ | db/xbroker.py NOT_SEEN_TEXT_VI |
| 157 | Nhãn «đã xem» | Đã xem lúc {when} | Seen {when} | máy chủ | máy chủ ghép sẵn «HH:MM dd/mm» → cần gửi giờ thô để app dựng «8 Dec, 14:30»; cần khuôn |
| 158 | Bảng: không tìm thấy yêu cầu | Không tìm thấy yêu cầu này ạ. | We couldn't find this request. | máy chủ | db/xbroker_confirm.py _TEXT |
| 159 | Bảng: yêu cầu đã đóng | Yêu cầu đã đóng nên chỉ xem được thôi ạ. | This request is closed, so it's view-only. | máy chủ |  |
| 160 | Bảng: yêu cầu hết 7 ngày | Yêu cầu đã hết 7 ngày nên chỉ xem được thôi ạ. | This request passed its 7 days, so it's view-only. | máy chủ |  |
| 161 | Bảng: môi giới đã rút căn | Căn này không còn trong đề xuất (môi giới đã rút) ạ. | This listing is no longer offered (the agent withdrew it). | máy chủ |  |
| 162 | Bảng: căn đã thuê | Căn này đã chuyển sang Đã thuê nên không chọn được ạ. | This listing is now Rented, so it can't be picked. | máy chủ |  |
| 163 | Bảng: căn đã xác nhận | Căn đã xác nhận rồi nên không bỏ qua được ạ. | This listing is already confirmed, so it can't be skipped. | máy chủ |  |
| 164 | Bảng: chưa chọn căn nào | Chưa chọn căn nào để xác nhận ạ. | No listing picked to confirm yet. | máy chủ |  |
| 165 | Đề xuất căn: yêu cầu đã đóng | Yêu cầu này đã đóng rồi ạ. | This request is already closed. | máy chủ | db/match.py _REFUSAL_TEMPLATES |
| 166 | Đề xuất căn: yêu cầu hết hạn | Yêu cầu này đã hết hạn rồi ạ. | This request has expired. | máy chủ |  |
| 167 | Đề xuất căn: đã đủ môi giới | Yêu cầu này đã có đủ môi giới trả lời rồi ạ. | This request already has enough agents replying. | máy chủ |  |
| 168 | Đề xuất căn: còn nợ phí | {Pn} còn công nợ chưa thanh toán 💰
{Pn} up bill chuyển khoản vào chat riêng với em để tiếp tục nhé! | You have an unpaid balance 💰
Send your transfer bill in your private chat with TrueNest to continue. | máy chủ | máy chủ đã thế đại từ → cần khuôn {Pn}; «em» → TrueNest; có thể trùng nhóm khác |
| 169 | Đề xuất căn: chưa đồng ý điều khoản | Để nhận khách TrueNest, {pn} xem và đồng ý điều khoản (1 phút). | To receive TrueNest clients, review and accept the terms (1 minute). | máy chủ | cần khuôn {pn} |
| 170 | Đề xuất căn: bị khoá đề xuất | {Pn} đang bị hạn chế đề xuất đến {until} do báo sai trạng thái tin 3 lần. | You're restricted from proposing until {until} after reporting listing status wrongly 3 times. | máy chủ | cần khuôn {Pn}; {until} là dd/mm/yyyy máy chủ ghép sẵn → gửi ngày thô để ra «25 Dec» |
| 171 | Đề xuất căn: chưa giữ chỗ | {Pn} chưa giữ slot cho yêu cầu này. | You haven't held a slot for this request. | máy chủ | cần khuôn {Pn} |
| 172 | Đề xuất căn: hết giờ giữ chỗ | Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo. | Time's up. The slot has passed to the next agent. | máy chủ |  |
| 173 | Đề xuất căn: hết lượt thử | {Pn} đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé. | You've used all 3 free agent-network tries. Upgrade to Premium to keep replying. | máy chủ | cần khuôn {Pn}; hai chỗ trong api.py cùng câu; số 3 là hằng |
| 174 | Đề xuất căn: chưa có tin phù hợp | {Pn} chưa có tin nào phù hợp với yêu cầu này. {Pn} gửi tin vào bot trước đã nhé! 📝 | You have no listings that fit this request. Send some to the bot first! 📝 | máy chủ | cần khuôn {Pn} |
| 175 | Đề xuất căn: căn quá 60 ngày chưa xác nhận | Các căn {listing_titles} đã quá 60 ngày chưa xác nhận còn trống. {Pn} xác nhận còn trống trước rồi đề xuất lại nhé. | {listing_titles} haven't been confirmed available in over 60 days. Confirm them as available first, then propose again. | máy chủ | cần khuôn {Pn} + tên căn (dữ liệu) |
| 176 | Đề xuất căn: căn đã được xác nhận không rút được | Căn đã được người đăng xác nhận thì không rút được ạ. | A listing the poster has confirmed can't be withdrawn. | máy chủ | db/xbroker.py proposal_refusal |
| 177 | Đề xuất căn: quá số căn mỗi môi giới | Mỗi môi giới chỉ đề xuất tối đa {n} căn cho một yêu cầu thôi ạ. | Each agent can propose up to {n} listings per request. | máy chủ | {n} = 3 máy chủ ghép sẵn → cần khuôn |
| 178 | Đề xuất căn: yêu cầu đã đủ căn | Yêu cầu này đã đủ {n} căn đề xuất rồi ạ. | This request already has the maximum of {n} proposed listings. | máy chủ | {n} = 15 máy chủ ghép sẵn → cần khuôn |
| 179 | Đề xuất căn: cần xác nhận còn trống | Cần xác nhận căn còn trống trước khi gửi ạ. | Confirm availability before sending. | máy chủ | db/xbroker.py confirm_available_before_send |
| 180 | Đề xuất căn: căn đã thuê chưa gửi được | Các căn này đã chuyển sang Đã thuê nên chưa gửi được ạ. | These listings are now Rented, so they can't be sent. | máy chủ | webapp/api.py submit_propose |
| 181 | Đề xuất căn: không có tin đạt tiêu chí cứng | Không có tin nào đạt tiêu chí cứng của lead. | No listing meets this lead's hard criteria. | máy chủ | webapp/api.py submit_propose |
| 182 | Đề xuất căn: yêu cầu không gửi cho mình | Yêu cầu này không gửi cho {pn}. | This request wasn't sent to you. | máy chủ | cần khuôn {pn} |
| 183 | Không có căn hợp: câu máy chủ trả | Đã ghi: {pn} không có căn hợp khách này. Lần này không tính là bỏ lỡ khách. | Noted: you have no listing that fits this client. This time it does not count as a missed client. | máy chủ | db/lead_decline.py DONE_TEXT_VI (đã duyệt nguyên văn 06/12); cần khuôn {pn}; cùng English với câu trang |
| 184 | Đề xuất căn: lượt ưu tiên, tin chưa đủ điểm | Trong {m} phút ưu tiên, chỉ gửi tin đạt từ {score} điểm: {labels}. | In the {m}-minute priority window, you can only send listings scoring {score}+: {labels}. | máy chủ | db/lead_priority.py; cần khuôn số + tên căn |
| 185 | Đề xuất căn: lượt ưu tiên, chưa đủ điểm, có giờ mở | Điểm chất lượng tốt nhất của {pn} là {score}; cần bổ sung: {missing}; Lead mở cho {pn} lúc {time} nếu còn chỗ. | Your best quality score is {score}. Still needed: {missing}. This lead opens to you at {time} if slots remain. | máy chủ | cần khuôn {pn}; {missing} là danh sách nhãn thiếu của máy chủ (chưa liệt kê, cần bảng riêng nếu Khanh muốn dịch) |
| 186 | Đề xuất căn: lượt ưu tiên, chưa có giờ mở | Điểm chất lượng tốt nhất của {pn} là {score}; cần bổ sung: {missing}; Lead mở cho {pn} sau 30 phút nếu còn chỗ. | Your best quality score is {score}. Still needed: {missing}. This lead opens to you in 30 minutes if slots remain. | máy chủ | cần khuôn {pn} |

## Khoá trùng chữ mà nghĩa khác (đề xuất đổi khoá ở code)

Chữ khoá là chính câu Việt, nên một khoá chỉ có một bản Anh. Năm khoá dưới đây đã có bản Anh ở g3 nhưng nghĩa ở màn liên môi giới khác. Bảng trên đang dùng khoá đề xuất ở cột Ghi chú.

- **K1. «Mới»**: g3 = New (giá mới ở màn Cập nhật căn cũ). Ở đây là nhãn độ mới của tin (Mới / Cần cập nhật / Cũ / Rất cũ / Quá cũ, do máy chủ gửi) → «Fresh». Đề xuất: app tra nhãn bằng bản đồ `FRESH_KEY` rồi vẽ qua khoá «Tin mới» (en «Fresh»); «Cũ» (Old) dùng chung với g3 được vì cùng nghĩa.
- **K2. «Phòng»**: g3 = Room (tiền tố loại nhà, g3 dòng 82). Ở hàng so sánh nó là «số phòng ngủ + phòng tắm» → đề xuất khoá «Số phòng» (en «Rooms»).
- **K3. «Trống»**: g3 = Unfurnished (giá trị nội thất). Ở hàng so sánh nó là «ngày trống» → đề xuất khoá «Tình trạng trống» (en «Availability»).
- **K4. «Căn hộ»**: g3 = Listings (tên màn); ở đây là loại nhà (Apartment). g3 mục C1 đã đề xuất đổi khoá tên màn thành «Quản lý căn»; bảng này giả định mục đó được chọn. Nếu Khanh giữ «Căn hộ» = Listings thì phải tách khoá loại nhà.
- **K5. «{n}WC»**: g3 giữ «{n}WC»; quyết định Khanh 08/12 là «2 baths/1 bath», nên bản Anh của khoá này đổi thành «{n} baths» (số ít «1 bath»); code ở hai màn này đang ghép «WC» bằng tay, cần chuyển sang khuôn.

## Câu cần Khanh chọn

**C1. Hai tab đầu màn «Yêu cầu đang tìm»** (tab hẹp, mỗi tab một dòng, còn số đếm đứng sau).
- A (đề xuất): «You posted» / «Sent to you». Đúng nghĩa «tôi gửi / gửi tới tôi», dùng «you» theo quyết định.
- B: «Mine» / «Incoming». Ngắn nhất, nhưng «Mine» mơ hồ khi đặt cạnh danh sách khách.
- C: «Outgoing» / «Incoming». Kiểu hộp thư, nhưng «outgoing» ít tự nhiên với yêu cầu tìm nhà.

**C2. «Giữ chỗ» (nút, nhãn «Đang giữ chỗ», «Chưa giữ chỗ», «Nhả chỗ đã giữ», «Hết giờ giữ chỗ»)**. Máy chủ đã dùng chữ «slot» trong lỗi, bot cũng nói «slot».
- A (đề xuất): «Hold a slot» / «Slot held» / «No slot held» / «Release held slot» / «Slot expired». Một chữ «slot» cho cả bộ, khớp với câu lỗi máy chủ.
- B: «Reserve» / «Reserved» / «Not reserved» / «Release reservation» / «Reservation expired». Dễ hiểu hơn với người mới, nhưng dễ tưởng là giữ căn.
- C: «Claim a spot» / «Spot claimed»... Đời thường nhất, kém khớp với «slot» trong bot.

**C3. «Xác nhận {n} căn» (nút đáy, hộp hỏi, tên nhóm «đã xác nhận») của người đăng yêu cầu.** Việc thật: chọn căn để mở số điện thoại của môi giới chủ căn, không rút lại được. Bot và máy chủ đều dùng chữ «xác nhận».
- A (đề xuất): giữ «Confirm {n} listings» / «Confirmed». Khớp bot và các câu máy chủ («A confirmed listing can't be withdrawn»); hộp hỏi đã giải thích «Contact … will open».
- B: «Get contact for {n} listings» / «Contact open». Nói đúng hậu quả, nhưng lệch chữ với bot và với các câu lỗi máy chủ.
- C: «Choose {n} listings». Ngắn, nhưng mất ý «không hoàn tác».

**C4. Chữ cho điểm khớp: Việt đang dùng hai chữ «Hợp» và «Khớp».** g4 đã duyệt «Hợp {score}» = «Match {score}» ở màn Căn hợp.
- A (đề xuất): cả «Hợp {n}», «Khớp {n}» và hàng so sánh «Hợp» đều thành «Match», dùng lại khoá «Hợp {score}» của g4 (đổi code về một khoá).
- B: bảng của người đăng dùng «Fit {n}», màn môi giới đề xuất dùng «Match {n}». Phân biệt hai phía, nhưng thêm một khái niệm.

## Việc phải sửa ở bảng khác khi duyệt nhóm này

- g4 dòng 45, 47, 48 (nút liên môi giới): đổi sang «Searching on agent network · View offers», «Post to agent network», «Posted to agent network» theo quyết định Khanh; g4 mục C2 chọn phương án B. EN hiện có câu «post to other agents» (dòng Khách mới đặt lịch xem...) cũng cần đổi thành «post to the agent network».
- g3 dòng 48 («{n}WC») và các nơi dùng: đổi English thành «{n} baths» (xem K5).
- Trang chính, g2 dòng 15 «{n} yêu cầu đang tìm căn» → «{n} requests looking for a home»: giữ; chữ «Yêu cầu đang tìm» ở g4 → «Active searches» khác «Open requests» ở trang chính, đúng ý Khanh «Khách cần căn → Open requests».
- `webapp/static/v3/pages-settings.js` dòng 884: «Liên môi giới: trả lời yêu cầu không giới hạn» chưa có trong EN, thuộc nhóm Cài đặt/Nâng cấp gói; đề xuất «Agent network: unlimited replies to requests».

## Ghi chú code (không phải câu cần duyệt)

- `pages-xbroker.js` dòng 14 `bedLabel()` và các chỗ ghép `'PN'` tự ghép, không qua `UI.bed()` nên chưa ra «3 beds»; cần đổi để dùng cùng hàm với g3.
- `needTags` ghép chip ngân sách bằng `fmtPrice(lo).replace('tr', '')`: ở en `fmtPrice` ra «12M», replace không bỏ được, nên chip thành «12M – 15M/month». Dùng khuôn «{lo} – {hi}/tháng» thì thống nhất với g3.
- Nhãn «đã xem lúc» và «tạm khoá đến» do máy chủ ghép sẵn ngày dd/mm/yyyy: để ra «25 Dec» thì máy chủ phải gửi ngày thô.
- Câu lỗi máy chủ có đại từ đã thế sẵn (`{Pn}`, `{pn}`): ở bảng ghi khoá có `{Pn}`/`{pn}` theo quy ước g3/g4; khi chạy phải có đường tra khoá thô (máy chủ gửi kèm mã loại, app tự dựng) hoặc so khớp mẫu, nếu không câu Việt sẽ lọt ra.
- Danh sách nhãn thiếu của lượt ưu tiên (`{missing}`) do máy chủ gửi: chưa liệt kê, cần bảng riêng nếu Khanh muốn dịch.


## Bổ sung lúc code (Khanh duyệt cả, 08/12; câu hết lượt khi chưa rõ gói = «…Upgrade your plan to keep answering.»)

### A. Câu có chữ «slot» viết lại theo Reserve (15 câu)

| Tiếng Việt | Anh trong bảng cũ | Anh mới |
|---|---|---|
| Còn chỗ: {n} | Open slots: {n} | Open to replies: {n} |
| Chưa giữ được chỗ | Couldn't hold a slot | Couldn't reserve |
| Đang giữ chỗ | Slot held | Reserved |
| Giữ chỗ (nút) | Hold a slot | Reserve |
| Hết giờ giữ chỗ | Slot expired | Reservation expired |
| Còn {n} phút giữ chỗ | {n} min left on your slot | {n} min left on your reservation |
| Chưa giữ chỗ | No slot held | Not reserved |
| phút giữ chỗ (nhãn ô số) | min on slot | min reserved |
| Nhả chỗ đã giữ | Release held slot | Release reservation |
| Nhả chỗ đã giữ cho môi giới khác? | Release your held slot to other agents? | Release your reservation for other agents? |
| Đã nhả chỗ đã giữ | Slot released | Reservation released |
| Chỗ này không nhả được nữa | This slot can't be released anymore | This reservation can't be released anymore |
| (bạn) chưa giữ slot cho yêu cầu này. | You haven't held a slot for this request. | You haven't reserved this request. |
| Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo. | Time's up. The slot has passed to the next agent. | Time's up. Your reservation has passed to the next agent. |
| …Lead mở cho (bạn) lúc {time} nếu còn chỗ. | …if slots remain. | …if there is still room. (câu «sau 30 phút» cũng vậy: «in 30 minutes if there is still room») |

### B. Câu tự đặt, không có trong bảng

- Nút này thuộc yêu cầu của môi giới khác ạ. → This button belongs to another agent's request.
- {listings} từ {agents} → {listings} from {agents} (vd «2 listings from 1 agent»)
- {m} môi giới → {m} agents / 1 agent
- {n} căn đã xác nhận → {n} confirmed
- đã mở liên hệ → contact open · liên hệ chưa mở → contact not open
- Chip ngân sách «khoảng 15tr/tháng» → ~15M/month
- Câu hết lượt khi chưa rõ gói → «You need the higher plan to keep answering.» (đúng bảng, nhưng đọc hơi cứng)

### C. Dạng số ít (bảng ghi «có số ít» nhưng chưa nêu chữ)

1 listing proposed · 1 free try left to answer requests. · 1 request · Sent 1 listing · 1 match · Pick up to 1 listing · You can pick up to 1 listing · You've sent 1 listing for this request. … · 1 unavailable listing is hidden. · 1 listing older than 60 days is hidden. · Send 1 listing · Confirm 1 listing · Confirm 1 listing? Contact with its agent will open and can't be undone.

### D. Lỗi có sẵn được sửa kèm (không đổi chữ)

Màn Đề xuất căn kẹt ở «Đang tải» mỗi khi máy chủ gửi khung «lượt ưu tiên», vì code gọi một biểu tượng không tồn tại. Đã đổi sang biểu tượng đồng hồ.
