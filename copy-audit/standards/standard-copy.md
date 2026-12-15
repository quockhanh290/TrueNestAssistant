# TrueNest — Kho câu chữ chuẩn (Daisy)

Nguồn: 341 mục đã duyệt, commit trích xuất 399cda9d. Không phê duyệt thêm vị trí mới. Ember/Ops chưa có bộ câu duyệt riêng.

## D00 — Quy chuẩn giao tiếp

- G01: professional — Thư ký chuyên nghiệp, tự nhiên, chủ động.
- G02: Em – Anh/Chị.
- G03: friendly — Thân thiện, chuyên nghiệp, hỗ trợ từng bước.
- G04: Mình – Bạn.
- G05: context — Chọn lọc theo ngữ cảnh, giữ emoji chức năng, hạn chế emoji cảm xúc.
- G06: structured — Kết quả trước, chi tiết sau, kết thúc bằng hướng dẫn nếu cần.
- G07: neutral — Trung tính, chính xác, chuyên nghiệp, không đùa.
- G08: (trống).

## Thuật ngữ đã có căn cứ từ bản duyệt

| Thuật ngữ/nhãn | Mã duyệt | Ghi chú |
|---|---|---|
| Quản lý căn | D02.1.1 | Quản lý danh mục căn |
| Quản lý khách hàng | D02.1.2 | Quản lý hồ sơ khách |
| Tạo tin đăng | D02.1.3 | Tạo tin đăng; không lẫn tạo bài quảng cáo |
| Danh sách căn | D02.1.4 | Danh mục căn |
| Thêm khách hàng | D02.1.6 | Thêm khách |
| Danh sách khách hàng | D02.1.7 | Danh sách khách |
| Khách đang tìm nhà | D02.1.8 | Khách đang tìm nhà |
| ✍️ Tạo bài đăng | D02.1.12 | Viết bài từ căn đã lưu |
| 📅 Lịch xem nhà | D02.1.13 | Lịch xem nhà |
| 🤝 Kết nối môi giới | D02.1.14 | Kết nối môi giới |
| 💰 Hoa hồng | D02.1.15 | Hoa hồng; không đồng nhất phí giới thiệu |
| 💎 Premium | D02.1.17 | Tên gói |
| Tin nháp, còn thiếu thông tin | D04.7.31 | Tin nháp; không lẫn căn đã lưu |
| Đã cho thuê | D04.7.32 | Trạng thái căn |
| Đang thương lượng | D04.7.33 | Trạng thái căn |
| 💰 Đã đặt cọc | D05.3.18 | Nhãn nút trạng thái |
| ✅ Xác nhận còn trống | D05.3.19 | Nhãn xác nhận tình trạng |
| Có thể vào ở: {labels['availability']['label']} | D05.3.8 | Thời điểm có thể vào ở; không đồng nhất trạng thái |
| 📊 Mức độ hoàn thiện tin đăng: {score}% | D05.3.10 | Độ đầy đủ thông tin; không phải điểm uy tín |
| ❌ Xóa bộ lọc | D05.2.8 | Xóa toàn bộ bộ lọc |
| ❌ Bỏ điều kiện lọc này | D05.2.17 | Bỏ một tiêu chí |
| ⬅️ Về danh sách căn | D05.3.28 | Chỉ dùng khi đích là danh sách căn |

## Kho câu duyệt nguyên văn

Mỗi C-ID là một chuỗi duy nhất; tất cả ID duyệt gốc được giữ lại. Không dùng ID này để suy diễn quyền thay đổi vị trí khác.

### C001 — D01.1.1

- account/consent_text.py:3

```text
Chào anh/chị, em là Daisy, trợ lý AI của TrueNest.

Để hỗ trợ anh/chị tạo tin đăng và tìm khách hàng, em cần lưu tên, số điện thoại, tin nhắn và hình ảnh anh/chị gửi. TrueNest sử dụng AI Claude (Anthropic, Hoa Kỳ) để xử lý nội dung tin nhắn.

Anh/chị vui lòng đọc Điều khoản sử dụng và Chính sách quyền riêng tư trước khi đồng ý bắt đầu.
```

### C002 — D01.1.2

- account/consent_text.py:4

```text
Em chưa lưu tin nhắn vừa rồi. Anh/chị đọc và đồng ý điều khoản trước, sau đó gửi lại tin nhắn cho em nhé.
```

### C003 — D01.1.3

- account/consent_text.py:5

```text
Anh/chị cần đồng ý điều khoản để bắt đầu sử dụng Daisy.
```

### C004 — D01.1.4

- account/consent_text.py:6

```text
Em chưa lưu tin nhắn vừa rồi. Anh/chị mở Daisy trên Telegram để đọc và đồng ý điều khoản, sau đó gửi lại tin nhắn nhé.
```

### C005 — D01.1.5

- account/consent_text.py:7

```text
TrueNest đã cập nhật Điều khoản sử dụng và Chính sách quyền riêng tư.

Anh/chị vui lòng đọc và đồng ý với nội dung cập nhật trước ngày {dd/mm} để tiếp tục sử dụng Daisy.
```

### C006 — D01.1.6

- account/consent_text.py:8

```text
Cảm ơn anh/chị. Em đã sẵn sàng tiếp nhận tin nhắn của anh/chị.
```

### C007 — D01.1.7

- account/consent_text.py:11

```text
TrueNest cập nhật Điều khoản sử dụng từ ngày {dd/mm}.

Nội dung thay đổi: {changes}.

<<Pn>> vui lòng chọn Đọc và đồng ý để tiếp tục nhận khách hàng mới từ TrueNest. Những khách hàng đang được xử lý vẫn áp dụng điều khoản trước đó.
```

### C008 — D01.1.8

- account/consent_text.py:12

```text
Đọc và đồng ý
```

### C009 — D01.2.1

- account/groupgate_text.py:38

```text
TrueNest đang trong giai đoạn thử nghiệm
```

### C010 — D01.2.2, D01.2.4

- account/groupgate_text.py:42
- account/groupgate_text.py:52

```text
TrueNest hiện dành cho môi giới thuộc nhóm thử nghiệm.
```

### C011 — D01.2.3

- account/groupgate_text.py:46

```text
TrueNest hiện dành cho môi giới thuộc nhóm thử nghiệm. Anh/chị có thể liên hệ TrueNest để đăng ký tham gia.
```

### C012 — D01.2.5

- account/groupgate_text.py:56

```text
Liên hệ TrueNest để đăng ký tham gia.
```

### C013 — D01.2.6

- account/groupgate_text.py:62

```text
{Pn} đã được cấp quyền sử dụng TrueNest.

{Pn} chọn Bắt đầu, em sẽ hướng dẫn tạo tin đăng đầu tiên nhé.
```

### C014 — D01.3.1

- bot.py:643

```text
👋 Chào {get_pronoun(uid)}, em là Daisy, trợ lý AI của TrueNest dành cho môi giới cho thuê bất động sản tại Đà Nẵng.

Em sẽ hỗ trợ {get_pronoun(uid)}:

📝 Tạo tin đăng và quản lý danh mục cho thuê.
👥 Quản lý khách hàng, tìm căn phù hợp và nhắc chăm sóc khách.
📅 Quản lý lịch xem nhà và theo dõi giao dịch.

{PRONOUN_QUESTION}
```

### C015 — D01.3.2

- intake/feat_intake.py:108

```text
Em nên gọi là anh hay chị ạ?
```

### C016 — D01.3.3

- bot.py:651–652

```text
Anh
Chị
```

### C017 — D01.4.1

- bot.py:686

```text
{pronoun.capitalize()} cho em xin số điện thoại để khách hàng có thể liên hệ khi cần nhé.

{pronoun.capitalize()} có thể bỏ qua bước này.
```

### C018 — D01.4.2

- bot.py:573; intake/feat_intake.py:102

```text
{pn.capitalize()} cho em xin số điện thoại để khách hàng có thể liên hệ khi cần nhé.

{pn.capitalize()} có thể bỏ qua bước này.
```

### C019 — D01.4.3

- intake/feat_intake.py:113

```text
Em sẽ sử dụng tên Telegram hiện tại của {pn}: {name}.

{pn.capitalize()} muốn giữ tên này hay sử dụng tên khác ạ?
```

### C020 — D01.4.4

- intake/feat_intake.py:114

```text
{pn.capitalize()} muốn sử dụng tên hiện tại trên Telegram hay một tên khác ạ?
```

### C021 — D01.4.5

- bot.py:751

```text
Số điện thoại chưa đúng định dạng. {get_pronoun(uid).capitalize()} kiểm tra và nhập lại số gồm 10 chữ số nhé.

Ví dụ: 0905123456.
```

### C022 — D01.4.6, D03.6.10

- bot.py:575, 641, 689
- intake/feat_intake.py:5282 | Nút bỏ qua

```text
Bỏ qua
```

### C023 — D01.5.1

- bot.py:708

```text
✅ Đã hoàn tất thiết lập hồ sơ

Hồ sơ của {pn} có điểm uy tín. Điểm uy tín càng cao, {pn} càng được ưu tiên giới thiệu khách hàng từ TrueNest.

Để cải thiện điểm uy tín:
• Cung cấp đầy đủ thông tin tin đăng.
• Thường xuyên xác nhận và cập nhật tình trạng căn.

Bây giờ, {pn} có thể gửi tin đăng đầu tiên cho em. Chỉ cần gửi nội dung và hình ảnh như khi đăng bài trong nhóm, em sẽ hỗ trợ xử lý thông tin.
```

### C024 — D01.5.2

- bot.py:718

```text
📝 Tạo tin đăng đầu tiên
```

### C025 — D01.5.3

- bot.py:727

```text
📝 Chuyển tiếp tin đăng
```

### C026 — D01.5.4, D02.1.20, D02.5.6, D05.1.8, D05.3.26

- bot.py:720, 728
- core/utils.py:65; bot.py:501
- bot.py:501
- listings/feat_listings.py:188; 348 | Nút về trang chính
- listings/feat_listings.py:218 | Nút về trang chính

```text
☰ Trang chính
```

### C027 — D01.6.1

- bot.py:584

```text
Chào {pn}!

{feat_menu.menu_text(u.id)}

Để tạo tin đăng mới, {pn} chỉ cần chuyển tiếp tin đăng kèm hình ảnh từ Telegram, Zalo, WhatsApp hoặc sao chép nội dung bài đăng Facebook và gửi cho em.
```

### C028 — D02.1.1

- account/feat_menu.py:35,89; core/utils.py:71

```text
Quản lý căn
```

### C029 — D02.1.2

- account/feat_menu.py:36,95

```text
Quản lý khách hàng
```

### C030 — D02.1.3

- account/feat_menu.py:55

```text
Tạo tin đăng
```

### C031 — D02.1.4

- account/feat_menu.py:56

```text
Danh sách căn
```

### C032 — D02.1.5

- account/feat_menu.py:57

```text
Mở Quản lý căn
```

### C033 — D02.1.6

- account/feat_menu.py:63

```text
Thêm khách hàng
```

### C034 — D02.1.7

- account/feat_menu.py:64

```text
Danh sách khách hàng
```

### C035 — D02.1.8

- account/feat_menu.py:65

```text
Khách đang tìm nhà
```

### C036 — D02.1.9

- account/feat_menu.py:66

```text
Mở Quản lý khách hàng
```

### C037 — D02.1.10

- core/utils.py:70

```text
📝 Tạo tin đăng mới
```

### C038 — D02.1.11

- core/utils.py:73

```text
👥 Khách hàng
```

### C039 — D02.1.12

- core/utils.py:74

```text
✍️ Tạo bài đăng
```

### C040 — D02.1.13

- core/utils.py:75

```text
📅 Lịch xem nhà
```

### C041 — D02.1.14

- core/utils.py:76

```text
🤝 Kết nối môi giới
```

### C042 — D02.1.15

- core/utils.py:77

```text
💰 Hoa hồng
```

### C043 — D02.1.16

- core/utils.py:78

```text
💬 Mẫu tin nhắn
```

### C044 — D02.1.17

- core/utils.py:79

```text
💎 Premium
```

### C045 — D02.1.18

- core/utils.py:80

```text
📊 Hồ sơ
```

### C046 — D02.1.19

- core/utils.py:81

```text
❓ Hướng dẫn
```

### C047 — D02.2.1

- account/feat_menu.py:24

```text
Các lệnh hỗ trợ: {' · '.join(('/' + command for command, _ in MENU_COMMANDS))}
```

### C048 — D02.2.2

- account/feat_menu.py:79

```text
• Hiện chưa có công việc cần xử lý.
```

### C049 — D02.2.3

- account/feat_menu.py:83

```text
Công việc hôm nay
{'\n'.join(today_lines(broker_id))}
```

### C050 — D02.3.1

- bot.py:472

```text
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
```

### C051 — D02.4.1

- bot.py:486

```text
🏠 **Quản lý căn**

/menu → Quản lý căn
/edit → Chỉnh sửa tin đăng

Để tạo tin đăng mới, {pn} gửi nội dung và hình ảnh của căn cho em.

Tại trang chi tiết căn, {pn} có thể cập nhật trạng thái, hình ảnh và ngày có thể vào ở.
```

### C052 — D02.4.2

- bot.py:487

```text
👥 **Quản lý khách hàng**

/clients → Danh sách khách hàng

{pn.capitalize()} có thể lưu nhu cầu tìm nhà, theo dõi trạng thái và lịch sử liên hệ của từng khách hàng.

Em sẽ nhắc {pn} khi có khách hàng cần chăm sóc.
```

### C053 — D02.4.3

- bot.py:488

```text
✍️ **Giới thiệu căn**

• Chọn căn → Viết bài để tạo bài đăng.
• Chọn khách → Gửi tin để giới thiệu căn phù hợp với nhu cầu của khách hàng.

Gói Premium hỗ trợ thêm ngôn ngữ và tính năng gợi ý tự động.
```

### C054 — D02.4.4

- bot.py:489

```text
💎 **Gói Premium**

/premium → Xem gói Premium

Premium hỗ trợ tìm kiếm bằng ngôn ngữ tự nhiên, sử dụng thêm ngôn ngữ khi soạn nội dung và đăng nhu cầu tìm căn lên mạng lưới môi giới.
```

### C055 — D02.5.1

- bot.py:495

```text
🏠 Quản lý căn
```

### C056 — D02.5.2

- bot.py:496

```text
👥 Quản lý khách
```

### C057 — D02.5.3

- bot.py:497

```text
✍️ Giới thiệu căn
```

### C058 — D02.5.4

- bot.py:498

```text
💎 Gói dịch vụ
```

### C059 — D02.5.5

- bot.py:500

```text
📖 Danh sách lệnh
```

### C060 — D02.6.1

- account/help_commands.py:180

```text
Đặt lịch xem nhà
```

### C061 — D02.6.2

- account/help_commands.py:183

```text
Mở thông tin căn và chọn Hẹn xem
```

### C062 — D02.6.3

- account/help_commands.py:184

```text
Chọn khách hàng, ngày và giờ xem nhà
```

### C063 — D02.6.4

- account/help_commands.py:185

```text
Lịch xem nhà hôm nay được hiển thị tại Trang chính
```

### C064 — D02.6.5

- account/help_commands.py:187

```text
Sử dụng /viewings để xem các lịch hẹn sắp tới
```

### C065 — D02.6.6

- account/help_commands.py:193

```text
Cập nhật tình trạng căn
```

### C066 — D02.6.7

- account/help_commands.py:196

```text
Em sẽ nhắc xác nhận những căn quá 7 ngày chưa được xác nhận lại
```

### C067 — D02.6.8

- account/help_commands.py:197

```text
Thông tin nhắc việc được hiển thị tại Trang chính
```

### C068 — D02.6.9

- account/help_commands.py:198

```text
Xác nhận căn còn trống hoặc đã cho thuê
```

### C069 — D02.6.10

- account/help_commands.py:200

```text
Những căn quá 60 ngày chưa được xác nhận lại sẽ tự động bị ẩn
```

### C070 — D02.6.11

- account/help_commands.py:206

```text
TrueNest: Quản lý căn, khách hàng và lịch xem nhà
```

### C071 — D02.6.12

- account/help_commands.py:209

```text
Chọn Menu hoặc sử dụng /menu để mở Trang chính
```

### C072 — D02.6.13

- account/help_commands.py:210

```text
Quản lý căn, Quản lý khách hàng, Hồ sơ
```

### C073 — D02.6.14

- account/help_commands.py:211

```text
Cài đặt: màu giao diện, kiểu hiển thị danh sách và liên kết
```

### C074 — D02.6.15

- account/help_commands.py:213

```text
Môi giới chủ động thực hiện thao tác gửi tin nhắn cho khách hàng
```

### C075 — D02.6.16

- account/help_commands.py:252

```text
Giới thiệu căn cho khách hàng
```

### C076 — D02.6.17

- account/help_commands.py:273

```text
Trả lời khách hàng
```

### C077 — D03.1.1

- intake/feat_intake.py:9222

```text
📝 **Tạo tin đăng mới**

{get_pronoun(uid).capitalize()} chỉ cần chuyển tiếp tin đăng kèm hình ảnh từ Telegram, Zalo, WhatsApp hoặc sao chép nội dung bài đăng Facebook và gửi cho em.

Em sẽ tự động trích xuất giá thuê, diện tích, địa chỉ, tiện ích và các thông tin liên quan. Nếu còn thiếu thông tin, em sẽ hỏi thêm trước khi lưu vào danh mục cho thuê.

💡 Tin đăng có thông tin đầy đủ, chính xác sẽ có điểm chất lượng cao hơn và được ưu tiên hiển thị cho khách hàng.
```

### C078 — D03.1.2

- intake/feat_intake.py:9242

```text
💡 **Cải thiện chất lượng tin đăng**

{get_pronoun(uid).capitalize()} nên cung cấp đầy đủ thông tin chính xác về địa chỉ, tiện ích và những điểm nổi bật của căn.

Tin đăng có điểm chất lượng cao được ưu tiên hiển thị và có nhiều cơ hội tiếp cận khách hàng phù hợp hơn.

⚠️ Chỉ cung cấp thông tin đúng với thực tế. Thông tin sai lệch về tiện ích có thể làm giảm điểm uy tín nếu bị khách hàng báo cáo.
```

### C079 — D03.2.1

- intake/feat_intake.py:345

```text
Em đã nhận được hình ảnh và đang xử lý thông tin tin đăng của {get_pronoun(uid)}…
```

### C080 — D03.2.2

- bot.py:221

```text
Em chưa xử lý được nội dung của tin nhắn đã chỉnh sửa. {pn.capitalize()} gửi lại nội dung bằng tin nhắn mới nhé.
```

### C081 — D03.2.3

- bot.py:213

```text
Em xin lỗi {get_pronoun(chat.id)} vì phản hồi chậm.
```

### C082 — D03.2.4

- intake/feat_intake.py:7834

```text
Em đã tiếp nhận nội dung mô tả đi kèm video. Hiện em chỉ hỗ trợ lưu hình ảnh, chưa hỗ trợ lưu video.
```

### C083 — D03.2.5

- intake/feat_intake.py:543

```text
Em sẽ hiển thị tin đăng này sau khi anh/chị hoàn tất xác nhận tin đăng hiện tại.
```

### C084 — D03.3.1

- intake/feat_intake.py:7078 | Giá thuê

```text
Giá thuê căn này là bao nhiêu một tháng ạ?
```

### C085 — D03.3.2

- intake/feat_intake.py:7079 | Số điện thoại

```text
Tin đăng còn thiếu số điện thoại liên hệ. {pn.capitalize()} bổ sung giúp em nhé.
```

### C086 — D03.3.3

- intake/feat_intake.py:7080 | Hình ảnh

```text
{pn.capitalize()} gửi thêm hình ảnh của căn này giúp em nhé. Hình ảnh đầy đủ sẽ giúp khách hàng dễ dàng tìm hiểu thông tin căn hơn.
```

### C087 — D03.3.4

- intake/feat_intake.py:7081 | Khu vực

```text
Căn này nằm ở khu vực nào ạ?
```

### C088 — D03.3.5

- intake/feat_intake.py:7082 | Số phòng ngủ

```text
Căn này có bao nhiêu phòng ngủ ạ?
```

### C089 — D03.3.6

- intake/feat_intake.py:7083 | Số phòng tắm

```text
Căn này có bao nhiêu phòng tắm ạ?
```

### C090 — D03.3.7

- intake/feat_intake.py:7084 | Loại hình bất động sản

```text
Đây là loại hình bất động sản nào ạ?
```

### C091 — D03.3.8

- intake/feat_intake.py:7085 | Tình trạng nội thất

```text
Nội thất của căn này như thế nào ạ?
```

### C092 — D03.3.9

- intake/feat_intake.py:7086 | Ngày có thể vào ở

```text
Khách có thể vào ở từ ngày nào ạ? (Ví dụ: 15/11)
```

### C093 — D03.3.10

- intake/feat_intake.py:7087 | Thời hạn thuê

```text
Thời hạn thuê tối thiểu là bao nhiêu tháng ạ?
```

### C094 — D03.3.11

- intake/feat_intake.py:7088 | Đặt cọc

```text
Cần đặt cọc bao nhiêu tháng tiền thuê ạ?
```

### C095 — D03.3.12

- intake/feat_intake.py:7089 | Thú cưng

```text
Căn này có cho phép nuôi thú cưng không ạ?
```

### C096 — D03.4.1

- intake/feat_intake.py:883,7217 | Nút bổ sung thông tin

```text
Bổ sung thông tin
```

### C097 — D03.4.2

- intake/feat_intake.py:7213 | Danh sách thông tin còn thiếu

```text
{f'{ask_lead}\n' if ask_lead else ''}Thông tin cần bổ sung: {', '.join((listing_rules.listing_field_label(name).lower() for name in all_fields))}.
```

### C098 — D03.4.3

- intake/feat_intake.py:914 | Chưa hiểu nội dung bổ sung

```text
Tin đăng này đang chờ bổ sung thông tin.

Em chưa xác định được thông tin cần cập nhật từ tin nhắn vừa rồi. {pn.capitalize()} có thể gửi lại nội dung cụ thể hơn (ví dụ: Sơn Trà, 2 phòng tắm, trống ngay) hoặc chọn Bổ sung thông tin bên dưới.
```

### C099 — D03.4.4

- intake/feat_intake.py:926 | Đã bổ sung một phần

```text
Em đã cập nhật: {done}.

Thông tin còn thiếu: {rest}.
```

### C100 — D03.4.5

- intake/feat_intake.py:931 | Đã ghi nhận bổ sung

```text
Em đã cập nhật: {done}.
```

### C101 — D03.4.6

- intake/feat_intake.py:724 | Không phát hiện thông tin mới

```text
Em chưa tìm thấy thông tin mới cần cập nhật.
```

### C102 — D03.4.7

- intake/feat_intake.py:726 | Xác nhận thay đổi trường dữ liệu

```text
Em đã cập nhật {', '.join(labels)}. ✓
```

### C103 — D03.4.8

- intake/feat_intake.py:727 | Xác nhận cập nhật chung

```text
Em đã cập nhật thông tin. ✓
```

### C104 — D03.4.9

- intake/feat_intake.py:777 | Thông tin mới khác thông tin cũ

```text
Em phát hiện thông tin {label} có sự thay đổi:

• Hiện tại: {old}
• Thông tin mới: {new}

{pn_cap} muốn cập nhật hay giữ nguyên thông tin hiện tại ạ?
```

### C105 — D03.4.10

- intake/feat_intake.py:780 | Phát hiện thông tin không nhất quán

```text
Thông tin {label} mới khác với nội dung đã ghi nhận. {pn_cap} muốn cập nhật hay giữ nguyên thông tin hiện tại ạ?
```

### C106 — D03.4.11

- intake/feat_intake.py:769 | Nút cập nhật

```text
Cập nhật
```

### C107 — D03.4.12

- intake/feat_intake.py:770 | Nút giữ dữ liệu

```text
Giữ nguyên
```

### C108 — D03.4.13

- intake/feat_intake.py:940 | Giá thuê âm

```text
Giá thuê không thể là số âm. {get_pronoun(uid).capitalize()} nhập lại giá thuê theo tháng nhé (ví dụ: 13 triệu).
```

### C109 — D03.5.1

- intake/feat_intake.py:593 | Nhãn đặt cọc

```text
💵 Đặt cọc:
```

### C110 — D03.5.2

- intake/feat_intake.py:593 | Nhãn thời hạn thuê

```text
📆 Thời hạn thuê tối thiểu:
```

### C111 — D03.5.3

- intake/feat_intake.py:594 | Nhãn thú cưng

```text
🐾 Thú cưng:
```

### C112 — D03.5.4

- intake/feat_intake.py:612 | Ngày trống mặc định

```text
📅 Trống ngay {DEFAULT_MARK}
```

### C113 — D03.5.5

- intake/feat_intake.py:647 | Khôi phục tin có dữ liệu chưa hợp lệ

```text
{'\n'.join(confirming['field_errors'])}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}
```

### C114 — D03.5.6

- intake/feat_intake.py:655 | Khôi phục tin chưa xác nhận

```text
Tin đăng này chưa được xác nhận trước khi hệ thống khởi động lại.

{pn.capitalize()} kiểm tra thông tin và chọn Đúng rồi, lưu tin để tiếp tục hoặc sử dụng /huy để hủy nhé.
```

### C115 — D03.5.7

- intake/feat_intake.py:4762 | Lưu phần thông tin hợp lệ

```text
{retry}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}
```

### C116 — D03.5.8

- intake/feat_intake.py:4873 | Hiển thị tin cần xác nhận tiếp theo

```text
{'\n'.join(nxt['field_errors'])}

Em đã lưu những thông tin hợp lệ vào bản nháp.

{text}
```

### C117 — D03.6.1

- intake/feat_intake.py:4897 | Lưu tin từ ứng dụng

```text
✅ Đã lưu tin đăng **{html.escape(name)}** từ ứng dụng TrueNest.
```

### C118 — D03.6.2

- intake/feat_intake.py:4900 | Thông tin còn thiếu sau khi lưu

```text

Thông tin cần bổ sung: {', '.join((listing_rules.listing_field_label(f).lower() for f in missing))}.
```

### C119 — D03.6.3

- intake/feat_intake.py:4905 | Nút xem khách phù hợp

```text
👥 Khách hàng phù hợp
```

### C120 — D03.6.4

- intake/feat_intake.py:5245 | Lưu nhanh có thông báo bổ sung

```text
{fastpath_lead}, tin đăng đã được lưu. ✅
```

### C121 — D03.6.5

- intake/feat_intake.py:5245 | Lưu nhanh

```text
✅ Đã lưu tin đăng
```

### C122 — D03.6.6

- intake/feat_intake.py:5290 | Lưu tin và hỏi tạo tin tiếp theo

```text
✅ Đã lưu tin đăng

{html.escape(str(title))}

Anh/chị có muốn tạo thêm tin đăng không?
```

### C123 — D03.6.7

- intake/feat_intake.py:5290 (đoạn tiếp theo) | Gợi ý bổ sung thông tin không bắt buộc

```text


Thông tin có thể bổ sung sau để hoàn thiện tin đăng: {', '.join(optional_missing)}.
```

### C124 — D03.6.8

- intake/feat_intake.py:5269 | Nút tạo tin tiếp theo

```text
➕ Tạo thêm tin đăng
```

### C125 — D03.6.9, D03.7.4

- intake/feat_intake.py:5270 | Nút hoàn tất
- intake/feat_intake.py:9172 | Nút hoàn tất chọn tiện ích

```text
✅ Hoàn tất
```

### C126 — D03.6.11

- intake/feat_intake.py:7824 | Hoàn thành lưu sau khi nhận ảnh

```text
✅ Em đã lưu tin đăng.
```

### C127 — D03.7.1

- intake/feat_intake.py:9140 | Hỏi mức đặt cọc

```text
Cần đặt cọc bao nhiêu tháng tiền thuê ạ? (Có thể nhập số tháng khác) {tag}
```

### C128 — D03.7.2

- intake/feat_intake.py:9159 | Hỏi chu kỳ thanh toán

```text
Chu kỳ thanh toán tiền thuê như thế nào ạ? {tag}
```

### C129 — D03.7.3

- intake/feat_intake.py:9174 | Chọn tiện ích

```text
Căn này có những tiện ích nổi bật nào ạ?

Anh/chị có thể chọn nhiều tiện ích, sau đó chọn ✅ Hoàn tất. {tag}
```

### C130 — D03.7.5

- intake/feat_intake.py:9178 | Hướng dẫn gửi ảnh

```text
📸 {get_pronoun(broker_id).capitalize()} gửi từ 1 đến 20 ảnh của căn nhé.

Nếu không nhận thêm ảnh trong 5 giây, em sẽ tiếp tục hỏi thông tin. {tag}
```

### C131 — D03.7.6

- intake/feat_intake.py:9183 | Nút hoàn tất

```text
Hoàn tất ⏭️
```

### C132 — D03.7.7

- intake/feat_intake.py:9184 | Hỏi thông tin bổ sung

```text
Anh/chị có muốn bổ sung thêm thông tin về căn không? (Mô tả, tiện ích, nội quy...) {tag}
```

### C133 — D03.7.8

- intake/feat_intake.py:9273 | Hỏi số lượng cụ thể

```text
Cụ thể là bao nhiêu {label} ạ?
```

### C134 — D03.7.9

- intake/feat_intake.py:9279 | Hỏi ngày cụ thể

```text
Anh/chị nhập ngày cụ thể nhé (ví dụ: 01/11).
```

### C135 — D03.7.10

- intake/feat_intake.py:9286 | Tìm xã/phường

```text
🔍 {get_pronoun(q.from_user.id).capitalize()} nhập tên xã/phường để em tìm kiếm nhé (ví dụ: Hòa Tiến).
```

### C136 — D03.7.11

- intake/feat_intake.py:928x – cần đối chiếu số dòng | Tìm tòa nhà

```text
🔍 {get_pronoun(q.from_user.id).capitalize()} nhập tên tòa nhà (ít nhất 3 ký tự) để em tìm trong danh sách nhé.
```

### C137 — D04.1.1

- intake/feat_intake.py:273 | Nhận ảnh trước nội dung

```text
Em đã nhận được hình ảnh.

{Pn} gửi nội dung tin đăng trong vòng 5 phút, em sẽ tự động ghép ảnh vào tin đăng đó. Nếu chưa nhận được nội dung, em sẽ hỏi {pn} cần ghép ảnh vào căn nào.
```

### C138 — D04.1.2

- intake/feat_intake.py:275 | Nhận thêm ảnh

```text
Em đã nhận thêm ảnh. Hiện em đang giữ {n} ảnh.

{Pn} gửi nội dung tin đăng trong vòng 5 phút, em sẽ tự động ghép toàn bộ ảnh vào tin đăng đó. Nếu chưa nhận được nội dung, em sẽ hỏi {pn} cần ghép ảnh vào căn nào.
```

### C139 — D04.1.3

- intake/feat_intake.py:277 | Nút hủy ảnh

```text
Hủy ảnh này
```

### C140 — D04.1.4

- intake/feat_intake.py:278 | Xác nhận bỏ ảnh

```text
Em đã bỏ {n} ảnh. Không có tin đăng mới nào được tạo.
```

### C141 — D04.1.5

- intake/feat_intake.py:279 | Ảnh đã xử lý

```text
Ảnh này đã được xử lý.
```

### C142 — D04.1.6

- intake/feat_intake.py:369 | Chờ nội dung trong 5 giây

```text
Em đã nhận được hình ảnh và đang chờ nội dung mô tả.

{get_pronoun(uid).capitalize()} gửi nội dung trong vòng 5 giây nhé.
```

### C143 — D04.1.7

- intake/feat_intake.py:391 | Tin đăng đích đã bị xóa

```text
Em chưa lưu được ảnh này vì tin đăng đã bị xóa.
```

### C144 — D04.1.8

- intake/feat_intake.py:834 | Đã đạt giới hạn ảnh

```text
Tin đăng này đã đạt số lượng ảnh tối đa.

{get_pronoun(uid).capitalize()} có thể bỏ bớt ảnh trong ứng dụng TrueNest, sau đó gửi lại ảnh cần bổ sung.
```

### C145 — D04.1.9

- intake/feat_intake.py:848 | Đã thêm ảnh vào tin

```text
📸 Em đã thêm {len(entry_ids)} ảnh vào tin đăng này.
```

### C146 — D04.1.10

- intake/feat_intake.py:861 | Nút hoàn tác thêm ảnh

```text
Bỏ ảnh vừa thêm
```

### C147 — D04.1.11

- intake/feat_intake.py:871 | Hướng dẫn bỏ ảnh trong ứng dụng

```text
{get_pronoun(uid).capitalize()} có thể bỏ ảnh trực tiếp trong ứng dụng TrueNest.
```

### C148 — D04.1.12

- intake/feat_intake.py:877 | Hoàn tác thêm ảnh thành công

```text
Em đã bỏ những ảnh vừa thêm. ✓
```

### C149 — D04.2.1

- intake/feat_intake.py:1150 | Nút ghép ảnh

```text
Ghép với ảnh đã gửi
```

### C150 — D04.2.2

- intake/feat_intake.py:1273 | Nút xác nhận ghép

```text
Ghép ảnh
```

### C151 — D04.2.3

- intake/feat_intake.py:1276 | Nút từ chối ghép

```text
Không
```

### C152 — D04.2.4

- intake/feat_intake.py:1280 | Xác nhận ghép ảnh đã nhận

```text
{pn.capitalize()} muốn ghép tin đăng này với ảnh đã gửi {when} không ạ?
```

### C153 — D04.2.5

- intake/feat_intake.py:3093 | Không xác định được căn tương ứng

```text
Em chưa xác định được {held_n} ảnh này thuộc tin đăng nào.

Em đã chuyển ảnh vào mục Cần xem trên TrueNest để {get_pronoun(uid)} chọn tin đăng phù hợp.
```

### C154 — D04.2.6

- intake/feat_intake.py:3116 | Ghép ảnh vào tin đang chờ xử lý trùng

```text
Em đã ghép ảnh vào tin đăng này. 📸

{pn.capitalize()} chọn cách xử lý tin đăng có khả năng bị trùng ở trên nhé.
```

### C155 — D04.2.7

- intake/feat_intake.py:3154; 7653 | Nhận thêm ảnh cho tin

```text
📸 Em đã nhận thêm ảnh cho tin đăng này.
```

### C156 — D04.2.8

- intake/feat_intake.py:3319 | Chọn tin đăng để ghép ảnh

```text
{get_pronoun(uid).capitalize()} muốn thêm ảnh này vào tin đăng nào ạ?
{body}
```

### C157 — D04.2.9

- intake/feat_intake.py:3400 | Ghép ảnh chưa thành công

```text
Em chưa ghép được ảnh vào tin đăng này. {pn.capitalize()} thử lại nhé.
```

### C158 — D04.2.10

- intake/feat_intake.py:3404 | Thêm ảnh thành công

```text
📸 Em đã thêm {done['added']} ảnh vào tin đăng {label}.
```

### C159 — D04.2.11

- intake/feat_intake.py:3503 | Tự động chuyển ảnh sang tin mới

```text
Em đã chuyển {len(photos)} ảnh vừa gửi sang tin đăng mới «{new_label}» vì nội dung tin đăng này được gửi ngay sau hình ảnh.

Nếu ảnh thuộc tin đăng trước «{old_label}», {pn} chọn Trả ảnh về tin cũ nhé.
```

### C160 — D04.2.12

- intake/feat_intake.py:3506 | Nút khôi phục ảnh về tin cũ

```text
Trả ảnh về tin cũ
```

### C161 — D04.2.13

- intake/feat_intake.py:4424 | Ghép tin vào ảnh đang chờ

```text
{pn} muốn ghép tin đăng này với {count} ảnh đã nhận lúc {received} không ạ?
```

### C162 — D04.2.14

- intake/feat_intake.py:7796; 7816 | Xác nhận số ảnh nhận được

```text
📸 Đã nhận {len(file_ids)} ảnh (tổng cộng {len(photos)} ảnh).
```

### C163 — D04.3.1

- intake/feat_intake.py:6527 | Tải toàn bộ ảnh thành công

```text
✅ Đã tải lên thành công {ok} ảnh.
```

### C164 — D04.3.2

- intake/feat_intake.py:6530 | Ảnh chưa lưu lên máy chủ

```text
Ảnh vẫn còn trong cuộc trò chuyện Telegram nhưng chưa được lưu thành công lên hệ thống TrueNest.
```

### C165 — D04.3.3

- intake/feat_intake.py:6532 | Lưu dữ liệu nhận diện ảnh

```text
Em đã lưu dữ liệu nhận diện ảnh để kiểm tra hình ảnh trùng lặp.
```

### C166 — D04.3.4

- intake/feat_intake.py:6534 | Chỉ tải thành công một phần

```text
Đã tải lên thành công {ok}/{n} ảnh.

{n - ok} ảnh còn lại vẫn còn trong cuộc trò chuyện Telegram.
```

### C167 — D04.4.1

- intake/feat_intake.py:149 | Giữ tin khi đang có câu hỏi khác

```text
Em đã lưu nội dung này vào bản nháp.

{pn.capitalize()} trả lời giúp em câu hỏi trước đó nhé:
```

### C168 — D04.4.2

- intake/feat_intake.py:280 | Nhiều tin đang chờ ảnh

```text
📝 Em đã giữ nội dung tin đăng: {target}.

{Pn} đang có {waiting} tin chờ bổ sung ảnh.

• Ảnh gửi kèm nội dung sẽ được ghép vào tin đăng tương ứng.
• Nếu gửi ảnh riêng, em sẽ chờ nội dung trong 5 phút. Sau đó, em sẽ hỏi {pn} cần ghép ảnh vào tin nào nếu chưa nhận được nội dung.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục tạo tin đăng này, {pn} chọn Hủy tin đang chờ.
```

### C169 — D04.4.3

- intake/feat_intake.py:1039 | Giữ tin có ảnh

```text
📝 Em đã giữ nội dung tin đăng: {label} ({len(row['photo_file_ids'])} ảnh).

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục tạo tin đăng này, {pn} chọn Hủy tin đang chờ.
```

### C170 — D04.4.4

- intake/feat_intake.py:1042 | Giữ ảnh chờ mô tả

```text
📝 Em đã nhận được hình ảnh.

{get_pronoun(broker_id).capitalize()} gửi thêm nội dung mô tả căn để em ghép ảnh và lưu tin đăng nhé.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {get_pronoun(broker_id)} chọn Hủy tin đang chờ.
```

### C171 — D04.4.5

- intake/feat_intake.py:1056 | Thông báo ảnh gửi sau

```text
đối với ảnh gửi sau, em sẽ hỏi {pn} cần ghép vào tin đăng nào
```

### C172 — D04.4.6

- intake/feat_intake.py:1057 | Nhiều tin chờ bổ sung ảnh

```text
{pn} đang có {waiting} tin chờ bổ sung ảnh nên em sẽ hỏi cần ghép những ảnh gửi sau vào tin đăng nào
```

### C173 — D04.4.7

- intake/feat_intake.py:1059 | Tự động ghép ảnh trong 10 phút

```text
📝 Em đã giữ nội dung tin đăng: {target}.

{pn.capitalize()} gửi ít nhất 1 ảnh của căn nhé. Ảnh gửi trong vòng 10 phút sẽ được tự động ghép vào tin đăng này.

Lưu ý: {later}.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {pn} chọn Hủy tin đang chờ.
```

### C174 — D04.4.8

- intake/feat_intake.py:1070 | Yêu cầu bổ sung ít nhất một ảnh

```text
📝 Em đã giữ nội dung tin đăng: {target}.

{get_pronoun(broker_id).capitalize()} gửi thêm ít nhất 1 ảnh của căn để em hoàn tất việc lưu tin đăng nhé.

Tin được giữ trong 5 ngày. Nếu không muốn tiếp tục, {get_pronoun(broker_id)} chọn Hủy tin đang chờ.
```

### C175 — D04.4.9

- intake/feat_intake.py:1121 | Tin đã được giữ trước đó

```text
Em đang giữ nội dung tin đăng: {label}.

{pn.capitalize()} gửi thêm ảnh để em hoàn tất việc lưu tin đăng nhé.
```

### C176 — D04.4.10

- intake/feat_intake.py:1140 | Lưu nháp từ luồng nhập từng bước

```text
Em đã lưu những thông tin vừa nhập vào bản nháp. ✓
```

### C177 — D04.4.11

- intake/feat_intake.py:4696 | Tin nháp chờ lượt xác nhận

```text
{prefix}Em đã lưu tin này vào bản nháp. 📝

Sau khi {get_pronoun(uid)} xác nhận xong tin đăng hiện tại, em sẽ hiển thị tin nháp này để tiếp tục xử lý.
```

### C178 — D04.4.12

- intake/feat_intake.py:5002 | Nhắc còn tin nháp

```text
📝 {get_pronoun(uid).capitalize()} còn {n} tin nháp chưa được xác nhận lưu.

{get_pronoun(uid).capitalize()} có thể chọn Mở lại tin nháp để tiếp tục.
```

### C179 — D04.4.13

- intake/feat_intake.py:5005 | Nút mở lại tin nháp

```text
📝 Mở lại tin nháp
```

### C180 — D04.4.14

- intake/feat_intake.py:5054 | Không còn tin nháp chờ lưu

```text
Không còn tin nháp nào chờ xác nhận lưu. ✓
```

### C181 — D04.4.15

- intake/feat_intake.py:5065 | Khôi phục các tin nháp

```text
📝 Em đã mở lại {len(drafts)} tin nháp để tiếp tục xử lý.
```

### C182 — D04.5.1

- intake/feat_intake.py:304 | Nút bỏ bản nháp

```text
🗑 Xóa tin nháp
```

### C183 — D04.5.2

- intake/feat_intake.py:305 | Xác nhận xóa bản nháp

```text
{Pn} có chắc chắn muốn xóa tin nháp này không ạ?

Tin nháp sẽ bị xóa vĩnh viễn và không thể khôi phục.
```

### C184 — D04.5.3

- intake/feat_intake.py:306 | Nút xác nhận xóa

```text
Xác nhận xóa
```

### C185 — D04.5.4

- intake/feat_intake.py:308 | Xóa bản nháp thành công

```text
Em đã xóa tin nháp.

Hiện còn {n} tin nháp chưa được xác nhận lưu.
```

### C186 — D04.5.5

- intake/feat_intake.py:309 | Bản nháp không còn

```text
Tin nháp này không còn tồn tại.
```

### C187 — D04.5.6

- intake/feat_intake.py:1147 | Nút hủy tin đang chờ

```text
Hủy tin đang chờ
```

### C188 — D04.5.7

- intake/feat_intake.py:1426 | Hủy tất cả tin đang chờ

```text
Hủy tất cả {n} tin
```

### C189 — D04.5.8

- intake/feat_intake.py:1429 | Danh sách tin đang chờ

```text
📥 Hiện em đang giữ {n} tin chờ xử lý: {', '.join(parts)}.
```

### C190 — D04.5.9

- intake/feat_intake.py:1435 | Xác nhận hủy tin đang giữ

```text
{get_pronoun(uid).capitalize()} có chắc chắn muốn hủy tin đang chờ này không ạ?

Nội dung sẽ bị xóa và không thể khôi phục.
```

### C191 — D04.5.10

- intake/feat_intake.py:1452 | Đã bỏ ảnh

```text
Em đã bỏ ảnh này.
```

### C192 — D04.5.11

- intake/feat_intake.py:1464 | Câu hỏi hết hiệu lực

```text
Yêu cầu xác nhận này đã hết hạn hoặc đã được xử lý.
```

### C193 — D04.5.12

- intake/feat_intake.py:1560; 1576; 1584; 1596; 1602 | Tin chờ không còn hiệu lực

```text
Tin này đã hết hạn hoặc đã được xử lý.
```

### C194 — D04.5.13

- intake/feat_intake.py:1567 | Nút xác nhận hủy

```text
Xác nhận hủy
```

### C195 — D04.5.14

- intake/feat_intake.py:1568 | Nút giữ nội dung

```text
Giữ lại
```

### C196 — D04.5.15

- intake/feat_intake.py:1575 | Hủy tin thành công

```text
Em đã hủy tin đang chờ này.
```

### C197 — D04.5.16

- intake/feat_intake.py:1591 | Tiếp tục giữ tin chờ ảnh

```text
Em sẽ tiếp tục giữ tin {label} để chờ bổ sung ảnh.
```

### C198 — D04.5.17

- intake/feat_intake.py:1595 | Bỏ tin cụ thể

```text
Em đã hủy tin {label}.
```

### C199 — D04.5.18

- intake/feat_intake.py:1615 | Không còn tin để hủy

```text
Không còn tin nào đang chờ xử lý để hủy.
```

### C200 — D04.5.19

- intake/feat_intake.py:1621 | Xác nhận hủy nhiều tin

```text
{get_pronoun(uid).capitalize()} có chắc chắn muốn hủy {n} tin đang chờ không ạ?

Những tin này sẽ bị xóa và không thể khôi phục. Các tin nháp đã lưu sẽ không bị ảnh hưởng.
```

### C201 — D04.5.20

- intake/feat_intake.py:1624 | Nút hủy nhiều tin

```text
Xác nhận hủy {n} tin
```

### C202 — D04.6.1

- intake/feat_intake.py:5953 | Tin trùng hoàn toàn

```text
Em phát hiện tin vừa gửi trùng với tin đăng trước đó:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}

Không có thông tin mới cần cập nhật.

{review_queue.STILL_FREE_QUESTION}
```

### C203 — D04.6.2

- intake/feat_intake.py:5959 | Tin có khả năng trùng

```text
Em phát hiện tin vừa gửi có khả năng trùng với tin đăng:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}.{_duplicate_candidate_lines(old_rows)}{_duplicate_preview_block(uid, dc.get('token'), (old_rows[0] or {}).get('id'))}

{pn.capitalize()} kiểm tra và chọn cách xử lý nhé.
```

### C204 — D04.6.3

- intake/feat_intake.py:6012 | Nhắc xử lý tin trùng

```text
⏰ Tin đăng{named} đang chờ xác nhận trùng lặp. {get_pronoun(uid).capitalize()} chọn cách xử lý nhé.
```

### C205 — D04.6.4

- intake/feat_intake.py:6100 | Cập nhật tin đăng hiện có

```text
✅ Đã cập nhật tin đăng hiện có{f' (thêm {added} ảnh)' if added else ''}.
```

### C206 — D04.6.5, D04.7.45

- intake/feat_intake.py:6103 | Nút xem căn
- intake/feat_intake.py:5790 | Nút xem căn

```text
Xem căn
```

### C207 — D04.6.6

- intake/feat_intake.py:6607 | Phát hiện trùng sau khi lưu

```text
Em phát hiện tin vừa lưu trùng với tin đăng trước đó:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}

Không có thông tin mới cần cập nhật.

{review_queue.STILL_FREE_QUESTION}
```

### C208 — D04.6.7

- intake/feat_intake.py:6614 | Phát hiện tương đồng sau khi lưu

```text
Em phát hiện tin vừa lưu có khả năng trùng với {kind}:

🏠 **{html.escape(label)}, {price_s}**
Đã gửi: {age}.{preview}

{pn.capitalize()} kiểm tra và chọn cách xử lý nhé.
```

### C209 — D04.6.8

- intake/feat_intake.py:6619 | Nút gộp tin nháp

```text
🔀 Gộp vào tin nháp cũ
```

### C210 — D04.6.9, D04.7.46

- intake/feat_intake.py:6620 | Nút cập nhật toàn bộ
- intake/feat_intake.py:5851 | Nút cập nhật toàn bộ

```text
🔄 Cập nhật tất cả
```

### C211 — D04.6.10

- intake/feat_intake.py:6624 | Nút giữ tin riêng

```text
📌 Giữ riêng
```

### C212 — D04.6.11

- intake/feat_intake.py:6624; 5847 | Nút tạo tin riêng

```text
✅ Vẫn tạo tin mới
```

### C213 — D04.6.12

- intake/feat_intake.py:6630; 6657 | Nút đối chiếu tin trước

```text
👀 Xem tin cũ
```

### C214 — D04.6.13

- intake/feat_intake.py:6653 | Phát hiện hình ảnh tương đồng

```text
Em phát hiện hình ảnh trong tin đăng mới giống với hình ảnh của tin đăng:

🏠 **{html.escape(label)}, {price_s}**

{pn.capitalize()} xác nhận giúp em đây có phải cùng một căn không ạ?
```

### C215 — D04.6.14

- intake/feat_intake.py:5881 | Tin đã được đăng trước đó

```text
Em đã tìm thấy tin đăng này trong danh mục cho thuê của {pn}:

🏠 **{html.escape(label)}, {price_s}**
Trạng thái: {status_text}
Đã gửi: {age}

Căn này hiện còn trống không ạ?
```

### C216 — D04.6.15, D04.7.44

- intake/feat_intake.py:5890 | Nút xác nhận còn trống
- intake/feat_intake.py:5732 | Nút xác nhận còn trống

```text
✅ Còn trống
```

### C217 — D04.6.16

- intake/feat_intake.py:5891 | Nút xác nhận đã thuê

```text
🏠 Đã cho thuê
```

### C218 — D04.6.17

- intake/feat_intake.py:5892 | Nút bỏ nội dung

```text
🗑 Bỏ
```

### C219 — D04.6.18

- intake/feat_intake.py:5893 | Nút xác nhận căn khác

```text
➕ Căn khác cùng tòa
```

### C220 — D04.6.19

- intake/feat_intake.py:5894 | Nút xem căn

```text
👀 Xem căn
```

### C221 — D04.7.1

- intake/feat_intake.py:6145 | Yêu cầu xác nhận hết hạn

```text
Yêu cầu xác nhận đã hết hạn
```

### C222 — D04.7.2

- intake/feat_intake.py:6146 | Chuyển tin hết hạn vào bản nháp

```text
{DUP_EXPIRED_NOTE}. Em đã chuyển tin này vào bản nháp.
```

### C223 — D04.7.3

- intake/feat_intake.py:6164 | Yêu cầu xác nhận không còn phù hợp

```text
Thông tin tin đăng đã thay đổi nên yêu cầu xác nhận này không còn hiệu lực.
```

### C224 — D04.7.4

- intake/feat_intake.py:6165 | Thông báo đóng yêu cầu xác nhận

```text
Yêu cầu xác nhận không còn hiệu lực do tin đăng đã được chỉnh sửa.
```

### C225 — D04.7.5, D04.7.24, D04.7.57, D05.1.9, D05.3.29

- intake/feat_intake.py:6166 | Tin không còn tồn tại
- intake/feat_intake.py:5821; 6413 | Tin không còn tồn tại
- intake/feat_intake.py:6760 | Tin đăng không còn tồn tại
- listings/feat_listings.py:200 | Tin đăng không còn tồn tại
- listings/feat_listings.py:538 | Thông báo tin đăng không còn tồn tại

```text
Tin đăng này không còn tồn tại.
```

### C226 — D04.7.6

- intake/feat_intake.py:6167 | Đóng yêu cầu khi tin bị xóa

```text
Tin đăng đã bị xóa. Em đã đóng yêu cầu xác nhận trùng lặp.
```

### C227 — D04.7.7, D04.7.8

- intake/feat_intake.py:6171 | Hai tin không còn tương đồng
- intake/feat_intake.py:6172 | Thông báo giữ tin riêng

```text
Tin đăng mới không còn tương đồng với tin đăng cũ. Em sẽ giữ hai tin đăng riêng biệt.
```

### C228 — D04.7.9, D04.7.10

- intake/feat_intake.py:6175 | Tin cũ đã bị xóa
- intake/feat_intake.py:6176 | Thông báo giữ tin mới khi tin cũ bị xóa

```text
Tin đăng cũ đã bị xóa. Em sẽ giữ tin đăng mới là một tin riêng biệt.
```

### C229 — D04.7.11

- intake/feat_intake.py:6200 | Yêu cầu xác nhận hết hạn sau 3 ngày

```text
Yêu cầu xác nhận trùng lặp đã hết hạn sau 3 ngày.

Nếu vẫn cần xử lý tin đăng này, {get_pronoun(uid)} gửi lại nội dung cho em nhé.
```

### C230 — D04.7.12, D04.7.20, D04.7.48

- intake/feat_intake.py:6275; 6286 | Yêu cầu đã được xử lý
- intake/feat_intake.py:5770; 5820; 6382; 6411 | Yêu cầu đã được xử lý
- intake/feat_intake.py:6684 | Thông báo đã xử lý yêu cầu xác nhận ảnh trùng

```text
Yêu cầu xác nhận này đã được xử lý. ✓
```

### C231 — D04.7.13

- intake/feat_intake.py:6291 | Bỏ tin mới và giữ tin cũ

```text
Em đã bỏ tin đăng mới và giữ nguyên tin đăng cũ. ✓
```

### C232 — D04.7.14, D04.7.21, D04.7.55

- intake/feat_intake.py:6297; 6324; 6383 | Tin cũ không còn tồn tại
- intake/feat_intake.py:5771 | Tin đăng cũ không còn
- intake/feat_intake.py:6740 | Tin đăng cũ không còn tồn tại

```text
Tin đăng cũ không còn tồn tại.
```

### C233 — D04.7.15

- intake/feat_intake.py:6304 | Bổ sung số căn hoặc tầng

```text
{pn.capitalize()} cho em xin số căn hoặc tầng của căn mới nhé (ví dụ: A1502, tầng 12).

Thông tin này giúp em phân biệt với căn **{html.escape(label)}**.
```

### C234 — D04.7.16

- intake/feat_intake.py:6310 | Bổ sung số căn hoặc tầng – thông báo riêng

```text
{pn.capitalize()} cho em xin số căn hoặc tầng của căn mới nhé (ví dụ: A1502, tầng 12).

Thông tin này giúp em phân biệt với căn {label}.
```

### C235 — D04.7.17

- intake/feat_intake.py:6363 | Yêu cầu xử lý hết hạn

```text
Yêu cầu xác nhận đã hết hạn. {get_pronoun(uid).capitalize()} gửi lại tin đăng để em tiếp tục xử lý nhé.
```

### C236 — D04.7.18

- intake/feat_intake.py:6403 | Giữ nguyên tin mới

```text
✅ Em đã giữ nguyên tin đăng mới.
```

### C237 — D04.7.19, D05.3.16, D05.3.25

- intake/feat_intake.py:5733 | Nút xác nhận đã cho thuê
- listings/feat_listings.py:489 | Nút đánh dấu đã cho thuê
- listings/feat_listings.py:216 | Nút đánh dấu đã cho thuê trong kết quả tìm kiếm

```text
🔑 Đã cho thuê
```

### C238 — D04.7.22

- intake/feat_intake.py:5782 | Xác nhận căn đã cho thuê

```text
🔑 Em đã cập nhật trạng thái căn thành Đã cho thuê và bỏ tin đăng trùng lặp.

Chúc mừng {pn}!
```

### C239 — D04.7.23

- intake/feat_intake.py:5784 | Xác nhận căn vẫn còn trống

```text
✅ Em đã xác nhận căn vẫn còn trống hôm nay, giữ nguyên tin đăng cũ và bỏ tin đăng trùng lặp.
```

### C240 — D04.7.25

- intake/feat_intake.py:5810 | Không xác định được số căn hoặc tầng

```text
Em chưa xác định được số căn hoặc tầng từ thông tin vừa gửi.

{get_pronoun(uid).capitalize()} nhập lại giúp em nhé (ví dụ: A1502, tầng 12).
```

### C241 — D04.7.26

- intake/feat_intake.py:5815 | Giữ tin chờ bổ sung số căn hoặc tầng

```text
Em chưa xác định được số căn hoặc tầng nên sẽ tiếp tục giữ tin đăng này ở trạng thái chờ xử lý.
```

### C242 — D04.7.27

- intake/feat_intake.py:5824 | Tạo căn khác trong cùng tòa nhà

```text
✅ Em đã tạo tin đăng riêng cho căn khác trong cùng tòa nhà.
```

### C243 — D04.7.28, D04.7.56

- intake/feat_intake.py:6339 | Nút quay lại lựa chọn xử lý
- intake/feat_intake.py:6746 | Nút quay lại lựa chọn xử lý

```text
⬅️ Quay lại lựa chọn
```

### C244 — D04.7.29

- intake/feat_intake.py:6395 | Nhắc chọn cách xử lý

```text
{get_pronoun(uid).capitalize()} chọn cách xử lý tin đăng nhé.
```

### C245 — D04.7.30

- intake/feat_intake.py:6419 | Giữ tin chờ bổ sung hình ảnh

```text
Em đã giữ nội dung tin đăng của {pn}.

{pn.capitalize()} gửi thêm ít nhất 1 ảnh của căn để em hoàn tất việc lưu tin đăng nhé.
```

### C246 — D04.7.31

- intake/feat_intake.py:5876 | Trạng thái tin nháp

```text
Tin nháp, còn thiếu thông tin
```

### C247 — D04.7.32

- intake/feat_intake.py:5877 | Trạng thái đã cho thuê

```text
Đã cho thuê
```

### C248 — D04.7.33

- intake/feat_intake.py:5878 | Trạng thái thương lượng

```text
Đang thương lượng
```

### C249 — D04.7.34

- intake/feat_intake.py:5879 | Trạng thái hết hạn

```text
Tin đã hết hạn
```

### C250 — D04.7.35

- intake/feat_intake.py:5841 | Nút xem tin cũ

```text
👀 Xem tin cũ{suffix}
```

### C251 — D04.7.36

- intake/feat_intake.py:5846 | Nút xem tin nhắn trong hội thoại

```text
↩ Xem trong cuộc trò chuyện
```

### C252 — D04.7.37

- intake/feat_intake.py:5872; 5914; 6584; 6650 | Định dạng giá thuê

```text
{price / 1000000} triệu/tháng
```

### C253 — D04.7.38

- intake/feat_intake.py:5874; 5917; 6586 | Thời gian đã gửi tin

```text
{days} ngày trước
```

### C254 — D04.7.39

- intake/feat_intake.py:6587 | Loại tin dùng để đối chiếu

```text
một tin nháp
```

### C255 — D04.7.40

- intake/feat_intake.py:6329 | Hiển thị nội dung tin nháp cũ

```text
📝 **Tin nháp trước đó**

{html.escape(old.get('raw_text') or '')}

📷 {len(photos)} ảnh
```

### C256 — D04.7.41

- intake/feat_intake.py:5717 | Nút chọn thông tin cập nhật

```text
🧩 Chọn thông tin cập nhật
```

### C257 — D04.7.42

- intake/feat_intake.py:6659 | Nút giữ tin mới khi ảnh tương đồng

```text
✅ Vẫn giữ tin mới
```

### C258 — D04.7.43

- intake/feat_intake.py:5647 | Tin đã được xử lý

```text
Tin đăng này đã được xử lý.
```

### C259 — D04.7.47

- intake/feat_intake.py:6661; 6685 (update); 6686 (merge) | Nút cập nhật khi phát hiện ảnh trùng

```text
🔄 Cập nhật tin đăng cũ
```

### C260 — D04.7.49

- intake/feat_intake.py:5714 | Thông tin thay đổi nếu cập nhật

```text


Thông tin sẽ thay đổi nếu cập nhật:
{'\n'.join(('• ' + html.escape(line) for line in lines))}
```

### C261 — D04.7.50

- intake/feat_intake.py:6489 | Đang lưu ảnh

```text
Đang lưu {n} ảnh...
```

### C262 — D04.7.51

- intake/feat_intake.py:6491 | Đang xử lý ảnh

```text
🔍 Đang xử lý {n} ảnh...
```

### C263 — D04.7.52

- intake/feat_intake.py:6510 | Tải ảnh thất bại

```text
❌ Chưa tải lên được hình ảnh. Anh/chị thử lại sau nhé.
```

### C264 — D04.7.53

- intake/feat_intake.py:6702 | Thông báo yêu cầu đã được xử lý

```text
{IMGDUP_ANSWERED_NOTE}
```

### C265 — D04.7.54

- intake/feat_intake.py:6717 | Thông báo lựa chọn đã thực hiện

```text
Đã chọn: {IMGDUP_CHOSEN.get(act, IMGDUP_CHOSEN['keep'])}
```

### C266 — D05.1.1

- listings/feat_listings.py:157 | Chưa hiểu yêu cầu lọc

```text
Em chưa xác định được điều kiện tìm kiếm từ yêu cầu vừa rồi.

{get_pronoun(uid).capitalize()} có thể nhập cụ thể hơn (ví dụ: cho xem căn 2 phòng ngủ dưới 15 triệu) hoặc chọn 🏠 Quản lý căn.
```

### C267 — D05.1.2

- listings/feat_listings.py:168 | Không có kết quả tìm kiếm

```text
Em chưa tìm thấy căn nào phù hợp với điều kiện tìm kiếm ({desc}).

{get_pronoun(uid).capitalize()} có thể mở rộng điều kiện tìm kiếm để xem thêm kết quả.
```

### C268 — D05.1.3

- listings/feat_listings.py:173 | Tiêu đề kết quả tìm kiếm

```text
**🔍 Kết quả tìm kiếm ({html.escape(desc)}):**
```

### C269 — D05.1.4

- listings/feat_listings.py:284 | Danh mục chưa có tin đăng

```text
{get_pronoun(uid).capitalize()} chưa có tin đăng nào trong danh mục cho thuê.

Chọn 📝 Tạo tin đăng mới để bắt đầu nhé.
```

### C270 — D05.1.5

- listings/feat_listings.py:286 | Không có căn phù hợp bộ lọc

```text
Không có căn nào phù hợp với bộ lọc hiện tại ({desc}).

{get_pronoun(uid).capitalize()} có thể điều chỉnh bộ lọc để xem thêm kết quả.
```

### C271 — D05.1.6

- listings/feat_listings.py:296 | Tiêu đề danh sách căn

```text
**📋 Danh sách căn của {get_pronoun(uid)} ({total}):**
```

### C272 — D05.1.7

- listings/feat_listings.py:181 | Nút mở căn

```text
📱 Xem căn
```

### C273 — D05.1.10

- listings/feat_listings.py:298 | Thông tin bộ lọc hiện tại

```text
🔍 Bộ lọc hiện tại: {desc}
```

### C274 — D05.1.11

- listings/feat_listings.py:342 | Nút xem trang trước

```text
⬅️ Trang trước
```

### C275 — D05.1.12

- listings/feat_listings.py:345 | Nút xem thêm kết quả

```text
➡️ Xem thêm
```

### C276 — D05.2.1

- listings/feat_listings.py:120 | Khoảng giá thuê

```text
giá từ {fmt_price(f['min_price'])} đến {fmt_price(f['max_price'])}
```

### C277 — D05.2.2

- listings/feat_listings.py:122 | Giá thuê tối đa

```text
dưới {fmt_price(f['max_price'])}
```

### C278 — D05.2.3

- listings/feat_listings.py:124 | Giá thuê tối thiểu

```text
trên {fmt_price(f['min_price'])}
```

### C279 — D05.2.4

- listings/feat_listings.py:126 | Lọc theo khu vực

```text
ở {f['district']}
```

### C280 — D05.2.5

- listings/feat_listings.py:128 | Lọc theo tòa nhà

```text
tòa {f['building_name']}
```

### C281 — D05.2.6

- listings/feat_listings.py:134 | Lọc căn đã cho thuê

```text
đã cho thuê
```

### C282 — D05.2.7

- listings/feat_listings.py:137 | Không giới hạn điều kiện lọc

```text
tất cả căn
```

### C283 — D05.2.8

- listings/feat_listings.py:288; 336 | Nút xóa toàn bộ bộ lọc

```text
❌ Xóa bộ lọc
```

### C284 — D05.2.9

- listings/feat_listings.py:319 | Nút mở bộ lọc nâng cao

```text
{'● ' if any_attr else ''}🔎 Lọc theo phòng ngủ · Giá · Khu vực
```

### C285 — D05.2.10

- listings/feat_listings.py:369 | Nhãn lọc theo giá

```text
💰 Giá thuê
```

### C286 — D05.2.11

- listings/feat_listings.py:369 | Nhãn lọc theo khu vực

```text
📍 Khu vực
```

### C287 — D05.2.12

- listings/feat_listings.py:375 | Tiêu đề chọn bộ lọc

```text
Chọn tiêu chí lọc:
```

### C288 — D05.2.13

- listings/feat_listings.py:374; 415 | Nút quay lại

```text
⬅️ Quay lại
```

### C289 — D05.2.14

- listings/feat_listings.py:378 | Chọn số phòng ngủ

```text
Chọn số phòng ngủ:
```

### C290 — D05.2.15

- listings/feat_listings.py:387 | Chọn khoảng giá thuê

```text
Chọn khoảng giá thuê:
```

### C291 — D05.2.16

- listings/feat_listings.py:396 | Chọn khu vực

```text
Chọn khu vực:
```

### C292 — D05.2.17

- listings/feat_listings.py:412 | Bỏ điều kiện lọc hiện tại

```text
❌ Bỏ điều kiện lọc này
```

### C293 — D05.2.18

- listings/feat_listings.py:372; 384; 393; 402 | Nhãn lựa chọn và dấu đánh dấu

```text
{mark} {label}
```

### C294 — D05.3.1

- listings/feat_listings.py:63 | Diện tích đất và diện tích sàn

```text
Đất: {float(land)} m² · Sàn: {float(floor_area)} m²
```

### C295 — D05.3.2

- listings/feat_listings.py:206; 437 | Số ảnh và lượt xem

```text
📸 {listing_rules.listing_photo_count(l)} ảnh | 👀 {l['view_count']} lượt xem
```

### C296 — D05.3.3

- listings/feat_listings.py:207; 438 | Thời gian đăng tin

```text
📅 Đã đăng: {rel_time(l['created_at'])}
```

### C297 — D05.3.4

- listings/feat_listings.py:208 | Trạng thái căn trong kết quả tìm kiếm

```text
Trạng thái: {STATUS_EMOJI.get(l['status'], '')} {l['status']}
```

### C298 — D05.3.5

- listings/feat_listings.py:211; 443 | Diện tích căn

```text
Diện tích: {listing_area_text(p)}
```

### C299 — D05.3.6

- listings/feat_listings.py:213; 445 | Thông tin nội thất

```text
Nội thất: {_FURN_SHORT.get(p['furnishing'], p['furnishing'])}
```

### C300 — D05.3.7

- listings/feat_listings.py:439 | Trạng thái căn trong trang chi tiết

```text
Trạng thái: {STATUS_EMOJI.get(l['status'], '')} {STATUS_LABEL.get(l['status'], l['status'])}
```

### C301 — D05.3.8

- listings/feat_listings.py:448 | Thời điểm căn còn trống

```text
Có thể vào ở: {labels['availability']['label']}
```

### C302 — D05.3.9

- listings/feat_listings.py:450 | Chính sách thú cưng

```text
Thú cưng: {labels['pet_policy']}
```

### C303 — D05.3.10

- listings/feat_listings.py:457 | Mức độ đầy đủ thông tin

```text
📊 Mức độ hoàn thiện tin đăng: {score}%
```

### C304 — D05.3.11

- listings/feat_listings.py:459 | Gợi ý hoàn thiện tin đăng

```text
💡 Để hoàn thiện tin đăng và cung cấp thêm thông tin cho khách hàng, {get_pronoun(l.get('broker_id'))} có thể bổ sung:
```

### C305 — D05.3.12

- listings/feat_listings.py:467 | Danh sách thông tin còn thiếu

```text
Thông tin cần bổ sung: {', '.join((m['label'] for m in missing_required))}
```

### C306 — D05.3.13

- listings/feat_listings.py:472 | Nút bổ sung thông tin còn thiếu

```text
✏️ Bổ sung {missing_required[0]['label']}
```

### C307 — D05.3.14

- listings/feat_listings.py:479 | Gợi ý làm mới tin đăng

```text

💡 Tin đăng này đã được đăng {int(age_days)} ngày. {get_pronoun(l.get('broker_id')).capitalize()} có muốn làm mới tin đăng không ạ?
```

### C308 — D05.3.15

- listings/feat_listings.py:482 | Nút làm mới tin đăng

```text
🔄 Làm mới tin
```

### C309 — D05.3.17

- listings/feat_listings.py:492 | Nút đánh dấu đang đàm phán

```text
🤝 Đang thương lượng
```

### C310 — D05.3.18

- listings/feat_listings.py:497 | Nút đánh dấu đã đặt cọc

```text
💰 Đã đặt cọc
```

### C311 — D05.3.19

- listings/feat_listings.py:502 | Nút xác nhận căn còn trống

```text
✅ Xác nhận còn trống
```

### C312 — D05.3.20

- listings/feat_listings.py:506 | Nút chỉnh sửa tin đăng

```text
✏️ Sửa tin
```

### C313 — D05.3.21

- listings/feat_listings.py:510 | Nút tìm khách phù hợp

```text
👥 Khách phù hợp với căn này
```

### C314 — D05.3.22

- listings/feat_listings.py:513 | Nút đặt lịch xem căn

```text
📅 Đặt lịch xem
```

### C315 — D05.3.23

- listings/feat_listings.py:517 | Nút xem hình ảnh

```text
📸 Xem ảnh
```

### C316 — D05.3.24

- listings/feat_listings.py:520 | Nút bổ sung hình ảnh

```text
➕ Thêm ảnh
```

### C317 — D05.3.27

- listings/feat_listings.py:524 | Nút xóa tin đăng

```text
🗑 Xóa tin
```

### C318 — D05.3.28

- listings/feat_listings.py:527 | Nút trở về danh sách căn

```text
⬅️ Về danh sách căn
```


## S01.1 — Mẫu câu chuẩn dùng chung (đã duyệt)

### S01.1.1 | Tin đăng không còn tồn tại
Mẫu chuẩn: Tin đăng này không còn tồn tại.
Quy tắc áp dụng: Chỉ áp dụng khi đối tượng thực sự là tin đăng. Không áp dụng nếu đang nói về bài viết, yêu cầu hoặc phiên nhập thông tin.
Số vị trí ứng viên: 48

### S01.1.2 | Nút quay lại
Mẫu chuẩn: ⬅️ Quay lại
Quy tắc áp dụng: Dùng khi quay về bước hoặc màn hình trước. Không đổi callback hay đích điều hướng.
Số vị trí ứng viên: 33

### S01.1.3 | Nút trang chính
Mẫu chuẩn: ☰ Trang chính
Quy tắc áp dụng: Dùng cho nút về trang chính. Trong câu hướng dẫn, dùng «Mở trang chính» thay vì chèn nguyên nhãn nút.
Số vị trí ứng viên: 28

### S01.1.4 | Nút xem thêm
Mẫu chuẩn: ➡️ Xem thêm
Quy tắc áp dụng: Dùng khi hiển thị thêm kết quả hoặc nội dung. Không dùng thay cho nút xem chi tiết một đối tượng.
Số vị trí ứng viên: 19

### S01.1.5 | Nút hủy thao tác
Mẫu chuẩn: ❌ Hủy
Quy tắc áp dụng: Dùng để hủy thao tác đang thực hiện. Nếu hủy một lịch xem, giao dịch hoặc dịch vụ đã tồn tại, cần ghi rõ đối tượng.
Số vị trí ứng viên: 35

### S01.1.6 | Nút trở về danh sách
Mẫu chuẩn: ⬅️ Về danh sách {đối tượng}
Quy tắc áp dụng: Biến thể: ⬅️ Về danh sách căn; ⬅️ Về danh sách khách hàng; ⬅️ Về danh sách lịch xem. Kiểm tra đúng đích trước khi áp dụng. {đối tượng} chỉ là ký hiệu mẫu, không phải biến Python mới.
Số vị trí ứng viên: 9

Số ứng viên nêu khi duyệt là dự kiến; kết quả đối chiếu thực tế và ngoại lệ nằm trong báo cáo S01.1.


## S01.2 — Không tìm thấy, hết hạn và mất hiệu lực (đã duyệt)

### S01.2.1 | Tin hết hạn hoặc đã được xử lý
Mẫu chuẩn: Tin này đã hết hạn hoặc đã được xử lý.
Quy tắc áp dụng: Áp dụng cho thông báo tiếp nhận tin. Giữ nguyên hai khả năng hết hạn hoặc đã xử lý. Riêng hằng CLOSED_NOTICE_TEXTS cần kiểm tra logic nhận diện trước khi thay đổi.
Số vị trí ứng viên: 14

### S01.2.2 | Lịch xem không còn tồn tại
Mẫu chuẩn: Lịch xem này không còn tồn tại.
Quy tắc áp dụng: Chỉ áp dụng khi lịch xem không còn tồn tại. Không áp dụng cho lịch đã hủy, đã hoàn tất hoặc hết hạn xác nhận.
Số vị trí ứng viên: 10

### S01.2.3 | Thông tin giao dịch không hợp lệ
Mẫu chuẩn: Thông tin giao dịch không còn hợp lệ.
Quy tắc áp dụng: Giữ nguyên ý nghĩa. Không đồng nhất với giao dịch không còn tồn tại, không tự thêm yêu cầu tạo lại giao dịch.
Số vị trí ứng viên: 10

### S01.2.4 | Phiên đặt lịch xem hết hạn
Mẫu chuẩn: Phiên đặt lịch xem đã hết hạn. {get_pronoun(uid).capitalize()} thực hiện lại thao tác đặt lịch giúp em nhé.
Quy tắc áp dụng: Giữ nguyên biến xưng hô của từng vị trí. Áp dụng cho phiên đang tạo lịch, không phải lịch xem đã được lưu.
Số vị trí ứng viên: 7

### S01.2.5 | Phiên gửi tin hết hạn
Mẫu chuẩn: Phiên gửi tin đã hết hạn. {get_pronoun(uid).capitalize()} thực hiện lại thao tác gửi tin giúp em nhé.
Quy tắc áp dụng: Áp dụng cho phiên chuẩn bị hoặc gửi tin đã hết hiệu lực. Không đồng nhất với liên kết chia sẻ hết hạn.
Số vị trí ứng viên: 6

### S01.2.6 | Hồ sơ khách hàng hoặc tin đăng không tồn tại
Mẫu chuẩn: Hồ sơ khách hàng hoặc tin đăng không còn tồn tại.
Quy tắc áp dụng: Giữ nguyên cả hai khả năng. Không tự xác định đối tượng nào đã bị xóa và không hàm ý khách hàng thực tế không còn tồn tại.
Số vị trí ứng viên: 6



## S01.2 — Phần 2 (đã duyệt)

### S01.2.7 | Thông tin đã hết hạn
Mẫu chuẩn: Thông tin này đã hết hạn. {get_pronoun(uid).capitalize()} thực hiện lại thao tác giúp em nhé.
Quy tắc áp dụng: Áp dụng cho thông tin tạm thời trong luồng gửi tin. Không áp dụng cho tin đăng hoặc thông tin khách hàng đã lưu.
Số vị trí ứng viên: 5

### S01.2.8 | Phiên thêm khách hàng hết hạn
Mẫu chuẩn: Phiên thêm khách hàng đã hết hạn. Anh/chị thực hiện lại thao tác thêm khách hàng giúp em nhé.
Quy tắc áp dụng: Chỉ áp dụng cho phiên tạo hồ sơ khách hàng. Không hàm ý hồ sơ đã lưu bị xóa.
Số vị trí ứng viên: 4

### S01.2.9 | Mục đã được xử lý
Mẫu chuẩn: Mục này đã được xử lý.
Quy tắc áp dụng: Dùng khi mục đang thao tác đã được xử lý trước đó. Không hàm ý thao tác hiện tại vừa thành công. Kiểm tra hằng BRIDGEJOIN_STALE_TEXT trước khi triển khai.
Số vị trí ứng viên: 3

### S01.2.10 | Không thể cập nhật tin đăng
Mẫu chuẩn: Không thể cập nhật tin đăng này vì tin đăng không còn tồn tại hoặc đã có thay đổi.
Quy tắc áp dụng: Giữ nguyên cả hai nguyên nhân. Không tự xác định tin đã bị xóa hay thay đổi.
Số vị trí ứng viên: 3

### S01.2.11 | Hồ sơ khách hàng không còn tồn tại
Mẫu chuẩn: Hồ sơ khách hàng này không còn tồn tại.
Quy tắc áp dụng: Chỉ áp dụng cho hồ sơ khách hàng trong hệ thống, không nói về khách hàng ngoài thực tế.
Số vị trí ứng viên: 2

### S01.2.12 | Yêu cầu không còn tồn tại
Mẫu chuẩn: Yêu cầu này không còn tồn tại.
Quy tắc áp dụng: Dùng khi không còn tìm thấy yêu cầu. Phân biệt với yêu cầu đã đóng, đã hết hạn hoặc đã được xử lý.
Số vị trí ứng viên: 2



## S01.2 — Phần 3 (đã duyệt)

### S01.2.13 | Hết hạn – yêu cầu gửi lại
Mẫu chuẩn: Thao tác này đã hết hạn. {get_pronoun(uid).capitalize()} gửi lại giúp em nhé.
Quy tắc áp dụng: Giữ đúng biến xưng hô tại từng vị trí, bao gồm q.from_user.id. Không yêu cầu gửi lại toàn bộ tin đăng nếu thao tác chỉ liên quan đến ảnh hoặc nội dung bổ sung.
Số vị trí ứng viên: 8

### S01.2.14 | Hết hạn – yêu cầu nhập lại
Mẫu chuẩn: Thao tác này đã hết hạn. {get_pronoun(q.from_user.id).capitalize()} nhập lại thông tin giúp em nhé.
Quy tắc áp dụng: Áp dụng cho luồng nhập thông tin theo hướng dẫn. Không yêu cầu nhập lại những thông tin đã lưu.
Số vị trí ứng viên: 5

### S01.2.15 | Phiên thao tác hết hạn
Mẫu chuẩn: Thao tác này đã hết hạn. Anh/chị thực hiện lại giúp em nhé.
Quy tắc áp dụng: Áp dụng cho phiên bổ sung nhu cầu khách hàng. Không hàm ý hồ sơ khách hàng không còn tồn tại.
Số vị trí ứng viên: 2

### S01.2.16 | Phiên gửi tin hết hạn khi nhập thời gian
Mẫu chuẩn: Phiên gửi tin đã hết hạn. {get_pronoun(uid).capitalize()} thực hiện lại thao tác gửi tin giúp em nhé.
Quy tắc áp dụng: Tái sử dụng mẫu S01.2.5 nếu xác nhận đúng ngữ cảnh phiên gửi tin. Không thay đổi cơ chế đặt thời gian gửi.
Số vị trí ứng viên: 2

### S01.2.17 | Nội dung tìm nhà không còn tồn tại
Mẫu chuẩn: Nội dung này không còn tồn tại. Anh/chị gửi lại bài tìm nhà giúp em nhé.
Quy tắc áp dụng: Giữ nguyên yêu cầu gửi lại bài tìm nhà. Không đổi đối tượng thành tin đăng cho thuê.
Số vị trí ứng viên: 2

### S01.2.18 | Tin đăng cũ không còn tồn tại
Mẫu chuẩn: Tin đăng cũ không còn tồn tại.
Quy tắc áp dụng: Tái sử dụng câu đã duyệt D04.7.55. Chỉ áp dụng cho tin đăng cũ trong luồng xử lý tin trùng.
Số vị trí ứng viên: 2



## S01.2 — Phần 4 (đã duyệt)

### S01.2.19 | Hết hạn – yêu cầu gửi lại ảnh thanh toán
Mẫu chuẩn: Thao tác này đã hết hạn. {get_pronoun(uid).capitalize()} gửi lại ảnh giúp em nhé.
Quy tắc áp dụng: Áp dụng cho phiên xử lý ảnh thanh toán đã hết hạn. Không yêu cầu thực hiện lại giao dịch chuyển khoản.
Số vị trí ứng viên: 3

### S01.2.20 | Bài được gợi ý không còn tồn tại
Mẫu chuẩn: Bài được gợi ý không còn tồn tại.
Quy tắc áp dụng: Giữ nguyên đối tượng là bài được gợi ý. Không đồng nhất với tin đăng đã lưu. Hằng nhận diện thông báo tương ứng tại db/bridge.py:25 cần xác minh riêng.
Số vị trí ứng viên: 2

### S01.2.21 | Câu hỏi không còn hiệu lực
Mẫu chuẩn: Yêu cầu xác nhận này không còn hiệu lực.
Quy tắc áp dụng: Áp dụng cho yêu cầu xác nhận tình trạng cho thuê. Không tự bổ sung nguyên nhân hết hạn, đã xử lý hoặc đã thay đổi trạng thái.
Số vị trí ứng viên: 2


## S01.3 — Phần 1 (đã duyệt)

### S01.3.1 | Lỗi thao tác chung
Mẫu chuẩn: Em chưa thực hiện được thao tác này. {xưng_hô} thử lại giúp em nhé.
Quy tắc áp dụng: Chỉ sử dụng khi không xác định được nguyên nhân cụ thể. Nếu câu gốc có hướng dẫn quay về trang chính bằng /menu thì giữ lại hướng dẫn đó. Không tự thêm nguyên nhân lỗi.
Số vị trí ứng viên: 2

### S01.3.2 | Lỗi thực hiện hành động cụ thể
Mẫu chuẩn: Em chưa {hành_động} được. {xưng_hô} thử lại giúp em nhé.
Quy tắc áp dụng: Nêu rõ hành động nếu đã biết: lưu, gửi ảnh, chuyển tin, đăng yêu cầu hoặc ghi nhận thông tin. Giữ đối tượng và thời điểm thử lại của câu gốc. Không biến lỗi gửi ảnh thành lỗi tải ảnh lên. Với thao tác ghi nhận giao dịch hoặc trạng thái, cần kiểm tra nguy cơ thực hiện trùng.
Số vị trí ứng viên: 7

### S01.3.3 | Lỗi xử lý nhưng dữ liệu đã được giữ lại
Mẫu chuẩn: Em chưa {hành_động} được. {thông_tin_đã_giữ_lại}. {hướng_dẫn_tiếp_theo}
Quy tắc áp dụng: Phải giữ nguyên thông tin về dữ liệu đã được lưu và nguyên nhân lỗi nếu câu gốc có nêu. Không yêu cầu nhập lại dữ liệu đã được giữ. Không khẳng định dữ liệu an toàn ở các vị trí chưa xác minh.
Số vị trí ứng viên: 2

### S01.3.4 | Lỗi cần gửi lại nội dung
Mẫu chuẩn: Em chưa {hành_động} được. {xưng_hô} gửi lại {nội_dung_cần_gửi} giúp em nhé.
Quy tắc áp dụng: Xác định đúng nội dung cần gửi lại theo câu gốc. Đối với ảnh thanh toán, chỉ yêu cầu gửi lại ảnh, tuyệt đối không yêu cầu chuyển khoản lần nữa. Nếu chưa biết đối tượng cụ thể, không tự suy diễn.
Số vị trí ứng viên: 3

### S01.3.5 | Lỗi khi bấm nút
Mẫu chuẩn: Em chưa thực hiện được thao tác vừa chọn. {pn.capitalize()} bấm lại giúp em nhé.
Quy tắc áp dụng: Chỉ áp dụng khi thao tác có thể thử lại. Không áp dụng cho nút đã hết hiệu lực hoặc thao tác có nguy cơ ghi nhận giao dịch trùng.
Số vị trí ứng viên: 1

### S01.3.6 | Lỗi cần tiếp tục trong ứng dụng
Mẫu chuẩn: Em chưa {hành_động} được. {xưng_hô} {thao_tác_trong_ứng_dụng} giúp em nhé.
Quy tắc áp dụng: Dùng thuật ngữ «ứng dụng» thay cho «app» trong câu tiếng Việt. Phân biệt mở tin để kiểm tra với chỉnh sửa trực tiếp trong ứng dụng. Chỉ hướng dẫn sang ứng dụng nếu chức năng tương ứng có sẵn.
Số vị trí ứng viên: 3


## S01.3 — Phần 2 (đã duyệt)

### S01.3.7 | Không gửi được tin nhưng có nội dung soạn sẵn
Mẫu chuẩn: Em chưa gửi được tin nhắn cho khách. {thông_tin_nội_dung_soạn_sẵn}. {hướng_dẫn_gửi_trực_tiếp}
Quy tắc áp dụng: Giữ nguyên nguyên nhân nếu có. Phân biệt nội dung đã được soạn với nội dung sẽ được soạn. Chỉ hướng dẫn sao chép hoặc gửi trực tiếp nếu chức năng hiện tại hỗ trợ.
Số vị trí ứng viên: 3

### S01.3.8 | Chưa đáp ứng điều kiện kết nối
Mẫu chuẩn: {thao_tác_chưa_thực_hiện_được}. {xưng_hô} {hướng_dẫn_kết_nối} nhé.
Quy tắc áp dụng: Giữ đúng điều kiện kết nối, tên chức năng, lệnh và đường dẫn cài đặt. Phân biệt chưa đăng ký tài khoản, chưa mở chat riêng và chưa kết nối bot. Không mô tả các trường hợp này như lỗi hệ thống.
Số vị trí ứng viên: 3

### S01.3.9 | Không thể thao tác do trạng thái hiện tại
Mẫu chuẩn: {trạng_thái_hoặc_điều_kiện_hiện_tại}. {thao_tác_không_thể_thực_hiện}.
Quy tắc áp dụng: Nêu rõ trạng thái hoặc điều kiện ngăn cản thao tác. Giữ nguyên tất cả nguyên nhân của câu gốc. Không hướng dẫn thử lại nếu trạng thái chưa thay đổi. Không tự thêm cách mở khóa, thay đổi trạng thái hoặc bỏ qua hạn chế.
Số vị trí ứng viên: 11

### S01.3.10 | Vượt giới hạn sử dụng hoặc tốc độ gửi
Mẫu chuẩn: {thông_báo_giới_hạn}. {ảnh_hưởng_đến_thao_tác}. {thời_điểm_và_hành_động_tiếp_theo}
Quy tắc áp dụng: Giữ nguyên số lượng giới hạn, thời gian chờ và chu kỳ làm mới. Chỉ đề cập dữ liệu chưa được nhận hoặc lưu khi câu gốc xác nhận. Không tự đặt thêm thời gian chờ, thay đổi hạn mức hoặc chính sách gói dịch vụ.
Số vị trí ứng viên: 4

### S01.3.11 | Không đọc được nội dung – hướng dẫn cách khác
Mẫu chuẩn: {nội_dung_chưa_đọc_hoặc_xử_lý_được}. {hướng_dẫn_bổ_sung_hoặc_cách_thay_thế}
Quy tắc áp dụng: Phân biệt không mở được liên kết, không đọc được mã QR, không trích xuất được thông tin và không lưu được video. Giữ nguyên yêu cầu về dữ liệu cần bổ sung, hình ảnh hoặc thao tác thay thế. Không tự bổ sung khả năng xử lý mới.
Số vị trí ứng viên: 4

### S01.3.12 | Thông báo thất bại ngắn, không có hướng dẫn thử lại
Mẫu chuẩn: Chưa {hành_động} được {đối_tượng}.
Quy tắc áp dụng: Dùng cho thông báo ngắn chỉ xác nhận thao tác thất bại. Có thể thêm chủ ngữ Em nếu câu nằm trong hội thoại Daisy. Không tự thêm nguyên nhân, yêu cầu thử lại, cam kết lưu dữ liệu hoặc hướng dẫn không có trong câu gốc.
Số vị trí ứng viên: 5


## S01.3 — Phần 3 (đã duyệt)

### S01.3.13 | Chưa được cấu hình
Mẫu chuẩn: {chức_năng_hoặc_thành_phần} chưa được cấu hình. {hướng_dẫn_nếu_có}
Quy tắc áp dụng: Phân biệt thông báo nội bộ dành cho quản trị viên với thông báo dành cho môi giới. Giữ nguyên tên cấu hình và người liên hệ nếu câu gốc có nêu. Không tự thêm yêu cầu thử lại.
Số vị trí ứng viên: 5

### S01.3.14 | Không có quyền thực hiện
Mẫu chuẩn: {chủ_thể} chưa được cấp quyền {thao_tác}.
Quy tắc áp dụng: Phân biệt người dùng không có quyền với Daisy chưa được cấp quyền thao tác thay người dùng. Giữ nguyên dạng câu ngắn hoặc thành phần ghép câu. Không tự thêm hướng dẫn cấp quyền nếu chưa xác minh.
Số vị trí ứng viên: 3

### S01.3.15 | Thiếu thông tin cần thiết
Mẫu chuẩn: {đối_tượng} chưa đủ thông tin để {thao_tác}. {hướng_dẫn_bổ_sung_nếu_có}
Quy tắc áp dụng: Giữ nguyên thông tin về trạng thái bản nháp, thông tin bắt buộc và điều kiện hoàn thành thao tác. Không tự suy diễn trường thông tin còn thiếu. Không cam kết thao tác sẽ thành công nếu câu gốc không xác nhận.
Số vị trí ứng viên: 4

### S01.3.16 | Không dịch được nội dung
Mẫu chuẩn: Chưa dịch được nội dung. {hướng_dẫn_hoặc_thông_tin_về_nguyên_văn}
Quy tắc áp dụng: Nếu có nội dung nguyên văn thay thế, ghi rõ nội dung của ai. Nếu câu gốc chỉ hướng dẫn thử lại sau thì giữ nguyên hướng dẫn đó. Bảo toàn biến %s, ký tự xuống dòng và cấu trúc ghép nội dung.
Số vị trí ứng viên: 3

### S01.3.17 | Tài khoản bị khóa hoặc tạm khóa
Mẫu chuẩn: {trạng_thái_tài_khoản}. {ảnh_hưởng_đến_thao_tác_nếu_có}. {hướng_dẫn_hỗ_trợ}
Quy tắc áp dụng: Giữ nguyên mức độ khóa, lý do vi phạm và điều kiện yêu cầu hỗ trợ. Không đồng nhất khóa tạm thời với khóa vĩnh viễn. Không cam kết mở lại tài khoản. Giữ nguyên lệnh /hotro.
Số vị trí ứng viên: 2

### S01.3.18 | Lỗi chuyển ảnh thanh toán đến quản trị viên
Mẫu chuẩn: Em chưa gửi được ảnh thanh toán đến quản trị viên do hệ thống chưa được cấu hình. {get_pronoun(broker_id).capitalize()} liên hệ trực tiếp giúp em nhé.
Quy tắc áp dụng: Giữ nguyên nguyên nhân lỗi và hướng dẫn liên hệ trực tiếp. Không yêu cầu thanh toán lại hoặc gửi lại ảnh nếu câu gốc không yêu cầu. Không hàm ý khoản thanh toán đã được xác nhận.
Số vị trí ứng viên: 2

## S01.4 — Phần 1 (đã duyệt)

### S01.4.1 | Xác nhận đã lưu
Mẫu chuẩn: Em đã lưu {đối_tượng}. ✓
Quy tắc áp dụng: Có thể bỏ chủ ngữ Em đối với thông báo ngắn. Giữ nguyên tên, giá trị, dữ liệu tóm tắt và hướng dẫn tiếp theo. Phân biệt lưu bản nháp, lưu thông tin và lưu tin đăng hoàn chỉnh. Ưu tiên câu chuẩn đã duyệt nếu có.
Số vị trí ứng viên: 14

### S01.4.2 | Xác nhận đã cập nhật
Mẫu chuẩn: Em đã cập nhật {thông_tin}. ✓
Quy tắc áp dụng: Giữ nguyên giá trị mới, giá trị cũ nếu có và phần nội dung hiển thị tiếp theo. Với xác nhận căn còn trống, sử dụng đúng thuật ngữ đã duyệt. Không đồng nhất việc đổi giờ xem với việc tạo lịch mới.
Số vị trí ứng viên: 16

### S01.4.3 | Xác nhận đã tiếp nhận thông tin
Mẫu chuẩn: Em đã nhận {thông_tin}. ✓
Quy tắc áp dụng: Chỉ xác nhận đã tiếp nhận dữ liệu. Không đổi thành đã lưu hoặc đã cập nhật khi chưa xác nhận được việc lưu. Giữ nguyên đơn vị giá, số lượng, biến động và yêu cầu bổ sung tiếp theo.
Số vị trí ứng viên: 10

### S01.4.4 | Xác nhận đã hủy
Mẫu chuẩn: Đã hủy {thao_tác_hoặc_đối_tượng}. {thông_tin_bổ_sung_nếu_có}
Quy tắc áp dụng: Phân biệt hủy thao tác đang thực hiện với hủy lịch xem, yêu cầu hoặc liên kết đã tồn tại. Chỉ xác nhận dữ liệu không thay đổi hoặc chưa được lưu khi câu gốc nêu rõ. Giữ nguyên thông tin về hậu quả của việc hủy liên kết.
Số vị trí ứng viên: 19

### S01.4.5 | Xác nhận đã gửi hoặc chuyển tiếp
Mẫu chuẩn: Em đã {gửi_hoặc_chuyển_tiếp} {nội_dung} {đến_người_nhận}. ✓
Quy tắc áp dụng: Giữ đúng người nhận, kênh gửi và nội dung. Không hàm ý khách đã đọc hoặc nhận được nếu chỉ xác nhận hệ thống đã gửi. Phân biệt gửi thực tế, soạn sẵn và ghi nhận môi giới đã tự gửi. Bảo toàn hướng dẫn theo dõi phản hồi.
Số vị trí ứng viên: 6

### S01.4.6 | Xác nhận hoàn tất xử lý hàng loạt
Mẫu chuẩn: Đã hoàn tất {quy_trình}.
{tóm_tắt_kết_quả}
Quy tắc áp dụng: Giữ nguyên số lượng đã cập nhật, bỏ qua và tổng số cần xử lý. Không khẳng định tất cả tin đã được cập nhật nếu có tin bị bỏ qua hoặc xử lý thất bại. Kiểm tra riêng điều kiện kết thúc của từng nhánh. Giữ nguyên thông tin tiếp theo có căn cứ.
Số vị trí ứng viên: 6

## S01.4 — Phần 2 (đã duyệt)

### S01.4.7 | Xác nhận đã ghi nhận thông tin
Mẫu chuẩn: Em đã ghi nhận {thông_tin}. ✓
Quy tắc áp dụng: Có thể bỏ chủ ngữ Em trong thông báo ngắn. Nếu câu gốc không nêu đối tượng, dùng «Em đã ghi nhận. ✓». Không đồng nhất ghi nhận kết quả với thay đổi trạng thái hoặc lưu giao dịch.
Số vị trí ứng viên: 7

### S01.4.8 | Ghi nhận môi giới đã gửi căn cho khách
Mẫu chuẩn: Em đã ghi nhận việc gửi {n} căn cho **{cname}**. ✓
Quy tắc áp dụng: Không đổi thành «Em đã gửi» vì đây là xác nhận môi giới đã gửi căn. Giữ nguyên toàn bộ phần hướng dẫn theo dõi phản hồi, đặt lịch xem, biến xưng hô và thời hạn nhắc lại 2 ngày nếu có.
Số vị trí ứng viên: 2

### S01.4.9 | Xác nhận đã đặt lịch xem
Mẫu chuẩn: Đã đặt lịch xem. ✓
Quy tắc áp dụng: Giữ nguyên tên khách hàng, căn được chọn, ngày giờ và thông tin bổ sung. Có thể bỏ dấu ✓ trong nhãn trạng thái ngắn. Không hàm ý chủ nhà hoặc khách đã xác nhận tham dự nếu chỉ mới tạo lịch.
Số vị trí ứng viên: 3

### S01.4.10 | Xác nhận đã bổ sung hình ảnh
Mẫu chuẩn: Em đã thêm {số_ảnh_nếu_có} ảnh vào {đối_tượng}. ✓
Quy tắc áp dụng: Phân biệt ảnh đã tiếp nhận với ảnh đã thực sự được thêm vào tin đăng. Giữ nguyên số ảnh thêm mới, tổng số ảnh, tên căn, ghi chú giới hạn và biểu thức động. Không tự thêm số lượng nếu câu gốc không có.
Số vị trí ứng viên: 5

### S01.4.11 | Xác nhận đã bổ sung dữ liệu khác
Mẫu chuẩn: Đã thêm {đối_tượng}. ✓
Quy tắc áp dụng: Giữ nguyên số lượng, tên đối tượng và hướng dẫn tiếp theo. Ưu tiên thuật ngữ khách hàng, điểm nổi bật và tòa nhà đã thống nhất. Không đổi thành đã lưu nếu câu gốc chỉ xác nhận đã thêm.
Số vị trí ứng viên: 3

### S01.4.12 | Xác nhận đã bỏ qua
Mẫu chuẩn: Đã bỏ qua {đối_tượng_nếu_có}.
Quy tắc áp dụng: Không đồng nhất bỏ qua với xóa, hủy hoặc từ chối. Nếu không có đối tượng cụ thể, dùng «Đã bỏ qua.». Trong thông báo cảnh báo, chỉ chuẩn hóa thành phần xác nhận bỏ qua; giữ nguyên lý do, số lần vi phạm và thời hạn tạm khóa.
Số vị trí ứng viên: 4


## S01.4 — Phần 3 (đã duyệt)

### S01.4.13 | Thông báo thao tác đã được thực hiện trước đó
Mẫu chuẩn: Đã {hành_động} trước đó.
Quy tắc áp dụng: Áp dụng khi người dùng thực hiện lại một thao tác đã hoàn thành. Không hàm ý hệ thống vừa thực hiện lại thao tác. Giữ nguyên dạng thông báo ngắn.
Số vị trí ứng viên: 4

### S01.4.14 | Nhãn trạng thái thao tác đã hoàn thành
Mẫu chuẩn: ✓ Đã {hành_động} {đối_tượng}
Quy tắc áp dụng: Giữ dạng nhãn ngắn, không thêm dấu chấm hoặc chủ ngữ. Dùng thuật ngữ khách hàng thay cho khách khi đề cập hồ sơ quản lý. Không thay đổi trạng thái khóa nút hoặc callback.
Số vị trí ứng viên: 3

### S01.4.15 | Nút xác nhận môi giới đã gửi cho khách
Mẫu chuẩn: ✅ Đã gửi cho khách
Quy tắc áp dụng: Đây là nút để môi giới xác nhận đã tự gửi nội dung cho khách. Không đổi thành thông báo Daisy đã gửi tin nhắn. Giữ nguyên câu chữ và hành vi nút.
Số vị trí ứng viên: 3

### S01.4.16 | Xác nhận đã chuyển trạng thái
Mẫu chuẩn: Đã chuyển {đối_tượng} sang trạng thái «{trạng_thái_mới}». ✓
Quy tắc áp dụng: Có thể thêm chủ ngữ Em trong hội thoại Daisy. Giữ nguyên tên đối tượng và trạng thái đích, sử dụng thuật ngữ đã duyệt. Có thể dùng «về trạng thái» khi khôi phục trạng thái trước đó. Không đồng nhất chuyển trạng thái hồ sơ với xóa hồ sơ hoặc hủy giao dịch.
Số vị trí ứng viên: 4

### S01.4.17 | Thông báo tin đăng đã được lưu trước đó
Mẫu chuẩn: Tin đăng này đã được lưu. {hướng_dẫn_tiếp_theo_nếu_có}
Quy tắc áp dụng: Không hàm ý tạo thêm tin đăng mới. Giữ nguyên hướng dẫn chỉnh sửa từ thẻ tin và biến xưng hô nếu có. Có thể giữ dấu ✓ trong thông báo xác nhận ngắn.
Số vị trí ứng viên: 2

### S01.4.18 | Xác nhận đã chuyển ảnh thanh toán để kiểm tra
Mẫu chuẩn: ⏳ Em đã gửi ảnh thanh toán đến quản trị viên để kiểm tra.
Quy tắc áp dụng: Chỉ xác nhận ảnh thanh toán đã được chuyển để kiểm tra. Không hàm ý đã nhận tiền, xác minh thanh toán hoặc kích hoạt gói dịch vụ. Không tự cam kết thời gian xử lý.
Số vị trí ứng viên: 2

