# Thu gói Premium 149.000 ₫: Telegram có buộc dùng Stars không? (nghiên cứu sâu, 04/12/2026)

Bản này nối tiếp `docs/research/telegram-business-premium-2026-12-04.md` mục 6–11 (nhánh `claude/relaxed-shaw-65e642`). Lượt này đọc lại **nguồn gốc**: điều khoản Telegram, luật Apple/Google mà Telegram dựa vào, bài của Durov và báo chí ngày 17–18/11, trang giá của các bot lớn.

**Ba nhãn:**
- **[XM]** đã xác minh: đọc trên trang gốc, có câu trích.
- **[TBC]** thiếu bằng chứng: có dấu hiệu nhưng nguồn là bản tóm tắt, bên thứ ba, hoặc phải suy luận.
- **[CK]** chưa ai kiểm.

**Cách đọc nguồn:** trợ lý đọc web lấy câu nguyên văn từ trang. Câu trích dưới đây là câu trợ lý chép từ trang, mỗi câu ≤ 15 chữ. Giới hạn đã biết:
- Điều khoản nhà phát triển chỉ đọc nguyên văn tới §7.4, gồm trọn mục 6. Phần sau (chấm dứt, trách nhiệm, sửa đổi) chỉ có bản tóm tắt.
- Thư Telegram gửi chủ bot ngày 17/11 chỉ có dạng **ảnh chụp**, chưa ai chép ra chữ. Lượt này **không đọc được thư gốc**.

Đây là phân tích tài liệu, không phải tư vấn pháp lý.

Viết tắt nguồn:
- **DT** = https://telegram.org/tos/bot-developers
- **ST** = https://core.telegram.org/bots/payments-stars
- **PAY** = https://core.telegram.org/bots/payments
- **TS** = https://telegram.org/tos/stars
- **AP** = https://developer.apple.com/app-store/review/guidelines/ (cập nhật 16/10/2026)
- **GP** = https://support.google.com/googleplay/android-developer/answer/9858738
- **GC** = https://support.google.com/googleplay/android-developer/answer/10281818
- **DU** = https://t.me/s/durov (bài số 564)

---

## 0. Trả lời ngắn

1. **Có. Gói Premium bán bên trong bot hoặc mini app phải thu bằng Stars.** [XM theo chuỗi]
   - Telegram không tự định nghĩa "hàng và dịch vụ số" mà mượn định nghĩa của Apple và Google.
   - Apple ghi đích danh phần mềm thuê theo tháng ("SAAS"). Google ghi đích danh "phần mềm năng suất cho doanh nghiệp".
   - Không nguồn nào (Telegram, Apple, Google) có ngoại lệ cho người mua là cá nhân hành nghề, kể cả môi giới.
2. **Cách làm hiện nay (bot hiện số tài khoản + nút "Tôi đã chuyển khoản") là đúng trường hợp bị cấm.** [XM]
3. **Bán trên web truenest.vn thì được.**
   - Telegram chỉ nói: có web riêng **không miễn** cho việc bán **bên trong** app Telegram.
   - Trang hỏi đáp Stars dẫn chính mục 3.1.3(b) của Apple. Mục này cho phép bán ở nơi khác, **miễn là trong app cũng bán được bằng kênh của kho**.
   - Đường khớp nhất với nguồn là **D: trong bot bán bằng Stars, ngoài Telegram vẫn bán trên web**. [XM từng mắt xích; ráp lại là suy luận]
4. **Web-only, bot im lặng (C):** Telegram **không có câu nào** nói được hay cấm. [TBC]
   - Google cho phép kiểu "app chỉ để dùng".
   - Apple chỉ cho phép kiểu này với vài loại dịch vụ hẹp (điện thoại qua mạng, lưu trữ đám mây, email, web hosting), không có phần mềm môi giới.
5. **Phí thành công 30% trên hợp đồng thuê thật:** nhiều khả năng ngoài phạm vi Stars. [suy luận, chắc vừa]
   - Telegram và Google đều tách riêng hàng hoá và dịch vụ ngoài đời.
   - Ngoại lệ "dịch vụ tiêu dùng ngoài app" của Apple chỉ nói hàng hoá và dịch vụ vật chất.
6. **Ngoại lệ ngày 17/11 chỉ dành cho bot VPN ở "nước độc tài".** [XM]
   - Không có danh sách nước. TrueNest không phải VPN, nên Việt Nam có thuộc diện đó hay không cũng không liên quan.

**Đề xuất:** đường **D**, làm theo hai bước.
- **Bước 1, ngay:** gỡ thông tin chuyển khoản và nút "Tôi đã chuyển khoản" khỏi bot. Khi gói hết hạn, bot chỉ báo "Gói Premium đã hết hạn".
- **Bước 2:** thêm mua bằng Stars trong bot, giá Stars đặt sao cho tiền về gần 149.000 ₫. Nơi chính để trả VND là web truenest.vn, nhắn môi giới qua email hoặc Zalo (ngoài Telegram).

Nếu chưa muốn làm Stars: chạy C tạm thời (vùng xám), hoặc E (bỏ phí gói).

---

## 1. Điều khoản Telegram nói gì (đọc nguyên văn)

### 1.1 "Hàng và dịch vụ số" theo định nghĩa của ai
- DT §6.2: bot phải theo định nghĩa của Apple và Google: "must adhere to Apple and Google's definitions of digital goods and services". [XM]
- DT §6.2 giải thích thêm trong ngoặc: hàng số là thứ phải bán qua mua trong app: "goods and services that must be sold via in-app purchases". [XM]
- **Ý nghĩa:** muốn biết gói Premium có phải hàng số không thì phải xem Apple và Google (mục 2). Telegram không có định nghĩa riêng nào để bám vào.

### 1.2 Yêu cầu chỉ dùng Stars
- DT §6.2, câu chính: "must be executed exclusively through the exchange of Telegram Stars". [XM]
- ST, mục hỏi đáp "tôi có website riêng": Stars áp dụng cho việc bán "inside Telegram apps". [XM]
- ST, cùng mục: có cổng web hay nhà thanh toán khác cũng không miễn: "regardless of any other web portals, apps, services or payment providers". [XM]
- ST: không được dùng đồng tiền khác hay nhà thanh toán khác: "must be carried out exclusively in Telegram Stars". Crypto cũng không được. [XM]
- Mục hỏi đáp này của ST dẫn nguồn là Apple 3.1.1, 3.1.1(a), 3.1.3(b) và Google mục 1, 2, 4. [XM]

### 1.3 Ngoại lệ: tìm trên cả bốn trang (DT, TS, PAY, ST)

| Loại ngoại lệ cần tìm | Kết quả | Nhãn |
|---|---|---|
| Doanh nghiệp / B2B / bán cho tổ chức | Không có trang nào nhắc | [XM: không có] |
| Dịch vụ dùng ngoài Telegram | Không nhắc | [XM: không có] |
| Gói đa nền tảng mua ở nơi khác | Không có ngoại lệ. Câu gần nhất (1.2) nói web riêng không miễn | [XM] |
| Hàng hoá, dịch vụ ngoài đời | DT §6.1: "Telegram does not process payments for physical goods and services." PAY cho dùng nhà thanh toán bên thứ ba, có bảng tiền tệ ghi VND | [XM] |
| Theo nước | Không có ngoại lệ Stars theo nước. Chỉ có câu "có thể khác theo vùng" (DT §3) và "Fragment có thể không trả thưởng ở vài nước" (DT §6.2.4.1) | [XM] |
| "Nước độc tài" | Không trang điều khoản nào nhắc. Chỉ có trong bài Durov (mục 3) | [XM] |

### 1.4 Dẫn ra web, nhắc thanh toán ở ngoài
- DT §6.2 và ST **không nói gì** về việc đặt link hay nhắc tới trang trả tiền ở ngoài. [XM: không có]
- DT §5.2(h) có cấm link, nhưng chỉ link tới hàng phạm pháp hay bị kiểm soát, không phải link trả tiền. [XM]
- Người đã trả ở nơi khác rồi mở khoá trong bot: **không trang nào nhắc**. [XM: không có]

### 1.5 Xử lý vi phạm
- DT §6.2, theo thứ tự:
  1. Thông báo tới tài khoản sở hữu bot: "you may receive a notice to the Telegram account that owns your TPA". [XM]
  2. Không làm theo thì bot bị ẩn khỏi bản Telegram tải từ kho ứng dụng, hoặc bị chấm dứt: "inaccessible from store versions of Telegram or terminate it". [XM]
- ST nói thêm: bán hàng số bằng tiền khác thì Telegram "cannot display your bot or mini-app to mobile users". [XM]
- Đợt 17/11 có thể cứng hơn điều khoản: báo chí thuật lại thư nói có thể khoá **không báo trước** (mục 3). [TBC: chưa đọc thư gốc]

---

## 2. Luật Apple và Google mà Telegram dựa vào

**Lưu ý:** ngoại lệ của Apple hay Google **không tự động** thành ngoại lệ của Telegram.
- Telegram chỉ mượn **định nghĩa** hàng số (1.1).
- Trong mục hỏi đáp, Telegram chỉ dẫn 3.1.1, 3.1.1(a) và 3.1.3(b). Telegram **không nhắc** các mục 3.1.3(c), (e), (f) của Apple, cũng không nhắc kiểu "app chỉ để dùng" của Google. [XM]
- Vì vậy, khi một ngoại lệ của Apple/Google hợp với TrueNest, đó chỉ là lý lẽ để tự bảo vệ nếu bị nhắc, chưa phải quyền được dùng.

### 2.1 Gói Premium có phải hàng số không
- AP 3.1.1: bán mở khoá tính năng hay gói thuê bao thì "you must use in-app purchase", liệt kê cả "subscriptions". [XM]
- AP 3.1.2(a) ghi đích danh "software as a service (“SAAS”)" là gói thuê bao hợp lệ trong app. [XM]
- GP mục 2 ghi đích danh "business productivity software", kèm "subscription services". [XM]
- **Kết luận:** Premium của TrueNest là phần mềm thuê theo tháng, nên **là hàng số** theo cả hai kho, tức là hàng số theo Telegram. [XM theo chuỗi 1.1 + 2.1]
- Quyền dùng cầu Zalo/WhatsApp, nếu nằm trong gói, cũng là phần mềm. [suy luận]

### 2.2 Từng ngoại lệ của Apple áp vào TrueNest

| Mục | Câu trích | Có hợp TrueNest không |
|---|---|---|
| 3.1.3(a) đọc nội dung đã mua | "access previously purchased content or content subscriptions" (báo, sách, nhạc, phim) | **Không.** Phần mềm môi giới không phải loại nội dung này |
| 3.1.3(b) đa nền tảng | "provided those items are also available as in-app purchases" | **Có, nếu** trong app cũng bán được. Telegram dẫn đúng mục này. Đây là gốc của phương án D |
| 3.1.3(c) doanh nghiệp | "Consumer, single user, or family sales must use in-app purchase." | **Không.** Môi giới tự do là bán cho từng người dùng. Chỉ hợp khi bán thẳng cho một công ty môi giới cho nhân viên của họ |
| 3.1.3(e) dùng ngoài app | "physical goods or services that will be consumed outside of the app" | **Không** cho gói phần mềm. **Có** cho phí 30% trên hợp đồng thuê thật (dịch vụ ngoài đời) |
| 3.1.3(f) app miễn phí đi kèm công cụ web trả phí | "no purchasing inside the app, or calls to action for purchase" | **Yếu.** Chỉ liệt kê điện thoại qua mạng, lưu trữ đám mây, email, web hosting. Đây là chỗ gần với C nhất, nhưng Telegram không dẫn mục này |
| 3.1.3, phần mở đầu | Trong app không được "encourage users to use a purchasing method other than in-app purchase" | Nhắn **ngoài** app thì được: "send communications outside of the app to their user base" |
| 3.1.1(a) link ra ngoài | Chỉ cho app ở **gian hàng Mỹ** | **Không** dùng được cho Việt Nam |

Nhãn cả bảng: [XM]. Câu trích 3.1.1 và 3.1.1(a) lấy từ bản tóm tắt, các mục khác lấy từ chữ gốc.

### 2.3 Google
- GP mục 3, ngoại lệ: hàng hoá vật chất, dịch vụ vật chất ("transportation services, cleaning services"), hoá đơn tiện ích, chuyển tiền giữa người với người. **Không có ngoại lệ cho doanh nghiệp.** [XM]
- GP mục 4: trong app không được dẫn sang cách trả khác bằng "webviews, buttons, links, messaging". [XM]
- GC, kiểu "app chỉ để dùng": "Google Play allows any app to be consumption-only". [XM]
  - Được ghi thông tin mua ở nơi khác "without direct links".
  - Ví dụ Google đưa: "Go to our website to upgrade your subscription to Premium".
  - Đây là chỗ Google **dễ** hơn Apple.
- Việt Nam: hai trang Google đọc được **không nhắc**. Chưa đọc danh sách nước của chương trình thanh toán thay thế (answer/12201481). [CK]

### 2.4 Rút ra cho Telegram
Telegram chạy trên cả iPhone lẫn Android, và chính Telegram dẫn luật của cả hai. Nên lấy luật **chặt hơn**, tức là luật Apple:
- Trong bot/mini app: không giá, không link, không lời mời trả ở ngoài.
- Bán ở ngoài được, nếu trong app **cũng** bán được bằng Stars (3.1.3(b)).
- Nhắn qua email, Zalo, SMS (ngoài app) thì được.

Nhãn: [suy luận từ nguồn XM]

---

## 3. Đợt rà soát 17–18/11/2026: nguồn gốc nói gì

### 3.1 Lời của Durov (DU, bài 564)
Bài tiếng Anh, trang chỉ hiện giờ "19:12", không hiện ngày. Ngày 17/11 khớp với báo Kod.ru và Meduza. Không thấy bản tiếng Nga.
- "Telegram bots and mini apps can accept only Stars (*Grams) for digital services." [XM]
- Lý do: "Apple and Google rules require Stars." [XM]
- "VPN bots in authoritarian countries are exempt." [XM]
- **Không có:** danh sách nước, hạn chót, câu nào về doanh nghiệp, phần mềm thuê, hay trả trên web.
- **Áp cho TrueNest:** ngoại lệ chỉ cho bot **VPN**. Việt Nam có bị coi là "nước độc tài" hay không cũng không cứu được bot môi giới.

### 3.2 Thư gửi chủ bot (chỉ qua lời nhà báo)
Kod.ru (17/11, 18:21, https://kod.ru/telegram-stars-oplata-boty) có thư nhưng chỉ đăng **ảnh chụp**. Chữ trong thư mà báo trích nguyên văn chỉ có một từ: «продолжает» (vẫn tiếp tục kiểm). Phần dưới là **nhà báo thuật lại**:
- Thư giải thích bằng luật Apple và Google. [TBC]
- Phạm vi hàng số, câu của Kod.ru: «подписку на сам бот, платные инструменты» (thuê bao chính con bot, công cụ trả phí), cùng truy cập mô hình AI bên thứ ba và tín dụng/token. Meduza thuật lại giống hệt. [TBC: lời nhà báo; hai báo khớp nhau]
- Xử lý, câu của Kod.ru: «могут заблокировать в любой момент и без предупреждения» (có thể khoá bất cứ lúc nào, không báo trước), «других уведомлений не будет» (không có thông báo nào khác). Tuần đó Telegram tiếp tục kiểm thanh toán ở mọi bot và mini app. [TBC]
- Hàng hoá vật chất: «осталась прежней» (vẫn như cũ). Câu này là của nhà báo. [TBC]
- Kod.ru nhấn mạnh luật **không mới**: Stars bắt buộc cho hàng số từ hè 2024. Cái mới là đợt rà soát hàng loạt. [XM: khớp với DT]
- **Không thấy** câu nào trong thư hay báo về: phần mềm cho doanh nghiệp, trả trên web, link ra ngoài, hạn chót. [XM: không có trong các bài đã đọc]
- @BotNews tháng 11: không có bài về Stars, chỉ có Bot API 10.4 (9/11) và 10.5 (22/11). Kênh @telegram: [CK]
- vc.ru (24/11, tác giả có bán công cụ thanh toán): "trả trên web riêng thì được" nhưng nguồn còn trái nhau về việc đặt link trong bot; khuyên làm trang thanh toán riêng rồi nối tài khoản Telegram bằng mã. Đây là **ý kiến người làm nghề**, không phải lời Telegram. [TBC]
- Chưa tìm thấy bot doanh nghiệp hay bot phần mềm nào bị khoá sau 17/11. [XM: không tìm thấy; **không** có nghĩa là an toàn]

---

## 4. Các bot lớn đang thu tiền gói của chính họ thế nào (đọc 04/12/2026)

| Dịch vụ | Trang đọc | Cách thu gói theo trang | Có nhắc Stars hay luật mới không |
|---|---|---|---|
| CRMChat | crmchat.ai/pricing | Giá USD, trả theo năm; trang không ghi cách trả. Bản lượt trước (FAQ 08/10/2025): chọn gói trong bot, hoá đơn email, crypto, Stripe | Không |
| BotHelp | bothelp.io/ru/pricing | Hoá đơn ngân hàng cho pháp nhân và hộ kinh doanh, trả theo tháng | Không; blog sau 17/11 chỉ có bài SMS (27/11) |
| PuzzleBot | puzzle.bot | Trang chủ không ghi (chưa đọc trang /price) | Không |
| InviteMember | invitemember.com/pricing | Không ghi cách trả gói của chính họ | Không |
| SaleBot | salebot.pro | Giá rúp, không ghi cách trả | Không |
| Leadteh | leadteh.ru | Nạp tiền vào số dư bằng rúp, không ghi cách trả | Không |
| Telegram Wallet | wallet.tg (chuyển sang walt.io) | Ví crypto, không phải phần mềm thuê | Không |

Nhãn cả bảng: [XM: đã mở trang]

**Rút ra:**
- Không dịch vụ nào trong 6 cái công khai đổi cách thu sau 17/11, cũng không ai nhắc tới Stars.
- Mọi bên đều **thu trên web hoặc hoá đơn, ngoài Telegram**, và trang không cho thấy nút trả tiền trong bot.
- Họ là nền tảng của Nga và Đông Âu, phần lớn khách là doanh nghiệp. Họ chưa bị khoá **không chứng minh** cách đó được Telegram cho phép. [TBC]
- Chưa xem màn thanh toán bên trong bot của họ, cần đăng ký mới thấy. [CK]

---

## 5. Năm phương án cho TrueNest

Số tiền lấy từ bảng 7.3 của bản trước (giá Stars do bên thứ ba báo, **chưa mua thử**):
- Telegram trả chủ bot 0,013 USD mỗi Star (DT §6.2.4). [XM]
- Người mua trả khoảng 0,020 USD mỗi Star trong app. [TBC]
- 1 USD ≈ 26.090 ₫ (ngân hàng mua vào, 04/12).
- Rút tiền qua Fragment vào ví crypto: chờ tới 21 ngày, tối thiểu 1.000 Stars. [XM]
- Chưa có đường hợp pháp đang mở để đổi crypto ra VND ở Việt Nam. [TBC: bản trước mục 7.4]

| | A. Giữ chuyển khoản trong bot | B. Chỉ Stars | C. Chỉ web truenest.vn, bot không nhắc gì | D. Stars trong bot + web ngoài | E. Bỏ phí gói, chỉ phí 30% |
|---|---|---|---|---|---|
| **Luật Telegram** | **Trái** DT §6.2 và ST, có nguồn [XM] | **Đúng** [XM] | **Không rõ.** Telegram im lặng; giống 3.1.3(f) của Apple (hẹp) và "app chỉ để dùng" của Google [TBC] | **Gần đúng nhất.** Theo đúng 3.1.3(b) mà Telegram dẫn [suy luận từ XM] | Gói miễn phí thì không có gì để thu Stars. Phí 30% nhiều khả năng ngoài phạm vi (DT §6.1, AP 3.1.3(e)) [suy luận] |
| **TrueNest nhận trên 149.000 ₫** | 149.000 ₫ VND | Đặt 281 Stars (môi giới trả khoảng 149.000 ₫) thì nhận khoảng 95.000 ₫ (64%), dạng crypto. Muốn nhận đủ 149.000 ₫ thì đặt khoảng 440 Stars, môi giới trả khoảng 233.000 ₫ | 149.000 ₫ trừ phí cổng thanh toán web (nếu dùng cổng) | Ai trả trên web: 149.000 ₫. Ai trả trong bot: như B | 0 ₫ từ gói, chỉ thu phí khi có khách thuê thành công |
| **Code cần làm** | Không | Hoá đơn Stars (tiền tệ `XTR`, gói 30 ngày); xử lý kiểm trước và nhận tiền; lệnh `/paysupport`, `/terms`; hoàn tiền; bỏ luồng ảnh biên lai; quy trình rút qua Fragment | Gỡ thông tin chuyển khoản và nút "Tôi đã chuyển khoản" (`account/feat_premium.py:147`, `:208`) và câu chờ duyệt; dựng trang trả tiền trên truenest.vn (mã QR chuyển khoản hoặc cổng thanh toán, có mã nối tài khoản Telegram); câu hết hạn chỉ báo trạng thái | B + C | Tắt chặn tính năng theo gói, bật công tắc phí; gỡ luồng chuyển khoản gói |
| **Rủi ro chính** | Bị khoá không báo trước (theo báo); mất cả kênh môi giới | Đổi ra VND chưa có đường; mất 36% nếu giữ giá; môi giới Việt ít người quen Stars | Telegram coi "web + mở khoá trong bot" là lách luật. Môi giới khó biết chỗ gia hạn vì bot không được chỉ | Làm hai luồng; giá hai nơi lệch nhau dễ bị hỏi; phần Stars vẫn vướng đổi tiền | Mất doanh thu gói; phải chắc phí 30% là dịch vụ ngoài đời; DEBTGATE (biên lai phí trong mini app) cũng phải nằm phía ngoài đời |

**Ghi chú phương án E:** biên lai **phí 30%** gửi trong bot/mini app (DEBTGATE 01/12) dựa trên ý "dịch vụ ngoài đời được thu bằng cách khác" (DT §6.1, PAY). Điều khoản cho phép điều đó với "physical goods and services". Phí giới thiệu khách thuê nhà có tính là "dịch vụ vật chất" không thì Telegram không nói. [TBC]

### 5.1 Bot được nói gì khi gói hết hạn
Nguồn nói thẳng là Apple, áp vào Telegram theo mục 2.4. [suy luận từ XM]

| Câu trong bot/mini app | Apple (chặt) | Google | Đề xuất |
|---|---|---|---|
| "Gói Premium đã hết hạn." (chỉ báo trạng thái, không giá, không link) | Được: không phải lời mời mua | Được | **Dùng** |
| Nút mua bằng Stars ngay trong bot | Được (đúng kênh) | Được | Dùng nếu chọn B/D |
| "Vào truenest.vn để gia hạn" (chữ, không link) | **Không** (lời mời trả ở ngoài; chỉ gian hàng Mỹ được) | Được ("without direct links") | Không dùng |
| Link, nút hoặc mã QR tới trang trả tiền | Không | Không | Không dùng |
| Số tài khoản, câu "chuyển khoản tới" | Không | Không | **Gỡ ngay** (đang có ở `feat_premium.py:147`, `:208`) |
| Tin qua email, Zalo, SMS nhắc gia hạn trên web | Được (ngoài app) | Được | Dùng làm kênh chính cho phương án C/D |

**Chú ý:** hỗ trợ (`/support`) trả lời "làm sao gia hạn?" bằng link web cũng là trong app. [suy luận] Nên trả lời qua email/Zalo, hoặc chỉ bằng nút Stars.

---

## 6. Còn thiếu (ai kiểm)
1. **Chữ trong thư 17/11 gửi chủ bot** (ảnh ở Kod.ru và kênh t.me/ostorozhno_novosti/57295). [CK] Có thể giao Sonnet đọc ảnh.
2. **Telegram nói gì với ca "trả trên web, bot im lặng"** (phương án C): chưa có nguồn. Khanh quyết 04/12 **không hỏi Telegram**, vì hỏi là mời họ tới kiểm. Bỏ câu hỏi soạn sẵn ở mục 11.4 bản trước. Ca này để ở nhãn [TBC].
3. Giá Stars bằng VND trong app ở Việt Nam, và rút qua Fragment từ Việt Nam: **mua thử** mới biết. [CK]
4. Đường đổi crypto ra VND hợp pháp: luật sư hoặc kế toán Việt Nam. [TBC]
5. Màn thanh toán **bên trong** bot của CRMChat, BotHelp...: phải đăng ký mới thấy. [CK]
6. Phần cuối điều khoản nhà phát triển (từ §7.4, gồm chấm dứt và sửa đổi) chưa đọc nguyên văn. [CK]

## 7. Câu Khanh cần quyết
Chọn đường thu gói Premium. **Đề xuất D**, chia hai bước:
1. Gỡ chuyển khoản khỏi bot và dùng câu "Gói đã hết hạn". Việc nhỏ, làm ngay được, đưa TrueNest từ chỗ trái luật về vùng xám.
2. Làm mua bằng Stars trong bot và trang trả VND trên truenest.vn, sau khi mua thử Stars để biết số tiền thật.

Nếu không muốn đụng Stars: C (tạm thời) hoặc E.

**Cổng kiểm đề xuất cho bước 1:** tìm trong mọi tin bot và màn mini app các chữ "chuyển khoản", "STK", "truenest.vn" đi kèm "gia hạn/thanh toán". Kết quả phải bằng 0, trừ luồng phí 30%.

---

# Lượt bổ sung (04/12): kiểm kê code, phí 30%, gửi link web, cách ít gây chú ý

Khanh bổ sung: không hỏi Telegram; kiểm kê mọi chỗ dính thanh toán trong code; tách riêng phí 30%; trả lời câu «bot gửi link thanh toán qua web được không».

## 8. Bot gửi link thanh toán web (truenest.vn) được không?

**Trả lời ngắn:** với gói Premium, **không nên**. Không nguồn nào cho phép ở Việt Nam, và luật Telegram dựa vào thì cấm. [XM từng mắt xích; áp vào Telegram là suy luận]

Nguồn:
- **Telegram:** điều khoản và trang Stars **không có câu nào** về link ra trang thanh toán ngoài, kể cả cho Mỹ hay châu Âu. [XM: không có]
  - Mục hỏi đáp Stars dẫn Apple 3.1.1(a): đây là mục chỉ cho link ra ngoài ở **gian hàng Mỹ**.
- **Apple trong app** (3.1.3): không được "encourage users to use a purchasing method other than in-app purchase". Câu này có cả nút và link. [XM]
- **Apple, các ngoại lệ được đặt link** đều không có Việt Nam: [XM: trang Apple mở được, câu trích qua công cụ tóm tắt]
  - Mỹ, sau vụ Epic: 3.1.1(a).
  - Hà Lan: chỉ app hẹn hò ("dating apps on the Netherlands storefront").
  - EU: 27 nước + Iceland, Na Uy.
- **Google** (GP mục 4): cấm dẫn sang cách trả khác bằng "buttons, links, messaging". [XM]
  - Các chương trình thanh toán thay thế: EEA, Úc, Brazil, Indonesia, Nhật, Nam Phi, Anh, Hàn, Ấn Độ, Mỹ. **Không có Việt Nam.** [XM]
  - Google cho ghi chữ **không link**, nhưng chỉ với app "chỉ để dùng" không bán gì trong app (GC).

**Bốn kiểu đặt link:**

| Kiểu | Đánh giá | Nhãn |
|---|---|---|
| Bot tự gửi link trong tin (hết hạn, nhắc gia hạn) | Cấm. Đây là "lời mời trả ở ngoài" điển hình | [suy luận từ XM, chắc cao] |
| Môi giới gõ lệnh xin, bot trả link | Vẫn là link trong app; luật Apple/Google không phân biệt ai hỏi trước | [suy luận, chắc cao] |
| Nút mở trang web trong mini app | Như trên; mini app là một phần của app Telegram | [suy luận, chắc cao] |
| Link trên trang hồ sơ hay landing truenest.vn (trang web, ngoài Telegram) | Được: là trang web của TrueNest, ngoài app. Nhưng **mini app không được dẫn tới đó để trả** | [suy luận từ Apple "communications outside of the app"] |
| Email, Zalo, SMS gửi link | Được (Apple 3.1.3, Google GC đều cho nhắn ngoài app) | [XM theo luật kho; Telegram không nói] |

**Các bot khác:** CRMChat (FAQ ngày 08/10/2025) cho chọn gói **trong bot**, nhập email, rồi hoá đơn Stripe hoặc crypto gửi **qua email**. Trả tiền ngoài Telegram. «Укажите свой адрес электронной почты, на который мы отправим счет» (nhập email để nhận hoá đơn). [XM: trang mở được]
- Chưa thấy họ đổi gì sau 17/11 (mục 4). Họ chưa bị khoá **không chứng minh** cách đó được phép. [TBC]
- Cách của CRMChat đẩy link sang email là gần với luật Apple nhất. Nhưng bước "chọn gói trong bot" vẫn là bán trong app. [suy luận]

## 9. Kiểm kê: mọi chỗ trong code dính thanh toán (đọc code 04/12, main `b2e40765` + nhánh BRIDGETIER)

Rủi ro theo DT §6.2:
- **Cao:** có giá, số tài khoản hoặc nút trả tiền cho gói Premium. Đúng ca ST nói cấm. [XM]
- **Vừa:** lời mời nâng gói không giá, không cách trả. Theo Apple vẫn là lời mời mua; nhưng nếu bên trong bot có nút Stars thì đúng luật. [suy luận]
- **Thấp:** chỉ báo trạng thái ("đang dùng Free/Premium", "đã hết hạn"), hoặc màn chỉ admin thấy.

Cột phương án:
- **B, D:** gắn vào hoá đơn Stars.
- **C:** bot im, chỉ báo trạng thái.
- **E:** bỏ gói, chỉ còn phí 30%.

### 9.1 Gói Premium

| # | Chỗ | Tệp:dòng | Loại | Rủi ro | B / D | C | E |
|---|---|---|---|---|---|---|---|
| P1 | Màn gói trong bot (`/premium`, nút menu "Gói"): "Premium — 149k/tháng", "💳 Chuyển khoản tới:" + nội dung CK | `account/feat_premium.py:137-148`, lệnh ở `bot.py:2737`, `:1927`, `:1939` | hiện giá + hướng dẫn CK | **Cao** [XM] | Thay khối CK bằng nút "Mua bằng Stars" (hoá đơn XTR, giá Stars) | Chỉ ghi "Đang dùng: Free/Premium, hết hạn ngày …". Không giá, không cách trả | Gỡ màn gói, giữ dòng trạng thái |
| P2 | Nút "💎 Đăng ký Premium (149k/tháng)" → "Chuyển khoản tới…" → "✅ Tôi đã chuyển khoản" → báo ops `/approve` | `account/feat_premium.py:151-160`, `:193-218`, `:233-271` | nút trả tiền + hướng dẫn CK | **Cao** [XM] | Thay bằng hoá đơn Stars; bỏ "Tôi đã chuyển khoản" | Gỡ cả luồng | Gỡ |
| P3 | Màn mini app "Nâng cấp gói" `/profile/upgrade`: thẻ giá, khối "Chuyển khoản" (transfer_info), nút "Nâng cấp Premium", "duyệt thủ công sau khi nhận chuyển khoản" | `webapp/static/v3/pages-settings.js:850-915`; v2 `pages-more.js:600-659`; API `webapp/server.py:844-845` → `api_clients_deals.py:1328-1349` | hiện giá + CK + nút trả tiền | **Cao** [XM] | Nút mở hoá đơn Stars (`openInvoice`); bỏ khối CK | Màn chỉ còn trạng thái gói + quyền lợi, không giá, không nút | Gỡ route |
| P4 | Dòng Cài đặt "Nâng cấp gói — Thêm quyền lợi cho tài khoản" | `pages-settings.js:840` (main), `:848` (BRIDGETIER) | nhắc nâng gói | Vừa | Giữ (dẫn tới mua Stars) | Đổi thành "Gói của tôi" (chỉ xem) | Gỡ |
| P5 | Chặn tính năng cho gói Free: "🔒 … là tính năng Premium 💎 (149k/tháng). … nâng cấp để dùng nhé" + nút "💎 Xem các gói" | `db/gate.py:369-385`, `account/feat_premium.py:111-134`; gọi từ `bot.py:1404`, `:1654`, `:1998`, `:2097`, `:2214` | nhắc nâng gói + **hiện giá** | **Cao** (có giá) | Giữ câu, nút dẫn tới Stars | "… là tính năng của gói Premium." Không giá, không nút mua | Gỡ chặn |
| P6 | Mini app chặn tính năng: "Cần gói Premium" + "Xem các gói"; xbroker "Nâng gói Premium để trả lời tiếp"; trang kho "Xem gói Premium" (402) | `webapp/static/v2/ui2.js:208`, `:219`, `:518-521`; `forms.js:434-437`; `api.py:1811-1812`, `:1925`, `:1930`; `v3/pages-xbroker.js:19-22`; `pages-broker-page.js:~35`; `pages-matches.js:21`; `pages-clients.js:195`; `pages-post3.js:20`, `:107` | nhắc nâng gói | Vừa | Giữ, nút tới Stars | Bỏ nút "Xem các gói", giữ "Cần gói Premium" | Gỡ chặn |
| P7 | Dùng thử 14 ngày (bot, mini app, tin hết thử "pilot_ended") | `feat_premium.py:154-155`, `:221-230`; `broker_clients/feat_match.py:1459-1474`; `account/feat_payment.py:101-107`; `api_clients_deals.py:1351`; `pages-settings.js:~913` | dùng thử | Thấp (miễn phí, không trả tiền) [suy luận] | Giữ | Giữ | Gỡ |
| P8 | Tin hết lượt thử: "Nâng cấp gói PRO để dùng không giới hạn nhé!" + "⭐ Xem gói" (còn chữ PRO cũ) | `reminders/feat_notify.py:139-168` | nhắc nâng gói | Vừa | Sửa chữ, nút tới Stars | Bỏ câu mời và nút | Gỡ |
| P9 | Hết hạn: "Gói Premium … đã hết hạn ạ. Từ nay … gói Free" + nút "💎 Xem gói" | `reminders/feat_reminders.py:25-39` | nhắc hết hạn | Vừa (do có nút) | Giữ, nút tới Stars | **Giữ câu, bỏ nút** (mẫu đúng cho C) | Gỡ |
| P10 | Ops nhắc trước 3 ngày: "… hết hạn ngày … gia hạn trước ngày đó" + nút gói | `account/ops_signals_money.py:55-63`, `:161-177`; `feat_match.py:929` | nhắc gia hạn (bot tự gửi) | Vừa | Giữ, nút tới Stars | Đổi sang email/Zalo, hoặc chỉ báo ngày hết hạn | Gỡ |
| P11 | Kích hoạt: "Gói Premium 💎 … đã được kích hoạt! Dùng tới …" | `account/admin_billing.py:267-274` | trạng thái | Thấp | Gửi sau khi Stars trả xong | Giữ | Gỡ |
| P12 | Trợ giúp: "/premium — Xem gói đang dùng và nâng cấp"; chủ đề "💎 Gói" | `account/help_commands.py:68`; `bot.py:418`, `:427` | nhắc nâng gói | Thấp–vừa | Giữ | "Xem gói đang dùng" | Gỡ |
| P13 | Huy hiệu Free/Premium ở trang chính, cài đặt | `v3/pages-hub.js:8`, `pages-settings.js:8-10` | trạng thái | Thấp | Giữ | Giữ | Gỡ |
| P14 | Duyệt tay `/approve`, `/testtier`, `/pilotmode`, màn admin đặt gói, CLI ops | `feat_premium.py:50-100`, `:274-343`; `admin_billing.py:277-338`; `tgkit/ops_report.py:520-524`; `pages-admin3.js` | admin | Thấp (chỉ admin) | Giữ cho ca hoàn tiền, ngoại lệ | Giữ: kích hoạt sau khi web báo đã trả | Giữ đặt tay |
| **BT1** | **BRIDGETIER** (nhánh `claude/tier-study-89f36b`): C1 "… là quyền của gói Premium ({price}/tháng)…"; C4a, C4b có giá; C2, C3 "nâng Premium" | `db/bridge_tier.py:12-17` (nhánh) | nhắc nâng gói + **hiện giá** | **Cao** (có giá, bot tự gửi) | Giữ, nút tới Stars | **Bỏ `({price}/tháng)` và "nâng Premium"**, chỉ "là quyền của gói Premium" | Không gộp nhánh |
| **BT2** | BRIDGETIER: nút "Xem gói Premium" (mở `/profile/upgrade`) + "Dùng thử 14 ngày" trong luồng cầu Zalo/WA | `db/bridge_tier.py:20-21`; `intake/feat_bridge.py:49-51` (nhánh) | nhắc nâng gói | Vừa | Giữ | Bỏ nút "Xem gói Premium", giữ dùng thử | Không gộp |
| **BT3** | BRIDGETIER: thẻ cầu trong Cài đặt mini app "Xem gói Premium" | `webapp/static/v3/pages-settings.js:164` (nhánh) | nhắc nâng gói | Vừa | Giữ | Bỏ nút | Không gộp |

**Riêng BRIDGETIER:**
- Tin C1–C3 do bot **tự gửi qua cầu Zalo/WhatsApp**: chữ nằm trong Zalo/WhatsApp, không nằm trong Telegram.
- Theo Apple ("communications outside of the app") thì phần gửi qua Zalo/WA có thể coi là ngoài app. [suy luận]
- Nút và màn mini app thì vẫn ở trong Telegram.
- **Đề xuất:** nếu gộp trước khi chọn phương án, ít nhất bỏ `({price}/tháng)` khỏi C1, C4a, C4b. Bản thân câu trong nhánh hiện chưa có số tài khoản. [XM: đã đọc diff]

### 9.2 Phí thành công 30% (đòi nợ, chặn khi nợ, nhận biên lai)

| # | Chỗ | Tệp:dòng | Loại |
|---|---|---|---|
| F1 | Hướng dẫn CK phí sau khi ghi deal: "chuyển phí platform (30% hoa hồng)", ngân hàng, MoMo, số tiền, nội dung | `account/feat_payment.py:110-130`; gửi từ `broker_clients/feat_deals.py:~725-731`, `feat_match.py:1445-1453` | hướng dẫn CK |
| F2 | Chặn đăng tin khi nợ quá 7 ngày (C1) + nút "Đã thanh toán" → `/v3/pay` | `account/debt_text.py:23-52`; `intake/feat_intake.py:5179`, `:5706`; `listings/feat_listings.py:543`; `feat_refresh.py:54`; `feat_stale.py:196`, `:456`; mini app `webapp/api.py:1046-1049` (402) | đòi / chặn nợ |
| F3 | Ops nhắc phí (C18) + nút "Thanh toán phí" | `account/ops_signals_money.py:164-178` | đòi nợ |
| F4 | Ngừng nhận khách TrueNest khi nợ + nút "Thanh toán phí" | `renter/feat_renter_dispatch.py:80-104`, `:197-199`, `:255-262`; câu ở `db/broker_terms.py:202-210` | đòi / chặn nợ |
| F5 | Màn mini app "Phí cần thanh toán" `/v3/pay`: số tài khoản từ biến môi trường, tải "ảnh bill chuyển khoản", "Gửi bill" | `webapp/static/v3/pages-pay.js:36-62`; `webapp/api.py:2161-2225`, `:1190`; `server.py:711`, `:1472` | hướng dẫn STK + nhận biên lai |
| F6 | Dòng trang chính "Phí cần thanh toán · N khoản quá hạn" | `v3/pages-hub.js:82-90` | đòi nợ |
| F7 | Sau ghi deal trong mini app: "Chuyển khoản theo hướng dẫn rồi gửi ảnh biên lai cho bot" (**chữ lỗi thời**: bot không còn nhận bill) | `v3/pages-forms-more.js:~194-201`; v2 `pages-forms.js:~1075`; `v3/pages-deals.js:20-25` | hướng dẫn CK (lỗi thời) |
| F8 | Điều khoản nhận khách TrueNest: 30% hoa hồng, trả trong 7 ngày | `v3/pages-terms.js:26`, `:39`; `db/broker_terms.py:~141-175` | hiện mức phí |
| F9 | Callback bill cũ (`pay:receipt_yes`, `pay:pick`…), ops duyệt "Đã nhận tiền / Chưa thấy", AI soát bill | `account/feat_payment.py:149-355`, `:426-567`; `admin_billing.py:53-246`; `account/fee_bill.py`; `bill_vision.py` | nhận biên lai / admin |

**Rủi ro phí 30% theo §6.2: vừa, tách riêng khỏi Premium.** [suy luận]
- **Lý lẽ cho "ngoài đời":**
  - DT §6.1: "Telegram does not process payments for physical goods and services." [XM]
  - Apple 3.1.3(e) có "services that will be consumed outside of the app". [XM]
  - Google miễn "physical services" (ví dụ "transportation services, cleaning services"). [XM]
  - Phí 30% chỉ phát sinh khi có **hợp đồng thuê nhà thật** và tính trên hoa hồng thật. Giống tài xế trả phần trăm cho hãng xe sau chuyến đi.
- **Lý lẽ ngược:**
  - Kod.ru thuật lại thư 17/11: hàng số là «всё, за что бот берёт деньги и что доставляется в цифровом виде» (mọi thứ bot thu tiền mà giao ở dạng số). [TBC: có thể là lời nhà báo]
  - Thứ TrueNest giao cho môi giới là **thông tin khách thuê**, giao trong bot. Có thể bị coi là "bán lead số".
  - Ngoài ra, chặn đăng tin khi nợ (F2) là khoá **tính năng phần mềm** vì chưa trả tiền: nhìn từ ngoài rất giống thu tiền dịch vụ số.
- **Cách giảm rủi ro mà không đổi mô hình:**
  1. Gọi đúng tên: "phí giới thiệu khách thuê, tính trên hợp đồng thuê", không gọi "phí sàn" hay "phí platform".
  2. Chữ ở F1, F7 hiện ghi "phí platform", "phí sàn". Nên đổi, vì "platform" gợi dịch vụ số. [suy luận]
  3. Nên chuyển việc thu sang ngoài Telegram như gói Premium (C). Phí này **không bắt buộc** chuyển: đây là đường giảm rủi ro, chưa phải bắt buộc. [suy luận]
- **Mức độ so với Premium:** thấp hơn rõ, vì có lý lẽ "dịch vụ ngoài đời" có nguồn. Premium thì không có lý lẽ nào.

## 10. Cách ít gây chú ý nhất mà vẫn đúng luật

Nguyên tắc: **ít gây chú ý nhất là trong bot thật sự không có gì để thấy.** Telegram kiểm bằng cách nào thì chưa ai biết. [CK]

**Không dùng mẹo che:** đổi chữ, viết tắt "ck", ảnh chứa số tài khoản, link rút gọn, giấu sau lệnh bí mật.
- Đó vẫn là thu tiền trong app.
- Bị thấy thì rõ là cố tình lách, xử nặng hơn.
- Tài liệu này không đề xuất kiểu đó.

**Bot và mini app ĐƯỢC nói:**
- Trạng thái: "Đang dùng gói Free / Premium", "Gói Premium hết hạn ngày …", "Gói Premium đã hết hạn."
- Tên quyền lợi: "… là tính năng của gói Premium." (không giá, không động từ mua)
- Dùng thử miễn phí 14 ngày.
- Phí 30% trong điều khoản nhận khách (dịch vụ ngoài đời, mục 9.2).
- Nếu chọn D: nút mua bằng Stars.

**Bot và mini app KHÔNG nói** (với gói Premium):
- Giá VND ("149k/tháng", "149.000 ₫/tháng").
- Số tài khoản, MoMo, nội dung chuyển khoản, ảnh QR.
- Link hay tên trang để trả: "vào truenest.vn để gia hạn".
- Nút "Tôi đã chuyển khoản", "Đăng ký Premium" dẫn tới chuyển khoản.
- Câu mời: "nâng cấp", "gia hạn ngay", "Xem các gói" (nếu không có nút Stars).

**Kênh nói chuyện tiền:** email, Zalo, SMS từ TrueNest (ngoài Telegram), và trang truenest.vn. Môi giới mới biết giá qua landing, nhóm Zalo, người giới thiệu.

**Thứ tự làm (D hoặc C đều cần bước 1–3):**
1. Gỡ P1, P2, khối CK ở P3, và giá ở P5. Đây là bốn chỗ rủi ro cao trên main.
2. Sửa nhánh BRIDGETIER (BT1–BT3) **trước khi gộp**, bỏ giá và nút gói.
3. P9, P10: bỏ nút, chuyển nhắc gia hạn sang email hoặc Zalo.
4. Phí 30%: đổi chữ "phí sàn/platform" thành "phí giới thiệu khách thuê"; sửa chữ lỗi thời F7.
5. Chọn D thì làm hoá đơn Stars; chọn C thì làm trang trả trên truenest.vn + mã nối tài khoản.

**Cổng kiểm cho bước 1–3:**
- Grep trong `account/`, `reminders/`, `db/gate.py`, `db/bridge_tier.py`, `intake/feat_bridge.py`, `webapp/static/v3/`, `webapp/static/v2/`: các chữ `149`, `/tháng`, `Chuyển khoản tới`, `transfer_info`, `Tôi đã chuyển khoản`, `Xem các gói`, `Xem gói`, `nâng cấp`, `nâng Premium`, `gia hạn`.
- Kết quả chỉ được còn: luồng phí 30% (F1–F9), màn admin, test.

---

# 11. Sổ tay khi bị Telegram flag (Khanh quyết 04/12)

**Quyết định:**
- Giữ nguyên cách thu hiện tại (chuyển khoản trong bot).
- Khi bị Telegram flag: chuyển việc thu sang web và gỡ chuyển khoản khỏi bot.
- Không hỏi Telegram. Không sửa code lúc này.

## 11.1 "Bị flag" trông thế nào, và rủi ro của cách chờ
- **Theo điều khoản (DT §6.2):** có thông báo tới tài khoản sở hữu bot trước; không làm theo mới bị ẩn hoặc chấm dứt. [XM]
  - Thông báo đến tài khoản Telegram đứng tên bot trong BotFather. Phải có người đọc tài khoản đó hằng ngày.
- **Theo báo thuật lại thư 17/11:** có thể khoá "в любой момент и без предупреждения" (bất cứ lúc nào, không báo trước). [TBC]
  - Nếu đúng, "flag" có thể **chính là** lúc bot bị ẩn khỏi bản Telegram trên điện thoại. Khi đó môi giới không mở được bot cho tới khi gỡ xong và Telegram mở lại.
  - Telegram có mở lại sau khi sửa hay không: không nguồn nào nói. [CK]
- **Dấu hiệu cần canh:**
  1. Tin từ Telegram (tài khoản "Telegram", hoặc @BotFather) gửi tài khoản chủ bot.
  2. Môi giới báo trên điện thoại không thấy hoặc không mở được bot, mini app, trong khi Telegram Desktop/Web vẫn được ("inaccessible from store versions").
  3. Bot API trả lỗi khi gọi.
- **Cách chờ này chỉ ít tốn công nhất khi** sửa được trong vài giờ sau khi bị flag. Vì vậy sổ tay dưới đây phải sẵn sàng.

## 11.2 Danh sách gỡ theo thứ tự
Mã P/BT/F trỏ về bảng mục 9. Dòng code đo trên main `b2e40765` và nhánh BRIDGETIER ngày 04/12. Khi dùng sổ tay phải grep lại vì dòng sẽ lệch.

**Đợt 1: bắt buộc, gỡ ngay khi bị flag** (mọi chỗ có giá, số tài khoản, nút trả tiền cho gói Premium)

| Bước | Mã | Tệp:dòng | Gỡ gì |
|---|---|---|---|
| 1 | P2 | `account/feat_premium.py:193-218`, `:233-271` | Nút "Đăng ký Premium" → "Chuyển khoản tới" → "Tôi đã chuyển khoản". Callback cũ `premium:want:*`, `premium:paid:*` vẫn phải trả lời êm (R0), vì tin cũ còn nút |
| 2 | P1 | `account/feat_premium.py:137-148`, `:151-160` | Dòng giá "149k/tháng" và khối "💳 Chuyển khoản tới". Màn thành R1 |
| 3 | P3 | `webapp/static/v3/pages-settings.js:850-915`; v2 `pages-more.js:600-659`; API `POST /api/premium/request` (`server.py:844-845`) | Khối chuyển khoản, giá, nút "Nâng cấp Premium". Màn thành R5. API request trả 410 |
| 4 | P5 | `db/gate.py:369-385` | Bỏ "(149k/tháng)" và "nâng cấp để dùng nhé". Nút "💎 Xem các gói" ở `feat_premium.py:111-134` → bỏ. Thành R2 |
| 5 | plan_cards | `db/brokers.py:537-551` (`transfer_info`, `price_vnd` gửi xuống mini app) | Ngừng gửi `transfer_info` cho broker. API không trả số tài khoản cho gói nữa |
| 6 | BT1–BT3 (nếu đã gộp) | `db/bridge_tier.py:12-21`; `intake/feat_bridge.py:49-51`; `pages-settings.js:164` | Bỏ `({price}/tháng)`, "nâng Premium", nút "Xem gói Premium". Thành R6 |

**Đợt 2: nên làm trong 1–2 ngày sau** (lời mời nâng gói không giá)

| Bước | Mã | Tệp:dòng | Gỡ gì |
|---|---|---|---|
| 7 | P9 | `reminders/feat_reminders.py:25-39` | Bỏ nút "💎 Xem gói". Câu thành R3 |
| 8 | P10 | `account/ops_signals_money.py:55-63`, `:161-177`; `broker_clients/feat_match.py:929` | Bỏ chữ "gia hạn" và nút gói. Câu thành R4; nhắc gia hạn chuyển sang Zalo/email (11.4) |
| 9 | P6 | `webapp/static/v2/ui2.js:208`, `:219`, `:518-521`; `forms.js:434-437`; `webapp/api.py:1811-1812`, `:1925`, `:1930`; `v3/pages-xbroker.js:19-22`; `pages-broker-page.js:~35` | Bỏ nút "Xem các gói", "Nâng gói Premium". Giữ "Cần gói Premium" (R2) |
| 10 | P8 | `reminders/feat_notify.py:139-168` | Bỏ "Nâng cấp gói PRO…" và nút "⭐ Xem gói" |
| 11 | P4, P12 | `pages-settings.js:840`; `account/help_commands.py:68`; `bot.py:418`, `:427` | "Nâng cấp gói" → "Gói của tôi"; "/premium — Xem gói đang dùng" |

**Giữ nguyên:**
- P7 dùng thử, P11 kích hoạt, P13 huy hiệu.
- P14 duyệt tay: `/approve` vẫn dùng để kích hoạt sau khi tiền về trên web.
- Toàn bộ phí 30% (F1–F9): ngoài phạm vi, mục 9.2.
- Nếu thông báo của Telegram nhắc **đích danh** phí giới thiệu: làm thêm đợt 3. Chuyển F1, F5, F7 sang cùng trang web, giữ F2–F4 nhưng bỏ số tài khoản trong bot.

**Dữ liệu cần xử lý cùng đợt 1:**
- Yêu cầu Premium đang chờ (`premium_request`): admin duyệt hoặc từ chối hết trước khi gỡ.
- Môi giới đang Premium: giữ nguyên tới ngày hết hạn.

**Cổng kiểm sau đợt 1** (grep, kết quả chỉ còn admin, test và luồng phí 30%):
`149`, `/tháng`, `Chuyển khoản tới`, `transfer_info`, `Tôi đã chuyển khoản`, `Đăng ký Premium`, `Nâng cấp Premium`, `premium:want`, `premium:paid`
trong `account/`, `db/gate.py`, `db/brokers.py`, `db/bridge_tier.py`, `intake/feat_bridge.py`, `reminders/`, `webapp/`.
Sau đó chạy tầng nhanh + test của các tệp đã sửa (luật chạy test 15/11). Deploy staging, Khanh bấm thử `/premium` và màn Gói trên máy thật.

## 11.3 Câu bot thay thế (NHÁP, chờ Khanh duyệt nguyên văn)
Nguyên tắc: chỉ trạng thái và quyền lợi; không giá, không cách trả, không link, không "nâng cấp", "gia hạn".

| Mã | Thay cho | Câu tiếng Việt | English |
|---|---|---|---|
| R0 | Bấm nút cũ "Đăng ký Premium" / "Tôi đã chuyển khoản" | Mục này không còn dùng nữa ạ. | This option is no longer available. |
| R1 | Màn `/premium` (P1) | 💎 Gói của {pn}: **{Free / Premium, dùng tới {ngay}}**.<br>Gói Premium có thêm:<br>• {quyền lợi 1}<br>• {quyền lợi 2}… | 💎 Your plan: **{Free / Premium, until {date}}**.<br>Premium also includes:<br>• {benefit}… |
| R2 | Chặn tính năng (P5, P6) | 🔒 {Tính năng} là tính năng của gói Premium 💎. | 🔒 {Feature} is a Premium feature 💎. |
| R3 | Hết hạn (P9) | Gói Premium của {pn} đã hết hạn ạ. Từ nay tài khoản dùng gói Free. | Your Premium plan has ended. Your account is now on Free. |
| R4 | Ops nhắc trước 3 ngày (P10) | Gói Premium của {pn} dùng tới hết ngày {ngay} ạ. | Your Premium plan runs until the end of {date}. |
| R5 | Màn mini app (P3), tiêu đề "Gói của tôi" | Đang dùng: {Free / Premium tới {ngay}}. Danh sách quyền lợi Premium. Nút "Dùng thử 14 ngày" nếu còn lượt. Không giá, không nút khác | Current plan… (same layout) |
| R6 | BRIDGETIER C1 | Từ hôm nay, chuyển tin từ Zalo/WhatsApp về bot là quyền của gói Premium. {Pn} đang dùng cầu nên vẫn dùng miễn phí tới hết ngày {ngay}. Sau ngày đó, tin gửi qua Zalo/WhatsApp sẽ không vào kho nữa. Chuyển tiếp hoặc dán tin trên Telegram vẫn miễn phí như cũ. | (bỏ "({price}/month)" khỏi bản en) |
| R6 | BRIDGETIER C2 | Còn 3 ngày (tới hết {ngay}) {pn} dùng cầu Zalo/WhatsApp miễn phí. Sau đó cầu Zalo/WhatsApp cần gói Premium. Chuyển tiếp trên Telegram vẫn miễn phí. | 3 days left (until the end of {date}) of free Zalo/WhatsApp forwarding. After that it needs Premium. Forwarding on Telegram stays free. |
| R6 | BRIDGETIER C3 | Tin {pn} vừa gửi qua {kenh} chưa được đăng: cầu Zalo/WhatsApp là quyền của gói Premium. {Pn} dán hoặc chuyển tiếp tin đó vào bot trên Telegram (miễn phí) nhé. | The post you just sent via {kenh} was not published: the Zalo/WhatsApp bridge is a Premium feature. Paste or forward it to the bot on Telegram (free). |
| R6 | BRIDGETIER C4a / C4b | Nối Zalo/WhatsApp là quyền của gói Premium. (C4a thêm: {Pn} có thể dùng thử Premium miễn phí 14 ngày.) | Linking Zalo/WhatsApp is a Premium feature. (C4a: You can try Premium free for 14 days.) |

**Môi giới hỏi bot "trả tiền ở đâu?":**
- Bot **không** trả lời bằng link hay tên web.
- Theo luật Apple, mục /support hay thông tin liên hệ có thể ghi kênh hỗ trợ (số Zalo, email); không ghi rằng đó là để trả tiền. [suy luận]
- Câu cụ thể để Khanh quyết sau.

## 11.4 Cách thu trên web tối thiểu
Mục tiêu: một trang trên truenest.vn, làm trong khoảng 1 ngày, dùng lại phần duyệt tay sẵn có.

1. **Trang `truenest.vn/premium`** (trang web thường, ngoài Telegram):
   - Giá 149.000 ₫/tháng, quyền lợi.
   - Thông tin chuyển khoản (ngân hàng, số tài khoản, chủ tài khoản) lấy từ biến môi trường như `/api/pay` (`webapp/api.py:2161-2175`).
   - Ảnh QR chuyển khoản tạo từ thông tin trên (tuỳ chọn).
2. **Nhận ra môi giới nào trả:**
   - **Cách tối thiểu:** nội dung chuyển khoản = số điện thoại hoặc mã môi giới. Môi giới tìm mã trong mini app, màn "Gói của tôi" ghi "Mã tài khoản: {uid}" (chỉ là mã, không kèm lời trả tiền). [suy luận: mã tài khoản không phải lời mời mua]
   - **Cách gọn hơn:** đăng nhập bằng Telegram Login Widget trên trang. Cần khai tên miền cho bot trong BotFather (`/setdomain`). Thêm khoảng nửa ngày. [CK: cách Login Widget hoạt động trên tên miền staging/prod]
3. **Xác nhận:**
   - Môi giới tải ảnh biên lai trên trang web, dùng lại phần AI soát bill (`account/fee_bill.py`, `bill_vision.py`) và nút duyệt ở bot ops.
   - Hoặc admin đối chiếu sao kê rồi `/approve <uid> premium` như hiện nay.
   - Sau khi duyệt, bot gửi P11 "đã được kích hoạt! Dùng tới …": chỉ là trạng thái, được giữ.
4. **Cho môi giới biết chỗ trả**, đều ngoài Telegram:
   - Landing truenest.vn có mục "Gói Premium".
   - Tin Zalo hoặc email từ TrueNest khi gói sắp hết hạn: thay R4 cho ai đã có số Zalo/email.
   - Người giới thiệu, nhóm Zalo môi giới.
   - Nhắc gia hạn qua cầu Zalo/WA (bot gửi vào Zalo): Telegram không nói gì; theo Apple là "ngoài app". [suy luận] Nên làm câu riêng nếu dùng.

## 11.5 Ước thời gian (ước lượng, chưa đo)
Một người làm, theo luật test hiện hành.

| Việc | Ước | Ghi chú |
|---|---|---|
| Đợt 1 (bước 1–6) + tầng nhanh + deploy staging | 3–5 giờ | Phần lớn là xoá; tốn thời gian ở test cũ khẳng định câu chuyển khoản (test bot và mini app sẽ đỏ, phải sửa) |
| Khanh duyệt câu R0–R6 | do Khanh | **Nên duyệt trước**, để lúc bị flag chỉ còn dán câu |
| Trang web tối thiểu (11.4, cách mã tài khoản) | 1 ngày | Cộng nửa ngày nếu dùng Telegram Login Widget |
| Đợt 2 (bước 7–11) | 2–4 giờ | |
| Tổng tới lúc bot sạch và có chỗ thu | khoảng 1,5–2 ngày công | Đợt 1 có thể lên prod trong ngày, trước khi trang web xong; trong lúc đó thu qua Zalo |

**Cách rút thời gian xuống còn khoảng 1 giờ khi bị flag** (không sửa code bây giờ, chỉ là lựa chọn để Khanh cân):
- Duyệt sẵn câu R0–R6.
- Làm sẵn bản đợt 1 trên một nhánh riêng, **không gộp**, có cổng kiểm và test xanh.
- Khi bị flag: gộp nhánh + deploy.
- Cái giá: nhánh phải được rebase định kỳ vì `feat_premium.py`, `pages-settings.js`, `gate.py` còn thay đổi.
