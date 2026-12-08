# Bảng đối chiếu tiếng Anh nhóm 4: Quản lý khách, chi tiết khách, căn hợp với khách, gửi căn, Cần xem (08/12/2026)

**Khanh đã chọn 08/12/2026:** C1 «To review» · C2 «Post to agent network» (sửa dòng 45/47/48 và câu cũ «post to other agents») · C3 «Greeting / Short / Viewing reminder» · C4 «Keep old, discard new» / «Discard old, keep new» · C5 «~35M». Kèm: 3 beds/1 bed/3+ beds, 2 baths/1 bath (thay mọi `{n}WC`), 12d, today, 3 months/1 month, «25 Dec», Open requests, Listings/Clients, Match; 4 câu thêm: «Listing quality score {n}», «Missing: rent, photos», «May duplicate another listing», «Yes, the client».

Số câu mới cần duyệt: **314** (Quản lý khách 25 · Chi tiết khách 48 · Căn hợp với khách 30 · Khách hợp với căn 6 · Chọn khách để gửi 11 · Xem lại trước khi gửi, đã gửi 33 · Cần xem 37 · Chi tiết mục Cần xem 91 · Bài đăng của căn 33) · thêm **11** dòng «không dịch» (dữ liệu hoặc chữ khách thấy). Mỗi khoá chỉ đếm một lần; câu lặp giữa các màn ghi «khoá lặp» hoặc bỏ.
Số câu đã có trong `webapp/broker_text.py` hoặc bảng g2/g3 và dùng lại ở các màn này: **51** (không liệt kê lại, trừ vài dòng ghi chú): trạng thái căn/khách, «Hủy», «Cập nhật căn cũ», nhãn trường, «Bỏ chọn hết»...

Nguồn: `app` = tệp trang; `dùng chung` = ui2.js/ui3.js; `máy chủ` = nhãn do máy chủ dựng và gửi về (nhiều câu đã ghép sẵn đại từ/số: cần khuôn `{n}`/`__ADDRESS__` + args, như nhóm 2 và C8 của nhóm 3). Dòng «không dịch» là dữ liệu hoặc chữ khách thấy. Cột Ghi chú «khuôn» = code đang ghép chuỗi, cần đổi sang `T(câu, {…})`.

Giọng theo nhóm 1-3 và quyết định Khanh: «3 beds»/«2 baths»/«3+ beds» (bỏ 3PN/2WC), giá «28M», «12d»/«today», «3 months», «Mon, 8 Dec», môi giới là «you», TrueNest là chủ thể (bỏ «em»), «Open requests», «Listings»/«Clients».

**Chưa xếp vào nhóm nào, cần điều phối nhìn:** `/pick/:id` (Chốt giờ xem, `pages-pick.js`) không thuộc luồng gửi căn: chữ của nó do máy chủ gửi (`schedule-texts`, đã nhiều ngôn ngữ ở phía khách), app chỉ có 3 câu («Chốt giờ xem», «Không tải được lịch xem», «Thử lại» đã có). Đề xuất để nhóm 5 (Buổi xem). Màn «Đã gửi» không có route riêng: là dòng kết quả ngay trên `/send/review` (mục 5).

## 1. Quản lý khách (`/clients`)

Tệp: `webapp/static/v3/pages-clients.js` dòng 21-69, nhãn trạng thái khách từ `db/client_rules.py` (CLIENT_STATUS_LABEL) qua `clientPill`. Mới: 25. Đã có (không liệt kê): 6. Không dịch: 0.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Tiêu đề màn + h1 ẩn cho trình đọc | Khách | Clients | app | XUNG ĐỘT khoá: «Khách» đã là «Client» (số ít, g2/g3). Đổi khoá ở code thành «Quản lý khách» (đã có «Clients»), như cách đã làm cho «Căn hộ» → «Quản lý căn» ở nhóm 3 |
| 2 | Dòng điều hướng 1 | Giao dịch và hoa hồng | Deals and commission | app | Có thể trùng nhóm 5 (Ghi deal) |
| 3 | Dòng điều hướng 2 | Mẫu tin nhắn | Message templates | app | khoá lặp ở chi tiết khách, nút «Mẫu tin nhắn» |
| 4 | Dòng điều hướng 3 | Yêu cầu đang tìm | Active searches | app | trang /xbroker thuộc nhóm 6; thống nhất chữ với nhóm đó |
| 5 | Ô số liệu 1, nhãn | Khách | Clients | app | cùng xung đột khoá «Khách» (đổi sang «Quản lý khách») |
| 6 | Ô số liệu 1, ghi chú nhỏ | đang theo dõi | following | app |  |
| 7 | Ô số liệu 2, nhãn | Khách gấp | Urgent clients | app |  |
| 8 | Ô số liệu 2, ghi chú nhỏ | cần liên hệ sớm | contact soon | app |  |
| 9 | Ô số liệu 2, ghi chú nhỏ khi 0 | không có khách gấp | no urgent clients | app |  |
| 10 | Đếm đầu danh sách, đuôi | {n} có lịch xem | {n} with a viewing | app | code đang ghép chuỗi, cần khuôn {n} |
| 11 | Nút nhỏ cạnh đếm | Ghi hoa hồng | Record commission | app | cùng chữ với «Ghi nhận hoa hồng» ở chi tiết khách |
| 12 | Nút nhỏ cạnh đếm, nút trong trạng thái rỗng | Thêm khách | Add client | app |  |
| 13 | Trạng thái rỗng nhóm đang theo dõi | Chưa có khách nào đang theo dõi. | No clients being followed yet. | app |  |
| 14 | Tiêu đề nhóm cuối | Đã đóng (hủy / đã thuê) | Closed (cancelled / rented) | app |  |
| 15 | Dòng khách, hàng 3 | hẹn xem {when} | viewing {when} | app | code đang ghép chuỗi; {when} theo định dạng ngày đã chốt («Mon, 8 Dec · 14:00») |
| 16 | Dòng khách, nhãn bên phải | Gấp | Urgent | app | cũng dùng ở chi tiết khách và «Căn hợp với căn» |
| 17 | Trạng thái rỗng, tiêu đề | Chưa có khách nào | No clients yet | app | khoá lặp ở Chọn khách |
| 18 | Trạng thái rỗng, câu phụ | Thêm khách đầu tiên bằng cách gửi yêu cầu của khách cho bot. | Add your first client by sending their request to the bot. | app |  |
| 19 | Chữ tải/lỗi: «Không tải được {what}» | danh sách khách | client list | app | đi qua khuôn «Không tải được {what}» đã có |
| 20 | Nhãn trạng thái khách | Đã gửi tin | Listings sent | máy chủ | «Đã gửi tin» = đã gửi căn cho khách |
| 21 | Nhãn trạng thái khách | Chờ chốt xem | Awaiting viewing time | máy chủ |  |
| 22 | Nhãn trạng thái khách | Đã chốt xem | Viewing set | máy chủ |  |
| 23 | Nhãn trạng thái khách | Đàm phán | Negotiating | máy chủ | khớp «Negotiating» của trạng thái căn |
| 24 | Nhãn trạng thái khách | Đã kí HĐ | Contract signed | máy chủ | khác khoá «Đã ký HĐ» (y) của trạng thái căn, cùng chữ Anh; nên gom về một khoá ở máy chủ |
| 25 | Nhãn trạng thái khách (dữ liệu cũ) | Đang xem | Viewing | máy chủ |  |

## 2. Chi tiết khách (`/clients/:id`)

Tệp: `webapp/static/v3/pages-clients.js` dòng 71-245; nhãn máy chủ từ `webapp/api_clients_deals.py` + `db/client_rules.py`. Mới: 48. Đã có (không liệt kê): 18. Không dịch: 2.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 26 | Tên người khi chưa có tên (avatar, tiêu đề, h1 ẩn) | Khách | Client | app | đúng nghĩa số ít, khớp g2/g3 |
| 27 | Thẻ nhu cầu, nhãn ô 1 | Ngân sách / tháng | Budget / month | app |  |
| 28 | Thẻ nhu cầu, giá trị ngân sách | khoảng {price} | ~{price} | app | xem mục chọn C5; code đang ghép chuỗi |
| 29 | Thẻ nhu cầu, giá trị | Nhà phố | Townhouse | app |  |
| 30 | Thẻ nhu cầu, giá trị | Phòng trọ | Room | app |  |
| 31 | Thẻ nhu cầu, nhãn ô | Dọn vào | Move-in | app | giá trị là ngày: «25 Dec» |
| 32 | Thẻ nhu cầu, nhãn ô | Hợp đồng | Lease | app | giá trị «{n} tháng» đã có («3 months», «1 month») |
| 33 | Thẻ nhu cầu, nhãn ô | Cần thêm | Also wants | app |  |
| 34 | Thẻ nhu cầu, giá trị (nhãn do máy chủ ghép) | Tầng cao | High floor | máy chủ | client_wants_labels; máy chủ đã có sẵn bản Anh |
| 35 | Thẻ nhu cầu, giá trị | Từ tầng {n} trở lên | Floor {n} or higher | máy chủ | máy chủ đã ghép số vào câu: cần khuôn {n} + args |
| 36 | Thẻ nhu cầu, giá trị | Nhận khách nước ngoài | Foreigners welcome | máy chủ |  |
| 37 | Thẻ nhu cầu, giá trị | Có xe điện | Has an EV | máy chủ |  |
| 38 | Thẻ nhu cầu, giá trị (tiện ích/view/loại hợp đồng) | (nhãn tiện ích, tầm nhìn, loại hợp đồng) | *(không dịch)* | máy chủ | đã nằm trong bảng nhóm 3 (tiện ích, View biển...) |
| 39 | Thẻ nhu cầu, nhãn ô | Liên hệ khác | Other contacts | app |  |
| 40 | Thẻ nhu cầu, nhãn ô | Tòa ưu tiên | Preferred buildings | app |  |
| 41 | Thẻ nhu cầu, nhãn ô | Không nhận | Excluded buildings | app | tên tòa môi giới gõ: không dịch |
| 42 | Thẻ nhu cầu, giá trị ngày dọn vào | (chưa rõ) | (not set) | máy chủ | move_in_text; máy chủ còn ra «dd/mm/yyyy» → «25 Dec 2026» (cần ngày thô, C8 nhóm 3) |
| 43 | Dòng điện thoại | Gọi | Call | app | nút; cũng aria |
| 44 | Dòng điện thoại khi thiếu | Chưa có số điện thoại | No phone number | app |  |
| 45 | Khối liên môi giới, nút khi đã đăng | Đang tìm liên môi giới · Xem đề xuất | Agent network search · View offers | app | xem C2 |
| 46 | Khối liên môi giới, câu | Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách. | Shows requirements only. Your client's name and phone stay hidden. | app | lặp ở Căn hợp với khách |
| 47 | Khối liên môi giới, nút | Đăng tìm liên môi giới | Post to agent network | app | xem C2; lặp ở Căn hợp với khách |
| 48 | Khối liên môi giới, thông báo | Đã đăng tìm liên môi giới | Posted to agent network | app | toast |
| 49 | Khối liên môi giới, thông báo khi chưa ai hợp | Hiện chưa có môi giới nào có căn phù hợp. Yêu cầu vẫn được giữ mở, em sẽ báo khi có môi giới đề xuất căn. | No agent has a matching listing yet. Your request stays open and TrueNest will tell you when an agent offers one. | máy chủ | NO_RECIPIENTS_TEXT_VI («em» → TrueNest, không đại từ); toast đưa qua errorText/T |
| 50 | Banner khách đã hủy | Khách này đã hủy | This client is cancelled | app | lặp ở Căn hợp với khách |
| 51 | Banner khách đã hủy, câu | Bấm Mở lại khách trước rồi mới đặt lịch xem, ghi hoa hồng hay gửi căn. | Tap Reopen client first, then you can book viewings, record commission or send listings. | app |  |
| 52 | Khối ghi chú, tiêu đề | Ghi chú | Notes | app |  |
| 53 | Ba ô thống kê | Căn đã xem | Viewed | app | ô hẹp nên ngắn; cũng là tên căn thay thế khi buổi xem không có tên căn |
| 54 | Nhóm lịch xem, trạng thái rỗng | Chưa có lịch xem nào với khách này. | No viewings with this client yet. | app |  |
| 55 | Dòng lịch xem, phụ | +{n} căn khác | +{n} more | app | code đang ghép chuỗi |
| 56 | Dòng lịch xem, nhận xét | Nhận xét chung: {text} | General feedback: {text} | app | code đang ghép chuỗi; {text} do khách/môi giới gõ |
| 57 | Dòng lịch xem, nhãn trạng thái (máy chủ) | (Đã hẹn / Chờ xác nhận / Đã xem / Đã hủy) | *(không dịch)* | máy chủ | đã nằm trong bảng nhóm 3 |
| 58 | Nhóm thao tác, tiêu đề | Thao tác | Actions | app |  |
| 59 | Dòng thao tác 1, phụ | Điền sẵn tên khách và căn khách xem | Pre-fills the client's name and the listing they viewed | app |  |
| 60 | Dòng thao tác 2 | Sửa thông tin khách | Edit client details | app |  |
| 61 | Dòng thao tác 3 | Thêm ghi chú | Add note | app |  |
| 62 | Dòng thao tác 4 | Ghi nhận hoa hồng | Record commission | app |  |
| 63 | Dòng thao tác 5 (đỏ) | Hủy khách | Cancel client | app |  |
| 64 | Dòng thao tác 5, phụ | Chuyển khách sang Đã hủy, vẫn xem lại được | Moves the client to Cancelled. You can still view it. | app |  |
| 65 | Hộp xác nhận hủy khách | Hủy khách này? Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để __ADDRESS__ xem lại. | Cancel this client? They move to Cancelled and TrueNest keeps the record so you can look back at it. | app | code đang ghép UI.address(); đổi sang khuôn __ADDRESS__ để đại từ thành «you» |
| 66 | Thông báo sau khi hủy | Đã hủy khách | Client cancelled | app |  |
| 67 | Thông báo sau khi thêm ghi chú | Đã thêm ghi chú | Note added | app |  |
| 68 | Thông báo sau khi mở lại | Đã mở lại khách | Client reopened | app | lặp ở Căn hợp với khách |
| 69 | Thông báo | Khách này không ở trạng thái đã hủy. | This client isn't cancelled. | app | lặp ở Căn hợp với khách |
| 70 | Nút đáy chính khi khách đã hủy | Mở lại khách | Reopen client | app |  |
| 71 | Nút đáy chính | Gửi căn | Send listings | app |  |
| 72 | Nút đáy phụ | Đặt lịch xem | Book a viewing | app | XUNG ĐỘT khoá: «Đặt lịch xem» đã là «Viewing requests» (tiêu đề khối ở Dashboard, g2). Đổi khoá nút thành «Đặt lịch xem nhà» hoặc dịch theo ngữ cảnh |
| 73 | Chữ tải/lỗi: «Không tải được {what}» | thông tin khách | client details | app |  |
| 74 | Câu lỗi của máy chủ khi khách đã hủy (gửi/đặt lịch/ghi deal) | Khách này đã hủy. {Pn} mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé. | This client is cancelled. Reopen them before booking a viewing, recording a deal or sending listings. | máy chủ | đại từ đã ghép sẵn: cần khuôn `__ADDRESS__` hoặc câu cố định không đại từ như đề xuất; cũng hiện ở /send/clients (reason_vi) |
| 75 | Câu lỗi của máy chủ | {Pn} dùng nút Hủy khách để xác nhận nhé. | Use the Cancel client button to confirm. | máy chủ | đại từ đã ghép sẵn |

## 3. Căn hợp với khách (`/clients/:id/matches`)

Tệp: `webapp/static/v3/pages-matches.js` dòng 24-239; nhãn do `webapp/api.py` (get_client_matches / send_listings), `db/send_rules.py`, `db/matching.py`, `db/softreq.py` gửi về. Mới: 30. Đã có (không liệt kê): 8. Không dịch: 2.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 76 | Tiêu đề màn + h1 | Căn phù hợp với khách | Listings for this client | app |  |
| 77 | Dòng khách ở đầu, chip nhu cầu | khoảng {price}/tháng | ~{price}/month | app | xem C5; code đang ghép chuỗi |
| 78 | Dòng khách ở đầu, chip nhu cầu | Trừ {label} | Except {label} | app | {label} là tên khu vực, không dịch |
| 79 | Dòng khách ở đầu, chip loại nhà | (Căn hộ / Nhà phố / Biệt thự / Phòng trọ) | *(không dịch)* | app | đã liệt kê ở chi tiết khách |
| 80 | Dòng căn, hàng 2 | {n} phòng tắm | {n} baths | app | hiện «{n}WC»; Khanh chốt «2 baths», «1 bath»: code phải chia số ít/nhiều |
| 81 | Dòng căn, hàng 2 | {n} m² | *(không dịch)* | app | đơn vị giống nhau |
| 82 | Dòng căn, nhãn điểm khớp | Hợp {score} | Match {score} | app | code đang ghép chuỗi; cũng ở «Căn hợp với căn» |
| 83 | Nút ở tiêu đề nhóm | Chọn 3 căn hợp nhất | Pick the best 3 | app |  |
| 84 | Chữ ở tiêu đề nhóm khi đã chọn | Đã chọn {n} | {n} selected | app | code đang ghép chuỗi |
| 85 | Tiêu đề nhóm 2 | Tất cả căn còn trống ({n}) | All available listings ({n}) | app |  |
| 86 | Gợi ý dưới danh sách | Chạm ô tròn để chọn nhiều căn, gửi chung một tin. | Tap the circles to pick several listings and send them in one message. | app |  |
| 87 | Banner khi khách đã hủy | Mở lại khách ở trang khách để gửi căn. | Reopen the client on their page to send listings. | app |  |
| 88 | Trạng thái rỗng, câu phụ | Thử nới tiêu chí hoặc xem danh mục cho thuê còn trống. | Try loosening the criteria or browse the available rental catalog. | app |  |
| 89 | Trạng thái rỗng, nút | Nới tiêu chí | Loosen criteria | app |  |
| 90 | Trạng thái rỗng, nút | Xem tất cả căn còn trống | See all available listings | app |  |
| 91 | Ghi chú số căn bị ẩn | {n} căn chưa hoàn tất (nháp hoặc chờ bổ sung) bị ẩn. | {n} incomplete listings (drafts or waiting for info) are hidden. | app | code đang ghép chuỗi; số ít 1 listing is |
| 92 | Ghi chú số căn bị ẩn | {n} căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn. | {n} listings older than 60 days without confirmation are hidden. | app | code đang ghép chuỗi |
| 93 | Ghi chú số căn bị ẩn | {n} căn có giá thấp hơn hẳn ngân sách tối thiểu của khách bị ẩn. | {n} listings priced well below the client's minimum budget are hidden. | app | code đang ghép chuỗi |
| 94 | Banner lý do (máy chủ) | Khách đã đóng, mở lại để ghép | Client is closed. Reopen to match. | máy chủ | DONE_CLIENT_REASON |
| 95 | Banner lý do (máy chủ) | Khách chưa có tiêu chí: hãy bổ sung khu, ngân sách hoặc số phòng. | This client has no criteria yet. Add an area, budget or bedrooms. | máy chủ | NO_CRITERIA_CLIENT_REASON |
| 96 | Nhãn cảnh báo trên dòng (máy chủ) | ⚠️ Chưa xác nhận còn trống. | ⚠️ Availability not confirmed. | máy chủ | UNCERTAIN_WARNING_LABEL; máy chủ đã có bản Anh trong catalog public_text |
| 97 | Nhãn cảnh báo (máy chủ) | Chủ nhà không nhận thú cưng — hỏi chủ nhà thương lượng | Landlord doesn't allow pets. Ask the landlord to negotiate. | máy chủ | PET_NOT_ALLOWED_NOTE |
| 98 | Nhãn cảnh báo (máy chủ) | Chủ nhà chỉ nhận thú cưng nhỏ | Landlord accepts small pets only | máy chủ | máy chủ đã có «Small pets only» |
| 99 | Nhãn cảnh báo (máy chủ) | Vượt ngân sách khoảng {amount} | About {amount} over budget | máy chủ | máy chủ đã ghép số tiền («1.5tr», «500k»): cần khuôn {amount} + args, «tr» → «M» |
| 100 | Nhãn cảnh báo (máy chủ) | Tầng thấp, khách muốn tầng cao | Low floor, client wants a high floor | máy chủ | máy chủ đã có bản Anh |
| 101 | Nhãn khớp (máy chủ) | Khớp: {items} | Matches: {items} | máy chủ | máy chủ đã ghép; có bản Anh sẵn ở `_FIT_NOTE_LABELS` |
| 102 | Nhãn «đã gửi» (máy chủ) | đã gửi ngày {date} | sent {date} | máy chủ | sent_label_vi ghép sẵn «dd/mm»: cần ngày thô → «25 Dec» |
| 103 | Nhãn «đăng» (máy chủ) | đăng {date} | posted {date} | máy chủ | title_hint ghép sẵn «dd/mm»: cần ngày thô |
| 104 | Khối «Khách cần thêm» (máy chủ) | Khách cần thêm | Client also wants | máy chủ | db/softreq.py đã có bản Anh; app cần tra khi API không nhận lang |
| 105 | Khối «Khách cần thêm» (máy chủ) | Căn này có đáp ứng không? Bỏ trống vẫn gửi được. | Does this home fit? You can leave it blank. | máy chủ | như trên |
| 106 | Khối «Khách cần thêm», đáp án (máy chủ) | Không chắc | Not sure | máy chủ | «Có»/«Không» đã nằm ở chi tiết khách |
| 107 | Dòng căn, hàng nhắc «Khách cần thêm» (máy chủ) | Khách cần thêm: {labels} — trả lời khi gửi căn. | Client also wants: {labels} — answer when you send. | máy chủ | softreq_line |

## 4. Khách hợp với căn (`/listings/:id/clients`, cùng tệp pages-matches.js, đi từ nút ở chi tiết căn)

Không nằm trong danh sách nhóm 4 nhưng cùng tệp; liệt kê để khỏi sót, bỏ nếu điều phối giao nhóm khác. Mới: 6. Đã có (không liệt kê): 0. Không dịch: 0.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 108 | Tiêu đề màn + h1 | Khách phù hợp với căn | Matching clients | app | «Khách phù hợp với căn này» (Clients matching this listing) đã có ở nhóm 3 cho tiêu đề nhóm |
| 109 | Thẻ căn ở đầu, khi thiếu tên | Căn đang xem | This listing | app |  |
| 110 | Trạng thái rỗng, tiêu đề | Chưa có khách phù hợp | No matching clients yet | app |  |
| 111 | Trạng thái rỗng, câu phụ | Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách hơn. | Listings with price, area and bedrooms filled in match more clients. | app |  |
| 112 | Trạng thái rỗng, nút | Sửa căn | Edit listing | app |  |
| 113 | Chữ tải/lỗi | khách phù hợp | matching clients | app |  |

## 5. Chọn khách để gửi (`/send/clients`)

Tệp: `webapp/static/v3/pages-matches.js` dòng 268-350; `ui3.js` (hàng chip ngôn ngữ, ô chép tay); nhãn máy chủ từ `db/send_rules.py`. Mới: 11. Đã có (không liệt kê): 2. Không dịch: 1.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 114 | Tiêu đề màn | Chọn khách | Choose client | app |  |
| 115 | Trạng thái rỗng khi chưa chọn căn, tiêu đề | Chưa chọn căn nào | No listings selected | app | lặp ở /send/review |
| 116 | Trạng thái rỗng khi chưa chọn căn, câu | Chọn căn trước khi gửi cho khách. | Choose listings before sending to a client. | app | lặp ở /send/review |
| 117 | Trạng thái rỗng khi chưa chọn căn, nút | Mở danh sách căn | Open listings | app | lặp ở /send/review |
| 118 | Thẻ đầu | Căn sẽ gửi | Listings to send | app |  |
| 119 | Dòng | Gửi không chọn khách | Send without choosing a client | app |  |
| 120 | Trạng thái rỗng, câu phụ | Thêm khách để gửi căn kèm lời nhắn riêng cho từng người. | Add clients to send listings with a personal message to each. | app |  |
| 121 | Dòng khách, hàng 2 (máy chủ) | (tóm tắt nhu cầu, vd «2PN hoặc 3PN Hải Châu 15-20 triệu») | *(không dịch)* | máy chủ | client_req_summary ghép sẵn («PN», «hoặc», «khoảng», «triệu», «<», «>»): cần trả theo từng phần để app dựng «2 or 3 beds, Hai Chau, 15–20M»; thuộc cơ chế C8 của nhóm 3 |
| 122 | Dòng khách đã hủy, tiêu đề nhóm | Khách đã hủy ({n}) | Cancelled clients ({n}) | app | code đang ghép chuỗi |
| 123 | Thông báo sau khi bấm «Gửi không chọn khách» | Chọn cuộc trò chuyện để gửi | Choose a chat to send to | app | lặp ở /send/review |
| 124 | Thông báo | Đã sao chép tin nhắn | Message copied | app | lặp ở /send/review |
| 125 | Tiêu đề ô chép tay | Lời nhắn | Message | app | lặp ở /send/review; cũng tiêu đề hộp tin ở xem lại |

## 6. Xem lại trước khi gửi, đã gửi (`/send/review`)

Tệp: `webapp/static/v3/pages-post3.js` dòng 200-317; `ui3.js` (khối «Khách cần thêm»); nhãn máy chủ từ `db/send_rules.py`, `db/send_message.py`. Mới: 33. Đã có (không liệt kê): 3. Không dịch: 3.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 126 | Tiêu đề màn (route) | Xem lại | Review | app |  |
| 127 | Tiêu đề trang | Xem lại trước khi gửi | Review before sending | app |  |
| 128 | Phụ đề | {n} căn cho 1 khách | {n} listings for 1 client | app | code đang ghép chuỗi; số ít «1 listing» |
| 129 | Nhóm «Gửi cho» | Gửi cho | Send to | app |  |
| 130 | Khối người nhận, khi thiếu tên | Khách | Client | app | cùng khoá «Khách» ở chi tiết khách (số ít) |
| 131 | Tiêu đề nhóm căn | {n} căn sẽ gửi | {n} listings to send | app | code đang ghép chuỗi; số ít «1 listing» |
| 132 | Dòng căn, tuổi tin hôm nay | Hôm nay | today | app | XUNG ĐỘT khoá: «Hôm nay» là «Today» (g2, tiêu đề). Cột hẹp cần «today»: đổi khoá ở code thành «hôm nay» (đã có) |
| 133 | Dòng căn, nút bỏ | Bỏ | Remove | app |  |
| 134 | Nhóm mẫu tin | Mẫu tin | Template | app |  |
| 135 | Mẫu tin (máy chủ) | Mẫu chào | Greeting | máy chủ | xem C3 |
| 136 | Mẫu tin (máy chủ) | Mẫu ngắn | Short | máy chủ | xem C3 |
| 137 | Mẫu tin (máy chủ) | Mẫu nhắc xem nhà | Viewing reminder | máy chủ | xem C3 |
| 138 | Khung lời nhắn, nút | Sao chép | Copy | app |  |
| 139 | Khung lời nhắn, nút | Sửa | Edit | app |  |
| 140 | Ô nhập (đọc cho người khiếm thị) | Nội dung | Content | app |  |
| 141 | Nội dung lời nhắn do máy chủ soạn theo ngôn ngữ đã chọn | (nội dung tin gửi khách) | *(không dịch)* | máy chủ | chữ khách thấy, theo cột «Ngôn ngữ» đã chọn, không theo ngôn ngữ app |
| 142 | Nhắc nhở (máy chủ) | Chưa có địa chỉ công khai nên tin này chưa kèm liên kết chia sẻ. | This listing has no public address yet, so the message has no share link. | máy chủ | REMINDER_LINE |
| 143 | Tóm tắt khách (máy chủ) | Chưa ghi nhu cầu | No requirements recorded | máy chủ | client.summary khi khách chưa có nhu cầu |
| 144 | Hộp xác nhận khi đổi mẫu/ngôn ngữ | Bỏ nội dung đã sửa? | Discard your edits? | app |  |
| 145 | Dòng kết quả sau khi gửi | Đã gửi {n} căn cho {name} | Sent {n} listings to {name} | app | code đang ghép chuỗi; số ít «1 listing»; {name} = tên khách hoặc «the client» |
| 146 | Thông báo | Đã sao chép liên kết | Link copied | app |  |
| 147 | Thông báo | Chưa gửi | Not sent | app |  |
| 148 | Nút đáy chính | Gửi cho {name} | Send to {name} | app | code đang ghép chuỗi |
| 149 | Nút đáy chính khi chưa có tên | Gửi cho khách | Send to client | app |  |
| 150 | Nút đáy phụ | Quay lại chọn | Back to selection | app |  |
| 151 | Thông báo từ máy chủ khi tạo link mới | Liên kết cũ đã hết hạn, em đã tạo liên kết mới. | The old link expired, so TrueNest created a new one. | máy chủ | DEAD_PAGE_NOTICE, đại từ «em» → TrueNest |
| 152 | Lỗi máy chủ | Liên kết chia sẻ không thuộc phiên gửi hiện tại hoặc đã hết hạn. | This share link doesn't belong to the current send or has expired. | máy chủ |  |
| 153 | Lỗi máy chủ | Khách hoặc tin không còn nữa. | The client or listing no longer exists. | máy chủ |  |
| 154 | Lỗi máy chủ | Mẫu tin nhắn không hợp lệ. | Invalid message template. | máy chủ |  |
| 155 | Lỗi máy chủ | Nội dung tin nhắn không hợp lệ hoặc quá dài. | The message is invalid or too long. | máy chủ |  |
| 156 | Lỗi máy chủ | Mỗi lần chỉ gửi tối đa {max} căn nhé. | You can send up to {max} listings at a time. | máy chủ | máy chủ đã ghép số: cần khuôn {max} + args |
| 157 | Lỗi máy chủ | Chưa có tin hợp lệ để gửi. | No valid listings to send. | máy chủ |  |
| 158 | Lỗi máy chủ | Căn này chưa có giá, thêm giá rồi gửi nhé. | This listing has no price. Add one, then send. | máy chủ |  |
| 159 | Chữ tải/lỗi | tin nhắn | message | app |  |
| 160 | Tiêu đề, tên người xem khi nhà đã gửi (trang công khai của khách) | Căn cho {name} | *(không dịch)* | máy chủ | title của share, không dịch |
| 161 | Tiêu đề, khi gửi không chọn khách | Gợi ý nhà cho thuê | *(không dịch)* | máy chủ | như trên, không dịch |

## 7. Cần xem (`/canxem`)

Tệp: `webapp/static/v3/pages-canxem.js` dòng 1-183; nhãn máy chủ từ `intake/review_queue.py`, `intake/pending_ask.py`. Tên màn: xem C1. Mới: 37. Đã có (không liệt kê): 3. Không dịch: 0.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 162 | Tiêu đề màn + h1 | Cần xem | To review | app | xem C1 (g3 đã dùng «View in To review») |
| 163 | Dòng tóm tắt | {n} mục bot đang giữ | {n} items held by the bot | app | code đang ghép chuỗi; số ít «1 item» |
| 164 | Tên nhóm / nhãn loại | Chờ trả lời | Awaiting your answer | máy chủ | có ở cả app (GROUP/KIND) lẫn máy chủ (review_queue) |
| 165 | Tên nhóm / nhãn loại | Ảnh chờ chữ | Photos awaiting text | máy chủ |  |
| 166 | Tên nhóm / nhãn loại | Ảnh chờ chọn bài | Photos awaiting a post | máy chủ |  |
| 167 | Tên nhóm / nhãn loại | Ảnh thêm cho căn đã lưu | Extra photos for a saved listing | máy chủ |  |
| 168 | Tên nhóm / nhãn loại | Tin trùng | Duplicate posts | máy chủ | khoá viết hoa khác «tin trùng» của g3 («duplicate post») |
| 169 | Tên nhóm / nhãn loại | Căn nháp | Draft listings | máy chủ |  |
| 170 | Tên nhóm / nhãn loại | Nháp cũ | Old drafts | máy chủ |  |
| 171 | Tên nhóm / nhãn loại | Bài nhiều loại căn | Multi-type post | máy chủ |  |
| 172 | Nút ở tiêu đề nhóm | Hủy cả nhóm | Cancel all | app |  |
| 173 | Hộp xác nhận hủy cả nhóm | Hủy {n} mục "{group}"? Không hoàn tác được. | Cancel {n} items in "{group}"? This can't be undone. | app | code đang ghép chuỗi; {group} là tên nhóm đã dịch |
| 174 | Thông báo sau khi hủy | Đã hủy {n} mục ạ. | Cancelled {n} items. | app | code đang ghép chuỗi |
| 175 | Thông báo sau khi hủy một phần | Đã hủy {n} mục, {m} mục chưa hủy được, thử lại giúp em ạ. | Cancelled {n} items. {m} couldn't be cancelled. Please try again. | app | code đang ghép chuỗi |
| 176 | Dòng mục, thời điểm nhận | vừa xong | just now | app |  |
| 177 | Dòng mục, thời điểm nhận | {n} phút trước | {n} min ago | app | code đang ghép chuỗi |
| 178 | Dòng mục, thời điểm nhận | {n} giờ trước | {n}h ago | app | code đang ghép chuỗi; cột hẹp |
| 179 | Dòng mục, thời điểm nhận | {n} ngày trước | {n}d ago | app | code đang ghép chuỗi; cột hẹp |
| 180 | Dòng mục, hạn giữ | giữ đến khi xử lý | kept until handled | app |  |
| 181 | Dòng mục, hạn giữ | sắp hết hạn | expiring soon | app |  |
| 182 | Dòng mục, hạn giữ | còn {n} giờ | {n}h left | app | code đang ghép chuỗi |
| 183 | Dòng mục, hạn giữ | còn {n} ngày | {n}d left | app | code đang ghép chuỗi |
| 184 | Dòng mục, nhãn «để sau» (máy chủ) | Để sau lúc {hhmm} | Later · {hhmm} | máy chủ | pending_ask C13 đã có bản Anh; máy chủ ghép sẵn giờ: cần khuôn {hhmm} + args |
| 185 | Dòng mục, hàng 2 (máy chủ) | giống {label} | same as {label} | máy chủ | máy chủ ghép sẵn tên căn: cần khuôn {label} + args |
| 186 | Dòng mục, hàng 2 (máy chủ) | chưa có ảnh | no photos yet | máy chủ |  |
| 187 | Dòng mục, tiêu đề (máy chủ) | Ảnh chờ chữ mô tả | Photos awaiting a description | máy chủ |  |
| 188 | Dòng mục, tiêu đề (máy chủ) | Ảnh cho {label}? | Photos for {label}? | máy chủ | máy chủ ghép sẵn tên căn |
| 189 | Dòng mục, hàng 2 (máy chủ) | {n} loại căn | {n} listing types | máy chủ | máy chủ ghép sẵn số |
| 190 | Dòng mục, hàng 2 (máy chủ) | thiếu {n} mục | {n} items missing | máy chủ | máy chủ ghép sẵn số |
| 191 | Dòng mục, hàng 2 (máy chủ) | chưa lưu | not saved | máy chủ |  |
| 192 | Dòng mục, hàng 2 (máy chủ) | bỏ {old}? | drop {old}? | máy chủ | máy chủ ghép sẵn tên bài |
| 193 | Dòng mục, hàng 2, mục nháp có hỏi lại (máy chủ) | còn hỏi: {fields} | still asking: {fields} | máy chủ | pending_ask C14 đã có bản Anh |
| 194 | Dòng mục, hàng 2 (máy chủ) | còn hỏi số căn / tầng | still asking unit / floor | máy chủ | pending_ask C15 đã có bản Anh |
| 195 | Dòng mục, tên khi không có nhãn (máy chủ) | Căn đã đăng | Posted listing | máy chủ |  |
| 196 | Trạng thái rỗng, tiêu đề | Không có gì cần xem | Nothing to review | app | theo tên màn ở C1 |
| 197 | Trạng thái rỗng, câu | Bot không đang giữ bài, ảnh hay câu hỏi nào của __ADDRESS__. | The bot isn't holding any of your posts, photos or questions. | app |  |
| 198 | Chữ tải/lỗi | danh sách Cần xem | To review list | app | theo tên màn ở C1 |

## 8. Chi tiết mục Cần xem (`/canxem/:kind/:id`)

Tệp: `webapp/static/v3/pages-canxem.js` dòng 185-447 (phần bảng so sánh tin trùng và màn «Cập nhật căn cũ» đã có ở bảng nhóm 3, chỉ liệt kê chữ chưa có). Mới: 91. Đã có (không liệt kê): 8. Không dịch: 0.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 199 | Tiêu đề màn | Chi tiết | Details | app | có thể trùng ở nhóm 5/6 |
| 200 | Câu hỏi chờ trả lời (máy chủ) | {Pn} đang có {max} bài chờ ảnh rồi nên em chưa giữ thêm được bài này: {new}. Em bỏ bài cũ nhất ({old}) để giữ bài mới nhé? | You already have {max} posts waiting for photos, so TrueNest can't hold this one yet: {new}. Drop your oldest post ({old}) to keep the new one? | máy chủ | cap_question_text: đại từ «{Pn}», số, tên bài ghép sẵn: cần khuôn + args; dùng chung với bot |
| 201 | Khối chữ | Bài mới | New post | app | cũng tên khối ở «Chờ trả lời» |
| 202 | Dòng chú | Câu hỏi này chỉ chờ trả lời trong 10 phút. | This question waits for your answer for 10 minutes only. | app |  |
| 203 | Khối chữ | Bài đã dán | Pasted post | app |  |
| 204 | Lưới ảnh, tiêu đề | Ảnh đang giữ | Photos on hold | app | code đang ghép «{title} · {n}»: cần khuôn |
| 205 | Dòng chú | {n} ảnh đang chờ cùng bài này. | {n} photos waiting with this post. | app | code đang ghép chuỗi |
| 206 | Dòng chú | Chưa có ảnh. Gửi ảnh vào bot để ghép thành căn. | No photos yet. Send photos to the bot to turn this into a listing. | app |  |
| 207 | Câu đầu | {n} ảnh đang chờ chữ mô tả | {n} photos waiting for a description | app | code đang ghép chuỗi |
| 208 | Ô nhập, chữ mờ | Dán chữ mô tả căn vào đây | Paste the listing description here | app |  |
| 209 | Khối bài đã nhận | Bài đã nhận | Post received | app |  |
| 210 | Dòng chú, gợi ý bot | Bot gợi ý sẵn · sau bài {gap} | Suggested by the bot · {gap} after the post | app | code đang ghép chuỗi; {gap} theo bên dưới |
| 211 | Dòng chú, không gợi ý | Bài gần nhất cách {gap}. | The nearest post is {gap} away. | app | code đang ghép chuỗi |
| 212 | Dòng chú, không gợi ý | Chưa có bài phù hợp trong 10 phút. | No suitable post within 10 minutes. | app |  |
| 213 | Khoảng cách thời gian | dưới 1 phút | under 1 min | app |  |
| 214 | Khoảng cách thời gian | {n} phút | {n} min | app | code đang ghép chuỗi |
| 215 | Khoảng cách thời gian | {h} giờ {m} phút | {h}h {m}min | app | code đang ghép chuỗi; chỉ giờ khi m = 0 |
| 216 | Danh sách căn để ghép, tên khi thiếu | Căn | Listing | app |  |
| 217 | Danh sách căn để ghép, dòng phụ | Bài đang chờ ảnh | Post awaiting photos | app | «Bài chờ ảnh» của g3 khác khoá, cùng nghĩa |
| 218 | Danh sách căn để ghép, dòng phụ | Căn trong danh mục | Listing in your catalog | app |  |
| 219 | Danh sách căn để ghép (đọc cho người khiếm thị) | Chọn bài này | Choose this post | app |  |
| 220 | Danh sách căn để ghép, khi rỗng | Chưa có căn hay bài nào để ghép. | No listings or posts to attach to yet. | app |  |
| 221 | Dòng chọn | Bài mới chỉ có ảnh | New post with photos only | app |  |
| 222 | Dòng chọn, phụ | Chờ bổ sung chữ mô tả | Waiting for a description | app |  |
| 223 | Câu đầu, tin trùng | Tin này giống một tin đã có | This post looks like one you already have | app |  |
| 224 | Câu đầu, nhiều căn cũ | Tin mới giống {n} căn cũ, chọn căn để so | The new post matches {n} old listings. Pick one to compare. | app | code đang ghép chuỗi |
| 225 | Nhóm chọn căn cũ (đọc cho người khiếm thị) | Căn cũ để so | Old listing to compare | app |  |
| 226 | Thẻ căn cũ, khi thiếu | Chưa có địa chỉ | No address | app |  |
| 227 | Link | Xem tin cũ › | View old post › | app |  |
| 228 | Link | Chọn trường để cập nhật › | Choose fields to update › | app |  |
| 229 | Câu đầu, căn nháp | Căn nháp này giống một nháp khác | This draft looks like another draft | app |  |
| 230 | Câu đầu, căn nháp | Căn nháp này giống một căn đã có | This draft looks like an existing listing | app |  |
| 231 | Link | Xem căn cũ › | View old listing › | app |  |
| 232 | Câu, căn nháp thiếu | Còn thiếu {n} mục trước khi lưu. | {n} items still missing before saving. | app | code đang ghép chuỗi |
| 233 | Câu, căn nháp đủ | Đủ thông tin, mở form để xác nhận. | All info is here. Open the form to confirm. | app |  |
| 234 | Lưới ảnh, tiêu đề | Ảnh của căn | Listing photos | app |  |
| 235 | Lưới ảnh, tiêu đề | Ảnh tin mới | New post photos | app |  |
| 236 | Bảng so sánh, tiêu đề cột | Tin mới | New post | app |  |
| 237 | Bảng so sánh, dòng ảnh | {n} ảnh · {date} | {n} photos · {date} | app | code đang ghép chuỗi |
| 238 | Bảng so sánh, dòng ảnh tin cũ | {n} ảnh · đăng {date} | {n} photos · posted {date} | app | code đang ghép chuỗi |
| 239 | Bảng so sánh, khi thiếu ảnh | Ảnh chưa hiện được. | Photos can't be shown. | app |  |
| 240 | Bảng so sánh, khi thiếu ảnh | Chưa có ảnh. | No photos. | app |  |
| 241 | Ảnh, aria | Phóng to ảnh {n} | Enlarge photo {n} | app |  |
| 242 | Ảnh phóng to, chú thích | {label} · ảnh {i}/{n} | {label} · photo {i}/{n} | app | code đang ghép chuỗi |
| 243 | Ảnh phóng to, nút (aria) | Đóng | Close | app | có thể đã có ở phần khung chung |
| 244 | Dải phân nhóm | Khác nhau · {n} | Different · {n} | app | code đang ghép chuỗi |
| 245 | Dải phân nhóm | Giống nhau hoặc thiếu tin · {n} | Same or missing · {n} | app | code đang ghép chuỗi |
| 246 | Chú thích dưới bảng | Dấu — là tin đó không ghi mục này. Chỉ mục có ở cả hai tin mà khác nhau mới tô màu. | A dash means that post doesn't list this item. Only items present in both posts and different are highlighted. | app |  |
| 247 | Mục thu gọn | Chữ gốc của tin mới | Original text of the new post | app |  |
| 248 | Mục thu gọn | Chữ gốc của tin cũ | Original text of the old post | app |  |
| 249 | Nút đáy phụ, tin trùng | Vẫn tạo tin mới | Create new post anyway | app | «Vẫn tạo căn mới» của g3 khác khoá |
| 250 | Hộp xác nhận | Giữ tin này làm tin mới, không gộp vào tin cũ? | Keep this as a new post instead of merging it into the old one? | app |  |
| 251 | Nút đáy phụ, căn nháp | Khác căn | Different listing | app |  |
| 252 | Nút đáy chính, căn nháp đã đăng | Cùng căn | Same listing | app |  |
| 253 | Nút đáy phụ, căn nháp | Giữ riêng | Keep separate | app |  |
| 254 | Nút đáy phụ, căn nháp | Giữ làm căn mới | Keep as new listing | app |  |
| 255 | Nút đáy chính, căn nháp | Gộp vào nháp kia | Merge into the other draft | app |  |
| 256 | Thông báo | Có {n} mục khác nhau, em để __ADDRESS__ chọn Đổi hay Giữ. | {n} items differ. You choose Change or Keep. | app | code đang ghép UI.address(); «Đổi»/«Giữ» là hai nút ở màn sau |
| 257 | Nút đáy phụ, nháp (đỏ) | Xóa nháp | Delete draft | app |  |
| 258 | Hộp xác nhận | Xóa căn nháp này? Không hoàn tác được. | Delete this draft? This can't be undone. | app |  |
| 259 | Thông báo | Đã xóa nháp ạ. | Draft deleted. | app |  |
| 260 | Nút đáy chính, căn nháp | Mở form xác nhận | Open confirm form | app |  |
| 261 | Nút đáy phụ, câu hỏi chờ | Giữ như cũ, không lưu bài mới | Keep old, discard new | app | xem C4 |
| 262 | Nút đáy chính, câu hỏi chờ | Bỏ bài cũ, giữ bài mới | Discard old, keep new | app | xem C4 |
| 263 | Thông báo | Đã giữ như cũ ạ. | Kept as before. | app |  |
| 264 | Thông báo | Đã giữ bài mới ạ. | Kept the new post. | app |  |
| 265 | Nút đáy phụ, bài chờ ảnh (đỏ) | Hủy bài này | Cancel this post | app |  |
| 266 | Hộp xác nhận | Hủy bài này? Bot sẽ bỏ bài đang giữ. | Cancel this post? The bot will discard the held post. | app |  |
| 267 | Thông báo | Đã hủy bài ạ. | Post cancelled. | app |  |
| 268 | Nút đáy chính, bài chờ ảnh | Ghép thành căn | Turn into listing | app |  |
| 269 | Nút đáy phụ, ảnh chờ chữ (đỏ) | Hủy ảnh | Cancel photos | app |  |
| 270 | Hộp xác nhận | Hủy các ảnh đang chờ? Không hoàn tác được. | Cancel the waiting photos? This can't be undone. | app |  |
| 271 | Thông báo | Đã hủy ảnh ạ. | Photos cancelled. | app |  |
| 272 | Nút đáy chính, ảnh chờ chữ | Dán chữ mô tả | Add description | app |  |
| 273 | Nút đáy chính, ảnh chờ chọn bài | Ghép vào bài | Attach to post | app |  |
| 274 | Thông báo lỗi | Dán chữ mô tả trước đã ạ. | Paste the description first. | app |  |
| 275 | Thông báo lỗi | Đoạn chữ này chưa giống tin cho thuê ạ. | This text doesn't look like a rental post yet. | app |  |
| 276 | Thông báo lỗi | Chọn căn hoặc bài để ghép trước ạ. | Choose a listing or post to attach to first. | app |  |
| 277 | Thông báo lỗi chung | Chưa làm được, thử lại giúp em nhé. | That didn't work. Please try again. | app |  |
| 278 | Chữ tải/lỗi | mục này | this item | app |  |
| 279 | Lỗi máy chủ | Em không tìm thấy mục này. | Item not found. | máy chủ |  |
| 280 | Lỗi máy chủ | Chỗ chọn để ghép không dùng được. | That attach target isn't available. | máy chủ |  |
| 281 | Lỗi máy chủ | Cần dán chữ mô tả của căn trước ạ. | Paste the listing description first. | máy chủ |  |
| 282 | Lỗi máy chủ | Tin chưa có ảnh hoặc đã đủ giới hạn ảnh. | The post has no photos or has reached the photo limit. | máy chủ |  |
| 283 | Lỗi máy chủ | Đã gửi quá nhiều tin trong giờ này, nghỉ một chút rồi thử lại ạ. | Too many messages sent this hour. Take a short break, then try again. | máy chủ |  |
| 284 | Lỗi máy chủ | Chữ này chưa giống tin cho thuê. | This text doesn't look like a rental post. | máy chủ |  |
| 285 | Lỗi máy chủ | Có thông tin chưa hợp lệ. | Some info isn't valid. | máy chủ |  |
| 286 | Lỗi máy chủ | Tin này em thấy {reason}, nên chưa nhận được ạ. | TrueNest found this post {reason}, so it can't be accepted yet. | máy chủ | {reason} là lý do do máy chủ viết (chưa dịch); cần khuôn + mã lý do |
| 287 | Lỗi máy chủ | Đang có {max} bài chờ ảnh rồi ạ. Gửi ảnh cho một bài đang chờ hoặc hủy bớt một bài trước nhé. | You already have {max} posts waiting for photos. Send photos to one of them or cancel one first. | máy chủ | máy chủ ghép sẵn số |
| 288 | Lỗi máy chủ | Tin cũ không còn nữa. | The old post no longer exists. | máy chủ |  |
| 289 | Lỗi máy chủ | Căn này đã đăng, không xóa ở đây được ạ. | This listing is already posted and can't be deleted here. | máy chủ |  |

## 9. Bài đăng của căn (`/listings/:id/post`, cùng tệp pages-post3.js)

Tệp: `webapp/static/v3/pages-post3.js` dòng 29-198. Bảng nhóm 3 mới có dòng liên kết «Bài đăng» ở chi tiết căn, chưa có màn này; liệt kê ở đây vì cùng tệp. Mới: 33. Đã có (không liệt kê): 3. Không dịch: 3.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 290 | Nhóm ảnh, tiêu đề | Ảnh kèm bài ({n}) | Photos in the post ({n}) | app | code đang ghép chuỗi |
| 291 | Ảnh đầu | Ảnh bìa | Cover photo | app |  |
| 292 | Khi thiếu ảnh | Căn chưa có ảnh. Bài sẽ đăng không kèm ảnh. | This listing has no photos. The post will go out without any. | app |  |
| 293 | Nhóm cấu hình, tiêu đề | Đăng ở đâu | Where to post | app |  |
| 294 | Nhãn | Kênh | Channel | app | cũng aria |
| 295 | Tên kênh | Facebook | *(không dịch)* | app |  |
| 296 | Tên kênh | Zalo | *(không dịch)* | app |  |
| 297 | Tên kênh | Nhóm Telegram | Telegram group | app |  |
| 298 | Nhãn nhỏ dưới ngôn ngữ chưa có bài | chưa có | none yet | app |  |
| 299 | Trạng thái rỗng, tiêu đề | Chưa có bài {lang} | No {lang} post yet | app | code đang ghép chuỗi; {lang} là tên ngôn ngữ |
| 300 | Trạng thái rỗng, câu | Bấm Tạo bài đăng để em viết bài từ thông tin căn. | Tap Create post and TrueNest will write it from the listing details. | app | «em» → TrueNest (Daisy chỉ là bot) |
| 301 | Khối lỗi tạo bài | Chưa tạo được bài {lang} | Couldn't create the {lang} post | app | code đang ghép chuỗi |
| 302 | Cảnh báo | Thông tin căn đã đổi | The listing details changed | app |  |
| 303 | Nút trong cảnh báo | Tạo lại bài | Regenerate post | app |  |
| 304 | Khung xem trước, tiêu đề | Xem trước | Preview | app |  |
| 305 | Khung xem trước, nút | Sửa bài | Edit post | app |  |
| 306 | Dòng đếm | Ký tự | Characters | app |  |
| 307 | Dòng đếm | Dòng | Lines | app |  |
| 308 | Nút | Dùng làm mô tả căn | Use as listing description | app |  |
| 309 | Chú thích | Ảnh đầu tiên làm ảnh bìa. Chia sẻ chỉ gửi chữ của bài, ảnh đăng kèm từ máy. Bấm Sửa bài để chỉnh lời. | The first photo is the cover. Sharing sends only the post text; attach photos from your device. Tap Edit post to change the wording. | app |  |
| 310 | Chữ tải/lỗi | bài đăng | post | app |  |
| 311 | Thông báo | Không sao chép được, nhấn giữ chữ để chép | Couldn't copy. Press and hold the text to copy it. | app |  |
| 312 | Thông báo | Đã sao chép, mở {channel} rồi dán bài | Copied. Open {channel} and paste the post. | app | code đang ghép chuỗi |
| 313 | Thông báo | Đã tạo bài {lang} | {lang} post created | app | code đang ghép chuỗi |
| 314 | Hộp xác nhận (máy chủ có thể gửi câu thay) | Bài đăng đã được sửa tay. Tạo lại? | This post was edited by hand. Regenerate it? | app |  |
| 315 | Hộp xác nhận | Thay toàn bộ mô tả căn hiện tại bằng nội dung sau? | Replace the entire current listing description with the following? | app |  |
| 316 | Thông báo | Đã thay mô tả căn | Listing description replaced | app |  |
| 317 | Hộp sửa, tiêu đề | Sửa bài {lang} | Edit {lang} post | app | code đang ghép chuỗi |
| 318 | Hộp sửa, nhãn | Nội dung bài | Post text | app |  |
| 319 | Hộp sửa, nút | Lưu bài | Save post | app |  |
| 320 | Thông báo | Đã lưu bài | Post saved | app |  |
| 321 | Câu thông báo từ máy chủ | (notice_vi / error_vi của bài đăng) | *(không dịch)* | máy chủ | còn phải kê ở nhóm 3 hoặc khi nhóm dùng; chưa đo |
| 322 | Nút đáy chính, chưa có bài | Tạo bài đăng | Create post | app |  |
| 323 | Nút đáy chính, có bài | Sao chép bài đăng | Copy post | app |  |
| 324 | Nút đáy phụ | Chia sẻ | Share | app |  |
| 325 | Thông báo | Đã sao chép | Copied | app |  |

## Câu cần Khanh chọn

Mỗi mục có hai hoặc ba cách dịch hợp lý. Đề xuất của người soạn đánh dấu (đề xuất); bảng trên đang dùng đề xuất.

**C1. Tên màn «Cần xem»** (route `/canxem`, hiện cả ở nút «Xem ở Cần xem» trên dòng căn của nhóm 3 và trong «việc cần xử lý hôm nay» của nhóm 2). Màn là hàng đợi bot đang giữ: bài chờ ảnh, ảnh chờ chữ, tin trùng, căn nháp, câu hỏi chờ trả lời.
- A (đề xuất): «To review» → nút «View in To review», trạng thái rỗng «Nothing to review». Ngắn, vừa tiêu đề hẹp, đúng nghĩa «cần xem lại».
- B: «Needs review» → «View in Needs review», rỗng «Nothing needs review». Rõ là việc đang chờ mình, dài hơn một chút.
- C: «Held by the bot» → «View in Held by the bot». Mô tả đúng nguồn gốc nhưng dài, và có mục (câu hỏi chờ trả lời) không phải «giữ».

**C2. Chữ «liên môi giới»** (nút «Đăng tìm liên môi giới», «Đang tìm liên môi giới · Xem đề xuất», dòng «Yêu cầu đang tìm»). Câu đã duyệt trước đó dùng «post to other agents». Nhóm 6 (Liên môi giới) sẽ dịch cả màn, nên chọn một chữ cho cả hai.
- A (đề xuất): «Post to other agents» / «Agent network search · View offers» / «Active searches» (nay thay bằng C2: «agent network»).
- B: «Post to agent network» / «Agent network search · View offers» (gọn, có cảm giác là một mạng lưới).
- C: «Ask other agents» / «Asked other agents · View offers» (đời thường nhất, nhưng không nói rõ là đăng yêu cầu).

**C3. Tên ba mẫu tin nhắn** (máy chủ gửi «Mẫu chào», «Mẫu ngắn», «Mẫu nhắc xem nhà»; ở trên đã có nhóm «Mẫu tin» → «Template»).
- A (đề xuất): «Greeting», «Short», «Viewing reminder» (dưới tiêu đề «Template», không lặp chữ template).
- B: «Greeting template», «Short template», «Viewing reminder template» (đầy đủ, dài hơn, chip có thể xuống dòng ở 390px).

**C4. Hai nút đáy của câu hỏi «chờ trả lời»** (bot hỏi bỏ bài cũ nhất để giữ bài mới). Hai nút ngang nhau ở đáy, chữ dài sẽ xuống dòng.
- A (đề xuất): phụ «Keep old, discard new», chính «Discard old, keep new» (ngắn, đối xứng).
- B: phụ «Keep as is, don't save new post», chính «Drop old post, keep new post» (sát nguyên văn, dài).

**C5. Chữ «khoảng» trước ngân sách** (thẻ nhu cầu, chip nhu cầu, tóm tắt nhu cầu máy chủ ghép «khoảng 15 triệu», «<», «>»), ô hẹp trên di động.
- A (đề xuất): «~35M» (ngắn; «≤ 35M», «≥ 35M» đã là ký hiệu).
- B: «about 35M» (đầy đủ chữ, dài hơn, dễ đọc với người không quen ký hiệu).
- C: «around 35M».

## Ghi chú kiểm lại (người soạn đã đo, chưa sửa code)

- Hai khoá bị xung đột và cần đổi khoá ở code trước khi dịch: «Khách» (tiêu đề màn/ô số liệu = «Clients», tên người khi thiếu = «Client») và «Hôm nay» (tuổi tin ở cột hẹp = «today», tiêu đề = «Today»). Cách làm như «Căn hộ» → «Quản lý căn» ở nhóm 3: đổi khoá chỗ cần số nhiều thành «Quản lý khách» và «hôm nay» (cả hai đã có bản Anh).
- Mọi chỗ ghép đuôi cứng cần khuôn `T()`: «{n} khách», «{n} căn sẽ gửi», «Đã gửi {n} căn cho {name}», «Gửi cho {name}», «{n} căn cho 1 khách», «hẹn xem {when}», «Khách đã hủy ({n})», «{n} mục bot đang giữ», «còn {n} giờ». Các câu có số ít (1 listing, 1 item, 1 bath) cần nhánh n = 1.
- `{n}WC` ở dòng căn phải đổi sang «{n} baths»/«1 bath» (Khanh chốt bỏ 2WC); `UI.bed` đã đổi «3PN» → «3 beds», «3PN+» → «3+ beds».
- Câu máy chủ đã ghép sẵn đại từ hoặc số/ngày cần thêm trường thô (cách nhóm 2): «Vượt ngân sách khoảng {amount}», «đã gửi ngày {date}», «đăng {date}», «giống {label}», «bỏ {old}?», «còn hỏi: {fields}», «Để sau lúc {hhmm}», «Mỗi lần chỉ gửi tối đa {max} căn», câu hỏi chờ trả lời (`cap_question_text`), tóm tắt nhu cầu (`client_req_summary`). Nhiều chỗ máy chủ đã có sẵn bản Anh (`db/softreq.py`, `intake/pending_ask.py`, `db/matching.py` `_FIT_NOTE_LABELS`, `db/request_fields.py`): hướng B của C8 (máy chủ nhận ngôn ngữ) tận dụng được, hướng A (app dựng lại bằng `T()`) cần một dòng EN cho mỗi câu như bảng này.
- Hai câu lỗi máy chủ «Khách này đã hủy. {Pn} …» và «{Pn} dùng nút Hủy khách…» đã nhét đại từ qua `{Pn}`: nên đổi thành câu cố định không đại từ hoặc trả mã + khuôn.
- Tin nhắn khách nhận (`d.text` ở `/send/review`, tiêu đề «Căn cho {name}», «Gợi ý nhà cho thuê») là chữ khách thấy, theo ngôn ngữ khách chọn ở hàng «Ngôn ngữ», không theo ngôn ngữ app: không dịch.
- Nhóm tiêu đề và nhãn nhóm Cần xem vừa nằm ở app (`GROUP`, `KIND`) vừa ở máy chủ (`review_queue`, mặc dù app lấy nhãn từ chính bảng của mình khi vẽ): cả hai chỗ cần cùng một câu Anh; bảng trên đếm một khoá một lần.
- Phần so sánh tin trùng và màn «Cập nhật căn cũ» của `pages-canxem.js` (dòng 449-563) đã có trong bảng nhóm 3 (mục Tin trùng), bảng này chỉ thêm chữ còn thiếu của hai màn Cần xem.

## Bổ sung lúc code (Khanh duyệt cả 34 câu, 08/12)

Ghi chú: `__ADDRESS__` là chỗ xưng hô (anh/chị/bạn); bản tiếng Anh bỏ đi. `¦one` = dạng số ít, chỉ hiện khi số là 1.

### A. Câu mới chưa có trong bảng (14 câu)

| Tiếng Việt | English |
|---|---|
| danh sách căn hợp | matching listings |
| Đặt lịch xem¦button | Book a viewing |
| Đã gửi {n} lần | Sent {n}× |
| {n} lượt xem trang | {n} page views |
| {n} lịch hẹn | {n} viewings |
| view {label} | {label} view |
| nhận khách nước ngoài | foreigners welcome |
| cho xe điện | EV allowed |
| hợp thời hạn thuê | fits lease length |
| Khách này đã hủy. __ADDRESS__ mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé. | This client is cancelled. Reopen them before booking a viewing, recording a deal or sending listings. |
| __ADDRESS__ dùng nút Hủy khách để xác nhận nhé. | Use the Cancel client button to confirm. |
| __ADDRESS__ đang có {max} bài chờ ảnh rồi nên em chưa giữ thêm được bài này: {new}. Em bỏ bài cũ nhất ({old}) để giữ bài mới nhé? | You already have {max} posts waiting for photos, so TrueNest can't hold this one yet: {new}. Drop your oldest post ({old}) to keep the new one? |
| SĐT | phone |
| thời hạn thuê | lease term |

### B. Dạng số ít của câu số nhiều đã duyệt (20 câu)

| Tiếng Việt | English |
|---|---|
| {n} lượt xem trang¦one | {n} page view |
| {n} lịch hẹn¦one | {n} viewing |
| {n} loại căn¦one | {n} listing type |
| thiếu {n} mục¦one | {n} item missing |
| {n} căn cho 1 khách¦one | {n} listing for 1 client |
| {n} căn sẽ gửi¦one | {n} listing to send |
| Đã gửi {n} căn cho {name}¦one | Sent {n} listing to {name} |
| {n} mục bot đang giữ¦one | {n} item held by the bot |
| {n} căn chưa hoàn tất (nháp hoặc chờ bổ sung) bị ẩn.¦one | {n} incomplete listing (draft or waiting for info) is hidden. |
| {n} căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn.¦one | {n} listing older than 60 days without confirmation is hidden. |
| {n} căn có giá thấp hơn hẳn ngân sách tối thiểu của khách bị ẩn.¦one | {n} listing priced well below the client's minimum budget is hidden. |
| Đã hủy {n} mục ạ.¦one | Cancelled {n} item. |
| Đã hủy {n} mục, {m} mục chưa hủy được, thử lại giúp em ạ.¦one | Cancelled {n} item. {m} couldn't be cancelled. Please try again. |
| Hủy {n} mục "{group}"? Không hoàn tác được.¦one | Cancel {n} item in "{group}"? This can't be undone. |
| {n} ảnh đang chờ cùng bài này.¦one | {n} photo waiting with this post. |
| {n} ảnh đang chờ chữ mô tả¦one | {n} photo waiting for a description |
| Còn thiếu {n} mục trước khi lưu.¦one | {n} item still missing before saving. |
| Có {n} mục khác nhau, em để __ADDRESS__ chọn Đổi hay Giữ.¦one | {n} item differs. You choose Change or Keep. |
| {n} ảnh · {date}¦one | {n} photo · {date} |
| {n} ảnh · đăng {date}¦one | {n} photo · posted {date} |
