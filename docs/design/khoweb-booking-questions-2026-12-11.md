# Đặt lịch xem ngay trên /kho cho khách web — các vấn đề cần Khanh chọn (11/12/2026)

Khanh 11/12: «Muốn làm cả luồng hẹn trên web nhưng chưa có câu trả lời cho các vấn đề». Tài liệu này liệt kê các vấn đề
đã làm phần «khách web xem kho» bị gác từ 24/11, mỗi vấn đề là một câu chọn, kèm đề xuất. Chưa code gì.

## Đã chốt (Khanh 11/12/2026, popup qua điều phối)

1. **Nhiều môi giới:** (1b chốt A «Báo trước vài giây»; 1c chờ duyệt câu) «Gởi toàn bộ, ghi rõ là khách muốn xem căn này ở giá tốt nhất giữa các môi giới, mình nhớ lần
   trước đã có thảo luận về vấn đề này rồi, ai trả lời trước thì người đó được, ưu tiên premium». Còn mở: «ưu tiên
   premium» cụ thể là gì, và câu báo môi giới (câu 1b, 1c bên dưới).
2. **Xác thực:** «như đề xuất + email , email để môi giới liên lạc nếu cần thôi». Không đăng nhập. Thêm ô email
   **không bắt buộc**, không dùng để đăng nhập, TrueNest không gửi gì vào email đó. Đề xuất: môi giới thấy email
   **cùng lúc với số điện thoại**, tức khi môi giới xác nhận giờ; khách huỷ trước giờ xem thì thu hồi như số.
3. **Liên lạc:** môi giới tự liên lạc với khách qua kênh khách chọn. Khanh hỏi thêm «Nếu xây chat trên web thì sao?»
   (câu 3b bên dưới).
4. Chống spam: luật /m/ + trần theo số điện thoại + ô bẫy ẩn + đánh dấu số «không đến» (A).
5. Phí: lịch đặt trên web từ /kho ghi «TrueNest giới thiệu» như bot kho (A).
6. Số môi giới trên /kho: giấu tới khi chốt giờ (A).
7. Hẹn nhiều căn của nhiều môi giới: một buổi chung, tách lịch theo môi giới (A).
8. Không tự gộp khách web với khách Telegram cùng số (A).

## Hiện trạng (đã đọc code, có dẫn chứng)

**Trang môi giới /m/ đã có sẵn form đặt lịch cho khách không dùng Telegram, không cần đăng nhập.**
- Khách điền: họ tên, số điện thoại (có mã nước), kênh liên lạc (Gọi / Zalo / Telegram / WhatsApp), ngày + buổi
  (sáng / chiều / tối), ghi chú, ô đồng ý lưu thông tin. Tối đa 5 căn một buổi.
- Chống phá có sẵn: mỗi căn và mỗi máy (IP) tối đa 3 lần gửi trong 10 phút; bấm hai lần trong 60 giây chỉ tính một;
  một khách chỉ có một lịch đang mở cho một căn; giờ phải hợp lệ; căn phải còn trống / đang thương lượng.
  Chưa có: xác minh số bằng mã OTP, captcha, trần số lịch theo số điện thoại.
- Sau khi gửi: môi giới nhận tin bot có 3 nút Xác nhận / Đổi giờ / Từ chối, nhãn nguồn «Trang cá nhân»; quá 2 giờ
  chưa trả lời thì được nhắc. Số khách bị che tới khi môi giới xác nhận giờ; xác nhận xong môi giới thấy số và tự
  gọi / nhắn qua kênh khách chọn.
- Khách web biết kết quả bằng cách mở lại trang: máy khách giữ một mã riêng, trang hỏi máy chủ trạng thái
  (chờ / đã chốt / từ chối / huỷ / hết hạn). **Không có tin báo đẩy** (không SMS, Zalo hay email). Đổi máy hoặc xoá
  trình duyệt thì mất trang trạng thái.

**Trang /kho hiện tại** không có form. Nút «Hỏi xem căn» mở bot khách Telegram, bot tạo yêu cầu thuê điền sẵn theo căn.
- Căn trong kho có nhiều môi giới cùng rao: yêu cầu xem gửi cho **mọi** môi giới có căn đó. Môi giới xác nhận trước
  thì được; hệ thống đóng lời mời của các môi giới còn lại và báo họ.
- Số môi giới giấu tới khi chốt giờ (quyết định 24/11).

**Phí: đây là chỗ khác biệt lớn nhất.** Lịch đặt trên /m/ hiện được coi là khách của chính môi giới: phí giới thiệu 0.
Khách đến từ kho qua bot thì được ghi là khách TrueNest giới thiệu (ghi lúc số khách mở cho môi giới, tính trong
90 ngày), nên tính phí khi công tắc phí bật. Nếu chép nguyên form /m/ sang /kho, mọi khách kho đặt trên web sẽ
**không bị tính phí**.

## Số đo

- **Tỉ lệ căn trong kho có từ 2 môi giới trở lên: chưa đo được.**
  - Prod: lệnh đọc DB prod bị chặn quyền, tôi không vòng qua.
  - Staging: 12 bản rao, gần như đều của tài khoản thử «Kevin Do»; không đại diện.
  - DB bot Windows (dừng 14/11): 309 bản rao có ảnh nhưng chỉ của 2 môi giới; gộp ra 290 căn, 0 căn có 2 môi giới.
    Chỉ 26 căn đủ điều kiện lên thẻ kho. Không dùng làm bằng chứng được.
  - Một lần quét cũ (18/11, dữ liệu dev nhập hàng loạt) từng thấy nhóm 3–7 tin cùng căn của nhiều người đăng, nhưng
    mẫu đó không ngẫu nhiên.
  - Kết luận: phương án cho vấn đề 1 phải chạy được cả khi tỉ lệ này thấp lẫn khi cao. Đo lại trên prod sau đợt
    môi giới đầu.

## Các câu hỏi

### 1. Căn có nhiều môi giới cùng rao (ĐÃ CHỐT gửi toàn bộ, ai trả lời trước được; còn 1b, 1c)

**Thảo luận cũ Khanh nhắc: tìm thấy.**
- **5/11:** căn thật nhiều môi giới đăng thì kho hiện một dòng giá thấp nhất; khách bấm xin xem thì mọi môi giới có căn
  đó đều nhận.
- **22/11:** «Căn trùng cho kho thì luôn lấy giá thấp nhất, nhưng vẫn lưu lại các giá khác để hiện cho khách thấy».
- **Luật giá khi nhận khách kho (KHO-RULE 2.M):** đang chạy trong bot. Môi giới nhận khách ở giá thấp nhất trong ba
  giá: giá thẻ lúc khách xin, giá thấp nhất chính môi giới đó đã đăng lúc ấy, giá của họ bây giờ.
- **Câu bot đang gửi môi giới:**
  - «Khách muốn xem căn {home} của anh/chị. Giá thấp nhất anh/chị đã đăng cho căn này là {own}. Nếu nhận thì nhận
    khách này ở giá {own}. Không theo được giá thì bỏ qua.»
  - Khi tin của họ đã tăng giá: «… Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}. Nếu đồng ý thì nhận khách này
    ở giá {quoted}, tin vẫn ghi {own}. …»
  - Câu kèm: «Giá thấp nhất trên thị trường cho căn này hiện là {market}.» / «Các môi giới khác đang đăng căn này ở
    mức giá khách xin.»
- **Ai xác nhận trước thì được:** đã chạy. Những người còn lại nhận «Khách đã chốt lịch với môi giới khác cho căn này».
- **Luật «cùng căn» giá lệch ≤ 5% (30/11):** chỉ dùng khi xét hai tin của cùng một môi giới có phải đăng lại một căn
  hay không. Nó không quyết ai nhận khách.
- **Ưu tiên Premium hiện có:** «Được báo khách mới trước (vài giây)», Quản trị đặt 5 giây, đã ghi trên landing và
  màn gói. Nó chỉ áp cho **khách mới khớp nhu cầu**. Lời mời từ kho hiện gửi mọi môi giới **cùng lúc, không ưu tiên
  ai**.
- **«Môi giới sáng lập»:** đã hứa trong bài mời 06/12 «được ưu tiên nhận yêu cầu của khách từ TrueNest trước cả
  gói Premium, trong 3 tháng», nhưng chưa có code. Danh sách ghi tay (11/12).

**1b. «Ưu tiên premium» (ĐÃ CHỐT 11/12: phương án A, «Báo trước vài giây»).** Môi giới sáng lập nhận lời mời
trước, Premium sau N giây, Free sau 2N giây; N là ô trong Quản trị (đang 5 giây). Ai xác nhận giờ trước thì được.
Áp cho lời mời từ kho, cả bot và web. Cần làm trước: đánh dấu «Môi giới sáng lập» (danh sách hiện ghi tay).

**1c. Câu báo môi giới khi căn có nhiều người đăng (cần Khanh duyệt nguyên văn).**
Khanh 11/12: «nói rõ căn này của bạn có n môi giới khác cùng đăng, khách muốn xem căn này ở mức giá xxx, đọc lại
code trong bot hình như đã có rồi đó».

Câu bot đang chạy (đọc trong `renter/renter_text.py`, bảng `BROKER_VIEWING_TEXT`, luật KHO-RULE 2.M). Chỉ có
tiếng Việt; tin bot gửi môi giới **không có bản tiếng Anh** (bản EN chỉ có trong mini app):
- Môi giới có giá thấp hơn giá khách xin: «Khách muốn xem căn {home} của anh/chị. Giá thấp nhất anh/chị đã đăng
  cho căn này là {own}. Nếu nhận thì nhận khách này ở giá {own}. Không theo được giá thì bỏ qua.»
- Môi giới đã tăng giá sau khi khách xin: «Khách muốn xem căn {home} của anh/chị. Lúc khách yêu cầu, tin ghi
  {quoted}, giờ ghi {own}. Nếu đồng ý thì nhận khách này ở giá {quoted}, tin vẫn ghi {own}. Không theo được giá
  thì bỏ qua.»
- Dòng kèm, **chỉ khi có người khác đang rẻ hơn môi giới này**: «Giá thấp nhất trên thị trường cho căn này hiện là
  {market}.» hoặc, khi giá đó trùng giá khách xin: «Các môi giới khác đang đăng căn này ở mức giá khách xin.»
- Người không được: «Khách đã chốt lịch với môi giới khác cho căn này».

So với ý Khanh, **chưa đủ hai chỗ**:
1. Không câu nào nói **số môi giới khác** cùng đăng. Bot chỉ nhắc «các môi giới khác» khi có người rẻ hơn.
2. Giá được nói là «giá thấp nhất anh/chị đã đăng», không nói «khách muốn xem ở mức giá xxx». Riêng trường hợp
   giá thị trường trùng giá khách xin, code **cố ý không ghi số** (ghi chú trong code: «không lộ giá khách xin»,
   theo câu 79 + 64/65 của luật kho). Câu mới ghi thẳng số, tức **bỏ luật không lộ số này**. Khanh xác nhận giúp.

**Câu đề xuất (thay câu đầu tin mời khi căn có ít nhất 1 môi giới khác cùng đăng; căn chỉ một môi giới giữ câu cũ):**
- Một căn: «Khách muốn xem căn {home} của anh/chị. Căn này có {n} môi giới khác cùng đăng; khách muốn xem ở mức giá
  {price}. Nếu nhận thì nhận khách này ở giá {price}. Không theo được giá thì bỏ qua.»
- Môi giới đã tăng giá: giữ câu «Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}…», thêm câu giữa «Căn này có
  {n} môi giới khác cùng đăng.»
- Nhiều căn, mỗi dòng: «{i}. {home}: khách muốn xem ở {price}, {n} môi giới khác cùng đăng.»
- Bỏ dòng kèm «Giá thấp nhất trên thị trường…» / «Các môi giới khác đang đăng…» ở các tin này, vì câu mới đã nói
  thay.
- {price} = giá môi giới nhận khách theo luật đang chạy: thấp nhất trong giá khách xin, giá thấp nhất họ đã đăng
  lúc xin, và giá của họ bây giờ. {n} = số môi giới **khác** có căn đó lúc khách xin.
- «anh/chị» được thay bằng xưng hô môi giới đã chọn, như mọi câu bot hiện nay.
- Dùng chung cho lịch đặt từ bot và từ web /kho.

Chỗ khác so với câu đang chạy: thêm số môi giới khác; đổi «Giá thấp nhất anh/chị đã đăng cho căn này là» thành
«khách muốn xem ở mức giá»; bỏ dòng giá thị trường; luôn ghi số giá.

### 2. Khách web xác thực thế nào (ĐÃ CHỐT: không đăng nhập, như /m/, thêm ô email không bắt buộc)
- Email chỉ để môi giới liên lạc nếu cần. Không dùng để đăng nhập; TrueNest không gửi gì vào email đó.
- Môi giới thấy email cùng lúc với số điện thoại, tức khi xác nhận giờ; thu hồi cùng lúc với số.
- Thay quyết định 24/11 «đăng nhập bằng link email».

### 3. Liên lạc khách không dùng Telegram (ĐÃ CHỐT: môi giới tự liên lạc; còn 3b)

**3b. Chat trên web (Khanh 11/12, nguyên văn):** «Thì trước khi chat hỏi địa chỉ email, nếu khách đóng trang
hoặc ko reply trong bao lâu đó thì tự gởi email follow up cho khách, khách click vào thì mở lại session chat,
nhưng mà như thế thì ko biết nếu khách chọn nhiều căn của nhiều môi giới khác nhau sẽ xử lý ntn qua chat».
Bước 1 (form đặt lịch, chưa có chat) giữ đúng 8 quyết định. Chat là **bước 2**, chưa code.

**Đổi quyết định câu 2.** Câu 2 chốt «email chỉ để môi giới liên lạc», TrueNest không gửi gì. Chat theo ý này thì
**TrueNest gửi email cho khách**: email thành kênh báo tin của hệ thống. Bước 1 vẫn để email không bắt buộc; muốn
chat thì phải có email.

**Luồng đề xuất**
1. Khách bấm «Nhắn môi giới»: hỏi email nếu chưa có, kèm một ô đồng ý nhận email báo tin nhắn.
2. Môi giới trả lời trong bot. Tin đó hiện trên trang chat của khách.
3. Khách chưa đọc tin sau **T phút**: gửi **một** email «Bạn có tin nhắn mới từ môi giới về căn …», kèm link mở lại
   chat. Email **không chứa nội dung tin**, không chứa số điện thoại.
4. Link có chữ ký, dùng một lần cho mỗi máy, hết hạn sau H ngày. Bấm vào thì mở đúng phiên chat; mã phiên giữ trên
   máy như trang trạng thái /m/.
5. Mỗi email có dòng «Không nhận email nữa».

**Khách chọn nhiều căn của nhiều môi giới: xử lý thế nào qua chat**

Bối cảnh: theo câu 1, một căn có nhiều môi giới thì lời mời gửi tất cả, ai xác nhận trước được. Theo câu 7, một
buổi hẹn tách thành nhiều lịch theo môi giới. Vậy trước khi chốt, một khách có thể đang chờ N môi giới cùng lúc.

- **A. Chỉ mở chat sau khi môi giới đã chốt giờ: mỗi lịch đã chốt một luồng, gom trong một trang «Tin nhắn» (đề
  xuất).** Trước khi chốt, khách hỏi bằng «Hỏi thêm về căn» đang chạy trên /s/.
  - Được: mỗi luồng đúng một môi giới, đúng những căn của họ. Không có cảnh nhiều môi giới tranh khách trong chat.
    Lúc này số điện thoại đã lộ theo luật cũ, nên **không phải che số trong tin**. Rủi ro và công nhỏ nhất.
  - Mất: khách không chat được trước khi chốt. Khách có thể đã gọi thẳng số, nên chat ít được dùng; cần đo.
- **B. Mở chat ngay khi gửi yêu cầu: mỗi môi giới đang nhận lời mời một luồng riêng, gom trong một trang (như danh
  sách chat Telegram).** Môi giới khác chốt căn chung thì luồng đó đóng, có dòng báo.
  - Được: khách hỏi trước khi quyết.
  - Mất: phải che số, link, Zalo trong tin cả hai chiều cho tới khi chốt. Nhiều môi giới nhắn cùng lúc thì môi giới
    dễ dùng chat để giành khách hoặc hạ giá trong tin. Nhiều email nhắc hơn. Công lớn nhất.
- **C. Một hộp chat chung, mỗi tin ghi nhãn môi giới.** Khách gõ một lần, tin tới mọi môi giới đang chờ.
  - Được: khách chỉ nhìn một chỗ.
  - Mất: khách khó biết đang nói với ai. Câu hỏi về căn A tới cả môi giới căn B. Vẫn phải che số như B. Không
    khuyên dùng.

**Các thứ phải chọn**
| Mục | Đề xuất | Ghi chú |
|---|---|---|
| T: chờ bao lâu thì gửi email | 30 phút sau tin môi giới mà khách chưa mở | Tối đa 1 email mỗi luồng mỗi 24 giờ, 3 email mỗi khách mỗi ngày |
| H: link sống bao lâu | 7 ngày | Hết hạn thì trang hiện «link đã hết hạn», mở lại bằng mã trên máy |
| Dịch vụ gửi email | Một dịch vụ gửi thư giao dịch, gửi từ tên miền truenest.vn | **Code hiện không có đường gửi email nào** (đã tìm: không SMTP, không dịch vụ thư). Khanh phải chọn dịch vụ, tạo tài khoản, thêm bản ghi SPF/DKIM/DMARC cho tên miền |
| Chống dùng email người khác | Email đầu tiên là thư xác nhận; chưa bấm xác nhận thì không gửi thư nhắc | Không có bước này thì ai cũng nhập email người khác để TrueNest gửi thư rác, làm hỏng uy tín tên miền |
| Che số trong tin | A: không cần (đã chốt giờ). B/C: che số, link, @, Zalo cả hai chiều tới khi chốt | Cầu Zalo có luật tương tự; chưa kiểm dùng lại được không |
| Ngôn ngữ email | 5 thứ tiếng theo trang khách đang xem | Câu email cần Khanh duyệt nguyên văn |
| Dữ liệu cá nhân | Email nằm trong quy định dữ liệu đã chốt 04/12; thêm vào Điều khoản và Chính sách | Xoá cùng lúc với dữ liệu khách |

**Ước lượng thô** (không có số đo năng suất, đơn vị = một lượt việc cỡ phần nhãn /kho hôm nay, mỗi lượt gồm mẫu,
câu duyệt, test, cổng):
- Gửi email: dịch vụ, xác nhận email, link có chữ ký, bỏ nhận, mẫu thư 5 thứ tiếng: 1–2 lượt, cộng phần cài đặt
  tên miền Khanh làm.
- A: 2–3 lượt, gồm lưu tin, trang Tin nhắn, môi giới trả lời trong bot, nhắc qua email.
- B: 4–6 lượt, thêm che số, đóng luồng khi người khác chốt, nhiều email hơn.
- C: cỡ B, khó dùng hơn.

**Đề xuất:** bước 2 làm A. Đo 2–4 tuần sau khi bước 1 lên (bao nhiêu khách để lại email, bao nhiêu lịch hỏng vì
không liên lạc được) rồi mới quyết có cần B.

### 4. Chống spam và lịch ảo
Rủi ro trên /kho cao hơn /m/: theo câu 1A, một lần gửi có thể tới nhiều môi giới.
- **A. Dùng luật /m/, thêm trần theo số điện thoại (ví dụ tối đa 3 lịch đang mở trên kho cho một số), một ô bẫy ẩn
  chặn máy tự điền, và môi giới bấm «Khách không đến» thì số đó bị giới hạn lần sau (đề xuất).**
  Được: không tốn tiền, không dịch vụ ngoài. Mất: người cố tình dùng nhiều số vẫn lọt.
- **B. A + OTP (cùng câu 2B).** Được: chặn gần hết. Mất: tiền và thêm bước.
- **C. A + captcha của bên thứ ba.** Mất: vi phạm luật «không nạp dịch vụ ngoài» của giao diện, cần Khanh cho ngoại lệ;
  khách khó chịu.

### 5. Phí 25% và ghi nguồn khi khách đến từ /kho
- **A. Lịch đặt trên web từ /kho ghi giống lịch qua bot kho: khi số khách mở cho môi giới thì ghi «TrueNest giới thiệu»,
  tính phí 25% theo luật kho trong 90 ngày (đề xuất).**
  Được: cùng luật với bot kho; khách tới là nhờ kho. Mất: thêm một chỗ ghi nguồn trong luồng đặt lịch web; cần test
  để /m/ vẫn ghi đúng «khách của môi giới».
- **B. Coi như /m/: không tính phí.** Được: không phải code thêm. Mất: mất doanh thu từ mọi khách kho trên web,
  và khách sẽ được hướng sang web thay vì bot.
- **C. Như A, nhưng số khách đã có sẵn trong danh bạ của chính môi giới đó từ trước thì không tính phí.**
  Được: công bằng với khách quen. Mất: môi giới có thể nhập trước số để né phí; chưa kiểm bot kho hiện có miễn
  phí cho khách quen hay không.

### 6. Số môi giới trên /kho: giữ giấu tới khi chốt?
- **A. Giữ như quyết định 24/11: giấu tới khi môi giới chốt giờ (đề xuất).** Được: phí theo dõi được, khách không vòng
  qua TrueNest. Mất: khác /m/ (trên /m/ số công khai vì là trang riêng của môi giới).
- **B. Hiện số ngay như /m/.** Được: giống hệt /m/. Mất: khách gọi thẳng, không còn dấu vết để tính phí.

### 7. Khách lưu nhiều căn của nhiều môi giới rồi hẹn một lần
/m/ chỉ có căn của một môi giới; /kho có thể lẫn nhiều môi giới.
- **A. Khách chọn một buổi chung, hệ thống tách thành từng lịch theo môi giới; mỗi môi giới chốt riêng; tổng tối đa
  5 căn (đề xuất).** Được: một lần điền. Mất: khách có thể nhận giờ chốt khác nhau từ nhiều người.
- **B. Mỗi lần chỉ hẹn được căn của cùng một môi giới.** Được: đơn giản. Mất: khách phải điền nhiều lần.

### 8. Khách web và khách Telegram cùng số điện thoại có gộp không?
- **A. Không tự gộp (giữ quyết định 24/11); môi giới vẫn nhận ra khách quen qua số như /m/ đang làm (đề xuất).**
- **B. Gộp theo số điện thoại.** Mất: số khai sai có thể gộp nhầm người.

## Ngoài phạm vi câu hỏi (sẽ làm theo luật có sẵn)
- Bố cục trang chi tiết /kho đồng nhất với /m/ (một khối form dùng chung cho cả hai trang).
- Câu chữ mới của form trên /kho, 5 thứ tiếng: Khanh duyệt nguyên văn trước khi code.
- Ảnh mẫu 390px trước khi code, theo luật thiết kế.
