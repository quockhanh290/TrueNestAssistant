# AUDIT5 - kiểm lại UI mini app phía môi giới (10/11/2026, chỉ đọc + chụp)

Phạm vi: 37 màn phía môi giới (webapp/static/v2), 390x844, sáng + tối, 4 trạng thái (có dữ liệu, tải, lỗi mạng, 401), thêm ảnh bàn phím (viewport 500px + focus ô nhập) cho 8 form.
Ảnh: `.coord/audit5/shots4/` (386 tệp, tên `<màn>-<trạng thái>-<scheme>.png`; `-full-` = cả trang; `-kbd-` = bàn phím mở). Bảng ghép 5-6 ô mỗi màn: `.coord/audit5/sheets/<màn>.png` (thứ tự: có dữ liệu sáng | tối | tải | lỗi mạng | 401 | bàn phím).
Dữ liệu mẫu mới (DB riêng, không đụng broker_bot.db): căn status submitted/draft/rented, 3 căn có ảnh thật (/media), tên toà dài, giá 85tr, khách tên dài, 5 khách, 1 lịch chờ theo buổi sáng đúng giờ hợp lệ đầu (09:00 ngày mai), 2 lịch đã hẹn, 2 deal, 1 mẫu tin.

## Trung thực về mức đã xem
- Mở tận mắt: 8 ảnh lẻ + 19 bảng ghép = 27 tệp, khoảng 105 ô ảnh. Màn đã xem: hub, listings, listing-detail (+full), dashboard, clients, client-detail, listing-new, listing-edit, client-edit, viewing-new, viewings, send-clients, matches, settings, profile, profile-upgrade, deals, tools-templates, tools-marketing, canxem, listing-post, admin.
- CHƯA xem bằng mắt (chỉ quét DOM: tràn ngang, chuỗi lạ, phông, văn bản từng trạng thái): welcome, listing-detail-nophoto, listing-clients, client-new, deal-new, deals/:id, shares, xbroker, profile-edit, profile-notif, settings-post, send-review, tools, template-new, help, admin-log, viewing-new bàn phím dark. Ảnh tối chỉ chụp trạng thái có dữ liệu cho mọi màn; trạng thái tải/lỗi/401 bản tối chỉ chụp 5 màn (hub, listings, listing-detail, client-detail, listing-new).
- Lần chạy đầu của chính lượt này có lỗi script (route nhận 2 tham số nên ba trạng thái tải/lỗi/401 không bị chặn, ảnh giống hệt trạng thái có dữ liệu); đã phát hiện qua bảng ghép và chụp lại; ảnh cuối là bản đúng (so văn bản từng trạng thái với trạng thái có dữ liệu: khác nhau, trừ màn tĩnh settings/help/send-review/template-new).
- Màn /admin: chế độ demo không qua được xác thực ký nên chỉ thấy trạng thái 401, không đánh giá được màn thật (giới hạn công cụ, không phải lỗi giao diện).

## Bảng màn x mục (a-g)
Chú giải: ĐẠT / LỖI(số) / - chưa xem mắt, chỉ DOM. (e) màu: grep hex ngoài tokens.css = 0 kết quả; grep window.Telegram/location/fetch ngoài platform.js, api2.js = 0 (đạt toàn bộ). Phông: computed font-family chỉ gồm Be Vietnam Pro, Space Grotesk, JetBrains Mono trên mọi màn (đạt toàn bộ). Quét chuỗi undefined/null/NaN/[object/Invalid Date và từ tiếng Anh lạ trên mọi màn và mọi trạng thái: 0 kết quả (đạt). Tràn ngang trang (scrollWidth > innerWidth): 0 màn. (g) xem bảng đếm chạm riêng.

| Màn | a khung đầu | b hành động/nút đáy | c kiểu dòng | d hub | f cắt/tràn/lạ | Ảnh |
|---|---|---|---|---|---|---|
| hub | ĐẠT | ĐẠT (không nút đáy) | ĐẠT | ĐẠT (3+3+5, vừa màn) | LỖI(L3) dòng khách bị cắt "2 c..." | sheets/hub.png |
| listings | ĐẠT | ĐẠT | LỖI(L5) 4 hàng chữ + "?" | - | LỖI(L5) | sheets/listings.png |
| listing-detail | ĐẠT (giá+địa chỉ+liên hệ) | ĐẠT 2 nút | - | - | nhỏ(L7) "Chủ nhà - Chưa có" | sheets/listing-detail.png, shots4/listing-detail-full-light.png |
| clients | ĐẠT | ĐẠT | LỖI(L4) tên dài chen huy hiệu | - | LỖI(L4) | shots4/clients-ok-light.png |
| client-detail | ĐẠT | ĐẠT 2 nút | - | - | nhỏ(L8) ghi chú lặp (dữ liệu mẫu) | shots4/client-detail-ok-light.png |
| matches | ĐẠT | ĐẠT (nút đáy chỉ hiện khi chọn) | ĐẠT | - | ĐẠT | sheets/matches.png |
| send-clients | ĐẠT | ĐẠT | dòng chỉ tên (màn chọn) | - | ĐẠT | sheets/send-clients.png |
| viewings | ĐẠT | thẻ có 3 nút/lịch (màn quản lý, không phải danh sách căn/khách) | - | - | ĐẠT | sheets/viewings.png |
| dashboard | ĐẠT | - | - | - | ĐẠT | shots4/dashboard-ok-light.png |
| deals | ĐẠT | ĐẠT | LỖI(L6) tiêu đề dòng "Giao dịch" trùng, "0tr" nhìn như "Otr" | - | LỖI(L6) | sheets/deals.png |
| listing-new / listing-edit | ĐẠT | ĐẠT: 1 nút, rộng hết khung, ẩn khi focus (ảnh kbd) | - | - | nhỏ(L2) dòng "Ảnh căn x/20" tràn 26px | sheets/listing-new.png, listing-edit.png |
| client-edit / viewing-new | ĐẠT | ĐẠT, ẩn khi focus | - | - | ĐẠT | sheets/client-edit.png, viewing-new.png |
| listing-post | ĐẠT | ĐẠT 1 nút | - | - | LỖI(L1) lỗi mạng/401 vẫn hiện thẻ ngôn ngữ "chưa có" | sheets/listing-post.png |
| tools-templates | ĐẠT | - | dòng có nút Sao chép (đã duyệt 08/11) | - | ĐẠT | sheets/tools-templates.png |
| tools-marketing | ĐẠT | - | LỖI(L9) mỗi dòng có hàng nút Tạo bài đăng | - | ĐẠT | sheets/tools-marketing.png |
| canxem, profile, profile-upgrade, settings | ĐẠT | ĐẠT | ĐẠT | - | ĐẠT | sheets/canxem.png, profile.png, profile-upgrade.png, settings.png |
| admin | - | - | - | - | demo chỉ ra 401; nút Thử lại màu đặc khác các màn khác (L10) | sheets/admin.png |
| client-new, deal-new, profile-edit, template-new | - (DOM: không tràn, không chuỗi lạ; kbd: nút đáy ẩn) | - | - | - | - | sheets/<màn>.png |
| welcome, shares, xbroker, send-review, tools, help, settings-post, profile-notif, admin-log, listing-clients, listing-detail-nophoto, deals/:id | - (DOM sạch) | - | - | - | - | sheets/<màn>.png |

## Lỗi (giao diện thật, trừ khi ghi "dữ liệu mẫu")
Chặn: không có.
Nên sửa:
- L1 listing-post: lỗi mạng và 401 vẫn hiện hàng thẻ ngôn ngữ "chưa có" cạnh khối lỗi (sheets/listing-post.png ô 4, 5). Trạng thái lỗi phải thay cả thẻ.
- L3 hub: dòng khách đầu "2 c..." bị cắt (huy hiệu số căn hợp bị ellipsis; scan DOM: SPAN.tn-bd sw58/cw31) (shots4/hub-ok-light.png).
- L4 clients: khách tên dài (Nguyễn Hoàng Phương Thảo Vy) làm tên 2 dòng + phụ đề 3 dòng + hai huy hiệu "Gấp/Mới" chen cột phải, dòng cao gấp đôi (shots4/clients-ok-light.png).
- L5 listings: dòng căn có 4 hàng chữ (tên, thông số, khu+trạng thái, "Chưa có tiện ích"), thông số thiếu hiện "?" ba chỗ; chuẩn là 3 hàng (shots4/listings-ok-light.png). Phần "?" có thể do dữ liệu mẫu thiếu phòng tắm, nhưng hàng "Chưa có tiện ích" luôn hiện.
- L6 deals: hai dòng đều tiêu đề "Giao dịch" (không có tên khách dù deal gắn khách Anna Smith / Bảo Trân), phụ đề lặp "Studio - Studio Hoàng Văn Thụ"; số "0tr" trong Space Grotesk nhìn như chữ "O" (sheets/deals.png). Cần xác minh lại bằng dữ liệu thật trước khi sửa.
Nhỏ:
- L2 listing-new/edit: khối "Ảnh căn x/20" rộng 384 trong khung 358 (tràn 26px, nằm trong thẻ, không gây cuộn ngang) + input file ẩn r=400.
- L7 listing-detail: hàng "Chủ nhà - Chưa có" là chữ trơn không có hành động, lệch kiểu hàng bên dưới.
- L8 client-detail: khối Ghi chú lặp y nguyên chuỗi yêu cầu (có thể do dữ liệu mẫu, requirements_raw).
- L9 tools-marketing: mỗi dòng căn có hàng nút "Tạo bài đăng" (ngoài ngoại lệ đã duyệt; CLAUDE.md cấm hàng nút ở danh sách căn).
- L10 admin/lỗi mạng: nút Thử lại màu đặc, các màn khác dùng nút nhạt.
- L11 listings lỗi mạng/401: bộ lọc và "Chọn để gửi" vẫn bấm được cạnh khối lỗi.
- L12 màn con trên trình duyệt vẽ "Trang trước" (chỉ ngoài Telegram, theo thiết kế dự phòng; không tính lỗi).
Lỗi dữ liệu mẫu (không phải giao diện): tên toà "Sơn Trà Ocean View" lưu thành "Son Tra Ocean View" (chuẩn hoá lúc ghi, đúng luật bỏ dấu địa danh); hai căn thành "Đã thuê" do deal tạo; ngày/giờ hôm nay T3 10/11.

## Bảng đếm chạm (từ trang chính, đếm tới màn bắt đầu hành động; đo bằng DOM)
| Hành động | Đường đi | Chạm | Kết luận |
|---|---|---|---|
| Gọi khách | Quản lý khách -> nút Gọi trên dòng khách | 2 | ĐẠT |
| Gọi chủ căn | Quản lý căn -> căn -> icon điện thoại "Số trong tin" | 2 (màn bắt đầu) | ĐẠT |
| Gửi khách (nhiều căn) | Quản lý căn -> "Chọn để gửi" (chế độ chọn) | 2 | ĐẠT |
| Gửi khách (một căn) | Quản lý căn -> căn -> "Gửi cho khách" | 2 tới nút, 3 tới màn Chọn khách | ĐẠT (nút ở chi tiết) |
| Thêm căn | Quản lý căn -> "Thêm căn" | 2 | ĐẠT |
| Thêm khách | Quản lý khách -> "Thêm khách" | 2 | ĐẠT |
| Chốt lịch (Xác nhận) | Quản lý khách -> "Lịch xem" -> nút Xác nhận trên thẻ | 2 | ĐẠT |
| Sửa giá | Quản lý căn -> căn -> "Sửa thông tin" (mở form sửa); hàng "Giá thuê" ở chi tiết không có mũi tên, không sửa tại chỗ | 3 | VƯỢT (chưa xác nhận có ngoại lệ trong bản đồ trang) |
| Đánh dấu đã thuê | Quản lý căn -> căn -> chip trạng thái (data-act=status) | 2 (màn bắt đầu) | ĐẠT |
| Bài đăng sẵn / Mẫu tin | hub -> Quản lý căn -> tab Bài đăng | 2 | ĐẠT |

## Bổ sung (AUDIT5b, 10/11/2026) - chỉ đọc + chụp, không sửa code

### Độ phủ sau lượt này
- Đã xem tận mắt bằng bảng ghép `sheets/`: welcome, shares, xbroker, send-review, tools, help, settings-post, profile-notif, profile-edit, client-new, deal-new, template-new, listing-clients, listing-detail-nophoto, admin-log, admin thật. Ngoài ra đã xem lại các màn trước. Tổng 36/37 màn đã xem bằng mắt. Chưa chụp được: `deals/:id` (mẫu thử chưa dựng được đường vào ổn định) - ghi là chưa kiểm.
- send-review chỉ chụp được trạng thái rỗng ("Chưa chọn căn nào"), chưa có ảnh trạng thái có dữ liệu.
- Trạng thái tải / lỗi mạng / 401 bản TỐI: đã chụp và xem đủ các màn còn thiếu (`sheets/dark-states-1..5.png`, cộng 5 màn đã có). Cả ba trạng thái đều đọc được, tương phản ổn, có nút "Thử lại" ở lỗi mạng, khoá + hướng dẫn mở lại từ bot ở 401. Không thấy lỗi riêng của giao diện tối.

### /admin
- Dựng được phiên admin hợp lệ trong máy chủ thử: BOT_TOKEN giả, ADMIN_TELEGRAM_ID=7401, bỏ WEBAPP_DEV, initData ký HMAC đúng cách máy chủ kiểm, gắn qua header `X-Telegram-Init-Data`. Script: `C:\tmp\audit5\admin.py`.
- Đã chụp thật `/v2/admin` và `/v2/admin/log`, sáng + tối (`shots4/admin-real-*.png`, `admin-log-real-*.png`, `sheets/admin-real.png`). Hiển thị đúng danh sách gom nhóm bo góc, icon nét, chữ phụ, không tràn ngang, tối khớp token. Không thấy lỗi mới.

### Phát hiện mới
- L12 (vừa) - Màn "Căn hợp với khách" ở chi tiết căn (`listing-clients`): dòng phụ có chữ tiếng Anh lọt ra ("urgent") giữa giao diện tiếng Việt. Nên đi qua bảng chữ.
- L13 (nhẹ) - `welcome` ở trạng thái đang tải hiện ba thẻ trắng/xám trống giống thanh chờ, không có dáng nội dung; nhìn như lỗi hơn là đang tải (ảnh `sheets/dark-states-1.png`, hàng 1 ô 4).
- L14 (nhẹ) - `profile-notif` còn loại thông báo "Sắp hết lượt thử miễn phí" (và nhắc "trước khi hết lượt thử miễn phí") dù gói đã đổi sang Free không giới hạn gửi + thử 14 ngày (quyết 30/10, 08/11). Chữ lỗi thời (ảnh `sheets/dark-states-3.png`, hàng 2 cuối).
- L15 (nhẹ) - `deal-new` khi lỗi mạng vẫn giữ nút đáy "Lưu hoa hồng" đang bật, còn nút ở trạng thái 401 cũng vậy (ảnh `sheets/dark-states-3.png`, hàng 1 giữa); bấm sẽ lại gọi API chắc chắn lỗi. Nên khoá nút hoặc ẩn khi chưa có dữ liệu.

Nhãn: L12-L15 là lỗi giao diện thật (không phải dữ liệu mẫu), đã xác minh bằng ảnh. Không có lỗi mức cao mới.
