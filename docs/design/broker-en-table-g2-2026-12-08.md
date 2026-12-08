# Bảng dịch vi→en nhóm 2: trang chính `/` và Dashboard `/dashboard` (08/12/2026, bản NHÁP chờ Khanh duyệt)

Khanh duyệt 08/12: C1 Mon, 8 Dec · C2 Open requests · C3 Listings/Clients · C4 bản ngắn · C5 done
Khanh bổ sung 08/12: số phòng ngủ en là «beds» ở mọi nơi (3PN → 3 beds, 1PN → 1 bed, 3PN trở lên → 3+ beds, tóm tắt khách → «3 beds Hải Châu <15M», phòng tắm → 2 baths / 1 bath, Studio giữ); thay «BR» của bảng nhóm 1 và các ghi chú «3 beds» bên dưới.

**Câu mới cần duyệt: 72 khoá duy nhất (78 hàng đánh số, bỏ #3, #30, #74 và 3 khoá trùng) + 14 câu màn `/welcome` ở phụ lục (cùng tệp pages-hub.js, ngoài phạm vi nhóm 2).**
**Câu đã có sẵn trong EN và màn này dùng lại: 26** (Còn trống, Cài đặt, Thử lại, Không tải được {what}, dữ liệu, Phiên đã hết hạn + câu hết phiên, Hoa hồng ghi nhận, Chưa ghi deal nào trong khoảng này., 16 câu khối «Khách xem căn» H7, Đồng ý điều khoản trước {date}). Chữ giống hệt tiếng Anh (TrueNest, Dashboard, Premium) không cần dòng.

Nguồn đọc: `webapp/static/v3/pages-hub.js` (toàn bộ chữ trong tệp này hiện CHƯA bọc `T()`, trừ `consentRow` và khối H7), `v2/ui2.js` (fmtDay, tierPrompt), `v3/ui3.js`, `db/today.py`, `webapp/api.py` (`/api/today`), `db/gate.py`, `db/client_rules.py`. Giọng theo bảng nhóm 1: ngắn, kiểu app, "you" cho xưng hô, `3PN`→`3 beds`, `28tr`→`28M`.

Cột Nguồn: **app** = chữ nằm trong JS; **máy chủ** = chữ do Python dựng rồi gửi về (tra qua `UI.T`/`errorText`, chỉ cần thêm vào EN nếu câu gửi về là câu cố định; xem mục "Việc kỹ thuật cần biết" cuối tệp).

## Bảng đối chiếu (theo thứ tự xuất hiện trên màn)

### A. Trang chính `/` (từ trên xuống)

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 1 | Trang chính · lời chào lớn đầu trang | `Chào {name}` | `Hi {name}` | app | Mã đang ghép `'Chào ' + esc(first)`, phải đổi sang `T('Chào {name}', …)`. |
| 2 | Trang chính · lời chào khi chưa có tên | `Xin chào` | `Hello` | app | |
| 3 | Trang chính · ngày nhỏ bên phải lời chào (ví dụ "T2, 08/12") | `CN` `T2` `T3` `T4` `T5` `T6` `T7` | `Sun` `Mon` `Tue` `Wed` `Thu` `Fri` `Sat` | app | Không phải câu trong EN: `compactDay` thay chữ bằng `.replace`, cần một nhánh en. Xem "Câu cần Khanh chọn" C1 (dạng ngày). |
| 4 | Trang chính · dòng nổi "phí quá hạn" (chỉ khi có khoản quá 7 ngày) | `Phí cần thanh toán` | `Fees to pay` | app | |
| 5 | cùng dòng, chữ nhỏ | `{n} khoản quá hạn` | `{n} overdue` | app | Số tiền bên phải giữ dạng `1.234.000 ₫` (VNĐ không đổi). |
| 6 | Hôm nay · ô lớn, khi có việc | `việc cần xử lý hôm nay` | `to do today` | app | Số lớn đứng trước: "3 to do today". |
| 7 | Hôm nay · liên kết nhỏ khi có hơn 3 việc | `Xem tất cả` | `See all` | app | Mã tự thêm "›". |
| 8 | Hôm nay · khi không có việc | `Hôm nay chưa có việc cần xử lý.` | `Nothing to do today.` | app | |
| 9 | Hôm nay · khi chưa có căn nào (màn trống) | `Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà.` | `Add your first listing to start managing your inventory.` | app | Dòng tiêu đề của khối này là câu #8. |
| 10 | cùng khối, nút | `Thêm căn đầu tiên` | `Add your first listing` | app | Dashboard trống dùng lại nút này. |
| 11 | Hôm nay · dòng việc: tin bot đang giữ | `{n} tin chờ __ADDRESS__ xem` | `{n} items waiting for your review` | máy chủ | `db/today.py` dựng sẵn "3 tin chờ anh xem" (đã thế đại từ). Xem V1 cuối tệp. |
| 12 | cùng dòng, chữ nhỏ | `Bot đang giữ, __ADDRESS__ chọn cách xử lý` | `Held by the bot. Choose what to do.` | máy chủ | |
| 13 | Hôm nay · dòng việc: yêu cầu xem chờ chốt | `{n} yêu cầu chờ chốt` | `{n} requests to confirm` | máy chủ | |
| 14 | cùng dòng, chữ nhỏ | `Khách đã gửi giờ xem, chờ __ADDRESS__ xác nhận` | `Clients sent viewing times. Confirm them.` | máy chủ | |
| 15 | Hôm nay · dòng việc: yêu cầu liên môi giới | `{n} yêu cầu đang tìm căn` | `{n} requests looking for a home` | máy chủ | |
| 16 | cùng dòng, chữ nhỏ | `Phù hợp với căn trong danh mục cho thuê` | `They fit homes in your rental catalog` | máy chủ | |
| 17 | Hôm nay · dòng việc: tin cũ | `Tin cần làm mới` | `Listings to refresh` | máy chủ | |
| 18 | cùng dòng, chữ nhỏ | `{n} căn quá {days} ngày` | `{n} listings older than {days} days` | máy chủ | Máy chủ ghép số 14 vào chữ. |
| 19 | Hôm nay · dòng việc: căn thiếu thông tin | `{n} căn thiếu thông tin` | `{n} listings missing info` | máy chủ | |
| 20 | Hôm nay · dòng việc: khách cần theo dõi (không có tên) | `Khách cần theo dõi` | `Client to follow up` | máy chủ | Thường hiện tên khách (dữ liệu, không dịch). |
| 21 | cùng dòng, chữ nhỏ khi khách chưa có tóm tắt | `{n} ngày chưa cập nhật` | `{n} days without an update` | máy chủ | |
| 22 | Hôm nay · dòng buổi xem: tên khi thiếu | `Buổi xem` | `Viewing` | máy chủ | Dùng lại ở Dashboard (#70). |
| 23 | Hôm nay · dòng buổi xem đã quá giờ, nối sau giờ + tên căn | `Đã qua giờ hẹn` | `Past the set time` | máy chủ | Nhãn trạng thái buổi xem `_STATUS_LABELS` cũng có `Đã hẹn / Chờ xác nhận / Đã xem / Đã hủy` (dùng ở màn khác, nhóm 5). |
| 24 | Khách cần căn · đầu mục | `Khách cần căn · {n}` | `Open requests · {n}` | app | Xem C2 (tên khái niệm). Cùng khái niệm với ô số liệu Dashboard (#52). |
| 25 | cùng đầu mục, liên kết khi có hơn 3 khách | `Xem cả {n}` | `See all {n}` | app | |
| 26 | Khách cần căn · tên khi khách chưa có tên | `Khách` | `Client` | app | Cả avatar lẫn tên. |
| 27 | cùng dòng khách, ngày cập nhật | `hôm nay` | `today` | app | |
| 28 | cùng dòng khách, ngày cập nhật | `{n} ngày` | `{n}d` | app | Dùng "{n}d" để "1 days" không xảy ra; mono nhỏ nên hợp. |
| 29 | cùng dòng khách, nhãn số căn hợp | `{n} căn hợp` | `{n} matched` | app | Tránh "1 matches". |
| 30 | cùng dòng khách, dòng tóm tắt nhu cầu (vd "3PN Hải Châu <15tr") | — | — | máy chủ | **Không qua bảng:** chuỗi ghép từ dữ liệu (`client_rules.client_req_summary`: "3PN", "hoặc", "<15tr", "khoảng", "Studio"). Cần định dạng riêng ở tầng en (3 beds, <15M); xem V2. Khách không đến: `Khách không đến` → `No-show` (dòng riêng #31). |
| 31 | cùng dòng khách khi khách không đến | `Khách không đến` | `No-show` | máy chủ | `NO_SHOW_TEXT`; dùng cả ở Hôm nay. |
| 32 | Dùng thử · đầu mục (chỉ trong giai đoạn thử) | `Dùng thử` | `Trial` | app | |
| 33 | Dùng thử · dòng | `Việc cần thử` | `Things to try` | app | |
| 34 | cùng dòng, bên phải | `{done}/{total} việc` | `{done}/{total} done` | app | |
| 35 | Quản lý · đầu mục | `Quản lý` | `Manage` | app | Cũng nằm trong khung xương khi đang tải. |
| 36 | Quản lý · dòng riêng admin | `Chấm cặp danh mục` | `Review catalog pairs` | app | Chỉ admin thấy; màn quản trị không dịch, dòng này vẫn ở trang chính. Có thể bỏ khỏi bảng nếu Khanh muốn giữ Việt cho admin. |
| 37 | Quản lý · dòng | `Lịch xem` | `Viewings` | app | Cũng nhãn ô số liệu Dashboard (#54). |
| 38 | cùng dòng, bên phải | `{n} chờ chốt` | `{n} to confirm` | app | |
| 39 | Quản lý · dòng | `Quản lý căn` | `Listings` | app | Xem C3. |
| 40 | Quản lý · dòng | `Quản lý khách` | `Clients` | app | Xem C3. |
| 41 | Quản lý · dòng | `Hồ sơ` | `Profile` | app | |
| 42 | Quản lý · dòng Hồ sơ, bên phải (tên gói) | `Miễn phí` | `Free` | app | "Premium" giữ nguyên. Nằm trong object `TIER`, phải dịch lúc vẽ (T(TIER[...])). |

(Dòng "Dashboard" và "Cài đặt" của nhóm Quản lý: "Dashboard" giống hệt, "Cài đặt" đã có sẵn.)

### B. Dashboard `/dashboard` (từ trên xuống)

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| 43 | Dashboard · thanh chọn khoảng, nhãn đọc màn hình | `Khoảng thời gian` | `Time range` | app | aria-label. |
| 44 | thanh chọn khoảng, tab 1 | `Hôm nay` | `Today` | app | Dùng lại ở đầu mục "Hôm nay" (#68). |
| 45 | thanh chọn khoảng, tab 2 | `7 ngày` | `7 days` | app | |
| 46 | thanh chọn khoảng, tab 3 | `30 ngày` | `30 days` | app | |
| 47 | ô số liệu · dòng phụ dưới số tăng/giảm, tab Hôm nay | `so với hôm qua` | `vs yesterday` | app | |
| 48 | tương tự, tab 7 ngày | `so với 7 ngày trước` | `vs previous 7 days` | app | |
| 49 | tương tự, tab 30 ngày | `so với 30 ngày trước` | `vs previous 30 days` | app | |
| 50 | ô số liệu 1 · nhãn | `Căn đang đăng` | `Active listings` | app | |
| 51 | ô 1 · dòng phụ sau nhãn tăng/giảm | `căn mới` | `new listings` | app | Đọc: "+2 new listings". |
| 52 | ô số liệu 2 · nhãn | `Khách cần căn` | `Open requests` | app | Xem C2. |
| 53 | ô 2 · dòng phụ | `khách mới` | `new clients` | app | |
| 54 | ô số liệu 3 · nhãn | `Lịch xem` | `Viewings` | app | Trùng #37. |
| 55 | ô số liệu 4 · nhãn (chỉ khi có số hoa hồng) | `Hoa hồng đã chốt` | `Commission closed` | app | Khác "Hoa hồng ghi nhận" (biểu đồ cuối) đã có. |
| 56 | nhãn tăng/giảm của ô, đọc màn hình | `tăng` `giảm` `không đổi` | `up` `down` `unchanged` | app | aria-label "up +3". Bản dịch cạnh số có dấu "+/−" giữ nguyên. |
| 57 | ô số liệu · khi máy chủ cũ chưa có xu hướng: dòng phụ | `trong danh mục` | `in your catalog` | app | Nhánh dự phòng, hiện thật nếu máy chủ không gửi `trends`. |
| 58 | nhánh dự phòng | `{n} cần theo dõi` | `{n} need follow-up` | app | |
| 59 | nhánh dự phòng | `đang chờ căn` | `waiting for a home` | app | |
| 60 | nhánh dự phòng | `sắp tới` | `upcoming` | app | |
| 61 | nhánh dự phòng | `tháng này` | `this month` | app | |
| 62 | Trạng thái căn · đầu mục | `Trạng thái căn` | `Listing status` | app | |
| 63 | biểu đồ tròn · chú thích đoạn 2 | `Đang giao dịch` | `In negotiation` | app | Gộp "Đang thương lượng" + "Đã cọc". Đoạn "Còn trống" đã có. |
| 64 | chú thích đoạn 3 | `Đã cho thuê` | `Rented` | app | Khác khóa "Đã thuê" đã có nhưng cùng chữ Anh. |
| 65 | chú thích đoạn 4 | `Chưa đăng / hết hạn` | `Not posted / expired` | app | |
| 66 | biểu đồ tròn · chữ giữa dưới số | `căn` | `listings` | app | |
| 67 | biểu đồ tròn · mô tả đọc màn hình | `{n} căn` | `{n} listings` | app | Mã đang ghép `total + ' căn'`. |
| 68 | Hôm nay (Dashboard) · đầu mục | `Hôm nay` | `Today` | app | Trùng #44. |
| 69 | Hôm nay (Dashboard) · khi không có buổi xem | `Hôm nay chưa có buổi xem nào.` | `No viewings today.` | app | |
| 70 | Hôm nay (Dashboard) · tên khi buổi xem thiếu tên khách | `Buổi xem` | `Viewing` | app | Trùng #22. |
| 71 | Biểu đồ hoa hồng · mô tả đọc màn hình | `Hoa hồng ghi nhận theo cột, tổng {total}` | `Commission recorded per period, total {total}` | app | Tiêu đề biểu đồ và câu "chưa ghi deal" đã có sẵn. |
| 72 | Dashboard trống (chưa có căn/lịch) · tiêu đề | `Chưa có số liệu` | `No numbers yet` | app | |
| 73 | cùng màn trống · nội dung | `Số liệu sẽ hiện khi __ADDRESS__ có căn hoặc lịch xem.` | `Numbers will show once you have listings or viewings.` | app | Mã nối `UI.address()`, phải đổi sang chuỗi có `__ADDRESS__`. Nút "Thêm căn đầu tiên" = #10. |
| 74 | Dashboard lỗi mạng · tiêu đề | `Không tải được dashboard` | (dùng câu có sẵn `Không tải được {what}` với `what`=dashboard) | app | Mã hiện viết nguyên câu Việt trong `U3.failure(...)`, sửa thành `T('Không tải được {what}', {what:'dashboard'})`; không thêm câu mới. Đếm 0. |
| 75 | Dashboard bị khóa với gói Free · tiêu đề | `Cần gói Premium` | `Premium plan required` | app | `tierPrompt` ghép `'Cần gói ' + need`, đổi sang `T('Cần gói {plan}')`. |
| 76 | cùng khối khi không rõ gói | `Cần nâng cấp gói` | `Upgrade required` | app | |
| 77 | cùng khối · nội dung (câu từ chối của máy chủ) | `Thống kê Dashboard cần gói Premium.` | `Dashboard statistics need the Premium plan.` | máy chủ | `db/gate.py` ghép từ tên tính năng + gói; chỉ thêm vào EN, không sửa máy chủ (đi qua `errorText`). |
| 78 | cùng khối · nút | `Xem các gói` | `See plans` | app | |

**Đếm:** 78 hàng. Không tính là câu mới: #3 (dạng ngày, làm bằng mã), #30 (chuỗi ghép từ dữ liệu, không qua bảng), #74 (dùng câu có sẵn). Ba khoá trùng nhau (#68 = #44, #70 = #22, #54 = #37). Còn **72 khoá mới duy nhất** để thêm vào `EN`.

## Phụ lục: màn `/welcome` (cùng tệp pages-hub.js, ngoài phạm vi nhóm 2, soạn sẵn)

Hiện cho môi giới chưa đăng ký; trang chính cũng dùng thẻ chào mừng thu nhỏ (W1–W3).

| # | Chỗ hiện | Tiếng Việt | English | Nguồn | Ghi chú |
|---|---|---|---|---|---|
| W1 | Trang chính khi chưa đăng ký · tiêu đề thẻ; `/welcome` · tiêu đề lớn | `Chào mừng đến TrueNest` | `Welcome to TrueNest` | app | |
| W2 | thẻ trang chính, nội dung | `Mở chat bot để bắt đầu tài khoản môi giới.` | `Open the bot chat to start your agent account.` | app | |
| W3 | thẻ trang chính, nút | `Mở chat bot` | `Open bot chat` | app | |
| W4 | `/welcome` · tiêu đề tab | `Chào mừng` | `Welcome` | app | |
| W5 | `/welcome` · câu giới thiệu | `Gửi tin căn cho bot, app tự sắp xếp. Ba bước là xong.` | `Send listings to the bot and the app sorts them. Three steps and you're done.` | app | |
| W6 | bước 1 | `Gửi tin căn đầu tiên` | `Send your first listing` | app | |
| W7 | bước 1, phụ | `Chuyển tiếp tin Zalo hoặc Facebook cho bot` | `Forward a Zalo or Facebook post to the bot` | app | |
| W8 | bước 2 | `Thêm khách cần căn` | `Add a client looking for a home` | app | |
| W9 | bước 2, phụ | `Ngân sách, khu vực, số phòng` | `Budget, area, bedrooms` | app | |
| W10 | bước 3 | `Gửi căn hợp cho khách` | `Send matching homes to the client` | app | |
| W11 | bước 3, phụ | `Bot gợi ý, chọn rồi gửi` | `The bot suggests, you pick and send` | app | |
| W12 | nút đáy | `Đăng căn đầu tiên` / `Để sau` | `Post your first listing` / `Later` | app | Hai nút, tính 1 câu mỗi nút (gộp một dòng ở đây; lỗi tải `màn chào` → `welcome screen`). |

## Câu cần Khanh chọn

**C1. Dạng ngày ở lời chào (và mọi chỗ có thứ + ngày).** Thứ đã chọn là `Mon` … `Sun`. Phần ngày:
- A: `Mon, 08/12` (giữ ngày/tháng như tiếng Việt, đồng nhất với dd/mm ở biểu đồ hoa hồng)
- B: `Mon, 8 Dec` (dễ đọc cho người nước ngoài, dd/mm có thể bị đọc nhầm kiểu Mỹ)
Đề xuất B nếu môi giới en là người nước ngoài; A nếu giữ đồng bộ. Biểu đồ cột vẫn dd/mm cả hai ngôn ngữ trừ khi Khanh chọn B.

**C2. Tên khái niệm "Khách cần căn".** Hiện xuất hiện ở đầu mục trang chính (#24) và ô số liệu Dashboard (#52).
- A: `Clients looking` (ngắn, vừa ô số liệu)
- B: `Clients needing a home` (sát nghĩa, dài hơn, có thể vỡ dòng ở ô 2 cột 390px)
Đề xuất A; nếu chọn B thì ô số liệu cần đo lại độ dài.

**C3. Dòng điều hướng "Quản lý căn" và "Quản lý khách".**
- A: `Listings` / `Clients` (ngắn, như tên tab; đầu mục "Manage" đã nói nghĩa quản lý)
- B: `Manage listings` / `Manage clients` (giữ nguyên nghĩa tiếng Việt, đứng dưới đầu mục "Manage" thì lặp từ)
Đề xuất A.

**C4. Hàng #14 và #12, giọng câu.** Phương án 1 (đang soạn) bám sát câu Việt; phương án 2 ngắn hơn: #12 `Held by the bot. Choose what to do.` / #14 `Clients sent viewing times. Confirm them.` Câu Việt dài, chọn 2 nếu muốn dòng phụ vừa một hàng ở 390px.

**C5. Hàng #34 `{done}/{total} done` hay `{done}/{total} tasks`.** `tasks` giữ "việc" nhưng dài; `done` đọc ngắn, ngầm hiểu hoàn thành. Đề xuất `done`.

## Việc kỹ thuật cần biết (không đổi bảng, chỉ để người code nhóm 2 xử lý)

- **V1. Chữ máy chủ đã thế đại từ và số vào câu.** `db/today.py` dựng sẵn "3 tin chờ anh xem", "Khách đã gửi giờ xem, chờ chị xác nhận", "5 căn quá 14 ngày"... Bảng EN khoá bằng câu Việt có `{n}` / `__ADDRESS__`, nên không khớp được chuỗi đã thế. Hai cách: (a) máy chủ gửi thêm trường mã (`label_key`, `sub_key`, `args`) cho mỗi `today_items`, app dịch theo mã; (b) máy chủ giữ nguyên nhưng gửi câu mẫu có `__ADDRESS__`/`{n}` và `args`. Phải chọn trước khi code hàng #11–#23. Hàng #17–#19 và #22–#23 không có đại từ nhưng vẫn có số.
- **V2. Tóm tắt nhu cầu khách** (`db/client_rules.client_req_summary`, hàng #30) ghép từ dữ liệu ("3PN Hải Châu <15tr", "hoặc", "khoảng"). Không dịch bằng bảng; cần hàm định dạng ở tầng en (3PN→3 beds, tr→M, hoặc→or, khoảng→~), cùng nhóm hàm với `millions()`. Không bọc.
- **V3. Không bọc để so sánh dữ liệu:** `v.status !== 'cancelled'`, `item.kind === 'viewing'`, khoá `TODAY_ICONS`, `RANGES[i][0]` (`today/7d/30d` dùng làm khoá và `data-range`), `tr.fee`, `h.kind`, `status_counts.negotiating` ... đều là khoá dữ liệu, KHÔNG dịch. Chỉ dịch nhãn hiển thị `RANGES[i][1]`, `RANGES[i][2]` và `TIER[...]` lúc vẽ.
- **V4. Các chuỗi ghép đang chưa bọc** cần đổi dạng `T('…{x}…', {x:…})`: #1, #5, #24, #25, #28, #29, #34, #38, #58, #67, #71, #73, #75.
- **V5. Mốc 14 ngày** trong #18 là `REFRESH_AFTER_DAYS` (hiện 14); chữ Anh dùng `{days}` để không cứng số.
