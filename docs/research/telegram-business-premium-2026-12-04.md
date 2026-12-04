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
- Điều khoản §6.2: hàng và dịch vụ số bán qua bot hoặc mini app phải thu "exclusively" bằng Telegram Stars. Vi phạm có thể bị cảnh báo, gỡ khỏi bản Telegram trên kho ứng dụng, hoặc chấm dứt. [XM]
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

## 4. Câu hỏi cần Khanh quyết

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
