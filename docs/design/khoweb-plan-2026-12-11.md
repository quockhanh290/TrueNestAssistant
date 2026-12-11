# Kế hoạch: khách hẹn xem nhà ngay trên trang kho (/kho) — bản cho Khanh đọc sáng 12/12

Viết 11/12/2026. Chưa có dòng code nào cho việc này. Chi tiết từng câu hỏi, hiện trạng code và số đo nằm ở
`docs/design/khoweb-booking-questions-2026-12-11.md`; tệp này chỉ gom cái cần đọc để quyết.

## 1. Đã chốt (Khanh 11/12)

| # | Câu hỏi | Đã chốt |
|---|---|---|
| 1 | Căn nhiều môi giới cùng đăng | Gửi cho tất cả; ghi rõ khách muốn xem ở giá tốt nhất giữa các môi giới; ai xác nhận giờ trước thì được |
| 1b | «Ưu tiên premium» | Báo trước vài giây: Môi giới sáng lập nhận trước, Premium sau N giây, Free sau 2N giây; N là ô Quản trị, đang 5 giây |
| 2 | Khách web xác thực | Không đăng nhập, như /m/ (tên, số, kênh liên lạc) + ô email không bắt buộc |
| 3 | Liên lạc | Bước 1: môi giới tự liên lạc qua kênh khách chọn. Chat trên web là **bước 2** |
| 4 | Chống spam | Luật /m/ + trần theo số điện thoại + ô bẫy ẩn + đánh dấu số «không đến» |
| 5 | Phí | Lịch đặt từ /kho ghi «TrueNest giới thiệu» như bot kho |
| 6 | Số môi giới trên /kho | Giấu tới khi chốt giờ |
| 7 | Hẹn nhiều căn nhiều môi giới | Một buổi chung, tách thành một lịch cho mỗi môi giới |
| 8 | Khách web và khách Telegram cùng số | Không tự gộp |

**Bước 1 = form đặt lịch trên /kho theo đúng 8 điểm trên, chưa có chat.** Làm được ngay khi Khanh duyệt câu 1c
và mẫu màn đặt lịch (chưa vẽ; vẽ sau khi chốt 1c).

## 2. Cần Khanh quyết: câu bot báo môi giới (1c)

Tin bot gửi môi giới hiện chỉ có tiếng Việt. Đặt cạnh nhau, ví dụ căn có 3 môi giới, khách xin xem ở 9 triệu:

| | Câu đang chạy | Câu đề xuất |
|---|---|---|
| Đầu tin | «Khách muốn xem căn Hồ Nghinh 2PN của anh. Giá thấp nhất anh đã đăng cho căn này là 9 triệu. Nếu nhận thì nhận khách này ở giá 9 triệu. Không theo được giá thì bỏ qua.» | «Khách muốn xem căn Hồ Nghinh 2PN của anh. Căn này có 2 môi giới khác cùng đăng; khách muốn xem ở mức giá 9 triệu. Nếu nhận thì nhận khách này ở giá 9 triệu. Không theo được giá thì bỏ qua.» |
| Dòng kèm, chỉ khi có người rẻ hơn | «Giá thấp nhất trên thị trường cho căn này hiện là {giá}.» (chỉ hiện khi sau lúc khách xin có người đăng rẻ hơn) hoặc «Các môi giới khác đang đăng căn này ở mức giá khách xin.» (cố ý không ghi số) | Bỏ dòng này; câu đầu đã nói |
| Tin nhiều căn, mỗi dòng | «1. Hồ Nghinh 2PN: 9 triệu, giá thấp nhất anh đã đăng.» | «1. Hồ Nghinh 2PN: khách muốn xem ở 9 triệu, 2 môi giới khác cùng đăng.» |
| Căn chỉ một môi giới | — | Giữ câu đang chạy |

Đổi những gì:
- Thêm **số môi giới khác** cùng đăng. Hiện không câu nào nói số này.
- Nói giá theo phía khách: «khách muốn xem ở mức giá», thay cho «giá thấp nhất anh đã đăng».
- **Bỏ luật cũ «không lộ giá khách xin»** (luật kho câu 79 + 64/65): câu mới luôn ghi số.

Giá ghi trong câu = giá môi giới nhận khách theo luật đang chạy: thấp nhất trong giá khách xin, giá thấp nhất họ
đã đăng lúc khách xin, và giá của họ bây giờ. Không đổi cách tính.

**Đề xuất:** duyệt câu mới. Lý do: đúng hai ý Khanh nêu; môi giới biết mình đang cạnh tranh với mấy người nên trả
lời nhanh hơn. Cái mất: môi giới biết giá khách xin ngay cả khi người khác rẻ hơn mình.
Chưa quyết thay Khanh; câu chỉ đổi sau khi Khanh duyệt nguyên văn.

## 3. Bước 2: chat trên web — khách dùng nhiều luồng thế nào

Khanh 11/12: «Mỗi môi giới 1 luồng nhưng khách làm sao chat nhiều luồng dc».

### 3.1 Khách thấy gì

Ảnh nháp 390px, dùng màu và phông của /kho, chưa phải code thật: `ui/khoweb-chat-2026-12-11/`.

**Trang «Tin nhắn»** (`01-tin-nhan.png`): danh sách kiểu chat Telegram, mỗi môi giới một dòng.
- Mỗi dòng: chữ cái đầu tên môi giới, tên, căn (hoặc «2 căn · Sơn Trà»), giờ xem nếu đã chốt, tin cuối, số tin
  chưa đọc.
- Hai nhóm: «Đã chốt giờ xem» trên, «Đang chờ môi giới xác nhận» dưới. Dòng đang chờ có nhãn «Số điện thoại hai
  bên ẩn tới khi chốt giờ».
- Luồng bị đóng vì môi giới khác đã chốt cùng căn thì mờ đi, ghi «Đã đóng: khách chốt lịch với môi giới khác».
- Mở trang này từ: nút «Tin nhắn» trên đầu /kho (có số chưa đọc), trang trạng thái lịch, và link trong email.

**Một luồng** (`02-luong.png`):
- Đầu luồng: tên môi giới, các căn của luồng kèm giá.
- Khi môi giới chốt giờ, giữa luồng hiện một dòng hệ thống: giờ xem và số điện thoại hai bên.
- Ô nhập ghim đáy.

**Chuyển giữa các luồng trên điện thoại:** luôn chỉ mở một luồng một lúc, cả màn hình. Chạm «‹» để về danh sách.
- Nút «‹» mang số tin chưa đọc ở **các luồng khác**: ảnh mẫu là «‹ 1».
- Tin mới tới ở luồng khác: hiện **thanh báo** dưới thanh đầu, có tên môi giới, đầu tin và «Mở ›». Thanh tự ẩn
  sau 5 giây; chạm để chuyển thẳng sang luồng đó.
- Tiêu đề tab trình duyệt ghi «(3) Tin nhắn» để khách thấy khi đang ở tab khác.

### 3.2 Email nhắc: gom hay tách

**Đề xuất: gom.** Mỗi khách nhận tối đa **1 email mỗi 24 giờ**, liệt kê mọi luồng có tin chưa đọc: tên môi giới,
căn, số tin. Một nút «Mở tin nhắn» dẫn tới trang danh sách (`03-email.png`).
- Email không chứa nội dung tin, không chứa số điện thoại.
- Email đầu tiên gửi khi có tin chưa đọc quá 30 phút.
- Link dùng được 7 ngày. Có dòng «Không nhận email nhắc nữa».
- Tách mỗi luồng một thư thì khách 3 môi giới có thể nhận 3 thư một lúc. Dễ bị đánh dấu thư rác, làm hỏng uy tín
  tên miền truenest.vn.

Điều kiện trước khi gửi được email:
- **Code hiện không có đường gửi email nào** (đã tìm: không SMTP, không dịch vụ thư).
- Khanh phải chọn dịch vụ gửi thư, tạo tài khoản, thêm bản ghi SPF/DKIM/DMARC cho truenest.vn.
- Email đầu tiên là thư xác nhận; khách chưa bấm xác nhận thì không gửi thư nhắc, để không ai dùng TrueNest gửi
  thư tới email người khác.
- **Đổi quyết định câu 2:** email không còn «chỉ để môi giới liên lạc», TrueNest cũng gửi thư nhắc. Bước 1 email
  vẫn không bắt buộc; muốn dùng chat thì phải có email.

### 3.3 Luồng mở từ lúc nào

| | A. Mở khi môi giới chốt giờ (đề xuất) | B. Mở ngay khi khách gửi lịch |
|---|---|---|
| Số luồng cùng lúc | Bằng số môi giới đã chốt (thường 1–2) | Bằng số môi giới nhận lời mời; căn 3 môi giới cùng đăng là 3 luồng cho một căn |
| Che số trong tin | Không cần: số đã hiện khi chốt | Phải che số, link, Zalo, @ cả hai chiều tới khi chốt |
| Cạnh tranh trong chat | Không: mỗi căn chỉ còn một môi giới | Có: các môi giới có thể dùng chat để giành khách, hạ giá trong tin |
| Khi môi giới khác chốt | Không xảy ra | Các luồng kia đóng, có dòng báo |
| Khách hỏi trước khi chốt | Dùng «Hỏi thêm về căn» đang chạy trên /s/ (hỏi–đáp, chưa phải chat) | Chat được ngay |
| Công, ước lượng thô | 2–3 lượt việc + 1–2 lượt phần email | 4–6 lượt việc + 1–2 lượt phần email |

Mẫu trang danh sách vẽ đủ cả hai nhóm để Khanh hình dung B. Chọn A thì nhóm «Đang chờ» thay bằng một dòng «2 môi
giới đang xác nhận giờ», chưa có luồng.

Ước lượng thô: không có số đo năng suất. Một «lượt việc» cỡ phần nhãn /kho hôm nay, gồm mẫu, câu duyệt, test,
cổng kiểm.

**Đề xuất:** làm A trước. Sau 2–4 tuần bước 1 chạy thật, đếm bao nhiêu khách để lại email và bao nhiêu lịch hỏng
vì không liên lạc được, rồi mới quyết có cần B.

## 4. Thứ tự đề xuất

1. Khanh duyệt câu 1c, rồi đổi câu bot. Câu dùng chung cho cả bot và web.
2. Làm cờ «Môi giới sáng lập» + báo trước N giây cho lời mời từ kho (1b). Danh sách sáng lập đang ghi tay.
3. Vẽ mẫu màn đặt lịch trên /kho (bước 1) cho Khanh duyệt; xong mới code.
4. Bước 2 chat: Khanh chọn A/B, gom/tách email, dịch vụ gửi thư; rồi mới vẽ mẫu đầy đủ và code.
