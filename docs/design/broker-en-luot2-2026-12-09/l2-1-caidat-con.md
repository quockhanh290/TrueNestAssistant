# Lượt 2 — Cài đặt con (settings-*)

**Số câu cần duyệt: 42. Dòng dữ liệu bỏ qua: 26.** (10 dòng bài đăng mẫu, 16 dòng tên căn/quận ở «Căn ẩn khỏi trang»).
Ghi chú: các dòng «Cọc 1/2/3 tháng» và «Thuê tối thiểu 1/3/6/12 tháng» gộp thành một khuôn mỗi loại nên số câu ít hơn số dòng gốc.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn |
|---|---|---|---|---|
| 1 | Mặc định đăng căn | Không đặt (hỏi từng căn) | Not set (ask for each listing) | app |
| 2 | Mặc định đăng căn, mục Cọc | Không cọc | No deposit | máy chủ (db/listing_defaults.py) |
| 3 | Mặc định đăng căn, mục Cọc | Cọc {n} tháng (n = 1, 2, 3) | {n}-month deposit | máy chủ (db/listing_defaults.py) |
| 4 | Mặc định đăng căn, mục Thuê tối thiểu | Thuê tối thiểu {n} tháng (n = 1, 3, 6, 12) | {n}-month minimum lease | máy chủ (db/listing_defaults.py) |
| 5 | Mặc định đăng căn, nút đáy | Lưu mặc định | Save defaults | app |
| 6 | Bài đăng, đầu mục | Ngôn ngữ bài đăng | Post language | app |
| 7 | Bài đăng, ô chọn ngôn ngữ | Tiếng Việt | Tiếng Việt (xem mục quyết 1) | app |
| 8 | Bài đăng | Chữ ký cuối bài | Post signature | app |
| 9 | Bài đăng, ô chữ ký | Tối đa 200 ký tự, 3 dòng. | Up to 200 characters, 3 lines. | app |
| 10 | Bài đăng, công tắc | Thêm số điện thoại | Add phone number | app |
| 11 | Bài đăng, dưới công tắc | Hiện ở cuối bài đăng | Shown at the end of the post | app |
| 12 | Bài đăng, công tắc | Tự thêm hashtag khu vực | Add area hashtags | app |
| 13 | Bài đăng, dưới công tắc | Ví dụ #chothue #danang #sontra | Example: #chothue #danang #sontra | app |
| 14 | Bài đăng, mức địa chỉ | Chỉ quận | District only | app |
| 15 | Bài đăng, mức địa chỉ | Quận + phường | District + ward | app |
| 16 | Bài đăng, mức địa chỉ | Thêm tên đường | Add street name | app |
| 17 | Bài đăng, đầu mục | Hiển thị | Display | app |
| 18 | Bài đăng, dòng chọn | Cọc và thuê tối thiểu | Deposit and minimum lease | app |
| 19 | Bài đăng, dòng chọn | Chi phí | Costs | app |
| 20 | Bài đăng, dưới cùng | Đổi xong bấm Lưu cài đặt. Bài đăng mới dùng cài đặt đã lưu. | Tap Save settings when you're done. New posts use your saved settings. | app |
| 21 | Bài đăng, khung xem thử | Xem thử bài đăng | Post preview | app |
| 22 | Bài đăng, khung xem thử, thẻ ngôn ngữ | tiếng Việt | Vietnamese | app (bảng LANG_NAME) |
| 23 | Bài đăng, khung xem thử, dòng nguồn | Căn: {tên căn} | Listing: {name} | app (đang nối chuỗi, cần đổi thành khe) |
| 24 | Bài đăng, nút đáy | Lưu cài đặt | Save settings | app |
| 25 | Liên hệ, ô chữ mờ (Zalo) | 0905 123 456 hoặc zalo.me/... | 0905 123 456 or zalo.me/... | app |
| 26 | Liên hệ, mô tả đầu trang | Chọn các kênh liên hệ hiển thị trên trang giới thiệu căn. Nút Gọi sử dụng số điện thoại trong hồ sơ. | Choose which contact channels appear on your listing pages. The Call button uses the phone number in your profile. | app |
| 27 | Liên hệ, đầu mục | Xem trước thông tin liên hệ | Contact preview | app |
| 28 | Liên hệ, Telegram | Lấy từ tên người dùng Telegram | Taken from your Telegram username | app |
| 29 | Liên hệ, Telegram | Tên người dùng Telegram | Telegram username | app |
| 30 | Liên hệ, dưới công tắc | Hiện trên trang giới thiệu căn | Shown on the listing page | app |
| 31 | Liên hệ, Zalo | Số điện thoại hoặc liên kết Zalo | Phone number or Zalo link | app |
| 32 | Liên hệ, Zalo | Mã QR Zalo | Zalo QR code | app |
| 33 | Liên hệ, Zalo, nút | Tải ảnh lên | Upload image | app |
| 34 | Liên hệ, Zalo, ghi chú | Định dạng PNG, JPG hoặc WebP, tối đa 2 MB. Khách có thể quét mã QR khi bấm nút Zalo trên trang giới thiệu căn. | PNG, JPG or WebP, up to 2 MB. Clients can scan the QR code when they tap the Zalo button on the listing page. | app |
| 35 | Liên hệ, WhatsApp | Số điện thoại WhatsApp | WhatsApp number | app |
| 36 | Liên hệ, dải báo | Có thay đổi chưa lưu. Bấm «Lưu thay đổi» để áp dụng cho trang giới thiệu căn. | You have unsaved changes. Tap “Save changes” to apply them to your listing pages. | app (khoá «Lưu thay đổi» = Save changes đã có) |
| 37 | Liên kết Zalo/WhatsApp, mô tả | Liên kết một lần, từ đó bài chuyển tiếp trên Zalo hoặc WhatsApp tự về bot để đăng căn. | Link once, and posts you forward on Zalo or WhatsApp go straight to the bot to be listed. | app |
| 38 | Liên kết, trạng thái | Chưa liên kết | Not linked | app |
| 39 | Liên kết, dòng giải thích | Chưa liên kết. Tin chuyển tiếp trên {app} chưa về được bot. ({app} = Zalo hoặc WhatsApp) | Not linked. Messages forwarded on {app} can't reach the bot yet. | app (đang nối chuỗi `b.app`, cần đổi thành khe) |
| 40 | Liên kết, nút | Lấy mã liên kết | Get link code | app |
| 41 | Liên kết, trạng thái WhatsApp | Chưa bật | Not enabled | app |
| 42 | Liên kết, WhatsApp chưa bật | Bot này chưa bật cầu WhatsApp nên chưa liên kết được. Khi bật, mục này sẽ cho lấy mã. | This bot doesn't have the WhatsApp bridge enabled yet, so linking isn't available. Once it's enabled, you'll be able to get a code here. | app |


## Dòng dữ liệu bỏ qua
- Bài đăng mẫu 10 dòng (🏠 💰 📍 🛏️ 🌅 ✨ ⭐ 💡 📋 📞): nội dung bài do máy chủ viết theo ngôn ngữ bài đăng đã chọn, không phải chữ giao diện. Chọn tiếng Anh thì ra bài tiếng Anh.
- 16 dòng ở «Căn ẩn khỏi trang công khai»: tên căn, tên tòa, tên quận/đường là dữ liệu. Phần «beds» đã là tiếng Anh sẵn.

## Cần chủ dự án quyết
1. Ô chọn ngôn ngữ bài đăng (hàng 7): đề xuất giữ «Tiếng Việt» như «한국어 / 中文 / Русский», vì danh sách ngôn ngữ thường ghi tên bản ngữ. Thẻ nhỏ ở khung xem thử (hàng 22) thì dịch «Vietnamese».
2. Bài đăng mẫu 10 dòng: đề xuất không dịch trong bảng này (bài ra theo ngôn ngữ bài đã chọn, máy chủ lo).
3. «Chi phí» (hàng 19) = quản lý, điện, nước; đề xuất «Costs». Có thể đổi «Utilities and fees» nếu muốn rõ hơn.
4. Hai hàng 23 và 39 đang nối chuỗi trong code, lượt code phải đổi sang khe `{name}` và `{app}` thì bản Anh mới đúng. Đây là việc code, không phải quyết nội dung.
