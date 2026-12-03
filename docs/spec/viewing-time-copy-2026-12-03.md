# Câu chữ VIEWINGTIME (03/12/2026) — **CHỜ DUYỆT**

Đi kèm `docs/spec/viewing-time-renter-2026-12-03.md`. Mọi câu dưới đây **CHỜ DUYỆT**; Khanh duyệt xong mới chép vào code.
Giọng theo câu sẵn có: `webapp/share_text.py` (khách, xưng "bạn"), `renter/feat_share_guest.py` (`[[you]]`/`[[You]]` = đại từ khách theo luật chung), bot MG xưng "em", gọi MG bằng `{you}` (đại từ MG đã chọn).
Biến: `{at}` = `T5 04/12 15:00` (giờ Việt Nam), `{home}` = tên căn, `{price}` = `9,5tr`, `{addr}` = `Ngô Quyền, Sơn Trà`, `{area}` = khu vực công khai, `{ch}` = Zalo / WhatsApp / Telegram / SMS, `{broker}` = tên MG, `{phone}` = số MG.

## 1. Phía MG (lượt 1) — chỉ tiếng Việt (bot + mini app MG; bản en theo dự án dịch app MG 03/12)

| Mã | Nơi | Câu vi | Câu en (cho bảng dịch app MG) |
|---|---|---|---|
| B1 | Tin bot đặt lịch / sau chốt, dòng căn | `🏠 {home} · {price}` | `🏠 {home} · {price}` |
| B2 | Dòng địa chỉ | `📍 {addr}` | `📍 {addr}` |
| B3 | Nút chép (bot + mini app), kênh zalo/whatsapp/telegram | `📋 Chép tin gửi {ch}` | `📋 Copy message for {ch}` |
| B3b | Nút chép, khách chọn Gọi | `📋 Chép tin gửi SMS` | `📋 Copy message for SMS` |
| B4 | Toast chép xong (mini app) | `Đã chép. Dán vào {ch} gửi khách nhé.` | `Copied. Paste it into {ch} for the client.` |
| B5 | Toast chép lỗi (mini app; hiện kèm tin để chọn tay) | `Chưa chép được, {you} giữ và chọn tin bên dưới.` | `Could not copy. Press and hold to select the text below.` |
| B6 | Dòng lịch v3, nhãn kênh | `Khách chọn {ch}` (Gọi giữ chữ `Gọi`) | `Prefers {ch}` |
| B7 | Chi tiết v3, nhãn ô | `Liên hệ` | `Contact` |
| B8 | Chi tiết v3, nút mở kênh (đã có trong bot: `Nhắn {label}`) | `Nhắn {ch}` | `Message on {ch}` |
| B9 | Chi tiết v3, số chưa mở | `Số hiện sau khi {you} xác nhận giờ` | `Number shows after you confirm the time` |
| B10 | Chi tiết v3, buổi không gắn căn | `Chưa gắn căn` | `No home attached` |
| B11 | Chi tiết v3, nhãn danh sách căn | `Căn sẽ xem` | `Homes to view` |

## 2. Tin chép sẵn MG gửi khách (M3) — theo ngôn ngữ trang /s/; ≤ 256 ký tự

| Mã | Ngôn ngữ | Câu |
|---|---|---|
| M3 | vi | `Chào {name}, em chốt lịch xem nhà {at}.\n🏠 {home} · {price}\n📍 {addr}\nCó gì {name} gọi em: {broker} {phone}.` |
| M3 | en (cũng dùng cho ko/zh/ru — Khanh quyết 03/12) | `Hi {name}, your viewing is confirmed for {at}.\n🏠 {home} · {price}\n📍 {addr}\nQuestions? Call me: {broker} {phone}.` |

Ghi chú: `{name}` = tên khách đã nhập ở /s/ (rỗng → bỏ tên: `Chào bạn,` / `Hi,`). `{at}` dùng thứ tiếng Việt `T5 04/12 15:00`, tiếng Anh `Thu 04/12 15:00` (giống `weekday_short`).

## 3. Phía khách (lượt 2) — trang /s/, 5 thứ tiếng (`share_text.LANGS` = vi en ko zh ru)

| Mã | vi | en | ko | zh | ru |
|---|---|---|---|---|---|
| `r_bk_confirmed_home` | `Lịch xem đã xác nhận: {at}, {home}.` | `Viewing confirmed: {at}, {home}.` | `방문 일정 확정: {at}, {home}.` | `看房已确认：{at}，{home}。` | `Просмотр подтверждён: {at}, {home}.` |
| `r_sent_home` (thẻ "Đã gửi yêu cầu", dòng căn) | `Căn: {home}` | `Home: {home}` | `매물: {home}` | `房源：{home}` | `Жильё: {home}` |
| `r_tg_btn` (nút sau khi đặt) | `Nhận báo giờ qua Telegram` | `Get the time on Telegram` | `텔레그램으로 시간 알림 받기` | `通过 Telegram 接收时间通知` | `Узнать время в Telegram` |
| `r_tg_hint` (dòng dưới nút) | `Môi giới chốt giờ là bạn nhận tin ngay, kèm nhắc trước giờ xem.` | `You get a message as soon as the agent confirms, plus a reminder before the viewing.` | `중개인이 시간을 확정하면 바로 알림을 받고, 방문 전에 다시 알려 드립니다.` | `经纪人确认时间后您会立即收到消息，看房前还会提醒您。` | `Сообщим, как только агент подтвердит время, и напомним перед просмотром.` |
| `r_tg_done` (đã liên kết, nút ẩn) | `Đã bật báo giờ qua Telegram.` | `Telegram updates are on.` | `텔레그램 알림이 켜졌습니다.` | `已开启 Telegram 通知。` | `Уведомления в Telegram включены.` |

## 4. Tin Ember (lượt 2) — `renter/feat_share_guest.py` `_T`, 5 thứ tiếng

| Khoá | vi | en | ko | zh | ru |
|---|---|---|---|---|---|
| `home` (dòng mới sau dòng đầu, khi confirmed/moved/remind) | `Căn: {home}` | `Home: {home}` | `매물: {home}` | `房源：{home}` | `Жильё: {home}` |
| `remind` (E3, tin nhắc) | `Nhắc lịch: [[you]] có hẹn xem nhà lúc {at}.` | `Reminder: your viewing is at {at}.` | `알림: {at}에 방문 일정이 있습니다.` | `提醒：您的看房时间是{at}。` | `Напоминание: просмотр в {at}.` |
| `foot_remind` | `Không đi được thì [[you]] hủy trên trang đặt lịch giúp môi giới nhé.` | `If you can't make it, please cancel on your booking page.` | `참석이 어려우면 예약 페이지에서 취소해 주세요.` | `如无法前往，请在预约页面取消。` | `Если не получится, отмените запись на странице записи.` |
| `linked` (E1, trả lời /start bk_ đạt, chờ chốt) | `Đã nhận. Môi giới chốt giờ là em báo [[you]] ngay tại đây.` | `Got it. I'll message you here as soon as the agent confirms the time.` | `확인했습니다. 중개인이 시간을 확정하면 여기서 바로 알려 드릴게요.` | `已收到。经纪人确认时间后，我会在这里立即通知您。` | `Готово. Как только агент подтвердит время, я напишу вам здесь.` |
| `linked_fixed` (E1b, đã chốt sẵn) | `Đã nhận. Lịch xem của [[you]]: {at}, {home}.` | `Got it. Your viewing: {at}, {home}.` | `확인했습니다. 방문 일정: {at}, {home}.` | `已收到。您的看房：{at}，{home}。` | `Готово. Ваш просмотр: {at}, {home}.` |
| `link_bad` (E2, mã sai/hết hạn/đã dùng) | `Liên kết này đã hết hạn. [[You]] mở lại trang đặt lịch để lấy liên kết mới nhé.` | `This link has expired. Open your booking page again to get a new one.` | `이 링크는 만료되었습니다. 예약 페이지를 다시 열어 새 링크를 받으세요.` | `此链接已失效。请重新打开预约页面获取新链接。` | `Ссылка устарела. Откройте страницу записи снова, чтобы получить новую.` |

Nhãn nút Ember giữ `button` sẵn có (`Mở lịch của tôi`…).

## 4b. Form /s/: bắt chọn kênh (lượt 1a, Khanh quyết bỏ chọn sẵn «Gọi» 03/12) — `share_text.py`, 5 thứ tiếng

| Mã | vi | en | ko | zh | ru |
|---|---|---|---|---|---|
| C1 `err_channel_required` (lỗi dưới nhóm chip + `error_vi` máy chủ) | `Chọn cách môi giới liên lạc với bạn.` | `Choose how the agent should contact you.` | `중개인이 연락할 방법을 선택해 주세요.` | `请选择经纪人联系您的方式。` | `Выберите, как агенту связаться с вами.` |

## 6. Việc 7 — nguồn khách, «Thêm nhu cầu», căn tương tự (lượt 1b, mini app MG, vi + en)

| Mã | Nơi | vi | en |
|---|---|---|---|
| S1 | Dòng khách + chi tiết, nguồn đặt lịch | `Đặt lịch qua trang chia sẻ · {home}` | `Booked via share page · {home}` |
| S2 | Khách có tiêu chí | `Có nhu cầu riêng` | `Has own requirements` |
| S3 | Khách không tiêu chí, không từ /s/ | `Chưa có nhu cầu` | `No requirements yet` |
| S4 | Nút thay «Đăng tìm liên môi giới» | `Thêm nhu cầu` | `Add requirements` |
| S4b | Dòng gợi ý trên nút S4 | `Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.` | `This client only booked a viewing. Add requirements to match homes and post to other agents.` |
| S5 | Đầu form sửa khách khi điền sẵn | `Điền theo căn khách đã đặt xem, {you} sửa lại nếu cần.` | `Filled from the home the client booked. Edit as needed.` |
| S6 | Tiêu đề mục căn tương tự | `Căn tương tự căn khách đã đặt` | `Similar to the booked home` |
| S7 | Nút mở màn Chọn để gửi | `Chọn để gửi thêm` | `Pick more to send` |

## 7. Việc 8 — «Căn tương tự» trên /s/ (lượt 3) + dòng báo MG

| Mã | vi | en | ko | zh | ru |
|---|---|---|---|---|---|
| R1 `r_similar` (tiêu đề mục) | `Căn tương tự` | `Similar homes` | `비슷한 집` | `相似房源` | `Похожие варианты` |
| R2 `r_similar_sub` | `Cùng môi giới, gần giá và khu vực` | `Same agent, similar price and area` | `같은 중개인, 비슷한 가격과 지역` | `同一经纪人，价格和区域相近` | `Тот же агент, похожие цена и район` |

| Mã | Nơi | vi (bot MG) |
|---|---|---|
| B12 | Tin báo đặt lịch, khi căn là căn gợi ý | `✨ Khách chọn từ mục Căn tương tự` |

## 5. Câu ko/zh/ru
Bản ko/zh/ru do agent dịch, chưa người bản ngữ đọc — cùng mức với các câu ko/zh/ru đang có trong `share_text.py`. Khanh duyệt vi/en; ko/zh/ru đề xuất cho rà một lượt bằng agent dịch thứ hai.
