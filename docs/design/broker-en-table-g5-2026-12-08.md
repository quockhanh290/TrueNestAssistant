# Bảng đối chiếu tiếng Anh nhóm 5: Lịch xem + Ghi deal (08/12/2026)

> **Khanh đã chọn 08/12 (thắng cột English khi khác), đã áp vào bảng bên dưới:**
> - C1: Việt «Ghi deal» / «Ghi giao dịch» đổi thành «Ghi nhận giao dịch»; English «Record transaction» (chờ Khanh xác nhận chữ Anh khi duyệt bảng). Khoá đã có `Ghi nhận giao dịch` = «Record the deal» (`broker_text.py` 519, `i18n-en.js` 322, đang dùng ở nút `pages-listings.js` 84) phải đổi bản Anh thành «Record transaction».
> - C2: tab «Đã xem» = «Past».
> - C3: Chốt / Sắp chốt / Cân nhắc / Loại = «Yes / Likely / Maybe / No»; bốn câu «đã ghi» viết lại cho khớp (dòng 101–104).
> - C4: chưa hỏi; giữ đề xuất (dùng lại «Viewed»).
> - Phạm vi: gộp /deals, /deals/:id và khung form dùng chung vào nhóm 5.

> **Cập nhật theo B3a (abdb1419): +2 dòng (271, 272), bỏ 0 dòng, tổng 264 câu mới** (262 cũ + 2; bảng có 272 dòng vì vài dòng ghi dùng lại khoá, số 262 lấy từ lần lập trước). Màn Buổi xem làm lại: trạng thái từng căn thành icon 18px (chờ / xem được / không xem được) có aria + chú giải ba icon, hai nút tròn 40px thay hai nút chữ «Xem được / Không xem được», thêm «Nhắn {channel}» và «Đổi giờ cả buổi» ở cuối thẻ buổi nhiều căn. Chữ không mất, chỉ đổi chỗ hiện (dòng 31, 32, 40, 41, 46 đã sửa cột «Chỗ hiện»).

> **Khanh duyệt nguyên văn 08/12 (sau B3a):** C5 chú giải icon đồng hồ = «Pending» (khoá riêng «Chờ xác nhận|legend»); C6 đổi HẾT «Ghi hoa hồng»/«Ghi nhận hoa hồng»/«Ghi deal»/«Ghi giao dịch» (nút + tên màn, v3 và v2) thành «Ghi nhận giao dịch» = «Record transaction»; chữ «Hoa hồng» chỉ còn ở số tiền và màn danh sách Hoa hồng. Bốn câu «đã ghi» Khanh sửa: chỉ «Yes / Likely / Maybe / No» (vd «Recorded: Yes»).

Số câu mới cần duyệt: **264** (Danh sách Lịch xem 22 · Chi tiết buổi xem + các hộp 67 · Kết quả buổi xem 31 · Đặt lịch xem 15 · Ghi nhận hoa hồng 36 · Hoa hồng (danh sách + sửa) 47 · Khung form dùng chung 12 · Chữ do máy chủ gửi về 34); trong đó 3 (K1, K2, K5; K3 là trùng nội bộ) khoá xung đột với khoá đã có (mục «Khoá trùng chữ mà nghĩa khác»).
Số câu đã có khoá (EN, G4_EN, G6_EN) và dùng lại ở các màn này: **khoảng 40**, không liệt kê lại: Lịch xem, Buổi xem, Khách, Gọi, khách (đi với «the»), căn, {n} căn (có cả bản «one»), Chờ xác nhận, Đã xem, Đã hủy lịch xem, Đã hủy, Đã hẹn, Đã qua giờ hẹn, Ghi chú, Khách không đến, Đặt lịch xem|button, Chọn khách, Ghi nhận hoa hồng, Gửi căn cho khách, Đang lưu…, Thử lại, Đóng, Hủy, Hôm nay, Đã thuê, Đã cọc, Còn trống, {n} tháng, Số điện thoại, Chưa chọn căn nào, Chưa có căn nào, Không có căn nào khớp, danh sách căn, tháng này...

Phạm vi: `webapp/static/v3/pages-viewings.js` (`/viewings`, `/viewings/:id`, các hộp Chọn giờ / Chốt giờ và căn / Đổi giờ / Phản hồi, kể cả câu BOOKALL 08/12 đã bọc `T()` nhưng chưa có khoá), `pages-viewing-outcome.js` (`/viewings/:id/outcome`), `pages-forms-more.js` (`/viewings/new` và `/deals/new`). Thêm hai thứ ngoài danh sách tệp của kế hoạch nhưng nằm ngay luồng «Ghi deal», xin gộp vào nhóm này: `pages-deals.js` (`/deals` danh sách hoa hồng, `/deals/:id` sửa/xoá; đang không thuộc nhóm nào) và chữ khung form dùng chung hiện trên các màn này (`forms3.js`, `listpick.js`). Chữ máy chủ: `db/viewings.py`, `listings/write_core.py`, `db/deal_outcome.py`, `db/deals.py`, `db/deal_source.py`, `db/xbroker_rent.py`, `webapp/api_clients_deals.py` (chỉ đọc). Bỏ qua Quản trị, tin bot (nhắc lịch, `time_notice_text` gửi khách đã song ngữ theo ngôn ngữ trang khách, không dịch).

Cột Nguồn: `app` = tệp trang; `dùng chung` = forms3/listpick/ui; `máy chủ` = câu máy chủ dựng. «Cần khuôn» = code đang ghép chuỗi hoặc có chỗ xưng hô, phải đổi sang `T(câu, {…})` mới dịch được. Giọng: ngắn kiểu app, môi giới là «you», TrueNest là chủ thể (không «em»), giá «28M», ngày «Tue, 8 Dec», số ít ghi rõ chữ (`|one`). Khoá có đuôi `|…` là khoá tách theo cơ chế `TK` đã dùng ở g4. `__ADDRESS__`/`UI.address()` bỏ ở bản Anh.

Lưu ý chung: `pages-viewing-outcome.js`, `pages-forms-more.js`, `pages-deals.js` hiện chưa khai báo `T` (`UI.T`) nên mọi chuỗi ở ba tệp này (và phần lớn chuỗi trần trong `pages-viewings.js`) đều phải bọc `T()` khi code; cột Ghi chú chỉ ghi «cần khuôn» khi còn có chỗ ghép chuỗi.

## 1. Danh sách Lịch xem (`/viewings`, ba tab Sắp tới / Chờ chốt / Đã xem)

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Nút nhỏ đầu trang | Đặt lịch | Book | app | ngắn hơn «Book a viewing» (khoá `Đặt lịch xem\|button`) vì nút `--sm` |
| 2 | Tab 1 | Sắp tới | Upcoming | app | số đếm đứng sau, không dịch |
| 3 | Tab 2 | Chờ chốt | To confirm | app | khác «Chờ chốt xem» (= Awaiting viewing time) ở g4 |
| 4 | Tab 3 | Đã xem\|tab | Past | app | Khanh chọn C2; khoá «Đã xem» đã có = Viewed; tab này gồm cả lịch hủy, chưa ghi kết quả |
| 5 | Tiêu đề nhóm tab Chờ chốt | Chờ {address} xác nhận | Waiting for your confirmation | app | cần khuôn: code ghép `UI.address()` |
| 6 | Đếm nhóm (Chờ chốt, Chưa ghi kết quả, Đã qua) | {n} lịch | {n} viewings | app | số ít: 1 viewing; code ghép `n + ' lịch'`, cần khuôn `{n}` và `\|one` |
| 7 | Nhóm tab Đã xem | Chưa ghi kết quả | Results not recorded | app |  |
| 8 | Nhóm tab Đã xem | Đã qua | Past | app |  |
| 9 | Đếm nhóm theo ngày (tab Sắp tới) | {n} buổi | {n} viewings | app | số ít: 1 viewing; «lịch» và «buổi» cùng nghĩa, đề xuất code dùng một khoá {n} lịch |
| 10 | Tiêu đề ngày, nối đuôi | · Hôm nay | · Today | app | dùng lại khoá «Hôm nay», code ghép `' · Hôm nay'` nên cần khuôn «{day} · Hôm nay» |
| 11 | Rỗng tab Chờ chốt | Không có lịch chờ xác nhận. | Nothing waiting for confirmation. | app |  |
| 12 | Rỗng tab Đã xem | Chưa có buổi xem nào đã qua. | No past viewings yet. | app |  |
| 13 | Rỗng tab Sắp tới | Chưa có lịch sắp tới. | No upcoming viewings. | app |  |
| 14 | Rỗng cả màn: tiêu đề | Chưa có lịch xem sắp tới | No upcoming viewings | app |  |
| 15 | Rỗng cả màn: mô tả | Đặt lịch xem cho khách, hoặc đặt từ thẻ căn. | Book a viewing for a client, or from a listing card. | app |  |
| 16 | Cụm «đang tải / lỗi» ghép tên | lịch xem | viewings | app | cần kiểm khung `UI.load`/`U3.loadError` ghép «Couldn't load {what}»; tên danh từ |
| 17 | Dòng buổi: nhãn người gọi khi thiếu tên | (Khách) | Client | app | dùng lại «Khách» |
| 18 | Dòng buổi, dòng phụ khi có căn không tên | ({n} căn) | {n} listings | app | dùng lại khoá «{n} căn» (có «one»); code đang ghép `nl + ' căn'`, cần bọc `TN()` |
| 19 | Dòng buổi, dòng phụ liên hệ | Khách chọn {channel} | Client chose {channel} | app | cần khuôn; {channel} = Zalo / Telegram / WhatsApp giữ nguyên, «Gọi» dùng lại |
| 20 | Dòng buổi, dòng phụ quá giờ (chờ chốt) | đã quá giờ | time has passed | app | khoá chữ thường |
| 21 | Dòng buổi, dòng phụ quá giờ (đã hẹn) | đã qua giờ hẹn | past the set time | app | khoá chữ thường, khác «Đã qua giờ hẹn» (Past the set time) chỉ ở hoa/thường |
| 22 | Nhãn dòng khi còn câu hỏi kết quả | Ghi kết quả | Record result | app | cũng là nút ở chi tiết |
| 23 | Nhãn dòng khi đã ghi đủ | Đã ghi kết quả | Result recorded | app |  |
| 24 | Dòng phản hồi (đuôi dòng) | (Nhận xét chung: {text}) | General feedback: {text} | app | dùng lại khoá đã có; code đang ghép `'Nhận xét chung: ' + …` ở `pages-viewings.js` dòng 89, cần bọc khuôn |
| 25 | Tên căn khi không có tiêu đề | Căn đã xem\|title | Viewed listing | app | khoá trùng K1: đổi khoá |

## 2. Chi tiết buổi xem (`/viewings/:id`) và các hộp

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 26 | Ô thông tin | Giờ hẹn | Time | app |  |
| 27 | Ô thông tin | Số căn | Listings | app |  |
| 28 | Ô thông tin, đầu danh sách căn | Căn sẽ xem | Listings to view | app |  |
| 29 | Khi không gắn căn | Chưa gắn căn | No listing attached | app |  |
| 30 | Ô thông tin | Liên hệ | Contact | app |  |
| 31 | Nút nhắn kênh khách chọn (ô Liên hệ; buổi nhiều căn còn đổi giờ được thì nút này chuyển xuống cuối thẻ, cạnh «Đổi giờ cả buổi», không lặp ở ô Liên hệ) | Nhắn {channel} | Message on {channel} | app | cần khuôn; B3a: code ghép `'Nhắn ' + channelName`, hai chỗ (ô Liên hệ và `withZalo`) |
| 32 | Khi chưa có số | Số hiện sau khi {address} xác nhận giờ | The number appears once you confirm the time | app | cần khuôn: code ghép `UI.address()` |
| 33 | Ô thông tin | Phản hồi | Feedback | app |  |
| 34 | Nút chép tin gửi khách | 📋 Chép tin gửi {channel} | 📋 Copy message for {channel} | app | cần khuôn; {channel} = SMS / Zalo / Telegram / WhatsApp |
| 35 | Toast chép được | Đã chép. Dán vào {channel} gửi khách nhé. | Copied. Paste it into {channel} and send it to the client. | app | cần khuôn |
| 36 | Toast chép lỗi | Chưa chép được, {address} giữ và chọn tin bên dưới. | Couldn't copy. Press and hold the message below to select it. | app | cần khuôn; đang ghép `\n` + nội dung tin |
| 37 | Khung báo | Lưu ý | Note | app |  |
| 38 | Dòng căn đã xoá: tên | Căn đã xoá | Deleted listing | app |  |
| 39 | Dòng căn đã xoá: mô tả | Căn không còn để mở | Listing no longer available | app |  |
| 40 | Căn trong buổi nhiều căn: nhãn aria của icon check-circle, chú giải ba icon, và nhãn aria của nút tròn ✓ (B3a: không còn pill chữ và nút chữ) | Xem được | Can view | app | cùng chữ ở ba chỗ; chú giải rộng 11px nên giữ ngắn |
| 41 | Như dòng 40: icon x-circle, chú giải, nhãn aria nút tròn ✕ | Không xem được | Can't view | app |  |
| 42 | Tóm tắt buổi nhiều căn | {n} căn · {ok} xem được · {pending} chờ | {n} listings · {ok} can view · {pending} pending | app | cần khuôn; code ghép 4 mảnh, đề xuất khuôn đủ câu |
| 43 | Tóm tắt, phần đuôi khi có căn không xem được | · {no} không xem được | · {no} can't view | app | cần khuôn |
| 44 | Nút bộ ba (buổi chờ) | Xác nhận | Confirm | app |  |
| 45 | Nút buổi nhiều căn chờ, tên hộp | Chốt giờ và căn | Confirm time and listings | app | đã bọc `T()`, thiếu khoá |
| 46 | Nút | Đổi giờ | Reschedule | app |  |
| 47 | Nút | Từ chối | Decline | app |  |
| 48 | Nút | Hủy lịch | Cancel viewing | app | khác khoá «Hủy lịch xem» đã có (cùng nghĩa) |
| 49 | Nút | Hẹn lại | Rebook | app |  |
| 50 | Nút | Ghi phản hồi | Add feedback | app |  |
| 51 | Nút | Ghi nhận giao dịch | Record transaction | app | Khanh chọn C1; khoá đã có `Ghi nhận giao dịch` (xem đầu bảng) |
| 52 | Nút (Đã xem / Khách không đến dùng lại) | Đã xem | Viewed | app | C4: dùng lại khoá «Đã xem» sẵn có |
| 53 | Dòng nhỏ khi chưa tới giờ hẹn | Sau giờ hẹn mới ghi kết quả | You can record the result after the set time | app |  |
| 54 | Hộp phản hồi: nhãn khi không có căn | Nhận xét chung | General feedback | app |  |
| 55 | Hộp phản hồi: ô nhập | Khách nói gì về căn này? | What did the client say about this listing? | app |  |
| 56 | Hộp phản hồi: dẫn | Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem. | Save the client's feedback to follow up after the viewing. | app |  |
| 57 | Hộp phản hồi: nút | 👍 Khách thích | 👍 Client liked it | app |  |
| 58 | Hộp phản hồi: nút | Bỏ qua, chỉ ghi đã xem | Skip, just mark as viewed | app |  |
| 59 | Hộp phản hồi: nút chính (cả nút đáy) | Lưu phản hồi | Save feedback | app |  |
| 60 | Toast sau lưu | Đã ghi buổi xem đã diễn ra | Viewing marked as done | app |  |
| 61 | Toast sau «Khách thích» | Đã ghi khách thích | Client liked it, recorded | app |  |
| 62 | Hộp Chọn giờ: tiêu đề | Chọn giờ xem | Choose a time | app |  |
| 63 | Hộp Chọn giờ: dòng đầu | {name} · khách chọn buổi {band} ngày {date} (giờ Việt Nam) | {name} · prefers {band} on {date} (Vietnam time) | app | cần khuôn; {band} = morning / afternoon / evening; {name} fallback «Khách» |
| 64 | Hộp Chốt giờ và căn: dòng đầu | {name} · khách chọn buổi {band} {date} (giờ Việt Nam) | {name} · prefers {band} on {date} (Vietnam time) | app | cần khuôn; cùng bản Anh với dòng trên, đề xuất code dùng một khuôn |
| 65 | Từ chỉ buổi | sáng | morning | app | khoá chữ thường |
| 66 | Từ chỉ buổi | chiều | afternoon | app |  |
| 67 | Từ chỉ buổi | tối | evening | app |  |
| 68 | Nút «Giờ khác» ở hai hộp | Giờ khác | Other time | app |  |
| 69 | Hộp Chốt giờ và căn: nhãn mỗi căn | Chủ nhà đồng ý | Owner agreed | app | đã bọc `T()`, thiếu khoá |
| 70 | Hộp Chốt giờ và căn: ghi chú | Mặc định tích cả ba. Bỏ tích căn nào thì căn đó thành «Không xem được» (khách thấy trên trang). Một giờ cho các căn đã tích. | All listings are ticked by default. Untick one to mark it “Can't view” (the client sees this on the page). One time applies to all ticked listings. | app | chữ Việt «cả ba» sai khi buổi có 2, 4 hoặc 5 căn: bản Anh bỏ ý «ba»; đề xuất sửa gốc Việt «Mặc định tích hết các căn.» |
| 71 | Hộp Chốt giờ và căn: nút chính | Xác nhận buổi · {n} căn | Confirm viewing · {n} listings | app | cần khuôn (code ghép 3 mảnh); số ít: 1 listing |
| 72 | Hộp Chốt giờ và căn: lỗi | Chọn một giờ trong buổi. | Pick a time within the client's chosen window. | app | đã bọc `T()`, thiếu khoá |
| 73 | Toast xác nhận (cả hai đường) | Đã xác nhận lịch xem | Viewing confirmed | app |  |
| 74 | Toast cũ bản app | Chưa dùng được, hãy cập nhật ứng dụng. | Not available yet. Please update the app. | app | đã bọc `T()`, thiếu khoá |
| 75 | Toast trả lời từng căn | Đã ghi: xem được cùng buổi | Recorded: can view at this time | app | đã bọc `T()`, thiếu khoá |
| 76 | Toast trả lời từng căn | Đã ghi: không xem được | Recorded: can't view | app | đã bọc `T()`, thiếu khoá |
| 77 | Hộp Đổi giờ: tiêu đề | Đổi giờ xem | Reschedule viewing | app |  |
| 78 | Hộp Đổi giờ: dòng đầu | {name} · giờ hiện tại {datetime} (giờ Việt Nam) | {name} · currently {datetime} (Vietnam time) | app | cần khuôn; {datetime} qua `UI.fmtDateTime` |
| 79 | Hộp Đổi giờ + form đặt lịch: nhãn | Ngày | Date | app |  |
| 80 | Hộp Đổi giờ + form đặt lịch: nhãn | Giờ | Time | app | cùng bản Anh với «Giờ hẹn», khác khoá |
| 81 | Hộp Đổi giờ: lỗi | Chọn ngày và giờ. | Pick a date and time. | app |  |
| 82 | Toast sau đổi giờ | Đã đổi giờ xem | Viewing rescheduled | app |  |
| 83 | Hộp hỏi Từ chối | Từ chối lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để {address} xem lại. | Decline this viewing? It moves to Cancelled and stays in your list. | app | cần khuôn; gốc Việt đọc ngượng («em vẫn giữ dòng»), đề xuất «Lịch chuyển sang Đã hủy và vẫn nằm trong danh sách.» |
| 84 | Hộp hỏi Hủy lịch | Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để {address} xem lại. | Cancel this viewing? It moves to Cancelled and stays in your list. | app | cần khuôn; khoá «Hủy lịch xem này? Lịch sẽ chuyển sang Đã hủy.» đã có ở nơi khác, đề xuất code dùng khoá đó cho cả hai |
| 85 | Hộp hỏi Khách không đến (cả chi tiết và màn kết quả) | Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến. | Record a no-show? The viewing moves to Cancelled with the note “No-show”. | app |  |
| 86 | Toast | Đã từ chối lịch xem | Viewing declined | app |  |
| 87 | Toast | Đã ghi khách không đến | No-show recorded | app |  |
| 88 | Chi tiết không tìm thấy: tiêu đề | Không tìm thấy buổi xem | Viewing not found | app |  |
| 89 | Chi tiết không tìm thấy: mô tả | Buổi xem này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập. | This viewing may have been deleted or belongs to another account. | app |  |
| 90 | Nút về | Về lịch xem | Back to viewings | app | cũng ở màn kết quả |
| 91 | Cụm «đang tải / lỗi» ghép tên | buổi xem | viewing | app | xem dòng 16 |
| 271 | Nút cuối thẻ buổi nhiều căn (đang chờ / quá giờ / đã hẹn), thay «Đổi giờ» khi buổi có từ 2 căn | Đổi giờ cả buổi | Reschedule all | app | B3a; mới, đã bọc `T()` nhưng chưa có khoá; «Reschedule viewing» (dòng 77) là tiêu đề hộp, giữ |
| 272 | Nhãn aria + chú giải icon đồng hồ (căn chờ xác nhận trong buổi nhiều căn) | Chờ xác nhận\|home | Pending | app | B3a; code dùng khoá trần «Chờ xác nhận» (đã có = Awaiting confirmation). Đề xuất tách `Chờ xác nhận\|home` = Pending vì chú giải ba icon nằm một dòng 11px nowrap, «Awaiting confirmation» làm dòng tràn 390px. Cần Khanh chọn (xem C5) |

## 3. Kết quả buổi xem (`/viewings/:id/outcome`, chỉ khách từ TrueNest)

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 92 | Tiêu đề màn | Kết quả buổi xem | Viewing result | app |  |
| 93 | Câu hỏi dưới tiêu đề + aria nhóm chọn | Khách thế nào ạ? | How did it go with the client? | app | gốc Việt có «ạ», bản Anh bỏ |
| 94 | Nhãn trên thẻ khách | Khách từ TrueNest | TrueNest client | app |  |
| 95 | Mức chọn 1 | Chốt | Yes | app | Khanh chọn C3; bốn mức đi chung một lựa chọn |
| 96 | Mức chọn 2 | Sắp chốt | Likely | app | Khanh chọn C3 |
| 97 | Mức chọn 3 | Cân nhắc | Maybe | app | Khanh chọn C3 |
| 98 | Mức chọn 4 | Loại | No | app | Khanh chọn C3 |
| 99 | Số căn trên thẻ | Căn {i}/{n} | Listing {i}/{n} | app | cần khuôn |
| 100 | Căn đã ghi: dòng đầu | Đã ghi: {result} | Recorded: {result} | app | cần khuôn; {result} là bốn câu dưới |
| 101 | Kết quả đã ghi | khách đã chốt | Yes | app | viết lại theo C3; máy chủ cũng gửi `OUTCOME_DONE_VI` cùng chữ Việt (dòng 148), bản Anh phía máy chủ cũng phải khớp |
| 102 | Kết quả đã ghi | đang tiến tới chốt | Likely | app | viết lại theo C3 |
| 103 | Kết quả đã ghi | khách còn cân nhắc | Maybe | app | viết lại theo C3 |
| 104 | Kết quả đã ghi | khách đã loại | No | app | viết lại theo C3 |
| 105 | Gợi ý khi chọn Chốt | Lưu xong sẽ hỏi ghi nhận giao dịch để TrueNest tính phí. | After saving, you'll be asked to record the transaction so TrueNest can work out the fee. | app | đổi theo C1 |
| 106 | Hỏi sau khi ghi Chốt | Ghi nhận giao dịch luôn để TrueNest tính phí nhé? | Record the transaction now so TrueNest can work out the fee? | app | đổi theo C1 |
| 107 | Nút trong thẻ + nút đáy sau khi lưu | Ghi nhận giao dịch | Record transaction | app | Khanh chọn C1; cùng khoá dòng 51 |
| 108 | Nút đáy phụ sau khi lưu / nút phụ khi không đến | Để sau | Later | app |  |
| 109 | Nút đáy chính (chưa chọn) | Lưu kết quả | Save result | app |  |
| 110 | Nút đáy chính (đã chọn) | Lưu kết quả · {n}/{total} căn | Save result · {n}/{total} listings | app | cần khuôn |
| 111 | Màn sau lưu: tiêu đề | Đã lưu kết quả | Result saved | app |  |
| 112 | Màn sau lưu: dòng phụ | Buổi xem với {name} · {when} | Viewing with {name} · {when} | app | cần khuôn; {name} fallback dùng lại «khách\|the» |
| 113 | Màn khách không đến: tiêu đề | (Đã ghi khách không đến) | No-show recorded | app | dùng lại khoá dòng 87 |
| 114 | Màn khách không đến: dòng phụ | Buổi xem chuyển sang Đã hủy với ghi chú Khách không đến. | The viewing moved to Cancelled with the note “No-show”. | app |  |
| 115 | Màn khách không đến: hỏi | Có muốn hẹn lại với {name} không? | Rebook with {name}? | app | cần khuôn |
| 116 | Rỗng: đã hủy, tiêu đề | Lịch này đã hủy | This viewing is cancelled | app |  |
| 117 | Rỗng: đã hủy, mô tả | Buổi xem này đã bị hủy nên không ghi kết quả được. Xem lại ở Lịch xem. | This viewing was cancelled, so no result can be recorded. See it under Viewings. | app |  |
| 118 | Rỗng: đã ghi không đến, tiêu đề | Buổi xem này đã ghi khách không đến | This viewing is already marked as a no-show | app |  |
| 119 | Rỗng: đã ghi không đến, mô tả | Lịch đã chuyển sang Đã hủy. Xem lại ở Lịch xem. | It moved to Cancelled. See it under Viewings. | app |  |
| 120 | Rỗng: đã có kết quả, tiêu đề | Buổi xem này đã có kết quả | This viewing already has a result | app |  |
| 121 | Rỗng: đã có kết quả, mô tả | Câu này đã xử lý rồi. Xem lại kết quả ở Lịch xem. | Already answered. See the result under Viewings. | app |  |
| 122 | Không tìm thấy: tiêu đề | Lịch này không còn nữa | This viewing no longer exists | app |  |
| 123 | Không tìm thấy: mô tả | Buổi xem này có thể đã bị hủy hoặc không phải khách từ TrueNest của tài khoản đang đăng nhập. | This viewing may have been cancelled, or it isn't a TrueNest client of this account. | app |  |

## 4. Đặt lịch xem (`/viewings/new`)

Tiêu đề màn và nút đáy «Đặt lịch xem» dùng lại khoá `Đặt lịch xem|button` = Book a viewing (code đang dùng khoá trần, trùng K2). «Khách», «Chọn khách», «Ghi chú» đã có.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 124 | Ô chọn khách: gợi ý | Chọn khách… | Choose client… | app |  |
| 125 | Ô gõ tên | Hoặc gõ tên khách chưa chọn ở trên | Or type a client not in the list | app | gốc Việt đọc ngượng, đề xuất «Hoặc gõ tên khách chưa có trong danh sách» |
| 126 | Ô gõ tên: gợi ý | Tên khách | Client name | app |  |
| 127 | Lỗi thiếu khách | Chọn khách trong danh sách, hoặc gõ tên khách bên dưới | Pick a client from the list, or type a name below | app |  |
| 128 | Mục | Căn xem | Listings to view | app |  |
| 129 | Nhãn | Căn (có thể chọn nhiều) | Listings (pick as many as you like) | app |  |
| 130 | Rỗng của ô chọn căn | Chưa chọn căn nào (không bắt buộc) | No listings picked (optional) | app |  |
| 131 | Mục | Thời gian (giờ Việt Nam) | When (Vietnam time) | app |  |
| 132 | Nhãn | Ghi chú cho buổi xem | Note for the viewing | app |  |
| 133 | Dòng «đã hẹn ngày này» | Đã hẹn ngày này: {times} | Already booked that day: {times} | app | cần khuôn |
| 134 | Tên khung tải/lỗi | form đặt lịch | booking form | app | xem dòng 16 |
| 135 | Thẻ xong | Đã đặt lịch xem | Viewing booked | app |  |
| 136 | Dòng ngày trong thẻ xong | (dd/mm/yyyy) | 8 Dec | app | code tự ghép `d[3]/d[2]/d[1]`, cần đổi sang `isoDay()` (ra «8 Dec») |
| 137 | Khung cảnh báo | Trùng giờ | Time clash | app | nội dung là câu máy chủ ở dòng 143 |
| 138 | Nút đáy chính sau xong | Xem lịch xem | See viewings | app |  |
| 139 | Nút đáy phụ sau xong | Đặt lịch khác | Book another | app |  |

## 5. Ghi nhận hoa hồng (`/deals/new`)

Tiêu đề màn «Ghi nhận hoa hồng» dùng lại khoá đã có (Record commission). «Khách», «Chọn khách», các ô khách chung xem mục 4.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 140 | Nút đáy chính | Lưu hoa hồng | Save commission | app |  |
| 141 | Tên khung tải/lỗi | form hoa hồng | commission form | app | xem dòng 16 |
| 142 | Mục | Căn đã chốt | Closed listing | app |  |
| 143 | Nhãn | Chọn căn đã chốt | Choose the closed listing | app |  |
| 144 | Chọn «không căn» | Không gắn căn | No listing | app |  |
| 145 | Rỗng của ô chọn căn | Không gắn căn nào | No listing attached | app |  |
| 146 | Mục | Số tiền | Amount | app |  |
| 147 | Nhãn | Hoa hồng nhận được | Commission received | app |  |
| 148 | Ô tiền gợi ý (14tr) | 14tr | 14M | app | ví dụ; theo luật giá «28M» |
| 149 | Nhãn | Ngày chốt | Closing date | app |  |
| 150 | Lỗi ngày chốt tương lai | Ngày chốt không được ở tương lai. | Closing date can't be in the future. | app |  |
| 151 | Lỗi ngày chốt sai | Ngày chốt chưa đúng. | That closing date isn't valid. | app |  |
| 152 | Mục | Điều khoản (chỉ để ghi) | Terms (for the record only) | app |  |
| 153 | Nhãn | Giá thuê mỗi tháng | Rent per month | app |  |
| 154 | Ô tiền gợi ý (17tr) | 17tr | 17M | app |  |
| 155 | Nhãn | Ngày dọn vào | Move-in date | app |  |
| 156 | Nhãn | Thời hạn thuê (tháng) | Lease term (months) | app |  |
| 157 | Gợi ý ô số tháng | Gõ số tháng khác | Type another number of months | app |  |
| 158 | Nhãn ô ghi chú | Nội dung ghi chú | Note | app |  |
| 159 | Báo trùng: tiêu đề | Khoản này đã ghi trước đó | Already recorded | app |  |
| 160 | Báo trùng: nội dung | Cùng khách và cùng căn đã có khoản hoa hồng trong 30 ngày qua nên không ghi thêm lần nữa. | This client and listing already have a commission in the last 30 days, so it wasn't recorded again. | app |  |
| 161 | Báo trùng: liên kết | Xem hoa hồng › | View commissions › | app |  |
| 162 | Thẻ xong: tiêu đề | Đã ghi hoa hồng | Commission recorded | app | khác khoá «Hoa hồng ghi nhận» đã có (cùng nghĩa) |
| 163 | Thẻ xong, khi phí được miễn thử nghiệm | Đã ghi nhận hoa hồng. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn. | Commission recorded. The referral fee is waived during the trial period. | app |  |
| 164 | Thẻ xong, khi không có phí (đầu câu) | Đã ghi nhận hoa hồng. | Commission recorded. | app | cần khuôn: sau đó nối câu máy chủ (dòng 144) |
| 165 | Thẻ xong, khi có phí | Khoản này đang <b>chờ trả phí giới thiệu</b>. Chuyển khoản theo hướng dẫn rồi gửi ảnh chứng từ cho bot. | This deal is <b>waiting for its referral fee</b>. Transfer it as instructed, then send the receipt photo to the bot. | app | cần khuôn: câu chứa thẻ `<b>`, tách thành khuôn có `{bold}` |
| 166 | Nhãn trạng thái | Chờ trả phí giới thiệu | Referral fee due | app |  |
| 167 | Dòng thông tin | Hoa hồng | Commission | app |  |
| 168 | Giá trị tiền | {n} đ | {n} ₫ | app | cần khuôn đơn vị: ra «14,000,000 ₫» |
| 169 | Dòng thông tin | Phí giới thiệu cần chuyển | Referral fee to transfer | app |  |
| 170 | Dòng thông tin | Ngân hàng | Bank | app |  |
| 171 | Dòng thông tin | Nội dung chuyển khoản | Transfer reference | app |  |
| 172 | Ghi chú sau khi ghi | Khách đã được chuyển sang trạng thái Đã thuê. | The client is now marked Rented. | app |  |
| 173 | Ghi chú sau khi ghi | Đã chuyển căn sang Đã cho thuê. | The listing is now marked Rented. | app |  |
| 174 | Nút đáy chính sau xong | Xem hoa hồng | View commissions | app |  |
| 175 | Nút đáy phụ sau xong | Ghi khoản khác | Record another | app |  |

## 6. Hoa hồng: danh sách (`/deals`) và sửa/xoá (`/deals/:id`)

Hai route này không có trong bảng nhóm nào; đề xuất gộp vào nhóm 5. «MoMo» là tên riêng giữ nguyên.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 176 | Tên màn | (Hoa hồng) | Commission | app | tên route + tiêu đề trang; dùng lại khoá dòng 167 |
| 177 | Ô số liệu | Giao dịch | Deals | app | khoá trùng K3: fallback tên khách «Giao dịch» đổi sang `Giao dịch\|one` = Deal |
| 178 | Gợi ý ô | đã chốt trong tháng | closed this month | app |  |
| 179 | Nhãn ô | Hoa hồng {month} | Commission, {month} | app | cần khuôn; {month} = «tháng 12/2026» → «Dec 2026» |
| 180 | Gợi ý ô | tổng {n} giao dịch | {n} deals in total | app | cần khuôn; số ít: 1 deal in total |
| 181 | Gợi ý ô khi trống | chưa có giao dịch | no deals yet | app |  |
| 182 | Dòng đếm | {n} giao dịch | {n} deals | app | số ít: 1 deal; cần khuôn |
| 183 | Dòng đếm khi trống / tiêu đề rỗng | Chưa có giao dịch trong tháng | No deals this month | app |  |
| 184 | Rỗng, mô tả | Bấm Ghi nhận hoa hồng ở trên khi chốt được một căn. | Tap Record commission above when you close a listing. | app | cần khuôn: nhắc tên nút; có hai bản (có «ở trên» khi nút đã ở đầu trang) cùng chữ |
| 185 | Rỗng toàn màn: tiêu đề | Chưa có giao dịch | No deals yet | app |  |
| 186 | Ô phí | Phí giới thiệu còn nợ | Referral fee owed | app |  |
| 187 | Ô phí, gợi ý | không còn nợ · | no balance · | app | ghép tiền tố |
| 188 | Ô phí, gợi ý | đã nộp {amount} trong tháng | {amount} paid this month | app | cần khuôn |
| 189 | Ô phí khi miễn | được miễn | waived | app |  |
| 190 | Ô phí khi miễn, gợi ý | giai đoạn thử nghiệm miễn phí giới thiệu | referral fee waived during the trial | app |  |
| 191 | Tiêu đề nhóm | Không còn nợ phí giới thiệu | No referral fee owed | app |  |
| 192 | Tiêu đề nhóm | Đã trả phí giới thiệu | Referral fee paid | app |  |
| 193 | Tiêu đề nhóm | Còn nợ phí giới thiệu | Referral fee owed | app | cùng bản Anh dòng 186, khác khoá |
| 194 | Tiêu đề nhóm | Đã chốt | Closed | app |  |
| 195 | Nhãn dòng | Đã trả phí | Fee paid | app |  |
| 196 | Nhãn dòng | Chờ phí | Fee due | app |  |
| 197 | Khi thiếu ngày chốt | chưa có ngày chốt | no closing date | app |  |
| 198 | Chi tiết: các mốc (aria) | Các mốc giao dịch | Deal milestones | app |  |
| 199 | Mốc 1 | Chốt thuê | Lease closed | app |  |
| 200 | Mốc 1, phụ | {date} · hoa hồng {amount} | {date} · commission {amount} | app | cần khuôn; {date} dd/mm/yyyy → «25 Dec» |
| 201 | Mốc 2 | Phí giới thiệu | Referral fee | app |  |
| 202 | Mốc 2, phụ | Đã trả phí giới thiệu, TrueNest đã xác nhận | Referral fee paid and confirmed by TrueNest | app |  |
| 203 | Mốc 2, phụ | Chờ admin duyệt · đã gửi ảnh hóa đơn | Awaiting admin review · receipt photo sent | app |  |
| 204 | Mốc 2, phụ | Phí giới thiệu được miễn trong giai đoạn thử nghiệm | Referral fee waived during the trial period | app |  |
| 205 | Mốc 2, phụ | Không có phí giới thiệu phải trả | No referral fee to pay | app |  |
| 206 | Mốc 2, phụ | Chưa trả phí giới thiệu · gửi ảnh chứng từ chuyển khoản cho bot | Referral fee not paid yet · send the transfer receipt photo to the bot | app |  |
| 207 | Chi tiết bị khoá | Giao dịch này đã trả phí giới thiệu nên không sửa hoặc xóa được. Cần chỉnh thì nhắn admin ạ. | This deal's referral fee is paid, so it can't be edited or deleted. Message the admin if it needs a change. | app | «ạ» bỏ ở bản Anh |
| 208 | Chi tiết bị khoá | Hóa đơn của giao dịch này đang chờ admin duyệt. Chờ admin xong hoặc nhắn admin ạ. | This deal's receipt is awaiting admin review. Wait for the admin, or message them. | app |  |
| 209 | Tiêu đề màn sửa | Sửa hoa hồng | Edit commission | app |  |
| 210 | Mục | Thông tin giao dịch | Deal details | app |  |
| 211 | Nhãn | Hoa hồng nhận được (đồng) | Commission received (₫) | app |  |
| 212 | Lỗi ô | Nhập số tiền hoa hồng. | Enter the commission amount. | app |  |
| 213 | Nút | Xóa giao dịch | Delete deal | app |  |
| 214 | Hộp hỏi xoá | Xóa giao dịch này? Thao tác không thể hoàn tác và admin sẽ được báo. | Delete this deal? This can't be undone and the admin will be notified. | app |  |
| 215 | Sau xoá | Đã xóa giao dịch ✓ | Deal deleted ✓ | app |  |
| 216 | Hỏi trạng thái khách sau xoá | Khách {name} đang là Đã thuê. Đổi lại thành: | {name} is marked Rented. Change it back to: | app | cần khuôn; {name} fallback «Khách này» → «This client» |
| 217 | Lựa chọn | Đang đàm phán | Negotiating | app | khác khoá «Đàm phán» đã có (cùng bản Anh) |
| 218 | Lựa chọn | Giữ nguyên | Keep as is | app |  |
| 219 | Nút đáy chính | Lưu thay đổi | Save changes | app |  |
| 220 | Toast | Chưa có thay đổi để lưu. | No changes to save. | app |  |
| 221 | Toast | Đã sửa ✓ | Saved ✓ | app |  |
| 222 | Tên khung tải/lỗi | hoa hồng | commissions | app | xem dòng 16 |
| 223 | Tên khung tải/lỗi | giao dịch | deal | app | xem dòng 16 |

## 7. Khung form dùng chung hiện trên các màn này (`forms3.js`, `listpick.js`)

Khung cùng dùng ở form khác (khách, căn): nếu nhóm «Dùng chung còn lại» đã nhận các câu này thì bỏ khỏi bảng này.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 224 | Đóng app khi form dở | Có thay đổi chưa lưu. Đóng app sẽ hỏi lại. | You have unsaved changes. Closing the app will ask first. | dùng chung |  |
| 225 | Báo khi khách điền sẵn không còn | Không tìm thấy khách hoặc khách không thuộc tài khoản này. | Client not found or not in this account. | dùng chung |  |
| 226 | Báo khi căn điền sẵn không còn | Không tìm thấy căn hoặc căn không thuộc tài khoản này. | Listing not found or not in this account. | dùng chung |  |
| 227 | Dấu sao nhãn bắt buộc (title) | Bắt buộc | Required | dùng chung |  |
| 228 | Đơn vị ô tiền | đ/tháng | ₫/month | dùng chung | ô giá thuê; ô hoa hồng dùng «₫» |
| 229 | Lỗi thời hạn thuê | Thời hạn thuê từ 1 đến 60 tháng | Lease term must be 1 to 60 months | dùng chung | chip 6 / 12 / 24 dùng lại «{n} tháng» |
| 230 | Hộp chọn căn: tiêu đề | Chọn căn | Choose listings | dùng chung |  |
| 231 | Hộp chọn căn: tiêu đề khi chọn nhiều | Chọn căn xem | Choose listings to view | dùng chung |  |
| 232 | Hộp chọn căn: nhóm đã chọn | Căn đã chọn | Selected listings | dùng chung |  |
| 233 | Hộp chọn căn: nút đóng (aria) | (Đóng) | Close | dùng chung | dùng lại «Đóng» |
| 234 | Hộp chọn căn: ô tìm (aria) | Tìm căn | Search listings | dùng chung | gợi ý «Tìm theo tên, khu vực…» đã có |
| 235 | Hộp chọn căn: khi lọc ra rỗng | Thử đổi từ khoá. | Try a different keyword. | dùng chung |  |
| 236 | Hộp chọn căn: khi chưa có căn | Thêm căn trước, rồi quay lại chọn. | Add a listing first, then come back to choose. | dùng chung |  |

## 8. Chữ do máy chủ gửi về (hiện ở các màn trên; «Nguồn = máy chủ»)

Năm nhãn trạng thái buổi xem (`status_label`: Đã hẹn, Chờ xác nhận, Đã xem, Đã hủy, Đã qua giờ hẹn) đã có khoá, không liệt kê. Chữ có `{Pn}`/`{pn}` (xưng hô) là chỗ «cần khuôn»: máy chủ thế sẵn «anh/chị/em» trước khi gửi, câu Việt khác nhau từng người nên không khớp khoá; cần đường tra khoá thô (máy chủ gửi kèm mã loại) hoặc so khớp mẫu, như đã ghi ở g6.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 237 | Pill cạnh tên khách | Khách thuê | Renter | máy chủ | `source_label` (api_clients_deals.py); «Zalo»/«WhatsApp» cùng trường là tên riêng, giữ |
| 238 | Pill cạnh tên khách | Trang giới thiệu căn | Listing page | máy chủ | `source_label` |
| 239 | Cảnh báo sau đặt/đổi giờ | ⚠️ Giờ này trùng với {n} lịch khác trong vòng 1 tiếng. | ⚠️ This time is within 1 hour of {n} other viewings. | máy chủ | số ít: ⚠️ This time is within 1 hour of 1 other viewing. cần khuôn `{n}`; máy chủ đã thế số |
| 240 | Lỗi đặt lịch | Lịch xem cần có ngày giờ. {Pn} chọn giờ giúp em nhé. | A viewing needs a date and time. Please pick a time. | máy chủ | cần khuôn |
| 241 | Lỗi đặt lịch | Giờ hẹn đã qua rồi ạ. {Pn} chọn giờ khác giúp em nhé. | That time has already passed. Please pick another. | máy chủ | cần khuôn |
| 242 | Lỗi đặt lịch | Giờ hẹn xa hơn 1 năm. {Pn} chọn giờ gần hơn giúp em nhé. | That time is more than a year away. Please pick a closer date. | máy chủ | cần khuôn |
| 243 | Lỗi đặt lịch | Mỗi lịch xem tối đa 5 căn thôi ạ. {Pn} bỏ bớt căn giúp em nhé. | A viewing can include up to 5 listings. Please remove some. | máy chủ | cần khuôn |
| 244 | Lỗi đặt lịch | Có căn trong lịch không còn dùng được (đã xóa hoặc không phải của {pn}). {Pn} chọn lại căn giúp em nhé. | A listing in this viewing is no longer available (deleted or not yours). Please choose again. | máy chủ | cần khuôn |
| 245 | Hỏi trùng hồ sơ khách (đặt lịch) | Em tìm thấy hồ sơ khách “{name}”. {Pn} chọn hồ sơ này để đặt lịch nhé? | Found a client profile “{name}”. Use it to book this viewing? | máy chủ | cần khuôn |
| 246 | Thiếu hồ sơ khách (đặt lịch) | Chưa có hồ sơ khách này. {Pn} tạo hồ sơ trước rồi tiếp tục đặt lịch nhé? | No profile for this client yet. Create one first, then continue booking? | máy chủ | cần khuôn |
| 247 | Lỗi đổi giờ | Khi đổi lịch, giờ xem mới phải cách thời điểm hiện tại ít nhất 1 giờ. {Pn} chọn thời gian khác nhé. | When rescheduling, the new time must be at least 1 hour from now. Please pick another time. | máy chủ | cần khuôn |
| 248 | Lỗi xác nhận | Lịch này không còn chờ xác nhận. Muốn bỏ lịch thì {pn} dùng nút Hủy lịch nhé. | This viewing is no longer awaiting confirmation. To drop it, use Cancel viewing. | máy chủ | cần khuôn; trỏ nút «Hủy lịch» (dòng 48) |
| 249 | Lỗi | Lịch xem này không còn nữa. | This viewing no longer exists. | máy chủ |  |
| 250 | Lỗi | Lịch xem này đã đóng rồi ạ. | This viewing is already closed. | máy chủ |  |
| 251 | Lỗi xác nhận giờ | Lịch này khách đặt theo buổi, mình chọn giờ cụ thể trong buổi để xác nhận nhé. | The client booked a time window. Pick a specific time inside it to confirm. | máy chủ |  |
| 252 | Lỗi xác nhận giờ | Giờ này nằm ngoài buổi khách đã chọn, mình chọn một giờ trong buổi hoặc bấm Đổi giờ nhé. | That time is outside the client's window. Pick a time inside it, or tap Reschedule. | máy chủ | trỏ nút «Đổi giờ» (dòng 46) |
| 253 | Lỗi xác nhận giờ | Giờ này đã qua rồi, mình chọn giờ khác trong buổi hoặc bấm Đổi giờ nhé. | That time has already passed. Pick another time in the window, or tap Reschedule. | máy chủ |  |
| 254 | Lỗi buổi nhiều căn | Chọn ít nhất một căn chủ nhà đồng ý, hoặc từ chối cả buổi. | Pick at least one listing the owner agreed to, or decline the whole viewing. | máy chủ |  |
| 255 | Lỗi buổi nhiều căn | Căn này không còn trong buổi xem. | This listing is no longer in the viewing. | máy chủ |  |
| 256 | Lỗi phản hồi | Phản hồi có căn không thuộc lịch xem này. | The feedback includes a listing that isn't in this viewing. | máy chủ |  |
| 257 | Lỗi phản hồi | Mỗi phản hồi tối đa 1000 ký tự. | Each feedback is limited to 1000 characters. | máy chủ |  |
| 258 | Lỗi phản hồi | Phản hồi phải là chữ. | Feedback must be text. | máy chủ |  |
| 259 | Lỗi ghi kết quả sớm | Chưa tới giờ hẹn nên chưa ghi kết quả được ạ. Sau giờ hẹn mình ghi nhé. | It isn't time yet, so the result can't be recorded. Record it after the set time. | máy chủ |  |
| 260 | Lỗi khách không đến | Buổi này đã có căn ghi kết quả nên không ghi khách không đến được. | A listing in this viewing already has a result, so a no-show can't be recorded. | máy chủ |  |
| 261 | Dưới thẻ Chốt (căn của môi giới khác) | Em đã hỏi MG chủ căn xác nhận ạ, căn chỉ đổi sang đã thuê khi họ đồng ý. | TrueNest asked the listing's agent to confirm. The listing only switches to Rented once they agree. | máy chủ | `owner_asked_text`; cũng hiện ở thẻ xong Ghi hoa hồng; «MG» → «agent» như g6 |
| 262 | Thẻ xong Ghi hoa hồng, không phí | Khoản này không tính phí giới thiệu. | No referral fee applies to this deal. | máy chủ | `fee_note_vi` |
| 263 | Hỏi trùng hồ sơ khách (hoa hồng) | Em tìm thấy hồ sơ khách “{name}”. {Pn} chọn hồ sơ này nhé? | Found a client profile “{name}”. Use it? | máy chủ | cần khuôn |
| 264 | Thiếu hồ sơ khách (hoa hồng) | Chưa có hồ sơ khách này. {Pn} tạo hồ sơ trước rồi tiếp tục giao dịch nhé? | No profile for this client yet. Create one first, then continue? | máy chủ | cần khuôn |
| 265 | Hỏi mở lại căn sau xoá | Căn {label} đang được đánh dấu «Đã thuê» theo giao dịch vừa xóa. {Pn} muốn chuyển căn này về «Còn trống» không? | {label} is marked “Rented” because of the deal you just deleted. Switch it back to “Available”? | máy chủ | cần khuôn; {label} fallback «căn này» → «this listing» |
| 266 | Nút | Chuyển về còn trống | Switch to Available | máy chủ |  |
| 267 | Nút | Giữ trạng thái đã thuê | Keep as Rented | máy chủ |  |
| 268 | Toast | Đã chuyển căn về «Còn trống» ✓ | Listing set to “Available” ✓ | máy chủ |  |
| 269 | Toast | Đã giữ trạng thái «Đã thuê» ✓ | Kept as “Rented” ✓ | máy chủ |  |
| 270 | Toast lỗi | Trạng thái căn đã thay đổi. Câu hỏi này không còn hiệu lực. | The listing's status has changed. This question is no longer valid. | máy chủ |  |

## Khoá trùng chữ mà nghĩa khác (đề xuất đổi khoá ở code)

- **K1. «Căn đã xem»** (đã có, g4 = Viewed, đếm căn đã xem ở chi tiết khách). Ở đây là tên điền tạm khi căn không có tiêu đề (dòng 25, cả ở `pages-clients.js` dòng 104 và máy chủ `api_clients_deals.py` dòng 1513): «Viewed» đứng làm tên căn đọc sai («Viewed: …feedback»). Đề xuất khoá `Căn đã xem|title` = «Viewed listing»; khoá gốc giữ «Viewed».
- **K2. «Đặt lịch xem»** (đã có = Viewing requests, ô Trang chính g2; khoá `Đặt lịch xem|button` = Book a viewing đã có ở g4). Ở `/viewings/new` tiêu đề màn, `title`, `mainText` và nút rỗng ở `/viewings` đang dùng khoá trần (sẽ ra «Viewing requests»). Đề xuất cả bốn chỗ dùng `Đặt lịch xem|button`; ô Trang chính giữ khoá trần.
- **K3. «Giao dịch»** (chưa có khoá). Ở `/deals` vừa là nhãn ô «Deals» (số nhiều) vừa là tên dự phòng của một dòng («Deal», số ít). Đề xuất khoá nhãn ô giữ «Giao dịch» = Deals; tên dự phòng tách `Giao dịch|one` = Deal.
- **K4. «Hoa hồng»** (chưa có khoá). Tên màn `/deals` («Commission»), nhãn dòng kết quả («Commission») và đầu ô «Hoa hồng {tháng}» cùng nghĩa, không xung đột; ghi để khi duyệt không đặt hai bản Anh khác nhau.
- **K5. «Đã xem»** (đã có = Viewed). Dùng cho nhãn trạng thái (đúng), cho tab thứ ba của `/viewings` (đã chọn «Past», tách khoá `Đã xem|tab`) và cho nút hành động ở chi tiết buổi (C4).

## Câu cần Khanh chọn

C1, C2, C3 đã chọn 08/12 (xem đầu bảng). Còn:

**C4. Nút «Đã xem» (cạnh «Khách không đến» ở chi tiết buổi).** A (đề xuất): dùng lại khoá «Đã xem» = «Viewed». B: khoá riêng `Đã xem|button` = «Mark as viewed».

**C5 (mới, B3a). Chú giải icon «Chờ xác nhận» ở buổi nhiều căn.** A (đề xuất): `Chờ xác nhận|home` = «Pending», vừa một dòng 390px. B: dùng khoá sẵn «Awaiting confirmation», dài, cần kiểm có tràn không.

**C6 (mới, C1). Tên màn vẫn «Ghi nhận hoa hồng» = «Record commission» (đã duyệt) trong khi nút mở màn là «Record transaction».** Giữ như vậy, hay đổi cả tên màn, nút «Ghi hoa hồng» ở Quản lý khách và hộp «Ghi hoa hồng cho khách này?» sau khi tạo khách cho khớp?

## Ghi chú code (không phải câu cần duyệt)

- Lỗi chữ Việt cần Khanh biết: hộp Chốt giờ và căn ghi «Mặc định tích cả ba» cố định, dù buổi có thể có 2 đến 5 căn (dòng 70). Bản Anh viết bỏ «ba»; đề xuất sửa gốc Việt thành «Mặc định tích hết các căn.».
- `pages-viewings.js` có khoảng 30 chuỗi trần chưa bọc `T()` (nút Đổi giờ / Từ chối / Xác nhận / Hủy lịch..., nhãn tab, tiêu đề nhóm, mọi toast và hộp hỏi): dòng 44, 122, 127–137, 144, 170–204, 212–221, 262–301, 325, 337, 363–384, 412–413, 435–453, 468–469. Ba tệp `pages-viewing-outcome.js`, `pages-forms-more.js`, `pages-deals.js` chưa có `T` nào.
- Các chỗ ghép chuỗi cần khuôn (đã ghi «cần khuôn» ở bảng): tiêu đề nhóm «Chờ {address} xác nhận», `n + ' lịch'`/`' buổi'`, `{n} căn · … xem được · … chờ`, hai câu «khách chọn buổi {sáng|chiều|tối} …», «Xác nhận buổi · n căn», «Lưu kết quả · n/N căn», «Căn i/n», «Đã ghi: …», «Buổi xem với …», «Hoa hồng {tháng}», «tổng N giao dịch», «đã nộp … trong tháng».
- Ngày giờ: thẻ xong Đặt lịch xem ghép `dd/mm/yyyy` bằng tay; `fullDay()` ở `pages-deals.js` cũng thế; `UI.splitDT`/`UI.fmtDay`/`UI.fmtDateTime` dùng chung phải ra «Tue, 8 Dec» ở bản Anh (kiểm khi code, không phải câu duyệt).
- `App.route(path, 'Tiêu đề', …)` và `U3.page('Tiêu đề', …)` nhận chuỗi trần: cần kiểm có qua `T()` không; tên route hiện ở thanh đầu.
- Chữ máy chủ có xưng hô thế sẵn (`{Pn}`/`{pn}`, «em»): cùng vấn đề đã ghi ở g6, cần đường tra khoá thô hoặc so khớp mẫu; nếu không các câu dòng 240–248, 263–265 sẽ lọt tiếng Việt.
- `time_notice_text` (tin xác nhận gửi khách, nút «Chép tin gửi …») do máy chủ dựng theo ngôn ngữ trang khách (vi hoặc en) và app chép nguyên văn: không cần khoá, nhưng bản Anh dùng chữ «me» (môi giới nói với khách) khác giọng «you» của app, chỉ ghi nhận.
- Chưa rà: câu 409 khi sửa/xoá giao dịch đã trả phí hoặc đang chờ duyệt hóa đơn (`UI.errorText` hiện nguyên văn máy chủ; trong code web chưa thấy nguồn, có thể từ `broker_clients/feat_deals.py` hằng `_PAID`); danh sách nhãn do `db/today.py` dựng cho Hôm nay thuộc nhóm 2.

## Bổ sung lúc code (Khanh duyệt cả 08/12; «Mặc định tích cả ba» đã sửa thành «Mặc định tích hết các căn.»)

### Hộp chọn ngày / giờ (dùng chung)
| Ý tiếng Việt | English |
|---|---|
| Tiêu đề hộp chọn giờ | Pick a time |
| Nút chọn ngày / giờ | Pick {day} · Pick {time} |
| Ngày đã qua không chọn được | Past dates can't be picked. |
| Ngoài khoảng cho phép | Pick within the allowed range. |
| Chọn từ ngày … trở đi | Pick {day} or later. |
| Không chọn ngày sau hôm nay | Dates after today can't be picked. |
| Chọn tới ngày … | Pick {day} or earlier. |
| Phút / Giờ | Min / Hour |
| Thứ trong tuần | Mon Tue Wed Thu Fri Sat Sun |
| Bỏ {label} | Remove {label} |
| Gợi ý ô giờ | Tap to pick a time, e.g. 14:30 |
| + Thêm khách mới | + Add new client |

### Câu khác
| Ý tiếng Việt | English |
|---|---|
| Ghi nhận giao dịch cho khách này? | Record a transaction for this client? |
| Không tìm thấy deal này | Deal not found |
| Về Hoa hồng | Back to commissions |
| Màn Hoa hồng rỗng | Tap Record transaction above when you close a listing. |
| {ngày} · Hôm nay | {day} · Today |

### Dạng số ít
1 listing · {ok} can view · {pending} pending · 1 deal in total · 1 other viewing

### Còn để nguyên
- Hộp Chốt giờ và căn ghi cứng «Mặc định tích cả ba» dù buổi có 2–5 căn. Đề xuất sửa chữ Việt thành «Mặc định tích hết các căn.» (Anh: «All listings are ticked by default.»).
- Ô nhập số tiền bản Anh vẫn «5.000.000» (đổi dấu dễ làm hỏng phần đọc số).
