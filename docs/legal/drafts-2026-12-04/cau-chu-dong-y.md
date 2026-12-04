# NHÁP — Chỗ xin đồng ý trong bot / mini app / trang /s/ (vi + en)

> **ĐÃ DUYỆT 04/12/2026** — Khanh duyệt nguyên văn (qua phiên điều phối, câu «duyệt, làm đi»). Ô [CẦN …] vẫn phải điền trước khi đăng.

> Trạng thái: NHÁP 04/12/2026, CHƯA DUYỆT, CHƯA CODE. Khanh duyệt nguyên văn.
> Hiện trạng đã đo: `/start` bot môi giới (`bot.py:503-519`) chào rồi hỏi tên, không có đồng ý
> hay link chính sách. Đồng ý duy nhất đang có là điều khoản phí (`db/broker_terms.py`, bảng
> `broker_terms_acceptance` chỉ thêm dòng, có phiên bản). Đề xuất dùng lại đúng bảng đó (hoặc
> bảng anh em `consent_log`) để ghi đồng ý quyền riêng tư theo phiên bản `privacy-2026-12`.
> Luật: đồng ý phải là hành động chủ động (bấm nút); im lặng/tiếp tục nhắn không tính; từng
> mục đích tuỳ chọn có đồng ý riêng; rút lại dễ như lúc đồng ý.
> Mỗi câu ≤ 4 dòng trên điện thoại; nút không cụt chữ (luật 16/11).

## Đ1. Bot môi giới (Daisy) — tin đầu tiên khi `/start` lần đầu, trước khi hỏi tên
**vi**
> Chào anh/chị, em là Daisy. Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại,
> tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin.
> Chi tiết ở Chính sách quyền riêng tư. Anh/chị đồng ý thì bấm nút dưới.

Nút: `[Tôi đồng ý]` `[Xem chính sách]` (mở `truenest.vn/quyen-rieng-tu`)

**en**
> Hi, I'm Daisy. To post homes and find clients for you, I keep your name, phone, and the
> messages and photos you send, and I use the Claude AI (Anthropic, USA) to read them.
> Details are in the Privacy policy. Tap below if you agree.

Buttons: `[I agree]` `[Read the policy]`

Chưa bấm «Tôi đồng ý»: bot trả lời mọi tin bằng câu nhắc ngắn + lại hai nút (không im lặng —
luật 01/12), không lưu tin. Môi giới cũ (đã dùng trước khi có chính sách): gửi một lần tin Đ1
kèm câu «TrueNest vừa có Chính sách quyền riêng tư» và chờ bấm. Khanh quyết Q3 04/12: cho hạn
7 ngày (nhắc lại giữa chừng); hết 7 ngày chưa bấm thì bot không xử lý tin, chỉ trả câu nhắc + nút.

## Đ2. Bot khách (Ember) — tin đầu tiên khi `/start`, theo ngôn ngữ của khách
**vi**
> Chào bạn, mình là Ember. Mình lưu tin bạn mô tả nhu cầu thuê và dùng AI (Anthropic, Hoa Kỳ)
> để đọc. Số điện thoại của bạn chỉ gửi cho môi giới khi họ xác nhận giờ xem. Hồ sơ lưu tới
> khi bạn xoá, bạn xoá được bất cứ lúc nào.
(Luật Bảo vệ quyền lợi người tiêu dùng 2023 Điều 17: phải báo mục đích, phạm vi, thời hạn lưu trước khi thu.)

Nút: `[Đồng ý và bắt đầu]` `[Xem chính sách]`

**en**
> Hi, I'm Ember. I keep the message where you describe what you want to rent and use an AI
> (Anthropic, USA) to read it. Your phone goes to an agent only when they confirm a viewing
> time. Your profile is kept until you delete it, which you can do any time.

Buttons: `[Agree and start]` `[Read the policy]`
[Các bản ko/ru/zh: dịch sau khi Khanh duyệt bản vi/en.]

## Đ3. Khách thuê bấm chia sẻ số điện thoại (trước nút request_contact, `renter/renter_text.py:681`)
**vi**
> Số điện thoại chỉ gửi cho môi giới của căn bạn chọn, khi họ xác nhận giờ xem.

**en**
> Your number goes only to the agent of the home you picked, once they confirm a viewing time.

(Bấm nút chia sẻ của Telegram là hành động chủ động → đủ làm đồng ý cho mục đích này; câu trên
là phần thông báo phải đi kèm.)

## Đ4. Form đặt lịch trên trang giới thiệu căn `/s/` (người không đăng nhập)
Ô đánh dấu, **mặc định không tích**, nút Gửi chỉ bật khi đã tích:
**vi** `☐ Tôi đồng ý gửi họ tên và số điện thoại cho [tên môi giới] để hẹn xem căn. Chính sách quyền riêng tư`
**en** `☐ I agree to share my name and phone with [agent name] to book a viewing. Privacy policy`

## Đ5. Môi giới nhập khách mới (mini app «Thêm khách» và khi bot đọc khách từ tin)
Một dòng nhỏ dưới form, không phải nút:
**vi** > Chỉ nhập số của khách khi khách đồng ý cho anh/chị lưu để tìm căn.
**en** > Only add a client's number if they agreed you can keep it to find homes.

## Đ6. Bật chế độ Thư ký (Telegram Business, `broker_clients/feat_secretary.py`)
**vi**
> Khi bật, Daisy đọc các chat anh/chị chọn để soạn sẵn trả lời. Tin không phải nhu cầu thuê bị
> bỏ ngay, không lưu. Anh/chị nên báo khách là mình dùng trợ lý soạn tin.

Nút: `[Bật Thư ký]` `[Để sau]`
**en**
> When on, Daisy reads the chats you choose to draft replies. Messages that aren't rental
> requests are dropped at once, not kept. You should tell clients you use an assistant.

Buttons: `[Turn on]` `[Later]`
[CẦN LUẬT SƯ: khách của môi giới chưa từng đồng ý với TrueNest — xác định căn cứ xử lý.]

## Đ7. Liên kết Zalo / WhatsApp
**vi** > Tin anh/chị gửi qua Zalo/WhatsApp sẽ chuyển vào Daisy và được xử lý như tin Telegram.
**en** > Messages you send through Zalo/WhatsApp are passed to Daisy and handled like Telegram messages.

## Đ8. Tin giới thiệu tính năng (tuỳ chọn, tách riêng)
Trong Cài đặt, mặc định TẮT:
**vi** `Nhận tin về tính năng mới của TrueNest` (công tắc)
**en** `Get news about new TrueNest features` (toggle)

## Đ9. Hồ sơ bot (không phải câu chữ người dùng gõ)
- @BotFather → cả 4 bot (MG, khách, staging × 2): đặt Privacy Policy URL = trang chính sách.
- Lệnh `/privacy` ở cả hai bot: một câu + link + (khách) nút «Xóa hồ sơ của tôi».
- Mini app: dòng «Quyền riêng tư» trong Cài đặt mở trang chính sách.
