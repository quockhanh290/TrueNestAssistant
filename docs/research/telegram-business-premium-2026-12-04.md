# Telegram Business / Premium: TrueNest nên dùng gì (đo ngày 04/12/2026)

**Cách hiểu câu hỏi:** "gói premium/business" = Telegram Premium và Telegram Business, cùng các tính năng Bot API / Mini App đi kèm. Không phải gói Premium 149.000 ₫ của TrueNest hay gói của dịch vụ khác.

**Nhãn:** [XM] đã xác minh (đọc trang chính thức hoặc đọc code) · [TBC] thiếu bằng chứng · [CK] chưa ai kiểm.
Trang Telegram được đọc qua trợ lý đọc web, người viết không tự mở lại từng trang.

## 0. Trả lời ngắn

1. **Không phải mua gì để dùng phần đáng giá nhất.** Nối bot vào chat riêng của môi giới đã không cần Premium. [XM]
2. **Phần lớn đã có sẵn trong code** (gõ @bot trong mọi chat, gọi @bot trả lời khách, thư ký trả lời khách, chia sẻ căn). Việc còn lại là bật, thử thật, sửa hướng dẫn. [XM code] · công tắc BotFather đã bật chưa: [CK]
3. **Có một rủi ro lớn hơn mọi tính năng:** điều khoản Telegram buộc hàng số bán qua bot/mini app phải thu bằng Stars. Gói Premium của TrueNest đang thu bằng chuyển khoản. [XM]

## 1. Phiên bản và ai trả tiền

| Mục | Số đo |
|---|---|
| Bot API mới nhất | 10.5, ngày 22/11/2026 [XM] |
| python-telegram-bot trong dự án | 22.8, hỗ trợ tới Bot API 10.0; cũng là bản mới nhất trên PyPI [XM] |
| Nối bot vào tài khoản (thư ký) | Không cần Premium (Bot API 10.0, 08/05/2026). Mỗi tài khoản chỉ nối được 1 bot [XM] |
| Các tính năng Business khác (tin chào, vắng mặt, trả lời nhanh, giờ mở cửa, vị trí, link chat, giới thiệu) | Người dùng (môi giới) phải có Premium [XM] |
| Giá Premium tại Việt Nam | Các trang chính thức đọc được không ghi [CK] |
| Emoji riêng trong tin/nút của bot | Chủ bot (Khanh) phải có Premium, hoặc bot mua tên phụ trên Fragment [XM] |
| Gắn link trong story | Người đăng (môi giới) phải có Premium [XM] |

Trang `telegram.org/faq_business` mở ra chỉ có nội dung trang chủ, không dùng làm nguồn. [XM]

## 2. Đang dùng gì (đọc code)

| Tính năng | Trạng thái |
|---|---|
| Gõ @bot trong mọi chat, chèn thẻ căn (chỉ bot môi giới) | Có code. Cần `/setinline` ở BotFather |
| Gọi @bot trả lời khách trong chat riêng (guest mode) | Có code. Cần bật Guest Mode |
| Thư ký: đọc tin khách, soạn thẻ, môi giới bấm mới gửi | Có code. Cần bật Secretary Mode. Không phụ thuộc gói Free/Premium TrueNest (không thấy chốt gói) |
| Chia sẻ căn bằng `shareMessage` | Có |
| Toàn màn hình, tắt vuốt đóng, xác nhận khi đóng, rung, CloudStorage, xin số điện thoại | Có |
| Nút chép chữ, thả ❤️ | Có |
| Chủ đề trong chat riêng | Chỉ bot ops |
| Thêm app vào màn hình chính, vị trí, tải tệp, chia sẻ lên story, DeviceStorage | Chưa |
| Chữ hiện dần (`sendMessageDraft`), nút có màu | Chưa; PTB 22.8 đã hỗ trợ cả hai |
| Rich Messages (bảng, album trong một tin, 10.1) | Chưa; PTB 22.8 chưa có |
| Stars | Chưa. PTB 22.8 tạo được link thu phí định kỳ; chưa đọc sẵn tin `subscription` (10.2) |
| Bot khách (@truenest_sale_bot) | Chỉ tin nhắn + nút mở mini app; không inline, không thư ký |

## 3. Xếp hạng

Độ khó: Nhỏ (dưới 1 ngày) · Vừa (1–3 ngày) · Lớn. Đây là **ước lượng, chưa đo**.

### Nên làm

**N1. Quyết cách thu tiền gói Premium theo luật Stars** (việc quyết, chưa phải code)
- Điều khoản §6.2: hàng và dịch vụ số bán qua bot hoặc mini app chỉ được thu bằng Telegram Stars. Vi phạm có thể bị cảnh báo, gỡ khỏi bản Telegram trên kho ứng dụng, hoặc chấm dứt. [XM]
- TrueNest: Premium 149.000 ₫ thu bằng chuyển khoản + gửi ảnh bill. Cầu Zalo/WhatsApp thành quyền Premium cũng là dịch vụ số. [XM code]
- Phí thành công 30% trên hoa hồng thuê nhà có bị tính là "dịch vụ số" không: [TBC]. Hàng vật lý được dùng cổng ngoài (§6.1); môi giới nhà không được nêu rõ.
- §6.2.1 đòi bot thu Stars có lệnh `/paysupport`; hiện chưa có. [XM]
- Chưa kiểm: rút Stars về tiền thật, tỉ giá, thuế ở Việt Nam. [CK]
- Chi phí nếu làm: Vừa (hoá đơn Stars, gia hạn 30 ngày, hoàn tiền); không cần nâng PTB cho phần mua, cần xử lý thô tin gia hạn/huỷ.

**N2. Đưa thư ký vào chạy thật**
- Lợi: khách nhắn thẳng môi giới, 60 giây sau môi giới có thẻ nhu cầu + căn hợp, một chạm là gửi dưới tên mình. Không phải chép tin sang bot.
- Giá: 0 ₫, không cần Premium.
- Việc: (a) bật Secretary Mode ở BotFather staging, thử bằng 2 tài khoản thật; (b) sửa câu hướng dẫn: bot và trang Trợ giúp đang chỉ đường "Telegram Business > Chatbots", người không có Premium vào **Cài đặt > Chat Automation** [XM nguồn]; đường dẫn trên từng máy [CK]; (c) xử lý nút "Manage Bot": Telegram gửi `/start bizChat<id>`, code không có chỗ nào đọc `bizChat` [XM]; (d) bổ sung chính sách quyền riêng tư (N3).
- Khó: Nhỏ–Vừa. Không cần nâng PTB.
- Rủi ro: bot đọc chat riêng; môi giới đã nối bot khác thì phải bỏ bot đó; trả lời chỉ được khi khách nhắn trong 24 giờ gần nhất.

**N3. Làm đúng nghĩa vụ dữ liệu trước khi mở thư ký cho môi giới thật**
- §5.4: nói đúng phạm vi dịch vụ; nêu dữ liệu giữ gì, bao lâu, vì sao; chỉ dùng cho chức năng chatbot; không đưa cho bên thứ ba (kể cả API ngoài) khi chủ tài khoản chưa cho phép; báo khi đổi lớn. §4.4: mã hoá dữ liệu lưu. [XM]
- Code hiện tại: chỉ lưu tin có nhu cầu thuê, bỏ chuyện riêng, tắt là xoá, thẻ giữ 3 ngày. Tốt. [XM]
- Thiếu: bản nháp pháp lý (`ui/mock-landing-2026-11-29/v8/build_legal.py`) không thấy mục nào về thư ký/Business [XM bằng tìm chữ]; mã hoá khi lưu [CK]; sau khi bấm "Lưu khách", dữ liệu có đi qua AI ngoài không [CK]. Đường đọc tin trong `db/secretary.py` không thấy gọi AI, nhưng chưa dò hết các hàm con [TBC].

**N4. Bật và thử gõ @bot + gọi @bot trả lời khách**
- Lợi: gửi căn ngay trong chat đang mở, kể cả môi giới không muốn nối thư ký.
- Giá 0 ₫. Việc: `/setinline` (+ `/setinlinefeedback` tuỳ chọn), bật Guest Mode, thử máy thật. Khó: Nhỏ.
- Rủi ro: guest mode đăng câu trả lời cho **khách thấy**.

**N5. Hai nâng cấp rẻ**
- "Thêm vào màn hình chính" (`addToHomeScreen`, Bot API 8.0): nút trong Cài đặt môi giới. Phải qua lớp bọc nền tảng, `isVersionAtLeast('8.0')`, thiếu thì ẩn (đúng luật A.4). Nhỏ.
- Chữ hiện dần khi bot đang đọc bài đăng (`sendMessageDraft`, mở cho mọi bot từ 9.5, chỉ chat riêng, bản xem trước sống 30 giây): hợp luật "không bao giờ im lặng". Nhỏ–Vừa, không nâng PTB. Qua cầu Zalo/WA không có.
- Kèm theo nếu rảnh tay: nút xanh/đỏ (`style`, 9.4) cho Gửi / Huỷ. Câu chữ và màu cần Khanh duyệt.

### Để sau

| Tính năng | Lợi | Vì sao chưa |
|---|---|---|
| Hướng dẫn môi giới tự đặt tin chào, vắng mặt, trả lời nhanh, giờ làm việc, vị trí, link chat có sẵn câu | Khách được đáp ngay, không cần code | Môi giới phải trả Premium; chưa biết bao nhiêu người có [CK]. Chỉ cần một đoạn trong Trợ giúp |
| Chia sẻ căn lên story (`shareToStory`, 7.8) | Thêm kênh quảng bá | Link trong story đòi môi giới có Premium; không link thì khách khó bấm về `/s/` |
| Vị trí (`LocationManager`, 8.0) | Đặt ghim căn khi đang đứng tại chỗ; "căn gần tôi" | Chưa có số đo nhu cầu; xin quyền vị trí |
| Tải tệp (`downloadFile`, 8.0) | Môi giới lưu ảnh/bảng căn | Chưa ai xin |
| Rich Messages (10.1) | Bảng so sánh căn trong một tin | PTB chưa hỗ trợ, phải gọi thô |
| `requestChat` (9.6) | Chọn đúng chat khách để gửi | `shareMessage` đang đủ |
| Chủ đề trong chat riêng cho Daisy | Tách căn / khách / lịch | Đang bật chủ đề thì phí mua Stars là 15% (§6.2.6) |

### Không

- **Emoji riêng, icon emoji trên nút:** Khanh phải mua Premium, chỉ để trang trí; mẫu v3 dùng icon nét đơn sắc.
- **Quà tặng, Stars của môi giới, sửa tên/ảnh/tiểu sử, đăng story hộ, xoá tin hộ** (quyền Business): không phục vụ thuê nhà; xin càng ít quyền càng tốt (§5.2).
- **Checklist:** chỉ gửi được qua tài khoản Business, chưa thấy việc cần.
- **Emoji trạng thái từ mini app, cảm biến chuyển động:** không có lợi ích rõ.
- **Mỗi môi giới một bot riêng (managed bots, 9.6):** nhân vận hành lên nhiều lần.

## 4. Câu hỏi của lượt 1 (cập nhật ở mục 6–10)

1. Premium TrueNest: chuyển sang thu bằng Stars, giữ chuyển khoản và chịu rủi ro, hay hỏi luật sư trước (gộp vào việc pháp lý đang mở)?
2. Mở thư ký cho môi giới thử trên staging ngay, hay chờ chính sách quyền riêng tư có mục thư ký?
3. Khanh bật ba công tắc BotFather trên staging (Inline, Guest Mode, Secretary Mode)? Nếu đã bật thì báo để bỏ mục này.
4. Có mua Telegram Premium cho tài khoản chủ bot không? (đề xuất: không)

## 5. Giới hạn của bản này

- Không mở `.env`/token nên không kiểm được công tắc BotFather. Không thử trên máy thật. Không chạy test (không sửa code).
- Trang Bot API đọc một phần; điều khoản nhà phát triển đọc tới khoảng §7.4; phần còn lại chưa đọc.
- Chưa đọc `telegram.org/privacy-tpa`.

## Nguồn

- https://core.telegram.org/bots/api-changelog (7.2 → 10.5)
- https://core.telegram.org/bots/api · https://core.telegram.org/bots/features · https://core.telegram.org/bots/webapps
- https://core.telegram.org/api/business · https://core.telegram.org/api/bots/connected-business-bots
- https://telegram.org/tos/bot-developers (§4, §5.2, §5.4, §6.1, §6.2)
- https://telegram.org/blog/telegram-business · https://telegram.org/blog/ai-bot-revolution-11-new-features
- https://telegram.org/faq_premium
- Code: `broker_clients/feat_secretary.py`, `feat_tg_business.py`, `feat_guest_wire.py`, `db/secretary.py`, `bot.py` (đăng ký inline và `allowed_updates`), `account/feat_payment.py`, `account/feat_premium.py`, `db/brokers.py`, `webapp/static/v2/platform.js`, `webapp/api.py`

---

# Lượt 2 (04/12): Stars, đường thu tiền, đặc tả thư ký

Khanh trả lời lượt 1: đọc kỹ lại Stars và cách quy ra tiền; thư ký thử nội bộ trên staging trước (chỉ tài khoản Kevin/Khanh); công tắc BotFather chưa rõ, phiên thử Telegram Web sẽ kiểm.

Lượt này đã đọc **hết** điều khoản nhà phát triển, điều khoản Stars, trang thu Stars và trang Payments (qua trợ lý đọc web). Phần này diễn giải kèm số mục và link, chỉ giữ một câu trích nguyên văn.

Viết tắt: **DT** = https://telegram.org/tos/bot-developers · **ST** = https://core.telegram.org/bots/payments-stars · **TG** = https://telegram.org/tos/content-creator-rewards · **FR** = https://fragment.com/terms · **AP** = https://developer.apple.com/app-store/review/guidelines/ · **GG** = https://support.google.com/googleplay/android-developer/answer/10281818

## 6. Luật thu tiền

### 6.1 "Hàng và dịch vụ số" là gì
- Telegram không tự định nghĩa, mà theo định nghĩa của Apple và Google (DT §6.2). [XM]
- Apple xếp phần mềm trả theo tháng (SaaS) vào loại phải mua trong app (AP 3.1.1, 3.1.2(a)). Google liệt kê cả phần mềm năng suất cho doanh nghiệp (https://support.google.com/googleplay/android-developer/answer/9858738 §2). [XM]
- Ngoại lệ "bán cho tổ chức" của Apple (3.1.3(c)) không áp cho bán cho từng cá nhân. [XM]
- **Suy ra:** gói Premium tháng cho môi giới tự do và quyền dùng cầu Zalo/WhatsApp là dịch vụ số. Không trang nào nêu đích danh "phần mềm môi giới". [suy luận, chắc cao]

### 6.2 Trả tiền ngoài Telegram thì sao
- Trang ST (mục hỏi đáp "tôi có website riêng") nói bán hàng số **bên trong app Telegram** phải dùng Stars, kể cả khi có kênh khác: "regardless of any other web portals, apps, services or payment providers you may have". [XM]
- Trang ST cũng nói: cố bán hàng số bằng tiền khác thì Telegram không hiển thị được bot/mini app cho người dùng điện thoại. [XM]
- Trả **hoàn toàn** trên web truenest.vn, trong bot không có nút, link hay số tài khoản, rồi dùng quyền trong bot: Telegram **không nói cho phép hay cấm**. Im lặng không phải là cho phép. [TBC]
- Bot nhắc "gia hạn trên web": các trang Telegram đã đọc không có điều riêng cho hàng số. Luật hai kho ứng dụng mà Telegram dựa vào:
  - Apple: ngoài gian hàng Mỹ, trong app không được khuyến khích trả đường khác (3.1.3; Mỹ được, 3.1.1(a)). Nhắn người dùng **ngoài app** (email, Zalo) thì được. [XM]
  - Apple 3.1.3(b): quyền mua trên web được dùng trong app **nếu trong app cũng bán được món đó** qua kênh của kho. [XM]
  - Google: app "chỉ để dùng" được phép, và được viết lời nhắc lên website **không kèm link bấm** (GG). [XM] Mỹ, Ấn Độ, Hàn, EEA có chương trình riêng; các trang đã đọc không nêu Việt Nam.
  - **Đề xuất:** coi như không được nhắc trong bot/mini app. Telegram chạy trên cả iOS nên lấy luật chặt hơn. [suy luận]
- **Hiện trạng:** bot tự hiện thông tin chuyển khoản (`account/feat_premium.py:147`, `:208`) và nhận ảnh bill. Theo ST đây là trường hợp bị cấm. [XM]
- Hậu quả theo DT §6.2: có thể bị nhắc; bot/mini app có thể bị làm cho không dùng được trên bản Telegram tải từ kho; có thể bị chấm dứt. [XM] Telegram đi soát gắt tới đâu: [CK]

### 6.3 Phí 30% hoa hồng thuê nhà
- DT §6.1: Telegram không xử lý tiền cho hàng và dịch vụ ngoài đời; người bán tự chọn cách thu. [XM]
- Apple 3.1.3(e): thứ tiêu dùng bên ngoài app không dùng mua trong app. [XM]
- Không trang nào nói về hoa hồng môi giới nhà. Phí tính trên một hợp đồng thuê thật **nhiều khả năng** thuộc nhóm ngoài đời; có thể bị lập luận là "phí nền tảng giới thiệu khách" (số). [TBC, hỏi luật sư]

## 7. Quy Stars ra tiền

### 7.1 Đường đi và điều kiện
Người mua trả Stars → Stars nằm ở số dư của **bot** → chủ bot rút qua **Fragment** vào ví crypto → tự đổi sang VND.

| Điều kiện | Số / nội dung | Nhãn |
|---|---|---|
| Ai rút | Chủ bot, nối tài khoản Telegram + ví TON (FR §6) | [XM] |
| Chờ | Tối đa 21 ngày mới rút được (DT §6.2.4) | [XM] |
| Tối thiểu | 1.000 Stars là giá trị mặc định trong cấu hình (https://core.telegram.org/api/config); giá trị đang chạy có thể khác | [XM mặc định] |
| Tiền nhận | Fragment tự chọn; điều khoản tính theo đồng Gram trên chuỗi TON, giá thị trường lúc đổi (FR §6, §6.1) | [XM] |
| KYC | Điều khoản không ghi; có tin bên thứ ba là có thể bị đòi khi rút | [TBC] |
| Nước bị hạn chế | Không công bố danh sách, không nhắc Việt Nam; Fragment được quyền giới hạn nước (FR §1.4) | [CK: Việt Nam rút được không] |
| Quyền của Telegram | Được giữ hoặc trừ Stars (khiếu nại, hoàn tiền, vi phạm); Stars không phải tài sản của bạn; hết hạn sau 3 năm (DT §6.2) | [XM] |
| Thuế | Chủ bot tự chịu (DT §6.4) | [XM] |
| Khác | Phải có `/paysupport`, `/terms`, `/support`; gói tự gia hạn chỉ có chu kỳ 30 ngày, tối đa 10.000 Stars; bật chủ đề trong chat riêng thì mất 15% | [XM] |

### 7.2 Tỉ giá
- Chủ bot nhận: **0,013 USD/Star** (TG, DT §6.2.4); Telegram được tự đổi. [XM]
- Người mua trả: khoảng 0,020 USD/Star trong app, khoảng 0,015 USD/Star trên Fragment. [nguồn bên thứ ba] Giá VND trong app: [không tìm được]
- Phần cắt của Apple/Google nằm trong giá người mua trả. [nguồn bên thứ ba, có nguồn nói khác]
- USD/VND ngày 04/12/2026: ngân hàng mua khoảng 26.090, bán khoảng 26.480. [bên thứ ba: https://thanhnien.vn/gia-usd-hom-nay-4122026-tang-len-muc-cao-nhat-trong-nhieu-thang-qua-185261204082337906.htm]

### 7.3 Ví dụ 149.000 ₫ (≈ 5,63 USD)

| Tình huống | Môi giới trả | Stars | TrueNest nhận (trước phí đổi, thuế) |
|---|---|---|---|
| Môi giới chi 149.000 ₫, mua Stars trong app | 149.000 ₫ | ≈ 281 | ≈ 3,65 USD ≈ **95.000 ₫** (64%) |
| Môi giới chi 149.000 ₫, mua trên Fragment | 149.000 ₫ | ≈ 375 | ≈ 4,88 USD ≈ **127.000 ₫** (85%) |
| Muốn TrueNest nhận đủ 149.000 ₫ | ≈ **233.000 ₫** trong app (≈ 175.000 ₫ qua Fragment) | 440 | ≈ 149.000 ₫ |

Phép tính từ giá bên thứ ba, **chưa mua thử**. Chưa trừ: chênh lệch đổi đồng crypto, phí sàn, thuế, và giá đồng đó trôi sau khi nhận (TON từng giảm khoảng 88% từ đỉnh 2024, nguồn bên thứ ba). Mức tối thiểu 1.000 Stars nghĩa là cần 3–4 lượt trả Premium mới rút được một lần.

### 7.4 Đổi sang VND ở Việt Nam (đoạn yếu nhất, cần luật sư)
Tất cả là nguồn bên thứ ba, **chưa đọc văn bản gốc**:
- Nghị quyết 05/2025 thí điểm thị trường tài sản mã hoá: giao dịch bằng VND qua đơn vị được cấp phép (https://lsvn.vn/giao-dich-thanh-toan-tai-san-ma-hoa-phai-duoc-thuc-hien-bang-dong-viet-nam-a163286.html).
- Tin tới 20/11/2026: chưa sàn nào được cấp phép (https://themoneybrew.org/san-giao-dich).
- Nghị định 284/2026: giao dịch ngoài đơn vị được cấp phép bị phạt 30–50 triệu (https://vnexpress.net/giao-dich-tai-san-ma-hoa-qua-san-khong-phep-bi-phat-toi-50-trieu-dong-5098825.html). Thời điểm áp dụng và mức cho cá nhân: các nguồn chưa khớp.
- Telegram bị chặn ở Việt Nam từ 25/05/2025; truy cập lại từ 07/2025 nhưng không thấy văn bản rút lệnh (https://vietnamspot.ru/en/blog/vietnam-telegram-block). Rủi ro cho cả sản phẩm, không riêng Stars.
- **Kết luận:** rút Stars về ví thì điều khoản cho phép; **chưa thấy đường hợp pháp đang mở để đổi ra VND**. [TBC]

## 8. Các đường thu tiền

| Đường | Với luật Telegram | Tiền về | Rủi ro chính |
|---|---|---|---|
| A. Giữ như hiện nay (chuyển khoản ngay trong bot) | Trái §6.2 | Đủ, VND | Bot bị ẩn trên điện thoại hoặc bị chấm dứt |
| B. Chỉ Stars | Đúng | Mất 15–36% so với giá người mua trả, ra crypto | Đổi VND chưa có đường rõ ràng |
| C. Chỉ web truenest.vn, trong bot không nhắc, không link | Không nói rõ | Đủ, VND | Vùng xám; môi giới khó biết chỗ gia hạn |
| D. Trong bot bán bằng Stars, ngoài Telegram vẫn bán trên web/chuyển khoản, trong bot không dẫn sang web | Gần đúng nhất (giống Apple 3.1.3(b); suy luận) | Phần lớn VND nếu đa số trả trên web | Phải làm cả hai; giá hai nơi cần cân; phần Stars vẫn vướng 7.4 |
| E. Premium miễn phí, chỉ thu phí khi thuê thành công | Nhiều khả năng ngoài phạm vi Stars | VND | Mất doanh thu gói; phải xác nhận phí 30% là dịch vụ ngoài đời |

**Đề xuất:** chưa mở thu Premium qua bot cho môi giới mới; hỏi luật sư hai câu (đường D có ổn không; nhận và đổi crypto có hợp pháp không). Nếu phải quyết ngay mà không đụng crypto: E hoặc C, và gỡ phần chuyển khoản khỏi bot. Đây là phân tích tài liệu, không phải tư vấn pháp lý hay tài chính.

## 9. Đặc tả lượt code thư ký (CHƯA code; câu chữ chờ Khanh duyệt nguyên văn)

**Phạm vi:** thử nội bộ trên staging, chỉ tài khoản Kevin/Khanh. Không thấy chốt theo tài khoản trong `db/secretary.py`: đề xuất thêm danh sách tài khoản được phép (cấu hình), người ngoài danh sách nhận câu T-new-3.

**9.1 Sửa chỉ đường.** Đổi "Telegram Business > Chatbots" thành "Chat Automation" ở `broker_clients/feat_secretary.py` (T_EXPLAIN, T_NOT_BROKER, T_OFF_DONE, T_OFF_MSG, T_ON_NO_CONN, WHY["off"], dòng đầu thẻ) và `account/help_commands.py:160-172`. Tên menu trên máy thật (tiếng Việt/Anh, iOS/Android) **phải chụp lại khi thử**; khác thì sửa theo ảnh. T_OFF_DONE hiện trong hộp thông báo nên phải ≤ 200 ký tự.

**9.2 `/start bizChat<id>`** (nút "Manage Bot" trong chat được quản lý; `<id>` là chat của khách):
1. Bắt trong `cmd_start` (`bot.py:434`) trước các nhánh khác; `<id>` phải là số.
2. Chỉ tra theo môi giới đang gõ (broker_id = người gửi, chat_id = id). Không dùng id để phân quyền.
3. Thư ký đang tắt → T_OFF_MSG kèm nút Bật. Chưa đăng ký → T_NOT_BROKER.
4. Có thẻ còn hạn của khách đó → hiện lại thẻ với nút sẵn có (khoá một-lần-gửi giữ nguyên).
5. Không có thẻ → T-new-1. Chưa có kết nối → T-new-2.
6. Test: đủ các nhánh, id rác, id khách thuộc môi giới khác.

**9.3 Câu chữ đề xuất.** Tin bot môi giới hiện là tiếng Việt; cột English để dùng khi làm tin bot tiếng Anh.

| Mã | Tiếng Việt | English |
|---|---|---|
| T_EXPLAIN (câu 2) | Em sẽ đọc tin nhắn của khách trong các cuộc trò chuyện mà {pn} đã chọn ở mục Chat Automation, soạn sẵn câu hỏi và gợi ý những căn phù hợp cho {pn}. | I will read client messages in the chats you picked under Chat Automation, draft questions and suggest matching homes. |
| T_EXPLAIN (câu cuối) | Để tắt chế độ thư ký, bấm nút bên dưới hoặc vào Cài đặt > Chat Automation. | To turn it off, tap the button below or go to Settings > Chat Automation. |
| T_NOT_BROKER | Chế độ thư ký chỉ dành cho môi giới đã đăng ký TrueNest. Bấm /start để đăng ký, sau đó kết nối lại bot ở Cài đặt > Chat Automation. | Secretary mode is for registered TrueNest agents. Send /start to sign up, then reconnect the bot in Settings > Chat Automation. |
| T_OFF_DONE | Em đã tắt chế độ thư ký và xóa dữ liệu kết nối. Bấm Bật chế độ thư ký để dùng lại. Muốn gỡ hẳn bot: Cài đặt > Chat Automation. | Secretary mode is off and connection data is deleted. Tap Turn on to use it again. To remove the bot: Settings > Chat Automation. |
| T_OFF_MSG (câu 3) | Việc kết nối lại bot ở Chat Automation sẽ không tự bật chế độ thư ký. | Reconnecting the bot in Chat Automation does not turn secretary mode back on. |
| T_ON_NO_CONN | Để bật xong chế độ thư ký, {pn} vào Cài đặt > Chat Automation và thêm bot này. | To finish, go to Settings > Chat Automation and add this bot. |
| WHY["off"] | kết nối trong Chat Automation đã bị tắt hoặc gỡ | the Chat Automation connection was turned off or removed |
| Dòng đầu thẻ | 📨 Khách mới hỏi thuê (chế độ thư ký) | 📨 New rental enquiry (secretary mode) |
| Trợ giúp, tiêu đề | Thư ký trong chat riêng | Secretary in your chats |
| Trợ giúp, bước 1 | Cài đặt > Chat Automation, thêm bot, chọn chat | Settings > Chat Automation, add the bot, pick chats |
| T-new-1 | Chưa có yêu cầu thuê nào đang chờ từ khách này. Khi khách nhắn nhu cầu, em sẽ gửi thẻ cho {pn}. | No pending request from this client yet. I will send you a card when they write what they need. |
| T-new-2 | Bot chưa được kết nối. {pn} vào Cài đặt > Chat Automation để thêm bot. | The bot is not connected. Go to Settings > Chat Automation to add it. |
| T-new-3 | Chế độ thư ký đang thử nội bộ, em sẽ báo {pn} khi mở rộng. | Secretary mode is in internal testing. I will let you know when it opens. |

**9.4 Trước khi mở cho môi giới thật:** thêm mục thư ký vào chính sách quyền riêng tư (N3). Nếu sau này bán thư ký như một quyền theo gói thì nó cũng rơi vào luật ở mục 6.

## 10. Còn cần Khanh quyết
1. Đường thu tiền A–E (đề xuất: hỏi luật sư về D; nếu phải quyết ngay thì không dùng A).
2. Duyệt hoặc sửa bảng câu chữ 9.3.
3. Thêm chốt "chỉ tài khoản thử" cho thư ký (đề xuất: có).

## 11. Lượt 3: ngoài thực tế người ta thu phí thế nào, và hỏi ai (tra 04/12/2026)

Nguồn tra bằng công cụ đọc trang trả bản tóm tắt, chưa đọc nguyên văn. [MỞ] = đã mở trang; [TT] = chỉ thấy tóm tắt tìm kiếm.

### 11.1 Dẫn ra trang thanh toán ở ngoài được không?
- Gói thuê bao phần mềm: **không nên** đặt nút, link hay câu mời trả tiền ngoài trong bot hoặc mini app (suy luận từ §6.2; độ chắc cao).
- Thu trên truenest.vn, bot không nhắc gì tới trả tiền: **chưa có nguồn chính thức** nói được hay cấm.
- Dịch vụ ngoài đời thật (phí chốt thuê): nhiều khả năng ngoài phạm vi §6.2 (suy luận).

### 11.2 Bot dịch vụ cho doanh nghiệp đang thu bằng gì
| Bot | Cách thu mà trang nêu | Nguồn |
|---|---|---|
| CRMChat | chọn gói trong bot, hoá đơn qua email, có crypto, nhắc Stripe | [MỞ] https://crmchat.ai/ru/help-center/faq-payment-billing (08/10/2025) |
| BotHelp | thẻ qua cổng thanh toán ngoài, chuyển khoản cho công ty | [MỞ] https://help.bothelp.io/en/overview-of-tariffs-and-payments/ |
| PuzzleBot | trả trước qua nền tảng, tự trừ thẻ | [MỞ] https://puzzle.bot/terms?lang=en |
| InviteMember | phí tháng/năm, đăng ký qua web; không nêu cách trả | [MỞ] https://www.invitemember.com/pricing |
| BotSubscription | chia phần trăm doanh thu; không nêu cách trả | [MỞ] https://botsubscription.com/ |
| ClientSync (đặt lịch) | tính bằng hryvnia; không nêu cách trả | [TT] https://www.capterra.co.uk/software/1111950/ClientSync |
| HeyBookMeBot (đặt lịch) | khoảng 10 EUR/tháng; không nêu cách trả | [TT] https://www.capterra.com/p/10040956/HeyBookMeBot/ |

Không thấy tin nào nói 7 bot này bị ẩn hay gỡ; điều đó **không chứng minh** họ được phép. Không tìm được bot bất động sản, và không tìm được bot B2B nào công khai thu phí của chính mình bằng Stars.

### 11.3 Thực thi §6.2
- Điều khoản: hàng số phải trả bằng Stars; vi phạm có thể bị thông báo, rồi ẩn trên bản cài từ chợ ứng dụng hoặc bị gỡ; không thấy ngoại lệ cho B2B. [MỞ] https://telegram.org/tos/bot-developers
- 17/11/2026: Telegram gửi cảnh báo và rà bot/mini app, gồm cả thuê bao bot và công cụ trả phí. [MỞ] https://meduza.io/news/2026/11/17/telegram-zapretit-oplachivat-tsifrovye-uslugi-v-prilozhenii-bankovskimi-kartami-dlya-avtoritarnyh-stran-sdelayut-isklyuchenie ; https://runet.news/news/89897
- 18/11/2026: Durov xác nhận, nêu lý do Apple/Google. [MỞ] https://iz.ru/2203894/telegram-predupredil-o-blokirovke-za-oplatu-ne-s-pomoshchiu-zvezd-izi
- Ý kiến tác giả (không phải Telegram), còn trái nhau về link ngoài: https://vc.ru/telegram/3262114-telegram-usilivaet-kontrol-za-botami ; https://vc.ru/services/3275162-telegram-banit-botov-za-oplatu-v-obhod-stars (24/11, tác giả có bán công cụ thanh toán)
- Chưa tìm thấy: ca B2B cụ thể bị khoá; phát biểu của Telegram cho phép "chỉ thu trên web".

### 11.4 Câu hỏi để Khanh tự gửi (chưa gửi)
Kênh: @BotSupport. Trang chính thức chỉ nêu bot này cho việc đăng ký nhà cung cấp thanh toán (https://core.telegram.org/bots/payments), nên có thể không được trả lời câu chính sách.

> vi: Chào Telegram, tôi bán gói phần mềm theo tháng cho môi giới nhà thuê, họ dùng qua bot và mini app của tôi. Nếu tiền gói chỉ thu trên website truenest.vn, còn bot và mini app không có nút, link hay lời nhắc thanh toán nào, thì có vi phạm mục 6.2 Điều khoản nhà phát triển bot không?

> en: Hello, I sell a monthly software subscription to rental agents, who use it through my Telegram bot and mini app. If the subscription is paid only on my website truenest.vn, and the bot and mini app contain no payment button, link or mention of payment, does this violate Section 6.2 of the Bot Developer Terms?

### 11.5 Ai trả lời được câu nào
| Chỉ Telegram trả lời được | Luật sư / kế toán Việt Nam trả lời được |
|---|---|
| Gói phần mềm cho doanh nghiệp có bị coi là hàng số theo §6.2 không | Nhận Stars rồi đổi crypto ra VND có hợp pháp không |
| Thu trên web, bot im lặng, có được không | Thuế, hoá đơn cho tiền gói và phí chốt thuê |
| Bot được nói gì khi gói hết hạn | Đăng ký website bán dịch vụ, hợp đồng với môi giới |
| Quyền dùng cầu Zalo/WhatsApp nằm trong gói có tính là hàng số không | Xử lý dữ liệu cá nhân khi thu tiền |
