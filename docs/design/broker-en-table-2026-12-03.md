# Bảng đối chiếu tiếng Anh — mini app môi giới v3

Nguồn: `webapp/broker_text.py`. Chỗ trống `{...}` là phần app tự điền (số, tên, bot).


## Khung chung: đang tải, lỗi mạng, hết phiên

| # | Tiếng Việt (gốc) | English |
|---|---|---|
| 1 | Đang tải | Loading |
| 2 | Thử lại | Try again |
| 3 | Phiên đã hết hạn | Session expired |
| 4 | Phiên đã hết hạn, __ADDRESS__ đóng ứng dụng rồi mở lại từ bot{bot}. | Your session has expired. Please close the app and open it again from the bot{bot}. |
| 5 | Khi thử trên máy, thêm ?demo=1&broker_id=… vào địa chỉ. | When testing locally, add ?demo=1&broker_id=… to the address. |
| 6 | Không tải được {what} | Couldn't load {what} |
| 7 | dữ liệu | data |
| 8 | Không kết nối được máy chủ, __ADDRESS__ kiểm tra mạng rồi thử lại giúp em nhé. | Can't reach the server. Please check your connection and try again. |
| 9 | Máy chủ phản hồi hơi lâu, __ADDRESS__ thử lại giúp em nhé. | The server is taking a while to respond. Please try again. |
| 10 | Máy chủ đang gặp trục trặc, __ADDRESS__ thử lại sau ít phút giúp em nhé. | The server is having trouble. Please try again in a few minutes. |
| 11 | Ảnh vượt quá 10 MB, __ADDRESS__ chọn ảnh nhỏ hơn giúp em nhé. | The photo is over 10 MB. Please choose a smaller one. |
| 12 | __ADDRESS__ chọn ảnh JPEG, PNG hoặc WebP giúp em nhé. | Please choose a JPEG, PNG or WebP photo. |

## Cài đặt: ngôn ngữ, bộ màu, kiểu danh sách

| # | Tiếng Việt (gốc) | English |
|---|---|---|
| 13 | Cài đặt | Settings |
| 14 | cài đặt | settings |
| 15 | Không tải được cài đặt | Couldn't load settings |
| 16 | Kiểm tra mạng rồi thử lại. Lựa chọn của bạn chưa mất. | Check your connection and try again. Your choices are not lost. |
| 17 | Ngôn ngữ · Language | Language |
| 18 | Bộ màu | Color theme |
| 19 | Sáng hoặc tối vẫn theo Telegram. Khách thuê luôn thấy bộ mặc định. | Light or dark still follows Telegram. Renters always see the default theme. |
| 20 | Kem cam | Cream & clay |
| 21 | Nút cam đất sét (mặc định) | Clay orange buttons (default) |
| 22 | Kem mực | Cream & ink |
| 23 | Nút đen, cam chỉ làm nhấn | Black buttons, orange only for accents |
| 24 | Nút ô-liu | Olive buttons |
| 25 | Xanh khói | Smoke blue |
| 26 | Nút xanh khói | Smoke blue buttons |
| 27 | Kiểu danh sách căn | Listing layout |
| 28 | Dòng ảnh nhỏ | Small photo rows |
| 29 | Ảnh vuông 48px, ba hàng chữ (hiện tại) | 48px square photo, three lines of text (current) |
| 30 | Dày hơn | Compact |
| 31 | Gọn, thấy nhiều căn hơn | Tighter, shows more listings |
| 32 | Lưới 2 cột | 2-column grid |
| 33 | Ảnh to, vài chữ | Big photos, little text |
| 34 | Thẻ ảnh lớn | Large photo cards |
| 35 | Ảnh rộng, giá nổi bật | Wide photos, prominent price |
| 36 | Xem thử | Preview |
| 37 | Xem thử kiểu danh sách | Listing layout preview |
| 38 | Căn mới nhất của bạn, hiện theo kiểu đang chọn. | Your newest listing, shown in the selected layout. |
| 39 | Thiết lập | Preferences |
| 40 | Cài đặt thông báo | Notification settings |
| 41 | Bài đăng hiện gì | What your posts show |
| 42 | Mặc định khi đăng căn | Listing defaults |
| 43 | Cọc, thuê tối thiểu, thú cưng, ngày trống | Deposit, minimum lease, pets, available date |
| 44 | Thông tin liên hệ | Contact info |
| 45 | Chọn kênh liên hệ với khách | Choose how renters reach you |
| 46 | Liên kết Zalo / WhatsApp | Link Zalo / WhatsApp |
| 47 | Liên kết để chuyển tiếp bài về bot | Link to forward posts to the bot |
| 48 | Điều khoản nhận khách TrueNest | TrueNest client terms |
| 49 | Xem lại điều khoản | Review the terms |
| 50 | Trợ giúp | Help |
| 51 | Quản trị | Admin |
| 52 | Hiển thị: Gọi · {list} | Showing: Call · {list} |
| 53 | Chỉ hiển thị nút Gọi | Only the Call button is shown |
| 54 | {name} đã liên kết | {name} linked |
| 55 | {name} chưa liên kết | {name} not linked |
| 56 | {name} chưa bật | {name} off |

## Nhãn trạng thái căn (dùng chung mọi danh sách căn), nút quay lại ngoài Telegram

| # | Tiếng Việt (gốc) | English |
|---|---|---|
| 57 | Còn trống | Available |
| 58 | Đang đăng | Posted |
| 59 | Cần kiểm tra lại | Needs re-check |
| 60 | Đã thuê | Rented |
| 61 | Đã ký HĐ | Contract signed |
| 62 | Hết hạn | Expired |
| 63 | Đang thương lượng | Negotiating |
| 64 | Đã cọc | Deposit paid |
| 65 | Chưa xác nhận | Unconfirmed |
| 66 | Bổ sung | Needs info |
| 67 | Chưa đăng | Not posted |
| 68 | Chưa rõ | Unknown |
| 69 | Trang trước | Back |
| 70 | 3PN trở lên | 3BR or more |
