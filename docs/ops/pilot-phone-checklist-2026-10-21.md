# Danh sách tự thử trên điện thoại thật trước khi mời môi giới

Soạn 21/10/2026. Người thử: chủ dự án. Nguồn các cổng kiểm: `CLAUDE.md` của repo (mục "Cổng kiểm khi nộp một màn giao diện", nhóm A, B, C).

Cách dùng: mỗi dòng là một thao tác. Làm đúng thứ tự, so với chữ sau "Đúng:". Thấy khác thì ghi lại máy, phiên bản Telegram, ảnh chụp màn hình. Chưa thử xong mục nào thì chưa mời.

Nhãn: **[A]** bắt buộc, **[B]** mặc định, **[C]** chưa có nguồn, phải thử máy thật. Mục C ghi kết quả vào cột "Kết quả đo" để sau này sửa `CLAUDE.md`.

## 0. Chuẩn bị

- [ ] Máy 1: iPhone (càng có tai thỏ càng tốt). Máy 2: Android. Máy 3: Telegram Desktop (chỉ cho mục bàn phím). Ghi phiên bản Telegram của từng máy: ______ / ______ / ______.
- [ ] Một tài khoản Telegram thử, dùng làm môi giới. Một tài khoản hoặc trình duyệt khác chưa đăng nhập, đóng vai khách.
- [ ] Bot và ứng dụng đang chạy, chỉ một bản (`.\start-all.ps1`). Đường hầm có URL đang dùng. Đúng: bấm nút **Menu** của bot mở được ứng dụng; không báo lỗi chứng chỉ.
- [ ] Trong dữ liệu thử có: ít nhất 3 căn có ảnh, 2 khách (một có số điện thoại), 1 lịch xem, 1 deal. Tài khoản thử đang ở gói **Pro** (nhiều mục cần Pro). Muốn thử mục gói Free thì đổi ở Cài đặt, rồi **Gói test** (chỉ tài khoản quản trị thấy).
- [ ] Không dán token, số điện thoại thật hay tên thật vào ảnh chụp hoặc báo cáo.

## 1. Mở app lần đầu

- [ ] Máy mới, tài khoản chưa từng dùng: gõ **/start** với bot. Đúng: Linh chào, hỏi "anh hay chị", rồi hỏi số điện thoại (có nút Bỏ qua), rồi nút "Gửi tin đầu tiên".
- [ ] Gõ **/menu**. Đúng: hiện "Hôm nay" và 3 hàng nút (Dashboard; Quản lý căn + Quản lý khách; Hồ sơ + Cài đặt).
- [ ] Bấm nút **Menu** cạnh ô nhập. Đúng: ứng dụng mở, trang chính có chào, "Hôm nay" tối đa 3 dòng, và đủ 5 dòng điều hướng (Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt) **vừa một màn hình, không cuộn**. [A]
- [ ] Ở trang chính, nhìn góc trên trái. Đúng: **không** có nút Quay lại. Ứng dụng không vẽ nút Đóng hay Quay lại thứ hai. [A]
- [ ] Ứng dụng mở toàn màn hình (Telegram 8.0 trở lên). Đúng: nội dung không nằm dưới nút Đóng và tên bot của Telegram. Telegram cũ hơn 8.0: ứng dụng vẫn mở được, chỉ nới cao. [B]
- [ ] Bấm biểu tượng bánh răng của Telegram (nếu có, Telegram 7.0 trở lên). Đúng: mở **Hồ sơ**. Không có thì dòng Hồ sơ trong trang chính dùng được.

## 2. Sáng / tối và màu [A]

- [ ] Telegram đang ở **sáng**. Mở trang chính, một danh sách căn, một chi tiết căn. Đúng: nền sáng, chữ rõ; thanh đầu và vùng đáy cùng tông với nền ứng dụng, không có dải màu lạ.
- [ ] Đổi Telegram sang **tối** (Cài đặt, Giao diện) **khi đang mở ứng dụng**. Đúng: ứng dụng đổi sang tối ngay hoặc sau vài giây, không cần mở lại; thanh đầu và đáy khớp nền.
- [ ] Đổi lại sáng. Đúng: theo ngay.
- [ ] Đổi sang một theme Telegram có **màu nút khác xanh** (ví dụ cam, đỏ). Đúng: nút, chip, đường link trong ứng dụng **không đổi màu**; chỉ nền sáng/tối đổi.
- [ ] Màu trạng thái ("Còn trống", "Đã thuê", "Gấp") và màu ảnh đại diện chữ cái đầu đều đọc được ở cả hai chế độ. Đúng: chữ không chìm vào nền.
- [ ] Phông chữ: Đúng: chữ thường là Be Vietnam Pro; giá và số trông đều nét, không nhảy rộng hẹp khi đổi số. Có dấu tiếng Việt đủ, không thấy ô vuông.

## 3. Vùng an toàn và ghim đáy [A]

- [ ] iPhone có tai thỏ, **dọc**: mở một chi tiết căn. Đúng: tiêu đề không bị tai thỏ che; nút đáy không đè lên thanh vuốt Home.
- [ ] Xoay **ngang**. Đúng: chữ và nút không nằm dưới tai thỏ hoặc dưới nút Telegram ở cạnh. (Nếu xoay ngang không dùng được thì ghi lại, không chặn việc mời.)
- [ ] Android có thanh điều hướng ba nút hoặc cử chỉ. Đúng: nút đáy ở trên thanh hệ thống, không bị che.
- [ ] Mở chi tiết căn, cuộn tới cuối trang. Đúng: dòng nội dung cuối **không bị nút đáy che** ("Gửi cho khách", "Đặt lịch xem").
- [ ] Mở **Thêm căn**, cuộn tới cuối. Đúng: ô cuối cùng nhìn thấy trọn, nút **Lưu căn** nằm ghim đáy.
- [ ] Vuốt dọc trên trang để cuộn. Đúng: ứng dụng không bị vuốt đóng nhầm khi đang cuộn nội dung.

## 4. Nút đáy không bị bàn phím che [A]

Mỗi máy (iPhone, Android, Desktop) làm bốn dòng. Ghi kết quả đo vào nhóm C (mục 11).

- [ ] Mở **Thêm khách**, bấm vào ô **Tên khách**. Đúng: bàn phím lên, ô đang gõ **nhìn thấy được**, không bị bàn phím che.
- [ ] Giữ bàn phím mở. Đúng: nút **Lưu khách** nằm **trên** bàn phím hoặc ẩn hợp lý, **không** trôi giữa màn hình, không che ô đang gõ.
- [ ] Bấm ô **Số điện thoại** của khách. Đúng: bàn phím số hoặc điện thoại hiện ra.
- [ ] Mở **Thêm căn**, bấm ô **Giá thuê**. Đúng: bàn phím số; gõ "14tr" hoặc "14000000" đều được; dấu chấm gõ được.
- [ ] Chụp màn hình lúc bàn phím mở, khổ 390px hoặc máy thật, ở **Thêm căn** và **Thêm khách**. Đúng: thấy cả ô đang gõ lẫn nút Lưu, hoặc nút Lưu được giấu có chủ đích.
- [ ] Đóng bàn phím. Đúng: nút đáy về chỗ cũ.

## 5. Bốn trạng thái của mỗi màn [B]

Làm cho từng màn trong bảng: Dashboard, Quản lý căn, Chi tiết căn, Quản lý khách, Chi tiết khách, Lịch xem, Deal và hoa hồng, Trang đã chia sẻ, Hồ sơ, Cài đặt thông báo, Căn hợp với khách.

- [ ] **Đang tải**: mở màn khi mạng chậm (bật chế độ mạng yếu, hoặc tắt rồi bật Wi-Fi). Đúng: thấy khung xương cùng bố cục, không màn trắng.
- [ ] **Rỗng**: dùng tài khoản thử thứ hai không có dữ liệu. Đúng: có câu giải thích và có việc nên làm tiếp (ví dụ nút Thêm khách), không để trống trơn.
- [ ] **Lỗi mạng**: tắt dữ liệu rồi mở màn (hoặc kéo màn xuống thử lại). Đúng: báo "Không kết nối được máy chủ" và có nút **Thử lại**; bấm Thử lại sau khi bật mạng thì tải được.
- [ ] **Hết phiên (401)**: xem mục 11 (Telegram có cấp initData mới không). Đúng: báo "Phiên đã hết hạn, đóng ứng dụng rồi mở lại từ bot", **không** có nút Thử lại vô ích.
- [ ] Lưu form khi mất mạng (Thêm khách, tắt dữ liệu, bấm Lưu khách). Đúng: nội dung vừa gõ **còn nguyên**; báo lỗi mạng; bật mạng, bấm lại thì lưu được, không tạo trùng hai khách.

## 6. Số lần chạm từ trang chính [A]

Đếm từ trang chính; mỗi mục phải ≤ 2 chạm tới màn đích.

- [ ] Xem lịch xem hôm nay: Dashboard (1) → thấy ngay. Hoặc dòng "Hôm nay" (1).
- [ ] Thêm căn: Quản lý căn (1) → Thêm căn (2).
- [ ] Thêm khách: Quản lý khách (1) → Thêm khách (2).
- [ ] Xem lịch xem: Quản lý khách (1) → Lịch xem (2).
- [ ] Ghi deal: Quản lý khách (1) → Deal và hoa hồng (2).
- [ ] Trang đã chia sẻ: Quản lý căn (1) → Trang đã chia sẻ (2).
- [ ] Bài đăng sẵn / mẫu tin nhắn: Quản lý căn (1) → Bài đăng sẵn (2).
- [ ] Sửa hồ sơ, đổi cài đặt thông báo: Hồ sơ hoặc Cài đặt (1) → mục cần sửa (2).
- [ ] Việc cần ≥ 3 chạm (mở chi tiết khách → Đặt lịch xem, gửi căn...) là việc **trong** một khách/căn, không phải hành động thường dùng từ trang chính. Ghi lại nếu bạn thấy việc nào thường dùng mà quá 2 chạm.
- [ ] Không có thanh tab ở đáy, không có nút nổi tròn (FAB). Ngoài nút hành động chính ở đáy, không có thanh đáy nào khác. [A]

## 7. Nút đáy và nút Quay lại

- [ ] Vào chi tiết căn. Đúng: nút Quay lại của Telegram hiện; bấm quay về danh sách và **giữ nguyên** ô tìm, bộ lọc, vị trí cuộn.
- [ ] Chi tiết căn có đúng hai nút đáy: **Gửi cho khách** (chính) và **Đặt lịch xem** (phụ). Phông chữ nút là Be Vietnam Pro, không phải phông hệ thống. [A]
- [ ] Chi tiết khách có đúng hai nút: **Căn hợp với khách** và **Đặt lịch xem**. Khách đã huỷ: một nút **Mở lại khách**.
- [ ] Trang chính, danh sách căn, danh sách khách: **không** có nút đáy; nút Thêm nằm trong nội dung.
- [ ] Nhập dở một form (ví dụ Thêm căn), rồi bấm Quay lại. Đúng: hỏi có bỏ thay đổi chưa lưu không. Bấm đóng ứng dụng bằng nút của Telegram cũng hỏi. [B]
- [ ] Mở trình xem ảnh toàn màn hình trong chi tiết căn (bấm ảnh). Đúng: vuốt dọc không làm đóng cả ứng dụng; bấm Quay lại hoặc chạm ảnh thì đóng trình xem.
- [ ] Xoá một tin (trạng thái, Xoá tin). Đúng: có hộp xác nhận bằng hộp thoại gốc của Telegram trước khi xoá. [B]
- [ ] Rung nhẹ khi chạm nút, rung thành công khi lưu xong, rung lỗi khi lỗi. Đúng: có rung trên điện thoại (nếu máy bật rung); trình duyệt thì không lỗi gì.

## 8. Gọi điện `tel:` [C]

- [ ] Khách có số điện thoại: trong **Quản lý khách**, bấm nút gọi cạnh tên. Đúng (iOS): hiện hộp xác nhận gọi, bấm Gọi thì ra màn gọi. Đúng (Android): mở bàn phím gọi với số điền sẵn.
- [ ] Trong chi tiết khách, bấm nút **Gọi**. Cùng kết quả như trên.
- [ ] Trong chi tiết căn, bấm ô **Gọi**. Đúng: gọi số chủ nhà. Căn không có số: báo "Căn này chưa có số chủ nhà".
- [ ] Sau khi gọi xong, quay lại Telegram. Đúng: ứng dụng nhỏ **còn mở đúng màn cũ**, không tải lại từ đầu. Nếu bị đá ra, ghi lại.
- [ ] Kết quả đo: iOS ______ / Android ______ / Desktop ______ (tel: có chạy trong WebView của Telegram không).

## 9. Chia sẻ trang `/s/` cho khách [A][B]

- [ ] Mở một căn **có ảnh**, bấm **Gửi cho khách**. Đúng: Telegram mở khung chọn người nhận (hoặc ứng dụng báo đã sao chép link). Ghi nhận chọn hộp thoại nào xuất hiện.
- [ ] Gửi cho tài khoản khách. Đúng: tin có link dạng `.../s/<mã>`; đúng tên miền cố định, không còn tên miền tạm cũ.
- [ ] Trên máy khách (hoặc trình duyệt khác chưa đăng nhập), bấm link. Đúng: trang riêng mở được, **không đòi đăng nhập**, hiện ảnh, giá, thông tin căn, tên và nút liên hệ của môi giới.
- [ ] Trên trang khách, bấm nút gọi hoặc Zalo (nếu hiện). Đúng: `tel:` hoặc Zalo mở. Trang vẫn đọc tốt khi đổi sáng/tối của máy khách.
- [ ] Trên trang khách, bấm **Đặt lịch xem**, điền tên, số, ngày, gửi. Đúng: khách thấy xác nhận đã gửi.
- [ ] Về lại máy môi giới. Đúng: Linh nhắn "khách đặt lịch"; trong **Lịch xem** có buổi mới nhãn "Chờ xác nhận"; bấm **Xác nhận** thì đổi sang đã hẹn.
- [ ] Trên trang khách, bấm **Báo tin sai** (chọn một lý do, gửi). Đúng: gửi được; môi giới nhận thông báo.
- [ ] Gửi 2 căn (Căn hợp với khách, tích 2 căn, **Gửi 2 căn đã chọn**). Đúng: một link có 2 căn và nút **So sánh**. Thử gửi 5 căn: bị từ chối với câu "tối đa 4 căn".
- [ ] Quản lý căn, rồi **Trang đã chia sẻ**. Đúng: trang vừa tạo hiện số lượt xem và số lượt đặt lịch. Huỷ trang, mở lại link bằng máy khách. Đúng: báo hết hạn, không xem được.
- [ ] Gửi căn **chưa có ảnh** (trạng thái chờ bổ sung). Đúng: bị từ chối, nói cần ít nhất 1 ảnh.
- [ ] Dán link vào Zalo/Messenger. Đúng: có hiện xem trước (nếu không, ghi lại để biết).
- [ ] Ghi chú: mã nguồn gửi trang khách bằng liên kết chia sẻ của Telegram (`t.me/share/url`), không dùng `savePreparedInlineMessage` + `shareMessage` như `CLAUDE.md` mục B14. Mục thời hạn PreparedInlineMessage (nhóm C) vì vậy **không áp dụng** cho đến khi đổi mã.

## 10. Luồng bot cho người mới (đọc cả hướng dẫn cho môi giới)

Làm với tài khoản thử, theo đúng `pilot-broker-guide-2026-10-21.md`. Mỗi thao tác phải ra đúng như hướng dẫn viết.

- [ ] Dán một bài cho thuê có 2 ảnh. Đúng: Linh nhận, đợi ảnh, tóm tắt; **Đúng rồi, lưu tin** lưu được; "Đã lưu" kèm nút Nhập tiếp, Xong.
- [ ] Dán một bài không gửi ảnh. Đúng: tin ở trạng thái chờ bổ sung ảnh, không lưu hẳn. Thêm ảnh từ chi tiết thì thành tin chạy.
- [ ] Nhập căn từng bước ("Nhập từ đầu"), tới bước ảnh, gửi 3 ảnh. Đúng: Linh nhận ảnh, sang bước mô tả.
- [ ] Dán một yêu cầu khách. Đúng: tóm tắt đúng tên, ngân sách, khu vực, độ gấp. Có chỗ sai thì sửa được.
- [ ] Mở khách, **Gợi ý tin**. Đúng: danh sách căn hợp, có điểm khớp; căn không hợp số phòng không lên đầu.
- [ ] Chờ bản tin sáng (hoặc kiểm thời gian, xem dưới đây). Đúng: tin "Chào buổi sáng" tới trong khoảng 8:00 đến 11:00 giờ Việt Nam khi có việc; không tới nếu không có gì. Máy ở Calgary, người ở Việt Nam: kiểm bằng giờ Việt Nam, không đổi giờ trong đầu.
- [ ] Đặt một lịch xem sau khoảng 1 giờ 30. Đúng: có tin nhắc trước giờ xem; sau giờ xem 2 tiếng có tin hỏi phản ứng khách. Bấm Tắt loại này thì loại đó dừng.

## 11. Nhóm C: chưa có nguồn, phải đo trên máy thật

Mỗi dòng điền kết quả vào ô trống. Kết quả này là cơ sở sửa `CLAUDE.md` mục C.

- [ ] **Công thức cộng vùng an toàn và vùng an toàn của nội dung (iPhone có tai thỏ).** Mở chi tiết căn, toàn màn hình, dọc rồi ngang. Đúng: đầu trang cách mép đủ để không bị nút Đóng/tên bot của Telegram che, đáy không bị thanh Home che. Đo: khoảng trống đầu ______ px, đáy ______ px, hai cạnh khi xoay ngang ______ px. Có bị cộng đôi (khoảng trống thừa) không: ______.
- [ ] **Bàn phím che ô nhập (iOS / Android / Desktop).** Làm mục 4 trên cả ba nền. Ghi: iOS ______ / Android ______ / Desktop ______ (ô có bị che không, nút Lưu có bị đẩy lên giữa màn không).
- [ ] **`tel:` trong WebView của Telegram.** Làm mục 8. Ghi: iOS ______ / Android ______ / Desktop ______.
- [ ] **Giới hạn độ dài của `startapp`.** Tạo liên kết mở thẳng ứng dụng dạng `https://t.me/<tên bot>/<tên ứng dụng>?startapp=<mã>` rồi bấm. Thử: `startapp=dboard` (mở Dashboard), `startapp=l_<12 ký tự hex của một căn>` (mở đúng căn), `startapp=c_<12 hex>` (khách), rồi một mã dài 64 ký tự sau `l_` và một mã dài hơn. Ghi: mã dài nhất vẫn mở được ______ ký tự; quá bao nhiêu thì Telegram cắt hoặc lỗi ______. Đúng: mã không có quyền thì ứng dụng báo không tìm thấy (căn của môi giới khác không xem được).
- [ ] **Thời hạn của PreparedInlineMessage.** Hiện không áp dụng (xem ghi chú mục 9). Đúng: ghi "không áp dụng, đang dùng liên kết chia sẻ". Thay vào đó đo: link `/s/` vừa tạo mở được sau bao lâu (hạn 30 ngày ở máy chủ; chỉ cần thử hôm nay, mai và sau 3 ngày).
- [ ] **Cử chỉ vuốt cạnh để quay lại và BackButton (iOS / Android / Desktop).** Vào chi tiết căn rồi Căn hợp với khách. Vuốt từ cạnh trái vào (iOS), dùng cử chỉ Back của Android, nút mũi tên trên Desktop. Đúng: quay lại đúng một bước, không đóng cả ứng dụng, không mất ô tìm. Ghi: iOS ______ / Android ______ / Desktop ______. Thử cả khi có form chưa lưu và khi trình xem ảnh đang mở.
- [ ] **Telegram có cấp `initData` mới khi mở lại app hay không (màn hết phiên 401).** Máy chủ nhận `initData` trong 24 giờ. (1) Mở ứng dụng, để Telegram chạy nền, quay lại sau vài giờ, bấm một màn mới. Đúng: vẫn dùng được hoặc báo hết phiên rõ ràng. (2) Đóng hẳn ứng dụng rồi mở lại bằng nút Menu sau trên 24 giờ. Đúng: có phiên mới, không báo hết phiên. (3) Nếu vẫn báo hết phiên sau khi mở lại từ nút Menu, ghi lại: Telegram không cấp dữ liệu mới. Ghi: sau ______ giờ kết quả ______.

## 12. Trước khi mời

- [ ] Mọi dòng mục 1 đến 11 đã tích hoặc đã ghi lý do chưa tích.
- [ ] Lỗi tìm thấy đã báo cho người sửa, hoặc ghi vào danh sách việc.
- [ ] Điền cách liên hệ chủ dự án vào mục cuối của hướng dẫn môi giới trước khi gửi.
- [ ] Gói của môi giới thử đã đặt (Pro hoặc Free) đúng ý, vì Lịch xem, Hoa hồng, Gửi cho khách, Mẫu tin nhắn cần Pro.
- [ ] Chỉ có một bot và một webapp chạy; đường hầm có tên đang sống; nút Menu và liên kết `/s/` đều trỏ URL cố định.
