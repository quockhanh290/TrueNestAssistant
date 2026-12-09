# Bảng đối chiếu tiếng Anh nhóm 3b: Sửa căn và Thêm căn (08/12/2026)

> **Khanh duyệt nguyên văn 08/12, kèm lựa chọn (thắng cột English khi khác):**
> - C1: gợi ý Điểm nổi bật hiện chữ Anh, ghi vào dữ liệu căn bằng chữ Việt.
> - C2: chip nội thất «không có» (chữ Việt đổi thành «Không có») = «Unfurnished».
> - C3: ô «Vào ở từ» bản Anh hiện «25 Dec 2026».
> - Sửa chữ Việt gốc: «Số căn» → «Số căn hộ» (ô nhập), «Hẻm / mặt tiền» → «Hẻm/mặt tiền».

> Chưa duyệt. Lập ngày 08/12/2026, chỉ đọc code, không sửa code. Lựa chọn của Khanh (mục «Câu cần Khanh chọn») thắng cột English khi khác.

Số câu mới cần duyệt: **190** (Khung/màn xong 16 · Nhãn trường 35 · Chip/aria 19 · Ảnh 15 · Mô tả 10 · Trùng căn/quận 10 · Khung dùng chung 29 · Chữ máy chủ 12 · ERROR_TEXT chung 23 · Thêm căn riêng 21). Một khoá chỉ đếm một lần; dòng ghi «ĐÃ CÓ khoá» không đếm.
Số câu đã có và dùng lại, không liệt kê: khoảng **57** chữ giao diện đã có trong `webapp/broker_text.py` (Sửa căn, Ảnh, Vị trí, Điều kiện thuê, Mô tả, Ghi chú riêng, Loại nhà, Phòng ngủ, Phòng tắm, Phường/xã, Tòa nhà, Số tầng, Nội thất, Hướng ban công, Tầm nhìn, Số tầng của nhà, Nuôi thú cưng, Loại hợp đồng, Tiện ích, Điểm nổi bật, Chủ nhà, Số trong tin, Số điện thoại, Đầy đủ, Cơ bản, 8 hướng Bắc...Tây Bắc, Studio, Ảnh bìa, Thử lại, Thêm căn, Cập nhật căn cũ, Trống ngay, Đóng, Hôm nay, Đang tải, Không tìm thấy, Cần nâng cấp gói, Giá thuê, Quận/khu vực, Đơn vị giá điện/nước...) và khoảng **46** giá trị chip lấy từ danh mục (Căn hộ, Nhà, Phòng, Mặt tiền/văn phòng, Không nuôi, Chỉ thú nhỏ, Hỏi chủ nhà, 10 tầm nhìn, 17 tiện ích...). Thêm 5 chữ đã duyệt ở bảng g2–g6 nhưng chưa nạp vào `broker_text.py`, dùng lại nguyên: «Lưu thay đổi» = Save changes, «Liên hệ» = Contact, «Lưu ý» = Note, «Bắt buộc» = Required, «Có thay đổi chưa lưu. Đóng app sẽ hỏi lại.» = You have unsaved changes. Closing the app will ask first.

Phạm vi: form Sửa căn `/listings/:id/edit` và form Thêm căn `/listings/new` (hai form chung một tệp). Tệp vẽ: `webapp/static/v3/pages-forms-listing.js` (628 dòng; nhóm trường dòng 74-182, khối ảnh 218-288, mô tả 289-428, trùng căn 430-474, Thêm căn 476-549, Sửa căn 551-628), khung `webapp/static/v3/forms3.js` (294 dòng) và khung form `webapp/static/v2/forms.js` (vẽ ô, kiểm hợp lệ, hiện lỗi máy chủ). Chữ máy chủ: `db/listing_rules.py`, `webapp/api.py` (`update_listing`), `media/photo_rules.py`, `data/listing_codes.json`. Ảnh màn hiện tại: `06-listing-edit-light.png` và `-2`.

Cột Nguồn: `app` = tệp trang; `dùng chung` = khung form v2/v3 hoặc ui2.js; `máy chủ` = câu máy chủ dựng và gửi về. «Cần khuôn» = code đang ghép chuỗi hoặc đại từ, phải đổi sang `T(câu, {…})` hay quy tắc `SV_RULES` mới dịch được. Giọng: ngắn kiểu app, môi giới là «you», TrueNest là chủ thể, giá «28M», «__ADDRESS__» là chỗ xưng hô nên bản Anh bỏ. Tên trường lấy lại chữ đã duyệt ở màn chi tiết căn (g3), chỗ dùng lại có ghi mã dòng g3 ở cột Ghi chú.


## 1. Khung màn, nút, màn xong (chung với Thêm căn)

Tệp: `webapp/static/v3/pages-forms-listing.js` dòng 551-628 (route `/listings/:id/edit`), khung `forms3.js` + `v2/forms.js`. Mới: 16.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Lỗi tải / không tìm thấy (điền vào «Không tải được {what}») | thông tin căn | listing details | app | khuôn có sẵn; chỉ thêm khoá `what` |
| 2 | Màn xong: tiêu đề | Đã lưu thay đổi | Changes saved | app |  |
| 3 | Màn xong: tiêu đề khi không đổi gì | Không có gì đổi | Nothing changed | app |  |
| 4 | Màn xong: nút chính | Xong | Done | app |  |
| 5 | Màn xong: mô tả khi sửa N mục | Đã cập nhật {n} mục của căn. | Updated {n} items. | app | cần khuôn; số ít: Updated 1 item. |
| 6 | Màn xong: sửa N mục kèm ảnh | Đã cập nhật {n} mục của căn và ảnh. | Updated {n} items and the photos. | app | cần khuôn (code đang ghép «và ảnh»); số ít: Updated 1 item and the photos. |
| 7 | Màn xong: chỉ đổi ảnh | Đã cập nhật ảnh của căn. | Photos updated. | app |  |
| 8 | Màn xong: giá trị nhập giống bản đang có | Những giá trị __ADDRESS__ nhập giống bản đang có. | The values you entered match what's already saved. | app | cần khuôn; bỏ xưng hô |
| 9 | Màn xong: dòng phụ khi đủ mục | Đã đủ các mục bắt buộc. | All required items are filled in. | app |  |
| 10 | Màn xong: dòng phụ khi còn thiếu | Còn thiếu {n} mục: {names}. | Still missing {n}: {names}. | app | cần khuôn; {names} = nhãn máy chủ đã có khoá (mục 8); code đang ghép «Còn thiếu» + «N mục» |
| 11 | Dòng phụ dưới tiêu đề, đầu form | Thiếu {n} mục: {names} | Missing {n}: {names} | app | cần khuôn; g3 #133 đã có «Missing {n}» nhưng không có phần tên |
| 12 | Nhãn trạng thái ở màn xong | Chờ ảnh | Waiting for photos | app | cũng dùng ở Thêm căn |
| 13 | Biểu ngữ xung đột 409 | Căn đã được sửa ở nơi khác | This listing was changed elsewhere | app |  |
| 14 | Biểu ngữ xung đột: dòng dưới | Những gì __ADDRESS__ đã nhập vẫn còn nguyên. | Everything you entered is still here. | app | cần khuôn |
| 15 | Biểu ngữ xung đột: nút | Tải lại | Reload | app |  |
| 16 | Hộp xác nhận khi rời form có thay đổi | Bỏ những thay đổi chưa lưu? | Discard unsaved changes? | dùng chung |  |

## 2. Tên nhóm và nhãn trường

Tên trường lấy lại chữ đã duyệt ở màn chi tiết căn (g3) khi cùng nghĩa; ghi rõ ở cột Ghi chú. Mới: 35.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 17 | Thẻ nhóm 2 | Thông tin chính | Main info | app | cũng ở Thêm căn |
| 18 | Thẻ nhóm 3 | Giá và phí | Price and fees | app |  |
| 19 | Thẻ nhóm 5 | Chi tiết căn | Listing details | app | g3 «Chi tiết» = Details là nút khác |
| 20 | Thẻ nhóm 8 | Tiện ích và điểm nổi bật | Amenities and highlights | app |  |
| 21 | Nhãn ô Giá | Giá thuê (đ/tháng) | Rent (VND/month) | app | theo g3 #199 «Monthly rent (VND)»; cũng ở Thêm căn |
| 22 | Nhãn ô Diện tích | Diện tích (m²) | Area (m²) | app | g3 #110 «Area» |
| 23 | Nhãn ô Tiền cọc | Tiền cọc (số tháng) | Security deposit (months) | app | g3 #181 «Security deposit» |
| 24 | Nhãn ô Phí quản lý | Phí quản lý (đồng/tháng) | Management fee (VND/month) | app | g3 #184 «Management fee» |
| 25 | Nhãn ô Giá điện | Giá điện (đồng) | Electricity price (VND) | app | g3 #381 «Electricity price» |
| 26 | Nhãn ô Đơn vị điện | Đơn vị điện | Electricity unit | app | cùng nghĩa «Đơn vị giá điện» (đã có); hai khoá cùng dịch |
| 27 | Nhãn ô Giá nước | Giá nước (đồng) | Water price (VND) | app | g3 #382 «Water price» |
| 28 | Nhãn ô Đơn vị nước | Đơn vị nước | Water unit | app | cùng nghĩa «Đơn vị giá nước» (đã có) |
| 29 | Nhãn ô Quận | Khu vực (quận) | District | app | «Quận/khu vực» đã có = District / area; «Khu vực» g3 #35 = Area là bộ lọc, nghĩa khác |
| 30 | Nhãn ô Đường | Đường / địa chỉ | Street / address | app | g3 #384 «Street» |
| 31 | Nhãn ô Số nhà | Số nhà (chỉ __ADDRESS__ thấy) | House number (only you can see this) | app | cần khuôn (code ghép UI.address()); g3 #168 «House number» |
| 32 | Nhãn ô Số căn (căn hộ) | Số căn hộ | Unit number | app | chữ gốc hiện là «Số căn» (trùng khoá g5 #27 = Listings): đề xuất đổi chữ gốc, xem «Khoá trùng chữ» |
| 33 | Nhãn ô Hẻm / mặt tiền | Hẻm/mặt tiền | Alley / frontage | app | ĐÃ CÓ khoá (g3 #174); chữ gốc form hiện «Hẻm / mặt tiền» có dấu cách: đổi cho khớp |
| 34 | Nhãn ô Vào ở từ | Vào ở từ | Available from | app | g3 không có nhãn này; «Ngày trống» = Available date là tên máy chủ |
| 35 | Nhãn ô Thuê tối thiểu | Thuê tối thiểu (tháng) | Minimum lease (months) | app | g3 #179 «Minimum lease» |
| 36 | Nhãn ô Khách nước ngoài | Khách nước ngoài | Foreign tenants | app |  |
| 37 | Nhãn ô Xe điện | Xe điện | Electric vehicles | app |  |
| 38 | Nhãn ô Mô tả | Nội dung mô tả | Description | app | đã nằm dưới tiêu đề «Mô tả» nên rút gọn |
| 39 | Nhãn ô Ghi chú riêng | Nội dung ghi chú riêng | Note | app | đã nằm dưới tiêu đề «Ghi chú riêng» |
| 40 | Gợi ý dưới ô Ghi chú riêng | Chỉ môi giới xem được ghi chú này. | Only you can see this note. | app | g3 #193 «Only you can see this. Clients can't.» |
| 41 | Ô số: ví dụ (diện tích) | Ví dụ 78 | e.g. 78 | app |  |
| 42 | Ô số: ví dụ (cọc) | Ví dụ 2 | e.g. 2 | app |  |
| 43 | Ô số: ví dụ (thuê tối thiểu) | Ví dụ 6 | e.g. 6 | app |  |
| 44 | Ô số: ví dụ (giá điện) | Ví dụ 3500 | e.g. 3500 | app |  |
| 45 | Ô số: ví dụ (giá nước) | Ví dụ 15000 | e.g. 15000 | app |  |
| 46 | Ô tiền: ví dụ (giá thuê) | Ví dụ 14tr hoặc 14000000 | e.g. 14M or 14000000 | app | ô nhận «14M» vì bộ đọc tiền nhận m/tr |
| 47 | Ô tiền: ví dụ (phí quản lý) | Ví dụ 2tr hoặc 2000000 | e.g. 2M or 2000000 | app |  |
| 48 | Ô chọn Quận: chữ mờ | Chọn quận… | Select district… | app |  |
| 49 | Ô chọn Phường: chữ mờ | Chọn phường/xã… | Select ward… | app |  |
| 50 | Ô chọn chung: chữ mờ mặc định | Chọn… | Select… | dùng chung |  |
| 51 | Ô tiền: chip nhỏ nghìn | k | K | dùng chung | chip «tr» đã có = M |
| 52 | Ô tiền: hậu tố trong ô | đ | VND | dùng chung | forms3 `MONEY_UNIT_TEXT`; giá thuê, phí quản lý hiện «đ» |

## 3. Giá trị chip, nút ± và gợi ý

Giá trị do máy chủ (`data/listing_codes.json`, mỗi giá trị có sẵn trường «en») và chip viết cứng trong code. Phần lớn đã có khoá; liệt kê chỗ thiếu. Chỗ lệch chữ với bảng đã duyệt ghi ở «Ghi chú code». Mới: 19.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 53 | Chip Loại nhà | Villa | Villa | máy chủ | g3 #224 có «Biệt thự»→Villa nhưng không có khoá «Villa» |
| 54 | Chip Loại hợp đồng | Dài hạn | Long term | máy chủ |  |
| 55 | Chip Loại hợp đồng | Ngắn hạn | Short term | máy chủ |  |
| 56 | Chip Loại hợp đồng | Linh hoạt | Flexible | máy chủ |  |
| 57 | Chip Khách nước ngoài | Không nhận khách nước ngoài | Foreigners not accepted | máy chủ | đối xứng «Foreigners welcome» (g4 #36) |
| 58 | Chip Xe điện | Cho xe điện | EV allowed | máy chủ |  |
| 59 | Chip Xe điện | Không nhận xe điện | EV not allowed | máy chủ |  |
| 60 | Chip Xe điện | Cho xe điện, không sạc | EV allowed, no charging | máy chủ |  |
| 61 | Chip Đơn vị điện | đ/kWh | đ/kWh | máy chủ | không dịch (như «đ/person/month»: giữ «đ») |
| 62 | Chip Đơn vị nước | đ/m³ | đ/m³ | máy chủ | không dịch |
| 63 | Chip Nội thất: giá trị «không có» | Không có | None | app | chữ gốc hiện là «Không» (đã là «No» ở thú cưng): đề xuất đổi chữ gốc, xem «Khoá trùng chữ»; xem C2 |
| 64 | Gợi ý Điểm nổi bật | Gần biển | Near the beach | app | xem câu cần chọn C1 (chữ gợi ý được lưu thành dữ liệu) |
| 65 | Gợi ý Điểm nổi bật | Mới 100% | Brand new | app | như trên |
| 66 | Gợi ý Điểm nổi bật | Mới bàn giao | Newly handed over | app | như trên |
| 67 | Nút − ô Phòng ngủ (aria) | Bớt phòng ngủ | Fewer bedrooms | app | code đang ghép «Bớt »+nhãn viết thường; đổi sang 4 khoá cố định |
| 68 | Nút + ô Phòng ngủ (aria) | Thêm phòng ngủ | More bedrooms | app |  |
| 69 | Nút − ô Phòng tắm (aria) | Bớt phòng tắm | Fewer bathrooms | app |  |
| 70 | Nút + ô Phòng tắm (aria) | Thêm phòng tắm | More bathrooms | app |  |
| 71 | Gợi ý dưới ô ngày (Vào ở từ) | Bấm vào ô để chọn ngày (ngày/tháng/năm) | Tap to pick a date (day/month/year) | dùng chung | ô hiện dd/mm/yyyy (hàm dateDisplay); xem Ghi chú code |

## 4. Khối ảnh (chung với Thêm căn)

Hàm `photoPicker` (dòng 218-288). Mới: 15.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 72 | Nút thêm ảnh | Thêm ảnh | Add photos | app |  |
| 73 | Ô nhập file (aria) | Thêm ảnh căn | Add listing photos | app |  |
| 74 | Chữ thay thế của ảnh (alt) | Ảnh căn {n} | Listing photo {n} | app | cần khuôn |
| 75 | Nút xoá ảnh (aria) | Xóa ảnh {n} | Remove photo {n} | app | cần khuôn |
| 76 | Ảnh đang tải lên | Đang tải… | Uploading… | app | «Đang tải» (Loading) đã có, nhưng đây là tải ảnh lên |
| 77 | Ảnh tải lỗi | Tải ảnh thất bại | Upload failed | app |  |
| 78 | Ảnh sai loại | Chỉ nhận ảnh JPEG, PNG hoặc WebP. | Only JPEG, PNG or WebP photos are accepted. | app |  |
| 79 | Ảnh quá lớn | Ảnh vượt quá 10 MB. | Photo is over 10 MB. | app |  |
| 80 | Ảnh Telegram chưa có địa chỉ web | Ảnh Telegram chưa có URL web | Telegram photo doesn't have a web address yet | app |  |
| 81 | Dòng ghi chú dưới khối ảnh | Ảnh đầu là ảnh bìa. Tối đa 20 ảnh. | The first photo is the cover. Up to 20 photos. | app |  |
| 82 | Lý do khi đủ 20 ảnh | Đã đủ tối đa 20 ảnh. | You've reached the 20-photo limit. | app |  |
| 83 | Toast xoá ảnh xong | Đã xóa ảnh khỏi căn. | Photo removed from the listing. | app |  |
| 84 | Toast xoá ảnh lỗi | Chưa xóa được ảnh. {reason} | Couldn't remove the photo. {reason} | app | cần khuôn (code ghép với câu lỗi đã dịch) |
| 85 | Hộp xác nhận xoá ảnh cuối | Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách. | Remove the last photo? The listing will have no photos and will be hidden from sending to clients. | app |  |
| 86 | Hộp xác nhận xoá một ảnh | Xóa ảnh đã lưu này? | Remove this saved photo? | app |  |

## 5. Mô tả: «Cho khách thấy» và «Viết lại từ tin gốc» (chung với Thêm căn)

Hàm `bindPostDescriptionButton` (dòng 289-428). Bản nháp mô tả do máy chủ/AI trả về là dữ liệu của môi giới, không dịch. Mới: 10.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 87 | Dòng dưới ô Mô tả (chưa xác nhận) | Khách chưa thấy mô tả này | Clients can't see this description yet | app |  |
| 88 | Nút cạnh dòng đó | Cho khách thấy | Show to clients | app |  |
| 89 | Lỗi khi xác nhận: xung đột | Mô tả vừa đổi ở nơi khác | The description was just changed elsewhere | app |  |
| 90 | Lỗi khi xác nhận: mất mạng | Không kết nối được. Thử lại nhé. | Can't connect. Please try again. | app |  |
| 91 | Nút dưới ô Mô tả | Viết lại từ tin gốc | Rewrite from the original post | app |  |
| 92 | Chờ AI soạn | Đang soạn mô tả… | Writing the description… | app |  |
| 93 | Tiêu đề danh sách dòng bị loại | Dòng đã bỏ | Removed lines | app |  |
| 94 | Nút thêm lại một dòng | Thêm lại | Add back | app |  |
| 95 | Lý do dòng bị loại vĩnh viễn | Giống lời ra lệnh cho máy, đã bỏ và không thêm lại được. | Looks like an instruction to a machine, so it was removed and can't be added back. | app | chữ Việt đọc ngượng: đề xuất «Giống câu lệnh cho máy…» (không tự đổi) |
| 96 | Nút dùng bản nháp | Dùng | Use | app | một chữ đơn dễ mơ hồ; đề xuất «Dùng bản này» = «Use this draft» |

## 6. Hỏi trùng căn (409) và gợi ý quận

Hàm `duplicateAsk` (dòng 430-454) và `bindDistrictChips` (456-474); gợi ý ô Đường/Toà nhà ở `v2/forms.js`. Mới: 10.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 97 | Biểu ngữ trùng căn: tiêu đề | Có thể trùng căn | Possible duplicate listing | app | g3 có «Có thể trùng căn {name}» và «Có thể trùng căn khác»; khoá này riêng |
| 98 | Biểu ngữ trùng căn: câu máy chủ | Căn này có vẻ giống một căn đã đăng. __ADDRESS__ xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác. | This listing looks like one you've already posted. Check the old one, or tap Create anyway if it's a different listing. | máy chủ | cần khuôn (đại từ ghép); `api.py` dòng 716 |
| 99 | Hướng dẫn dưới biểu ngữ | Bấm vào một căn để mở căn đó. | Tap a listing to open it. | app |  |
| 100 | Nút cập nhật căn cũ | Cập nhật căn cũ | Update existing listing | app | ĐÃ CÓ khoá, không đếm |
| 101 | Nút tạo mới | Vẫn tạo mới | Create anyway | app |  |
| 102 | Gợi ý quận khi quận trống (hơn 6 quận) | Chưa rõ quận, chọn một quận bên dưới hoặc ở ô trên. | District unclear. Pick one below or in the field above. | app |  |
| 103 | Gợi ý quận khi quận trống (ít quận) | Đường này có tin ở các quận sau, chạm để chọn. | This street has listings in these districts. Tap to pick one. | app |  |
| 104 | Nhãn nhỏ dưới ô Đường/Toà nhà ngoài danh mục | Chưa có trên bản đồ | Not on the map | dùng chung |  |
| 105 | Ô gợi ý: không có kết quả | Chưa có trên bản đồ. Vẫn lưu được chữ đã gõ. | Not on the map yet. You can still save what you typed. | dùng chung |  |
| 106 | Ô gợi ý: đang tìm | Đang tìm… | Searching… | dùng chung |  |
| 107 | Ô gợi ý: lỗi mạng | Không tải được gợi ý. Chữ đã gõ vẫn lưu được. | Couldn't load suggestions. You can still save what you typed. | dùng chung |  |

## 7. Khung form dùng chung (v2/forms.js) hiện trên màn này

Dùng chung với mọi form (khách, lịch xem...). Nếu nhóm khác đã nhận khoá trước thì giữ chữ của họ, chỉ đếm một lần. Mới: 29.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 108 | Nhãn nhỏ cạnh tên trường | bắt buộc | required | dùng chung | XEM Ghi chú code: forms3.js so chữ «bắt buộc» tiếng Việt để đổi thành dấu * |
| 109 | Nhãn nhỏ cạnh tên trường | không bắt buộc | optional | dùng chung |  |
| 110 | Thẻ nhỏ trên hàng còn thiếu | Còn thiếu | Missing | dùng chung |  |
| 111 | Chữ cạnh tên trường bot điền | bot đoán | bot guess | dùng chung | form khách cũng dùng |
| 112 | Ô thẻ chữ: nhập thêm | Thêm mục… | Add item… | dùng chung |  |
| 113 | Ô thẻ chữ: nhãn gợi ý | Gợi ý: | Suggestions: | dùng chung |  |
| 114 | Nút gỡ một thẻ (aria) | Bỏ {item} | Remove {item} | dùng chung | cần khuôn |
| 115 | Nút thêm vào thẻ chữ (aria) | Thêm {label} | Add {label} | dùng chung | cần khuôn |
| 116 | Lỗi dưới ô khi để trống | Bắt buộc nhập | Required | dùng chung | «Bắt buộc» (tooltip dấu *) đã có ở bảng khác; khoá này riêng |
| 117 | Biểu ngữ lỗi: 1 ô thiếu | Còn 1 ô chưa điền | 1 field left empty | dùng chung |  |
| 118 | Biểu ngữ lỗi: nhiều ô thiếu | Còn {n} ô chưa điền | {n} fields left empty | dùng chung | cần khuôn |
| 119 | Biểu ngữ lỗi: dòng dưới | {labels} chưa điền. | {labels} not filled in. | dùng chung | cần khuôn |
| 120 | Biểu ngữ lỗi máy chủ: 1 ô | Có 1 ô cần sửa | 1 field needs fixing | dùng chung |  |
| 121 | Biểu ngữ lỗi máy chủ: nhiều ô | Có {n} ô cần sửa | {n} fields need fixing | dùng chung | cần khuôn |
| 122 | Biểu ngữ lỗi máy chủ: dòng dưới | Sửa các ô màu đỏ rồi bấm {button} lại. | Fix the red fields, then tap {button} again. | dùng chung | cần khuôn; {button} = «Save changes» |
| 123 | Biểu ngữ khi lưu lỗi | Chưa lưu được | Couldn't save | dùng chung |  |
| 124 | Biểu ngữ 429 | Đang gửi hơi nhiều | You're sending a bit fast | dùng chung |  |
| 125 | Biểu ngữ 422 | Nội dung đã đổi sau lần gửi trước | The content changed since your last attempt | dùng chung |  |
| 126 | Biểu ngữ 409 đang xử lý | Lần gửi trước còn đang xử lý | Your last attempt is still processing | dùng chung |  |
| 127 | Liên kết trong biểu ngữ gói | Xem các gói › | See plans › | dùng chung |  |
| 128 | Gợi ý tiền dưới ô (triệu) | Giá trị dưới 1.000 đ sẽ được máy chủ hỏi lại theo triệu. | Values under 1,000 VND will be double-checked as millions. | dùng chung |  |
| 129 | Gợi ý tiền dưới ô (nghìn: phí quản lý, điện, nước) | Giá trị dưới 1.000 đ sẽ được máy chủ hỏi lại theo nghìn. | Values under 1,000 VND will be double-checked as thousands. | dùng chung | code đang ghép «triệu»/«nghìn» vào một câu; đổi thành 2 khoá |
| 130 | Hỏi lại khi máy chủ gợi ý tiền | Ý __ADDRESS__ là {amount}? | Did you mean {amount}? | dùng chung | cần khuôn; {amount} = «12.5M» hoặc «500K» (code đang ghép chữ «triệu»/«nghìn», dấu phẩy thập phân) |
| 131 | Nút nhận gợi ý tiền | Đúng, điền {amount} | Yes, use {amount} | dùng chung | cần khuôn |
| 132 | Hộp chọn ngày: tiêu đề | Chọn ngày | Pick a date | dùng chung |  |
| 133 | Hộp chọn ngày: nút lùi | Tháng trước | Previous month | dùng chung |  |
| 134 | Hộp chọn ngày: nút tới | Tháng sau | Next month | dùng chung |  |
| 135 | Hộp chọn ngày: 7 thứ | T2 T3 T4 T5 T6 T7 CN | Mo Tu We Th Fr Sa Su | dùng chung | tuần bắt đầu thứ Hai; đếm là 1 mục |
| 136 | Hộp chọn ngày: 12 tháng | Tháng 1 … Tháng 12 | January … December | dùng chung | đếm là 1 mục; «Hôm nay», «Đóng» đã có |

## 8. Chữ do máy chủ gửi về khi lưu

Nguồn: `db/listing_rules.py` (`_listing_error_text_base`), `webapp/api.py` (`update_listing`), `media/photo_rules.py`. Các câu ghép nhãn trường + đại từ nên «cần khuôn»: máy chủ gửi kèm mã lý do để app dựng câu từ khuôn; bản Anh bỏ «em/anh» (TrueNest là chủ thể, môi giới là «you»). {label} = nhãn trường: cả 29 nhãn trong `LISTING_FIELD_LABELS_VI` đã có khoá trong broker_text. Mới: 12.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 137 | Lỗi dưới ô: thiếu (required) | {label} là thông tin bắt buộc. __ADDRESS__ bổ sung giúp em nhé. | {label} is required. | máy chủ | cần khuôn; cũng là chữ lỗi 400 «missing_info» |
| 138 | Lỗi dưới ô giá: nghi nhập triệu | {label} chưa rõ: ý __ADDRESS__ là {amount} triệu/tháng phải không? Nhập lại giúp em, VD: 8tr nhé. | Is {label} right? Did you mean {amount}M/month? Enter it again, e.g. 8M. | máy chủ | cần khuôn; đường chính là nút «Yes, use {amount}» (mục 7), câu này hiện khi không có giá trị gợi ý |
| 139 | Lỗi dưới ô giá: nghi nhập nghìn | {label} chưa rõ: ý __ADDRESS__ là {amount} nghìn/tháng phải không? Nhập lại giúp em, VD: 500k nhé. | Is {label} right? Did you mean {amount}K/month? Enter it again, e.g. 500K. | máy chủ | cần khuôn |
| 140 | Lỗi dưới ô Phường | Phường/xã này không thuộc quận đã chọn, __ADDRESS__ chọn lại giúp em nhé. | This ward isn't in the selected district. Please pick again. | máy chủ | cần khuôn |
| 141 | Lỗi ô Tiện ích / Điểm nổi bật: sai kiểu | {label} phải là danh sách các mục bằng chữ. __ADDRESS__ nhập lại giúp em nhé. | {label} must be a list of text items. Please enter it again. | máy chủ | cần khuôn |
| 142 | Lỗi ô Tiện ích / Điểm nổi bật: mục quá dài | Mỗi {label} dài tối đa 40 ký tự. __ADDRESS__ nhập lại giúp em nhé. | Each item in {label} can be up to 40 characters. Please enter it again. | máy chủ | cần khuôn; máy chủ ghép nhãn viết thường |
| 143 | Lỗi ô Tiện ích / Điểm nổi bật: quá nhiều mục | {label} có tối đa 20 mục. __ADDRESS__ nhập lại giúp em nhé. | {label} can have up to 20 items. Please enter it again. | máy chủ | cần khuôn |
| 144 | Lỗi dưới ô: mọi lỗi khác | {label} chưa hợp lệ. __ADDRESS__ kiểm tra và nhập lại giúp em nhé. | {label} isn't valid. Please check it and enter it again. | máy chủ | cần khuôn |
| 145 | Lỗi ảnh: chưa có ảnh | Cần có ít nhất 1 ảnh để lưu tin. | At least 1 photo is needed to save a listing. | máy chủ |  |
| 146 | Lỗi ảnh: quá 20 | Mỗi tin tối đa 20 ảnh. | Up to 20 photos per listing. | máy chủ |  |
| 147 | Lỗi 409 xung đột | Căn đã được sửa ở nơi khác, __ADDRESS__ tải lại giúp em nhé. | This listing was changed elsewhere. Please reload. | máy chủ | cần khuôn |
| 148 | Lỗi 400 dữ liệu đối chiếu | Dữ liệu đối chiếu không hợp lệ, __ADDRESS__ thử lại nhé. | The comparison data isn't valid. Please try again. | máy chủ | cần khuôn |

## 9. Câu lỗi chung ERROR_TEXT (v2/ui2.js) mà form này có thể hiện

Trong số này chỉ `network` và `timeout` đã có khoá; các câu dưới đây chưa có. Chúng dùng chung cả app nên nhóm nào làm trước thì nhận khoá. Bản Anh bỏ «em/anh». Mới: 23.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 149 | bad_field | Có thông tin chưa hợp lệ, __ADDRESS__ kiểm tra lại các ô được đánh dấu nhé. | Some info isn't valid. Please check the marked fields. | dùng chung | khác khoá «Có thông tin chưa hợp lệ.» (đã có) |
| 150 | required | __ADDRESS__ bổ sung thông tin còn thiếu rồi thử lại giúp em nhé. | Please fill in the missing info and try again. | dùng chung |  |
| 151 | no_fields | Chưa có thông tin thay đổi, __ADDRESS__ nhập ít nhất một mục nhé. | Nothing has changed yet. Enter at least one item. | dùng chung |  |
| 152 | not_a_number | Giá trị phải là số, __ADDRESS__ kiểm tra lại giúp em nhé. | The value must be a number. Please check it. | dùng chung |  |
| 153 | not_allowed | Giá trị này chưa được hỗ trợ, __ADDRESS__ chọn lại giúp em nhé. | That value isn't supported. Please pick another. | dùng chung |  |
| 154 | bad_value | Giá trị chưa hợp lệ, __ADDRESS__ kiểm tra lại rồi thử lại nhé. | That value isn't valid. Please check it and try again. | dùng chung |  |
| 155 | invalid_choice | Lựa chọn chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé. | That choice isn't valid. Please pick again. | dùng chung |  |
| 156 | bad_date | Ngày chưa hợp lệ, __ADDRESS__ chọn lại giúp em nhé. | That date isn't valid. Please pick another. | dùng chung |  |
| 157 | bad_text | Nội dung chưa hợp lệ, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé. | That text isn't valid. Please check it and try again. | dùng chung |  |
| 158 | empty | Nội dung đang trống, __ADDRESS__ bổ sung rồi thử lại giúp em nhé. | This is empty. Fill it in and try again. | dùng chung |  |
| 159 | duplicate_field | Thông tin bị trùng, __ADDRESS__ kiểm tra lại rồi thử lại nhé. | This info is duplicated. Please check it and try again. | dùng chung |  |
| 160 | bad_duplicate_action | Cách xử lý tin trùng chưa hợp lệ, __ADDRESS__ chọn lại nhé. | That duplicate option isn't valid. Please pick again. | dùng chung |  |
| 161 | missing_info | Còn thông tin cần bổ sung, __ADDRESS__ hoàn thiện rồi thử lại nhé. | Some info is still missing. Complete it and try again. | dùng chung |  |
| 162 | no_photo | Căn cần có ảnh, __ADDRESS__ bổ sung ảnh rồi thử lại nhé. | This listing needs a photo. Add one and try again. | dùng chung |  |
| 163 | nothing_to_change | Chưa có thay đổi để lưu, __ADDRESS__ kiểm tra lại giúp em nhé. | There's nothing to save yet. Please check and try again. | dùng chung |  |
| 164 | in_progress | Lần gửi trước còn đang xử lý, __ADDRESS__ đợi vài giây rồi thử lại nhé. | Your last attempt is still processing. Wait a few seconds and try again. | dùng chung |  |
| 165 | rate_limited | __ADDRESS__ thao tác hơi nhanh, chờ một chút rồi thử lại giúp em nhé. | You're going a bit fast. Wait a moment and try again. | dùng chung |  |
| 166 | tier_required | Tính năng này cần nâng cấp gói, __ADDRESS__ xem các gói rồi thử lại nhé. | This feature needs a plan upgrade. See the plans and try again. | dùng chung |  |
| 167 | not_found | Không tìm thấy dữ liệu, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé. | Couldn't find that. Please check and try again. | dùng chung |  |
| 168 | invalid_status | Trạng thái hiện tại không phù hợp, __ADDRESS__ tải lại trang rồi thử lại nhé. | That isn't possible in the current status. Reload the page and try again. | dùng chung |  |
| 169 | bad_request | Thông tin gửi lên chưa đúng, __ADDRESS__ kiểm tra lại rồi thử lại giúp em nhé. | The submitted info isn't right. Please check it and try again. | dùng chung |  |
| 170 | forbidden | __ADDRESS__ không có quyền thực hiện thao tác này. | You don't have permission to do this. | dùng chung |  |
| 171 | UNKNOWN_ERROR | Có lỗi, __ADDRESS__ thử lại giúp em nhé. | Something went wrong. Please try again. | dùng chung |  |

## 10. Thêm căn: chữ chỉ có ở form mới

Route `/listings/new`, dòng 476-549. Khung, nhóm, nhãn, ảnh, mô tả, trùng căn dùng lại các mục trên. Mới: 21.

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 172 | Tiêu đề màn (route) | Đăng căn mới | New listing | app |  |
| 173 | Nút chính | Đăng căn | Post listing | app |  |
| 174 | Điền vào «Không tải được {what}» | form thêm căn | listing form | app |  |
| 175 | Ô Số điện thoại chủ nhà | Số điện thoại chủ nhà | Landlord's phone number | app |  |
| 176 | Ô Toà nhà: ví dụ | Ví dụ The Royal Sông Hàn | e.g. The Royal Sông Hàn | app |  |
| 177 | Lỗi khối ảnh khi chưa có ảnh | Cần có ít nhất 1 ảnh để đăng căn. | At least 1 photo is needed to post a listing. | app |  |
| 178 | Lỗi ô ảnh khi bấm Đăng | Thêm ít nhất 1 ảnh trước khi lưu. | Add at least 1 photo before saving. | app |  |
| 179 | Lời nhắc lúc mới mở (khối ảnh) | Thêm ít nhất 1 ảnh thì nút Đăng căn mới bật. | Add at least 1 photo to enable Post listing. | app | tên nút phải khớp khoá «Đăng căn» |
| 180 | Màn xong: tiêu đề | Đã lưu căn | Listing saved | app |  |
| 181 | Màn xong: chờ ảnh (có thẻ đậm) | Căn đang <b>chờ ảnh</b> (chưa đăng). Gửi ảnh qua bot để hoàn tất. | The listing is <b>waiting for photos</b> (not posted yet). Send the photos through the bot to finish. | app | HTML nhúng; một khoá nguyên câu |
| 182 | Màn xong: đã đăng | Căn đã được đăng. | The listing is posted. | app |  |
| 183 | Màn xong: đã lưu chưa đăng | Căn đã được lưu nhưng chưa đăng. | The listing is saved but not posted yet. | app |  |
| 184 | Màn xong: dòng điểm tin | Điểm tin hiện tại <b>{score}/100</b> | Current listing score <b>{score}/100</b> | app | khuôn có HTML |
| 185 | Màn xong: phần còn thiếu của dòng điểm |  · còn thiếu: {items} |  · missing: {items} | app | {items} = 13 tên trong `MISSING` (ảnh, giá, số điện thoại, khu vực...) + «một số thông tin khác»: mỗi tên một khoá, viết thường |
| 186 | Màn xong: nút | Thêm căn khác | Add another listing | app |  |
| 187 | Màn xong: tiêu đề bước gửi ảnh | Gửi ảnh cho bot | Send photos to the bot | app |  |
| 188 | Bước 1 | Bấm Gửi ảnh qua bot. | Tap Send photos via bot. | app | khớp chữ nút đáy bên dưới |
| 189 | Bước 2 | Gửi tất cả ảnh của căn này một lần. | Send all photos of this listing in one go. | app |  |
| 190 | Khi không có link bot | Chưa có nút Gửi ảnh qua bot. Mở chat với bot và gửi ảnh của căn này. | There's no Send photos via bot button yet. Open the bot chat and send this listing's photos. | app |  |
| 191 | Nút đáy (có link bot) | Gửi ảnh qua bot | Send photos via bot | app |  |
| 192 | Nút đáy phụ / sau khi lưu | Xem căn | View listing | app |  |

## Khoá trùng chữ mà nghĩa khác (đề xuất đổi khoá ở code)

| Khoá đang có | Nghĩa ở bảng cũ | Nghĩa ở form này | Đề xuất |
|---|---|---|---|
| «Số căn» | g5 #27 ô thông tin = Listings (số lượng căn) | ô nhập số căn hộ trong toà = Unit number | đổi chữ gốc ô nhập thành «Số căn hộ» (khoá mới = Unit number), giữ «Số căn» cho g5 |
| «Không» | g3 #119 giá trị thú cưng = No | chip nội thất «không có» = None | đổi chữ gốc chip nội thất thành «Không có» (khoá mới = None), giữ «Không» = No |
| «Hẻm / mặt tiền» | g3 #174 khoá «Hẻm/mặt tiền» (không dấu cách) = Alley / frontage | cùng nghĩa, khác dấu cách | đổi chữ gốc form cho khớp «Hẻm/mặt tiền», không thêm khoá |

## Câu cần Khanh chọn

**C1. Ba chữ gợi ý Điểm nổi bật («Gần biển», «Mới 100%», «Mới bàn giao»).** Bấm gợi ý là chữ được ghi thành dữ liệu của căn (khách Việt đọc), không phải chữ giao diện.
- A (đề xuất): chip hiện chữ Anh («Near the beach», «Brand new», «Newly handed over») nhưng bấm vào thì ghi chữ Việt gốc; cần code thêm một ánh xạ nhãn/giá trị.
- B: chip hiện chữ Anh và ghi chữ Anh (dữ liệu lẫn hai ngôn ngữ, khách Việt đọc chữ Anh).
- C: không dịch ba gợi ý (đơn giản nhất, nhưng môi giới Anh thấy ba chip tiếng Việt). Riêng «View biển» đã có khoá = Sea view.

**C2. Chip Nội thất «không có».**
- A (đề xuất): Full / Basic / None.
- B: Full / Basic / Unfurnished (khớp danh mục máy chủ «Unfurnished»).

**C3. Ô «Vào ở từ» hiển thị ngày thế nào.** Ô đang hiện dd/mm/yyyy (hàm `dateDisplay`).
- A: giữ dd/mm/yyyy, gợi ý ghi «(day/month/year)» như dòng #71 mục 3.
- B (đề xuất, theo g3 C5 B «25 Dec 2026»): hiện «25 Dec 2026» trong ô, gợi ý đổi thành «Tap to pick a date»; cần sửa hàm `dateDisplay`.

## Ghi chú code (không phải câu cần duyệt)

- **Dấu * «bắt buộc» sẽ mất khi dịch.** `forms3.js` dòng 160 tìm chữ `^bắt buộc$` trong thẻ `<em>` để đổi thành dấu `*`; khi `<em>` thành «required» thì không khớp, nhánh đó bỏ thẻ mà không vẽ dấu. Cần so bằng thuộc tính hoặc lớp, không so chữ. Tooltip dấu `*` (dòng 162) cũng phải qua `T()`.
- **Hằng cấp module phải dịch lúc vẽ**, không lúc nạp tệp: `FURN`, `BALCONY`, `HIGHLIGHT_SUGGESTIONS`, `MISSING`, `STEPS` (nhãn + aria), `DIRTY_LINE`, `MONEY_UNIT_TEXT`.
- **Chip từ danh mục: dùng bảng `broker_text` (T trên chữ Việt), không dùng trường `en` của `listing_codes.json`**, để một chữ giống nhau ở mọi màn. Hiện hai nguồn lệch: «Cho nuôi» = Allowed (bảng) so với «Pets allowed» (danh mục, lặp đúng nhãn trường «Pets allowed»); «Không nuôi» = Not allowed so với «No pets»; «đ/người/tháng» = đ/person/month so với «per person»; nội thất «Đầy đủ» = Full so với «Fully furnished».
- **Câu lỗi máy chủ có đại từ ghép** (`broker_pronoun`) và nhãn trường ở giữa câu. Hai cách: máy chủ gửi thêm mã lý do để app dựng từ khuôn; hoặc thêm 8 mẫu vào `SV_RULES` (`/^(.+) là thông tin bắt buộc\. \S+ bổ sung giúp em nhé\.$/` …) dịch nhãn bằng `T()`. Mẫu nên bắt cả «Mỗi {nhãn viết thường}», chữ viết thường phải ánh xạ ngược về nhãn.
- **Tiền:** `trieu()`/`nghin()` trong `v2/forms.js` ghép «12,5 triệu»/«500 nghìn» (dấu phẩy thập phân); bản Anh cần «12.5M»/«500K». Gợi ý dưới ô tiền ghép «triệu»/«nghìn» vào một câu; đổi thành hai khoá. Ô giá thuê nhận «14M» sẵn (bộ đọc tiền nhận `m` và `tr`).
- **`missingLine()` và `missingText()`** ghép «Thiếu»/«Còn thiếu» + số + «mục» + tên. Tên máy chủ gửi (`missing_required[].label`, 29 nhãn đã có khoá) dịch từng tên bằng `T()` rồi ghép vào khuôn; tên viết cứng trong `MISSING` (13 mục, form mới) cần khoá riêng, viết thường trong câu.
- **Nhãn «Số nhà (chỉ … thấy)»** ghép `UI.address()`: bản Anh là một khoá cố định «House number (only you can see this)».
- **Ô Mô tả:** bản nháp AI và dòng bị loại là dữ liệu môi giới, không dịch; chỉ dịch khung nút và thông báo.
- **Đồng nhất tên nút:** «Lưu thay đổi» (nút đáy Sửa căn), «Đăng căn» (nút đáy Thêm căn), «Gửi ảnh qua bot»; các câu hướng dẫn nhắc đúng tên nút ở bản Anh (Save changes / Post listing / Send photos via bot).
- **Câu «Chưa có nút Gửi ảnh qua bot…» và «Điểm tin hiện tại»** chỉ xuất hiện sau khi Thêm căn thành công; thử bằng một căn thật thiếu ảnh để chụp ảnh bản Anh của màn xong.
- **Đọc ngượng ở chữ Việt gốc** (không tự đổi): «Giống lời ra lệnh cho máy…» (mục 5), nút «Dùng» đứng một mình (mục 5), «Bắt buộc nhập» đối với «bắt buộc».
- **Kiểm trước khi code:** cột «mới» đã đối chiếu từng câu với `broker_text.py` (EN, CONSENT_EN, G4_EN, G6_EN) bằng script; không câu mới nào đã có khoá. Các bảng g2–g6 chưa nạp thì chỉ tra bằng grep.


## Bổ sung lúc code (Khanh duyệt cả, 08/12)

| Tiếng Việt | English |
|---|---|
| Liên hệ chủ nhà | Landlord contact |
| Danh sách tiện ích | Amenities |
| Toà nhà (form Thêm căn) | Building |
| Thêm (nút) | Add |
| Bấm {button} để thử lại. | Tap {button} to try again. |
| Thêm {label} | Add {label} — đề xuất viết thường: «Add amenities», «Add highlights» (bản code hiện «Add Amenities») |
| Ô ngày «Vào ở từ» khi trống | Tap to pick a date |
| Cập nhật 1 mục. | Updated 1 item. |
| Cập nhật 1 mục và ảnh. | Updated 1 item and the photos. |
| 1 ô còn trống | 1 field left empty |
| 1 ô cần sửa | 1 field needs fixing |

Tên mục thiếu (chèn giữa câu, viết thường): số điện thoại → phone number · số phòng tắm → bathrooms · thuê tối thiểu → minimum lease · diện tích → area · tên toà nhà → building name · mô tả → description · một số thông tin khác → some other info.

Còn tiếng Việt: hộp chọn ngày dùng chung (tiêu đề, «Tháng 12/2026», thứ) — dùng chung với Lịch xem, sẽ dịch trong nhóm 5.
