# Câu chữ chờ Khanh duyệt, đợt 2 (05/12/2026)

Nhánh `claude/vicopy-0512` (1198a8e3). Chưa sửa code cho các câu dưới đây, trừ phần B: các câu đó ĐÃ nằm trong nhánh, chờ duyệt (không duyệt thì bỏ khỏi nhánh).
`{…}` là chỗ máy tự điền. Dòng tệp đo ở 1198a8e3.

## A. Tên mới cho trang riêng của môi giới: «trang Môi giới cá nhân»

| # | Tình huống | Câu cũ | Câu mới đề xuất | Tệp:dòng |
|---|---|---|---|---|
| 1 | Môi giới mở Cài đặt, thấy dòng vào trang của mình; tiêu đề màn đó | Trang kho của tôi / My listings page | Trang Môi giới cá nhân của tôi / My personal agent page | webapp/broker_page_copy.py:72; pages-settings.js:63; pages-broker-page.js:34,106,107; khoá dịch broker_text.py:120, i18n-en.js:61 |
| 2 | Môi giới ẩn vài căn, app báo chỗ bật lại | Đã ẩn {n} căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang kho của tôi › Căn ẩn khỏi trang. | Đã ẩn {n} căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang Môi giới cá nhân của tôi › Căn ẩn khỏi trang. (EN: …Settings › My personal agent page › Hidden homes.) | pages-listings.js:289; broker_text.py:97-98; i18n-en.js:87 |
| 3 | Môi giới bấm chia sẻ, link đã chép | Đã chép link trang kho. | Đã chép link trang Môi giới cá nhân. (EN giữ «Page link copied.») | broker_page_copy.py:108; pages-broker-page.js:141 |
| 4 | Môi giới gói Miễn phí mở mục này, bị khoá | Trang kho riêng có ở gói Premium. Khách xem được mọi căn của {you} qua một link. | Trang Môi giới cá nhân có ở gói Premium. Khách xem được mọi căn của {you} qua một link. (EN: Your personal agent page comes with Premium. Clients see all your homes from one link.) | broker_page_copy.py:114 |
| 5 | Premium hết hạn, trang bị ẩn | Trang kho đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}. | Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}. | broker_page_copy.py:116 |
| 6 | Môi giới xác minh số xong | Đã xác minh số. Trang kho của {you} hiện dấu «Đã xác minh». | Đã xác minh số. Trang Môi giới cá nhân của {you} hiện dấu «Đã xác minh». | broker_page_copy.py:133 |
| 7 | Tên tính năng khi bị từ chối vì gói («🔒 … là tính năng Premium») (thay câu 41 và N8) | Trang kho căn riêng / Your own listings page | Trang Môi giới cá nhân / Personal agent page | db/gate.py:67; broker_page_copy.py:137 |
| 8 | Màn «Căn ẩn khỏi trang», dòng giải thích | Căn ẩn không hiện trên trang kho. Vẫn thấy trong Quản lý căn. | Căn ẩn không hiện trên trang Môi giới cá nhân. Vẫn thấy trong Quản lý căn. | broker_page_copy.py:148 |
| 9 | Chữ chèn vào câu lỗi khi màn cài đặt trang không tải được | trang kho | trang Môi giới cá nhân | pages-broker-page.js:110 |
| 10 | Landing, thẻ chọn tính năng: tiêu đề | Trang kho căn riêng mang tên bạn / Your own home list page | Trang Môi giới cá nhân mang tên bạn / Your own personal agent page | web/index.html; build_v8.py:529-530 và các bản html dựng |
| 11 | Landing, bảng gói Premium, gạch đầu dòng | Trang kho căn riêng mang tên bạn / Your own public home list page | Trang Môi giới cá nhân mang tên bạn / Your own public personal agent page | web/index.html; landing_extra.py:119 |
| 12 | Trang Điều khoản, liệt kê gói Premium | trang kho căn riêng mang tên môi giới / your own public home list page | trang Môi giới cá nhân mang tên môi giới / your own public personal agent page | web/TrueNest-dieu-khoan.html; build_legal.py:119-120 |
| 13 | Trang Hỏi đáp, câu về giới hạn gói | …liên môi giới không giới hạn và trang kho căn riêng thuộc gói Premium. / …your own public home list page are on Premium. | …liên môi giới không giới hạn và trang Môi giới cá nhân thuộc gói Premium. / …your own public personal agent page are on Premium. | web/TrueNest-hoi-dap.html; build_legal.py:318-319 |
| 14 | Trang Hỏi đáp, câu về giá Premium | trang kho căn riêng mang tên bạn và giới hạn 30 căn mới mỗi giờ / your own public home list page | trang Môi giới cá nhân mang tên bạn và giới hạn 30 căn mới mỗi giờ / your own public personal agent page | web/TrueNest-hoi-dap.html; build_legal.py:321-322 |
| 15 | Thẻ gói Premium trong bot và app (câu 81, đang hoãn): đúng một gạch trong câu đã duyệt đổi theo | Trang kho căn riêng mang tên môi giới | Trang Môi giới cá nhân mang tên môi giới | db/brokers.py:548 (sửa khi câu 81 được giao) |

Không đổi: «kho công khai» /kho (trang chung của TrueNest) và «kho căn» nghĩa là nguồn nhà của môi giới.
Chưa kiểm: tên dài hơn có bị cắt ở tiêu đề màn 390px hay không (dòng 1).

## B. Câu đã sửa ngoài bảng, đang nằm trong nhánh

| # | Tình huống | Câu cũ | Câu mới | Tệp:dòng |
|---|---|---|---|---|
| 16 (N1) | Môi giới mở một trang đã gửi khách: tiêu đề màn, và tên thay thế khi trang không có tên | Trang chia sẻ | Trang giới thiệu căn | webapp/static/v3/pages-shares.js:21,81,83,148 |
| 17 (N2) | Nhãn máy đọc màn hình của hàng lọc ở màn Căn đã gửi | Lọc trang chia sẻ | Lọc trang giới thiệu căn | pages-shares.js:59 |
| 18 (N3) | Chữ chèn vào câu lỗi khi không tải được một trang đã gửi | trang chia sẻ | trang giới thiệu căn | pages-shares.js:179 |
| 19 (N4) | Lịch xem chờ chốt: nhãn cho biết khách đến từ đâu | Trang chia sẻ | Trang giới thiệu căn | webapp/api_clients_deals.py:742 |
| 20 (N5) | Danh sách lệnh của bot, dòng /shares | Xem 5 trang chia sẻ căn gần nhất đã gửi khách. | Xem 5 trang giới thiệu căn gần nhất đã gửi khách. | account/help_commands.py:32 |
| 21 (N6) | Gõ /shares khi chưa gửi trang nào | Chưa có trang chia sẻ nào. | Chưa có trang giới thiệu căn nào. | broker_clients/feat_shares.py:18 |
| 22 (N7) | Trang chính mini app, tên gói đang dùng | Free | Miễn phí | webapp/static/v3/pages-hub.js:8 |
| 23 (N9) | Trang Điều khoản, liệt kê gói Miễn phí | trang chia sẻ căn gửi khách theo ngôn ngữ của khách | trang giới thiệu căn gửi khách theo ngôn ngữ của khách | web/TrueNest-dieu-khoan.html:225; build_legal.py:117 |

## C. Chỗ còn sót

| # | Tình huống | Câu cũ | Câu mới đề xuất | Tệp:dòng |
|---|---|---|---|---|
| 24 | Hết chỗ nhận một yêu cầu trong nhóm, nút dưới tin bot | 🔗 Mở match liên broker | 🔗 Mở Liên môi giới | broker_clients/feat_match.py:1625 |
| 25 | Tên tính năng trong tin báo sắp hết lượt thử | Match liên broker | Liên môi giới | reminders/feat_notify.py:146 |
| 26 | Ghi hoa hồng xong, còn phải trả phí | Khoản này đang chờ trả phí sàn. Chuyển khoản theo hướng dẫn rồi gửi ảnh biên lai cho bot. | Khoản này đang chờ trả phí giới thiệu. Chuyển khoản theo hướng dẫn rồi gửi ảnh chứng từ cho bot. | webapp/static/v3/pages-forms-more.js:197 |
| 27 | Cùng màn, dòng số tiền | Phí sàn cần chuyển | Phí giới thiệu cần chuyển | pages-forms-more.js:200 |
| 28 | Nút đăng ký trong bot | 💎 Đăng ký Premium (149k) | 💎 Đăng ký Premium (149.000 ₫) | account/feat_premium.py:158 |
| 29 | Trang Điều khoản, mục thời gian lưu | Đặt lịch qua trang căn: xoá 90 ngày sau khi link hết hạn. | Đặt lịch qua trang giới thiệu căn: xoá 90 ngày sau khi link hết hạn. | web/TrueNest-dieu-khoan.html:225; build_legal.py:245 |
| 30 | Chỉ quản trị thấy: hỏi lại khi tắt thử nghiệm (bot và app) | Tắt chế độ dùng thử? Các giao dịch đã ghi vẫn được miễn phí sàn. | Kết thúc giai đoạn thử nghiệm? Các giao dịch đã ghi vẫn được miễn phí giới thiệu. | feat_premium.py:88; pages-admin3.js:363 |
| 31 | Chỉ quản trị: chưa có báo tin sai | 📭 Chưa có báo cáo nào từ trang chia sẻ. | 📭 Chưa có báo cáo nào từ trang giới thiệu căn. | account/feat_metrics.py:208; db/ops_stats.py:95 |
| 32 | Chỉ quản trị: tên một ô cài đặt | Trần chi phí AI dịch trang chia sẻ theo ngày Việt Nam. | Trần chi phí AI dịch trang giới thiệu căn theo ngày Việt Nam. | db/settings.py:182 |
| 33 | Khung xem thử trang gửi khách trên trang giới thiệu cũ | Thuê nhà Đà Nẵng tin cậy | Kết nối môi giới và người thuê tại Đà Nẵng | webapp/static/landing/demo.js:200 |
| 34 | Khách xem trang giới thiệu căn bằng tiếng Anh: đầu và chân trang | Trusted Da Nang rentals · Trusted rental platform in Da Nang | Connecting agents and renters in Da Nang | webapp/share_text.py (bảng "en") |
| 35 | Cùng trang, tiếng Anh, vừa gửi đặt lịch | ✅ Sent! The agent will contact you soon. | ✅ Sent! The agent will confirm a viewing time. | share_text.py (bảng "en", hai khoá) |
| 36 | Trang giới thiệu cũ trên tên miền app, bản tiếng Anh | TrueNest · The end-to-end solution for rental agents and renters · From listing to closing the deal… | TrueNest · Connecting agents and renters · Connecting agents and renters. Making renting and letting simpler. | webapp/landing_public.py:19-20 |

## Không đề xuất đổi / chưa làm
- `db/share.py:42` «Đặt từ trang chia sẻ»: chuỗi dữ liệu đã lưu, `db/viewings.py:406` dò theo.
- Mini app v2 cũ còn chữ cũ; sẽ bỏ khi chuyển hẳn v3.
- Bản Hàn, Trung, Nga của câu 66, 67, 86 và lời chào khách (câu 84) ở các tiếng khác: vẫn câu cũ, chưa soạn đề xuất.
- Câu 80, 81, 85 vẫn hoãn.
