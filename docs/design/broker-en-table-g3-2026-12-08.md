# Bảng đối chiếu tiếng Anh nhóm 3: Quản lý căn, chi tiết căn, xác nhận còn trống, tin trùng (08/12/2026)

**Khanh duyệt 08/12: C1 A (khoá «Quản lý căn» → Listings), C2 A («12d», «today», «Old · 12d»), C3 «2 baths»/«1 bath» và «3 beds»/«1 bed» ở mọi chỗ (bỏ WC/BR), C4 «3 months»/«1 month», C5 B (ngày «25 Dec»/«25 Dec 2026», máy chủ gửi thêm ngày ISO), C6 A (To review), C7 A (Allowed), C8 A (app dựng lại câu bằng khuôn T(); máy chủ giữ chữ Việt, thêm trường khuôn/args). Giá «khoảng» → «~35M».**

Số câu mới cần duyệt: **366** (Quản lý căn 84 · Chi tiết căn 174 · Hộp trạng thái/xác nhận còn trống 34 · Tin trùng 74). Một khoá chỉ đếm một lần, dòng lặp ghi «khoá lặp».
Số câu đã có trong `webapp/broker_text.py` và dùng lại ở các màn này: **23** (trạng thái căn Còn trống/Đã thuê/Đang đăng/Đã cọc/Đang thương lượng/Chưa xác nhận/Bổ sung/Chưa đăng/Chưa rõ/Cần kiểm tra lại/Đã ký HĐ/Hết hạn, «3PN trở lên», hai nút ẩn/hiện trang công khai, câu «Đã ẩn {n} căn…», khung đang tải/lỗi/hết phiên, Cài đặt). Không liệt kê lại bên dưới.

Nguồn: `app` = tệp trang của màn; `dùng chung` = ui2.js/ui3.js vẽ ra ở màn này; `máy chủ` = nhãn do máy chủ dựng và gửi về. Dòng «không dịch» là chữ giống nhau hai ngôn ngữ hoặc dữ liệu/quản trị. Cột Ghi chú «khuôn» = code đang ghép chuỗi, cần đổi sang `T(câu, {…})` mới dịch được. «số ít» = n=1 cần dạng số ít (code chia nhánh).

Giọng theo nhóm 1: ngắn kiểu app, PN→BR, giá «28M», môi giới là «you», TrueNest là chủ thể (bỏ «em»).

## 1. Quản lý căn (`/listings`)

Tệp: `webapp/static/v3/pages-listings.js` dòng 157-634, cộng `ui2.js`/`ui3.js` cho dòng căn, chip, công tắc căn cũ. Mới: 84.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Tiêu đề màn (route) | Quản lý căn | Listings | app | Khanh duyet 08/12 (C1): khoa doi thanh «Quản lý căn»; «Căn hộ» loai nha = Apartment |
| 2 | Ô tìm kiếm (đọc cho người khiếm thị) | Tìm theo tên hoặc khu vực | Search by name or area | app |  |
| 3 | Ô tìm kiếm, chữ mờ | Tìm theo tên, khu vực… | Search by name or area… | app |  |
| 4 | Nút bộ lọc đầu trang (aria) | Bộ lọc | Filters | app | cũng là tiêu đề hộp lọc |
| 5 | Nút bộ lọc khi đang lọc (aria) | Bộ lọc, {n} đang chọn | Filters, {n} selected | app | code đang ghép chuỗi, cần đổi sang khuôn {n} |
| 6 | Nút chọn để gửi (aria + tooltip) | Chọn để gửi | Select to send | app |  |
| 7 | Nút dấu + đầu trang, nút trong trạng thái rỗng | Thêm căn | Add listing | app |  |
| 8 | Hàng chip: chip đầu | Tất cả | All | app |  |
| 9 | Chip Tất cả (aria) | Xem tất cả | Show all | app |  |
| 10 | Chip lọc nhanh (aria) | Lọc {label} | Filter: {label} | app | {label} cũng phải qua T |
| 11 | Chip đang lọc, nút bỏ (aria) | Bỏ lọc {label} | Remove filter: {label} | app |  |
| 12 | Chip lọc nhanh | Sắp trống | Available soon | app | cũng là nhãn trạng thái dòng căn |
| 13 | Chip lọc nhanh | Cần chú ý | Needs attention | app | cũng là nhãn trạng thái dòng căn |
| 14 | Chip lọc nhanh | Nuôi thú cưng | Pets allowed | app | cũng là nhãn hàng ở chi tiết căn và nút lọc «Khác» |
| 15 | Chip khi mở từ danh sách căn đã gửi | Đang xem {n} căn được gửi | Viewing {n} sent listings | app | số ít: 1 listing |
| 16 | Chip khi mở từ danh sách căn đã gửi | Bỏ lọc | Clear filter | app |  |
| 17 | Chip bỏ lọc căn đã gửi (aria) | Bỏ lọc danh sách căn được gửi | Clear the sent-listings filter | app |  |
| 18 | Chip khi có từ 2 bộ lọc | Xóa tất cả | Clear all | app |  |
| 19 | Chip tình trạng đang chọn trong hộp lọc | Chờ bổ sung | Waiting for info | app | khác «Bổ sung» (nhãn nháp, đã có: Needs info) |
| 20 | Chip khoảng giá, có đủ hai đầu | {lo} – {hi} tr/tháng | {lo}–{hi}M/month | app | code đang ghép chuỗi, cần khuôn; «tr» → «M» |
| 21 | Chip khoảng giá, chỉ có đầu dưới | Từ {lo} tr/tháng | From {lo}M/month | app |  |
| 22 | Chip khoảng giá, chỉ có đầu trên | Đến {hi} tr/tháng | Up to {hi}M/month | app |  |
| 23 | Hai dòng điều hướng dưới chip | Căn đã gửi | Sent listings | app |  |
| 24 | Hai dòng điều hướng dưới chip | Bài đăng sẵn | Ready-made posts | app |  |
| 25 | Đầu danh sách (kiểu thường): tổng số | {n} căn | {n} listings | app | số ít: 1 listing |
| 26 | Đầu danh sách khi đang lọc | {n} căn khớp bộ lọc | {n} listings match the filters | app | số ít: 1 listing matches; code đang ghép «{n} căn» + « khớp bộ lọc», cần khuôn |
| 27 | Cuối danh sách | Hiển thị {a} / {b} căn | Showing {a} / {b} listings | app | code đang ghép chuỗi |
| 28 | Nút cuối danh sách | Xem thêm ({n} căn) | Show more ({n} listings) | app | số ít: 1 listing |
| 29 | Hộp lọc: tiêu đề | Bộ lọc | Filters | app | khoá lặp với mục 1 |
| 30 | Hộp lọc: nhóm 1 | Tình trạng | Status | app |  |
| 31 | Hộp lọc: nút đầu mỗi nhóm | Tất cả | All | app | khoá lặp với mục 1 |
| 32 | Hộp lọc: lựa chọn Tình trạng | Chờ bổ sung | Waiting for info | app | khoá lặp với mục 1 |
| 33 | Hộp lọc: nhóm 2 | Phòng ngủ | Bedrooms | app |  |
| 34 | Hộp lọc: lựa chọn Studio, 1PN, 2PN | Studio | *(không dịch)* | app | không dịch: cùng chữ ở hai ngôn ngữ; «1PN/2PN/3PN+» đã đổi sang BR qua UI.bed() |
| 35 | Hộp lọc: nhóm 3 (chỉ khi có khu vực) | Khu vực | Area | app | cũng là nhãn hàng ở chi tiết căn |
| 36 | Hộp lọc: nhóm giá | Giá thuê (triệu/tháng) | Rent (million/month) | app |  |
| 37 | Hộp lọc: ô giá từ, chữ mờ | Từ | From | app |  |
| 38 | Hộp lọc: ô giá đến, chữ mờ | Đến | To | app |  |
| 39 | Hộp lọc: ô giá từ (aria) | Giá từ, triệu mỗi tháng | Rent from, million per month | app |  |
| 40 | Hộp lọc: ô giá đến (aria) | Giá đến, triệu mỗi tháng | Rent to, million per month | app |  |
| 41 | Hộp lọc: nhóm cuối | Khác | Other | app |  |
| 42 | Hộp lọc: nút dưới cùng | Xóa bộ lọc | Reset filters | app |  |
| 43 | Hộp lọc: nút dưới cùng | Áp dụng | Apply | app |  |
| 44 | Dòng căn: giá khi chưa có giá | Chưa có giá | No price | app |  |
| 45 | Dòng căn: tuổi tin, cột phải | hôm nay | today | app |  |
| 46 | Dòng căn: tuổi tin, cột phải | {n} ngày | {n}d | app | C2 duyet |
| 47 | Dòng căn villa ghi cả hai diện tích | Đất {land} · Sàn {floor} m² | Land {land} · Floor {floor} m² | app | code đang ghép chuỗi |
| 48 | Dòng căn: số phòng tắm | {n}WC | {n} baths | app | C3: «2 baths»/«1 bath» o moi cho, bo WC |
| 49 | Dòng căn: tên khi căn chưa có tiêu đề (ui2.js) | Căn chưa có tiêu đề | Untitled listing | dùng chung |  |
| 50 | Nhãn «cũ» trong chế độ chọn gửi (ui2.js) | Cũ · {n} ngày | Old · {n}d | dùng chung | C2 duyet |
| 51 | Chế độ chọn: mỗi dòng (aria) | Chọn {title} | Select {title} | app |  |
| 52 | Dòng căn, nhãn tình trạng khi chưa trả giờ trống | Sắp trống | Available soon | app | trùng chip; khoá lặp với mục 1 |
| 53 | Dòng căn, nhãn tình trạng | Cần chú ý | Needs attention | app | trùng chip; khoá lặp với mục 1 |
| 54 | Dòng căn có nhắc trùng | Có thể trùng căn {name} | Possible duplicate of {name} | app | máy chủ gửi sẵn câu ghép tên căn: xem mục C-cơ chế |
| 55 | Dòng căn có nhắc trùng: nút | Xem ở Cần xem | View in To review | app | C6 duyet |
| 56 | Dòng căn có nhắc trùng: nút | So sánh | Compare | app |  |
| 57 | Chế độ chọn: thanh đầu danh sách | Đã chọn | Selected | app | sau chữ là «{n}/{max}» do code chèn |
| 58 | Chế độ chọn: nút trên thanh | Hủy | Cancel | app |  |
| 59 | Chế độ chọn: nút đáy chính | Tiếp ({n}) | Next ({n}) | app |  |
| 60 | Chế độ chọn: chạm căn không gửi được | Căn này chưa gửi được: cần đang đăng, có giá và có ảnh. | This listing can't be sent yet: it must be posted, have a price and have photos. | app |  |
| 61 | Chế độ chọn: chọn quá số tối đa | Tối đa {max} căn; bỏ chọn một căn trước | Up to {max} listings; deselect one first | app | code đang ghép chuỗi |
| 62 | Chế độ chọn: tổng số | {n} căn gửi được | {n} sendable listings | app | số ít: 1 sendable listing |
| 63 | Chế độ chọn: cuối danh sách | Hiển thị {a} / {b} căn gửi được | Showing {a} / {b} sendable listings | app |  |
| 64 | Chế độ chọn: công tắc | Hiện cả căn cũ | Show older listings | app | tên + aria; dùng chung với màn Gửi căn (nhóm 4) |
| 65 | Chế độ chọn: dòng phụ công tắc (ui3.js) | {n} căn quá 60 ngày chưa xác nhận | {n} listings over 60 days without confirmation | dùng chung | số ít: 1 listing |
| 66 | Chế độ chọn: dòng phụ công tắc khi không biết số (ui3.js) | Căn quá 60 ngày chưa xác nhận | Listings over 60 days without confirmation | dùng chung |  |
| 67 | Chế độ chọn: đang tải rồi lỗi | danh sách căn gửi được | sendable listings | app | đi vào «Không tải được {what}» |
| 68 | Chế độ chọn: không có căn gửi được | Chưa có căn nào gửi được | No listings to send yet | app |  |
| 69 | Chế độ chọn: không có căn gửi được | Bật công tắc để xem các căn cũ. | Turn on the switch to see older listings. | app |  |
| 70 | Chế độ chọn: không có căn gửi được | Chỉ căn đang đăng mới gửi được cho khách. | Only posted listings can be sent to clients. | app |  |
| 71 | Danh sách rỗng khi đang lọc | Không có căn nào khớp | No matching listings | app |  |
| 72 | Danh sách rỗng khi đang lọc | Thử bỏ bớt bộ lọc hoặc đổi từ khoá. | Try removing some filters or changing the keyword. | app |  |
| 73 | Danh sách rỗng, chưa có căn | Chưa có căn nào | No listings yet | app |  |
| 74 | Danh sách rỗng, chưa có căn | Nhập căn đầu tiên tại đây, rồi gửi ảnh qua bot. | Add your first listing here, then send the photos through the bot. | app |  |
| 75 | Lỗi mạng khi tải danh sách | danh sách căn | listings | app | đi vào «Không tải được {what}» |
| 76 | Dòng căn: nhãn giờ trống do máy chủ gửi | Trống ngay | Available now | máy chủ | catalog availability; không có bản en trong data |
| 77 | Dòng căn: nhãn giờ trống do máy chủ gửi | Chưa rõ ngày trống | Date not set | máy chủ | catalog availability |
| 78 | Dòng căn / chi tiết: nhãn giờ trống do máy chủ gửi | Không còn trống | Not available | máy chủ | catalog availability |
| 79 | Dòng căn / chi tiết: trống từ ngày (ghép ngày) | Từ {dd/mm} | From {date} | máy chủ | C5: «From 25 Dec»; may chu gui them ngay ISO |
| 80 | Tên căn (dòng 1 khi không có tên tòa/đường) | Căn hộ | Apartment | máy chủ | tiền tố do máy chủ ghép trong tên «Căn hộ · Mỹ An»; cùng khoá với C1; khoá lặp với mục 1 |
| 81 | Tên căn: tiền tố loại nhà | Nhà | House | máy chủ | ghép sẵn «Nhà 3BR · đường, quận»: cần thay tiền tố ở app |
| 82 | Tên căn: tiền tố loại nhà | Phòng | Room | máy chủ | ghép sẵn |
| 83 | Tên căn: tiền tố loại nhà | Mặt bằng | Commercial space | máy chủ | ghép sẵn |
| 84 | Tên căn khi thiếu hết thông tin | Căn chưa đủ thông tin | Listing missing info | máy chủ |  |
| 85 | Dòng căn chế độ chọn: nhãn cùng tòa | Cùng tòa với căn khác | Same building as another listing | máy chủ |  |
| 86 | Chế độ chọn rỗng vì mọi căn đều cũ | Các căn hợp đều quá 60 ngày chưa xác nhận — bật Hiện cả căn cũ để xem | All matching listings are over 60 days without confirmation. Turn on Show older listings to see them. | máy chủ | tên công tắc phải khớp «Show older listings» |
| 87 | Chế độ chọn rỗng | Chưa có căn nào còn trống để gửi | No available listings to send | máy chủ |  |
| 88 | Chế độ chọn rỗng | Chưa có căn khớp | No matching listings yet | máy chủ |  |
| 89 | Nhãn hàng «không tìm thấy» (khi mở lỗi 404, ui2.js) | Không tìm thấy căn này | Listing not found | dùng chung | code ghép «Không tìm thấy » + «căn này»; cần khuôn |
| 90 | Trang 404 | Mục này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập. | It may have been deleted or may not belong to the account you're signed in with. | dùng chung |  |
| 91 | Trang 404: nút | Về danh sách căn | Back to listings | dùng chung |  |

## 2. Chi tiết căn (`/listings/:id`)

Tệp: `pages-listings.js` dòng 636-1088 (chi tiết, sửa giá, thẻ chủ nhà, thông tin thêm, mô tả); nhãn giá trị do máy chủ gửi ghi riêng ở cuối mục. Mới: 174.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 92 | Lỗi tải chi tiết | căn này | this listing | app | đi vào «Không tải được {what}» |
| 93 | Ảnh trong thư viện (aria của ảnh) | Ảnh {n} | Photo {n} | dùng chung | ui2.js, code ghép chuỗi |
| 94 | Thư viện ảnh (aria) | Ảnh căn, {n} ảnh | Listing photos, {n} photos | dùng chung | số ít: 1 photo |
| 95 | Xem ảnh toàn màn hình (aria) | Xem ảnh căn | View listing photos | app |  |
| 96 | Dưới giá, đơn vị | /tháng | /month | app |  |
| 97 | Thanh so sánh giá: khi thiếu dữ liệu | Chưa đủ dữ liệu để so sánh giá | Not enough data to compare prices | app |  |
| 98 | Thanh so sánh giá: kết luận | Sát trung vị | In line with the median | app |  |
| 99 | Thanh so sánh giá: kết luận | Thấp hơn trung vị {pct}% | {pct}% below the median | app | code ghép «Thấp hơn trung vị » + số + %: cần khuôn |
| 100 | Thanh so sánh giá: kết luận | Cao hơn trung vị {pct}% | {pct}% above the median | app |  |
| 101 | Thanh so sánh giá: số căn so sánh | {n} căn | {n} listings | app | trùng khoá với tổng số ở Quản lý căn; khoá lặp với mục 1 |
| 102 | Nhãn giá so sánh (không có thanh) | {n} căn tương tự | {n} similar listings | app | số ít: 1 similar listing |
| 103 | Hai đầu thanh giá: đơn vị | tr | M | app | mã cứng «tr» trong marketLine: sửa dùng UI.fmtMoney (đã đổi M/tr theo ngôn ngữ), không phải chữ cần dịch |
| 104 | Thanh so sánh giá: tooltip | thấp hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà | {pct}% below the median of homes in the same district, bedrooms and type | máy chủ | khớp câu en sẵn có ở webapp/share_text.py; máy chủ ghép sẵn số % |
| 105 | Thanh so sánh giá: tooltip | cao hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà | {pct}% above the median of homes in the same district, bedrooms and type | máy chủ | như trên |
| 106 | Thanh so sánh giá: tooltip | ngang trung vị căn cùng quận, số PN, loại nhà | in line with the median of homes in the same district, bedrooms and type | máy chủ |  |
| 107 | Thanh so sánh giá: nguồn (tooltip) | so với căn trên TrueNest | compared with TrueNest listings | máy chủ |  |
| 108 | Ô số liệu 1 | Phòng ngủ | Bedrooms | app | khoá lặp với mục 1 |
| 109 | Ô số liệu 2 | Phòng tắm | Bathrooms | app |  |
| 110 | Ô số liệu 3 | Diện tích | Area | app |  |
| 111 | Ô số liệu 3 khi villa ghi cả hai | Đất · Sàn | Land · Floor | app |  |
| 112 | Ô số liệu 4 | Nội thất | Furnishing | app |  |
| 113 | Ô số liệu 5 | Tầm nhìn | View | app |  |
| 114 | Ô số liệu 6 | Thú cưng | Pets | app |  |
| 115 | Ô số liệu 7 | Trống từ | Available from | app |  |
| 116 | Ô số liệu 8 | Cọc | Deposit | app |  |
| 117 | Ô số liệu: tiền cọc | {n} tháng | {n} months | app | C4: «1 month» so it |
| 118 | Ô thú cưng: giá trị | Có | Yes | app |  |
| 119 | Ô thú cưng: giá trị | Không | No | app |  |
| 120 | Chạm ô thiếu, bong bóng gợi ý | Thêm {label} để tăng điểm chất lượng tin (+{points} điểm) | Add {label} to raise the listing quality score (+{points} points) | app | {label} là nhãn cột, cũng phải qua T; số ít: +1 point |
| 121 | Thẻ chủ nhà: nhãn | Chủ nhà | Landlord | app |  |
| 122 | Thẻ chủ nhà có tên | Chủ nhà · {name} | Landlord · {name} | app |  |
| 123 | Thẻ chủ nhà: nút gọi (aria) | Gọi chủ nhà | Call landlord | app |  |
| 124 | Thẻ chủ nhà: chưa có số | Chủ nhà · Chưa có | Landlord · None yet | app |  |
| 125 | Hàng số trong tin: nhãn | Số trong tin | Number in post | app |  |
| 126 | Hàng số trong tin: nút gọi (aria) | Gọi số trong tin | Call the number in the post | app |  |
| 127 | Hàng số trong tin: chưa có số | Số trong tin · Chưa có | Number in post · None yet | app |  |
| 128 | Hàng số trong tin: nhãn «số của bạn» | Số của {pn} | Your number | máy chủ | máy chủ đã ghép đại từ (anh/chị/…): không khớp nguyên văn, xem C-cơ chế |
| 129 | Hàng liên kết 1 | Khách phù hợp với căn này | Clients matching this listing | app |  |
| 130 | Hàng liên kết 1: số khách | {n} khách | {n} clients | app | số ít: 1 client |
| 131 | Hàng liên kết 1: dòng phụ, tên khách | {name} hợp {score} | {name} · match {score} | app | cùng điểm «Hợp {n}» ở nhóm 4; tên trống dùng «Khách» → «Client» |
| 132 | Hàng liên kết 2 | Sửa thông tin | Edit details | app |  |
| 133 | Hàng liên kết 2: huy hiệu thiếu mục | Thiếu {n} mục | Missing {n} | app | code đang ghép chuỗi |
| 134 | Liên kết thêm ảnh | Thêm ảnh qua bot | Add photos via the bot | app |  |
| 135 | Hàng liên kết 3 | Bài đăng | Post | app |  |
| 136 | Hàng liên kết 3: tên ngôn ngữ bên phải | Tiếng Việt · English · 한국어 · 中文 · Русский | *(không dịch)* | app | không dịch: tên ngôn ngữ giữ chữ bản ngữ (cả bộ chọn ngôn ngữ trang khách) |
| 137 | Hàng liên kết 4 | Sao chép link | Copy link | app |  |
| 138 | Hàng liên kết 4: dòng phụ | Dán vào Zalo, WhatsApp | Paste into Zalo or WhatsApp | app |  |
| 139 | Hộp chọn ngôn ngữ khi chép link: tiêu đề | Ngôn ngữ | Language | app |  |
| 140 | Sau khi chép link | Đã chép link | Link copied | app |  |
| 141 | Khi máy không cho chép: tiêu đề hộp | Link của căn | Listing link | app |  |
| 142 | Khi máy không cho chép: hướng dẫn (ui3.js) | Nhấn giữ để sao chép | Press and hold to copy | dùng chung |  |
| 143 | Mục Hoạt động: tiêu đề | Hoạt động | Activity | app |  |
| 144 | Mục Hoạt động: thẻ | Đã gửi {sent} lần · {views} lượt xem trang · {vw} lịch hẹn | Sent {sent}× · {views} page views · {vw} viewings | app | code đang ghép chuỗi |
| 145 | Mục khách đặt xem qua link: tiêu đề | Khách đặt xem qua link | Viewing requests via link | app |  |
| 146 | Mục khách đặt xem qua link: đếm | {n} lượt | {n} requests | app | số ít: 1 request |
| 147 | Khách đặt xem: dòng phụ | muốn xem {date} | wants to view {date} | app |  |
| 148 | Khách đặt xem: dòng phụ | đặt {date} | booked {date} | app |  |
| 149 | Khách đặt xem: tên khi trống | Khách | Client | app |  |
| 150 | Khách đặt xem: nút gọi (aria) | Gọi {name} | Call {name} | app |  |
| 151 | Thẻ bản đồ: nút | Mở Google Maps | Open in Google Maps | app |  |
| 152 | Thẻ bản đồ: nhãn ảnh | Vị trí gần đúng | Approximate location | máy chủ | data đã có bản en |
| 153 | Gợi ý dưới nhóm Vị trí | Vui lòng xác nhận khu vực để hiển thị vị trí gần đúng. | Please confirm the area to show an approximate location. | máy chủ |  |
| 154 | Gợi ý dưới nhóm Vị trí | Thêm phường để có vị trí gần đúng. | Add the ward to show an approximate location. | máy chủ |  |
| 155 | Gợi ý dưới nhóm Vị trí (có điểm) | Thêm phường để có vị trí gần đúng và hoàn thiện mục này ({points} điểm). | Add the ward to show an approximate location and complete this item ({points} points). | máy chủ | máy chủ ghép sẵn số điểm; khuôn {points} |
| 156 | Gợi ý dưới nhóm Vị trí | Thêm tên tòa nhà để có vị trí gần đúng. | Add the building name to show an approximate location. | máy chủ |  |
| 157 | Gợi ý dưới nhóm Vị trí (có điểm) | Thêm tên tòa nhà để có vị trí gần đúng và hoàn thiện mục này ({points} điểm). | Add the building name to show an approximate location and complete this item ({points} points). | máy chủ |  |
| 158 | Gợi ý dưới nhóm Vị trí | Thêm tên đường để có vị trí gần đúng. | Add the street name to show an approximate location. | máy chủ |  |
| 159 | Gợi ý dưới nhóm Vị trí (có điểm) | Thêm tên đường để có vị trí gần đúng và hoàn thiện mục này ({points} điểm). | Add the street name to show an approximate location and complete this item ({points} points). | máy chủ |  |
| 160 | Mục tiện ích: tiêu đề | Tiện ích | Amenities | app |  |
| 161 | Mục tiện ích: ghi chú | Mục viền nét đứt: em tự đọc từ bài. Sai thì gỡ ở Sửa. | Dashed items were picked up automatically from the post. If one is wrong, remove it in Edit. | app | bỏ chủ ngữ «em» (TrueNest là chủ thể) |
| 162 | Mục điểm nổi bật: tiêu đề | Điểm nổi bật | Highlights | app | nội dung từng điểm do môi giới tự gõ: không dịch |
| 163 | Mục «Thông tin thêm»: tiêu đề | Thông tin thêm | More details | app |  |
| 164 | Nhóm trong Thông tin thêm | Vị trí | Location | app |  |
| 165 | Nhóm trong Thông tin thêm | Điều kiện thuê | Rental terms | app |  |
| 166 | Nhóm trong Thông tin thêm | Chi phí hằng tháng | Monthly costs | app |  |
| 167 | Hàng Vị trí | Địa chỉ | Address | app |  |
| 168 | Hàng Vị trí | Số nhà | House number | app |  |
| 169 | Hàng Vị trí | Tòa nhà | Building | app |  |
| 170 | Hàng Vị trí | Căn số | Unit no. | app |  |
| 171 | Hàng Vị trí | Loại nhà | Property type | app |  |
| 172 | Hàng Vị trí | Hướng ban công | Balcony direction | app |  |
| 173 | Hàng Vị trí (căn hộ, studio) | Tầng | Floor | app |  |
| 174 | Hàng Vị trí (nhà, villa) | Hẻm/mặt tiền | Alley / frontage | app |  |
| 175 | Hàng Vị trí (nhà, villa) | Số tầng nhà | House floors | app |  |
| 176 | Hàng Vị trí (nhà, villa): giá trị | {n} tầng | {n} floors | app | số ít: 1 floor |
| 177 | Hàng Điều kiện thuê | Giá thuê | Rent | app | cũng là tiêu đề hộp sửa giá |
| 178 | Hàng Điều kiện thuê | Có thể vào ở từ | Move-in from | app |  |
| 179 | Hàng Điều kiện thuê | Thuê tối thiểu | Minimum lease | app |  |
| 180 | Hàng Điều kiện thuê: giá trị | {n} tháng | {n} months | app | C4 |
| 181 | Hàng Điều kiện thuê | Tiền cọc | Security deposit | app |  |
| 182 | Hàng Chi phí | Điện | Electricity | app |  |
| 183 | Hàng Chi phí | Nước | Water | app |  |
| 184 | Hàng Chi phí | Phí quản lý | Management fee | app |  |
| 185 | Hàng chưa có giá trị, môi giới chạm để thêm | + Chưa có | + Add | app |  |
| 186 | Hàng chưa có giá trị, chỉ xem | Chưa có | None yet | app |  |
| 187 | Mục Mô tả: tiêu đề | Mô tả | Description | app |  |
| 188 | Mục Mô tả: ghi chú | Đây là bài đăng đã lưu | This is the saved post | app |  |
| 189 | Mục Mô tả: ghi chú | Khách chưa thấy — mở Sửa, bấm Cho khách thấy | Clients can't see this yet. Open Edit and tap Show to clients. | app | nút «Cho khách thấy» ở màn Sửa phải dịch «Show to clients» |
| 190 | Mục Mô tả: nút | Xem thêm | Show more | app |  |
| 191 | Mục Mô tả: nút | Thu gọn | Show less | app |  |
| 192 | Mục Ghi chú riêng: tiêu đề | Ghi chú riêng | Private note | app |  |
| 193 | Mục Ghi chú riêng | Chỉ môi giới thấy, khách không thấy | Only you can see this. Clients can't. | app |  |
| 194 | Nút đáy chính (còn thiếu mục) | Bổ sung thông tin | Add missing info | app |  |
| 195 | Nút đáy phụ | Hẹn xem | Book viewing | app | phải khớp nhóm 5 (Buổi xem) |
| 196 | Nút đáy chính (nháp đủ mục) | Đăng tin | Post listing | app |  |
| 197 | Nút đáy chính (đã đăng) | Gửi khách | Send to client | app |  |
| 198 | Sau khi đăng nháp | Đã đăng tin | Listing posted | app |  |
| 199 | Hộp sửa giá: nhãn ô | Giá thuê mỗi tháng (đồng) | Monthly rent (VND) | app |  |
| 200 | Hộp sửa giá: chữ mờ | Ví dụ 13tr hoặc 12,5tr | e.g. 13M or 12.5M | app | ô nhập nhận chữ «m» (đã kiểm MONEY_UNITS) |
| 201 | Hộp sửa giá: dòng giá hiện tại | Đang là {price} | Currently {price} | app | {price} gồm «/tháng» → «/month» qua fmtFullMoney |
| 202 | Hộp sửa giá: nút | Lưu | Save | app |  |
| 203 | Hộp sửa giá: nút khi đang lưu | Đang lưu… | Saving… | app |  |
| 204 | Hộp sửa giá: lỗi ô trống | Nhập giá thuê trước khi lưu. | Enter the rent before saving. | app |  |
| 205 | Hộp sửa giá: xong | Đã cập nhật giá thuê | Rent updated | app |  |
| 206 | Hộp «Vì sao N/100» (CHƯA có nút mở trong v3, dự phòng) | Vì sao {n}/100 | Why {n}/100 | app | không thấy phần tử data-act="quality" trong v3; dịch phòng khi bật lại |
| 207 | Hộp «Vì sao» (dự phòng) | Nên thêm | Worth adding | app |  |
| 208 | Hộp «Vì sao» (dự phòng) | Bổ sung thông tin này | Add this info | app |  |
| 209 | Hộp «Vì sao» (dự phòng) | Đã đủ | Complete | app |  |
| 210 | Hộp «Vì sao» (dự phòng) | Tổng điểm | Total score | app |  |
| 211 | Hộp «Vì sao» (dự phòng): lý do | Nên có 3 ảnh | Aim for 3 photos | máy chủ |  |
| 212 | Hộp «Vì sao» (dự phòng): lý do | Chỉ tiện ích trong danh sách được 0,5 điểm (tối đa 10 tiện ích) | Only amenities from the list score 0.5 points each (up to 10 amenities) | máy chủ |  |
| 213 | Hộp «Vì sao» (dự phòng): lý do | Mỗi điểm nổi bật khác nhau được 0,5 điểm (tối đa 6 điểm nổi bật) | Each distinct highlight scores 0.5 points (up to 6 highlights) | máy chủ |  |
| 214 | Hộp «Vì sao» (dự phòng): lý do | Viết mô tả trên 50 ký tự | Write a description of over 50 characters | máy chủ |  |
| 215 | Xem trước của quản trị (mode preview) | bạn chọn · bổ sung | *(không dịch)* | app | không dịch: màn quản trị, nằm ngoài phạm vi |
| 216 | Giá trị hướng ban công (hàng + ô) | Bắc | North | app |  |
| 217 | Giá trị hướng ban công | Đông Bắc | Northeast | app |  |
| 218 | Giá trị hướng ban công | Đông | East | app |  |
| 219 | Giá trị hướng ban công | Đông Nam | Southeast | app |  |
| 220 | Giá trị hướng ban công | Nam | South | app |  |
| 221 | Giá trị hướng ban công | Tây Nam | Southwest | app |  |
| 222 | Giá trị hướng ban công | Tây | West | app |  |
| 223 | Giá trị hướng ban công | Tây Bắc | Northwest | app |  |
| 224 | Giá trị loại nhà (hàng Loại nhà) | Biệt thự | Villa | app | catalog máy chủ dùng «Villa»: hai khoá cùng dịch Villa |
| 225 | Giá trị loại nhà | Studio | Studio | máy chủ |  |
| 226 | Giá trị loại nhà | Mặt bằng/văn phòng | Commercial | máy chủ | catalog en |
| 227 | Giá trị nội thất (ô Nội thất) | Đầy đủ | Full | máy chủ | bảng ngắn FURNISHING_SHORT_VI |
| 228 | Giá trị nội thất | Cơ bản | Basic | máy chủ |  |
| 229 | Giá trị nội thất | Trống | Unfurnished | máy chủ |  |
| 230 | Giá trị thú cưng (hàng Nuôi thú cưng) | Cho nuôi | Allowed | máy chủ | C7 duyet |
| 231 | Giá trị thú cưng | Không nuôi | Not allowed | máy chủ |  |
| 232 | Giá trị thú cưng | Chỉ thú nhỏ | Small pets only | máy chủ |  |
| 233 | Giá trị thú cưng | Hỏi chủ nhà | Ask landlord | máy chủ |  |
| 234 | Giá trị hẻm | Mặt tiền | Street frontage | máy chủ |  |
| 235 | Giá trị hẻm | Hẻm ô tô | Car-accessible alley | máy chủ |  |
| 236 | Giá trị hẻm | Hẻm xe máy | Motorbike alley | máy chủ |  |
| 237 | Giá trị đơn vị điện/nước | Giá nhà nước | State price | máy chủ |  |
| 238 | Giá trị đơn vị điện/nước | Đã gồm | Included | máy chủ |  |
| 239 | Giá trị đơn vị điện/nước | Theo đồng hồ | Metered | máy chủ |  |
| 240 | Giá trị đơn vị điện/nước | Khoán tháng | Flat monthly | máy chủ |  |
| 241 | Giá trị đơn vị điện/nước | đ/người/tháng | đ/person/month | máy chủ | phải giữ chữ «đ» ở đầu: hàm money() chỉ nối liền khi đơn vị bắt đầu bằng «đ» |
| 242 | Giá trị đơn vị điện/nước | đ/kWh · đ/m³ | *(không dịch)* | app | không dịch: cùng chữ ở hai ngôn ngữ, phải giữ nguyên (money() nối liền «3.500đ/kWh») |
| 243 | Giá trị tầm nhìn | Biển | Sea | máy chủ |  |
| 244 | Giá trị tầm nhìn | Sông | River | máy chủ |  |
| 245 | Giá trị tầm nhìn | Thành phố | City | máy chủ |  |
| 246 | Giá trị tầm nhìn | Núi | Mountain | máy chủ |  |
| 247 | Giá trị tầm nhìn | Cầu | Bridge | máy chủ |  |
| 248 | Giá trị tầm nhìn | Công viên/cây xanh | Park/garden | máy chủ |  |
| 249 | Giá trị tầm nhìn | Hồ bơi | Pool | máy chủ |  |
| 250 | Giá trị tầm nhìn | Hồ | Lake | máy chủ |  |
| 251 | Giá trị tầm nhìn | Đường phố | Street | máy chủ |  |
| 252 | Giá trị tầm nhìn | Toàn cảnh | Panorama | máy chủ |  |
| 253 | Giá trị tầm nhìn (căn cũ lưu dạng tiện ích) | View biển | Sea view | máy chủ | máy chủ ghép «View » + tên viết thường; cần luật ghép en |
| 254 | Giá trị tầm nhìn (căn cũ) | View thành phố | City view | máy chủ |  |
| 255 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Hồ bơi | Pool | máy chủ | catalog en; khoá lặp với mục 2 |
| 256 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Gym | Gym | máy chủ | catalog en |
| 257 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Chỗ đậu xe | Parking | máy chủ | catalog en |
| 258 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Ban công | Balcony | máy chủ | catalog en |
| 259 | Tiện ích (dòng căn kiểu Chat + chi tiết) | An ninh 24/7 | 24/7 security | máy chủ | catalog en |
| 260 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Wifi mạnh | Wi-Fi | máy chủ | catalog en ghi «Wi-Fi» (bỏ «mạnh») |
| 261 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Bếp đầy đủ | Kitchen | máy chủ | catalog en |
| 262 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Điều hoà | Air conditioning | máy chủ | catalog en |
| 263 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Dọn phòng | Cleaning | máy chủ | catalog en |
| 264 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Thang máy | Elevator | máy chủ | catalog en |
| 265 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Máy giặt riêng | Private washing machine | máy chủ | catalog en |
| 266 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Dịch vụ giặt | Laundry service | máy chủ | catalog en |
| 267 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Máy sấy | Dryer | máy chủ | catalog en |
| 268 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Sân thượng | Rooftop terrace | máy chủ | catalog en |
| 269 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Sân vườn | Garden | máy chủ | catalog en |
| 270 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Bồn tắm | Bathtub | máy chủ | catalog en |
| 271 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Xông hơi/spa | Spa/sauna | máy chủ | catalog en |
| 272 | Tiện ích (dòng căn kiểu Chat + chi tiết) | Khu BBQ | BBQ area | máy chủ | catalog en |

## 3. Hộp «Trạng thái tin» và xác nhận còn trống

Hộp mở từ nút tình trạng trên ảnh chi tiết căn (`statusSheet`, `pages-listings.js` dòng 35-155). «Xác nhận còn trống» là một dòng trong hộp này, không có màn riêng ở v3 (phần xác nhận cho yêu cầu liên môi giới thuộc nhóm 6). Mới: 34.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 273 | Hộp: tiêu đề | Trạng thái tin | Listing status | app |  |
| 274 | Dòng 1 (khi đang đăng) | Xác nhận còn trống | Confirm still available | app |  |
| 275 | Dòng 1: dòng phụ | Báo tin vẫn còn trống để tin không bị coi là cũ | Let us know it's still available so the listing isn't marked as old | app |  |
| 276 | Lựa chọn trạng thái | Chưa chắc còn trống | Not sure it is available | app |  |
| 277 | Dòng cuối (màu đỏ) | Xóa tin | Delete listing | app |  |
| 278 | Dòng cuối: dòng phụ | Tin biến khỏi danh sách | It disappears from your list | app |  |
| 279 | Hộp xác nhận xóa | Xóa tin này? Tin sẽ biến khỏi danh sách. | Delete this listing? It will disappear from your list. | app |  |
| 280 | Thông báo khi bấm nhanh | Đang xử lý… | Working… | app |  |
| 281 | Sau xác nhận còn trống | Đã xác nhận còn trống | Confirmed as available | app |  |
| 282 | Sau đổi trạng thái | Đã đổi trạng thái | Status updated | app |  |
| 283 | Sau xóa | Đã xóa tin | Listing deleted | app |  |
| 284 | Cảnh báo xác nhận quá nhanh (toast) | Cập nhật mà không kiểm tra thực tế, nếu bị phát hiện sẽ bị trừ điểm uy tín. | Updating without checking in person may cost you reputation points if detected. | máy chủ |  |
| 285 | Từ chối đổi trạng thái | Không thể chuyển tin sang trạng thái này. | This listing can't be moved to that status. | máy chủ |  |
| 286 | Từ chối đổi trạng thái | Trạng thái không hợp lệ. | Invalid status. | máy chủ |  |
| 287 | Từ chối: thiếu thông tin | Tin còn thiếu thông tin bắt buộc, {pn} bổ sung giúp em nhé. | The listing is missing required info. Please add it. | máy chủ | đại từ {pn} đã ghép sẵn: xem C-cơ chế |
| 288 | Từ chối: nợ phí quá hạn | Em chưa đăng lại tin này được: {pn} còn phí quá 7 ngày chưa thanh toán. Thanh toán xong, em đăng tiếp. | This listing can't be reposted yet: you have fees over 7 days overdue. Once they are paid, you can repost it. | máy chủ | câu thật dùng account/debt_text.py (kèm số khoản, số tiền, số ngày): xem C-cơ chế |
| 289 | Sau khi chọn Đã thuê | Đã chuyển trạng thái sang Đã thuê. | Status changed to Rented. | app |  |
| 290 | Sau Đã thuê: dòng lịch xem còn mở | khách | client | app | tên khách trống |
| 291 | Sau Đã thuê: lịch xem còn mở | {when} · {name} ({status}) | {when} · {name} ({status}) | app | khuôn ghép; ngày giờ dd/mm hh:mm giữ nguyên, trạng thái lấy từ nhãn buổi xem bên dưới |
| 292 | Sau Đã thuê: nút | Hủy lịch xem | Cancel viewing | app |  |
| 293 | Sau Đã thuê: hộp xác nhận hủy lịch | Hủy lịch xem này? Lịch sẽ chuyển sang Đã hủy. | Cancel this viewing? It will be marked Cancelled. | app |  |
| 294 | Sau hủy lịch | Đã hủy lịch xem | Viewing cancelled | app |  |
| 295 | Sau Đã thuê: nút trả lời khách nào thuê | Đúng, khách {name} | Yes, {name} | app | code đang ghép chuỗi; tên trống dùng «khách» → «the client» |
| 296 | Sau Đã thuê: nút trả lời | Không, khách khác | No, a different client | app |  |
| 297 | Sau trả lời | Đã ghi nhận | Noted | app |  |
| 298 | Sau Đã thuê: nút chính | Ghi nhận giao dịch | Record the deal | app |  |
| 299 | Sau Đã thuê: đầu danh sách lịch xem | ⚠️ Căn này còn {n} lịch xem sắp tới: | ⚠️ This listing still has {n} upcoming viewings: | máy chủ | máy chủ ghép sẵn số; số ít: 1 upcoming viewing; xem C-cơ chế |
| 300 | Sau Đã thuê: dưới danh sách lịch xem | Căn đã cho thuê. {Pn} có muốn hủy các lịch xem này không ạ? Em chưa hủy lịch hay thông báo cho khách. | The listing is rented. Do you want to cancel these viewings? Nothing has been cancelled and no client has been notified yet. | máy chủ | đại từ ghép sẵn |
| 301 | Sau Đã thuê: hỏi khách nào thuê | Có phải khách {names} thuê căn này không ạ? | Is it {names} who rented this listing? | máy chủ | {names} là danh sách tên đã nối bằng dấu phẩy |
| 302 | Trạng thái lịch xem trong danh sách | Đã hẹn | Booked | máy chủ | nhóm 5 trùng |
| 303 | Trạng thái lịch xem | Chờ xác nhận | Awaiting confirmation | máy chủ |  |
| 304 | Trạng thái lịch xem | Đã xem | Viewed | máy chủ |  |
| 305 | Trạng thái lịch xem | Đã hủy | Cancelled | máy chủ |  |
| 306 | Trạng thái lịch xem | Đã qua giờ hẹn | Past the viewing time | máy chủ |  |

## 4. Tin trùng (`/dupupdate/:id`, `/dupupdate/form`)

Tệp: `webapp/static/v3/pages-dupupdate.js` (265 dòng). Nhãn tên trường do máy chủ gửi (bảng LISTING_FIELD_LABELS_VI). Mới: 74.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 307 | Tên màn (route + tiêu đề ẩn) | Cập nhật căn cũ | Update existing listing | app |  |
| 308 | Dòng gợi ý đầu (từ form) | Căn vừa nhập trùng căn đã có. | The listing you just entered matches one you already have. | app |  |
| 309 | Dòng gợi ý đầu (từ bot) | Tin mới trùng căn đã có. | The new post matches a listing you already have. | app |  |
| 310 | Dòng gợi ý đầu, nối tiếp | Bỏ chọn trường nào muốn giữ giá trị cũ. | Untick any field where you want to keep the old value. | app |  |
| 311 | Thẻ căn cũ: tên khi trống | Căn đã có | Existing listing | app |  |
| 312 | Thẻ căn cũ: dòng phụ | Tin cũ đăng {date} | Old post from {date} | app | ngày dd/mm do máy chủ gửi; code đang ghép chuỗi |
| 313 | Thẻ căn cũ: dòng phụ khi không rõ ngày | Tin cũ | Old post | app |  |
| 314 | Thẻ căn cũ: số ảnh | {n} ảnh | {n} photos | app | số ít: 1 photo |
| 315 | Thẻ căn cũ: nhãn tình trạng căn cũ | Nháp | Draft | máy chủ | máy chủ intake/review_queue.py; các nhãn Đang đăng, Đã thuê... đã có |
| 316 | Thẻ căn cũ: nhãn bài chờ ảnh | Bài chờ ảnh | Post awaiting photos | máy chủ |  |
| 317 | Nhóm 1: tiêu đề | Khác nhau · {sel}/{total} | Different · {sel}/{total} | app |  |
| 318 | Nhóm 1 và 2: nút | Bỏ chọn hết | Deselect all | app |  |
| 319 | Nhóm 1 và 2: nút | Chọn hết | Select all | app |  |
| 320 | Mỗi trường: nhãn giá cũ | Cũ | Old | app |  |
| 321 | Mỗi trường: nhãn giá mới | Mới | New | app |  |
| 322 | Trường bỏ chọn | giữ giá cũ | keeping old value | app |  |
| 323 | Nhóm 2: tiêu đề | Sẽ tự thêm · {on}/{total} | Will be added · {on}/{total} | app |  |
| 324 | Trường trống bên cũ | trống | empty | app |  |
| 325 | Trường trống bỏ chọn | để trống | leave empty | app |  |
| 326 | Ô ảnh mới (viết hoa trong ô) | +{n} ẢNH MỚI | +{n} NEW PHOTOS | app | số ít: +1 NEW PHOTO; CSS đang viết hoa |
| 327 | Ô ảnh: dòng phụ | {n} ảnh trùng đã bỏ | {n} duplicate photos skipped | app | số ít: 1 duplicate photo skipped |
| 328 | Nhóm Ảnh khi chỉ có ảnh trùng: tiêu đề | Ảnh | Photos | app |  |
| 329 | Nhóm Ảnh khi chỉ có ảnh trùng: dòng | KHÔNG CÓ ẢNH MỚI | NO NEW PHOTOS | app |  |
| 330 | Giá trị đúng/sai trong bảng so sánh | có | yes | app |  |
| 331 | Giá trị đúng/sai trong bảng so sánh | không | no | app |  |
| 332 | Đơn vị sau số (tháng) |  tháng |  months | app | code nối đuôi vào giá trị: nên đổi thành khuôn «{n} tháng» (xem C4) |
| 333 | Trạng thái rỗng: tiêu đề (cũng là nút chính khi vô hiệu) | Không có gì để cập nhật | Nothing to update | app |  |
| 334 | Trạng thái rỗng: nội dung | Tin mới không có gì khác tin cũ. | The new post has nothing different from the old one. | app |  |
| 335 | Dòng gợi ý khi chỉ có phần thêm | Không có trường nào khác nhau, chỉ có phần mới được thêm vào căn cũ. | No fields differ; only the new parts will be added to the existing listing. | app |  |
| 336 | Hỏi lại căn còn trống | Căn này vẫn còn trống phải không ạ? | Is this listing still available? | app |  |
| 337 | Nút nhỏ dưới danh sách | Bỏ tin mới, giữ căn cũ | Discard new post, keep old listing | app |  |
| 338 | Nút đáy chính | Cập nhật {n} trường | Update {n} fields | app | số ít: Update 1 field |
| 339 | Nút đáy chính | Chỉ thêm ảnh và ô trống | Add only photos and empty fields | app |  |
| 340 | Nút đáy chính | Thêm {n} ảnh | Add {n} photos | app | số ít: Add 1 photo |
| 341 | Nút đáy chính | Điền {n} ô trống | Fill {n} empty fields | app | số ít: Fill 1 empty field |
| 342 | Nút đáy chính (vô hiệu) | Giữ nguyên căn cũ | Keep the old listing as is | app |  |
| 343 | Nút đáy phụ | Vẫn tạo căn mới | Create new listing anyway | app |  |
| 344 | Hộp xác nhận khi bấm Vẫn tạo căn mới | Giữ tin này làm căn mới, không gộp vào căn cũ? | Keep this post as a new listing instead of merging it into the old one? | app |  |
| 345 | Sau cập nhật | Đã cập nhật căn cũ ạ. | Existing listing updated. | app |  |
| 346 | Sau bỏ tin mới (căn cũ còn trống) | Đã bỏ tin mới, căn cũ vẫn còn trống ạ. | New post discarded. The old listing stays available. | app |  |
| 347 | Sau bỏ tin mới (căn cũ đã thuê) | Đã bỏ tin mới, căn cũ đã chuyển Đã thuê ạ. | New post discarded. The old listing is now marked Rented. | app |  |
| 348 | Hết phiên khi lưu (toast) | Phiên đã hết, mở lại app giúp em nhé. | Session expired. Please reopen the app. | app |  |
| 349 | Lỗi: mục đã xử lý | Mục này đã được xử lý hoặc hết hạn rồi ạ. | This item was already handled or has expired. | app |  |
| 350 | Lỗi: mục không còn | Mục này không còn nữa ạ. | This item no longer exists. | app |  |
| 351 | Lỗi: đăng quá nhanh | __ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé. | You're posting too fast. Please wait a moment and try again. | app |  |
| 352 | Lỗi tải: tên đối tượng | tin trùng | duplicate post | app | đi vào «Không tải được {what}» |
| 353 | Nội dung rỗng: tiêu đề | Không còn gì để so sánh | Nothing left to compare | app |  |
| 354 | Nội dung rỗng: nội dung | Mở lại form rồi bấm Lưu lần nữa để __ADDRESS__ xem căn trùng nhé. | Reopen the form and tap Save again to see the duplicate listing. | app |  |
| 355 | Giá trị nội thất (bảng so sánh) | Đầy đủ | Full | app | trùng khoá với chi tiết căn; khoá lặp với mục 2 |
| 356 | Giá trị nội thất | Không nội thất | Unfurnished | app |  |
| 357 | Giá trị thú cưng (bảng so sánh) | Thương lượng | Negotiable | app |  |
| 358 | Giá trị thú cưng | Thú nhỏ | Small pets only | app |  |
| 359 | Giá trị thú cưng | Hỏi chủ | Ask landlord | app |  |
| 360 | Giá trị loại nhà (bảng so sánh) | Nhà nguyên căn | Entire house | app |  |
| 361 | Giá trị điện (bảng so sánh) | Theo số điện | Per kWh | app |  |
| 362 | Giá trị nước (bảng so sánh) | Theo khối | Per m³ | app |  |
| 363 | Giá trị nước (bảng so sánh) | Theo số nước | By meter | app |  |
| 364 | Tên trường trong bảng so sánh (viết hoa trong ô) | Giá thuê | Rent | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 365 | Tên trường trong bảng so sánh (viết hoa trong ô) | Số điện thoại | Phone number | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 366 | Tên trường trong bảng so sánh (viết hoa trong ô) | Quận/khu vực | District / area | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 367 | Tên trường trong bảng so sánh (viết hoa trong ô) | Ảnh | Photos | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 4 |
| 368 | Tên trường trong bảng so sánh (viết hoa trong ô) | Số phòng ngủ | Bedrooms | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 369 | Tên trường trong bảng so sánh (viết hoa trong ô) | Số phòng tắm | Bathrooms | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 370 | Tên trường trong bảng so sánh (viết hoa trong ô) | Diện tích | Area | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 371 | Tên trường trong bảng so sánh (viết hoa trong ô) | Số tầng | Floor | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 372 | Tên trường trong bảng so sánh (viết hoa trong ô) | Số tầng của nhà | House floors | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 373 | Tên trường trong bảng so sánh (viết hoa trong ô) | Thời hạn thuê tối thiểu | Minimum lease term | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 374 | Tên trường trong bảng so sánh (viết hoa trong ô) | Tiền cọc | Security deposit | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 375 | Tên trường trong bảng so sánh (viết hoa trong ô) | Phí quản lý | Management fee | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 376 | Tên trường trong bảng so sánh (viết hoa trong ô) | Loại hình | Property type | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 377 | Tên trường trong bảng so sánh (viết hoa trong ô) | Nội thất | Furnishing | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 378 | Tên trường trong bảng so sánh (viết hoa trong ô) | Chính sách thú cưng | Pet policy | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 379 | Tên trường trong bảng so sánh (viết hoa trong ô) | Hướng ban công | Balcony direction | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 380 | Tên trường trong bảng so sánh (viết hoa trong ô) | Ngày trống | Available date | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 381 | Tên trường trong bảng so sánh (viết hoa trong ô) | Giá điện | Electricity price | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 382 | Tên trường trong bảng so sánh (viết hoa trong ô) | Giá nước | Water price | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 383 | Tên trường trong bảng so sánh (viết hoa trong ô) | Phường/xã | Ward | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 384 | Tên trường trong bảng so sánh (viết hoa trong ô) | Đường | Street | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 385 | Tên trường trong bảng so sánh (viết hoa trong ô) | Tên tòa nhà | Building name | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 386 | Tên trường trong bảng so sánh (viết hoa trong ô) | Địa chỉ | Address | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 387 | Tên trường trong bảng so sánh (viết hoa trong ô) | Tiện ích | Amenities | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 388 | Tên trường trong bảng so sánh (viết hoa trong ô) | Điểm nổi bật | Highlights | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |
| 389 | Tên trường trong bảng so sánh (viết hoa trong ô) | Đơn vị giá điện | Electricity unit | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 390 | Tên trường trong bảng so sánh (viết hoa trong ô) | Đơn vị giá nước | Water unit | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 391 | Tên trường trong bảng so sánh (viết hoa trong ô) | Loại hợp đồng | Lease type | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn |
| 392 | Tên trường trong bảng so sánh (viết hoa trong ô) | Mô tả | Description | máy chủ | LISTING_FIELD_LABELS_VI; nhiều khoá trùng các nhãn ở chi tiết căn; khoá lặp với mục 2 |

## Câu cần Khanh chọn

Mỗi mục có hai cách dịch hợp lý. Đề xuất của người soạn đánh dấu (đề xuất); bảng trên đang dùng đề xuất.

**C1. Tên màn Quản lý căn.** Khoá tiếng Việt hiện là «Căn hộ» (route `/listings`) trùng chữ với loại nhà «Căn hộ» (Apartment), một khoá chỉ có một câu Anh.
- A (đề xuất): đổi khoá ở code thành «Quản lý căn» và dịch «Listings»; «Căn hộ» giữ là «Apartment».
- B: giữ khoá «Căn hộ» và dịch «Apartments», loại nhà cũng «Apartments» (sai khi là một giá trị đơn).

**C2. Tuổi tin ở cột phải dòng căn và nhãn «Cũ».**
- A (đề xuất): «12d», «today», «Old · 12d» (hẹp, vừa cột 390px).
- B: «12 days», «today», «Old · 12 days» (rõ hơn, chiếm chỗ hơn ở kiểu lưới 2 cột).

**C3. Số phòng tắm trên dòng căn.**
- A (đề xuất): giữ «2WC» (chữ giống hai ngôn ngữ, người nước ngoài ở Việt Nam quen).
- B: «2BA» cho khớp «2BR» (cần thêm luật đổi chữ như UI.bed()).

**C4. «tháng» sau số (tiền cọc, thuê tối thiểu).**
- A (đề xuất): «{n} mo» (ngắn, không chia số ít/nhiều; ô số liệu hẹp).
- B: «{n} months» và «1 month» (đúng văn phạm, cần code chia nhánh n=1; bảng trên đang ghi dạng này, đổi nếu chọn A).

**C5. Định dạng ngày trong chi tiết căn (`fmtIso` ra «25/12/2026», máy chủ ra «Từ 25/12»).**
- A (đề xuất): giữ dd/mm(/yyyy) như Việt (môi giới ở Việt Nam, không đổi chữ số).
- B: «25 Dec» / «25 Dec 2026» (không nhầm tháng với ngày; dùng `enDay` sẵn có ở ui2.js, máy chủ cũng phải gửi ngày thô).

**C6. Tên màn «Cần xem» (nút «Xem ở Cần xem» trên dòng căn nghi trùng).** Nhóm 4 chưa có bảng nên chưa thống nhất.
- A (đề xuất): «To review» → nút «View in To review».
- B: «Needs review» → nút «View in Needs review».

**C7. Giá trị chính sách thú cưng «Cho nuôi».** Hàng nhãn là «Nuôi thú cưng» (Pets allowed) nên giá trị «Pets allowed» sẽ lặp chữ.
- A (đề xuất): giá trị «Allowed», ô số liệu «Pets: Allowed», hàng «Pets allowed: Allowed».
- B: giá trị «Pets allowed» (khớp catalog en của máy chủ, hàng đọc «Pets allowed: Pets allowed»).

**C8. Cơ chế cho câu máy chủ ghép sẵn (cần điều phối/Khanh quyết, không phải chọn chữ).** Nhiều câu máy chủ đã ghép đại từ hoặc con số vào câu (ví dụ «Số của anh», «Căn này còn 2 lịch xem», «Từ 25/12», «Có thể trùng căn Nhà 3PN · Hòa Xuân», «Thêm tên đường… (3 điểm)», các câu nợ phí/thiếu thông tin). Bảng tra nguyên câu không khớp được chúng.
- A (đề xuất): giao diện dựng lại câu từ phần tách rời (số, tên căn, đại từ → «you») bằng khuôn `T()`; máy chủ chỉ cần gửi thêm các trường thô (`old_title`, `n`, ngày ISO, `points`). Các câu nợ phí và thiếu thông tin dùng khuôn cố định không có đại từ.
- B: máy chủ nhận ngôn ngữ (gửi kèm `lang=en` hoặc theo cài đặt) và tự trả bản Anh; dùng lại `data/listing_codes.json` (đã có cột en cho nội thất, thú cưng, loại nhà, đơn vị điện/nước, tầm nhìn, tiện ích) và `webapp/share_text.py` (đã có câu en cho so sánh giá). Công lớn hơn nhưng không phải tra trùng khoá ở app.

## Ghi chú kiểm lại (người soạn đã đo, chưa sửa code)

- Hộp «Vì sao N/100» (`qualitySheetHtml`) còn trong pages-listings.js nhưng v3 không còn phần tử `data-act="quality"` để mở nó: các câu của hộp liệt kê để dự phòng, không chặn duyệt.
- `marketLine` ghép «tr» cứng cho hai đầu thanh giá; ở tiếng Anh phải đi qua `UI.fmtMoney`/`millions()` (đã đổi M/tr) thay vì chữ cố định.
- Ô sửa giá nhận «13M» (đã kiểm `MONEY_UNITS` có `m`), nên chữ mờ «e.g. 13M or 12.5M» dùng được.
- Đơn vị điện/nước: hàm `money()` chỉ nối liền khi đơn vị bắt đầu bằng «đ»; vì vậy «đ/người/tháng» phải dịch thành «đ/person/month» (còn chữ đ ở đầu), không dịch thành «per person».
- Tên căn do máy chủ ghép («Nhà 3PN · đường, quận») dùng `bed()` đổi PN→BR được, nhưng tiền tố «Nhà/Phòng/Mặt bằng/Căn hộ» cần thay riêng ở app (xem C8).
- Danh sách điểm nổi bật, tên tòa nhà, tên đường, mô tả và ghi chú riêng là chữ môi giới tự gõ: không dịch.
