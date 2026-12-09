**Tổng số câu cần duyệt: 167** (Thanh toán phí 33 · chữ máy chủ cho pay/credit 10 · Credit 14 · Việc cần thử 57 · Chi tiết trang đã chia sẻ 23 · Chi tiết mẫu tin 30). Bản nháp, chủ dự án duyệt; Sonnet soạn 09/12/2026.

# Lượt 2 — các trạng thái còn sót

## 1. Thanh toán phí (/pay)

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 1 | Pay, ô tổng | Tổng cần chuyển | Total to transfer | pages-pay.js:50 |
| 2 | Pay, ô tổng, dòng nhỏ | {n} khoản · 1 ảnh bill trả cả {n} khoản | {n} fees · 1 bill photo pays all {n} (một: 1 fee · 1 bill photo pays it) | pages-pay.js:51 |
| 3 | Pay, đầu nhóm (mọi khoản đều quá hạn) | Các khoản quá hạn | Overdue fees | pages-pay.js:57 |
| 4 | Pay, dòng khoản phí | Chốt {date} | Closed {date} | pages-pay.js:58 |
| 5 | Pay, dòng khoản phí, nhãn đỏ | quá hạn {n} ngày | {n} days overdue (một: 1 day overdue) | pages-pay.js:58 |
| 6 | Pay + Credit, nút trong dòng ngân hàng | Chép | Copy | pages-pay.js:64 |
| 7 | Pay + Credit, tên dòng ngân hàng | Số tài khoản | Account number | pages-pay.js:69 |
| 8 | Pay + Credit, tên dòng ngân hàng | Chủ tài khoản | Account holder | pages-pay.js:69 |
| 9 | Pay + Credit, đầu nhóm | Chuyển khoản tới | Transfer to | pages-pay.js:70 |
| 10 | Pay + Credit, chưa cấu hình tài khoản | Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản. | Bank transfer details aren't set up yet. Contact the admin for the account number. | pages-pay.js:68 |
| 11 | Pay, nút chọn ảnh | Chọn ảnh bill chuyển khoản | Choose a photo of your transfer bill | pages-pay.js:73 |
| 12 | Pay + Credit, nút chọn ảnh, dòng phụ | Chỉ 1 ảnh chụp màn hình giao dịch. | Only 1 screenshot of the transaction. | pages-pay.js:73 |
| 13 | Pay + Credit, xem trước ảnh | Đổi ảnh | Change photo | pages-pay.js:76 |
| 14 | Pay, xem trước ảnh, mô tả ảnh (đọc màn hình) | Ảnh bill đã chọn | Selected bill photo | pages-pay.js:77 |
| 15 | Pay, xem trước ảnh, dòng phụ | 1 ảnh · trả cả {n} khoản, {amount} | 1 photo · pays all {n} fees, {amount} (một: 1 photo · pays the fee, {amount}) | pages-pay.js:78 |
| 16 | Pay, ghi chú dưới ảnh | 1 ảnh này trả cả {n} khoản ({amount}). | This 1 photo pays all {n} fees ({amount}). (một: This 1 photo pays the fee ({amount}).) | pages-pay.js:103 |
| 17 | Pay, nút đáy | Gửi bill | Send bill | pages-pay.js:145 |
| 18 | Pay, nút đáy (sau lỗi hoặc bị từ chối) | Chọn ảnh khác | Choose another photo | pages-pay.js:143 |
| 19 | Pay, chờ duyệt, tiêu đề | Đã gửi bill, chờ duyệt | Bill sent, awaiting approval | pages-pay.js:85 |
| 20 | Pay + Credit, chờ duyệt, nhãn nhỏ | Chờ duyệt | Awaiting approval | pages-pay.js:85 |
| 21 | Pay, chờ duyệt, bước 1 | Đã gửi bill | Bill sent | pages-pay.js:87 |
| 22 | Pay, chờ duyệt, bước 1, dòng phụ | {amount} cho {n} khoản | {amount} for {n} fees (một: {amount} for 1 fee) | pages-pay.js:87 |
| 23 | Pay + Credit, chờ duyệt, bước 2 | Chờ bên em duyệt | Waiting for TrueNest to approve | pages-pay.js:88 |
| 24 | Pay, chờ duyệt, bước 2, dòng phụ | Duyệt xong em nhắn anh/chị ngay trong bot. | You'll get a message in the bot as soon as it's approved. | pages-pay.js:88 |
| 25 | Pay, chờ duyệt, bước 3 (chỉ khi đang chặn đăng tin) | Bấm Lưu để đăng tin | Tap Save to publish your listing | pages-pay.js:90 |
| 26 | Pay, chờ duyệt, bước 3, dòng phụ | Em hiện lại tin đang chờ, anh/chị bấm Lưu. | The bot shows your pending listing again. Tap Save. | pages-pay.js:90 |
| 27 | Pay, chờ duyệt, ghi chú | Trong lúc chờ duyệt, tin mới vẫn được giữ ở nháp, chưa đăng. Việc trả lời khách và lịch xem vẫn dùng bình thường. | While approval is pending, new listings stay as drafts and aren't published. Replying to clients and viewings work as usual. | pages-pay.js:91 |
| 28 | Pay, bị từ chối, tiêu đề | Bill chưa được duyệt | Bill wasn't approved | pages-pay.js:98 |
| 29 | Pay, bị từ chối, đang chặn đăng tin | Tin vẫn giữ ở nháp, anh/chị gửi lại ảnh khác. | Your listing stays as a draft. Send a different photo. | pages-pay.js:98 |
| 30 | Pay, bị từ chối, không chặn | Anh/chị gửi lại ảnh khác. | Send a different photo. | pages-pay.js:98 |
| 31 | Pay, lỗi gửi bill (không có câu từ máy chủ) | Chưa gửi được bill, thử lại giúp em. | Couldn't send the bill. Please try again. | pages-pay.js:114 |
| 32 | Pay, thông báo nhanh khi chép số | Đã chép | Copied | pages-pay.js:128 |
| 33 | Pay + Credit, thông báo nhanh khi chép lỗi | Không chép được, anh/chị giữ lâu vào số để chép tay nhé. | Couldn't copy. Press and hold the number to copy it by hand. | pages-pay.js:128 |

(33 câu)

## 1b. Chữ máy chủ cho /pay và /credit (lỗi gửi ảnh, hiện thẳng cho môi giới)

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 34 | Pay + Credit, lỗi gửi ảnh | Chỉ nhận ảnh bill (JPG, PNG, WEBP). | Only bill photos are accepted (JPG, PNG, WEBP). | server.py:1394 |
| 35 | Pay + Credit, lỗi gửi ảnh | Kích thước ảnh bill không hợp lệ. | The bill photo size isn't valid. | server.py:1399 |
| 36 | Pay + Credit, lỗi gửi ảnh | Ảnh bill đang trống. | The bill photo is empty. | server.py:1402 |
| 37 | Pay + Credit, lỗi gửi ảnh | Ảnh quá lớn (tối đa 10 MB). | The photo is too large (10 MB max). | server.py:1405 |
| 38 | Pay + Credit, lỗi gửi ảnh | Ảnh bill tải lên chưa đủ. | The bill photo didn't upload completely. | server.py:1439 |
| 39 | Pay + Credit, lỗi gửi ảnh | Ảnh bill không đọc được, chụp lại giúp em. | Couldn't read the bill photo. Please take it again. | server.py:1447 |
| 40 | Pay + Credit, lỗi gửi ảnh | Chưa cấu hình admin nhận bill. | No admin is set up to receive bills yet. | server.py:1451 |
| 41 | Pay + Credit, lỗi gửi ảnh | Chưa gửi được bill cho admin. Thử lại sau ít phút. | Couldn't send the bill to the admin. Try again in a few minutes. | server.py:1454 |
| 42 | Pay, lỗi gửi ảnh (giới hạn) | Đã gửi admin xem tay 3 lần trong 1 giờ. Thử lại sau ít phút. | Already sent to the admin for manual review 3 times in the past hour. Try again in a few minutes. | server.py:1496 |
| 43 | Pay, lỗi (hiếm: không còn phí) | Không có phí quá hạn nào cần thanh toán. | There are no overdue fees to pay. | server.py:1486 |

(10 câu)

## 2. Nạp credit quảng cáo (/credit): các trạng thái ngoài «chưa mở»

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 44 | Credit, mô tả đầu màn | Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {gia} ₫. Credit không hết hạn. | Top up ad credit: 1 credit = advertise 1 listing to 1 waiting client = {gia} ₫. Credits don't expire. | pages-credit.js:11 |
| 45 | Credit, đầu nhóm các mức nạp | Chọn số credit | Choose credit amount | pages-credit.js:60 |
| 46 | Credit, nút chọn ảnh | Chọn ảnh chuyển khoản | Choose a transfer receipt photo | pages-credit.js:13 |
| 47 | Credit, xem trước ảnh, tên tệp dự phòng | ảnh chuyển khoản | transfer receipt | pages-credit.js:67 |
| 48 | Credit, xem trước ảnh, dòng phụ | 1 ảnh · {amount} ₫ | 1 photo · {amount} ₫ | pages-credit.js:67 |
| 49 | Credit, nút đáy | Gửi ảnh chuyển khoản | Send transfer receipt | pages-credit.js:15 |
| 50 | Credit, chờ duyệt, tiêu đề | Đã gửi ảnh chuyển khoản, chờ duyệt | Transfer receipt sent, awaiting approval | pages-credit.js:16 |
| 51 | Credit, chờ duyệt, bước 1 | Đã gửi ảnh chuyển khoản | Transfer receipt sent | pages-credit.js:72 |
| 52 | Credit, chờ duyệt, bước 1, dòng phụ | {amount} ₫ = {credits} credit | {amount} ₫ = {credits} credits (một: {amount} ₫ = 1 credit) | pages-credit.js:72 |
| 53 | Credit, chờ duyệt, bước 2, dòng phụ | Duyệt xong em nhắn __ADDRESS__ ngay trong bot. | You'll get a message in the bot as soon as it's approved. | pages-credit.js:73 |
| 54 | Credit, chờ duyệt, bước 3 | Credit được cộng | Credit added | pages-credit.js:74 |
| 55 | Credit, chờ duyệt, bước 3, dòng phụ | Số dư hiện ở Hồ sơ, dòng Credit quảng cáo. | Your balance shows in Profile, under Ad credit. | pages-credit.js:74 |
| 56 | Credit, chờ duyệt, ghi chú | Trong lúc chờ duyệt, __ADDRESS__ vẫn quảng cáo căn bằng số dư hiện có. | While approval is pending, you can still advertise listings with your current balance. | pages-credit.js:75 |
| 57 | Credit, lỗi gửi ảnh (không có câu từ máy chủ) | Chưa gửi được ảnh, thử lại giúp em. | Couldn't send the photo. Please try again. | pages-credit.js:92 |

(14 câu)

## 3. Việc cần thử (/trial): danh sách đang trong đợt thử

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 58 | Trial, ô số liệu 1 | Đã làm | Done | pages-pilotbug3.js:34 |
| 59 | Trial, ô số liệu 1, dòng nhỏ | máy tự tích, cập nhật {when} | ticked automatically, updated {when} | pages-pilotbug3.js:34 |
| 60 | Trial, ô số liệu 2 | Còn lại | Remaining | pages-pilotbug3.js:35 |
| 61 | Trial, ô số liệu 2, dòng nhỏ | việc chưa thử | tasks not tried yet | pages-pilotbug3.js:35 |
| 62 | Trial, ô số liệu 2, dòng nhỏ khi xong hết | Cảm ơn bạn! | Thank you! | pages-pilotbug3.js:35 |
| 63 | Trial, đầu nhóm | Chưa làm · {n} | To do · {n} | pages-pilotbug3.js:36 |
| 64 | Trial, đầu nhóm | Đã làm · {n} | Done · {n} | pages-pilotbug3.js:37 |
| 65 | Trial, chân trang | Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích? | You don't need to mark anything: tasks tick off automatically once you've done them. Done one but it isn't ticked? | pages-pilotbug3.js:38 |
| 66 | Trial, chân trang, liên kết | Hỗ trợ › | Support › | pages-pilotbug3.js:38 |
| 67 | Trial, nhãn bên phải mỗi việc | Chưa | To do | pilot-rows3.js:11 |
| 68 | Trial, nhãn bên phải mỗi việc | Không đo được tự động | Can't be tracked automatically | pilot-rows3.js:11 |
| 69 | Trial, nhãn bên phải mỗi việc | Không đọc được | Couldn't read | pilot-rows3.js:11 |
| 70 | Trial, nhãn bên phải mỗi việc | Chưa có dữ liệu | No data yet | pilot-rows3.js:11 |
| 71 | Trial, dòng phụ việc chưa đo được | Không có dấu vết trong dữ liệu bot | No trace in the bot's data | pilot-rows3.js:20 |
| 72 | Trial, dòng phụ việc đã làm | {count} · lần đầu {date} | {count} · first on {date} | pilot-rows3.js:19 |
| 73 | Trial, đơn vị đếm (T2, T6, T10, T11, T12) | {n} lần | {n} times (một: 1 time) | pilot_progress.py:49 |
| 74 | Trial, đơn vị đếm (T4) | {n} link | {n} links (một: 1 link) | pilot_progress.py:58 |
| 75 | Trial, đơn vị đếm (T7) | {n} kênh | {n} channels (một: 1 channel) | pilot_progress.py:68 |
| 76 | Trial, đơn vị đếm (T8) | {n} câu | {n} replies (một: 1 reply) | pilot_progress.py:72 |
| 77 | Trial, đơn vị đếm (T13, T14) | {n} tin | {n} messages (một: 1 message) | pilot_progress.py:95 |
| 78 | Trial, đơn vị đếm (T15) | {n} mục | {n} settings (một: 1 setting) | pilot_progress.py:106 |
| 79 | Trial T1, tên việc | Chuyển tiếp bài đăng vào bot | Forward a listing post to the bot | pilot_progress.py:113 |
| 80 | Trial T1, mô tả | Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot. | Forward a rental post from Zalo or Telegram into the bot chat. | pilot_progress.py:113 |
| 81 | Trial T2, tên việc | Xác nhận hoặc sửa thẻ căn | Confirm or edit a listing card | pilot_progress.py:114 |
| 82 | Trial T2, mô tả | Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn. | Tap "Looks right" under the listing card the bot sends, or edit one field of the listing. | pilot_progress.py:114 |
| 83 | Trial T3, tên việc | Nhập một khách đang tìm căn | Add a client who is looking for a place | pilot_progress.py:115 |
| 84 | Trial T3, mô tả | Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ. | Add a client and their requirements: area, budget, bedrooms. | pilot_progress.py:115 |
| 85 | Trial T4, tên việc | Gửi link căn cho khách | Send a listing link to a client | pilot_progress.py:116 |
| 86 | Trial T4, mô tả | Chọn căn rồi bấm Chia sẻ để tạo link gửi khách. | Choose a listing, then tap Share to create a link for the client. | pilot_progress.py:116 |
| 87 | Trial T5, tên việc | Đặt một lịch xem | Book a viewing | pilot_progress.py:117 |
| 88 | Trial T5, mô tả | Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, không cần Telegram. | Schedule a viewing for a client. To try the client's side, open the listing link in your phone's browser, no Telegram needed. | pilot_progress.py:117 |
| 89 | Trial T6, tên việc | Đăng tìm căn với môi giới khác | Post a search to other agents | pilot_progress.py:118 |
| 90 | Trial T6, mô tả | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. Cần một môi giới thử khác cùng làm. | Send a client's requirements so other agents with a matching listing can reply. Another trial agent needs to take part too. | pilot_progress.py:118 |
| 91 | Trial T7, tên việc | Liên kết Zalo hoặc WhatsApp | Link Zalo or WhatsApp | pilot_progress.py:119 |
| 92 | Trial T7, mô tả | Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot. | Link it so posts from Zalo or WhatsApp are forwarded to the bot. | pilot_progress.py:119 |
| 93 | Trial T8, tên việc | Trả lời câu hỏi của TrueNest | Answer TrueNest's questions | pilot_progress.py:120 |
| 94 | Trial T8, mô tả | Bot hỏi vào ngày 1, 3 và 7. Bấm nút trả lời hoặc gõ vài chữ. | The bot asks on days 1, 3 and 7. Tap an answer button or type a few words. | pilot_progress.py:120 |
| 95 | Trial T9, tên việc | Mở trang môi giới cá nhân | Open your agent page | pilot_progress.py:121 |
| 96 | Trial T9, mô tả | Trang gom các căn đang cho thuê của {you}. Tự mở link bằng trình duyệt điện thoại và đặt thử một lịch. | A page that gathers your listings for rent. Open the link in your phone's browser and try booking a viewing. | pilot_progress.py:121 |
| 97 | Trial T10, tên việc | Ghi kết quả buổi xem hoặc giao dịch | Record a viewing outcome or a deal | pilot_progress.py:122 |
| 98 | Trial T10, mô tả | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. Ghi «đã xem» được từ 15 phút trước giờ hẹn. | After a viewing, record which listing the client liked, or record a closed deal. You can mark "viewed" from 15 minutes before the appointment. | pilot_progress.py:122 |
| 99 | Trial T11, tên việc | Thêm bot vào nhóm Telegram của {you} | Add the bot to your Telegram group | pilot_progress.py:123 |
| 100 | Trial T11, mô tả | Bot đọc bài {you} đăng trong nhóm và tự lưu căn. | The bot reads the posts you make in the group and saves the listings by itself. | pilot_progress.py:123 |
| 101 | Trial T12, tên việc | Gửi lại một căn cũ để cập nhật | Resend an old listing to update it | pilot_progress.py:124 |
| 102 | Trial T12, mô tả | Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật không. | Forward the post of an existing listing again (for example a price change) and the bot will ask whether to update it. | pilot_progress.py:124 |
| 103 | Trial T13, tên việc | Nhận tin căn phù hợp với khách | Get alerts for listings that match a client | pilot_progress.py:125 |
| 104 | Trial T13, mô tả | Nhập khách đủ khu vực, giá, số phòng ngủ: bot báo ngay các căn phù hợp {you} đang có, và báo tiếp khi có căn mới. | Enter a client with area, budget and bedrooms: the bot tells you right away which of your listings match, and again when a new one comes in. | pilot_progress.py:125 |
| 105 | Trial T14, tên việc | Nhận bản tin sáng và nhắc lịch xem | Get the morning digest and viewing reminders | pilot_progress.py:126 |
| 106 | Trial T14, mô tả | Bot gửi bản tin mỗi sáng và nhắc trước giờ xem. | The bot sends a digest every morning and a reminder before each viewing. | pilot_progress.py:126 |
| 107 | Trial T15, tên việc | Cài mặc định khi đăng căn | Set defaults for posting listings | pilot_progress.py:127 |
| 108 | Trial T15, mô tả | Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại. | Preset the deposit, minimum lease and pets so the bot doesn't ask again. | pilot_progress.py:127 |
| 109 | Trial T1, T8, T12, nút hành động | Mở bot | Open bot | pilot_progress.py:113 |
| 110 | Trial T6, nút hành động | Đăng tìm | Post search | pilot_progress.py:118 |
| 111 | Trial T7, nút hành động | Liên kết | Link | pilot_progress.py:119 |
| 112 | Trial T9, nút hành động | Mở trang | Open page | pilot_progress.py:121 |
| 113 | Trial T11, nút hành động | Thêm bot | Add bot | pilot_progress.py:123 |
| 114 | Trial T14, nút hành động | Bật nhắc | Turn on reminders | pilot_progress.py:126 |

(57 câu)

## 4. Chi tiết trang đã chia sẻ (/shares/:token)

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 115 | Shares chi tiết, hỏi trước khi hủy | Hủy trang giới thiệu căn này? Khách mở liên kết sẽ không xem được nữa. | Cancel this listing page? Clients who open the link will no longer be able to see it. | pages-shares.js:90 |
| 116 | Shares chi tiết, thông báo nhanh sau khi hủy | Đã hủy trang giới thiệu căn | Listing page cancelled | pages-shares.js:95 |
| 117 | Shares chi tiết, đầu thẻ, dòng ngày | Gửi {when} | Sent {when} | pages-shares.js:142 |
| 118 | Shares chi tiết, đầu thẻ, dòng ngày (đã hết hạn) | hết hạn {date} | expired {date} | pages-shares.js:142 |
| 119 | Shares chi tiết, đầu thẻ, dòng ngày (còn hạn) | hạn {date} | expires {date} | pages-shares.js:142 |
| 120 | Shares chi tiết, dải số | lần mở trang | page opens (một: page open) | pages-shares.js:112 |
| 121 | Shares chi tiết, dải số | đặt xem | viewing bookings (một: viewing booking) | pages-shares.js:145 |
| 122 | Shares chi tiết, nút | Mở trang | Open page | pages-shares.js:147 |
| 123 | Shares chi tiết, nút | Hủy trang | Cancel page | pages-shares.js:149 |
| 124 | Shares chi tiết, đầu nhóm | Căn đã gửi · {n} | Sent listings · {n} | pages-shares.js:154 |
| 125 | Shares chi tiết, tên căn dự phòng | Căn #{id} | Listing #{id} | pages-shares.js:118 |
| 126 | Shares chi tiết, dòng căn, nhãn phải | Đặt xem | Viewing booked | pages-shares.js:127 |
| 127 | Shares chi tiết, dòng căn, nhãn phải (trang chưa ai mở) | Chưa mở | Not opened | pages-shares.js:127 |
| 128 | Shares chi tiết, dòng căn, chữ nhỏ phải | chưa đặt | not booked | pages-shares.js:115 |
| 129 | Shares chi tiết, căn đã xóa | Các căn trong trang này đã bị xóa khỏi danh mục. | The listings on this page have been removed from your catalog. | pages-shares.js:156 |
| 130 | Shares chi tiết, không tải được danh sách căn | Trang gửi {n} căn. | This page has {n} listings. (một: This page has 1 listing.) | pages-shares.js:158 |
| 131 | Shares chi tiết, không tải được danh sách căn (trang đã đóng) | Trang đã đóng nên khách không mở được nữa. | The page is closed, so clients can no longer open it. | pages-shares.js:159 |
| 132 | Shares chi tiết, không tải được danh sách căn (còn mở) | Bấm Mở trang để xem đúng những căn khách thấy. | Tap Open page to see exactly what clients see. | pages-shares.js:159 |
| 133 | Shares chi tiết, đầu nhóm đặt xem | Khách đặt xem | Clients who booked a viewing | pages-shares.js:162 |
| 134 | Shares chi tiết, đang tải / lỗi tải | trang giới thiệu căn | listing page | pages-shares.js:182 |
| 135 | Shares chi tiết, rỗng, tiêu đề | Không tìm thấy trang giới thiệu căn | Listing page not found | pages-shares.js:183 |
| 136 | Shares chi tiết, rỗng, mô tả | Trang này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập. | This page may have been deleted or may not belong to the account you're signed in with. | pages-shares.js:183 |
| 137 | Shares chi tiết, rỗng, nút | Về Căn đã gửi | Back to Sent listings | pages-shares.js:184 |

(23 câu)

## 5. Chi tiết một mẫu tin (/tools/templates/:key)

| # | Màn / trạng thái | Tiếng Việt | English | Nguồn (tệp:dòng) |
|---|---|---|---|---|
| 138 | Mẫu chi tiết, tiêu đề ẩn (đọc màn hình) | Chi tiết mẫu | Template details | pages-tools3.js:1 |
| 139 | Mẫu chi tiết, nhãn cạnh tên mẫu | Có sẵn | Built-in | pages-tools3.js:321 |
| 140 | Mẫu chi tiết, nhãn cạnh tên mẫu (mẫu riêng) | Mẫu của __ADDRESS__¦one | Your template | pages-tools3.js:321 |
| 141 | Mẫu chi tiết, thanh ngôn ngữ, đọc màn hình | Ngôn ngữ tin nhắn | Message language | pages-tools3.js:306 |
| 142 | Mẫu chi tiết, ô văn bản, đọc màn hình | Nội dung tin nhắn đã điền | Filled-in message text | pages-tools3.js:326 |
| 143 | Mẫu chi tiết, dưới ô, ghi chú | Sửa thẳng trong ô trên. Thay đổi ở đây không lưu vào mẫu. | Edit right in the box above. Changes made here aren't saved to the template. | pages-tools3.js:288 |
| 144 | Mẫu chi tiết, dưới ô, hết chỗ cần điền | Không còn chỗ cần điền. | No blanks left to fill in. | pages-tools3.js:289 |
| 145 | Mẫu chi tiết, mục xổ xuống | Nội dung gốc | Original text | pages-tools3.js:328 |
| 146 | Mẫu chi tiết, đầu nhóm (mẫu có sẵn) | Tùy chỉnh | Customize | pages-tools3.js:331 |
| 147 | Mẫu chi tiết, dòng (mẫu riêng) | Xóa mẫu | Delete template | pages-tools3.js:336 |
| 148 | Mẫu chi tiết, ghi chú ngôn ngữ | Đã chọn tay | Chosen manually | pages-tools3.js:296 |
| 149 | Mẫu chi tiết, ghi chú ngôn ngữ | Đã chọn tay · khách dùng {lang} | Chosen manually · client uses {lang} | pages-tools3.js:297 |
| 150 | Mẫu chi tiết, ghi chú ngôn ngữ, nút chữ | Đặt lại theo khách | Reset to the client's language | pages-tools3.js:297 |
| 151 | Mẫu chi tiết, ghi chú ngôn ngữ | Chưa chọn khách, mặc định tiếng Việt | No client selected, defaulting to Vietnamese | pages-tools3.js:299 |
| 152 | Mẫu chi tiết, ghi chú ngôn ngữ | Khách chưa có ngôn ngữ, mặc định tiếng Việt | The client has no language set, defaulting to Vietnamese | pages-tools3.js:300 |
| 153 | Mẫu chi tiết, ghi chú ngôn ngữ | Theo ngôn ngữ của khách ({lang}) | Following the client's language ({lang}) | pages-tools3.js:301 |
| 154 | Mẫu chi tiết, ghi chú ngôn ngữ (khách dùng tiếng Hàn, Trung, Nga) | Theo ngôn ngữ của khách ({lang} → English) | Following the client's language ({lang} → English) | pages-tools3.js:302 |
| 155 | Mẫu chi tiết, tên ngôn ngữ trong ghi chú | tiếng Hàn | Korean | pages-tools3.js:291 |
| 156 | Mẫu chi tiết, tên ngôn ngữ trong ghi chú | tiếng Trung | Chinese | pages-tools3.js:291 |
| 157 | Mẫu chi tiết, tên ngôn ngữ trong ghi chú | tiếng Nga | Russian | pages-tools3.js:291 |
| 158 | Mẫu chi tiết, tên ngôn ngữ trong ghi chú | Tiếng Việt¦lang | Vietnamese | pages-tools3.js:291 |
| 159 | Mẫu chi tiết, tên ngôn ngữ trong ghi chú | English¦lang | English | pages-tools3.js:291 |
| 160 | Mẫu chi tiết, hỏi khi đổi ngôn ngữ đã sửa tay | Đổi ngôn ngữ sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục? | Changing the language will discard your edits in the box. Continue? | pages-tools3.js:387 |
| 161 | Mẫu chi tiết, hỏi khi đổi khách hoặc căn đã sửa tay | Điền lại sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục? | Refilling will discard your edits in the box. Continue? | pages-tools3.js:427 |
| 162 | Mẫu chi tiết, hỏi trước khi xóa | Xóa mẫu này? Việc này không hoàn tác được. | Delete this template? This can't be undone. | pages-tools3.js:401 |
| 163 | Mẫu chi tiết, thông báo nhanh sau khi xóa | Đã xóa mẫu | Template deleted | pages-tools3.js:403 |
| 164 | Mẫu chi tiết, nút đáy | Sao chép tin | Copy message | pages-tools3.js:436 |
| 165 | Mẫu chi tiết, nút đáy phụ | Gửi qua Telegram | Send via Telegram | pages-tools3.js:437 |
| 166 | Mẫu chi tiết, tên bản sao khi «Sửa mẫu» từ mẫu có sẵn | {name} (bản sao) | {name} (copy) | pages-tools3.js:413 |
| 167 | Mẫu chi tiết, đang tải / lỗi tải | mẫu | template | pages-tools3.js:347 |

(30 câu)

## Câu đã có sẵn trong bảng (không tính vào 167)
«Ghi kết quả» = Record result (dùng cho nút việc T10); «căn» = listings (số nhiều, cần thêm biến thể một «căn|one» = listing cho dải số ở chi tiết trang chia sẻ); «muốn xem {date}» và «đặt {date}» đã có khoá. Các khoá tiêu đề màn (Phí cần thanh toán, Nạp credit quảng cáo, Việc cần thử = Things to try, Đang gửi ảnh…, Xem căn, Thêm khách, Chọn căn, Đặt lịch = Book, Xem khách, Cài đặt) dùng lại nguyên. Câu «Đã gửi bill cho admin. TrueNest đối chiếu chuyển khoản…» đã duyệt (dùng chữ «Bill»).

## Cần chủ dự án quyết
1. Xưng hô cứng trong chữ Việt. pages-pay.js và pages-credit.js viết thẳng «anh/chị», «em» (và `data.pn` ghép bằng code); các câu việc cần thử T9, T11, T13 dùng `{you}` do máy chủ điền sẵn trước khi gửi. Đề xuất: đổi các câu đó sang `__ADDRESS__` (bản Việt theo xưng hô của môi giới, bản Anh là «you»), như phần còn lại của app. Nếu giữ cứng «anh/chị» như câu «Không có phí quá hạn» đã duyệt thì bảng vẫn dùng được, chỉ là bản Việt không đổi theo xưng hô.
2. Chữ «bill». Bản đã duyệt dùng «Bill sent to the admin». Bảng này giữ «bill» cho nhất quán, và «transfer receipt» cho phần credit. Phương án khác: dùng «receipt» ở cả hai nơi (tiếng Anh «bill» thường hiểu là hóa đơn đòi tiền, dễ nhầm với «hóa đơn phí»).
3. «Hủy trang» (nút) = Cancel page; «Đặt xem» (nhãn căn có khách đặt) = Viewing booked; «Chưa mở» = Not opened. Có thể đổi «Cancel page» thành «Cancel listing page» cho rõ, nhưng dài hơn trong nút.
4. Tên ngôn ngữ ở thanh chọn «Tiếng Việt / English» giữ nguyên (mỗi ngôn ngữ ghi bằng chính tên của nó, không dịch). Trong câu ghi chú thì dịch (Vietnamese, Korean, Chinese, Russian). Cần xác nhận.
5. Chữ trong danh sách việc cần thử đến từ máy chủ (mục «Ghi chú cho người code» bên dưới). Cần quyết cách dịch: (a) máy chủ gửi thêm khoá mẫu chưa điền `{you}` để app dịch rồi điền, hay (b) máy chủ nhận cờ ngôn ngữ và tự trả bản Anh. Đề xuất (a), vì app đã có bảng EN ở một nơi.

## Ghi chú cho người code
- Việc cần thử (`/trial`): `core/pilot_progress.py` `broker_view()` gửi `label`, `how` đã thay `{you}` bằng xưng hô (`broker_text()` dòng 134), nên app không khớp được khoá. Cần gửi thêm nguyên mẫu (ví dụ `label_key`, `how_key`) rồi app dịch bằng T() và điền «you»; 15 việc × 3 chữ (tên, mô tả, nhãn nút) + 7 nhãn nút. Chỉ T9, T11, T13 có `{you}`; 12 việc còn lại khớp ngay. Lưu ý `pilot-rows3.js` dùng chung với Quản trị: bọc T() vào đó không ảnh hưởng bản Việt.
- `pilot-rows3.js`: bảng PILL (5 nhãn) là chuỗi cứng trong bảng, bọc T() khi dựng; chuỗi nối `num(count) + ' ' + unit + ' · lần đầu ' + date`: đổi thành TN('{n} đơn vị', n) theo bảng đơn vị (căn, khách, lịch, trang đã có khoá; lần, link, kênh, câu, tin, mục thêm mới) và khoá `{count} · lần đầu {date}`. Ngày dùng `UI.dayShort(epoch)` («6 Dec»), không dùng `at()` kiểu `dd/mm` trong `pages-pilotbug3.js` (cả `checked_at`: bản Anh cần «14:30 6 Dec»).
- `pages-pilotbug3.js` các chuỗi cứng nối bằng code: 'Đã làm', 'Còn lại', 'Chưa làm · ' + n, 'Đã làm · ' + n, 'Cảm ơn bạn!', chân trang; hàm `failure()` đang nối `'Không tải được ' + what` (đã có khoá «Không tải được việc cần thử» dùng ở nhánh /trial; nhánh `failure` không dùng cho /trial nữa).
- `pages-pay.js`: gần như toàn bộ chữ là chuỗi cứng (chưa qua T()). Các chỗ nối cần khuôn có `{n}`: `n() + ' khoản · 1 ảnh bill trả cả ' + n() + ' khoản'`, `'quá hạn ' + d.overdue_days + ' ngày'`, `'Chốt ' + d.closed_label`, `'1 ảnh · trả cả ' + n() + ' khoản, ' + money(...)`, `money(total) + ' cho ' + n() + ' khoản'`, `'1 ảnh này trả cả ' + n() + ' khoản (' + ... + ')'`. Cần biến thể `|one` cho n = 1. `money()` giữ «4.500.000 ₫» ở cả bản Anh (mẫu đã duyệt ghi đầy đủ).
- `closed_label` do máy chủ gửi dạng `dd/mm` (`webapp/api.py` dòng ~2435, `vntime.fmt(closed, "%d/%m")`); đã có `closed_at`, nên app tự định dạng bằng `UI.dayShort(closed_at)` để ra «6 Dec».
- Lỗi gửi ảnh: `pages-pay.js` đặt `errText = e.message` và `pages-credit.js` đưa `e.message` vào toast; `e.message` lấy từ `error_vi` của máy chủ (`webapp/server.py` khoảng dòng 1460–1560), chưa qua T(). Cần bọc T(e.message) (các khoá nằm ở mục 1b), hoặc máy chủ gửi thêm `error_en`. Chú ý `errHead()` / `errBody()` tách câu đầu ở «. » (dấu chấm + khoảng trắng): bản Anh phải giữ đúng dạng câu đầu rồi câu giải thích; mục 1b hiện đã giữ.
- `pages-credit.js`: `data.pn` (xưng hô từ máy chủ) ghép vào hai câu chờ duyệt; thay bằng `UI.addressText('...__ADDRESS__...')`. Mức nạp: `o.credits + ' căn'` đổi thành `TN('{n} căn', o.credits)`. `WORDS.intro.replace('{gia}', ...)` đổi thành `T(WORDS.intro, {gia: ...})`; WORDS còn nhiều chuỗi chưa bọc T(): transfer, pick, pickSub, send, wait, intro.
- `pages-shares.js` chi tiết `/shares/:token`: toàn chuỗi cứng. Chỗ nối: `'Gửi ' + fmtDateTime`, `'hết hạn '`/`'hạn ' + fmtDate`, `'Căn đã gửi · ' + n`, `'Trang gửi ' + n + ' căn. ' + ...` (đổi thành hai câu T riêng như bảng). Dải số cần `TN`: lần mở trang, đặt xem, căn. `l.bathrooms + 'WC'` đổi thành `UI.bath(n)`, `l.bedroom_label` qua `UI.bed()`. Ngày: `UI.fmtDate(...)` trả `dd/mm` cả bản Anh, đổi sang `UI.dayShort(epoch)`. Tiêu đề trang chia sẻ `s.title` (thường là tên khách) và `bookings[].note/name` là dữ liệu, không dịch.
- `pages-tools3.js` chi tiết mẫu: `'Mẫu của ' + UI.address()` (hai chỗ) đổi thành `UI.addressText(T('Mẫu của __ADDRESS__|one'))` (khoá riêng với «Your templates» ở danh sách); câu hỏi đổi ngôn ngữ/điền lại nối `UI.address()` → `UI.addressText`. `blankInfo()` nối `'Còn ' + n + ' chỗ cần điền'`: đổi thành `TN('Còn {n} chỗ cần điền', n)` (khoá đã có cả |one). `LNAME` (ko/zh/ru/vi/en) đổi theo bảng; `langNote` ghép tên ngôn ngữ: dùng khoá có `{lang}`. Tên mẫu có sẵn và thân mẫu (`title`, `content_en`) đã xử lý ở lượt trước.
- Chưa đụng `pages-forms-tools.js` (form Thêm/Sửa mẫu): các câu đã có trong bảng bổ sung (hàng 100–114 của l2-bo-sung.md).
- Kiểm tra: chạy `python -c "import sys;sys.path.insert(0,'webapp');import broker_text as b;print('...' in b.EN)"` cho từng khoá; ba khoá có ký hiệu `¦one` / `|lang` trong bảng viết `|` trong code (cột Tiếng Việt dùng `¦` để không vỡ bảng markdown).
