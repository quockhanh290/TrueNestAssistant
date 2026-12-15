# TrueNest — Câu chữ bot đã duyệt

Nguồn đối chiếu: bản trích xuất commit `399cda9d` (14/12/2026). Cập nhật 15/12/2026.

Chỉ nội dung được người dùng xác nhận rõ ràng mới được đưa vào file này. Giữ nguyên từng chữ, dấu câu, emoji và biến động. Vị trí mã nguồn là tham chiếu, cần kiểm tra cú pháp biến khi triển khai. Không thay đổi UI design, logic nghiệp vụ hoặc mã nguồn trong đợt duyệt.

## Trạng thái

- D00, D01, D02: đã duyệt.
- D03.1–D03.7: đã duyệt toàn bộ D03.
- D04.1–D04.7: đã duyệt toàn bộ D04 (141 mục; D04.7 gồm 57 mục).
- D05.1: đã duyệt 12 mục; D05.2: đã duyệt 18 mục.
- D05.3: đã duyệt toàn bộ 29 mục (5 phần).
- Các nhóm còn lại: chưa duyệt.

## D00 — Quy chuẩn giao tiếp

- G01: professional — Thư ký chuyên nghiệp, tự nhiên, chủ động.
- G02: Em – Anh/Chị.
- G03: friendly — Thân thiện, chuyên nghiệp, hỗ trợ từng bước.
- G04: Mình – Bạn.
- G05: context — Chọn lọc theo ngữ cảnh, giữ emoji chức năng, hạn chế emoji cảm xúc.
- G06: structured — Kết quả trước, chi tiết sau, kết thúc bằng hướng dẫn nếu cần.
- G07: neutral — Trung tính, chính xác, chuyên nghiệp, không đùa.
- G08: (trống).

## D01 — Daisy onboarding

### D01.1 — Đồng ý điều khoản

#### D01.1.1 | account/consent_text.py:3
Chào anh/chị, em là Daisy, trợ lý AI của TrueNest.

Để hỗ trợ anh/chị tạo tin đăng và tìm khách hàng, em cần lưu tên, số điện thoại, tin nhắn và hình ảnh anh/chị gửi. TrueNest sử dụng AI Claude (Anthropic, Hoa Kỳ) để xử lý nội dung tin nhắn.

Anh/chị vui lòng đọc Điều khoản sử dụng và Chính sách quyền riêng tư trước khi đồng ý bắt đầu.

#### D01.1.2 | account/consent_text.py:4
Em chưa lưu tin nhắn vừa rồi. Anh/chị đọc và đồng ý điều khoản trước, sau đó gửi lại tin nhắn cho em nhé.

#### D01.1.3 | account/consent_text.py:5
Anh/chị cần đồng ý điều khoản để bắt đầu sử dụng Daisy.

#### D01.1.4 | account/consent_text.py:6
Em chưa lưu tin nhắn vừa rồi. Anh/chị mở Daisy trên Telegram để đọc và đồng ý điều khoản, sau đó gửi lại tin nhắn nhé.

#### D01.1.5 | account/consent_text.py:7
TrueNest đã cập nhật Điều khoản sử dụng và Chính sách quyền riêng tư.

Anh/chị vui lòng đọc và đồng ý với nội dung cập nhật trước ngày {dd/mm} để tiếp tục sử dụng Daisy.

#### D01.1.6 | account/consent_text.py:8
Cảm ơn anh/chị. Em đã sẵn sàng tiếp nhận tin nhắn của anh/chị.

#### D01.1.7 | account/consent_text.py:11
TrueNest cập nhật Điều khoản sử dụng từ ngày {dd/mm}.

Nội dung thay đổi: {changes}.

<<Pn>> vui lòng chọn Đọc và đồng ý để tiếp tục nhận khách hàng mới từ TrueNest. Những khách hàng đang được xử lý vẫn áp dụng điều khoản trước đó.

#### D01.1.8 | account/consent_text.py:12
Đọc và đồng ý

### D01.2 — Quyền tham gia chương trình thử nghiệm

#### D01.2.1 | account/groupgate_text.py:38
TrueNest đang trong giai đoạn thử nghiệm

#### D01.2.2 | account/groupgate_text.py:42
TrueNest hiện dành cho môi giới thuộc nhóm thử nghiệm.

#### D01.2.3 | account/groupgate_text.py:46
TrueNest hiện dành cho môi giới thuộc nhóm thử nghiệm. Anh/chị có thể liên hệ TrueNest để đăng ký tham gia.

#### D01.2.4 | account/groupgate_text.py:52
TrueNest hiện dành cho môi giới thuộc nhóm thử nghiệm.

#### D01.2.5 | account/groupgate_text.py:56
Liên hệ TrueNest để đăng ký tham gia.

#### D01.2.6 | account/groupgate_text.py:62
{Pn} đã được cấp quyền sử dụng TrueNest.

{Pn} chọn Bắt đầu, em sẽ hướng dẫn tạo tin đăng đầu tiên nhé.

### D01.3 — Chào hỏi và giới thiệu Daisy

#### D01.3.1 | bot.py:643
👋 Chào {get_pronoun(uid)}, em là Daisy, trợ lý AI của TrueNest dành cho môi giới cho thuê bất động sản tại Đà Nẵng.

Em sẽ hỗ trợ {get_pronoun(uid)}:

📝 Tạo tin đăng và quản lý danh mục cho thuê.
👥 Quản lý khách hàng, tìm căn phù hợp và nhắc chăm sóc khách.
📅 Quản lý lịch xem nhà và theo dõi giao dịch.

{PRONOUN_QUESTION}

#### D01.3.2 | intake/feat_intake.py:108
Em nên gọi là anh hay chị ạ?

#### D01.3.3 | bot.py:651–652
Anh
Chị

### D01.4 — Thiết lập thông tin cá nhân

#### D01.4.1 | bot.py:686
{pronoun.capitalize()} cho em xin số điện thoại để khách hàng có thể liên hệ khi cần nhé.

{pronoun.capitalize()} có thể bỏ qua bước này.

#### D01.4.2 | bot.py:573; intake/feat_intake.py:102
{pn.capitalize()} cho em xin số điện thoại để khách hàng có thể liên hệ khi cần nhé.

{pn.capitalize()} có thể bỏ qua bước này.

#### D01.4.3 | intake/feat_intake.py:113
Em sẽ sử dụng tên Telegram hiện tại của {pn}: {name}.

{pn.capitalize()} muốn giữ tên này hay sử dụng tên khác ạ?

#### D01.4.4 | intake/feat_intake.py:114
{pn.capitalize()} muốn sử dụng tên hiện tại trên Telegram hay một tên khác ạ?

#### D01.4.5 | bot.py:751
Số điện thoại chưa đúng định dạng. {get_pronoun(uid).capitalize()} kiểm tra và nhập lại số gồm 10 chữ số nhé.

Ví dụ: 0905123456.

#### D01.4.6 | bot.py:575, 641, 689
Bỏ qua

### D01.5 — Hoàn tất onboarding

#### D01.5.1 | bot.py:708
✅ Đã hoàn tất thiết lập hồ sơ

Hồ sơ của {pn} có điểm uy tín. Điểm uy tín càng cao, {pn} càng được ưu tiên giới thiệu khách hàng từ TrueNest.

Để cải thiện điểm uy tín:
• Cung cấp đầy đủ thông tin tin đăng.
• Thường xuyên xác nhận và cập nhật tình trạng căn.

Bây giờ, {pn} có thể gửi tin đăng đầu tiên cho em. Chỉ cần gửi nội dung và hình ảnh như khi đăng bài trong nhóm, em sẽ hỗ trợ xử lý thông tin.

#### D01.5.2 | bot.py:718
📝 Tạo tin đăng đầu tiên

#### D01.5.3 | bot.py:727
📝 Chuyển tiếp tin đăng

#### D01.5.4 | bot.py:720, 728
☰ Trang chính

### D01.6 — Chào người dùng quay lại

#### D01.6.1 | bot.py:584
Chào {pn}!

{feat_menu.menu_text(u.id)}

Để tạo tin đăng mới, {pn} chỉ cần chuyển tiếp tin đăng kèm hình ảnh từ Telegram, Zalo, WhatsApp hoặc sao chép nội dung bài đăng Facebook và gửi cho em.

## D02 — Daisy: Menu và hướng dẫn sử dụng

### D02.1 — Menu chính và menu quản lý

#### D02.1.1 | account/feat_menu.py:35,89; core/utils.py:71
Quản lý căn

#### D02.1.2 | account/feat_menu.py:36,95
Quản lý khách hàng

#### D02.1.3 | account/feat_menu.py:55
Tạo tin đăng

#### D02.1.4 | account/feat_menu.py:56
Danh sách căn

#### D02.1.5 | account/feat_menu.py:57
Mở Quản lý căn

#### D02.1.6 | account/feat_menu.py:63
Thêm khách hàng

#### D02.1.7 | account/feat_menu.py:64
Danh sách khách hàng

#### D02.1.8 | account/feat_menu.py:65
Khách đang tìm nhà

#### D02.1.9 | account/feat_menu.py:66
Mở Quản lý khách hàng

#### D02.1.10 | core/utils.py:70
📝 Tạo tin đăng mới

#### D02.1.11 | core/utils.py:73
👥 Khách hàng

#### D02.1.12 | core/utils.py:74
✍️ Tạo bài đăng

#### D02.1.13 | core/utils.py:75
📅 Lịch xem nhà

#### D02.1.14 | core/utils.py:76
🤝 Kết nối môi giới

#### D02.1.15 | core/utils.py:77
💰 Hoa hồng

#### D02.1.16 | core/utils.py:78
💬 Mẫu tin nhắn

#### D02.1.17 | core/utils.py:79
💎 Premium

#### D02.1.18 | core/utils.py:80
📊 Hồ sơ

#### D02.1.19 | core/utils.py:81
❓ Hướng dẫn

#### D02.1.20 | core/utils.py:65; bot.py:501
☰ Trang chính

### D02.2 — Tổng hợp công việc tại trang chính

#### D02.2.1 | account/feat_menu.py:24
Các lệnh hỗ trợ: {' · '.join(('/' + command for command, _ in MENU_COMMANDS))}

#### D02.2.2 | account/feat_menu.py:79
• Hiện chưa có công việc cần xử lý.

#### D02.2.3 | account/feat_menu.py:83
Công việc hôm nay
{'\n'.join(today_lines(broker_id))}

### D02.3 — Hướng dẫn sử dụng tổng quan

#### D02.3.1 | bot.py:472
📖 **Hướng dẫn sử dụng TrueNest**

Em có thể hỗ trợ {pn} những công việc sau:

1. Tạo tin đăng: chuyển tiếp tin đăng kèm hình ảnh từ Telegram, Zalo, WhatsApp hoặc sao chép nội dung bài đăng Facebook và gửi cho em.
2. Quản lý căn: xem, chỉnh sửa thông tin và cập nhật trạng thái căn.
3. Quản lý khách hàng: lưu thông tin và theo dõi nhu cầu tìm nhà.
4. Giới thiệu căn: tạo bài đăng và soạn tin nhắn gửi khách hàng từ những căn đã lưu.
5. Quản lý lịch xem nhà và nhận thông báo nhắc việc.
6. Xem quyền lợi các gói dịch vụ và nâng cấp Premium.

Gói Miễn phí hỗ trợ soạn tin nhắn bằng tiếng Việt và tiếng Anh. Gói Premium hỗ trợ thêm tiếng Trung, Hàn và Nga.

{pn.capitalize()} có thể xem toàn bộ danh mục cho thuê tại mục Quản lý căn.

{cmds}

{pn.capitalize()} chọn chủ đề bên dưới để xem hướng dẫn chi tiết nhé.

### D02.4 — Hướng dẫn theo từng chức năng

#### D02.4.1 | bot.py:486
🏠 **Quản lý căn**

/menu → Quản lý căn
/edit → Chỉnh sửa tin đăng

Để tạo tin đăng mới, {pn} gửi nội dung và hình ảnh của căn cho em.

Tại trang chi tiết căn, {pn} có thể cập nhật trạng thái, hình ảnh và ngày có thể vào ở.

#### D02.4.2 | bot.py:487
👥 **Quản lý khách hàng**

/clients → Danh sách khách hàng

{pn.capitalize()} có thể lưu nhu cầu tìm nhà, theo dõi trạng thái và lịch sử liên hệ của từng khách hàng.

Em sẽ nhắc {pn} khi có khách hàng cần chăm sóc.

#### D02.4.3 | bot.py:488
✍️ **Giới thiệu căn**

• Chọn căn → Viết bài để tạo bài đăng.
• Chọn khách → Gửi tin để giới thiệu căn phù hợp với nhu cầu của khách hàng.

Gói Premium hỗ trợ thêm ngôn ngữ và tính năng gợi ý tự động.

#### D02.4.4 | bot.py:489
💎 **Gói Premium**

/premium → Xem gói Premium

Premium hỗ trợ tìm kiếm bằng ngôn ngữ tự nhiên, sử dụng thêm ngôn ngữ khi soạn nội dung và đăng nhu cầu tìm căn lên mạng lưới môi giới.

### D02.5 — Các nút trong menu hướng dẫn

#### D02.5.1 | bot.py:495
🏠 Quản lý căn

#### D02.5.2 | bot.py:496
👥 Quản lý khách

#### D02.5.3 | bot.py:497
✍️ Giới thiệu căn

#### D02.5.4 | bot.py:498
💎 Gói dịch vụ

#### D02.5.5 | bot.py:500
📖 Danh sách lệnh

#### D02.5.6 | bot.py:501
☰ Trang chính

### D02.6 — Hướng dẫn thao tác và các chế độ sử dụng

#### D02.6.1 | account/help_commands.py:180
Đặt lịch xem nhà

#### D02.6.2 | account/help_commands.py:183
Mở thông tin căn và chọn Hẹn xem

#### D02.6.3 | account/help_commands.py:184
Chọn khách hàng, ngày và giờ xem nhà

#### D02.6.4 | account/help_commands.py:185
Lịch xem nhà hôm nay được hiển thị tại Trang chính

#### D02.6.5 | account/help_commands.py:187
Sử dụng /viewings để xem các lịch hẹn sắp tới

#### D02.6.6 | account/help_commands.py:193
Cập nhật tình trạng căn

#### D02.6.7 | account/help_commands.py:196
Em sẽ nhắc xác nhận những căn quá 7 ngày chưa được xác nhận lại

#### D02.6.8 | account/help_commands.py:197
Thông tin nhắc việc được hiển thị tại Trang chính

#### D02.6.9 | account/help_commands.py:198
Xác nhận căn còn trống hoặc đã cho thuê

#### D02.6.10 | account/help_commands.py:200
Những căn quá 60 ngày chưa được xác nhận lại sẽ tự động bị ẩn

#### D02.6.11 | account/help_commands.py:206
TrueNest: Quản lý căn, khách hàng và lịch xem nhà

#### D02.6.12 | account/help_commands.py:209
Chọn Menu hoặc sử dụng /menu để mở Trang chính

#### D02.6.13 | account/help_commands.py:210
Quản lý căn, Quản lý khách hàng, Hồ sơ

#### D02.6.14 | account/help_commands.py:211
Cài đặt: màu giao diện, kiểu hiển thị danh sách và liên kết

#### D02.6.15 | account/help_commands.py:213
Môi giới chủ động thực hiện thao tác gửi tin nhắn cho khách hàng

#### D02.6.16 | account/help_commands.py:252
Giới thiệu căn cho khách hàng

#### D02.6.17 | account/help_commands.py:273
Trả lời khách hàng

## D03 — Daisy: Tiếp nhận và tạo tin đăng (đã duyệt toàn bộ)

### D03.1 — Hướng dẫn tạo tin đăng

#### D03.1.1 | intake/feat_intake.py:9222
📝 **Tạo tin đăng mới**

{get_pronoun(uid).capitalize()} chỉ cần chuyển tiếp tin đăng kèm hình ảnh từ Telegram, Zalo, WhatsApp hoặc sao chép nội dung bài đăng Facebook và gửi cho em.

Em sẽ tự động trích xuất giá thuê, diện tích, địa chỉ, tiện ích và các thông tin liên quan. Nếu còn thiếu thông tin, em sẽ hỏi thêm trước khi lưu vào danh mục cho thuê.

💡 Tin đăng có thông tin đầy đủ, chính xác sẽ có điểm chất lượng cao hơn và được ưu tiên hiển thị cho khách hàng.

#### D03.1.2 | intake/feat_intake.py:9242
💡 **Cải thiện chất lượng tin đăng**

{get_pronoun(uid).capitalize()} nên cung cấp đầy đủ thông tin chính xác về địa chỉ, tiện ích và những điểm nổi bật của căn.

Tin đăng có điểm chất lượng cao được ưu tiên hiển thị và có nhiều cơ hội tiếp cận khách hàng phù hợp hơn.

⚠️ Chỉ cung cấp thông tin đúng với thực tế. Thông tin sai lệch về tiện ích có thể làm giảm điểm uy tín nếu bị khách hàng báo cáo.

### D03.2 — Tiếp nhận và xử lý thông tin

#### D03.2.1 | intake/feat_intake.py:345
Em đã nhận được hình ảnh và đang xử lý thông tin tin đăng của {get_pronoun(uid)}…

#### D03.2.2 | bot.py:221
Em chưa xử lý được nội dung của tin nhắn đã chỉnh sửa. {pn.capitalize()} gửi lại nội dung bằng tin nhắn mới nhé.

#### D03.2.3 | bot.py:213
Em xin lỗi {get_pronoun(chat.id)} vì phản hồi chậm.

#### D03.2.4 | intake/feat_intake.py:7834
Em đã tiếp nhận nội dung mô tả đi kèm video. Hiện em chỉ hỗ trợ lưu hình ảnh, chưa hỗ trợ lưu video.

#### D03.2.5 | intake/feat_intake.py:543
Em sẽ hiển thị tin đăng này sau khi anh/chị hoàn tất xác nhận tin đăng hiện tại.

### D03.3 — Hỏi bổ sung thông tin còn thiếu

#### D03.3.1 | intake/feat_intake.py:7078 | Giá thuê
Giá thuê căn này là bao nhiêu một tháng ạ?

#### D03.3.2 | intake/feat_intake.py:7079 | Số điện thoại
Tin đăng còn thiếu số điện thoại liên hệ. {pn.capitalize()} bổ sung giúp em nhé.

#### D03.3.3 | intake/feat_intake.py:7080 | Hình ảnh
{pn.capitalize()} gửi thêm hình ảnh của căn này giúp em nhé. Hình ảnh đầy đủ sẽ giúp khách hàng dễ dàng tìm hiểu thông tin căn hơn.

#### D03.3.4 | intake/feat_intake.py:7081 | Khu vực
Căn này nằm ở khu vực nào ạ?

#### D03.3.5 | intake/feat_intake.py:7082 | Số phòng ngủ
Căn này có bao nhiêu phòng ngủ ạ?

#### D03.3.6 | intake/feat_intake.py:7083 | Số phòng tắm
Căn này có bao nhiêu phòng tắm ạ?

#### D03.3.7 | intake/feat_intake.py:7084 | Loại hình bất động sản
Đây là loại hình bất động sản nào ạ?

#### D03.3.8 | intake/feat_intake.py:7085 | Tình trạng nội thất
Nội thất của căn này như thế nào ạ?

#### D03.3.9 | intake/feat_intake.py:7086 | Ngày có thể vào ở
Khách có thể vào ở từ ngày nào ạ? (Ví dụ: 15/11)

#### D03.3.10 | intake/feat_intake.py:7087 | Thời hạn thuê
Thời hạn thuê tối thiểu là bao nhiêu tháng ạ?

#### D03.3.11 | intake/feat_intake.py:7088 | Đặt cọc
Cần đặt cọc bao nhiêu tháng tiền thuê ạ?

#### D03.3.12 | intake/feat_intake.py:7089 | Thú cưng
Căn này có cho phép nuôi thú cưng không ạ?

### D03.4 — Bổ sung và chỉnh sửa thông tin

#### D03.4.1 | intake/feat_intake.py:883,7217 | Nút bổ sung thông tin
Bổ sung thông tin

#### D03.4.2 | intake/feat_intake.py:7213 | Danh sách thông tin còn thiếu
{f'{ask_lead}\n' if ask_lead else ''}Thông tin cần bổ sung: {', '.join((listing_rules.listing_field_label(name).lower() for name in all_fields))}.

#### D03.4.3 | intake/feat_intake.py:914 | Chưa hiểu nội dung bổ sung
Tin đăng này đang chờ bổ sung thông tin.

Em chưa xác định được thông tin cần cập nhật từ tin nhắn vừa rồi. {pn.capitalize()} có thể gửi lại nội dung cụ thể hơn (ví dụ: Sơn Trà, 2 phòng tắm, trống ngay) hoặc chọn Bổ sung thông tin bên dưới.

#### D03.4.4 | intake/feat_intake.py:926 | Đã bổ sung một phần
Em đã cập nhật: {done}.

Thông tin còn thiếu: {rest}.

#### D03.4.5 | intake/feat_intake.py:931 | Đã ghi nhận bổ sung
Em đã cập nhật: {done}.

#### D03.4.6 | intake/feat_intake.py:724 | Không phát hiện thông tin mới
Em chưa tìm thấy thông tin mới cần cập nhật.



#### D03.4.7 | intake/feat_intake.py:726 | Xác nhận thay đổi trường dữ liệu
Em đã cập nhật {', '.join(labels)}. ✓



#### D03.4.8 | intake/feat_intake.py:727 | Xác nhận cập nhật chung
Em đã cập nhật thông tin. ✓



#### D03.4.9 | intake/feat_intake.py:777 | Thông tin mới khác thông tin cũ
Em phát hiện thông tin {label} có sự thay đổi:

• Hiện tại: {old}
• Thông tin mới: {new}

{pn_cap} muốn cập nhật hay giữ nguyên thông tin hiện tại ạ?

#### D03.4.10 | intake/feat_intake.py:780 | Phát hiện thông tin không nhất quán
Thông tin {label} mới khác với nội dung đã ghi nhận. {pn_cap} muốn cập nhật hay giữ nguyên thông tin hiện tại ạ?

#### D03.4.11 | intake/feat_intake.py:769 | Nút cập nhật
Cập nhật

#### D03.4.12 | intake/feat_intake.py:770 | Nút giữ dữ liệu
Giữ nguyên

#### D03.4.13 | intake/feat_intake.py:940 | Giá thuê âm
Giá thuê không thể là số âm. {get_pronoun(uid).capitalize()} nhập lại giá thuê theo tháng nhé (ví dụ: 13 triệu).

### D03.5 — Thông tin mặc định và xác nhận tin đăng

#### D03.5.1 | intake/feat_intake.py:593 | Nhãn đặt cọc
💵 Đặt cọc:

#### D03.5.2 | intake/feat_intake.py:593 | Nhãn thời hạn thuê
📆 Thời hạn thuê tối thiểu:

#### D03.5.3 | intake/feat_intake.py:594 | Nhãn thú cưng
🐾 Thú cưng:

#### D03.5.4 | intake/feat_intake.py:612 | Ngày trống mặc định
📅 Trống ngay {DEFAULT_MARK}

#### D03.5.5 | intake/feat_intake.py:647 | Khôi phục tin có dữ liệu chưa hợp lệ
{'\n'.join(confirming['field_errors'])}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}

#### D03.5.6 | intake/feat_intake.py:655 | Khôi phục tin chưa xác nhận
Tin đăng này chưa được xác nhận trước khi hệ thống khởi động lại.

{pn.capitalize()} kiểm tra thông tin và chọn Đúng rồi, lưu tin để tiếp tục hoặc sử dụng /huy để hủy nhé.

#### D03.5.7 | intake/feat_intake.py:4762 | Lưu phần thông tin hợp lệ
{retry}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}

#### D03.5.8 | intake/feat_intake.py:4873 | Hiển thị tin cần xác nhận tiếp theo
{'\n'.join(nxt['field_errors'])}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}

### D03.6 — Xác nhận lưu tin đăng thành công

#### D03.6.1 | intake/feat_intake.py:4897 | Lưu tin từ ứng dụng
✅ Đã lưu tin đăng **{html.escape(name)}** từ ứng dụng TrueNest.

#### D03.6.2 | intake/feat_intake.py:4900 | Thông tin còn thiếu sau khi lưu

Thông tin cần bổ sung: {', '.join((listing_rules.listing_field_label(f).lower() for f in missing))}.

#### D03.6.3 | intake/feat_intake.py:4905 | Nút xem khách phù hợp
👥 Khách hàng phù hợp

#### D03.6.4 | intake/feat_intake.py:5245 | Lưu nhanh có thông báo bổ sung
{fastpath_lead}, tin đăng đã được lưu. ✅

#### D03.6.5 | intake/feat_intake.py:5245 | Lưu nhanh
✅ Đã lưu tin đăng

#### D03.6.6 | intake/feat_intake.py:5290 | Lưu tin và hỏi tạo tin tiếp theo
✅ Đã lưu tin đăng

{html.escape(str(title))}

Anh/chị có muốn tạo thêm tin đăng không?

#### D03.6.7 | intake/feat_intake.py:5290 (đoạn tiếp theo) | Gợi ý bổ sung thông tin không bắt buộc


Thông tin có thể bổ sung sau để hoàn thiện tin đăng: {', '.join(optional_missing)}.

#### D03.6.8 | intake/feat_intake.py:5269 | Nút tạo tin tiếp theo
➕ Tạo thêm tin đăng

#### D03.6.9 | intake/feat_intake.py:5270 | Nút hoàn tất
✅ Hoàn tất

#### D03.6.10 | intake/feat_intake.py:5282 | Nút bỏ qua
Bỏ qua

#### D03.6.11 | intake/feat_intake.py:7824 | Hoàn thành lưu sau khi nhận ảnh
✅ Em đã lưu tin đăng.

### D03.7 — Tạo tin đăng theo từng bước

#### D03.7.1 | intake/feat_intake.py:9140 | Hỏi mức đặt cọc
Cần đặt cọc bao nhiêu tháng tiền thuê ạ? (Có thể nhập số tháng khác) {tag}

#### D03.7.2 | intake/feat_intake.py:9159 | Hỏi chu kỳ thanh toán
Chu kỳ thanh toán tiền thuê như thế nào ạ? {tag}

#### D03.7.3 | intake/feat_intake.py:9174 | Chọn tiện ích
Căn này có những tiện ích nổi bật nào ạ?

Anh/chị có thể chọn nhiều tiện ích, sau đó chọn ✅ Hoàn tất. {tag}

#### D03.7.4 | intake/feat_intake.py:9172 | Nút hoàn tất chọn tiện ích
✅ Hoàn tất

#### D03.7.5 | intake/feat_intake.py:9178 | Hướng dẫn gửi ảnh
📸 {get_pronoun(broker_id).capitalize()} gửi từ 1 đến 20 ảnh của căn nhé.

Nếu không nhận thêm ảnh trong 5 giây, em sẽ tiếp tục hỏi thông tin. {tag}

#### D03.7.6 | intake/feat_intake.py:9183 | Nút hoàn tất
Hoàn tất ⏭️

#### D03.7.7 | intake/feat_intake.py:9184 | Hỏi thông tin bổ sung
Anh/chị có muốn bổ sung thêm thông tin về căn không? (Mô tả, tiện ích, nội quy...) {tag}

#### D03.7.8 | intake/feat_intake.py:9273 | Hỏi số lượng cụ thể
Cụ thể là bao nhiêu {label} ạ?

#### D03.7.9 | intake/feat_intake.py:9279 | Hỏi ngày cụ thể
Anh/chị nhập ngày cụ thể nhé (ví dụ: 01/11).

#### D03.7.10 | intake/feat_intake.py:9286 | Tìm xã/phường
🔍 {get_pronoun(q.from_user.id).capitalize()} nhập tên xã/phường để em tìm kiếm nhé (ví dụ: Hòa Tiến).

#### D03.7.11 | intake/feat_intake.py:928x – cần đối chiếu số dòng | Tìm tòa nhà
🔍 {get_pronoun(q.from_user.id).capitalize()} nhập tên tòa nhà (ít nhất 3 ký tự) để em tìm trong danh sách nhé.

## D04 — Daisy: Hình ảnh, tin nháp và tin trùng lặp

### D04.1 — Tiếp nhận hình ảnh

#### D04.1.1 | intake/feat_intake.py:273 | Nhận ảnh trước nội dung
Em đã nhận được hình ảnh.

{Pn} gửi nội dung tin đăng trong vòng 5 phút, em sẽ tự động ghép ảnh vào tin đăng đó. Nếu chưa nhận được nội dung, em sẽ hỏi {pn} cần ghép ảnh vào căn nào.

#### D04.1.2 | intake/feat_intake.py:275 | Nhận thêm ảnh
Em đã nhận thêm ảnh. Hiện em đang giữ {n} ảnh.

{Pn} gửi nội dung tin đăng trong vòng 5 phút, em sẽ tự động ghép toàn bộ ảnh vào tin đăng đó. Nếu chưa nhận được nội dung, em sẽ hỏi {pn} cần ghép ảnh vào căn nào.

#### D04.1.3 | intake/feat_intake.py:277 | Nút hủy ảnh
Hủy ảnh này

#### D04.1.4 | intake/feat_intake.py:278 | Xác nhận bỏ ảnh
Em đã bỏ {n} ảnh. Không có tin đăng mới nào được tạo.

#### D04.1.5 | intake/feat_intake.py:279 | Ảnh đã xử lý
Ảnh này đã được xử lý.

#### D04.1.6 | intake/feat_intake.py:369 | Chờ nội dung trong 5 giây
Em đã nhận được hình ảnh và đang chờ nội dung mô tả.

{get_pronoun(uid).capitalize()} gửi nội dung trong vòng 5 giây nhé.

#### D04.1.7 | intake/feat_intake.py:391 | Tin đăng đích đã bị xóa
Em chưa lưu được ảnh này vì tin đăng đã bị xóa.

#### D04.1.8 | intake/feat_intake.py:834 | Đã đạt giới hạn ảnh
Tin đăng này đã đạt số lượng ảnh tối đa.

{get_pronoun(uid).capitalize()} có thể bỏ bớt ảnh trong ứng dụng TrueNest, sau đó gửi lại ảnh cần bổ sung.

#### D04.1.9 | intake/feat_intake.py:848 | Đã thêm ảnh vào tin
📸 Em đã thêm {len(entry_ids)} ảnh vào tin đăng này.

#### D04.1.10 | intake/feat_intake.py:861 | Nút hoàn tác thêm ảnh
Bỏ ảnh vừa thêm

#### D04.1.11 | intake/feat_intake.py:871 | Hướng dẫn bỏ ảnh trong ứng dụng
{get_pronoun(uid).capitalize()} có thể bỏ ảnh trực tiếp trong ứng dụng TrueNest.

#### D04.1.12 | intake/feat_intake.py:877 | Hoàn tác thêm ảnh thành công
Em đã bỏ những ảnh vừa thêm. ✓

### D04.2 — Ghép ảnh vào tin đăng

#### D04.2.1 | intake/feat_intake.py:1150 | Nút ghép ảnh
Ghép với ảnh đã gửi

#### D04.2.2 | intake/feat_intake.py:1273 | Nút xác nhận ghép
Ghép ảnh

#### D04.2.3 | intake/feat_intake.py:1276 | Nút từ chối ghép
Không

#### D04.2.4 | intake/feat_intake.py:1280 | Xác nhận ghép ảnh đã nhận
{pn.capitalize()} muốn ghép tin đăng này với ảnh đã gửi {when} không ạ?

#### D04.2.5 | intake/feat_intake.py:3093 | Không xác định được căn tương ứng
Em chưa xác định được {held_n} ảnh này thuộc tin đăng nào.

Em đã chuyển ảnh vào mục Cần xem trên TrueNest để {get_pronoun(uid)} chọn tin đăng phù hợp.

#### D04.2.6 | intake/feat_intake.py:3116 | Ghép ảnh vào tin đang chờ xử lý trùng
Em đã ghép ảnh vào tin đăng này. 📸

{pn.capitalize()} chọn cách xử lý tin đăng có khả năng bị trùng ở trên nhé.

#### D04.2.7 | intake/feat_intake.py:3154; 7653 | Nhận thêm ảnh cho tin
📸 Em đã nhận thêm ảnh cho tin đăng này.

#### D04.2.8 | intake/feat_intake.py:3319 | Chọn tin đăng để ghép ảnh
{get_pronoun(uid).capitalize()} muốn thêm ảnh này vào tin đăng nào ạ?
{body}

#### D04.2.9 | intake/feat_intake.py:3400 | Ghép ảnh chưa thành công
Em chưa ghép được ảnh vào tin đăng này. {pn.capitalize()} thử lại nhé.

#### D04.2.10 | intake/feat_intake.py:3404 | Thêm ảnh thành công
📸 Em đã thêm {done['added']} ảnh vào tin đăng {label}.

#### D04.2.11 | intake/feat_intake.py:3503 | Tự động chuyển ảnh sang tin mới
Em đã chuyển {len(photos)} ảnh vừa gửi sang tin đăng mới «{new_label}» vì nội dung tin đăng này được gửi ngay sau hình ảnh.

Nếu ảnh thuộc tin đăng trước «{old_label}», {pn} chọn Trả ảnh về tin cũ nhé.

#### D04.2.12 | intake/feat_intake.py:3506 | Nút khôi phục ảnh về tin cũ
Trả ảnh về tin cũ

#### D04.2.13 | intake/feat_intake.py:4424 | Ghép tin vào ảnh đang chờ
{pn} muốn ghép tin đăng này với {count} ảnh đã nhận lúc {received} không ạ?

#### D04.2.14 | intake/feat_intake.py:7796; 7816 | Xác nhận số ảnh nhận được
📸 Đã nhận {len(file_ids)} ảnh (tổng cộng {len(photos)} ảnh).

### D04.3 — Tải ảnh và trạng thái lưu trữ

#### D04.3.1 | intake/feat_intake.py:6527 | Tải toàn bộ ảnh thành công
✅ Đã tải lên thành công {ok} ảnh.

#### D04.3.2 | intake/feat_intake.py:6530 | Ảnh chưa lưu lên máy chủ
Ảnh vẫn còn trong cuộc trò chuyện Telegram nhưng chưa được lưu thành công lên hệ thống TrueNest.

#### D04.3.3 | intake/feat_intake.py:6532 | Lưu dữ liệu nhận diện ảnh
Em đã lưu dữ liệu nhận diện ảnh để kiểm tra hình ảnh trùng lặp.

#### D04.3.4 | intake/feat_intake.py:6534 | Chỉ tải thành công một phần
Đã tải lên thành công {ok}/{n} ảnh.

{n - ok} ảnh còn lại vẫn còn trong cuộc trò chuyện Telegram.

### D04.4 — Tin chờ bổ sung thông tin và tin nháp

#### D04.4.1 | intake/feat_intake.py:149 | Giữ tin khi đang có câu hỏi khác
Em đã lưu nội dung này vào bản nháp.

{pn.capitalize()} trả lời giúp em câu hỏi trước đó nhé:

#### D04.4.2 | intake/feat_intake.py:280 | Nhiều tin đang chờ ảnh
📝 Em đã giữ nội dung tin đăng: {target}.

{Pn} đang có {waiting} tin chờ bổ sung ảnh.

• Ảnh gửi kèm nội dung sẽ được ghép vào tin đăng tương ứng.
• Nếu gửi ảnh riêng, em sẽ chờ nội dung trong 5 phút. Sau đó, em sẽ hỏi {pn} cần ghép ảnh vào tin nào nếu chưa nhận được nội dung.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục tạo tin đăng này, {pn} chọn Hủy tin đang chờ.

#### D04.4.3 | intake/feat_intake.py:1039 | Giữ tin có ảnh
📝 Em đã giữ nội dung tin đăng: {label} ({len(row['photo_file_ids'])} ảnh).

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục tạo tin đăng này, {pn} chọn Hủy tin đang chờ.

#### D04.4.4 | intake/feat_intake.py:1042 | Giữ ảnh chờ mô tả
📝 Em đã nhận được hình ảnh.

{get_pronoun(broker_id).capitalize()} gửi thêm nội dung mô tả căn để em ghép ảnh và lưu tin đăng nhé.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {get_pronoun(broker_id)} chọn Hủy tin đang chờ.

#### D04.4.5 | intake/feat_intake.py:1056 | Thông báo ảnh gửi sau
đối với ảnh gửi sau, em sẽ hỏi {pn} cần ghép vào tin đăng nào

#### D04.4.6 | intake/feat_intake.py:1057 | Nhiều tin chờ bổ sung ảnh
{pn} đang có {waiting} tin chờ bổ sung ảnh nên em sẽ hỏi cần ghép những ảnh gửi sau vào tin đăng nào

#### D04.4.7 | intake/feat_intake.py:1059 | Tự động ghép ảnh trong 10 phút
📝 Em đã giữ nội dung tin đăng: {target}.

{pn.capitalize()} gửi ít nhất 1 ảnh của căn nhé. Ảnh gửi trong vòng 10 phút sẽ được tự động ghép vào tin đăng này.

Lưu ý: {later}.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {pn} chọn Hủy tin đang chờ.

#### D04.4.8 | intake/feat_intake.py:1070 | Yêu cầu bổ sung ít nhất một ảnh
📝 Em đã giữ nội dung tin đăng: {target}.

{get_pronoun(broker_id).capitalize()} gửi thêm ít nhất 1 ảnh của căn để em hoàn tất việc lưu tin đăng nhé.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {get_pronoun(broker_id)} chọn Hủy tin đang chờ.

#### D04.4.9 | intake/feat_intake.py:1121 | Tin đã được giữ trước đó
Em đang giữ nội dung tin đăng: {label}.

{pn.capitalize()} gửi thêm ảnh để em hoàn tất việc lưu tin đăng nhé.

#### D04.4.10 | intake/feat_intake.py:1140 | Lưu nháp từ luồng nhập từng bước
Em đã lưu những thông tin vừa nhập vào bản nháp. ✓

#### D04.4.11 | intake/feat_intake.py:4696 | Tin nháp chờ lượt xác nhận
{prefix}Em đã lưu tin này vào bản nháp. 📝

Sau khi {get_pronoun(uid)} xác nhận xong tin đăng hiện tại, em sẽ hiển thị tin nháp này để tiếp tục xử lý.

#### D04.4.12 | intake/feat_intake.py:5002 | Nhắc còn tin nháp
📝 {get_pronoun(uid).capitalize()} còn {n} tin nháp chưa được xác nhận lưu.

{get_pronoun(uid).capitalize()} có thể chọn Mở lại tin nháp để tiếp tục.

#### D04.4.13 | intake/feat_intake.py:5005 | Nút mở lại tin nháp
📝 Mở lại tin nháp

#### D04.4.14 | intake/feat_intake.py:5054 | Không còn tin nháp chờ lưu
Không còn tin nháp nào chờ xác nhận lưu. ✓

#### D04.4.15 | intake/feat_intake.py:5065 | Khôi phục các tin nháp
📝 Em đã mở lại {len(drafts)} tin nháp để tiếp tục xử lý.

### D04.5 — Hủy tin đang chờ và xóa bản nháp

#### D04.5.1 | intake/feat_intake.py:304 | Nút bỏ bản nháp
🗑 Xóa tin nháp

#### D04.5.2 | intake/feat_intake.py:305 | Xác nhận xóa bản nháp
{Pn} có chắc chắn muốn xóa tin nháp này không ạ?

Tin nháp sẽ bị xóa vĩnh viễn và không thể khôi phục.

#### D04.5.3 | intake/feat_intake.py:306 | Nút xác nhận xóa
Xác nhận xóa

#### D04.5.4 | intake/feat_intake.py:308 | Xóa bản nháp thành công
Em đã xóa tin nháp.

Hiện còn {n} tin nháp chưa được xác nhận lưu.

#### D04.5.5 | intake/feat_intake.py:309 | Bản nháp không còn
Tin nháp này không còn tồn tại.

#### D04.5.6 | intake/feat_intake.py:1147 | Nút hủy tin đang chờ
Hủy tin đang chờ

#### D04.5.7 | intake/feat_intake.py:1426 | Hủy tất cả tin đang chờ
Hủy tất cả {n} tin

#### D04.5.8 | intake/feat_intake.py:1429 | Danh sách tin đang chờ
📥 Hiện em đang giữ {n} tin chờ xử lý: {', '.join(parts)}.

#### D04.5.9 | intake/feat_intake.py:1435 | Xác nhận hủy tin đang giữ
{get_pronoun(uid).capitalize()} có chắc chắn muốn hủy tin đang chờ này không ạ?

Nội dung sẽ bị xóa và không thể khôi phục.

#### D04.5.10 | intake/feat_intake.py:1452 | Đã bỏ ảnh
Em đã bỏ ảnh này.

#### D04.5.11 | intake/feat_intake.py:1464 | Câu hỏi hết hiệu lực
Yêu cầu xác nhận này đã hết hạn hoặc đã được xử lý.

#### D04.5.12 | intake/feat_intake.py:1560; 1576; 1584; 1596; 1602 | Tin chờ không còn hiệu lực
Tin này đã hết hạn hoặc đã được xử lý.

#### D04.5.13 | intake/feat_intake.py:1567 | Nút xác nhận hủy
Xác nhận hủy

#### D04.5.14 | intake/feat_intake.py:1568 | Nút giữ nội dung
Giữ lại

#### D04.5.15 | intake/feat_intake.py:1575 | Hủy tin thành công
Em đã hủy tin đang chờ này.

#### D04.5.16 | intake/feat_intake.py:1591 | Tiếp tục giữ tin chờ ảnh
Em sẽ tiếp tục giữ tin {label} để chờ bổ sung ảnh.

#### D04.5.17 | intake/feat_intake.py:1595 | Bỏ tin cụ thể
Em đã hủy tin {label}.

#### D04.5.18 | intake/feat_intake.py:1615 | Không còn tin để hủy
Không còn tin nào đang chờ xử lý để hủy.

#### D04.5.19 | intake/feat_intake.py:1621 | Xác nhận hủy nhiều tin
{get_pronoun(uid).capitalize()} có chắc chắn muốn hủy {n} tin đang chờ không ạ?

Những tin này sẽ bị xóa và không thể khôi phục. Các tin nháp đã lưu sẽ không bị ảnh hưởng.

#### D04.5.20 | intake/feat_intake.py:1624 | Nút hủy nhiều tin
Xác nhận hủy {n} tin

### D04.6 — Phát hiện và xác nhận tin trùng lặp

#### D04.6.1 | intake/feat_intake.py:5953 | Tin trùng hoàn toàn
Em phát hiện tin vừa gửi trùng với tin đăng trước đó:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}

Không có thông tin mới cần cập nhật.

{review_queue.STILL_FREE_QUESTION}

#### D04.6.2 | intake/feat_intake.py:5959 | Tin có khả năng trùng
Em phát hiện tin vừa gửi có khả năng trùng với tin đăng:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}.{_duplicate_candidate_lines(old_rows)}{_duplicate_preview_block(uid, dc.get('token'), (old_rows[0] or {}).get('id'))}

{pn.capitalize()} kiểm tra và chọn cách xử lý nhé.

#### D04.6.3 | intake/feat_intake.py:6012 | Nhắc xử lý tin trùng
⏰ Tin đăng{named} đang chờ xác nhận trùng lặp. {get_pronoun(uid).capitalize()} chọn cách xử lý nhé.

#### D04.6.4 | intake/feat_intake.py:6100 | Cập nhật tin đăng hiện có
✅ Đã cập nhật tin đăng hiện có{f' (thêm {added} ảnh)' if added else ''}.

#### D04.6.5 | intake/feat_intake.py:6103 | Nút xem căn
Xem căn

#### D04.6.6 | intake/feat_intake.py:6607 | Phát hiện trùng sau khi lưu
Em phát hiện tin vừa lưu trùng với tin đăng trước đó:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}

Không có thông tin mới cần cập nhật.

{review_queue.STILL_FREE_QUESTION}

#### D04.6.7 | intake/feat_intake.py:6614 | Phát hiện tương đồng sau khi lưu
Em phát hiện tin vừa lưu có khả năng trùng với {kind}:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}.{preview}

{pn.capitalize()} kiểm tra và chọn cách xử lý nhé.

#### D04.6.8 | intake/feat_intake.py:6619 | Nút gộp tin nháp
🔀 Gộp vào tin nháp cũ

#### D04.6.9 | intake/feat_intake.py:6620 | Nút cập nhật toàn bộ
🔄 Cập nhật tất cả

#### D04.6.10 | intake/feat_intake.py:6624 | Nút giữ tin riêng
📌 Giữ riêng

#### D04.6.11 | intake/feat_intake.py:6624; 5847 | Nút tạo tin riêng
✅ Vẫn tạo tin mới

#### D04.6.12 | intake/feat_intake.py:6630; 6657 | Nút đối chiếu tin trước
👀 Xem tin cũ

#### D04.6.13 | intake/feat_intake.py:6653 | Phát hiện hình ảnh tương đồng
Em phát hiện hình ảnh trong tin đăng mới giống với hình ảnh của tin đăng:

🏠 **{html.escape(label)}, {price_s}**

{pn.capitalize()} xác nhận giúp em đây có phải cùng một căn không ạ?

#### D04.6.14 | intake/feat_intake.py:5881 | Tin đã được đăng trước đó
Em đã tìm thấy tin đăng này trong danh mục cho thuê của {pn}:

🏠 **{html.escape(label)}, {price_s}**
Trạng thái: {status_text}
Đã gửi: {age}

Căn này hiện còn trống không ạ?

#### D04.6.15 | intake/feat_intake.py:5890 | Nút xác nhận còn trống
✅ Còn trống

#### D04.6.16 | intake/feat_intake.py:5891 | Nút xác nhận đã thuê
🏠 Đã cho thuê

#### D04.6.17 | intake/feat_intake.py:5892 | Nút bỏ nội dung
🗑 Bỏ

#### D04.6.18 | intake/feat_intake.py:5893 | Nút xác nhận căn khác
➕ Căn khác cùng tòa

#### D04.6.19 | intake/feat_intake.py:5894 | Nút xem căn
👀 Xem căn

### D04.7 — Tin trùng hết hạn và thay đổi trạng thái

#### D04.7.1 | intake/feat_intake.py:6145 | Yêu cầu xác nhận hết hạn
Yêu cầu xác nhận đã hết hạn

#### D04.7.2 | intake/feat_intake.py:6146 | Chuyển tin hết hạn vào bản nháp
{DUP_EXPIRED_NOTE}. Em đã chuyển tin này vào bản nháp.

#### D04.7.3 | intake/feat_intake.py:6164 | Yêu cầu xác nhận không còn phù hợp
Thông tin tin đăng đã thay đổi nên yêu cầu xác nhận này không còn hiệu lực.

#### D04.7.4 | intake/feat_intake.py:6165 | Thông báo đóng yêu cầu xác nhận
Yêu cầu xác nhận không còn hiệu lực do tin đăng đã được chỉnh sửa.

#### D04.7.5 | intake/feat_intake.py:6166 | Tin không còn tồn tại
Tin đăng này không còn tồn tại.

#### D04.7.6 | intake/feat_intake.py:6167 | Đóng yêu cầu khi tin bị xóa
Tin đăng đã bị xóa. Em đã đóng yêu cầu xác nhận trùng lặp.

#### D04.7.7 | intake/feat_intake.py:6171 | Hai tin không còn tương đồng
Tin đăng mới không còn tương đồng với tin đăng cũ. Em sẽ giữ hai tin đăng riêng biệt.

#### D04.7.8 | intake/feat_intake.py:6172 | Thông báo giữ tin riêng
Tin đăng mới không còn tương đồng với tin đăng cũ. Em sẽ giữ hai tin đăng riêng biệt.

#### D04.7.9 | intake/feat_intake.py:6175 | Tin cũ đã bị xóa
Tin đăng cũ đã bị xóa. Em sẽ giữ tin đăng mới là một tin riêng biệt.

#### D04.7.10 | intake/feat_intake.py:6176 | Thông báo giữ tin mới khi tin cũ bị xóa
Tin đăng cũ đã bị xóa. Em sẽ giữ tin đăng mới là một tin riêng biệt.

#### D04.7.11 | intake/feat_intake.py:6200 | Yêu cầu xác nhận hết hạn sau 3 ngày
Yêu cầu xác nhận trùng lặp đã hết hạn sau 3 ngày.

Nếu vẫn cần xử lý tin đăng này, {get_pronoun(uid)} gửi lại nội dung cho em nhé.

#### D04.7.12 | intake/feat_intake.py:6275; 6286 | Yêu cầu đã được xử lý
Yêu cầu xác nhận này đã được xử lý. ✓

#### D04.7.13 | intake/feat_intake.py:6291 | Bỏ tin mới và giữ tin cũ
Em đã bỏ tin đăng mới và giữ nguyên tin đăng cũ. ✓

#### D04.7.14 | intake/feat_intake.py:6297; 6324; 6383 | Tin cũ không còn tồn tại
Tin đăng cũ không còn tồn tại.

#### D04.7.15 | intake/feat_intake.py:6304 | Bổ sung số căn hoặc tầng
{pn.capitalize()} cho em xin số căn hoặc tầng của căn mới nhé (ví dụ: A1502, tầng 12).

Thông tin này giúp em phân biệt với căn **{html.escape(label)}**.

#### D04.7.16 | intake/feat_intake.py:6310 | Bổ sung số căn hoặc tầng – thông báo riêng
{pn.capitalize()} cho em xin số căn hoặc tầng của căn mới nhé (ví dụ: A1502, tầng 12).

Thông tin này giúp em phân biệt với căn {label}.

#### D04.7.17 | intake/feat_intake.py:6363 | Yêu cầu xử lý hết hạn
Yêu cầu xác nhận đã hết hạn. {get_pronoun(uid).capitalize()} gửi lại tin đăng để em tiếp tục xử lý nhé.

#### D04.7.18 | intake/feat_intake.py:6403 | Giữ nguyên tin mới
✅ Em đã giữ nguyên tin đăng mới.

#### D04.7.19 | intake/feat_intake.py:5733 | Nút xác nhận đã cho thuê
🔑 Đã cho thuê

#### D04.7.20 | intake/feat_intake.py:5770; 5820; 6382; 6411 | Yêu cầu đã được xử lý
Yêu cầu xác nhận này đã được xử lý. ✓

#### D04.7.21 | intake/feat_intake.py:5771 | Tin đăng cũ không còn
Tin đăng cũ không còn tồn tại.

#### D04.7.22 | intake/feat_intake.py:5782 | Xác nhận căn đã cho thuê
🔑 Em đã cập nhật trạng thái căn thành Đã cho thuê và bỏ tin đăng trùng lặp.

Chúc mừng {pn}!

#### D04.7.23 | intake/feat_intake.py:5784 | Xác nhận căn vẫn còn trống
✅ Em đã xác nhận căn vẫn còn trống hôm nay, giữ nguyên tin đăng cũ và bỏ tin đăng trùng lặp.

#### D04.7.24 | intake/feat_intake.py:5821; 6413 | Tin không còn tồn tại
Tin đăng này không còn tồn tại.

#### D04.7.25 | intake/feat_intake.py:5810 | Không xác định được số căn hoặc tầng
Em chưa xác định được số căn hoặc tầng từ thông tin vừa gửi.

{get_pronoun(uid).capitalize()} nhập lại giúp em nhé (ví dụ: A1502, tầng 12).

#### D04.7.26 | intake/feat_intake.py:5815 | Giữ tin chờ bổ sung số căn hoặc tầng
Em chưa xác định được số căn hoặc tầng nên sẽ tiếp tục giữ tin đăng này ở trạng thái chờ xử lý.

#### D04.7.27 | intake/feat_intake.py:5824 | Tạo căn khác trong cùng tòa nhà
✅ Em đã tạo tin đăng riêng cho căn khác trong cùng tòa nhà.

#### D04.7.28 | intake/feat_intake.py:6339 | Nút quay lại lựa chọn xử lý
⬅️ Quay lại lựa chọn

#### D04.7.29 | intake/feat_intake.py:6395 | Nhắc chọn cách xử lý
{get_pronoun(uid).capitalize()} chọn cách xử lý tin đăng nhé.

#### D04.7.30 | intake/feat_intake.py:6419 | Giữ tin chờ bổ sung hình ảnh
Em đã giữ nội dung tin đăng của {pn}.

{pn.capitalize()} gửi thêm ít nhất 1 ảnh của căn để em hoàn tất việc lưu tin đăng nhé.

#### D04.7.31 | intake/feat_intake.py:5876 | Trạng thái tin nháp
Tin nháp, còn thiếu thông tin

#### D04.7.32 | intake/feat_intake.py:5877 | Trạng thái đã cho thuê
Đã cho thuê

#### D04.7.33 | intake/feat_intake.py:5878 | Trạng thái thương lượng
Đang thương lượng

#### D04.7.34 | intake/feat_intake.py:5879 | Trạng thái hết hạn
Tin đã hết hạn

#### D04.7.35 | intake/feat_intake.py:5841 | Nút xem tin cũ
👀 Xem tin cũ{suffix}

#### D04.7.36 | intake/feat_intake.py:5846 | Nút xem tin nhắn trong hội thoại
↩ Xem trong cuộc trò chuyện

#### D04.7.37 | intake/feat_intake.py:5872; 5914; 6584; 6650 | Định dạng giá thuê
{price / 1000000} triệu/tháng

#### D04.7.38 | intake/feat_intake.py:5874; 5917; 6586 | Thời gian đã gửi tin
{days} ngày trước

#### D04.7.39 | intake/feat_intake.py:6587 | Loại tin dùng để đối chiếu
một tin nháp

#### D04.7.40 | intake/feat_intake.py:6329 | Hiển thị nội dung tin nháp cũ
📝 **Tin nháp trước đó**

{html.escape(old.get('raw_text') or '')}

📷 {len(photos)} ảnh

#### D04.7.41 | intake/feat_intake.py:5717 | Nút chọn thông tin cập nhật
🧩 Chọn thông tin cập nhật

#### D04.7.42 | intake/feat_intake.py:6659 | Nút giữ tin mới khi ảnh tương đồng
✅ Vẫn giữ tin mới

#### D04.7.43 | intake/feat_intake.py:5647 | Tin đã được xử lý
Tin đăng này đã được xử lý.

#### D04.7.44 | intake/feat_intake.py:5732 | Nút xác nhận còn trống
✅ Còn trống

#### D04.7.45 | intake/feat_intake.py:5790 | Nút xem căn
Xem căn

#### D04.7.46 | intake/feat_intake.py:5851 | Nút cập nhật toàn bộ
🔄 Cập nhật tất cả

#### D04.7.47 | intake/feat_intake.py:6661; 6685 (update); 6686 (merge) | Nút cập nhật khi phát hiện ảnh trùng
🔄 Cập nhật tin đăng cũ

#### D04.7.48 | intake/feat_intake.py:6684 | Thông báo đã xử lý yêu cầu xác nhận ảnh trùng
Yêu cầu xác nhận này đã được xử lý. ✓

#### D04.7.49 | intake/feat_intake.py:5714 | Thông tin thay đổi nếu cập nhật


Thông tin sẽ thay đổi nếu cập nhật:
{'\n'.join(('• ' + html.escape(line) for line in lines))}

#### D04.7.50 | intake/feat_intake.py:6489 | Đang lưu ảnh
Đang lưu {n} ảnh...

#### D04.7.51 | intake/feat_intake.py:6491 | Đang xử lý ảnh
🔍 Đang xử lý {n} ảnh...

#### D04.7.52 | intake/feat_intake.py:6510 | Tải ảnh thất bại
❌ Chưa tải lên được hình ảnh. Anh/chị thử lại sau nhé.

#### D04.7.53 | intake/feat_intake.py:6702 | Thông báo yêu cầu đã được xử lý
{IMGDUP_ANSWERED_NOTE}

#### D04.7.54 | intake/feat_intake.py:6717 | Thông báo lựa chọn đã thực hiện
Đã chọn: {IMGDUP_CHOSEN.get(act, IMGDUP_CHOSEN['keep'])}

#### D04.7.55 | intake/feat_intake.py:6740 | Tin đăng cũ không còn tồn tại
Tin đăng cũ không còn tồn tại.

#### D04.7.56 | intake/feat_intake.py:6746 | Nút quay lại lựa chọn xử lý
⬅️ Quay lại lựa chọn

#### D04.7.57 | intake/feat_intake.py:6760 | Tin đăng không còn tồn tại
Tin đăng này không còn tồn tại.


## D05 — Danh mục và trạng thái căn

### D05.1 — Danh sách căn và kết quả tìm kiếm

#### D05.1.1 | listings/feat_listings.py:157 | Chưa hiểu yêu cầu lọc
Em chưa xác định được điều kiện tìm kiếm từ yêu cầu vừa rồi.

{get_pronoun(uid).capitalize()} có thể nhập cụ thể hơn (ví dụ: cho xem căn 2 phòng ngủ dưới 15 triệu) hoặc chọn 🏠 Quản lý căn.

#### D05.1.2 | listings/feat_listings.py:168 | Không có kết quả tìm kiếm
Em chưa tìm thấy căn nào phù hợp với điều kiện tìm kiếm ({desc}).

{get_pronoun(uid).capitalize()} có thể mở rộng điều kiện tìm kiếm để xem thêm kết quả.

#### D05.1.3 | listings/feat_listings.py:173 | Tiêu đề kết quả tìm kiếm
**🔍 Kết quả tìm kiếm ({html.escape(desc)}):**

#### D05.1.4 | listings/feat_listings.py:284 | Danh mục chưa có tin đăng
{get_pronoun(uid).capitalize()} chưa có tin đăng nào trong danh mục cho thuê.

Chọn 📝 Tạo tin đăng mới để bắt đầu nhé.

#### D05.1.5 | listings/feat_listings.py:286 | Không có căn phù hợp bộ lọc
Không có căn nào phù hợp với bộ lọc hiện tại ({desc}).

{get_pronoun(uid).capitalize()} có thể điều chỉnh bộ lọc để xem thêm kết quả.

#### D05.1.6 | listings/feat_listings.py:296 | Tiêu đề danh sách căn
**📋 Danh sách căn của {get_pronoun(uid)} ({total}):**

#### D05.1.7 | listings/feat_listings.py:181 | Nút mở căn
📱 Xem căn

#### D05.1.8 | listings/feat_listings.py:188; 348 | Nút về trang chính
☰ Trang chính

#### D05.1.9 | listings/feat_listings.py:200 | Tin đăng không còn tồn tại
Tin đăng này không còn tồn tại.

#### D05.1.10 | listings/feat_listings.py:298 | Thông tin bộ lọc hiện tại
🔍 Bộ lọc hiện tại: {desc}

#### D05.1.11 | listings/feat_listings.py:342 | Nút xem trang trước
⬅️ Trang trước

#### D05.1.12 | listings/feat_listings.py:345 | Nút xem thêm kết quả
➡️ Xem thêm


### D05.2 — Bộ lọc và điều hướng danh mục

#### D05.2.1 | listings/feat_listings.py:120 | Khoảng giá thuê
giá từ {fmt_price(f['min_price'])} đến {fmt_price(f['max_price'])}

#### D05.2.2 | listings/feat_listings.py:122 | Giá thuê tối đa
dưới {fmt_price(f['max_price'])}

#### D05.2.3 | listings/feat_listings.py:124 | Giá thuê tối thiểu
trên {fmt_price(f['min_price'])}

#### D05.2.4 | listings/feat_listings.py:126 | Lọc theo khu vực
ở {f['district']}

#### D05.2.5 | listings/feat_listings.py:128 | Lọc theo tòa nhà
tòa {f['building_name']}

#### D05.2.6 | listings/feat_listings.py:134 | Lọc căn đã cho thuê
đã cho thuê

#### D05.2.7 | listings/feat_listings.py:137 | Không giới hạn điều kiện lọc
tất cả căn

#### D05.2.8 | listings/feat_listings.py:288; 336 | Nút xóa toàn bộ bộ lọc
❌ Xóa bộ lọc

#### D05.2.9 | listings/feat_listings.py:319 | Nút mở bộ lọc nâng cao
{'● ' if any_attr else ''}🔎 Lọc theo phòng ngủ · Giá · Khu vực

#### D05.2.10 | listings/feat_listings.py:369 | Nhãn lọc theo giá
💰 Giá thuê

#### D05.2.11 | listings/feat_listings.py:369 | Nhãn lọc theo khu vực
📍 Khu vực

#### D05.2.12 | listings/feat_listings.py:375 | Tiêu đề chọn bộ lọc
Chọn tiêu chí lọc:

#### D05.2.13 | listings/feat_listings.py:374; 415 | Nút quay lại
⬅️ Quay lại

#### D05.2.14 | listings/feat_listings.py:378 | Chọn số phòng ngủ
Chọn số phòng ngủ:

#### D05.2.15 | listings/feat_listings.py:387 | Chọn khoảng giá thuê
Chọn khoảng giá thuê:

#### D05.2.16 | listings/feat_listings.py:396 | Chọn khu vực
Chọn khu vực:

#### D05.2.17 | listings/feat_listings.py:412 | Bỏ điều kiện lọc hiện tại
❌ Bỏ điều kiện lọc này

#### D05.2.18 | listings/feat_listings.py:372; 384; 393; 402 | Nhãn lựa chọn và dấu đánh dấu
{mark} {label}

### D05.3 — Chi tiết căn và chất lượng tin đăng

#### D05.3.1 | listings/feat_listings.py:63 | Diện tích đất và diện tích sàn
Đất: {float(land)} m² · Sàn: {float(floor_area)} m²

#### D05.3.2 | listings/feat_listings.py:206; 437 | Số ảnh và lượt xem
📸 {listing_rules.listing_photo_count(l)} ảnh | 👀 {l['view_count']} lượt xem

#### D05.3.3 | listings/feat_listings.py:207; 438 | Thời gian đăng tin
📅 Đã đăng: {rel_time(l['created_at'])}

#### D05.3.4 | listings/feat_listings.py:208 | Trạng thái căn trong kết quả tìm kiếm
Trạng thái: {STATUS_EMOJI.get(l['status'], '')} {l['status']}

#### D05.3.5 | listings/feat_listings.py:211; 443 | Diện tích căn
Diện tích: {listing_area_text(p)}

#### D05.3.6 | listings/feat_listings.py:213; 445 | Thông tin nội thất
Nội thất: {_FURN_SHORT.get(p['furnishing'], p['furnishing'])}

#### D05.3.7 | listings/feat_listings.py:439 | Trạng thái căn trong trang chi tiết
Trạng thái: {STATUS_EMOJI.get(l['status'], '')} {STATUS_LABEL.get(l['status'], l['status'])}

#### D05.3.8 | listings/feat_listings.py:448 | Thời điểm căn còn trống
Có thể vào ở: {labels['availability']['label']}

#### D05.3.9 | listings/feat_listings.py:450 | Chính sách thú cưng
Thú cưng: {labels['pet_policy']}

#### D05.3.10 | listings/feat_listings.py:457 | Mức độ đầy đủ thông tin
📊 Mức độ hoàn thiện tin đăng: {score}%

#### D05.3.11 | listings/feat_listings.py:459 | Gợi ý hoàn thiện tin đăng
💡 Để hoàn thiện tin đăng và cung cấp thêm thông tin cho khách hàng, {get_pronoun(l.get('broker_id'))} có thể bổ sung:

#### D05.3.12 | listings/feat_listings.py:467 | Danh sách thông tin còn thiếu
Thông tin cần bổ sung: {', '.join((m['label'] for m in missing_required))}

#### D05.3.13 | listings/feat_listings.py:472 | Nút bổ sung thông tin còn thiếu
✏️ Bổ sung {missing_required[0]['label']}

#### D05.3.14 | listings/feat_listings.py:479 | Gợi ý làm mới tin đăng

💡 Tin đăng này đã được đăng {int(age_days)} ngày. {get_pronoun(l.get('broker_id')).capitalize()} có muốn làm mới tin đăng không ạ?

#### D05.3.15 | listings/feat_listings.py:482 | Nút làm mới tin đăng
🔄 Làm mới tin

#### D05.3.16 | listings/feat_listings.py:489 | Nút đánh dấu đã cho thuê
🔑 Đã cho thuê

#### D05.3.17 | listings/feat_listings.py:492 | Nút đánh dấu đang đàm phán
🤝 Đang thương lượng

#### D05.3.18 | listings/feat_listings.py:497 | Nút đánh dấu đã đặt cọc
💰 Đã đặt cọc

#### D05.3.19 | listings/feat_listings.py:502 | Nút xác nhận căn còn trống
✅ Xác nhận còn trống

#### D05.3.20 | listings/feat_listings.py:506 | Nút chỉnh sửa tin đăng
✏️ Sửa tin

#### D05.3.21 | listings/feat_listings.py:510 | Nút tìm khách phù hợp
👥 Khách phù hợp với căn này

#### D05.3.22 | listings/feat_listings.py:513 | Nút đặt lịch xem căn
📅 Đặt lịch xem

#### D05.3.23 | listings/feat_listings.py:517 | Nút xem hình ảnh
📸 Xem ảnh

#### D05.3.24 | listings/feat_listings.py:520 | Nút bổ sung hình ảnh
➕ Thêm ảnh

#### D05.3.25 | listings/feat_listings.py:216 | Nút đánh dấu đã cho thuê trong kết quả tìm kiếm
🔑 Đã cho thuê

#### D05.3.26 | listings/feat_listings.py:218 | Nút về trang chính
☰ Trang chính

#### D05.3.27 | listings/feat_listings.py:524 | Nút xóa tin đăng
🗑 Xóa tin

#### D05.3.28 | listings/feat_listings.py:527 | Nút trở về danh sách căn
⬅️ Về danh sách căn

#### D05.3.29 | listings/feat_listings.py:538 | Thông báo tin đăng không còn tồn tại
Tin đăng này không còn tồn tại.

