# NHÁP — Chính sách quyền riêng tư TrueNest (vi + en)

> **ĐÃ DUYỆT 04/12/2026** — Khanh duyệt nguyên văn (qua phiên điều phối, câu «duyệt, làm đi»). Ô [CẦN …] vẫn phải điền trước khi đăng.

> Trạng thái: NHÁP 04/12/2026, CHƯA DUYỆT, CHƯA ĐƯA LÊN TRANG NÀO.
> Khanh duyệt nguyên văn từng đoạn. Ô `[CẦN KHANH: …]` là chỗ chưa có dữ liệu thật.
> Ô `[CẦN LUẬT SƯ]` là chỗ nên có luật sư xem trước khi đăng.
> Căn cứ: Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và nghị định hướng dẫn
> (xem `docs/research/legal-privacy-2026-12-04.md`). Số liệu thời hạn lưu lấy từ trang
> Điều khoản đang chạy (mục 08) và code (`db/share.py`, `renter/renter_profile.py`).
> Văn bản này tách riêng khỏi Điều khoản sử dụng: luật yêu cầu thông báo xử lý dữ liệu
> và sự đồng ý phải rõ ràng, không gộp chung với điều khoản khác.

---

## Bản tiếng Việt

**Chính sách quyền riêng tư**
Cập nhật: [ngày đăng] · Phiên bản: privacy-2026-12

### 1. Ai chịu trách nhiệm về dữ liệu của bạn
Bên kiểm soát và xử lý dữ liệu cá nhân: TrueNest
[CHỜ LUẬT SƯ (Khanh quyết Q2 04/12): chưa có pháp nhân; điền tên, mã số thuế, địa chỉ sau khi
luật sư trả lời câu sàn TMĐT / môi giới BĐS. KHÔNG đăng chính sách lên prod khi ô này còn trống.]
Email liên hệ về dữ liệu cá nhân: hotro@truenest.vn.

Chính sách này áp dụng cho Daisy (trợ lý cho môi giới trên Telegram, mini app, và các tin
môi giới gửi qua Zalo hoặc WhatsApp), Ember (trợ lý cho người thuê trên Telegram), trang
giới thiệu căn, kho căn công khai và trang truenest.vn.

### 2. Dữ liệu chúng tôi thu thập
**Môi giới**
- Họ tên, tên người dùng và mã tài khoản Telegram, số điện thoại; Zalo, WhatsApp, Facebook
  nếu bạn cung cấp hoặc liên kết.
- Tin nhắn và ảnh bạn gửi cho Daisy (kể cả qua Zalo, WhatsApp và nhóm chat có Daisy).
- Căn bạn đăng: bài gốc, ảnh, địa chỉ, giá, thông số.
- Khách bạn quản lý: họ tên, số điện thoại, ngân sách, khu vực, nhu cầu.
- Lịch xem, giao dịch, hoa hồng, tình trạng thanh toán phí và ảnh chứng từ chuyển khoản.
- Lần bạn đồng ý điều khoản và chính sách này (phiên bản, thời điểm).

**Người thuê**
- Họ tên, mã tài khoản Telegram, ngôn ngữ, số điện thoại nếu bạn gửi.
- Tin nhắn mô tả nhu cầu và các yêu cầu hệ thống đọc ra (ngân sách, khu vực, ngày vào,
  thời hạn thuê, nội thất…).
- Căn bạn đã xem, lưu, bỏ qua; lịch xem đã đặt.

**Người đặt lịch qua trang giới thiệu căn**
- Họ tên, số điện thoại, ngày muốn xem, ghi chú.

**Dữ liệu kỹ thuật**
- Nhật ký hệ thống (thời điểm, loại thao tác, lỗi) để vận hành và chống lạm dụng.

Chúng tôi không thu số căn cước, thông tin thẻ ngân hàng, vị trí GPS của thiết bị, và không
đề nghị bạn cung cấp thông tin về sức khoẻ, tôn giáo, chính trị.
**Ảnh chứng từ chuyển khoản phí (môi giới)**: ảnh có thể chứa thông tin tài khoản ngân hàng,
là dữ liệu cá nhân nhạy cảm. Ảnh chỉ chuyển tới người vận hành TrueNest qua Telegram để xác
nhận khoản phí, không gửi cho AI, không lưu trong cơ sở dữ liệu của TrueNest. Bạn đồng ý riêng
cho việc này khi gửi ảnh.
[Khanh quyết Q1 04/12: bỏ gửi ảnh bill cho AI. CODE CHƯA ĐỔI — `account/bill_vision.py` vẫn gửi
Anthropic; chỉ đăng câu này sau khi code bỏ xong.]

### 3. Chúng tôi dùng dữ liệu để làm gì
1. Đọc tin đăng của môi giới thành căn có cấu trúc, dịch bài đăng.
2. Tìm căn hợp với nhu cầu của khách và người thuê, gửi đề xuất, nhắc lịch xem.
3. Kết nối người thuê với môi giới (theo quy tắc chia sẻ số điện thoại ở mục 4).
4. Ghi giao dịch, tính và đối soát phí giới thiệu khách, xác minh chứng từ thanh toán.
5. Hỗ trợ, trả lời câu hỏi, báo thay đổi dịch vụ.
6. Bảo đảm an toàn: chống tin rác, căn giả, gian lận phí.
7. Thống kê tổng hợp (không định danh) để cải thiện dịch vụ.

Chúng tôi không bán dữ liệu cá nhân. Chúng tôi không dùng dữ liệu của bạn để gửi quảng cáo
của bên khác. Tin nhắn giới thiệu sản phẩm của chính TrueNest chỉ gửi khi bạn đồng ý và bạn
tắt được bất cứ lúc nào.

### 4. Ai nhận dữ liệu của bạn
- **Môi giới**: nhận nhu cầu của người thuê không kèm liên hệ. Số điện thoại người thuê chỉ
  chia sẻ khi môi giới xác nhận giờ xem; đặt lịch trên trang giới thiệu căn thì số được lưu
  ngay và hiện với môi giới khi xác nhận giờ, hoặc hiện ngay nếu bạn đã là khách của môi
  giới đó.
- **Khách của môi giới**: trang giới thiệu căn hiện tên, số điện thoại, Zalo của môi giới đã gửi.
- **Kho căn công khai**: chỉ hiện giá, ảnh, thông số, bản đồ mức phường và tên công khai
  của môi giới; không hiện số điện thoại, Zalo, số nhà, tên đường, tòa nhà, ghi chú riêng.
- **Nhà cung cấp dịch vụ xử lý dữ liệu thay chúng tôi**:
  - Anthropic PBC (Hoa Kỳ) — mô hình AI Claude: đọc tin đăng, yêu cầu thuê, dịch bài đăng.
    (Đo code 04/12: Anthropic là nhà cung cấp AI duy nhất.)
  - Telegram (Telegram FZ-LLC / Telegram Messenger Inc.) — chuyển tin nhắn, ảnh, mini app.
  - Zalo (Công ty Cổ phần VNG, Việt Nam) và WhatsApp (Meta Platforms) — chỉ khi môi giới tự
    liên kết và gửi tin qua kênh đó. Tin gửi qua Zalo đi qua một tài khoản Zalo do TrueNest
    quản lý rồi chuyển vào Daisy.
  - Google (Google Maps Platform) — hiển thị ảnh bản đồ vị trí căn. Việc Google xử lý dữ
    liệu theo Chính sách quyền riêng tư của Google: https://policies.google.com/privacy
  - Cloudflare, Inc. — phân phối trang truenest.vn, đường truyền tới mini app, lưu ảnh căn
    (Cloudflare R2) và bản sao lưu dữ liệu đã mã hoá.
  - Nhà cung cấp máy chủ tại Việt Nam [CẦN KHANH: tên nhà cung cấp VPS, có muốn nêu tên].

Chúng tôi không dùng tin nhắn, ảnh hay dữ liệu của bạn để huấn luyện mô hình AI, và không
cho phép các nhà cung cấp trên làm việc đó.
- **Cơ quan nhà nước có thẩm quyền**: khi pháp luật yêu cầu.

### 5. Chuyển dữ liệu ra nước ngoài
Máy chủ chính của TrueNest đặt tại Việt Nam. Để dịch vụ chạy được, một phần dữ liệu đi qua
hoặc được xử lý ở nước ngoài: nội dung tin nhắn và ảnh gửi tới Anthropic (Hoa Kỳ) để AI
đọc; tin nhắn qua Telegram, WhatsApp; trang web qua Cloudflare; bản đồ qua Google. Các nhà
cung cấp này cam kết theo hợp đồng không dùng dữ liệu gửi qua API để huấn luyện mô hình
[CẦN LUẬT SƯ + kiểm hợp đồng từng bên trước khi giữ câu này]. TrueNest lập và lưu hồ sơ
đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài theo quy định
[CẦN LUẬT SƯ: Luật 91/2025 Điều 20 + Nghị định 356/2025 Điều 17–18, Mẫu 09: nộp Bộ Công an (A05)
trong 60 ngày từ lần chuyển đầu; miễn trừ doanh nghiệp nhỏ ở Điều 38 không nêu Điều 20 → nhiều
khả năng vẫn phải nộp].

### 6. Căn cứ xử lý và sự đồng ý của bạn
- Chúng tôi xử lý dữ liệu khi bạn đồng ý. Bạn đồng ý bằng cách bấm nút «Tôi đồng ý» trong bot
  hoặc mini app; im lặng hay tiếp tục nhắn tin không được coi là đồng ý.
- Một số xử lý cần để thực hiện thoả thuận với bạn (ví dụ ghi giao dịch và tính phí) hoặc để
  thực hiện nghĩa vụ theo pháp luật (ví dụ lưu chứng từ thanh toán).
- Bạn đồng ý riêng cho từng mục đích có lựa chọn: nhận tin giới thiệu tính năng; nhận căn tài
  trợ (người thuê). Không đồng ý các mục này vẫn dùng được dịch vụ chính.

### 7. Lưu bao lâu
| Dữ liệu | Thời hạn |
|---|---|
| Nhật ký nhận tin | 7 ngày |
| Hàng đợi tin qua Zalo/WhatsApp | 7 ngày |
| Số liệu lượt xem kho công khai | 90 ngày |
| Nhật ký trả lời | 180 ngày |
| Đặt lịch qua trang giới thiệu căn | xoá 90 ngày sau khi đường dẫn hết hạn |
| Hồ sơ người thuê | đến khi người thuê xoá |
| Tài khoản môi giới, căn, khách, lịch xem | khi tài khoản còn hoạt động; xoá trong 30 ngày kể từ khi có yêu cầu |
| Bản ghi giao dịch và phí | 5 năm kể từ ngày giao dịch [LUẬT SƯ chốt số năm theo luật kế toán/thuế] |
| Tài khoản không hoạt động 24 tháng | báo trước qua Daisy hoặc Ember, rồi xoá |
| Bản ghi đồng ý | trong thời gian lưu dữ liệu liên quan |

[Khanh quyết Q4 04/12. CODE CHƯA CÓ job xoá tài khoản 24 tháng.]

### 8. Quyền của bạn
Bạn có quyền: được biết về việc xử lý; đồng ý hoặc không đồng ý; xem và nhận bản sao dữ
liệu; sửa; xoá; hạn chế xử lý; phản đối xử lý; rút lại sự đồng ý; khiếu nại, tố cáo, khởi
kiện và yêu cầu bồi thường theo quy định pháp luật.
Rút lại đồng ý không làm mất hiệu lực của việc xử lý đã làm trước đó.

**Cách thực hiện**
- Người thuê: nút «Xóa hồ sơ của tôi» trong Ember xoá họ tên, số điện thoại, tin nhắn gốc
  và nhu cầu; thông tin môi giới đã nhận được ẩn danh; bản ghi ẩn danh về lần đã chia sẻ
  liên hệ được giữ làm căn cứ tính phí.
- Môi giới: gửi yêu cầu tới hotro@truenest.vn từ số điện thoại hoặc tài khoản Telegram đã
  đăng ký [CẦN KHANH: cách xác minh người gửi yêu cầu].
- Chúng tôi xác nhận đã nhận yêu cầu trong 2 ngày làm việc; xem hoặc sửa trong 10 ngày; rút
  đồng ý hoặc hạn chế xử lý trong 15 ngày; xoá trong 20 ngày
  [CẦN LUẬT SƯ: số ngày theo Nghị định 356/2025, đọc qua bản tóm tắt của EY, chưa đối chiếu
  chính văn. Trang Điều khoản hiện ghi xoá trong 30 ngày → phải sửa về 20 nếu đúng], và báo lý do nếu không thực hiện được (ví dụ dữ liệu phải giữ theo
  luật).

### 9. Bảo vệ dữ liệu
Kết nối mã hoá; kiểm chữ ký mỗi lần mở mini app; chỉ người vận hành được giao mới xem dữ
liệu quản trị; số điện thoại và địa chỉ chi tiết không đưa lên trang công khai; sao lưu
định kỳ. Khi có sự cố lộ dữ liệu, chúng tôi báo cơ quan có thẩm quyền và người bị ảnh
hưởng theo thời hạn luật định [CẦN LUẬT SƯ: 72 giờ].
[CẦN KHANH: chỉ giữ câu nào đúng với thực tế; tài liệu nghiên cứu mục 2 ghi bằng chứng.]

### 10. Trẻ em
Dịch vụ dành cho người từ đủ 18 tuổi. Chúng tôi không cố ý thu dữ liệu của người dưới 18
tuổi; nếu phát hiện, chúng tôi xoá.

### 11. Thay đổi chính sách
Khi thay đổi, chúng tôi ghi ngày cập nhật, báo qua Daisy hoặc Ember trước 7 ngày, và xin
đồng ý lại nếu mục đích hay bên nhận dữ liệu thay đổi.

### 12. Liên hệ
hotro@truenest.vn

---

## English version

**Privacy policy**
Updated: [publish date] · Version: privacy-2026-12

### 1. Who is responsible for your data
Data controller and processor: TrueNest [NEEDS KHANH: legal name, tax/business number, address].
Contact for personal data: hotro@truenest.vn.

This policy covers Daisy (the agent assistant on Telegram, its mini app, and messages
agents send through Zalo or WhatsApp), Ember (the renter assistant on Telegram), home
pages sent to clients, the public home list and truenest.vn.

### 2. What we collect
**Agents**
- Name, Telegram username and account ID, phone; Zalo, WhatsApp, Facebook if you give or link them.
- Messages and photos you send to Daisy (including through Zalo, WhatsApp and group chats with Daisy).
- Homes you post: the original post, photos, address, price, details.
- Clients you manage: name, phone, budget, area, needs.
- Viewings, deals, commission, fee payment status and transfer receipt photos.
- When you accepted these terms and this policy (version, time).

**Renters**
- Name, Telegram account ID, language, phone if you send it.
- The message describing your needs and what the system reads from it (budget, area,
  move-in date, length of stay, furniture…).
- Homes you viewed, saved or skipped; viewings you booked.

**People booking from a home page**
- Name, phone, preferred date, note.

**Technical data**
- System logs (time, type of action, errors) to run the service and prevent abuse.

We do not collect ID card numbers, bank card details or your device's GPS location, and we
do not ask for information about health, religion or politics.

### 3. Why we use it
1. Turn agents' posts into structured listings, and translate posts.
2. Find homes that fit clients' and renters' needs, send suggestions, remind about viewings.
3. Connect renters with agents (under the phone-sharing rules in section 4).
4. Log deals, calculate and reconcile the client introduction fee, check payment receipts.
5. Support, answer questions, announce service changes.
6. Keep the service safe: stop spam, fake homes and fee fraud.
7. Aggregate statistics (not identifying anyone) to improve the service.

We do not sell personal data. We do not use your data to send other companies' ads.
TrueNest's own product messages are sent only if you agree, and you can turn them off any time.

### 4. Who receives your data
- **Agents**: get a renter's needs without contact details. A renter's phone is shared only
  when the agent confirms a viewing time; when booking on a home page the number is saved at
  once and shown to the agent when they confirm a time, or right away if you are already
  that agent's client.
- **Agents' clients**: a home page shows the sending agent's name, phone and Zalo.
- **Public home list**: shows only price, photos, details, a ward-level map and the agent's
  public name; no phone, Zalo, house number, street, building or private notes.
- **Service providers that process data for us**:
  - Anthropic PBC (USA) — the Claude AI model: reads posts and rental requests, translates posts.
  - Telegram — carries messages, photos and the mini app.
  - Zalo (VNG Corporation, Vietnam) and WhatsApp (Meta Platforms) — only if an agent links and
    uses that channel. Messages sent through Zalo pass through a Zalo account TrueNest manages
    and are then passed to Daisy.
  - Google (Google Maps Platform) — map images for homes. Google handles data under the
    Google Privacy Policy: https://policies.google.com/privacy
  - Cloudflare, Inc. — serves truenest.vn and the connection to the mini app, stores home
    photos (Cloudflare R2) and encrypted backups.
  - Our server host in Vietnam.

We do not use your messages, photos or data to train AI models, and we do not let the
providers above do so.
- **Competent authorities**: when the law requires it.

### 5. Data sent abroad
TrueNest's main server is in Vietnam. For the service to work, some data passes through or
is processed abroad: message text and photos sent to Anthropic (USA) for the AI to read;
messages through Telegram and WhatsApp; the website through Cloudflare; maps through Google.
These providers commit by contract not to train models on data sent through their API.
TrueNest prepares and keeps a cross-border transfer impact assessment as the law requires.

### 6. Legal basis and your consent
- We process data with your consent. You consent by tapping "I agree" in the bot or mini
  app; silence or simply continuing to chat does not count as consent.
- Some processing is needed to carry out our agreement with you (for example logging deals
  and calculating fees) or to meet legal duties (for example keeping payment records).
- Optional purposes need their own consent: feature news; sponsored homes (renters). You can
  use the main service without them.

### 7. How long we keep it
| Data | Kept for |
|---|---|
| Message intake log | 7 days |
| Zalo/WhatsApp relay queue | 7 days |
| Public list view stats | 90 days |
| Reply log | 180 days |
| Bookings from a home page | deleted 90 days after the link expires |
| Renter profile | until the renter deletes it |
| Agent account, homes, clients, viewings | while the account is active; deleted within 30 days of a request |
| Deal and fee records | 5 years from the deal |
| Accounts inactive for 24 months | we warn you through Daisy or Ember, then delete |
| Consent records | as long as the related data |

### 8. Your rights
You have the right to: know about the processing; consent or refuse; see and get a copy of
your data; correct it; delete it; restrict processing; object to processing; withdraw
consent; complain, report and sue, and claim compensation as the law provides.
Withdrawing consent does not undo processing done before.

**How**
- Renters: "Delete my profile" in Ember deletes your name, phone, original message and needs;
  what agents received is anonymised; an anonymous record of each shared contact is kept
  because the fee is based on it.
- Agents: email hotro@truenest.vn from the phone or Telegram account you registered.
- We reply within [NEEDS LAWYER] and explain if we cannot act (for example data the law makes us keep).

### 9. Keeping data safe
Encrypted connections; a signature check each time the mini app opens; only assigned
operators can see admin data; phone numbers and detailed addresses never go on public pages;
regular backups. If a data breach happens, we notify the authority and affected people
within the time the law sets.

### 10. Children
The service is for people 18 and over. We do not knowingly collect data from anyone under
18; if we find it, we delete it.

### 11. Changes
When this policy changes we show the update date, tell you through Daisy or Ember 7 days
ahead, and ask again for consent if the purposes or recipients change.

### 12. Contact
hotro@truenest.vn
