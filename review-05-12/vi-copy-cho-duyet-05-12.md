# Câu chữ chờ Khanh duyệt (05/12/2026)

Chưa sửa code. Chỉ gồm câu còn chờ duyệt. `{…}` là chỗ máy tự điền; `{anh/chị}` là cách xưng hô môi giới đã chọn.
Quy ước đã áp: bot xưng «em – anh/chị»; mini app không dùng «bạn»; landing và trang của khách thuê giữ «bạn».
Không có trong danh sách: câu ở màn xem lại trước khi gửi và câu 20% → 30% (đã duyệt), các câu từ chối cầu Zalo/WhatsApp (đang được sửa vì cầu thành Miễn phí).

## A. Thuật ngữ

| # | Chỗ xuất hiện | Câu hiện tại | Câu đề xuất | Tệp:dòng |
|---|---|---|---|---|
| 1 | Môi giới xem bảng gói, tên gói không trả tiền | Free | Miễn phí | account/feat_premium.py:16; webapp/static/v3/pages-settings.js:8 |
| 2 | Môi giới Premium vừa hết hạn, bot báo | Từ nay tài khoản dùng gói Free; xem lại các gói bên dưới nhé. | Từ nay tài khoản dùng gói Miễn phí; xem lại các gói bên dưới nhé. | reminders/feat_reminders.py:37 |
| 3 | Môi giới gõ /help | Gói Free viết bài gửi khách bằng tiếng Việt và tiếng Anh; Premium thêm tiếng Hàn, Trung, Nga. | Gói Miễn phí soạn tin tiếng Việt và tiếng Anh; Premium thêm tiếng Trung, Hàn và Nga. | bot.py:434 |
| 4 | Môi giới hết lượt thử đăng tìm liên môi giới | Đã dùng hết 3 lượt thử đăng tìm liên môi giới. Nâng gói Pro để đăng tiếp nhé. | Đã dùng hết 3 lượt thử đăng tìm liên môi giới. Nâng gói Premium để đăng tiếp nhé. | db/xbroker.py:93 |
| 5 | Giá trong lời mời nâng cấp và bảng gói của bot | 149k/tháng | 149.000 ₫/tháng | db/gate.py:400; account/feat_premium.py:143 |
| 6 | Thẻ gói Premium trong mini app, giá | 149.000 đ | 149.000 ₫ | webapp/static/v3/pages-settings.js:869 |
| 7 | Thẻ gói Miễn phí trong mini app, giá | 0 đ · mãi mãi | 0 ₫ (bỏ chữ «mãi mãi») | webapp/static/v3/pages-settings.js:869 |
| 8 | Màn Giao dịch, ô tiền còn nợ | Phí sàn còn nợ | Phí giới thiệu còn nợ | webapp/static/v3/pages-deals.js:71-72 |
| 9 | Ô đó khi đang thử nghiệm, chữ lớn | đang ẩn | được miễn | webapp/static/v3/pages-deals.js:72 |
| 10 | Ô đó khi đang thử nghiệm, chữ nhỏ | đợt dùng thử chưa tính phí sàn | giai đoạn thử nghiệm miễn phí giới thiệu | webapp/static/v3/pages-deals.js:72 |
| 11 | Tên bước phí trong tiến trình một giao dịch | Phí sàn | Phí giới thiệu | webapp/static/v3/pages-deals.js:35 |
| 12 | Giao dịch đã trả phí | Đã nộp phí sàn, admin đã xác nhận | Đã trả phí giới thiệu, TrueNest đã xác nhận | webapp/static/v3/pages-deals.js:19 |
| 13 | Giao dịch trong đợt thử nghiệm | Phí sàn đang ẩn trong đợt dùng thử | Phí giới thiệu được miễn trong giai đoạn thử nghiệm | webapp/static/v3/pages-deals.js:21 |
| 14 | Giao dịch không phải trả gì | Không có phí sàn phải nộp | Không có phí giới thiệu phải trả | webapp/static/v3/pages-deals.js:23-24 |
| 15 | Giao dịch còn nợ phí | Chưa nộp phí sàn · gửi ảnh hóa đơn chuyển khoản cho bot | Chưa trả phí giới thiệu · gửi ảnh chứng từ chuyển khoản cho bot | webapp/static/v3/pages-deals.js:25 |
| 16 | Tiêu đề nhóm giao dịch còn nợ | Còn nợ phí sàn | Còn nợ phí giới thiệu | webapp/static/v3/pages-deals.js:75 |
| 17 | Tiêu đề nhóm đã trả | Đã trả phí sàn | Đã trả phí giới thiệu | webapp/static/v3/pages-deals.js:74 |
| 18 | Tiêu đề nhóm không còn nợ | Không còn nợ phí sàn | Không còn nợ phí giới thiệu | webapp/static/v3/pages-deals.js:74 |
| 19 | Bấm sửa một giao dịch đã trả phí (bot) | Giao dịch này đã trả phí sàn nên không sửa được. Cần chỉnh thì nhắn admin ạ. | Giao dịch này đã trả phí giới thiệu nên không sửa được. Cần chỉnh thì nhắn admin ạ. | broker_clients/feat_deals.py:136 |
| 20 | Bấm sửa/xoá giao dịch đã trả phí (mini app) | Giao dịch này đã trả phí sàn nên không sửa hoặc xóa được. Cần chỉnh thì nhắn admin ạ. | Giao dịch này đã trả phí giới thiệu nên không sửa hoặc xóa được. Cần chỉnh thì nhắn admin ạ. | webapp/static/v3/pages-deals.js:93 |
| 21 | Bấm nộp bill cho giao dịch không có phí | Deal này không có phí sàn phải nộp. | Giao dịch này không có phí giới thiệu phải trả. | webapp/server.py:1176, 1188 |
| 22 | Ghi giao dịch không thuộc diện thu phí | Khoản này không tính phí sàn. | Khoản này không tính phí giới thiệu. | db/deal_source.py:155 |
| 23 | Chi tiết một giao dịch và lúc sửa hoa hồng (bot) | Phí sàn: {số tiền} | Phí giới thiệu: {số tiền} | broker_clients/feat_deals.py:184, 247; listings/write_core.py:829 |
| 24 | Bot cảnh báo trước khi đổi giao dịch làm hết phải trả phí | Phí sàn {số tiền} sẽ không còn phải trả, admin sẽ được báo. | Phí giới thiệu {số tiền} sẽ không còn phải trả, admin sẽ được báo. | broker_clients/feat_deals.py:307-308 |
| 25 | Bot tóm tắt hoa hồng tháng | Phí sàn đã trả: {số} / còn nợ: {số} | Phí giới thiệu đã trả: {số} / còn nợ: {số} | broker_clients/feat_deals.py:848 |
| 26 | Bot vừa ghi xong giao dịch lúc thử nghiệm | Đã ghi nhận giao dịch. Giao dịch trong chế độ dùng thử được miễn phí sàn ạ. | Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, TrueNest miễn phí giới thiệu khách ạ. | account/feat_payment.py:113 |
| 27 | Như trên, khi đã có tổng hoa hồng | Đã ghi nhận giao dịch và tổng hoa hồng rồi ạ. Trong chế độ dùng thử, phí sàn đang được ẩn. | Đã ghi nhận giao dịch và tổng hoa hồng rồi ạ. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn. | account/feat_payment.py:115 |
| 28 | Ghi hoa hồng trong mini app lúc thử nghiệm | Đã ghi nhận hoa hồng. Trong chế độ dùng thử, phí sàn đang được ẩn. | Đã ghi nhận hoa hồng. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn. | webapp/static/v3/pages-forms-more.js:196 |
| 29 | Bot báo hết giai đoạn thử nghiệm | Chế độ dùng thử đã kết thúc, {anh/chị} nhé. {Anh/chị} đang dùng gói {gói}. Các giao dịch {anh/chị} ghi nhận trong thời gian dùng thử vẫn được miễn phí sàn; em không tính phí cho các giao dịch đó. | Giai đoạn thử nghiệm đã kết thúc, {anh/chị} nhé. {Anh/chị} đang dùng gói {gói}. Các giao dịch {anh/chị} ghi nhận trong giai đoạn thử nghiệm vẫn được miễn phí giới thiệu; em không tính phí cho các giao dịch đó. | account/feat_payment.py:105-107 |
| 30 | Câu chào đầu tiên khi môi giới bấm /start | Em là Daisy, trợ lý quản lý tin cho thuê. | Em là Daisy, trợ lý AI cho môi giới cho thuê tại Đà Nẵng. | bot.py:535 |
| 31 | /start, gạch đầu dòng 1 | Lưu tin nhanh (gửi text/ảnh là xong) | Chuẩn hóa nguồn nhà (chuyển tiếp tin và ảnh cho em) | bot.py:537 |
| 32 | /start, gạch đầu dòng 2 | Quản lý khách + nhắc follow-up | Đối chiếu khách thuê với căn, nhắc liên hệ lại | bot.py:538 |
| 33 | /start, gạch đầu dòng 3 | Kết nối với môi giới khác khi cần | Điều phối lịch xem và theo dõi giao dịch | bot.py:539 |
| 34 | /help, mục Khách | Em sẽ nhắc khi khách cần follow-up. | Em sẽ nhắc khi khách cần liên hệ lại. | bot.py:442 |
| 35 | /help, giải thích kho riêng | Kho tin của {anh/chị} là mọi căn đã lưu, xem ở Quản lý căn. | Nguồn nhà của {anh/chị} là mọi căn đã lưu, xem ở Quản lý căn. | bot.py:435 |
| 36 | Trang chính mini app của môi giới mới chưa có căn | Thêm căn đầu tiên để bắt đầu quản lý kho. | Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà. | webapp/static/v3/pages-hub.js:64 |
| 37 | Nút menu và tiêu đề mục kết nối môi giới | Liên kết broker | Liên môi giới | core/utils.py:76; core/hints.py:41; broker_clients/feat_match.py:552 |
| 38 | Giới thiệu mục đó lần đầu | Kết nối với broker khác để trao đổi tin. | Kết nối với môi giới khác để trao đổi nguồn nhà. | core/hints.py:42 |
| 39 | Tên tính năng khi bị từ chối vì gói | Match liên broker | Liên môi giới | db/gate.py:66 |
| 40 | Như trên, bài đăng ngôn ngữ khác | Viết bài tiếng Hàn/Trung/Nga | Soạn tin tiếng Trung, Hàn, Nga | db/gate.py:60 |
| 41 | Như trên, trang riêng | Trang kho riêng | Trang kho căn riêng | db/gate.py:67 |
| 42 | Bot báo số lượt thử còn lại | {Anh/chị} còn {n} lượt dùng thử Match liên broker. | {Anh/chị} còn {n} lượt thử liên môi giới. | broker_clients/feat_match.py:799 |
| 43 | Hết lượt thử trả lời yêu cầu | Đã dùng hết 3 lượt thử Match liên môi giới. Nâng gói Premium để trả lời tiếp nhé. | Đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé. | db/match.py:1207; webapp/api.py:1921, 1926 |
| 44 | Công tắc nhắc trong Cài đặt | Nhắc khi sắp hết lượt thử ghép liên môi giới, và khi gói Premium hết hạn | Nhắc khi sắp hết lượt thử liên môi giới, và khi gói Premium hết hạn | webapp/static/v3/pages-settings.js:724 |
| 45 | Dòng lượt thử ở màn Nâng cấp | Liên kết môi giới: trả lời yêu cầu không giới hạn | Liên môi giới: trả lời yêu cầu không giới hạn | webapp/static/v3/pages-settings.js:862 |
| 46 | Bot báo đã giữ được chỗ trả lời yêu cầu | {Anh/chị} đã giữ slot! Em mở web app để chọn tin nhé. | {Anh/chị} đã giữ chỗ! Em mở mini app để chọn căn nhé. | broker_clients/feat_match.py:664 |
| 47 | Hướng dẫn cách tự tìm căn của môi giới khác | Dùng Match liên broker trong web app để tìm tin từ broker khác | Dùng Liên môi giới trong mini app để tìm căn từ môi giới khác | broker_clients/feat_match.py:1632-1633 |
| 48 | Danh sách lọc trạng thái căn | Đang trống | Còn trống | core/utils.py:156 |
| 49 | Vành trạng thái trên Dashboard | Đang chốt | Đang giao dịch | webapp/static/v3/pages-hub.js:179 |
| 50 | Vành trạng thái trên Dashboard | Đã thuê | Đã cho thuê | webapp/static/v3/pages-hub.js:180 |
| 51 | Nguồn khách trên thẻ khách | Đặt lịch qua trang chia sẻ · {căn} | Đặt lịch qua trang giới thiệu căn · {căn} | webapp/static/v3/pages-clients.js:17 |
| 52 | Như trên, không rõ căn | Đặt lịch qua trang chia sẻ | Đặt lịch qua trang giới thiệu căn | webapp/static/v3/pages-clients.js:17 |
| 53 | Sửa hồ sơ, dòng giải thích | Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách. | Tên, số điện thoại và Zalo hiện trên trang giới thiệu căn gửi khách. | webapp/static/v3/pages-forms-more.js:230 |
| 54 | Màn Liên hệ, chưa sửa gì | Nút Gọi luôn hiển thị nếu hồ sơ có số điện thoại. Các kênh đã tắt sẽ không hiển thị trên trang chia sẻ. | Nút Gọi luôn hiển thị nếu hồ sơ có số điện thoại. Các kênh đã tắt sẽ không hiển thị trên trang giới thiệu căn. | webapp/static/v3/pages-settings.js:183 |
| 55 | Màn Liên hệ, có thay đổi chưa lưu | Có thay đổi chưa lưu. Bấm «Lưu thay đổi» để áp dụng cho trang chia sẻ. | Có thay đổi chưa lưu. Bấm «Lưu thay đổi» để áp dụng cho trang giới thiệu căn. | webapp/static/v3/pages-settings.js:184 |
| 56 | Công tắc của từng kênh liên hệ | Hiện trên trang chia sẻ | Hiện trên trang giới thiệu căn | webapp/static/v3/pages-settings.js:220 |
| 57 | Chỗ tải mã QR Zalo | Khách có thể quét mã QR khi bấm nút Zalo trên trang chia sẻ. | Khách có thể quét mã QR khi bấm nút Zalo trên trang giới thiệu căn. | webapp/static/v3/pages-settings.js:232 |
| 58 | Đầu màn Liên hệ | Chọn các kênh liên hệ hiển thị trên trang chia sẻ. Nút Gọi sử dụng số điện thoại trong hồ sơ. | Chọn các kênh liên hệ hiển thị trên trang giới thiệu căn. Nút Gọi sử dụng số điện thoại trong hồ sơ. | webapp/static/v3/pages-settings.js:243 |
| 59 | Vừa lưu kênh liên hệ | Thay đổi sẽ hiển thị khi khách mở lại trang chia sẻ. | Thay đổi sẽ hiển thị khi khách mở lại trang giới thiệu căn. | webapp/static/v3/pages-settings.js:352 |
| 60 | Công tắc thông báo | Khi khách đặt lịch qua trang chia sẻ | Khi khách đặt lịch qua trang giới thiệu căn | webapp/static/v3/pages-settings.js:720 |
| 61 | Tiêu đề khối ở màn Căn đã gửi | Khách đặt xem qua trang chia sẻ | Khách đặt xem qua trang giới thiệu căn | webapp/static/v3/pages-shares.js:34 |
| 62 | Khối đó khi chưa có ai đặt | Chưa có khách đặt xem. Khi khách đặt lịch từ trang chia sẻ, họ hiện ở đây. | Chưa có khách đặt xem. Khi khách đặt lịch từ trang giới thiệu căn, họ hiện ở đây. | webapp/static/v3/pages-shares.js:40 |
| 63 | Hỏi lại khi huỷ một trang đã gửi | Hủy trang chia sẻ này? Khách mở liên kết sẽ không xem được nữa. | Hủy trang giới thiệu căn này? Khách mở liên kết sẽ không xem được nữa. | webapp/static/v3/pages-shares.js:87 |
| 64 | Vừa huỷ xong | Đã hủy trang chia sẻ | Đã hủy trang giới thiệu căn | webapp/static/v3/pages-shares.js:92 |
| 65 | Mở một trang đã gửi nhưng không còn | Không tìm thấy trang chia sẻ | Không tìm thấy trang giới thiệu căn | webapp/static/v3/pages-shares.js:180 |
| 66 | Đầu trang giới thiệu căn khách mở ra | Thuê nhà Đà Nẵng tin cậy | Kết nối môi giới và người thuê tại Đà Nẵng | webapp/share_text.py:18 |
| 67 | Chân trang đó | Nền tảng thuê nhà tin cậy tại Đà Nẵng | Kết nối môi giới và người thuê tại Đà Nẵng | webapp/share_text.py:34 |
| 68 | Trang giới thiệu cũ trên tên miền app, tiêu đề | Giải pháp toàn diện cho thuê bất động sản | Kết nối môi giới và người thuê | webapp/landing_public.py:17 |
| 69 | Trang cũ đó, dòng mô tả | Từ đăng tin đến chốt deal, cho môi giới và người tìm thuê ở Đà Nẵng. Daisy giúp môi giới quản lý tin và khớp khách, Ember giúp người thuê nhận đúng căn. | Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản. | webapp/landing_public.py:18 |

## B. Xưng hô (mini app bỏ «bạn»)

| # | Chỗ xuất hiện | Câu hiện tại | Câu đề xuất | Tệp:dòng |
|---|---|---|---|---|
| 70 | Trang chính, dòng gợi ý gửi căn | Bot gợi ý, bạn chọn rồi gửi | Bot gợi ý, chọn rồi gửi | webapp/static/v3/pages-hub.js:147 |
| 71 | Kênh Zalo/WhatsApp chưa liên kết | Chưa liên kết. Tin bạn chuyển tiếp trên {ứng dụng} chưa về được bot. | Chưa liên kết. Tin chuyển tiếp trên {ứng dụng} chưa về được bot. | webapp/static/v3/pages-settings.js:130 |
| 72 | Bước cuối khi liên kết | Nhận tin «Đã liên kết» là xong: tin bạn chuyển tiếp trên {ứng dụng} sẽ tự về bot Telegram này. | Nhận tin «Đã liên kết» là xong: tin chuyển tiếp trên {ứng dụng} sẽ tự về bot Telegram này. | webapp/static/v3/pages-settings.js:137 |
| 73 | Ô hiện mã liên kết | Mã liên kết của bạn | Mã liên kết | webapp/static/v3/pages-settings.js:138 |
| 74 | Đầu màn liên kết Zalo/WhatsApp | Liên kết một lần, từ đó bài bạn chuyển tiếp trên Zalo hoặc WhatsApp tự về bot để đăng căn. | Liên kết một lần, từ đó bài chuyển tiếp trên Zalo hoặc WhatsApp tự về bot để đăng căn. | webapp/static/v3/pages-settings.js:381 |
| 75 | Bấm sao chép liên kết mà máy không cho | Không sao chép được, bạn chép tay giúp em nhé. | Không sao chép được, anh/chị chép tay giúp em nhé. | webapp/static/v3/pages-settings.js:406, 813 |
| 76 | Bấm sao chép mã mà máy không cho | Không chép được mã, bạn nhớ mã {mã} rồi dán vào Zalo nhé. | Không chép được mã, anh/chị nhớ mã {mã} rồi dán vào Zalo nhé. | webapp/static/v3/pages-settings.js:418 |
| 77 | Hỏi lại khi huỷ liên kết | Hủy liên kết {kênh}? Tin bạn chuyển tiếp trên {ứng dụng} sẽ không về bot nữa. Muốn liên kết lại thì lấy mã mới. | Hủy liên kết {kênh}? Tin chuyển tiếp trên {ứng dụng} sẽ không về bot nữa. Muốn liên kết lại thì lấy mã mới. | webapp/static/v3/pages-settings.js:447 |
| 78 | Màn mặc định tải lỗi | Kiểm tra mạng rồi thử lại. Mặc định đã lưu của bạn chưa mất. | Kiểm tra mạng rồi thử lại. Mặc định đã lưu chưa mất. | webapp/static/v3/pages-settings.js:666 |
| 79 | Đầu màn Nâng cấp gói | Bạn đang dùng {gói} · đến {ngày} | Gói đang dùng: {gói} · đến {ngày} | webapp/static/v3/pages-settings.js:903 |

## C. Câu hứa sai hoặc thiếu so với hành vi thật

| # | Chỗ xuất hiện | Câu hiện tại | Câu đề xuất | Tệp:dòng |
|---|---|---|---|---|
| 80 | Thẻ gói Miễn phí (bot và mini app) | Không giới hạn số tin · Quản lý tin/khách cơ bản · Chọn tin thủ công cho khách · Viết bài Việt + Anh | Không giới hạn tổng số tin quản lý · Quản lý nguồn nhà và khách hàng · Gợi ý căn hợp với từng khách · Gửi tin qua Zalo và WhatsApp · Soạn tin tiếng Việt và tiếng Anh · Tối đa 10 tin mới mỗi giờ | db/brokers.py:547 |
| 81 | Thẻ gói Premium (bot và mini app) | Chuyển tin từ Zalo/WhatsApp về bot · Được báo khách mới trước (vài giây) · Thông báo căn mới khớp khách · Tìm kiếm bằng ngôn ngữ tự nhiên · Viết bài 5 ngôn ngữ · Đăng yêu cầu liên môi giới · Tạo mẫu tin nhắn riêng | Toàn bộ tính năng gói Miễn phí · Được báo khách mới trước (vài giây) · Cảnh báo ngay khi có nguồn nhà mới phù hợp · Tìm kiếm bằng ngôn ngữ tự nhiên · Hỗ trợ thêm tiếng Trung, Hàn và Nga · Liên môi giới không giới hạn · Mẫu tin nhắn có sẵn và tự soạn · Trang kho căn riêng mang tên môi giới · Tối đa 30 tin mới mỗi giờ | db/brokers.py:548 |
| 82 | Dưới hai thẻ gói | (chưa có câu) | Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán. | webapp/static/v3/pages-settings.js:916; account/feat_premium.py:147 |
| 83 | Môi giới mở mục Premium lần đầu | Mở khóa: tìm kiếm nâng cao bằng ngôn ngữ tự nhiên, bài đăng đa ngôn ngữ (Hàn/Trung/Nga), gợi ý tự động. | Thêm: cảnh báo khi có nguồn nhà mới phù hợp, tìm kiếm bằng ngôn ngữ tự nhiên, soạn tin tiếng Trung, Hàn và Nga. | core/hints.py:52-53 |
| 84 | Khách thuê mở bot khách lần đầu | Xin chào! Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới {bạn} chọn. | Xin chào! TrueNest miễn phí cho người đi thuê. Số điện thoại của {bạn} chỉ được chia sẻ sau khi môi giới xác nhận giờ xem. | renter/renter_text.py:137 |
| 85 | Ô số điện thoại khi khách đặt lịch trên trang giới thiệu căn | (chưa có câu) | Số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc hiển thị ngay nếu bạn đã là khách của môi giới đó). | webapp/share_text.py:25 |
| 86 | Khách vừa gửi yêu cầu đặt lịch | Đã gửi! Môi giới sẽ liên hệ lại sớm. | Đã gửi! Môi giới sẽ xác nhận giờ xem. | webapp/share_text.py:30, 52 |
| 87 | Landing, trang môi giới, bước «Đối chiếu khách hàng và nguồn nhà», cuối đoạn | …hệ thống tự động rà soát danh sách khách đang tìm để không bỏ lỡ cơ hội kết nối. | …hệ thống tự động rà soát danh sách khách đang tìm để không bỏ lỡ cơ hội kết nối (thông báo tự động thuộc gói Premium). | ui/mock-landing-2026-11-29/v8/web/index.html |
| 88 | Landing, trang môi giới, bước «Điều phối và xác nhận lịch xem» (chỉ sửa nếu đúng là khách không dùng Telegram không được nhắc; **chưa xác minh**) | tự động nhắc lịch cho các bên | tự động nhắc lịch cho bạn và khách dùng Ember | ui/mock-landing-2026-11-29/v8/web/index.html |
