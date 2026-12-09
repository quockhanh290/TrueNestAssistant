# Lượt 2 — Hỗ trợ (support, support-new, support-sent)

**Số câu cần duyệt: 30. Dòng dữ liệu bỏ qua: 0.**

| # | Chỗ hiện | Tiếng Việt | English | Nguồn |
|---|---|---|---|---|
| 1 | Hỗ trợ, tiêu đề màn | Yêu cầu hỗ trợ | Support requests | app |
| 2 | Hỗ trợ, đầu mục danh sách | Yêu cầu hỗ trợ của tôi | My support requests | app |
| 3 | Hỗ trợ, trạng thái rỗng, tiêu đề | __ADDRESS__ chưa gửi yêu cầu nào | No requests yet | app |
| 4 | Hỗ trợ, trạng thái rỗng, mô tả | Cần hỏi hay gặp lỗi thì bấm Tạo yêu cầu mới, hoặc gõ /hotro trong chat bot. | Have a question or run into a problem? Tap New request, or type /hotro in the bot chat. | app |
| 5 | Hỗ trợ, nút | Tạo yêu cầu mới | New request | app |
| 6 | Tạo yêu cầu, tiêu đề màn | Tạo yêu cầu hỗ trợ | New support request | app |
| 7 | Tạo yêu cầu, câu hỏi đầu | __ADDRESS__ cần hỗ trợ về việc gì? | What do you need help with? | app |
| 8 | Tạo yêu cầu, danh mục 1 | Đăng căn và ảnh | Posting listings and photos | máy chủ (db/support.py) |
| 9 | Tạo yêu cầu, danh mục 2 | Khách và căn phù hợp | Clients and matching listings | máy chủ |
| 10 | Danh mục 2, mô tả | Báo căn không hợp, bỏ sót căn hợp | Report a bad match or a missed match | máy chủ |
| 11 | Danh mục 3 | Lịch xem và nhắc | Viewings and reminders | máy chủ |
| 12 | Danh mục 3, mô tả | Sai giờ, nhắc sai, không nhắc | Wrong time, wrong reminder, no reminder | máy chủ |
| 13 | Danh mục 4, mô tả (tên «Gửi căn cho khách» đã có khoá) | Link căn, trang môi giới cá nhân | Listing links, personal agent page | máy chủ |
| 14 | Danh mục 5 | Tìm căn với môi giới khác | Finding listings with other agents | máy chủ |
| 15 | Danh mục 5, mô tả | Đăng tìm, báo căn, xin coi căn | Post a search, report a listing, ask to view a listing | máy chủ |
| 16 | Danh mục 6 | Gói, phí và thanh toán | Plans, fees and payment | máy chủ |
| 17 | Danh mục 6, mô tả | Premium, phí giao dịch, hoá đơn | Premium, transaction fees, invoices | máy chủ |
| 18 | Danh mục 7 | Tài khoản bị khoá | Account locked | máy chủ |
| 19 | Danh mục 7, mô tả | Bị khoá hoặc tạm khoá, xin mở lại | Locked or suspended, ask to reopen | máy chủ |
| 20 | Danh mục 8 | Bot Daisy trả lời sai hoặc im lặng | Daisy bot gives wrong answers or stays silent | máy chủ |
| 21 | Danh mục 8, mô tả | Bot không trả lời, trả lời chậm, hiểu sai | Bot doesn't reply, replies slowly or misunderstands | máy chủ |
| 22 | Danh mục 9 | Cầu Zalo / WhatsApp | Zalo / WhatsApp bridge | máy chủ |
| 23 | Danh mục 9, mô tả | Liên kết, bài không về bot | Linking, posts not reaching the bot | máy chủ |
| 24 | Danh mục 10 | Mini app hiển thị sai | Mini app displays something wrong | máy chủ |
| 25 | Danh mục 10, mô tả | Sai số, sai chữ, màn trống, nút không bấm được | Wrong numbers, wrong text, blank screen, button doesn't work | máy chủ |
| 26 | Danh mục 11 | Câu hỏi hoặc góp ý khác | Other questions or feedback | máy chủ |
| 27 | Danh mục 11, mô tả | Không thuộc các mục trên | Doesn't fit the options above | máy chủ |
| 28 | Đã gửi, tiêu đề | Đã gửi yêu cầu #{số} | Request #{n} sent | app (đang nối chuỗi) |
| 29 | Đã gửi, mô tả | TrueNest sẽ trả lời qua bot và tại đây. | TrueNest will reply through the bot and here. | app |
| 30 | Đã gửi, nút | Xem yêu cầu | View request | app |

## Dòng dữ liệu bỏ qua
Không có dòng dữ liệu. Chú ý: mô tả của danh mục «Đăng căn và ảnh» và tên «Gửi căn cho khách» không nằm trong danh sách thiếu, nên đã có khoá hoặc chưa hiện trong ảnh; nếu mô tả «Bot đọc sai giá, địa chỉ; mất ảnh, ghép nhầm căn» chưa có khoá thì cần thêm (chưa kiểm).

## Cần chủ dự án quyết
1. Tên «Bot Daisy» (hàng 20): giữ «Daisy bot» hay đổi «TrueNest bot»? Ghi chú cũ nói Daisy chỉ là tên bot của TrueNest. Đề xuất giữ «Daisy bot» vì đó là tên môi giới thấy trong Telegram.
2. «Yêu cầu» dịch «request» (không dùng «ticket»), đề xuất giữ «request» cho thống nhất với «Request #{n}».
3. Danh mục hỗ trợ nằm ở máy chủ chỉ có chữ Việt; cần thêm trường tiếng Anh khi code (giống quyền lợi gói). Không phải quyết nội dung.
