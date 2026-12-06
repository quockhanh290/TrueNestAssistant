# Liên môi giới: bảng tiếng Anh đề xuất — CHỜ KHANH DUYỆT SÁNG 07/12 (chưa đưa vào code)

Bản này do phiên landing (bold-cori) sửa đêm 06/12 từ `review-06-12/xbroker-en-de-xuat.md` (commit b67e29e5). Các thay đổi:
- «broker» → «agent» ở mọi câu: app (`i18n-en.js`) và landing đã duyệt dùng «agent» (ví dụ «post to other agents», «Cross-agent requests: post 3 → unlimited»).
- Bảng so sánh: «Khu» dịch «District», vì «Diện tích» đã là «Area».
Còn lại giữ nguyên đề xuất gốc. Danh sách từng câu đổi ở cuối tệp.

Nguồn: `webapp/static/v3/pages-xbroker.js` (màn «Yêu cầu đang tìm», «Đề xuất căn») và `webapp/static/v3/pages-xboard.js` (màn «Đề xuất nhận được», chỉ phần khách/MG gửi lên). Hiện bảng `i18n-en.js` có 0 câu cho hai màn này (một số từ chung như «Khách», «Đã thuê», «Đã gửi» đã có). Cột Slot: `{n}`, `{name}` là chỗ điền số/tên, giữ nguyên khi dịch (cùng kiểu bảng hiện có).

Ghi chú: một số dòng hiển thị là chữ do máy chủ trả (`refusal.text`, `seen_label`, `text_vi`, `availability.label`) nên cần dịch ở máy chủ, không dịch được bằng bảng này (liệt kê cuối).

## A. Màn «Yêu cầu đang tìm» (pages-xbroker.js)

| Tiếng Việt | Tiếng Anh đề xuất |
|---|---|
| Yêu cầu đang tìm | Open requests |
| Tôi gửi | Sent by me |
| Gửi tới tôi | Sent to me |
| Yêu cầu liên môi giới | Cross-agent requests |
| Đã hết lượt thử trả lời yêu cầu. Cần gói {gói} để trả lời tiếp. | You have used all your trial replies. Upgrade to {plan} to keep replying. |
| Còn {n} lượt thử trả lời yêu cầu. | {n} trial replies left. |
| Yêu cầu | Request |
| Yêu cầu tìm căn | Home request |
| Khách | Client |
| đến {giá} | up to {price} |
| Gấp · còn {n} ngày | Urgent · {n} days left |
| Từ môi giới khác · còn {n} ngày | From another agent · {n} days left |
| Đã gửi {n} căn | Sent {n} listings |
| {n} căn hợp | {n} matching |
| {a}/{b} căn đã đề xuất | {a}/{b} listings proposed |
| Hợp với kho căn · {n} | Matches your listings · {n} |
| Đã đề xuất · {n} | Proposed · {n} |
| Xếp theo thời gian đăng. Tên và số điện thoại khách không hiện. | Sorted by posting time. The client's name and phone are hidden. |
| Đã đóng / Hết hạn | Closed / Expired |
| còn {n} ngày | {n} days left |
| {n} căn đề xuất | {n} listings proposed |
| Chưa gửi yêu cầu nào | No requests sent yet |
| Mở một khách rồi bấm Đăng tìm liên môi giới để gửi yêu cầu. | Open a client and tap Post to other agents to send a request. |
| Chọn khách để đăng tìm | Pick a client to post |
| yêu cầu đã gửi / yêu cầu từ môi giới khác | sent requests / requests from other agents |
| Yêu cầu từ môi giới khác (ô số) / Gấp / cần trả lời sớm / không có yêu cầu gấp | Requests from other agents / Urgent / needs a quick reply / no urgent requests |
| Còn chỗ: {n} | Open slots: {n} |
| {n} yêu cầu | {n} requests |
| Chưa giữ được chỗ | Could not hold a slot |
| {a}/{b} môi giới đã trả lời | {a}/{b} agents replied |
| Đã gửi căn | Listing sent |
| Đang giữ chỗ · còn {n} phút | Slot held · {n} min left |
| Giữ chỗ | Hold a slot |
| Chưa có yêu cầu nào | No requests yet |
| Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật thông báo Khách khớp căn đang có. | The bot will message you when a request matches your listings, if the matching-client notification is on. |
| Cài đặt thông báo | Notification settings (đã có trong bảng) |
| Trừ {nhãn} | Excluding {label} |
| số phòng ngủ / ngân sách / khu vực / loại nhà | bedrooms / budget / area / property type |
| Mới / Cần cập nhật / Cũ / Rất cũ / Quá cũ | New / Needs update / Old / Very old / Too old |
| hôm nay / {n} ngày trước | today / {n} days ago |
| Chưa có giá | No price |
| Đã gửi | Sent (đã có trong bảng) |
| Khớp {n} | Match {n} |

## B. Màn «Đề xuất căn» (pages-xbroker.js, từ dòng 212)

| Tiếng Việt | Tiếng Anh đề xuất |
|---|---|
| Đề xuất căn | Propose listings |
| Yêu cầu đã đóng | Request closed |
| Đã đủ môi giới | Enough agents already |
| Đang trong lượt ưu tiên | Priority window in progress |
| Tin chưa đủ điểm ưu tiên | Listing priority score too low |
| Còn nợ phí sàn | Outstanding platform fee |
| Tạm khoá đề xuất | Proposals temporarily locked |
| Cần xác nhận còn trống | Availability confirmation needed |
| Các căn đã thuê | Listings already rented |
| Đủ 3 căn cho yêu cầu này | 3 listings reached for this request |
| Yêu cầu đã đủ căn | Request already has enough listings |
| Chưa giữ chỗ | Slot not held |
| Hết giờ giữ chỗ | Slot hold expired |
| Có căn quá cũ | Some listings are too old |
| Chưa gửi được / Chưa thể đề xuất căn | Could not send / Cannot propose listings yet |
| Căn còn trống không ạ? | Is this listing still available? |
| Xác nhận từng căn trước khi gửi. Căn chọn Đã thuê sẽ chuyển sang Đã thuê và không gửi. | Confirm each listing before sending. A listing marked Rented is set to Rented and not sent. |
| Xác nhận căn còn trống | Confirm availability |
| Còn trống / Đã thuê | Available / Rented |
| /tháng | /month |
| Quay lại chọn căn | Back to selection |
| Đã gửi {n} căn đề xuất; {m} căn đã chuyển Đã thuê | Sent {n} proposed listings; {m} marked Rented |
| Gấp | Urgent |
| Còn {n} phút giữ chỗ | {n} min of slot hold left |
| Đang giữ chỗ | Slot held |
| Chưa giữ chỗ | Slot not held |
| Còn {n} ngày | {n} days left |
| Tạm khoá đến {ngày} | Locked until {date} |
| căn khớp / đã chọn / căn đã đề xuất / phút | matching / selected / listings proposed / min |
| Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này. | The poster sees the photos, price, specs and the street-level address. Your name and phone are shown only after the poster confirms this listing. |
| Đã gửi {n} căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi. | You sent {n} listings for this request. Changing your selection and resending replaces the sent list. |
| Nhả chỗ đã giữ | Release held slot |
| Nhả chỗ đã giữ cho môi giới khác? | Release the held slot for other agents? |
| Đã nhả chỗ đã giữ | Held slot released |
| {Địa chỉ xưng} chưa có căn nào khớp | No matching listings yet |
| Thêm căn mới phù hợp yêu cầu này, rồi quay lại để đề xuất. | Add a listing that fits this request, then come back to propose it. |
| Thêm căn mới | Add new listing |
| {n} căn khớp | {n} matching listings |
| Chọn tối đa {n} căn | Pick up to {n} listings |
| Chỉ chọn tối đa {n} căn | You can pick at most {n} listings |
| Hiện 30 căn khớp nhất trong {n} căn. | Showing the 30 best matches out of {n}. |
| Đã ghi: {Địa chỉ xưng} không có căn hợp khách này. Lần này không tính là bỏ lỡ khách. | Noted: no listing fits this client. This will not count as a missed client. |
| Không có căn hợp | No matching listing |
| Đã ẩn các căn không khớp tiêu chí cứng: {danh sách}. | Hidden listings that miss hard criteria: {list}. |
| {n} căn không còn trống bị ẩn. | {n} unavailable listings hidden. |
| {n} căn quá cũ (trên 60 ngày) bị ẩn. | {n} listings older than 60 days hidden. |
| Đã ghi | Noted |
| Gửi đề xuất | Send proposal |
| Gửi {n} căn đề xuất / Đã gửi {n} căn | Send {n} proposed listings / Sent {n} listings |

(Chỗ «{Địa chỉ xưng}» là `UI.address()` = em/anh/chị tuỳ cài đặt; bản tiếng Anh bỏ xưng hô như bảng trên.)

## C. Màn «Đề xuất nhận được» (pages-xboard.js)

| Tiếng Việt | Tiếng Anh đề xuất |
|---|---|
| Đề xuất nhận được | Proposals received |
| Đầy đủ / Cơ bản / Trống | Fully furnished / Basic / Unfurnished |
| Cho phép / Hỏi chủ / Không | Allowed / Ask owner / Not allowed |
| /tháng | /month |
| Chưa có giá | No price |
| Đã thuê / Đã xác nhận | Rented / Confirmed |
| Đã shortlist / Bỏ shortlist / Shortlist | Shortlisted / Remove from shortlist / Shortlist |
| Bỏ qua / Bỏ bỏ qua | Skip / Undo skip |
| Chi tiết | Details |
| Hợp {n} | Fit {n} |
| Môi giới {nhãn} | Agent {label} |
| {n} căn từ {m} môi giới · đã mở liên hệ / liên hệ chưa mở | {n} listings from {m} agents · contact unlocked / contact locked |
| 0 căn · chưa có môi giới nào gửi | 0 listings · no agent has sent any yet |
| còn {n} ngày / đã hết hạn / đã đóng | {n} days left / expired / closed |
| Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được. | Phone numbers are shown for agents of confirmed listings; house numbers stay hidden. A confirmed listing cannot be withdrawn. |
| Tên và số điện thoại môi giới chỉ hiện sau khi bạn xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được. | Agent names and phones appear only after you confirm (house numbers stay hidden). A confirmed listing cannot be withdrawn. |
| Yêu cầu đã hết 7 ngày / đã đóng, chỉ xem được. | Request expired after 7 days / closed; view only. |
| Chưa ai đề xuất | No proposals yet |
| Em báo ngay khi có môi giới gửi căn cho yêu cầu này. | We will notify you as soon as an agent sends a listing for this request. |
| {n} căn đã xác nhận · {m} môi giới | {n} confirmed listings · {m} agents |
| Chưa xác nhận | Unconfirmed |
| Căn được đề xuất · {n} | Proposed listings · {n} |
| Đóng yêu cầu | Close request |
| Chọn ít nhất 2 căn để so sánh | Pick at least 2 listings to compare |
| Quay lại và shortlist thêm căn. Xác nhận 1 căn vẫn được từ màn danh sách. | Go back and shortlist more listings. You can still confirm a single listing from the list. |
| Quay lại | Back |
| Giá / Hợp / Diện tích / Phòng / Cọc / Nội thất / Thú cưng / Trống / Khu | Price / Fit / Area / Rooms / Deposit / Furnishing / Pets / Available / District |
| {n} tháng | {n} months |
| Giá rẻ hơn và điểm hợp cao hơn được tô nhấn. Số nhà vẫn ẩn. Xác nhận sẽ mở liên hệ với môi giới của các căn này. | Lower prices and higher fit scores are highlighted. House numbers stay hidden. Confirming unlocks contact with the agents of these listings. |
| Xác nhận {n} căn | Confirm {n} listings |
| So sánh {n} căn | Compare {n} listings |
| Xác nhận {n} căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được. | Confirm {n} listings? Contact with their agents will be unlocked and cannot be withdrawn. |
| Đã mở liên hệ | Contact unlocked |
| Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo. | Close this request? Other agents will get a notice. |
| Đã đóng yêu cầu | Request closed |

## D. Chữ do máy chủ trả (cần dịch phía máy chủ, không vào bảng này)
- `refusal.text` (lý do từ chối gửi đề xuất) và `r.text_vi` (câu sau «Không có căn hợp»).
- `r.seen_label` («Chưa xem», «Đã xem lúc HH:MM dd/mm»).
- `availability.label` (nhãn ngày trống, ví dụ «Trống ngay»).
- `freshness_label` (Mới / Cần cập nhật / Cũ / Rất cũ / Quá cũ) và `bedroom_choice_labels`.

Việc cần Khanh duyệt: (1) câu chữ cột Tiếng Anh; (2) xưng hô: bản Anh bỏ em/anh/chị; (3) cho phép sinh bảng vào `broker_text.py` rồi chạy `tools/gen_broker_i18n.py`.


## Câu đã đổi so với bản gốc (phiên landing, 06/12)
| Tiếng Việt | Gốc | Sửa |
|---|---|---|
| Yêu cầu liên môi giới | Cross-broker requests | Cross-agent requests |
| Từ môi giới khác · còn {n} ngày | From another broker · {n} days left | From another agent · {n} days left |
| Mở một khách rồi bấm Đăng tìm liên môi giới để gửi yêu cầu. | Open a client and tap Post to other brokers to send a request. | Open a client and tap Post to other agents to send a request. |
| yêu cầu đã gửi / yêu cầu từ môi giới khác | sent requests / requests from other brokers | sent requests / requests from other agents |
| Yêu cầu từ môi giới khác (ô số) / Gấp / cần trả lời sớm / không có yêu cầu gấp | Requests from other brokers / Urgent / needs a quick reply / no urgent requests | Requests from other agents / Urgent / needs a quick reply / no urgent requests |
| {a}/{b} môi giới đã trả lời | {a}/{b} brokers replied | {a}/{b} agents replied |
| Đã đủ môi giới | Enough brokers already | Enough agents already |
| Nhả chỗ đã giữ cho môi giới khác? | Release the held slot for other brokers? | Release the held slot for other agents? |
| Môi giới {nhãn} | Broker {label} | Agent {label} |
| {n} căn từ {m} môi giới · đã mở liên hệ / liên hệ chưa mở | {n} listings from {m} brokers · contact unlocked / contact locked | {n} listings from {m} agents · contact unlocked / contact locked |
| 0 căn · chưa có môi giới nào gửi | 0 listings · no broker has sent any yet | 0 listings · no agent has sent any yet |
| Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được. | Phone numbers are shown for brokers of confirmed listings; house numbers stay hidden. A confirmed listing cannot be withdrawn. | Phone numbers are shown for agents of confirmed listings; house numbers stay hidden. A confirmed listing cannot be withdrawn. |
| Tên và số điện thoại môi giới chỉ hiện sau khi bạn xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được. | Broker names and phones appear only after you confirm (house numbers stay hidden). A confirmed listing cannot be withdrawn. | Agent names and phones appear only after you confirm (house numbers stay hidden). A confirmed listing cannot be withdrawn. |
| Em báo ngay khi có môi giới gửi căn cho yêu cầu này. | We will notify you as soon as a broker sends a listing for this request. | We will notify you as soon as an agent sends a listing for this request. |
| {n} căn đã xác nhận · {m} môi giới | {n} confirmed listings · {m} brokers | {n} confirmed listings · {m} agents |
| Giá / Hợp / Diện tích / Phòng / Cọc / Nội thất / Thú cưng / Trống / Khu | Price / Fit / Area / Rooms / Deposit / Furnishing / Pets / Available / Area | Price / Fit / Area / Rooms / Deposit / Furnishing / Pets / Available / District |
| Giá rẻ hơn và điểm hợp cao hơn được tô nhấn. Số nhà vẫn ẩn. Xác nhận sẽ mở liên hệ với môi giới của các căn này. | Lower prices and higher fit scores are highlighted. House numbers stay hidden. Confirming unlocks contact with the brokers of these listings. | Lower prices and higher fit scores are highlighted. House numbers stay hidden. Confirming unlocks contact with the agents of these listings. |
| Xác nhận {n} căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được. | Confirm {n} listings? Contact with their brokers will be unlocked and cannot be withdrawn. | Confirm {n} listings? Contact with their agents will be unlocked and cannot be withdrawn. |
| Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo. | Close this request? Other brokers will get a notice. | Close this request? Other agents will get a notice. |
