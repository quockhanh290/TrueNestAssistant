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
- Vì vậy, khi một ngoại lệ của Apple/Google hợp với TrueNest, đó chỉ là lý lẽ để hỏi Telegram, chưa phải quyền được dùng.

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
2. **Telegram nói gì với ca "trả trên web, bot im lặng"** (phương án C): chỉ Telegram trả lời được. Câu hỏi soạn sẵn ở bản trước, mục 11.4. Chưa gửi. Khanh tự gửi qua @BotSupport.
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
